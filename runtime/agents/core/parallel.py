"""
runtime/agents/core/parallel.py
Parallel execution engine agent.

Capabilities:
- Parallel task execution
- Load balancing
- Resource coordination
"""

from __future__ import annotations

import asyncio
import time
from typing import Any, Dict, List, Optional

from runtime.agents.base import AgentConfig, BaseAgent
from runtime.interfaces import AgentCapability, AgentResult, Result
from runtime.orchestration.contracts import AgentCapability as ManifestCapability
from runtime.execution.sandbox import ExecutionContext
from runtime.orchestration.contracts import AgentManifest


class ParallelEngine(BaseAgent):
    """Engine for parallel task execution."""

    def __init__(
        self,
        config: Optional[AgentConfig] = None,
        memory_store: Optional[Any] = None,
    ):
        super().__init__(config, memory_store)
        self._max_workers = 4

    @property
    def agent_id(self) -> str:
        return "parallel_engine"

    @property
    def capabilities(self) -> List[AgentCapability]:
        return [AgentCapability.ORCHESTRATION]

    @property
    def manifest(self) -> AgentManifest:
        return AgentManifest(
            agent_id=self.agent_id,
            name="Parallel Engine",
            version="1.0.0",
            description="Executes tasks in parallel with resource coordination",
            capabilities=[
                ManifestCapability(
                    name="parallel_execution",
                    description="Execute multiple tasks concurrently",
                    input_schema="parallel_input.json",
                    output_schema="parallel_output.json",
                    estimated_tokens_in=500,
                    estimated_tokens_out=500,
                    average_duration_ms=10000,
                ),
            ],
            supported_execution_modes={"parallel"},
            max_concurrent_tasks=8,
            tags={"parallel", "execution", "coordination"},
        )

    async def execute(
        self,
        context: ExecutionContext,
        input_data: Dict[str, Any],
    ) -> Result[AgentResult, Exception]:
        """Execute tasks in parallel."""
        start_time = time.monotonic()

        try:
            tasks = input_data.get("tasks", [])
            max_concurrent = input_data.get("max_concurrent", self._max_workers)

            # Execute tasks in parallel
            results = await self._execute_parallel(tasks, max_concurrent)

            duration_ms = int((time.monotonic() - start_time) * 1000)

            success_count = sum(1 for r in results if r.get("success", False))

            result = self._create_result(
                success=True,
                output={
                    "total_tasks": len(tasks),
                    "completed": len(results),
                    "successful": success_count,
                    "failed": len(results) - success_count,
                    "results": results,
                    "parallelism": max_concurrent,
                },
                tokens_used=len(str(tasks)),
                duration_ms=duration_ms,
            )

            self._record_execution(True, duration_ms, result.tokens_used)
            return Result.ok(result)

        except Exception as e:
            duration_ms = int((time.monotonic() - start_time) * 1000)
            self._record_execution(False, duration_ms, 0)
            return Result.err(e)

    async def _execute_parallel(
        self, tasks: List[Dict[str, Any]], max_concurrent: int
    ) -> List[Dict[str, Any]]:
        """Execute tasks with concurrency limit."""
        semaphore = asyncio.Semaphore(max_concurrent)
        results = []

        async def run_task(task: Dict[str, Any]) -> Dict[str, Any]:
            async with semaphore:
                # Simulate task execution
                await asyncio.sleep(0.1)
                return {
                    "task_id": task.get("id", "unknown"),
                    "success": True,
                    "output": f"Completed: {task.get('name', 'unnamed')}",
                }

        # Run all tasks
        coroutines = [run_task(t) for t in tasks]
        results = await asyncio.gather(*coroutines, return_exceptions=True)

        # Convert exceptions to error results
        processed = []
        for i, r in enumerate(results):
            if isinstance(r, Exception):
                processed.append({
                    "task_id": tasks[i].get("id", f"task_{i}"),
                    "success": False,
                    "error": str(r),
                })
            else:
                processed.append(r)

        return processed
