"""
runtime/self_evolution/signal_store.py
System 25 — Self-Evolution Engine: Learning Signal Store.

Timestamped, versioned signal ingestion with retention windows.
Full-fidelity for 30 days, aggregated for 365 days, compressed archive after.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Any, Dict, List, Optional

from runtime.interfaces import Result, SystemId


class SignalType(str, Enum):
    EXECUTION_OUTCOME = "execution.outcome"
    QUALITY_SCORE = "quality.score"
    LATENCY_MEASUREMENT = "latency.measurement"
    COST_MEASUREMENT = "cost.measurement"
    USER_FEEDBACK = "user.feedback"
    VALIDATION_PASSED = "validation.gate.passed"
    VALIDATION_FAILED = "validation.gate.failed"
    AGENT_COMPLETED = "agent.completed"
    AGENT_FAILED = "agent.failed"
    RETRY_TRIGGERED = "retry.triggered"
    ROUTING_DECISION_APPLIED = "routing.decision.applied"
    CONTEXT_RETRIEVAL_SCORE = "context.retrieval.score"


class SubjectType(str, Enum):
    AGENT = "agent"
    SKILL = "skill"
    MODEL = "model"
    WORKFLOW = "workflow"
    ROUTE = "route"


class Trend(str, Enum):
    IMPROVING = "improving"
    STABLE = "stable"
    DEGRADING = "degrading"


@dataclass(frozen=True)
class LearningSignal:
    signal_id: str
    signal_type: SignalType
    signal_version: int
    source_system: int
    correlation_id: str
    subject_id: str
    subject_type: SubjectType
    observed_value: float
    unit: str
    context: Dict[str, Any] = field(default_factory=dict)
    observation_confidence: float = 1.0
    sample_weight: float = 1.0
    collected_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: Optional[datetime] = None


class LearningSignalStore:
    """
    Stores learning signals with temporal retention policy.

    Default: 30 days full-fidelity, 365 days aggregated.
    """

    FULL_FIDELITY_DAYS = 30
    AGGREGATE_DAYS = 365

    def __init__(self) -> None:
        self._signals: List[LearningSignal] = []
        self._signal_versions: Dict[SignalType, int] = {}
        self._aggregated: Dict[str, Dict[str, float]] = {}

    def ingest(self, signal: LearningSignal) -> Result[LearningSignal, Exception]:
        if not signal.signal_id:
            return Result.err(ValueError("signal_id is required"))
        if not (0.0 <= signal.observation_confidence <= 1.0):
            return Result.err(ValueError("observation_confidence must be 0.0-1.0"))

        version = self._signal_versions.get(signal.signal_type, 0) + 1
        self._signal_versions[signal.signal_type] = version

        stored = LearningSignal(
            signal_id=signal.signal_id,
            signal_type=signal.signal_type,
            signal_version=version,
            source_system=signal.source_system,
            correlation_id=signal.correlation_id,
            subject_id=signal.subject_id,
            subject_type=signal.subject_type,
            observed_value=signal.observed_value,
            unit=signal.unit,
            context=dict(signal.context),
            observation_confidence=signal.observation_confidence,
            sample_weight=signal.sample_weight,
            collected_at=signal.collected_at,
            expires_at=signal.expires_at or (
                datetime.now(timezone.utc) + timedelta(days=self.FULL_FIDELITY_DAYS)
            ),
        )
        self._signals.append(stored)
        return Result.ok(stored)

    def create_signal(
        self,
        signal_type: SignalType,
        source_system: int,
        correlation_id: str,
        subject_id: str,
        subject_type: SubjectType,
        observed_value: float,
        unit: str,
        context: Optional[Dict[str, Any]] = None,
        observation_confidence: float = 1.0,
        sample_weight: float = 1.0,
    ) -> Result[LearningSignal, Exception]:
        signal = LearningSignal(
            signal_id=str(uuid.uuid4()),
            signal_type=signal_type,
            signal_version=0,
            source_system=source_system,
            correlation_id=correlation_id,
            subject_id=subject_id,
            subject_type=subject_type,
            observed_value=observed_value,
            unit=unit,
            context=context or {},
            observation_confidence=observation_confidence,
            sample_weight=sample_weight,
        )
        return self.ingest(signal)

    def get_signals(
        self,
        subject_id: Optional[str] = None,
        signal_type: Optional[SignalType] = None,
        since: Optional[datetime] = None,
        limit: int = 100,
    ) -> List[LearningSignal]:
        results = self._signals
        if subject_id:
            results = [s for s in results if s.subject_id == subject_id]
        if signal_type:
            results = [s for s in results if s.signal_type == signal_type]
        if since:
            results = [s for s in results if s.collected_at >= since]
        return results[-limit:]

    def get_signals_by_subject(self, subject_id: str) -> List[LearningSignal]:
        return [s for s in self._signals if s.subject_id == subject_id]

    def prune_expired(self) -> int:
        now = datetime.now(timezone.utc)
        before = len(self._signals)
        self._signals = [s for s in self._signals if s.expires_at is None or s.expires_at > now]
        return before - len(self._signals)

    @property
    def total_signals(self) -> int:
        return len(self._signals)
