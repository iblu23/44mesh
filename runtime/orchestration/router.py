"""
runtime/orchestration/router.py
Intelligent agent routing with skill matching and cost optimization.

Implements:
- Semantic skill matching using embeddings
- Multi-factor routing scoring
- Load-aware agent selection
- Token consumption optimization
- Fallback routing for resilience
"""

from __future__ import annotations

import math
import threading
import time
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

from runtime.interfaces import Result
from runtime.orchestration.contracts import (
    AgentCapability,
    AgentManifest,
    RoutingDecision,
    RoutingScore,
    TaskContract,
)
from core.utils import stable_text_embedding


# =============================================================================
# Skill Embeddings
# =============================================================================

class SkillMatcher:
    """Semantic skill matching using deterministic local embeddings.

    Matches task requirements to agent capabilities using cosine similarity.
    """

    def __init__(self, dimensions: int = 256) -> None:
        self.dimensions = dimensions
        self._cache: Dict[str, List[float]] = {}
        self._lock = threading.Lock()

    def _embed(self, text: str) -> List[float]:
        """Generate deterministic embedding for text.

        Delegates to core.utils.stable_text_embedding (S2.4 deduplication).
        """
        if text in self._cache:
            return self._cache[text]

        vector = stable_text_embedding(text, self.dimensions)

        with self._lock:
            self._cache[text] = vector

        return vector

    def similarity(self, text_a: str, text_b: str) -> float:
        """Calculate cosine similarity between two texts."""
        vec_a = self._embed(text_a)
        vec_b = self._embed(text_b)

        dot = sum(a * b for a, b in zip(vec_a, vec_b))
        mag_a = math.sqrt(sum(a * a for a in vec_a))
        mag_b = math.sqrt(sum(b * b for b in vec_b))

        if mag_a == 0 or mag_b == 0:
            return 0.0

        return dot / (mag_a * mag_b)

    def match_capability(
        self,
        task_description: str,
        capability: AgentCapability,
    ) -> float:
        """Match task to capability, returning score 0-1."""
        # Match against capability name
        name_sim = self.similarity(task_description, capability.name)

        # Match against description
        desc_sim = self.similarity(task_description, capability.description)

        # Weighted combination
        return name_sim * 0.6 + desc_sim * 0.4


# =============================================================================
# Agent Registry
# =============================================================================

@dataclass
class AgentStatus:
    """Current status of an agent."""

    agent_id: str
    healthy: bool
    current_load: int  # Active tasks
    max_capacity: int
    last_heartbeat: float
    error_count: int = 0

    @property
    def availability(self) -> float:
        """Calculate availability score 0-1."""
        if not self.healthy:
            return 0.0
        if self.current_load >= self.max_capacity:
            return 0.0
        return 1.0 - (self.current_load / self.max_capacity)

    @property
    def is_available(self) -> bool:
        """Check if agent can accept new tasks."""
        return self.availability > 0.2


class AgentRegistry:
    """Registry of available agents and their status."""

    def __init__(self) -> None:
        self._manifests: Dict[str, AgentManifest] = {}
        self._status: Dict[str, AgentStatus] = {}
        self._contracts: Dict[str, any] = {}  # Agent contracts
        self._lock = threading.Lock()

    def register(self, manifest: AgentManifest) -> None:
        """Register an agent manifest."""
        with self._lock:
            self._manifests[manifest.agent_id] = manifest
            self._status[manifest.agent_id] = AgentStatus(
                agent_id=manifest.agent_id,
                healthy=True,
                current_load=0,
                max_capacity=manifest.max_concurrent_tasks,
                last_heartbeat=time.monotonic(),
            )

    def unregister(self, agent_id: str) -> None:
        """Unregister an agent."""
        with self._lock:
            self._manifests.pop(agent_id, None)
            self._status.pop(agent_id, None)

    def update_status(self, status: AgentStatus) -> None:
        """Update agent status."""
        with self._lock:
            self._status[status.agent_id] = status

    def get_manifest(self, agent_id: str) -> Optional[AgentManifest]:
        """Get agent manifest by ID."""
        return self._manifests.get(agent_id)

    def get_status(self, agent_id: str) -> Optional[AgentStatus]:
        """Get agent status by ID."""
        return self._status.get(agent_id)

    def find_agents_with_capability(self, capability_name: str) -> List[AgentManifest]:
        """Find all agents with a specific capability."""
        results = []
        for manifest in self._manifests.values():
            if manifest.get_capability(capability_name):
                results.append(manifest)
        return results

    def get_available_agents(self) -> List[AgentManifest]:
        """Get all currently available agents."""
        available = []
        for agent_id, manifest in self._manifests.items():
            status = self._status.get(agent_id)
            if status and status.is_available:
                available.append(manifest)
        return available

    def record_task_start(self, agent_id: str) -> None:
        """Record that a task started on an agent."""
        with self._lock:
            status = self._status.get(agent_id)
            if status:
                status.current_load += 1

    def record_task_end(self, agent_id: str, success: bool) -> None:
        """Record that a task ended on an agent."""
        with self._lock:
            status = self._status.get(agent_id)
            if status:
                status.current_load = max(0, status.current_load - 1)
                if not success:
                    status.error_count += 1


# =============================================================================
# Cost Model
# =============================================================================

@dataclass
class CostModel:
    """Cost model for token consumption optimization."""

    input_token_cost: float = 0.00001  # Cost per input token
    output_token_cost: float = 0.00003  # Cost per output token
    latency_cost_per_ms: float = 0.000001  # Cost per ms of latency

    def calculate_cost(
        self,
        input_tokens: int,
        output_tokens: int,
        duration_ms: int,
    ) -> float:
        """Calculate total cost."""
        return (
            input_tokens * self.input_token_cost +
            output_tokens * self.output_token_cost +
            duration_ms * self.latency_cost_per_ms
        )

    def score_efficiency(
        self,
        input_tokens: int,
        output_tokens: int,
        duration_ms: int,
        output_quality: float = 1.0,
    ) -> float:
        """Score efficiency (higher = more efficient).

        Considers tokens per unit of quality output.
        """
        if output_tokens == 0 or output_quality == 0:
            return 0.0

        # Cost per quality unit
        cost = self.calculate_cost(input_tokens, output_tokens, duration_ms)
        quality_adjusted_cost = cost / output_quality

        # Invert and normalize (assuming 1.0 is good cost)
        efficiency = 1.0 / (1.0 + quality_adjusted_cost)

        return min(1.0, efficiency)


# =============================================================================
# Routing Engine
# =============================================================================

class RoutingEngine:
    """Intelligent routing engine for agent selection."""

    def __init__(
        self,
        registry: AgentRegistry,
        skill_matcher: Optional[SkillMatcher] = None,
        cost_model: Optional[CostModel] = None,
    ) -> None:
        self.registry = registry
        self.skill_matcher = skill_matcher or SkillMatcher()
        self.cost_model = cost_model or CostModel()
        self._routing_history: List[RoutingDecision] = []
        self._lock = threading.Lock()

    def route(
        self,
        task: TaskContract,
        fallback: bool = True,
    ) -> Result[RoutingDecision, str]:
        """Route a task to the optimal agent."""
        candidates = self._find_candidates(task)

        if not candidates:
            if fallback:
                # Try to find any available agent
                candidates = self.registry.get_available_agents()
            if not candidates:
                return Result.err(f"No agents available for task {task.task_id}")

        # Score all candidates
        scored: List[Tuple[AgentManifest, RoutingScore]] = []
        for agent in candidates:
            score = self._score_agent(agent, task)
            scored.append((agent, score))

        # Sort by total score descending
        scored.sort(key=lambda x: x[1].total_score, reverse=True)

        # Select best
        best_agent, best_score = scored[0]

        # Get capability
        capability = self._select_capability(best_agent, task)

        # Calculate estimates
        if capability:
            estimated_tokens = capability.estimated_tokens_in + capability.estimated_tokens_out
            estimated_duration = capability.average_duration_ms
        else:
            estimated_tokens = task.estimated_tokens or 1000
            estimated_duration = 5000

        # Build alternatives list
        alternatives = [
            (agent.agent_id, score)
            for agent, score in scored[1:5]  # Top 4 alternatives
        ]

        decision = RoutingDecision(
            task_id=task.task_id,
            selected_agent_id=best_agent.agent_id,
            selected_capability=capability.name if capability else "",
            score=best_score,
            alternatives=alternatives,
            reasoning=self._generate_reasoning(best_agent, best_score, task),
            estimated_tokens=estimated_tokens,
            estimated_duration_ms=estimated_duration,
            confidence=best_score.total_score,
        )

        with self._lock:
            self._routing_history.append(decision)

        return Result.ok(decision)

    def _find_candidates(self, task: TaskContract) -> List[AgentManifest]:
        """Find candidate agents for a task."""
        candidates: List[AgentManifest] = []

        # Find agents with required capabilities
        for cap_name in task.required_capabilities:
            agents = self.registry.find_agents_with_capability(cap_name)
            candidates.extend(agents)

        # Remove duplicates while preserving order
        seen: Set[str] = set()
        unique = []
        for agent in candidates:
            if agent.agent_id not in seen:
                seen.add(agent.agent_id)
                unique.append(agent)

        # Filter to available agents
        available = [
            agent for agent in unique
            if self.registry.get_status(agent.agent_id) and
            self.registry.get_status(agent.agent_id).is_available
        ]

        return available

    def _score_agent(
        self,
        agent: AgentManifest,
        task: TaskContract,
    ) -> RoutingScore:
        """Calculate routing score for an agent."""
        # Capability match
        capability_score = 0.0
        for cap_name in task.required_capabilities:
            cap = agent.get_capability(cap_name)
            if cap:
                capability_score += 1.0
            else:
                # Try semantic match
                for agent_cap in agent.capabilities:
                    sim = self.skill_matcher.match_capability(task.description, agent_cap)
                    if sim > 0.7:
                        capability_score += sim * 0.5

        capability_score = min(1.0, capability_score / max(len(task.required_capabilities), 1))

        # Skill match (semantic)
        skill_score = 0.0
        for cap in agent.capabilities:
            sim = self.skill_matcher.match_capability(task.description, cap)
            skill_score = max(skill_score, sim)

        # Cost efficiency
        best_cap = self._select_capability(agent, task)
        if best_cap:
            cost_score = self.cost_model.score_efficiency(
                best_cap.estimated_tokens_in,
                best_cap.estimated_tokens_out,
                best_cap.average_duration_ms,
                best_cap.success_rate,
            )
        else:
            cost_score = 0.5

        # Reliability
        status = self.registry.get_status(agent.agent_id)
        if status:
            # Fewer errors = higher reliability
            reliability = max(0.0, 1.0 - (status.error_count * 0.1))
        else:
            reliability = 0.8  # Default for new agents

        # Availability
        availability = status.availability if status else 0.0

        # Latency (inverse)
        if best_cap:
            # Normalize: <100ms = 1.0, >10000ms = 0.0
            latency = max(0.0, 1.0 - (best_cap.average_duration_ms / 10000))
        else:
            latency = 0.5

        # Priority bonus
        priority_bonus = min(1.0, agent.priority / 100)

        return RoutingScore(
            capability_match=capability_score,
            skill_match=skill_score,
            cost_efficiency=cost_score,
            reliability=reliability,
            availability=availability,
            latency=latency,
            priority_bonus=priority_bonus,
        )

    def _select_capability(
        self,
        agent: AgentManifest,
        task: TaskContract,
    ) -> Optional[AgentCapability]:
        """Select best capability from agent for task."""
        best: Optional[AgentCapability] = None
        best_score = 0.0

        for cap in agent.capabilities:
            # Exact match preferred
            if cap.name in task.required_capabilities:
                return cap  # Exact match

            # Semantic match
            score = self.skill_matcher.match_capability(task.description, cap)
            if score > best_score:
                best_score = score
                best = cap

        return best

    def _generate_reasoning(
        self,
        agent: AgentManifest,
        score: RoutingScore,
        task: TaskContract,
    ) -> str:
        """Generate human-readable routing reasoning."""
        reasons = []

        if score.capability_match >= 0.8:
            reasons.append(f"Strong capability match ({score.capability_match:.0%})")
        elif score.capability_match >= 0.5:
            reasons.append(f"Partial capability match ({score.capability_match:.0%})")

        if score.reliability >= 0.9:
            reasons.append("High reliability history")

        if score.availability >= 0.8:
            reasons.append("Good availability")

        if score.latency >= 0.8:
            reasons.append("Low latency profile")

        if score.cost_efficiency >= 0.7:
            reasons.append("Cost efficient")

        if agent.priority > 0:
            reasons.append(f"Priority agent (level {agent.priority})")

        if not reasons:
            reasons.append(f"Best available option (score: {score.total_score:.0%})")

        return "; ".join(reasons)

    def get_routing_stats(self) -> Dict[str, any]:
        """Get routing statistics."""
        with self._lock:
            if not self._routing_history:
                return {}

            decisions = self._routing_history

            return {
                "total_routes": len(decisions),
                "avg_confidence": sum(d.confidence for d in decisions) / len(decisions),
                "high_confidence_routes": sum(1 for d in decisions if d.is_confident),
                "top_agents": self._get_top_agents(),
            }

    def _get_top_agents(self, n: int = 5) -> List[Tuple[str, int]]:
        """Get most frequently selected agents."""
        counts: Dict[str, int] = {}
        for decision in self._routing_history:
            counts[decision.selected_agent_id] = counts.get(decision.selected_agent_id, 0) + 1

        return sorted(counts.items(), key=lambda x: x[1], reverse=True)[:n]
