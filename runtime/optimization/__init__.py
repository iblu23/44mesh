"""
runtime/optimization/__init__.py
Adaptive Prediction Engine for proactive performance tuning.

Implements Section 4.2 from 31_MESH_OPTIMIZATION_OPPORTUNITIES.md
"""

from __future__ import annotations

from runtime.optimization.adaptive import (
    AdaptiveOptimizer,
    WorkloadType,
    WorkloadFeatures,
    PredictionModel,
    OptimizationTarget,
    get_optimizer,
    predict_optimal_config,
    record_observation,
)

__all__ = [
    "AdaptiveOptimizer",
    "WorkloadType",
    "WorkloadFeatures",
    "PredictionModel",
    "OptimizationTarget",
    "get_optimizer",
    "predict_optimal_config",
    "record_observation",
]