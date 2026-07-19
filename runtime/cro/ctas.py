"""
runtime/cro/ctas.py
Call-to-Action optimization system.

System 12: CRO System
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from runtime.interfaces import Result


@dataclass
class CTASpec:
    """CTA specification."""

    cta_id: str
    text: str
    action: str
    urgency_level: str  # low, medium, high
    value_proposition: str


@dataclass
class CTAAnalysis:
    """CTA optimization analysis."""

    cta_id: str
    clarity_score: int  # 0-100
    urgency_score: int  # 0-100
    actionability_score: int  # 0-100
    overall_score: int  # 0-100
    issues: List[str]
    improved_versions: List[str]


class CTAOptimizer:
    """
    Call-to-Action optimization system.

    Analyzes and improves:
    - CTA text clarity
    - Action orientation
    - Urgency/motivation
    - Visual prominence
    - Placement
    """

    # Power words that increase conversion
    # Medical-appropriate: calm, refined, professional — no hype, urgency, or slang
    POWER_WORDS = {
        "private", "personalized", "expert", "confidential", "clinical",
        "bespoke", "discreet", "professional", "dedicated", "thorough",
    }

    # Weak words to avoid
    WEAK_WORDS = {
        "submit", "click here", "continue",
        "next", "enter", "go", "ok", "send", "update",
        "act now", "don't wait", "limited time",
    }

    def __init__(self) -> None:
        pass

    def analyze_cta(
        self,
        cta_id: str,
        text: str,
        context: Optional[str] = None,
    ) -> Result[CTAAnalysis, Exception]:
        """Analyze a Call-to-Action for optimization."""
        try:
            text_lower = text.lower()

            # Calculate scores
            clarity = self._score_clarity(text)
            urgency = self._score_reassurance(text)
            actionable = self._score_actionability(text)
            overall = (clarity + urgency + actionable) // 3

            # Identify issues
            issues = self._identify_issues(text)

            # Generate improved versions
            improved = self._generate_alternatives(text, issues)

            return Result.ok(
                CTAAnalysis(
                    cta_id=cta_id,
                    clarity_score=clarity,
                    urgency_score=urgency,
                    actionability_score=actionable,
                    overall_score=overall,
                    issues=issues,
                    improved_versions=improved,
                )
            )

        except Exception as e:
            return Result.err(e)

    def _score_clarity(self, text: str) -> int:
        """Score CTA clarity (0-100). Prefers consultation language for medical."""
        score = 50

        # Length check
        words = text.split()
        if 2 <= len(words) <= 5:
            score += 20
        elif len(words) > 7:
            score -= 20

        # Consultation verb at start (preferred for luxury medical)
        consultation_verbs = ["arrange", "speak", "request", "book", "learn", "contact", "inquire", "discuss"]
        if any(text.lower().startswith(v) for v in consultation_verbs):
            score += 20

        # Specific medical benefit mentioned
        benefit_words = ["private", "confidential", "personalized", "professional", "expert", "clinical"]
        if any(w in text.lower() for w in benefit_words):
            score += 15

        return max(0, min(100, score))

    def _score_reassurance(self, text: str) -> int:
        """Score CTA reassurance (0-100). Higher is more trustworthy for luxury medical."""
        score = 60

        # Reassurance factors — calm, professional, expertise-driven
        reassurance_words = ["expert-led", "personalized", "comprehensive", "thorough", "private", "confidential"]
        if any(w in text.lower() for w in reassurance_words):
            score += 20

        # Clinical/professional language
        clinical_words = ["clinical", "medical", "professional", "consultation", "assessment", "specialist"]
        if any(w in text.lower() for w in clinical_words):
            score += 15

        # Patient-centric framing
        patient_phrases = ["your", "you", "patient", "care", "wellbeing"]
        if any(w in text.lower() for w in patient_phrases):
            score += 10

        return max(0, min(100, score))

    def _score_actionability(self, text: str) -> int:
        """Score how actionable the CTA is (0-100). Prefers medical-appropriate verbs."""
        score = 40

        # Starts with consultation/medical verb
        verbs = ["arrange", "speak", "request", "book", "learn", "contact", "inquire", "discuss", "schedule"]
        if any(text.lower().startswith(v) for v in verbs):
            score += 30

        # Personal pronoun — patient-centric
        if "my" in text.lower() or "your" in text.lower():
            score += 15

        # Specific medical outcome
        outcome_indicators = ["consultation", "assessment", "options", "care", "treatment", "plan"]
        if any(w in text.lower() for w in outcome_indicators):
            score += 15

        # No weak words
        if not any(w in text.lower() for w in self.WEAK_WORDS):
            score += 10
        else:
            score -= 20

        return max(0, min(100, score))

    def _identify_issues(self, text: str) -> List[str]:
        """Identify CTA issues."""
        issues = []
        text_lower = text.lower()

        # Check for weak words
        weak_found = [w for w in self.WEAK_WORDS if w in text_lower]
        if weak_found:
            issues.append(f"Uses weak language: {', '.join(weak_found)}")

        # Too long (medical CTAs can be slightly longer for clarity and warmth)
        if len(text.split()) > 8:
            issues.append("CTA is too long - keep to 3-7 words")

        # Too short
        if len(text.split()) < 2:
            issues.append("CTA may be too vague")

        # No action verb (consultative verbs allowed and preferred)
        action_verbs = ["get", "start", "try", "claim", "download", "arrange", "speak", "request", "book", "learn", "contact", "inquire", "discuss", "schedule"]
        if not any(v in text_lower for v in action_verbs):
            issues.append("Missing action verb")

        # Generic text (learn more / read more are acceptable for medical content)
        generic = ["click here"]
        if any(g in text_lower for g in generic):
            issues.append("CTA is too generic - be specific about the benefit")

        # Urgency/hype language (inappropriate for luxury medical)
        hype_words = ["act now", "don't wait", "limited time", "hurry", "last chance"]
        if any(w in text_lower for w in hype_words):
            issues.append("Uses inappropriate urgency language for medical context")

        # No benefit
        if not any(w in text_lower for w in self.POWER_WORDS):
            issues.append("No power words or benefit indicators")

        return issues

    def _generate_alternatives(self, text: str, issues: List[str]) -> List[str]:
        """Generate improved CTA versions aligned with luxury medical brand voice."""
        alternatives = []
        text_lower = text.lower()

        # Base action detection — consultation framing
        if "submit" in text_lower or "click" in text_lower:
            alternatives.append("Arrange a Private Consultation")
            alternatives.append("Speak with Our Clinical Team")

        if "learn" in text_lower or "read" in text_lower:
            alternatives.append("Request a Confidential Assessment")
            alternatives.append("Book a Personal Consultation")

        if "buy" in text_lower or "purchase" in text_lower:
            alternatives.append("Book a Personal Consultation")
            alternatives.append("Speak with Our Clinical Team")

        if "download" in text_lower:
            alternatives.append("Learn About Your Options")
            alternatives.append("Request a Confidential Assessment")

        # Generic improvements — calm, professional, no urgency
        if not alternatives:
            alternatives.extend([
                "Arrange a Private Consultation",
                "Speak with Our Clinical Team",
                "Book a Personal Consultation",
            ])

        return alternatives[:3]

    def get_best_practices(self) -> List[str]:
        """Get CTA best practices checklist."""
        return [
            "Use action verbs: Get, Start, Try, Discover, Claim",
            "Keep to 2-5 words maximum",
            "Be specific about the benefit",
            "Create urgency with 'now', 'today', 'limited'",
            "Use first person: 'Get My Guide' vs 'Get Your Guide'",
            "Make it visually prominent (contrasting color)",
            "Place above the fold on key pages",
            "Repeat at bottom of long pages",
            "A/B test button color and text",
            "Ensure mobile-friendly size (min 44x44px)",
        ]
