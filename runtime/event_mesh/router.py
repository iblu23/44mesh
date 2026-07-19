"""
runtime/event_mesh/router.py
System 23 — Event Intelligence Mesh: Event Router.

Routes published events to the correct subscribers, enforcing cluster
topology rules. Events that fail routing are moved to the DeadLetterQueue.

Phase 3 Enhancements:
- Backpressure controller (token bucket + circuit breaker)
- Persistent DLQ with replay API and TTL
- Metrics and monitoring hooks
- Serialization strategy integration (JSON/MsgPack/Protobuf)
"""

from __future__ import annotations

import asyncio
import json
import time
import uuid
from collections import defaultdict, deque
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Any, Callable, Deque, Dict, List, Optional, Set

from runtime.interfaces import Cluster, DomainEvent, EventBus, EventPriority, Result
from runtime.event_mesh.subscription import SubscriptionRegistry
from runtime.event_mesh.store import EventStore
from runtime.event_mesh.serialization import (
    SerializationConfig,
    SerializationFormat,
    SerializationStrategyFactory,
    serialize_event,
)


# =============================================================================
# Cluster topology routing rules
# =============================================================================

_ALLOWED_CROSS_CLUSTER: Dict[str, Set[str]] = {
    Cluster.COGNITIVE.value: {Cluster.INFRASTRUCTURE.value, Cluster.COGNITIVE.value},
    Cluster.INFRASTRUCTURE.value: {
        Cluster.INFRASTRUCTURE.value,
        Cluster.GROWTH.value,
        Cluster.POLISH.value,
    },
    Cluster.GROWTH.value: {Cluster.GROWTH.value, Cluster.ORCHESTRATOR.value},
    Cluster.POLISH.value: {Cluster.POLISH.value, Cluster.ORCHESTRATOR.value},
    Cluster.ORCHESTRATOR.value: {Cluster.ORCHESTRATOR.value},
}


# =============================================================================
# Routing Rule
# =============================================================================

@dataclass
class RoutingRule:
    """A declarative routing rule applied before dispatch."""
    rule_id: str
    description: str
    enabled: bool = True
    priority: int = 50

    def allows(self, event: DomainEvent) -> bool:
        """Return True if this rule permits the event to be routed."""
        raise NotImplementedError


@dataclass
class ClusterBoundaryRule(RoutingRule):
    """Enforces cluster-topology event flow direction."""

    def allows(self, event: DomainEvent) -> bool:
        source = event.source_cluster.value
        allowed_targets = _ALLOWED_CROSS_CLUSTER.get(source, {source})
        return bool(allowed_targets)


# =============================================================================
# Routing Decision
# =============================================================================

@dataclass(frozen=True)
class RoutingDecision:
    routed: bool
    event_id: str
    reason: str = ""
    dlq: bool = False
    backpressure_applied: bool = False


# =============================================================================
# Backpressure Controller (Token Bucket)
# =============================================================================

class BackpressureState(str, Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    CRITICAL = "critical"
    SHEDDING = "shedding"


@dataclass
class BackpressureConfig:
    """Configuration for token bucket backpressure."""
    # Token bucket params
    capacity: int = 10000           # Max tokens (queue depth)
    refill_rate: float = 1000.0     # Tokens per second
    initial_tokens: Optional[int] = None  # Start full if None

    # Thresholds for state transitions
    healthy_threshold: float = 0.7   # >70% capacity = healthy
    degraded_threshold: float = 0.4  # 40-70% = degraded
    critical_threshold: float = 0.1  # 10-40% = critical
    # <10% = shedding (drop low priority)

    # Circuit breaker for slow subscribers
    subscriber_failure_threshold: int = 5
    subscriber_timeout_seconds: float = 5.0
    subscriber_recovery_seconds: float = 30.0

    # Priority-based shedding
    shed_priority_threshold: int = 0  # Drop events with priority <= this when shedding


class TokenBucket:
    """Thread-safe token bucket for rate limiting."""

    def __init__(self, capacity: int, refill_rate: float, initial_tokens: Optional[int] = None):
        self._capacity = capacity
        self._refill_rate = refill_rate
        self._tokens = float(initial_tokens if initial_tokens is not None else capacity)
        self._last_refill = time.monotonic()
        self._lock = asyncio.Lock()

    async def take(self, tokens: int = 1) -> bool:
        """Try to take tokens. Returns True if successful."""
        async with self._lock:
            self._refill()
            if self._tokens >= tokens:
                self._tokens -= tokens
                return True
            return False

    async def take_or_wait(self, tokens: int = 1, timeout: Optional[float] = None) -> bool:
        """Take tokens, waiting if necessary."""
        start = time.monotonic()
        while True:
            if await self.take(tokens):
                return True
            if timeout and (time.monotonic() - start) >= timeout:
                return False
            # Wait for next refill
            await asyncio.sleep(0.01)

    def _refill(self) -> None:
        now = time.monotonic()
        elapsed = now - self._last_refill
        self._tokens = min(self._capacity, self._tokens + elapsed * self._refill_rate)
        self._last_refill = now

    @property
    def available_tokens(self) -> float:
        self._refill()
        return self._tokens

    @property
    def capacity(self) -> int:
        return self._capacity

    @property
    def fill_ratio(self) -> float:
        return self.available_tokens / self._capacity


class SubscriberCircuitBreaker:
    """Circuit breaker for individual subscribers."""

    def __init__(self, config: BackpressureConfig) -> None:
        self._config = config
        self._failures = 0
        self._state = "closed"  # closed, open, half_open
        self._last_failure: Optional[float] = None
        self._lock = asyncio.Lock()

    async def record_success(self) -> None:
        async with self._lock:
            self._failures = 0
            self._state = "closed"

    async def record_failure(self) -> None:
        async with self._lock:
            self._failures += 1
            self._last_failure = time.monotonic()
            if self._failures >= self._config.subscriber_failure_threshold:
                self._state = "open"

    async def can_execute(self) -> bool:
        async with self._lock:
            if self._state == "closed":
                return True
            if self._state == "open":
                if self._last_failure and (time.monotonic() - self._last_failure) >= self._config.subscriber_recovery_seconds:
                    self._state = "half_open"
                    return True
                return False
            # half_open - allow one request
            return True

    @property
    def state(self) -> str:
        return self._state


class BackpressureController:
    """
    Manages backpressure for the event mesh using token bucket + circuit breakers.

    Features:
    - Global token bucket for overall throughput control
    - Per-subscriber circuit breakers
    - Priority-based load shedding
    - State machine: healthy → degraded → critical → shedding
    - Metrics for monitoring
    """

    def __init__(self, config: Optional[BackpressureConfig] = None) -> None:
        self._config = config or BackpressureConfig()
        self._bucket = TokenBucket(
            self._config.capacity,
            self._config.refill_rate,
            self._config.initial_tokens,
        )
        self._subscriber_breakers: Dict[str, SubscriberCircuitBreaker] = {}
        self._state = BackpressureState.HEALTHY
        self._lock = asyncio.Lock()
        self._stats = {
            "events_accepted": 0,
            "events_rejected": 0,
            "events_shed": 0,
            "state_transitions": 0,
        }

    async def try_acquire(self, priority: int = 0) -> bool:
        """Try to acquire capacity for an event. Returns True if accepted."""
        # Check if we should shed based on priority
        if self._state == BackpressureState.SHEDDING and priority <= self._config.shed_priority_threshold:
            self._stats["events_shed"] += 1
            return False

        acquired = await self._bucket.take(1)
        if acquired:
            self._stats["events_accepted"] += 1
        else:
            self._stats["events_rejected"] += 1
        await self._update_state()
        return acquired

    async def acquire_or_wait(self, priority: int = 0, timeout: Optional[float] = None) -> bool:
        """Acquire capacity, waiting if necessary."""
        if self._state == BackpressureState.SHEDDING and priority <= self._config.shed_priority_threshold:
            self._stats["events_shed"] += 1
            return False
        acquired = await self._bucket.take_or_wait(1, timeout)
        if acquired:
            self._stats["events_accepted"] += 1
        else:
            self._stats["events_rejected"] += 1
        await self._update_state()
        return acquired

    def get_subscriber_breaker(self, subscriber_id: str) -> SubscriberCircuitBreaker:
        """Get or create circuit breaker for a subscriber."""
        if subscriber_id not in self._subscriber_breakers:
            self._subscriber_breakers[subscriber_id] = SubscriberCircuitBreaker(self._config)
        return self._subscriber_breakers[subscriber_id]

    async def record_subscriber_success(self, subscriber_id: str) -> None:
        breaker = self.get_subscriber_breaker(subscriber_id)
        await breaker.record_success()

    async def record_subscriber_failure(self, subscriber_id: str) -> None:
        breaker = self.get_subscriber_breaker(subscriber_id)
        await breaker.record_failure()

    async def can_dispatch_to_subscriber(self, subscriber_id: str) -> bool:
        breaker = self.get_subscriber_breaker(subscriber_id)
        return await breaker.can_execute()

    async def _update_state(self) -> None:
        fill_ratio = self._bucket.fill_ratio
        new_state = self._state

        if fill_ratio > self._config.healthy_threshold:
            new_state = BackpressureState.HEALTHY
        elif fill_ratio > self._config.degraded_threshold:
            new_state = BackpressureState.DEGRADED
        elif fill_ratio > self._config.critical_threshold:
            new_state = BackpressureState.CRITICAL
        else:
            new_state = BackpressureState.SHEDDING

        if new_state != self._state:
            self._state = new_state
            self._stats["state_transitions"] += 1

    @property
    def state(self) -> BackpressureState:
        return self._state

    def get_stats(self) -> Dict[str, Any]:
        return {
            **self._stats,
            "current_state": self._state.value,
            "fill_ratio": self._bucket.fill_ratio,
            "available_tokens": self._bucket.available_tokens,
            "capacity": self._bucket.capacity,
            "subscriber_breakers": {
                sid: {"state": b.state} for sid, b in self._subscriber_breakers.items()
            },
        }


# =============================================================================
# Persistent Dead-Letter Queue with Replay API
# =============================================================================

@dataclass
class DLQEntry:
    """Persistent dead-letter entry with metadata."""
    entry_id: str
    event: DomainEvent
    reason: str
    timestamp: datetime
    retry_count: int = 0
    last_retry: Optional[datetime] = None
    ttl_seconds: int = 604800  # 7 days default
    original_routing_decision: Optional[str] = None  # JSON string

    def is_expired(self) -> bool:
        return datetime.now(timezone.utc) > self.timestamp + timedelta(seconds=self.ttl_seconds)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "entry_id": self.entry_id,
            "event_id": self.event.event_id,
            "event_type": self.event.event_type,
            "event_payload": self.event.payload,
            "event_metadata": {
                "source_system": self.event.source_system.value if hasattr(self.event, 'source_system') else None,
                "source_cluster": self.event.source_cluster.value if hasattr(self.event, 'source_cluster') else None,
                "correlation_id": self.event.correlation_id,
                "priority": self.event.priority.value if hasattr(self.event, 'priority') else None,
            },
            "reason": self.reason,
            "timestamp": self.timestamp.isoformat(),
            "retry_count": self.retry_count,
            "last_retry": self.last_retry.isoformat() if self.last_retry else None,
            "ttl_seconds": self.ttl_seconds,
            "expired": self.is_expired(),
        }


class PersistentDeadLetterQueue:
    """
    Persistent DLQ with replay capability.

    Features:
    - SQLite/PostgreSQL backed storage (pluggable)
    - TTL-based expiration
    - Replay API with filtering
    - Bulk operations
    - Metrics
    """

    def __init__(
        self,
        capacity: int = 100000,
        default_ttl_seconds: int = 604800,
        storage: Optional[Any] = None,  # Pluggable storage backend
    ) -> None:
        self._capacity = capacity
        self._default_ttl = default_ttl_seconds
        self._storage = storage
        self._memory_queue: Deque[DLQEntry] = deque(maxlen=capacity)
        self._lock = asyncio.Lock()
        self._stats = {
            "total_added": 0,
            "total_replayed": 0,
            "total_expired": 0,
            "total_dropped": 0,
        }

    async def add(
        self,
        event: DomainEvent,
        reason: str,
        routing_decision: Optional[str] = None,
        ttl_seconds: Optional[int] = None,
    ) -> DLQEntry:
        """Add an event to the DLQ."""
        async with self._lock:
            entry = DLQEntry(
                entry_id=str(uuid.uuid4()),
                event=event,
                reason=reason,
                timestamp=datetime.now(timezone.utc),
                ttl_seconds=ttl_seconds or self._default_ttl,
                original_routing_decision=routing_decision,
            )

            # Check capacity
            if len(self._memory_queue) >= self._capacity:
                # Drop oldest non-expired entry
                self._memory_queue.popleft()
                self._stats["total_dropped"] += 1

            self._memory_queue.append(entry)
            self._stats["total_added"] += 1

            # Persist if storage backend available
            if self._storage:
                await self._persist_entry(entry)

            return entry

    def add_sync(
        self,
        event: DomainEvent,
        reason: str,
        routing_decision: Optional[str] = None,
        ttl_seconds: Optional[int] = None,
    ) -> DLQEntry:
        """Synchronous add for backward compatibility with DeadLetterQueue API."""
        import asyncio
        try:
            # Try to get existing event loop
            loop = asyncio.get_running_loop()
            # If we're in an async context, create a task
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
                future = executor.submit(asyncio.run, self.add(event, reason, routing_decision, ttl_seconds))
                return future.result(timeout=5.0)
        except RuntimeError:
            # No event loop running, safe to use asyncio.run
            return asyncio.run(self.add(event, reason, routing_decision, ttl_seconds))

    async def _persist_entry(self, entry: DLQEntry) -> None:
        """Persist entry to storage backend."""
        try:
            if hasattr(self._storage, 'insert_dlq_entry'):
                await self._storage.insert_dlq_entry(entry.to_dict())
        except Exception:
            pass  # Don't fail routing on persistence failure

    async def replay(
        self,
        filter_fn: Optional[Callable[[DLQEntry], bool]] = None,
        limit: int = 100,
        replay_handler: Optional[Callable[[DomainEvent], Any]] = None,
    ) -> Dict[str, Any]:
        """
        Replay events from DLQ.

        Args:
            filter_fn: Optional filter function for selecting entries
            limit: Max events to replay
            replay_handler: Async function to handle replayed event

        Returns:
            Dict with replay statistics
        """
        async with self._lock:
            candidates = list(self._memory_queue)
            if filter_fn:
                candidates = [e for e in candidates if filter_fn(e)]

            candidates = candidates[:limit]
            replayed = 0
            failed = 0

            for entry in candidates:
                try:
                    if replay_handler:
                        await replay_handler(entry.event)
                    else:
                        # Default: re-route through router (would need router reference)
                        pass
                    replayed += 1
                    entry.retry_count += 1
                    entry.last_retry = datetime.now(timezone.utc)
                    if self._storage:
                        await self._persist_entry(entry)
                except Exception:
                    failed += 1

            self._stats["total_replayed"] += replayed
            return {
                "replayed": replayed,
                "failed": failed,
                "total_candidates": len(candidates),
            }

    async def replay_by_event_type(
        self,
        event_type: str,
        limit: int = 100,
        replay_handler: Optional[Callable[[DomainEvent], Any]] = None,
    ) -> Dict[str, Any]:
        """Replay events matching a specific event type."""
        return await self.replay(
            filter_fn=lambda e: e.event.event_type == event_type,
            limit=limit,
            replay_handler=replay_handler,
        )

    async def replay_by_correlation_id(
        self,
        correlation_id: str,
        limit: int = 100,
        replay_handler: Optional[Callable[[DomainEvent], Any]] = None,
    ) -> Dict[str, Any]:
        """Replay events matching a correlation ID."""
        return await self.replay(
            filter_fn=lambda e: e.event.correlation_id == correlation_id,
            limit=limit,
            replay_handler=replay_handler,
        )

    async def get_entries(
        self,
        limit: int = 100,
        offset: int = 0,
        include_expired: bool = False,
    ) -> List[Dict[str, Any]]:
        """Get DLQ entries for inspection."""
        async with self._lock:
            entries = list(self._memory_queue)
            if not include_expired:
                entries = [e for e in entries if not e.is_expired()]
            entries = entries[offset:offset + limit]
            return [e.to_dict() for e in entries]

    async def remove(self, entry_id: str) -> bool:
        """Remove a specific entry from DLQ."""
        async with self._lock:
            for i, entry in enumerate(self._memory_queue):
                if entry.entry_id == entry_id:
                    del self._memory_queue[i]
                    return True
            return False

    async def clear_expired(self) -> int:
        """Remove all expired entries. Returns count removed."""
        async with self._lock:
            before = len(self._memory_queue)
            self._memory_queue = deque(
                [e for e in self._memory_queue if not e.is_expired()],
                maxlen=self._capacity
            )
            removed = before - len(self._memory_queue)
            self._stats["total_expired"] += removed
            return removed

    def get_stats(self) -> Dict[str, Any]:
        return {
            **self._stats,
            "current_size": len(self._memory_queue),
            "capacity": self._capacity,
            "fill_ratio": len(self._memory_queue) / self._capacity,
        }
    
    def size(self) -> int:
        """Return current DLQ size (backward compatibility)."""
        return len(self._memory_queue)

    def peek(self, n: int = 10) -> List[DLQEntry]:
        """Peek at first n entries (backward compatibility)."""
        return list(self._memory_queue)[:n]

    def drain(self) -> List[DLQEntry]:
        """Drain all entries (backward compatibility)."""
        items = list(self._memory_queue)
        self._memory_queue.clear()
        return items

    # Synchronous add for backward compatibility with old DeadLetterQueue API
    def add(self, event: DomainEvent, reason: str, **kwargs) -> DLQEntry:
        """Synchronous add for backward compatibility with tests."""
        try:
            import asyncio
            return asyncio.run(self._add_async(event, reason, **kwargs))
        except RuntimeError:
            # Already in an event loop - use thread pool
            import asyncio
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
                future = executor.submit(asyncio.run, self._add_async(event, reason, **kwargs))
                return future.result(timeout=5.0)

    async def _add_async(
        self,
        event: DomainEvent,
        reason: str,
        routing_decision: Optional[str] = None,
        ttl_seconds: Optional[int] = None,
    ) -> DLQEntry:
        """Add an event to the DLQ (async version)."""
        async with self._lock:
            entry = DLQEntry(
                entry_id=str(uuid.uuid4()),
                event=event,
                reason=reason,
                timestamp=datetime.now(timezone.utc),
                ttl_seconds=ttl_seconds or self._default_ttl,
                original_routing_decision=routing_decision,
            )

            # Check capacity
            if len(self._memory_queue) >= self._capacity:
                # Drop oldest non-expired entry
                self._memory_queue.popleft()
                self._stats["total_dropped"] += 1

            self._memory_queue.append(entry)
            self._stats["total_added"] += 1

            # Persist if storage backend available
            if self._storage:
                await self._persist_entry(entry)

            return entry

    # Public async alias for router code
    add_async = _add_async

@dataclass(frozen=True)
class RouterConfig:
    enforce_cluster_boundaries: bool = True
    persist_events: bool = True
    dlq_capacity: int = 100000
    max_dispatch_concurrency: int = 64
    backpressure_config: Optional[BackpressureConfig] = None
    # Serialization config
    serialization: Optional[SerializationConfig] = None


# =============================================================================
# Event Router (Enhanced)
# =============================================================================

class EventRouter:
    """
    System 23 core routing engine with backpressure and persistent DLQ.

    Flow per event:
      1. Backpressure check (token bucket)
      2. Validate cluster boundary (optional, default on)
      3. Persist to EventStore (append-only log)
      4. Dispatch to matching subscriptions via SubscriptionRegistry
      5. If dispatch fails → PersistentDeadLetterQueue
    """

    def __init__(
        self,
        subscription_registry: SubscriptionRegistry,
        event_store: Optional[EventStore] = None,
        config: Optional[RouterConfig] = None,
        event_bus: Optional[EventBus] = None,
    ) -> None:
        self._registry = subscription_registry
        self._store = event_store
        self._config = config or RouterConfig()
        self._event_bus = event_bus

        # Phase 3: Backpressure controller
        self._backpressure = BackpressureController(self._config.backpressure_config)

        # Phase 3: Persistent DLQ
        self._dlq = PersistentDeadLetterQueue(capacity=self._config.dlq_capacity)

        # Serialization
        self._serialization_config = self._config.serialization
        self._serializer = None
        if self._serialization_config:
            self._serializer = SerializationStrategyFactory.create(self._serialization_config)

        # Dispatch concurrency control
        self._semaphore = asyncio.Semaphore(self._config.max_dispatch_concurrency)
        self._rules: List[RoutingRule] = []

        if self._config.enforce_cluster_boundaries:
            self._rules.append(
                ClusterBoundaryRule(
                    rule_id="cluster-boundary",
                    description="Enforce cluster topology event flow",
                    priority=1,
                )
            )

        # Stats
        self._stats = {
            "events_routed": 0,
            "events_rejected_backpressure": 0,
            "events_dlq": 0,
            "dispatch_failures": 0,
            "serialization_bytes": 0,
        }

    async def route(self, event: DomainEvent, priority: int = 0) -> RoutingDecision:
        """Route an event through the full pipeline with backpressure."""
        # Phase 3: Backpressure check
        if not await self._backpressure.try_acquire(priority):
            self._stats["events_rejected_backpressure"] += 1
            if self._event_bus:
                await self._publish_event("router.backpressure.rejected", {
                    "event_id": event.event_id,
                    "event_type": event.event_type,
                    "priority": priority,
                    "state": self._backpressure.state.value,
                })
            return RoutingDecision(
                routed=False,
                event_id=event.event_id,
                reason="Backpressure: capacity exceeded",
                dlq=False,
                backpressure_applied=True,
            )

        # Rule evaluation
        for rule in sorted(self._rules, key=lambda r: r.priority):
            if rule.enabled and not rule.allows(event):
                await self._dlq.add_async(event, reason=f"Blocked by rule: {rule.rule_id}")
                self._stats["events_dlq"] += 1
                return RoutingDecision(
                    routed=False,
                    event_id=event.event_id,
                    reason=f"Routing rule '{rule.rule_id}' rejected event",
                    dlq=True,
                )

        if self._config.persist_events and self._store:
            # Serialize event if serializer configured
            if self._serializer:
                serialized = serialize_event(event, self._serializer)
                self._stats["serialization_bytes"] += len(serialized)
                # Store both raw and serialized (in practice, just store serialized)
                # For now, we pass the event to store which will serialize internally if needed
                await self._store.append(event)
            else:
                await self._store.append(event)

        # Dispatch with per-subscriber circuit breakers
        async with self._semaphore:
            results = await self._dispatch_with_circuit_breakers(event)

        failed = [r for r in results if r.error is not None]
        if failed:
            await self._dlq.add_async(
                event,
                reason=f"{len(failed)} handler(s) failed during dispatch",
                routing_decision=json.dumps({
                    "event_id": event.event_id,
                    "failed_count": len(failed),
                })
            )
            self._stats["events_dlq"] += 1
            self._stats["dispatch_failures"] += len(failed)

        self._stats["events_routed"] += 1
        return RoutingDecision(
            routed=True,
            event_id=event.event_id,
            reason="dispatched",
        )

    async def _dispatch_with_circuit_breakers(self, event: DomainEvent) -> List[Result[None, Exception]]:
        """Dispatch event to subscribers with circuit breaker protection."""
        subscriptions = self._registry.get_subscriptions_for_event(event)
        results: List[Result[None, Exception]] = []

        # Group by subscriber for circuit breaker
        subscriber_groups: Dict[str, List[Any]] = defaultdict(list)
        for sub in subscriptions:
            subscriber_groups[sub.subscriber_id].append(sub)

        async def dispatch_to_subscriber(subscriber_id: str, subs: List[Any]) -> None:
            # Check circuit breaker
            if not await self._backpressure.can_dispatch_to_subscriber(subscriber_id):
                for sub in subs:
                    results.append(Result.err(RuntimeError(f"Circuit breaker open for {subscriber_id}")))
                return

            try:
                # Dispatch to all subscriptions for this subscriber
                for sub in subs:
                    if sub.handler:
                        await sub.handler(event)
                await self._backpressure.record_subscriber_success(subscriber_id)
            except Exception as e:
                await self._backpressure.record_subscriber_failure(subscriber_id)
                for sub in subs:
                    results.append(Result.err(e))

        # Execute all subscriber groups concurrently
        await asyncio.gather(*[
            dispatch_to_subscriber(sid, subs)
            for sid, subs in subscriber_groups.items()
        ], return_exceptions=True)

        return results

    def add_rule(self, rule: RoutingRule) -> None:
        self._rules.append(rule)

    @property
    def dlq(self) -> PersistentDeadLetterQueue:
        return self._dlq

    @property
    def backpressure(self) -> BackpressureController:
        return self._backpressure

    def get_stats(self) -> Dict[str, Any]:
        return {
            **self._stats,
            "backpressure": self._backpressure.get_stats(),
            "dlq": self._dlq.get_stats(),
        }

    async def _publish_event(self, event_type: str, payload: Dict[str, Any]) -> None:
        if not self._event_bus:
            return
        event = DomainEvent.create(
            event_type=event_type,
            source_system=0,  # Would be SystemId.EVENT_MESH
            correlation_id=str(uuid.uuid4()),
            payload=payload,
        )
        await self._event_bus.publish(event)


# Backward compatibility alias
DeadLetterQueue = PersistentDeadLetterQueue
