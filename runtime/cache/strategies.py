"""
runtime/cache/strategies.py
Caching strategies.

Phase 5.1: Performance Optimization
"""

from __future__ import annotations

import time
from collections import OrderedDict
from typing import Any, Dict, Generic, Optional, TypeVar

from runtime.cache.manager import CacheManager

T = TypeVar("T")


class LRUCache(CacheManager[T]):
    """Least Recently Used cache with fixed size."""

    def __init__(self, max_size: int = 100) -> None:
        super().__init__(max_size, default_ttl=None)
        self._order: Dict[str, None] = OrderedDict()

    def get(self, key: str) -> Optional[T]:
        """Get value and mark as recently used."""
        value = super().get(key)
        if value is not None:
            # Move to end (most recent)
            self._order.move_to_end(key)
        return value

    def set(
        self,
        key: str,
        value: T,
        ttl_seconds: Optional[int] = None,
    ) -> None:
        """Set value and mark as recently used."""
        super().set(key, value, ttl_seconds)
        self._order[key] = None
        self._order.move_to_end(key)

        # Evict if needed
        while len(self._cache) > self._max_size:
            lru_key = next(iter(self._order))
            del self._cache[lru_key]
            del self._order[lru_key]

    def delete(self, key: str) -> bool:
        """Delete from cache and order tracking."""
        if super().delete(key):
            if key in self._order:
                del self._order[key]
            return True
        return False


class TTLCache(CacheManager[T]):
    """Time-to-Live cache with automatic expiration."""

    def __init__(
        self,
        default_ttl_seconds: int = 300,
        max_size: int = 1000,
    ) -> None:
        super().__init__(max_size, default_ttl=default_ttl_seconds)

    def cleanup_expired(self) -> int:
        """Remove expired entries."""
        now = time.time()
        expired = [
            k for k, e in self._cache.items()
            if e.expires_at and now > e.expires_at
        ]
        for k in expired:
            del self._cache[k]
        return len(expired)

    def get(self, key: str) -> Optional[T]:
        """Get value, checking TTL first."""
        # Periodic cleanup (every 100 requests)
        if (self._hits + self._misses) % 100 == 0:
            self.cleanup_expired()

        return super().get(key)


class MultiLevelCache(Generic[T]):
    """Multi-level caching (L1 in-memory, L2 shared)."""

    def __init__(
        self,
        l1_size: int = 100,
        l2_size: int = 1000,
        l2_ttl: int = 600,
    ) -> None:
        self._l1 = LRUCache[T](l1_size)
        self._l2 = TTLCache[T](l2_ttl, l2_size)
        self._l1_hits = 0
        self._l2_hits = 0
        self._misses = 0

    def get(self, key: str) -> Optional[T]:
        """Get from L1, then L2, then miss."""
        # Try L1 first
        l1_value = self._l1.get(key)
        if l1_value is not None:
            self._l1_hits += 1
            return l1_value

        # Try L2
        l2_value = self._l2.get(key)
        if l2_value is not None:
            self._l2_hits += 1
            # Promote to L1
            self._l1.set(key, l2_value)
            return l2_value

        self._misses += 1
        return None

    def set(
        self,
        key: str,
        value: T,
        l1_ttl: Optional[int] = None,
        l2_ttl: Optional[int] = None,
    ) -> None:
        """Set in both cache levels."""
        self._l1.set(key, value, l1_ttl)
        self._l2.set(key, value, l2_ttl)

    def get_stats(self) -> Dict[str, Any]:
        """Get multi-level cache statistics."""
        total = self._l1_hits + self._l2_hits + self._misses
        return {
            "l1_hits": self._l1_hits,
            "l2_hits": self._l2_hits,
            "misses": self._misses,
            "l1_hit_rate": round(self._l1_hits / total * 100, 2) if total > 0 else 0,
            "l2_hit_rate": round(self._l2_hits / total * 100, 2) if total > 0 else 0,
            "l1_size": len(self._l1._cache),
            "l2_size": len(self._l2._cache),
        }
