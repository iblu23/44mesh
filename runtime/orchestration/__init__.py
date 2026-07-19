"""
runtime/orchestration/
Intelligent Task Decomposition and Agent Coordination for the 31-System Mesh

Provides:
- Task analysis and decomposition into subtasks
- Intelligent agent routing based on skills and dependencies
- Parallel execution with DAG-based dependency management
- Result aggregation and synthesis
- Conflict detection and resolution
- Dynamic skill discovery and agent selection
- Execution traceability and observability

Design Goals:
- Minimize token consumption through intelligent batching
- Maximize parallelization through dependency-aware scheduling
- Prevent duplicate work through task deduplication
- Support nested sub-agents for recursive decomposition
- Maintain full execution traceability

Architecture:
- Router: Matches tasks to optimal agents
- Planner: Creates execution DAGs
- Scheduler: Executes DAGs with parallelization
- Aggregator: Combines and synthesizes results
- ConflictResolver: Handles divergent outputs
"""

from runtime.orchestration.aggregator import (
    AggregationStrategy,
    ResultAggregator,
    ResultSynthesis,
)
from runtime.orchestration.conflict import (
    ConflictDetector,
    ConflictResolutionStrategy,
    ConflictResolver,
    TaskConflict,
)
from runtime.orchestration.contracts import (
    AgentCapability,
    AgentContract,
    AgentManifest,
    ExecutionMode,
    RoutingDecision,
    TaskContract,
)
from runtime.orchestration.planner import (
    DependencyGraph,
    ExecutionDAG,
    ExecutionNode,
    TaskPlanner,
)
from runtime.orchestration.router import (
    AgentRegistry,
    CostModel,
    RoutingEngine,
    RoutingScore,
    SkillMatcher,
)
from runtime.orchestration.scheduler import (
    ExecutionResult,
    ExecutionTrace,
    ParallelScheduler,
    SchedulerConfig,
    TaskExecutor,
)
from runtime.orchestration.skills import (
    DiscoveredSkill,
    SkillDiscovery,
    SkillRegistry,
)
from runtime.orchestration.tool_bridge import (
    ToolBridge,
    get_tool_bridge,
    register_common_tools,
)

__all__ = [
    # Contracts
    "AgentContract",
    "AgentManifest",
    "AgentCapability",
    "TaskContract",
    "RoutingDecision",
    "ExecutionMode",
    # Router
    "RoutingEngine",
    "AgentRegistry",
    "SkillMatcher",
    "RoutingScore",
    "CostModel",
    # Planner
    "TaskPlanner",
    "ExecutionDAG",
    "ExecutionNode",
    "DependencyGraph",
    # Scheduler
    "ParallelScheduler",
    "SchedulerConfig",
    "TaskExecutor",
    "ExecutionResult",
    "ExecutionTrace",
    # Aggregator
    "ResultAggregator",
    "AggregationStrategy",
    "ResultSynthesis",
    # Conflict Resolution
    "ConflictResolver",
    "ConflictDetector",
    "TaskConflict",
    "ConflictResolutionStrategy",
    # Skills
    "SkillRegistry",
    "SkillDiscovery",
    "DiscoveredSkill",
    # HacxGPT — ToolBridge (Systems 3, 29)
    "ToolBridge",
    "get_tool_bridge",
    "register_common_tools",
]

__version__ = "2026.07.13"
