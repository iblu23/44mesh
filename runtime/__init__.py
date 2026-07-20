"""
runtime/
31-System Mesh Runtime Architecture

Foundational runtime layer implementing:
- Interface contracts for all subsystems
- Domain boundaries and cluster separation
- Dependency graph with circular dependency prevention
- Service boundaries and ownership
- Event system with cluster isolation
- Configuration management with hierarchical resolution

This module is the contract layer that all higher-level systems must conform to.
"""

from runtime.configuration import (
    ALL_CONFIG_SCHEMAS,
    COGNITIVE_CLUSTER_SCHEMA,
    ConfigSchema,
    ConfigValue,
    ConfigurationValidator,
    EnvironmentConfigProvider,
    FileConfigProvider,
    GROWTH_CLUSTER_SCHEMA,
    HierarchicalConfigProvider,
    INFRASTRUCTURE_CLUSTER_SCHEMA,
    LLM_CLUSTER_SCHEMA,
    POLISH_CLUSTER_SCHEMA,
    SECURITY_CLUSTER_SCHEMA,
    get_config_provider,
    set_config_provider,
)
from runtime.dependency_graph import (
    SERVICE_BOUNDARIES,
    DependencyEdge,
    ServiceBoundary,
    SystemDependencyGraph,
    get_service_boundary,
    get_services_by_cluster,
)
from runtime.events import (
    EVENT_SCHEMAS,
    AsyncEventBus,
    ClusterIsolatedEventBus,
    EventSchema,
    EventValidator,
    SystemEventTypes,
    create_orchestration_event,
    create_tool_event,
    create_validation_event,
)
from runtime.interfaces import (
    Cluster,
    CircularDependencyError,
    ConfigValue,
    ConfigurationProvider,
    DomainEvent,
    EventBus,
    EventHandler,
    EventPriority,
    ExecutionContext,
    MemoryRecord,
    MemoryStore,
    Result,
    Service,
    ServiceContainer,
    SubAgentOrchestrator,
    Subsystem,
    SystemId,
    TaskDefinition,
    TaskResult,
    ValidationIssue,
    ValidationResult,
    ValidationRule,
    Validator,
)
from runtime.configuration import (
    load_persona,
    list_personas,
    get_persona_dir,
)
from runtime.orchestration.tool_bridge import (
    ToolBridge,
    get_tool_bridge,
    register_common_tools,
)
from runtime.memory.session_manager import (
    SessionManager,
)
from runtime.deployment.updater import (
    Updater,
)

__all__ = [
    # Interfaces
    "Cluster",
    "SystemId",
    "Result",
    "DomainEvent",
    "EventPriority",
    "EventBus",
    "EventHandler",
    "Service",
    "Subsystem",
    "ExecutionContext",
    "MemoryRecord",
    "MemoryStore",
    "TaskDefinition",
    "TaskResult",
    "ValidationIssue",
    "ValidationResult",
    "ValidationRule",
    "Validator",
    "ConfigurationProvider",
    "ConfigValue",
    "ServiceContainer",
    "CircularDependencyError",
    "SubAgentOrchestrator",
    # Configuration
    "HierarchicalConfigProvider",
    "EnvironmentConfigProvider",
    "FileConfigProvider",
    "ConfigurationValidator",
    "ConfigSchema",
    "ALL_CONFIG_SCHEMAS",
    "COGNITIVE_CLUSTER_SCHEMA",
    "INFRASTRUCTURE_CLUSTER_SCHEMA",
    "GROWTH_CLUSTER_SCHEMA",
    "POLISH_CLUSTER_SCHEMA",
    "SECURITY_CLUSTER_SCHEMA",
    "LLM_CLUSTER_SCHEMA",
    "get_config_provider",
    "set_config_provider",
    # Dependency Graph
    "SystemDependencyGraph",
    "DependencyEdge",
    "ServiceBoundary",
    "SERVICE_BOUNDARIES",
    "get_service_boundary",
    "get_services_by_cluster",
    "ClusterIsolatedEventBus",
    # Events
    "AsyncEventBus",
    "SystemEventTypes",
    "EventSchema",
    "EVENT_SCHEMAS",
    "EventValidator",
    "create_tool_event",
    "create_validation_event",
    "create_orchestration_event",
]

__version__ = "2026.07.13"
__cluster_topology__ = {
    "cognitive": [1, 2, 3, 6, 7, 24, 26, 27, 29, 30, 31, 39, 40, 41],
    "infrastructure": [4, 5, 8, 10, 18, 19, 22, 23, 25, 38],
    "growth": [9, 12, 13, 14, 15, 20],
    "polish": [11, 16, 17],
    "orchestrator": [21, 28],
}
