"""
runtime/delegation/engine.py
DelegationEngine — hierarchical task delegation with bounded recursion.

Wraps TaskPlanner + ParallelScheduler with:
- Depth-limited recursive decomposition
- Cycle prevention via visited-set tracking
- Token budget propagation
- Delegation tree tracking for observability
- Workflow template reuse from ConsolidationEngine
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set

from runtime.collaboration.blackboard import Blackboard
from runtime.collaboration.conflict_bridge import ConflictBridge
from runtime.delegation.context import DelegationContext
from runtime.delegation.exceptions import (
    DelegationBudgetExhaustedError,
    DelegationCycleError,
    DelegationDepthExceededError,
    DelegationError,
)
from runtime.delegation.tree import DelegationNode, DelegationTree
from runtime.memory.manager import MemoryManager
from runtime.orchestration.aggregator import AggregationStrategy, ResultAggregator
from runtime.orchestration.contracts import (
    AgentExecutionResult,
    ExecutionMode,
    TaskContract,
)
from runtime.orchestration.planner import ExecutionDAG, TaskPlanner
from runtime.orchestration.router import AgentRegistry, RoutingEngine
from runtime.orchestration.scheduler import (
    ExecutionResult,
    ExecutionTrace,
    ParallelScheduler,
    TaskExecutor,
)


class DelegationEngine:
    """
    Hierarchical task delegation with bounded recursion (System 3 extension).

    Wraps TaskPlanner + ParallelScheduler with:
    - Depth-limited recursive decomposition
    - Cycle prevention via visited-set tracking
    - Token budget propagation
    - Delegation tree tracking for observability
    """

    DEFAULT_MAX_DEPTH = 3
    DEFAULT_TOKEN_BUDGET = 100_000

    def __init__(
        self,
        planner: TaskPlanner,
        router: RoutingEngine,
        scheduler: ParallelScheduler,
        blackboard: Blackboard,
        memory: MemoryManager,
        max_depth: int = DEFAULT_MAX_DEPTH,
        token_budget: int = DEFAULT_TOKEN_BUDGET,
        conflict_bridge: Optional[ConflictBridge] = None,
    ) -> None:
        self._planner = planner
        self._router = router
        self._scheduler = scheduler
        self._blackboard = blackboard
        self._memory = memory
        self._max_depth = max_depth
        self._token_budget = token_budget
        self._conflict_bridge = conflict_bridge or ConflictBridge(blackboard)
        self._aggregator = ResultAggregator()

    async def delegate(
        self,
        task_description: str,
        context: Optional[DelegationContext] = None,
        session_id: Optional[str] = None,
    ) -> DelegationTree:
        """
        Delegate a task with bounded recursion.

        1. GUARD: check depth, budget
        2. Try template reuse from LTM
        3. Plan via TaskPlanner
        4. Execute via scheduler
        5. Aggregate results
        6. Record to blackboard and memory
        """
        task_id = f"task-{uuid.uuid4().hex[:12]}"

        if context is None:
            context = DelegationContext.create(
                root_task_id=task_id,
                correlation_id=task_id,
                max_depth=self._max_depth,
                token_budget=self._token_budget,
            )

        tree = DelegationTree(root_task_id=context.root_task_id)

        root_contract = TaskContract(
            task_id=task_id,
            description=task_description,
            execution_mode=ExecutionMode.PARALLEL,
        )

        root_node = DelegationNode(
            node_id=task_id,
            task=root_contract,
            agent_id="delegation_engine",
            depth=context.current_depth,
            parent_node_id=None,
        )
        tree.add_node(root_node)
        tree.update_node_status(task_id, "executing")
        self._blackboard.write("task_state", task_id, "executing", "delegation_engine")

        try:
            results = await self._execute_task(
                task_description, task_id, context, tree, session_id
            )

            aggregated = self._aggregate_results(results, task_id)

            tree.update_node_status(
                task_id, "done",
                result=AgentExecutionResult(
                    agent_id="delegation_engine",
                    task_id=task_id,
                    success=True,
                    output=aggregated,
                ) if aggregated else None,
            )
            self._blackboard.write("task_state", task_id, "done", "delegation_engine")

        except DelegationDepthExceededError:
            tree.depth_limits_hit += 1
            tree.update_node_status(task_id, "done")
            self._blackboard.write(
                "task_state", task_id, "depth_limited", "delegation_engine"
            )
            self._blackboard.write(
                "decisions", f"depth_limit:{task_id}",
                {"max_depth": self._max_depth}, "delegation_engine",
            )

        except DelegationCycleError as e:
            tree.cycles_prevented += 1
            tree.update_node_status(task_id, "failed")
            self._blackboard.write("task_state", task_id, "cycle_detected", "delegation_engine")

        except DelegationBudgetExhaustedError:
            tree.budget_exhausted += 1
            tree.update_node_status(task_id, "failed")
            self._blackboard.write("task_state", task_id, "budget_exhausted", "delegation_engine")

        except Exception:
            tree.update_node_status(task_id, "failed")
            self._blackboard.write("task_state", task_id, "failed", "delegation_engine")

        self._blackboard.write(
            "delegation_tree", context.root_task_id,
            tree.to_dict(), "delegation_engine",
        )

        if session_id:
            await self._memory.stm_store_intermediate(
                session_id, task_id, tree.to_dict()
            )

        return tree

    async def _execute_task(
        self,
        task_description: str,
        task_id: str,
        context: DelegationContext,
        tree: DelegationTree,
        session_id: Optional[str],
    ) -> List[ExecutionResult]:
        """Execute a task, potentially decomposing into subtasks."""

        if context.is_at_max_depth:
            raise DelegationDepthExceededError(context.max_depth, task_id)

        if context.is_budget_exhausted:
            raise DelegationBudgetExhaustedError(task_id, context.remaining_token_budget)

        reused_dag = await self._try_reuse_template(task_description)
        if reused_dag is not None:
            return await self._execute_dag(reused_dag, context, tree, session_id)

        dag_result = self._planner.plan(task_description, task_id, strategy="auto")
        if dag_result.error:
            return [ExecutionResult(
                task_id=task_id,
                success=False,
                errors=[f"Planning failed: {dag_result.error}"],
            )]

        dag = dag_result.value

        if len(dag.nodes) <= 1:
            return await self._execute_dag(dag, context, tree, session_id)

        all_results: List[ExecutionResult] = []
        for level in sorted(dag.levels.keys()):
            level_nodes = dag.levels[level]
            for node_id in level_nodes:
                node = dag.nodes[node_id]
                child_task_id = node.task.task_id

                if child_task_id in context.visited_task_ids:
                    tree.cycles_prevented += 1
                    continue

                try:
                    child_context = context.child(child_task_id, node.task.estimated_tokens)
                except (DelegationCycleError, DelegationDepthExceededError):
                    tree.depth_limits_hit += 1
                    continue

                child_node = DelegationNode(
                    node_id=child_task_id,
                    task=node.task,
                    agent_id="pending",
                    depth=child_context.current_depth,
                    parent_node_id=task_id,
                )
                tree.add_node(child_node)
                tree.update_node_status(child_task_id, "executing")
                self._blackboard.write("task_state", child_task_id, "executing", "delegation_engine")

                route_result = self._router.route(node.task)
                if route_result.error:
                    tree.update_node_status(child_task_id, "failed")
                    all_results.append(ExecutionResult(
                        task_id=child_task_id,
                        success=False,
                        errors=[f"Routing failed: {route_result.error}"],
                    ))
                    continue

                decision = route_result.value
                child_node.agent_id = decision.selected_agent_id
                tree.total_agents_used.add(decision.selected_agent_id)

                self._blackboard.write(
                    "agent_registry", decision.selected_agent_id,
                    {"status": "executing", "task_id": child_task_id},
                    "delegation_engine",
                )

                dag_results: List[ExecutionResult] = []
                if len(node.dependencies) == 0 and self._can_decompose(node.task.description, child_context):
                    sub_tree = await self.delegate(
                        node.task.description, child_context, session_id
                    )
                    self._merge_tree(tree, sub_tree)
                    all_results.append(ExecutionResult(
                        task_id=child_task_id,
                        success=True,
                        output={"subtree": sub_tree.to_dict()},
                        agent_id=decision.selected_agent_id,
                    ))
                else:
                    dag_results, trace = await self._scheduler.schedule(
                        ExecutionDAG(
                            dag_id=f"sub-{child_task_id}",
                            nodes={node_id: node},
                            levels={0: [node_id]},
                            critical_path=[node_id],
                            estimated_total_duration_ms=node.estimated_duration_ms,
                            max_parallelism=1,
                        )
                    )
                    all_results.extend(dag_results)

                tree.update_node_status(child_task_id, "done")
                self._blackboard.write("task_state", child_task_id, "done", "delegation_engine")

                for r in dag_results:
                    if r.success and r.output:
                        self._blackboard.write(
                            "results_buffer", child_task_id,
                            r.output, r.agent_id or "delegation_engine",
                        )

        return all_results

    async def _execute_dag(
        self,
        dag: ExecutionDAG,
        context: DelegationContext,
        tree: DelegationTree,
        session_id: Optional[str],
    ) -> List[ExecutionResult]:
        """Execute a DAG directly via the scheduler."""
        results, trace = await self._scheduler.schedule(dag)

        for r in results:
            if r.success and r.output:
                self._blackboard.write(
                    "results_buffer", r.task_id,
                    r.output, r.agent_id or "delegation_engine",
                )
            self._blackboard.write(
                "task_state", r.task_id,
                "done" if r.success else "failed",
                r.agent_id or "delegation_engine",
            )

        return results

    def _can_decompose(self, task_description: str, context: DelegationContext) -> bool:
        """Check if a task should be further decomposed."""
        if context.is_at_max_depth:
            return False
        if context.is_budget_exhausted:
            return False
        return len(task_description) > 50

    def _aggregate_results(
        self,
        results: List[ExecutionResult],
        task_id: str,
    ) -> Dict[str, Any]:
        """Aggregate results from multiple agents."""
        if not results:
            return {}

        if self._conflict_bridge:
            resolved = self._conflict_bridge.detect_and_resolve(results, task_id)
            if resolved:
                return resolved.output

        synthesis = self._aggregator.aggregate(results)
        return synthesis.output

    def _merge_tree(self, parent: DelegationTree, child: DelegationTree) -> None:
        """Merge child delegation tree into parent."""
        for nid, node in child.nodes.items():
            if nid not in parent.nodes:
                parent.nodes[nid] = node

        parent.max_depth_reached = max(parent.max_depth_reached, child.max_depth_reached)
        parent.total_agents_used.update(child.total_agents_used)
        parent.cycles_prevented += child.cycles_prevented
        parent.depth_limits_hit += child.depth_limits_hit
        parent.budget_exhausted += child.budget_exhausted

    def get_delegation_tree(self, root_task_id: str) -> Optional[DelegationTree]:
        """Retrieve the full delegation tree for observability."""
        raw = self._blackboard.read("delegation_tree", root_task_id)
        if raw:
            return self._tree_from_dict(raw)
        return None

    def _tree_from_dict(self, data: Dict[str, Any]) -> DelegationTree:
        """Reconstruct a DelegationTree from a dictionary."""
        tree = DelegationTree(
            root_task_id=data.get("root_task_id", ""),
            max_depth_reached=data.get("max_depth_reached", 0),
            cycles_prevented=data.get("cycles_prevented", 0),
            depth_limits_hit=data.get("depth_limits_hit", 0),
            budget_exhausted=data.get("budget_exhausted", 0),
        )
        tree.total_agents_used = set(data.get("total_agents", []))
        return tree

    def get_delegation_metrics(self, root_task_id: str) -> Dict[str, Any]:
        """Metrics for the delegation execution."""
        tree = self.get_delegation_tree(root_task_id)
        if not tree:
            return {}
        return {
            "max_depth_reached": tree.max_depth_reached,
            "total_nodes": len(tree.nodes),
            "total_agents": len(tree.total_agents_used),
            "cycles_prevented": tree.cycles_prevented,
            "depth_limits_hit": tree.depth_limits_hit,
            "budget_exhausted": tree.budget_exhausted,
            "success_rate": tree.get_success_rate(),
        }

    async def _try_reuse_template(
        self,
        task_description: str,
    ) -> Optional[ExecutionDAG]:
        """Check if a workflow template exists for this task class."""
        templates = await self._memory.ltm_find_templates(
            task_pattern=task_description,
            top_k=3,
        )
        if not templates:
            return None

        best = max(
            templates,
            key=lambda t: t.success_rate * min(t.usage_count, 10),
        )

        if best.success_rate < 0.6:
            return None

        self._memory.ltm_update_template_usage(best.template_id)
        return self._dag_from_template(best)

    def _dag_from_template(self, template: Any) -> ExecutionDAG:
        """Reconstruct an ExecutionDAG from a WorkflowTemplate."""
        from runtime.orchestration.planner import ExecutionNode

        nodes: Dict[str, ExecutionNode] = {}
        for step in template.decomposition_steps:
            task = TaskContract(
                task_id=f"tpl-{template.template_id}-step-{step.step_index}",
                description=step.description,
                required_capabilities=step.required_capabilities,
                execution_mode=ExecutionMode(step.execution_mode)
                if step.execution_mode in ("sequential", "parallel", "exclusive")
                else ExecutionMode.PARALLEL,
                estimated_tokens=step.estimated_tokens,
            )
            node = ExecutionNode(
                node_id=task.task_id,
                task=task,
                estimated_duration_ms=step.estimated_duration_ms,
            )
            for dep_idx in step.dependencies:
                dep_id = f"tpl-{template.template_id}-step-{dep_idx}"
                node.dependencies.add(dep_id)
            nodes[task.task_id] = node

        levels: Dict[int, List[str]] = {}
        for nid, node in nodes.items():
            level = len(node.dependencies)
            levels.setdefault(level, []).append(nid)

        return ExecutionDAG(
            dag_id=f"tpl-{template.template_id}",
            nodes=nodes,
            levels=levels,
            critical_path=list(nodes.keys()),
            estimated_total_duration_ms=template.avg_duration_ms,
            max_parallelism=max(len(v) for v in levels.values()) if levels else 1,
        )
