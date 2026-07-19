"""
runtime/self_evolution/optimizer.py
System 25 — Self-Evolution Engine: Optimizer Suite.

Workflow optimization, skill optimization, and routing optimization
engines that generate EvolutionAction recommendations from signals.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, List, Optional, Set

from runtime.self_evolution.action import (
    EvolutionAction,
    EvolutionActionType,
    ImpactEstimate,
)
from runtime.self_evolution.signal_store import (
    LearningSignal,
    LearningSignalStore,
    SignalType,
    SubjectType,
    Trend,
)


@dataclass
class WorkflowAnalysis:
    workflow_id: str
    bottlenecks: List[str] = field(default_factory=list)
    error_hotspots: List[str] = field(default_factory=list)
    parallelization_candidates: List[tuple] = field(default_factory=list)
    redundant_steps: List[str] = field(default_factory=list)
    caching_candidates: List[str] = field(default_factory=list)


@dataclass
class SkillRegressionReport:
    skill_id: str
    current_version: int
    quality_trend: Trend
    regression_detected: bool
    recommended_action: Optional[EvolutionActionType] = None


class EvolutionWorkflowOptimizer:
    """Detects structural workflow improvements from execution telemetry."""

    LATENCY_THRESHOLD_MS = 5000
    ERROR_RATE_THRESHOLD = 0.15

    def analyze(self, workflow_id: str, signals: List[LearningSignal]) -> WorkflowAnalysis:
        analysis = WorkflowAnalysis(workflow_id=workflow_id)
        latency_signals = [s for s in signals if s.signal_type == SignalType.LATENCY_MEASUREMENT]
        failure_signals = [s for s in signals if s.signal_type == SignalType.AGENT_FAILED]

        for s in latency_signals:
            if s.observed_value > self.LATENCY_THRESHOLD_MS:
                analysis.bottlenecks.append(s.context.get("step_id", s.subject_id))

        for s in failure_signals:
            step_id = s.context.get("step_id", s.subject_id)
            if step_id not in analysis.error_hotspots:
                analysis.error_hotspots.append(step_id)

        return analysis

    def generate_actions(self, analysis: WorkflowAnalysis) -> List[EvolutionAction]:
        actions: List[EvolutionAction] = []
        for step in analysis.bottlenecks:
            actions.append(EvolutionAction.create(
                action_type=EvolutionActionType.SUGGEST_CACHING,
                subject_id=step,
                rationale=f"Step {step} identified as bottleneck (latency > {self.LATENCY_THRESHOLD_MS}ms)",
                requires_human_approval=True,
            ))
        for step in analysis.error_hotspots:
            actions.append(EvolutionAction.create(
                action_type=EvolutionActionType.SUGGEST_STEP_REMOVAL,
                subject_id=step,
                rationale=f"Step {step} has high error rate",
                requires_human_approval=True,
            ))
        return actions


class SkillOptimizer:
    """Skill version promotion and rollback based on quality signals."""

    def analyze_skill(self, skill_id: str, signals: List[LearningSignal]) -> SkillRegressionReport:
        quality_signals = [
            s for s in signals
            if s.subject_type == SubjectType.SKILL and s.signal_type == SignalType.QUALITY_SCORE
        ]
        if len(quality_signals) < 3:
            return SkillRegressionReport(
                skill_id=skill_id,
                current_version=0,
                quality_trend=Trend.STABLE,
                regression_detected=False,
            )

        recent = quality_signals[-5:]
        older = quality_signals[-10:-5] if len(quality_signals) >= 10 else quality_signals[:-5]

        recent_avg = sum(s.observed_value for s in recent) / len(recent)
        older_avg = sum(s.observed_value for s in older) / len(older) if older else recent_avg

        if recent_avg < older_avg - 5.0:
            trend = Trend.DEGRADING
            regression = True
            action = EvolutionActionType.FLAG_SKILL_REGRESSION
        elif recent_avg > older_avg + 5.0:
            trend = Trend.IMPROVING
            regression = False
            action = EvolutionActionType.PROMOTE_SKILL_VERSION
        else:
            trend = Trend.STABLE
            regression = False
            action = None

        return SkillRegressionReport(
            skill_id=skill_id,
            current_version=max((s.signal_version for s in quality_signals), default=0),
            quality_trend=trend,
            regression_detected=regression,
            recommended_action=action,
        )

    def generate_actions(self, report: SkillRegressionReport) -> List[EvolutionAction]:
        if report.recommended_action is None:
            return []
        return [EvolutionAction.create(
            action_type=report.recommended_action,
            subject_id=report.skill_id,
            rationale=f"Skill {report.skill_id} trend: {report.quality_trend.value}",
            requires_human_approval=report.regression_detected,
        )]


class RoutingOptimizer:
    """Routing rule mutation based on execution feedback."""

    def analyze_routing(
        self,
        route_id: str,
        signals: List[LearningSignal],
    ) -> List[EvolutionAction]:
        actions: List[EvolutionAction] = []
        retry_signals = [s for s in signals if s.signal_type == SignalType.RETRY_TRIGGERED]
        if len(retry_signals) > 3:
            actions.append(EvolutionAction.create(
                action_type=EvolutionActionType.DEMOTE_AGENT,
                subject_id=route_id,
                rationale=f"Route {route_id} has excessive retries ({len(retry_signals)})",
                requires_human_approval=True,
            ))

        quality_signals = [s for s in signals if s.signal_type == SignalType.QUALITY_SCORE]
        if quality_signals:
            avg_quality = sum(s.observed_value for s in quality_signals) / len(quality_signals)
            if avg_quality > 85.0:
                actions.append(EvolutionAction.create(
                    action_type=EvolutionActionType.PROMOTE_AGENT,
                    subject_id=route_id,
                    rationale=f"Route {route_id} consistently high quality ({avg_quality:.1f})",
                ))

        return actions
