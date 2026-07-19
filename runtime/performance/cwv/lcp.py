"""
runtime/performance/cwv/lcp.py
Largest Contentful Paint analyzer.

System 10: Core Web Vitals Optimizer
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from runtime.interfaces import Result


@dataclass
class LCPResult:
    """Largest Contentful Paint measurement."""

    lcp_ms: float
    lcp_element: str
    is_optimized: bool
    recommendations: List[str]
    score: str  # good, needs-improvement, poor


class LCPAnalyzer:
    """
    Largest Contentful Paint (LCP) analyzer.

    LCP measures loading performance.
    - Good: < 2.5s
    - Needs improvement: 2.5s - 4s
    - Poor: > 4s
    """

    THRESHOLDS = {
        "good": 2500,
        "needs_improvement": 4000,
    }

    def analyze(
        self,
        page_metrics: Dict[str, Any],
        resource_timings: Optional[List[Dict]] = None,
    ) -> Result[LCPResult, Exception]:
        """
        Analyze LCP from page metrics.

        Args:
            page_metrics: Contains lcp_ms, lcp_element
            resource_timings: List of resource loading times
        """
        try:
            lcp_ms = page_metrics.get("lcp_ms", 0)
            lcp_element = page_metrics.get("lcp_element", "unknown")

            # Determine score
            if lcp_ms < self.THRESHOLDS["good"]:
                score = "good"
            elif lcp_ms < self.THRESHOLDS["needs_improvement"]:
                score = "needs-improvement"
            else:
                score = "poor"

            # Generate recommendations
            recommendations = self._generate_recommendations(
                lcp_ms, lcp_element, resource_timings or []
            )

            return Result.ok(
                LCPResult(
                    lcp_ms=lcp_ms,
                    lcp_element=lcp_element,
                    is_optimized=score == "good",
                    recommendations=recommendations,
                    score=score,
                )
            )

        except Exception as e:
            return Result.err(e)

    def _generate_recommendations(
        self,
        lcp_ms: float,
        lcp_element: str,
        resource_timings: List[Dict],
    ) -> List[str]:
        """Generate LCP optimization recommendations."""
        recommendations = []

        if lcp_ms > self.THRESHOLDS["needs_improvement"]:
            recommendations.append(
                "Critical: LCP > 4s. Optimize hero image or largest content element."
            )
        elif lcp_ms > self.THRESHOLDS["good"]:
            recommendations.append(
                "LCP needs improvement. Consider image optimization or CDN."
            )

        # Check if LCP element is an image
        if "image" in lcp_element.lower() or "img" in lcp_element.lower():
            recommendations.extend([
                "Optimize LCP image: use WebP format",
                "Implement responsive images with srcset",
                "Add preload hint for LCP image",
                "Compress and resize image appropriately",
            ])

        # Check for render-blocking resources
        blocking_resources = [
            r for r in resource_timings
            if r.get("is_render_blocking", False)
        ]
        if blocking_resources:
            recommendations.append(
                f"Defer or async {len(blocking_resources)} render-blocking resources"
            )

        # Check server response time
        slow_resources = [
            r for r in resource_timings
            if r.get("duration_ms", 0) > 500
        ]
        if slow_resources:
            recommendations.append(
                "Improve server response time for slow-loading resources"
            )

        return recommendations

    def estimate_lcp(
        self,
        server_response_ms: float,
        render_delay_ms: float,
        resource_load_ms: float,
    ) -> Result[float, Exception]:
        """Estimate LCP from component timings."""
        try:
            # LCP ≈ TTFB + Render Delay + Resource Load
            estimated_lcp = server_response_ms + render_delay_ms + resource_load_ms
            return Result.ok(estimated_lcp)
        except Exception as e:
            return Result.err(e)
