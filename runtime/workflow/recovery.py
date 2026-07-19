"""
runtime/workflow/recovery.py
System 28 — Durable Workflow Engine: Recovery.

Failure detection and replay from last checkpoint.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import List, Optional

from runtime.interfaces import Result
from runtime.workflow.checkpoint import Checkpoint, CheckpointManager
from runtime.workflow.model import (
    FailureAction,
    StepResult,
    WorkflowInstance,
    WorkflowInstanceState,
)


@dataclass
class RecoveryResult:
    instance_id: str
    recovered: bool
    restored_from_checkpoint: Optional[str] = None
    skipped_steps: List[str] = field(default_factory=list)
    error: Optional[str] = None


class WorkflowRecovery:
    """Detects failures and replays from the last checkpoint."""

    def __init__(self, checkpoint_manager: CheckpointManager) -> None:
        self._checkpoints = checkpoint_manager

    def detect_failure(self, instance: WorkflowInstance) -> bool:
        return instance.state in {WorkflowInstanceState.FAILED, WorkflowInstanceState.TIMED_OUT}

    def recover(self, instance: WorkflowInstance) -> Result[RecoveryResult, Exception]:
        checkpoint = self._checkpoints.get_latest_checkpoint(instance.instance_id)
        if not checkpoint:
            return Result.ok(RecoveryResult(
                instance_id=instance.instance_id,
                recovered=False,
                error="No checkpoint available for recovery",
            ))

        restore_result = self._checkpoints.restore_from_checkpoint(instance, checkpoint)
        if restore_result.is_err:
            return Result.err(restore_result.error)

        instance.transition(WorkflowInstanceState.RUNNING)

        return Result.ok(RecoveryResult(
            instance_id=instance.instance_id,
            recovered=True,
            restored_from_checkpoint=checkpoint.checkpoint_id,
            skipped_steps=list(instance.step_results.keys()),
        ))

    def should_retry(self, step_result: StepResult, max_retries: int) -> bool:
        return not step_result.success and step_result.retry_count < max_retries

    def compute_backoff(
        self,
        retry_count: int,
        strategy: str = "exponential",
        base_delay_seconds: int = 1,
    ) -> float:
        if strategy == "fixed":
            return float(base_delay_seconds)
        elif strategy == "linear":
            return float(base_delay_seconds * (retry_count + 1))
        else:
            return float(base_delay_seconds * (2 ** retry_count))
