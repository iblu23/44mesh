"""
runtime/model_router/capability_registry.py
System 26 — Model Intelligence Router: Model Capability Registry.

Stores and manages measured capability profiles for model endpoints.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, List, Optional


@dataclass
class ModelCapabilityProfile:
    model_id: str
    provider: str
    endpoint: str
    code_quality: float = 0.5
    reasoning_depth: float = 0.5
    instruction_following: float = 0.5
    context_utilization: float = 0.5
    structured_output: float = 0.5
    medical_accuracy: float = 0.5
    latency_p50_ms: int = 2000
    latency_p95_ms: int = 5000
    throughput_tokens_per_sec: float = 100.0
    cost_per_1k_input_tokens: float = 0.01
    cost_per_1k_output_tokens: float = 0.03
    max_context_tokens: int = 128000
    max_output_tokens: int = 4096
    benchmark_version: int = 1
    benchmarked_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    benchmark_confidence: float = 0.5
    is_available: bool = True
    requires_pii_scrubbing: bool = False


class ModelCapabilityRegistry:
    """Registry of model capability profiles."""

    def __init__(self) -> None:
        self._models: Dict[str, ModelCapabilityProfile] = {}

    def register(self, profile: ModelCapabilityProfile) -> None:
        self._models[profile.model_id] = profile

    def unregister(self, model_id: str) -> None:
        self._models.pop(model_id, None)

    def get(self, model_id: str) -> Optional[ModelCapabilityProfile]:
        return self._models.get(model_id)

    def get_all(self) -> List[ModelCapabilityProfile]:
        return list(self._models.values())

    def get_available(self) -> List[ModelCapabilityProfile]:
        return [m for m in self._models.values() if m.is_available]

    def update_benchmark(
        self,
        model_id: str,
        **updates: float,
    ) -> None:
        model = self._models.get(model_id)
        if not model:
            return
        for key, value in updates.items():
            if hasattr(model, key):
                setattr(model, key, value)
        model.benchmarked_at = datetime.now(timezone.utc)
        model.benchmark_version += 1

    def set_availability(self, model_id: str, available: bool) -> None:
        model = self._models.get(model_id)
        if model:
            model.is_available = available
