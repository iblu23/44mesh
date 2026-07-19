"""
runtime/knowledge/
System 24 — Knowledge Graph Intelligence

Authoritative knowledge graph with schema-governed entities, relationship
inference, graph reasoning, and context-aware retrieval.

Capabilities:
- Schema-governed entity and relation types with constraints
- Transactional graph writes with rollback support
- Post-commit enrichment: relation inference, contradiction detection
- Retrieval: query, path finding, subgraph extraction, semantic search
- Reasoning: inference chains, causal path analysis
- Event bridge: converts repo and memory events to graph entities
"""

from runtime.knowledge.intelligence import (
    KnowledgeGraphIntelligence,
    GraphStats,
    KGMetrics,
)
from runtime.knowledge.schema import (
    EntityLifecycleState,
    EntityType,
    GraphEntity,
    GraphRelation,
    GraphSchema,
    Provenance,
    RelationClass,
    RelationConstraint,
    RelationType,
)
from runtime.knowledge.transaction import (
    GraphTransaction,
    TransactionResult,
)
from runtime.knowledge.enrichment import (
    ContradictionRecord,
    EnrichmentResult,
    GraphEnrichmentPipeline,
)
from runtime.knowledge.retrieval import (
    GraphRetrieval,
    PathResult,
    SearchResult,
    SubgraphResult,
)
from runtime.knowledge.reasoning import (
    CausalPath,
    GraphReasoning,
    InferenceChain,
    ReasoningResult,
)
from runtime.knowledge.sync import GraphSyncBridge

# Backward-compatibility alias (E2E test: R6)
GraphProvenance = Provenance

__all__ = [
    "KnowledgeGraphIntelligence",
    "GraphStats",
    "KGMetrics",
    "EntityLifecycleState",
    "EntityType",
    "GraphEntity",
    "GraphRelation",
    "GraphSchema",
    "Provenance",
    "RelationClass",
    "RelationConstraint",
    "RelationType",
    "GraphTransaction",
    "TransactionResult",
    "ContradictionRecord",
    "EnrichmentResult",
    "GraphEnrichmentPipeline",
    "GraphRetrieval",
    "PathResult",
    "SearchResult",
    "SubgraphResult",
    "CausalPath",
    "GraphReasoning",
    "InferenceChain",
    "ReasoningResult",
    "GraphSyncBridge",
    "GraphProvenance",
]

__version__ = "24.0.0"
__system_id__ = 24
