"""
runtime/deployment/types.py
Type definitions for Deployment Intelligence System.

System 19: Deployment Intelligence
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

from runtime.interfaces import Cluster, SystemId


# =============================================================================
# Enums
# =============================================================================

class CanaryStage(str, Enum):
    """Canary deployment stages."""

    INIT = "init"
    RAMPING = "ramping"
    MONITORING = "monitoring"
    AUTO_PROMOTING = "auto_promoting"
    PAUSED = "paused"
    COMPLETED = "completed"
    ROLLED_BACK = "rolled_back"
    FAILED = "failed"


class GateStatus(str, Enum):
    """Metric gate evaluation status."""

    PASSED = "passed"
    FAILED = "failed"
    WARNING = "warning"
    PENDING = "pending"


class RiskLevel(str, Enum):
    """Risk assessment levels."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ReleaseStatus(str, Enum):
    """Release lifecycle status."""

    PENDING = "pending"
    BUILDING = "building"
    TESTING = "testing"
    DEPLOYING = "deploying"
    VERIFYING = "verifying"
    CANARY = "canary"
    PROGRESSIVE_ROLLOUT = "progressive_rollout"
    COMPLETED = "completed"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"


class VerificationStage(str, Enum):
    """Verification stages."""

    PRE_DEPLOY = "pre_deploy"
    POST_DEPLOY = "post_deploy"
    CANARY_EVALUATION = "canary_evaluation"
    PROGRESSIVE_ROLLOUT = "progressive_rollout"
    POST_ROLLOUT = "post_rollout"


# =============================================================================
# Data Classes
# =============================================================================

@dataclass(frozen=True)
class MetricGate:
    """Metric gate for canary progression."""

    name: str
    metric_name: str
    threshold: float
    comparison: str  # greater_than, less_than, equals, not_equals
    window_minutes: int = 5
    critical: bool = True
    warning_threshold: Optional[float] = None

    def evaluate(self, value: float) -> GateStatus:
        """Evaluate gate against a metric value."""
        # Check critical threshold
        triggered = False
        if self.comparison == "greater_than":
            triggered = value > self.threshold
        elif self.comparison == "less_than":
            triggered = value < self.threshold
        elif self.comparison == "equals":
            triggered = abs(value - self.threshold) < 0.001
        elif self.comparison == "not_equals":
            triggered = abs(value - self.threshold) >= 0.001

        if triggered:
            return GateStatus.FAILED

        # Check warning threshold
        if self.warning_threshold is not None:
            warning_triggered = False
            if self.comparison == "greater_than":
                warning_triggered = value > self.warning_threshold
            elif self.comparison == "less_than":
                warning_triggered = value < self.warning_threshold
            if warning_triggered:
                return GateStatus.WARNING

        return GateStatus.PASSED


@dataclass(frozen=True)
class CanaryConfig:
    """Enhanced canary deployment configuration with ML risk prediction."""

    # Traffic progression steps (percentage)
    traffic_steps: List[float] = field(default_factory=lambda: [5.0, 10.0, 25.0, 50.0, 100.0])

    # Metric gates that must pass at each step
    metric_gates: List[MetricGate] = field(default_factory=list)

    # ML-based risk predictor
    ml_risk_model: Optional[str] = None  # Model identifier

    # Auto-promotion settings
    auto_promote: bool = True
    evaluation_window_minutes: int = 10

    # Gate failure handling
    rollback_on_gate_failure: bool = True
    pause_on_warning: bool = True

    # Max duration for canary
    max_duration_minutes: int = 480  # 8 hours

    def __post_init__(self):
        # Ensure traffic steps are sorted and end at 100
        steps = sorted(self.traffic_steps)
        if steps[-1] != 100.0:
            steps.append(100.0)
        object.__setattr__(self, "traffic_steps", steps)

        # Set default metric gates if none provided
        if not self.metric_gates:
            default_gates = [
                MetricGate(
                    name="Error Rate",
                    metric_name="error_rate",
                    threshold=1.0,
                    comparison="less_than",
                    critical=True,
                    warning_threshold=0.5,
                ),
                MetricGate(
                    name="P95 Latency",
                    metric_name="latency_p95_ms",
                    threshold=500,
                    comparison="less_than",
                    critical=True,
                    warning_threshold=300,
                ),
                MetricGate(
                    name="Availability",
                    metric_name="availability",
                    threshold=99.9,
                    comparison="greater_than",
                    critical=True,
                    warning_threshold=99.95,
                ),
            ]
            object.__setattr__(self, "metric_gates", default_gates)


@dataclass
class CanaryState:
    """Runtime state of a canary deployment."""

    canary_id: str
    release_id: str
    config: CanaryConfig

    # Current state
    current_step: int = 0
    current_percentage: float = 0.0
    stage: CanaryStage = CanaryStage.INIT

    # Tracking
    started_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    last_evaluation: Optional[datetime] = None
    auto_promoted: bool = False

    # Metrics history
    metrics_history: List[Dict[str, Any]] = field(default_factory=list)

    # Gate evaluations
    gate_evaluations: List[Dict[str, Any]] = field(default_factory=list)

    # Risk prediction
    risk_prediction: Optional["RiskPrediction"] = None

    # Issues and events
    issues: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class CanaryEvaluationResult:
    """Result of canary evaluation."""

    action: str  # continue, promote, pause, rollback, complete
    reason: str
    gate_results: List[Dict[str, Any]]
    risk_prediction: Optional["RiskPrediction"] = None
    next_step_percentage: Optional[float] = None


@dataclass(frozen=True)
class DeploymentMetrics:
    """Deployment metrics for evaluation."""

    error_rate: float = 0.0
    latency_p50_ms: float = 0.0
    latency_p95_ms: float = 0.0
    latency_p99_ms: float = 0.0
    throughput_rps: float = 0.0
    availability: float = 100.0
    cpu_usage: float = 0.0
    memory_usage: float = 0.0
    custom_metrics: Dict[str, float] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, float]:
        """Convert to dictionary for evaluation."""
        d = {
            "error_rate": self.error_rate,
            "latency_p50_ms": self.latency_p50_ms,
            "latency_p95_ms": self.latency_p95_ms,
            "latency_p99_ms": self.latency_p99_ms,
            "throughput_rps": self.throughput_rps,
            "availability": self.availability,
            "cpu_usage": self.cpu_usage,
            "memory_usage": self.memory_usage,
        }
        d.update(self.custom_metrics)
        return d


@dataclass(frozen=True)
class RiskPrediction:
    """ML-based risk prediction for deployment."""

    failure_probability: float  # 0.0 to 1.0
    risk_level: RiskLevel
    confidence: float  # 0.0 to 1.0
    key_factors: List[str] = field(default_factory=list)
    recommended_action: str = "continue"
    prediction_timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    @property
    def is_high_risk(self) -> bool:
        return self.risk_level in (RiskLevel.HIGH, RiskLevel.CRITICAL)


@dataclass(frozen=True)
class Release:
    """Release metadata."""

    release_id: str
    version: str
    commit_hash: str
    status: ReleaseStatus
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    artifacts: List[str] = field(default_factory=list)
    changelog: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    canary_id: Optional[str] = None
    rollback_version: Optional[str] = None


@dataclass(frozen=True)
class VerificationCheck:
    """Single verification check."""

    check_id: str
    name: str
    status: str  # pending, running, passed, failed, skipped
    message: str = ""
    duration_ms: int = 0
    critical: bool = False


@dataclass(frozen=True)
class VerificationResult:
    """Complete verification result."""

    release_id: str
    overall_status: str  # passed, failed
    checks: List[VerificationCheck]
    duration_seconds: float
    failed_critical: int = 0
    passed_count: int = 0
    failed_count: int = 0


@dataclass(frozen=True)
class DeploymentPattern:
    """Identified deployment pattern."""

    pattern_id: str
    name: str
    description: str
    frequency: int
    success_rate: float
    avg_duration_minutes: float
    common_issues: List[str]
    risk_factors: List[str]


@dataclass(frozen=True)
class ReleaseRiskAssessment:
    """Comprehensive risk assessment for a release."""

    release_id: str
    overall_risk: RiskLevel
    failure_probability: float
    confidence: float
    risk_factors: List[str]
    mitigations: List[str]
    comparable_releases: List[str]
    assessment_timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass(frozen=True)
class DeploymentAnalytics:
    """Deployment analytics and insights."""

    total_deployments: int
    successful_deployments: int
    failed_deployments: int
    rolled_back_deployments: int
    avg_deployment_duration_minutes: float
    avg_canary_duration_minutes: float
    common_failure_patterns: List[str]
    success_rate_by_day: Dict[str, float]
    success_rate_by_version_type: Dict[str, float]
    risk_trend: List[Dict[str, Any]]


@dataclass(frozen=True)
class DeploymentPipelineConfig:
    """Configuration for the full deployment pipeline."""

    # Release config
    release_version: str
    commit_hash: str
    changelog: List[str]
    metadata: Optional[Dict[str, Any]] = None

    # Canary config
    canary_config: Optional[CanaryConfig] = None
    enable_canary: bool = True

    # Verification config
    enable_verification: bool = True

    # Rollback config
    auto_rollback: bool = True

    # Intelligence config
    enable_risk_prediction: bool = True
    enable_intelligence: bool = True


@dataclass(frozen=True)
class DeploymentPipelineResult:
    """Result of the full deployment pipeline."""

    release_id: str
    pipeline_status: str  # pending, in_progress, completed, failed, rolled_back
    release: Release
    canary_state: Optional[CanaryState] = None
    verification_result: Optional[VerificationResult] = None
    rollback_result: Optional["RollbackResult"] = None
    risk_assessment: Optional[ReleaseRiskAssessment] = None
    errors: List[str] = field(default_factory=list)
    duration_seconds: float = 0.0


# =============================================================================
# Type Aliases
# =============================================================================

CanaryEvaluationCallback = Tuple[str, str, Optional[float]]  # (action, reason, next_percentage)
MetricsCollector = Any  # Protocol for metrics collection
RiskPredictorProtocol = Any  # Protocol for ML risk predictor