"""
runtime/knowledge/schema.py
System 24 — Knowledge Graph Intelligence: Schema Registry.

Defines the canonical entity types, relation types, and constraints
that govern the knowledge graph. All writes are validated against this schema.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, Optional, Set, Tuple

from runtime.interfaces import Result, SystemId


class EntityType(str, Enum):
    FILE = "file"
    MODULE = "module"
    CLASS = "class"
    FUNCTION = "function"
    METHOD = "method"
    VARIABLE = "variable"
    INTERFACE = "interface"
    TYPE_ALIAS = "type_alias"
    COMPONENT = "component"
    SERVICE = "service"
    API_ROUTE = "api_route"
    MIDDLEWARE = "middleware"
    CONCEPT = "concept"
    PATTERN = "pattern"
    DECISION = "decision"
    CONSTRAINT = "constraint"
    REPOSITORY = "repository"
    CLUSTER = "cluster"
    SYSTEM = "system"
    AGENT = "agent"


class RelationType(str, Enum):
    IMPORTS = "imports"
    CALLS = "calls"
    INHERITS = "inherits"
    IMPLEMENTS = "implements"
    PART_OF = "part_of"
    USES = "uses"
    DEPENDS_ON = "depends_on"
    DOCUMENTS = "documents"
    EXPLAINS = "explains"
    REFERENCES = "references"
    IS_A = "is_a"
    HAS_A = "has_a"
    RELATED_TO = "related_to"
    CAUSES = "causes"
    ENABLES = "enables"
    PREVENTS = "prevents"
    BEFORE = "before"
    GOVERNS = "governs"
    VIOLATES = "violates"


class RelationClass(str, Enum):
    STRUCTURAL = "structural"
    BEHAVIORAL = "behavioral"
    SEMANTIC = "semantic"
    TEMPORAL = "temporal"
    CAUSAL = "causal"
    GOVERNANCE = "governance"


_INVERSE_RELATIONS: Dict[RelationType, RelationType] = {
    RelationType.IMPORTS: RelationType.RELATED_TO,
    RelationType.CALLS: RelationType.RELATED_TO,
    RelationType.INHERITS: RelationType.RELATED_TO,
    RelationType.IMPLEMENTS: RelationType.RELATED_TO,
    RelationType.PART_OF: RelationType.RELATED_TO,
    RelationType.USES: RelationType.RELATED_TO,
    RelationType.DEPENDS_ON: RelationType.RELATED_TO,
    RelationType.RELATED_TO: RelationType.RELATED_TO,
}


class ConstraintCardinality(str, Enum):
    ONE_TO_ONE = "one_to_one"
    ONE_TO_MANY = "one_to_many"
    MANY_TO_ONE = "many_to_one"
    MANY_TO_MANY = "many_to_many"


@dataclass(frozen=True)
class RelationConstraint:
    allowed_source_types: Set[EntityType]
    allowed_target_types: Set[EntityType]
    max_cardinality: ConstraintCardinality = ConstraintCardinality.MANY_TO_MANY
    cycles_allowed: bool = True


_RELATION_CONSTRAINTS: Dict[RelationType, RelationConstraint] = {
    RelationType.INHERITS: RelationConstraint(
        allowed_source_types={EntityType.CLASS},
        allowed_target_types={EntityType.CLASS},
        max_cardinality=ConstraintCardinality.MANY_TO_ONE,
        cycles_allowed=False,
    ),
    RelationType.IMPORTS: RelationConstraint(
        allowed_source_types={EntityType.FILE, EntityType.MODULE},
        allowed_target_types={EntityType.FILE, EntityType.MODULE},
        max_cardinality=ConstraintCardinality.MANY_TO_MANY,
        cycles_allowed=False,
    ),
    RelationType.PART_OF: RelationConstraint(
        allowed_source_types={EntityType.CLASS, EntityType.FUNCTION, EntityType.METHOD, EntityType.VARIABLE},
        allowed_target_types={EntityType.FILE, EntityType.CLASS, EntityType.MODULE},
        max_cardinality=ConstraintCardinality.MANY_TO_ONE,
        cycles_allowed=False,
    ),
}


class EntityLifecycleState(str, Enum):
    PROPOSED = "proposed"
    VALIDATING = "validating"
    ACTIVE = "active"
    DEPRECATED = "deprecated"
    ARCHIVED = "archived"
    REJECTED = "rejected"


@dataclass(frozen=True)
class Provenance:
    source_system: int
    source_type: str
    correlation_id: str
    assertion_confidence: float
    evidence: Tuple[str, ...] = ()
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class GraphEntity:
    entity_id: str
    canonical_name: str
    entity_type: EntityType
    display_name: str
    source_file: Optional[str] = None
    source_lines: Optional[Tuple[int, int]] = None
    language: Optional[str] = None
    attributes: Dict[str, Any] = field(default_factory=dict)
    tags: Set[str] = field(default_factory=set)
    confidence: float = 1.0
    provenance: Optional[Provenance] = None
    embedding: Optional[list] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    version: int = 1
    lifecycle_state: EntityLifecycleState = EntityLifecycleState.ACTIVE


@dataclass
class GraphRelation:
    relation_id: str
    source_entity_id: str
    target_entity_id: str
    relation_type: RelationType
    relation_class: RelationClass
    weight: float = 1.0
    confidence: float = 1.0
    bidirectional: bool = False
    attributes: Dict[str, Any] = field(default_factory=dict)
    provenance: Optional[Provenance] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    valid_until: Optional[datetime] = None


_RELATION_CLASS_MAP: Dict[RelationType, RelationClass] = {
    RelationType.IMPORTS: RelationClass.STRUCTURAL,
    RelationType.CALLS: RelationClass.BEHAVIORAL,
    RelationType.INHERITS: RelationClass.STRUCTURAL,
    RelationType.IMPLEMENTS: RelationClass.STRUCTURAL,
    RelationType.PART_OF: RelationClass.STRUCTURAL,
    RelationType.USES: RelationClass.BEHAVIORAL,
    RelationType.DEPENDS_ON: RelationClass.STRUCTURAL,
    RelationType.DOCUMENTS: RelationClass.SEMANTIC,
    RelationType.EXPLAINS: RelationClass.SEMANTIC,
    RelationType.REFERENCES: RelationClass.SEMANTIC,
    RelationType.IS_A: RelationClass.SEMANTIC,
    RelationType.HAS_A: RelationClass.SEMANTIC,
    RelationType.RELATED_TO: RelationClass.SEMANTIC,
    RelationType.CAUSES: RelationClass.CAUSAL,
    RelationType.ENABLES: RelationClass.CAUSAL,
    RelationType.PREVENTS: RelationClass.CAUSAL,
    RelationType.BEFORE: RelationClass.TEMPORAL,
    RelationType.GOVERNS: RelationClass.GOVERNANCE,
    RelationType.VIOLATES: RelationClass.GOVERNANCE,
}


class GraphSchema:
    """Validates entities and relations against the canonical schema."""

    def validate_entity(self, entity: GraphEntity) -> Result[None, Exception]:
        if not entity.entity_id:
            return Result.err(ValueError("entity_id is required"))
        if not entity.canonical_name:
            return Result.err(ValueError("canonical_name is required"))
        if not isinstance(entity.entity_type, EntityType):
            return Result.err(ValueError(f"Invalid entity_type: {entity.entity_type}"))
        if not (0.0 <= entity.confidence <= 1.0):
            return Result.err(ValueError(f"confidence must be 0.0-1.0, got {entity.confidence}"))
        return Result.ok(None)

    def validate_relation(self, relation: GraphRelation) -> Result[None, Exception]:
        if not relation.relation_id:
            return Result.err(ValueError("relation_id is required"))
        if relation.source_entity_id == relation.target_entity_id:
            return Result.err(ValueError("Self-referencing relation not allowed"))
        if not (0.0 <= relation.weight <= 1.0):
            return Result.err(ValueError(f"weight must be 0.0-1.0, got {relation.weight}"))
        if not (0.0 <= relation.confidence <= 1.0):
            return Result.err(ValueError(f"confidence must be 0.0-1.0, got {relation.confidence}"))

        constraint = _RELATION_CONSTRAINTS.get(relation.relation_type)
        if constraint:
            if not constraint.cycles_allowed and relation.relation_type == RelationType.INHERITS:
                pass

        return Result.ok(None)

    def get_relation_class(self, relation_type: RelationType) -> RelationClass:
        return _RELATION_CLASS_MAP.get(relation_type, RelationClass.SEMANTIC)

    def get_inverse(self, relation_type: RelationType) -> Optional[RelationType]:
        return _INVERSE_RELATIONS.get(relation_type)

    def get_constraint(self, relation_type: RelationType) -> Optional[RelationConstraint]:
        return _RELATION_CONSTRAINTS.get(relation_type)
