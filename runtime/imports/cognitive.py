"""Cognitive subsystem lazy imports."""

from __future__ import annotations

from typing import Any


def load_cognitive_modules() -> dict[str, Any]:
    """Load cognitive subsystem modules. Returns dict of loaded symbols."""
    result: dict[str, Any] = {}

    # Skill evolution
    try:
        from runtime.evolution.skills import SkillEvolutionTracker
        result["_SkillEvolutionTrackerImpl"] = SkillEvolutionTracker
    except Exception:
        result["_SkillEvolutionTrackerImpl"] = None

    try:
        from runtime.phase4.bootstrap import create_phase4_runtime
        result["_create_phase4_runtime"] = create_phase4_runtime
    except Exception:
        result["_create_phase4_runtime"] = None

    # Knowledge Graph
    try:
        from runtime.knowledge import (
            KnowledgeGraphIntelligence,
            GraphEntity,
            GraphRelation,
            EntityType,
            RelationType,
            RelationClass,
            Provenance,
            GraphSchema,
        )
        from runtime.interfaces import SystemId
        result["_KnowledgeGraphIntelligence"] = KnowledgeGraphIntelligence
        result["_GraphEntity"] = GraphEntity
        result["_GraphRelation"] = GraphRelation
        result["_EntityType"] = EntityType
        result["_RelationType"] = RelationType
        result["_RelationClass"] = RelationClass
        result["_GraphProvenance"] = Provenance
        result["_GraphSchema"] = GraphSchema
        result["_SystemIdKG"] = SystemId
        result["_KNOWLEDGE_GRAPH_AVAILABLE"] = True
    except Exception:
        result["_KNOWLEDGE_GRAPH_AVAILABLE"] = False

    # Self Evolution
    try:
        from runtime.self_evolution import (
            SelfEvolutionEngine,
            SignalType,
            SubjectType,
        )
        from runtime.interfaces import SystemId
        result["_SelfEvolutionEngine"] = SelfEvolutionEngine
        result["_SignalType"] = SignalType
        result["_SubjectType"] = SubjectType
        result["_SystemIdEvo"] = SystemId
        result["_SELF_EVOLUTION_AVAILABLE"] = True
    except Exception:
        result["_SELF_EVOLUTION_AVAILABLE"] = False

    # Model Router
    try:
        from runtime.model_router import (
            ModelIntelligenceRouter,
            TaskRequest,
            TaskConstraints,
            ModelCapabilityProfile,
            RoutingBudget,
        )
        result["_ModelIntelligenceRouter"] = ModelIntelligenceRouter
        result["_RouterTaskRequest"] = TaskRequest
        result["_RouterTaskConstraints"] = TaskConstraints
        result["_ModelCapabilityProfile"] = ModelCapabilityProfile
        result["_RoutingBudget"] = RoutingBudget
        result["_MODEL_ROUTER_AVAILABLE"] = True
    except Exception:
        result["_MODEL_ROUTER_AVAILABLE"] = False

    # Repo Cognition
    try:
        from runtime.cognition import (
            RepoCognitionEngine,
            CognitiveSnapshot,
            ArchitectureHealthScore,
        )
        result["_RepoCognitionEngine"] = RepoCognitionEngine
        result["_CognitiveSnapshot"] = CognitiveSnapshot
        result["_ArchitectureHealthScore"] = ArchitectureHealthScore
        result["_REPO_COGNITION_AVAILABLE"] = True
    except Exception:
        result["_REPO_COGNITION_AVAILABLE"] = False

    # Execution Intelligence (hooks, tool repair, tool planner, cancel)
    try:
        from runtime.execution.hooks import (
            HookRegistry,
            BeforeToolCallContext,
            BeforeToolCallResult,
            AfterToolCallContext,
            AfterToolCallResult,
            ShouldStopAfterTurnContext,
            PrepareNextTurnContext,
        )
        from runtime.execution.tool_repair import (
            ToolCallRepair,
            parse_plain_text_tool_call_blocks,
            promote_plain_text_tool_calls,
        )
        from runtime.execution.tool_planner import (
            ToolPlanner,
            ToolDescriptor,
            ToolAvailabilityContext,
        )
        from runtime.execution.cancel import (
            CancellationToken,
            TaskCancelledError,
        )
        result["_HookRegistry"] = HookRegistry
        result["_BeforeToolCallContext"] = BeforeToolCallContext
        result["_BeforeToolCallResult"] = BeforeToolCallResult
        result["_AfterToolCallContext"] = AfterToolCallContext
        result["_AfterToolCallResult"] = AfterToolCallResult
        result["_ShouldStopAfterTurnContext"] = ShouldStopAfterTurnContext
        result["_PrepareNextTurnContext"] = PrepareNextTurnContext
        result["_ToolCallRepair"] = ToolCallRepair
        result["_parse_plain_text_tool_calls"] = parse_plain_text_tool_call_blocks
        result["_promote_plain_text_tool_calls"] = promote_plain_text_tool_calls
        result["_ToolPlanner"] = ToolPlanner
        result["_ToolDescriptor"] = ToolDescriptor
        result["_ToolAvailabilityContext"] = ToolAvailabilityContext
        result["_CancellationToken"] = CancellationToken
        result["_TaskCancelledError"] = TaskCancelledError
        result["_EXECUTION_INTELLIGENCE_AVAILABLE"] = True
    except Exception:
        result["_EXECUTION_INTELLIGENCE_AVAILABLE"] = False

    # Adaptive Planning
    try:
        from runtime.collaboration.steering import SteeringQueue
        result["_SteeringQueue"] = SteeringQueue
        result["_ADAPTIVE_PLANNING_AVAILABLE"] = True
    except Exception:
        result["_ADAPTIVE_PLANNING_AVAILABLE"] = False

    return result


__all__ = ["load_cognitive_modules"]