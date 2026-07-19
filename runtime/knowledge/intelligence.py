"""
runtime/knowledge/intelligence.py
System 24 — Knowledge Graph Intelligence: Main Facade.

Sole graph authority. All graph writes go through this module.
Integrates schema validation, transactions, enrichment, retrieval, and reasoning.
"""

from __future__ import annotations

import asyncio
import threading
import time
import uuid
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set

from runtime.interfaces import DomainEvent, EventBus, Result, SystemId
from runtime.knowledge.enrichment import (
    ContradictionRecord,
    EnrichmentResult,
    GraphEnrichmentPipeline,
)
from runtime.knowledge.reasoning import (
    CausalPath,
    GraphReasoning,
    InferenceChain,
    ReasoningResult,
)
from runtime.knowledge.retrieval import (
    GraphRetrieval,
    PathResult,
    SearchResult,
    SubgraphResult,
)
from runtime.knowledge.schema import (
    EntityLifecycleState,
    EntityType,
    GraphEntity,
    GraphRelation,
    GraphSchema,
    Provenance,
    RelationType,
)
from runtime.knowledge.sync import GraphSyncBridge
from runtime.knowledge.transaction import GraphTransaction, TransactionResult


@dataclass
class GraphStats:
    total_entities: int = 0
    active_entities: int = 0
    total_relations: int = 0
    deprecated_entities: int = 0
    contradictions_detected: int = 0
    last_updated: Optional[datetime] = None


@dataclass
class KGMetrics:
    """Latency and throughput metrics for Knowledge Graph operations."""
    total_queries: int = 0
    total_writes: int = 0
    total_reasoning: int = 0
    query_latencies_ms: List[float] = field(default_factory=list)
    write_latencies_ms: List[float] = field(default_factory=list)
    reasoning_latencies_ms: List[float] = field(default_factory=list)
    last_query_ms: float = 0.0
    last_write_ms: float = 0.0
    last_reasoning_ms: float = 0.0
    errors: int = 0

    @property
    def avg_query_ms(self) -> float:
        return sum(self.query_latencies_ms) / len(self.query_latencies_ms) if self.query_latencies_ms else 0.0

    @property
    def p95_query_ms(self) -> float:
        if not self.query_latencies_ms:
            return 0.0
        sorted_lat = sorted(self.query_latencies_ms)
        idx = int(len(sorted_lat) * 0.95)
        return sorted_lat[min(idx, len(sorted_lat) - 1)]

    @property
    def p99_query_ms(self) -> float:
        if not self.query_latencies_ms:
            return 0.0
        sorted_lat = sorted(self.query_latencies_ms)
        idx = int(len(sorted_lat) * 0.99)
        return sorted_lat[min(idx, len(sorted_lat) - 1)]

    @property
    def avg_write_ms(self) -> float:
        return sum(self.write_latencies_ms) / len(self.write_latencies_ms) if self.write_latencies_ms else 0.0


class KnowledgeGraphIntelligence:
    """
    System 24 — Knowledge Graph Intelligence.

    The sole authority for graph writes. Validates, enriches, and
    serves knowledge graph queries for all upstream systems.
    """

    def __init__(self, event_bus: Optional[EventBus] = None) -> None:
        self._schema = GraphSchema()
        self._enrichment = GraphEnrichmentPipeline(self._schema)
        self._retrieval = GraphRetrieval()
        self._reasoning = GraphReasoning()
        self._sync_bridge = GraphSyncBridge(self._schema)
        self._event_bus = event_bus

        self._entities: Dict[str, GraphEntity] = {}
        self._relations: List[GraphRelation] = []
        self._entities_by_name: Dict[str, str] = {}
        self._lock = asyncio.Lock()
        self._initialized = False
        self._metrics = KGMetrics()
        self._metrics_lock = threading.Lock()

    def get_metrics(self) -> KGMetrics:
        """Return a snapshot of KG performance metrics."""
        with self._metrics_lock:
            return KGMetrics(
                total_queries=self._metrics.total_queries,
                total_writes=self._metrics.total_writes,
                total_reasoning=self._metrics.total_reasoning,
                query_latencies_ms=list(self._metrics.query_latencies_ms[-1000:]),
                write_latencies_ms=list(self._metrics.write_latencies_ms[-1000:]),
                reasoning_latencies_ms=list(self._metrics.reasoning_latencies_ms[-1000:]),
                last_query_ms=self._metrics.last_query_ms,
                last_write_ms=self._metrics.last_write_ms,
                last_reasoning_ms=self._metrics.last_reasoning_ms,
                errors=self._metrics.errors,
            )

    async def initialize(self) -> Result[None, Exception]:
        self._initialized = True
        return Result.ok(None)

    async def shutdown(self) -> Result[None, Exception]:
        self._initialized = False
        return Result.ok(None)

    def begin_transaction(self) -> GraphTransaction:
        return GraphTransaction(self._schema)

    async def commit_transaction(self, txn: GraphTransaction) -> Result[TransactionResult, Exception]:
        if not txn.commit().committed:
            with self._metrics_lock:
                self._metrics.errors += 1
            return Result.err(RuntimeError("Transaction commit failed"))

        t0 = time.perf_counter()
        async with self._lock:
            result = TransactionResult(
                transaction_id=txn.transaction_id,
                committed=True,
            )
            ops = txn.get_ops()
            for op in ops:
                if op.op_type == "add_entity" and op.entity:
                    entity = op.entity
                    existing_id = self._entities_by_name.get(entity.canonical_name)
                    if existing_id:
                        existing = self._entities[existing_id]
                        existing.updated_at = datetime.now(timezone.utc)
                        existing.version += 1
                        existing.attributes.update(entity.attributes)
                        existing.tags.update(entity.tags)
                        result.entities_committed += 1
                    else:
                        self._entities[entity.entity_id] = entity
                        self._entities_by_name[entity.canonical_name] = entity.entity_id
                        result.entities_committed += 1

                elif op.op_type == "add_relation" and op.relation:
                    self._relations.append(op.relation)
                    result.relations_committed += 1

            if self._event_bus:
                await self._publish_event(
                    "graph.entity.committed",
                    {"transaction_id": txn.transaction_id,
                     "entities": result.entities_committed,
                     "relations": result.relations_committed},
                )

            elapsed_ms = (time.perf_counter() - t0) * 1000
            with self._metrics_lock:
                self._metrics.total_writes += 1
                self._metrics.write_latencies_ms.append(elapsed_ms)
                self._metrics.last_write_ms = elapsed_ms

            return Result.ok(result)

    async def add_entity(self, entity: GraphEntity) -> Result[GraphEntity, Exception]:
        txn = self.begin_transaction()
        add_result = txn.add_entity(entity)
        if not add_result.is_ok:
            return Result.err(add_result.error)
        commit_result = await self.commit_transaction(txn)
        if not commit_result.is_ok:
            return Result.err(commit_result.error)
        return Result.ok(entity)

    async def add_relation(self, relation: GraphRelation) -> Result[GraphRelation, Exception]:
        txn = self.begin_transaction()
        add_result = txn.add_relation(relation)
        if not add_result.is_ok:
            return Result.err(add_result.error)
        commit_result = await self.commit_transaction(txn)
        if not commit_result.is_ok:
            return Result.err(commit_result.error)
        return Result.ok(relation)

    def query(
        self,
        entity_type: Optional[EntityType] = None,
        tags: Optional[Set[str]] = None,
        name_pattern: Optional[str] = None,
        source_file: Optional[str] = None,
        limit: int = 100,
    ) -> List[SearchResult]:
        t0 = time.perf_counter()
        results = self._retrieval.query(
            self._entities, entity_type, tags, name_pattern, source_file, limit,
        )
        elapsed_ms = (time.perf_counter() - t0) * 1000
        with self._metrics_lock:
            self._metrics.total_queries += 1
            self._metrics.query_latencies_ms.append(elapsed_ms)
            self._metrics.last_query_ms = elapsed_ms
        return results

    def find_path(self, source_id: str, target_id: str, max_depth: int = 5) -> PathResult:
        t0 = time.perf_counter()
        result = self._retrieval.find_path(
            self._entities, self._relations, source_id, target_id, max_depth,
        )
        elapsed_ms = (time.perf_counter() - t0) * 1000
        with self._metrics_lock:
            self._metrics.total_queries += 1
            self._metrics.query_latencies_ms.append(elapsed_ms)
            self._metrics.last_query_ms = elapsed_ms
        return result

    def get_subgraph(self, root_entity_id: str, depth: int = 2) -> SubgraphResult:
        t0 = time.perf_counter()
        result = self._retrieval.get_subgraph(
            self._entities, self._relations, root_entity_id, depth,
        )
        elapsed_ms = (time.perf_counter() - t0) * 1000
        with self._metrics_lock:
            self._metrics.total_queries += 1
            self._metrics.query_latencies_ms.append(elapsed_ms)
            self._metrics.last_query_ms = elapsed_ms
        return result

    def semantic_search(self, query_embedding: List[float], top_k: int = 10) -> List[SearchResult]:
        t0 = time.perf_counter()
        results = self._retrieval.semantic_search(self._entities, query_embedding, top_k)
        elapsed_ms = (time.perf_counter() - t0) * 1000
        with self._metrics_lock:
            self._metrics.total_queries += 1
            self._metrics.query_latencies_ms.append(elapsed_ms)
            self._metrics.last_query_ms = elapsed_ms
        return results

    def run_reasoning(self, entity_id: str, max_depth: int = 4) -> ReasoningResult:
        t0 = time.perf_counter()
        chains = self._reasoning.run_inference(
            self._entities, self._relations, entity_id, max_depth,
        )
        elapsed_ms = (time.perf_counter() - t0) * 1000
        with self._metrics_lock:
            self._metrics.total_reasoning += 1
            self._metrics.reasoning_latencies_ms.append(elapsed_ms)
            self._metrics.last_reasoning_ms = elapsed_ms
        return ReasoningResult(inference_chains=chains)

    def find_causal_paths(self, cause_id: str, effect_id: str) -> List[CausalPath]:
        return self._reasoning.find_causal_paths(
            self._entities, self._relations, cause_id, effect_id,
        )

    def ingest_event(self, event: DomainEvent) -> Result[Optional[GraphEntity], Exception]:
        entity = self._sync_bridge.event_to_entity(event)
        if entity is None:
            return Result.ok(None)
        return Result.ok(entity)

    def get_stats(self) -> GraphStats:
        active = sum(1 for e in self._entities.values() if e.lifecycle_state == EntityLifecycleState.ACTIVE)
        deprecated = sum(1 for e in self._entities.values() if e.lifecycle_state == EntityLifecycleState.DEPRECATED)
        return GraphStats(
            total_entities=len(self._entities),
            active_entities=active,
            total_relations=len(self._relations),
            deprecated_entities=deprecated,
            last_updated=datetime.now(timezone.utc) if self._entities else None,
        )

    def get_entity(self, entity_id: str) -> Optional[GraphEntity]:
        return self._entities.get(entity_id)

    def get_entity_by_name(self, canonical_name: str) -> Optional[GraphEntity]:
        eid = self._entities_by_name.get(canonical_name)
        if eid:
            return self._entities.get(eid)
        return None

    async def _publish_event(self, event_type: str, payload: Dict[str, Any]) -> None:
        if not self._event_bus:
            return
        event = DomainEvent.create(
            event_type=event_type,
            source_system=SystemId.KNOWLEDGE_GRAPH_INTELLIGENCE,
            correlation_id=str(uuid.uuid4()),
            payload=payload,
        )
        await self._event_bus.publish(event)
