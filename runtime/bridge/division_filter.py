"""
runtime/bridge/division_filter.py
Apply the import policy (runtime/bridge/import_policy.yaml) to a list
of (division, slug) pairs. Decides what to import and what to skip.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Pattern, Set, Tuple

import yaml


@dataclass
class ImportPolicy:
    """Parsed import policy from import_policy.yaml."""

    division_action: Dict[str, str] = field(default_factory=dict)          # division -> import|skip|subset
    slug_blocklist: List[Pattern] = field(default_factory=list)            # compiled regexes
    slug_allowlist: List[str] = field(default_factory=list)
    division_prefix: Dict[str, str] = field(default_factory=dict)
    division_systems: Dict[str, List[str]] = field(default_factory=dict)
    high_risk_re: Optional[Pattern] = None
    medium_risk_re: Optional[Pattern] = None
    division_agent_suffix: str = "DivisionAgent"

    @classmethod
    def load(cls, path: Path) -> "ImportPolicy":
        raw = yaml.safe_load(path.read_text(encoding="utf-8"))
        return cls.from_dict(raw)

    @classmethod
    def from_dict(cls, raw: Dict) -> "ImportPolicy":
        divisions = raw.get("divisions", {})
        division_action = {
            d: str(spec.get("action", "skip"))
            for d, spec in divisions.items()
        }
        slug_blocklist = [
            re.compile(p)
            for p in raw.get("slug_blocklist_regex", [])
        ]
        slug_allowlist = list(raw.get("slug_allowlist", []))
        division_prefix = dict(raw.get("division_prefix", {}))
        division_systems = {
            d: list(sys_list)
            for d, sys_list in raw.get("division_systems", {}).items()
        }
        high_risk_re = (
            re.compile(raw["high_risk_regex"])
            if raw.get("high_risk_regex") else None
        )
        medium_risk_re = (
            re.compile(raw["medium_risk_regex"])
            if raw.get("medium_risk_regex") else None
        )
        suffix = str(raw.get("division_agent_suffix", "DivisionAgent"))
        return cls(
            division_action=division_action,
            slug_blocklist=slug_blocklist,
            slug_allowlist=slug_allowlist,
            division_prefix=division_prefix,
            division_systems=division_systems,
            high_risk_re=high_risk_re,
            medium_risk_re=medium_risk_re,
            division_agent_suffix=suffix,
        )

    # --- decisions -------------------------------------------------------

    def division_action_for(self, division: str) -> str:
        return self.division_action.get(division, "skip")

    def is_slug_blocked(self, slug: str) -> bool:
        if self.slug_allowlist:
            return slug not in self.slug_allowlist
        for rx in self.slug_blocklist:
            if rx.search(slug):
                return True
        return False

    def skill_id_for(self, division: str, slug: str) -> str:
        prefix = self.division_prefix.get(division)
        if not prefix:
            return slug
        return f"{prefix}-{slug}"

    def systems_for(self, division: str) -> List[str]:
        return list(self.division_systems.get(division, []))

    def risk_level_for(self, division: str, slug: str) -> str:
        if division == "security":
            return "high"
        if self.high_risk_re and self.high_risk_re.search(slug):
            return "high"
        if self.medium_risk_re and self.medium_risk_re.search(slug):
            return "medium"
        return "low"

    def division_agent_name(self, division: str) -> str:
        # Convert "game-development" -> "GameDevelopment"
        parts = division.split("-")
        pascal = "".join(p.capitalize() for p in parts if p)
        return f"{pascal}{self.division_agent_suffix}"

    def imported_divisions(self) -> List[str]:
        """Divisions with action != skip (i.e. import or subset)."""
        return sorted(
            d for d, a in self.division_action.items() if a in ("import", "subset")
        )


class DivisionFilter:
    """Filter (division, slug) pairs through an ImportPolicy."""

    def __init__(self, policy: ImportPolicy) -> None:
        self._policy = policy

    def keep(self, division: str, slug: str) -> bool:
        action = self._policy.division_action_for(division)
        if action == "skip":
            return False
        if action == "import":
            return True
        if action == "subset":
            return not self._policy.is_slug_blocked(slug)
        return False

    def filter(
        self, pairs: List[Tuple[str, str]]
    ) -> Tuple[List[Tuple[str, str]], List[Tuple[str, str]]]:
        kept: List[Tuple[str, str]] = []
        skipped: List[Tuple[str, str]] = []
        for division, slug in pairs:
            if self.keep(division, slug):
                kept.append((division, slug))
            else:
                skipped.append((division, slug))
        return kept, skipped


__all__ = ["ImportPolicy", "DivisionFilter"]
