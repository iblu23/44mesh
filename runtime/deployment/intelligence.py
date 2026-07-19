"""
runtime/deployment/intelligence.py
Release Intelligence - Deployment pattern analysis and ML risk prediction.

System 19: Deployment Intelligence
"""

from __future__ import annotations

import json
import random
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from runtime.interfaces import Result
from runtime.deployment.types import (
    CanaryConfig,
    DeploymentMetrics,
    Release,
    ReleaseStatus,
    RiskLevel,
    RiskPrediction,
    SystemId,
    Cluster,
)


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
    assessment_timestamp: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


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


class RiskPredictor:
    """
    ML-based Risk Predictor for deployments.

    Uses historical deployment data to predict failure probability
    and assess risk for new deployments.
    """

    def __init__(self) -> None:
        self._model_version = "1.0.0"
        self._feature_names = [
            "error_rate_pre_deploy",
            "latency_p95_pre_deploy",
            "deployment_size_files",
            "deployment_size_lines",
            "time_since_last_deploy_hours",
            "author_experience_score",
            "test_coverage",
            "critical_path_changes",
            "database_migration",
            "config_changes",
            "dependency_updates",
            "canary_enabled",
            "traffic_step_1_pct",
        ]
        self._training_data: List[Dict[str, Any]] = []
        self._model_cache: Dict[str, RiskPrediction] = {}

    async def predict(
        self,
        release_id: str,
        features: Dict[str, Any],
    ) -> Result[RiskPrediction, Exception]:
        """Predict deployment risk based on features."""
        try:
            # Check cache
            cache_key = self._generate_cache_key(release_id, features)
            if cache_key in self._model_cache:
                return Result.ok(self._model_cache[cache_key])

            # Extract features
            feature_vector = self._extract_features(features)

            # Run prediction
            prediction = self._run_prediction(feature_vector)

            # Cache result
            self._model_cache[cache_key] = prediction

            return Result.ok(prediction)

        except Exception as e:
            return Result.err(e)

    def _extract_features(self, features: Dict[str, Any]) -> List[float]:
        """Extract feature vector from feature dictionary."""
        vector = []
        for name in self._feature_names:
            value = features.get(name, 0.0)
            if isinstance(value, bool):
                value = 1.0 if value else 0.0
            vector.append(float(value))
        return vector

    def _run_prediction(self, features: List[float]) -> RiskPrediction:
        """Run risk prediction using heuristic model (placeholder for ML model)."""
        # Feature weights (learned from training data in production)
        weights = [
            0.25,  # error_rate_pre_deploy
            0.15,  # latency_p95_pre_deploy
            0.10,  # deployment_size_files
            0.05,  # deployment_size_lines
            0.10,  # time_since_last_deploy_hours
            0.08,  # author_experience_score
            0.07,  # test_coverage
            0.05,  # critical_path_changes
            0.05,  # database_migration
            0.03,  # config_changes
            0.03,  # dependency_updates
            -0.05, # canary_enabled (reduces risk)
            -0.03, # traffic_step_1_pct (smaller = lower risk)
        ]

        # Compute weighted score
        score = sum(f * w for f, w in zip(features, weights))

        # Convert to probability using sigmoid
        failure_prob = 1.0 / (1.0 + pow(2.718, -score))
        failure_prob = max(0.0, min(1.0, failure_prob))

        # Determine risk level
        if failure_prob > 0.7:
            risk_level = RiskLevel.CRITICAL
        elif failure_prob > 0.4:
            risk_level = RiskLevel.HIGH
        elif failure_prob > 0.2:
            risk_level = RiskLevel.MEDIUM
        else:
            risk_level = RiskLevel.LOW

        # Key factors
        key_factors = []
        if features[0] > 0.5:
            key_factors.append("Elevated pre-deployment error rate")
        if features[2] > 50:
            key_factors.append("Large deployment size")
        if features[4] < 1:
            key_factors.append("Rapid successive deployments")
        if features[6] < 0.7:
            key_factors.append("Low test coverage")
        if features[7] > 0:
            key_factors.append("Critical path changes detected")
        if features[8] > 0:
            key_factors.append("Database migration included")
        if features[11] > 0:
            key_factors.append("Canary deployment reduces risk")

        # Recommended action
        if failure_prob > 0.7:
            recommended = "cancel_or_require_manual_approval"
        elif failure_prob > 0.4:
            recommended = "enable_canary_with_extended_monitoring"
        elif failure_prob > 0.2:
            recommended = "proceed_with_standard_monitoring"
        else:
            recommended = "proceed"

        return RiskPrediction(
            failure_probability=failure_prob,
            risk_level=risk_level,
            confidence=0.85 + random.uniform(-0.1, 0.1),
            key_factors=key_factors,
            recommended_action=recommended,
        )

    def _generate_cache_key(
        self, release_id: str, features: Dict[str, Any]
    ) -> str:
        """Generate cache key for prediction."""
        import hashlib
        data = json.dumps(features, sort_keys=True, default=str)
        return f"{release_id}:{hashlib.md5(data.encode()).hexdigest()[:8]}"

    def add_training_data(
        self,
        features: Dict[str, Any],
        actual_outcome: bool,
    ) -> None:
        """Add training data for model improvement."""
        self._training_data.append({
            "features": features,
            "outcome": actual_outcome,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })

    def get_training_stats(self) -> Dict[str, Any]:
        """Get training data statistics."""
        if not self._training_data:
            return {"samples": 0}

        failures = sum(1 for d in self._training_data if not d["outcome"])
        return {
            "total_samples": len(self._training_data),
            "failures": failures,
            "success_rate": 1 - (failures / len(self._training_data)),
            "model_version": self._model_version,
        }

    def clear_cache(self) -> None:
        """Clear prediction cache."""
        self._model_cache.clear()


class ReleaseIntelligence:
    """
    Release Intelligence - Deployment pattern analysis and risk scoring.

    Analyzes historical deployment data to:
    - Identify deployment patterns
    - Assess risk for new releases
    - Provide actionable insights
    - Track deployment health trends
    """

    def __init__(self) -> None:
        self._releases: Dict[str, Release] = {}
        self._risk_predictor = RiskPredictor()
        self._patterns: List[DeploymentPattern] = []

    @property
    def risk_predictor(self) -> RiskPredictor:
        return self._risk_predictor

    def record_release(
        self,
        release: Release,
    ) -> Result[bool, Exception]:
        """Record a release for intelligence analysis."""
        try:
            self._releases[release.release_id] = release
            return Result.ok(True)
        except Exception as e:
            return Result.err(e)

    def record_deployment_outcome(
        self,
        release_id: str,
        success: bool,
        metrics: Optional[DeploymentMetrics] = None,
        duration_minutes: Optional[float] = None,
    ) -> Result[bool, Exception]:
        """Record deployment outcome for learning."""
        try:
            release = self._releases.get(release_id)
            if release:
                # Update release status
                if success:
                    updated = Release(
                        **release.__dict__,
                        status=ReleaseStatus.COMPLETED,
                    )
                else:
                    updated = Release(
                        **release.__dict__,
                        status=ReleaseStatus.FAILED,
                    )
                self._releases[release_id] = updated

            # Add to risk predictor training
            if metrics:
                features = self._extract_features_for_training(release_id, metrics)
                self._risk_predictor.add_training_data(features, success)

            return Result.ok(True)
        except Exception as e:
            return Result.err(e)

    async def assess_release_risk(
        self,
        release_id: str,
        canary_config: Optional[CanaryConfig] = None,
    ) -> Result[ReleaseRiskAssessment, Exception]:
        """
        Comprehensive risk assessment for a release.

        Analyzes:
        - Historical patterns
        - Release characteristics
        - ML risk prediction
        - Comparable past releases
        """
        try:
            release = self._releases.get(release_id)
            if not release:
                return Result.err(ValueError(f"Release not found: {release_id}"))

            # Extract features for ML prediction
            features = self._extract_features_for_training(release_id)

            # Add canary config info
            if canary_config:
                features["canary_enabled"] = True
                features["traffic_step_1_pct"] = canary_config.traffic_steps[0]
            else:
                features["canary_enabled"] = False

            # Get ML prediction
            prediction_result = await self._risk_predictor.predict(release_id, features)
            if prediction_result.error:
                return Result.err(prediction_result.error)

            prediction = prediction_result.value

            # Find comparable releases
            comparable = self._find_comparable_releases(release)

            # Determine mitigations
            mitigations = self._generate_mitigations(prediction, features)

            assessment = ReleaseRiskAssessment(
                release_id=release_id,
                overall_risk=prediction.risk_level,
                failure_probability=prediction.failure_probability,
                confidence=prediction.confidence,
                risk_factors=prediction.key_factors,
                mitigations=mitigations,
                comparable_releases=comparable,
            )

            return Result.ok(assessment)

        except Exception as e:
            return Result.err(e)

    def _extract_features_for_training(
        self,
        release_id: str,
        metrics: Optional[DeploymentMetrics] = None,
    ) -> Dict[str, Any]:
        """Extract features for ML training/prediction."""
        release = self._releases.get(release_id)

        features = {
            "error_rate_pre_deploy": 0.0,
            "latency_p95_pre_deploy": 100.0,
            "deployment_size_files": 10,
            "deployment_size_lines": 500,
            "time_since_last_deploy_hours": 24.0,
            "author_experience_score": 0.8,
            "test_coverage": 0.85,
            "critical_path_changes": 0,
            "database_migration": 0,
            "config_changes": 0,
            "dependency_updates": 0,
            "canary_enabled": False,
            "traffic_step_1_pct": 5.0,
        }

        if metrics:
            features["error_rate_pre_deploy"] = metrics.error_rate
            features["latency_p95_pre_deploy"] = metrics.latency_p95_ms

        if release:
            changelog_len = len(release.changelog)
            features["deployment_size_files"] = min(changelog_len * 2, 100)
            features["deployment_size_lines"] = min(changelog_len * 50, 5000)

            meta = release.metadata
            features["database_migration"] = 1 if meta.get("has_migration") else 0
            features["critical_path_changes"] = meta.get("critical_path_changes", 0)
            features["config_changes"] = meta.get("config_changes", 0)
            features["dependency_updates"] = meta.get("dependency_updates", 0)

        return features

    def _find_comparable_releases(
        self, release: Release, limit: int = 5
    ) -> List[str]:
        """Find historically similar releases."""
        comparable = []

        for rid, r in self._releases.items():
            if rid == release.release_id:
                continue

            if self._similar_version_type(r.version, release.version):
                comparable.append(rid)

        return comparable[:limit]

    def _similar_version_type(self, v1: str, v2: str) -> bool:
        """Check if versions are same type (major/minor/patch)."""
        try:
            parts1 = [int(p) for p in v1.split(".")]
            parts2 = [int(p) for p in v2.split(".")]
            return len(parts1) == len(parts2)
        except (ValueError, AttributeError):
            return False

    def _generate_mitigations(
        self, prediction: RiskPrediction, features: Dict[str, Any]
    ) -> List[str]:
        """Generate recommended mitigations based on risk factors."""
        mitigations = []

        if prediction.failure_probability > 0.4:
            mitigations.append("Deploy with canary (5% -> 10% -> 25% -> 50% -> 100%)")
            mitigations.append("Extend canary evaluation window to 30 minutes per step")

        if features.get("critical_path_changes", 0) > 0:
            mitigations.append("Run extended smoke tests on critical paths")

        if features.get("database_migration", 0) > 0:
            mitigations.append("Ensure migration is reversible with tested rollback")
            mitigations.append("Run migration in staging with production-like data volume")

        if features.get("test_coverage", 1.0) < 0.7:
            mitigations.append("Require additional integration tests before deployment")

        if features.get("time_since_last_deploy_hours", 24) < 1:
            mitigations.append("Consider batching changes to reduce deployment frequency")

        if not features.get("canary_enabled", False):
            mitigations.append("Enable canary deployment for risk mitigation")

        if not mitigations:
            mitigations.append("Standard monitoring sufficient")

        return mitigations

    def get_deployment_analytics(
        self,
        days: int = 30,
    ) -> Result[DeploymentAnalytics, Exception]:
        """Get deployment analytics for the specified period."""
        try:
            cutoff = datetime.now(timezone.utc) - timedelta(days=days)

            recent_releases = [
                r for r in self._releases.values()
                if r.created_at >= cutoff
            ]

            if not recent_releases:
                return Result.ok(DeploymentAnalytics(
                    total_deployments=0,
                    successful_deployments=0,
                    failed_deployments=0,
                    rolled_back_deployments=0,
                    avg_deployment_duration_minutes=0.0,
                    avg_canary_duration_minutes=0.0,
                    common_failure_patterns=[],
                    success_rate_by_day={},
                    success_rate_by_version_type={},
                    risk_trend=[],
                ))

            total = len(recent_releases)
            successful = sum(1 for r in recent_releases if r.status == ReleaseStatus.COMPLETED)
            failed = sum(1 for r in recent_releases if r.status == ReleaseStatus.FAILED)
            rolled_back = sum(1 for r in recent_releases if r.status == ReleaseStatus.ROLLED_BACK)

            # Calculate trends
            success_by_day: Dict[str, List[int]] = {}
            for r in recent_releases:
                day = r.created_at.strftime("%Y-%m-%d")
                if day not in success_by_day:
                    success_by_day[day] = []
                success_by_day[day].append(1 if r.status == ReleaseStatus.COMPLETED else 0)

            success_by_day = {
                day: sum(vals) / len(vals) for day, vals in success_by_day.items()
            }

            # Version type analysis
            success_by_type: Dict[str, List[int]] = {}
            for r in recent_releases:
                vtype = self._classify_version(r.version)
                if vtype not in success_by_type:
                    success_by_type[vtype] = []
                success_by_type[vtype].append(1 if r.status == ReleaseStatus.COMPLETED else 0)

            success_by_type = {
                vtype: sum(vals) / len(vals) for vtype, vals in success_by_type.items()
            }

            # Risk trend
            risk_trend = self._calculate_risk_trend(recent_releases)

            analytics = DeploymentAnalytics(
                total_deployments=total,
                successful_deployments=successful,
                failed_deployments=failed,
                rolled_back_deployments=rolled_back,
                avg_deployment_duration_minutes=30.0,
                avg_canary_duration_minutes=45.0,
                common_failure_patterns=self._identify_failure_patterns(recent_releases),
                success_rate_by_day=success_by_day,
                success_rate_by_version_type=success_by_type,
                risk_trend=risk_trend,
            )

            return Result.ok(analytics)

        except Exception as e:
            return Result.err(e)

    def _classify_version(self, version: str) -> str:
        """Classify version type."""
        try:
            parts = [int(p) for p in version.split(".")]
            if len(parts) >= 3:
                if parts[2] == 0 and parts[1] == 0:
                    return "major"
                elif parts[2] == 0:
                    return "minor"
                return "patch"
            return "unknown"
        except (ValueError, AttributeError):
            return "unknown"

    def _calculate_risk_trend(
        self, releases: List[Release]
    ) -> List[Dict[str, Any]]:
        """Calculate risk trend over time."""
        # Sort by date
        sorted_releases = sorted(releases, key=lambda r: r.created_at)

        trend = []
        for r in sorted_releases[-20:]:  # Last 20 releases
            # Use metadata or default risk
            risk_meta = r.metadata.get("risk_level", "low")
            risk_map = {"low": 0.1, "medium": 0.3, "high": 0.6, "critical": 0.9}
            risk_score = risk_map.get(risk_meta, 0.1)

            trend.append({
                "date": r.created_at.isoformat(),
                "release_id": r.release_id,
                "risk_score": risk_score,
                "status": r.status.value,
            })

        return trend

    def _identify_failure_patterns(
        self, releases: List[Release]
    ) -> List[str]:
        """Identify common failure patterns."""
        failed = [r for r in releases if r.status in (ReleaseStatus.FAILED, ReleaseStatus.ROLLED_BACK)]

        if not failed:
            return ["No recent failures"]

        patterns = []
        # Check for common metadata in failures
        migration_failures = sum(1 for r in failed if r.metadata.get("has_migration"))
        if migration_failures > len(failed) * 0.3:
            patterns.append("Database migration failures")

        critical_path_failures = sum(1 for r in failed if r.metadata.get("critical_path_changes", 0) > 0)
        if critical_path_failures > len(failed) * 0.3:
            patterns.append("Critical path regression")

        low_coverage_failures = sum(1 for r in failed if r.metadata.get("test_coverage", 1.0) < 0.7)
        if low_coverage_failures > len(failed) * 0.3:
            patterns.append("Low test coverage deployments")

        return patterns or ["No clear pattern identified"]


class DeploymentIntelligence:
    """
    Main orchestrator for System 19: Deployment & Release Intelligence.

    Integrates:
    - ReleaseManager: Release orchestration
    - CanaryDeployer: Progressive delivery
    - RollbackManager: Automated rollback
    - DeploymentVerifier: Post-deployment verification
    - ReleaseIntelligence: Pattern analysis and risk scoring
    - RiskPredictor: ML-based failure prediction
    """

    def __init__(
        self,
        release_manager: Optional["ReleaseManager"] = None,
        canary_deployer: Optional["CanaryDeployer"] = None,
        rollback_manager: Optional["RollbackManager"] = None,
        verifier: Optional["DeploymentVerifier"] = None,
        intelligence: Optional[ReleaseIntelligence] = None,
    ) -> None:
        from runtime.deployment.release import ReleaseManager
        from runtime.deployment.canary import CanaryDeployer
        from runtime.deployment.rollback import RollbackManager
        from runtime.deployment.verification import DeploymentVerifier

        self.release = release_manager or ReleaseManager()
        self.canary = canary_deployer or CanaryDeployer()
        self.rollback = rollback_manager or RollbackManager()
        self.verifier = verifier or DeploymentVerifier()
        self.intelligence = intelligence or ReleaseIntelligence()

        # Cross-reference
        self.intelligence._releases = self.release._releases

    @property
    def system_id(self) -> SystemId:
        return SystemId.DEPLOYMENT_RELEASE_INTELLIGENCE_SYSTEM

    @property
    def cluster(self) -> Cluster:
        return Cluster.INFRASTRUCTURE