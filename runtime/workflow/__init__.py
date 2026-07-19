"""
runtime/workflow/
System 28 — Durable Workflow Engine

Fault-tolerant, checkpointed, human-gate-aware long-running workflow
orchestration. The top-level autonomous loop harness for the 31-System Mesh.
"""

from runtime.workflow.engine import (
    DurableWorkflowEngine,
    WorkflowStats,
)
from runtime.workflow.model import (
    BackoffStrategy,
    FailureAction,
    StepResult,
    StepType,
    WorkflowDefinition,
    WorkflowInstance,
    WorkflowInstanceState,
    WorkflowStep,
)
from runtime.workflow.checkpoint import Checkpoint, CheckpointManager
from runtime.workflow.close import ClosePhase, CloseReport
from runtime.workflow.executor import StepExecutor, SystemAdapter
from runtime.workflow.gate import (
    ApprovalGate,
    GateStatus,
    HumanApprovalGate,
)
from runtime.workflow.recovery import RecoveryResult, WorkflowRecovery
from runtime.workflow.registry import WorkflowRegistry

__all__ = [
    "DurableWorkflowEngine",
    "WorkflowStats",
    "BackoffStrategy",
    "FailureAction",
    "StepResult",
    "StepType",
    "WorkflowDefinition",
    "WorkflowInstance",
    "WorkflowInstanceState",
    "WorkflowStep",
    "Checkpoint",
    "CheckpointManager",
    "ClosePhase",
    "CloseReport",
    "StepExecutor",
    "SystemAdapter",
    "ApprovalGate",
    "GateStatus",
    "HumanApprovalGate",
    "RecoveryResult",
    "WorkflowRecovery",
    "WorkflowRegistry",
]

__version__ = "28.0.0"
__system_id__ = 28
