"""
runtime/phase3/types.py
Phase3Runtime — dataclass holding all Phase 3 components.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from runtime.collaboration.blackboard import Blackboard
from runtime.collaboration.conflict_bridge import ConflictBridge
from runtime.collaboration.event_bridge import EventBridge
from runtime.consolidation.engine import ConsolidationEngine
from runtime.delegation.engine import DelegationEngine
from runtime.memory.manager import MemoryManager


@dataclass
class Phase3Runtime:
    """Container for all Phase 3 runtime components."""

    memory: MemoryManager
    blackboard: Blackboard
    event_bridge: Optional[EventBridge]
    delegation: DelegationEngine
    consolidation: ConsolidationEngine
    conflict_bridge: ConflictBridge

    def get_stats(self) -> dict:
        """Get aggregated stats from all components."""
        return {
            "memory": self.memory.get_stats(),
            "blackboard": self.blackboard.get_stats(),
            "delegation": {
                "max_depth": self.delegation._max_depth,
                "token_budget": self.delegation._token_budget,
            },
        }
