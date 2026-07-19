"""
runtime/deployment/canary.py
Enhanced Canary Deployment System with Progressive Delivery.

System 19: Deployment Intelligence
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Callable, Awaitable

from runtime.interfaces import Result
from runtime.deployment.types import (
    CanaryConfig,
    CanaryState,
    CanaryStage,
    CanaryEvaluationResult,
    DeploymentMetrics,
    GateStatus,
    MetricGate,
    RiskPrediction,
    RiskLevel,
    SystemId,
    Cluster,
)


class CanaryDeployer:
    """
    Enhanced Canary Deployment System for Progressive Delivery.

    Features:
    - Configurable traffic steps (e.g., [5, 10, 25, 50, 100])
    - Metric gates with custom thresholds and warning levels
    - ML-based risk prediction integration
    - Automatic promotion with configurable policies
    - Comprehensive evaluation with rollback triggers
    """

    def __init__(
        self,
        risk_predictor: Optional[Callable[[str, Dict[str, Any]], Awaitable[Result[RiskPrediction, Exception]]]] = None,
        metrics_collector: Optional[Callable[[str, int], Awaitable[Result[DeploymentMetrics, Exception]]]] = None,
        traffic_splitter: Optional[Callable[[str, float], Awaitable[Result[bool, Exception]]]] = None,
    ) -> None:
        """
        Initialize CanaryDeployer.

        Args:
            risk_predictor: Async function to predict deployment risk
            metrics_collector: Async function to collect deployment metrics
            traffic_splitter: Async function to update traffic split (percentage to canary)
        """
        self._canaries: Dict[str, CanaryState] = {}
        self._risk_predictor = risk_predictor
        self._metrics_collector = metrics_collector
        self._traffic_splitter = traffic_splitter
        self._evaluation_tasks: Dict[str, asyncio.Task] = {}
        self._callbacks: List[Callable[[CanaryState], Awaitable[None]]] = []

    def set_risk_predictor(
        self,
        risk_predictor: Callable[[str, Dict[str, Any]], Awaitable[Result[RiskPrediction, Exception]]],
    ) -> None:
        """Set the risk predictor function."""
        self._risk_predictor = risk_predictor

    def register_state_callback(
        self, callback: Callable[[CanaryState], Awaitable[None]]
    ) -> None:
        """Register a callback for state changes."""
        self._callbacks.append(callback)

    async def start_canary(
        self,
        release_id: str,
        config: Optional[CanaryConfig] = None,
    ) -> Result[CanaryState, Exception]:
        """
        Start a new canary deployment with progressive delivery config.

        Args:
            release_id: Release identifier
            config: Canary configuration (uses defaults if not provided)

        Returns:
            CanaryState with initial configuration
        """
        try:
            cfg = config or CanaryConfig()
            canary_id = f"canary-{release_id}"

            # Initial risk prediction
            risk_prediction = None
            if self._risk_predictor:
                features = {
                    "release_id": release_id,
                    "canary_enabled": True,
                    "traffic_step_1_pct": cfg.traffic_steps[0],
                }
                risk_result = await self._risk_predictor(release_id, features)
                if risk_result.is_ok:
                    risk_prediction = risk_result.value

            state = CanaryState(
                canary_id=canary_id,
                release_id=release_id,
                config=cfg,
                current_percentage=cfg.traffic_steps[0],
                stage=CanaryStage.INIT,
                risk_prediction=risk_prediction,
            )

            self._canaries[canary_id] = state

            # Apply initial traffic split
            if self._traffic_splitter:
                await self._traffic_splitter(canary_id, cfg.traffic_steps[0])

            # Start evaluation loop if auto-promote enabled
            if cfg.auto_promote:
                task = asyncio.create_task(self._evaluation_loop(canary_id))
                self._evaluation_tasks[canary_id] = task

            # Notify callbacks
            await self._notify_callbacks(state)

            return Result.ok(state)

        except Exception as e:
            return Result.err(e)

    async def evaluate_canary(
        self,
        canary_id: str,
        metrics: Optional[DeploymentMetrics] = None,
    ) -> Result[CanaryEvaluationResult, Exception]:
        """
        Evaluate canary metrics and recommend action.

        Integrates:
        - Metric gate evaluation
        - Risk prediction
        - Auto-promotion logic
        """
        try:
            state = self._canaries.get(canary_id)
            if not state:
                return Result.err(ValueError(f"Canary not found: {canary_id}"))

            # Collect metrics if not provided
            if metrics is None and self._metrics_collector:
                metrics_result = await self._metrics_collector(
                    canary_id, state.config.evaluation_window_minutes
                )
                if metrics_result.is_ok:
                    metrics = metrics_result.value
                else:
                    return Result.err(metrics_result.error)

            if metrics is None:
                return Result.err(ValueError("No metrics available for evaluation"))

            # Store metrics in history
            metrics_dict = metrics.to_dict()
            metrics_dict["timestamp"] = datetime.now(timezone.utc).isoformat()
            metrics_dict["percentage"] = state.current_percentage
            state.metrics_history.append(metrics_dict)

            # Evaluate metric gates
            gate_results = []
            all_passed = True
            any_failed = False
            any_warning = False

            for gate in state.config.metric_gates:
                value = metrics_dict.get(gate.metric_name, 0)
                status = gate.evaluate(value)

                gate_result = {
                    "gate_name": gate.name,
                    "metric_name": gate.metric_name,
                    "value": value,
                    "threshold": gate.threshold,
                    "comparison": gate.comparison,
                    "status": status.value,
                    "critical": gate.critical,
                }
                gate_results.append(gate_result)

                if status == GateStatus.FAILED:
                    any_failed = True
                    if gate.critical:
                        all_passed = False
                elif status == GateStatus.WARNING:
                    any_warning = True

            state.gate_evaluations.append({
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "percentage": state.current_percentage,
                "gates": gate_results,
            })

            # Update risk prediction
            risk_prediction = None
            if self._risk_predictor:
                features = {
                    "release_id": state.release_id,
                    "current_percentage": state.current_percentage,
                    "metrics": metrics_dict,
                    "canary_enabled": True,
                }
                risk_result = await self._risk_predictor(state.release_id, features)
                if risk_result.is_ok:
                    risk_prediction = risk_result.value
                    state.risk_prediction = risk_prediction

            # Determine action
            action, reason, next_percentage = self._determine_action(
                state, gate_results, all_passed, any_failed, any_warning, risk_prediction
            )

            # Execute action
            if action == "promote":
                await self._promote_canary(state, next_percentage)
            elif action == "pause":
                state.stage = CanaryStage.PAUSED
            elif action == "rollback":
                await self._rollback_canary(state, reason)
            elif action == "complete":
                state.stage = CanaryStage.COMPLETED
            elif action == "continue":
                if state.stage == CanaryStage.INIT:
                    state.stage = CanaryStage.RAMPING
                elif state.stage == CanaryStage.RAMPING:
                    state.stage = CanaryStage.MONITORING

            state.last_evaluation = datetime.now(timezone.utc)

            # Notify callbacks
            await self._notify_callbacks(state)

            return Result.ok(CanaryEvaluationResult(
                action=action,
                reason=reason,
                gate_results=gate_results,
                risk_prediction=risk_prediction,
                next_step_percentage=next_percentage,
            ))

        except Exception as e:
            return Result.err(e)

    def _determine_action(
        self,
        state: CanaryState,
        gate_results: List[Dict[str, Any]],
        all_passed: bool,
        any_failed: bool,
        any_warning: bool,
        risk_prediction: Optional[RiskPrediction],
    ) -> Tuple[str, str, Optional[float]]:
        """
        Determine canary action based on gates, risk, and config.

        Returns:
            (action, reason, next_percentage)
        """
        config = state.config

        # Check critical gate failures
        critical_failures = [
            g for g in gate_results
            if g["status"] == GateStatus.FAILED.value and g["critical"]
        ]

        if critical_failures:
            if config.rollback_on_gate_failure:
                return (
                    "rollback",
                    f"Critical gates failed: {', '.join(g['gate_name'] for g in critical_failures)}",
                    None,
                )
            return (
                "pause",
                f"Critical gates failed (rollback disabled): {', '.join(g['gate_name'] for g in critical_failures)}",
                None,
            )

        # Check risk prediction
        if risk_prediction and risk_prediction.risk_level == RiskLevel.CRITICAL:
            return (
                "rollback",
                f"ML risk prediction: {risk_prediction.failure_probability:.0%} failure probability",
                None,
            )

        # Check for warning gates
        if any_warning and config.pause_on_warning:
            return (
                "pause",
                "Warning gates triggered - pausing for investigation",
                None,
            )

        # Determine next step
        if state.current_step < len(config.traffic_steps) - 1:
            next_pct = config.traffic_steps[state.current_step + 1]

            if all_passed:
                if config.auto_promote:
                    return (
                        "promote",
                        f"All gates passed - promoting to {next_pct}%",
                        next_pct,
                    )
                else:
                    return (
                        "continue",
                        f"All gates passed - awaiting manual promotion to {next_pct}%",
                        next_pct,
                    )
            else:
                return (
                    "continue",
                    "Some non-critical gates failed - continuing at current percentage",
                    None,
                )

        # At 100% - complete
        return (
            "complete",
            "Canary reached 100% traffic - deployment complete",
            None,
        )

    async def _promote_canary(
        self, state: CanaryState, new_percentage: float
    ) -> None:
        """Promote canary to next traffic percentage."""
        state.current_step += 1
        state.current_percentage = new_percentage
        state.auto_promoted = True

        if new_percentage >= 100:
            state.stage = CanaryStage.COMPLETED
        else:
            state.stage = CanaryStage.AUTO_PROMOTING

        # Apply traffic split
        if self._traffic_splitter:
            await self._traffic_splitter(state.canary_id, new_percentage)

    async def _rollback_canary(
        self, state: CanaryState, reason: str
    ) -> None:
        """Rollback canary to 0%."""
        state.stage = CanaryStage.ROLLED_BACK
        state.issues.append(f"Rolled back: {reason}")
        state.current_percentage = 0.0

        # Apply rollback traffic split
        if self._traffic_splitter:
            await self._traffic_splitter(state.canary_id, 0.0)

        # Cancel evaluation task
        task = self._evaluation_tasks.pop(state.canary_id, None)
        if task:
            task.cancel()

    def manual_promote(
        self, canary_id: str
    ) -> Result[CanaryState, Exception]:
        """Manually promote canary to next step."""
        state = self._canaries.get(canary_id)
        if not state:
            return Result.err(ValueError(f"Canary not found: {canary_id}"))

        if state.current_step >= len(state.config.traffic_steps) - 1:
            return Result.err(ValueError("Already at maximum percentage"))

        next_pct = state.config.traffic_steps[state.current_step + 1]
        asyncio.create_task(self._promote_canary(state, next_pct))

        return Result.ok(state)

    def manual_rollback(
        self, canary_id: str, reason: str = "Manual rollback"
    ) -> Result[CanaryState, Exception]:
        """Manually rollback canary."""
        state = self._canaries.get(canary_id)
        if not state:
            return Result.err(ValueError(f"Canary not found: {canary_id}"))

        asyncio.create_task(self._rollback_canary(state, reason))
        return Result.ok(state)

    def pause_canary(
        self, canary_id: str
    ) -> Result[CanaryState, Exception]:
        """Pause canary evaluation."""
        state = self._canaries.get(canary_id)
        if not state:
            return Result.err(ValueError(f"Canary not found: {canary_id}"))

        state.stage = CanaryStage.PAUSED
        return Result.ok(state)

    def resume_canary(
        self, canary_id: str
    ) -> Result[CanaryState, Exception]:
        """Resume paused canary evaluation."""
        state = self._canaries.get(canary_id)
        if not state:
            return Result.err(ValueError(f"Canary not found: {canary_id}"))

        if state.stage != CanaryStage.PAUSED:
            return Result.err(ValueError("Canary is not paused"))

        state.stage = CanaryStage.MONITORING
        return Result.ok(state)

    async def _evaluation_loop(self, canary_id: str) -> None:
        """Background evaluation loop for auto-promotion."""
        state = self._canaries.get(canary_id)
        if not state:
            return

        try:
            while True:
                # Check if canary is still active
                if state.stage in (
                    CanaryStage.COMPLETED,
                    CanaryStage.ROLLED_BACK,
                    CanaryStage.FAILED,
                    CanaryStage.PAUSED,
                ):
                    break

                # Wait for evaluation window
                await asyncio.sleep(
                    state.config.evaluation_window_minutes * 60
                )

                # Re-check state after sleep
                if state.stage in (
                    CanaryStage.COMPLETED,
                    CanaryStage.ROLLED_BACK,
                    CanaryStage.FAILED,
                    CanaryStage.PAUSED,
                ):
                    break

                # Evaluate
                await self.evaluate_canary(canary_id)

        except asyncio.CancelledError:
            pass
        except Exception:
            # Log error but continue
            pass

    async def _notify_callbacks(self, state: CanaryState) -> None:
        """Notify registered callbacks of state change."""
        for callback in self._callbacks:
            try:
                await callback(state)
            except Exception:
                pass  # Ignore callback errors

    def get_canary(self, canary_id: str) -> Optional[CanaryState]:
        """Get canary state by ID."""
        return self._canaries.get(canary_id)

    def get_traffic_split(
        self, canary_id: str
    ) -> Result[Dict[str, float], Exception]:
        """Get current traffic split."""
        state = self._canaries.get(canary_id)
        if not state:
            return Result.err(ValueError(f"Canary not found: {canary_id}"))

        return Result.ok({
            "canary_percentage": state.current_percentage,
            "stable_percentage": 100.0 - state.current_percentage,
        })

    def list_active_canaries(self) -> List[CanaryState]:
        """List all active canaries."""
        return [
            s for s in self._canaries.values()
            if s.stage not in (
                CanaryStage.COMPLETED,
                CanaryStage.ROLLED_BACK,
                CanaryStage.FAILED,
            )
        ]

    def cleanup_completed(self, max_age_hours: int = 24) -> int:
        """Remove completed canaries older than max_age_hours."""
        now = datetime.now(timezone.utc)
        to_remove = []

        for canary_id, state in self._canaries.items():
            if state.stage in (
                CanaryStage.COMPLETED,
                CanaryStage.ROLLED_BACK,
                CanaryStage.FAILED,
            ):
                age = now - state.started_at
                if age.total_seconds() > max_age_hours * 3600:
                    to_remove.append(canary_id)

        for canary_id in to_remove:
            del self._canaries[canary_id]

        return len(to_remove)