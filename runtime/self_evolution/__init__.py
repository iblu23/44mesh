"""
runtime/self_evolution/
System 25 — Self-Evolution Engine

Aggregates learning signals, ranks agents, optimizes workflows and skills,
and issues actionable improvement recommendations. Never self-modifies
system code directly.
"""

from runtime.self_evolution.engine import (
    EvolutionStats,
    SelfEvolutionEngine,
)
from runtime.self_evolution.signal_store import (
    LearningSignal,
    LearningSignalStore,
    SignalType,
    SubjectType,
    Trend,
)
from runtime.self_evolution.agent_ranker import (
    AgentCapabilityProfile,
    AgentRanker,
    RankedAgent,
    TaskConstraints,
)
from runtime.self_evolution.action import (
    EvolutionAction,
    EvolutionActionType,
    ImpactEstimate,
)
from runtime.self_evolution.aggregator import (
    AggregatedSignal,
    SignalAggregator,
)
from runtime.self_evolution.optimizer import (
    EvolutionWorkflowOptimizer,
    RoutingOptimizer,
    SkillOptimizer,
    SkillRegressionReport,
    WorkflowAnalysis,
)

__all__ = [
    "SelfEvolutionEngine",
    "EvolutionStats",
    "LearningSignal",
    "LearningSignalStore",
    "SignalType",
    "SubjectType",
    "Trend",
    "AgentCapabilityProfile",
    "AgentRanker",
    "RankedAgent",
    "TaskConstraints",
    "EvolutionAction",
    "EvolutionActionType",
    "ImpactEstimate",
    "AggregatedSignal",
    "SignalAggregator",
    "EvolutionWorkflowOptimizer",
    "RoutingOptimizer",
    "SkillOptimizer",
    "SkillRegressionReport",
    "WorkflowAnalysis",
]

__version__ = "25.0.0"
__system_id__ = 25
