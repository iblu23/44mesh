"""
runtime/evolution/optimization.py
Optimization for routing and workflows.

Implements:
- Routing optimization based on performance data
- Workflow optimization recommendations
- Token efficiency improvements
- Success rate improvements
- Quantum-inspired multi-path optimization (Section 5.1)
"""

from __future__ import annotations

import math
import random
import statistics
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Set, Tuple, Callable

from runtime.interfaces import Result


# =============================================================================
# Optimization Types
# =============================================================================

class OptimizationType(str, Enum):
    """Types of optimization."""

    ROUTING = "routing"           # Agent routing improvements
    WORKFLOW = "workflow"         # Workflow structure improvements
    TOKEN_EFFICIENCY = "token_efficiency"  # Reduce token usage
    LATENCY = "latency"           # Reduce response time
    RELIABILITY = "reliability"   # Improve success rate
    COST = "cost"                 # Reduce cost
    QUALITY = "quality"           # Improve output quality


# =============================================================================
# Optimization Recommendation
# =============================================================================

@dataclass
class OptimizationRecommendation:
    """A specific optimization recommendation."""

    recommendation_id: str
    optimization_type: OptimizationType
    priority: str  # high, medium, low
    title: str
    description: str
    current_value: float
    target_value: float
    expected_improvement: float  # percentage
    affected_components: Set[str]
    implementation_steps: List[str] = field(default_factory=list)
    risks: List[str] = field(default_factory=list)
    effort_estimate: str = ""  # small, medium, large

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "id": self.recommendation_id,
            "type": self.optimization_type.value,
            "priority": self.priority,
            "title": self.title,
            "current": self.current_value,
            "target": self.target_value,
            "improvement": f"{self.expected_improvement:.1f}%",
            "effort": self.effort_estimate,
        }


# =============================================================================
# Routing Optimizer
# =============================================================================

class RoutingOptimizer:
    """Optimizes agent routing based on performance data."""

    def __init__(self) -> None:
        self.agent_performance: Dict[str, Dict[str, Any]] = {}
        self.routing_history: List[Dict[str, Any]] = []

    def record_routing(
        self,
        task_type: str,
        selected_agent: str,
        available_agents: List[str],
        outcome: Dict[str, Any],
    ) -> None:
        """Record a routing decision and outcome."""
        self.routing_history.append({
            "task_type": task_type,
            "selected_agent": selected_agent,
            "available_agents": available_agents,
            "outcome": outcome,
            "timestamp": outcome.get("timestamp"),
        })

        # Update agent performance
        if selected_agent not in self.agent_performance:
            self.agent_performance[selected_agent] = {
                "tasks": [],
                "success_count": 0,
                "total_count": 0,
                "avg_latency": 0,
                "avg_quality": 0,
            }

        perf = self.agent_performance[selected_agent]
        perf["tasks"].append(task_type)
        perf["total_count"] += 1

        if outcome.get("success", False):
            perf["success_count"] += 1

    def analyze_routing_patterns(self) -> Dict[str, Any]:
        """Analyze routing patterns for optimization opportunities."""
        analysis = {
            "suboptimal_routes": [],
            "underutilized_agents": [],
            "overloaded_agents": [],
            "task_agent_mapping": {},
        }

        # Calculate success rates by agent
        agent_success_rates = {}
        for agent_id, perf in self.agent_performance.items():
            if perf["total_count"] > 0:
                rate = perf["success_count"] / perf["total_count"]
                agent_success_rates[agent_id] = rate

        # Find underutilized agents (low usage but high success rate)
        for agent_id, perf in self.agent_performance.items():
            if perf["total_count"] < 10 and agent_success_rates.get(agent_id, 0) > 0.9:
                analysis["underutilized_agents"].append({
                    "agent_id": agent_id,
                    "success_rate": agent_success_rates[agent_id],
                    "usage_count": perf["total_count"],
                })

        # Find suboptimal routes
        for route in self.routing_history:
            selected = route["selected_agent"]
            available = route["available_agents"]
            outcome = route["outcome"]

            if not outcome.get("success", True):
                # Check if another agent might have succeeded
                better_alternatives = [
                    a for a in available
                    if a != selected and agent_success_rates.get(a, 0) > 0.8
                ]

                if better_alternatives:
                    analysis["suboptimal_routes"].append({
                        "task_type": route["task_type"],
                        "selected": selected,
                        "better_alternatives": better_alternatives,
                        "reason": "Selected agent had lower success rate",
                    })

        return analysis

    def generate_routing_recommendations(
        self,
        performance_data: Dict[str, Dict[str, Any]],
    ) -> List[OptimizationRecommendation]:
        """Generate routing optimization recommendations."""
        recommendations = []

        # Check for agents with low success rates
        for agent_id, perf in performance_data.items():
            success_rate = perf.get("success_rate", 100)

            if success_rate < 80:
                recommendations.append(OptimizationRecommendation(
                    recommendation_id=f"routing-001-{agent_id}",
                    optimization_type=OptimizationType.ROUTING,
                    priority="high" if success_rate < 60 else "medium",
                    title=f"Improve routing away from {agent_id}",
                    description=f"Agent {agent_id} has {success_rate:.1f}% success rate",
                    current_value=success_rate,
                    target_value=95.0,
                    expected_improvement=(95 - success_rate),
                    affected_components={agent_id},
                    implementation_steps=[
                        f"Review {agent_id} failure patterns",
                        "Add fallback routing rules",
                        "Consider agent retraining",
                    ],
                    effort_estimate="medium",
                ))

        # Check for latency improvements
        for agent_id, perf in performance_data.items():
            latency = perf.get("avg_latency_ms", 0)

            if latency > 5000:  # 5 seconds
                recommendations.append(OptimizationRecommendation(
                    recommendation_id=f"routing-002-{agent_id}",
                    optimization_type=OptimizationType.LATENCY,
                    priority="medium",
                    title=f"Optimize {agent_id} latency",
                    description=f"Agent {agent_id} has {latency:.0f}ms average latency",
                    current_value=latency,
                    target_value=2000.0,
                    expected_improvement=(1 - 2000 / latency) * 100,
                    affected_components={agent_id},
                    implementation_steps=[
                        f"Profile {agent_id} execution",
                        "Add caching for common queries",
                        "Consider model upgrade/downgrade",
                    ],
                    effort_estimate="large",
                ))

        return recommendations

    def suggest_routing_rules(
        self,
        task_type: str,
        performance_data: Dict[str, Dict[str, Any]],
    ) -> List[Dict[str, Any]]:
        """Suggest routing rules for a task type."""
        rules = []

        # Find best agent for this task type
        candidates = []
        for agent_id, perf in performance_data.items():
            if task_type in perf.get("task_types", []):
                score = (
                    perf.get("success_rate", 0) * 0.5 +
                    (1 / (1 + perf.get("avg_latency_ms", 1000) / 1000)) * 0.3 +
                    (1 / (1 + perf.get("avg_cost", 0.01) * 100)) * 0.2
                )
                candidates.append((agent_id, score))

        # Sort by score
        candidates.sort(key=lambda x: x[1], reverse=True)

        for agent_id, score in candidates[:3]:
            perf = performance_data[agent_id]
            rules.append({
                "task_type": task_type,
                "agent_id": agent_id,
                "priority": candidates.index((agent_id, score)),
                "expected_success_rate": perf.get("success_rate", 0),
                "conditions": ["default"],
            })

        return rules


# =============================================================================
# Workflow Optimizer
# =============================================================================

class WorkflowOptimizer:
    """Optimizes workflow structure and execution."""

    def __init__(self) -> None:
        self.workflow_executions: List[Dict[str, Any]] = []

    def record_execution(self, execution: Dict[str, Any]) -> None:
        """Record a workflow execution."""
        self.workflow_executions.append(execution)

    def analyze_workflow_patterns(self) -> Dict[str, Any]:
        """Analyze workflow execution patterns."""
        analysis = {
            "bottlenecks": [],
            "redundant_steps": [],
            "parallelization_opportunities": [],
            "error_hotspots": [],
        }

        if not self.workflow_executions:
            return analysis

        # Find bottlenecks (steps with high latency)
        step_latencies: Dict[str, List[float]] = {}
        for exec in self.workflow_executions:
            for step in exec.get("steps", []):
                step_id = step["step_id"]
                latency = step.get("duration_ms", 0)

                if step_id not in step_latencies:
                    step_latencies[step_id] = []
                step_latencies[step_id].append(latency)

        for step_id, latencies in step_latencies.items():
            avg_latency = statistics.mean(latencies)
            if avg_latency > 3000:  # 3 seconds
                analysis["bottlenecks"].append({
                    "step_id": step_id,
                    "avg_latency_ms": avg_latency,
                    "max_latency_ms": max(latencies),
                    "impact": "high" if avg_latency > 5000 else "medium",
                })

        # Find error hotspots
        step_errors: Dict[str, int] = {}
        for exec in self.workflow_executions:
            for step in exec.get("steps", []):
                if not step.get("success", True):
                    step_id = step["step_id"]
                    step_errors[step_id] = step_errors.get(step_id, 0) + 1

        for step_id, error_count in step_errors.items():
            total = sum(
                1 for exec in self.workflow_executions
                for s in exec.get("steps", [])
                if s["step_id"] == step_id
            )
            error_rate = error_count / total if total > 0 else 0

            if error_rate > 0.1:  # 10% error rate
                analysis["error_hotspots"].append({
                    "step_id": step_id,
                    "error_count": error_count,
                    "error_rate": error_rate,
                    "severity": "high" if error_rate > 0.3 else "medium",
                })

        return analysis

    def generate_workflow_recommendations(
        self,
        workflow_id: str,
    ) -> List[OptimizationRecommendation]:
        """Generate workflow optimization recommendations."""
        recommendations = []

        analysis = self.analyze_workflow_patterns()

        # Address bottlenecks
        for bottleneck in analysis["bottlenecks"]:
            recommendations.append(OptimizationRecommendation(
                recommendation_id=f"wf-001-{bottleneck['step_id']}",
                optimization_type=OptimizationType.WORKFLOW,
                priority=bottleneck["impact"],
                title=f"Optimize slow step: {bottleneck['step_id']}",
                description=f"Step averages {bottleneck['avg_latency_ms']:.0f}ms execution time",
                current_value=bottleneck["avg_latency_ms"],
                target_value=1000.0,
                expected_improvement=50.0,
                affected_components={workflow_id, bottleneck["step_id"]},
                implementation_steps=[
                    "Add caching",
                    "Precompute common results",
                    "Optimize agent selection",
                ],
                effort_estimate="medium",
            ))

        # Address error hotspots
        for hotspot in analysis["error_hotspots"]:
            recommendations.append(OptimizationRecommendation(
                recommendation_id=f"wf-002-{hotspot['step_id']}",
                optimization_type=OptimizationType.RELIABILITY,
                priority=hotspot["severity"],
                title=f"Fix unreliable step: {hotspot['step_id']}",
                description=f"Step has {hotspot['error_rate']:.1%} error rate",
                current_value=hotspot["error_rate"] * 100,
                target_value=5.0,
                expected_improvement=(hotspot["error_rate"] - 0.05) * 100,
                affected_components={workflow_id, hotspot["step_id"]},
                implementation_steps=[
                    "Add retry logic",
                    "Improve error handling",
                    "Add fallback agents",
                ],
                effort_estimate="medium",
            ))

        return recommendations

    def suggest_workflow_restructure(
        self,
        workflow_id: str,
        current_steps: List[str],
    ) -> Dict[str, Any]:
        """Suggest workflow restructuring."""
        suggestions = {
            "workflow_id": workflow_id,
            "current_steps": current_steps,
            "suggested_changes": [],
            "rationale": [],
        }

        # Check for parallelization opportunities
        # Steps that don't depend on each other can run in parallel
        if len(current_steps) > 2:
            suggestions["suggested_changes"].append({
                "type": "parallelize",
                "description": "Run independent steps in parallel",
                "potential_speedup": "30-50%",
            })
            suggestions["rationale"].append(
                "Multiple steps appear to have no dependencies"
            )

        # Check for redundant steps
        seen_steps = set()
        duplicates = []
        for step in current_steps:
            if step in seen_steps:
                duplicates.append(step)
            seen_steps.add(step)

        if duplicates:
            suggestions["suggested_changes"].append({
                "type": "deduplicate",
                "steps": duplicates,
                "description": "Remove duplicate step executions",
            })
            suggestions["rationale"].append(
                f"Steps {duplicates} appear multiple times in workflow"
            )

        return suggestions


# =============================================================================
# Optimization Engine
# =============================================================================

class OptimizationEngine:
    """Main optimization engine."""

    def __init__(self) -> None:
        self.routing_optimizer = RoutingOptimizer()
        self.workflow_optimizer = WorkflowOptimizer()
        self.recommendations: List[OptimizationRecommendation] = []
        self.strategies: Dict[str, Any] = {}

    def register_strategy(self, name: str, fn: Any) -> None:
        self.strategies[name] = fn

    def optimize(self, context: Dict[str, Any], *, target_metric: str, strategy: str) -> Dict[str, Any]:
        fn = self.strategies.get(strategy)
        if fn is None:
            return context
        return fn(context)

    def record_execution_metrics(
        self,
        metrics: Dict[str, Any],
    ) -> None:
        """Record execution metrics for analysis."""
        # Route to appropriate optimizer
        if "routing" in metrics:
            self.routing_optimizer.record_routing(
                task_type=metrics.get("task_type", ""),
                selected_agent=metrics["routing"].get("selected"),
                available_agents=metrics["routing"].get("available", []),
                outcome=metrics.get("outcome", {}),
            )

        if "workflow" in metrics:
            self.workflow_optimizer.record_execution(metrics["workflow"])

    def generate_all_recommendations(
        self,
        performance_data: Dict[str, Dict[str, Any]],
    ) -> List[OptimizationRecommendation]:
        """Generate all optimization recommendations."""
        recommendations = []

        # Routing recommendations
        routing_recs = self.routing_optimizer.generate_routing_recommendations(
            performance_data
        )
        recommendations.extend(routing_recs)

        # Workflow recommendations
        workflow_recs = self.workflow_optimizer.generate_workflow_recommendations(
            "default-workflow"
        )
        recommendations.extend(workflow_recs)

        # Token efficiency recommendations
        for agent_id, perf in performance_data.items():
            token_ratio = perf.get("token_ratio", 1.0)
            if token_ratio > 2.0:  # Output is much larger than input
                recommendations.append(OptimizationRecommendation(
                    recommendation_id=f"token-001-{agent_id}",
                    optimization_type=OptimizationType.TOKEN_EFFICIENCY,
                    priority="medium",
                    title=f"Improve {agent_id} token efficiency",
                    description=f"Token ratio {token_ratio:.1f}x is higher than optimal",
                    current_value=token_ratio,
                    target_value=1.5,
                    expected_improvement=(1 - 1.5 / token_ratio) * 100,
                    affected_components={agent_id},
                    implementation_steps=[
                        "Add output length limits",
                        "Use more concise prompting",
                        "Add summarization steps",
                    ],
                    effort_estimate="small",
                ))

        # Sort by priority and expected improvement
        priority_order = {"high": 0, "medium": 1, "low": 2}
        recommendations.sort(
            key=lambda r: (priority_order.get(r.priority, 3), -r.expected_improvement)
        )

        self.recommendations = recommendations
        return recommendations

    def get_improvement_summary(
        self,
        recommendations: List[OptimizationRecommendation],
    ) -> Dict[str, Any]:
        """Get summary of potential improvements."""
        if not recommendations:
            return {"total": 0, "potential_improvement": 0}

        by_type: Dict[str, List[float]] = {}
        by_priority: Dict[str, int] = {}

        for rec in recommendations:
            opt_type = rec.optimization_type.value
            if opt_type not in by_type:
                by_type[opt_type] = []
            by_type[opt_type].append(rec.expected_improvement)

            by_priority[rec.priority] = by_priority.get(rec.priority, 0) + 1

        return {
            "total": len(recommendations),
            "by_type": {k: len(v) for k, v in by_type.items()},
            "by_priority": by_priority,
            "avg_improvement": statistics.mean(
                r.expected_improvement for r in recommendations
            ),
            "top_recommendations": [
                r.to_dict() for r in recommendations[:5]
            ],
        }


# ---------------------------------------------------------------------------
# Additional types expected by tests
# ---------------------------------------------------------------------------

from dataclasses import dataclass as _dc
from datetime import datetime as _dt
from typing import Any as _Any, Callable as _Cb, Dict as _D, Optional as _O


@_dc
class OptimizationResult:
    optimization_id: str
    strategy: str
    target_metric: str
    before_value: float
    after_value: float
    improvement_percent: float
    applied_at: _dt


# =============================================================================
# Quantum-Inspired Multi-Path Optimization (Section 5.1)
# =============================================================================

@dataclass
class QuantumState:
    """Represents a single optimization path in superposition."""
    
    strategy_name: str
    parameters: Dict[str, Any]
    predicted_outcome: float
    probability_amplitude: float = 1.0
    phase: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "strategy": self.strategy_name,
            "parameters": self.parameters,
            "predicted_outcome": self.predicted_outcome,
            "amplitude": self.probability_amplitude,
            "phase": self.phase,
        }


@dataclass
class Superposition:
    """Quantum superposition of multiple optimization strategies."""
    
    states: List[QuantumState] = field(default_factory=list)
    
    def add_state(self, state: QuantumState) -> None:
        self.states.append(state)
    
    def normalize(self) -> None:
        """Normalize probability amplitudes to sum to 1."""
        total = sum(s.probability_amplitude ** 2 for s in self.states)
        if total > 0:
            norm = math.sqrt(total)
            for s in self.states:
                s.probability_amplitude /= norm
    
    def get_probabilities(self) -> Dict[str, float]:
        """Get measurement probabilities for each state."""
        self.normalize()
        return {s.strategy_name: s.probability_amplitude ** 2 for s in self.states}


def min_variance_solution(states: List[QuantumState]) -> QuantumState:
    """
    Select the state with minimum outcome variance.
    
    Implements the 'collapse' measurement from the quantum-inspired
    optimization: choosing the path with most predictable outcome.
    """
    if not states:
        raise ValueError("Cannot select from empty state list")
    
    # Calculate variance for each state's predicted outcome
    variances = []
    for s in states:
        # Use inverse of amplitude as proxy for certainty
        variance = 1.0 / max(s.probability_amplitude ** 2, 1e-6)
        variances.append(variance)
    
    # Return state with minimum variance (most certain outcome)
    min_idx = variances.index(min(variances))
    return states[min_idx]


class QuantumOptimizationStrategy:
    """
    Quantum-inspired multi-path optimization for finding global optimum.
    
    Explores multiple optimization paths simultaneously using superposition
    and measurement collapse, inspired by quantum computing principles.
    
    Based on Section 5.1 of 31_MESH_OPTIMIZATION_OPPORTUNITIES.md
    """
    
    def __init__(
        self,
        num_paths: int = 8,
        exploration_factor: float = 0.3,
        measurement_samples: int = 100,
    ) -> None:
        """
        Initialize quantum optimization strategy.
        
        Args:
            num_paths: Number of parallel optimization paths to explore
            exploration_factor: How much to vary parameters (0.0-1.0)
            measurement_samples: Number of Monte Carlo samples for measurement
        """
        self.num_paths = num_paths
        self.exploration_factor = exploration_factor
        self.measurement_samples = measurement_samples
        self._strategy_generators: Dict[str, Callable] = {}
        self._best_state: Optional[QuantumState] = None
        self._history: List[Dict[str, Any]] = []
    
    def register_strategy_generator(
        self,
        name: str,
        generator: Callable[[Dict[str, Any]], Dict[str, Any]],
    ) -> None:
        """
        Register a strategy generator function.
        
        Args:
            name: Strategy identifier
            generator: Function that takes base params and returns varied params
        """
        self._strategy_generators[name] = generator
    
    def _generate_superposition(self, metric_space: List[float]) -> List[QuantumState]:
        """
        Generate superposition of optimization approaches.
        
        Creates multiple parallel paths by varying strategy parameters
        across the metric space dimensions.
        """
        states: List[QuantumState] = []
        
        if not self._strategy_generators:
            # Default: create variation around current metric values
            base_params = {f"dim_{i}": v for i, v in enumerate(metric_space)}
            for i in range(self.num_paths):
                varied_params = self._vary_parameters(base_params)
                predicted = self._predict_outcome(varied_params, metric_space)
                state = QuantumState(
                    strategy_name=f"path_{i}",
                    parameters=varied_params,
                    predicted_outcome=predicted,
                    probability_amplitude=1.0 / math.sqrt(self.num_paths),
                    phase=2 * math.pi * i / self.num_paths,
                )
                states.append(state)
        else:
            # Use registered strategy generators
            base_params = {f"dim_{i}": v for i, v in enumerate(metric_space)}
            for name, generator in self._strategy_generators.items():
                for i in range(self.num_paths):
                    varied_params = generator(base_params)
                    predicted = self._predict_outcome(varied_params, metric_space)
                    state = QuantumState(
                        strategy_name=f"{name}_variant_{i}",
                        parameters=varied_params,
                        predicted_outcome=predicted,
                        probability_amplitude=1.0 / math.sqrt(self.num_paths * len(self._strategy_generators)),
                        phase=2 * math.pi * i / self.num_paths,
                    )
                    states.append(state)
        
        return states
    
    def _vary_parameters(self, base_params: Dict[str, float]) -> Dict[str, float]:
        """Apply controlled random variation to parameters."""
        varied = {}
        for key, value in base_params.items():
            variation = self.exploration_factor * value * (random.random() - 0.5) * 2
            varied[key] = value + variation
        return varied
    
    def _predict_outcome(self, params: Dict[str, float], metric_space: List[float]) -> float:
        """
        Predict outcome quality for given parameters.
        
        Uses a simple objective function - in production this would
        be replaced by a learned model or more sophisticated heuristic.
        """
        # Objective: minimize distance from ideal metric values
        ideal = [1.0] * len(metric_space)  # Normalized ideal values
        actual = [params.get(f"dim_{i}", 0.0) for i in range(len(metric_space))]
        
        # Euclidean distance from ideal
        distance = math.sqrt(sum((a - i) ** 2 for a, i in zip(actual, ideal)))
        
        # Convert to quality score (lower distance = higher quality)
        quality = 1.0 / (1.0 + distance)
        return quality
    
    def _measure(self, states: List[QuantumState]) -> List[QuantumState]:
        """
        Perform quantum measurement - collapse superposition to probable states.
        
        Uses Monte Carlo sampling based on probability amplitudes to
        simulate measurement, returning states weighted by their probabilities.
        """
        if not states:
            return []
        
        superposition = Superposition(states=states)
        probs = superposition.get_probabilities()
        
        # Monte Carlo measurement
        measured_states = []
        state_names = list(probs.keys())
        state_probs = list(probs.values())
        
        for _ in range(min(self.measurement_samples, len(states) * 10)):
            # Sample according to probability distribution
            r = random.random()
            cumsum = 0.0
            for name, prob in zip(state_names, state_probs):
                cumsum += prob
                if r <= cumsum:
                    # Find matching state
                    for s in states:
                        if s.strategy_name == name:
                            measured_states.append(s)
                            break
                    break
        
        return measured_states
    
    def apply_optimization(self, metric_space: List[float]) -> float:
        """
        Apply quantum-inspired optimization to find global optimum.
        
        Superposition of approaches for finding global optimum.
        
        Args:
            metric_space: List of current metric values to optimize
            
        Returns:
            Optimal metric value (quality score 0.0-1.0)
        """
        # Step 1: Generate superposition of optimization paths
        states = self._generate_superposition(metric_space)
        
        # Step 2: Perform measurement (collapse superposition)
        collapsed = self._measure(states)
        
        # Step 3: Select minimum variance solution
        best_state = min_variance_solution(collapsed if collapsed else states)
        
        # Track best result
        self._best_state = best_state
        self._history.append({
            "metric_space": metric_space.copy(),
            "best_strategy": best_state.strategy_name,
            "best_parameters": best_state.parameters.copy(),
            "predicted_quality": best_state.predicted_outcome,
        })
        
        return best_state.predicted_outcome
    
    def get_best_parameters(self) -> Dict[str, Any]:
        """Get parameters from the best measured state."""
        if self._best_state:
            return self._best_state.parameters.copy()
        return {}
    
    def get_optimization_history(self) -> List[Dict[str, Any]]:
        """Get history of optimization runs."""
        return self._history.copy()
    
    def reset(self) -> None:
        """Reset optimization state."""
        self._best_state = None
        self._history.clear()


class QuantumOptimizationEngine:
    """
    Engine that coordinates quantum-inspired optimization across multiple objectives.
    
    Integrates with the existing OptimizationEngine to provide quantum-enhanced
    optimization capabilities.
    """
    
    def __init__(
        self,
        num_paths: int = 8,
        exploration_factor: float = 0.3,
    ) -> None:
        self.strategy = QuantumOptimizationStrategy(
            num_paths=num_paths,
            exploration_factor=exploration_factor,
        )
        self.objectives: Dict[str, List[float]] = {}
    
    def add_objective(self, name: str, metric_space: List[float]) -> None:
        """Add an optimization objective with its metric space."""
        self.objectives[name] = metric_space.copy()
    
    def optimize_all(self) -> Dict[str, float]:
        """Optimize all registered objectives."""
        results = {}
        for name, metric_space in self.objectives.items():
            quality = self.strategy.apply_optimization(metric_space)
            results[name] = quality
        return results
    
    def get_best_config(self) -> Dict[str, Dict[str, Any]]:
        """Get best configuration for each objective."""
        configs = {}
        for name in self.objectives:
            configs[name] = self.strategy.get_best_parameters()
        return configs
