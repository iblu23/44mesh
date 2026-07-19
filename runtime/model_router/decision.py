"""
runtime/model_router/decision.py
System 26 — Model Intelligence Router: Routing Decision.

Immutable record of a model routing decision with full justification.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


@dataclass(frozen=True)
class RoutingDecision:
    decision_id: str
    task_type: str
    selected_model_id: str
    selected_provider: str
    reasoning: str
    scores: Dict[str, float]
    alternatives_considered: List[str]
    estimated_cost_usd: float
    estimated_latency_ms: int
    estimated_input_tokens: int
    estimated_output_tokens: int
    quality_floor: float
    medical_content: bool
    pii_risk: bool
    requires_pii_scrubbing: bool
    corrects_decision_id: Optional[str] = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    correlation_id: str = ""

    @staticmethod
    def create(
        task_type: str,
        selected_model_id: str,
        selected_provider: str,
        reasoning: str,
        scores: Dict[str, float],
        alternatives: List[str],
        estimated_cost_usd: float,
        estimated_latency_ms: int,
        estimated_input_tokens: int,
        estimated_output_tokens: int,
        quality_floor: float = 0.0,
        medical_content: bool = False,
        pii_risk: bool = False,
        requires_pii_scrubbing: bool = False,
        correlation_id: str = "",
        corrects_decision_id: Optional[str] = None,
    ) -> "RoutingDecision":
        return RoutingDecision(
            decision_id=str(uuid.uuid4()),
            task_type=task_type,
            selected_model_id=selected_model_id,
            selected_provider=selected_provider,
            reasoning=reasoning,
            scores=dict(scores),
            alternatives_considered=list(alternatives),
            estimated_cost_usd=estimated_cost_usd,
            estimated_latency_ms=estimated_latency_ms,
            estimated_input_tokens=estimated_input_tokens,
            estimated_output_tokens=estimated_output_tokens,
            quality_floor=quality_floor,
            medical_content=medical_content,
            pii_risk=pii_risk,
            requires_pii_scrubbing=requires_pii_scrubbing,
            corrects_decision_id=corrects_decision_id,
            correlation_id=correlation_id,
        )
