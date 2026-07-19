"""
runtime/execution/
Secure Execution Infrastructure for the 31-System Mesh

Provides:
- Sandboxed tool execution with namespace isolation
- Fine-grained permission system with RBAC
- Resource limits (CPU, memory, disk, network)
- Comprehensive audit logging with tamper resistance
- Failure recovery and rollback mechanisms
- Concurrent execution with proper isolation

Design for future Rust/WASM migration:
- Core interfaces are protocol-based for easy reimplementation
- Data models are serde-compatible
- Execution model supports plugin architecture
"""

from runtime.execution.audit import (
    AuditEntry,
    AuditLevel,
    AuditLog,
    AuditLogger,
    AuditTrail,
    TamperEvidentLog,
)
from runtime.execution.engine import (
    ExecutionEngine,
    ExecutionEngineConfig,
    ToolExecutionResult,
)
from runtime.execution.permissions import (
    CANONICAL_ROLES,
    Permission,
    PermissionDeniedError,
    PermissionSet,
    Role,
    ScopedPermission,
)
from runtime.execution.recovery import (
    Checkpoint,
    RecoveryManager,
    RecoveryPoint,
    RollbackError,
    RollbackStrategy,
)
from runtime.execution.resources import (
    CpuLimit,
    DiskLimit,
    MemoryLimit,
    NetworkLimit,
    ResourceLimits,
    ResourceMonitor,
    ResourceUsage,
)
from runtime.execution.sandbox import (
    ExecutionContext,
    FileSystemSandbox,
    NetworkSandbox,
    ProcessSandbox,
    Sandbox,
    SandboxConfig,
    SandboxError,
)

__all__ = [
    # Sandbox
    "Sandbox",
    "SandboxConfig",
    "SandboxError",
    "FileSystemSandbox",
    "NetworkSandbox",
    "ProcessSandbox",
    "ExecutionContext",
    # Permissions
    "Permission",
    "PermissionSet",
    "ScopedPermission",
    "Role",
    "PermissionDeniedError",
    "CANONICAL_ROLES",
    # Resources
    "ResourceLimits",
    "ResourceUsage",
    "CpuLimit",
    "MemoryLimit",
    "DiskLimit",
    "NetworkLimit",
    "ResourceMonitor",
    # Audit
    "AuditLevel",
    "AuditEntry",
    "AuditLog",
    "AuditLogger",
    "AuditTrail",
    "TamperEvidentLog",
    # Recovery
    "RecoveryPoint",
    "Checkpoint",
    "RollbackStrategy",
    "RecoveryManager",
    "RollbackError",
    # Engine
    "ExecutionEngine",
    "ExecutionEngineConfig",
    "ToolExecutionResult",
]

__version__ = "2026.06.16"
