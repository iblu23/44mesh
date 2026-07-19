"""
runtime/ux/loading.py
Loading state management.

System 11: UX Polish Engine
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from runtime.interfaces import Result


@dataclass
class LoadingSpec:
    """Loading state specification."""

    type: str  # spinner, skeleton, progress, shimmer
    duration_estimate_ms: int
    message: str
    show_progress: bool = False
    cancellable: bool = False


class LoadingStateManager:
    """
    Loading state and placeholder management.

    Manages:
    - Skeleton screens
    - Loading spinners
    - Progress indicators
    - Content placeholders
    """

    THRESHOLDS = {
        "instant": 300,      # No loading state needed
        "spinner": 1000,     # Simple spinner
        "skeleton": 3000,    # Skeleton screen
        "progress": 10000,   # Progress indicator
    }

    def __init__(self) -> None:
        pass

    def select_loading_type(
        self,
        expected_duration_ms: int,
        has_progress_data: bool = False,
    ) -> Result[str, Exception]:
        """Select appropriate loading type based on expected duration."""
        try:
            if expected_duration_ms < self.THRESHOLDS["instant"]:
                return Result.ok("none")
            elif expected_duration_ms < self.THRESHOLDS["spinner"]:
                return Result.ok("spinner")
            elif expected_duration_ms < self.THRESHOLDS["skeleton"]:
                return Result.ok("skeleton")
            elif has_progress_data:
                return Result.ok("progress")
            else:
                return Result.ok("skeleton")

        except Exception as e:
            return Result.err(e)

    def create_skeleton_spec(
        self,
        content_type: str,  # card, list, text, chart
        item_count: int = 3,
    ) -> Result[LoadingSpec, Exception]:
        """Create skeleton loading specification."""
        try:
            specs = {
                "card": LoadingSpec(
                    type="skeleton",
                    duration_estimate_ms=1500,
                    message="Loading content...",
                ),
                "list": LoadingSpec(
                    type="skeleton",
                    duration_estimate_ms=2000,
                    message=f"Loading {item_count} items...",
                ),
                "text": LoadingSpec(
                    type="skeleton",
                    duration_estimate_ms=1000,
                    message="Loading...",
                ),
                "chart": LoadingSpec(
                    type="skeleton",
                    duration_estimate_ms=2500,
                    message="Loading data visualization...",
                ),
            }

            spec = specs.get(content_type)
            if not spec:
                return Result.err(ValueError(f"Unknown content type: {content_type}"))

            return Result.ok(spec)

        except Exception as e:
            return Result.err(e)

    def get_accessibility_message(
        self,
        loading_type: str,
        progress: Optional[float] = None,
    ) -> str:
        """Get screen reader accessible loading message."""
        if progress is not None:
            return f"Loading, {progress:.0f}% complete"

        messages = {
            "spinner": "Loading content, please wait",
            "skeleton": "Content is loading",
            "progress": "Loading in progress",
        }

        return messages.get(loading_type, "Loading")

    def estimate_content_load_time(
        self,
        content_size_kb: float,
        network_speed_mbps: float = 10.0,
    ) -> Result[int, Exception]:
        """Estimate loading time in milliseconds."""
        try:
            if network_speed_mbps <= 0:
                return Result.err(ValueError("Network speed must be positive"))

            # Convert to KB/s
            speed_kbps = network_speed_mbps * 125  # Mbps to KB/s

            # Calculate time in ms with overhead factor
            time_ms = (content_size_kb / speed_kbps) * 1000 * 1.5

            return Result.ok(int(time_ms))

        except Exception as e:
            return Result.err(e)
