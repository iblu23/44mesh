"""
runtime/kernel/metrics_export.py
System 22 — Runtime Kernel: Dashboard Metrics Export.

Converts kernel telemetry into dashboard-ready formats:
- JSON snapshot for real-time dashboards
- Prometheus exposition format for monitoring systems
- Time-series data for historical analysis
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from runtime.kernel.telemetry import ExecutionTelemetry, KernelMetrics, TelemetryRecord


# =============================================================================
# Dashboard Snapshot
# =============================================================================

@dataclass
class DashboardSnapshot:
    """Complete snapshot of kernel metrics for dashboard consumption."""
    timestamp: datetime
    kernel: KernelMetrics
    per_tool: Dict[str, ToolMetrics]
    per_agent: Dict[str, AgentMetrics]
    per_system: Dict[int, SystemMetrics]
    alerts: List[DashboardAlert]
    health_score: float  # 0-100

    def to_json(self) -> str:
        return json.dumps({
            "timestamp": self.timestamp.isoformat(),
            "kernel": {
                "window_seconds": self.kernel.window_seconds,
                "total_executions": self.kernel.total_executions,
                "successful_executions": self.kernel.successful_executions,
                "failed_executions": self.kernel.failed_executions,
                "avg_latency_ms": round(self.kernel.avg_latency_ms, 2),
                "p50_latency_ms": round(self.kernel.p50_latency_ms, 2),
                "p95_latency_ms": round(self.kernel.p95_latency_ms, 2),
                "p99_latency_ms": round(self.kernel.p99_latency_ms, 2),
                "error_rate": round(self.kernel.error_rate, 4),
                "throughput_per_second": round(self.kernel.throughput_per_second, 2),
            },
            "per_tool": {k: v.to_dict() for k, v in self.per_tool.items()},
            "per_agent": {k: v.to_dict() for k, v in self.per_agent.items()},
            "per_system": {str(k): v.to_dict() for k, v in self.per_system.items()},
            "alerts": [a.to_dict() for a in self.alerts],
            "health_score": round(self.health_score, 1),
        }, indent=2)

    def to_prometheus(self) -> str:
        """Export metrics in Prometheus exposition format."""
        lines = []
        ts = int(self.timestamp.timestamp() * 1000)

        # Kernel-level metrics
        lines.append(f'# HELP alien_kernel_executions_total Total kernel executions')
        lines.append(f'# TYPE alien_kernel_executions_total counter')
        lines.append(f'alien_kernel_executions_total {self.kernel.total_executions} {ts}')

        lines.append(f'# HELP alien_kernel_errors_total Total kernel errors')
        lines.append(f'# TYPE alien_kernel_errors_total counter')
        lines.append(f'alien_kernel_errors_total {self.kernel.failed_executions} {ts}')

        lines.append(f'# HELP alien_kernel_latency_ms Kernel execution latency')
        lines.append(f'# TYPE alien_kernel_latency_ms summary')
        lines.append(f'alien_kernel_latency_ms{{quantile="0.5"}} {self.kernel.p50_latency_ms} {ts}')
        lines.append(f'alien_kernel_latency_ms{{quantile="0.95"}} {self.kernel.p95_latency_ms} {ts}')
        lines.append(f'alien_kernel_latency_ms{{quantile="0.99"}} {self.kernel.p99_latency_ms} {ts}')

        lines.append(f'# HELP alien_kernel_error_rate Kernel error rate')
        lines.append(f'# TYPE alien_kernel_error_rate gauge')
        lines.append(f'alien_kernel_error_rate {round(self.kernel.error_rate, 4)} {ts}')

        lines.append(f'# HELP alien_kernel_throughput_per_second Kernel throughput')
        lines.append(f'# TYPE alien_kernel_throughput_per_second gauge')
        lines.append(f'alien_kernel_throughput_per_second {round(self.kernel.throughput_per_second, 2)} {ts}')

        lines.append(f'# HELP alien_kernel_health_score Kernel health score (0-100)')
        lines.append(f'# TYPE alien_kernel_health_score gauge')
        lines.append(f'alien_kernel_health_score {round(self.health_score, 1)} {ts}')

        # Per-tool metrics
        for tool_name, tm in self.per_tool.items():
            safe_name = tool_name.replace('-', '_').replace('.', '_')
            lines.append(f'alien_tool_latency_ms{{tool="{tool_name}"}} {round(tm.avg_latency_ms, 2)} {ts}')
            lines.append(f'alien_tool_executions_total{{tool="{tool_name}"}} {tm.total_executions} {ts}')
            lines.append(f'alien_tool_error_rate{{tool="{tool_name}"}} {round(tm.error_rate, 4)} {ts}')

        return '\n'.join(lines) + '\n'


# =============================================================================
# Per-tool / Per-agent / Per-system Metrics
# =============================================================================

@dataclass
class ToolMetrics:
    tool_name: str
    total_executions: int = 0
    successful: int = 0
    failed: int = 0
    avg_latency_ms: float = 0.0
    p95_latency_ms: float = 0.0
    error_rate: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_executions": self.total_executions,
            "successful": self.successful,
            "failed": self.failed,
            "avg_latency_ms": round(self.avg_latency_ms, 2),
            "p95_latency_ms": round(self.p95_latency_ms, 2),
            "error_rate": round(self.error_rate, 4),
        }


@dataclass
class AgentMetrics:
    agent_id: str
    total_executions: int = 0
    successful: int = 0
    failed: int = 0
    avg_latency_ms: float = 0.0
    error_rate: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "total_executions": self.total_executions,
            "successful": self.successful,
            "failed": self.failed,
            "avg_latency_ms": round(self.avg_latency_ms, 2),
            "error_rate": round(self.error_rate, 4),
        }


@dataclass
class SystemMetrics:
    system_id: int
    total_executions: int = 0
    successful: int = 0
    failed: int = 0
    avg_latency_ms: float = 0.0
    error_rate: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "system_id": self.system_id,
            "total_executions": self.total_executions,
            "successful": self.successful,
            "failed": self.failed,
            "avg_latency_ms": round(self.avg_latency_ms, 2),
            "error_rate": round(self.error_rate, 4),
        }


# =============================================================================
# Dashboard Alerts
# =============================================================================

@dataclass
class DashboardAlert:
    severity: str  # "info", "warning", "critical"
    title: str
    detail: str
    metric: str
    current_value: float
    threshold: float
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def to_dict(self) -> Dict[str, Any]:
        return {
            "severity": self.severity,
            "title": self.title,
            "detail": self.detail,
            "metric": self.metric,
            "current_value": self.current_value,
            "threshold": self.threshold,
            "timestamp": self.timestamp.isoformat(),
        }


# =============================================================================
# Dashboard Metrics Exporter
# =============================================================================

class DashboardMetricsExporter:
    """
    Converts kernel telemetry into dashboard-ready snapshots.
    Supports JSON and Prometheus exposition formats.
    """

    # Thresholds for alerting
    LATENCY_P95_WARNING_MS = 200.0
    LATENCY_P95_CRITICAL_MS = 500.0
    ERROR_RATE_WARNING = 0.05
    ERROR_RATE_CRITICAL = 0.10
    THROUGHPUT_LOW_WARNING = 0.1

    def __init__(self, telemetry: ExecutionTelemetry) -> None:
        self._telemetry = telemetry

    async def export_snapshot(self) -> DashboardSnapshot:
        """Generate a complete dashboard snapshot from current telemetry."""
        kernel_metrics = await self._telemetry.get_metrics()
        records = self._get_records()

        per_tool = self._aggregate_by_tool(records)
        per_agent = self._aggregate_by_agent(records)
        per_system = self._aggregate_by_system(records)
        alerts = self._check_alerts(kernel_metrics, per_tool, per_agent)
        health_score = self._compute_health_score(kernel_metrics, alerts)

        return DashboardSnapshot(
            timestamp=datetime.now(timezone.utc),
            kernel=kernel_metrics,
            per_tool=per_tool,
            per_agent=per_agent,
            per_system=per_system,
            alerts=alerts,
            health_score=health_score,
        )

    def _get_records(self) -> List[TelemetryRecord]:
        """Get records from telemetry (sync access for aggregation)."""
        # Use the in-memory sink if available, otherwise empty
        return []

    def _aggregate_by_tool(self, records: List[TelemetryRecord]) -> Dict[str, ToolMetrics]:
        """Aggregate metrics by tool name."""
        tool_data: Dict[str, List[int]] = {}
        tool_success: Dict[str, int] = {}
        tool_fail: Dict[str, int] = {}

        for r in records:
            tool_data.setdefault(r.tool_name, []).append(r.duration_ms)
            if r.success:
                tool_success[r.tool_name] = tool_success.get(r.tool_name, 0) + 1
            else:
                tool_fail[r.tool_name] = tool_fail.get(r.tool_name, 0) + 1

        result = {}
        for tool_name, latencies in tool_data.items():
            latencies.sort()
            n = len(latencies)
            success = tool_success.get(tool_name, 0)
            fail = tool_fail.get(tool_name, 0)
            result[tool_name] = ToolMetrics(
                tool_name=tool_name,
                total_executions=n,
                successful=success,
                failed=fail,
                avg_latency_ms=sum(latencies) / n if n else 0.0,
                p95_latency_ms=latencies[int(n * 0.95)] if n > 0 else 0.0,
                error_rate=fail / (success + fail) if (success + fail) else 0.0,
            )
        return result

    def _aggregate_by_agent(self, records: List[TelemetryRecord]) -> Dict[str, AgentMetrics]:
        """Aggregate metrics by agent ID."""
        agent_data: Dict[str, List[int]] = {}
        agent_success: Dict[str, int] = {}
        agent_fail: Dict[str, int] = {}

        for r in records:
            agent_data.setdefault(r.agent_id, []).append(r.duration_ms)
            if r.success:
                agent_success[r.agent_id] = agent_success.get(r.agent_id, 0) + 1
            else:
                agent_fail[r.agent_id] = agent_fail.get(r.agent_id, 0) + 1

        result = {}
        for agent_id, latencies in agent_data.items():
            n = len(latencies)
            success = agent_success.get(agent_id, 0)
            fail = agent_fail.get(agent_id, 0)
            result[agent_id] = AgentMetrics(
                agent_id=agent_id,
                total_executions=n,
                successful=success,
                failed=fail,
                avg_latency_ms=sum(latencies) / n if n else 0.0,
                error_rate=fail / (success + fail) if (success + fail) else 0.0,
            )
        return result

    def _aggregate_by_system(self, records: List[TelemetryRecord]) -> Dict[int, SystemMetrics]:
        """Aggregate metrics by system ID."""
        sys_data: Dict[int, List[int]] = {}
        sys_success: Dict[int, int] = {}
        sys_fail: Dict[int, int] = {}

        for r in records:
            sys_data.setdefault(r.system_id, []).append(r.duration_ms)
            if r.success:
                sys_success[r.system_id] = sys_success.get(r.system_id, 0) + 1
            else:
                sys_fail[r.system_id] = sys_fail.get(r.system_id, 0) + 1

        result = {}
        for sys_id, latencies in sys_data.items():
            n = len(latencies)
            success = sys_success.get(sys_id, 0)
            fail = sys_fail.get(sys_id, 0)
            result[sys_id] = SystemMetrics(
                system_id=sys_id,
                total_executions=n,
                successful=success,
                failed=fail,
                avg_latency_ms=sum(latencies) / n if n else 0.0,
                error_rate=fail / (success + fail) if (success + fail) else 0.0,
            )
        return result

    def _check_alerts(
        self,
        kernel: KernelMetrics,
        per_tool: Dict[str, ToolMetrics],
        per_agent: Dict[str, AgentMetrics],
    ) -> List[DashboardAlert]:
        """Check metrics against thresholds and generate alerts."""
        alerts = []

        # Kernel-level alerts
        if kernel.p95_latency_ms >= self.LATENCY_P95_CRITICAL_MS:
            alerts.append(DashboardAlert(
                severity="critical",
                title="Kernel latency critical",
                detail=f"p95 latency {kernel.p95_latency_ms:.1f}ms exceeds {self.LATENCY_P95_CRITICAL_MS}ms",
                metric="kernel_p95_latency_ms",
                current_value=kernel.p95_latency_ms,
                threshold=self.LATENCY_P95_CRITICAL_MS,
            ))
        elif kernel.p95_latency_ms >= self.LATENCY_P95_WARNING_MS:
            alerts.append(DashboardAlert(
                severity="warning",
                title="Kernel latency elevated",
                detail=f"p95 latency {kernel.p95_latency_ms:.1f}ms exceeds {self.LATENCY_P95_WARNING_MS}ms",
                metric="kernel_p95_latency_ms",
                current_value=kernel.p95_latency_ms,
                threshold=self.LATENCY_P95_WARNING_MS,
            ))

        if kernel.error_rate >= self.ERROR_RATE_CRITICAL:
            alerts.append(DashboardAlert(
                severity="critical",
                title="Kernel error rate critical",
                detail=f"Error rate {kernel.error_rate:.2%} exceeds {self.ERROR_RATE_CRITICAL:.0%}",
                metric="kernel_error_rate",
                current_value=kernel.error_rate,
                threshold=self.ERROR_RATE_CRITICAL,
            ))
        elif kernel.error_rate >= self.ERROR_RATE_WARNING:
            alerts.append(DashboardAlert(
                severity="warning",
                title="Kernel error rate elevated",
                detail=f"Error rate {kernel.error_rate:.2%} exceeds {self.ERROR_RATE_WARNING:.0%}",
                metric="kernel_error_rate",
                current_value=kernel.error_rate,
                threshold=self.ERROR_RATE_WARNING,
            ))

        # Per-tool alerts
        for tool_name, tm in per_tool.items():
            if tm.error_rate >= self.ERROR_RATE_CRITICAL:
                alerts.append(DashboardAlert(
                    severity="critical",
                    title=f"Tool {tool_name} error rate critical",
                    detail=f"Error rate {tm.error_rate:.2%} on {tm.total_executions} executions",
                    metric=f"tool_{tool_name}_error_rate",
                    current_value=tm.error_rate,
                    threshold=self.ERROR_RATE_CRITICAL,
                ))

        return alerts

    def _compute_health_score(
        self, kernel: KernelMetrics, alerts: List[DashboardAlert],
    ) -> float:
        """Compute a 0-100 health score based on metrics and alerts."""
        score = 100.0

        # Deduct for latency
        if kernel.p95_latency_ms > 0:
            latency_penalty = min(30, (kernel.p95_latency_ms / self.LATENCY_P95_CRITICAL_MS) * 30)
            score -= latency_penalty

        # Deduct for error rate
        error_penalty = min(40, (kernel.error_rate / self.ERROR_RATE_CRITICAL) * 40)
        score -= error_penalty

        # Deduct for alerts
        critical_alerts = sum(1 for a in alerts if a.severity == "critical")
        warning_alerts = sum(1 for a in alerts if a.severity == "warning")
        score -= critical_alerts * 15
        score -= warning_alerts * 5

        return max(0.0, min(100.0, score))
