"""
runtime/observability/signals.py
4.5 — Self-Evolution signal tracking (agent ranking changes, routing adjustments).

Real-time monitoring of agent ranking evolution and routing decisions.
Bridges the LearningSignalStore and AgentRanker for dashboard observability.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from runtime.self_evolution.signal_store import (
    LearningSignal,
    LearningSignalStore,
    SignalType,
    SubjectType,
    Trend,
)
from runtime.self_evolution.agent_ranker import (
    AgentCapabilityProfile,
    AgentRanker,
)


@dataclass(frozen=True)
class AgentRankingChange:
    """Immutable record of an agent's ranking change."""
    agent_id: str
    previous_elo: float
    new_elo: float
    delta: float
    trend: Trend
    quality_score: float
    reliability_score: float
    latency_score: float
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass(frozen=True)
class RoutingAdjustment:
    """Immutable record of a routing decision adjustment."""
    adjustment_id: str
    agent_id: str
    skill_id: str
    old_weight: float
    new_weight: float
    reason: str
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class SignalSnapshot:
    """Aggregated snapshot of self-evolution signal metrics."""
    timestamp: datetime
    total_signals: int
    signals_by_type: Dict[str, int]
    total_agents: int
    agents_with_change: int
    ranking_changes: List[AgentRankingChange]
    routing_adjustments: List[RoutingAdjustment]
    average_elo: float
    top_agents: List[str]
    improving_count: int
    degrading_count: int
    stable_count: int

    @property
    def health_pct(self) -> float:
        if self.total_agents == 0:
            return 100.0
        healthy = self.improving_count + self.stable_count
        return (healthy / self.total_agents) * 100


class SignalTracker:
    """
    Tracks self-evolution signal activity for dashboard observability.

    Bridges the LearningSignalStore and AgentRanker to provide:
    - Real-time agent ranking change monitoring
    - Routing adjustment tracking
    - Health snapshot with trends
    """

    def __init__(
        self,
        signal_store: Optional[LearningSignalStore] = None,
        agent_ranker: Optional[AgentRanker] = None,
    ) -> None:
        self._signal_store = signal_store or LearningSignalStore()
        self._agent_ranker = agent_ranker or AgentRanker()
        self._previous_rankings: Dict[str, float] = {}
        self._ranking_changes: List[AgentRankingChange] = []
        self._routing_adjustments: List[RoutingAdjustment] = []
        self._max_history = 200

    def record_signal(self, signal: LearningSignal) -> None:
        """Record a learning signal and check for ranking changes."""
        if signal.source_system:
            pass

        prev_elo = self._agent_ranker._ratings.get(signal.subject_id, 1500.0)

        if signal.signal_type in (
            SignalType.EXECUTION_OUTCOME,
            SignalType.QUALITY_SCORE,
            SignalType.LATENCY_MEASUREMENT,
        ):
            outcome = self._derive_outcome(signal)
            if outcome:
                self._agent_ranker.update_rating(
                    signal.subject_id, outcome, signal.observed_value,
                )

        new_elo = self._agent_ranker._ratings.get(signal.subject_id, 1500.0)
        if new_elo != prev_elo:
            profile = self._get_profile(signal.subject_id)
            change = AgentRankingChange(
                agent_id=signal.subject_id,
                previous_elo=prev_elo,
                new_elo=new_elo,
                delta=new_elo - prev_elo,
                trend=self._compute_trend(prev_elo, new_elo, profile),
                quality_score=profile.quality_score if profile else 0.5,
                reliability_score=profile.reliability_score if profile else 0.5,
                latency_score=profile.latency_score if profile else 0.5,
            )
            self._ranking_changes.append(change)
            if len(self._ranking_changes) > self._max_history:
                self._ranking_changes = self._ranking_changes[-self._max_history:]
            self._previous_rankings[signal.subject_id] = new_elo

    def record_routing_adjustment(
        self,
        agent_id: str,
        skill_id: str,
        old_weight: float,
        new_weight: float,
        reason: str = "",
    ) -> None:
        """Record a routing weight adjustment."""
        adjustment = RoutingAdjustment(
            adjustment_id=f"adj-{int(time.time() * 1000)}",
            agent_id=agent_id,
            skill_id=skill_id,
            old_weight=old_weight,
            new_weight=new_weight,
            reason=reason,
        )
        self._routing_adjustments.append(adjustment)
        if len(self._routing_adjustments) > self._max_history:
            self._routing_adjustments = self._routing_adjustments[-self._max_history:]

    def get_snapshot(self) -> SignalSnapshot:
        """Get a snapshot of current signal metrics and trends."""
        signals_by_type: Dict[str, int] = {}
        for sig in self._signal_store._signals:
            signals_by_type[sig.signal_type.value] = signals_by_type.get(sig.signal_type.value, 0) + 1

        ratings = self._agent_ranker._ratings
        avg_elo = sum(ratings.values()) / len(ratings) if ratings else 1500.0

        improving = 0
        degrading = 0
        stable = 0
        for agent_id, elo in ratings.items():
            prev = self._previous_rankings.get(agent_id, elo)
            if elo > prev:
                improving += 1
            elif elo < prev:
                degrading += 1
            else:
                stable += 1

        sorted_agents = sorted(ratings.items(), key=lambda x: -x[1])
        top_agents = [a for a, _ in sorted_agents[:10]]

        return SignalSnapshot(
            timestamp=datetime.now(timezone.utc),
            total_signals=len(self._signal_store._signals),
            signals_by_type=signals_by_type,
            total_agents=len(ratings),
            agents_with_change=len(self._previous_rankings),
            ranking_changes=list(self._ranking_changes[-20:]),
            routing_adjustments=list(self._routing_adjustments[-20:]),
            average_elo=avg_elo,
            top_agents=top_agents,
            improving_count=improving,
            degrading_count=degrading,
            stable_count=stable,
        )

    def get_signal_store(self) -> LearningSignalStore:
        return self._signal_store

    def get_agent_ranker(self) -> AgentRanker:
        return self._agent_ranker

    def _derive_outcome(self, signal: LearningSignal) -> Optional[str]:
        if signal.signal_type == SignalType.EXECUTION_OUTCOME:
            return "win" if signal.observed_value > 0.7 else "loss"
        if signal.signal_type == SignalType.QUALITY_SCORE:
            return "win" if signal.observed_value > 0.6 else "loss"
        if signal.signal_type == SignalType.LATENCY_MEASUREMENT:
            return "win" if signal.observed_value < 200 else "draw"
        return None

    def _compute_trend(
        self, prev_elo: float, new_elo: float, profile: Optional[AgentCapabilityProfile],
    ) -> Trend:
        if profile:
            return profile.quality_trend
        if new_elo > prev_elo + 5:
            return Trend.IMPROVING
        if new_elo < prev_elo - 5:
            return Trend.DEGRADING
        return Trend.STABLE

    def _get_profile(self, agent_id: str) -> Optional[AgentCapabilityProfile]:
        return self._agent_ranker._profiles.get(agent_id)
