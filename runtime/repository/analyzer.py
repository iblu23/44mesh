"""
runtime/repository/analyzer.py
Architectural understanding and pattern detection.

Implements:
- Architecture metrics calculation
- Design pattern detection
- Code smell detection
- Layer analysis
- Coupling and cohesion metrics
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Set, Tuple

from runtime.interfaces import Result
from runtime.repository.indexer import SymbolIndex, SymbolInfo, SymbolType
from runtime.repository.mapper import DependencyGraph, DependencyMapper


# =============================================================================
# Architecture Metrics
# =============================================================================

@dataclass
class ArchitectureMetrics:
    """Metrics for architectural health."""

    total_modules: int
    total_symbols: int
    total_dependencies: int
    avg_module_size: float  # Symbols per module
    avg_dependencies_per_module: float
    max_dependencies: int
    max_fan_in: int
    max_fan_out: int
    cyclomatic_complexity_avg: float

    # Quality metrics
    coupling_between_modules: float  # 0-1
    cohesion_within_modules: float  # 0-1
    architectural_complexity: float  # Derived
    maintainability_index: float  # 0-100

    # Optional metrics with defaults
    test_coverage: float = 0.0
    documentation_coverage: float = 0.0

    def is_healthy(self) -> bool:
        """Check if architecture is healthy."""
        return (
            self.maintainability_index >= 70 and
            self.coupling_between_modules <= 0.5 and
            self.cohesion_within_modules >= 0.6
        )


# =============================================================================
# Design Patterns
# =============================================================================

class DesignPattern(Enum):
    """Known design patterns to detect."""

    SINGLETON = "singleton"
    FACTORY = "factory"
    OBSERVER = "observer"
    STRATEGY = "strategy"
    DECORATOR = "decorator"
    ADAPTER = "adapter"
    REPOSITORY = "repository"
    MVC = "mvc"
    LAYERED = "layered"
    MICROSERVICE = "microservice"


@dataclass
class PatternInstance:
    """Instance of a detected pattern."""

    pattern: DesignPattern
    confidence: float  # 0-1
    symbols: List[str]  # Involved symbol IDs
    file_paths: List[str]
    evidence: List[str]  # Why this pattern was detected


# =============================================================================
# Code Smells
# =============================================================================

@dataclass
class CodeSmell:
    """Detected code smell."""

    smell_type: str
    severity: str  # low, medium, high, critical
    symbol_id: str
    file_path: str
    line: int
    description: str
    suggestion: str


# =============================================================================
# Pattern Detector
# =============================================================================

class PatternDetector:
    """Detects design patterns in the codebase."""

    def __init__(self, index: SymbolIndex, graph: DependencyGraph) -> None:
        self.index = index
        self.graph = graph

    def detect_all(self) -> List[PatternInstance]:
        """Detect all patterns."""
        patterns: List[PatternInstance] = []

        patterns.extend(self._detect_singleton())
        patterns.extend(self._detect_factory())
        patterns.extend(self._detect_repository())
        patterns.extend(self._detect_layered())

        return patterns

    def _detect_singleton(self) -> List[PatternInstance]:
        """Detect singleton pattern."""
        instances = []

        for symbol in self.index._symbols.values():
            if symbol.symbol_type != SymbolType.CLASS:
                continue

            # Check for getInstance or similar
            children = self.index.get_children(symbol.symbol_id)
            has_get_instance = any(
                c.name in ("getInstance", "get_instance", "instance")
                for c in children
            )

            # Check for private constructor
            has_private_constructor = any(
                c.name == "__init__" and c.visibility == "private"
                for c in children
            )

            if has_get_instance:
                confidence = 0.7
                if has_private_constructor:
                    confidence = 0.95

                instances.append(PatternInstance(
                    pattern=DesignPattern.SINGLETON,
                    confidence=confidence,
                    symbols=[symbol.symbol_id],
                    file_paths=[symbol.file_path],
                    evidence=[
                        f"getInstance method found" if has_get_instance else "",
                        f"Private constructor" if has_private_constructor else "",
                    ],
                ))

        return instances

    def _detect_factory(self) -> List[PatternInstance]:
        """Detect factory pattern."""
        instances = []

        for symbol in self.index._symbols.values():
            if symbol.symbol_type != SymbolType.CLASS:
                continue

            # Check for create methods
            children = self.index.get_children(symbol.symbol_id)
            create_methods = [
                c for c in children
                if c.name.startswith("create") or c.name.startswith("make")
            ]

            if len(create_methods) >= 2:
                instances.append(PatternInstance(
                    pattern=DesignPattern.FACTORY,
                    confidence=min(0.9, 0.5 + len(create_methods) * 0.1),
                    symbols=[symbol.symbol_id] + [c.symbol_id for c in create_methods],
                    file_paths=[symbol.file_path],
                    evidence=[f"{len(create_methods)} create methods found"],
                ))

        return instances

    def _detect_repository(self) -> List[PatternInstance]:
        """Detect repository pattern."""
        instances = []

        for symbol in self.index._symbols.values():
            if symbol.symbol_type != SymbolType.CLASS:
                continue

            # Check for CRUD-like methods
            children = self.index.get_children(symbol.symbol_id)
            crud_methods = ["find", "get", "save", "update", "delete", "create"]
            matching = [c for c in children if any(c.name.lower().startswith(m) for m in crud_methods)]

            if len(matching) >= 3 and "repository" in symbol.name.lower():
                instances.append(PatternInstance(
                    pattern=DesignPattern.REPOSITORY,
                    confidence=0.85,
                    symbols=[symbol.symbol_id],
                    file_paths=[symbol.file_path],
                    evidence=[f"{len(matching)} CRUD methods found", "Name contains 'Repository'"],
                ))

        return instances

    def _detect_layered(self) -> List[PatternInstance]:
        """Detect layered architecture."""
        # Look for directory structure patterns
        layers = ["controller", "service", "repository", "model", "view"]
        found_layers = set()

        for symbol in self.index._symbols.values():
            path_parts = symbol.file_path.lower().split("/")
            for layer in layers:
                if layer in path_parts:
                    found_layers.add(layer)

        if len(found_layers) >= 3:
            return [PatternInstance(
                pattern=DesignPattern.LAYERED,
                confidence=min(0.9, 0.5 + len(found_layers) * 0.1),
                symbols=[],
                file_paths=[],
                evidence=[f"Found {len(found_layers)} layers: {', '.join(found_layers)}"],
            )]

        return []


# =============================================================================
# Architectural Analyzer
# =============================================================================

class ArchitecturalAnalyzer:
    """Analyzes architecture of a repository."""

    def __init__(
        self,
        index: SymbolIndex,
        mapper: DependencyMapper,
    ) -> None:
        self.index = index
        self.mapper = mapper
        self.pattern_detector = PatternDetector(index, mapper.graph)

    def analyze(self) -> Result[ArchitectureMetrics, str]:
        """Perform full architectural analysis."""
        try:
            stats = self.index.get_stats()
            dep_stats = self.mapper.analyze_architecture()

            metrics = ArchitectureMetrics(
                total_modules=dep_stats["total_modules"],
                total_symbols=stats["total_symbols"],
                total_dependencies=stats["total_references"],
                avg_module_size=stats["total_symbols"] / max(dep_stats["total_modules"], 1),
                avg_dependencies_per_module=dep_stats.get("avg_dependencies", 0),
                max_dependencies=0,
                max_fan_in=0,
                max_fan_out=0,
                cyclomatic_complexity_avg=0.0,
                test_coverage=0.0,
                documentation_coverage=0.0,
                coupling_between_modules=self._calculate_coupling(),
                cohesion_within_modules=self._calculate_cohesion(),
                architectural_complexity=0.0,
                maintainability_index=0.0,
            )

            # Calculate derived metrics
            metrics.architectural_complexity = self._calculate_complexity(metrics)
            metrics.maintainability_index = self._calculate_maintainability(metrics)

            return Result.ok(metrics)

        except Exception as e:
            return Result.err(f"Analysis failed: {e}")

    def _calculate_coupling(self) -> float:
        """Calculate coupling between modules (0-1, lower is better)."""
        graph = self.mapper.graph

        if not graph._nodes:
            return 0.0

        # Calculate average coupling
        total_coupling = 0.0
        count = 0

        for module_id in graph._nodes:
            deps = len(graph.get_dependencies(module_id))
            dependents = len(graph.get_dependents(module_id))

            # Normalize by total possible connections
            total = len(graph._nodes) - 1
            if total > 0:
                coupling = (deps + dependents) / (2 * total)
                total_coupling += coupling
                count += 1

        return total_coupling / count if count > 0 else 0.0

    def _calculate_cohesion(self) -> float:
        """Calculate cohesion within modules (0-1, higher is better)."""
        # Simplified: ratio of internal references to total references
        cohesion_scores = []

        for module_id, module in self.mapper.graph._nodes.items():
            symbols = self.index.find_by_file(module.file_path)

            if len(symbols) < 2:
                continue

            internal_refs = 0
            total_refs = 0

            for symbol in symbols:
                refs = self.index.get_references(symbol.symbol_id)
                total_refs += len(refs)

                for ref in refs:
                    target = self.index.get_symbol(ref.target_id)
                    if target and target.file_path == module.file_path:
                        internal_refs += 1

            if total_refs > 0:
                cohesion = internal_refs / total_refs
                cohesion_scores.append(cohesion)

        return sum(cohesion_scores) / len(cohesion_scores) if cohesion_scores else 0.5

    def _calculate_complexity(self, metrics: ArchitectureMetrics) -> float:
        """Calculate overall architectural complexity."""
        # Based on coupling, dependencies, and module count
        factors = [
            metrics.coupling_between_modules * 0.4,
            min(1.0, metrics.total_dependencies / 1000) * 0.3,
            min(1.0, metrics.total_modules / 100) * 0.3,
        ]
        return sum(factors)

    def _calculate_maintainability(self, metrics: ArchitectureMetrics) -> float:
        """Calculate maintainability index (0-100, higher is better)."""
        # Inverse of complexity, adjusted for good practices
        base = 100 - (metrics.architectural_complexity * 50)

        # Boost for good cohesion
        base += metrics.cohesion_within_modules * 20

        # Penalty for high coupling
        base -= metrics.coupling_between_modules * 30

        return max(0, min(100, base))

    def detect_smells(self) -> List[CodeSmell]:
        """Detect architectural code smells."""
        smells = []

        # High coupling
        for module_id, module in self.mapper.graph._nodes.items():
            dep_count = len(module.dependencies)
            if dep_count > 15:
                smells.append(CodeSmell(
                    smell_type="high_coupling",
                    severity="high" if dep_count > 25 else "medium",
                    symbol_id=module_id,
                    file_path=module.file_path,
                    line=1,
                    description=f"Module has {dep_count} dependencies",
                    suggestion="Consider splitting into smaller modules or introducing an abstraction layer",
                ))

        # Circular dependencies
        cycles = self.mapper.graph.detect_cycles()
        for cycle in cycles[:5]:  # Limit to first 5
            smells.append(CodeSmell(
                smell_type="circular_dependency",
                severity="high",
                symbol_id=cycle[0],
                file_path="",
                line=0,
                description=f"Circular dependency detected: {' -> '.join(cycle)}",
                suggestion="Break the cycle by extracting common functionality or introducing an interface",
            ))

        # God classes
        for symbol in self.index._symbols.values():
            if symbol.symbol_type == SymbolType.CLASS:
                children = self.index.get_children(symbol.symbol_id)
                if len(children) > 50:
                    smells.append(CodeSmell(
                        smell_type="god_class",
                        severity="high",
                        symbol_id=symbol.symbol_id,
                        file_path=symbol.file_path,
                        line=symbol.start_line,
                        description=f"Class has {len(children)} members",
                        suggestion="Consider splitting into smaller, more focused classes",
                    ))

        return smells

    def get_recommendations(self) -> List[Dict[str, str]]:
        """Generate architectural recommendations."""
        recommendations = []

        metrics_result = self.analyze()
        if metrics_result.error:
            return recommendations

        metrics = metrics_result.value

        if metrics.coupling_between_modules > 0.5:
            recommendations.append({
                "type": "coupling",
                "priority": "high",
                "description": "High coupling detected between modules",
                "action": "Introduce abstraction layers and reduce direct dependencies",
            })

        if metrics.cohesion_within_modules < 0.5:
            recommendations.append({
                "type": "cohesion",
                "priority": "medium",
                "description": "Low cohesion within modules",
                "action": "Refactor modules to group related functionality",
            })

        cycles = self.mapper.graph.detect_cycles()
        if cycles:
            recommendations.append({
                "type": "cycles",
                "priority": "high",
                "description": f"{len(cycles)} circular dependencies detected",
                "action": "Break circular dependencies by extracting common functionality",
            })

        return recommendations

    # =============================================================================
    # Incremental Analysis Support
    # =============================================================================

    def analyze_incremental(
        self,
        affected_module_ids: Set[str],
    ) -> Result[Dict[str, Any], str]:
        """
        Run architectural analysis only on affected modules.

        Args:
            affected_module_ids: Set of module IDs that changed

        Returns:
            Partial analysis results for affected modules
        """
        try:
            # Calculate metrics for affected modules only
            affected_metrics = self._analyze_modules(affected_module_ids)

            # Detect smells in affected modules
            affected_smells = self._detect_smells_in_modules(affected_module_ids)

            # Detect patterns involving affected modules
            affected_patterns = self._detect_patterns_in_modules(affected_module_ids)

            # Generate recommendations based on affected analysis
            recommendations = self._generate_incremental_recommendations(
                affected_metrics, affected_smells
            )

            return Result.ok({
                "affected_modules": list(affected_module_ids),
                "metrics": affected_metrics,
                "smells": [s.__dict__ for s in affected_smells],
                "patterns": [p.__dict__ for p in affected_patterns],
                "recommendations": recommendations,
            })

        except Exception as e:
            return Result.err(f"Incremental analysis failed: {e}")

    def _analyze_modules(self, module_ids: Set[str]) -> Dict[str, Any]:
        """Analyze a specific set of modules."""
        graph = self.mapper.graph

        if not module_ids:
            return {}

        total_modules = len(module_ids)
        total_symbols = 0
        total_dependencies = 0
        max_deps = 0
        max_fan_in = 0
        max_fan_out = 0

        for module_id in module_ids:
            module = graph._nodes.get(module_id)
            if not module:
                continue

            symbols = self.index.find_by_file(module.file_path)
            total_symbols += len(symbols)

            deps = graph.get_dependencies(module_id)
            dependents = graph.get_dependents(module_id)

            dep_count = len(deps)
            dependent_count = len(dependents)

            total_dependencies += dep_count
            max_deps = max(max_deps, dep_count)
            max_fan_in = max(max_fan_in, dependent_count)
            max_fan_out = max(max_fan_out, dep_count)

        return {
            "total_modules": total_modules,
            "total_symbols": total_symbols,
            "total_dependencies": total_dependencies,
            "avg_module_size": total_symbols / max(total_modules, 1),
            "avg_dependencies_per_module": total_dependencies / max(total_modules, 1),
            "max_dependencies": max_deps,
            "max_fan_in": max_fan_in,
            "max_fan_out": max_fan_out,
            "coupling_between_modules": self._calculate_coupling_for_modules(module_ids),
            "cohesion_within_modules": self._calculate_cohesion_for_modules(module_ids),
        }

    def _calculate_coupling_for_modules(self, module_ids: Set[str]) -> float:
        """Calculate coupling for a subset of modules."""
        graph = self.mapper.graph

        if not module_ids:
            return 0.0

        total_coupling = 0.0
        count = 0

        for module_id in module_ids:
            deps = len(graph.get_dependencies(module_id))
            dependents = len(graph.get_dependents(module_id))

            total = len(graph._nodes) - 1
            if total > 0:
                coupling = (deps + dependents) / (2 * total)
                total_coupling += coupling
                count += 1

        return total_coupling / count if count > 0 else 0.0

    def _calculate_cohesion_for_modules(self, module_ids: Set[str]) -> float:
        """Calculate cohesion for a subset of modules."""
        cohesion_scores = []

        for module_id in module_ids:
            module = self.mapper.graph._nodes.get(module_id)
            if not module:
                continue

            symbols = self.index.find_by_file(module.file_path)

            if len(symbols) < 2:
                continue

            internal_refs = 0
            total_refs = 0

            for symbol in symbols:
                refs = self.index.get_references(symbol.symbol_id)
                total_refs += len(refs)

                for ref in refs:
                    target = self.index.get_symbol(ref.target_id)
                    if target and target.file_path == module.file_path:
                        internal_refs += 1

            if total_refs > 0:
                cohesion = internal_refs / total_refs
                cohesion_scores.append(cohesion)

        return sum(cohesion_scores) / len(cohesion_scores) if cohesion_scores else 0.5

    def _detect_smells_in_modules(self, module_ids: Set[str]) -> List[CodeSmell]:
        """Detect smells only in affected modules."""
        smells = []
        graph = self.mapper.graph

        # High coupling in affected modules
        for module_id in module_ids:
            module = graph._nodes.get(module_id)
            if not module:
                continue

            dep_count = len(module.dependencies)
            if dep_count > 15:
                smells.append(CodeSmell(
                    smell_type="high_coupling",
                    severity="high" if dep_count > 25 else "medium",
                    symbol_id=module_id,
                    file_path=module.file_path,
                    line=1,
                    description=f"Module has {dep_count} dependencies",
                    suggestion="Consider splitting into smaller modules or introducing an abstraction layer",
                ))

        # Circular dependencies involving affected modules
        cycles = graph.detect_cycles()
        for cycle in cycles[:5]:
            if any(m in module_ids for m in cycle):
                smells.append(CodeSmell(
                    smell_type="circular_dependency",
                    severity="high",
                    symbol_id=cycle[0],
                    file_path="",
                    line=0,
                    description=f"Circular dependency detected: {' -> '.join(cycle)}",
                    suggestion="Break the cycle by extracting common functionality or introducing an interface",
                ))

        # God classes in affected files
        affected_files = {
            graph._nodes[m].file_path for m in module_ids if m in graph._nodes
        }
        for symbol in self.index._symbols.values():
            if symbol.symbol_type == SymbolType.CLASS and symbol.file_path in affected_files:
                children = self.index.get_children(symbol.symbol_id)
                if len(children) > 50:
                    smells.append(CodeSmell(
                        smell_type="god_class",
                        severity="high",
                        symbol_id=symbol.symbol_id,
                        file_path=symbol.file_path,
                        line=symbol.start_line,
                        description=f"Class has {len(children)} members",
                        suggestion="Consider splitting into smaller, more focused classes",
                    ))

        return smells

    def _detect_patterns_in_modules(self, module_ids: Set[str]) -> List[PatternInstance]:
        """Detect patterns involving affected modules."""
        # For now, run full pattern detection but filter results
        all_patterns = self.pattern_detector.detect_all()
        affected_files = {
            self.mapper.graph._nodes[m].file_path for m in module_ids if m in self.mapper.graph._nodes
        }

        filtered = []
        for pattern in all_patterns:
            if any(f in affected_files for f in pattern.file_paths):
                filtered.append(pattern)

        return filtered

    def _generate_incremental_recommendations(
        self,
        metrics: Dict[str, Any],
        smells: List[CodeSmell],
    ) -> List[Dict[str, str]]:
        """Generate recommendations based on incremental analysis."""
        recommendations = []

        if metrics.get("coupling_between_modules", 0) > 0.5:
            recommendations.append({
                "type": "coupling",
                "priority": "high",
                "description": "High coupling detected in affected modules",
                "action": "Introduce abstraction layers and reduce direct dependencies",
            })

        if metrics.get("cohesion_within_modules", 1) < 0.5:
            recommendations.append({
                "type": "cohesion",
                "priority": "medium",
                "description": "Low cohesion within affected modules",
                "action": "Refactor modules to group related functionality",
            })

        for smell in smells:
            if smell.severity == "high":
                recommendations.append({
                    "type": smell.smell_type,
                    "priority": "high",
                    "description": smell.description,
                    "action": smell.suggestion,
                })

        return recommendations

        metrics = metrics_result.value

        if metrics.coupling_between_modules > 0.5:
            recommendations.append({
                "type": "coupling",
                "priority": "high",
                "description": "High coupling detected between modules",
                "action": "Introduce abstraction layers and reduce direct dependencies",
            })

        if metrics.cohesion_within_modules < 0.5:
            recommendations.append({
                "type": "cohesion",
                "priority": "medium",
                "description": "Low cohesion within modules",
                "action": "Refactor modules to group related functionality",
            })

        cycles = self.mapper.graph.detect_cycles()
        if cycles:
            recommendations.append({
                "type": "cycles",
                "priority": "high",
                "description": f"{len(cycles)} circular dependencies detected",
                "action": "Break circular dependencies by extracting common functionality",
            })

        return recommendations
