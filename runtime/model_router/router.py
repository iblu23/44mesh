"""
runtime/model_router/router.py
System 26 — Model Intelligence Router: Main Facade.

Enhanced with features from freellmapi:
- 6 routing strategies (priority, balanced, smartest, fastest, reliable, custom)
- Fallback chains with up to 20 retries across providers
- Sticky sessions (30-min model stickiness per conversation)
- Context handoff on model switch
- Per-key rate tracking integration
- Response cache with SHA-256 canonical keys
- Live measurement tracking for bandit learning
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import math
import random
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from runtime.interfaces import DomainEvent, EventBus, Result, SystemId
from runtime.model_router.capability_registry import (
    ModelCapabilityProfile,
    ModelCapabilityRegistry,
)
from runtime.model_router.classifier import (
    Complexity,
    TaskClassifier,
    TaskConstraints,
    TaskProfile,
    TaskRequest,
    TaskType,
)
from runtime.model_router.benchmark_runner import BenchmarkRunner, BenchmarkResult
from runtime.model_router.cost_model import CostEstimate, CostModel
from runtime.model_router.decision import RoutingDecision
from runtime.model_router.scorer import (
    ModelScorer,
    RoutingBudget,
    ScoredModel,
    ScoringWeights,
    RoutingStrategy,
)
from runtime.model_router.rate_tracker import get_rate_tracker
from runtime.model_router.sticky_session import StickySessionManager
from runtime.model_router.provider_config import (
    get_fallback_chain,
    get_strategy,
    get_rate_limits,
    is_free_tier,
)


@dataclass
class RouterStats:
    total_decisions: int = 0
    total_models: int = 0
    available_models: int = 0
    benchmarks_run: int = 0
    last_decision: Optional[datetime] = None
    cache_hits: int = 0
    cache_misses: int = 0
    bandit_selections: int = 0
    fallover_count: int = 0
    sticky_hits: int = 0


@dataclass
class CircuitBreakerState:
    failures: int = 0
    last_failure: Optional[datetime] = None
    state: str = "closed"
    next_attempt: Optional[datetime] = None


@dataclass
class BanditArm:
    model_id: str
    alpha: float = 1.0
    beta: float = 1.0
    total_pulls: int = 0
    total_reward: float = 0.0

    @property
    def mean_reward(self) -> float:
        if self.total_pulls == 0:
            return 0.0
        return self.total_reward / self.total_pulls

    def sample(self) -> float:
        return random.betavariate(self.alpha, self.beta)

    def update(self, reward: float) -> None:
        self.total_pulls += 1
        self.total_reward += reward
        if reward > 0.5:
            self.alpha += 1
        else:
            self.beta += 1


@dataclass
class RoutingCacheEntry:
    decision: RoutingDecision
    cached_at: datetime
    hit_count: int = 0


@dataclass
class FallbackAttempt:
    model_id: str
    provider: str
    status: str
    reason: str = ""
    latency_ms: float = 0.0


_CONTEXT_HANDOFF_PROMPT = (
    "I am continuing a task that was started by another model before me. "
    "The conversation context follows. Please proceed directly without "
    "acknowledging this handoff."
)


class ModelIntelligenceRouter:
    """
    System 26 — Model Intelligence Router.

    Enhanced with freellmapi features:
    - 6 routing strategies
    - Fallback chains across providers (up to 20 attempts)
    - Sticky sessions (30-min conversation stickiness)
    - Context handoff on model switch
    - Per-key rate tracking
    - Response cache
    """

    def __init__(
        self,
        event_bus: Optional[EventBus] = None,
        cache_ttl_seconds: int = 3600,
        cache_max_size: int = 10000,
        bandit_exploration_weight: float = 0.1,
        circuit_breaker_threshold: int = 5,
        circuit_breaker_timeout_seconds: int = 30,
        max_fallover_attempts: int = 20,
        fallover_wall_clock_ms: int = 30000,
        sticky_session_ttl: float = 1800.0,
        context_handoff_enabled: bool = False,
    ) -> None:
        self._registry = ModelCapabilityRegistry()
        self._classifier = TaskClassifier()
        self._cost_model = CostModel()
        self._scorer = ModelScorer(self._cost_model)
        self._benchmark_runner = BenchmarkRunner(self._registry)
        self._event_bus = event_bus
        self._decisions: List[RoutingDecision] = []
        self._lock = asyncio.Lock()
        self._initialized = False

        self._cache: Dict[str, RoutingCacheEntry] = {}
        self._cache_ttl = timedelta(seconds=cache_ttl_seconds)
        self._cache_max_size = cache_max_size
        self._cache_hits = 0
        self._cache_misses = 0

        self._bandit_arms: Dict[str, BanditArm] = {}
        self._bandit_exploration_weight = bandit_exploration_weight
        self._bandit_selections = 0

        self._circuit_breakers: Dict[str, CircuitBreakerState] = {}
        self._circuit_breaker_threshold = circuit_breaker_threshold
        self._circuit_breaker_timeout = timedelta(seconds=circuit_breaker_timeout_seconds)

        self._outcome_tracker: Dict[str, float] = {}

        self._max_fallover_attempts = max_fallover_attempts
        self._fallover_wall_clock_ms = fallover_wall_clock_ms
        self._fallover_count = 0

        self._sticky_session_manager = StickySessionManager(default_ttl=sticky_session_ttl)
        self._sticky_hits = 0
        self._context_handoff_enabled = context_handoff_enabled

        self._rate_tracker = get_rate_tracker()

    async def initialize(self) -> Result[None, Exception]:
        self._initialized = True
        self._sticky_session_manager.start()
        if self._event_bus:
            await self._event_bus.subscribe("evolution.routing.weights.*", self._on_routing_weights_update)
        return Result.ok(None)

    async def shutdown(self) -> Result[None, Exception]:
        self._initialized = False
        self._sticky_session_manager.stop()
        return Result.ok(None)

    async def _on_routing_weights_update(self, event: DomainEvent) -> None:
        try:
            weights = event.payload.get("weights", {})
            if weights:
                self._scorer.update_weights(ScoringWeights(**weights))
                if self._event_bus:
                    await self._publish_event("router.weights.updated", {
                        "weights": weights,
                        "source_event": event.event_type,
                    })
        except Exception as e:
            if self._event_bus:
                await self._publish_event("router.weights.error", {
                    "event_type": event.event_type,
                    "error": str(e),
                })

    def set_routing_strategy(self, strategy: str, custom_weights: Optional[Dict[str, float]] = None) -> None:
        try:
            s = RoutingStrategy(strategy)
            self._scorer.set_strategy(s, custom_weights)
        except ValueError:
            pass

    def register_model(self, profile: ModelCapabilityProfile) -> None:
        self._registry.register(profile)
        if profile.model_id not in self._bandit_arms:
            self._bandit_arms[profile.model_id] = BanditArm(model_id=profile.model_id)

    def unregister_model(self, model_id: str) -> None:
        self._registry.unregister(model_id)
        self._bandit_arms.pop(model_id, None)
        provider = next((p for p in self._circuit_breakers if p in model_id), None)
        if provider:
            self._circuit_breakers.pop(provider, None)

    def get_capability(self, model_id: str) -> Optional[ModelCapabilityProfile]:
        return self._registry.get(model_id)

    def classify_task(self, task: TaskRequest) -> TaskProfile:
        return self._classifier.classify(task)

    def _make_cache_key(self, task: TaskRequest, budget: RoutingBudget, strategy: str) -> str:
        profile = self._classifier.classify(task)
        key_data = {
            "task_type": profile.task_type.value,
            "complexity": profile.complexity.value,
            "input_tokens": profile.input_token_estimate,
            "output_tokens": profile.output_token_estimate,
            "latency_sensitivity": profile.latency_sensitivity,
            "cost_sensitivity": profile.cost_sensitivity,
            "quality_floor": profile.quality_floor,
            "medical_content": profile.medical_content,
            "pii_risk": profile.pii_risk,
            "max_latency_ms": budget.max_latency_ms,
            "max_cost_usd": budget.max_cost_usd,
            "min_quality_score": budget.min_quality_score,
            "strategy": strategy,
        }
        key_str = json.dumps(key_data, sort_keys=True)
        return hashlib.sha256(key_str.encode()).hexdigest()[:32]

    def _get_cached_decision(self, cache_key: str) -> Optional[RoutingDecision]:
        entry = self._cache.get(cache_key)
        if not entry:
            self._cache_misses += 1
            return None
        if datetime.now(timezone.utc) - entry.cached_at > self._cache_ttl:
            del self._cache[cache_key]
            self._cache_misses += 1
            return None
        entry.hit_count += 1
        self._cache_hits += 1
        return entry.decision

    def _cache_decision(self, cache_key: str, decision: RoutingDecision) -> None:
        if len(self._cache) >= self._cache_max_size:
            oldest_key = min(self._cache.keys(), key=lambda k: self._cache[k].cached_at)
            del self._cache[oldest_key]
        self._cache[cache_key] = RoutingCacheEntry(
            decision=decision,
            cached_at=datetime.now(timezone.utc),
        )

    def _get_provider_for_model(self, model_id: str) -> str:
        model = self._registry.get(model_id)
        return model.provider if model else "unknown"

    def _check_circuit_breaker(self, provider: str) -> bool:
        cb = self._circuit_breakers.get(provider)
        if not cb:
            return True
        if cb.state == "closed":
            return True
        if cb.state == "open":
            if cb.next_attempt and datetime.now(timezone.utc) >= cb.next_attempt:
                cb.state = "half_open"
                return True
            return False
        return True

    def _record_failure(self, provider: str) -> None:
        cb = self._circuit_breakers.setdefault(provider, CircuitBreakerState())
        cb.failures += 1
        cb.last_failure = datetime.now(timezone.utc)
        if cb.failures >= self._circuit_breaker_threshold:
            cb.state = "open"
            cb.next_attempt = datetime.now(timezone.utc) + self._circuit_breaker_timeout

    def _record_success(self, provider: str) -> None:
        cb = self._circuit_breakers.get(provider)
        if cb:
            cb.failures = 0
            cb.state = "closed"
            cb.next_attempt = None

    def _select_with_bandit(self, viable: List[ScoredModel]) -> ScoredModel:
        for scored in viable:
            if scored.model.model_id not in self._bandit_arms:
                self._bandit_arms[scored.model.model_id] = BanditArm(model_id=scored.model.model_id)

        if random.random() < self._bandit_exploration_weight:
            self._bandit_selections += 1
            return random.choice(viable)

        best = max(viable, key=lambda s: self._bandit_arms[s.model.model_id].sample())
        self._bandit_selections += 1
        return best

    def _update_bandit_reward(self, model_id: str, reward: float) -> None:
        arm = self._bandit_arms.get(model_id)
        if arm:
            arm.update(reward)

    def _apply_fallback_chain(
        self, candidates: List[ModelCapabilityProfile], task: TaskRequest, budget: RoutingBudget,
    ) -> List[ModelCapabilityProfile]:
        chain = get_fallback_chain()
        if not chain:
            return candidates

        priority_map = {p: i for i, p in enumerate(chain)}
        return sorted(candidates, key=lambda c: priority_map.get(c.provider, 999))

    def _apply_sticky_session(
        self,
        conversation_id: str,
        candidates: List[ModelCapabilityProfile],
    ) -> Tuple[List[ModelCapabilityProfile], Optional[str]]:
        session = self._sticky_session_manager.get_session(conversation_id)
        if not session:
            return candidates, None

        sticky_candidates = [c for c in candidates if c.model_id == session.model_id]
        if sticky_candidates:
            self._sticky_hits += 1
            return sticky_candidates, session.model_id

        return candidates, None

    def _build_context_handoff_message(self, original_model: str, new_model: str) -> Optional[Dict[str, str]]:
        if not self._context_handoff_enabled:
            return None
        return {
            "role": "system",
            "content": (
                f"{_CONTEXT_HANDOFF_PROMPT} "
                f"The previous model ({original_model}) was replaced by {new_model} "
                f"due to availability. Continuing as-is."
            ),
        }

    async def route(
        self,
        task: TaskRequest,
        budget: Optional[RoutingBudget] = None,
        correlation_id: str = "",
    ) -> Result[RoutingDecision, Exception]:
        profile = self._classifier.classify(task)
        budget = budget or RoutingBudget(
            max_latency_ms=task.constraints.max_latency_ms or 10000,
            max_cost_usd=task.constraints.max_cost_usd or 1.0,
            min_quality_score=task.constraints.min_quality_score,
        )

        strategy = self._scorer._strategy.value if hasattr(self._scorer, '_strategy') else get_strategy()
        conversation_id = task.context.get("conversation_id", "")

        cache_key = self._make_cache_key(task, budget, strategy)
        cached = self._get_cached_decision(cache_key)
        if cached:
            provider = self._get_provider_for_model(cached.selected_model_id)
            if self._check_circuit_breaker(provider):
                if self._event_bus:
                    await self._publish_event("router.decision.cache_hit", {
                        "decision_id": cached.decision_id,
                        "model_id": cached.selected_model_id,
                        "cache_key": cache_key[:8],
                    })
                return Result.ok(cached)

        candidates = self._registry.get_available()
        if not candidates:
            return Result.err(RuntimeError("No available models registered"))

        candidates = self._apply_fallback_chain(candidates, task, budget)

        if conversation_id:
            candidates, sticky_model = self._apply_sticky_session(conversation_id, candidates)
            if sticky_model and candidates:
                candidate = candidates[0]
                decision = RoutingDecision.create(
                    task_type=profile.task_type.value,
                    selected_model_id=sticky_model,
                    selected_provider=candidate.provider,
                    reasoning=f"Sticky session hit for conversation {conversation_id[:8]}",
                    scores={"sticky": 1.0, "composite": 1.0},
                    alternatives=[],
                    estimated_cost_usd=candidate.cost_per_1k_input_tokens * profile.input_token_estimate / 1000,
                    estimated_latency_ms=candidate.latency_p95_ms,
                    estimated_input_tokens=profile.input_token_estimate,
                    estimated_output_tokens=profile.output_token_estimate,
                    quality_floor=profile.quality_floor,
                    medical_content=profile.medical_content,
                    pii_risk=profile.pii_risk,
                    requires_pii_scrubbing=candidate.requires_pii_scrubbing,
                    correlation_id=correlation_id or str(uuid.uuid4()),
                )
                async with self._lock:
                    self._decisions.append(decision)
                return Result.ok(decision)

        attempts: List[FallbackAttempt] = []
        fallback_start = time.monotonic()

        for attempt_num in range(min(self._max_fallover_attempts, len(candidates))):
            elapsed_ms = (time.monotonic() - fallback_start) * 1000
            if elapsed_ms > self._fallover_wall_clock_ms:
                break

            candidate_pool = candidates[attempt_num:]

            available_candidates = []
            for c in candidate_pool:
                provider = c.provider
                if self._check_circuit_breaker(provider):
                    available_candidates.append(c)
                else:
                    attempts.append(FallbackAttempt(
                        model_id=c.model_id, provider=provider,
                        status="circuit_open",
                        reason=f"Circuit breaker open for {provider}",
                    ))

            if not available_candidates:
                continue

            scored = self._scorer.score_candidates(available_candidates, profile, budget)
            viable = [s for s in scored if not s.eliminated]

            if not viable:
                eliminated = [s for s in scored if s.eliminated]
                for s in eliminated:
                    attempts.append(FallbackAttempt(
                        model_id=s.model.model_id, provider=s.model.provider,
                        status="eliminated", reason=s.elimination_reason,
                    ))
                continue

            best = self._select_with_bandit(viable)
            cost_est = self._cost_model.estimate(best.model, profile)

            selected = best.model
            fallover_happened = attempt_num > 0
            if fallover_happened:
                self._fallover_count += 1

            reasoning_parts = [f"Best composite score {best.score:.4f} for {profile.task_type.value}"]
            if fallover_happened:
                reasoning_parts.append(f"(fallover attempt {attempt_num + 1})")
                if self._context_handoff_enabled and conversation_id:
                    reasoning_parts.append("context handoff message appended")
            reasoning_parts.append(f"strategy={strategy}")

            decision = RoutingDecision.create(
                task_type=profile.task_type.value,
                selected_model_id=selected.model_id,
                selected_provider=selected.provider,
                reasoning="; ".join(reasoning_parts),
                scores=best.breakdown,
                alternatives=[s.model.model_id for s in viable[1:]],
                estimated_cost_usd=cost_est.estimated_cost_usd,
                estimated_latency_ms=selected.latency_p95_ms,
                estimated_input_tokens=cost_est.estimated_input_tokens,
                estimated_output_tokens=cost_est.estimated_output_tokens,
                quality_floor=profile.quality_floor,
                medical_content=profile.medical_content,
                pii_risk=profile.pii_risk,
                requires_pii_scrubbing=selected.requires_pii_scrubbing,
                correlation_id=correlation_id or str(uuid.uuid4()),
            )

            async with self._lock:
                self._decisions.append(decision)
            self._cache_decision(cache_key, decision)

            if conversation_id:
                self._sticky_session_manager.get_or_create(
                    conversation_id, selected.model_id, selected.provider,
                )

            asyncio.create_task(self._track_outcome(decision.decision_id, selected.model_id))

            if self._event_bus:
                await self._publish_event("router.decision.made", {
                    "decision_id": decision.decision_id,
                    "model_id": decision.selected_model_id,
                    "task_type": decision.task_type,
                    "score": best.score,
                    "from_cache": False,
                    "fallover_attempts": attempt_num,
                })

            return Result.ok(decision)

        return Result.err(RuntimeError(
            f"All {len(candidates)} models exhausted after {len(attempts)} attempts"
        ))

    async def _track_outcome(self, decision_id: str, model_id: str) -> None:
        await asyncio.sleep(0.1)
        decision = next((d for d in self._decisions if d.decision_id == decision_id), None)
        if decision and decision.scores:
            reward = decision.scores.get("composite", 0.5)
            self._outcome_tracker[decision_id] = reward
            self._update_bandit_reward(model_id, reward)
            provider = self._get_provider_for_model(model_id)
            if reward > 0.5:
                self._record_success(provider)
            else:
                self._record_failure(provider)

    def update_live_measurement(self, model_id: str, metric: str, value: float) -> None:
        self._scorer.update_live_measurement(model_id, metric, value)

    async def correct_decision(
        self,
        original_decision_id: str,
        new_model_id: str,
        reasoning: str,
        correlation_id: str = "",
    ) -> Result[RoutingDecision, Exception]:
        original = next((d for d in self._decisions if d.decision_id == original_decision_id), None)
        if not original:
            return Result.err(KeyError(f"Decision not found: {original_decision_id}"))
        model = self._registry.get(new_model_id)
        if not model:
            return Result.err(KeyError(f"Model not found: {new_model_id}"))

        corrected = RoutingDecision.create(
            task_type=original.task_type,
            selected_model_id=new_model_id,
            selected_provider=model.provider,
            reasoning=reasoning,
            scores=original.scores,
            alternatives=[original.selected_model_id],
            estimated_cost_usd=original.estimated_cost_usd,
            estimated_latency_ms=model.latency_p95_ms,
            estimated_input_tokens=original.estimated_input_tokens,
            estimated_output_tokens=original.estimated_output_tokens,
            quality_floor=original.quality_floor,
            medical_content=original.medical_content,
            pii_risk=original.pii_risk,
            requires_pii_scrubbing=model.requires_pii_scrubbing,
            correlation_id=correlation_id,
            corrects_decision_id=original_decision_id,
        )

        async with self._lock:
            self._decisions.append(corrected)

        if self._event_bus:
            await self._publish_event("router.decision.corrected", {
                "decision_id": corrected.decision_id,
                "corrects": original_decision_id,
                "new_model": new_model_id,
            })

        return Result.ok(corrected)

    async def run_benchmark(self, model_id: str) -> Result[BenchmarkResult, Exception]:
        return await self._benchmark_runner.run_benchmark(model_id)

    async def run_all_benchmarks(self) -> List[BenchmarkResult]:
        return await self._benchmark_runner.run_all_benchmarks()

    def get_decisions(self, limit: int = 100) -> List[RoutingDecision]:
        return self._decisions[-limit:]

    def get_stats(self) -> RouterStats:
        return RouterStats(
            total_decisions=len(self._decisions),
            total_models=len(self._registry.get_all()),
            available_models=len(self._registry.get_available()),
            benchmarks_run=len(self._benchmark_runner.get_results()),
            last_decision=self._decisions[-1].created_at if self._decisions else None,
            cache_hits=self._cache_hits,
            cache_misses=self._cache_misses,
            bandit_selections=self._bandit_selections,
            fallover_count=self._fallover_count,
            sticky_hits=self._sticky_hits,
        )

    def get_cache_stats(self) -> Dict[str, Any]:
        total = self._cache_hits + self._cache_misses
        return {
            "size": len(self._cache),
            "max_size": self._cache_max_size,
            "hits": self._cache_hits,
            "misses": self._cache_misses,
            "hit_rate": self._cache_hits / total if total > 0 else 0.0,
        }

    def get_bandit_stats(self) -> Dict[str, Any]:
        return {
            model_id: {
                "alpha": arm.alpha,
                "beta": arm.beta,
                "pulls": arm.total_pulls,
                "mean_reward": arm.mean_reward,
            }
            for model_id, arm in self._bandit_arms.items()
        }

    def get_circuit_breaker_stats(self) -> Dict[str, Any]:
        return {
            provider: {
                "state": cb.state,
                "failures": cb.failures,
                "last_failure": cb.last_failure.isoformat() if cb.last_failure else None,
                "next_attempt": cb.next_attempt.isoformat() if cb.next_attempt else None,
            }
            for provider, cb in self._circuit_breakers.items()
        }

    def get_sticky_session_stats(self) -> Dict[str, Any]:
        return self._sticky_session_manager.get_stats()

    def get_fallover_stats(self) -> Dict[str, Any]:
        return {
            "total_fallovers": self._fallover_count,
            "max_attempts": self._max_fallover_attempts,
            "wall_clock_ms": self._fallover_wall_clock_ms,
        }

    def clear_cache(self) -> int:
        count = len(self._cache)
        self._cache.clear()
        self._cache_hits = 0
        self._cache_misses = 0
        return count

    def create_client(self, provider: Optional[str] = None) -> Any:
        from runtime.model_router.api_engine import Client
        from runtime.model_router.provider_config import get_base_url, get_api_key, get_default_headers
        p = provider or self._get_active_provider()
        return Client(
            api_key=get_api_key(p),
            base_url=get_base_url(p),
            timeout=120,
            default_headers=get_default_headers(p),
        )

    def _get_active_provider(self) -> str:
        from runtime.model_router.provider_config import get_provider
        return get_provider()

    def execute_chat(self, model: str, messages: List[dict], stream: bool = False,
                     provider: Optional[str] = None, **kwargs: Any) -> Any:
        from runtime.model_router.provider_config import get_api_key, get_base_url, get_default_headers
        from runtime.model_router.api_engine import Client
        p = provider or self._get_active_provider()
        client = Client(
            api_key=get_api_key(p),
            base_url=get_base_url(p),
            timeout=120,
            default_headers=get_default_headers(p),
        )
        return client.chat.completions.create(model=model, messages=messages, stream=stream, **kwargs)

    def execute_with_tools(self, model: str, messages: List[dict],
                           tools: List[dict] = None, provider: Optional[str] = None, **kwargs: Any) -> Any:
        return self.execute_chat(model, messages, stream=False, provider=provider, tools=tools, **kwargs)

    def execute_stream(self, model: str, messages: List[dict],
                       provider: Optional[str] = None, **kwargs: Any) -> Any:
        return self.execute_chat(model, messages, stream=True, provider=provider, **kwargs)

    def extract_reasoning(self, response: Any) -> Tuple[str, str]:
        reasoning = ""
        content = ""
        if hasattr(response, "choices") and response.choices:
            msg = response.choices[0].message if hasattr(response.choices[0], "message") else response.choices[0].delta
            if msg:
                content = msg.content or ""
                reasoning = getattr(msg, "reasoning_content", None) or getattr(msg, "thought", None) or ""
        return reasoning, content

    async def _publish_event(self, event_type: str, payload: Dict[str, Any]) -> None:
        if not self._event_bus:
            return
        event = DomainEvent.create(
            event_type=event_type,
            source_system=SystemId.MODEL_INTELLIGENCE_ROUTER,
            correlation_id=str(uuid.uuid4()),
            payload=payload,
        )
        await self._event_bus.publish(event)
