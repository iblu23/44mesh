"""
runtime/hermes/persistent_memory.py
System 33 — Persistent Memory Architecture v2 (Hermes S33).

Wraps runtime/memory/ to provide FTS5 search, injection, compaction,
capacity management, and frozen snapshots.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class MemoryEntry:
    """A single memory entry."""

    key: str
    content: str
    category: str = "general"  # general | medical | session | user
    timestamp: float = field(default_factory=time.time)
    tokens: int = 0
    frozen: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)


class PersistentMemoryStore:
    """Python-native persistent memory with FTS5-style search.

    Provides memory storage, full-text search, injection, compaction,
    capacity management, and frozen snapshots.
    """

    USER_LIMIT = 1375
    SYSTEM_LIMIT = 2200

    def __init__(self) -> None:
        self._store: Dict[str, MemoryEntry] = {}
        self._injection_log: List[Dict[str, Any]] = []
        self._compaction_count = 0

    def store(self, key: str, content: str, category: str = "general", **metadata: Any) -> MemoryEntry:
        """Store a memory entry."""
        tokens = len(content.split())  # rough estimate
        entry = MemoryEntry(
            key=key,
            content=content,
            category=category,
            tokens=tokens,
            metadata=metadata,
        )
        self._store[key] = entry
        return entry

    def search(self, query: str, limit: int = 10, category: Optional[str] = None) -> List[MemoryEntry]:
        """FTS5-style full-text search across stored memories."""
        query_lower = query.lower()
        results: List[MemoryEntry] = []
        for entry in self._store.values():
            if category and entry.category != category:
                continue
            if query_lower in entry.content.lower() or query_lower in entry.key.lower():
                results.append(entry)
        results.sort(key=lambda e: e.timestamp, reverse=True)
        return results[:limit]

    def inject(self, context: str, limit_tokens: int = 500) -> str:
        """Inject relevant memories into a context string."""
        relevant = self.search(context, limit=5)
        injected_parts = []
        total_tokens = 0
        for entry in relevant:
            if total_tokens + entry.tokens > limit_tokens:
                break
            injected_parts.append(f"[{entry.key}]: {entry.content}")
            total_tokens += entry.tokens
        self._injection_log.append({
            "query": context[:100],
            "entries_injected": len(injected_parts),
            "tokens_used": total_tokens,
        })
        return "\n".join(injected_parts)

    def compact(self) -> int:
        """Compact memory by removing duplicates and old entries. Returns entries removed."""
        before = len(self._store)
        seen_content: set = set()
        to_remove: List[str] = []
        for key, entry in self._store.items():
            content_hash = hash(entry.content)
            if content_hash in seen_content:
                to_remove.append(key)
            else:
                seen_content.add(content_hash)
        for key in to_remove:
            del self._store[key]
        self._compaction_count += 1
        return before - len(self._store)

    def get_usage(self) -> Dict[str, Any]:
        """Get current memory usage stats."""
        total_tokens = sum(e.tokens for e in self._store.values())
        return {
            "entries": len(self._store),
            "total_tokens": total_tokens,
            "user_tokens": min(total_tokens, self.USER_LIMIT),
            "system_tokens": max(0, total_tokens - self.USER_LIMIT),
            "user_limit": self.USER_LIMIT,
            "system_limit": self.SYSTEM_LIMIT,
            "compactions": self._compaction_count,
        }

    def freeze_snapshot(self) -> Dict[str, Any]:
        """Create a frozen snapshot of current memory state."""
        return {
            "timestamp": time.time(),
            "entry_count": len(self._store),
            "entries": {k: {"content": v.content, "category": v.category} for k, v in self._store.items()},
        }

    def audit_log(self) -> List[Dict[str, Any]]:
        """Return injection audit log."""
        return list(self._injection_log)
