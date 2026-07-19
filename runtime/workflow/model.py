"""
runtime/workflow/model.py
System 28 — Durable Workflow Engine: Data Models.

Workflow definitions, step types, and instance state machine.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Any, Dict, List, Optional, Set


class StepType(str, Enum):
    GOAL_INTAKE = "goal_intake"
    MODEL_SELECT = "model_select"
    AGENT_DISPATCH = "agent_dispatch"
    VALIDATE = "validate"
    HUMAN_GATE = "human_gate"
    MEMORY_WRITE = "memory_write"
    GRAPH_UPDATE = "graph_update"
    DEPLOY = "deploy"
    CLOSE = "close"


class FailureAction(str, Enum):
    RETRY = "retry"
    ROLLBACK_TO = "rollback_to"
    ABORT = "abort"
    ESCALATE = "escalate"


class BackoffStrategy(str, Enum):
    FIXED = "fixed"
    LINEAR = "linear"
    EXPONENTIAL = "exponential"


class WorkflowInstanceState(str, Enum):
    CREATED = "created"
    RUNNING = "running"
    SUSPENDED = "suspended"
    CHECKPOINT_SAVED = "checkpoint_saved"
    ROLLING_BACK = "rolling_back"
    ROLLED_BACK = "rolled_back"
    CLOSING = "closing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    TIMED_OUT = "timed_out"


_VALID_TRANSITIONS: Dict[WorkflowInstanceState, set] = {
    WorkflowInstanceState.CREATED: {WorkflowInstanceState.RUNNING, WorkflowInstanceState.CANCELLED},
    WorkflowInstanceState.RUNNING: {
        WorkflowInstanceState.SUSPENDED,
        WorkflowInstanceState.CHECKPOINT_SAVED,
        WorkflowInstanceState.ROLLING_BACK,
        WorkflowInstanceState.CLOSING,
        WorkflowInstanceState.FAILED,
        WorkflowInstanceState.TIMED_OUT,
        WorkflowInstanceState.CANCELLED,
    },
    WorkflowInstanceState.SUSPENDED: {WorkflowInstanceState.RUNNING, WorkflowInstanceState.TIMED_OUT, WorkflowInstanceState.CANCELLED},
    WorkflowInstanceState.CHECKPOINT_SAVED: {WorkflowInstanceState.RUNNING, WorkflowInstanceState.ROLLING_BACK},
    WorkflowInstanceState.ROLLING_BACK: {WorkflowInstanceState.ROLLED_BACK},
    WorkflowInstanceState.ROLLED_BACK: {WorkflowInstanceState.CLOSING},
    WorkflowInstanceState.CLOSING: {WorkflowInstanceState.COMPLETED},
    WorkflowInstanceState.COMPLETED: set(),
    WorkflowInstanceState.FAILED: {WorkflowInstanceState.CLOSING},
    WorkflowInstanceState.CANCELLED: set(),
    WorkflowInstanceState.TIMED_OUT: {WorkflowInstanceState.CLOSING},
}


@dataclass
class WorkflowStep:
    step_id: str
    step_type: StepType
    name: str
    depends_on: List[str] = field(default_factory=list)
    input_mapping: Dict[str, str] = field(default_factory=dict)
    timeout_seconds: int = 300
    max_retries: int = 3
    retry_backoff: BackoffStrategy = BackoffStrategy.EXPONENTIAL
    on_failure: FailureAction = FailureAction.RETRY
    rollback_to_step: Optional[str] = None
    requires_approval: bool = False
    approval_timeout_hours: int = 48
    config: Dict[str, Any] = field(default_factory=dict)


@dataclass
class WorkflowDefinition:
    workflow_id: str
    name: str
    description: str
    version: int = 1
    steps: List[WorkflowStep] = field(default_factory=list)
    global_timeout_hours: int = 72
    checkpoint_every_n_steps: int = 1
    owner_system: int = 21
    tags: Set[str] = field(default_factory=set)

    @staticmethod
    def create(
        name: str,
        description: str,
        steps: List[WorkflowStep],
        owner_system: int = 21,
        **kwargs: Any,
    ) -> "WorkflowDefinition":
        return WorkflowDefinition(
            workflow_id=str(uuid.uuid4()),
            name=name,
            description=description,
            steps=steps,
            owner_system=owner_system,
            **kwargs,
        )


@dataclass
class StepResult:
    step_id: str
    success: bool
    output: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None
    duration_ms: int = 0
    retry_count: int = 0


@dataclass
class WorkflowInstance:
    instance_id: str
    workflow_id: str
    state: WorkflowInstanceState = WorkflowInstanceState.CREATED
    current_step_index: int = 0
    step_results: Dict[str, StepResult] = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    suspended_at: Optional[datetime] = None
    suspended_reason: Optional[str] = None
    checkpoint_position: int = 0
    context: Dict[str, Any] = field(default_factory=dict)
    correlation_id: str = ""

    @staticmethod
    def create(workflow_id: str, correlation_id: str = "") -> "WorkflowInstance":
        return WorkflowInstance(
            instance_id=str(uuid.uuid4()),
            workflow_id=workflow_id,
            correlation_id=correlation_id,
        )

    def transition(self, new_state: WorkflowInstanceState) -> bool:
        allowed = _VALID_TRANSITIONS.get(self.state, set())
        if new_state not in allowed:
            return False
        now = datetime.now(timezone.utc)
        self.state = new_state
        if new_state == WorkflowInstanceState.RUNNING and self.started_at is None:
            self.started_at = now
        if new_state in {WorkflowInstanceState.COMPLETED, WorkflowInstanceState.FAILED,
                         WorkflowInstanceState.CANCELLED, WorkflowInstanceState.TIMED_OUT}:
            self.completed_at = now
        if new_state == WorkflowInstanceState.SUSPENDED:
            self.suspended_at = now
        return True

    @property
    def is_terminal(self) -> bool:
        return self.state in {
            WorkflowInstanceState.COMPLETED,
            WorkflowInstanceState.FAILED,
            WorkflowInstanceState.CANCELLED,
            WorkflowInstanceState.TIMED_OUT,
        }
