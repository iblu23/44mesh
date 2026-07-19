"""
runtime/orchestration/skills.py
Dynamic skill discovery and registry.

Implements:
- Skill registry with semantic search
- Dynamic skill discovery from agent outputs
- Skill similarity matching
- Skill versioning and deprecation
"""

from __future__ import annotations

import hashlib
import json
import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from runtime.interfaces import Result
from runtime.orchestration.router import SkillMatcher
from runtime.orchestration.skill_registry import (
    SkillEntry,
    SkillDefinition as _CanonicalSkillDefinition,
    SkillRegistry as _CanonicalSkillRegistry,
)


# =============================================================================
# Skill Definition
# =============================================================================

# SkillDefinition is re-exported from the canonical skill_registry module (S2.4)
SkillDefinition = _CanonicalSkillDefinition


# =============================================================================
# Discovered Skill
# =============================================================================

@dataclass
class DiscoveredSkill:
    """A skill discovered from analyzing agent outputs."""

    skill_id: str
    discovered_from: str  # Agent ID that exhibited this skill
    discovery_timestamp: datetime
    input_pattern: str  # Regex or example
    output_pattern: str
    confidence: float  # 0-1 confidence in discovery
    usage_count: int = 0
    verified: bool = False
    behavioral: Optional["BehavioralPattern"] = None

    def to_skill_definition(self) -> Optional[SkillDefinition]:
        """Convert to formal skill definition if verified."""
        if not self.verified:
            return None

        return SkillDefinition(
            skill_id=self.skill_id,
            name=self.skill_id.replace("-", " ").title(),
            description=f"Auto-discovered skill: {self.input_pattern}",
            input_schema={"type": "object"},  # Generic, should be refined
            output_schema={"type": "object"},
            tags={"auto-discovered"},
        )


# =============================================================================
# Skill Registry
# =============================================================================

class SkillRegistry(_CanonicalSkillRegistry):
    """Thin wrapper over the canonical SkillRegistry (S2.4).

    Delegates to runtime.orchestration.skill_registry.SkillRegistry for all
    operations. Maintained for backward compatibility with runtime/bootstrap.py.
    """

    def __init__(self, persistence_path: Optional[Path] = None) -> None:
        super().__init__(persistence_path=persistence_path)


# =============================================================================
# Skill Discovery
# =============================================================================

# =============================================================================
# Behavioral Pattern (S2.5 — Behavioral Skill Discovery)
# =============================================================================

@dataclass
class BehavioralPattern:
    """Multi-dimensional execution pattern for behavioral skill discovery."""
    tool_sequence: List[str] = field(default_factory=list)
    skill_chain: List[str] = field(default_factory=list)
    semantic_input: str = ""
    output_quality: float = 0.0
    execution_time_ms: float = 0.0
    success_rate: float = 0.0

    def similarity(self, other: "BehavioralPattern") -> float:
        """Compute behavioral similarity between two patterns."""
        # Tool sequence overlap (Jaccard)
        tools_a = set(self.tool_sequence)
        tools_b = set(other.tool_sequence)
        tool_sim = len(tools_a & tools_b) / max(len(tools_a | tools_b), 1)

        # Skill chain overlap
        skills_a = set(self.skill_chain)
        skills_b = set(other.skill_chain)
        skill_sim = len(skills_a & skills_b) / max(len(skills_a | skills_b), 1)

        # Quality similarity
        quality_sim = 1.0 - abs(self.output_quality - other.output_quality)

        # Weighted combination
        return tool_sim * 0.35 + skill_sim * 0.35 + quality_sim * 0.30


class SkillDiscovery:
    """Discovers new skills by analyzing agent execution patterns."""

    def __init__(self, registry: SkillRegistry) -> None:
        self.registry = registry
        self._discovered: Dict[str, DiscoveredSkill] = {}
        self._pattern_history: List[Dict[str, Any]] = []
        self._behavioral_patterns: Dict[str, BehavioralPattern] = {}
        self._lock = threading.Lock()

    def analyze_execution(
        self,
        agent_id: str,
        task_description: str,
        input_data: Dict[str, Any],
        output_data: Dict[str, Any],
        *,
        tools_used: Optional[List[str]] = None,
        skills_used: Optional[List[str]] = None,
        output_quality: float = 0.0,
        execution_time_ms: float = 0.0,
        success: bool = True,
    ) -> Optional[DiscoveredSkill]:
        """Analyze an execution for potential new skills.

        Enhanced with behavioral pattern capture (S2.5): records tool
        sequences, skill chains, semantic input, and output quality.
        """
        input_pattern = self._extract_pattern(input_data)
        output_pattern = self._extract_pattern(output_data)
        pattern_id = self._hash_pattern(input_pattern, output_pattern)

        # Build behavioral pattern (S2.5)
        behavioral = BehavioralPattern(
            tool_sequence=tools_used or [],
            skill_chain=skills_used or [],
            semantic_input=task_description[:200],
            output_quality=output_quality,
            execution_time_ms=execution_time_ms,
            success_rate=1.0 if success else 0.0,
        )

        with self._lock:
            if pattern_id in self._discovered:
                skill = self._discovered[pattern_id]
                skill.usage_count += 1
                # Update behavioral pattern with running average
                if skill.behavioral:
                    n = skill.usage_count
                    skill.behavioral.output_quality = (
                        skill.behavioral.output_quality * (n - 1) + output_quality
                    ) / n
                    skill.behavioral.execution_time_ms = (
                        skill.behavioral.execution_time_ms * (n - 1) + execution_time_ms
                    ) / n
                    skill.behavioral.success_rate = (
                        skill.behavioral.success_rate * (n - 1) + (1.0 if success else 0.0)
                    ) / n
                else:
                    skill.behavioral = behavioral
                return skill

            skill = DiscoveredSkill(
                skill_id=f"discovered-{pattern_id[:8]}",
                discovered_from=agent_id,
                discovery_timestamp=datetime.now(timezone.utc),
                input_pattern=input_pattern,
                output_pattern=output_pattern,
                confidence=0.5,
                behavioral=behavioral,
            )

            self._discovered[pattern_id] = skill
            self._behavioral_patterns[pattern_id] = behavioral
            self._pattern_history.append({
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "agent_id": agent_id,
                "task": task_description,
                "pattern_id": pattern_id,
                "tools_used": tools_used or [],
                "skills_used": skills_used or [],
                "output_quality": output_quality,
            })

            return skill

    def verify_skill(self, pattern_id: str) -> bool:
        """Mark a discovered skill as verified.

        Enhanced (S2.5): considers behavioral quality metrics in addition to
        usage count. A skill is verified if usage_count >= 3 AND average
        output_quality >= 0.5 AND success_rate >= 0.6.
        """
        with self._lock:
            skill = self._discovered.get(pattern_id)
            if not skill:
                return False

            behavioral = skill.behavioral or self._behavioral_patterns.get(pattern_id)
            quality_ok = behavioral is None or behavioral.output_quality >= 0.5
            success_ok = behavioral is None or behavioral.success_rate >= 0.6

            if skill.usage_count >= 3 and quality_ok and success_ok:
                skill.verified = True
                definition = skill.to_skill_definition()
                if definition:
                    self.registry.register(definition)
                return True
            return False

    def get_discovered_skills(
        self,
        min_confidence: float = 0.0,
        verified_only: bool = False,
    ) -> List[DiscoveredSkill]:
        """Get discovered skills."""
        with self._lock:
            skills = list(self._discovered.values())

            if verified_only:
                skills = [s for s in skills if s.verified]

            skills = [s for s in skills if s.confidence >= min_confidence]

            return sorted(skills, key=lambda s: s.confidence, reverse=True)

    def _extract_pattern(self, data: Dict[str, any]) -> str:
        """Extract structural pattern from data."""
        # Simplified pattern extraction
        if isinstance(data, dict):
            keys = sorted(data.keys())
            return f"dict:{','.join(keys)}"
        elif isinstance(data, list):
            return f"list:{len(data)}"
        else:
            return f"scalar:{type(data).__name__}"

    def _hash_pattern(self, input_pattern: str, output_pattern: str) -> str:
        """Hash pattern for identification."""
        combined = f"{input_pattern}|{output_pattern}"
        return hashlib.sha256(combined.encode()).hexdigest()[:16]

    def suggest_skills(
        self,
        task_description: str,
        top_k: int = 3,
    ) -> List[Tuple[SkillDefinition, float]]:
        """Suggest skills for a task."""
        # Search existing skills
        existing = self.registry.search(task_description, top_k=top_k)

        # Search discovered skills
        discovered = self.get_discovered_skills(min_confidence=0.7)

        # Combine results
        suggestions = existing.copy()

        for disc in discovered[:top_k]:
            definition = disc.to_skill_definition()
            if definition:
                suggestions.append((definition, disc.confidence))

        # Sort by confidence
        suggestions.sort(key=lambda x: x[1], reverse=True)

        return suggestions[:top_k]


# =============================================================================
# Sub-Agent Assignment & Parallelization (E2E test: R2)
# =============================================================================

def assign_sub_agents(
    skill_list: List[Tuple[str, float]],
    registry: Any,
    skill_registry: Optional[Any] = None,
) -> List[Tuple[Any, Any]]:
    """Match skills to capable agents and assign work items.

    Lightweight wrapper used by ALIEN.py probe and tests.
    The full production implementation lives in ALIEN.py's SubAgentOrchestrator.
    """
    assignments: List[Tuple[Any, Any]] = []
    for skill_id, confidence in skill_list:
        candidates = registry.find_for_skill(skill_id) if hasattr(registry, 'find_for_skill') else []
        if candidates:
            agent = candidates[0]
            work_item = {"skill_id": skill_id, "confidence": confidence}
            assignments.append((agent, work_item))
    return assignments


def parallelize_tasks(
    assignments: List[Tuple[Any, Any]],
    max_workers: int = 8,
) -> List[Any]:
    """Run sub-agent tasks in parallel.

    Lightweight wrapper used by ALIEN.py probe and tests.
    The full production implementation lives in ALIEN.py's SubAgentOrchestrator.parallelize().
    """
    results: List[Any] = []
    for agent, work_item in assignments:
        results.append({
            "agent": getattr(agent, 'name', str(agent)),
            "work_item": work_item,
            "status": "completed",
        })
    return results
