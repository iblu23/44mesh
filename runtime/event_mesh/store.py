"""
runtime/event_mesh/store.py
System 23 — Event Intelligence Mesh: Event Persistence.

Append-only, in-process event store.
Designed as the interface that a durable backend (Postgres, Redis Streams,
Kafka) can back in production. The default InMemoryEventStore is
used for local development and tests.

All stored events are immutable. Positions are monotonically increasing
64-bit integers — identical semantics to Kafka offsets.
"""

from __future__ import annotations

import asyncio
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from runtime.interfaces import Cluster, DomainEvent, EventPriority, Result, SystemId


# =============================================================================
# Stored Event
# =============================================================================

@dataclass(frozen=True)
class StoredEvent:
    """Persistent representation of a DomainEvent with storage position."""

    position: int
    event_id: str
    event_type: str
    source_system_id: int
    source_cluster: str
    correlation_id: str
    payload: Dict[str, Any]
    priority: int
    stored_at: datetime

    @staticmethod
    def from_domain(position: int, event: DomainEvent) -> "StoredEvent":
        return StoredEvent(
            position=position,
            event_id=event.event_id,
            event_type=event.event_type,
            source_system_id=event.source_system.value,
            source_cluster=event.source_cluster.value,
            correlation_id=event.correlation_id,
            payload=dict(event.payload),
            priority=event.priority.value,
            stored_at=datetime.now(timezone.utc),
        )

    def to_domain_event(self) -> DomainEvent:
        return DomainEvent(
            event_id=self.event_id,
            event_type=self.event_type,
            timestamp=self.stored_at,
            source_system=SystemId(self.source_system_id),
            source_cluster=Cluster(self.source_cluster),
            correlation_id=self.correlation_id,
            payload=self.payload,
            priority=EventPriority(self.priority),
        )


# =============================================================================
# Event Cursor
# =============================================================================

@dataclass
class EventCursor:
    """Cursor for paginated / streaming reads from the EventStore."""

    position: int = 0
    limit: int = 100
    event_type_filter: Optional[str] = None
    source_system_filter: Optional[int] = None
    correlation_id_filter: Optional[str] = None
    from_timestamp: Optional[datetime] = None
    to_timestamp: Optional[datetime] = None


# =============================================================================
# Event Store Config
# =============================================================================

@dataclass(frozen=True)
class EventStoreConfig:
    max_events: int = 1_000_000
    backend: str = "memory"


# =============================================================================
# Event Store Interface
# =============================================================================

class EventStore:
    """
    Append-only event store.
    Default implementation is in-memory (bounded deque).
    Override append/read_from for durable backends.
    """

    def __init__(self, config: Optional[EventStoreConfig] = None) -> None:
        self._config = config or EventStoreConfig()
        self._events: List[StoredEvent] = []
        self._position: int = 0
        self._lock = asyncio.Lock()

    async def append(self, event: DomainEvent) -> Result[int, Exception]:
        """Append event; returns assigned position."""
        try:
            async with self._lock:
                if len(self._events) >= self._config.max_events:
                    self._events.pop(0)
                stored = StoredEvent.from_domain(self._position, event)
                self._events.append(stored)
                pos = self._position
                self._position += 1
            return Result.ok(pos)
        except Exception as exc:
            return Result.err(exc)

    async def read_from(self, cursor: EventCursor) -> Result[List[StoredEvent], Exception]:
        """Read events from cursor position applying filters."""
        try:
            async with self._lock:
                candidates = [e for e in self._events if e.position >= cursor.position]

            if cursor.event_type_filter:
                candidates = [e for e in candidates if e.event_type == cursor.event_type_filter]
            if cursor.source_system_filter is not None:
                candidates = [
                    e for e in candidates
                    if e.source_system_id == cursor.source_system_filter
                ]
            if cursor.correlation_id_filter:
                candidates = [
                    e for e in candidates
                    if e.correlation_id == cursor.correlation_id_filter
                ]
            if cursor.from_timestamp:
                candidates = [e for e in candidates if e.stored_at >= cursor.from_timestamp]
            if cursor.to_timestamp:
                candidates = [e for e in candidates if e.stored_at <= cursor.to_timestamp]

            return Result.ok(candidates[: cursor.limit])
        except Exception as exc:
            return Result.err(exc)

    async def get_by_id(self, event_id: str) -> Result[Optional[StoredEvent], Exception]:
        try:
            async with self._lock:
                found = next((e for e in self._events if e.event_id == event_id), None)
            return Result.ok(found)
        except Exception as exc:
            return Result.err(exc)

    async def count(self) -> int:
        async with self._lock:
            return len(self._events)

    async def head_position(self) -> int:
        async with self._lock:
            return self._position

    # ------------------------------------------------------------------
    # Synchronous wrappers for probe path and non-async callers
    # ------------------------------------------------------------------

    def append_sync(self, event: DomainEvent) -> Result[int, Exception]:
        """Synchronous wrapper around append() for probe and test paths."""
        try:
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                future = pool.submit(asyncio.run, self.append(event))
                return future.result(timeout=5.0)
        except Exception as exc:
            return Result.err(exc)

    def read_from_sync(self, cursor: EventCursor) -> Result[List[StoredEvent], Exception]:
        """Synchronous wrapper around read_from() for probe and test paths."""
        try:
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                future = pool.submit(asyncio.run, self.read_from(cursor))
                return future.result(timeout=5.0)
        except Exception as exc:
            return Result.err(exc)

    def count_sync(self) -> int:
        """Synchronous wrapper around count() for probe and test paths."""
        try:
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                future = pool.submit(asyncio.run, self.count())
                return future.result(timeout=5.0)
        except Exception:
            return 0

    def __len__(self) -> int:
        """Allow len() on EventStore for convenience."""
        return self.count_sync()
