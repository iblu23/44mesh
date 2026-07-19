"""
runtime/consolidation/result.py
ConsolidationResult — result of the consolidation pipeline.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


@dataclass(frozen=True)
class ConsolidationResult:
    """Result of a ConsolidationEngine.run() call."""

    candidates_analyzed: int
    patterns_extracted: int
    templates_created: int
    templates_updated: int
    templates_pruned: int
    new_template_ids: List[str] = field(default_factory=list)
    updated_template_ids: List[str] = field(default_factory=list)
    pruned_template_ids: List[str] = field(default_factory=list)

    @property
    def total_templates_changed(self) -> int:
        return self.templates_created + self.templates_updated + self.templates_pruned

    def to_dict(self) -> dict:
        return {
            "candidates_analyzed": self.candidates_analyzed,
            "patterns_extracted": self.patterns_extracted,
            "templates_created": self.templates_created,
            "templates_updated": self.templates_updated,
            "templates_pruned": self.templates_pruned,
            "new_template_ids": self.new_template_ids,
            "updated_template_ids": self.updated_template_ids,
            "pruned_template_ids": self.pruned_template_ids,
        }
