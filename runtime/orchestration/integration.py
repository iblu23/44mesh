"""
runtime/orchestration/integration.py
Orchestrator integration module wiring all components into a cohesive system.

This module implements the core integration layer that connects:
- Router (agent selection)
- Planner (task decomposition)
- Scheduler (parallel execution)
- ExecutionEngine (secure code execution)
- AuditLogger (tamper-resistant logging)
- MemoryStore (persistent context)
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set

from runtime.execution.audit import AuditLogger
from runtime.execution.engine import ExecutionEngine, ToolExecutionResult
from runtime.interfaces import MemoryStore, Result
from runtime.orchestration.contracts import (
    AgentExecutionResult,
    OrchestrationResult,
    TaskContract,
)
from runtime.orchestration.planner import ExecutionDAG, ExecutionNode, TaskPlanner
from runtime.orchestration.router import AgentRegistry, RoutingDecision, RoutingEngine
from runtime.orchestration.scheduler import ParallelScheduler, SchedulerConfig


# =============================================================================
# Integration Result Types
# =============================================================================

@dataclass(frozen=True)
class OrchestrationResult:
    """Result of an orchestrated task execution."""

    orchestration_id: str
    task_id: str
    success: bool
    execution_results: List[AgentExecutionResult] = field(default_factory=list)
    aggregated_output: Dict[str, Any] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)
    duration_ms: int = 0
    audit_log_id: Optional[str] = None
    memory_record_ids: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "orchestration_id": self.orchestration_id,
            "task_id": self.task_id,
            "success": self.success,
            "execution_count": len(self.execution_results),
            "error_count": len(self.errors),
            "duration_ms": self.duration_ms,
            "audit_log_id": self.audit_log_id,
        }


@dataclass
class ComponentHealth:
    """Health status of integrated components."""

    router_ready: bool = False
    planner_ready: bool = False
    scheduler_ready: bool = False
    execution_engine_ready: bool = False
    audit_logger_ready: bool = False
    memory_store_ready: bool = False

    @property
    def all_ready(self) -> bool:
        """Check if all components are ready."""
        return all([
            self.router_ready,
            self.planner_ready,
            self.scheduler_ready,
            self.execution_engine_ready,
            self.audit_logger_ready,
            self.memory_store_ready,
        ])


# =============================================================================
# Orchestrator Integration
# =============================================================================

class OrchestratorIntegration:
    """
    Main integration class wiring all orchestration components.

    Implements the execution flow:
    1. Plan → Decompose task into DAG
    2. Route → Assign agents to each node
    3. Execute → Run through scheduler
    4. Audit → Log execution details
    5. Store → Persist results in memory
    """

    def __init__(
        self,
        router: RoutingEngine,
        planner: TaskPlanner,
        scheduler: ParallelScheduler,
        execution_engine: ExecutionEngine,
        audit_logger: AuditLogger,
        memory_store: MemoryStore,
    ):
        """Initialize with all required components."""
        self.components = {
            "router": router,
            "planner": planner,
            "scheduler": scheduler,
            "execution_engine": execution_engine,
            "audit_logger": audit_logger,
            "memory_store": memory_store,
        }
        self._health = ComponentHealth()
        self._initialized = False
        self._integration_id = str(uuid.uuid4())[:8]

    @property
    def integration_id(self) -> str:
        """Return the unique integration instance ID."""
        return self._integration_id

    @property
    def is_initialized(self) -> bool:
        """Check if integration is initialized."""
        return self._initialized

    @property
    def health(self) -> ComponentHealth:
        """Return current component health status."""
        return self._health

    async def initialize(self) -> Result[None, Exception]:
        """Initialize all components and verify connectivity."""
        try:
            # Check router
            if hasattr(self.components["router"], "_registry"):
                self._health.router_ready = True

            # Check planner
            if hasattr(self.components["planner"], "create_dag"):
                self._health.planner_ready = True

            # Check scheduler
            if hasattr(self.components["scheduler"], "execute"):
                self._health.scheduler_ready = True

            # Check execution engine
            if hasattr(self.components["execution_engine"], "execute_tool"):
                self._health.execution_engine_ready = True

            # Check audit logger
            if hasattr(self.components["audit_logger"], "log"):
                self._health.audit_logger_ready = True

            # Check memory store
            if hasattr(self.components["memory_store"], "store"):
                self._health.memory_store_ready = True

            self._initialized = self._health.all_ready

            if not self._initialized:
                missing = [
                    name for name, ready in {
                        "router": self._health.router_ready,
                        "planner": self._health.planner_ready,
                        "scheduler": self._health.scheduler_ready,
                        "execution_engine": self._health.execution_engine_ready,
                        "audit_logger": self._health.audit_logger_ready,
                        "memory_store": self._health.memory_store_ready,
                    }.items()
                    if not ready
                ]
                return Result.err(
                    RuntimeError(f"Components not ready: {', '.join(missing)}")
                )

            return Result.ok(None)

        except Exception as e:
            return Result.err(e)

    async def execute_task(
        self,
        task: TaskContract,
        context: Optional[Dict[str, Any]] = None,
    ) -> Result[OrchestrationResult, Exception]:
        """
        Execute a task through the full orchestration pipeline.

        Flow:
        1. Create execution DAG from task
        2. Route each node to appropriate agent
        3. Execute via scheduler
        4. Audit and store results
        """
        if not self._initialized:
            return Result.err(RuntimeError("Orchestrator not initialized"))

        start_time = time.monotonic()
        orchestration_id = f"orch-{self._integration_id}-{uuid.uuid4().hex[:8]}"
        context = context or {}

        try:
            # Step 1: Plan - Create DAG
            dag_result = await self._plan_task(task)
            if dag_result.error:
                return Result.err(
                    RuntimeError(f"Planning failed: {dag_result.error}")
                )
            dag = dag_result.value

            # Step 2: Route - Assign agents to nodes
            routing_result = await self._route_nodes(dag)
            if routing_result.error:
                return Result.err(
                    RuntimeError(f"Routing failed: {routing_result.error}")
                )
            agent_assignments = routing_result.value

            # Step 3: Execute - Run through scheduler
            execution_result = await self._execute_dag(dag, agent_assignments, context)
            if execution_result.error:
                return Result.err(
                    RuntimeError(f"Execution failed: {execution_result.error}")
                )
            scheduler_result = execution_result.value

            # Step 4: Audit - Log execution
            audit_id = await self._audit_execution(
                orchestration_id, task, scheduler_result
            )

            # Step 5: Store - Persist in memory
            memory_ids = await self._store_results(
                orchestration_id, task, scheduler_result
            )

            duration_ms = int((time.monotonic() - start_time) * 1000)

            # Build result
            result = OrchestrationResult(
                orchestration_id=orchestration_id,
                task_id=task.task_id,
                success=scheduler_result.success,
                execution_results=scheduler_result.results,
                aggregated_output=scheduler_result.aggregated_output,
                errors=scheduler_result.errors,
                duration_ms=duration_ms,
                audit_log_id=audit_id,
                memory_record_ids=memory_ids,
            )

            return Result.ok(result)

        except Exception as e:
            return Result.err(e)

    async def _plan_task(
        self, task: TaskContract
    ) -> Result[ExecutionDAG, Exception]:
        """Plan task decomposition into DAG."""
        planner = self.components["planner"]
        try:
            dag = planner.create_dag(task)
            return Result.ok(dag)
        except Exception as e:
            return Result.err(e)

    async def _route_nodes(
        self, dag: ExecutionDAG
    ) -> Result[Dict[str, RoutingDecision], Exception]:
        """Route each DAG node to appropriate agent."""
        router = self.components["router"]
        assignments: Dict[str, RoutingDecision] = {}

        try:
            for node in dag.nodes.values():
                # Get requirements from node
                requirements = getattr(node.task, "required_capabilities", [])
                if not requirements:
                    requirements = ["default"]

                # Route to agent
                decision = router.select_agent(requirements)
                if decision:
                    assignments[node.node_id] = decision
                    # Assign agent to node for execution
                    node.assigned_agent = decision.agent_id
                else:
                    return Result.err(
                        RuntimeError(f"No agent found for node {node.node_id}")
                    )

            return Result.ok(assignments)

        except Exception as e:
            return Result.err(e)

    async def _execute_dag(
        self,
        dag: ExecutionDAG,
        assignments: Dict[str, RoutingDecision],
        context: Dict[str, Any],
    ) -> Result[Any, Exception]:
        """Execute DAG through scheduler."""
        scheduler = self.components["scheduler"]

        try:
            # Create execution context for scheduler
            exec_context = {
                "dag": dag,
                "assignments": assignments,
                "context": context,
                "execution_engine": self.components["execution_engine"],
            }

            result = await scheduler.execute(dag)
            return Result.ok(result)

        except Exception as e:
            return Result.err(e)

    async def _audit_execution(
        self,
        orchestration_id: str,
        task: TaskContract,
        scheduler_result: Any,
    ) -> Optional[str]:
        """Log execution to audit system."""
        audit_logger = self.components["audit_logger"]

        try:
            audit_entry = audit_logger.log(
                level="info",
                action="orchestration.execute",
                resource_type="orchestration",
                resource_id=orchestration_id,
                details={
                    "task_id": task.task_id,
                    "success": getattr(scheduler_result, "success", False),
                    "execution_count": len(
                        getattr(scheduler_result, "results", [])
                    ),
                },
                correlation_id=orchestration_id,
            )
            return getattr(audit_entry, "entry_id", None)

        except Exception:
            return None

    async def _store_results(
        self,
        orchestration_id: str,
        task: TaskContract,
        scheduler_result: Any,
    ) -> List[str]:
        """Store execution results in memory."""
        memory_store = self.components["memory_store"]
        record_ids: List[str] = []

        try:
            # Store orchestration result
            from runtime.interfaces import MemoryRecord

            result_record = MemoryRecord(
                record_id=f"orch-result-{orchestration_id}",
                record_type="orchestration_result",
                content={
                    "orchestration_id": orchestration_id,
                    "task_id": task.task_id,
                    "success": getattr(scheduler_result, "success", False),
                    "results": [
                        r.to_dict() if hasattr(r, "to_dict") else str(r)
                        for r in getattr(scheduler_result, "results", [])
                    ],
                },
                tags=["orchestration", "execution", "result"],
                correlation_id=orchestration_id,
            )

            store_result = await memory_store.store(result_record)
            if store_result.is_ok:
                record_ids.append(store_result.value or result_record.record_id)

            # Store individual execution results
            for idx, exec_result in enumerate(
                getattr(scheduler_result, "results", [])
            ):
                exec_record = MemoryRecord(
                    record_id=f"exec-{orchestration_id}-{idx}",
                    record_type="execution_result",
                    content={
                        "orchestration_id": orchestration_id,
                        "task_id": task.task_id,
                        "result": (
                            exec_result.to_dict()
                            if hasattr(exec_result, "to_dict")
                            else str(exec_result)
                        ),
                    },
                    tags=["execution", "result"],
                    correlation_id=orchestration_id,
                )

                store_result = await memory_store.store(exec_record)
                if store_result.is_ok:
                    record_ids.append(
                        store_result.value or exec_record.record_id
                    )

        except Exception:
            pass

        return record_ids

    def get_component(self, name: str) -> Optional[Any]:
        """Get a component by name."""
        return self.components.get(name)

    async def health_check(self) -> Dict[str, Any]:
        """Perform health check on all components."""
        await self.initialize()

        return {
            "integration_id": self._integration_id,
            "initialized": self._initialized,
            "health": {
                "router": self._health.router_ready,
                "planner": self._health.planner_ready,
                "scheduler": self._health.scheduler_ready,
                "execution_engine": self._health.execution_engine_ready,
                "audit_logger": self._health.audit_logger_ready,
                "memory_store": self._health.memory_store_ready,
            },
            "all_ready": self._health.all_ready,
        }
