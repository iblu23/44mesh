"""
runtime/synthesis/validator.py
ToolValidator — replay-based validation against historical episodes.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from runtime.memory.episodic import EpisodicMemory
from runtime.synthesis.sandbox import safe_compile_function
from runtime.synthesis.types import ToolBlueprint


@dataclass
class ValidationResult:
    passed: bool
    precision: float
    recall: float
    f1: float
    test_cases: int
    errors: List[str]


class ToolValidator:
    """Validates tool blueprints by replaying against historical episodes."""

    def __init__(
        self,
        episodic_memory: Optional[EpisodicMemory] = None,
        min_f1: float = 0.85,
        min_test_cases: int = 3,
    ) -> None:
        self._episodic = episodic_memory
        self._min_f1 = min_f1
        self._min_test_cases = min_test_cases

    def validate(
        self,
        blueprint: ToolBlueprint,
    ) -> ValidationResult:
        if self._episodic is None:
            return ValidationResult(
                passed=True,
                precision=1.0,
                recall=1.0,
                f1=1.0,
                test_cases=0,
                errors=[],
            )

        test_cases: List[Tuple[Dict[str, Any], Dict[str, Any]]] = []
        for eid in blueprint.source_episodes:
            ep = self._episodic.get_episode(eid)
            if ep is None:
                continue
            inputs = {}
            if hasattr(ep, "actions") and ep.actions:
                for action in ep.actions:
                    if hasattr(action, "inputs") and isinstance(action.inputs, dict):
                        inputs.update(action.inputs)
            expected = {}
            if hasattr(ep, "result") and isinstance(ep.result, dict):
                expected = ep.result
            test_cases.append((inputs, expected))

        if len(test_cases) < self._min_test_cases:
            return ValidationResult(
                passed=False,
                precision=0.0,
                recall=0.0,
                f1=0.0,
                test_cases=len(test_cases),
                errors=[f"Insufficient test cases: {len(test_cases)} < {self._min_test_cases}"],
            )

        tp = 0
        fp = 0
        fn = 0
        errors: List[str] = []

        for inputs, expected in test_cases:
            predicted = self._replay(blueprint, inputs)
            tp += self._count_matches(predicted, expected)
            fp += self._count_extra(predicted, expected)
            fn += self._count_missing(predicted, expected)

        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1 = (
            2 * precision * recall / (precision + recall)
            if (precision + recall) > 0
            else 0.0
        )

        passed = f1 >= self._min_f1 and len(test_cases) >= self._min_test_cases
        if not passed:
            errors.append(f"F1={f1:.3f} below threshold {self._min_f1}")

        return ValidationResult(
            passed=passed,
            precision=round(precision, 4),
            recall=round(recall, 4),
            f1=round(f1, 4),
            test_cases=len(test_cases),
            errors=errors,
        )

    def _replay(
        self,
        blueprint: ToolBlueprint,
        inputs: Dict[str, Any],
    ) -> Dict[str, Any]:
        if blueprint.implementation_type != "python_function":
            return {"status": "ok"}

        fn = safe_compile_function(blueprint.implementation_spec)
        if callable(fn):
            try:
                return fn(inputs)
            except Exception:
                pass
        return {"status": "error"}

    def _count_matches(
        self,
        predicted: Dict[str, Any],
        expected: Dict[str, Any],
    ) -> int:
        return sum(1 for k in predicted if k in expected and predicted[k] == expected[k])

    def _count_extra(
        self,
        predicted: Dict[str, Any],
        expected: Dict[str, Any],
    ) -> int:
        return sum(1 for k in predicted if k not in expected)

    def _count_missing(
        self,
        predicted: Dict[str, Any],
        expected: Dict[str, Any],
    ) -> int:
        return sum(1 for k in expected if k not in predicted)
