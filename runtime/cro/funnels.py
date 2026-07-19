"""
runtime/cro/funnels.py
Funnel analysis system.

System 12: CRO System
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from runtime.interfaces import Result


@dataclass
class FunnelStep:
    """Single step in a funnel."""

    step_id: str
    name: str
    visitors: int = 0
    conversions: int = 0
    drop_off: int = 0
    conversion_rate: float = 0.0
    avg_time_seconds: float = 0.0


@dataclass
class FunnelAnalysis:
    """Complete funnel analysis."""

    funnel_id: str
    name: str
    steps: List[FunnelStep]
    overall_conversion: float = 0.0
    total_drop_off: float = 0.0
    recommendations: List[str] = field(default_factory=list)


class FunnelAnalyzer:
    """
    Funnel analysis for conversion optimization.

    Analyzes:
    - Step-by-step conversion
    - Drop-off points
    - Time to convert
    - Optimization opportunities
    """

    def __init__(self) -> None:
        pass

    def analyze_funnel(
        self,
        funnel_id: str,
        name: str,
        step_data: List[Dict[str, Any]],
    ) -> Result[FunnelAnalysis, Exception]:
        """
        Analyze funnel from step data.

        Args:
            step_data: List of {step_id, name, visitors, conversions, avg_time_seconds}
        """
        try:
            steps = []
            prev_visitors = None

            for i, data in enumerate(step_data):
                visitors = data.get("visitors", 0)
                conversions = data.get("conversions", 0)

                # Calculate drop-off from previous step
                if prev_visitors is not None:
                    drop_off = prev_visitors - visitors
                    conversion_rate = (visitors / prev_visitors * 100) if prev_visitors > 0 else 0
                else:
                    drop_off = 0
                    conversion_rate = 100.0  # First step

                step = FunnelStep(
                    step_id=data.get("step_id", f"step_{i}"),
                    name=data.get("name", f"Step {i + 1}"),
                    visitors=visitors,
                    conversions=conversions,
                    drop_off=drop_off,
                    conversion_rate=round(conversion_rate, 2),
                    avg_time_seconds=data.get("avg_time_seconds", 0),
                )
                steps.append(step)
                prev_visitors = visitors

            # Calculate overall metrics
            if steps:
                first_step_visitors = steps[0].visitors
                last_step_conversions = steps[-1].conversions
                overall_conversion = (
                    (last_step_conversions / first_step_visitors * 100)
                    if first_step_visitors > 0
                    else 0
                )
                total_drop_off = 100 - overall_conversion
            else:
                overall_conversion = 0
                total_drop_off = 0

            # Generate recommendations
            recommendations = self._generate_recommendations(steps)

            return Result.ok(
                FunnelAnalysis(
                    funnel_id=funnel_id,
                    name=name,
                    steps=steps,
                    overall_conversion=round(overall_conversion, 2),
                    total_drop_off=round(total_drop_off, 2),
                    recommendations=recommendations,
                )
            )

        except Exception as e:
            return Result.err(e)

    def _generate_recommendations(self, steps: List[FunnelStep]) -> List[str]:
        """Generate funnel optimization recommendations."""
        recommendations = []

        if not steps:
            return recommendations

        # Find biggest drop-off
        max_drop_off = max(steps, key=lambda s: s.drop_off)
        if max_drop_off.drop_off > 0:
            recommendations.append(
                f"Highest drop-off at '{max_drop_off.name}' ({max_drop_off.drop_off} visitors lost)"
            )

        # Check for slow steps
        slow_steps = [s for s in steps if s.avg_time_seconds > 60]
        for step in slow_steps:
            recommendations.append(
                f"Step '{step.name}' takes {step.avg_time_seconds:.0f}s avg - optimize for speed"
            )

        # Check conversion rates
        low_conversion_steps = [s for s in steps if 0 < s.conversion_rate < 50]
        for step in low_conversion_steps:
            recommendations.append(
                f"Low conversion at '{step.name}' ({step.conversion_rate:.1f}%) - review UX"
            )

        # Overall funnel health
        if steps[0].visitors > 0:
            final_rate = steps[-1].conversions / steps[0].visitors
            if final_rate < 0.1:
                recommendations.append(
                    "Overall conversion < 10% - major funnel optimization needed"
                )
            elif final_rate < 0.2:
                recommendations.append(
                    "Consider simplifying funnel - conversion < 20%"
                )

        return recommendations

    def identify_bottlenecks(
        self,
        analysis: FunnelAnalysis,
        threshold_percent: float = 30.0,
    ) -> List[FunnelStep]:
        """Identify funnel bottleneck steps."""
        return [
            step for step in analysis.steps
            if step.conversion_rate < (100 - threshold_percent)
            and step.drop_off > 0
        ]
