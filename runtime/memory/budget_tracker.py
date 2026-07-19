"""
Real-time context budget tracker.
Monitors token usage across context sources and triggers warnings.

Phase 4.3 — Context Budget Tracker.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass
from typing import Dict, List, Optional

from runtime.memory.budget_config import ContextBudgetConfig, DEFAULT_BUDGET


@dataclass
class BudgetUsage:
    source: str
    allocated: int
    used: int

    @property
    def utilization(self) -> float:
        return self.used / max(1, self.allocated)

    @property
    def is_over_budget(self) -> bool:
        return self.used > self.allocated

    @property
    def is_near_limit(self) -> bool:
        return self.utilization > 0.8


class ContextBudgetTracker:
    """
    Tracks real-time token usage per context source.
    Thread-safe. Issues warnings at 80% and alerts at 100%.
    """

    def __init__(self, config: Optional[ContextBudgetConfig] = None) -> None:
        self._config = config or DEFAULT_BUDGET
        self._lock = threading.RLock()
        self._usage: Dict[str, int] = {
            "system_rules": 0,
            "pre_computation": 0,
            "probe_results": 0,
            "tool_results": 0,
            "agent_context": 0,
            "user_conversation": 0,
            "memory_recall": 0,
        }

    def record(self, source: str, tokens: int) -> None:
        with self._lock:
            self._usage[source] = self._usage.get(source, 0) + tokens

    def reset(self, source: Optional[str] = None) -> None:
        with self._lock:
            if source:
                self._usage[source] = 0
            else:
                for k in self._usage:
                    self._usage[k] = 0

    def get_usage(self) -> Dict[str, BudgetUsage]:
        with self._lock:
            return {
                source: BudgetUsage(
                    source=source,
                    allocated=getattr(self._config, source, 0),
                    used=used,
                )
                for source, used in self._usage.items()
            }

    def get_total_used(self) -> int:
        with self._lock:
            return sum(self._usage.values())

    def get_total_utilization(self) -> float:
        return self.get_total_used() / max(1, self._config.total)

    def get_warnings(self) -> List[str]:
        warnings: List[str] = []
        for source, usage in self.get_usage().items():
            if usage.is_over_budget:
                warnings.append(
                    f"OVER BUDGET: {source} using {usage.used}/{usage.allocated} tokens"
                )
            elif usage.is_near_limit:
                warnings.append(
                    f"NEAR LIMIT: {source} at {usage.utilization:.0%} "
                    f"({usage.used}/{usage.allocated})"
                )
        return warnings

    def should_trigger_compaction(self) -> bool:
        return self.get_total_utilization() > 0.625
