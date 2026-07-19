"""
runtime/workflow/checkpoint.py
System 28 — Durable Workflow Engine: Checkpoint Manager.

Serialize/restore workflow state via EventStore (System 23).
Checkpoints are appended as workflow.checkpoint.created events.
"""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from runtime.interfaces import DomainEvent, EventBus, Result, SystemId
from runtime.workflow.model import WorkflowInstance


@dataclass
class Checkpoint:
    checkpoint_id: str
    instance_id: str
    step_index: int
    state: str
    context: Dict[str, Any] = field(default_factory=dict)
    step_results: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    correlation_id: str = ""


class CheckpointManager:
    """Manages workflow checkpoints via EventStore persistence."""

    def __init__(self, event_bus: Optional[EventBus] = None) -> None:
        self._event_bus = event_bus
        self._checkpoints: Dict[str, List[Checkpoint]] = {}

    async def save_checkpoint(self, instance: WorkflowInstance) -> Result[Checkpoint, Exception]:
        checkpoint = Checkpoint(
            checkpoint_id=str(uuid.uuid4()),
            instance_id=instance.instance_id,
            step_index=instance.current_step_index,
            state=instance.state.value,
            context=dict(instance.context),
            step_results={
                sid: {"success": r.success, "output": r.output, "error": r.error}
                for sid, r in instance.step_results.items()
            },
            correlation_id=instance.correlation_id,
        )

        self._checkpoints.setdefault(instance.instance_id, []).append(checkpoint)

        if self._event_bus:
            event = DomainEvent.create(
                event_type="workflow.checkpoint.created",
                source_system=SystemId.DURABLE_WORKFLOW_ENGINE,
                correlation_id=instance.correlation_id,
                payload={
                    "checkpoint_id": checkpoint.checkpoint_id,
                    "instance_id": instance.instance_id,
                    "step_index": checkpoint.step_index,
                    "state": checkpoint.state,
                },
            )
            await self._event_bus.publish(event)

        return Result.ok(checkpoint)

    def get_latest_checkpoint(self, instance_id: str) -> Optional[Checkpoint]:
        checkpoints = self._checkpoints.get(instance_id, [])
        return checkpoints[-1] if checkpoints else None

    def get_all_checkpoints(self, instance_id: str) -> List[Checkpoint]:
        return list(self._checkpoints.get(instance_id, []))

    def restore_from_checkpoint(
        self,
        instance: WorkflowInstance,
        checkpoint: Checkpoint,
    ) -> Result[None, Exception]:
        instance.current_step_index = checkpoint.step_index
        instance.context = dict(checkpoint.context)
        return Result.ok(None)

    def clear(self, instance_id: Optional[str] = None) -> None:
        if instance_id:
            self._checkpoints.pop(instance_id, None)
        else:
            self._checkpoints.clear()
