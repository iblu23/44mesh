"""
runtime/evolution/
Mesh Evolution and Performance Optimization System

Provides:
- Performance analytics and metrics collection
- Agent benchmarking and comparison
- Model benchmarking and evaluation
- Routing optimization and improvement
- Workflow optimization
- Skill evolution tracking

Architecture:
- Analytics: Metrics collection and analysis
- Benchmarks: Agent and model benchmarking
- Optimization: Routing and workflow optimization
- Skills: Skill tracking and evolution
"""

from runtime.evolution.analytics import (
    EvolutionMetrics,
    EvolutionTracker,
    ExecutionMetrics,
    MetricsAggregator,
    PerformanceAnalytics,
    PerformanceReport,
    TimeSeriesMetrics,
)
from runtime.evolution.benchmarks import (
    AgentBenchmark,
    AgentBenchmarkSuite,
    BenchmarkResult,
    BenchmarkRunner,
    BenchmarkSuite,
    ModelBenchmark,
    ModelBenchmarkSuite,
)
from runtime.evolution.optimization import (
    OptimizationEngine,
    OptimizationRecommendation,
    OptimizationResult,
    OptimizationType,
    RoutingOptimizer,
    WorkflowOptimizer,
)
from runtime.evolution.skills import (
    SkillEvolution,
    SkillEvolutionTracker,
    SkillMetrics,
    SkillVersion,
)
from runtime.orchestration.skill_registry import SkillRegistry

__all__ = [
    # Analytics
    "EvolutionMetrics",
    "EvolutionTracker",
    "ExecutionMetrics",
    "MetricsAggregator",
    "PerformanceAnalytics",
    "PerformanceReport",
    "TimeSeriesMetrics",
    # Benchmarks
    "AgentBenchmark",
    "AgentBenchmarkSuite",
    "BenchmarkResult",
    "BenchmarkRunner",
    "BenchmarkSuite",
    "ModelBenchmark",
    "ModelBenchmarkSuite",
    # Optimization
    "OptimizationEngine",
    "OptimizationRecommendation",
    "OptimizationResult",
    "OptimizationType",
    "RoutingOptimizer",
    "WorkflowOptimizer",
    # Skills
    "SkillEvolution",
    "SkillEvolutionTracker",
    "SkillMetrics",
    "SkillRegistry",
    "SkillVersion",
]

__version__ = "2026.06.16"
