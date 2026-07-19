"""
runtime/evolution/analytics.py
Performance analytics and metrics collection.

Implements:
- Execution metrics tracking
- Time series metrics storage
- Performance analysis and reporting
- Bottleneck identification
"""

from __future__ import annotations

import statistics
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

from runtime.interfaces import Result


# =============================================================================
# Metric Types
# =============================================================================

class MetricType(str, Enum):
    """Types of metrics collected."""

    LATENCY = "latency"           # Response time
    THROUGHPUT = "throughput"     # Requests per second
    ERROR_RATE = "error_rate"     # Error percentage
    TOKEN_USAGE = "token_usage"   # Tokens consumed
    SUCCESS_RATE = "success_rate" # Success percentage
    COST = "cost"                 # Monetary cost
    QUALITY = "quality"           # Output quality score


# =============================================================================
# Execution Metrics
# =============================================================================

@dataclass
class ExecutionMetrics:
    """Metrics for a single execution."""

    execution_id: str
    agent_id: str
    task_type: str
    start_time: datetime
    end_time: datetime
    status: str  # success, failure, timeout

    # Timing
    total_duration_ms: float
    queue_time_ms: float
    processing_time_ms: float
    io_time_ms: float

    # Resources
    input_tokens: int
    output_tokens: int
    total_tokens: int
    cost_usd: float

    # Quality
    quality_score: float  # 0-100
    retry_count: int

    # Context
    model_used: str
    routing_strategy: str

    # Optional
    error_type: Optional[str] = None
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "execution_id": self.execution_id,
            "agent_id": self.agent_id,
            "task_type": self.task_type,
            "status": self.status,
            "duration_ms": self.total_duration_ms,
            "tokens": self.total_tokens,
            "cost_usd": self.cost_usd,
            "quality_score": self.quality_score,
        }


# =============================================================================
# Time Series Metrics
# =============================================================================

@dataclass
class TimeSeriesMetrics:
    """Time series data point."""

    timestamp: datetime
    metric_type: MetricType
    value: float
    labels: Dict[str, str]  # agent_id, task_type, etc.


# =============================================================================
# Metrics Aggregator
# =============================================================================

class MetricsAggregator:
    """Aggregates metrics over time windows."""

    def __init__(self, window_minutes: int = 5) -> None:
        self.window_minutes = window_minutes
        self._metrics: List[ExecutionMetrics] = []
        self._time_series: List[TimeSeriesMetrics] = []
        self._lock = threading.Lock()

    def record_execution(self, metrics: ExecutionMetrics) -> None:
        """Record execution metrics."""
        with self._lock:
            self._metrics.append(metrics)
            self._cleanup_old_metrics()

    def record_time_series(
        self,
        metric_type: MetricType,
        value: float,
        labels: Dict[str, str],
    ) -> None:
        """Record time series data point."""
        with self._lock:
            self._time_series.append(TimeSeriesMetrics(
                timestamp=datetime.now(timezone.utc),
                metric_type=metric_type,
                value=value,
                labels=labels,
            ))
            self._cleanup_old_time_series()

    def get_aggregate_stats(
        self,
        metric_type: str,
        agent_id: Optional[str] = None,
    ) -> Dict[str, float]:
        """Get aggregated statistics."""
        with self._lock:
            metrics = [
                m for m in self._metrics
                if agent_id is None or m.agent_id == agent_id
            ]

        if not metrics:
            return {"count": 0, "mean": 0, "median": 0, "p95": 0, "p99": 0}

        if metric_type == "latency":
            values = [m.total_duration_ms for m in metrics]
        elif metric_type == "tokens":
            values = [m.total_tokens for m in metrics]
        elif metric_type == "cost":
            values = [m.cost_usd for m in metrics]
        elif metric_type == "quality":
            values = [m.quality_score for m in metrics]
        else:
            return {"count": 0, "mean": 0, "median": 0, "p95": 0, "p99": 0}

        sorted_values = sorted(values)
        n = len(sorted_values)

        return {
            "count": n,
            "mean": statistics.mean(values),
            "median": statistics.median(values),
            "min": min(values),
            "max": max(values),
            "p95": sorted_values[int(n * 0.95)] if n > 1 else values[0],
            "p99": sorted_values[int(n * 0.99)] if n > 1 else values[0],
            "std": statistics.stdev(values) if n > 1 else 0,
        }

    def get_success_rate(
        self,
        agent_id: Optional[str] = None,
        task_type: Optional[str] = None,
    ) -> float:
        """Get success rate percentage."""
        with self._lock:
            metrics = [
                m for m in self._metrics
                if (agent_id is None or m.agent_id == agent_id)
                and (task_type is None or m.task_type == task_type)
            ]

        if not metrics:
            return 100.0

        success_count = sum(1 for m in metrics if m.status == "success")
        return 100.0 * success_count / len(metrics)

    def get_error_rate(
        self,
        agent_id: Optional[str] = None,
    ) -> float:
        """Get error rate percentage."""
        return 100.0 - self.get_success_rate(agent_id)

    def get_throughput(
        self,
        agent_id: Optional[str] = None,
    ) -> float:
        """Get throughput (executions per minute)."""
        with self._lock:
            metrics = [
                m for m in self._metrics
                if agent_id is None or m.agent_id == agent_id
            ]

        if len(metrics) < 2:
            return 0.0

        times = [m.start_time for m in metrics]
        duration = (max(times) - min(times)).total_seconds() / 60

        if duration == 0:
            return 0.0

        return len(metrics) / duration

    def get_token_efficiency(
        self,
        agent_id: Optional[str] = None,
    ) -> Dict[str, float]:
        """Get token usage efficiency metrics."""
        with self._lock:
            metrics = [
                m for m in self._metrics
                if agent_id is None or m.agent_id == agent_id
                and m.status == "success"
            ]

        if not metrics:
            return {"avg_input": 0, "avg_output": 0, "ratio": 0}

        avg_input = statistics.mean(m.input_tokens for m in metrics)
        avg_output = statistics.mean(m.output_tokens for m in metrics)
        ratio = avg_output / avg_input if avg_input > 0 else 0

        return {
            "avg_input": avg_input,
            "avg_output": avg_output,
            "ratio": ratio,
        }

    def identify_bottlenecks(
        self,
        threshold_ms: float = 1000,
    ) -> List[Dict[str, Any]]:
        """Identify performance bottlenecks."""
        with self._lock:
            slow_executions = [
                m for m in self._metrics
                if m.total_duration_ms > threshold_ms
            ]

        if not slow_executions:
            return []

        # Group by agent and task type
        groups: Dict[Tuple[str, str], List[ExecutionMetrics]] = {}
        for m in slow_executions:
            key = (m.agent_id, m.task_type)
            if key not in groups:
                groups[key] = []
            groups[key].append(m)

        bottlenecks = []
        for (agent_id, task_type), metrics in groups.items():
            avg_duration = statistics.mean(m.total_duration_ms for m in metrics)
            bottlenecks.append({
                "agent_id": agent_id,
                "task_type": task_type,
                "slow_executions": len(metrics),
                "avg_duration_ms": avg_duration,
                "max_duration_ms": max(m.total_duration_ms for m in metrics),
            })

        # Sort by average duration
        bottlenecks.sort(key=lambda x: x["avg_duration_ms"], reverse=True)
        return bottlenecks

    def _cleanup_old_metrics(self) -> None:
        """Remove metrics older than window."""
        cutoff = datetime.now(timezone.utc) - timedelta(minutes=self.window_minutes)
        self._metrics = [m for m in self._metrics if m.start_time > cutoff]

    def _cleanup_old_time_series(self) -> None:
        """Remove old time series data."""
        cutoff = datetime.now(timezone.utc) - timedelta(minutes=self.window_minutes)
        self._time_series = [m for m in self._time_series if m.timestamp > cutoff]


# =============================================================================
# Performance Report
# =============================================================================

@dataclass
class PerformanceReport:
    """Comprehensive performance report."""

    report_id: str
    generated_at: datetime
    time_window_minutes: int

    # Overall metrics
    total_executions: int
    success_rate: float
    error_rate: float
    avg_latency_ms: float
    p95_latency_ms: float
    p99_latency_ms: float
    total_tokens: int
    total_cost_usd: float
    throughput_per_min: float

    # Agent breakdown
    agent_stats: Dict[str, Dict[str, Any]]

    # Insights
    bottlenecks: List[Dict[str, Any]]
    top_errors: List[Dict[str, int]]
    trends: Dict[str, float]

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "report_id": self.report_id,
            "generated_at": self.generated_at.isoformat(),
            "window_minutes": self.time_window_minutes,
            "executions": self.total_executions,
            "success_rate": self.success_rate,
            "error_rate": self.error_rate,
            "latency": {
                "avg_ms": self.avg_latency_ms,
                "p95_ms": self.p95_latency_ms,
                "p99_ms": self.p99_latency_ms,
            },
            "tokens": self.total_tokens,
            "cost_usd": self.total_cost_usd,
            "throughput": self.throughput_per_min,
            "agents": len(self.agent_stats),
            "bottlenecks": len(self.bottlenecks),
        }


# =============================================================================
# Performance Analytics
# =============================================================================

class PerformanceAnalytics:
    """Main performance analytics engine."""

    def __init__(self, window_minutes: int = 5) -> None:
        self.aggregator = MetricsAggregator(window_minutes)
        self.window_minutes = window_minutes
        self._evolution_metrics: Dict[str, List[Any]] = {}

    def record(self, metrics: Any) -> None:
        name = getattr(metrics, "name", str(metrics))
        self._evolution_metrics.setdefault(name, []).append(metrics)

    def get_metrics(self, name: str) -> List[Any]:
        return list(self._evolution_metrics.get(name, []))

    def aggregate(self, name: str) -> Dict[str, Any]:
        entries = self._evolution_metrics.get(name, [])
        if not entries:
            return {"count": 0, "avg": 0.0, "min": 0.0, "max": 0.0}
        values = [getattr(e, "value", 0) for e in entries]
        return {
            "count": len(values),
            "avg": sum(values) / len(values),
            "min": min(values),
            "max": max(values),
        }

    def record_execution(self, metrics: ExecutionMetrics) -> None:
        """Record an execution."""
        self.aggregator.record_execution(metrics)

        # Also record time series
        self.aggregator.record_time_series(
            MetricType.LATENCY,
            metrics.total_duration_ms,
            {"agent_id": metrics.agent_id, "task_type": metrics.task_type},
        )

        self.aggregator.record_time_series(
            MetricType.TOKEN_USAGE,
            metrics.total_tokens,
            {"agent_id": metrics.agent_id},
        )

    def generate_report(self) -> PerformanceReport:
        """Generate performance report."""
        now = datetime.now(timezone.utc)
        report_id = f"perf-{now.strftime('%Y%m%d-%H%M%S')}"

        # Get overall stats
        latency_stats = self.aggregator.get_aggregate_stats("latency")

        # Get success rate
        success_rate = self.aggregator.get_success_rate()

        # Get throughput
        throughput = self.aggregator.get_throughput()

        # Get agent stats
        # In production, we'd track distinct agent IDs
        agent_stats: Dict[str, Dict[str, Any]] = {}

        # Identify bottlenecks
        bottlenecks = self.aggregator.identify_bottlenecks()

        # Get token totals
        token_stats = self.aggregator.get_aggregate_stats("tokens")
        total_tokens = int(token_stats.get("count", 0) * token_stats.get("mean", 0))

        return PerformanceReport(
            report_id=report_id,
            generated_at=now,
            time_window_minutes=self.window_minutes,
            total_executions=int(latency_stats.get("count", 0)),
            success_rate=success_rate,
            error_rate=100.0 - success_rate,
            avg_latency_ms=latency_stats.get("mean", 0),
            p95_latency_ms=latency_stats.get("p95", 0),
            p99_latency_ms=latency_stats.get("p99", 0),
            total_tokens=total_tokens,
            total_cost_usd=0.0,  # Would calculate from metrics
            throughput_per_min=throughput,
            agent_stats=agent_stats,
            bottlenecks=bottlenecks,
            top_errors=[],
            trends={},
        )

    def compare_agents(
        self,
        agent_ids: List[str],
    ) -> Dict[str, Dict[str, Any]]:
        """Compare performance across agents."""
        comparison = {}

        for agent_id in agent_ids:
            latency = self.aggregator.get_aggregate_stats("latency", agent_id)
            success_rate = self.aggregator.get_success_rate(agent_id)
            throughput = self.aggregator.get_throughput(agent_id)
            token_eff = self.aggregator.get_token_efficiency(agent_id)

            comparison[agent_id] = {
                "latency_ms": latency.get("mean", 0),
                "success_rate": success_rate,
                "throughput_per_min": throughput,
                "token_ratio": token_eff.get("ratio", 0),
            }

        return comparison

    def get_recommendations(self) -> List[Dict[str, Any]]:
        """Generate optimization recommendations."""
        recommendations = []

        # Check success rate
        success_rate = self.aggregator.get_success_rate()
        if success_rate < 95:
            recommendations.append({
                "type": "reliability",
                "priority": "high",
                "message": f"Success rate {success_rate:.1f}% below target 95%",
                "action": "Review error patterns and improve error handling",
            })

        # Check latency
        latency_stats = self.aggregator.get_aggregate_stats("latency")
        p95 = latency_stats.get("p95", 0)
        if p95 > 5000:  # 5 seconds
            recommendations.append({
                "type": "performance",
                "priority": "high",
                "message": f"P95 latency {p95:.0f}ms exceeds 5s threshold",
                "action": "Optimize slow agents or add caching",
            })

        # Check bottlenecks
        bottlenecks = self.aggregator.identify_bottlenecks()
        if bottlenecks:
            recommendations.append({
                "type": "optimization",
                "priority": "medium",
                "message": f"{len(bottlenecks)} performance bottlenecks identified",
                "action": "Review slowest agent-task combinations",
                "details": bottlenecks[:3],
            })

        return recommendations


# ---------------------------------------------------------------------------
# Aliases / additional types expected by tests
# ---------------------------------------------------------------------------

from dataclasses import dataclass as _dc, field as _f
from datetime import datetime as _dt
from typing import Any as _Any, Dict as _D, List as _L


@_dc
class EvolutionMetrics:
    metric_id: str
    name: str
    value: float
    unit: str
    timestamp: _dt
    context: _D[str, _Any] = _f(default_factory=dict)


class EvolutionTracker:
    def __init__(self) -> None:
        self._changes: _L[_D[str, _Any]] = []

    @property
    def changes(self) -> _L[_D[str, _Any]]:
        return list(self._changes)

    def track_change(
        self,
        change_id: str,
        description: str,
        category: str,
        impact: str,
        metrics: _D[str, _Any],
    ) -> None:
        self._changes.append({
            "change_id": change_id,
            "description": description,
            "category": category,
            "impact": impact,
            "metrics": metrics,
        })

    def get_trends(self) -> _D[str, _L[_D[str, _Any]]]:
        trends: _D[str, _L[_D[str, _Any]]] = {}
        for change in self._changes:
            impact = change["impact"]
            trends.setdefault(impact, []).append(change)
        return trends
