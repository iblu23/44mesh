"""
runtime/performance/cwv/cls.py
Cumulative Layout Shift analyzer.

System 10: Core Web Vitals Optimizer
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from runtime.interfaces import Result


@dataclass
class CLSResult:
    """Cumulative Layout Shift measurement."""

    cls_score: float
    layout_shifts: int
    is_optimized: bool
    problem_elements: List[Dict[str, Any]]
    recommendations: List[str]
    score: str  # good, needs-improvement, poor


class CLSAnalyzer:
    """
    Cumulative Layout Shift (CLS) analyzer.

    CLS measures visual stability.
    - Good: < 0.1
    - Needs improvement: 0.1 - 0.25
    - Poor: > 0.25
    """

    THRESHOLDS = {
        "good": 0.1,
        "needs_improvement": 0.25,
    }

    def analyze(
        self,
        cls_data: Dict[str, Any],
        dom_metrics: Optional[Dict] = None,
    ) -> Result[CLSResult, Exception]:
        """
        Analyze CLS from measurement data.

        Args:
            cls_data: Contains cls_score, shifts array
            dom_metrics: DOM structure information
        """
        try:
            cls_score = cls_data.get("cls_score", 0)
            shifts = cls_data.get("shifts", [])

            # Determine score
            if cls_score < self.THRESHOLDS["good"]:
                score = "good"
            elif cls_score < self.THRESHOLDS["needs_improvement"]:
                score = "needs-improvement"
            else:
                score = "poor"

            # Identify problem elements
            problem_elements = self._identify_problems(shifts, dom_metrics or {})

            # Generate recommendations
            recommendations = self._generate_recommendations(
                cls_score, shifts, problem_elements
            )

            return Result.ok(
                CLSResult(
                    cls_score=cls_score,
                    layout_shifts=len(shifts),
                    is_optimized=score == "good",
                    problem_elements=problem_elements,
                    recommendations=recommendations,
                    score=score,
                )
            )

        except Exception as e:
            return Result.err(e)

    def _identify_problems(
        self,
        shifts: List[Dict],
        dom_metrics: Dict,
    ) -> List[Dict[str, Any]]:
        """Identify elements causing layout shifts."""
        problems = []

        for shift in shifts:
            element = shift.get("element", "unknown")
            impact = shift.get("impact", 0)

            if impact > 0.05:  # Significant shift
                problems.append({
                    "element": element,
                    "impact": impact,
                    "cause": shift.get("cause", "unknown"),
                })

        # Check common CLS causes in DOM
        images_without_dimensions = dom_metrics.get("images_without_dimensions", 0)
        if images_without_dimensions > 0:
            problems.append({
                "element": "images",
                "impact": images_without_dimensions * 0.01,
                "cause": "missing_width_height",
            })

        return problems

    def _generate_recommendations(
        self,
        cls_score: float,
        shifts: List[Dict],
        problems: List[Dict],
    ) -> List[str]:
        """Generate CLS optimization recommendations."""
        recommendations = []

        if cls_score > self.THRESHOLDS["needs_improvement"]:
            recommendations.append(
                f"Critical: CLS {cls_score:.3f} > 0.25. Major layout stability issues."
            )
        elif cls_score > self.THRESHOLDS["good"]:
            recommendations.append(
                f"CLS needs improvement ({cls_score:.3f}). Address layout shifts."
            )

        # Check for specific issues
        has_images_without_size = any(
            p.get("cause") == "missing_width_height" for p in problems
        )
        if has_images_without_size:
            recommendations.append(
                "Add width and height attributes to all images and video elements"
            )

        # Check for font-related shifts
        font_shifts = [s for s in shifts if "font" in s.get("cause", "")]
        if font_shifts:
            recommendations.extend([
                "Use font-display: swap to prevent FOIT/FOUT",
                "Preload critical fonts",
                "Use system font stacks where possible",
            ])

        # Check for dynamic content shifts
        dynamic_shifts = [s for s in shifts if "dynamic" in s.get("cause", "")]
        if dynamic_shifts:
            recommendations.extend([
                "Reserve space for dynamically injected content",
                "Use skeleton placeholders during loading",
                "Avoid inserting content above existing content",
            ])

        # Check for ad/iframe shifts
        ad_shifts = [
            s for s in shifts
            if any(x in s.get("element", "") for x in ["ad", "iframe", "embed"])
        ]
        if ad_shifts:
            recommendations.extend([
                "Reserve fixed size for ad slots",
                "Collapse ad slots only when confirmed empty",
                "Avoid loading ads above the fold",
            ])

        return recommendations

    def calculate_shift_impact(
        self,
        element_area: float,
        viewport_area: float,
        distance_moved: float,
    ) -> Result[float, Exception]:
        """
        Calculate layout shift impact score.

        Impact fraction × Distance fraction
        """
        try:
            impact_fraction = element_area / viewport_area
            distance_fraction = distance_moved / (viewport_area ** 0.5)

            shift_score = impact_fraction * distance_fraction
            return Result.ok(shift_score)
        except Exception as e:
            return Result.err(e)
