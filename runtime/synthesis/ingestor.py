"""
runtime/synthesis/ingestor.py
PatternIngestor — filters PatternCandidate objects for synthesis eligibility.
"""

from __future__ import annotations

from typing import List

from runtime.consolidation.analyzer import PatternCandidate


class PatternIngestor:
    """Filters consolidation pattern candidates for tool synthesis eligibility."""

    def __init__(
        self,
        min_success_rate: float = 0.75,
        min_episodes: int = 5,
        max_variance: float = 0.3,
    ) -> None:
        self._min_success_rate = min_success_rate
        self._min_episodes = min_episodes
        self._max_variance = max_variance

    def filter_eligible(
        self,
        candidates: List[PatternCandidate],
    ) -> List[PatternCandidate]:
        return [
            c for c in candidates
            if c.success_rate >= self._min_success_rate
            and len(c.cluster_episodes) >= self._min_episodes
            and c.variance_score <= self._max_variance
            and len(c.common_capabilities) > 0
        ]
