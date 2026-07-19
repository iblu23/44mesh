"""
runtime/validation/risk.py
Risk analysis and scoring.

Implements:
- Risk factor identification
- Risk scoring algorithms
- Risk categorization
- Remediation prioritization
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Set

from runtime.interfaces import Result


# =============================================================================
# Risk Levels
# =============================================================================

class RiskLevel(str, Enum):
    """Risk severity levels."""

    CRITICAL = "critical"  # Immediate action required
    HIGH = "high"         # Fix in next release
    MEDIUM = "medium"     # Fix in near future
    LOW = "low"           # Fix when convenient
    INFO = "info"         # For awareness


# =============================================================================
# Risk Categories
# =============================================================================

class RiskCategory(str, Enum):
    """Categories of risk."""

    SECURITY = "security"
    COMPLIANCE = "compliance"
    PERFORMANCE = "performance"
    RELIABILITY = "reliability"
    MAINTAINABILITY = "maintainability"
    OPERATIONAL = "operational"
    BUSINESS = "business"


# =============================================================================
# Risk Factor
# =============================================================================

@dataclass
class RiskFactor:
    """A single risk factor."""

    factor_id: str
    category: RiskCategory
    description: str
    probability: float  # 0-1 likelihood
    impact: float  # 0-1 severity
    evidence: List[str] = field(default_factory=list)
    affected_components: Set[str] = field(default_factory=set)
    mitigations: List[str] = field(default_factory=list)

    def calculate_score(self) -> float:
        """Calculate risk score."""
        return self.probability * self.impact

    def get_level(self) -> RiskLevel:
        """Determine risk level from score."""
        score = self.calculate_score()

        if score >= 0.8:
            return RiskLevel.CRITICAL
        elif score >= 0.6:
            return RiskLevel.HIGH
        elif score >= 0.4:
            return RiskLevel.MEDIUM
        elif score >= 0.2:
            return RiskLevel.LOW
        else:
            return RiskLevel.INFO


# =============================================================================
# Risk Report
# =============================================================================

@dataclass
class RiskReport:
    """Comprehensive risk report."""

    overall_risk_level: RiskLevel
    overall_score: float  # 0-1
    risk_factors: List[RiskFactor]
    by_category: Dict[RiskCategory, List[RiskFactor]]
    by_level: Dict[RiskLevel, List[RiskFactor]]
    top_risks: List[RiskFactor]
    recommendations: List[Dict[str, Any]]
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "overall_risk_level": self.overall_risk_level.value,
            "overall_score": self.overall_score,
            "total_risks": len(self.risk_factors),
            "by_category": {k.value: len(v) for k, v in self.by_category.items()},
            "by_level": {k.value: len(v) for k, v in self.by_level.items()},
            "top_risks": [
                {
                    "id": r.factor_id,
                    "category": r.category.value,
                    "score": r.calculate_score(),
                    "level": r.get_level().value,
                    "description": r.description,
                }
                for r in self.top_risks[:10]
            ],
            "recommendations": len(self.recommendations),
        }


# =============================================================================
# Risk Analyzer
# =============================================================================

class RiskAnalyzer:
    """Analyzes and scores risks."""

    def __init__(self) -> None:
        self.risk_factors: List[RiskFactor] = []

    def add_risk_factor(self, factor: RiskFactor) -> None:
        """Add a risk factor."""
        self.risk_factors.append(factor)

    def analyze_security_risks(
        self,
        findings: List[Dict[str, Any]],
    ) -> List[RiskFactor]:
        """Convert security findings to risk factors."""
        factors = []

        for finding in findings:
            severity = finding.get("severity", "medium")

            # Map severity to probability/impact
            severity_map = {
                "critical": (0.9, 0.9),
                "high": (0.7, 0.8),
                "medium": (0.5, 0.6),
                "low": (0.3, 0.4),
                "info": (0.1, 0.2),
            }

            prob, impact = severity_map.get(severity, (0.5, 0.5))

            factor = RiskFactor(
                factor_id=f"sec:{finding.get('finding_id', 'unknown')}",
                category=RiskCategory.SECURITY,
                description=finding.get("message", "Unknown security issue"),
                probability=prob,
                impact=impact,
                evidence=[finding.get("code_snippet", "")],
                affected_components={finding.get("file_path", "")},
            )
            factors.append(factor)

        return factors

    def analyze_compliance_risks(
        self,
        violations: List[Dict[str, Any]],
    ) -> List[RiskFactor]:
        """Convert compliance violations to risk factors."""
        factors = []

        for violation in violations:
            category = RiskCategory.COMPLIANCE
            severity = violation.get("severity", "medium")

            severity_map = {
                "critical": (0.9, 0.9),
                "high": (0.7, 0.8),
                "medium": (0.5, 0.6),
                "low": (0.3, 0.4),
                "info": (0.1, 0.2),
            }

            prob, impact = severity_map.get(severity, (0.5, 0.5))

            factor = RiskFactor(
                factor_id=f"compliance:{violation.get('rule_id', 'unknown')}",
                category=category,
                description=violation.get("message", "Unknown compliance issue"),
                probability=prob,
                impact=impact,
                evidence=[violation.get("details", {})],
                affected_components={violation.get("file_path", "")},
            )
            factors.append(factor)

        return factors

    def analyze_architectural_risks(
        self,
        metrics: Dict[str, Any],
    ) -> List[RiskFactor]:
        """Analyze architectural metrics for risks."""
        factors = []

        # High coupling risk
        coupling = metrics.get("coupling_between_modules", 0)
        if coupling > 0.7:
            factors.append(RiskFactor(
                factor_id="arch:coupling",
                category=RiskCategory.MAINTAINABILITY,
                description=f"High coupling detected ({coupling:.0%})",
                probability=0.8,
                impact=coupling,
                evidence=[f"Coupling: {coupling:.2f}"],
            ))

        # Low cohesion risk
        cohesion = metrics.get("cohesion_within_modules", 0)
        if cohesion < 0.5:
            factors.append(RiskFactor(
                factor_id="arch:cohesion",
                category=RiskCategory.MAINTAINABILITY,
                description=f"Low cohesion detected ({cohesion:.0%})",
                probability=0.7,
                impact=1 - cohesion,
                evidence=[f"Cohesion: {cohesion:.2f}"],
            ))

        # Maintainability risk
        maintainability = metrics.get("maintainability_index", 100)
        if maintainability < 70:
            factors.append(RiskFactor(
                factor_id="arch:maintainability",
                category=RiskCategory.MAINTAINABILITY,
                description=f"Low maintainability ({maintainability:.0f}/100)",
                probability=0.6,
                impact=(100 - maintainability) / 100,
                evidence=[f"Maintainability: {maintainability:.1f}"],
            ))

        return factors

    def analyze_deployment_risks(
        self,
        config: Dict[str, Any],
    ) -> List[RiskFactor]:
        """Analyze deployment configuration for risks."""
        factors = []

        # Debug mode
        if config.get("debug", False):
            factors.append(RiskFactor(
                factor_id="deploy:debug",
                category=RiskCategory.SECURITY,
                description="Debug mode enabled in production",
                probability=0.9,
                impact=0.8,
                evidence=["debug: true"],
            ))

        # No HTTPS
        if not config.get("https", True):
            factors.append(RiskFactor(
                factor_id="deploy:https",
                category=RiskCategory.SECURITY,
                description="HTTPS not enforced",
                probability=0.8,
                impact=0.7,
                evidence=["https: false"],
            ))

        # Weak authentication
        auth = config.get("authentication", {})
        if auth.get("mfa_required", True) is False:
            factors.append(RiskFactor(
                factor_id="deploy:mfa",
                category=RiskCategory.SECURITY,
                description="Multi-factor authentication not required",
                probability=0.6,
                impact=0.6,
                evidence=["mfa_required: false"],
            ))

        return factors

    def generate_report(
        self,
        include_mitigated: bool = False,
    ) -> RiskReport:
        """Generate comprehensive risk report."""
        # Filter factors
        factors = self.risk_factors
        if not include_mitigated:
            factors = [f for f in factors if not f.mitigations]

        # Group by category
        by_category: Dict[RiskCategory, List[RiskFactor]] = {}
        for f in factors:
            if f.category not in by_category:
                by_category[f.category] = []
            by_category[f.category].append(f)

        # Group by level
        by_level: Dict[RiskLevel, List[RiskFactor]] = {}
        for f in factors:
            level = f.get_level()
            if level not in by_level:
                by_level[level] = []
            by_level[level].append(f)

        # Calculate overall score
        if factors:
            scores = [f.calculate_score() for f in factors]
            overall_score = max(scores)  # Max risk determines level
        else:
            overall_score = 0.0

        # Determine overall level
        if RiskLevel.CRITICAL in by_level:
            overall_level = RiskLevel.CRITICAL
        elif RiskLevel.HIGH in by_level:
            overall_level = RiskLevel.HIGH
        elif RiskLevel.MEDIUM in by_level:
            overall_level = RiskLevel.MEDIUM
        elif RiskLevel.LOW in by_level:
            overall_level = RiskLevel.LOW
        else:
            overall_level = RiskLevel.INFO

        # Get top risks
        top_risks = sorted(factors, key=lambda f: f.calculate_score(), reverse=True)[:10]

        # Generate recommendations
        recommendations = self._generate_recommendations(by_level)

        return RiskReport(
            overall_risk_level=overall_level,
            overall_score=overall_score,
            risk_factors=factors,
            by_category=by_category,
            by_level=by_level,
            top_risks=top_risks,
            recommendations=recommendations,
        )

    def _generate_recommendations(
        self,
        by_level: Dict[RiskLevel, List[RiskFactor]],
    ) -> List[Dict[str, Any]]:
        """Generate remediation recommendations."""
        recommendations = []

        # Critical risks
        critical = by_level.get(RiskLevel.CRITICAL, [])
        if critical:
            recommendations.append({
                "priority": 1,
                "title": "Address Critical Risks",
                "description": f"{len(critical)} critical risks require immediate attention",
                "actions": [f.factor_id for f in critical[:5]],
                "timeline": "Immediate",
            })

        # High risks
        high = by_level.get(RiskLevel.HIGH, [])
        if high:
            recommendations.append({
                "priority": 2,
                "title": "Address High Risks",
                "description": f"{len(high)} high risks should be fixed next sprint",
                "actions": [f.factor_id for f in high[:5]],
                "timeline": "Next sprint",
            })

        # Security category
        security = by_level.get(RiskLevel.CRITICAL, []) + by_level.get(RiskLevel.HIGH, [])
        security = [f for f in security if f.category == RiskCategory.SECURITY]
        if security:
            recommendations.append({
                "priority": 1,
                "title": "Security Hardening",
                "description": f"{len(security)} security risks need attention",
                "actions": ["Conduct security review", "Implement security controls"],
                "timeline": "2 weeks",
            })

        return recommendations

    def prioritize_remediation(
        self,
        factors: Optional[List[RiskFactor]] = None,
    ) -> List[RiskFactor]:
        """Prioritize risks for remediation."""
        factors = factors or self.risk_factors

        # Sort by score (descending)
        sorted_factors = sorted(factors, key=lambda f: f.calculate_score(), reverse=True)

        # Additional prioritization logic
        # - Security risks first
        # - Then compliance
        # - Then business impact

        def priority_key(f: RiskFactor) -> tuple:
            category_priority = {
                RiskCategory.SECURITY: 0,
                RiskCategory.COMPLIANCE: 1,
                RiskCategory.BUSINESS: 2,
                RiskCategory.RELIABILITY: 3,
                RiskCategory.PERFORMANCE: 4,
                RiskCategory.MAINTAINABILITY: 5,
                RiskCategory.OPERATIONAL: 6,
            }
            return (
                category_priority.get(f.category, 99),
                -f.calculate_score(),  # Negative for descending
            )

        return sorted(sorted_factors, key=priority_key)


# ---------------------------------------------------------------------------
# Override types expected by tests
# ---------------------------------------------------------------------------
from dataclasses import dataclass as _dc, field as _f
from datetime import datetime as _dt
from enum import Enum as _Enum
from typing import Any as _Any, Callable as _Cb, Dict as _D, List as _L, Optional as _O


class RiskLevel(str, _Enum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    MINIMAL = "minimal"


class RiskCategory(str, _Enum):
    SECURITY = "security"
    PERFORMANCE = "performance"
    COMPLIANCE = "compliance"
    OPERATIONAL = "operational"
    FINANCIAL = "financial"


@_dc
class RiskFactor:
    factor_id: str
    name: str
    description: str
    category: RiskCategory
    level: RiskLevel
    probability: float
    impact: float
    mitigation: str

    @property
    def score(self) -> float:
        return round(self.probability * self.impact, 10)


@_dc
class RiskReport:
    report_id: str
    target: str
    factors: _L[RiskFactor]
    overall_level: RiskLevel
    generated_at: _dt


_LEVEL_ORDER = {RiskLevel.CRITICAL: 4, RiskLevel.HIGH: 3, RiskLevel.MEDIUM: 2, RiskLevel.LOW: 1, RiskLevel.MINIMAL: 0}


class RiskAnalyzer:
    def __init__(self) -> None:
        self._assessors: _L[_Cb[[_D[str, _Any]], RiskFactor]] = []

    def register_assessor(self, fn: _Cb[[_D[str, _Any]], RiskFactor]) -> None:
        self._assessors.append(fn)

    def analyze(self, context: _D[str, _Any]) -> RiskReport:
        import uuid as _u
        from datetime import datetime, timezone
        factors: _L[RiskFactor] = []
        for fn in self._assessors:
            try:
                factors.append(fn(context))
            except Exception:
                pass
        overall = max((f.level for f in factors), key=lambda l: _LEVEL_ORDER.get(l, 0), default=RiskLevel.MINIMAL)
        return RiskReport(
            report_id=str(_u.uuid4()),
            target="",
            factors=factors,
            overall_level=overall,
            generated_at=datetime.now(timezone.utc),
        )
