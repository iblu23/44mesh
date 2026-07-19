"""
runtime/cro/ab_testing.py
A/B testing framework.

System 12: CRO System
"""

from __future__ import annotations

import hashlib
import random
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from runtime.interfaces import Result


@dataclass
class Variant:
    """A/B test variant."""

    id: str
    name: str
    traffic_allocation: float  # 0.0 - 1.0
    config: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ABTest:
    """A/B test definition."""

    test_id: str
    name: str
    variants: List[Variant]
    target_metric: str
    min_sample_size: int = 1000
    confidence_level: float = 0.95
    is_running: bool = False


class ABTestFramework:
    """
    A/B testing framework for conversion optimization.

    Features:
    - Variant assignment
    - Traffic allocation
    - Statistical significance
    - Test orchestration
    """

    def __init__(self) -> None:
        self._tests: Dict[str, ABTest] = {}
        self._assignments: Dict[str, str] = {}  # user_id -> variant_id

    def create_test(
        self,
        name: str,
        variants: List[Dict[str, Any]],
        target_metric: str,
        sample_size: int = 1000,
    ) -> Result[ABTest, Exception]:
        """Create a new A/B test."""
        try:
            test_id = f"test_{hashlib.md5(name.encode()).hexdigest()[:8]}"

            # Build variants
            variant_objects = []
            total_allocation = 0

            for i, v in enumerate(variants):
                allocation = v.get("traffic_allocation", 1.0 / len(variants))
                total_allocation += allocation

                variant_objects.append(
                    Variant(
                        id=f"{test_id}_v{i}",
                        name=v.get("name", f"Variant {i}"),
                        traffic_allocation=allocation,
                        config=v.get("config", {}),
                    )
                )

            # Validate allocations sum to ~1.0
            if abs(total_allocation - 1.0) > 0.01:
                return Result.err(
                    ValueError(f"Traffic allocations must sum to 1.0, got {total_allocation}")
                )

            test = ABTest(
                test_id=test_id,
                name=name,
                variants=variant_objects,
                target_metric=target_metric,
                min_sample_size=sample_size,
                is_running=False,
            )

            self._tests[test_id] = test

            return Result.ok(test)

        except Exception as e:
            return Result.err(e)

    def assign_variant(
        self,
        test_id: str,
        user_id: str,
    ) -> Result[str, Exception]:
        """Assign a variant to a user (sticky assignment)."""
        try:
            test = self._tests.get(test_id)
            if not test:
                return Result.err(ValueError(f"Test not found: {test_id}"))

            # Check if already assigned
            assignment_key = f"{test_id}:{user_id}"
            if assignment_key in self._assignments:
                return Result.ok(self._assignments[assignment_key])

            # Deterministic assignment based on user_id hash
            hash_input = f"{test_id}:{user_id}"
            hash_val = int(hashlib.md5(hash_input.encode()).hexdigest(), 16)

            # Use hash to select variant based on traffic allocation
            rand_val = (hash_val % 1000) / 1000.0
            cumulative = 0.0

            for variant in test.variants:
                cumulative += variant.traffic_allocation
                if rand_val <= cumulative:
                    self._assignments[assignment_key] = variant.id
                    return Result.ok(variant.id)

            # Fallback to control
            return Result.ok(test.variants[0].id)

        except Exception as e:
            return Result.err(e)

    def get_variant_config(
        self,
        test_id: str,
        variant_id: str,
    ) -> Result[Dict[str, Any], Exception]:
        """Get configuration for a variant."""
        try:
            test = self._tests.get(test_id)
            if not test:
                return Result.err(ValueError(f"Test not found: {test_id}"))

            for variant in test.variants:
                if variant.id == variant_id:
                    return Result.ok(variant.config)

            return Result.err(ValueError(f"Variant not found: {variant_id}"))

        except Exception as e:
            return Result.err(e)

    def start_test(self, test_id: str) -> Result[bool, Exception]:
        """Start an A/B test."""
        try:
            test = self._tests.get(test_id)
            if not test:
                return Result.err(ValueError(f"Test not found: {test_id}"))

            test.is_running = True
            return Result.ok(True)

        except Exception as e:
            return Result.err(e)

    def stop_test(self, test_id: str) -> Result[bool, Exception]:
        """Stop an A/B test."""
        try:
            test = self._tests.get(test_id)
            if not test:
                return Result.err(ValueError(f"Test not found: {test_id}"))

            test.is_running = False
            return Result.ok(True)

        except Exception as e:
            return Result.err(e)

    def calculate_significance(
        self,
        variant_a_conversions: int,
        variant_a_visitors: int,
        variant_b_conversions: int,
        variant_b_visitors: int,
        confidence: float = 0.95,
    ) -> Result[Dict[str, Any], Exception]:
        """
        Calculate statistical significance.

        Simple z-test for proportions.
        """
        try:
            # Conversion rates
            rate_a = variant_a_conversions / variant_a_visitors if variant_a_visitors > 0 else 0
            rate_b = variant_b_conversions / variant_b_visitors if variant_b_visitors > 0 else 0

            # Pooled probability
            total_conversions = variant_a_conversions + variant_b_conversions
            total_visitors = variant_a_visitors + variant_b_visitors
            p_pooled = total_conversions / total_visitors if total_visitors > 0 else 0

            # Standard error
            se = (
                p_pooled * (1 - p_pooled) * (1 / variant_a_visitors + 1 / variant_b_visitors)
            ) ** 0.5

            # Z-score
            z_score = (rate_b - rate_a) / se if se > 0 else 0

            # Approximate p-value (two-tailed)
            # Using rough approximation
            p_value = 2 * (1 - self._normal_cdf(abs(z_score)))

            is_significant = p_value < (1 - confidence)

            lift = ((rate_b - rate_a) / rate_a * 100) if rate_a > 0 else 0

            return Result.ok({
                "is_significant": is_significant,
                "p_value": round(p_value, 4),
                "z_score": round(z_score, 4),
                "confidence_level": confidence,
                "lift_percent": round(lift, 2),
                "rate_a": round(rate_a * 100, 2),
                "rate_b": round(rate_b * 100, 2),
            })

        except Exception as e:
            return Result.err(e)

    def _normal_cdf(self, x: float) -> float:
        """Approximation of normal CDF."""
        # Abramowitz and Stegun approximation
        b1 = 0.319381530
        b2 = -0.356563782
        b3 = 1.781477937
        b4 = -1.821255978
        b5 = 1.330274429
        p = 0.2316419
        c = 0.39894228

        if x >= 0.0:
            t = 1.0 / (1.0 + p * x)
            return 1.0 - c * (
                (-x * x / 2.0).exp() if hasattr(float, "exp") else 2.71828 ** (-x * x / 2.0)
            ) * (t * (b1 + t * (b2 + t * (b3 + t * (b4 + t * b5)))))
        else:
            return 1.0 - self._normal_cdf(-x)
