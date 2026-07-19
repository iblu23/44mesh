"""
runtime/workflow/executor.py
System 28 — Durable Workflow Engine: Step Executor.

Routes each workflow step type to the appropriate system handler
via the SystemAdapter registry.
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Optional

from runtime.interfaces import Result
from runtime.workflow.model import StepResult, StepType, WorkflowStep


@dataclass
class SystemAdapter:
    """Adapter wrapping a system for execution by the workflow engine."""
    system_name: str
    handler: Callable[[Dict[str, Any]], Any]


class StepExecutor:
    """Routes step types to registered system adapters."""

    def __init__(self) -> None:
        self._adapters: Dict[StepType, SystemAdapter] = {}
        self._default_adapter: Optional[SystemAdapter] = None

    def register(self, step_type: StepType, adapter: SystemAdapter) -> None:
        self._adapters[step_type] = adapter

    def set_default(self, adapter: SystemAdapter) -> None:
        self._default_adapter = adapter

    async def execute_step(
        self,
        step: WorkflowStep,
        context: Dict[str, Any],
    ) -> Result[StepResult, Exception]:
        adapter = self._adapters.get(step.step_type, self._default_adapter)
        if not adapter:
            return Result.err(RuntimeError(
                f"No adapter registered for step type: {step.step_type.value}"
            ))

        start_ns = time.monotonic_ns()
        try:
            result = await asyncio.wait_for(
                self._invoke_handler(adapter.handler, context),
                timeout=step.timeout_seconds,
            )
            duration_ms = (time.monotonic_ns() - start_ns) // 1_000_000

            if isinstance(result, dict):
                success = result.get("success", True)
                output = result.get("output", result)
                error = result.get("error")
            elif isinstance(result, Result):
                if result.is_err:
                    return Result.ok(StepResult(
                        step_id=step.step_id,
                        success=False,
                        error=str(result.error),
                        duration_ms=duration_ms,
                    ))
                success = True
                output = result.value if isinstance(result.value, dict) else {"value": result.value}
                error = None
            else:
                success = True
                output = {"value": result}
                error = None

            return Result.ok(StepResult(
                step_id=step.step_id,
                success=success,
                output=output,
                error=error,
                duration_ms=duration_ms,
            ))

        except asyncio.TimeoutError:
            duration_ms = (time.monotonic_ns() - start_ns) // 1_000_000
            return Result.ok(StepResult(
                step_id=step.step_id,
                success=False,
                error=f"Step timed out after {step.timeout_seconds}s",
                error_code="TIMEOUT" if False else None,
                duration_ms=duration_ms,
            ))
        except Exception as exc:
            duration_ms = (time.monotonic_ns() - start_ns) // 1_000_000
            return Result.ok(StepResult(
                step_id=step.step_id,
                success=False,
                error=str(exc),
                duration_ms=duration_ms,
            ))

    async def _invoke_handler(self, handler: Callable, context: Dict[str, Any]) -> Any:
        if asyncio.iscoroutinefunction(handler):
            return await handler(context)
        return handler(context)
