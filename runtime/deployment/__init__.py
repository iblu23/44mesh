"""System 19: Deployment Intelligence.

Enhanced deployment system with:
- Progressive delivery pipeline with traffic steps
- ML-based risk prediction
- Automated rollback with impact analysis
- Post-deployment verification
- Release intelligence and pattern analysis
"""

from runtime.deployment.release import ReleaseManager, Release, ReleaseStatus
from runtime.deployment.canary import CanaryDeployer, CanaryConfig, CanaryState, CanaryStage
from runtime.deployment.rollback import RollbackManager, RollbackConfig, RollbackResult
from runtime.deployment.verification import DeploymentVerifier
from runtime.deployment.intelligence import (
    ReleaseIntelligence,
    RiskPredictor,
    DeploymentIntelligence,
    ReleaseRiskAssessment,
    DeploymentAnalytics,
    DeploymentPattern,
)
from runtime.deployment.updater import Updater
from runtime.deployment.types import (
    CanaryConfig as TypesCanaryConfig,
    CanaryState as TypesCanaryState,
    CanaryStage,
    DeploymentMetrics,
    MetricGate,
    RiskPrediction,
    RiskLevel,
    VerificationCheck,
    VerificationResult,
    VerificationStage,
    Release,
    ReleaseStatus as TypesReleaseStatus,
)

__all__ = [
    # Core types
    "CanaryConfig",
    "CanaryState",
    "CanaryStage",
    "DeploymentMetrics",
    "MetricGate",
    "RiskPrediction",
    "RiskLevel",
    "VerificationCheck",
    "VerificationResult",
    "VerificationStage",
    "Release",
    "ReleaseStatus",
    # Core components
    "ReleaseManager",
    "CanaryDeployer",
    "RollbackManager",
    "RollbackConfig",
    "RollbackResult",
    "DeploymentVerifier",
    # Intelligence
    "ReleaseIntelligence",
    "RiskPredictor",
    "DeploymentIntelligence",
    "ReleaseRiskAssessment",
    "DeploymentAnalytics",
    "DeploymentPattern",
    # HacxGPT — Auto-Update (System 19)
    "Updater",
]