"""
runtime/agents/subagents/explore.py
Explore agent for codebase exploration.

Capabilities:
- Codebase navigation
- Symbol discovery
- Dependency exploration
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

from runtime.agents.base import AgentConfig, BaseAgent
from runtime.interfaces import AgentCapability, AgentResult, Result
from runtime.orchestration.contracts import AgentCapability as ManifestCapability
from runtime.execution.sandbox import ExecutionContext
from runtime.orchestration.contracts import AgentManifest


class ExploreAgent(BaseAgent):
    """Agent for exploring and navigating codebase."""

    @property
    def agent_id(self) -> str:
        return "explore"

    @property
    def capabilities(self) -> List[AgentCapability]:
        return [AgentCapability.ANALYSIS]

    @property
    def manifest(self) -> AgentManifest:
        return AgentManifest(
            agent_id=self.agent_id,
            name="Explore Agent",
            version="1.0.0",
            description="Explores codebase structure and dependencies",
            capabilities=[
                ManifestCapability(
                    name="codebase_exploration",
                    description="Navigate and explore code",
                    input_schema="explore_input.json",
                    output_schema="explore_output.json",
                    estimated_tokens_in=200,
                    estimated_tokens_out=500,
                    average_duration_ms=2000,
                ),
            ],
            supported_execution_modes={"sequential"},
            max_concurrent_tasks=3,
            tags={"explore", "navigation", "discovery"},
        )

    async def execute(
        self,
        context: ExecutionContext,
        input_data: Dict[str, Any],
    ) -> Result[AgentResult, Exception]:
        """Execute exploration task."""
        start_time = time.monotonic()

        try:
            task = input_data.get("task", "find_symbol")
            query = input_data.get("query", "")

            if task == "find_symbol":
                output = await self._find_symbol(query)
            elif task == "explore_dependencies":
                output = self._explore_dependencies(query)
            else:
                output = {"message": f"Explore task: {task}"}

            duration_ms = int((time.monotonic() - start_time) * 1000)

            result = self._create_result(
                success=True,
                output=output,
                tokens_used=100,
                duration_ms=duration_ms,
            )

            self._record_execution(True, duration_ms, result.tokens_used)
            return Result.ok(result)

        except Exception as e:
            duration_ms = int((time.monotonic() - start_time) * 1000)
            self._record_execution(False, duration_ms, 0)
            return Result.err(e)

    async def _find_symbol(self, query: str) -> Dict[str, Any]:
        """Find symbols matching query."""
        # Query memory for symbols
        memory_result = await self._get_context_from_memory(query, limit=10)

        return {
            "query": query,
            "matches": len(memory_result),
            "symbols": [
                {
                    "name": m.get("content", {}).get("name", "unknown"),
                    "type": m.get("content", {}).get("symbol_type", "unknown"),
                }
                for m in memory_result[:5]
            ],
        }

    def _explore_dependencies(self, module: str) -> Dict[str, Any]:
        """Explore module dependencies."""
        return {
            "module": module,
            "dependencies": [],
            "dependents": [],
            "suggested_exploration": [
                f"Check imports in {module}",
                "Look for circular dependencies",
                "Identify external libraries",
            ],
        }
