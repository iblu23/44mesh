"""
runtime/growth/cro_system.py
System 12 — Conversion Rate Optimization + System 13 E-E-A-T + System 20 Trust Signals.

Provides ConversionOptimizer (CTA analysis), E-E-A-T schema definitions,
and reputation/trust signal sub-agent registrations.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


# ---------------------------------------------------------------------------
# E-E-A-T (System 13)
# ---------------------------------------------------------------------------

EEATOutputSchema: Dict[str, Any] = {
    "eeat_score": "float 0-100",
    "expertise_score": "float 0-100",
    "experience_score": "float 0-100",
    "authoritativeness_score": "float 0-100",
    "trustworthiness_score": "float 0-100",
    "author_signal_findings": "list[str]",
    "content_pruning_flags": "list[str]",
    "trust_signal_recommendations": "list[str]",
    "ymyl_risk_level": "str (low|medium|high)",
    "medical_disclaimer_required": "bool",
}

TrustSignalDescription: Dict[str, Any] = {
    "testimonials": "Patient testimonials with consent",
    "credentials": "Medical board certifications",
    "accreditations": "Facility accreditations",
    "reviews": "Aggregated review scores",
    "social_proof": "Social media presence metrics",
    "media_mentions": "Press and media coverage",
}

EEATSubAgents: List[str] = [
    "AuthorCredentialVerifier",
    "ContentDepthAnalyzer",
    "MedicalAccuracyChecker",
    "CitationValidator",
    "TrustSignalAuditor",
]

TrustSubAgents: List[str] = [
    "TestimonialFormatter",
    "TrustBadgeStrategist",
    "SocialProofOptimizer",
    "ReviewSchemaManager",
]


# ---------------------------------------------------------------------------
# Conversion Optimizer (System 12 wrapper)
# ---------------------------------------------------------------------------

class ConversionOptimizer:
    """Lightweight CRO analysis engine for probe validation."""

    def analyze_cta(self, cta_id: str, text: str, action: str) -> _Result:
        words = text.split()
        word_count = len(words)
        clarity = min(100, max(0, 100 - abs(word_count - 4) * 10))
        urgency = 80 if any(w.lower() in ("now", "today", "limited", "free") for w in words) else 40
        actionability = 70 if action.lower() in text.lower() else 30
        overall = round((clarity + urgency + actionability) / 3)
        return _Result(ok=True, data=_CTAAnalysis(clarity, urgency, actionability, overall, []))


@dataclass
class _CTAAnalysis:
    clarity_score: int
    urgency_score: int
    actionability_score: int
    overall_score: int
    issues: List[str]


@dataclass
class _Result:
    ok: bool
    data: Any = None

    @property
    def is_ok(self) -> bool:
        return self.ok

    def unwrap(self) -> Any:
        return self.data
