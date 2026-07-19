"""
runtime/orchestration/contracts.py
Agent contracts and routing decision models.

Defines the canonical interfaces for agent coordination, task contracts,
and routing decisions. Ensures type safety across the orchestration layer.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum, auto
from typing import Any, Dict, List, Optional, Set, Tuple

from runtime.interfaces import Result


# =============================================================================
# Execution Modes
# =============================================================================

class ExecutionMode(str, Enum):
    """Execution modes for tasks."""

    SEQUENTIAL = "sequential"  # Execute one at a time
    PARALLEL = "parallel"  # Execute concurrently with others
    EXCLUSIVE = "exclusive"  # Requires exclusive resources
    DEFERRED = "deferred"  # Execute when resources available
    CRITICAL = "critical"  # Must succeed, no partial failure allowed


# =============================================================================
# Agent Capabilities
# =============================================================================

@dataclass(frozen=True)
class AgentCapability:
    """A single capability an agent can provide."""

    name: str
    description: str
    input_schema: str  # JSON Schema reference
    output_schema: str  # JSON Schema reference
    estimated_tokens_in: int  # Estimated input tokens
    estimated_tokens_out: int  # Estimated output tokens
    average_duration_ms: int  # Average execution time
    success_rate: float = 0.95  # Historical success rate


@dataclass(frozen=True)
class AgentManifest:
    """Agent manifest describing an agent's capabilities and contracts."""

    agent_id: str
    name: str
    version: str
    description: str
    capabilities: List[AgentCapability]
    supported_execution_modes: Set[ExecutionMode]
    max_concurrent_tasks: int = 4
    priority: int = 0  # Higher = more preferred
    tags: Set[str] = field(default_factory=set)
    dependencies: List[str] = field(default_factory=list)  # Other agent IDs

    def get_capability(self, name: str) -> Optional[AgentCapability]:
        """Get a capability by name."""
        for cap in self.capabilities:
            if cap.name == name:
                return cap
        return None


# =============================================================================
# Task Contracts
# =============================================================================

@dataclass(frozen=True)
class TaskRequirement:
    """A requirement for task execution."""

    requirement_type: str  # capability, resource, permission
    name: str
    min_version: Optional[str] = None
    optional: bool = False


@dataclass(frozen=True)
class TaskContract:
    """Contract for a decomposed task."""

    task_id: str
    parent_task_id: Optional[str] = None
    description: str = ""
    required_capabilities: List[str] = field(default_factory=list)
    requirements: List[TaskRequirement] = field(default_factory=list)
    execution_mode: ExecutionMode = ExecutionMode.PARALLEL
    estimated_tokens: int = 0
    timeout_seconds: int = 120
    max_retries: int = 3
    dependencies: List[str] = field(default_factory=list)  # Task IDs
    input_data: Dict[str, Any] = field(default_factory=dict)
    priority: int = 0

    def add_dependency(self, task_id: str) -> "TaskContract":
        """Add a task dependency."""
        return TaskContract(
            task_id=self.task_id,
            parent_task_id=self.parent_task_id,
            description=self.description,
            required_capabilities=self.required_capabilities,
            requirements=self.requirements,
            execution_mode=self.execution_mode,
            estimated_tokens=self.estimated_tokens,
            timeout_seconds=self.timeout_seconds,
            max_retries=self.max_retries,
            dependencies=self.dependencies + [task_id],
            input_data=self.input_data,
            priority=self.priority,
        )


# =============================================================================
# Agent Contracts
# =============================================================================

@dataclass(frozen=True)
class RetryPolicy:
    """Retry policy for agent execution."""

    max_retries: int = 3
    backoff_delays: List[float] = field(default_factory=lambda: [1.0, 2.0, 4.0])
    retry_on: List[str] = field(default_factory=lambda: ["timeout", "transient_error"])
    circuit_breaker_threshold: int = 5
    circuit_breaker_reset_seconds: float = 30.0


@dataclass(frozen=True)
class AgentContract:
    """Contract for agent execution."""

    agent_id: str
    manifest: AgentManifest
    retry_policy: RetryPolicy = field(default_factory=RetryPolicy)
    preconditions: List[str] = field(default_factory=list)
    postconditions: List[str] = field(default_factory=list)
    timeout_seconds: int = 120
    idempotent: bool = False
    parallelizable: bool = True
    exclusive_resources: List[str] = field(default_factory=list)
    failure_modes: List[str] = field(default_factory=list)


# =============================================================================
# Routing Decisions
# =============================================================================

@dataclass(frozen=True)
class RoutingScore:
    """Score components for routing decision."""

    capability_match: float = 0.0  # 0-1, how well capabilities match
    skill_match: float = 0.0  # 0-1, semantic skill similarity
    cost_efficiency: float = 0.0  # 0-1, tokens per output efficiency
    reliability: float = 0.0  # 0-1, historical success rate
    availability: float = 0.0  # 0-1, current load factor
    latency: float = 0.0  # 0-1, inverse of expected latency
    priority_bonus: float = 0.0  # 0-1, agent priority adjustment

    @property
    def total_score(self) -> float:
        """Calculate weighted total score."""
        weights = {
            "capability_match": 0.25,
            "skill_match": 0.20,
            "cost_efficiency": 0.15,
            "reliability": 0.15,
            "availability": 0.10,
            "latency": 0.10,
            "priority_bonus": 0.05,
        }

        return sum(
            getattr(self, k) * v
            for k, v in weights.items()
        )


@dataclass(frozen=True)
class RoutingDecision:
    """Decision produced by the routing engine."""

    task_id: str
    selected_agent_id: str
    selected_capability: str
    score: RoutingScore
    alternatives: List[Tuple[str, RoutingScore]]  # agent_id, score
    reasoning: str
    estimated_tokens: int
    estimated_duration_ms: int
    confidence: float  # 0-1
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    @property
    def is_confident(self) -> bool:
        """Check if decision meets confidence threshold."""
        return self.confidence >= 0.7


# =============================================================================
# Task Decomposition
# =============================================================================

@dataclass(frozen=True)
class DecomposedTask:
    """A task that has been decomposed into subtasks."""

    original_task_id: str
    original_description: str
    subtasks: List[TaskContract]
    decomposition_strategy: str
    estimated_total_tokens: int
    parallelizable_subtasks: int
    sequential_subtasks: int

    @property
    def max_parallelism(self) -> int:
        """Calculate maximum parallel execution depth."""
        # Build dependency graph and find longest path
        deps: Dict[str, Set[str]] = {}
        for task in self.subtasks:
            deps[task.task_id] = set(task.dependencies)

        # Topological sort level calculation
        levels: Dict[str, int] = {}
        visited: Set[str] = set()

        def get_level(task_id: str) -> int:
            if task_id in levels:
                return levels[task_id]
            if task_id in visited:
                return 0  # Cycle detected, break it
            visited.add(task_id)

            task_deps = deps.get(task_id, set())
            if not task_deps:
                levels[task_id] = 0
            else:
                levels[task_id] = max(get_level(d) for d in task_deps) + 1
            return levels[task_id]

        for task in self.subtasks:
            get_level(task.task_id)

        # Group by level
        level_groups: Dict[int, List[str]] = {}
        for task_id, level in levels.items():
            level_groups.setdefault(level, []).append(task_id)

        return max(len(tasks) for tasks in level_groups.values()) if level_groups else 1


# =============================================================================
# Execution Results
# =============================================================================

@dataclass(frozen=True)
class AgentExecutionResult:
    """Result from a single agent execution."""

    agent_id: str
    task_id: str
    success: bool
    output: Dict[str, Any] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)
    tokens_consumed: int = 0
    execution_time_ms: int = 0
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: Dict[str, Any] = field(default_factory=dict)

    @staticmethod
    def success(
        agent_id: str,
        task_id: str,
        output: Dict[str, Any],
        **kwargs,
    ) -> "AgentExecutionResult":
        """Create a success result."""
        return AgentExecutionResult(
            agent_id=agent_id,
            task_id=task_id,
            success=True,
            output=output,
            **kwargs,
        )

    @staticmethod
    def failure(
        agent_id: str,
        task_id: str,
        errors: List[str],
        **kwargs,
    ) -> "AgentExecutionResult":
        """Create a failure result."""
        return AgentExecutionResult(
            agent_id=agent_id,
            task_id=task_id,
            success=False,
            errors=errors,
            **kwargs,
        )


@dataclass(frozen=True)
class OrchestrationResult:
    """Final result from orchestration."""

    original_task_id: str
    success: bool
    agent_results: List[AgentExecutionResult]
    aggregated_output: Dict[str, Any]
    total_tokens_consumed: int
    total_execution_time_ms: int
    parallelism_achieved: int
    conflicts_detected: int
    conflicts_resolved: int
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    trace_id: str = ""
