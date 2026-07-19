"""
runtime/memory/graph.py
Knowledge graph construction and traversal for entity-relationship reasoning.

Implements:
- Entity extraction and normalization
- Relationship inference and linking
- Graph traversal and pathfinding
- Subgraph extraction for context
- Graph-based reasoning and inference
"""

from __future__ import annotations

import json
import re
import threading
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from runtime.interfaces import Result


# =============================================================================
# Relation Types
# =============================================================================

class RelationType(str, Enum):
    """Canonical relation types for the knowledge graph."""

    # Code relationships
    IMPORTS = "imports"
    CALLS = "calls"
    INHERITS = "inherits"
    IMPLEMENTS = "implements"
    USES = "uses"
    DEPENDS_ON = "depends_on"
    EXTENDS = "extends"

    # Documentation relationships
    DOCUMENTS = "documents"
    EXPLAINS = "explains"
    REFERENCES = "references"

    # Semantic relationships
    IS_A = "is_a"
    HAS_A = "has_a"
    PART_OF = "part_of"
    RELATED_TO = "related_to"

    # Causal relationships
    CAUSES = "causes"
    ENABLES = "enables"
    PREVENTS = "prevents"

    # Temporal relationships
    BEFORE = "before"
    AFTER = "after"
    DURING = "during"


# =============================================================================
# Entity
# =============================================================================

class Entity:
    """A node in the knowledge graph."""

    def __init__(
        self,
        entity_id: str,
        name: str,
        entity_type: str,
        attributes: Optional[Dict[str, Any]] = None,
        aliases: Optional[Set[str]] = None,
        source: str = "",
        created_at: Optional[datetime] = None,
    ) -> None:
        self.entity_id = entity_id
        self.name = name
        self.entity_type = entity_type
        # Accept attributes as 4th positional arg (compatibility)
        self.attributes = attributes or {}
        self.aliases = aliases or set()
        self.source = source
        self.created_at = created_at or datetime.now(timezone.utc)

    def get_canonical_name(self) -> str:
        """Get canonical identifier."""
        return f"{self.entity_type}:{self.name}"

    def matches(self, name: str) -> bool:
        """Check if name matches this entity."""
        if name.lower() == self.name.lower():
            return True
        return any(name.lower() == alias.lower() for alias in self.aliases)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "entity_id": self.entity_id,
            "name": self.name,
            "entity_type": self.entity_type,
            "aliases": list(self.aliases),
            "attributes": self.attributes,
            "source": self.source,
            "created_at": self.created_at.isoformat(),
        }

    @staticmethod
    def from_dict(data: Dict[str, Any]) -> "Entity":
        """Create from dictionary."""
        return Entity(
            entity_id=data["entity_id"],
            name=data["name"],
            entity_type=data["entity_type"],
            aliases=set(data.get("aliases", [])),
            attributes=data.get("attributes", {}),
            source=data.get("source", ""),
            created_at=datetime.fromisoformat(data["created_at"]),
        )


# =============================================================================
# Relation
# =============================================================================

class Relation:
    """An edge in the knowledge graph."""

    def __init__(
        self,
        relation_id: str,
        source_id: str,
        target_id: str,
        relation_type: RelationType,
        confidence: float = 1.0,
        weight: Optional[float] = None,
        bidirectional: bool = False,
        attributes: Optional[Dict[str, Any]] = None,
        created_at: Optional[datetime] = None,
        **kwargs: Any,
    ) -> None:
        self.relation_id = relation_id
        self.source_id = source_id
        self.target_id = target_id
        self.relation_type = relation_type
        # Handle positional compatibility: 6th arg could be weight (float) or attributes (dict)
        if isinstance(weight, dict) and attributes is None:
            attributes = weight
            weight = None
        if isinstance(bidirectional, dict) and attributes is None:
            attributes = bidirectional
            bidirectional = False
        self.confidence = weight if weight is not None else confidence
        self.bidirectional = bidirectional
        self.attributes = attributes or {}
        self.created_at = created_at or datetime.now(timezone.utc)

    @property
    def weight(self) -> float:
        """Compatibility alias for confidence."""
        return self.confidence

    def involves(self, entity_id: str) -> bool:
        """Check if relation involves entity."""
        return self.source_id == entity_id or self.target_id == entity_id

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "relation_id": self.relation_id,
            "source_id": self.source_id,
            "target_id": self.target_id,
            "relation_type": self.relation_type.value,
            "confidence": self.confidence,
            "bidirectional": self.bidirectional,
            "attributes": self.attributes,
            "created_at": self.created_at.isoformat(),
        }

    @staticmethod
    def from_dict(data: Dict[str, Any]) -> "Relation":
        """Create from dictionary."""
        return Relation(
            relation_id=data["relation_id"],
            source_id=data["source_id"],
            target_id=data["target_id"],
            relation_type=RelationType(data["relation_type"]),
            confidence=data.get("confidence", 1.0),
            bidirectional=data.get("bidirectional", False),
            attributes=data.get("attributes", {}),
            created_at=datetime.fromisoformat(data["created_at"]),
        )


# =============================================================================
# Knowledge Graph
# =============================================================================

class KnowledgeGraph:
    """Graph storage for entities and relations."""

    def __init__(self, persist_dir: Optional[Path] = None) -> None:
        self.persist_dir = persist_dir
        self._entities: Dict[str, Entity] = {}
        self._relations: Dict[str, Relation] = {}
        self._entity_name_index: Dict[str, str] = {}  # name -> entity_id
        self._adjacency: Dict[str, Set[str]] = {}  # entity_id -> relation_ids
        self._lock = threading.RLock()

        if persist_dir:
            self._load()

    @property
    def entities(self) -> Dict[str, Entity]:
        """Get all entities."""
        with self._lock:
            return dict(self._entities)

    @property
    def relations(self) -> List[Relation]:
        """Get all relations."""
        with self._lock:
            return list(self._relations.values())

    def add_entity(self, entity: Entity) -> None:
        """Add an entity to the graph."""
        with self._lock:
            self._entities[entity.entity_id] = entity
            self._entity_name_index[entity.name.lower()] = entity.entity_id
            for alias in entity.aliases:
                self._entity_name_index[alias.lower()] = entity.entity_id

            if entity.entity_id not in self._adjacency:
                self._adjacency[entity.entity_id] = set()

            self._persist()

    def get_entity(self, entity_id: str) -> Optional[Entity]:
        """Get entity by ID."""
        with self._lock:
            return self._entities.get(entity_id)

    def find_entity_by_name(self, name: str) -> Optional[Entity]:
        """Find entity by name or alias."""
        with self._lock:
            entity_id = self._entity_name_index.get(name.lower())
            if entity_id:
                return self._entities.get(entity_id)
            return None

    def add_relation(self, relation: Relation) -> None:
        """Add a relation to the graph."""
        with self._lock:
            self._relations[relation.relation_id] = relation

            # Update adjacency
            if relation.source_id in self._adjacency:
                self._adjacency[relation.source_id].add(relation.relation_id)
            if relation.bidirectional and relation.target_id in self._adjacency:
                self._adjacency[relation.target_id].add(relation.relation_id)

            self._persist()

    def get_relations(
        self,
        entity_id: Optional[str] = None,
        relation_type: Optional[RelationType] = None,
    ) -> List[Relation]:
        """Get relations matching criteria."""
        with self._lock:
            relations = list(self._relations.values())

        if entity_id:
            relations = [r for r in relations if r.involves(entity_id)]

        if relation_type:
            relations = [r for r in relations if r.relation_type == relation_type]

        return relations

    def get_neighbors(
        self,
        entity_id: str,
        relation_type: Optional[RelationType] = None,
    ) -> List[Tuple[Entity, Relation]]:
        """Get neighboring entities."""
        relations = self.get_relations(entity_id, relation_type)

        neighbors = []
        for relation in relations:
            if relation.source_id == entity_id:
                target = self.get_entity(relation.target_id)
                if target:
                    neighbors.append((target, relation))
            elif relation.target_id == entity_id and relation.bidirectional:
                source = self.get_entity(relation.source_id)
                if source:
                    neighbors.append((source, relation))

        return neighbors

    def find_path(
        self,
        source_id: str,
        target_id: str,
        max_depth: int = 5,
    ) -> Optional[List[Relation]]:
        """Find path between two entities using BFS."""
        if source_id not in self._entities or target_id not in self._entities:
            return None

        # BFS
        visited: Set[str] = {source_id}
        queue: List[Tuple[str, List[Relation]]] = [(source_id, [])]

        while queue:
            current_id, path = queue.pop(0)

            if current_id == target_id:
                return path

            if len(path) >= max_depth:
                continue

            # Get neighbors
            relations = self.get_relations(current_id)
            for relation in relations:
                if relation.source_id == current_id:
                    next_id = relation.target_id
                elif relation.bidirectional and relation.target_id == current_id:
                    next_id = relation.source_id
                else:
                    continue

                if next_id not in visited:
                    visited.add(next_id)
                    queue.append((next_id, path + [relation]))

        return None

    def find_paths(
        self,
        source_id: str,
        target_id: str,
        max_depth: int = 5,
    ) -> List[List[str]]:
        """Find all paths between two entities (compatibility method)."""
        if source_id not in self._entities or target_id not in self._entities:
            return []

        visited: Set[str] = set()
        paths: List[List[str]] = []

        def dfs(current: str, path: List[str]) -> None:
            if current == target_id:
                paths.append(list(path))
                return
            if current in visited or len(path) > max_depth:
                return
            visited.add(current)
            relations = self.get_relations(current)
            for relation in relations:
                if relation.source_id == current:
                    dfs(relation.target_id, path + [relation.target_id])
                elif relation.bidirectional and relation.target_id == current:
                    dfs(relation.source_id, path + [relation.source_id])
            visited.discard(current)

        dfs(source_id, [source_id])
        return paths

    def get_connected_component(self, entity_id: str) -> Set[str]:
        """Get all entities connected to given entity."""
        if entity_id not in self._entities:
            return set()

        visited: Set[str] = set()
        stack = [entity_id]

        while stack:
            current = stack.pop()
            if current in visited:
                continue
            visited.add(current)

            # Get neighbors
            relations = self.get_relations(current)
            for relation in relations:
                if relation.source_id == current:
                    stack.append(relation.target_id)
                elif relation.bidirectional:
                    stack.append(relation.source_id)

        return visited

    def query_pattern(
        self,
        source_type: Optional[str] = None,
        relation_type: Optional[RelationType] = None,
        target_type: Optional[str] = None,
    ) -> List[Tuple[Entity, Relation, Entity]]:
        """Query for triples matching a pattern."""
        results = []

        with self._lock:
            relations = list(self._relations.values())

        for relation in relations:
            source = self.get_entity(relation.source_id)
            target = self.get_entity(relation.target_id)

            if not source or not target:
                continue

            if source_type and source.entity_type != source_type:
                continue

            if relation_type and relation.relation_type != relation_type:
                continue

            if target_type and target.entity_type != target_type:
                continue

            results.append((source, relation, target))

        return results

    def infer_relations(self, entity_id: str) -> List[Relation]:
        """Infer new relations through transitive closure."""
        inferred: List[Relation] = []

        # Get existing relations
        direct_relations = self.get_relations(entity_id)

        # Find transitive dependencies
        for rel1 in direct_relations:
            if rel1.source_id == entity_id:
                intermediate_id = rel1.target_id
            else:
                intermediate_id = rel1.source_id

            intermediate_relations = self.get_relations(intermediate_id)

            for rel2 in intermediate_relations:
                if rel2.source_id == intermediate_id:
                    target_id = rel2.target_id
                elif rel2.bidirectional:
                    target_id = rel2.source_id
                else:
                    continue

                # Don't create self-loops
                if target_id == entity_id:
                    continue

                # Create inferred relation
                import uuid
                inferred.append(Relation(
                    relation_id=f"inf-{uuid.uuid4().hex[:8]}",
                    source_id=entity_id,
                    target_id=target_id,
                    relation_type=RelationType.RELATED_TO,
                    confidence=rel1.confidence * rel2.confidence * 0.8,
                    attributes={"inferred": True, "via": intermediate_id},
                ))

        return inferred

    def get_stats(self) -> Dict[str, Any]:
        """Get graph statistics."""
        with self._lock:
            entity_types: Dict[str, int] = {}
            for entity in self._entities.values():
                t = entity.entity_type
                entity_types[t] = entity_types.get(t, 0) + 1

            relation_types: Dict[str, int] = {}
            for relation in self._relations.values():
                t = relation.relation_type.value
                relation_types[t] = relation_types.get(t, 0) + 1

            return {
                "entity_count": len(self._entities),
                "relation_count": len(self._relations),
                "entity_types": entity_types,
                "relation_types": relation_types,
            }

    def _persist(self) -> None:
        """Persist graph to disk."""
        if not self.persist_dir:
            return

        self.persist_dir.mkdir(parents=True, exist_ok=True)

        with self._lock:
            data = {
                "entities": [e.to_dict() for e in self._entities.values()],
                "relations": [r.to_dict() for r in self._relations.values()],
            }

        with open(self.persist_dir / "knowledge_graph.json", "w") as f:
            json.dump(data, f, indent=2)

    def _load(self) -> None:
        """Load graph from disk."""
        if not self.persist_dir:
            return

        graph_file = self.persist_dir / "knowledge_graph.json"
        if not graph_file.exists():
            return

        try:
            with open(graph_file, "r") as f:
                data = json.load(f)

            for entity_data in data.get("entities", []):
                entity = Entity.from_dict(entity_data)
                self._entities[entity.entity_id] = entity
                self._entity_name_index[entity.name.lower()] = entity.entity_id
                for alias in entity.aliases:
                    self._entity_name_index[alias.lower()] = entity.entity_id
                self._adjacency[entity.entity_id] = set()

            for relation_data in data.get("relations", []):
                relation = Relation.from_dict(relation_data)
                self._relations[relation.relation_id] = relation
                if relation.source_id in self._adjacency:
                    self._adjacency[relation.source_id].add(relation.relation_id)
                if relation.bidirectional and relation.target_id in self._adjacency:
                    self._adjacency[relation.target_id].add(relation.relation_id)

        except Exception as exc:
            logging.warning("Knowledge graph load failed: %s", exc)


# =============================================================================
# Knowledge Graph Builder
# =============================================================================

class KnowledgeGraphBuilder:
    """Build knowledge graph from code and documentation."""

    def __init__(self, graph: Optional[KnowledgeGraph] = None) -> None:
        self.graph = graph or KnowledgeGraph()

    def build_from_code(self, code: str, language: str = "python") -> KnowledgeGraph:
        """Build graph from code string (compatibility method)."""
        import re
        import uuid

        graph = KnowledgeGraph()
        classes = re.findall(r"^class\s+(\w+)", code, re.MULTILINE)
        class_ids: Dict[str, str] = {}
        for cls in classes:
            eid = str(uuid.uuid4())
            class_ids[cls] = eid
            graph.add_entity(Entity(entity_id=eid, name=cls, entity_type="class"))

        for cls, eid in class_ids.items():
            calls = re.findall(r"\b(\w+)\(\)", code)
            for called in calls:
                if called in class_ids and called != cls:
                    rid = str(uuid.uuid4())
                    graph.add_relation(Relation(
                        relation_id=rid,
                        source_id=eid,
                        target_id=class_ids[called],
                        relation_type=RelationType.CALLS,
                    ))
        return graph

    def add_code_file(self, file_path: str, content: str, language: str) -> None:
        """Add a code file to the graph."""
        # Create file entity
        file_entity = Entity(
            entity_id=f"file:{file_path}",
            name=file_path,
            entity_type="file",
            source=file_path,
        )
        self.graph.add_entity(file_entity)

        # Extract entities based on language
        if language == "python":
            self._extract_python_entities(file_path, content)
        elif language in ["typescript", "javascript"]:
            self._extract_js_entities(file_path, content)

    def _extract_python_entities(self, file_path: str, content: str) -> None:
        """Extract Python-specific entities."""
        import re
        import uuid

        # Find classes
        for match in re.finditer(r"^class\s+(\w+)", content, re.MULTILINE):
            class_name = match.group(1)
            entity = Entity(
                entity_id=f"class:{file_path}:{class_name}",
                name=class_name,
                entity_type="class",
                source=file_path,
            )
            self.graph.add_entity(entity)

            # Add relation to file
            relation = Relation(
                relation_id=f"rel-{uuid.uuid4().hex[:8]}",
                source_id=entity.entity_id,
                target_id=f"file:{file_path}",
                relation_type=RelationType.PART_OF,
            )
            self.graph.add_relation(relation)

        # Find functions
        for match in re.finditer(r"^def\s+(\w+)", content, re.MULTILINE):
            func_name = match.group(1)
            entity = Entity(
                entity_id=f"func:{file_path}:{func_name}",
                name=func_name,
                entity_type="function",
                source=file_path,
            )
            self.graph.add_entity(entity)

            # Add relation to file
            relation = Relation(
                relation_id=f"rel-{uuid.uuid4().hex[:8]}",
                source_id=entity.entity_id,
                target_id=f"file:{file_path}",
                relation_type=RelationType.PART_OF,
            )
            self.graph.add_relation(relation)

    def _extract_js_entities(self, file_path: str, content: str) -> None:
        """Extract JavaScript/TypeScript entities."""
        import re
        import uuid

        # Find functions
        for match in re.finditer(r"(?:function\s+(\w+)|const\s+(\w+)\s*=\s*(?:async\s*)?\(|(\w+)\s*:\s*(?:async\s*)?\()", content):
            func_name = match.group(1) or match.group(2) or match.group(3)
            if func_name:
                entity = Entity(
                    entity_id=f"func:{file_path}:{func_name}",
                    name=func_name,
                    entity_type="function",
                    source=file_path,
                )
                self.graph.add_entity(entity)

    def add_documentation(
        self,
        title: str,
        content: str,
        source: str,
        related_entities: Optional[List[str]] = None,
    ) -> None:
        """Add documentation to the graph."""
        import uuid

        doc_entity = Entity(
            entity_id=f"doc:{source}:{title}",
            name=title,
            entity_type="documentation",
            source=source,
        )
        self.graph.add_entity(doc_entity)

        # Link to related entities
        if related_entities:
            for entity_id in related_entities:
                relation = Relation(
                    relation_id=f"rel-{uuid.uuid4().hex[:8]}",
                    source_id=doc_entity.entity_id,
                    target_id=entity_id,
                    relation_type=RelationType.DOCUMENTS,
                )
                self.graph.add_relation(relation)

