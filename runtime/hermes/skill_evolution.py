"""
runtime/hermes/skill_evolution.py
System 32 — Autonomous Skill Evolution (Hermes S32).

Wraps runtime/self_evolution/ to provide skill creation, patching,
consolidation, curator review, and approval gate.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class SkillRecord:
    """Record of a skill in the evolution index."""

    skill_id: str
    name: str
    version: int = 1
    status: str = "active"  # active | deprecated | draft
    source: str = "mesh"  # mesh | user | generated
    capabilities: List[str] = field(default_factory=list)
    usage_count: int = 0
    avg_score: float = 0.0


class SkillEvolutionEngine:
    """Python-native skill evolution engine.

    Provides skill lifecycle management: creation, patching, consolidation,
    curator review, approval gate, and index rebuild.
    """

    def __init__(self) -> None:
        self._skills: Dict[str, SkillRecord] = {}
        self._approval_queue: List[str] = []
        self._curator_log: List[Dict[str, Any]] = []

    def register_skill(
        self,
        skill_id: str,
        name: str,
        capabilities: Optional[List[str]] = None,
        source: str = "mesh",
    ) -> SkillRecord:
        """Register a new skill in the evolution index."""
        record = SkillRecord(
            skill_id=skill_id,
            name=name,
            source=source,
            capabilities=capabilities or [],
        )
        self._skills[skill_id] = record
        return record

    def patch_skill(self, skill_id: str, updates: Dict[str, Any]) -> Optional[SkillRecord]:
        """Patch an existing skill with updates."""
        if skill_id not in self._skills:
            return None
        record = self._skills[skill_id]
        for k, v in updates.items():
            if hasattr(record, k):
                setattr(record, k, v)
        record.version += 1
        return record

    def consolidate_skills(self, skill_ids: List[str], merged_id: str) -> SkillRecord:
        """Merge multiple skills into one consolidated skill."""
        merged_caps: List[str] = []
        total_usage = 0
        for sid in skill_ids:
            if sid in self._skills:
                merged_caps.extend(self._skills[sid].capabilities)
                total_usage += self._skills[sid].usage_count
                del self._skills[sid]
        record = SkillRecord(
            skill_id=merged_id,
            name=merged_id,
            capabilities=list(set(merged_caps)),
            usage_count=total_usage,
        )
        self._skills[merged_id] = record
        return record

    def submit_for_review(self, skill_id: str) -> bool:
        """Submit a skill for curator review (approval gate)."""
        if skill_id not in self._skills:
            return False
        if skill_id not in self._approval_queue:
            self._approval_queue.append(skill_id)
        return True

    def approve_skill(self, skill_id: str) -> bool:
        """Approve a skill through the curator gate."""
        if skill_id not in self._approval_queue:
            return False
        self._approval_queue.remove(skill_id)
        self._skills[skill_id].status = "active"
        self._curator_log.append({"action": "approve", "skill_id": skill_id})
        return True

    def reject_skill(self, skill_id: str, reason: str = "") -> bool:
        """Reject a skill through the curator gate."""
        if skill_id not in self._approval_queue:
            return False
        self._approval_queue.remove(skill_id)
        self._skills[skill_id].status = "deprecated"
        self._curator_log.append({"action": "reject", "skill_id": skill_id, "reason": reason})
        return True

    def rebuild_index(self) -> int:
        """Rebuild the skill index. Returns count of indexed skills."""
        return len(self._skills)

    def list_skills(self, status: Optional[str] = None) -> List[SkillRecord]:
        """List all skills, optionally filtered by status."""
        skills = list(self._skills.values())
        if status:
            skills = [s for s in skills if s.status == status]
        return skills

    def get_stats(self) -> Dict[str, Any]:
        """Get evolution engine statistics."""
        return {
            "total_skills": len(self._skills),
            "active_skills": sum(1 for s in self._skills.values() if s.status == "active"),
            "pending_review": len(self._approval_queue),
            "total_usage": sum(s.usage_count for s in self._skills.values()),
            "curator_actions": len(self._curator_log),
        }
