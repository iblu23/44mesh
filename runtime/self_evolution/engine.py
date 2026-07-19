"""
runtime/self_evolution/engine.py
System 25 — Self-Evolution Engine: Main Facade.

Aggregates learning signals, ranks agents, optimizes workflows and skills,
and issues actionable improvement recommendations. Never self-modifies
system code directly — emits EvolutionAction objects.

Phase 3 Enhancements:
- Streaming signal aggregation (tumbling/sliding/session windows)
- ActionOutcomeTracker to close the feedback loop
"""

from __future__ import annotations

import asyncio
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from runtime.interfaces import DomainEvent, EventBus, Result, SystemId
from runtime.self_evolution.action import (
    EvolutionAction,
    EvolutionActionType,
    ImpactEstimate,
)
from runtime.self_evolution.agent_ranker import (
    AgentCapabilityProfile,
    AgentRanker,
    RankedAgent,
    TaskConstraints,
)
from runtime.self_evolution.aggregator import (
    AggregatedSignal,
    SignalAggregator,
    StreamingAggregator,
    WindowConfig,
    WindowType,
)
from runtime.self_evolution.learned_ranker import (
    LearnedAgentRanker,
    LearnedAgentRankerAdapter,
)
from runtime.self_evolution.optimizer import (
    EvolutionWorkflowOptimizer,
    RoutingOptimizer,
    SkillOptimizer,
    SkillRegressionReport,
    WorkflowAnalysis,
)
from runtime.self_evolution.signal_store import (
    LearningSignal,
    LearningSignalStore,
    SignalType,
    SubjectType,
    Trend,
)


@dataclass
class EvolutionStats:
    total_signals: int = 0
    total_actions: int = 0
    pending_actions: int = 0
    applied_actions: int = 0
    agents_tracked: int = 0
    last_optimization: Optional[datetime] = None
    streaming_windows_completed: int = 0
    action_outcomes_tracked: int = 0
    learned_ranker_trained: bool = False
    learned_ranker_active: bool = False


class ActionOutcome:
    action_id: str
    action_type: EvolutionActionType
    subject_id: str
    applied_at: datetime
    expected_impact: Optional[ImpactEstimate]
    observed_quality_delta: float = 0.0
    observed_latency_delta_ms: float = 0.0
    observed_cost_delta_usd: float = 0.0
    observed_reliability_delta: float = 0.0
    measured_at: Optional[datetime] = None
    success: bool = False
    rollback_triggered: bool = False
    canary_deployment_id: Optional[str] = None


class CanaryDeployer:
    """
    Automated canary deployment for evolution actions.
    Integrates with System 19 (Deployment Intelligence) for progressive rollout.
    """

    def __init__(
        self,
        regression_threshold: float = -0.1,
        canary_percentage: float = 5.0,
        evaluation_window_seconds: int = 300,
        min_samples: int = 50,
    ) -> None:
        self._regression_threshold = regression_threshold
        self._canary_percentage = canary_percentage
        self._evaluation_window = evaluation_window_seconds
        self._min_samples = min_samples
        self._active_canaries: Dict[str, Dict[str, Any]] = {}
        self._lock = asyncio.Lock()

    async def start_canary(
        self,
        action: EvolutionAction,
        deployment_callback: callable,
    ) -> str:
        """Start a canary deployment for an approved action."""
        canary_id = f"canary_{action.action_id}_{int(datetime.now(timezone.utc).timestamp())}"

        async with self._lock:
            self._active_canaries[canary_id] = {
                "action": action,
                "started_at": datetime.now(timezone.utc),
                "deployment_callback": deployment_callback,
                "samples_collected": 0,
                "quality_deltas": [],
                "latency_deltas": [],
                "cost_deltas": [],
                "reliability_deltas": [],
                "status": "running",
            }

        # Deploy to canary percentage
        await deployment_callback(action, self._canary_percentage)

        if self._event_bus:
            await self._publish_event("evolution.canary.started", {
                "canary_id": canary_id,
                "action_id": action.action_id,
                "action_type": action.action_type.value,
                "canary_percentage": self._canary_percentage,
            })

        return canary_id

    async def record_canary_metric(
        self,
        canary_id: str,
        quality_delta: float = 0.0,
        latency_delta_ms: float = 0.0,
        cost_delta_usd: float = 0.0,
        reliability_delta: float = 0.0,
    ) -> None:
        """Record a metric sample from the canary deployment."""
        async with self._lock:
            canary = self._active_canaries.get(canary_id)
            if not canary or canary["status"] != "running":
                return

            canary["samples_collected"] += 1
            canary["quality_deltas"].append(quality_delta)
            canary["latency_deltas"].append(latency_delta_ms)
            canary["cost_deltas"].append(cost_delta_usd)
            canary["reliability_deltas"].append(reliability_delta)

            # Check for early regression
            if canary["samples_collected"] >= self._min_samples:
                await self._evaluate_canary(canary_id, canary)

    async def _evaluate_canary(self, canary_id: str, canary: Dict[str, Any]) -> None:
        """Evaluate canary metrics and decide on promotion/rollback."""
        avg_quality = sum(canary["quality_deltas"]) / len(canary["quality_deltas"]) if canary["quality_deltas"] else 0
        avg_latency = sum(canary["latency_deltas"]) / len(canary["latency_deltas"]) if canary["latency_deltas"] else 0
        avg_cost = sum(canary["cost_deltas"]) / len(canary["cost_deltas"]) if canary["cost_deltas"] else 0
        avg_reliability = sum(canary["reliability_deltas"]) / len(canary["reliability_deltas"]) if canary["reliability_deltas"] else 0

        action = canary["action"]
        expected = action.expected_impact

        regression_detected = False
        if expected:
            if avg_quality < self._regression_threshold:
                regression_detected = True
            if expected.latency_delta_ms < 0 and avg_latency > abs(expected.latency_delta_ms) * 2:
                regression_detected = True
            if expected.cost_delta_usd_per_1k < 0 and avg_cost > abs(expected.cost_delta_usd_per_1k) * 2:
                regression_detected = True

        if regression_detected:
            canary["status"] = "rolled_back"
            await self._rollback_canary(canary_id, canary)
        elif canary["samples_collected"] >= self._min_samples * 3:
            # Sufficient data, promote
            canary["status"] = "promoted"
            await self._promote_canary(canary_id, canary)

    async def _rollback_canary(self, canary_id: str, canary: Dict[str, Any]) -> None:
        """Rollback the canary deployment."""
        action = canary["action"]
        action.rollback_plan = action.rollback_plan or f"Rollback {action.action_type.value} for {action.subject_id}"

        if self._event_bus:
            await self._publish_event("evolution.canary.rolled_back", {
                "canary_id": canary_id,
                "action_id": action.action_id,
                "reason": "regression_detected",
            })

    async def _promote_canary(self, canary_id: str, canary: Dict[str, Any]) -> None:
        """Promote the canary to full deployment."""
        action = canary["action"]

        if self._event_bus:
            await self._publish_event("evolution.canary.promoted", {
                "canary_id": canary_id,
                "action_id": action.action_id,
            })

    async def get_canary_status(self, canary_id: str) -> Optional[Dict[str, Any]]:
        """Get current status of a canary deployment."""
        async with self._lock:
            return self._active_canaries.get(canary_id)

    def set_event_bus(self, event_bus: EventBus) -> None:
        self._event_bus = event_bus


class ActionOutcomeTracker:
    """
    Tracks the outcome of applied evolution actions to close the feedback loop.

    Measures actual impact vs. predicted impact, enabling:
    - Validation of optimization decisions
    - Learning for future recommendations
    - Automatic rollback on regression detection
    """

    def __init__(
        self,
        regression_threshold: float = -0.1,
        canary_deployer: Optional[CanaryDeployer] = None,
    ) -> None:
        self._outcomes: Dict[str, ActionOutcome] = {}
        self._regression_threshold = regression_threshold
        self._canary_deployer = canary_deployer
        self._lock = asyncio.Lock()

    async def track_action(self, action: EvolutionAction) -> None:
        """Start tracking an applied action."""
        if not action.applied:
            return
        async with self._lock:
            self._outcomes[action.action_id] = ActionOutcome(
                action_id=action.action_id,
                action_type=action.action_type,
                subject_id=action.subject_id,
                applied_at=datetime.now(timezone.utc),
                expected_impact=action.expected_impact,
            )

    async def record_measurement(
        self,
        action_id: str,
        quality_delta: float = 0.0,
        latency_delta_ms: float = 0.0,
        cost_delta_usd: float = 0.0,
        reliability_delta: float = 0.0,
    ) -> Optional[ActionOutcome]:
        """Record observed metrics for an action."""
        async with self._lock:
            outcome = self._outcomes.get(action_id)
            if not outcome:
                return None

            outcome.observed_quality_delta = quality_delta
            outcome.observed_latency_delta_ms = latency_delta_ms
            outcome.observed_cost_delta_usd = cost_delta_usd
            outcome.observed_reliability_delta = reliability_delta
            outcome.measured_at = datetime.now(timezone.utc)

            # Determine success based on expected vs observed
            if outcome.expected_impact:
                quality_ok = quality_delta >= outcome.expected_impact.quality_delta * 0.5
                latency_ok = latency_delta_ms <= outcome.expected_impact.latency_delta_ms * 1.5
                cost_ok = cost_delta_usd <= outcome.expected_impact.cost_delta_usd_per_1k * 1.5
                reliability_ok = reliability_delta >= outcome.expected_impact.reliability_delta * 0.5
                outcome.success = quality_ok and latency_ok and cost_ok and reliability_ok

                # Check for regression
                if (quality_delta < self._regression_threshold or
                    latency_delta_ms > abs(outcome.expected_impact.latency_delta_ms) * 2 or
                    cost_delta_usd > abs(outcome.expected_impact.cost_delta_usd_per_1k) * 2):
                    outcome.rollback_triggered = True

            # Also record in canary deployer if available
            if self._canary_deployer and outcome.canary_deployment_id:
                await self._canary_deployer.record_canary_metric(
                    outcome.canary_deployment_id,
                    quality_delta,
                    latency_delta_ms,
                    cost_delta_usd,
                    reliability_delta,
                )

            return outcome

    async def start_canary_for_action(
        self,
        action: EvolutionAction,
        deployment_callback: callable,
    ) -> Optional[str]:
        """Start a canary deployment for an approved action."""
        if not self._canary_deployer:
            return None
        canary_id = await self._canary_deployer.start_canary(action, deployment_callback)
        async with self._lock:
            outcome = self._outcomes.get(action.action_id)
            if outcome:
                outcome.canary_deployment_id = canary_id
        return canary_id

    async def get_outcome(self, action_id: str) -> Optional[ActionOutcome]:
        async with self._lock:
            return self._outcomes.get(action_id)

    async def get_outcomes_for_subject(self, subject_id: str) -> List[ActionOutcome]:
        async with self._lock:
            return [o for o in self._outcomes.values() if o.subject_id == subject_id]

    async def get_regressions(self) -> List[ActionOutcome]:
        async with self._lock:
            return [o for o in self._outcomes.values() if o.rollback_triggered]

    def get_stats(self) -> Dict[str, int]:
        return {
            "total_tracked": len(self._outcomes),
            "successful": sum(1 for o in self._outcomes.values() if o.success),
            "regressions": sum(1 for o in self._outcomes.values() if o.rollback_triggered),
            "pending_measurement": sum(1 for o in self._outcomes.values() if o.measured_at is None),
        }


class SelfEvolutionEngine:
    """
    System 25 — Self-Evolution Engine.

    Observes platform performance, learns from outcomes, and emits
    optimization recommendations. Does NOT modify live agent behaviour
    directly — all actuation is mediated by System 03 and System 22.

    Phase 3: Streaming aggregation + outcome tracking + learned ranking
    """

    def __init__(self, event_bus: Optional[EventBus] = None) -> None:
        self._signal_store = LearningSignalStore()
        self._agent_ranker = AgentRanker(signal_store=self._signal_store)
        self._learned_ranker = LearnedAgentRanker(base_ranker=self._agent_ranker)
        self._ranking_adapter = LearnedAgentRankerAdapter(self._learned_ranker)
        self._aggregator = SignalAggregator()
        self._workflow_optimizer = EvolutionWorkflowOptimizer()
        self._skill_optimizer = SkillOptimizer()
        self._routing_optimizer = RoutingOptimizer()
        self._event_bus = event_bus
        self._actions: List[EvolutionAction] = []
        self._lock = asyncio.Lock()
        self._initialized = False

        # Phase 3: Streaming aggregation + outcome tracking
        self._streaming_aggregator: Optional[StreamingAggregator] = None
        self._canary_deployer = CanaryDeployer()
        self._canary_deployer.set_event_bus(event_bus)
        self._outcome_tracker = ActionOutcomeTracker(canary_deployer=self._canary_deployer)
        self._aggregation_task: Optional[asyncio.Task] = None

    async def initialize(self) -> Result[None, Exception]:
        self._initialized = True
        # Subscribe to declared event streams
        if self._event_bus:
            await self._subscribe_to_events()
        # Train learned ranker on historical data
        await self._train_learned_ranker()
        # Start periodic streaming flush
        self._aggregation_task = asyncio.create_task(self._streaming_flush_loop())
        return Result.ok(None)

    async def _subscribe_to_events(self) -> None:
        """Subscribe to all event streams the evolution engine consumes."""
        if not self._event_bus:
            return
        # Analytics events (System 18)
        await self._event_bus.subscribe("analytics.*", self._on_analytics_signal)
        # Agent lifecycle events (System 3 via Event Mesh 23)
        await self._event_bus.subscribe("agent.completed", self._on_agent_completed)
        await self._event_bus.subscribe("agent.failed", self._on_agent_failed)
        # Validation pipeline events (System 5)
        await self._event_bus.subscribe("validation.gate.*", self._on_validation_gate)
        # Skill metrics events (System 2 via SkillEvolutionTracker)
        await self._event_bus.subscribe("skill.metrics.recorded", self._on_skill_metrics)
        # Kernel execution events (System 22)
        await self._event_bus.subscribe("kernel.execution.*", self._on_kernel_execution)

    async def _on_analytics_signal(self, event: DomainEvent) -> None:
        """Handle analytics events from System 18."""
        try:
            event_type = event.event_type
            payload = event.payload
            
            signal_type_map = {
                "analytics.page_view": SignalType.EXECUTION_OUTCOME,
                "analytics.click_event": SignalType.EXECUTION_OUTCOME,
                "analytics.session_started": SignalType.EXECUTION_OUTCOME,
                "analytics.session_ended": SignalType.EXECUTION_OUTCOME,
                "analytics.friction_detected": SignalType.QUALITY_SCORE,
                "analytics.insight_ready": SignalType.QUALITY_SCORE,
            }
            
            signal_type = signal_type_map.get(event_type, SignalType.EXECUTION_OUTCOME)
            subject_id = payload.get("page_id") or payload.get("session_id") or "analytics"
            
            await self.create_and_ingest(
                signal_type=signal_type,
                source_system=event.source_system,
                correlation_id=event.correlation_id,
                subject_id=subject_id,
                subject_type=SubjectType.WORKFLOW,
                observed_value=payload.get("value", 1.0),
                unit="count",
                context={"analytics_event": event_type, **payload},
            )
        except Exception as e:
            if self._event_bus:
                await self._publish_event("evolution.signal.error", {
                    "event_type": event.event_type,
                    "error": str(e),
                })

    async def _on_agent_completed(self, event: DomainEvent) -> None:
        """Handle agent completion events from System 3."""
        try:
            agent_id = event.payload.get("agent_id")
            task_id = event.payload.get("task_id")
            if not agent_id:
                return
            await self.create_and_ingest(
                signal_type=SignalType.AGENT_COMPLETED,
                source_system=event.source_system,
                correlation_id=event.correlation_id,
                subject_id=agent_id,
                subject_type=SubjectType.AGENT,
                observed_value=1.0,
                unit="boolean",
                context={"task_id": task_id},
            )
        except Exception as e:
            if self._event_bus:
                await self._publish_event("evolution.signal.error", {
                    "event_type": "agent.completed",
                    "error": str(e),
                })

    async def _on_agent_failed(self, event: DomainEvent) -> None:
        """Handle agent failure events from System 3."""
        try:
            agent_id = event.payload.get("agent_id")
            task_id = event.payload.get("task_id")
            error = event.payload.get("error_message", "")
            if not agent_id:
                return
            await self.create_and_ingest(
                signal_type=SignalType.AGENT_FAILED,
                source_system=event.source_system,
                correlation_id=event.correlation_id,
                subject_id=agent_id,
                subject_type=SubjectType.AGENT,
                observed_value=1.0,
                unit="boolean",
                context={"task_id": task_id, "error": error},
            )
        except Exception as e:
            if self._event_bus:
                await self._publish_event("evolution.signal.error", {
                    "event_type": "agent.failed",
                    "error": str(e),
                })

    async def _on_validation_gate(self, event: DomainEvent) -> None:
        """Handle validation gate events from System 5."""
        try:
            gate_id = event.payload.get("gate_id")
            passed = event.event_type.endswith(".passed")
            if not gate_id:
                return
            signal_type = SignalType.VALIDATION_PASSED if passed else SignalType.VALIDATION_FAILED
            await self.create_and_ingest(
                signal_type=signal_type,
                source_system=event.source_system,
                correlation_id=event.correlation_id,
                subject_id=gate_id,
                subject_type=SubjectType.WORKFLOW,
                observed_value=1.0 if passed else 0.0,
                unit="boolean",
                context={"violations": event.payload.get("violations", [])},
            )
        except Exception as e:
            if self._event_bus:
                await self._publish_event("evolution.signal.error", {
                    "event_type": event.event_type,
                    "error": str(e),
                })

    async def _on_skill_metrics(self, event: DomainEvent) -> None:
        """Handle skill metrics events from SkillEvolutionTracker (System 2)."""
        try:
            skill_id = event.payload.get("skill_id")
            quality_score = event.payload.get("quality_score", 50.0)
            latency_ms = event.payload.get("latency_ms", 0)
            success_rate = event.payload.get("success_rate", 100.0)
            if not skill_id:
                return
            await self.create_and_ingest(
                signal_type=SignalType.QUALITY_SCORE,
                source_system=event.source_system,
                correlation_id=event.correlation_id,
                subject_id=skill_id,
                subject_type=SubjectType.SKILL,
                observed_value=quality_score,
                unit="score_0_100",
                context={
                    "latency_ms": latency_ms,
                    "success_rate": success_rate,
                },
            )
        except Exception as e:
            if self._event_bus:
                await self._publish_event("evolution.signal.error", {
                    "event_type": "skill.metrics.recorded",
                    "error": str(e),
                })

    async def _on_kernel_execution(self, event: DomainEvent) -> None:
        """Handle kernel execution events from System 22."""
        try:
            execution_id = event.payload.get("execution_id")
            agent_id = event.payload.get("agent_id")
            duration_ms = event.payload.get("duration_ms", 0)
            success = event.event_type.endswith(".completed")
            
            if not agent_id:
                return
            
            # Ingest latency measurement
            await self.create_and_ingest(
                signal_type=SignalType.LATENCY_MEASUREMENT,
                source_system=event.source_system,
                correlation_id=event.correlation_id,
                subject_id=agent_id,
                subject_type=SubjectType.AGENT,
                observed_value=float(duration_ms),
                unit="milliseconds",
                context={"execution_id": execution_id},
            )
            
            # Ingest completion/failure
            signal_type = SignalType.AGENT_COMPLETED if success else SignalType.AGENT_FAILED
            await self.create_and_ingest(
                signal_type=signal_type,
                source_system=event.source_system,
                correlation_id=event.correlation_id,
                subject_id=agent_id,
                subject_type=SubjectType.AGENT,
                observed_value=1.0,
                unit="boolean",
                context={"execution_id": execution_id},
            )
        except Exception as e:
            if self._event_bus:
                await self._publish_event("evolution.signal.error", {
                    "event_type": event.event_type,
                    "error": str(e),
                })

    async def _train_learned_ranker(self) -> None:
        """Train the XGBoost-based learned ranker on historical signals."""
        try:
            # Use the learned ranker's built-in training data preparation
            training_samples = self._learned_ranker.prepare_training_data(self._signal_store)
            if len(training_samples) >= 10:
                self._learned_ranker.train(training_samples)
                self._learned_ranker.save_model()
                self._ranking_adapter.enable_learned()
                if self._event_bus:
                    await self._publish_event("evolution.ranker.trained", {
                        "num_samples": len(training_samples),
                        "num_agents": len(set(s.agent_id for s in training_samples)),
                        "model_type": "xgboost",
                    })
        except Exception as e:
            if self._event_bus:
                await self._publish_event("evolution.ranker.training_failed", {
                    "error": str(e),
                })

    async def retrain_learned_ranker(self) -> Result[None, Exception]:
        """Manually trigger retraining of the learned ranker."""
        try:
            await self._train_learned_ranker()
            return Result.ok(None)
        except Exception as e:
            return Result.err(e)

    async def shutdown(self) -> Result[None, Exception]:
        self._initialized = False
        if self._aggregation_task:
            self._aggregation_task.cancel()
            try:
                await self._aggregation_task
            except asyncio.CancelledError:
                pass
        # Flush any remaining streaming windows
        if self._streaming_aggregator:
            await self._streaming_aggregator.flush()
        return Result.ok(None)

    async def flush_streaming(self) -> List[AggregatedSignal]:
        """Flush all pending streaming windows."""
        if self._streaming_aggregator:
            return await self._streaming_aggregator.flush()
        return []

    def enable_streaming_aggregation(
        self,
        window_type: WindowType = WindowType.TUMBLING,
        window_size_seconds: float = 60.0,
        slide_interval_seconds: float = 10.0,
        callback: Optional[callable] = None,
    ) -> None:
        """Enable streaming signal aggregation with window configuration."""
        config = WindowConfig(
            window_type=window_type,
            window_size_seconds=window_size_seconds,
            slide_interval_seconds=slide_interval_seconds,
        )
        self._aggregator.set_streaming(config, callback or self._on_streaming_window_complete)
        self._streaming_aggregator = self._aggregator._streaming

    def _on_streaming_window_complete(self, aggregated: AggregatedSignal) -> None:
        """Callback when streaming window completes."""
        # Emit event for monitoring
        if self._event_bus:
            asyncio.create_task(self._publish_event("evolution.streaming.aggregated", {
                "subject_id": aggregated.subject_id,
                "signal_type": aggregated.signal_type.value,
                "weighted_value": aggregated.weighted_value,
                "sample_count": aggregated.sample_count,
                "window_type": aggregated.window_type.value,
                "window_start": aggregated.window_start.isoformat() if aggregated.window_start else None,
                "window_end": aggregated.window_end.isoformat() if aggregated.window_end else None,
            }))

    async def _streaming_flush_loop(self) -> None:
        """Periodically flush streaming windows."""
        while self._initialized:
            try:
                await asyncio.sleep(30)  # Flush every 30 seconds
                if self._streaming_aggregator:
                    await self._streaming_aggregator.flush()
            except asyncio.CancelledError:
                break
            except Exception:
                pass  # Don't break the loop on errors

    async def ingest_signal(self, signal: LearningSignal) -> Result[LearningSignal, Exception]:
        result = self._signal_store.ingest(signal)
        if not result.is_ok:
            return result
        self._agent_ranker.update_from_signal(signal)
        self._ranking_adapter.update_from_signal(signal)

        # Also feed into streaming aggregator if enabled
        if self._streaming_aggregator:
            await self._streaming_aggregator.ingest(signal)

        if self._event_bus:
            await self._publish_event(
                "evolution.signal.received",
                {"signal_id": signal.signal_id, "signal_type": signal.signal_type.value,
                 "subject_id": signal.subject_id},
            )
        return result

    async def create_and_ingest(
        self,
        signal_type: SignalType,
        source_system: int,
        correlation_id: str,
        subject_id: str,
        subject_type: SubjectType,
        observed_value: float,
        unit: str,
        context: Optional[Dict[str, Any]] = None,
        observation_confidence: float = 1.0,
    ) -> Result[LearningSignal, Exception]:
        result = self._signal_store.create_signal(
            signal_type=signal_type,
            source_system=source_system,
            correlation_id=correlation_id,
            subject_id=subject_id,
            subject_type=subject_type,
            observed_value=observed_value,
            unit=unit,
            context=context,
            observation_confidence=observation_confidence,
        )
        if not result.is_ok:
            return result
        return await self.ingest_signal(result.value)

    def get_agent_ranking(
        self,
        task_type: str,
        required_skills: set,
        constraints: Optional[TaskConstraints] = None,
    ) -> List[RankedAgent]:
        return self._ranking_adapter.rank_for_task(
            task_type, required_skills, constraints or TaskConstraints(),
        )

    def get_agent_profile(self, agent_id: str) -> Optional[AgentCapabilityProfile]:
        return self._ranking_adapter.get_profile(agent_id)

    def get_all_agent_profiles(self) -> Dict[str, AgentCapabilityProfile]:
        return self._ranking_adapter.get_all_profiles()

    def get_learned_ranker_stats(self) -> Dict[str, Any]:
        """Get statistics about the learned ranker."""
        return {
            "is_trained": self._learned_ranker.is_trained,
            "use_learned": self._ranking_adapter.use_learned,
            "num_training_samples": len(self._learned_ranker._training_data) if hasattr(self._learned_ranker, '_training_data') else 0,
            "feature_importance": self._learned_ranker.get_feature_importance() if self._learned_ranker.is_trained else {},
        }

    async def run_optimization_cycle(self) -> List[EvolutionAction]:
        async with self._lock:
            all_actions: List[EvolutionAction] = []

            for agent_id, profile in self._agent_ranker.get_all_profiles().items():
                signals = self._signal_store.get_signals_by_subject(agent_id)
                if not signals:
                    continue

                workflow_analysis = self._workflow_optimizer.analyze(agent_id, signals)
                all_actions.extend(self._workflow_optimizer.generate_actions(workflow_analysis))

                skill_report = self._skill_optimizer.analyze_skill(agent_id, signals)
                all_actions.extend(self._skill_optimizer.generate_actions(skill_report))

                routing_actions = self._routing_optimizer.analyze_routing(agent_id, signals)
                all_actions.extend(routing_actions)

                # Emit routing weight updates for Model Router (System 26)
                if routing_actions and self._event_bus:
                    weights = self._compute_routing_weights(agent_id, signals)
                    if weights:
                        await self._publish_event("evolution.routing.weights.updated", {
                            "route_id": agent_id,
                            "weights": weights,
                        })

            for action in all_actions:
                self._actions.append(action)
                if self._event_bus:
                    event_type = (
                        "evolution.action.pending_approval"
                        if action.requires_human_approval
                        else "evolution.action.proposed"
                    )
                    await self._publish_event(event_type, {
                        "action_id": action.action_id,
                        "action_type": action.action_type.value,
                        "subject_id": action.subject_id,
                    })

            return all_actions

    def _compute_routing_weights(self, agent_id: str, signals: List[LearningSignal]) -> Dict[str, float]:
        """Compute routing weights based on signal analysis for Model Router."""
        weights = {}
        quality_signals = [s for s in signals if s.signal_type == SignalType.QUALITY_SCORE]
        latency_signals = [s for s in signals if s.signal_type == SignalType.LATENCY_MEASUREMENT]
        cost_signals = [s for s in signals if s.signal_type == SignalType.COST_MEASUREMENT]
        
        if quality_signals:
            avg_quality = sum(s.observed_value for s in quality_signals) / len(quality_signals)
            weights["quality"] = min(avg_quality / 100.0, 1.0)
        
        if latency_signals:
            avg_latency = sum(s.observed_value for s in latency_signals) / len(latency_signals)
            # Lower latency = higher weight (inverse)
            weights["latency"] = max(0.1, 1.0 - (avg_latency / 10000.0))
        
        if cost_signals:
            avg_cost = sum(s.observed_value for s in cost_signals) / len(cost_signals)
            weights["cost"] = max(0.1, 1.0 - (avg_cost / 10.0))
        
        return weights

    async def apply_action(self, action_id: str) -> Result[EvolutionAction, Exception]:
        async with self._lock:
            action = next((a for a in self._actions if a.action_id == action_id), None)
            if not action:
                return Result.err(KeyError(f"Action not found: {action_id}"))
            if not action.is_actionable:
                return Result.err(RuntimeError(f"Action not actionable: {action_id}"))
            action.applied = True
            # Start tracking outcome
            await self._outcome_tracker.track_action(action)

            if self._event_bus:
                await self._publish_event("evolution.action.applied", {
                    "action_id": action.action_id,
                    "action_type": action.action_type.value,
                })
            return Result.ok(action)

    async def apply_action_with_canary(
        self,
        action_id: str,
        deployment_callback: callable,
    ) -> Result[EvolutionAction, Exception]:
        """Apply an action with automated canary deployment."""
        async with self._lock:
            action = next((a for a in self._actions if a.action_id == action_id), None)
            if not action:
                return Result.err(KeyError(f"Action not found: {action_id}"))
            if not action.is_actionable:
                return Result.err(RuntimeError(f"Action not actionable: {action_id}"))
            if not action.approved and action.requires_human_approval:
                return Result.err(RuntimeError(f"Action requires human approval: {action_id}"))

            action.applied = True
            # Start tracking outcome
            await self._outcome_tracker.track_action(action)

            # Start canary deployment
            canary_id = await self._outcome_tracker.start_canary_for_action(action, deployment_callback)

            if self._event_bus:
                await self._publish_event("evolution.action.applied_with_canary", {
                    "action_id": action.action_id,
                    "action_type": action.action_type.value,
                    "canary_id": canary_id,
                })
            return Result.ok(action)

    async def approve_action(self, action_id: str) -> Result[EvolutionAction, Exception]:
        async with self._lock:
            action = next((a for a in self._actions if a.action_id == action_id), None)
            if not action:
                return Result.err(KeyError(f"Action not found: {action_id}"))
            action.approved = True
            return Result.ok(action)

    def get_pending_actions(self) -> List[EvolutionAction]:
        return [a for a in self._actions if a.is_actionable and not a.applied]

    def get_applied_actions(self) -> List[EvolutionAction]:
        return [a for a in self._actions if a.applied]

    def get_aggregated_signals(
        self,
        subject_id: Optional[str] = None,
        signal_type: Optional[SignalType] = None,
    ) -> List[AggregatedSignal]:
        signals = self._signal_store.get_signals(limit=10000)
        return self._aggregator.aggregate(signals, subject_id, signal_type)

    async def record_action_outcome(
        self,
        action_id: str,
        quality_delta: float = 0.0,
        latency_delta_ms: float = 0.0,
        cost_delta_usd: float = 0.0,
        reliability_delta: float = 0.0,
    ) -> Optional[ActionOutcome]:
        """Record observed outcome for an applied action (closes feedback loop)."""
        outcome = await self._outcome_tracker.record_measurement(
            action_id, quality_delta, latency_delta_ms, cost_delta_usd, reliability_delta
        )
        if outcome and self._event_bus:
            await self._publish_event("evolution.action.outcome", {
                "action_id": action_id,
                "success": outcome.success,
                "quality_delta": quality_delta,
                "latency_delta_ms": latency_delta_ms,
                "cost_delta_usd": cost_delta_usd,
                "reliability_delta": reliability_delta,
                "rollback_triggered": outcome.rollback_triggered,
            })
        return outcome

    async def get_action_outcome(self, action_id: str) -> Optional[ActionOutcome]:
        return await self._outcome_tracker.get_outcome(action_id)

    async def get_regressions(self) -> List[ActionOutcome]:
        return await self._outcome_tracker.get_regressions()

    async def get_canary_status(self, canary_id: str) -> Optional[Dict[str, Any]]:
        """Get status of a canary deployment."""
        if self._canary_deployer:
            return await self._canary_deployer.get_canary_status(canary_id)
        return None

    def get_learned_ranker_stats(self) -> Dict[str, Any]:
        """Get stats about the learned ranker if available."""
        if hasattr(self, '_learned_ranker'):
            return {
                "is_trained": self._learned_ranker.is_trained,
                "use_learned": self._ranking_adapter.use_learned if hasattr(self, '_ranking_adapter') else False,
                "model_version": self._learned_ranker.learned_weights.model_version if self._learned_ranker.learned_weights else 0,
                "training_samples": self._learned_ranker.learned_weights.training_samples if self._learned_ranker.learned_weights else 0,
                "validation_score": self._learned_ranker.learned_weights.validation_score if self._learned_ranker.learned_weights else 0.0,
            }
        return {"is_trained": False, "use_learned": False}

    def get_stats(self) -> EvolutionStats:
        outcome_stats = self._outcome_tracker.get_stats()
        streaming_stats = self._aggregator.get_streaming_stats() if self._aggregator._streaming else {}
        learned_ranker_stats = self.get_learned_ranker_stats()

        return EvolutionStats(
            total_signals=self._signal_store.total_signals,
            total_actions=len(self._actions),
            pending_actions=len(self.get_pending_actions()),
            applied_actions=len(self.get_applied_actions()),
            agents_tracked=len(self._agent_ranker.get_all_profiles()),
            last_optimization=datetime.now(timezone.utc),
            streaming_windows_completed=streaming_stats.get("windows_completed", 0),
            action_outcomes_tracked=outcome_stats.get("total_tracked", 0),
            learned_ranker_trained=learned_ranker_stats.get("is_trained", False),
            learned_ranker_active=learned_ranker_stats.get("use_learned", False),
        )

    async def _publish_event(self, event_type: str, payload: Dict[str, Any]) -> None:
        if not self._event_bus:
            return
        event = DomainEvent.create(
            event_type=event_type,
            source_system=SystemId.SELF_EVOLUTION_ENGINE,
            correlation_id=str(uuid.uuid4()),
            payload=payload,
        )
        await self._event_bus.publish(event)
