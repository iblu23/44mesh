"""
runtime/repository/impact.py
Impact analysis for code changes.

Implements:
- Change impact assessment
- Affected scope calculation
- Risk scoring
- Modification type detection
- Safe change recommendations
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional, Set

from runtime.interfaces import Result
from runtime.repository.indexer import SymbolIndex
from runtime.repository.mapper import DependencyGraph


# =============================================================================
# Impact Levels
# =============================================================================

class ImpactLevel(str, Enum):
    """Severity of impact."""

    NONE = "none"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


# =============================================================================
# Modification Types
# =============================================================================

class ModificationType(str, Enum):
    """Types of code modifications."""

    ADD = "add"
    DELETE = "delete"
    MODIFY = "modify"
    MOVE = "move"
    RENAME = "rename"
    REFACTOR = "refactor"


# =============================================================================
# Change Impact
# =============================================================================

@dataclass
class ChangeImpact:
    """Impact of a single change."""

    symbol_id: str
    modification_type: ModificationType
    impact_level: ImpactLevel
    affected_symbols: Set[str]  # Directly affected
    affected_files: Set[str]
    affected_tests: Set[str]
    risk_score: float  # 0-1
    breaking_change: bool
    description: str
    recommendations: List[str] = field(default_factory=list)


# =============================================================================
# Impact Report
# =============================================================================

@dataclass
class ImpactReport:
    """Comprehensive impact report for a set of changes."""

    total_changes: int
    impacts: List[ChangeImpact]
    summary: Dict[ImpactLevel, int]  # Count by level
    breaking_changes: List[ChangeImpact]
    files_to_review: Set[str]
    tests_to_run: Set[str]
    estimated_effort: str  # Small, Medium, Large
    overall_risk: ImpactLevel
    safe_to_proceed: bool

    def to_dict(self) -> Dict[str, any]:
        """Convert to dictionary."""
        return {
            "total_changes": self.total_changes,
            "summary": {k.value: v for k, v in self.summary.items()},
            "breaking_changes": len(self.breaking_changes),
            "files_to_review": list(self.files_to_review),
            "tests_to_run": list(self.tests_to_run),
            "estimated_effort": self.estimated_effort,
            "overall_risk": self.overall_risk.value,
            "safe_to_proceed": self.safe_to_proceed,
        }


# =============================================================================
# Impact Analyzer
# =============================================================================

class ImpactAnalyzer:
    """Analyzes impact of code changes."""

    def __init__(
        self,
        index: SymbolIndex,
        graph: DependencyGraph,
    ) -> None:
        self.index = index
        self.graph = graph

    def analyze_change(
        self,
        symbol_id: str,
        modification_type: ModificationType,
    ) -> ChangeImpact:
        """Analyze impact of a single change."""
        symbol = self.index.get_symbol(symbol_id)
        if not symbol:
            return ChangeImpact(
                symbol_id=symbol_id,
                modification_type=modification_type,
                impact_level=ImpactLevel.NONE,
                affected_symbols=set(),
                affected_files=set(),
                affected_tests=set(),
                risk_score=0.0,
                breaking_change=False,
                description="Symbol not found in index",
            )

        # Calculate affected scope
        affected_symbols = self._get_affected_scope(symbol_id, modification_type)
        affected_files = self._get_affected_files(affected_symbols)
        affected_tests = self._find_related_tests(affected_symbols)

        # Determine impact level
        impact_level = self._calculate_impact_level(
            symbol,
            modification_type,
            affected_symbols,
        )

        # Calculate risk
        risk_score = self._calculate_risk(symbol, modification_type, affected_symbols)

        # Check if breaking change
        breaking_change = self._is_breaking_change(symbol, modification_type)

        # Generate recommendations
        recommendations = self._generate_recommendations(
            symbol,
            modification_type,
            impact_level,
            affected_symbols,
        )

        return ChangeImpact(
            symbol_id=symbol_id,
            modification_type=modification_type,
            impact_level=impact_level,
            affected_symbols=affected_symbols,
            affected_files=affected_files,
            affected_tests=affected_tests,
            risk_score=risk_score,
            breaking_change=breaking_change,
            description=self._generate_description(symbol, modification_type, affected_symbols),
            recommendations=recommendations,
        )

    def analyze_changes(
        self,
        changes: List[Tuple[str, ModificationType]],
    ) -> ImpactReport:
        """Analyze impact of multiple changes."""
        impacts = []

        for symbol_id, mod_type in changes:
            impact = self.analyze_change(symbol_id, mod_type)
            impacts.append(impact)

        # Aggregate summary
        summary: Dict[ImpactLevel, int] = {
            ImpactLevel.NONE: 0,
            ImpactLevel.LOW: 0,
            ImpactLevel.MEDIUM: 0,
            ImpactLevel.HIGH: 0,
            ImpactLevel.CRITICAL: 0,
        }

        for impact in impacts:
            summary[impact.impact_level] = summary.get(impact.impact_level, 0) + 1

        # Collect breaking changes
        breaking_changes = [i for i in impacts if i.breaking_change]

        # Collect files and tests
        files_to_review: Set[str] = set()
        tests_to_run: Set[str] = set()

        for impact in impacts:
            files_to_review.update(impact.affected_files)
            tests_to_run.update(impact.affected_tests)

        # Determine overall risk
        overall_risk = self._aggregate_impact_level([i.impact_level for i in impacts])

        # Estimate effort
        estimated_effort = self._estimate_effort(impacts)

        # Determine if safe to proceed
        safe_to_proceed = (
            summary[ImpactLevel.CRITICAL] == 0 and
            summary[ImpactLevel.HIGH] <= 2 and
            len(breaking_changes) <= 1
        )

        return ImpactReport(
            total_changes=len(changes),
            impacts=impacts,
            summary=summary,
            breaking_changes=breaking_changes,
            files_to_review=files_to_review,
            tests_to_run=tests_to_run,
            estimated_effort=estimated_effort,
            overall_risk=overall_risk,
            safe_to_proceed=safe_to_proceed,
        )

    def _get_affected_scope(
        self,
        symbol_id: str,
        modification_type: ModificationType,
    ) -> Set[str]:
        """Get all symbols affected by a change."""
        affected: Set[str] = {symbol_id}

        # Add direct dependents
        refs = self.index.get_reverse_references(symbol_id)
        for ref in refs:
            affected.add(ref.source_id)

        # For deletions, also check transitive dependents
        if modification_type == ModificationType.DELETE:
            for dep_id in list(affected):
                deps = self.index.get_reverse_references(dep_id)
                for ref in deps:
                    affected.add(ref.source_id)

        return affected

    def _get_affected_files(self, symbol_ids: Set[str]) -> Set[str]:
        """Get files affected by symbol changes."""
        files: Set[str] = set()

        for symbol_id in symbol_ids:
            symbol = self.index.get_symbol(symbol_id)
            if symbol:
                files.add(symbol.file_path)

        return files

    def _find_related_tests(self, symbol_ids: Set[str]) -> Set[str]:
        """Find tests related to changed symbols."""
        test_files: Set[str] = set()

        for symbol_id in symbol_ids:
            symbol = self.index.get_symbol(symbol_id)
            if not symbol:
                continue

            # Look for test files with similar names
            file_stem = symbol.file_path.replace(".py", "").replace(".ts", "")
            potential_tests = [
                f"{file_stem}_test.py",
                f"{file_stem}.test.ts",
                f"test_{file_stem}.py",
                f"tests/{file_stem}.py",
            ]

            for test_file in potential_tests:
                # In real implementation, check if file exists
                test_files.add(test_file)

        return test_files

    def _calculate_impact_level(
        self,
        symbol: any,
        modification_type: ModificationType,
        affected_symbols: Set[str],
    ) -> ImpactLevel:
        """Calculate impact level of a change."""
        # Base impact
        base_score = 0

        # Symbol importance
        if hasattr(symbol, 'is_exported') and symbol.is_exported:
            base_score += 3

        if hasattr(symbol, 'visibility') and symbol.visibility == "public":
            base_score += 2

        # Modification type
        type_scores = {
            ModificationType.ADD: 1,
            ModificationType.MODIFY: 2,
            ModificationType.REFACTOR: 2,
            ModificationType.MOVE: 2,
            ModificationType.RENAME: 3,
            ModificationType.DELETE: 4,
        }
        base_score += type_scores.get(modification_type, 2)

        # Affected scope
        scope_score = min(len(affected_symbols), 10)
        base_score += scope_score

        # Determine level
        if base_score <= 3:
            return ImpactLevel.LOW
        elif base_score <= 6:
            return ImpactLevel.MEDIUM
        elif base_score <= 10:
            return ImpactLevel.HIGH
        else:
            return ImpactLevel.CRITICAL

    def _calculate_risk(
        self,
        symbol: any,
        modification_type: ModificationType,
        affected_symbols: Set[str],
    ) -> float:
        """Calculate risk score (0-1)."""
        risk = 0.0

        # Symbol stability risk
        if hasattr(symbol, 'visibility'):
            if symbol.visibility == "public":
                risk += 0.3
            elif symbol.visibility == "private":
                risk += 0.1

        # Modification risk
        type_risk = {
            ModificationType.ADD: 0.1,
            ModificationType.MODIFY: 0.3,
            ModificationType.REFACTOR: 0.3,
            ModificationType.MOVE: 0.4,
            ModificationType.RENAME: 0.5,
            ModificationType.DELETE: 0.6,
        }
        risk += type_risk.get(modification_type, 0.3)

        # Scope risk
        scope_risk = min(len(affected_symbols) / 20, 0.5)
        risk += scope_risk

        return min(1.0, risk)

    def _is_breaking_change(self, symbol: any, modification_type: ModificationType) -> bool:
        """Determine if change is breaking."""
        # Deletions are breaking
        if modification_type == ModificationType.DELETE:
            return True

        # Renames are breaking for public symbols
        if modification_type == ModificationType.RENAME:
            if hasattr(symbol, 'is_exported') and symbol.is_exported:
                return True
            if hasattr(symbol, 'visibility') and symbol.visibility == "public":
                return True

        # Signature changes are breaking
        if modification_type == ModificationType.MODIFY:
            if hasattr(symbol, 'symbol_type'):
                if symbol.symbol_type.value in ("function", "method"):
                    return True  # Assume signature change

        return False

    def _generate_recommendations(
        self,
        symbol: any,
        modification_type: ModificationType,
        impact_level: ImpactLevel,
        affected_symbols: Set[str],
    ) -> List[str]:
        """Generate recommendations for the change."""
        recommendations = []

        if impact_level in (ImpactLevel.HIGH, ImpactLevel.CRITICAL):
            recommendations.append(
                "Consider breaking this change into smaller, incremental modifications"
            )

        if modification_type == ModificationType.DELETE:
            recommendations.append(
                "Ensure all references are removed or updated before deletion"
            )

        if len(affected_symbols) > 10:
            recommendations.append(
                f"Large impact scope ({len(affected_symbols)} symbols). Run full test suite."
            )

        if hasattr(symbol, 'is_exported') and symbol.is_exported:
            recommendations.append(
                "Public symbol change - update documentation and changelog"
            )

        return recommendations

    def _generate_description(
        self,
        symbol: any,
        modification_type: ModificationType,
        affected_symbols: Set[str],
    ) -> str:
        """Generate human-readable description."""
        symbol_name = getattr(symbol, 'name', symbol_id)
        symbol_type = getattr(symbol, 'symbol_type', 'symbol')

        descriptions = {
            ModificationType.ADD: f"Adding new {symbol_type} '{symbol_name}'",
            ModificationType.DELETE: f"Deleting {symbol_type} '{symbol_name}' affects {len(affected_symbols)} symbols",
            ModificationType.MODIFY: f"Modifying {symbol_type} '{symbol_name}'",
            ModificationType.MOVE: f"Moving {symbol_type} '{symbol_name}'",
            ModificationType.RENAME: f"Renaming {symbol_type} '{symbol_name}' to '{symbol_name}'",
            ModificationType.REFACTOR: f"Refactoring {symbol_type} '{symbol_name}'",
        }

        return descriptions.get(modification_type, f"Changing {symbol_type} '{symbol_name}'")

    def _aggregate_impact_level(self, levels: List[ImpactLevel]) -> ImpactLevel:
        """Aggregate multiple impact levels."""
        priority = [
            ImpactLevel.CRITICAL,
            ImpactLevel.HIGH,
            ImpactLevel.MEDIUM,
            ImpactLevel.LOW,
            ImpactLevel.NONE,
        ]

        for level in priority:
            if level in levels:
                return level

        return ImpactLevel.NONE

    def _estimate_effort(self, impacts: List[ChangeImpact]) -> str:
        """Estimate effort required for changes."""
        total_affected = sum(len(i.affected_symbols) for i in impacts)
        breaking_count = sum(1 for i in impacts if i.breaking_change)
        high_impact = sum(1 for i in impacts if i.impact_level == ImpactLevel.HIGH)

        if breaking_count > 2 or high_impact > 5 or total_affected > 50:
            return "Large"
        elif breaking_count > 0 or high_impact > 2 or total_affected > 20:
            return "Medium"
        else:
            return "Small"
