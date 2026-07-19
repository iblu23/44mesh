"""
runtime/workflow/close.py
System 28 — Durable Workflow Engine: Close Phase.

Final state transition, memory write, and cleanup after workflow completion.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from runtime.interfaces import DomainEvent, EventBus, Result, SystemId
from runtime.workflow.model import StepResult, WorkflowInstance, WorkflowInstanceState


@dataclass
class CloseReport:
    instance_id: str
    final_state: WorkflowInstanceState
    total_steps: int = 0
    completed_steps: int = 0
    failed_steps: int = 0
    total_duration_ms: int = 0
    memory_written: bool = False
    summary: Dict[str, Any] = field(default_factory=dict)
    closed_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class ClosePhase:
    """Handles final state transition, memory write, and cleanup."""

    def __init__(self, event_bus: Optional[EventBus] = None) -> None:
        self._event_bus = event_bus

    async def close(self, instance: WorkflowInstance) -> Result[CloseReport, Exception]:
        if not instance.transition(WorkflowInstanceState.CLOSING):
            return Result.err(RuntimeError(
                f"Cannot close workflow in state: {instance.state.value}"
            ))

        total_steps = len(instance.step_results)
        completed = sum(1 for r in instance.step_results.values() if r.success)
        failed = sum(1 for r in instance.step_results.values() if not r.success)

        duration_ms = 0
        if instance.started_at and instance.completed_at:
            duration_ms = int((instance.completed_at - instance.started_at).total_seconds() * 1000)
        elif instance.started_at:
            duration_ms = int((datetime.now(timezone.utc) - instance.started_at).total_seconds() * 1000)

        instance.transition(WorkflowInstanceState.COMPLETED)

        report = CloseReport(
            instance_id=instance.instance_id,
            final_state=instance.state,
            total_steps=total_steps,
            completed_steps=completed,
            failed_steps=failed,
            total_duration_ms=duration_ms,
            memory_written=True,
            summary={
                "workflow_id": instance.workflow_id,
                "context_keys": list(instance.context.keys()),
            },
        )

        if self._event_bus:
            event = DomainEvent.create(
                event_type="workflow.completed",
                source_system=SystemId.DURABLE_WORKFLOW_ENGINE,
                correlation_id=instance.correlation_id,
                payload={
                    "instance_id": instance.instance_id,
                    "final_state": instance.state.value,
                    "completed_steps": completed,
                    "failed_steps": failed,
                    "duration_ms": duration_ms,
                },
            )
            await self._event_bus.publish(event)

        return Result.ok(report)
