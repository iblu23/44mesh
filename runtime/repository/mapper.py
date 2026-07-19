"""
runtime/repository/mapper.py
Dependency mapping at multiple levels.

Implements:
- Module-level dependencies
- Symbol-level dependencies
- File dependency graph
- Circular dependency detection
- Dependency visualization
"""

from __future__ import annotations

import json
import threading
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

from runtime.interfaces import Result


# =============================================================================
# Dependency Types
# =============================================================================

class DependencyType(str, Enum):
    """Types of dependencies between modules/symbols."""

    IMPORTS = "imports"
    CALLS = "calls"
    INHERITS = "inherits"
    IMPLEMENTS = "implements"
    USES = "uses"
    DATA_FLOW = "data_flow"
    CONFIGURATION = "configuration"


# =============================================================================
# Module Info
# =============================================================================

@dataclass
class ModuleInfo:
    """Information about a module/package."""

    module_id: str
    name: str
    file_path: str
    language: str
    is_package: bool = False
    exports: List[str] = field(default_factory=list)
    imports: List[str] = field(default_factory=list)
    dependencies: Set[str] = field(default_factory=set)
    dependents: Set[str] = field(default_factory=set)


# =============================================================================
# Dependency Graph
# =============================================================================

@dataclass
class DependencyEdge:
    """Edge in the dependency graph."""

    source: str
    target: str
    dependency_type: DependencyType
    strength: float = 1.0  # 0-1 coupling strength
    context: str = ""  # e.g., function name where import occurs


class DependencyGraph:
    """Graph of dependencies between modules/symbols."""

    def __init__(self) -> None:
        self._nodes: Dict[str, ModuleInfo] = {}
        self._edges: List[DependencyEdge] = []
        self._adjacency: Dict[str, Set[str]] = {}  # node_id -> dependency_ids
        self._reverse_adj: Dict[str, Set[str]] = {}  # node_id -> dependent_ids
        self._lock = threading.Lock()

    def add_module(self, module: ModuleInfo) -> None:
        """Add a module to the graph."""
        with self._lock:
            self._nodes[module.module_id] = module

            if module.module_id not in self._adjacency:
                self._adjacency[module.module_id] = set()
            if module.module_id not in self._reverse_adj:
                self._reverse_adj[module.module_id] = set()

    def add_dependency(self, edge: DependencyEdge) -> None:
        """Add a dependency edge."""
        with self._lock:
            self._edges.append(edge)

            if edge.source not in self._adjacency:
                self._adjacency[edge.source] = set()
            self._adjacency[edge.source].add(edge.target)

            if edge.target not in self._reverse_adj:
                self._reverse_adj[edge.target] = set()
            self._reverse_adj[edge.target].add(edge.source)

            # Update module info
            if edge.source in self._nodes:
                self._nodes[edge.source].dependencies.add(edge.target)
            if edge.target in self._nodes:
                self._nodes[edge.target].dependents.add(edge.source)

    def get_dependencies(self, module_id: str) -> List[str]:
        """Get direct dependencies of a module."""
        with self._lock:
            return list(self._adjacency.get(module_id, set()))

    def get_dependents(self, module_id: str) -> List[str]:
        """Get modules that depend on this module."""
        with self._lock:
            return list(self._reverse_adj.get(module_id, set()))

    def get_transitive_dependencies(
        self,
        module_id: str,
        max_depth: int = 10,
    ) -> Set[str]:
        """Get all transitive dependencies."""
        visited: Set[str] = set()
        queue = [(module_id, 0)]

        while queue:
            current, depth = queue.pop(0)

            if depth > max_depth or current in visited:
                continue

            visited.add(current)

            for dep in self.get_dependencies(current):
                queue.append((dep, depth + 1))

        visited.discard(module_id)
        return visited

    def detect_cycles(self) -> List[List[str]]:
        """Detect circular dependencies using DFS."""
        cycles: List[List[str]] = []
        visited: Set[str] = set()
        rec_stack: Set[str] = set()
        path: List[str] = []

        def dfs(node_id: str) -> None:
            visited.add(node_id)
            rec_stack.add(node_id)
            path.append(node_id)

            for neighbor in self.get_dependencies(node_id):
                if neighbor not in visited:
                    dfs(neighbor)
                elif neighbor in rec_stack:
                    # Found cycle
                    cycle_start = path.index(neighbor)
                    cycles.append(path[cycle_start:] + [neighbor])

            path.pop()
            rec_stack.remove(node_id)

        with self._lock:
            for node_id in self._nodes:
                if node_id not in visited:
                    dfs(node_id)

        return cycles

    def get_impact_radius(self, module_id: str, max_hops: int = 3) -> Set[str]:
        """Get all modules within impact radius (dependents)."""
        visited: Set[str] = set()
        queue = [(module_id, 0)]

        while queue:
            current, hops = queue.pop(0)

            if hops > max_hops or current in visited:
                continue

            visited.add(current)

            for dependent in self.get_dependents(current):
                queue.append((dependent, hops + 1))

        visited.discard(module_id)
        return visited

    def find_paths(
        self,
        source: str,
        target: str,
        max_length: int = 10,
    ) -> List[List[str]]:
        """Find all paths between two modules."""
        paths: List[List[str]] = []
        queue: List[Tuple[str, List[str]]] = [(source, [source])]

        while queue:
            current, path = queue.pop(0)

            if len(path) > max_length:
                continue

            if current == target and len(path) > 1:
                paths.append(path)
                continue

            for dep in self.get_dependencies(current):
                if dep not in path:  # Avoid cycles
                    queue.append((dep, path + [dep]))

        return paths

    def get_coupling_strength(self, source: str, target: str) -> float:
        """Calculate coupling strength between two modules."""
        edges = [
            e for e in self._edges
            if e.source == source and e.target == target
        ]

        if not edges:
            return 0.0

        return sum(e.strength for e in edges) / len(edges)

    def get_module_depth(self, module_id: str) -> int:
        """Get depth of module in dependency hierarchy (0 = leaf)."""
        deps = self.get_dependencies(module_id)
        if not deps:
            return 0

        max_depth = 0
        for dep in deps:
            depth = self.get_module_depth(dep)
            max_depth = max(max_depth, depth + 1)

        return max_depth

    def to_mermaid(self) -> str:
        """Generate Mermaid diagram."""
        lines = ["graph TD"]

        with self._lock:
            for edge in self._edges:
                source_name = self._nodes.get(edge.source, ModuleInfo(edge.source, edge.source, "", "")).name
                target_name = self._nodes.get(edge.target, ModuleInfo(edge.target, edge.target, "", "")).name
                lines.append(f"    {source_name} --> {target_name}")

        return "\n".join(lines)

    def to_dict(self) -> Dict[str, any]:
        """Convert to dictionary."""
        with self._lock:
            return {
                "nodes": {
                    k: {
                        "module_id": v.module_id,
                        "name": v.name,
                        "file_path": v.file_path,
                        "language": v.language,
                    }
                    for k, v in self._nodes.items()
                },
                "edges": [
                    {
                        "source": e.source,
                        "target": e.target,
                        "type": e.dependency_type.value,
                        "strength": e.strength,
                    }
                    for e in self._edges
                ],
            }


# =============================================================================
# Dependency Mapper
# =============================================================================

class DependencyMapper:
    """Maps dependencies in a repository."""

    def __init__(self) -> None:
        self.graph = DependencyGraph()

    def map_file_dependencies(
        self,
        file_path: Path,
        imports: List[str],
    ) -> None:
        """Map dependencies for a single file."""
        module_id = f"file:{file_path}"

        # Add module node
        module = ModuleInfo(
            module_id=module_id,
            name=file_path.stem,
            file_path=str(file_path),
            language=file_path.suffix.lstrip("."),
            imports=imports,
        )
        self.graph.add_module(module)

        # Add edges for imports
        for imp in imports:
            target_id = f"module:{imp}"
            edge = DependencyEdge(
                source=module_id,
                target=target_id,
                dependency_type=DependencyType.IMPORTS,
            )
            self.graph.add_dependency(edge)

    def map_symbol_dependencies(
        self,
        symbol_id: str,
        dependencies: List[str],
    ) -> None:
        """Map symbol-level dependencies."""
        for dep in dependencies:
            edge = DependencyEdge(
                source=symbol_id,
                target=dep,
                dependency_type=DependencyType.CALLS,
            )
            self.graph.add_dependency(edge)

    def analyze_architecture(self) -> Dict[str, any]:
        """Analyze architectural patterns."""
        stats = {
            "total_modules": len(self.graph._nodes),
            "total_dependencies": len(self.graph._edges),
            "cycles": self.graph.detect_cycles(),
            "layer_count": 0,
            "avg_dependencies": 0.0,
        }

        if stats["total_modules"] > 0:
            total_deps = sum(
                len(self.graph.get_dependencies(mid))
                for mid in self.graph._nodes
            )
            stats["avg_dependencies"] = total_deps / stats["total_modules"]

        # Find layers (depth-based)
        depths: Dict[int, List[str]] = {}
        for module_id in self.graph._nodes:
            depth = self.graph.get_module_depth(module_id)
            if depth not in depths:
                depths[depth] = []
            depths[depth].append(module_id)

        stats["layer_count"] = len(depths)
        stats["layers"] = depths

        return stats

    def get_refactoring_candidates(self) -> List[Tuple[str, str, float]]:
        """Find modules that could be refactored.

        Returns list of (module_id, reason, priority).
        """
        candidates = []

        for module_id, module in self.graph._nodes.items():
            # High coupling
            dep_count = len(module.dependencies)
            if dep_count > 10:
                candidates.append((
                    module_id,
                    f"High coupling ({dep_count} dependencies)",
                    dep_count / 20,  # Priority 0-1
                ))

            # High fan-in (many dependents)
            dependent_count = len(module.dependents)
            if dependent_count > 20:
                candidates.append((
                    module_id,
                    f"High fan-in ({dependent_count} dependents)",
                    dependent_count / 40,
                ))

        # Sort by priority
        candidates.sort(key=lambda x: x[2], reverse=True)
        return candidates

    # =============================================================================
    # Incremental Dependency Mapping Support
    # =============================================================================

    def remove_file_dependencies(self, file_path: Path) -> None:
        """Remove all dependencies for a file."""
        module_id = f"file:{file_path}"
        self.graph._nodes.pop(module_id, None)
        self.graph._adjacency.pop(module_id, None)
        self.graph._reverse_adj.pop(module_id, None)
        # Remove edges referencing this module
        self.graph._edges = [
            e for e in self.graph._edges
            if e.source != module_id and e.target != module_id
        ]

    def remap_file_dependencies(
        self,
        file_path: Path,
        imports: List[str],
    ) -> ModuleInfo:
        """Re-map dependencies for a file (remove old, add new)."""
        self.remove_file_dependencies(file_path)
        self.map_file_dependencies(file_path, imports)
        return self.graph._nodes.get(f"file:{file_path}")

    def get_module_info(self, file_path: Path) -> Optional[ModuleInfo]:
        """Get module info for a file."""
        module_id = f"file:{file_path}"
        return self.graph._nodes.get(module_id)

    def get_affected_modules(self, file_path: Path, max_hops: int = 3) -> Set[str]:
        """Get modules affected by changes to a file (dependents within radius)."""
        module_id = f"file:{file_path}"
        return self.graph.get_impact_radius(module_id, max_hops)
