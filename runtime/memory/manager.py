"""
runtime/memory/manager.py
MemoryManager — unified facade for the three-tier memory architecture.

Optimizations from OPTIMIZATION_AUDIT_REPORT.md:
- GPU batch embedding inference (sentence-transformers + CUDA)
- Budget-triggered compaction (budget pressure + access patterns)
- Cross-session semantic sharing (shared index per tenant)
- Retrieval-time PII scrubbing (defense in depth)
"""

from __future__ import annotations

import threading
import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from runtime.memory.context import (
    ContextConfig,
    ContextOptimizer,
    ContextWindow,
)
from runtime.memory.episodic import Episode, EpisodicBuffer, EpisodicMemory, EventRecord
from runtime.memory.graph import (
    Entity,
    KnowledgeGraph,
    KnowledgeGraphBuilder,
    Relation,
    RelationType,
)
from runtime.memory.lifecycle import LifecycleManager, RetentionPolicy
from runtime.memory.semantic import EmbeddingGenerator, MemoryRecord, RetrievalResult, SemanticIndex
from runtime.memory.session import AgentStateSnapshot, PendingDecision, ShortTermSession
from runtime.memory.templates import TemplateStore, WorkflowTemplate
from runtime.memory.working import WorkingMemory, WorkingMemoryEntry

# Optimization imports
from runtime.memory.embeddings import EmbeddingManager, get_embedding_manager
from runtime.memory.compaction_trigger import (
    BudgetCompactionTrigger,
    CompactionConfig,
    create_budget_compaction_system,
)
from runtime.memory.shared_semantic import (
    SharedSemanticIndex,
    SharedSemanticMemoryManager,
    TenantConfig,
    TenantSemanticRegistry,
    create_shared_semantic_registry,
)
from runtime.memory.pii_scrubber import (
    PIIScrubber,
    get_default_scrubber,
    get_medical_scrubber,
    scrub_text,
)
from runtime.memory.budget_tracker import ContextBudgetTracker
from runtime.memory.compaction import CompactionManager, CompactionSettings


@dataclass
class _RecallContext:
    """Lightweight context result for recall()."""
    records: List[MemoryRecord]
    total_tokens: int
    relevance_score: float
    coverage: float


class MemoryManager:
    """
    Unified memory interface (System 7 — Persistent Memory & Context).

    Coordinates three tiers, handles promotion/demotion between tiers,
    and provides a single API surface for agents and the blackboard.

    Optimizations:
    - GPU-accelerated batch embeddings
    - Budget-triggered compaction with access pattern awareness
    - Cross-session semantic sharing per tenant
    - Retrieval-time PII scrubbing (defense in depth)
    """

    def __init__(
        self,
        persist_dir: Path,
        working_capacity: int = 100,
        working_ttl: int = 60,
        stm_ttl_hours: int = 24,
        stm_max_sessions: int = 50,
        ltm_retention: Optional[RetentionPolicy] = None,
        # Optimization configs
        tenant_id: str = "default",
        enable_gpu_embeddings: bool = True,
        embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2",
        embedding_dimensions: int = 384,
        enable_budget_compaction: bool = True,
        enable_cross_session_sharing: bool = True,
        enable_pii_scrubbing: bool = True,
        pii_context: str = "general",  # general, medical, financial
        compaction_config: Optional[CompactionConfig] = None,
        budget_tracker: Optional[ContextBudgetTracker] = None,
    ) -> None:
        self._persist_dir = persist_dir
        self._lock = threading.RLock()
        self._tenant_id = tenant_id
        self._pii_context = pii_context

        # Initialize budget tracker
        self._budget_tracker = budget_tracker or ContextBudgetTracker()

        # Tier 1: Working memory with access tracking
        self._working = WorkingMemory(
            capacity=working_capacity,
            default_ttl=working_ttl,
        )

        # Tier 2: Short-term memory
        self._sessions: Dict[str, ShortTermSession] = {}
        self._stm_ttl = timedelta(hours=stm_ttl_hours)
        self._stm_max_sessions = stm_max_sessions

        # Tier 3: Long-term memory
        ltm_dir = persist_dir / "ltm"
        ltm_dir.mkdir(parents=True, exist_ok=True)

        # Initialize embedding manager (GPU-accelerated)
        self._embedding_manager = get_embedding_manager(
            dimensions=embedding_dimensions,
            model_name=embedding_model,
        ) if enable_gpu_embeddings else None
        
        # Fallback embedding generator
        self._embedding_gen = EmbeddingGenerator(dimensions=embedding_dimensions)

        # Semantic index (original, for backward compat)
        self._semantic = SemanticIndex(
            persist_dir=ltm_dir / "semantic",
            embedding_dimensions=embedding_dimensions,
        )
        
        # Cross-session shared semantic index
        self._shared_semantic: Optional[SharedSemanticIndex] = None
        self._tenant_registry: Optional[TenantSemanticRegistry] = None
        
        if enable_cross_session_sharing:
            self._tenant_registry = create_shared_semantic_registry(
                persist_dir=ltm_dir / "shared_semantic",
                max_records_per_tenant=100_000,
                dimensions=embedding_dimensions,
                ttl_days=90,
            )
            self._shared_semantic = self._tenant_registry.get_index(tenant_id)

        # Other LTM components
        self._episodic = EpisodicMemory(persist_dir=ltm_dir / "episodic")
        self._graph = KnowledgeGraph(persist_dir=ltm_dir / "graph")
        self._lifecycle = LifecycleManager(
            index=self._semantic,
            retention_policy=ltm_retention or RetentionPolicy(),
        )
        self._templates = TemplateStore(persist_dir=ltm_dir / "templates")

        # Compaction manager
        self._compaction_manager = CompactionManager(
            settings=CompactionSettings(),
            context_window=128_000,
        )

        # Budget-triggered compaction
        self._budget_compaction: Optional[BudgetCompactionTrigger] = None
        if enable_budget_compaction:
            self._budget_compaction = create_budget_compaction_system(
                budget_tracker=self._budget_tracker,
                working_memory=self._working,
                compaction_manager=self._compaction_manager,
                config=compaction_config,
                auto_start=True,
            )

        # PII Scrubber
        self._pii_scrubber: Optional[PIIScrubber] = None
        if enable_pii_scrubbing:
            if pii_context == "medical":
                self._pii_scrubber = get_medical_scrubber()
            else:
                self._pii_scrubber = get_default_scrubber()

        self._context_optimizer = ContextOptimizer()

    # =========================================================================
    # Working Memory API
    # =========================================================================

    async def wm_set(
        self,
        key: str,
        value: Any,
        ttl: int = 60,
        agent_id: Optional[str] = None,
        correlation_id: Optional[str] = None,
        priority: int = 0,
        token_cost: int = 0,
    ) -> str:
        return self._working.set(
            key=key,
            value=value,
            ttl=ttl,
            priority=priority,
            agent_id=agent_id,
            correlation_id=correlation_id,
            token_cost=token_cost,
        )

    async def wm_get(self, key: str) -> Optional[WorkingMemoryEntry]:
        return self._working.get(key)

    async def wm_evict(self, key: str) -> bool:
        return self._working.evict(key)

    async def wm_clear(self, agent_id: Optional[str] = None) -> int:
        return self._working.clear(agent_id=agent_id)

    def wm_get_sync(self, key: str) -> Optional[WorkingMemoryEntry]:
        return self._working.get(key)

    def wm_set_sync(
        self,
        key: str,
        value: Any,
        ttl: int = 60,
        agent_id: Optional[str] = None,
        correlation_id: Optional[str] = None,
    ) -> str:
        return self._working.set(
            key=key, value=value, ttl=ttl, agent_id=agent_id, correlation_id=correlation_id
        )

    # =========================================================================
    # Short-Term Memory API
    # =========================================================================

    async def stm_create_session(
        self,
        correlation_id: str,
        token_budget: int = 100_000,
    ) -> ShortTermSession:
        with self._lock:
            self._evict_expired_sessions()
            if len(self._sessions) >= self._stm_max_sessions:
                oldest = min(self._sessions.values(), key=lambda s: s.last_active)
                await self._close_session_internal(oldest.session_id, "evicted")

            session = ShortTermSession.create(
                correlation_id=correlation_id,
                token_budget=token_budget,
            )
            self._sessions[session.session_id] = session
            return session

    async def stm_snapshot_agent(
        self,
        session_id: str,
        agent_id: str,
        state: AgentStateSnapshot,
    ) -> None:
        with self._lock:
            session = self._sessions.get(session_id)
            if session:
                session.snapshot_agent(state)

    async def stm_store_intermediate(
        self,
        session_id: str,
        task_id: str,
        result: Any,
    ) -> None:
        with self._lock:
            session = self._sessions.get(session_id)
            if session:
                session.store_intermediate(task_id, result)

    async def stm_get_session(self, session_id: str) -> Optional[ShortTermSession]:
        with self._lock:
            return self._sessions.get(session_id)

    async def stm_close_session(self, session_id: str, outcome: str) -> Episode:
        return await self._close_session_internal(session_id, outcome)

    async def _close_session_internal(self, session_id: str, outcome: str) -> Episode:
        with self._lock:
            session = self._sessions.pop(session_id, None)

        if session is None:
            raise ValueError(f"Session {session_id} not found")

        for event in session.episode_buffer:
            self._episodic._buffer.append(event)

        episode = self._episodic.create_episode(
            correlation_id=session.correlation_id,
            description=f"Session {session_id} closed with outcome: {outcome}",
            outcome=outcome,
            tags={"session", outcome},
        )

        if outcome in ("success", "failure"):
            await self._promote_to_ltm(session, episode)

        return episode

    # =========================================================================
    # Long-Term Memory API
    # =========================================================================

    async def ltm_store(
        self,
        content: str,
        content_type: str,
        metadata: Optional[Dict[str, Any]] = None,
        tags: Optional[Set[str]] = None,
        importance: float = 0.5,
        source: str = "",
        correlation_id: Optional[str] = None,
        session_id: Optional[str] = None,
    ) -> str:
        """
        Store in long-term memory.
        
        If cross-session sharing enabled and session_id provided, also stores
        in shared semantic index for cross-session retrieval.
        """
        # Store in primary semantic index
        record = self._semantic.store(
            content=content,
            content_type=content_type,
            metadata=metadata or {},
            tags=tags or set(),
            source=source,
            importance=importance,
            correlation_id=correlation_id,
        )
        self._semantic._persist()

        # Also store in shared semantic index for cross-session access
        if self._shared_semantic and session_id:
            self._shared_semantic.store(
                content=content,
                content_type=content_type,
                session_id=session_id,
                metadata=metadata,
                tags=tags,
                source=source,
                importance=importance,
                correlation_id=correlation_id,
            )

        return record.record_id

    async def ltm_store_batch(
        self,
        records: List[Dict[str, Any]],
        session_id: str,
    ) -> List[str]:
        """Efficiently store multiple records using GPU batch embeddings."""
        if not records:
            return []
        
        # Generate embeddings in batch if GPU available
        if self._embedding_manager:
            texts = [r["content"] for r in records]
            embeddings = self._embedding_manager.generate_batch(texts)
        else:
            embeddings = [self._embedding_gen.generate(r["content"]) for r in records]
        
        record_ids = []
        for i, rec_data in enumerate(records):
            metadata = rec_data.get("metadata", {})
            metadata["session_id"] = session_id
            metadata["tenant_id"] = self._tenant_id
            
            record = self._semantic.store(
                content=rec_data["content"],
                content_type=rec_data.get("content_type", "general"),
                metadata=metadata,
                tags=rec_data.get("tags"),
                source=rec_data.get("source", ""),
                importance=rec_data.get("importance", 0.5),
                correlation_id=rec_data.get("correlation_id"),
            )
            record_ids.append(record.record_id)
            
            # Also store in shared index
            if self._shared_semantic:
                self._shared_semantic.store(
                    content=rec_data["content"],
                    content_type=rec_data.get("content_type", "general"),
                    session_id=session_id,
                    metadata=metadata,
                    tags=rec_data.get("tags"),
                    source=rec_data.get("source", ""),
                    importance=rec_data.get("importance", 0.5),
                    correlation_id=rec_data.get("correlation_id"),
                )
        
        self._semantic._persist()
        return record_ids

    async def ltm_retrieve(
        self,
        query: str,
        top_k: int = 10,
        filters: Optional[Dict[str, Any]] = None,
        session_id: Optional[str] = None,
        cross_session: bool = True,
        scrub_pii: bool = True,
        min_similarity: float = 0.1,  # Lowered for CPU fallback embeddings
    ) -> List[RetrievalResult]:
        """
        Retrieve from long-term memory with optional PII scrubbing.
        
        Args:
            query: Search query
            top_k: Maximum results
            filters: Metadata filters
            session_id: Filter to specific session (if cross_session=False)
            cross_session: Search across all sessions in shared index
            scrub_pii: Apply PII scrubbing to results (defense in depth)
        """
        # Use shared semantic index if available and cross-session requested
        if self._shared_semantic and cross_session:
            results = self._shared_semantic.search(
                query=query,
                top_k=top_k,
                session_id=session_id,
                include_other_sessions=cross_session,
                filters=filters,
            )
        else:
            results = self._semantic.retrieve(
                query=query,
                top_k=top_k,
                min_similarity=0.3,
                filters=filters,
            )
        
        # Apply PII scrubbing (defense in depth)
        if scrub_pii and self._pii_scrubber:
            results = self._pii_scrubber.scrub_retrieval_results(results)
        
        # Record access for compaction optimization
        if self._budget_compaction:
            for result in results:
                self._budget_compaction.record_access(
                    key=result.record.record_id,
                    agent_id=result.record.metadata.get("agent_id"),
                    correlation_id=result.record.correlation_id,
                    token_cost=len(result.record.content) // 4,
                )
        
        return results

    async def ltm_find_episodes(
        self,
        tags: Optional[Set[str]] = None,
        outcome: Optional[str] = None,
        since: Optional[datetime] = None,
    ) -> List[Episode]:
        return self._episodic.find_episodes(
            tags=tags,
            outcome=outcome,
            since=since,
        )

    async def ltm_query_graph(
        self,
        entity_name: str,
        relation_type: Optional[RelationType] = None,
    ) -> List[Tuple[Entity, Relation]]:
        entity = self._graph.find_entity_by_name(entity_name)
        if not entity:
            return []
        relations = self._graph.get_relations(
            entity_id=entity.entity_id,
            relation_type=relation_type,
        )
        result = []
        for rel in relations:
            target = self._graph.get_entity(rel.target_id)
            if target:
                result.append((target, rel))
        return result

    async def ltm_get_template(self, template_id: str) -> Optional[WorkflowTemplate]:
        return self._templates.get(template_id)

    async def ltm_find_templates(
        self,
        task_pattern: str,
        top_k: int = 5,
    ) -> List[WorkflowTemplate]:
        return self._templates.find(task_pattern=task_pattern, top_k=top_k)

    def ltm_store_template(self, template: WorkflowTemplate) -> None:
        self._templates.store(template)

    def ltm_update_template_usage(self, template_id: str) -> None:
        self._templates.update_usage(template_id)

    def ltm_prune_templates(
        self,
        min_success_rate: float = 0.5,
        min_usage_count: int = 3,
        expiry_days: int = 30,
    ) -> List[str]:
        return self._templates.prune(
            min_success_rate=min_success_rate,
            min_usage_count=min_usage_count,
            expiry_days=expiry_days,
        )

    # =========================================================================
    # Cross-Session Semantic Sharing API
    # =========================================================================

    def get_shared_semantic_manager(self) -> Optional[SharedSemanticMemoryManager]:
        """Get manager for cross-session semantic operations."""
        if not self._shared_semantic:
            return None
        return SharedSemanticMemoryManager(
            tenant_id=self._tenant_id,
            registry=self._tenant_registry,
        )

    async def ltm_cross_session_search(
        self,
        query: str,
        top_k: int = 10,
        min_similarity: Optional[float] = None,
    ) -> List[RetrievalResult]:
        """Search across all sessions in tenant's shared index."""
        if not self._shared_semantic:
            return []
        
        # Use shared semantic's config default if not specified
        if min_similarity is None:
            min_similarity = self._shared_semantic._config.min_similarity_threshold
        
        results = self._shared_semantic.search(
            query=query,
            top_k=top_k,
            min_similarity=min_similarity,
        )
        
        if self._pii_scrubber:
            results = self._pii_scrubber.scrub_retrieval_results(results)
        
        return results

    async def ltm_get_session_context(
        self,
        session_id: str,
        limit: int = 20,
    ) -> List[MemoryRecord]:
        """Get all records for a specific session from shared index."""
        if not self._shared_semantic:
            return []
        return self._shared_semantic.get_session_records(session_id, limit=limit)

    # =========================================================================
    # Cross-Tier Operations
    # =========================================================================

    async def promote_to_stm(
        self,
        correlation_id: str,
        entry: WorkingMemoryEntry,
    ) -> None:
        with self._lock:
            for session in self._sessions.values():
                if session.correlation_id == correlation_id:
                    event = EventRecord(
                        event_id=f"evt-{uuid.uuid4().hex[:12]}",
                        event_type="working_to_stm",
                        timestamp=datetime.now(timezone.utc),
                        correlation_id=correlation_id,
                        agent_id=entry.agent_id,
                        description=f"Promoted WM key: {entry.key}",
                        data={"key": entry.key, "value": str(entry.value)[:200]},
                    )
                    session.episode_buffer.append(event)
                    session.touch()
                    return

    async def promote_to_ltm(
        self,
        session_id: str,
        outcome: str = "success",
    ) -> Episode:
        return await self._close_session_internal(session_id, outcome)

    async def _promote_to_ltm(self, session: ShortTermSession, episode: Episode) -> None:
        from runtime.memory.compression import compress_content, compress_record_metadata

        ep_outcome = episode.outcome or "unknown"
        summary = f"Session {session.session_id}: {len(session.intermediate_results)} results, "
        summary += f"{len(session.agent_states)} agents, outcome={ep_outcome}"
        summary = compress_content(summary, max_chars=500)

        metadata = compress_record_metadata({
            "session_id": session.session_id,
            "correlation_id": session.correlation_id,
            "outcome": ep_outcome,
            "agent_count": len(session.agent_states),
            "result_count": len(session.intermediate_results),
        })

        self._semantic.store(
            content=summary,
            content_type="session_summary",
            metadata=metadata,
            tags={"session", ep_outcome},
            importance=0.8 if ep_outcome == "success" else 0.5,
            correlation_id=session.correlation_id,
        )
        self._semantic._persist()

        for agent_id, snapshot in session.agent_states.items():
            entity = Entity(
                entity_id=f"agent-{agent_id}",
                name=agent_id,
                entity_type="agent",
                attributes={
                    "last_status": snapshot.status,
                    "last_task": snapshot.current_task_id,
                    "capabilities": list(snapshot.capabilities_used),
                },
            )
            self._graph.add_entity(entity)
        self._graph._persist()

    async def recall(
        self,
        query: str,
        token_budget: int = 4000,
        min_relevance: float = 0.15,  # Lowered for CPU fallback embeddings
        cross_session: bool = True,
        scrub_pii: bool = True,
    ) -> _RecallContext:
        """
        Recall relevant context from all memory tiers with PII scrubbing.
        """
        # Semantic retrieval
        if self._shared_semantic and cross_session:
            semantic_results = self._shared_semantic.search(
                query=query,
                top_k=10,
                min_similarity=min_relevance,
            )
        else:
            semantic_results = self._semantic.retrieve(
                query=query,
                top_k=10,
                min_similarity=min_relevance,
            )

        # Episodic retrieval
        similar_episodes = self._episodic.get_similar_episodes(
            description_query=query,
            top_k=5,
        )

        episodic_records: List[MemoryRecord] = []
        for ep, score in similar_episodes:
            ep_outcome = ep.outcome or "unknown"
            ep_tags = set(ep.tags)
            record = MemoryRecord(
                record_id=f"ep-{ep.episode_id}",
                content=ep.description,
                embedding=self._embedding_gen.generate(ep.description),
                metadata={
                    "episode_id": ep.episode_id,
                    "outcome": ep_outcome,
                    "content_type": "episode",
                    "tags": list(ep_tags),
                    "importance": score,
                },
                created_at=datetime.now(timezone.utc),
            )
            episodic_records.append(record)

        all_records: List[MemoryRecord] = []
        for result in semantic_results:
            all_records.append(result.record)
        all_records.extend(episodic_records)

        # Apply PII scrubbing to all retrieved records
        if scrub_pii and self._pii_scrubber:
            # Convert to RetrievalResult for scrubbing
            temp_results = [
                RetrievalResult(record=r, similarity_score=1.0, rank=i)
                for i, r in enumerate(all_records)
            ]
            scrubbed = self._pii_scrubber.scrub_retrieval_results(temp_results)
            all_records = [r.record for r in scrubbed]

        total_tokens = 0
        selected: List[MemoryRecord] = []
        for record in all_records:
            record_tokens = len(record.content) // 4
            if total_tokens + record_tokens > token_budget:
                break
            selected.append(record)
            total_tokens += record_tokens

        context = _RecallContext(
            records=selected,
            total_tokens=total_tokens,
            relevance_score=0.5,
            coverage=min(1.0, len(selected) / max(len(all_records), 1)),
        )

        for record in context.records[:5]:
            self._working.set(
                key=f"recall:{record.record_id}",
                value=record.content,
                ttl=120,
                priority=5,
            )

        return context

    # =========================================================================
    # Maintenance & Optimization APIs
    # =========================================================================

    def sweep_working(self) -> int:
        return self._working.sweep()

    def run_ltm_maintenance(self) -> Dict[str, Any]:
        return self._lifecycle.run_maintenance()

    def trigger_compaction(
        self,
        reason: str = "Manual trigger",
        force_full: bool = False,
    ) -> Optional[Any]:
        """Manually trigger compaction."""
        if self._budget_compaction:
            return self._budget_compaction.force_compaction(reason)
        return None

    def get_compaction_candidates(self, limit: int = 50) -> List[str]:
        """Get working memory keys eligible for compaction."""
        if self._budget_compaction:
            return self._budget_compaction.get_compaction_candidates(limit)
        return []

    def get_protected_keys(self, limit: int = 50) -> List[str]:
        """Get hot working memory keys protected from compaction."""
        if self._budget_compaction:
            return self._budget_compaction.get_protected_keys(limit)
        return []

    def get_embedding_stats(self) -> Dict[str, Any]:
        """Get GPU embedding performance statistics."""
        if self._embedding_manager:
            return self._embedding_manager.get_stats()
        return {"gpu_available": False, "using_cpu_fallback": True}

    def get_budget_stats(self) -> Dict[str, Any]:
        """Get budget utilization and compaction trigger stats."""
        stats = {
            "budget_utilization": self._budget_tracker.get_total_utilization(),
            "budget_warnings": self._budget_tracker.get_warnings(),
            "budget_breakdown": {
                k: {
                    "allocated": v.allocated,
                    "used": v.used,
                    "utilization": v.utilization,
                }
                for k, v in self._budget_tracker.get_usage().items()
            },
        }
        
        if self._budget_compaction:
            stats["compaction"] = self._budget_compaction.get_stats()
        
        return stats

    def get_shared_semantic_stats(self) -> Dict[str, Any]:
        """Get cross-session semantic sharing statistics."""
        if self._shared_semantic:
            return self._shared_semantic.get_stats()
        return {"enabled": False}

    def _evict_expired_sessions(self) -> None:
        now = datetime.now(timezone.utc)
        expired = [
            sid for sid, session in self._sessions.items()
            if now - session.last_active > self._stm_ttl
        ]
        for sid in expired:
            self._sessions.pop(sid, None)

    # =========================================================================
    # Properties
    # =========================================================================

    @property
    def working_memory(self) -> WorkingMemory:
        return self._working

    @property
    def semantic_index(self):
        return self._semantic

    @property
    def episodic_memory(self):
        return self._episodic

    @property
    def knowledge_graph(self):
        return self._graph

    @property
    def template_store(self):
        return self._templates

    @property
    def lifecycle_manager(self):
        return self._lifecycle

    @property
    def budget_tracker(self):
        return self._budget_tracker

    @property
    def compaction_trigger(self):
        return self._budget_compaction

    @property
    def tenant_id(self) -> str:
        return self._tenant_id

    def get_stats(self) -> Dict[str, Any]:
        stats = {
            "working": {
                "size": self._working.size,
                "capacity": self._working.capacity,
            },
            "stm": {
                "active_sessions": len(self._sessions),
                "max_sessions": self._stm_max_sessions,
            },
            "ltm": {
                "semantic": self._semantic.get_stats(),
                "episodic": {"total_episodes": len(self._episodic._episodes)},
                "templates": len(self._templates.all()),
            },
        }
        
        # Add optimization stats
        stats["optimizations"] = {
            "gpu_embeddings": self.get_embedding_stats(),
            "budget_compaction": self.get_budget_stats() if self._budget_compaction else {"enabled": False},
            "cross_session_sharing": self.get_shared_semantic_stats(),
            "pii_scrubbing": {"enabled": self._pii_scrubber is not None, "context": self._pii_context},
        }
        
        return stats

    def shutdown(self) -> None:
        """Graceful shutdown of background tasks."""
        if self._budget_compaction:
            self._budget_compaction.stop_monitoring()
        
        # Persist all indexes
        self._semantic._persist()
        if self._shared_semantic:
            self._shared_semantic._persist()
        self._episodic._persist()
        self._graph._persist()
        self._templates._persist()


def create_memory_manager(
    persist_dir: Path,
    tenant_id: str = "default",
    **kwargs
) -> MemoryManager:
    """Factory function to create MemoryManager with optimizations enabled."""
    return MemoryManager(
        persist_dir=persist_dir,
        tenant_id=tenant_id,
        **kwargs
    )