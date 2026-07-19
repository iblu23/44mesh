"""
runtime/model_router/cost_model.py
System 26 — Model Intelligence Router: Cost Model.

Per-model cost computation for routing decisions.
"""

from __future__ import annotations

from dataclasses import dataclass

from runtime.model_router.capability_registry import ModelCapabilityProfile
from runtime.model_router.classifier import TaskProfile


@dataclass
class CostEstimate:
    estimated_input_tokens: int
    estimated_output_tokens: int
    estimated_cost_usd: float
    cost_per_1k_input: float
    cost_per_1k_output: float


class CostModel:
    """Computes per-model cost estimates for a given task profile."""

    def estimate(self, model: ModelCapabilityProfile, task: TaskProfile) -> CostEstimate:
        input_tokens = min(task.input_token_estimate, model.max_context_tokens)
        output_tokens = min(task.output_token_estimate, model.max_output_tokens)
        cost = (
            (input_tokens / 1000.0) * model.cost_per_1k_input_tokens
            + (output_tokens / 1000.0) * model.cost_per_1k_output_tokens
        )
        return CostEstimate(
            estimated_input_tokens=input_tokens,
            estimated_output_tokens=output_tokens,
            estimated_cost_usd=cost,
            cost_per_1k_input=model.cost_per_1k_input_tokens,
            cost_per_1k_output=model.cost_per_1k_output_tokens,
        )
