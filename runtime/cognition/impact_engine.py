"""
runtime/cognition/impact_engine.py
System 27 — Repository Cognition Engine: Impact Engine.

Change risk computation — predicts the blast radius of a modification
by analyzing the dependency graph and symbol cross-references.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Set

from runtime.cognition.dependency_graph import CognitiveDependencyGraph
from runtime.cognition.symbol_registry import SymbolRegistry


@dataclass
class ImpactReport:
    changed_symbol: str
    directly_affected: List[str] = field(default_factory=list)
    transitively_affected: List[str] = field(default_factory=list)
    affected_files: List[str] = field(default_factory=list)
    risk_score: float = 0.0
    risk_level: str = "low"
    affected_systems: List[str] = field(default_factory=list)


class ImpactEngine:
    """Computes change impact by traversing the reverse dependency graph."""

    MAX_PROPAGATION_DEPTH = 5

    def __init__(
        self,
        symbol_registry: SymbolRegistry,
        dependency_graph: CognitiveDependencyGraph,
    ) -> None:
        self._symbols = symbol_registry
        self._deps = dependency_graph

    def compute_impact(self, symbol_qualified_name: str) -> ImpactReport:
        directly_affected: List[str] = []
        transitively_affected: List[str] = []
        affected_files: Set[str] = set()

        symbol = self._symbols.get_by_qualified_name(symbol_qualified_name)
        if symbol:
            affected_files.add(symbol.source_file)

        direct = self._deps.get_dependents(symbol_qualified_name)
        directly_affected = list(direct)

        for dep in direct:
            dep_symbol = self._symbols.get_by_qualified_name(dep)
            if dep_symbol:
                affected_files.add(dep_symbol.source_file)

        visited: Set[str] = set(direct)
        frontier = list(direct)
        for _ in range(self.MAX_PROPAGATION_DEPTH):
            next_frontier: List[str] = []
            for node in frontier:
                for dependent in self._deps.get_dependents(node):
                    if dependent not in visited:
                        visited.add(dependent)
                        transitively_affected.append(dependent)
                        dep_symbol = self._symbols.get_by_qualified_name(dependent)
                        if dep_symbol:
                            affected_files.add(dep_symbol.source_file)
                        next_frontier.append(dependent)
            frontier = next_frontier
            if not frontier:
                break

        total_affected = len(directly_affected) + len(transitively_affected)
        risk_score = min(1.0, total_affected / 20.0)
        if risk_score >= 0.7:
            risk_level = "critical"
        elif risk_score >= 0.4:
            risk_level = "high"
        elif risk_score >= 0.2:
            risk_level = "medium"
        else:
            risk_level = "low"

        return ImpactReport(
            changed_symbol=symbol_qualified_name,
            directly_affected=directly_affected,
            transitively_affected=transitively_affected,
            affected_files=sorted(affected_files),
            risk_score=risk_score,
            risk_level=risk_level,
        )
