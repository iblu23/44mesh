"""
runtime/interfaces/__init__.py
Unified interface exports for all ALIEN subsystem analyzers.

Provides standardized abstract base classes for:
- Performance (Web Vitals, Accessibility, UX Polish)
- SEO (E-E-A-T, Structured Data, Internal Linking)
- CRO (Funnel Analysis, Form Optimization, A/B Testing)
Plus re-exports core mesh contracts from runtime.interfaces.core
"""

# Core mesh contracts from runtime.interfaces.core (the module)
from .core import (
    # Domain Boundaries
    Cluster,
    SystemId,
    # Result Types
    Result,
    # Event System
    EventPriority,
    DomainEvent,
    EventHandler,
    EventBus,
    # Service Contracts
    ExecutionContext,
    Service,
    Subsystem,
    # Validation Contracts
    ValidationRule,
    ValidationIssue,
    ValidationResult,
    Validator,
    # Memory Contracts
    MemoryRecord,
    MemoryStore,
    # Agent Contracts
    AgentCapability,
    AgentResult,
    Agent,
    # Monitoring Contracts
    Metric,
    HealthStatus,
    MetricsExporter,
    HealthCheck,
    TracingProvider,
    # Production Readiness Contracts
    ReadinessProbe,
    LivenessProbe,
    GracefulShutdown,
    CircuitBreaker,
    RateLimiter,
    # Orchestration Contracts
    TaskDefinition,
    TaskResult,
    SubAgentOrchestrator,
    # Configuration Contracts
    ConfigValue,
    ConfigurationProvider,
    # Dependency Injection
    ServiceContainer,
    CircularDependencyError,
)

# Performance Analyzer interfaces (Subsystems 10, 11, 16, 17)
from .performance import (
    PerformanceAnalyzer,
    PerformanceRecommendation,
    PerformanceBudget,
    AccessibilityAnalyzer,
    UXPolishAnalyzer,
)

# SEO Analyzer interfaces (Subsystems 9, 13, 14, 15)
from .seo import (
    SEOAnalyzer,
    SEORecommendation,
    SEOBudget,
    EEATAnalyzer,
    StructuredDataAnalyzer,
    InternalLinkingAnalyzer,
)

# CRO Analyzer interfaces (Subsystems 12, 20)
from .cro import (
    CROAnalyzer,
    CRORecommendation,
    CROBudget,
    FunnelAnalyzer,
    FormOptimizer,
    ExperimentDesigner,
    TrustSignalAnalyzer,
)

__all__ = [
    # Core mesh contracts
    "Cluster",
    "SystemId",
    "Result",
    "EventPriority",
    "DomainEvent",
    "EventHandler",
    "EventBus",
    "ExecutionContext",
    "Service",
    "Subsystem",
    "ValidationRule",
    "ValidationIssue",
    "ValidationResult",
    "Validator",
    "MemoryRecord",
    "MemoryStore",
    "AgentCapability",
    "AgentResult",
    "Agent",
    "Metric",
    "HealthStatus",
    "MetricsExporter",
    "HealthCheck",
    "TracingProvider",
    "ReadinessProbe",
    "LivenessProbe",
    "GracefulShutdown",
    "CircuitBreaker",
    "RateLimiter",
    "TaskDefinition",
    "TaskResult",
    "SubAgentOrchestrator",
    "ConfigValue",
    "ConfigurationProvider",
    "ServiceContainer",
    "CircularDependencyError",
    
    # Performance analyzer interfaces
    "PerformanceAnalyzer",
    "PerformanceRecommendation", 
    "PerformanceBudget",
    "AccessibilityAnalyzer",
    "UXPolishAnalyzer",
    
    # SEO analyzer interfaces
    "SEOAnalyzer",
    "SEORecommendation",
    "SEOBudget",
    "EEATAnalyzer",
    "StructuredDataAnalyzer",
    "InternalLinkingAnalyzer",
    
    # CRO analyzer interfaces
    "CROAnalyzer",
    "CRORecommendation",
    "CROBudget",
    "FunnelAnalyzer",
    "FormOptimizer",
    "ExperimentDesigner",
    "TrustSignalAnalyzer",
]