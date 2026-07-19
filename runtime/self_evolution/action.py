"""
runtime/self_evolution/action.py
System 25 — Self-Evolution Engine: Evolution Actions.

Typed, gated improvement actions. Actions with requires_human_approval=True
emit a pending_approval event and halt until acknowledged.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import List, Optional


class EvolutionActionType(str, Enum):
    PROMOTE_AGENT = "promote_agent"
    DEMOTE_AGENT = "demote_agent"
    QUARANTINE_AGENT = "quarantine_agent"
    RESTORE_AGENT = "restore_agent"
    PROMOTE_SKILL_VERSION = "promote_skill_version"
    ROLLBACK_SKILL_VERSION = "rollback_skill_version"
    FLAG_SKILL_REGRESSION = "flag_skill_regression"
    SUGGEST_PARALLELIZATION = "suggest_parallelization"
    SUGGEST_CACHING = "suggest_caching"
    SUGGEST_STEP_REMOVAL = "suggest_step_removal"
    PREFER_MODEL_FOR_TASK = "prefer_model_for_task"
    DEPRECATE_MODEL_ROUTE = "deprecate_model_route"
    TRIGGER_BENCHMARK = "trigger_benchmark"


@dataclass(frozen=True)
class ImpactEstimate:
    quality_delta: float
    latency_delta_ms: float
    cost_delta_usd_per_1k: float
    reliability_delta: float
    confidence: float
    based_on_n_samples: int
    estimated_affected_tasks_per_day: int


@dataclass
class EvolutionAction:
    action_id: str
    action_type: EvolutionActionType
    subject_id: str
    rationale: str
    evidence: List[str] = field(default_factory=list)
    expected_impact: Optional[ImpactEstimate] = None
    requires_human_approval: bool = False
    rollback_plan: Optional[str] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: Optional[datetime] = None
    correlation_id: str = ""
    applied: bool = False
    approved: bool = False

    @staticmethod
    def create(
        action_type: EvolutionActionType,
        subject_id: str,
        rationale: str,
        evidence: Optional[List[str]] = None,
        expected_impact: Optional[ImpactEstimate] = None,
        requires_human_approval: bool = False,
        rollback_plan: Optional[str] = None,
        correlation_id: str = "",
        expires_in_hours: int = 72,
    ) -> "EvolutionAction":
        return EvolutionAction(
            action_id=str(uuid.uuid4()),
            action_type=action_type,
            subject_id=subject_id,
            rationale=rationale,
            evidence=evidence or [],
            expected_impact=expected_impact,
            requires_human_approval=requires_human_approval,
            rollback_plan=rollback_plan,
            correlation_id=correlation_id,
            expires_at=datetime.now(timezone.utc) + timedelta(hours=expires_in_hours),
        )

    @property
    def is_expired(self) -> bool:
        if self.expires_at is None:
            return False
        return datetime.now(timezone.utc) > self.expires_at

    @property
    def is_actionable(self) -> bool:
        if self.applied or self.is_expired:
            return False
        if self.requires_human_approval and not self.approved:
            return False
        return True
