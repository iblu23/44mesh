"""
runtime/kernel/telemetry.py
System 22 — Runtime Kernel: Execution Telemetry.

Collects per-execution metrics: latency, throughput, error rate, queue depth.
Emits structured TelemetryRecord objects to registered TelemetrySink backends.
Designed for Prometheus/OpenTelemetry export without importing those deps directly.
"""

from __future__ import annotations

import asyncio
import time
from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Deque, Dict, List, Optional, Protocol, runtime_checkable


# =============================================================================
# Telemetry Record
# =============================================================================

@dataclass(frozen=True)
class TelemetryRecord:
    """Immutable telemetry record for a single kernel execution."""

    execution_id: str
    tool_name: str
    agent_id: str
    system_id: int
    success: bool
    duration_ms: int
    queue_depth_at_start: int
    resource_cpu_ms: int = 0
    resource_memory_mb: int = 0
    error_code: Optional[str] = None
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    labels: Dict[str, str] = field(default_factory=dict)


# =============================================================================
# Telemetry Sink Protocol
# =============================================================================

@runtime_checkable
class TelemetrySink(Protocol):
    async def emit(self, record: TelemetryRecord) -> None: ...
    async def flush(self) -> None: ...


# =============================================================================
# Aggregated Kernel Metrics
# =============================================================================

@dataclass
class KernelMetrics:
    """Aggregated metrics snapshot for a time window."""

    window_seconds: int = 60
    total_executions: int = 0
    successful_executions: int = 0
    failed_executions: int = 0
    timed_out_executions: int = 0
    avg_latency_ms: float = 0.0
    p50_latency_ms: float = 0.0
    p95_latency_ms: float = 0.0
    p99_latency_ms: float = 0.0
    max_latency_ms: float = 0.0
    current_queue_depth: int = 0
    error_rate: float = 0.0
    throughput_per_second: float = 0.0

    @staticmethod
    def from_records(records: List[TelemetryRecord], window_seconds: int = 60) -> "KernelMetrics":
        if not records:
            return KernelMetrics(window_seconds=window_seconds)
        latencies = sorted(r.duration_ms for r in records)
        n = len(latencies)
        failures = sum(1 for r in records if not r.success)
        return KernelMetrics(
            window_seconds=window_seconds,
            total_executions=n,
            successful_executions=n - failures,
            failed_executions=failures,
            avg_latency_ms=sum(latencies) / n,
            p50_latency_ms=latencies[int(n * 0.50)],
            p95_latency_ms=latencies[int(n * 0.95)],
            p99_latency_ms=latencies[min(int(n * 0.99), n - 1)],
            max_latency_ms=max(latencies),
            error_rate=failures / n if n else 0.0,
            throughput_per_second=n / window_seconds if window_seconds else 0.0,
        )


# =============================================================================
# Execution Telemetry Collector
# =============================================================================

class ExecutionTelemetry:
    """
    Collects TelemetryRecord objects and forwards to registered sinks.
    Maintains a bounded rolling window for in-process metric aggregation.
    """

    def __init__(self, window_seconds: int = 60, max_records: int = 10_000) -> None:
        self._window_seconds = window_seconds
        self._records: Deque[TelemetryRecord] = deque(maxlen=max_records)
        self._sinks: List[TelemetrySink] = []
        self._lock = asyncio.Lock()

    def add_sink(self, sink: TelemetrySink) -> None:
        self._sinks.append(sink)

    async def record(self, entry: TelemetryRecord) -> None:
        async with self._lock:
            self._records.append(entry)
        for sink in self._sinks:
            try:
                await sink.emit(entry)
            except Exception:
                pass

    async def get_metrics(self) -> KernelMetrics:
        async with self._lock:
            records = list(self._records)
        return KernelMetrics.from_records(records, self._window_seconds)

    async def flush_sinks(self) -> None:
        for sink in self._sinks:
            try:
                await sink.flush()
            except Exception:
                pass


# =============================================================================
# In-Memory Sink (for testing / local dashboards)
# =============================================================================

class InMemoryTelemetrySink:
    """Retains last N records in memory; useful for tests and local dashboards."""

    def __init__(self, capacity: int = 1000) -> None:
        self._records: Deque[TelemetryRecord] = deque(maxlen=capacity)

    async def emit(self, record: TelemetryRecord) -> None:
        self._records.append(record)

    async def flush(self) -> None:
        pass

    def get_all(self) -> List[TelemetryRecord]:
        return list(self._records)
