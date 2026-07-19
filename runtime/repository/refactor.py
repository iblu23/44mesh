"""
runtime/repository/refactor.py
Safe refactoring framework for automated code modifications.

Implements:
- Refactoring operation definitions
- Safety checks and preconditions
- Step-by-step execution
- Rollback capabilities
- Change preview
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

from runtime.interfaces import Result
from runtime.repository.impact import ChangeImpact, ImpactAnalyzer, ImpactLevel, ModificationType


# =============================================================================
# Refactoring Types
# =============================================================================

class RefactoringType(str, Enum):
    """Types of refactoring operations."""

    RENAME = "rename"
    MOVE = "move"
    EXTRACT_METHOD = "extract_method"
    EXTRACT_CLASS = "extract_class"
    INLINE = "inline"
    INTRODUCE_PARAMETER = "introduce_parameter"
    REMOVE_PARAMETER = "remove_parameter"
    CONVERT_TO_INTERFACE = "convert_to_interface"
    PULL_UP = "pull_up"
    PUSH_DOWN = "push_down"


# =============================================================================
# Safety Check
# =============================================================================

@dataclass
class SafetyCheck:
    """A safety check for refactoring."""

    check_name: str
    passed: bool
    message: str
    severity: str  # info, warning, error
    details: Dict[str, Any] = field(default_factory=dict)


# =============================================================================
# Refactoring Operation
# =============================================================================

@dataclass
class RefactoringOperation:
    """A single step in a refactoring."""

    operation_id: str
    refactoring_type: RefactoringType
    target_symbol_id: str
    parameters: Dict[str, Any]  # Operation-specific parameters
    safety_checks: List[SafetyCheck] = field(default_factory=list)
    preview_changes: List[Tuple[str, str, str]] = field(default_factory=list)  # (file, before, after)
    estimated_impact: Optional[ChangeImpact] = None


# =============================================================================
# Refactoring Plan
# =============================================================================

@dataclass
class RefactoringPlan:
    """Plan for executing a refactoring."""

    plan_id: str
    description: str
    operations: List[RefactoringOperation]
    total_files_affected: int
    total_symbols_affected: int
    safety_score: float  # 0-1
    can_execute: bool
    warnings: List[str] = field(default_factory=list)

    def to_summary(self) -> Dict[str, Any]:
        """Get plan summary."""
        return {
            "plan_id": self.plan_id,
            "description": self.description,
            "operations": len(self.operations),
            "files_affected": self.total_files_affected,
            "symbols_affected": self.total_symbols_affected,
            "safety_score": self.safety_score,
            "can_execute": self.can_execute,
            "warnings": self.warnings,
        }


# =============================================================================
# Refactoring Engine
# =============================================================================

class RefactoringEngine:
    """Engine for safe refactoring operations."""

    def __init__(self, index, graph, impact_analyzer) -> None:
        self.index = index
        self.graph = graph
        self.impact_analyzer = impact_analyzer

    def plan_rename(
        self,
        symbol_id: str,
        new_name: str,
    ) -> RefactoringPlan:
        """Plan a rename refactoring."""
        operations: List[RefactoringOperation] = []
        warnings: List[str] = []

        symbol = self.index.get_symbol(symbol_id)
        if not symbol:
            return RefactoringPlan(
                plan_id=f"rename-{symbol_id}",
                description=f"Rename of unknown symbol",
                operations=[],
                total_files_affected=0,
                total_symbols_affected=0,
                safety_score=0.0,
                can_execute=False,
                warnings=["Symbol not found"],
            )

        old_name = symbol.name

        # Check for name conflicts
        conflict_check = self._check_name_conflict(symbol, new_name)

        # Find all references
        refs = self.index.get_reverse_references(symbol_id)

        # Create operation for the definition
        def_op = RefactoringOperation(
            operation_id=f"rename-def-{symbol_id}",
            refactoring_type=RefactoringType.RENAME,
            target_symbol_id=symbol_id,
            parameters={"old_name": old_name, "new_name": new_name},
            safety_checks=[conflict_check] if conflict_check else [],
            preview_changes=[(symbol.file_path, old_name, new_name)],
        )
        operations.append(def_op)

        # Create operations for each reference
        affected_files: Set[str] = {symbol.file_path}
        affected_symbols: Set[str] = {symbol_id}

        for ref in refs:
            ref_symbol = self.index.get_symbol(ref.source_id)
            if ref_symbol:
                affected_files.add(ref_symbol.file_path)
                affected_symbols.add(ref.source_id)

                op = RefactoringOperation(
                    operation_id=f"rename-ref-{ref.ref_id}",
                    refactoring_type=RefactoringType.RENAME,
                    target_symbol_id=ref.source_id,
                    parameters={
                        "old_name": old_name,
                        "new_name": new_name,
                        "reference_context": ref.context,
                    },
                    preview_changes=[(ref_symbol.file_path, old_name, new_name)],
                )
                operations.append(op)

        # Calculate safety score
        safety_checks = [conflict_check] if conflict_check else []
        safety_score = self._calculate_safety_score(safety_checks)

        # Determine if can execute
        can_execute = all(c.passed or c.severity != "error" for c in safety_checks)

        if not conflict_check.passed:
            warnings.append(f"Name conflict detected: '{new_name}' already exists")

        return RefactoringPlan(
            plan_id=f"rename-{symbol_id}-to-{new_name}",
            description=f"Rename '{old_name}' to '{new_name}'",
            operations=operations,
            total_files_affected=len(affected_files),
            total_symbols_affected=len(affected_symbols),
            safety_score=safety_score,
            can_execute=can_execute,
            warnings=warnings,
        )

    def plan_extract_method(
        self,
        file_path: str,
        start_line: int,
        end_line: int,
        method_name: str,
        target_class_id: Optional[str] = None,
    ) -> RefactoringPlan:
        """Plan extract method refactoring."""
        operations: List[RefactoringOperation] = []
        warnings: List[str] = []

        # Check if method name already exists
        if target_class_id:
            class_symbol = self.index.get_symbol(target_class_id)
            if class_symbol:
                children = self.index.get_children(target_class_id)
                if any(c.name == method_name for c in children):
                    warnings.append(f"Method '{method_name}' already exists in class")

        # Create operation
        op = RefactoringOperation(
            operation_id=f"extract-method-{file_path}-{start_line}",
            refactoring_type=RefactoringType.EXTRACT_METHOD,
            target_symbol_id=target_class_id or "",
            parameters={
                "file_path": file_path,
                "start_line": start_line,
                "end_line": end_line,
                "method_name": method_name,
            },
            preview_changes=[(file_path, "# extracted code", f"def {method_name}(...)")],
        )
        operations.append(op)

        return RefactoringPlan(
            plan_id=f"extract-method-{method_name}",
            description=f"Extract method '{method_name}' from lines {start_line}-{end_line}",
            operations=operations,
            total_files_affected=1,
            total_symbols_affected=1,
            safety_score=0.9,  # Generally safe
            can_execute=True,
            warnings=warnings,
        )

    def plan_move(
        self,
        symbol_id: str,
        target_file: str,
    ) -> RefactoringPlan:
        """Plan move refactoring."""
        operations: List[RefactoringOperation] = []
        warnings: List[str] = []

        symbol = self.index.get_symbol(symbol_id)
        if not symbol:
            return self._empty_plan("move", "Symbol not found")

        # Check dependencies
        deps = self.graph.get_dependencies(symbol_id)
        if deps:
            warnings.append(f"Symbol has {len(deps)} dependencies that may need updates")

        # Check if target file exists
        # In real implementation, verify file existence

        # Find all files that reference this symbol
        refs = self.index.get_reverse_references(symbol_id)
        affected_files: Set[str] = {symbol.file_path, target_file}
        affected_symbols: Set[str] = {symbol_id}

        for ref in refs:
            ref_symbol = self.index.get_symbol(ref.source_id)
            if ref_symbol:
                affected_files.add(ref_symbol.file_path)
                affected_symbols.add(ref.source_id)

        # Create move operation
        op = RefactoringOperation(
            operation_id=f"move-{symbol_id}",
            refactoring_type=RefactoringType.MOVE,
            target_symbol_id=symbol_id,
            parameters={
                "source_file": symbol.file_path,
                "target_file": target_file,
                "symbol_name": symbol.name,
            },
            preview_changes=[
                (symbol.file_path, f"class {symbol.name}", "# moved"),
                (target_file, "", f"class {symbol.name}"),
            ],
        )
        operations.append(op)

        # Create update operations for imports
        for file_path in affected_files:
            if file_path != symbol.file_path and file_path != target_file:
                update_op = RefactoringOperation(
                    operation_id=f"update-import-{file_path}",
                    refactoring_type=RefactoringType.MOVE,
                    target_symbol_id="",
                    parameters={
                        "file_path": file_path,
                        "old_import": symbol.file_path,
                        "new_import": target_file,
                    },
                )
                operations.append(update_op)

        return RefactoringPlan(
            plan_id=f"move-{symbol.name}-to-{target_file}",
            description=f"Move '{symbol.name}' to {target_file}",
            operations=operations,
            total_files_affected=len(affected_files),
            total_symbols_affected=len(affected_symbols),
            safety_score=0.7 if not warnings else 0.5,
            can_execute=len(warnings) < 3,
            warnings=warnings,
        )

    def validate_plan(self, plan: RefactoringPlan) -> List[SafetyCheck]:
        """Validate a refactoring plan."""
        checks: List[SafetyCheck] = []

        # Check each operation
        for op in plan.operations:
            # Verify symbol exists
            symbol = self.index.get_symbol(op.target_symbol_id)
            if not symbol and op.target_symbol_id:
                checks.append(SafetyCheck(
                    check_name="symbol_exists",
                    passed=False,
                    message=f"Symbol {op.target_symbol_id} not found",
                    severity="error",
                ))
                continue

            # Operation-specific checks
            if op.refactoring_type == RefactoringType.RENAME:
                conflict = self._check_name_conflict(symbol, op.parameters.get("new_name", ""))
                checks.append(conflict)

        # Overall plan checks
        if plan.total_files_affected > 20:
            checks.append(SafetyCheck(
                check_name="scope_check",
                passed=False,
                message=f"Large refactoring affects {plan.total_files_affected} files",
                severity="warning",
            ))

        return checks

    def preview_changes(self, plan: RefactoringPlan) -> List[Tuple[str, str, str]]:
        """Generate preview of all changes."""
        changes: List[Tuple[str, str, str]] = []

        for op in plan.operations:
            changes.extend(op.preview_changes)

        return changes

    def estimate_impact(self, plan: RefactoringPlan) -> ChangeImpact:
        """Estimate impact of a refactoring plan."""
        # Use impact analyzer
        symbols_to_check = [
            op.target_symbol_id for op in plan.operations if op.target_symbol_id
        ]

        if not symbols_to_check:
            return ChangeImpact(
                symbol_id="",
                modification_type=ModificationType.REFACTOR,
                impact_level=ImpactLevel.LOW,
                affected_symbols=set(),
                affected_files=set(),
                affected_tests=set(),
                risk_score=0.0,
                breaking_change=False,
                description="Empty refactoring",
            )

        # Analyze first symbol as representative
        return self.impact_analyzer.analyze_change(
            symbols_to_check[0],
            ModificationType.REFACTOR,
        )

    def _check_name_conflict(self, symbol, new_name: str) -> SafetyCheck:
        """Check if new name conflicts with existing symbols."""
        if not symbol:
            return SafetyCheck(
                check_name="name_conflict",
                passed=False,
                message="Invalid symbol",
                severity="error",
            )

        # Find symbols with same name in same scope
        same_name = self.index.find_by_name(new_name)

        for other in same_name:
            if other.file_path == symbol.file_path and other.symbol_id != symbol.symbol_id:
                return SafetyCheck(
                    check_name="name_conflict",
                    passed=False,
                    message=f"Name '{new_name}' already exists in {symbol.file_path}",
                    severity="error",
                    details={"conflicting_symbol": other.symbol_id},
                )

        return SafetyCheck(
            check_name="name_conflict",
            passed=True,
            message=f"Name '{new_name}' is available",
            severity="info",
        )

    def _calculate_safety_score(self, checks: List[SafetyCheck]) -> float:
        """Calculate overall safety score from checks."""
        if not checks:
            return 1.0

        passed = sum(1 for c in checks if c.passed)
        return passed / len(checks)

    def _empty_plan(self, operation_type: str, reason: str) -> RefactoringPlan:
        """Create an empty plan with error."""
        return RefactoringPlan(
            plan_id=f"{operation_type}-failed",
            description=f"Failed to create {operation_type} plan",
            operations=[],
            total_files_affected=0,
            total_symbols_affected=0,
            safety_score=0.0,
            can_execute=False,
            warnings=[reason],
        )
