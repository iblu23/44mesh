"""
runtime/knowledge/reasoning.py
System 24 — Knowledge Graph Intelligence: Reasoning Engine.

Performs inference chains, causal path analysis, and contradiction
resolution over the committed knowledge graph.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, List, Optional, Set

from runtime.knowledge.enrichment import ContradictionRecord
from runtime.knowledge.schema import GraphEntity, GraphRelation, RelationType


@dataclass
class InferenceChain:
    chain_id: str
    start_entity_id: str
    end_entity_id: str
    steps: List[GraphRelation]
    confidence: float
    chain_type: str


@dataclass
class CausalPath:
    path_id: str
    cause_entity_id: str
    effect_entity_id: str
    path: List[GraphRelation]
    total_confidence: float


@dataclass
class ReasoningResult:
    inference_chains: List[InferenceChain] = field(default_factory=list)
    causal_paths: List[CausalPath] = field(default_factory=list)
    resolved_contradictions: List[ContradictionRecord] = field(default_factory=list)


class GraphReasoning:
    """
    Inference chains, causal path analysis, and contradiction resolution.
    """

    def __init__(self) -> None:
        self._pending_inferences: Dict[str, List[InferenceChain]] = {}

    def schedule_inference(self, entity_id: str) -> None:
        self._pending_inferences.setdefault(entity_id, [])

    def run_inference(
        self,
        entities: Dict[str, GraphEntity],
        relations: List[GraphRelation],
        start_entity_id: str,
        max_depth: int = 4,
    ) -> List[InferenceChain]:
        chains: List[InferenceChain] = []
        if start_entity_id not in entities:
            return chains

        adjacency: Dict[str, List[GraphRelation]] = {}
        for rel in relations:
            adjacency.setdefault(rel.source_entity_id, []).append(rel)

        def dfs(current: str, path: List[GraphRelation], visited: Set[str]) -> None:
            if len(path) >= max_depth:
                if path:
                    confidence = 1.0
                    for r in path:
                        confidence *= r.confidence
                    chains.append(InferenceChain(
                        chain_id=str(uuid.uuid4()),
                        start_entity_id=start_entity_id,
                        end_entity_id=current,
                        steps=list(path),
                        confidence=confidence,
                        chain_type="transitive",
                    ))
                return

            for rel in adjacency.get(current, []):
                neighbor = rel.target_entity_id
                if neighbor not in visited:
                    visited.add(neighbor)
                    dfs(neighbor, path + [rel], visited)
                    visited.discard(neighbor)

        dfs(start_entity_id, [], {start_entity_id})
        return chains

    def find_causal_paths(
        self,
        entities: Dict[str, GraphEntity],
        relations: List[GraphRelation],
        cause_id: str,
        effect_id: str,
        max_depth: int = 5,
    ) -> List[CausalPath]:
        causal_relations = [r for r in relations if r.relation_type in {
            RelationType.CAUSES,
            RelationType.ENABLES,
            RelationType.PREVENTS,
        }]

        adjacency: Dict[str, List[GraphRelation]] = {}
        for rel in causal_relations:
            adjacency.setdefault(rel.source_entity_id, []).append(rel)

        paths: List[CausalPath] = []
        queue: List[tuple] = [(cause_id, [], {cause_id})]

        while queue:
            current, path, visited = queue.pop(0)
            if current == effect_id and path:
                total = 1.0
                for r in path:
                    total *= r.confidence
                paths.append(CausalPath(
                    path_id=str(uuid.uuid4()),
                    cause_entity_id=cause_id,
                    effect_entity_id=effect_id,
                    path=list(path),
                    total_confidence=total,
                ))
                continue
            if len(path) >= max_depth:
                continue
            for rel in adjacency.get(current, []):
                neighbor = rel.target_entity_id
                if neighbor not in visited:
                    queue.append((neighbor, path + [rel], visited | {neighbor}))

        return paths

    def resolve_contradictions(
        self,
        contradictions: List[ContradictionRecord],
        entities: Dict[str, GraphEntity],
    ) -> List[ContradictionRecord]:
        resolved: List[ContradictionRecord] = []
        for c in contradictions:
            entity = entities.get(c.entity_id)
            if entity:
                resolved.append(c)
        return resolved
