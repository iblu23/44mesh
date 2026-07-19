"""
runtime/optimization/adaptive.py
Adaptive Prediction Engine — proactive performance optimization.

Implements Section 4.2 from 31_MESH_OPTIMIZATION_OPPORTUNITIES.md:
- Historical performance tracking
- Workload feature extraction
- ML-based configuration prediction
- Online learning with feedback loops
"""

from __future__ import annotations

import json
import logging
import math
import pickle
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple, Union

import numpy as np

logger = logging.getLogger(__name__)


# =============================================================================
# Types & Enums
# =============================================================================

class WorkloadType(str, Enum):
    """Known workload categories for specialized optimization."""
    EMBEDDING_BATCH = "embedding_batch"      # Batch embedding generation
    SIMILARITY_SEARCH = "similarity_search"  # Vector similarity queries
    AGENT_ROUTING = "agent_routing"          # Skill/agent selection
    WORKFLOW_EXECUTION = "workflow_execution" # Multi-step workflows
    VALIDATION_PIPELINE = "validation_pipeline" # Typecheck/lint/build
    KNOWLEDGE_GRAPH = "knowledge_graph"      # Graph operations
    MEMORY_RECALL = "memory_recall"          # Semantic/episodic recall
    CUSTOM = "custom"                        # User-defined workload


class OptimizationTarget(str, Enum):
    """What to optimize for."""
    LATENCY = "latency"           # Minimize response time (p50, p95, p99)
    THROUGHPUT = "throughput"     # Maximize requests/second
    COST = "cost"                 # Minimize compute/API cost
    QUALITY = "quality"           # Maximize output quality scores
    MEMORY = "memory"             # Minimize memory footprint
    BALANCED = "balanced"         # Pareto-optimal across metrics


@dataclass
class WorkloadFeatures:
    """Extracted features characterizing a workload."""
    # Workload identity
    workload_type: WorkloadType
    workload_id: str = ""
    
    # Input characteristics
    batch_size: int = 1
    input_dimensions: int = 0
    sequence_length: int = 0
    num_candidates: int = 0
    
    # System state
    cpu_utilization: float = 0.0
    memory_usage_mb: float = 0.0
    gpu_available: bool = False
    gpu_utilization: float = 0.0
    active_agents: int = 0
    queue_depth: int = 0
    
    # Historical context
    recent_avg_latency_ms: float = 0.0
    recent_p95_latency_ms: float = 0.0
    recent_throughput: float = 0.0
    recent_error_rate: float = 0.0
    cache_hit_rate: float = 0.0
    
    # Configuration knobs (what we can tune)
    current_batch_size: int = 1
    current_concurrency: int = 1
    current_cache_size: int = 1000
    current_model_size: str = "base"  # "small", "base", "large"
    current_precision: str = "fp32"   # "fp32", "fp16", "int8"
    
    def to_vector(self) -> np.ndarray:
        """Convert to feature vector for ML model."""
        return np.array([
            self.batch_size,
            self.input_dimensions,
            self.sequence_length,
            self.num_candidates,
            self.cpu_utilization,
            self.memory_usage_mb / 1024.0,  # Normalize to GB
            1.0 if self.gpu_available else 0.0,
            self.gpu_utilization,
            self.active_agents,
            self.queue_depth,
            self.recent_avg_latency_ms / 1000.0,  # Normalize to seconds
            self.recent_p95_latency_ms / 1000.0,
            self.recent_throughput,
            self.recent_error_rate,
            self.cache_hit_rate,
            self.current_batch_size,
            self.current_concurrency,
            self.current_cache_size / 10000.0,  # Normalize
            {"small": 0.0, "base": 0.5, "large": 1.0}.get(self.current_model_size, 0.5),
            {"fp32": 0.0, "fp16": 0.5, "int8": 1.0}.get(self.current_precision, 0.0),
        ], dtype=np.float32)
    
    @classmethod
    def from_vector(cls, vec: np.ndarray, workload_type: WorkloadType, workload_id: str = "") -> "WorkloadFeatures":
        """Reconstruct from feature vector (for inference)."""
        return cls(
            workload_type=workload_type,
            workload_id=workload_id,
            batch_size=int(vec[0]),
            input_dimensions=int(vec[1]),
            sequence_length=int(vec[2]),
            num_candidates=int(vec[3]),
            cpu_utilization=float(vec[4]),
            memory_usage_mb=float(vec[5]) * 1024.0,
            gpu_available=bool(vec[6] > 0.5),
            gpu_utilization=float(vec[7]),
            active_agents=int(vec[8]),
            queue_depth=int(vec[9]),
            recent_avg_latency_ms=float(vec[10]) * 1000.0,
            recent_p95_latency_ms=float(vec[11]) * 1000.0,
            recent_throughput=float(vec[12]),
            recent_error_rate=float(vec[13]),
            cache_hit_rate=float(vec[14]),
            current_batch_size=int(vec[15]),
            current_concurrency=int(vec[16]),
            current_cache_size=int(vec[17] * 10000.0),
            current_model_size=["small", "base", "large"][int(round(vec[18] * 2))],
            current_precision=["fp32", "fp16", "int8"][int(round(vec[19] * 2))],
        )


@dataclass
class PerformanceRecord:
    """Single performance observation."""
    timestamp: datetime
    workload_features: WorkloadFeatures
    configuration: Dict[str, Any]
    metrics: Dict[str, float]  # latency_ms, throughput, cost, quality, memory_mb
    target: OptimizationTarget
    success: bool = True
    error: Optional[str] = None


@dataclass
class PredictedConfiguration:
    """Predicted optimal configuration."""
    configuration: Dict[str, Any]
    predicted_metrics: Dict[str, float]
    confidence: float
    reasoning: str
    alternatives: List[Dict[str, Any]] = field(default_factory=list)


# =============================================================================
# Prediction Models
# =============================================================================

class PredictionModel:
    """
    Base class for configuration prediction models.
    
    Supports multiple backends:
    - LinearRegression: Fast, interpretable baseline
    - RandomForest: Non-linear, handles interactions
    - GradientBoosting: Strong performance, feature importance
    - NeuralNetwork: Deep learning for complex patterns
    - OnlineLearner: Incremental updates for continuous adaptation
    """
    
    def __init__(self, model_type: str = "random_forest") -> None:
        self.model_type = model_type
        self._model: Any = None
        self._scaler: Any = None
        self._feature_names: List[str] = []
        self._target_names: List[str] = []
        self._trained = False
        self._training_history: List[Dict[str, Any]] = []
    
    def _build_model(self) -> Any:
        """Build the underlying ML model."""
        try:
            from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
            from sklearn.linear_model import LinearRegression, Ridge
            from sklearn.neural_network import MLPRegressor
            from sklearn.preprocessing import StandardScaler
            
            if self.model_type == "linear":
                model = Ridge(alpha=1.0, random_state=42)
            elif self.model_type == "random_forest":
                model = RandomForestRegressor(
                    n_estimators=100,
                    max_depth=10,
                    min_samples_split=5,
                    random_state=42,
                    n_jobs=-1,
                )
            elif self.model_type == "gradient_boosting":
                model = GradientBoostingRegressor(
                    n_estimators=100,
                    max_depth=5,
                    learning_rate=0.1,
                    random_state=42,
                )
            elif self.model_type == "neural_network":
                model = MLPRegressor(
                    hidden_layer_sizes=(64, 32),
                    activation="relu",
                    solver="adam",
                    max_iter=500,
                    random_state=42,
                    early_stopping=True,
                    validation_fraction=0.1,
                )
            else:
                model = RandomForestRegressor(n_estimators=50, random_state=42, n_jobs=-1)
            
            self._scaler = StandardScaler()
            return model
        except ImportError:
            logger.warning("scikit-learn not available, using fallback predictor")
            return None
    
    def train(self, features: np.ndarray, targets: np.ndarray, 
              feature_names: List[str], target_names: List[str]) -> Dict[str, Any]:
        """Train the model on historical data."""
        if self._model is None:
            self._model = self._build_model()
        
        if self._model is None:
            return {"error": "No ML backend available"}
        
        try:
            # Scale features
            X_scaled = self._scaler.fit_transform(features)
            
            # Train multi-output regressor
            from sklearn.multioutput import MultiOutputRegressor
            multi_model = MultiOutputRegressor(self._model)
            multi_model.fit(X_scaled, targets)
            
            self._model = multi_model
            self._feature_names = feature_names
            self._target_names = target_names
            self._trained = True
            
            # Compute training metrics
            train_pred = multi_model.predict(X_scaled)
            mse = np.mean((train_pred - targets) ** 2)
            mae = np.mean(np.abs(train_pred - targets))
            
            result = {
                "model_type": self.model_type,
                "samples": len(features),
                "features": len(feature_names),
                "targets": len(target_names),
                "train_mse": float(mse),
                "train_mae": float(mae),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            self._training_history.append(result)
            logger.info(f"Model trained: {result}")
            return result
            
        except Exception as e:
            logger.error(f"Training failed: {e}")
            return {"error": str(e)}
    
    def predict(self, features: np.ndarray) -> Tuple[np.ndarray, float]:
        """Predict target metrics for given features."""
        if not self._trained or self._model is None:
            # Fallback: return heuristic defaults
            return self._heuristic_predict(features), 0.3
        
        try:
            X_scaled = self._scaler.transform(features.reshape(1, -1))
            prediction = self._model.predict(X_scaled)[0]
            
            # Confidence based on ensemble variance (for tree models)
            confidence = self._estimate_confidence(X_scaled)
            
            return prediction, confidence
        except Exception as e:
            logger.warning(f"Prediction failed, using heuristic: {e}")
            return self._heuristic_predict(features), 0.2
    
    def _estimate_confidence(self, X_scaled: np.ndarray) -> float:
        """Estimate prediction confidence."""
        try:
            # For MultiOutputRegressor with RandomForest: use tree variance from each output estimator
            if hasattr(self._model, "estimators_"):
                # MultiOutputRegressor has estimators_ for each output
                all_variances = []
                for estimator in self._model.estimators_:
                    if hasattr(estimator, "estimators_"):
                        predictions = np.array([est.predict(X_scaled)[0] for est in estimator.estimators_])
                        variances = np.var(predictions, axis=0)
                        all_variances.append(np.mean(variances))
                if all_variances:
                    avg_var = np.mean(all_variances)
                    return float(1.0 / (1.0 + avg_var * 10))
        except Exception:
            pass
        return 0.7  # Default moderate confidence
    
    def _heuristic_predict(self, features: np.ndarray) -> np.ndarray:
        """Fallback heuristic predictions when ML unavailable."""
        # Simple heuristics based on workload characteristics
        batch_size = features[0] if len(features) > 0 else 1
        gpu_available = features[6] > 0.5 if len(features) > 6 else False
        
        # Predict latency (ms), throughput (req/s), cost ($/req), quality (0-1), memory (MB)
        if gpu_available:
            latency = 50 + batch_size * 2
            throughput = 1000 / max(latency, 1)
            cost = 0.0001
            quality = 0.9
            memory = 500 + batch_size * 10
        else:
            latency = 200 + batch_size * 10
            throughput = 1000 / max(latency, 1)
            cost = 0.00001
            quality = 0.85
            memory = 200 + batch_size * 5
        
        return np.array([latency, throughput, cost, quality, memory], dtype=np.float32)
    
    def save(self, path: Path) -> None:
        """Save model to disk."""
        data = {
            "model_type": self.model_type,
            "model": self._model,
            "scaler": self._scaler,
            "feature_names": self._feature_names,
            "target_names": self._target_names,
            "trained": self._trained,
            "training_history": self._training_history,
        }
        with open(path, "wb") as f:
            pickle.dump(data, f)
    
    def load(self, path: Path) -> bool:
        """Load model from disk."""
        try:
            with open(path, "rb") as f:
                data = pickle.load(f)
            self.model_type = data["model_type"]
            self._model = data["model"]
            self._scaler = data["scaler"]
            self._feature_names = data["feature_names"]
            self._target_names = data["target_names"]
            self._trained = data["trained"]
            self._training_history = data["training_history"]
            return True
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            return False


class OnlineLearner:
    """
    Incremental learning for continuous adaptation.
    
    Uses SGD-based models that support partial_fit for online updates.
    """
    
    def __init__(self, feature_dim: int, target_dim: int) -> None:
        self.feature_dim = feature_dim
        self.target_dim = target_dim
        self._model: Any = None
        self._scaler: Any = None
        self._initialized = False
        self._samples_seen = 0
    
    def _init_model(self) -> None:
        """Initialize online learning model."""
        try:
            from sklearn.linear_model import SGDRegressor
            from sklearn.preprocessing import StandardScaler
            from sklearn.multioutput import MultiOutputRegressor
            
            base = SGDRegressor(
                loss="squared_error",
                penalty="l2",
                alpha=0.001,
                learning_rate="adaptive",
                eta0=0.01,
                random_state=42,
            )
            self._model = MultiOutputRegressor(base)
            self._scaler = StandardScaler()
            self._initialized = True
        except ImportError:
            logger.warning("scikit-learn not available for online learning")
    
    def partial_fit(self, features: np.ndarray, targets: np.ndarray) -> None:
        """Incrementally update model with new samples."""
        if not self._initialized:
            self._init_model()
        
        if self._model is None or self._scaler is None:
            return
        
        try:
            # First sample: fit scaler
            if self._samples_seen == 0:
                self._scaler.fit(features)
            
            X_scaled = self._scaler.transform(features)
            self._model.partial_fit(X_scaled, targets)
            self._samples_seen += len(features)
            
            # Periodically refit scaler on recent data
            if self._samples_seen % 1000 == 0:
                logger.info(f"Online learner: {self._samples_seen} samples processed")
                
        except Exception as e:
            logger.warning(f"Online update failed: {e}")
    
    def predict(self, features: np.ndarray) -> np.ndarray:
        """Predict using current model."""
        if not self._initialized or self._model is None or self._scaler is None:
            return np.zeros(self.target_dim)
        
        try:
            X_scaled = self._scaler.transform(features.reshape(1, -1))
            return self._model.predict(X_scaled)[0]
        except Exception:
            return np.zeros(self.target_dim)


# =============================================================================
# Adaptive Optimizer
# =============================================================================

class AdaptiveOptimizer:
    """
    Adaptive Prediction Engine for proactive performance optimization.
    
    Learns from historical performance to predict optimal configurations
    for incoming workloads, with continuous online adaptation.
    
    Implements Section 4.2 from 31_MESH_OPTIMIZATION_OPPORTUNITIES.md
    """
    
    # Configuration search space
    CONFIG_SPACE = {
        "batch_size": [1, 2, 4, 8, 16, 32, 64, 128],
        "concurrency": [1, 2, 4, 8, 16, 32],
        "cache_size": [100, 500, 1000, 5000, 10000, 50000],
        "model_size": ["small", "base", "large"],
        "precision": ["fp32", "fp16", "int8"],
        "enable_gpu": [True, False],
    }
    
    TARGET_METRICS = ["latency_ms", "throughput", "cost", "quality", "memory_mb"]
    
    def __init__(
        self,
        model_type: str = "random_forest",
        history_size: int = 10000,
        retrain_interval: int = 100,
        online_learning: bool = True,
        persist_dir: Optional[Path] = None,
    ) -> None:
        self.history_size = history_size
        self.retrain_interval = retrain_interval
        self.online_learning = online_learning
        self.persist_dir = persist_dir or Path(".alien_optimizer")
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        
        # Performance history
        self._history: List[PerformanceRecord] = []
        self._history_lock = threading.RLock()
        self._samples_since_retrain = 0
        
        # Models
        self._model = PredictionModel(model_type)
        self._online_learner = OnlineLearner(
            feature_dim=20,  # WorkloadFeatures vector size
            target_dim=len(self.TARGET_METRICS),
        )
        
        # Configuration cache
        self._config_cache: Dict[str, PredictedConfiguration] = {}
        self._cache_lock = threading.RLock()
        
        # Load persisted model
        self._load_model()
        
        # Feature/target names
        self._feature_names = [
            "batch_size", "input_dimensions", "sequence_length", "num_candidates",
            "cpu_utilization", "memory_usage_gb", "gpu_available", "gpu_utilization",
            "active_agents", "queue_depth", "recent_avg_latency_s", "recent_p95_latency_s",
            "recent_throughput", "recent_error_rate", "cache_hit_rate",
            "current_batch_size", "current_concurrency", "current_cache_size_norm",
            "current_model_size", "current_precision",
        ]
        self._target_names = self.TARGET_METRICS
    
    # -------------------------------------------------------------------------
    # Public API
    # -------------------------------------------------------------------------
    
    def predict_optimal_configuration(
        self,
        workload: WorkloadFeatures,
        target: OptimizationTarget = OptimizationTarget.BALANCED,
        constraints: Optional[Dict[str, Any]] = None,
    ) -> PredictedConfiguration:
        """
        Predict optimal configuration for a workload.
        
        Args:
            workload: Current workload characteristics
            target: What to optimize for
            constraints: Hard constraints (e.g., {"max_latency_ms": 500})
        
        Returns:
            PredictedConfiguration with optimal settings and expected metrics
        """
        cache_key = self._cache_key(workload, target, constraints)
        
        with self._cache_lock:
            if cache_key in self._config_cache:
                cached = self._config_cache[cache_key]
                # Cache valid for 5 minutes
                if time.time() - cached.predicted_metrics.get("_cache_time", 0) < 300:
                    return cached
        
        # Extract features
        features = workload.to_vector()
        
        # Get baseline prediction
        predicted_metrics, confidence = self._model.predict(features)
        
        # Search configuration space
        best_config, best_score = self._search_config_space(
            workload, target, constraints, features
        )
        
        # Build predicted metrics for best config
        config_features = self._apply_config_to_features(features, best_config)
        final_metrics, _ = self._model.predict(config_features)
        
        # Generate reasoning
        reasoning = self._generate_reasoning(workload, best_config, target, final_metrics)
        
        # Generate alternatives
        alternatives = self._generate_alternatives(workload, target, constraints, features)
        
        result = PredictedConfiguration(
            configuration=best_config,
            predicted_metrics={k: float(v) for k, v in zip(self.TARGET_METRICS, final_metrics)},
            confidence=confidence,
            reasoning=reasoning,
            alternatives=alternatives,
        )
        result.predicted_metrics["_cache_time"] = time.time()
        
        with self._cache_lock:
            self._config_cache[cache_key] = result
        
        return result
    
    def record_performance(
        self,
        workload: WorkloadFeatures,
        configuration: Dict[str, Any],
        metrics: Dict[str, float],
        target: OptimizationTarget = OptimizationTarget.BALANCED,
        success: bool = True,
        error: Optional[str] = None,
    ) -> None:
        """Record observed performance for learning."""
        record = PerformanceRecord(
            timestamp=datetime.now(timezone.utc),
            workload_features=workload,
            configuration=configuration,
            metrics=metrics,
            target=target,
            success=success,
            error=error,
        )
        
        with self._history_lock:
            self._history.append(record)
            if len(self._history) > self.history_size:
                self._history = self._history[-self.history_size:]
            self._samples_since_retrain += 1
        
        # Online learning update
        if self.online_learning and success:
            self._online_update(workload, configuration, metrics)
        
        # Periodic retraining
        if self._samples_since_retrain >= self.retrain_interval:
            self._retrain_model()
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """Get optimizer statistics."""
        with self._history_lock:
            total = len(self._history)
            if total == 0:
                return {"status": "no_data", "total_records": 0}
            
            recent = self._history[-100:] if total >= 100 else self._history
            
            # Compute average metrics by target
            by_target: Dict[str, Dict[str, float]] = {}
            for record in recent:
                t = record.target.value
                if t not in by_target:
                    by_target[t] = {"count": 0, "metrics": {}}
                by_target[t]["count"] += 1
                for k, v in record.metrics.items():
                    if k not in by_target[t]["metrics"]:
                        by_target[t]["metrics"][k] = []
                    by_target[t]["metrics"][k].append(v)
            
            # Average
            for t in by_target:
                for k in by_target[t]["metrics"]:
                    vals = by_target[t]["metrics"][k]
                    by_target[t]["metrics"][k] = {
                        "mean": float(np.mean(vals)),
                        "std": float(np.std(vals)),
                        "min": float(np.min(vals)),
                        "max": float(np.max(vals)),
                    }
            
            return {
                "total_records": total,
                "recent_records": len(recent),
                "samples_since_retrain": self._samples_since_retrain,
                "model_trained": self._model._trained,
                "model_type": self._model.model_type,
                "by_target": by_target,
                "cache_size": len(self._config_cache),
            }
    
    def retrain_now(self) -> Dict[str, Any]:
        """Force model retraining."""
        return self._retrain_model()
    
    def save_state(self) -> None:
        """Persist model and history."""
        self._save_model()
        self._save_history()
    
    # -------------------------------------------------------------------------
    # Internal Methods
    # -------------------------------------------------------------------------
    
    def _cache_key(
        self,
        workload: WorkloadFeatures,
        target: OptimizationTarget,
        constraints: Optional[Dict[str, Any]],
    ) -> str:
        """Generate cache key."""
        parts = [
            workload.workload_type.value,
            str(workload.batch_size),
            str(workload.input_dimensions),
            target.value,
        ]
        if constraints:
            parts.append(json.dumps(constraints, sort_keys=True))
        return "|".join(parts)
    
    def _search_config_space(
        self,
        workload: WorkloadFeatures,
        target: OptimizationTarget,
        constraints: Optional[Dict[str, Any]],
        base_features: np.ndarray,
    ) -> Tuple[Dict[str, Any], float]:
        """Search configuration space for optimal settings."""
        best_config = self._get_default_config(workload)
        best_score = -float("inf")
        
        # Generate candidates: current + variations
        candidates = [best_config]
        
        # Vary each parameter
        for param, values in self.CONFIG_SPACE.items():
            if constraints and param in constraints:
                continue  # Skip constrained params
            current = best_config.get(param)
            for v in values:
                if v != current:
                    candidate = best_config.copy()
                    candidate[param] = v
                    candidates.append(candidate)
        
        # Evaluate each candidate
        for config in candidates:
            if not self._satisfies_constraints(config, constraints):
                continue
            
            config_features = self._apply_config_to_features(base_features, config)
            predicted_metrics, _ = self._model.predict(config_features)
            score = self._score_config(predicted_metrics, target)
            
            if score > best_score:
                best_score = score
                best_config = config
        
        return best_config, best_score
    
    def _get_default_config(self, workload: WorkloadFeatures) -> Dict[str, Any]:
        """Get sensible default configuration."""
        return {
            "batch_size": min(max(workload.batch_size, 1), 64),
            "concurrency": min(max(workload.active_agents, 1), 16),
            "cache_size": max(workload.current_cache_size, 1000),
            "model_size": workload.current_model_size,
            "precision": workload.current_precision,
            "enable_gpu": workload.gpu_available,
        }
    
    def _apply_config_to_features(
        self,
        features: np.ndarray,
        config: Dict[str, Any],
    ) -> np.ndarray:
        """Apply configuration to feature vector for prediction."""
        new_features = features.copy()
        
        # Map config to feature indices
        config_map = {
            "batch_size": 15,       # current_batch_size
            "concurrency": 16,       # current_concurrency
            "cache_size": 17,        # current_cache_size_norm
            "model_size": 18,        # current_model_size
            "precision": 19,         # current_precision
            "enable_gpu": 6,         # gpu_available
        }
        
        for param, idx in config_map.items():
            if param in config:
                val = config[param]
                if param == "cache_size":
                    new_features[idx] = val / 10000.0
                elif param == "model_size":
                    new_features[idx] = {"small": 0.0, "base": 0.5, "large": 1.0}.get(val, 0.5)
                elif param == "precision":
                    new_features[idx] = {"fp32": 0.0, "fp16": 0.5, "int8": 1.0}.get(val, 0.0)
                elif param == "enable_gpu":
                    new_features[idx] = 1.0 if val else 0.0
                else:
                    new_features[idx] = float(val)
        
        return new_features
    
    def _satisfies_constraints(
        self,
        config: Dict[str, Any],
        constraints: Optional[Dict[str, Any]],
    ) -> bool:
        """Check if configuration satisfies hard constraints."""
        if not constraints:
            return True
        
        for key, limit in constraints.items():
            if key in config:
                if isinstance(limit, dict):
                    if "max" in limit and config[key] > limit["max"]:
                        return False
                    if "min" in limit and config[key] < limit["min"]:
                        return False
                elif config[key] > limit:
                    return False
        
        return True
    
    def _score_config(self, metrics: np.ndarray, target: OptimizationTarget) -> float:
        """Score configuration based on optimization target."""
        # metrics: [latency_ms, throughput, cost, quality, memory_mb]
        latency, throughput, cost, quality, memory = metrics
        
        if target == OptimizationTarget.LATENCY:
            return 1000.0 / max(latency, 1.0)  # Lower latency = higher score
        elif target == OptimizationTarget.THROUGHPUT:
            return throughput
        elif target == OptimizationTarget.COST:
            return 1.0 / max(cost, 1e-6)
        elif target == OptimizationTarget.QUALITY:
            return quality * 100
        elif target == OptimizationTarget.MEMORY:
            return 1000.0 / max(memory, 1.0)
        else:  # BALANCED
            # Normalize and combine
            norm_latency = 1000.0 / max(latency, 1.0)
            norm_throughput = throughput / 100.0
            norm_cost = 1.0 / max(cost, 1e-6) / 1000.0
            norm_quality = quality * 10
            norm_memory = 1000.0 / max(memory, 1.0)
            
            return (norm_latency + norm_throughput + norm_cost + norm_quality + norm_memory) / 5.0
    
    def _generate_reasoning(
        self,
        workload: WorkloadFeatures,
        config: Dict[str, Any],
        target: OptimizationTarget,
        metrics: np.ndarray,
    ) -> str:
        """Generate human-readable reasoning."""
        reasons = []
        
        if config.get("enable_gpu") and workload.gpu_available:
            reasons.append("GPU acceleration enabled for parallel workloads")
        elif not config.get("enable_gpu"):
            reasons.append("GPU disabled (unavailable or not beneficial)")
        
        if config.get("batch_size", 1) > workload.current_batch_size:
            reasons.append(f"Increased batch size to {config['batch_size']} for throughput")
        elif config.get("batch_size", 1) < workload.current_batch_size:
            reasons.append(f"Reduced batch size to {config['batch_size']} for latency")
        
        if config.get("precision") != workload.current_precision:
            reasons.append(f"Switched to {config['precision']} precision for {target.value}")
        
        if config.get("model_size") != workload.current_model_size:
            reasons.append(f"Model size: {config['model_size']} for quality/speed tradeoff")
        
        latency, throughput, cost, quality, memory = metrics
        reasons.append(f"Predicted: {latency:.0f}ms latency, {throughput:.1f} req/s, ${cost:.6f}/req")
        
        return "; ".join(reasons)
    
    def _generate_alternatives(
        self,
        workload: WorkloadFeatures,
        target: OptimizationTarget,
        constraints: Optional[Dict[str, Any]],
        base_features: np.ndarray,
    ) -> List[Dict[str, Any]]:
        """Generate alternative configurations."""
        alternatives = []
        
        # Latency-optimized
        lat_config = self._get_default_config(workload)
        lat_config["batch_size"] = 1
        lat_config["precision"] = "fp16"
        if self._satisfies_constraints(lat_config, constraints):
            features = self._apply_config_to_features(base_features, lat_config)
            metrics, _ = self._model.predict(features)
            alternatives.append({
                "name": "latency_optimized",
                "config": lat_config,
                "predicted": {k: float(v) for k, v in zip(self.TARGET_METRICS, metrics)},
                "target": "latency",
            })
        
        # Throughput-optimized
        tp_config = self._get_default_config(workload)
        tp_config["batch_size"] = max(tp_config["batch_size"] * 2, 32)
        tp_config["concurrency"] = max(tp_config["concurrency"] * 2, 16)
        if self._satisfies_constraints(tp_config, constraints):
            features = self._apply_config_to_features(base_features, tp_config)
            metrics, _ = self._model.predict(features)
            alternatives.append({
                "name": "throughput_optimized",
                "config": tp_config,
                "predicted": {k: float(v) for k, v in zip(self.TARGET_METRICS, metrics)},
                "target": "throughput",
            })
        
        # Cost-optimized
        cost_config = self._get_default_config(workload)
        cost_config["precision"] = "int8"
        cost_config["model_size"] = "small"
        if self._satisfies_constraints(cost_config, constraints):
            features = self._apply_config_to_features(base_features, cost_config)
            metrics, _ = self._model.predict(features)
            alternatives.append({
                "name": "cost_optimized",
                "config": cost_config,
                "predicted": {k: float(v) for k, v in zip(self.TARGET_METRICS, metrics)},
                "target": "cost",
            })
        
        return alternatives[:3]
    
    def _online_update(
        self,
        workload: WorkloadFeatures,
        configuration: Dict[str, Any],
        metrics: Dict[str, float],
    ) -> None:
        """Update online learner with new observation."""
        features = workload.to_vector()
        config_features = self._apply_config_to_features(features, configuration)
        targets = np.array([metrics.get(m, 0.0) for m in self.TARGET_METRICS], dtype=np.float32)
        
        self._online_learner.partial_fit(config_features.reshape(1, -1), targets.reshape(1, -1))
    
    def _retrain_model(self) -> Dict[str, Any]:
        """Retrain batch model on accumulated history."""
        with self._history_lock:
            if len(self._history) < 5:  # Reduced from 10 for practical use
                return {"status": "insufficient_data", "samples": len(self._history)}
            
            # Prepare training data
            X_list = []
            y_list = []
            
            for record in self._history:
                if not record.success:
                    continue
                features = record.workload_features.to_vector()
                config_features = self._apply_config_to_features(features, record.configuration)
                targets = np.array([record.metrics.get(m, 0.0) for m in self.TARGET_METRICS], dtype=np.float64)
                
                X_list.append(config_features)
                y_list.append(targets)
            
            if len(X_list) < 3:  # Reduced from 5
                return {"status": "insufficient_successful_samples", "samples": len(X_list)}
            
            X = np.array(X_list)
            y = np.array(y_list)
            
            # Ensure y is 2D for multi-output regression
            if y.ndim == 1:
                y = y.reshape(-1, 1)
        
        # Train
        result = self._model.train(X, y, self._feature_names, self._target_names)
        self._samples_since_retrain = 0
        
        # Save
        self._save_model()
        
        return result
    
    def _save_model(self) -> None:
        """Save model to disk."""
        model_path = self.persist_dir / "optimizer_model.pkl"
        self._model.save(model_path)
        
        # Save online learner state
        online_path = self.persist_dir / "online_learner.pkl"
        with open(online_path, "wb") as f:
            pickle.dump({
                "model": self._online_learner._model,
                "scaler": self._online_learner._scaler,
                "samples_seen": self._online_learner._samples_seen,
            }, f)
    
    def _load_model(self) -> None:
        """Load model from disk."""
        model_path = self.persist_dir / "optimizer_model.pkl"
        if model_path.exists():
            self._model.load(model_path)
        
        online_path = self.persist_dir / "online_learner.pkl"
        if online_path.exists():
            try:
                with open(online_path, "rb") as f:
                    data = pickle.load(f)
                self._online_learner._model = data["model"]
                self._online_learner._scaler = data["scaler"]
                self._online_learner._samples_seen = data["samples_seen"]
                self._online_learner._initialized = True
            except Exception as e:
                logger.warning(f"Failed to load online learner: {e}")
    
    def _save_history(self) -> None:
        """Save performance history."""
        history_path = self.persist_dir / "history.json"
        with self._history_lock:
            data = [
                {
                    "timestamp": r.timestamp.isoformat(),
                    "workload_type": r.workload_features.workload_type.value,
                    "configuration": r.configuration,
                    "metrics": {k: float(v) for k, v in r.metrics.items()},
                    "target": r.target.value,
                    "success": r.success,
                    "error": r.error,
                }
                for r in self._history[-1000:]  # Save last 1000
            ]
        with open(history_path, "w") as f:
            json.dump(data, f)


# =============================================================================
# Singleton Access
# =============================================================================

_default_optimizer: Optional[AdaptiveOptimizer] = None
_optimizer_lock = threading.Lock()


def get_optimizer(**kwargs) -> AdaptiveOptimizer:
    """Get or create default optimizer instance."""
    global _default_optimizer
    
    with _optimizer_lock:
        if _default_optimizer is None:
            _default_optimizer = AdaptiveOptimizer(**kwargs)
        return _default_optimizer


# =============================================================================
# Convenience Functions
# =============================================================================

def predict_optimal_config(
    workload_type: WorkloadType,
    batch_size: int = 1,
    target: OptimizationTarget = OptimizationTarget.BALANCED,
    **features,
) -> PredictedConfiguration:
    """Quick prediction with minimal setup."""
    optimizer = get_optimizer()
    workload = WorkloadFeatures(
        workload_type=workload_type,
        batch_size=batch_size,
        **features,
    )
    return optimizer.predict_optimal_configuration(workload, target)


def record_observation(
    workload_type: WorkloadType,
    configuration: Dict[str, Any],
    metrics: Dict[str, float],
    **features,
) -> None:
    """Quick recording of performance observation."""
    optimizer = get_optimizer()
    workload = WorkloadFeatures(workload_type=workload_type, **features)
    optimizer.record_performance(workload, configuration, metrics)