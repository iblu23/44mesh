"""
runtime/memory/working.py
Working memory tier — in-process, LRU-evicted with TTL.

Implements:
- LRURegistry: bounded LRU cache with O(1) access
- WorkingMemoryEntry: frozen dataclass for working memory items
- WorkingMemory: TTL-aware working memory with periodic sweep
"""

from __future__ import annotations

import threading
import time
import uuid
from collections import OrderedDict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, Iterator, List, Optional


@dataclass(frozen=True)
class WorkingMemoryEntry:
    entry_id: str
    key: str
    value: Any
    token_cost: int
    created_at: datetime
    ttl_seconds: int = 60
    priority: int = 0
    agent_id: Optional[str] = None
    correlation_id: Optional[str] = None

    @property
    def expires_at(self) -> datetime:
        return self.created_at + timedelta_from_seconds(self.ttl_seconds)

    def is_expired(self, now: Optional[datetime] = None) -> bool:
        check = now or datetime.now(timezone.utc)
        return check >= self.expires_at


def timedelta_from_seconds(seconds: int):
    from datetime import timedelta
    return timedelta(seconds=seconds)


class LRURegistry:
    """Bounded LRU cache with O(1) access and eviction."""

    def __init__(self, max_size: int = 100) -> None:
        self._max_size = max_size
        self._data: OrderedDict[str, Any] = OrderedDict()
        self._lock = threading.Lock()

    def __len__(self) -> int:
        with self._lock:
            return len(self._data)

    def __contains__(self, key: str) -> bool:
        with self._lock:
            return key in self._data

    def get(self, key: str) -> Optional[Any]:
        with self._lock:
            if key not in self._data:
                return None
            self._data.move_to_end(key)
            return self._data[key]

    def put(self, key: str, value: Any) -> Optional[str]:
        """Insert or update a key. Returns evicted key if any."""
        evicted_key: Optional[str] = None
        with self._lock:
            if key in self._data:
                self._data.move_to_end(key)
                self._data[key] = value
                return None

            if len(self._data) >= self._max_size:
                evicted_key, _ = self._data.popitem(last=False)

            self._data[key] = value
        return evicted_key

    def remove(self, key: str) -> bool:
        with self._lock:
            if key in self._data:
                del self._data[key]
                return True
            return False

    def clear(self) -> int:
        with self._lock:
            count = len(self._data)
            self._data.clear()
            return count

    def keys(self) -> List[str]:
        with self._lock:
            return list(self._data.keys())

    def items(self) -> List[tuple]:
        with self._lock:
            return list(self._data.items())

    def values(self) -> List[Any]:
        with self._lock:
            return list(self._data.values())


class WorkingMemory:
    """
    Tier 1 memory: in-process, LRU-evicted with TTL.

    Contents: active context, current task, agent scratch, token budget.
    """

    def __init__(
        self,
        capacity: int = 100,
        default_ttl: int = 60,
        sweep_interval: float = 5.0,
        access_tracker: Optional[Any] = None,
    ) -> None:
        self._registry = LRURegistry(max_size=capacity)
        self._default_ttl = default_ttl
        self._sweep_interval = sweep_interval
        self._lock = threading.RLock()
        self._last_sweep = time.monotonic()
        self._access_tracker = access_tracker

    @property
    def capacity(self) -> int:
        return self._registry._max_size

    @property
    def size(self) -> int:
        return len(self._registry)

    def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None,
        priority: int = 0,
        agent_id: Optional[str] = None,
        correlation_id: Optional[str] = None,
        token_cost: int = 0,
    ) -> str:
        entry = WorkingMemoryEntry(
            entry_id=f"wm-{uuid.uuid4().hex[:12]}",
            key=key,
            value=value,
            token_cost=token_cost,
            created_at=datetime.now(timezone.utc),
            ttl_seconds=ttl or self._default_ttl,
            priority=priority,
            agent_id=agent_id,
            correlation_id=correlation_id,
        )
        self._registry.put(key, entry)
        self._maybe_sweep()
        return entry.entry_id

    def get(self, key: str) -> Optional[WorkingMemoryEntry]:
        entry = self._registry.get(key)
        if entry is None:
            return None
        if entry.is_expired():
            self._registry.remove(key)
            return None
        
        # Record access for compaction optimization
        if hasattr(self, '_access_tracker') and self._access_tracker:
            self._access_tracker.record_access(
                key=key,
                agent_id=entry.agent_id,
                correlation_id=entry.correlation_id,
                token_cost=entry.token_cost,
            )
        
        return entry

    def evict(self, key: str) -> bool:
        return self._registry.remove(key)

    def clear(self, agent_id: Optional[str] = None) -> int:
        if agent_id is None:
            return self._registry.clear()

        count = 0
        for key in list(self._registry.keys()):
            entry = self._registry.get(key)
            if entry and entry.agent_id == agent_id:
                self._registry.remove(key)
                count += 1
        return count

    def sweep(self) -> int:
        """Remove all expired entries. Returns count of evicted entries."""
        evicted = 0
        now = datetime.now(timezone.utc)
        for key in list(self._registry.keys()):
            entry = self._registry.get(key)
            if entry and entry.is_expired(now):
                self._registry.remove(key)
                evicted += 1
        self._last_sweep = time.monotonic()
        return evicted

    def _maybe_sweep(self) -> None:
        if time.monotonic() - self._last_sweep >= self._sweep_interval:
            self.sweep()

    def get_all(self) -> Dict[str, WorkingMemoryEntry]:
        result: Dict[str, WorkingMemoryEntry] = {}
        now = datetime.now(timezone.utc)
        for key in list(self._registry.keys()):
            entry = self._registry.get(key)
            if entry and not entry.is_expired(now):
                result[key] = entry
        return result

    def get_by_agent(self, agent_id: str) -> Dict[str, WorkingMemoryEntry]:
        result: Dict[str, WorkingMemoryEntry] = {}
        now = datetime.now(timezone.utc)
        for key in list(self._registry.keys()):
            entry = self._registry.get(key)
            if entry and entry.agent_id == agent_id and not entry.is_expired(now):
                result[key] = entry
        return result

    def get_by_correlation(self, correlation_id: str) -> Dict[str, WorkingMemoryEntry]:
        result: Dict[str, WorkingMemoryEntry] = {}
        now = datetime.now(timezone.utc)
        for key in list(self._registry.keys()):
            entry = self._registry.get(key)
            if entry and entry.correlation_id == correlation_id and not entry.is_expired(now):
                result[key] = entry
        return result
