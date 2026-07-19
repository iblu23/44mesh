"""
runtime/playbooks/router.py
PlaybookRouter — intercepts delegation requests and matches playbooks from LTM.
"""

from __future__ import annotations

from typing import List, Optional

from runtime.playbooks.generator import PlaybookGenerator
from runtime.playbooks.types import Playbook


def _keyword_overlap(a: str, b: str) -> float:
    """Simple keyword overlap score between two strings."""
    words_a = set(a.lower().split())
    words_b = set(b.lower().split())
    if not words_a or not words_b:
        return 0.0
    return len(words_a & words_b) / len(words_a | words_b)


class PlaybookRouter:
    """Matches incoming tasks against active playbooks."""

    def __init__(
        self,
        generator: PlaybookGenerator,
        min_success_rate: float = 0.7,
        min_usage_count: int = 3,
    ) -> None:
        self._generator = generator
        self._min_success_rate = min_success_rate
        self._min_usage_count = min_usage_count

    def match(self, task_description: str) -> Optional[Playbook]:
        candidates = self._generator.list_active()
        qualified = [
            p for p in candidates
            if p.success_rate >= self._min_success_rate
            and p.usage_count >= self._min_usage_count
        ]

        if not qualified:
            return None

        scored = sorted(
            qualified,
            key=lambda p: (
                _keyword_overlap(task_description, p.task_pattern)
                + p.success_rate * min(p.usage_count, 20) * 0.01
            ),
            reverse=True,
        )
        return scored[0] if scored else None
