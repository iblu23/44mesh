"""
runtime/performance/cwv/ttfb.py
Time to First Byte analyzer.

System 10: Core Web Vitals Optimizer
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from runtime.interfaces import Result


@dataclass
class TTFBResult:
    """Time to First Byte measurement."""

    ttfb_ms: float
    is_optimized: bool
    breakdown: Dict[str, float]
    recommendations: List[str]
    score: str  # good, needs-improvement, poor


class TTFBAnalyzer:
    """
    Time to First Byte (TTFB) analyzer.

    TTFB measures server responsiveness.
    - Good: < 800ms
    - Needs improvement: 800ms - 1.8s
    - Poor: > 1.8s
    """

    THRESHOLDS = {
        "good": 800,
        "needs_improvement": 1800,
    }

    def analyze(
        self,
        navigation_timing: Dict[str, float],
        server_metrics: Optional[Dict] = None,
    ) -> Result[TTFBResult, Exception]:
        """
        Analyze TTFB from navigation timing.

        Args:
            navigation_timing: Contains responseStart, requestStart
            server_metrics: Server-side timing breakdown
        """
        try:
            # Calculate TTFB
            response_start = navigation_timing.get("responseStart", 0)
            request_start = navigation_timing.get("requestStart", 0)
            ttfb_ms = response_start - request_start

            # Determine score
            if ttfb_ms < self.THRESHOLDS["good"]:
                score = "good"
            elif ttfb_ms < self.THRESHOLDS["needs_improvement"]:
                score = "needs-improvement"
            else:
                score = "poor"

            # Break down components
            breakdown = self._breakdown_timing(navigation_timing, server_metrics)

            # Generate recommendations
            recommendations = self._generate_recommendations(ttfb_ms, breakdown)

            return Result.ok(
                TTFBResult(
                    ttfb_ms=ttfb_ms,
                    is_optimized=score == "good",
                    breakdown=breakdown,
                    recommendations=recommendations,
                    score=score,
                )
            )

        except Exception as e:
            return Result.err(e)

    def _breakdown_timing(
        self,
        nav_timing: Dict[str, float],
        server_metrics: Optional[Dict],
    ) -> Dict[str, float]:
        """Break down TTFB into components."""
        breakdown = {}

        # Navigation timing breakdown
        dns_lookup = nav_timing.get("domainLookupEnd", 0) - nav_timing.get(
            "domainLookupStart", 0
        )
        tcp_connect = nav_timing.get("connectEnd", 0) - nav_timing.get("connectStart", 0)
        ssl_handshake = nav_timing.get("connectEnd", 0) - nav_timing.get(
            "secureConnectionStart", 0
        ) if nav_timing.get("secureConnectionStart", 0) > 0 else 0

        request_time = nav_timing.get("requestStart", 0) - nav_timing.get(
            "connectEnd", 0
        )

        response_time = nav_timing.get("responseStart", 0) - nav_timing.get(
            "requestStart", 0
        )

        breakdown = {
            "dns_lookup_ms": dns_lookup,
            "tcp_connect_ms": tcp_connect,
            "ssl_handshake_ms": ssl_handshake,
            "request_time_ms": request_time,
            "response_time_ms": response_time,
        }

        # Add server metrics if available
        if server_metrics:
            breakdown["server_processing_ms"] = server_metrics.get(
                "processing_time_ms", 0
            )
            breakdown["database_query_ms"] = server_metrics.get("db_time_ms", 0)
            breakdown["cache_hit"] = server_metrics.get("cache_hit", False)

        return breakdown

    def _generate_recommendations(
        self,
        ttfb_ms: float,
        breakdown: Dict[str, float],
    ) -> List[str]:
        """Generate TTFB optimization recommendations."""
        recommendations = []

        if ttfb_ms > self.THRESHOLDS["needs_improvement"]:
            recommendations.append(
                f"Critical: TTFB {ttfb_ms:.0f}ms > 1.8s. Server response too slow."
            )
        elif ttfb_ms > self.THRESHOLDS["good"]:
            recommendations.append(
                f"TTFB needs improvement ({ttfb_ms:.0f}ms). Optimize server response."
            )

        # Analyze breakdown
        dns_time = breakdown.get("dns_lookup_ms", 0)
        if dns_time > 100:
            recommendations.append(
                f"Slow DNS lookup ({dns_time:.0f}ms). Consider DNS prefetching."
            )

        tcp_time = breakdown.get("tcp_connect_ms", 0)
        if tcp_time > 200:
            recommendations.append(
                "TCP connection slow. Enable TCP Fast Open, use CDN."
            )

        ssl_time = breakdown.get("ssl_handshake_ms", 0)
        if ssl_time > 200:
            recommendations.extend([
                "SSL handshake slow. Use TLS 1.3, OCSP stapling.",
                "Consider using a CDN with edge SSL termination.",
            ])

        server_time = breakdown.get("server_processing_ms", 0)
        if server_time > 500:
            recommendations.extend([
                "Server processing slow. Profile application code.",
                "Add caching for database queries.",
                "Consider using a CDN for static assets.",
            ])

        # Check cache
        if not breakdown.get("cache_hit", True):
            recommendations.append(
                "Cache miss detected. Implement response caching."
            )

        db_time = breakdown.get("database_query_ms", 0)
        if db_time > 100:
            recommendations.extend([
                f"Database queries slow ({db_time:.0f}ms). Add indexes, optimize queries.",
                "Implement query result caching.",
            ])

        return recommendations

    def estimate_ttfb_components(
        self,
        network_latency_ms: float,
        server_processing_ms: float,
        database_time_ms: float = 0,
    ) -> Result[Dict[str, float], Exception]:
        """Estimate TTFB from component times."""
        try:
            total = network_latency_ms + server_processing_ms + database_time_ms

            return Result.ok({
                "estimated_ttfb_ms": total,
                "network_latency_ms": network_latency_ms,
                "server_processing_ms": server_processing_ms,
                "database_time_ms": database_time_ms,
            })
        except Exception as e:
            return Result.err(e)
