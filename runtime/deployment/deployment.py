"""
runtime/deployment/deployment.py
Main Deployment Intelligence Orchestrator - System 19.

Integrates all deployment intelligence components:
- Release Management
- Canary Deployment (Progressive Delivery)
- Automated Rollback
- Post-Deployment Verification
- Release Intelligence & ML Risk Prediction
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from runtime.interfaces import Result, SystemId, Cluster
from runtime.deployment.types import (
    CanaryConfig,
    CanaryState,
    CanaryStage,
    DeploymentMetrics,
    Release,
    ReleaseStatus,
    RiskLevel,
    RiskPrediction,
    VerificationResult,
    VerificationStage,
)
from runtime.deployment.release import ReleaseManager
from runtime.deployment.canary import CanaryDeployer
from runtime.deployment.rollback import RollbackManager, RollbackConfig, RollbackResult
from runtime.deployment.verification import DeploymentVerifier, VerificationConfig
from runtime.deployment.intelligence import ReleaseIntelligence, RiskPredictor, ReleaseRiskAssessment


@dataclass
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
    verification_config: Optional[VerificationConfig] = None
    enable_verification: bool = True

    # Rollback config
    rollback_config: Optional[RollbackConfig] = None
    auto_rollback: bool = True

    # Intelligence config
    enable_risk_prediction: bool = True
    enable_intelligence: bool = True


@dataclass
class DeploymentPipelineResult:
    """Result of the full deployment pipeline."""

    release_id: str
    pipeline_status: str  # pending, in_progress, completed, failed, rolled_back
    release: Release
    canary_state: Optional[CanaryState] = None
    verification_result: Optional[VerificationResult] = None
    rollback_result: Optional[RollbackResult] = None
    risk_assessment: Optional["ReleaseRiskAssessment"] = None
    started_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None
    duration_seconds: float = 0.0
    errors: List[str] = field(default_factory=list)


class DeploymentIntelligenceOrchestrator:
    """
    Main orchestrator for System 19: Deployment & Release Intelligence.

    Coordinates the full deployment pipeline:
    1. Release creation and tracking
    2. Pre-deployment verification
    3. Canary deployment with progressive delivery
    4. Continuous evaluation with ML risk prediction
    5. Post-deployment verification
    6. Automated rollback if needed
    7. Intelligence recording for future predictions
    """

    def __init__(
        self,
        release_manager: Optional[ReleaseManager] = None,
        canary_deployer: Optional[CanaryDeployer] = None,
        rollback_manager: Optional[RollbackManager] = None,
        verifier: Optional[DeploymentVerifier] = None,
        release_intelligence: Optional[ReleaseIntelligence] = None,
        risk_predictor: Optional[RiskPredictor] = None,
    ) -> None:
        self.release_manager = release_manager or ReleaseManager()
        self.canary_deployer = canary_deployer or CanaryDeployer()
        self.rollback_manager = rollback_manager or RollbackManager()
        self.verifier = verifier or DeploymentVerifier()
        self.release_intelligence = release_intelligence or ReleaseIntelligence()
        self.risk_predictor = risk_predictor or RiskPredictor()

        # Wire risk predictor to canary deployer
        if hasattr(self.canary_deployer, 'set_risk_predictor'):
            self.canary_deployer.set_risk_predictor(self.risk_predictor.predict)

    async def execute_deployment_pipeline(
        self,
        config: DeploymentPipelineConfig,
    ) -> Result[DeploymentPipelineResult, Exception]:
        """
        Execute the full deployment pipeline.

        This is the main entry point for deploying a release with
        full deployment intelligence.
        """
        import time
        start_time = time.time()

        try:
            # 1. Create release
            release_result = self.release_manager.create_release(
                version=config.release_version,
                commit_hash=config.commit_hash,
                changelog=config.changelog,
                metadata=config.metadata,
            )

            if release_result.error:
                return Result.err(release_result.error)

            release = release_result.value
            release_id = release.release_id

            result = DeploymentPipelineResult(
                release_id=release_id,
                pipeline_status="in_progress",
                release=release,
            )

            # 2. Pre-deployment verification
            if config.enable_verification:
                pre_verify_result = await self.verifier.verify_deployment(
                    release_id=release_id,
                    stage=VerificationStage.PRE_DEPLOY,
                )

                if pre_verify_result.error:
                    result.errors.append(f"Pre-deploy verification error: {pre_verify_result.error}")

                proceed_result = self.verifier.should_proceed_with_rollout(pre_verify_result.value)
                if proceed_result.is_ok and not proceed_result.value["proceed"]:
                    result.pipeline_status = "failed"
                    result.errors.append(f"Pre-deployment checks failed: {proceed_result.value['reason']}")
                    result.completed_at = datetime.now(timezone.utc)
                    result.duration_seconds = time.time() - start_time
                    return Result.ok(result)

            # 3. Build phase
            self.release_manager.start_build(release_id)
            self.release_manager.mark_testing(release_id)
            self.release_manager.add_artifact(release_id, f"build/{release_id}.tar.gz")
            self.release_manager.mark_deploying(release_id)

            # 4. Canary deployment (if enabled)
            canary_state = None
            if config.enable_canary:
                canary_cfg = config.canary_config or CanaryConfig()
                canary_result = await self.canary_deployer.start_canary(
                    release_id=release_id,
                    config=canary_cfg,
                )

                if canary_result.error:
                    result.errors.append(f"Canary start failed: {canary_result.error}")
                else:
                    canary_state = canary_result.value
                    result.canary_state = canary_state

                    # Update release with canary info
                    self.release_manager.mark_canary(release_id, canary_state.canary_id)

                    # Wait for canary evaluation if auto-promote
                    if canary_cfg.auto_promote:
                        evaluation_result = await self._run_canary_evaluation(
                            canary_state.canary_id,
                            max_duration_minutes=canary_cfg.max_duration_minutes,
                        )
                        if evaluation_result.is_ok:
                            final_state = evaluation_result.value
                            result.canary_state = final_state

                            if final_state.stage == CanaryStage.ROLLED_BACK:
                                result.pipeline_status = "rolled_back"
                                result.completed_at = datetime.now(timezone.utc)
                                result.duration_seconds = time.time() - start_time
                                return Result.ok(result)
                            elif final_state.stage == CanaryStage.COMPLETED:
                                self.release_manager.mark_progressive_rollout(release_id)
                            elif final_state.stage == CanaryStage.FAILED:
                                result.pipeline_status = "failed"
                                result.errors.append("Canary deployment failed")
                                result.completed_at = datetime.now(timezone.utc)
                                result.duration_seconds = time.time() - start_time
                                return Result.ok(result)

            # 5. Post-deployment verification
            if config.enable_verification:
                verify_result = await self.verifier.verify_deployment(
                    release_id=release_id,
                    stage=VerificationStage.POST_DEPLOY,
                )

                if verify_result.error:
                    result.errors.append(f"Post-deploy verification error: {verify_result.error}")
                else:
                    result.verification_result = verify_result.value

                    proceed_result = self.verifier.should_proceed_with_rollout(verify_result.value)
                    if proceed_result.is_ok and not proceed_result.value["proceed"]:
                        # Trigger rollback
                        if config.auto_rollback:
                            rollback_result = await self._execute_rollback(release_id)
                            if rollback_result.is_ok:
                                result.rollback_result = rollback_result.value
                                result.pipeline_status = "rolled_back"
                            else:
                                result.errors.append(f"Rollback failed: {rollback_result.error}")
                        else:
                            result.pipeline_status = "failed"
                            result.errors.append(f"Verification failed: {proceed_result.value['reason']}")

                        result.completed_at = datetime.now(timezone.utc)
                        result.duration_seconds = time.time() - start_time
                        return Result.ok(result)

            # 6. Complete deployment
            self.release_manager.mark_completed(release_id)
            result.pipeline_status = "completed"
            result.completed_at = datetime.now(timezone.utc)
            result.duration_seconds = time.time() - start_time

            # 7. Record outcome for intelligence
            if config.enable_intelligence:
                await self._record_deployment_outcome(
                    release_id=release_id,
                    success=result.pipeline_status == "completed",
                    canary_state=result.canary_state,
                )

            # 8. Generate risk assessment for future
            if config.enable_risk_prediction:
                risk_assessment = await self.release_intelligence.assess_release_risk(
                    release_id, config.canary_config
                )
                if risk_assessment.is_ok:
                    result.risk_assessment = risk_assessment.value

            return Result.ok(result)

        except Exception as e:
            return Result.err(e)

    async def _run_canary_evaluation(
        self,
        canary_id: str,
        max_duration_minutes: int = 480,
    ) -> Result[CanaryState, Exception]:
        """Run canary evaluation loop until completion or timeout."""
        import asyncio

        start_time = time.time()
        max_duration_seconds = max_duration_minutes * 60

        while True:
            # Check timeout
            if time.time() - start_time > max_duration_seconds:
                canary_state = self.canary_deployer.get_canary(canary_id)
                if canary_state:
                    canary_state.stage = CanaryStage.FAILED
                    canary_state.issues.append("Canary evaluation timeout")
                return Result.err(ValueError("Canary evaluation timeout"))

            # Get current state
            state = self.canary_deployer.get_canary(canary_id)
            if not state:
                return Result.err(ValueError(f"Canary not found: {canary_id}"))

            # Check terminal states
            if state.stage in (
                CanaryStage.COMPLETED,
                CanaryStage.ROLLED_BACK,
                CanaryStage.FAILED,
            ):
                return Result.ok(state)

            # Evaluate
            eval_result = await self.canary_deployer.evaluate_canary(canary_id)
            if eval_result.error:
                # Log error but continue
                pass

            # Wait before next evaluation
            await asyncio.sleep(30)  # 30 second intervals

    async def _execute_rollback(
        self,
        release_id: str,
    ) -> Result[RollbackResult, Exception]:
        """Execute rollback for a release."""
        release = self.release_manager.get_release(release_id)
        if not release:
            return Result.err(ValueError(f"Release not found: {release_id}"))

        # Get previous successful release
        previous = self.release_manager.get_latest_successful()
        if not previous:
            return Result.err(ValueError("No previous successful release to rollback to"))

        # Execute rollback
        rollback_result = self.rollback_manager.execute_rollback(
            release_id=release_id,
            previous_version=previous.version,
        )

        if rollback_result.is_ok:
            # Mark release as rolled back
            self.release_manager.mark_rolled_back(release_id, previous.version)

        return rollback_result

    async def _record_deployment_outcome(
        self,
        release_id: str,
        success: bool,
        canary_state: Optional[CanaryState] = None,
    ) -> None:
        """Record deployment outcome for intelligence learning."""
        self.release_intelligence.record_deployment_outcome(
            release_id=release_id,
            success=success,
        )

        if canary_state:
            self.release_intelligence.record_release(Release(
                release_id=canary_state.release_id,
                version="",  # Not needed
                commit_hash="",
                status=ReleaseStatus.COMPLETED if success else ReleaseStatus.FAILED,
                created_at=canary_state.started_at,
            ))

    async def get_pipeline_status(
        self,
        release_id: str,
    ) -> Result[DeploymentPipelineResult, Exception]:
        """Get current status of a deployment pipeline."""
        release = self.release_manager.get_release(release_id)
        if not release:
            return Result.err(ValueError(f"Release not found: {release_id}"))

        # Build status from release and related components
        result = DeploymentPipelineResult(
            release_id=release_id,
            pipeline_status=self._map_release_status(release.status),
            release=release,
        )

        if release.canary_id:
            canary = self.canary_deployer.get_canary(release.canary_id)
            if canary:
                result.canary_state = canary

        return Result.ok(result)

    def _map_release_status(self, status: ReleaseStatus) -> str:
        """Map release status to pipeline status."""
        mapping = {
            ReleaseStatus.PENDING: "pending",
            ReleaseStatus.BUILDING: "in_progress",
            ReleaseStatus.TESTING: "in_progress",
            ReleaseStatus.DEPLOYING: "in_progress",
            ReleaseStatus.VERIFYING: "in_progress",
            ReleaseStatus.CANARY: "in_progress",
            ReleaseStatus.PROGRESSIVE_ROLLOUT: "in_progress",
            ReleaseStatus.COMPLETED: "completed",
            ReleaseStatus.FAILED: "failed",
            ReleaseStatus.ROLLED_BACK: "rolled_back",
        }
        return mapping.get(status, "unknown")

    @property
    def system_id(self) -> SystemId:
        return SystemId.DEPLOYMENT_RELEASE_INTELLIGENCE_SYSTEM

    @property
    def cluster(self) -> Cluster:
        return Cluster.INFRASTRUCTURE