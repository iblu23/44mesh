"""
runtime/cognition/dependency_graph.py
System 27 — Repository Cognition Engine: Cognitive Dependency Graph.

Layered dependency model with cycle detection.
"""

from __future__ import annotations

from collections import defaultdict, deque
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple


@dataclass
class DependencyEdge:
    source: str
    target: str
    edge_type: str = "imports"
    weight: float = 1.0


@dataclass
class CycleReport:
    cycles: List[List[str]] = field(default_factory=list)
    total_cycles: int = 0


class CognitiveDependencyGraph:
    """Layered dependency graph with module, symbol, and layer views."""

    def __init__(self) -> None:
        self._edges: List[DependencyEdge] = []
        self._adjacency: Dict[str, Set[str]] = defaultdict(set)
        self._reverse: Dict[str, Set[str]] = defaultdict(set)

    def add_edge(self, source: str, target: str, edge_type: str = "imports") -> None:
        edge = DependencyEdge(source=source, target=target, edge_type=edge_type)
        self._edges.append(edge)
        self._adjacency[source].add(target)
        self._reverse[target].add(source)

    def get_dependencies(self, node: str) -> Set[str]:
        return self._adjacency.get(node, set())

    def get_dependents(self, node: str) -> Set[str]:
        return self._reverse.get(node, set())

    def detect_cycles(self) -> CycleReport:
        cycles: List[List[str]] = []
        visited: Set[str] = set()
        rec_stack: Set[str] = set()
        path: List[str] = []

        def dfs(node: str) -> bool:
            visited.add(node)
            rec_stack.add(node)
            path.append(node)
            for neighbor in self._adjacency.get(node, set()):
                if neighbor not in visited:
                    if dfs(neighbor):
                        return True
                elif neighbor in rec_stack:
                    idx = path.index(neighbor)
                    cycles.append(path[idx:] + [neighbor])
                    return True
            path.pop()
            rec_stack.discard(node)
            return False

        for node in list(self._adjacency.keys()):
            if node not in visited:
                dfs(node)

        return CycleReport(cycles=cycles, total_cycles=len(cycles))

    def get_all_nodes(self) -> Set[str]:
        nodes: Set[str] = set()
        for edge in self._edges:
            nodes.add(edge.source)
            nodes.add(edge.target)
        return nodes

    @property
    def total_edges(self) -> int:
        return len(self._edges)

    def get_layers(self) -> Dict[int, Set[str]]:
        """Topological layering — layer 0 has no dependencies."""
        layers: Dict[int, Set[str]] = {}
        assigned: Set[str] = set()
        all_nodes = self.get_all_nodes()

        layer_num = 0
        while len(assigned) < len(all_nodes):
            current_layer: Set[str] = set()
            for node in all_nodes:
                if node in assigned:
                    continue
                deps = self._adjacency.get(node, set())
                if deps.issubset(assigned):
                    current_layer.add(node)
            if not current_layer:
                break
            layers[layer_num] = current_layer
            assigned.update(current_layer)
            layer_num += 1

        return layers

    def clear(self) -> None:
        self._edges.clear()
        self._adjacency.clear()
        self._reverse.clear()
