"""
runtime/memory/context.py
Context optimization and assembly for relevance-based retrieval.

Implements:
- Context window management
- Relevance scoring and ranking
- Context assembly strategies
- Token budget optimization
"""

from __future__ import annotations

from datetime import datetime, timezone
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from runtime.memory.semantic import MemoryRecord, RetrievalResult


# =============================================================================
# Context Window
# =============================================================================

class ContextWindow:
    """A window of context with metadata."""

    def __init__(
        self,
        records: List[MemoryRecord] = None,
        total_tokens: int = 0,
        relevance_score: float = 0.0,
        coverage: float = 0.0,
        max_tokens: int = 4000,
        current_tokens: int = 0,
        reserved_tokens: int = 0,
    ) -> None:
        self.records = records or []
        self.total_tokens = total_tokens
        self.relevance_score = relevance_score
        self.coverage = coverage
        self._max_tokens = max_tokens
        self._current_tokens = current_tokens
        self._reserved_tokens = reserved_tokens

    @property
    def max_tokens(self) -> int:
        return self._max_tokens

    @property
    def current_tokens(self) -> int:
        return self._current_tokens

    @property
    def reserved_tokens(self) -> int:
        return self._reserved_tokens

    @property
    def available_tokens(self) -> int:
        return self._max_tokens - self._current_tokens - self._reserved_tokens

    def to_prompt_context(self, max_records: int = 10) -> str:
        """Convert to prompt-friendly context string."""
        parts = []
        for record in self.records[:max_records]:
            if record.content_type.startswith("code"):
                parts.append(f"```\n{record.content}\n```")
            else:
                parts.append(record.content)
        return "\n\n".join(parts)


# =============================================================================
# Relevance Scorer
# =============================================================================

class RelevanceScorer:
    """Score relevance of memories to queries."""

    def __init__(
        self,
        recency_weight: float = 0.3,
        importance_weight: float = 0.2,
        similarity_weight: float = 0.4,
        usage_weight: float = 0.1,
    ) -> None:
        self.weights = {
            "recency": recency_weight,
            "importance": importance_weight,
            "similarity": similarity_weight,
            "usage": usage_weight,
        }

    def score(
        self,
        result: RetrievalResult,
        query: str = "",
        query_embedding: Optional[List[float]] = None,
    ) -> float:
        """Calculate composite relevance score.

        Accepts either a RetrievalResult + query string,
        or a MemoryRecord + query_embedding vector (compatibility).
        """
        # Handle compatibility: result can be a MemoryRecord
        if isinstance(result, MemoryRecord):
            record = result
            if query_embedding is not None:
                from runtime.memory.semantic import EmbeddingGenerator
                emb_gen = EmbeddingGenerator()
                similarity = emb_gen.similarity(query_embedding, record.embedding)
            else:
                similarity = 0.5
        else:
            record = result.record
            similarity = result.similarity_score

        # Recency score (exponential decay)
        from datetime import datetime, timezone

        now = datetime.now(timezone.utc)
        created = record.created_at
        if created.tzinfo is None:
            created = created.replace(tzinfo=timezone.utc)
        age_hours = (now - created).total_seconds() / 3600
        recency = max(0.0, 1.0 - (age_hours / 168))  # Decay over 1 week

        # Importance score (direct)
        importance = record.importance_score

        # Usage score (normalized access count)
        usage = min(1.0, record.access_count / 10)

        # Weighted combination
        score = (
            similarity * self.weights["similarity"] +
            recency * self.weights["recency"] +
            importance * self.weights["importance"] +
            usage * self.weights["usage"]
        )

        return score

    def rank_results(
        self,
        results: List[RetrievalResult],
        query: str,
    ) -> List[Tuple[RetrievalResult, float]]:
        """Rank results by relevance."""
        scored = [(r, self.score(r, query)) for r in results]
        scored.sort(key=lambda x: x[1], reverse=True)
        return scored


# =============================================================================
# Context Config
# =============================================================================

class ContextConfig:
    """Configuration for context assembly."""

    def __init__(
        self,
        max_tokens: int = 4000,
        max_records: int = 20,
        min_relevance: float = 0.7,
        prefer_recent: bool = True,
        deduplicate: bool = True,
        include_metadata: bool = True,
        max_context_tokens: Optional[int] = None,
        relevance_threshold: Optional[float] = None,
        recency_weight: Optional[float] = None,
        importance_weight: Optional[float] = None,
        similarity_weight: Optional[float] = None,
    ) -> None:
        if max_context_tokens is not None:
            max_tokens = max_context_tokens
        if relevance_threshold is not None:
            min_relevance = relevance_threshold
        self.max_tokens = max_tokens
        self.max_records = max_records
        self.min_relevance = min_relevance
        self.prefer_recent = prefer_recent
        self.deduplicate = deduplicate
        self.include_metadata = include_metadata
        self._recency_weight = recency_weight
        self._importance_weight = importance_weight
        self._similarity_weight = similarity_weight

    @property
    def max_context_tokens(self) -> int:
        return self.max_tokens

    @property
    def relevance_threshold(self) -> float:
        return self.min_relevance

    @property
    def recency_weight(self) -> Optional[float]:
        return self._recency_weight

    @property
    def importance_weight(self) -> Optional[float]:
        return self._importance_weight

    @property
    def similarity_weight(self) -> Optional[float]:
        return self._similarity_weight


# =============================================================================
# Context Assembler
# =============================================================================

class ContextAssembler:
    """Assemble context from retrieved memories."""

    def __init__(self, config: Optional[ContextConfig] = None) -> None:
        self.config = config or ContextConfig()
        self.scorer = RelevanceScorer()

    def assemble(
        self,
        query: Optional[str] = None,
        results: Optional[List[RetrievalResult]] = None,
        existing_context: Optional[List[MemoryRecord]] = None,
        semantic: Optional[List[MemoryRecord]] = None,
        episodic: Optional[List[Any]] = None,
        entities: Optional[List[Any]] = None,
    ) -> ContextWindow:
        """Assemble optimal context window.

        Accepts either (query, results) or keyword args:
        semantic, episodic, entities (compatibility).
        """
        # Handle compatibility keyword args
        if results is None:
            results = []
            if semantic:
                for i, m in enumerate(semantic):
                    results.append(RetrievalResult(record=m, similarity_score=0.7, rank=i))
            if episodic:
                for i, ep in enumerate(episodic):
                    if isinstance(ep, MemoryRecord):
                        results.append(RetrievalResult(record=ep, similarity_score=0.6, rank=len(results)))
                    elif hasattr(ep, 'description'):
                        from runtime.memory.semantic import EmbeddingGenerator
                        emb_gen = EmbeddingGenerator()
                        record = MemoryRecord(
                            record_id=f"ep-{getattr(ep, 'episode_id', i)}",
                            content=getattr(ep, 'description', str(ep)),
                            embedding=emb_gen.generate(getattr(ep, 'description', str(ep))),
                            created_at=getattr(ep, 'start_time', datetime.now(timezone.utc)),
                        )
                        results.append(RetrievalResult(record=record, similarity_score=0.6, rank=len(results)))
            if entities:
                for i, ent in enumerate(entities):
                    if isinstance(ent, MemoryRecord):
                        results.append(RetrievalResult(record=ent, similarity_score=0.5, rank=len(results)))
                    elif hasattr(ent, 'name'):
                        from runtime.memory.semantic import EmbeddingGenerator
                        emb_gen = EmbeddingGenerator()
                        record = MemoryRecord(
                            record_id=f"ent-{getattr(ent, 'entity_id', i)}",
                            content=getattr(ent, 'name', str(ent)),
                            embedding=emb_gen.generate(getattr(ent, 'name', str(ent))),
                            created_at=getattr(ent, 'created_at', datetime.now(timezone.utc)),
                        )
                        results.append(RetrievalResult(record=record, similarity_score=0.5, rank=len(results)))
            query = query or ""
        # Score and rank
        ranked = self.scorer.rank_results(results, query)

        # Filter by minimum relevance
        filtered = [(r, s) for r, s in ranked if s >= self.config.min_relevance]

        # Deduplicate if enabled
        if self.config.deduplicate:
            seen_hashes = set()
            deduplicated = []
            for result, score in filtered:
                content_hash = hash(result.record.content[:100])
                if content_hash not in seen_hashes:
                    seen_hashes.add(content_hash)
                    deduplicated.append((result, score))
            filtered = deduplicated

        # Build context within token budget
        selected: List[MemoryRecord] = []
        total_tokens = 0

        # Add existing context first if provided
        if existing_context:
            for record in existing_context:
                record_tokens = len(record.content) // 4  # Rough estimate
                if total_tokens + record_tokens > self.config.max_tokens:
                    break
                selected.append(record)
                total_tokens += record_tokens

        # Add new results
        for result, score in filtered:
            if len(selected) >= self.config.max_records:
                break

            record = result.record
            record_tokens = len(record.content) // 4

            if total_tokens + record_tokens > self.config.max_tokens:
                break

            selected.append(record)
            total_tokens += record_tokens

        # Calculate window metrics
        avg_relevance = sum(s for _, s in filtered[:len(selected)]) / max(len(selected), 1)
        coverage = min(1.0, len(selected) / max(len(filtered), 1))

        return ContextWindow(
            records=selected,
            total_tokens=total_tokens,
            relevance_score=avg_relevance,
            coverage=coverage,
        )

    def optimize_for_query(
        self,
        query: str,
        memories: List[MemoryRecord],
    ) -> ContextWindow:
        """Directly optimize context from memories without prior retrieval."""
        # Convert to retrieval results with mock scores
        results = [
            RetrievalResult(record=m, similarity_score=0.5, rank=i)
            for i, m in enumerate(memories)
        ]

        return self.assemble(query, results)


# =============================================================================
# Context Optimizer
# =============================================================================

class ContextOptimizer:
    """High-level context optimization with memory integration."""

    def __init__(
        self,
        assembler: Optional[ContextAssembler] = None,
        config: Optional[ContextConfig] = None,
    ) -> None:
        if config is not None and assembler is None:
            assembler = ContextAssembler(config)
        self.assembler = assembler or ContextAssembler()

    def build_context(
        self,
        query: str,
        semantic_results: List[RetrievalResult],
        episodic_context: Optional[List[MemoryRecord]] = None,
        graph_context: Optional[List[MemoryRecord]] = None,
    ) -> ContextWindow:
        """Build optimized context from multiple sources."""
        # Combine all sources
        all_results = list(semantic_results)

        if episodic_context:
            for record in episodic_context:
                all_results.append(RetrievalResult(record, similarity_score=0.6, rank=0))

        if graph_context:
            for record in graph_context:
                all_results.append(RetrievalResult(record, similarity_score=0.5, rank=0))

        # Assemble
        return self.assembler.assemble(query, all_results)

    def optimize(
        self,
        records: List[MemoryRecord],
        query: str = "",
    ) -> List[MemoryRecord]:
        """Optimize context from records (compatibility method).

        Returns list of records within token budget.
        """
        results = [
            RetrievalResult(record=m, similarity_score=0.5, rank=i)
            for i, m in enumerate(records)
        ]
        window = self.assembler.assemble(query, results)
        return window.records

    def iterative_refine(
        self,
        query: str,
        initial_window: ContextWindow,
        feedback: str,  # Feedback on initial context quality
    ) -> ContextWindow:
        """Refine context based on feedback."""
        # Simple refinement: adjust weights based on feedback
        if "too much" in feedback.lower() or "verbose" in feedback.lower():
            # Reduce max tokens
            new_config = ContextConfig(
                max_tokens=self.assembler.config.max_tokens // 2,
                max_records=self.assembler.config.max_records // 2,
            )
            self.assembler = ContextAssembler(new_config)

        elif "missing" in feedback.lower() or "need more" in feedback.lower():
            # Increase max tokens
            new_config = ContextConfig(
                max_tokens=int(self.assembler.config.max_tokens * 1.5),
                max_records=int(self.assembler.config.max_records * 1.5),
            )
            self.assembler = ContextAssembler(new_config)

        # Re-assemble
        results = [
            RetrievalResult(r, similarity_score=0.5, rank=i)
            for i, r in enumerate(initial_window.records)
        ]

        return self.assembler.assemble(query, results)
