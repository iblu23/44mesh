"""
runtime/memory/semantic.py
Semantic memory with vector-based similarity retrieval.

Implements:
- Memory record storage with embeddings
- Approximate nearest neighbor search
- Hybrid retrieval (vector + metadata filtering)
- Memory relevance scoring
- Repository-aware indexing
"""

from __future__ import annotations

import hashlib
import json
import logging
import math
import threading
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from runtime.interfaces import Result


# =============================================================================
# Memory Record
# =============================================================================

class MemoryRecord:
    """A single memory record with vector embedding."""

    def __init__(
        self,
        record_id: str = "",
        content: str = "",
        content_type: str = "",
        embedding: Optional[List[float]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        created_at: Optional[datetime] = None,
        accessed_at: Optional[datetime] = None,
        access_count: int = 0,
        importance_score: float = 0.5,
        expires_at: Optional[datetime] = None,
        tags: Optional[Set[str]] = None,
        source: str = "",
        correlation_id: Optional[str] = None,
        **kwargs: Any,
    ) -> None:
        # Handle positional compatibility: MemoryRecord(id, content, embedding, metadata, created_at)
        # Detect: 3rd arg is a list (should be embedding, not content_type)
        if isinstance(content_type, list) and embedding is None:
            embedding = content_type
            content_type = ""
        # If 4th arg (embedding position) is a dict, it's actually metadata
        if isinstance(embedding, dict) and metadata is None:
            metadata = embedding
            embedding = []
        # If 5th arg (metadata position) is a datetime, it's actually created_at
        if isinstance(metadata, datetime) and created_at is None:
            created_at = metadata
            metadata = {}

        self.record_id = record_id
        self.content = content
        self.content_type = content_type
        self.embedding = embedding or []
        self.metadata = metadata or {}
        self.created_at = created_at or datetime.now(timezone.utc)
        self.accessed_at = accessed_at or datetime.now(timezone.utc)
        self.access_count = access_count
        self.importance_score = importance_score
        self.expires_at = expires_at
        self.tags = tags or set()
        self.source = source
        self.correlation_id = correlation_id

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "record_id": self.record_id,
            "content": self.content,
            "content_type": self.content_type,
            "embedding": self.embedding,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat(),
            "accessed_at": self.accessed_at.isoformat(),
            "access_count": self.access_count,
            "importance_score": self.importance_score,
            "expires_at": self.expires_at.isoformat() if self.expires_at else None,
            "tags": list(self.tags),
            "source": self.source,
            "correlation_id": self.correlation_id,
        }

    @staticmethod
    def from_dict(data: Dict[str, Any]) -> "MemoryRecord":
        """Create from dictionary."""
        return MemoryRecord(
            record_id=data["record_id"],
            content=data["content"],
            content_type=data["content_type"],
            embedding=data["embedding"],
            metadata=data.get("metadata", {}),
            created_at=datetime.fromisoformat(data["created_at"]),
            accessed_at=datetime.fromisoformat(data["accessed_at"]),
            access_count=data.get("access_count", 0),
            importance_score=data.get("importance_score", 0.5),
            expires_at=datetime.fromisoformat(data["expires_at"]) if data.get("expires_at") else None,
            tags=set(data.get("tags", [])),
            source=data.get("source", ""),
            correlation_id=data.get("correlation_id"),
        )


# =============================================================================
# Embedding Generator
# =============================================================================

class EmbeddingGenerator:
    """Generate deterministic embeddings for text."""

    def __init__(self, dimensions: int = 256) -> None:
        self.dimensions = dimensions
        self._cache: Dict[str, List[float]] = {}
        self._lock = threading.Lock()

    def generate(self, text: str) -> List[float]:
        """Generate deterministic embedding."""
        # Check cache
        if text in self._cache:
            return self._cache[text]

        # Extract features
        import re
        features = re.findall(r"[a-z0-9_]+", text.lower())

        # Add bigrams
        if len(features) > 1:
            features.extend(
                f"{features[i]}::{features[i+1]}"
                for i in range(len(features) - 1)
            )

        # Build vector
        vector = [0.0] * self.dimensions

        for feature in features:
            digest = hashlib.sha256(feature.encode("utf-8")).digest()
            weight = 1.0 + min(len(feature), 24) / 24.0

            for offset in range(0, 8, 2):
                idx = int.from_bytes(digest[offset:offset+2], "big") % self.dimensions
                sign = 1.0 if digest[offset + 8] % 2 == 0 else -1.0
                vector[idx] += sign * weight

        # Normalize
        magnitude = math.sqrt(sum(v * v for v in vector))
        if magnitude > 0:
            vector = [round(v / magnitude, 6) for v in vector]

        with self._lock:
            self._cache[text] = vector

        return vector

    def similarity(self, a: List[float], b: List[float]) -> float:
        """Calculate cosine similarity."""
        dot = sum(x * y for x, y in zip(a, b))
        mag_a = math.sqrt(sum(x * x for x in a))
        mag_b = math.sqrt(sum(x * x for x in b))

        if mag_a == 0 or mag_b == 0:
            return 0.0

        return dot / (mag_a * mag_b)


# =============================================================================
# Similarity Search
# =============================================================================

class RetrievalResult:
    """Result from a memory retrieval."""

    def __init__(
        self,
        record: MemoryRecord,
        similarity_score: float = 0.0,
        rank: int = 0,
        score: Optional[float] = None,
        distance: Optional[float] = None,
        **kwargs: Any,
    ) -> None:
        self.record = record
        self.similarity_score = score if score is not None else similarity_score
        self.rank = rank

    @property
    def score(self) -> float:
        """Compatibility alias for similarity_score."""
        return self.similarity_score

    @property
    def distance(self) -> float:
        """Compatibility: 1 - similarity_score."""
        return 1.0 - self.similarity_score


class SimilaritySearch:
    """In-memory approximate similarity search."""

    def __init__(
        self,
        embedding_gen: Optional[EmbeddingGenerator] = None,
        query: Optional[str] = None,
        query_embedding: Optional[List[float]] = None,
        top_k: int = 10,
        threshold: float = 0.5,
        **kwargs: Any,
    ) -> None:
        self.embedding_gen = embedding_gen or EmbeddingGenerator()
        self._records: Dict[str, MemoryRecord] = {}
        self._lock = threading.Lock()
        # Store compat fields for tests that inspect them
        self.query = query
        self.query_embedding = query_embedding
        self.top_k = top_k
        self.threshold = threshold

    def index(self, record: MemoryRecord) -> None:
        """Index a memory record."""
        with self._lock:
            self._records[record.record_id] = record

    def remove(self, record_id: str) -> bool:
        """Remove a record from the index."""
        with self._lock:
            return self._records.pop(record_id, None) is not None

    def search(
        self,
        query: str,
        top_k: int = 10,
        min_similarity: float = 0.5,
        filters: Optional[Dict[str, Any]] = None,
    ) -> List[RetrievalResult]:
        """Search for similar memories."""
        query_embedding = self.embedding_gen.generate(query)
        return self.search_by_embedding(query_embedding, top_k, min_similarity, filters)

    def search_by_embedding(
        self,
        query_embedding: List[float],
        top_k: int = 10,
        min_similarity: float = 0.5,
        filters: Optional[Dict[str, Any]] = None,
    ) -> List[RetrievalResult]:
        """Search using a pre-computed embedding vector."""
        with self._lock:
            records = list(self._records.values())

        # Score all records
        scored: List[Tuple[MemoryRecord, float]] = []

        for record in records:
            # Check filters
            if filters and not self._matches_filters(record, filters):
                continue

            # Check expiration
            if record.expires_at and record.expires_at < datetime.now(timezone.utc):
                continue

            # Calculate similarity
            similarity = self.embedding_gen.similarity(query_embedding, record.embedding)

            if similarity >= min_similarity:
                scored.append((record, similarity))

        # Sort by similarity
        scored.sort(key=lambda x: x[1], reverse=True)

        # Return top_k
        return [
            RetrievalResult(record=record, similarity_score=score, rank=i+1)
            for i, (record, score) in enumerate(scored[:top_k])
        ]

    def _matches_filters(self, record: MemoryRecord, filters: Dict[str, Any]) -> bool:
        """Check if record matches filters."""
        for key, value in filters.items():
            if key == "content_type":
                if record.content_type != value:
                    return False
            elif key == "tags":
                if not all(tag in record.tags for tag in value):
                    return False
            elif key == "source":
                if record.source != value:
                    return False
            elif key == "min_importance":
                if record.importance_score < value:
                    return False
            elif key in record.metadata:
                if record.metadata[key] != value:
                    return False
            else:
                return False
        return True

    def get_stats(self) -> Dict[str, Any]:
        """Get index statistics."""
        with self._lock:
            return {
                "total_records": len(self._records),
                "dimensions": self.embedding_gen.dimensions,
            }


# =============================================================================
# Semantic Index
# =============================================================================

class SemanticIndex:
    """Persistent semantic index with repository awareness."""

    def __init__(
        self,
        persist_dir: Optional[Path] = None,
        embedding_dimensions: int = 256,
        dimensions: Optional[int] = None,
    ) -> None:
        if dimensions is not None:
            embedding_dimensions = dimensions
        self.persist_dir = persist_dir
        self.embedding_gen = EmbeddingGenerator(dimensions=embedding_dimensions)
        self._search_index = SimilaritySearch(self.embedding_gen)
        self._lock = threading.RLock()

        if persist_dir:
            self._load()

    @property
    def dimensions(self) -> int:
        """Get embedding dimensions."""
        return self.embedding_gen.dimensions

    def add(self, record: MemoryRecord) -> None:
        """Add a record to the index (compatibility method)."""
        self._search_index.index(record)
        self._persist()

    def get_stats(self) -> Dict[str, Any]:
        """Get index statistics."""
        return {
            "total_records": len(self._search_index._records),
            "dimensions": self.embedding_gen.dimensions,
        }

    def search(
        self,
        query: Optional[str] = None,
        top_k: int = 10,
        min_similarity: float = 0.0,
        filters: Optional[Dict[str, Any]] = None,
        query_embedding: Optional[List[float]] = None,
    ) -> List[MemoryRecord]:
        """Search the index (compatibility method).

        Accepts either query string or query_embedding vector.
        Returns list of MemoryRecord (not RetrievalResult).
        """
        if query_embedding is not None:
            results = self._search_index.search_by_embedding(query_embedding, top_k, min_similarity, filters)
        else:
            results = self._search_index.search(query or "", top_k, min_similarity, filters)
        return [r.record for r in results]

    def store(
        self,
        content: str,
        content_type: str,
        metadata: Optional[Dict[str, Any]] = None,
        tags: Optional[Set[str]] = None,
        source: str = "",
        importance: float = 0.5,
        expires_at: Optional[datetime] = None,
        correlation_id: Optional[str] = None,
    ) -> MemoryRecord:
        """Store a memory record."""
        # Generate ID from content hash
        content_hash = hashlib.sha256(content.encode()).hexdigest()[:16]
        record_id = f"mem-{content_type}-{content_hash}"

        # Generate embedding
        embedding = self.embedding_gen.generate(content)

        record = MemoryRecord(
            record_id=record_id,
            content=content,
            content_type=content_type,
            embedding=embedding,
            metadata=metadata or {},
            tags=tags or set(),
            source=source,
            importance_score=importance,
            expires_at=expires_at,
            correlation_id=correlation_id,
        )

        with self._lock:
            self._search_index.index(record)
            self._persist()

        return record

    def retrieve(
        self,
        query: str,
        top_k: int = 10,
        min_similarity: float = 0.5,
        filters: Optional[Dict[str, Any]] = None,
    ) -> List[RetrievalResult]:
        """Retrieve similar memories."""
        results = self._search_index.search(query, top_k, min_similarity, filters)

        # Update access stats
        with self._lock:
            for result in results:
                record = result.record
                # Create updated record
                updated = MemoryRecord(
                    record_id=record.record_id,
                    content=record.content,
                    content_type=record.content_type,
                    embedding=record.embedding,
                    metadata=record.metadata,
                    created_at=record.created_at,
                    accessed_at=datetime.now(timezone.utc),
                    access_count=record.access_count + 1,
                    importance_score=record.importance_score,
                    expires_at=record.expires_at,
                    tags=record.tags,
                    source=record.source,
                    correlation_id=record.correlation_id,
                )
                self._search_index.index(updated)

            self._persist()

        return results

    def delete(self, record_id: str) -> bool:
        """Delete a memory record."""
        with self._lock:
            result = self._search_index.remove(record_id)
            if result:
                self._persist()
            return result

    def _persist(self) -> None:
        """Persist index to disk."""
        if not self.persist_dir:
            return

        self.persist_dir.mkdir(parents=True, exist_ok=True)

        records_file = self.persist_dir / "records.json"

        with self._lock:
            records = [
                r.to_dict() for r in self._search_index._records.values()
            ]

        with open(records_file, "w") as f:
            json.dump(records, f, indent=2)

    def _load(self) -> None:
        """Load index from disk."""
        if not self.persist_dir:
            return

        records_file = self.persist_dir / "records.json"
        if not records_file.exists():
            return

        try:
            with open(records_file, "r") as f:
                records = json.load(f)

            for data in records:
                record = MemoryRecord.from_dict(data)
                self._search_index.index(record)
        except Exception as exc:
            logging.warning("Semantic memory load failed: %s", exc)


# =============================================================================
# Memory Store
# =============================================================================

class MemoryStore:
    """Unified memory store with multiple retrieval modes."""

    def __init__(
        self,
        persist_dir: Optional[Path] = None,
    ) -> None:
        self.semantic = SemanticIndex(persist_dir / "semantic" if persist_dir else None)
        self._conversational: Dict[str, List[MemoryRecord]] = {}
        self._lock = threading.Lock()

    def store_code(
        self,
        code: str,
        file_path: str,
        language: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> MemoryRecord:
        """Store code memory."""
        return self.semantic.store(
            content=code,
            content_type=f"code:{language}",
            metadata=metadata or {},
            tags={"code", language, "repository"},
            source=file_path,
            importance=0.8,  # Code is important
        )

    def store_documentation(
        self,
        content: str,
        title: str,
        source: str = "",
    ) -> MemoryRecord:
        """Store documentation."""
        return self.semantic.store(
            content=content,
            content_type="documentation",
            metadata={"title": title},
            tags={"documentation", "reference"},
            source=source,
            importance=0.7,
        )

    def store_conversation(
        self,
        message: str,
        speaker: str,
        conversation_id: str,
        correlation_id: str,
    ) -> MemoryRecord:
        """Store conversation turn."""
        record = self.semantic.store(
            content=message,
            content_type="conversation",
            metadata={"speaker": speaker, "conversation_id": conversation_id},
            tags={"conversation", speaker},
            importance=0.5,
            correlation_id=correlation_id,
        )

        # Add to conversational context
        with self._lock:
            if conversation_id not in self._conversational:
                self._conversational[conversation_id] = []
            self._conversational[conversation_id].append(record)

        return record

    def store_event(
        self,
        description: str,
        event_type: str,
        correlation_id: str,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> MemoryRecord:
        """Store event memory."""
        return self.semantic.store(
            content=description,
            content_type=f"event:{event_type}",
            metadata=metadata or {},
            tags={"event", event_type},
            importance=0.6,
            correlation_id=correlation_id,
        )

    def search_code(
        self,
        query: str,
        language: Optional[str] = None,
        top_k: int = 5,
    ) -> List[RetrievalResult]:
        """Search code memories."""
        filters = {"content_type": f"code:{language}"} if language else None
        return self.semantic.retrieve(query, top_k, filters=filters)

    def search_documentation(
        self,
        query: str,
        top_k: int = 5,
    ) -> List[RetrievalResult]:
        """Search documentation."""
        return self.semantic.retrieve(
            query, top_k, filters={"content_type": "documentation"}
        )

    def get_conversation_context(
        self,
        conversation_id: str,
        limit: int = 10,
    ) -> List[MemoryRecord]:
        """Get recent conversation context."""
        with self._lock:
            records = self._conversational.get(conversation_id, [])
            return records[-limit:] if records else []

    def get_stats(self) -> Dict[str, Any]:
        """Get memory store statistics."""
        return {
            "semantic": self.semantic._search_index.get_stats() if hasattr(self.semantic._search_index, 'get_stats') else {"count": len(self.semantic._search_index._records)},
            "conversations": len(self._conversational),
        }

    async def store(self, record: MemoryRecord) -> MemoryRecord:
        """Store a memory record (async compatibility)."""
        self.semantic.add(record)
        return record

    async def retrieve(self, record_id: str) -> Result:
        """Retrieve a memory record by ID (async compatibility)."""
        record = self.semantic._search_index._records.get(record_id)
        if record:
            return Result.ok(record)
        return Result.err(ValueError(f"Record {record_id} not found"))

    async def search(self, query_embedding: List[float], top_k: int = 10) -> Result:
        """Search memories by embedding vector (async compatibility)."""
        results = self.semantic.search(query_embedding=query_embedding, top_k=top_k)
        return Result.ok(results)
