"""Orchestrator subsystem lazy imports."""

from typing import Any


def load_orchestrator_modules() -> dict[str, Any]:
    """Load orchestrator subsystem modules. Returns dict of loaded symbols."""
    result: dict[str, Any] = {}

    # Final Polish Orchestrator
    try:
        from orchestrator.polish.conductor import (
            FinalPolishOrchestrator,
            CrossEngineRefiner,
            FinalPolishScore,
        )
        result["_FinalPolishOrchestrator"] = FinalPolishOrchestrator
        result["_CrossEngineRefiner"] = CrossEngineRefiner
        result["_FinalPolishScore"] = FinalPolishScore
        result["_ORCHESTRATOR_POLISH_AVAILABLE"] = True
    except Exception:
        result["_ORCHESTRATOR_POLISH_AVAILABLE"] = False

    # Durable Workflow Engine
    try:
        from runtime.workflow import (
            DurableWorkflowEngine,
            WorkflowDefinition,
            WorkflowStep,
            StepType,
            FailureAction,
            BackoffStrategy,
            SystemAdapter,
            WorkflowInstanceState,
        )
        result["_DurableWorkflowEngine"] = DurableWorkflowEngine
        result["_WorkflowDefinition"] = WorkflowDefinition
        result["_WorkflowStep"] = WorkflowStep
        result["_StepType"] = StepType
        result["_FailureAction"] = FailureAction
        result["_BackoffStrategy"] = BackoffStrategy
        result["_SystemAdapter"] = SystemAdapter
        result["_WorkflowInstanceState"] = WorkflowInstanceState
        result["_WORKFLOW_ENGINE_AVAILABLE"] = True
    except Exception:
        result["_WORKFLOW_ENGINE_AVAILABLE"] = False

    return result


__all__ = ["load_orchestrator_modules"]