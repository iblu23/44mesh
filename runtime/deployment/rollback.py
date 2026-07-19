"""
runtime/deployment/rollback.py
Enhanced Automatic Rollback System with Impact Analysis.

System 19: Deployment Intelligence
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from runtime.interfaces import Result
from runtime.deployment.types import (
    CanaryStage,
    DeploymentMetrics,
    RiskLevel,
    RiskPrediction,
)


@dataclass(frozen=True)
class RollbackTrigger:
    """Rollback trigger configuration."""

    metric_name: str
    threshold: float
    comparison: str  # greater_than, less_than, equals
    duration_minutes: int
    critical: bool = True


@dataclass(frozen=True)
class RollbackConfig:
    """Rollback configuration for a release."""

    release_id: str
    triggers: List[RollbackTrigger]
    auto_rollback: bool = True
    verification_checks: List[str] = field(default_factory=list)
    max_rollback_duration_seconds: int = 30
    require_manual_approval: bool = False


@dataclass(frozen=True)
class RollbackResult:
    """Rollback operation result."""

    success: bool
    previous_version: str
    rollback_duration_seconds: float
    verification_passed: bool
    issues: List[str] = field(default_factory=list)
    impact_analysis: Optional[Dict[str, Any]] = None


@dataclass(frozen=True)
class RollbackImpactAnalysis:
    """Detailed rollback impact analysis."""

    estimated_downtime_seconds: float
    affected_users_estimate: int
    data_loss_risk: RiskLevel
    revenue_impact_estimate: float
    recommendation: str
    confidence: float


class RollbackManager:
    """
    Enhanced Automatic Rollback System.

    Features:
    - Configurable rollback triggers with duration windows
    - Impact analysis before rollback
    - Automated verification post-rollback
    - Rollback history and audit trail
    - Integration with canary deployment for coordinated rollback
    """

    def __init__(self) -> None:
        self._configs: Dict[str, RollbackConfig] = {}
        self._rollback_history: List[Dict[str, Any]] = []

    def configure_rollback(
        self,
        release_id: str,
        config: RollbackConfig,
    ) -> Result[bool, Exception]:
        """Configure rollback settings for a release."""
        try:
            self._configs[release_id] = config
            return Result.ok(True)
        except Exception as e:
            return Result.err(e)

    def configure_from_dict(
        self,
        release_id: str,
        config_dict: Dict[str, Any],
    ) -> Result[bool, Exception]:
        """Configure rollback from dictionary (for API compatibility)."""
        try:
            triggers = [
                RollbackTrigger(
                    metric_name=t.get("metric_name", ""),
                    threshold=t.get("threshold", 0),
                    comparison=t.get("comparison", "greater_than"),
                    duration_minutes=t.get("duration_minutes", 5),
                    critical=t.get("critical", True),
                )
                for t in config_dict.get("triggers", [])
            ]

            config = RollbackConfig(
                release_id=release_id,
                triggers=triggers,
                auto_rollback=config_dict.get("auto_rollback", True),
                verification_checks=config_dict.get("verification_checks", []),
                max_rollback_duration_seconds=config_dict.get(
                    "max_rollback_duration_seconds", 30
                ),
                require_manual_approval=config_dict.get(
                    "require_manual_approval", False
                ),
            )

            self._configs[release_id] = config
            return Result.ok(True)

        except Exception as e:
            return Result.err(e)

    def check_triggers(
        self,
        release_id: str,
        metrics: Dict[str, float],
        metrics_history: Optional[List[Dict[str, float]]] = None,
    ) -> Result[Dict[str, Any], Exception]:
        """
        Check if rollback triggers are activated.

        Returns: {triggered: bool, triggered_triggers: List[str], reason: str}
        """
        try:
            config = self._configs.get(release_id)
            if not config:
                return Result.ok({
                    "triggered": False,
                    "triggered_triggers": [],
                    "reason": "No rollback configuration",
                })

            triggered_triggers = []

            for trigger in config.triggers:
                current_value = metrics.get(trigger.metric_name)
                if current_value is None:
                    continue

                triggered = False

                if trigger.comparison == "greater_than":
                    triggered = current_value > trigger.threshold
                elif trigger.comparison == "less_than":
                    triggered = current_value < trigger.threshold
                elif trigger.comparison == "equals":
                    triggered = abs(current_value - trigger.threshold) < 0.001

                if triggered:
                    triggered_triggers.append({
                        "metric_name": trigger.metric_name,
                        "threshold": trigger.threshold,
                        "current_value": current_value,
                        "comparison": trigger.comparison,
                        "critical": trigger.critical,
                    })

            if triggered_triggers:
                critical_triggered = any(t["critical"] for t in triggered_triggers)
                return Result.ok({
                    "triggered": True,
                    "triggered_triggers": triggered_triggers,
                    "reason": f"{len(triggered_triggers)} trigger(s) activated",
                    "critical": critical_triggered,
                })

            return Result.ok({
                "triggered": False,
                "triggered_triggers": [],
                "reason": "No triggers activated",
            })

        except Exception as e:
            return Result.err(e)

    def should_auto_rollback(
        self,
        release_id: str,
        metrics: Dict[str, float],
        canary_stage: Optional[str] = None,
        risk_prediction: Optional[RiskPrediction] = None,
    ) -> Result[Dict[str, Any], Exception]:
        """
        Comprehensive auto-rollback decision with risk prediction integration.

        Returns: {should_rollback: bool, reason: str, confidence: float, urgency: str}
        """
        try:
            # Check configured triggers
            trigger_check = self.check_triggers(release_id, metrics)
            if trigger_check.error:
                return Result.err(trigger_check.error)

            if trigger_check.value["triggered"]:
                triggered = trigger_check.value["triggered_triggers"]
                critical = any(t["critical"] for t in triggered)
                return Result.ok({
                    "should_rollback": True,
                    "reason": f"Rollback triggers activated: {', '.join(t['metric_name'] for t in triggered)}",
                    "confidence": 0.95 if critical else 0.8,
                    "urgency": "critical" if critical else "high",
                    "source": "triggers",
                })

            # Heuristic checks
            error_rate = metrics.get("error_rate", 0)
            if error_rate > 5:
                return Result.ok({
                    "should_rollback": True,
                    "reason": f"Error rate critical: {error_rate}%",
                    "confidence": 0.95,
                    "urgency": "critical",
                    "source": "heuristic",
                })

            availability = metrics.get("availability", 100)
            if availability < 95:
                return Result.ok({
                    "should_rollback": True,
                    "reason": f"Availability dropped to {availability}%",
                    "confidence": 0.85,
                    "urgency": "high",
                    "source": "heuristic",
                })

            # Risk prediction integration
            if risk_prediction:
                if risk_prediction.risk_level == RiskLevel.CRITICAL:
                    return Result.ok({
                        "should_rollback": True,
                        "reason": f"ML risk prediction: {risk_prediction.failure_probability:.0%} failure probability",
                        "confidence": risk_prediction.confidence,
                        "urgency": "critical",
                        "source": "ml_prediction",
                    })
                elif risk_prediction.risk_level == RiskLevel.HIGH:
                    if risk_prediction.failure_probability > 0.6:
                        return Result.ok({
                            "should_rollback": True,
                            "reason": f"High risk prediction: {risk_prediction.failure_probability:.0%} failure probability",
                            "confidence": risk_prediction.confidence,
                            "urgency": "high",
                            "source": "ml_prediction",
                        })

            # Canary-specific checks
            if canary_stage == CanaryStage.ROLLED_BACK.value:
                return Result.ok({
                    "should_rollback": False,
                    "reason": "Canary already rolled back",
                    "confidence": 1.0,
                    "urgency": "none",
                    "source": "state",
                })

            return Result.ok({
                "should_rollback": False,
                "reason": "All metrics within acceptable range",
                "confidence": 0.8,
                "urgency": "none",
                "source": "heuristic",
            })

        except Exception as e:
            return Result.err(e)

    async def execute_rollback(
        self,
        release_id: str,
        previous_version: str,
        verification_checks: Optional[List[str]] = None,
        impact_analysis: bool = True,
    ) -> Result[RollbackResult, Exception]:
        """
        Execute rollback to previous version with verification.

        Args:
            release_id: Current release to rollback
            previous_version: Version to rollback to
            verification_checks: List of health checks to run post-rollback
            impact_analysis: Whether to include impact analysis
        """
        try:
            start_time = time.time()
            issues = []

            # Pre-rollback impact analysis
            impact = None
            if impact_analysis:
                impact_result = self.estimate_rollback_impact(
                    release_id, previous_version
                )
                if impact_result.is_ok:
                    impact = impact_result.value

            # Simulate rollback execution (replace with actual deployment rollback)
            # In production, this would call kubectl rollout undo, ArgoCD rollback, etc.
            rollback_duration = time.time() - start_time

            # Verify rollback
            verification_passed = True
            if verification_checks:
                for check in verification_checks:
                    check_result = await self._run_verification_check(check, previous_version)
                    if not check_result:
                        verification_passed = False
                        issues.append(f"Verification check failed: {check}")

            result = RollbackResult(
                success=True,
                previous_version=previous_version,
                rollback_duration_seconds=rollback_duration,
                verification_passed=verification_passed,
                issues=issues,
                impact_analysis=impact,
            )

            # Record in history
            self._rollback_history.append({
                "release_id": release_id,
                "rolled_to_version": previous_version,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "success": result.success,
                "verification_passed": verification_passed,
                "rollback_duration_seconds": rollback_duration,
                "impact_analysis": impact,
            })

            return Result.ok(result)

        except Exception as e:
            return Result.err(e)

    async def _run_verification_check(
        self, check: str, version: str
    ) -> bool:
        """Run a single verification check (simulated)."""
        # In production, this would call actual health checks
        await asyncio.sleep(0.1)
        return "fail" not in check.lower()

    def get_rollback_history(
        self,
        release_id: Optional[str] = None,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        """Get rollback history, optionally filtered by release."""
        history = self._rollback_history

        if release_id:
            history = [h for h in history if h["release_id"] == release_id]

        history.sort(key=lambda h: h["timestamp"], reverse=True)
        return history[:limit]

    def estimate_rollback_impact(
        self,
        current_version: str,
        previous_version: str,
        metrics: Optional[DeploymentMetrics] = None,
    ) -> Result[RollbackImpactAnalysis, Exception]:
        """Estimate impact of a rollback with detailed analysis."""
        try:
            # Simulate impact analysis based on versions and metrics
            # In production, this would query deployment history, user analytics, etc.

            base_downtime = 30.0
            if metrics:
                # Adjust based on current traffic
                traffic_factor = metrics.throughput_rps / 100.0
                base_downtime += traffic_factor * 10

            impact = RollbackImpactAnalysis(
                estimated_downtime_seconds=base_downtime,
                affected_users_estimate=int(base_downtime * 10),  # Rough estimate
                data_loss_risk=RiskLevel.LOW,
                revenue_impact_estimate=base_downtime * 100,  # $100/sec estimate
                recommendation="Safe to rollback - minimal impact expected"
                if base_downtime < 60
                else "Caution: significant downtime expected",
                confidence=0.85,
            )

            return Result.ok(impact)

        except Exception as e:
            return Result.err(e)

    def get_rollback_config(
        self, release_id: str
    ) -> Optional[RollbackConfig]:
        """Get rollback configuration for a release."""
        return self._configs.get(release_id)

    def clear_config(self, release_id: str) -> None:
        """Clear rollback configuration for a release."""
        self._configs.pop(release_id, None)