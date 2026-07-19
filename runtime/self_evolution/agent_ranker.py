"""
runtime/self_evolution/agent_ranker.py
System 25 — Self-Evolution Engine: Agent Ranker.

ELO-inspired multi-dimensional agent ranking based on execution outcomes,
validation results, and analytics signals.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, List, Optional, Set

from runtime.self_evolution.signal_store import LearningSignal, LearningSignalStore, SignalType, SubjectType, Trend
from runtime.interfaces import Result


@dataclass
class AgentCapabilityProfile:
    agent_id: str
    skill_ids: Set[str] = field(default_factory=set)
    quality_score: float = 0.5
    reliability_score: float = 0.5
    latency_score: float = 0.5
    cost_efficiency_score: float = 0.5
    context_fit_score: float = 0.5
    elo_rating: float = 1500.0
    confidence: float = 0.0
    quality_trend: Trend = Trend.STABLE
    reliability_trend: Trend = Trend.STABLE
    last_updated: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    observation_count: int = 0


@dataclass
class RankedAgent:
    agent_id: str
    composite_score: float
    breakdown: Dict[str, float]


@dataclass
class TaskConstraints:
    max_latency_ms: Optional[int] = None
    max_cost_usd: Optional[float] = None
    min_quality_score: float = 0.0
    required_skills: Set[str] = field(default_factory=set)


class AgentRanker:
    """
    ELO-inspired multi-dimensional agent ranking.
    """

    K_FACTOR: float = 32.0
    BASE_RATING: float = 1500.0

    def __init__(self, signal_store: Optional[LearningSignalStore] = None) -> None:
        self._profiles: Dict[str, AgentCapabilityProfile] = {}
        self._ratings: Dict[str, float] = {}
        self._signal_store = signal_store

    def update_rating(
        self,
        agent_id: str,
        outcome: str,
        opponent_rating: float,
    ) -> float:
        current = self._ratings.get(agent_id, self.BASE_RATING)
        expected = 1 / (1 + 10 ** ((opponent_rating - current) / 400))
        score_map = {"win": 1.0, "draw": 0.5, "loss": 0.0}
        score = score_map.get(outcome, 0.5)
        new_rating = current + self.K_FACTOR * (score - expected)
        self._ratings[agent_id] = new_rating

        profile = self._get_or_create_profile(agent_id)
        profile.elo_rating = new_rating
        profile.observation_count += 1
        profile.last_updated = datetime.now(timezone.utc)
        return new_rating

    def update_from_signal(self, signal: LearningSignal) -> None:
        if signal.subject_type != SubjectType.AGENT:
            return
        profile = self._get_or_create_profile(signal.subject_id)

        if signal.signal_type == SignalType.AGENT_COMPLETED:
            profile.reliability_score = self._rolling_avg(
                profile.reliability_score, 1.0, profile.observation_count,
            )
        elif signal.signal_type == SignalType.AGENT_FAILED:
            profile.reliability_score = self._rolling_avg(
                profile.reliability_score, 0.0, profile.observation_count,
            )
        elif signal.signal_type == SignalType.QUALITY_SCORE:
            profile.quality_score = self._rolling_avg(
                profile.quality_score, signal.observed_value / 100.0,
                profile.observation_count,
            )
        elif signal.signal_type == SignalType.LATENCY_MEASUREMENT:
            normalized = max(0.0, 1.0 - (signal.observed_value / 10000.0))
            profile.latency_score = self._rolling_avg(
                profile.latency_score, normalized, profile.observation_count,
            )
        elif signal.signal_type == SignalType.VALIDATION_PASSED:
            profile.quality_score = self._rolling_avg(
                profile.quality_score, 1.0, profile.observation_count,
            )
        elif signal.signal_type == SignalType.VALIDATION_FAILED:
            profile.quality_score = self._rolling_avg(
                profile.quality_score, 0.0, profile.observation_count,
            )

        profile.observation_count += 1
        profile.last_updated = datetime.now(timezone.utc)

    def rank_for_task(
        self,
        task_type: str,
        required_skills: Set[str],
        constraints: TaskConstraints,
    ) -> List[RankedAgent]:
        candidates = [
            (aid, p) for aid, p in self._profiles.items()
            if not required_skills or required_skills.intersection(p.skill_ids)
        ]
        scored = []
        for aid, profile in candidates:
            composite = (
                0.3 * profile.quality_score +
                0.25 * profile.reliability_score +
                0.2 * profile.latency_score +
                0.15 * profile.cost_efficiency_score +
                0.1 * profile.context_fit_score
            )
            scored.append(RankedAgent(
                agent_id=aid,
                composite_score=composite,
                breakdown={
                    "quality": profile.quality_score,
                    "reliability": profile.reliability_score,
                    "latency": profile.latency_score,
                    "cost_efficiency": profile.cost_efficiency_score,
                    "context_fit": profile.context_fit_score,
                    "elo": profile.elo_rating,
                },
            ))
        scored.sort(key=lambda r: r.composite_score, reverse=True)
        return scored

    def get_profile(self, agent_id: str) -> Optional[AgentCapabilityProfile]:
        return self._profiles.get(agent_id)

    def get_all_profiles(self) -> Dict[str, AgentCapabilityProfile]:
        return dict(self._profiles)

    def _get_or_create_profile(self, agent_id: str) -> AgentCapabilityProfile:
        if agent_id not in self._profiles:
            self._profiles[agent_id] = AgentCapabilityProfile(agent_id=agent_id)
            self._ratings[agent_id] = self.BASE_RATING
        return self._profiles[agent_id]

    @staticmethod
    def _rolling_avg(current: float, new_value: float, n: int) -> float:
        if n == 0:
            return new_value
        return (current * n + new_value) / (n + 1)

    def get_signals_for_agent(self, agent_id: str) -> List[LearningSignal]:
        """Get all signals for a specific agent from the signal store."""
        if self._signal_store:
            return self._signal_store.get_signals_by_subject(agent_id)
        return []

    def set_signal_store(self, signal_store: LearningSignalStore) -> None:
        """Set or update the signal store reference."""
        self._signal_store = signal_store
