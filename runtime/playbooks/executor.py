"""
runtime/playbooks/executor.py
PlaybookExecutor — executes a playbook DAG with retry and success criteria.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from runtime.collaboration.blackboard import Blackboard
from runtime.orchestration.planner import ExecutionDAG
from runtime.orchestration.scheduler import ExecutionResult, ParallelScheduler
from runtime.playbooks.generator import PlaybookGenerator
from runtime.playbooks.types import Playbook, PlaybookStep


@dataclass
class PlaybookExecutionResult:
    playbook_id: str
    success: bool
    step_results: Dict[str, ExecutionResult] = field(default_factory=dict)
    total_duration_ms: float = 0.0
    retries: int = 0
    errors: List[str] = field(default_factory=list)


class PlaybookExecutor:
    """Executes a playbook DAG with retry logic and success criteria checking."""

    def __init__(
        self,
        scheduler: ParallelScheduler,
        blackboard: Blackboard,
        generator: Optional[PlaybookGenerator] = None,
    ) -> None:
        self._scheduler = scheduler
        self._blackboard = blackboard
        self._generator = generator

    async def execute(
        self,
        playbook: Playbook,
        dag: ExecutionDAG,
    ) -> PlaybookExecutionResult:
        results, trace = await self._scheduler.schedule(dag)

        step_results: Dict[str, ExecutionResult] = {}
        all_success = True
        errors: List[str] = []
        retries = 0

        step_map: Dict[str, PlaybookStep] = {
            s.step_id: s for s in playbook.steps
        }

        for r in results:
            step = step_map.get(r.task_id)
            current_result = r

            if not r.success and step:
                retry_policy = step.retry_policy
                max_retries = retry_policy.max_retries
                delay_ms = retry_policy.initial_delay_ms

                failed_step_ids = {r.task_id}
                for attempt in range(max_retries):
                    retries += 1
                    await asyncio.sleep(delay_ms / 1000.0)

                    retry_dag = self._build_retry_dag(dag, failed_step_ids)
                    retry_results, _ = await self._scheduler.schedule(retry_dag)
                    retry_result = next(
                        (rr for rr in retry_results if rr.task_id == r.task_id),
                        None,
                    )
                    if retry_result and retry_result.success:
                        current_result = retry_result
                        break

                    delay_ms = min(
                        int(delay_ms * (2 if retry_policy.backoff_strategy == "exponential" else 1)),
                        retry_policy.max_delay_ms,
                    )

            step_results[r.task_id] = current_result
            if not current_result.success:
                all_success = False
                if current_result.errors:
                    errors.extend(current_result.errors)

            if current_result.success and current_result.output:
                self._blackboard.write(
                    "results_buffer", r.task_id,
                    current_result.output, current_result.agent_id or "playbook_executor",
                )

        if self._generator:
            self._generator.update_usage(playbook.playbook_id, all_success)

        self._blackboard.write(
            "playbook_results", playbook.playbook_id,
            {
                "success": all_success,
                "steps_executed": len(step_results),
                "errors": errors,
            },
            "playbook_executor",
        )

        return PlaybookExecutionResult(
            playbook_id=playbook.playbook_id,
            success=all_success,
            step_results=step_results,
            total_duration_ms=trace.total_duration_ms if hasattr(trace, "total_duration_ms") else 0.0,
            retries=retries,
            errors=errors,
        )

    def _build_retry_dag(self, dag: ExecutionDAG, failed_step_ids: set[str]) -> ExecutionDAG:
        """Build a sub-DAG containing only failed steps and their dependents."""
        from runtime.orchestration.planner import ExecutionDAG as _ExecutionDAG

        if not failed_step_ids:
            return dag

        failed_and_dependents = set(failed_step_ids)
        for node in dag.nodes:
            if node.task_id in failed_and_dependents:
                continue
            for dep in node.dependencies:
                dep_id = dag.nodes[dep].task_id if dep < len(dag.nodes) else None
                if dep_id and dep_id in failed_and_dependents:
                    failed_and_dependents.add(node.task_id)

        retry_nodes = [n for n in dag.nodes if n.task_id in failed_and_dependents]
        return _ExecutionDAG(
            dag_id=f"{dag.dag_id}-retry",
            nodes=retry_nodes,
        )
