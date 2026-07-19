"""
runtime/monitoring/exporter.py
Prometheus metrics exporter.

System 4.2: Production Readiness - Metrics & Monitoring
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from runtime.interfaces import Result
from runtime.monitoring.collector import MetricsCollector


class PrometheusExporter:
    """
    Prometheus metrics exporter.

    Exports metrics in Prometheus text format for scraping.
    """

    def __init__(self, collector: MetricsCollector) -> None:
        self._collector = collector

    def export(self) -> Result[str, Exception]:
        """
        Export all metrics in Prometheus format.

        Returns text format compatible with Prometheus scraping.
        """
        try:
            lines = []

            # Export gauges
            for key, value in self._collector._gauges.items():
                name, labels = self._parse_key(key)
                lines.append(self._format_metric(name, value, labels, "gauge"))

            # Export counters
            for key, value in self._collector._counters.items():
                name, labels = self._parse_key(key)
                lines.append(self._format_metric(name, value, labels, "counter"))

            # Export histograms
            for key, values in self._collector._histograms.items():
                name, labels = self._parse_key(key)
                stats = self._collector.get_histogram_stats(name, labels)

                # Count
                lines.append(
                    self._format_metric(f"{name}_count", stats["count"], labels, "counter")
                )
                # Sum
                lines.append(
                    self._format_metric(f"{name}_sum", stats["sum"], labels, "counter")
                )
                # Bucket (simplified - just one bucket)
                lines.append(
                    self._format_metric(
                        f"{name}_bucket", stats["count"], {**labels, "le": "+Inf"}, "histogram"
                    )
                )

            return Result.ok("\n".join(lines))

        except Exception as e:
            return Result.err(e)

    def _parse_key(self, key: str) -> tuple:
        """Parse metric key into name and labels."""
        if "{" in key:
            name, labels_str = key.split("{", 1)
            labels_str = labels_str.rstrip("}")
            labels = {}
            for part in labels_str.split(","):
                if "=" in part:
                    k, v = part.split("=", 1)
                    labels[k] = v
            return name, labels
        return key, {}

    def _format_metric(
        self,
        name: str,
        value: float,
        labels: Dict[str, str],
        metric_type: str,
    ) -> str:
        """Format single metric in Prometheus format."""
        # Add type hint comment (once per metric type would be better, but simplified here)
        label_str = ""
        if labels:
            label_parts = [f'{k}="{v}"' for k, v in sorted(labels.items())]
            label_str = "{" + ",".join(label_parts) + "}"

        return f"{name}{label_str} {value}"

    def get_content_type(self) -> str:
        """Get Prometheus content type header value."""
        return "text/plain; version=0.0.4; charset=utf-8"

    def generate_default_metrics(self) -> str:
        """Generate default Prometheus process metrics."""
        import time

        lines = [
            "# HELP process_start_time_seconds Start time of the process",
            "# TYPE process_start_time_seconds gauge",
            f"process_start_time_seconds {time.time()}",
            "",
            "# HELP process_uptime_seconds Process uptime",
            "# TYPE process_uptime_seconds gauge",
            f"process_uptime_seconds {time.time()}",
        ]

        return "\n".join(lines)
