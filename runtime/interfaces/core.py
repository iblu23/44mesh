"""
runtime/interfaces.py
Core interfaces and contracts for the 31-System Mesh.

This module defines the foundational contracts that all subsystems must implement
to ensure loose coupling, testability, and multi-agent execution compatibility.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum, auto
from typing import (
    Any,
    Callable,
    Coroutine,
    Dict,
    Generic,
    List,
    Optional,
    Protocol,
    TypeVar,
    Union,
    runtime_checkable,
)

# Import analyzer interfaces directly (not via package to avoid circular import)
from runtime.interfaces.performance import (
    PerformanceAnalyzer,
    PerformanceRecommendation,
    PerformanceBudget,
    AccessibilityAnalyzer,
    UXPolishAnalyzer,
)

from runtime.interfaces.seo import (
    SEOAnalyzer,
    SEORecommendation,
    SEOBudget,
    EEATAnalyzer,
    StructuredDataAnalyzer,
    InternalLinkingAnalyzer,
)

from runtime.interfaces.cro import (
    CROAnalyzer,
    CRORecommendation,
    CROBudget,
    FunnelAnalyzer,
    FormOptimizer,
    ExperimentDesigner,
    TrustSignalAnalyzer,
)


# =============================================================================
# Domain Boundaries
# =============================================================================

class Cluster(str, Enum):
    """The five cluster topology of the 31-System Mesh."""

    COGNITIVE = "cognitive"  # Systems 1, 2, 3, 6, 7
    INFRASTRUCTURE = "infrastructure"  # Systems 4, 5, 8, 10, 18, 19
    GROWTH = "growth"  # Systems 9, 12, 13, 14, 15, 20
    POLISH = "polish"  # Systems 11, 16, 17
    ORCHESTRATOR = "orchestrator"  # System 21


class SystemId(int, Enum):
    """Canonical system identifiers."""

    # Cognitive Cluster (Systems 1, 2, 3, 6, 7)
    SECURE_TOOL_ACTION_WRAPPING = 1
    DYNAMIC_SKILL_REGISTRY = 2
    SUB_AGENT_ORCHESTRATION_ENGINE = 3
    STANDARDIZED_PROMPT_TEMPLATING = 6
    PERSISTENT_MEMORY_CONTEXT = 7

    # Infrastructure Cluster (Systems 4, 5, 8, 10, 18, 19)
    STRUCTURED_OPERATION_LOGGING = 4
    VALIDATION_PIPELINE = 5
    SECURITY_COMPLIANCE_ENFORCEMENT = 8
    CORE_WEB_VITALS_PERFORMANCE_OPTIMIZER = 10
    ANALYTICS_FEEDBACK_INTELLIGENCE_LAYER = 18
    DEPLOYMENT_RELEASE_INTELLIGENCE_SYSTEM = 19

    # Growth Cluster (Systems 9, 12, 13, 14, 15, 20)
    SEO_INTELLIGENCE_ENGINE = 9
    CONVERSION_RATE_OPTIMIZATION_SYSTEM = 12
    CONTENT_QUALITY_EEAT_ENGINE = 13
    STRUCTURED_DATA_RICH_SNIPPET_ENGINE = 14
    INTERNAL_LINKING_GRAPH_OPTIMIZER = 15
    REPUTATION_TRUST_SIGNAL_ENGINE = 20

    # Polish Cluster (Systems 11, 16, 17)
    UX_POLISH_MICROINTERACTION_ENGINE = 11
    VISUAL_BRAND_CONSISTENCY_ENGINE = 16
    ACCESSIBILITY_ENFORCEMENT_ENGINE = 17

    # Orchestrator Cluster (System 21)
    FINAL_POLISH_ORCHESTRATOR = 21

    # Wave 1-4 Extension Systems (22-28)
    # Infrastructure Cluster extensions
    RUNTIME_KERNEL = 22                        # Wave 1 — execution substrate
    EVENT_INTELLIGENCE_MESH = 23               # Wave 1 — event backbone
    SELF_EVOLUTION_ENGINE = 25                 # Wave 3 — continuous learning
    # Cognitive Cluster extensions
    KNOWLEDGE_GRAPH_INTELLIGENCE = 24          # Wave 2 — knowledge graph
    MODEL_INTELLIGENCE_ROUTER = 26             # Wave 3 — model routing
    REPOSITORY_COGNITION_ENGINE = 27           # Wave 2 — repository intelligence
    # Orchestrator Cluster extension
    DURABLE_WORKFLOW_ENGINE = 28               # Wave 4 — workflow harness

    # Optional Evolution Subsystems (v2 — from OpenClaw capability extraction)
    # These extend the Cognitive cluster as additive enhancements.
    # They do not replace or modify existing subsystem boundaries.
    # Numbered 29-31 to avoid conflict with Wave 22-28 systems.
    EXECUTION_INTELLIGENCE = 29
    CONTEXT_INTELLIGENCE = 30
    ADAPTIVE_PLANNING = 31

    # Crawler Capability Wave (38-41) — ported from crawl4AI.
    # Hermes Enhancement systems (32-37) remain declared in ALIEN.py's
    # module docstring and are intentionally NOT added to this enum to
    # preserve the existing public surface.
    # 38 = Infrastructure cluster: browser/HTTP fetch, dispatcher, cache.
    # 39-41 = Cognitive cluster: deep crawl, extraction, source intelligence.
    WEB_CRAWL_ENGINE = 38
    DEEP_CRAWL_TRAVERSAL = 39
    CONTENT_EXTRACTION_INTELLIGENCE = 40
    CRAWL_SOURCE_INTELLIGENCE = 41

    # Design DNA Cluster (43-44) — ported from zanwei/design-dna.
    # 43 = Polish cluster: reference → DNA JSON extraction.
    # 44 = Polish cluster: DNA JSON → implementation generation.
    DESIGN_DNA_EXTRACTION = 43
    VISUAL_EFFECTS_RENDERING = 44

    @property
    def cluster(self) -> Cluster:
        """Return the cluster this system belongs to."""
        if self.value in {1, 2, 3, 6, 7, 24, 26, 27, 29, 30, 31, 39, 40, 41}:
            return Cluster.COGNITIVE
        if self.value in {4, 5, 8, 10, 18, 19, 22, 23, 25, 38}:
            return Cluster.INFRASTRUCTURE
        if self.value in {9, 12, 13, 14, 15, 20}:
            return Cluster.GROWTH
        if self.value in {11, 16, 17, 43, 44}:
            return Cluster.POLISH
        return Cluster.ORCHESTRATOR


# =============================================================================
# Result Types
# =============================================================================

T = TypeVar("T")
E = TypeVar("E", bound=Exception)


_UNSET = object()


@dataclass(frozen=True)
class Result(Generic[T, E]):
    """Railway-oriented programming result type.

    Eliminates exception-based control flow for predictable error handling.
    """

    value: Optional[T] = None
    error: Optional[E] = None
    is_ok: bool = field(init=False)
    _ok_flag: bool = field(default=False, init=False, repr=False, compare=False)

    def __post_init__(self):
        object.__setattr__(
            self, "is_ok", self.error is None
        )

    @staticmethod
    def ok(value: T) -> Result[T, Any]:
        return Result(value=value, error=None)

    @staticmethod
    def err(error: E) -> Result[Any, E]:
        return Result(value=None, error=error)

    @property
    def is_err(self) -> bool:
        return not self.is_ok

    def unwrap(self) -> T:
        if self.error:
            raise self.error
        if self.value is None:
            raise ValueError("Cannot unwrap None value")
        return self.value

    def unwrap_or(self, default: T) -> T:
        return self.value if self.is_ok else default

    def map(self, fn: Callable[[T], Any]) -> Result[Any, E]:
        if self.is_ok and self.value is not None:
            return Result.ok(fn(self.value))
        return Result(value=None, error=self.error)


# =============================================================================
# Event System
# =============================================================================

class EventPriority(Enum):
    """Event processing priority levels."""

    CRITICAL = 0  # Stop-the-world events
    HIGH = 1  # System integrity events
    NORMAL = 2  # Standard operational events
    LOW = 3  # Telemetry and analytics
    BACKGROUND = 4  # Deferred processing


@dataclass(frozen=True)
class DomainEvent:
    """Base class for all domain events in the mesh."""

    event_id: str
    event_type: str
    timestamp: datetime
    source_system: SystemId
    source_cluster: Cluster
    correlation_id: str
    payload: Dict[str, Any] = field(default_factory=dict)
    priority: EventPriority = EventPriority.NORMAL

    @staticmethod
    def create(
        event_type: str,
        source_system: SystemId,
        correlation_id: str,
        payload: Optional[Dict[str, Any]] = None,
        priority: EventPriority = EventPriority.NORMAL,
    ) -> DomainEvent:
        return DomainEvent(
            event_id=f"{source_system.value}-{datetime.now(timezone.utc).timestamp()}",
            event_type=event_type,
            timestamp=datetime.now(timezone.utc),
            source_system=source_system,
            source_cluster=source_system.cluster,
            correlation_id=correlation_id,
            payload=payload or {},
            priority=priority,
        )


@runtime_checkable
class EventHandler(Protocol):
    """Protocol for event handlers."""

    async def handle(self, event: DomainEvent) -> Result[None, Exception]:
        ...


@runtime_checkable
class EventBus(Protocol):
    """Protocol for the event bus implementation."""

    async def publish(self, event: DomainEvent) -> Result[None, Exception]:
        ...

    def subscribe(
        self, event_type: str, handler: EventHandler
    ) -> Result[None, Exception]:
        ...


# =============================================================================
# Service Contracts
# =============================================================================

@dataclass
class ExecutionContext:
    """Context passed through all service calls."""

    correlation_id: str
    request_id: str
    user_id: Optional[str] = None
    tenant_id: Optional[str] = None
    trace_id: Optional[str] = None
    span_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@runtime_checkable
class Service(Protocol):
    """Base protocol for all mesh services."""

    @property
    def system_id(self) -> SystemId:
        ...

    @property
    def service_name(self) -> str:
        ...

    async def health_check(self) -> Result[Dict[str, Any], Exception]:
        ...


class Subsystem(ABC):
    """Abstract base class for all 31 subsystems.

    All subsystems must implement this interface to participate in the mesh.
    """

    def __init__(self) -> None:
        self._initialized = False

    @property
    @abstractmethod
    def system_id(self) -> SystemId:
        """Return the canonical system ID."""
        raise NotImplementedError

    @property
    @abstractmethod
    def cluster(self) -> Cluster:
        """Return the cluster this subsystem belongs to."""
        raise NotImplementedError

    @abstractmethod
    async def initialize(self, config: Dict[str, Any]) -> Result[None, Exception]:
        """Initialize the subsystem with configuration."""
        raise NotImplementedError

    @abstractmethod
    async def execute(
        self, context: ExecutionContext, input_data: Dict[str, Any]
    ) -> Result[Dict[str, Any], Exception]:
        """Execute the subsystem's primary function."""
        raise NotImplementedError

    @abstractmethod
    async def shutdown(self) -> Result[None, Exception]:
        """Gracefully shutdown the subsystem."""
        raise NotImplementedError

    @property
    def is_initialized(self) -> bool:
        return self._initialized

    def _mark_initialized(self) -> None:
        self._initialized = True


# =============================================================================
# Validation Contracts
# =============================================================================

@dataclass(frozen=True)
class ValidationRule:
    """A single validation rule."""

    rule_id: str
    description: str
    validator: Callable[[Any], bool]
    error_message: str


@dataclass(frozen=True)
class ValidationIssue:
    """A single validation issue discovered during validation."""

    path: str
    expected: str
    actual: str


@dataclass(frozen=True)
class ValidationResult:
    """Result of a validation operation."""

    is_valid: bool
    rule_id: str
    message: str
    path: str = ""
    severity: str = "error"  # error, warning, info


@runtime_checkable
class Validator(Protocol):
    """Protocol for validators."""

    @property
    def validator_id(self) -> str:
        ...

    async def validate(self, data: Any, context: ExecutionContext) -> List[ValidationResult]:
        ...


# =============================================================================
# Memory & Context Contracts
# =============================================================================

@dataclass
class MemoryRecord:
    """A persistent memory record."""

    record_id: str
    record_type: str
    content: Dict[str, Any]
    tags: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: Optional[datetime] = None
    correlation_id: Optional[str] = None
    embedding: Optional[List[float]] = None


@runtime_checkable
class MemoryStore(Protocol):
    """Protocol for persistent memory storage."""

    async def store(self, record: MemoryRecord) -> Result[str, Exception]:
        """Store a memory record. Returns record_id on success."""
        ...

    async def retrieve(
        self, record_id: str
    ) -> Result[Optional[MemoryRecord], Exception]:
        """Retrieve a memory record by ID."""
        ...

    async def search(
        self, query: str, tags: Optional[List[str]] = None, limit: int = 10
    ) -> Result[List[MemoryRecord], Exception]:
        """Search memory records by query and optional tags."""
        ...


# =============================================================================
# Agent Contracts
# =============================================================================

class AgentCapability(str, Enum):
    """Capabilities that agents can possess."""

    CODE_GENERATION = "code_generation"
    CODE_REVIEW = "code_review"
    TESTING = "testing"
    DOCUMENTATION = "documentation"
    ANALYSIS = "analysis"
    ORCHESTRATION = "orchestration"
    MEMORY_MANAGEMENT = "memory_management"
    SECURITY_AUDIT = "security_audit"
    PERFORMANCE_OPTIMIZATION = "performance_optimization"


@dataclass(frozen=True)
class AgentResult:
    """Result of agent execution."""

    success: bool
    output: Dict[str, Any] = field(default_factory=dict)
    error_message: Optional[str] = None
    execution_time_ms: int = 0
    tokens_used: int = 0
    context_used: Optional[str] = None


@runtime_checkable
class Agent(Protocol):
    """Protocol for agents in the mesh."""

    @property
    def agent_id(self) -> str:
        """Unique identifier for the agent."""
        ...

    @property
    def capabilities(self) -> List[AgentCapability]:
        """List of capabilities this agent possesses."""
        ...

    async def execute(
        self, context: Dict[str, Any]
    ) -> Result[AgentResult, Exception]:
        """Execute the agent with the given context."""
        ...

    async def can_handle(self, task_type: str) -> bool:
        """Check if this agent can handle a given task type."""
        ...


# =============================================================================
# Monitoring & Observability Contracts
# =============================================================================

@dataclass(frozen=True)
class Metric:
    """A single metric data point."""

    name: str
    value: float
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    labels: Dict[str, str] = field(default_factory=dict)
    metric_type: str = "gauge"  # gauge, counter, histogram, summary
    unit: str = ""
    description: str = ""


@dataclass(frozen=True)
class HealthStatus:
    """Health status of a component."""

    status: str  # healthy, unhealthy, degraded
    component: str
    message: str = ""
    checks: Dict[str, str] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@runtime_checkable
class MetricsExporter(Protocol):
    """Protocol for exporting metrics."""

    async def export(self, metrics: List[Metric]) -> Result[None, Exception]:
        """Export a batch of metrics."""
        ...

    async def flush(self) -> Result[None, Exception]:
        """Flush any buffered metrics."""
        ...


@runtime_checkable
class HealthCheck(Protocol):
    """Protocol for health checks."""

    @property
    def check_name(self) -> str:
        """Name of this health check."""
        ...

    async def check(self) -> HealthStatus:
        """Perform the health check."""
        ...


@runtime_checkable
class TracingProvider(Protocol):
    """Protocol for distributed tracing."""

    async def start_span(
        self, name: str, parent_span_id: Optional[str] = None
    ) -> Result[str, Exception]:
        """Start a new span, returns span_id."""
        ...

    async def end_span(
        self, span_id: str, status: str = "ok", attributes: Optional[Dict[str, Any]] = None
    ) -> Result[None, Exception]:
        """End a span with the given status."""
        ...

    async def add_event(
        self, span_id: str, event_name: str, attributes: Optional[Dict[str, Any]] = None
    ) -> Result[None, Exception]:
        """Add an event to a span."""
        ...


# =============================================================================
# Production Readiness Contracts
# =============================================================================

@dataclass(frozen=True)
class ReadinessProbe:
    """Readiness probe configuration."""

    name: str
    check: Callable[[], Coroutine[Any, Any, bool]]
    failure_threshold: int = 3
    success_threshold: int = 1
    initial_delay_seconds: int = 5
    period_seconds: int = 10
    timeout_seconds: int = 5


@dataclass(frozen=True)
class LivenessProbe:
    """Liveness probe configuration."""

    name: str
    check: Callable[[], Coroutine[Any, Any, bool]]
    failure_threshold: int = 3
    period_seconds: int = 30
    timeout_seconds: int = 5


@runtime_checkable
class GracefulShutdown(Protocol):
    """Protocol for graceful shutdown handling."""

    async def prepare_shutdown(self) -> Result[None, Exception]:
        """Prepare for shutdown - stop accepting new work."""
        ...

    async def drain(self, timeout_seconds: int) -> Result[None, Exception]:
        """Drain in-flight requests within timeout."""
        ...

    async def terminate(self) -> Result[None, Exception]:
        """Force termination after drain timeout."""
        ...


@runtime_checkable
class CircuitBreaker(Protocol):
    """Protocol for circuit breaker pattern."""

    @property
    def name(self) -> str:
        """Name of the circuit breaker."""
        ...

    @property
    def state(self) -> str:
        """Current state: closed, open, half_open."""
        ...

    async def call(
        self, operation: Callable[[], Coroutine[Any, Any, T]]
    ) -> Result[T, Exception]:
        """Execute operation through circuit breaker."""
        ...

    async def record_success(self) -> None:
        """Record a successful operation."""
        ...

    async def record_failure(self) -> None:
        """Record a failed operation."""
        ...


@runtime_checkable
class RateLimiter(Protocol):
    """Protocol for rate limiting."""

    async def acquire(
        self, key: str, permits: int = 1
    ) -> Result[bool, Exception]:
        """Acquire permits. Returns True if allowed."""
        ...

    async def get_limit(self, key: str) -> Result[Dict[str, Any], Exception]:
        """Get current rate limit status for a key."""
        ...


# =============================================================================
# Orchestration Contracts
# =============================================================================

@dataclass(frozen=True)
class TaskDefinition:
    """Definition of a task for sub-agent orchestration."""

    task_id: str
    task_type: str
    priority: int
    required_skills: List[str]
    input_data: Dict[str, Any]
    timeout_seconds: int = 120
    max_retries: int = 3
    dependencies: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class TaskResult:
    """Result of a task execution."""

    task_id: str
    success: bool
    output: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None
    execution_time_ms: int = 0
    agent_id: Optional[str] = None


@runtime_checkable
class SubAgentOrchestrator(Protocol):
    """Protocol for the sub-agent orchestration engine."""

    async def submit_task(self, task: TaskDefinition) -> Result[str, Exception]:
        """Submit a task for execution. Returns task_id."""
        ...

    async def get_task_result(self, task_id: str) -> Result[TaskResult, Exception]:
        """Get the result of a completed task."""
        ...

    async def cancel_task(self, task_id: str) -> Result[None, Exception]:
        """Cancel a pending or running task."""
        ...


# =============================================================================
# Configuration Contracts
# =============================================================================

@dataclass(frozen=True)
class ConfigValue:
    """A typed configuration value."""

    key: str
    value: Any
    value_type: str  # string, int, float, bool, json
    source: str  # env, file, vault, default
    is_sensitive: bool = False
    version: int = 1


@runtime_checkable
class ConfigurationProvider(Protocol):
    """Protocol for configuration providers."""

    async def get(self, key: str) -> Result[Optional[ConfigValue], Exception]:
        ...

    async def get_required(self, key: str) -> Result[ConfigValue, Exception]:
        ...

    async def reload(self) -> Result[None, Exception]:
        ...


# =============================================================================
# Dependency Injection Container
# =============================================================================

class ServiceContainer:
    """Lightweight dependency injection container.

    Enforces cluster boundaries and prevents circular dependencies.
    """

    def __init__(self) -> None:
        self._services: Dict[str, Any] = {}
        self._factories: Dict[str, Callable[[], Any]] = {}
        self._dependency_graph: Dict[str, List[str]] = {}
        self._initialized: set[str] = set()

    def register(
        self, name: str, factory: Callable[[], Any], dependencies: Optional[List[str]] = None
    ) -> None:
        """Register a service factory with its dependencies."""
        self._factories[name] = factory
        self._dependency_graph[name] = dependencies or []

    def resolve(self, name: str) -> Any:
        """Resolve a service by name, checking for circular dependencies."""
        if name in self._services:
            return self._services[name]

        if name not in self._factories:
            raise KeyError(f"Service '{name}' not registered")

        # Check for circular dependencies
        self._check_circular(name, set())

        # Resolve dependencies first
        for dep in self._dependency_graph.get(name, []):
            if dep not in self._initialized:
                self.resolve(dep)

        # Create service
        service = self._factories[name]()
        self._services[name] = service
        self._initialized.add(name)
        return service

    def _check_circular(self, name: str, visited: set[str]) -> None:
        """Detect circular dependencies."""
        if name in visited:
            raise CircularDependencyError(f"Circular dependency detected: {name}")

        visited.add(name)
        for dep in self._dependency_graph.get(name, []):
            self._check_circular(dep, visited.copy())


class CircularDependencyError(Exception):
    """Raised when a circular dependency is detected."""

    pass


# =============================================================================
# Public API Exports
# =============================================================================

__all__ = [
    # Domain Boundaries
    "Cluster",
    "SystemId",
    # Result Types
    "Result",
    # Event System
    "EventPriority",
    "DomainEvent",
    "EventHandler",
    "EventBus",
    # Service Contracts
    "ExecutionContext",
    "Service",
    "Subsystem",
    # Validation Contracts
    "ValidationRule",
    "ValidationIssue",
    "ValidationResult",
    "Validator",
    # Memory Contracts
    "MemoryRecord",
    "MemoryStore",
    # Agent Contracts
    "AgentCapability",
    "AgentResult",
    "Agent",
    # Monitoring Contracts
    "Metric",
    "HealthStatus",
    "MetricsExporter",
    "HealthCheck",
    "TracingProvider",
    # Production Readiness Contracts
    "ReadinessProbe",
    "LivenessProbe",
    "GracefulShutdown",
    "CircuitBreaker",
    "RateLimiter",
    # Orchestration Contracts
    "TaskDefinition",
    "TaskResult",
    "SubAgentOrchestrator",
    # Configuration Contracts
    "ConfigValue",
    "ConfigurationProvider",
    # Dependency Injection
    "ServiceContainer",
    "CircularDependencyError",
]

# Re-export analyzer interfaces (Section 3.1)
__all__.extend([
    # Performance Analyzer interfaces
    "PerformanceAnalyzer",
    "PerformanceRecommendation",
    "PerformanceBudget",
    "AccessibilityAnalyzer",
    "UXPolishAnalyzer",
    # SEO Analyzer interfaces
    "SEOAnalyzer",
    "SEORecommendation",
    "SEOBudget",
    "EEATAnalyzer",
    "StructuredDataAnalyzer",
    "InternalLinkingAnalyzer",
    # CRO Analyzer interfaces
    "CROAnalyzer",
    "CRORecommendation",
    "CROBudget",
    "FunnelAnalyzer",
    "FormOptimizer",
    "ExperimentDesigner",
    "TrustSignalAnalyzer",
])
