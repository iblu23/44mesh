"""
runtime/monitoring/collector.py
Metrics collection system.

System 4.2: Production Readiness - Metrics & Monitoring
"""

from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from runtime.interfaces import Result


@dataclass
class Metric:
    """Metric data point."""

    name: str
    value: float
    timestamp: float
    labels: Dict[str, str] = field(default_factory=dict)
    metric_type: str = "gauge"  # gauge, counter, histogram


class MetricsCollector:
    """
    Metrics collection system.

    Collects:
    - Execution duration histograms
    - Agent request counters
    - Memory usage gauges
    - System health metrics
    """

    def __init__(self, max_history: int = 10000) -> None:
        self._gauges: Dict[str, float] = {}
        self._counters: Dict[str, float] = {}
        self._histograms: Dict[str, List[float]] = {}
        self._history: deque = deque(maxlen=max_history)
        self._last_updated: Dict[str, float] = {}

    def gauge(self, name: str, value: float, labels: Optional[Dict[str, str]] = None) -> None:
        """Record a gauge metric."""
        label_key = self._labels_to_key(labels or {})
        key = f"{name}{label_key}"

        self._gauges[key] = value
        self._last_updated[key] = time.time()

        self._history.append(Metric(
            name=name,
            value=value,
            timestamp=time.time(),
            labels=labels or {},
            metric_type="gauge",
        ))

    def counter(self, name: str, increment: float = 1, labels: Optional[Dict[str, str]] = None) -> None:
        """Increment a counter metric."""
        label_key = self._labels_to_key(labels or {})
        key = f"{name}{label_key}"

        self._counters[key] = self._counters.get(key, 0) + increment
        self._last_updated[key] = time.time()

        self._history.append(Metric(
            name=name,
            value=self._counters[key],
            timestamp=time.time(),
            labels=labels or {},
            metric_type="counter",
        ))

    def histogram(self, name: str, value: float, labels: Optional[Dict[str, str]] = None) -> None:
        """Record a histogram observation."""
        label_key = self._labels_to_key(labels or {})
        key = f"{name}{label_key}"

        if key not in self._histograms:
            self._histograms[key] = []
        self._histograms[key].append(value)

        # Keep only last 1000 observations
        if len(self._histograms[key]) > 1000:
            self._histograms[key] = self._histograms[key][-1000:]

        self._last_updated[key] = time.time()

        self._history.append(Metric(
            name=name,
            value=value,
            timestamp=time.time(),
            labels=labels or {},
            metric_type="histogram",
        ))

    def record_execution(
        self,
        duration_ms: float,
        agent_id: str,
        success: bool,
    ) -> None:
        """Record execution metrics."""
        labels = {"agent": agent_id, "status": "success" if success else "failure"}

        self.histogram("execution_duration_ms", duration_ms, labels)
        self.counter("execution_total", 1, labels)

    def record_agent_request(
        self,
        agent_id: str,
        task_type: str,
    ) -> None:
        """Record agent request metric."""
        labels = {"agent": agent_id, "task": task_type}
        self.counter("agent_requests_total", 1, labels)

    def record_memory_usage(
        self,
        used_bytes: int,
        available_bytes: int,
    ) -> None:
        """Record memory usage metrics."""
        used_mb = used_bytes / (1024 * 1024)
        available_mb = available_bytes / (1024 * 1024)

        self.gauge("memory_used_mb", used_mb)
        self.gauge("memory_available_mb", available_mb)

        if available_bytes > 0:
            usage_percent = (used_bytes / (used_bytes + available_bytes)) * 100
            self.gauge("memory_usage_percent", usage_percent)

    def get_gauge(self, name: str, labels: Optional[Dict[str, str]] = None) -> Optional[float]:
        """Get current gauge value."""
        label_key = self._labels_to_key(labels or {})
        key = f"{name}{label_key}"
        return self._gauges.get(key)

    def get_counter(self, name: str, labels: Optional[Dict[str, str]] = None) -> float:
        """Get current counter value."""
        label_key = self._labels_to_key(labels or {})
        key = f"{name}{label_key}"
        return self._counters.get(key, 0)

    def get_histogram_stats(
        self,
        name: str,
        labels: Optional[Dict[str, str]] = None,
    ) -> Dict[str, float]:
        """Get histogram statistics."""
        label_key = self._labels_to_key(labels or {})
        key = f"{name}{label_key}"

        values = self._histograms.get(key, [])
        if not values:
            return {"count": 0, "sum": 0, "avg": 0, "min": 0, "max": 0}

        sorted_values = sorted(values)
        count = len(values)

        return {
            "count": count,
            "sum": sum(values),
            "avg": sum(values) / count,
            "min": sorted_values[0],
            "max": sorted_values[-1],
            "p50": sorted_values[int(count * 0.5)],
            "p95": sorted_values[int(count * 0.95)] if count >= 20 else sorted_values[-1],
            "p99": sorted_values[int(count * 0.99)] if count >= 100 else sorted_values[-1],
        }

    def get_all_metrics(self) -> Dict[str, Any]:
        """Get all current metrics."""
        return {
            "gauges": self._gauges.copy(),
            "counters": self._counters.copy(),
            "histograms": {
                k: self.get_histogram_stats(k.replace("histogram_", ""))
                for k in self._histograms.keys()
            },
        }

    def get_recent_metrics(self, seconds: int = 60) -> List[Metric]:
        """Get metrics from the last N seconds."""
        cutoff = time.time() - seconds
        return [m for m in self._history if m.timestamp >= cutoff]

    def _labels_to_key(self, labels: Dict[str, str]) -> str:
        """Convert labels dict to string key."""
        if not labels:
            return ""
        parts = [f"{k}={v}" for k, v in sorted(labels.items())]
        return "{" + ",".join(parts) + "}"

    def reset_counters(self) -> None:
        """Reset all counters (use with caution)."""
        self._counters.clear()
