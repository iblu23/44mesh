"""
runtime/model_router/scorer.py
System 26 — Model Intelligence Router: Multi-Objective Scorer.

Scores each candidate model on a weighted multi-objective function:
  Score = w_q * quality_fit + w_l * latency_fit + w_c * cost_fit + w_r * reliability_fit

Supports 6 routing strategies (from freellmapi):
  priority, balanced, smartest, fastest, reliable, custom
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

from runtime.model_router.capability_registry import ModelCapabilityProfile
from runtime.model_router.classifier import Complexity, TaskProfile
from runtime.model_router.cost_model import CostModel


@dataclass
class RoutingBudget:
    max_latency_ms: int = 10000
    max_cost_usd: float = 1.0
    min_quality_score: float = 0.0


@dataclass
class ScoredModel:
    model: ModelCapabilityProfile
    score: float
    breakdown: Dict[str, float] = field(default_factory=dict)
    eliminated: bool = False
    elimination_reason: str = ""


@dataclass
class ScoringWeights:
    quality: float = 0.4
    latency: float = 0.2
    cost: float = 0.2
    reliability: float = 0.2


class RoutingStrategy(str, Enum):
    PRIORITY = "priority"
    BALANCED = "balanced"
    SMARTEST = "smartest"
    FASTEST = "fastest"
    RELIABLE = "reliable"
    CUSTOM = "custom"


class ModelScorer:
    """Multi-objective routing scorer with 6 routing strategies."""

    def __init__(self, cost_model: CostModel) -> None:
        self._cost_model = cost_model
        self._base_weights: Optional[ScoringWeights] = None
        self._strategy = RoutingStrategy.BALANCED
        self._custom_weights: Optional[Dict[str, float]] = None
        self._live_measurements: Dict[str, Dict[str, float]] = {}

    def set_strategy(self, strategy: RoutingStrategy, custom_weights: Optional[Dict[str, float]] = None) -> None:
        self._strategy = strategy
        self._custom_weights = custom_weights

    def update_live_measurement(self, model_id: str, metric: str, value: float) -> None:
        if model_id not in self._live_measurements:
            self._live_measurements[model_id] = {}
        self._live_measurements[model_id][metric] = value

    def update_weights(self, weights: ScoringWeights) -> None:
        self._base_weights = weights

    def score_candidates(
        self,
        candidates: List[ModelCapabilityProfile],
        task: TaskProfile,
        budget: RoutingBudget,
    ) -> List[ScoredModel]:
        weights = self._derive_weights(task, budget)
        results: List[ScoredModel] = []

        for model in candidates:
            eliminated = self._check_elimination(model, task, budget)
            if eliminated:
                results.append(ScoredModel(
                    model=model,
                    score=0.0,
                    eliminated=True,
                    elimination_reason=eliminated,
                ))
                continue

            q_fit = self._quality_fit(model, task)
            l_fit = self._latency_fit(model, budget)
            c_fit = self._cost_fit(model, task, budget)
            r_fit = self._reliability_fit(model)

            composite = (
                weights.quality * q_fit
                + weights.latency * l_fit
                + weights.cost * c_fit
                + weights.reliability * r_fit
            )
            results.append(ScoredModel(
                model=model,
                score=composite,
                breakdown={
                    "quality_fit": q_fit,
                    "latency_fit": l_fit,
                    "cost_fit": c_fit,
                    "reliability_fit": r_fit,
                    "composite": composite,
                },
            ))

        results.sort(key=lambda s: s.score, reverse=True)
        return results

    def _derive_weights(self, task: TaskProfile, budget: RoutingBudget) -> ScoringWeights:
        base = getattr(self, '_base_weights', None)

        if self._strategy == RoutingStrategy.PRIORITY:
            w = base or ScoringWeights(quality=0.25, latency=0.25, cost=0.25, reliability=0.25)
        elif self._strategy == RoutingStrategy.BALANCED:
            w = base or ScoringWeights(quality=0.4, latency=0.2, cost=0.2, reliability=0.2)
        elif self._strategy == RoutingStrategy.SMARTEST:
            w = base or ScoringWeights(quality=0.6, latency=0.1, cost=0.1, reliability=0.2)
        elif self._strategy == RoutingStrategy.FASTEST:
            w = base or ScoringWeights(quality=0.2, latency=0.5, cost=0.15, reliability=0.15)
        elif self._strategy == RoutingStrategy.RELIABLE:
            w = base or ScoringWeights(quality=0.2, latency=0.15, cost=0.15, reliability=0.5)
        elif self._strategy == RoutingStrategy.CUSTOM and self._custom_weights:
            cw = self._custom_weights
            w = ScoringWeights(
                quality=cw.get("quality", 0.25),
                latency=cw.get("latency", 0.25),
                cost=cw.get("cost", 0.25),
                reliability=cw.get("reliability", 0.25),
            )
        else:
            w = base or ScoringWeights()

        if task.latency_sensitivity:
            total = w.latency + 0.15
            w = ScoringWeights(
                quality=w.quality * 0.75,
                latency=total,
                cost=w.cost * 0.75,
                reliability=w.reliability,
            )
        if task.cost_sensitivity:
            total = w.cost + 0.15
            w = ScoringWeights(
                quality=w.quality * 0.75,
                latency=w.latency * 0.75,
                cost=total,
                reliability=w.reliability,
            )
        if task.medical_content:
            w = ScoringWeights(
                quality=max(w.quality, 0.5),
                latency=w.latency * 0.5,
                cost=w.cost * 0.5,
                reliability=w.reliability + 0.1,
            )
        return w

    def _check_elimination(
        self, model: ModelCapabilityProfile, task: TaskProfile, budget: RoutingBudget,
    ) -> str:
        if not model.is_available:
            return "model_unavailable"
        if model.max_context_tokens < task.input_token_estimate:
            return f"context_too_small ({model.max_context_tokens} < {task.input_token_estimate})"
        if task.latency_sensitivity and model.latency_p95_ms > budget.max_latency_ms:
            return f"latency_exceeds_budget ({model.latency_p95_ms} > {budget.max_latency_ms})"
        if task.medical_content and model.medical_accuracy < 0.85:
            return f"medical_accuracy_below_floor ({model.medical_accuracy:.2f} < 0.85)"
        if task.quality_floor > 0 and model.code_quality < task.quality_floor:
            return f"quality_below_floor ({model.code_quality:.2f} < {task.quality_floor})"
        return ""

    def _quality_fit(self, model: ModelCapabilityProfile, task: TaskProfile) -> float:
        scores = {
            "code_generation": model.code_quality,
            "code_review": model.code_quality,
            "code_refactoring": model.code_quality,
            "documentation": model.instruction_following,
            "summarization": model.instruction_following,
            "reasoning": model.reasoning_depth,
            "structured_data": model.structured_output,
            "medical_copy": model.medical_accuracy,
            "seo_analysis": model.reasoning_depth,
            "content_quality": model.instruction_following,
            "routing_decision": model.reasoning_depth,
            "graph_reasoning": model.reasoning_depth,
        }
        return scores.get(task.task_type.value, 0.5)

    def _latency_fit(self, model: ModelCapabilityProfile, budget: RoutingBudget) -> float:
        live = self._live_measurements.get(model.model_id, {})
        p95 = live.get("latency_p95_ms", model.latency_p95_ms)
        if budget.max_latency_ms <= 0:
            return 0.5
        return max(0.0, 1.0 - (p95 / budget.max_latency_ms))

    def _cost_fit(self, model: ModelCapabilityProfile, task: TaskProfile, budget: RoutingBudget) -> float:
        estimate = self._cost_model.estimate(model, task)
        if budget.max_cost_usd <= 0:
            return 0.5
        return max(0.0, 1.0 - (estimate.estimated_cost_usd / budget.max_cost_usd))

    def _reliability_fit(self, model: ModelCapabilityProfile) -> float:
        live = self._live_measurements.get(model.model_id, {})
        recent_errors = live.get("recent_errors", 0.0)
        error_rate = live.get("error_rate", 0.0)
        base = model.benchmark_confidence
        penalty = (recent_errors * 0.1) + (error_rate * 0.3)
        return max(0.0, base - penalty)
