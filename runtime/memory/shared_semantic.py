"""
runtime/memory/shared_semantic.py
Cross-session semantic memory sharing with tenant isolation.

Optimization from OPTIMIZATION_AUDIT_REPORT.md:
- Cross-session sharing: None -> Shared semantic index per tenant
- Enables knowledge transfer across sessions for same tenant
- Maintains privacy isolation between tenants
"""

from __future__ import annotations

import hashlib
import logging
import threading
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from runtime.memory.semantic import EmbeddingGenerator, MemoryRecord, RetrievalResult, SemanticIndex
from runtime.interfaces import Result

logger = logging.getLogger(__name__)


# =============================================================================
# Tenant Configuration
# =============================================================================

@dataclass(frozen=True)
class TenantConfig:
    """Configuration for a tenant's shared semantic memory."""
    tenant_id: str
    name: str
    max_records: int = 100_000
    max_dimensions: int = 384
    persistence_enabled: bool = True
    cross_session_enabled: bool = True
    min_similarity_threshold: float = 0.1
    default_top_k: int = 10
    ttl_days: int = 90
    isolation_level: str = "strict"  # strict, relaxed, shared


# =============================================================================
# Shared Semantic Index
# =============================================================================

class SharedSemanticIndex:
    """
    Shared semantic index for cross-session memory within a tenant.
    
    Features:
    - Tenant-isolated storage
    - Session-aware tagging
    - Cross-session similarity search
    - Automatic cleanup of stale entries
    - Access pattern tracking for compaction
    """
    
    def __init__(
        self,
        tenant_config: TenantConfig,
        persist_dir: Optional[Path] = None,
        embedding_generator: Optional[EmbeddingGenerator] = None,
    ) -> None:
        self._config = tenant_config
        self._persist_dir = persist_dir
        self._embedding_gen = embedding_generator or EmbeddingGenerator(
            dimensions=tenant_config.max_dimensions
        )
        
        # Core index
        self._records: Dict[str, MemoryRecord] = {}
        self._session_index: Dict[str, Set[str]] = {}  # session_id -> record_ids
        self._tag_index: Dict[str, Set[str]] = {}  # tag -> record_ids
        
        # Access tracking for compaction optimization
        self._access_counts: Dict[str, int] = {}
        self._last_accessed: Dict[str, datetime] = {}
        
        # Lock
        self._lock = threading.RLock()
        
        # Stats
        self._stats = {
            "total_records": 0,
            "total_sessions": 0,
            "cross_session_hits": 0,
            "total_searches": 0,
            "total_stores": 0,
        }
        
        # Load persisted data
        if persist_dir and tenant_config.persistence_enabled:
            self._load()
    
    @property
    def tenant_id(self) -> str:
        return self._config.tenant_id
    
    @property
    def config(self) -> TenantConfig:
        return self._config
    
    # -------------------------------------------------------------------------
    # Record Management
    # -------------------------------------------------------------------------
    
    def store(
        self,
        content: str,
        content_type: str,
        session_id: str,
        metadata: Optional[Dict[str, Any]] = None,
        tags: Optional[Set[str]] = None,
        source: str = "",
        importance: float = 0.5,
        correlation_id: Optional[str] = None,
    ) -> MemoryRecord:
        """Store a memory record in the shared index."""
        # Generate ID from content hash + session for uniqueness
        content_hash = hashlib.sha256(f"{session_id}:{content}".encode()).hexdigest()[:16]
        record_id = f"mem-{self._config.tenant_id}-{content_type}-{content_hash}"
        
        # Generate embedding
        embedding = self._embedding_gen.generate(content)
        
        # Build metadata with session tracking
        full_metadata = metadata or {}
        full_metadata["session_id"] = session_id
        full_metadata["tenant_id"] = self._config.tenant_id
        
        all_tags = set(tags or set())
        all_tags.add(f"session:{session_id}")
        all_tags.add(f"tenant:{self._config.tenant_id}")
        all_tags.add(content_type)
        
        record = MemoryRecord(
            record_id=record_id,
            content=content,
            content_type=content_type,
            embedding=embedding,
            metadata=full_metadata,
            tags=all_tags,
            source=source,
            importance_score=importance,
            correlation_id=correlation_id,
        )
        
        with self._lock:
            # Store record
            self._records[record_id] = record
            
            # Update session index
            if session_id not in self._session_index:
                self._session_index[session_id] = set()
                self._stats["total_sessions"] += 1
            self._session_index[session_id].add(record_id)
            
            # Update tag index
            for tag in all_tags:
                if tag not in self._tag_index:
                    self._tag_index[tag] = set()
                self._tag_index[tag].add(record_id)
            
            # Initialize access tracking
            self._access_counts[record_id] = 0
            self._last_accessed[record_id] = datetime.now(timezone.utc)
            
            self._stats["total_records"] = len(self._records)
            self._stats["total_stores"] += 1
            
            # Check capacity
            if len(self._records) > self._config.max_records:
                self._evict_lru()
            
            # Persist if enabled
            if self._config.persistence_enabled and self._persist_dir:
                self._persist()
        
        return record
    
    def store_batch(
        self,
        records: List[Dict[str, Any]],
        session_id: str,
    ) -> List[MemoryRecord]:
        """Efficiently store multiple records."""
        results = []
        for rec_data in records:
            record = self.store(
                content=rec_data["content"],
                content_type=rec_data.get("content_type", "general"),
                session_id=session_id,
                metadata=rec_data.get("metadata"),
                tags=rec_data.get("tags"),
                source=rec_data.get("source", ""),
                importance=rec_data.get("importance", 0.5),
                correlation_id=rec_data.get("correlation_id"),
            )
            results.append(record)
        return results
    
    def delete(self, record_id: str) -> bool:
        """Delete a record from the index."""
        with self._lock:
            record = self._records.pop(record_id, None)
            if not record:
                return False
            
            # Clean up session index
            session_id = record.metadata.get("session_id")
            if session_id and session_id in self._session_index:
                self._session_index[session_id].discard(record_id)
                if not self._session_index[session_id]:
                    del self._session_index[session_id]
            
            # Clean up tag index
            for tag in record.tags:
                if tag in self._tag_index:
                    self._tag_index[tag].discard(record_id)
                    if not self._tag_index[tag]:
                        del self._tag_index[tag]
            
            # Clean up access tracking
            self._access_counts.pop(record_id, None)
            self._last_accessed.pop(record_id, None)
            
            self._stats["total_records"] = len(self._records)
            
            if self._config.persistence_enabled and self._persist_dir:
                self._persist()
            
            return True
    
    def delete_session(self, session_id: str) -> int:
        """Delete all records for a session."""
        with self._lock:
            record_ids = self._session_index.get(session_id, set())
            count = 0
            for record_id in list(record_ids):
                if self.delete(record_id):
                    count += 1
            return count
    
    # -------------------------------------------------------------------------
    # Search & Retrieval
    # -------------------------------------------------------------------------
    
    def search(
        self,
        query: str,
        top_k: Optional[int] = None,
        min_similarity: Optional[float] = None,
        session_id: Optional[str] = None,
        include_other_sessions: bool = True,
        filters: Optional[Dict[str, Any]] = None,
    ) -> List[RetrievalResult]:
        """
        Search shared semantic index.
        
        Args:
            query: Search query text
            top_k: Maximum results (default from config)
            min_similarity: Minimum similarity threshold (default from config)
            session_id: Filter to specific session (None = all sessions)
            include_other_sessions: If session_id provided, include other sessions' results
            filters: Additional metadata filters
        """
        top_k = top_k or self._config.default_top_k
        min_similarity = min_similarity or self._config.min_similarity_threshold
        
        query_embedding = self._embedding_gen.generate(query)
        
        with self._lock:
            self._stats["total_searches"] += 1
            
            # Determine candidate record IDs
            if session_id and not include_other_sessions:
                # Search only within specific session
                candidate_ids = self._session_index.get(session_id, set())
            else:
                # Search all records (cross-session)
                candidate_ids = set(self._records.keys())
                if session_id:
                    self._stats["cross_session_hits"] += 1
            
            # Apply filters
            if filters:
                filtered_ids = set()
                for rid in candidate_ids:
                    record = self._records[rid]
                    if self._matches_filters(record, filters):
                        filtered_ids.add(rid)
                candidate_ids = filtered_ids
            
            # Score candidates
            scored: List[tuple[MemoryRecord, float]] = []
            for record_id in candidate_ids:
                record = self._records.get(record_id)
                if not record:
                    continue
                
                # Check expiration
                if self._is_expired(record):
                    continue
                
                similarity = self._embedding_gen.similarity(query_embedding, record.embedding)
                
                if similarity >= min_similarity:
                    scored.append((record, similarity))
            
            # Sort by similarity
            scored.sort(key=lambda x: x[1], reverse=True)
            
            # Update access tracking
            for record, score in scored[:top_k]:
                self._record_access(record.record_id)
            
            # Build results
            results = [
                RetrievalResult(record=record, similarity_score=score, rank=i+1)
                for i, (record, score) in enumerate(scored[:top_k])
            ]
            
            return results
    
    def search_by_embedding(
        self,
        query_embedding: List[float],
        top_k: Optional[int] = None,
        min_similarity: Optional[float] = None,
        session_id: Optional[str] = None,
        include_other_sessions: bool = True,
        filters: Optional[Dict[str, Any]] = None,
    ) -> List[RetrievalResult]:
        """Search using pre-computed embedding."""
        top_k = top_k or self._config.default_top_k
        min_similarity = min_similarity or self._config.min_similarity_threshold
        
        with self._lock:
            self._stats["total_searches"] += 1
            
            if session_id and not include_other_sessions:
                candidate_ids = self._session_index.get(session_id, set())
            else:
                candidate_ids = set(self._records.keys())
                if session_id:
                    self._stats["cross_session_hits"] += 1
            
            if filters:
                filtered_ids = set()
                for rid in candidate_ids:
                    record = self._records[rid]
                    if self._matches_filters(record, filters):
                        filtered_ids.add(rid)
                candidate_ids = filtered_ids
            
            scored: List[tuple[MemoryRecord, float]] = []
            for record_id in candidate_ids:
                record = self._records.get(record_id)
                if not record:
                    continue
                
                if self._is_expired(record):
                    continue
                
                similarity = self._embedding_gen.similarity(query_embedding, record.embedding)
                
                if similarity >= min_similarity:
                    scored.append((record, similarity))
            
            scored.sort(key=lambda x: x[1], reverse=True)
            
            for record, score in scored[:top_k]:
                self._record_access(record.record_id)
            
            return [
                RetrievalResult(record=record, similarity_score=score, rank=i+1)
                for i, (record, score) in enumerate(scored[:top_k])
            ]
    
    def get_session_records(
        self,
        session_id: str,
        limit: Optional[int] = None,
    ) -> List[MemoryRecord]:
        """Get all records for a specific session."""
        with self._lock:
            record_ids = self._session_index.get(session_id, set())
            records = [self._records[rid] for rid in record_ids if rid in self._records]
            records.sort(key=lambda r: r.created_at, reverse=True)
            
            if limit:
                records = records[:limit]
            
            for record in records:
                self._record_access(record.record_id)
            
            return records
    
    def get_by_tags(
        self,
        tags: Set[str],
        match_all: bool = True,
        limit: Optional[int] = None,
    ) -> List[MemoryRecord]:
        """Get records matching tags."""
        with self._lock:
            if not tags:
                return []
            
            if match_all:
                # Intersection of all tag sets
                tag_sets = [self._tag_index.get(tag, set()) for tag in tags]
                candidate_ids = set.intersection(*tag_sets) if tag_sets else set()
            else:
                # Union of all tag sets
                candidate_ids = set()
                for tag in tags:
                    candidate_ids.update(self._tag_index.get(tag, set()))
            
            records = [self._records[rid] for rid in candidate_ids if rid in self._records]
            records.sort(key=lambda r: r.importance_score, reverse=True)
            
            if limit:
                records = records[:limit]
            
            for record in records:
                self._record_access(record.record_id)
            
            return records
    
    # -------------------------------------------------------------------------
    # Access Tracking (for compaction optimization)
    # -------------------------------------------------------------------------
    
    def _record_access(self, record_id: str) -> None:
        """Record access for LRU tracking."""
        self._access_counts[record_id] = self._access_counts.get(record_id, 0) + 1
        self._last_accessed[record_id] = datetime.now(timezone.utc)
    
    def get_access_stats(self, record_id: str) -> Dict[str, Any]:
        """Get access statistics for a record."""
        with self._lock:
            return {
                "access_count": self._access_counts.get(record_id, 0),
                "last_accessed": self._last_accessed.get(record_id),
            }
    
    def get_least_accessed(self, limit: int = 100) -> List[str]:
        """Get least accessed record IDs (for compaction)."""
        with self._lock:
            sorted_ids = sorted(
                self._access_counts.keys(),
                key=lambda rid: (self._access_counts[rid], self._last_accessed.get(rid, datetime.min))
            )
            return sorted_ids[:limit]
    
    def get_most_accessed(self, limit: int = 100) -> List[str]:
        """Get most accessed record IDs (hot data to protect)."""
        with self._lock:
            sorted_ids = sorted(
                self._access_counts.keys(),
                key=lambda rid: self._access_counts[rid],
                reverse=True
            )
            return sorted_ids[:limit]
    
    # -------------------------------------------------------------------------
    # Maintenance
    # -------------------------------------------------------------------------
    
    def _evict_lru(self) -> int:
        """Evict least recently used records when at capacity."""
        evicted = 0
        target_count = int(self._config.max_records * 0.9)  # Evict to 90%
        
        while len(self._records) > target_count:
            lru_ids = self.get_least_accessed(limit=10)
            if not lru_ids:
                break
            
            for rid in lru_ids:
                if self.delete(rid):
                    evicted += 1
                if len(self._records) <= target_count:
                    break
        
        return evicted
    
    def evict_expired(self) -> int:
        """Remove expired records based on TTL."""
        now = datetime.now(timezone.utc)
        evicted = 0
        
        with self._lock:
            expired_ids = []
            for record_id, record in self._records.items():
                if self._is_expired(record, now):
                    expired_ids.append(record_id)
            
            for record_id in expired_ids:
                if self.delete(record_id):
                    evicted += 1
        
        return evicted
    
    def _is_expired(self, record: MemoryRecord, now: Optional[datetime] = None) -> bool:
        """Check if record is past TTL."""
        if record.expires_at:
            check_time = now or datetime.now(timezone.utc)
            return record.expires_at < check_time
        
        # Default TTL from config
        age = (now or datetime.now(timezone.utc)) - record.created_at
        return age > timedelta(days=self._config.ttl_days)
    
    def _matches_filters(self, record: MemoryRecord, filters: Dict[str, Any]) -> bool:
        """Check if record matches metadata filters."""
        for key, value in filters.items():
            if key == "content_type":
                if record.content_type != value:
                    return False
            elif key == "tags":
                if isinstance(value, (list, set)):
                    if not all(tag in record.tags for tag in value):
                        return False
                elif value not in record.tags:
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
    
    # -------------------------------------------------------------------------
    # Persistence
    # -------------------------------------------------------------------------
    
    def _persist(self) -> None:
        """Persist index to disk."""
        if not self._persist_dir:
            return
        
        try:
            self._persist_dir.mkdir(parents=True, exist_ok=True)
            
            # Save records
            records_file = self._persist_dir / f"{self._config.tenant_id}_records.json"
            with open(records_file, "w") as f:
                import json
                json.dump(
                    [r.to_dict() for r in self._records.values()],
                    f,
                    indent=2
                )
            
            # Save session index
            session_file = self._persist_dir / f"{self._config.tenant_id}_sessions.json"
            with open(session_file, "w") as f:
                import json
                json.dump(
                    {k: list(v) for k, v in self._session_index.items()},
                    f,
                    indent=2
                )
            
        except Exception as e:
            logger.warning(f"Failed to persist shared semantic index for tenant {self._config.tenant_id}: {e}")
    
    def _load(self) -> None:
        """Load index from disk."""
        if not self._persist_dir:
            return
        
        try:
            records_file = self._persist_dir / f"{self._config.tenant_id}_records.json"
            if records_file.exists():
                import json
                with open(records_file, "r") as f:
                    records_data = json.load(f)
                
                for data in records_data:
                    record = MemoryRecord.from_dict(data)
                    self._records[record.record_id] = record
                    
                    # Rebuild session index
                    session_id = record.metadata.get("session_id")
                    if session_id:
                        if session_id not in self._session_index:
                            self._session_index[session_id] = set()
                        self._session_index[session_id].add(record.record_id)
                    
                    # Rebuild tag index
                    for tag in record.tags:
                        if tag not in self._tag_index:
                            self._tag_index[tag] = set()
                        self._tag_index[tag].add(record.record_id)
                    
                    # Initialize access tracking
                    self._access_counts[record.record_id] = 0
                    self._last_accessed[record.record_id] = record.accessed_at
            
            # Load session index
            session_file = self._persist_dir / f"{self._config.tenant_id}_sessions.json"
            if session_file.exists():
                with open(session_file, "r") as f:
                    import json
                    session_data = json.load(f)
                    for k, v in session_data.items():
                        self._session_index[k] = set(v)
            
            self._stats["total_records"] = len(self._records)
            self._stats["total_sessions"] = len(self._session_index)
            
            logger.info(f"Loaded shared semantic index for tenant {self._config.tenant_id}: {len(self._records)} records")
            
        except Exception as e:
            logger.warning(f"Failed to load shared semantic index for tenant {self._config.tenant_id}: {e}")
    
    # -------------------------------------------------------------------------
    # Statistics
    # -------------------------------------------------------------------------
    
    def get_stats(self) -> Dict[str, Any]:
        """Get index statistics."""
        with self._lock:
            return {
                "tenant_id": self._config.tenant_id,
                "total_records": len(self._records),
                "total_sessions": len(self._session_index),
                "total_tags": len(self._tag_index),
                "cross_session_hits": self._stats["cross_session_hits"],
                "total_searches": self._stats["total_searches"],
                "total_stores": self._stats["total_stores"],
                "config": {
                    "max_records": self._config.max_records,
                    "dimensions": self._config.max_dimensions,
                    "cross_session_enabled": self._config.cross_session_enabled,
                    "isolation_level": self._config.isolation_level,
                }
            }


# =============================================================================
# Tenant Registry
# =============================================================================

class TenantSemanticRegistry:
    """
    Registry managing shared semantic indexes per tenant.
    
    Provides:
    - Tenant isolation
    - Lazy index creation
    - Cross-tenant search prevention
    - Bulk operations
    """
    
    def __init__(
        self,
        base_persist_dir: Optional[Path] = None,
        default_config: Optional[TenantConfig] = None,
    ) -> None:
        self._base_persist_dir = base_persist_dir
        self._default_config = default_config or TenantConfig(tenant_id="default", name="Default")
        self._indexes: Dict[str, SharedSemanticIndex] = {}
        self._lock = threading.RLock()
    
    def get_index(self, tenant_id: str) -> SharedSemanticIndex:
        """Get or create shared semantic index for tenant."""
        with self._lock:
            if tenant_id not in self._indexes:
                config = TenantConfig(
                    tenant_id=tenant_id,
                    name=tenant_id,
                    max_records=self._default_config.max_records,
                    max_dimensions=self._default_config.max_dimensions,
                    persistence_enabled=self._default_config.persistence_enabled,
                    cross_session_enabled=self._default_config.cross_session_enabled,
                    ttl_days=self._default_config.ttl_days,
                    isolation_level=self._default_config.isolation_level,
                )
                
                persist_dir = None
                if self._base_persist_dir and config.persistence_enabled:
                    persist_dir = self._base_persist_dir / "shared_semantic" / tenant_id
                
                self._indexes[tenant_id] = SharedSemanticIndex(
                    tenant_config=config,
                    persist_dir=persist_dir,
                )
            
            return self._indexes[tenant_id]
    
    def get_or_create_index(self, tenant_id: str, config: TenantConfig) -> SharedSemanticIndex:
        """Get or create index with specific config."""
        with self._lock:
            if tenant_id not in self._indexes:
                persist_dir = None
                if self._base_persist_dir and config.persistence_enabled:
                    persist_dir = self._base_persist_dir / "shared_semantic" / tenant_id
                
                self._indexes[tenant_id] = SharedSemanticIndex(
                    tenant_config=config,
                    persist_dir=persist_dir,
                )
            
            return self._indexes[tenant_id]
    
    def remove_index(self, tenant_id: str) -> bool:
        """Remove tenant index (e.g., on tenant deletion)."""
        with self._lock:
            if tenant_id in self._indexes:
                # Persist before removal
                self._indexes[tenant_id]._persist()
                del self._indexes[tenant_id]
                return True
            return False
    
    def search_across_tenant(
        self,
        tenant_id: str,
        query: str,
        top_k: int = 10,
        **kwargs
    ) -> List[RetrievalResult]:
        """Search within a specific tenant's shared index."""
        index = self.get_index(tenant_id)
        return index.search(query, top_k=top_k, **kwargs)
    
    def get_all_stats(self) -> Dict[str, Any]:
        """Get statistics for all tenant indexes."""
        with self._lock:
            return {
                tenant_id: index.get_stats()
                for tenant_id, index in self._indexes.items()
            }
    
    def maintenance_all(self) -> Dict[str, int]:
        """Run maintenance on all indexes."""
        results = {}
        with self._lock:
            for tenant_id, index in self._indexes.items():
                evicted = index.evict_expired()
                results[tenant_id] = evicted
        return results


# =============================================================================
# Integration with MemoryManager
# =============================================================================

class SharedSemanticMemoryManager:
    """
    Wrapper to integrate SharedSemanticIndex with MemoryManager's LTM interface.
    
    Provides the same API as SemanticIndex but with cross-session sharing.
    """
    
    def __init__(
        self,
        tenant_id: str,
        registry: TenantSemanticRegistry,
    ) -> None:
        self._tenant_id = tenant_id
        self._registry = registry
        self._index = registry.get_index(tenant_id)
    
    @property
    def tenant_id(self) -> str:
        return self._tenant_id
    
    def store(
        self,
        content: str,
        content_type: str,
        metadata: Optional[Dict[str, Any]] = None,
        tags: Optional[Set[str]] = None,
        source: str = "",
        importance: float = 0.5,
        correlation_id: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> MemoryRecord:
        """Store memory in shared index."""
        if not session_id:
            session_id = f"session-{uuid.uuid4().hex[:8]}"
        
        return self._index.store(
            content=content,
            content_type=content_type,
            session_id=session_id,
            metadata=metadata,
            tags=tags,
            source=source,
            importance=importance,
            correlation_id=correlation_id,
        )
    
    def retrieve(
        self,
        query: str,
        top_k: int = 10,
        min_similarity: float = 0.5,
        filters: Optional[Dict[str, Any]] = None,
        session_id: Optional[str] = None,
        cross_session: bool = True,
    ) -> List[RetrievalResult]:
        """Retrieve from shared index."""
        return self._index.search(
            query=query,
            top_k=top_k,
            min_similarity=min_similarity,
            session_id=session_id,
            include_other_sessions=cross_session,
            filters=filters,
        )
    
    def get_session_context(
        self,
        session_id: str,
        limit: int = 20,
    ) -> List[MemoryRecord]:
        """Get context for a specific session."""
        return self._index.get_session_records(session_id, limit=limit)
    
    def get_cross_session_insights(
        self,
        query: str,
        top_k: int = 5,
    ) -> List[RetrievalResult]:
        """Get insights from other sessions (cross-session learning)."""
        return self._index.search(
            query=query,
            top_k=top_k,
            session_id=None,  # Search all sessions
            include_other_sessions=True,
        )
    
    def get_stats(self) -> Dict[str, Any]:
        return self._index.get_stats()


# =============================================================================
# Factory
# =============================================================================

def create_shared_semantic_registry(
    persist_dir: Optional[Path] = None,
    max_records_per_tenant: int = 100_000,
    dimensions: int = 384,
    ttl_days: int = 90,
) -> TenantSemanticRegistry:
    """Create a tenant semantic registry with default configuration."""
    default_config = TenantConfig(
        tenant_id="default",
        name="Default",
        max_records=max_records_per_tenant,
        max_dimensions=dimensions,
        persistence_enabled=persist_dir is not None,
        cross_session_enabled=True,
        ttl_days=ttl_days,
    )
    
    return TenantSemanticRegistry(
        base_persist_dir=persist_dir,
        default_config=default_config,
    )