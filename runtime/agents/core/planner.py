"""
runtime/agents/core/planner.py
Planning agent for task decomposition and strategy.

Capabilities:
- Task decomposition
- Strategy planning
- Dependency analysis
- Resource allocation
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

from runtime.agents.base import AgentConfig, BaseAgent
from runtime.interfaces import AgentCapability, AgentResult, Result
from runtime.orchestration.contracts import AgentCapability as ManifestCapability
from runtime.execution.sandbox import ExecutionContext
from runtime.orchestration.contracts import AgentManifest


class PlannerAgent(BaseAgent):
    """Agent for planning and task decomposition."""

    @property
    def agent_id(self) -> str:
        return "planner"

    @property
    def capabilities(self) -> List[AgentCapability]:
        return [AgentCapability.ORCHESTRATION, AgentCapability.ANALYSIS]

    @property
    def manifest(self) -> AgentManifest:
        return AgentManifest(
            agent_id=self.agent_id,
            name="Planner Agent",
            version="1.0.0",
            description="Decomposes tasks and creates execution plans",
            capabilities=[
                ManifestCapability(
                    name="task_decomposition",
                    description="Break down complex tasks into steps",
                    input_schema="plan_input.json",
                    output_schema="plan_output.json",
                    estimated_tokens_in=400,
                    estimated_tokens_out=800,
                    average_duration_ms=3000,
                ),
            ],
            supported_execution_modes={"sequential"},
            max_concurrent_tasks=2,
            tags={"planning", "decomposition", "strategy"},
        )

    async def execute(
        self,
        context: ExecutionContext,
        input_data: Dict[str, Any],
    ) -> Result[AgentResult, Exception]:
        """Execute planning task."""
        start_time = time.monotonic()

        try:
            task_description = input_data.get("task", "")
            constraints = input_data.get("constraints", [])

            # Decompose task
            steps = self._decompose_task(task_description, constraints)

            # Build dependency graph
            dependencies = self._build_dependencies(steps)

            duration_ms = int((time.monotonic() - start_time) * 1000)

            result = self._create_result(
                success=True,
                output={
                    "task": task_description,
                    "steps": steps,
                    "step_count": len(steps),
                    "dependencies": dependencies,
                    "estimated_duration_minutes": len(steps) * 5,
                },
                tokens_used=len(task_description.split()) * 2,
                duration_ms=duration_ms,
            )

            self._record_execution(True, duration_ms, result.tokens_used)
            return Result.ok(result)

        except Exception as e:
            duration_ms = int((time.monotonic() - start_time) * 1000)
            self._record_execution(False, duration_ms, 0)
            return Result.err(e)

    def _decompose_task(
        self, task: str, constraints: List[str]
    ) -> List[Dict[str, Any]]:
        """Decompose task into steps."""
        # Simple decomposition based on keywords
        steps = []
        keywords = ["analyze", "design", "implement", "test", "deploy"]

        for i, keyword in enumerate(keywords):
            if keyword in task.lower():
                steps.append({
                    "id": f"step_{i}",
                    "name": f"{keyword.capitalize()} phase",
                    "description": f"Perform {keyword} activities",
                    "estimated_minutes": 30,
                })

        if not steps:
            steps.append({
                "id": "step_1",
                "name": "Execute task",
                "description": task[:100],
                "estimated_minutes": 60,
            })

        return steps

    def _build_dependencies(self, steps: List[Dict[str, Any]]) -> Dict[str, List[str]]:
        """Build step dependencies."""
        dependencies = {}
        for i, step in enumerate(steps):
            if i > 0:
                dependencies[step["id"]] = [steps[i - 1]["id"]]
            else:
                dependencies[step["id"]] = []
        return dependencies
