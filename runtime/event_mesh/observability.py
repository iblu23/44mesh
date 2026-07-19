"""
runtime/event_mesh/observability.py
System 23 — Event Intelligence Mesh: Observability.

Tracks per-event-type metrics, dead-letter queue depth, subscription health,
per-subscriber lag, and produces a MeshHealthReport snapshot. Designed for
integration with Prometheus / OpenTelemetry without hard-wiring those dependencies.
"""

from __future__ import annotations

import asyncio
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from runtime.interfaces import DomainEvent, Result
from runtime.event_mesh.router import DeadLetterQueue
from runtime.event_mesh.store import EventStore
from runtime.event_mesh.subscription import SubscriptionRegistry


# =============================================================================
# Per-type Metrics
# =============================================================================

@dataclass
class EventTypeMetrics:
    event_type: str
    published_count: int = 0
    dispatched_count: int = 0
    failed_count: int = 0
    dlq_count: int = 0
    total_latency_ms: int = 0
    last_seen: Optional[datetime] = None

    @property
    def avg_latency_ms(self) -> float:
        if self.dispatched_count == 0:
            return 0.0
        return self.total_latency_ms / self.dispatched_count

    @property
    def error_rate(self) -> float:
        total = self.dispatched_count + self.failed_count
        return self.failed_count / total if total else 0.0


# =============================================================================
# Per-subscriber Lag Tracking
# =============================================================================

@dataclass
class SubscriberLag:
    """Tracks how far behind a subscriber is from the latest event position."""
    subscriber_id: str
    last_consumed_position: int = 0
    latest_position: int = 0
    events_behind: int = 0
    last_activity: Optional[datetime] = None
    total_consumed: int = 0
    lag_ms: float = 0.0

    @property
    def is_caught_up(self) -> bool:
        return self.events_behind <= 0


@dataclass
class SubscriberLagReport:
    """Aggregated report of all subscriber lag metrics."""
    timestamp: datetime
    subscribers: Dict[str, SubscriberLag]
    total_subscribers: int = 0
    subscribers_caught_up: int = 0
    subscribers_behind: int = 0
    max_lag_events: int = 0
    avg_lag_events: float = 0.0

    @property
    def health_pct(self) -> float:
        if self.total_subscribers == 0:
            return 100.0
        return (self.subscribers_caught_up / self.total_subscribers) * 100


# =============================================================================
# Mesh Health Report
# =============================================================================

@dataclass(frozen=True)
class MeshHealthReport:
    timestamp: datetime
    total_events_published: int
    total_events_dispatched: int
    total_events_failed: int
    dlq_depth: int
    active_subscriptions: int
    store_position: int
    event_type_breakdown: Dict[str, EventTypeMetrics]
    healthy: bool
    subscriber_lag: Optional[SubscriberLagReport] = None

    @property
    def overall_error_rate(self) -> float:
        total = self.total_events_dispatched + self.total_events_failed
        return self.total_events_failed / total if total else 0.0


# =============================================================================
# Observability Collector
# =============================================================================

class EventObservability:
    """
    Collects metrics from router, store, and subscription registry.
    Call record_published() on each publish and record_dispatched() /
    record_failed() from the router for per-type tracking.
    """

    def __init__(
        self,
        store: Optional[EventStore] = None,
        registry: Optional[SubscriptionRegistry] = None,
        dlq: Optional[DeadLetterQueue] = None,
    ) -> None:
        self._store = store
        self._registry = registry
        self._dlq = dlq
        self._metrics: Dict[str, EventTypeMetrics] = defaultdict(
            lambda: EventTypeMetrics(event_type="")
        )
        self._lock = asyncio.Lock()
        self._total_published = 0
        self._total_dispatched = 0
        self._total_failed = 0
        self._subscriber_lag: Dict[str, SubscriberLag] = {}

    async def record_published(self, event: DomainEvent) -> None:
        async with self._lock:
            m = self._get_or_create(event.event_type)
            m.published_count += 1
            m.last_seen = datetime.now(timezone.utc)
            self._total_published += 1

    async def record_dispatched(self, event: DomainEvent, latency_ms: int = 0) -> None:
        async with self._lock:
            m = self._get_or_create(event.event_type)
            m.dispatched_count += 1
            m.total_latency_ms += latency_ms
            self._total_dispatched += 1

    async def record_failed(self, event: DomainEvent) -> None:
        async with self._lock:
            m = self._get_or_create(event.event_type)
            m.failed_count += 1
            self._total_failed += 1

    async def record_dlq(self, event: DomainEvent) -> None:
        async with self._lock:
            m = self._get_or_create(event.event_type)
            m.dlq_count += 1

    async def record_subscriber_progress(
        self, subscriber_id: str, position: int, latency_ms: float = 0.0,
    ) -> None:
        """Record that a subscriber has consumed up to a given position."""
        async with self._lock:
            lag = self._subscriber_lag.get(subscriber_id)
            if lag is None:
                lag = SubscriberLag(subscriber_id=subscriber_id)
                self._subscriber_lag[subscriber_id] = lag
            lag.last_consumed_position = position
            lag.last_activity = datetime.now(timezone.utc)
            lag.total_consumed += 1
            lag.lag_ms = latency_ms
            # Update lag calculation
            store_pos = await self._store.head_position() if self._store else 0
            lag.latest_position = store_pos
            lag.events_behind = max(0, store_pos - position)

    async def get_subscriber_lag_report(self) -> SubscriberLagReport:
        """Get a snapshot of all subscriber lag metrics."""
        async with self._lock:
            store_pos = await self._store.head_position() if self._store else 0
            subscribers = {}
            caught_up = 0
            behind = 0
            max_lag = 0
            total_lag = 0.0

            for sid, lag in self._subscriber_lag.items():
                lag.latest_position = store_pos
                lag.events_behind = max(0, store_pos - lag.last_consumed_position)
                subscribers[sid] = SubscriberLag(
                    subscriber_id=sid,
                    last_consumed_position=lag.last_consumed_position,
                    latest_position=store_pos,
                    events_behind=lag.events_behind,
                    last_activity=lag.last_activity,
                    total_consumed=lag.total_consumed,
                    lag_ms=lag.lag_ms,
                )
                if lag.events_behind <= 0:
                    caught_up += 1
                else:
                    behind += 1
                max_lag = max(max_lag, lag.events_behind)
                total_lag += lag.events_behind

            total = len(self._subscriber_lag)
            avg_lag = total_lag / total if total > 0 else 0.0

            return SubscriberLagReport(
                timestamp=datetime.now(timezone.utc),
                subscribers=subscribers,
                total_subscribers=total,
                subscribers_caught_up=caught_up,
                subscribers_behind=behind,
                max_lag_events=max_lag,
                avg_lag_events=avg_lag,
            )

    async def get_health_report(self) -> MeshHealthReport:
        async with self._lock:
            breakdown = {k: v for k, v in self._metrics.items()}
            total_pub = self._total_published
            total_dis = self._total_dispatched
            total_fail = self._total_failed

        dlq_depth = self._dlq.size() if self._dlq else 0
        active_subs = self._registry.get_active_count() if self._registry else 0
        store_pos = await self._store.head_position() if self._store else 0

        error_rate = total_fail / (total_dis + total_fail) if (total_dis + total_fail) else 0.0
        healthy = error_rate < 0.05 and dlq_depth < 1000

        # Get subscriber lag report
        lag_report = await self.get_subscriber_lag_report()

        return MeshHealthReport(
            timestamp=datetime.now(timezone.utc),
            total_events_published=total_pub,
            total_events_dispatched=total_dis,
            total_events_failed=total_fail,
            dlq_depth=dlq_depth,
            active_subscriptions=active_subs,
            store_position=store_pos,
            event_type_breakdown=breakdown,
            healthy=healthy,
            subscriber_lag=lag_report,
        )

    def _get_or_create(self, event_type: str) -> EventTypeMetrics:
        if event_type not in self._metrics:
            self._metrics[event_type] = EventTypeMetrics(event_type=event_type)
        return self._metrics[event_type]

    async def get_metrics_for(self, event_type: str) -> Optional[EventTypeMetrics]:
        async with self._lock:
            return self._metrics.get(event_type)
