"""
runtime/learning/types.py
Data structures for the learning pipeline.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import List


@dataclass
class LearningCycleResult:
    """Aggregate result of a single learning cycle."""

    cycle_id: str
    started_at: datetime
    finished_at: datetime
    patterns_consolidated: int = 0
    blueprints_created: int = 0
    tools_synthesized: int = 0
    tools_registered: int = 0
    playbooks_generated: int = 0
    errors: List[str] = field(default_factory=list)

    @property
    def duration_seconds(self) -> float:
        return (self.finished_at - self.started_at).total_seconds()

    def to_dict(self) -> dict:
        return {
            "cycle_id": self.cycle_id,
            "started_at": self.started_at.isoformat(),
            "finished_at": self.finished_at.isoformat(),
            "duration_seconds": self.duration_seconds,
            "patterns_consolidated": self.patterns_consolidated,
            "blueprints_created": self.blueprints_created,
            "tools_synthesized": self.tools_synthesized,
            "tools_registered": self.tools_registered,
            "playbooks_generated": self.playbooks_generated,
            "errors": self.errors,
        }
