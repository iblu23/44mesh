"""
runtime/knowledge/retrieval.py
System 24 — Knowledge Graph Intelligence: Retrieval Engine.

Provides semantic graph search, path finding, subgraph extraction,
and context-aware ranking for upstream systems.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set, Tuple

from runtime.knowledge.schema import EntityType, GraphEntity, GraphRelation, RelationType


@dataclass
class SearchResult:
    entity: GraphEntity
    score: float
    matched_on: str


@dataclass
class PathResult:
    path: List[str]
    relations: List[GraphRelation]
    total_weight: float
    found: bool


@dataclass
class SubgraphResult:
    root_entity_id: str
    entities: List[GraphEntity]
    relations: List[GraphRelation]
    depth: int


class GraphRetrieval:
    """
    Query, path, subgraph, and semantic retrieval over the knowledge graph.
    """

    def query(
        self,
        entities: Dict[str, GraphEntity],
        entity_type: Optional[EntityType] = None,
        tags: Optional[Set[str]] = None,
        name_pattern: Optional[str] = None,
        source_file: Optional[str] = None,
        limit: int = 100,
    ) -> List[SearchResult]:
        results: List[SearchResult] = []
        pattern_lower = name_pattern.lower() if name_pattern else None

        for entity in entities.values():
            if entity_type and entity.entity_type != entity_type:
                continue
            if tags and not tags.intersection(entity.tags):
                continue
            if source_file and entity.source_file != source_file:
                continue
            if pattern_lower:
                if pattern_lower not in entity.display_name.lower() and pattern_lower not in entity.canonical_name.lower():
                    continue

            score = entity.confidence
            if pattern_lower and pattern_lower in entity.canonical_name.lower():
                score += 0.2

            results.append(SearchResult(
                entity=entity,
                score=min(score, 1.0),
                matched_on="query",
            ))

        results.sort(key=lambda r: r.score, reverse=True)
        return results[:limit]

    def find_path(
        self,
        entities: Dict[str, GraphEntity],
        relations: List[GraphRelation],
        source_id: str,
        target_id: str,
        max_depth: int = 5,
    ) -> PathResult:
        if source_id not in entities or target_id not in entities:
            return PathResult(path=[], relations=[], total_weight=0.0, found=False)

        adjacency: Dict[str, List[GraphRelation]] = {}
        for rel in relations:
            adjacency.setdefault(rel.source_entity_id, []).append(rel)

        queue: List[Tuple[str, List[str], List[GraphRelation], float]] = [
            (source_id, [source_id], [], 0.0)
        ]
        visited: Set[str] = {source_id}

        while queue:
            current, path, rels, weight = queue.pop(0)
            if current == target_id:
                return PathResult(path=path, relations=rels, total_weight=weight, found=True)
            if len(path) >= max_depth:
                continue

            for rel in adjacency.get(current, []):
                neighbor = rel.target_entity_id
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append((
                        neighbor,
                        path + [neighbor],
                        rels + [rel],
                        weight + rel.weight,
                    ))

        return PathResult(path=[], relations=[], total_weight=0.0, found=False)

    def get_subgraph(
        self,
        entities: Dict[str, GraphEntity],
        relations: List[GraphRelation],
        root_entity_id: str,
        depth: int = 2,
    ) -> SubgraphResult:
        if root_entity_id not in entities:
            return SubgraphResult(
                root_entity_id=root_entity_id,
                entities=[],
                relations=[],
                depth=depth,
            )

        adjacency: Dict[str, List[GraphRelation]] = {}
        for rel in relations:
            adjacency.setdefault(rel.source_entity_id, []).append(rel)
            if rel.bidirectional:
                adjacency.setdefault(rel.target_entity_id, []).append(rel)

        collected_entities: Dict[str, GraphEntity] = {root_entity_id: entities[root_entity_id]}
        collected_relations: List[GraphRelation] = []
        current_frontier: Set[str] = {root_entity_id}

        for _ in range(depth):
            next_frontier: Set[str] = set()
            for eid in current_frontier:
                for rel in adjacency.get(eid, []):
                    collected_relations.append(rel)
                    neighbor = rel.target_entity_id if rel.source_entity_id == eid else rel.source_entity_id
                    if neighbor in entities and neighbor not in collected_entities:
                        collected_entities[neighbor] = entities[neighbor]
                        next_frontier.add(neighbor)
            current_frontier = next_frontier
            if not current_frontier:
                break

        return SubgraphResult(
            root_entity_id=root_entity_id,
            entities=list(collected_entities.values()),
            relations=collected_relations,
            depth=depth,
        )

    def semantic_search(
        self,
        entities: Dict[str, GraphEntity],
        query_embedding: List[float],
        top_k: int = 10,
    ) -> List[SearchResult]:
        results: List[SearchResult] = []
        for entity in entities.values():
            if entity.embedding is None:
                continue
            similarity = self._cosine_similarity(query_embedding, entity.embedding)
            results.append(SearchResult(
                entity=entity,
                score=similarity,
                matched_on="embedding",
            ))
        results.sort(key=lambda r: r.score, reverse=True)
        return results[:top_k]

    @staticmethod
    def _cosine_similarity(a: List[float], b: List[float]) -> float:
        if len(a) != len(b) or not a:
            return 0.0
        dot = sum(x * y for x, y in zip(a, b))
        mag_a = math.sqrt(sum(x * x for x in a))
        mag_b = math.sqrt(sum(y * y for y in b))
        if mag_a == 0 or mag_b == 0:
            return 0.0
        return dot / (mag_a * mag_b)
