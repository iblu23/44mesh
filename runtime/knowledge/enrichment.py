"""
runtime/knowledge/enrichment.py
System 24 — Knowledge Graph Intelligence: Enrichment Pipeline.

Handles entity normalization, relation inference, contradiction detection,
and confidence scoring after entities are committed to the graph.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, List, Optional, Set, Tuple

from runtime.interfaces import Result, SystemId
from runtime.knowledge.schema import (
    EntityType,
    GraphEntity,
    GraphRelation,
    GraphSchema,
    Provenance,
    RelationClass,
    RelationType,
)


@dataclass
class ContradictionRecord:
    contradiction_id: str
    entity_id: str
    description: str
    conflicting_relation_ids: List[str]
    detected_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class EnrichmentResult:
    inferred_relations: List[GraphRelation] = field(default_factory=list)
    contradictions: List[ContradictionRecord] = field(default_factory=list)
    confidence_updates: Dict[str, float] = field(default_factory=dict)


class GraphEnrichmentPipeline:
    """
    Post-commit enrichment: infers relations, detects contradictions,
    and adjusts confidence scores.
    """

    def __init__(self, schema: GraphSchema) -> None:
        self._schema = schema

    def infer_relations(self, entity: GraphEntity, existing: List[GraphEntity]) -> List[GraphRelation]:
        inferred: List[GraphRelation] = []

        if entity.source_file:
            for other in existing:
                if other.entity_id == entity.entity_id:
                    continue
                if other.source_file == entity.source_file and other.entity_id != entity.entity_id:
                    if entity.entity_type in {EntityType.FUNCTION, EntityType.METHOD, EntityType.CLASS, EntityType.VARIABLE}:
                        inferred.append(self._make_relation(
                            source_id=entity.entity_id,
                            target_id=other.entity_id,
                            relation_type=RelationType.PART_OF,
                            confidence=0.9,
                        ))

        for other in existing:
            if other.entity_id == entity.entity_id:
                continue
            if entity.entity_type == EntityType.CLASS and other.entity_type == EntityType.CLASS:
                if entity.attributes.get("base_class") == other.canonical_name:
                    inferred.append(self._make_relation(
                        source_id=entity.entity_id,
                        target_id=other.entity_id,
                        relation_type=RelationType.INHERITS,
                        confidence=1.0,
                    ))

        return inferred

    def check_contradictions(
        self,
        entity: GraphEntity,
        relations: List[GraphRelation],
    ) -> List[ContradictionRecord]:
        contradictions: List[ContradictionRecord] = []

        inherits = [r for r in relations if r.relation_type == RelationType.INHERITS]
        if len(inherits) > 1:
            contradictions.append(ContradictionRecord(
                contradiction_id=str(uuid.uuid4()),
                entity_id=entity.entity_id,
                description=f"Entity has multiple INHERITS relations ({len(inherits)})",
                conflicting_relation_ids=[r.relation_id for r in inherits],
            ))

        return contradictions

    def score_confidence(self, entity: GraphEntity, supporting_evidence_count: int) -> float:
        base = entity.confidence
        evidence_boost = min(0.1 * supporting_evidence_count, 0.3)
        return min(base + evidence_boost, 1.0)

    def _make_relation(
        self,
        source_id: str,
        target_id: str,
        relation_type: RelationType,
        confidence: float,
    ) -> GraphRelation:
        return GraphRelation(
            relation_id=str(uuid.uuid4()),
            source_entity_id=source_id,
            target_entity_id=target_id,
            relation_type=relation_type,
            relation_class=self._schema.get_relation_class(relation_type),
            confidence=confidence,
            bidirectional=False,
            provenance=Provenance(
                source_system=SystemId.KNOWLEDGE_GRAPH_INTELLIGENCE.value,
                source_type="inference",
                correlation_id="",
                assertion_confidence=confidence,
            ),
        )
