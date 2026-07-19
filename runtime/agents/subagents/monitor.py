"""
runtime/agents/subagents/monitor.py
Monitor agent for system monitoring.

Capabilities:
- Health monitoring
- Metrics collection
- Alerting
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

from runtime.agents.base import AgentConfig, BaseAgent
from runtime.interfaces import AgentCapability, AgentResult, Result
from runtime.orchestration.contracts import AgentCapability as ManifestCapability
from runtime.execution.sandbox import ExecutionContext
from runtime.orchestration.contracts import AgentManifest


class MonitorAgent(BaseAgent):
    """Agent for system monitoring and health checks."""

    @property
    def agent_id(self) -> str:
        return "monitor"

    @property
    def capabilities(self) -> List[AgentCapability]:
        return [AgentCapability.ANALYSIS]

    @property
    def manifest(self) -> AgentManifest:
        return AgentManifest(
            agent_id=self.agent_id,
            name="Monitor Agent",
            version="1.0.0",
            description="Monitors system health and performance",
            capabilities=[
                ManifestCapability(
                    name="health_check",
                    description="Check system health",
                    input_schema="monitor_input.json",
                    output_schema="monitor_output.json",
                    estimated_tokens_in=100,
                    estimated_tokens_out=400,
                    average_duration_ms=1000,
                ),
            ],
            supported_execution_modes={"sequential"},
            max_concurrent_tasks=5,
            tags={"monitor", "health", "metrics"},
        )

    async def execute(
        self,
        context: ExecutionContext,
        input_data: Dict[str, Any],
    ) -> Result[AgentResult, Exception]:
        """Execute monitoring task."""
        start_time = time.monotonic()

        try:
            task = input_data.get("task", "health_check")
            component = input_data.get("component", "system")

            if task == "health_check":
                output = self._health_check(component)
            elif task == "metrics":
                output = self._collect_metrics(component)
            else:
                output = {"message": f"Monitor task: {task}"}

            duration_ms = int((time.monotonic() - start_time) * 1000)

            result = self._create_result(
                success=True,
                output=output,
                tokens_used=50,
                duration_ms=duration_ms,
            )

            self._record_execution(True, duration_ms, result.tokens_used)
            return Result.ok(result)

        except Exception as e:
            duration_ms = int((time.monotonic() - start_time) * 1000)
            self._record_execution(False, duration_ms, 0)
            return Result.err(e)

    def _health_check(self, component: str) -> Dict[str, Any]:
        """Check health of component."""
        checks = {
            "status": "healthy",
            "component": component,
            "checks": {
                "memory": "ok",
                "cpu": "ok",
                "disk": "ok",
            },
            "last_check": time.time(),
        }

        # Simulate potential issues
        if component == "memory":
            checks["checks"]["memory"] = "warning"
            checks["status"] = "degraded"

        return checks

    def _collect_metrics(self, component: str) -> Dict[str, Any]:
        """Collect metrics for component."""
        return {
            "component": component,
            "metrics": {
                "response_time_ms": 50,
                "throughput_rps": 100,
                "error_rate": 0.001,
                "cpu_percent": 45,
                "memory_mb": 512,
            },
            "timestamp": time.time(),
        }
