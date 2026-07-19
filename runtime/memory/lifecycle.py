"""
runtime/memory/lifecycle.py
Memory lifecycle management with pruning and retention policies.

Implements:
- Retention policies based on importance and age
- Value-based memory scoring
- Automatic pruning of low-value memories
- Compression strategies for long-term storage
"""

from __future__ import annotations

import heapq
import threading
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime, timezone, timedelta, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set

from runtime.memory.semantic import MemoryRecord, SemanticIndex


# =============================================================================
# Pruning Strategies
# =============================================================================

class PruningStrategy(Enum):
    """Strategies for memory pruning."""

    AGE_BASED = "age_based"  # Remove old memories
    VALUE_BASED = "value_based"  # Remove low-value memories
    CAPACITY_BASED = "capacity_based"  # Remove to meet capacity
    HYBRID = "hybrid"  # Combine multiple factors
    LAZY = "lazy"  # Only prune when necessary
    LRU = "lru"  # Least recently used
    LFU = "lfu"  # Least frequently used
    TTL = "ttl"  # Time-to-live based


# =============================================================================
# Retention Policy
# =============================================================================

class RetentionPolicy:
    """Policy for memory retention."""

    def __init__(
        self,
        max_age_days: int = 365,
        max_count: int = 10000,
        max_storage_mb: float = 100.0,
        min_importance: float = 0.1,
        min_access_count: int = 0,
        code_retention_days: int = 730,
        doc_retention_days: int = 365,
        conversation_retention_days: int = 90,
        event_retention_days: int = 180,
        min_retention_days: Optional[int] = None,
        max_retention_days: Optional[int] = None,
        importance_threshold: Optional[float] = None,
    ) -> None:
        if max_retention_days is not None:
            max_age_days = max_retention_days
        if importance_threshold is not None:
            min_importance = importance_threshold
        self.max_age_days = max_age_days
        self.max_count = max_count
        self.max_storage_mb = max_storage_mb
        self.min_importance = min_importance
        self.min_access_count = min_access_count
        self.code_retention_days = code_retention_days
        self.doc_retention_days = doc_retention_days
        self.conversation_retention_days = conversation_retention_days
        self.event_retention_days = event_retention_days
        self._min_retention_days = min_retention_days

    @property
    def min_retention_days(self) -> int:
        return self._min_retention_days if self._min_retention_days is not None else 0

    @property
    def max_retention_days(self) -> int:
        return self.max_age_days

    @property
    def importance_threshold(self) -> float:
        return self.min_importance

    def get_max_age_for_type(self, content_type: str) -> int:
        """Get max age for specific content type."""
        if content_type.startswith("code"):
            return self.code_retention_days
        elif content_type == "documentation":
            return self.doc_retention_days
        elif content_type == "conversation":
            return self.conversation_retention_days
        elif content_type.startswith("event"):
            return self.event_retention_days
        return self.max_age_days


# =============================================================================
# Value Scorer
# =============================================================================

class ValueScorer:
    """Score the value of a memory for retention decisions."""

    def __init__(
        self,
        importance_weight: float = 0.3,
        recency_weight: float = 0.2,
        usage_weight: float = 0.3,
        uniqueness_weight: float = 0.2,
    ) -> None:
        self.weights = {
            "importance": importance_weight,
            "recency": recency_weight,
            "usage": usage_weight,
            "uniqueness": uniqueness_weight,
        }

    def score(self, record: MemoryRecord, all_records: Optional[List[MemoryRecord]] = None) -> float:
        """Calculate value score for a memory."""
        if all_records is None:
            all_records = [record]
        # Importance (check metadata fallback for compat)
        importance = record.importance_score
        if "importance" in record.metadata:
            importance = float(record.metadata["importance"])

        # Recency
        now = datetime.now(timezone.utc)
        created = record.created_at
        if created.tzinfo is None:
            created = created.replace(tzinfo=timezone.utc)
        age_days = (now - created).days
        recency = max(0.0, 1.0 - (age_days / 365))

        # Usage
        usage = min(1.0, record.access_count / 20)

        # Uniqueness (how different from other records)
        uniqueness = self._calculate_uniqueness(record, all_records)

        # Weighted combination
        value = (
            importance * self.weights["importance"] +
            recency * self.weights["recency"] +
            usage * self.weights["usage"] +
            uniqueness * self.weights["uniqueness"]
        )

        return value

    def _calculate_uniqueness(
        self,
        record: MemoryRecord,
        all_records: List[MemoryRecord],
    ) -> float:
        """Calculate how unique a record is."""
        if not all_records:
            return 1.0

        # Simple uniqueness based on content similarity
        similar_count = 0
        for other in all_records:
            if other.record_id == record.record_id:
                continue

            # Check content overlap
            content_words = set(record.content.lower().split())
            other_words = set(other.content.lower().split())

            if content_words and other_words:
                overlap = len(content_words & other_words) / len(content_words)
                if overlap > 0.8:  # Very similar
                    similar_count += 1

        # More unique = fewer similar records
        uniqueness = 1.0 / (1.0 + similar_count)
        return uniqueness


# =============================================================================
# Memory Lifecycle
# =============================================================================

class MemoryLifecycle:
    """Manages lifecycle state of a memory."""

    def __init__(
        self,
        record: Optional[MemoryRecord] = None,
        record_id: Optional[str] = None,
        created_at: Optional[datetime] = None,
        last_accessed: Optional[datetime] = None,
        access_count: int = 0,
        importance_score: float = 0.5,
    ) -> None:
        if record is None and record_id is not None:
            record = MemoryRecord(
                record_id=record_id,
                content="",
                created_at=created_at or datetime.now(timezone.utc),
                importance_score=importance_score,
            )
        self.record = record
        self.value_score: float = 0.5
        self.last_evaluated: Optional[datetime] = None
        self.compressed: bool = False
        self.compressed_content: Optional[str] = None
        self.access_count: int = access_count
        self.last_accessed: Optional[datetime] = last_accessed

    @property
    def record_id(self) -> str:
        """Get record ID."""
        return self.record.record_id if self.record else ""

    @property
    def created_at(self) -> datetime:
        """Get creation time."""
        return self.record.created_at if self.record else datetime.now(timezone.utc)

    @property
    def importance_score(self) -> float:
        """Get importance score."""
        return self.record.importance_score if self.record else 0.5

    def should_prune(self, policy: RetentionPolicy) -> bool:
        """Check if memory should be pruned."""
        if self.record is None:
            return True
        # Check age
        max_age = policy.get_max_age_for_type(self.record.content_type)
        created = self.record.created_at
        if created.tzinfo is None:
            created = created.replace(tzinfo=timezone.utc)
        age_days = (datetime.now(timezone.utc) - created).days
        if age_days > max_age:
            return True

        # Check importance
        if self.record.importance_score < policy.min_importance:
            return True

        # Check access count
        if self.record.access_count < policy.min_access_count:
            return True

        # Check value score
        if self.value_score < 0.2:
            return True

        return False

    def compress(self, compressor: Callable[[str], str]) -> None:
        """Compress memory content."""
        if not self.compressed:
            self.compressed_content = compressor(self.record.content)
            self.compressed = True

    def decompress(self) -> str:
        """Get content (decompressed if needed)."""
        if self.compressed and self.compressed_content:
            return self.compressed_content
        return self.record.content


# =============================================================================
# Lifecycle Manager
# =============================================================================

class LifecycleManager:
    """Manages memory lifecycle including pruning and retention."""

    def __init__(
        self,
        index: Optional[SemanticIndex] = None,
        policy: Optional[RetentionPolicy] = None,
        scorer: Optional[ValueScorer] = None,
        retention_policy: Optional[RetentionPolicy] = None,
        pruning_strategy: Optional[PruningStrategy] = None,
    ) -> None:
        self.index = index
        self.policy = retention_policy or policy or RetentionPolicy()
        self.scorer = scorer or ValueScorer()
        self._lifecycle: Dict[str, MemoryLifecycle] = {}
        self._lock = threading.Lock()
        self._default_pruning_strategy = pruning_strategy or PruningStrategy.HYBRID

    def track(self, record: MemoryRecord) -> None:
        """Track a memory record's lifecycle."""
        self._get_lifecycle(record)

    def get_lifecycle(self, record_id: str) -> Optional[MemoryLifecycle]:
        """Get lifecycle state for a record by ID."""
        return self._lifecycle.get(record_id)

    def record_access(self, record_id: str) -> None:
        """Record an access to a memory."""
        lifecycle = self._lifecycle.get(record_id)
        if lifecycle:
            lifecycle.access_count += 1
            lifecycle.last_accessed = datetime.now(timezone.utc)

    def identify_prunable(self) -> List[str]:
        """Identify prunable records without actually pruning."""
        return self.prune(strategy=self._default_pruning_strategy, dry_run=True)

    def _get_records(self) -> List[MemoryRecord]:
        """Get records from index, or from tracked lifecycle records if no index."""
        if self.index is not None:
            with self._lock:
                return list(self.index._search_index._records.values())
        # Fallback: reconstruct from tracked lifecycle entries
        with self._lock:
            return [
                lc.record for lc in self._lifecycle.values()
                if lc.record is not None
            ]

    def evaluate_all(self) -> Dict[str, float]:
        """Evaluate all memories and update value scores."""
        records = self._get_records()

        scores = {}
        for record in records:
            lifecycle = self._get_lifecycle(record)
            lifecycle.value_score = self.scorer.score(record, records)
            lifecycle.last_evaluated = datetime.now(timezone.utc)
            scores[record.record_id] = lifecycle.value_score

        return scores

    def prune(
        self,
        strategy: PruningStrategy = PruningStrategy.HYBRID,
        dry_run: bool = False,
    ) -> List[str]:
        """Prune memories based on strategy."""
        to_prune: List[str] = []

        records = self._get_records()

        if strategy == PruningStrategy.AGE_BASED:
            to_prune = self._prune_by_age(records)
        elif strategy == PruningStrategy.VALUE_BASED:
            to_prune = self._prune_by_value(records)
        elif strategy == PruningStrategy.CAPACITY_BASED:
            to_prune = self._prune_by_capacity(records)
        elif strategy == PruningStrategy.HYBRID:
            to_prune = self._prune_hybrid(records)

        if not dry_run and self.index:
            for record_id in to_prune:
                self.index.delete(record_id)
                self._lifecycle.pop(record_id, None)

        return to_prune

    def _prune_by_age(self, records: List[MemoryRecord]) -> List[str]:
        """Prune records exceeding age limits."""
        to_prune = []

        for record in records:
            max_age = self.policy.get_max_age_for_type(record.content_type)
            created = record.created_at
            if created.tzinfo is None:
                created = created.replace(tzinfo=timezone.utc)
            age_days = (datetime.now(timezone.utc) - created).days

            if age_days > max_age:
                to_prune.append(record.record_id)

        return to_prune

    def _prune_by_value(self, records: List[MemoryRecord]) -> List[str]:
        """Prune lowest value records."""
        to_prune: List[str] = []

        # Score all records
        scored = [
            (record, self.scorer.score(record, records))
            for record in records
        ]

        # First pass: prune records with very low value scores or exceeding max age
        for record, score in scored:
            created = record.created_at
            if created.tzinfo is None:
                created = created.replace(tzinfo=timezone.utc)
            age_days = (datetime.now(timezone.utc) - created).days
            max_age = self.policy.get_max_age_for_type(record.content_type)
            if score < 0.2 or age_days > max_age:
                to_prune.append(record.record_id)

        if to_prune:
            return to_prune

        # Second pass: capacity-based pruning
        # Sort by score
        scored.sort(key=lambda x: x[1])

        # Calculate how many to prune
        total = len(records)
        target = self.policy.max_count

        if total <= target:
            return []

        to_prune_count = total - target
        return [record.record_id for record, _ in scored[:to_prune_count]]

    def _prune_by_capacity(self, records: List[MemoryRecord]) -> List[str]:
        """Prune to meet capacity constraints."""
        current_count = len(records)

        if current_count <= self.policy.max_count:
            return []

        # Need to prune
        excess = current_count - self.policy.max_count

        # Use value scoring to find candidates
        return self._prune_by_value(records)[:excess]

    def _prune_hybrid(self, records: List[MemoryRecord]) -> List[str]:
        """Hybrid pruning considering multiple factors."""
        candidates: List[Tuple[str, float]] = []

        for record in records:
            lifecycle = self._get_lifecycle(record)

            # Pruning score (higher = more likely to prune)
            score = 0.0

            # Age factor
            max_age = self.policy.get_max_age_for_type(record.content_type)
            created = record.created_at
            if created.tzinfo is None:
                created = created.replace(tzinfo=timezone.utc)
            age_days = (datetime.now(timezone.utc) - created).days
            if age_days > max_age:
                score += 100  # Definitely prune
            else:
                score += (age_days / max_age) * 30

            # Value factor (inverse)
            score += (1.0 - lifecycle.value_score) * 40

            # Importance factor (inverse)
            score += (1.0 - record.importance_score) * 20

            # Usage factor (inverse)
            score += (1.0 / (1.0 + record.access_count)) * 10

            candidates.append((record.record_id, score))

        # Sort by pruning score (descending)
        candidates.sort(key=lambda x: x[1], reverse=True)

        # Determine how many to prune
        current_count = len(records)
        if current_count <= self.policy.max_count * 0.9:  # 10% headroom
            return []

        target_count = int(self.policy.max_count * 0.9)
        prune_count = current_count - target_count

        return [record_id for record_id, _ in candidates[:prune_count]]

    def compress_old_memories(
        self,
        age_threshold_days: int = 30,
        dry_run: bool = False,
    ) -> List[str]:
        """Compress memories older than threshold."""
        compressed = []

        records = self._get_records()

        for record in records:
            created = record.created_at
            if created.tzinfo is None:
                created = created.replace(tzinfo=timezone.utc)
            age_days = (datetime.now(timezone.utc) - created).days

            if age_days > age_threshold_days:
                lifecycle = self._get_lifecycle(record)

                if not lifecycle.compressed and not dry_run:
                    # Simple compression: truncate
                    if len(record.content) > 1000:
                        compressed_content = record.content[:500] + "... [compressed]"
                        lifecycle.compress(lambda x: compressed_content)
                        compressed.append(record.record_id)

        return compressed

    def get_retention_report(self) -> Dict[str, Any]:
        """Get report on memory retention status."""
        records = self._get_records()

        total = len(records)
        by_type: Dict[str, int] = {}
        by_age: Dict[str, int] = {"fresh": 0, "aging": 0, "old": 0}
        value_distribution: Dict[str, int] = {"high": 0, "medium": 0, "low": 0}

        for record in records:
            # By type
            t = record.content_type.split(":")[0]
            by_type[t] = by_type.get(t, 0) + 1

            # By age
            created = record.created_at
            if created.tzinfo is None:
                created = created.replace(tzinfo=timezone.utc)
            age_days = (datetime.now(timezone.utc) - created).days
            if age_days < 7:
                by_age["fresh"] += 1
            elif age_days < 90:
                by_age["aging"] += 1
            else:
                by_age["old"] += 1

            # By value
            lifecycle = self._get_lifecycle(record)
            if lifecycle.value_score >= 0.7:
                value_distribution["high"] += 1
            elif lifecycle.value_score >= 0.4:
                value_distribution["medium"] += 1
            else:
                value_distribution["low"] += 1

        return {
            "total_records": total,
            "max_allowed": self.policy.max_count,
            "utilization": total / self.policy.max_count if self.policy.max_count > 0 else 0,
            "by_type": by_type,
            "by_age": by_age,
            "value_distribution": value_distribution,
            "pruning_recommended": total > self.policy.max_count * 0.95,
        }

    def _get_lifecycle(self, record: MemoryRecord) -> MemoryLifecycle:
        """Get or create lifecycle for record."""
        if record.record_id not in self._lifecycle:
            self._lifecycle[record.record_id] = MemoryLifecycle(record)
        return self._lifecycle[record.record_id]

    def run_maintenance(
        self,
        auto_prune: bool = True,
        auto_compress: bool = True,
    ) -> Dict[str, Any]:
        """Run full maintenance cycle."""
        results = {
            "evaluated": 0,
            "pruned": [],
            "compressed": [],
            "errors": [],
        }

        try:
            # Evaluate all
            scores = self.evaluate_all()
            results["evaluated"] = len(scores)

            # Prune if needed
            if auto_prune:
                pruned = self.prune(strategy=PruningStrategy.HYBRID)
                results["pruned"] = pruned

            # Compress old
            if auto_compress:
                compressed = self.compress_old_memories()
                results["compressed"] = compressed

        except Exception as e:
            results["errors"].append(str(e))

        return results
