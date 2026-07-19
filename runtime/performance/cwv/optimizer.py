"""
runtime/performance/cwv/optimizer.py
Web Vitals optimization coordinator.

System 10: Core Web Vitals Optimizer
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from runtime.interfaces import Result
from runtime.performance.cwv.cls import CLSAnalyzer, CLSResult
from runtime.performance.cwv.lcp import LCPAnalyzer, LCPResult
from runtime.performance.cwv.inp import INPAnalyzer, INPResult
from runtime.performance.cwv.ttfb import TTFBAnalyzer, TTFBResult


@dataclass
class WebVitalsReport:
    """Complete Web Vitals assessment."""

    lcp: Optional[LCPResult] = None
    cls: Optional[CLSResult] = None
    inp: Optional[INPResult] = None
    ttfb: Optional[TTFBResult] = None
    overall_score: str = "unknown"
    is_passing: bool = False
    all_recommendations: List[str] = field(default_factory=list)
    priority_actions: List[str] = field(default_factory=list)


@dataclass
class PerformanceBudget:
    """Performance budget for enforcement."""

    max_lcp_ms: float = 2500
    max_cls: float = 0.1
    max_inp_ms: float = 200
    max_ttfb_ms: float = 800
    max_total_js_kb: float = 300
    max_image_kb: float = 500
    max_font_count: int = 4


class WebVitalsOptimizer:
    """
    Coordinates Core Web Vitals measurement and optimization.

    Features:
    - Complete Web Vitals assessment (LCP, CLS, INP, TTFB)
    - Performance budget enforcement
    - Optimization recommendations
    - Priority action ranking
    """

    def __init__(self) -> None:
        self.lcp_analyzer = LCPAnalyzer()
        self.cls_analyzer = CLSAnalyzer()
        self.inp_analyzer = INPAnalyzer()
        self.ttfb_analyzer = TTFBAnalyzer()

    def analyze_all(
        self,
        metrics: Dict[str, Any],
    ) -> Result[WebVitalsReport, Exception]:
        """
        Analyze all Core Web Vitals.

        Args:
            metrics: Dictionary containing LCP, CLS, INP, and TTFB data
        """
        try:
            report = WebVitalsReport()
            all_recommendations = []

            # Analyze LCP
            if "lcp" in metrics:
                lcp_result = self.lcp_analyzer.analyze(
                    metrics["lcp"],
                    metrics.get("resource_timings"),
                )
                if lcp_result.is_ok:
                    report.lcp = lcp_result.value
                    all_recommendations.extend(report.lcp.recommendations)

            # Analyze CLS
            if "cls" in metrics:
                cls_result = self.cls_analyzer.analyze(
                    metrics["cls"],
                    metrics.get("dom_metrics"),
                )
                if cls_result.is_ok:
                    report.cls = cls_result.value
                    all_recommendations.extend(report.cls.recommendations)

            # Analyze INP
            if "inp" in metrics:
                inp_result = self.inp_analyzer.analyze(
                    metrics["inp"],
                    metrics.get("long_tasks"),
                    metrics.get("interactions"),
                )
                if inp_result.is_ok:
                    report.inp = inp_result.value
                    all_recommendations.extend(report.inp.recommendations)

            # Analyze TTFB
            if "ttfb" in metrics:
                ttfb_result = self.ttfb_analyzer.analyze(
                    metrics["ttfb"],
                    metrics.get("server_metrics"),
                )
                if ttfb_result.is_ok:
                    report.ttfb = ttfb_result.value
                    all_recommendations.extend(report.ttfb.recommendations)

            # Calculate overall status
            scores = []
            if report.lcp:
                scores.append(report.lcp.score)
            if report.cls:
                scores.append(report.cls.score)
            if report.inp:
                scores.append(report.inp.score)
            if report.ttfb:
                scores.append(report.ttfb.score)

            if scores:
                if all(s == "good" for s in scores):
                    report.overall_score = "good"
                    report.is_passing = True
                elif any(s == "poor" for s in scores):
                    report.overall_score = "poor"
                    report.is_passing = False
                else:
                    report.overall_score = "needs-improvement"
                    report.is_passing = False

            # Deduplicate and rank recommendations
            seen = set()
            unique_recommendations = []
            for rec in all_recommendations:
                key = rec[:50]  # Use first 50 chars as key
                if key not in seen:
                    seen.add(key)
                    unique_recommendations.append(rec)

            report.all_recommendations = unique_recommendations

            # Identify priority actions
            report.priority_actions = self._identify_priority_actions(report)

            return Result.ok(report)

        except Exception as e:
            return Result.err(e)

    def check_performance_budget(
        self,
        metrics: Dict[str, Any],
        budget: Optional[PerformanceBudget] = None,
    ) -> Result[Dict[str, Any], Exception]:
        """
        Check if metrics are within performance budget.

        Returns violations if any.
        """
        try:
            budget = budget or PerformanceBudget()
            violations = []
            warnings = []

            # Check LCP
            lcp_ms = metrics.get("lcp_ms", 0)
            if lcp_ms > budget.max_lcp_ms:
                violations.append({
                    "metric": "LCP",
                    "value": lcp_ms,
                    "limit": budget.max_lcp_ms,
                    "severity": "error",
                })
            elif lcp_ms > budget.max_lcp_ms * 0.8:
                warnings.append({
                    "metric": "LCP",
                    "value": lcp_ms,
                    "limit": budget.max_lcp_ms,
                    "message": "Approaching LCP budget limit",
                })

            # Check CLS
            cls_score = metrics.get("cls_score", 0)
            if cls_score > budget.max_cls:
                violations.append({
                    "metric": "CLS",
                    "value": cls_score,
                    "limit": budget.max_cls,
                    "severity": "error",
                })

            # Check INP
            inp_ms = metrics.get("inp_ms", 0)
            if inp_ms > budget.max_inp_ms:
                violations.append({
                    "metric": "INP",
                    "value": inp_ms,
                    "limit": budget.max_inp_ms,
                    "severity": "error",
                })
            elif inp_ms > budget.max_inp_ms * 0.8:
                warnings.append({
                    "metric": "INP",
                    "value": inp_ms,
                    "limit": budget.max_inp_ms,
                    "message": "Approaching INP budget limit",
                })

            # Check TTFB
            ttfb_ms = metrics.get("ttfb_ms", 0)
            if ttfb_ms > budget.max_ttfb_ms:
                violations.append({
                    "metric": "TTFB",
                    "value": ttfb_ms,
                    "limit": budget.max_ttfb_ms,
                    "severity": "error",
                })

            # Check JS size
            js_size = metrics.get("total_js_kb", 0)
            if js_size > budget.max_total_js_kb:
                violations.append({
                    "metric": "JS Size",
                    "value": js_size,
                    "limit": budget.max_total_js_kb,
                    "severity": "warning",
                })

            # Check image size
            image_size = metrics.get("total_image_kb", 0)
            if image_size > budget.max_image_kb:
                violations.append({
                    "metric": "Image Size",
                    "value": image_size,
                    "limit": budget.max_image_kb,
                    "severity": "warning",
                })

            # Check font count
            font_count = metrics.get("font_count", 0)
            if font_count > budget.max_font_count:
                violations.append({
                    "metric": "Font Count",
                    "value": font_count,
                    "limit": budget.max_font_count,
                    "severity": "warning",
                })

            return Result.ok({
                "is_within_budget": len(violations) == 0,
                "violations": violations,
                "warnings": warnings,
                "budget": {
                    "lcp_ms": budget.max_lcp_ms,
                    "cls": budget.max_cls,
                    "inp_ms": budget.max_inp_ms,
                    "ttfb_ms": budget.max_ttfb_ms,
                },
            })

        except Exception as e:
            return Result.err(e)

    def _identify_priority_actions(self, report: WebVitalsReport) -> List[str]:
        """Identify highest priority actions from report."""
        priorities = []

        # Critical issues first
        if report.lcp and report.lcp.score == "poor":
            priorities.append("URGENT: Fix LCP > 4s - optimize hero image")

        if report.cls and report.cls.score == "poor":
            priorities.append("URGENT: Fix CLS > 0.25 - add image dimensions")

        if report.inp and report.inp.score == "poor":
            priorities.append("URGENT: Fix INP > 500ms - reduce main thread blocking")

        if report.ttfb and report.ttfb.score == "poor":
            priorities.append("URGENT: Fix TTFB > 1.8s - optimize server response")

        # Then needs-improvement
        if report.lcp and report.lcp.score == "needs-improvement":
            priorities.append("Optimize LCP - consider CDN or image optimization")

        if report.cls and report.cls.score == "needs-improvement":
            priorities.append("Stabilize layout - reserve space for dynamic content")

        if report.inp and report.inp.score == "needs-improvement":
            priorities.append("Improve INP - yield to main thread, chunk long tasks")

        if report.ttfb and report.ttfb.score == "needs-improvement":
            priorities.append("Improve TTFB - add caching, optimize database")

        # Add top 3 recommendations from each
        for rec in report.all_recommendations[:6]:
            if rec not in priorities:
                priorities.append(rec)

        return priorities[:10]

    def get_optimization_checklist(
        self,
        report: WebVitalsReport,
    ) -> List[Dict[str, Any]]:
        """Generate actionable optimization checklist."""
        checklist = []

        # LCP optimizations
        if report.lcp and not report.lcp.is_optimized:
            checklist.extend([
                {
                    "task": "Optimize LCP image (compress, WebP, responsive)",
                    "priority": "high",
                    "metric": "LCP",
                },
                {
                    "task": "Preload critical resources",
                    "priority": "high",
                    "metric": "LCP",
                },
                {
                    "task": "Remove render-blocking resources",
                    "priority": "medium",
                    "metric": "LCP",
                },
            ])

        # INP optimizations
        if report.inp and not report.inp.is_optimized:
            checklist.extend([
                {
                    "task": "Break up long tasks with scheduler.yield() or setTimeout",
                    "priority": "high",
                    "metric": "INP",
                },
                {
                    "task": "Defer non-critical JavaScript execution",
                    "priority": "high",
                    "metric": "INP",
                },
                {
                    "task": "Use web workers for heavy computation",
                    "priority": "medium",
                    "metric": "INP",
                },
                {
                    "task": "Optimize event handler complexity",
                    "priority": "medium",
                    "metric": "INP",
                },
            ])

        # CLS optimizations
        if report.cls and not report.cls.is_optimized:
            checklist.extend([
                {
                    "task": "Add width/height to images and videos",
                    "priority": "high",
                    "metric": "CLS",
                },
                {
                    "task": "Reserve space for ads/embeds",
                    "priority": "high",
                    "metric": "CLS",
                },
                {
                    "task": "Avoid inserting content above fold",
                    "priority": "medium",
                    "metric": "CLS",
                },
            ])

        # TTFB optimizations
        if report.ttfb and not report.ttfb.is_optimized:
            checklist.extend([
                {
                    "task": "Enable server-side caching",
                    "priority": "high",
                    "metric": "TTFB",
                },
                {
                    "task": "Optimize database queries",
                    "priority": "high",
                    "metric": "TTFB",
                },
                {
                    "task": "Use CDN for edge caching",
                    "priority": "medium",
                    "metric": "TTFB",
                },
            ])

        return checklist
