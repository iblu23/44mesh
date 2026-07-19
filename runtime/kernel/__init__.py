"""
runtime/kernel/
System 22 — Runtime Kernel

Secure execution substrate for the 31-System Mesh.
Provides the foundational execution layer that all systems route through.

Responsibilities:
- Sandboxed execution via runtime/execution (delegates)
- Execution lifecycle management (PENDING → RUNNING → COMPLETED/FAILED)
- Process supervision with watchdog
- Fine-grained permissions (RBAC + capability model)
- Resource quotas per-system and per-agent
- Tool execution policies (allowlist / denylist)
- Tamper-evident audit trails
- Execution telemetry (latency, throughput, error rates)
"""

from runtime.kernel.kernel import (
    RuntimeKernel,
    KernelConfig,
    KernelState,
    ExecutionRequest,
    ExecutionResponse,
    ExecutionLifecycle,
    LifecycleState,
)
from runtime.kernel.policy import (
    ToolPolicy,
    ToolPolicyRegistry,
    PolicyAction,
    PolicyDecision,
    PolicyRule,
)
from runtime.kernel.supervisor import (
    ProcessSupervisor,
    SupervisionStrategy,
    WatchdogConfig,
    SupervisionEvent,
)
from runtime.kernel.quota import (
    QuotaSpec,
    QuotaRegistry,
    QuotaViolation,
    SystemQuota,
    AgentQuota,
)
from runtime.kernel.telemetry import (
    ExecutionTelemetry,
    TelemetrySink,
    TelemetryRecord,
    KernelMetrics,
)
from runtime.kernel.metrics_export import (
    DashboardMetricsExporter,
    DashboardSnapshot,
    ToolMetrics,
    AgentMetrics,
    SystemMetrics,
    DashboardAlert,
)

__all__ = [
    # Kernel core
    "RuntimeKernel",
    "KernelConfig",
    "KernelState",
    "ExecutionRequest",
    "ExecutionResponse",
    "ExecutionLifecycle",
    "LifecycleState",
    # Policy
    "ToolPolicy",
    "ToolPolicyRegistry",
    "PolicyAction",
    "PolicyDecision",
    "PolicyRule",
    # Supervisor
    "ProcessSupervisor",
    "SupervisionStrategy",
    "WatchdogConfig",
    "SupervisionEvent",
    # Quota
    "QuotaSpec",
    "QuotaRegistry",
    "QuotaViolation",
    "SystemQuota",
    "AgentQuota",
    # Telemetry
    "ExecutionTelemetry",
    "TelemetrySink",
    "TelemetryRecord",
    "KernelMetrics",
    # Dashboard Metrics
    "DashboardMetricsExporter",
    "DashboardSnapshot",
    "ToolMetrics",
    "AgentMetrics",
    "SystemMetrics",
    "DashboardAlert",
]

__version__ = "22.0.0"
__system_id__ = 22
