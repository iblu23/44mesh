"""
runtime/self_evolution/learned_ranker.py
System 25 — Self-Evolution Engine: Learned Agent Ranker.

XGBoost-based learned ranking weights trained on historical signal outcomes.
Replaces static weights with data-driven feature importance.
"""

from __future__ import annotations

import json
import pickle
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from runtime.self_evolution.agent_ranker import (
    AgentCapabilityProfile,
    AgentRanker,
    RankedAgent,
    TaskConstraints,
)
from runtime.self_evolution.signal_store import (
    LearningSignal,
    LearningSignalStore,
    SignalType,
    SubjectType,
)


try:
    import xgboost as xgb
    XGBOOST_AVAILABLE = True
except ImportError:
    XGBOOST_AVAILABLE = False
    xgb = None


@dataclass
class TrainingSample:
    """Single training sample for the ranker model."""
    features: Dict[str, float]
    target_score: float
    agent_id: str
    task_type: str
    timestamp: datetime


@dataclass
class LearnedWeights:
    """Learned feature weights from XGBoost model."""
    quality_weight: float = 0.3
    reliability_weight: float = 0.25
    latency_weight: float = 0.2
    cost_efficiency_weight: float = 0.15
    context_fit_weight: float = 0.1
    elo_weight: float = 0.0
    feature_importance: Dict[str, float] = field(default_factory=dict)
    model_version: int = 1
    trained_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    training_samples: int = 0
    validation_score: float = 0.0


class FeatureExtractor:
    """Extracts ranking features from agent profiles and signals."""

    FEATURE_NAMES = [
        "quality_score",
        "reliability_score",
        "latency_score",
        "cost_efficiency_score",
        "context_fit_score",
        "elo_rating",
        "observation_count",
        "signal_recency_days",
        "quality_trend_improving",
        "quality_trend_degrading",
        "reliability_trend_improving",
        "reliability_trend_degrading",
    ]

    @staticmethod
    def extract_features(
        profile: AgentCapabilityProfile,
        signals: List[LearningSignal],
        task_type: str,
        required_skills: set,
    ) -> Dict[str, float]:
        """Extract numerical features for ranking model."""
        now = datetime.now(timezone.utc)

        recent_signals = [
            s for s in signals
            if s.subject_id == profile.agent_id
            and (now - s.collected_at).days <= 30
        ]

        quality_signals = [s for s in recent_signals if s.signal_type == SignalType.QUALITY_SCORE]
        latency_signals = [s for s in recent_signals if s.signal_type == SignalType.LATENCY_MEASUREMENT]
        cost_signals = [s for s in recent_signals if s.signal_type == SignalType.COST_MEASUREMENT]
        completion_signals = [s for s in recent_signals if s.signal_type == SignalType.AGENT_COMPLETED]
        failure_signals = [s for s in recent_signals if s.signal_type == SignalType.AGENT_FAILED]

        skill_match = 1.0 if required_skills and required_skills.intersection(profile.skill_ids) else 0.5

        recent_quality = np.mean([s.observed_value for s in quality_signals]) if quality_signals else 50.0
        recent_latency = np.mean([s.observed_value for s in latency_signals]) if latency_signals else 5000.0
        recent_cost = np.mean([s.observed_value for s in cost_signals]) if cost_signals else 1.0

        quality_trend = 0
        if len(quality_signals) >= 6:
            mid = len(quality_signals) // 2
            recent_avg = np.mean([s.observed_value for s in quality_signals[mid:]])
            older_avg = np.mean([s.observed_value for s in quality_signals[:mid]])
            if recent_avg > older_avg + 2:
                quality_trend = 1
            elif recent_avg < older_avg - 2:
                quality_trend = -1

        reliability_trend = 0
        if completion_signals or failure_signals:
            total = len(completion_signals) + len(failure_signals)
            success_rate = len(completion_signals) / total if total > 0 else 0.5
            if success_rate > 0.8:
                reliability_trend = 1
            elif success_rate < 0.5:
                reliability_trend = -1

        signal_recency = 30.0
        if recent_signals:
            signal_recency = min(
                (now - max(s.collected_at for s in recent_signals)).days,
                30.0
            )

        return {
            "quality_score": profile.quality_score,
            "reliability_score": profile.reliability_score,
            "latency_score": profile.latency_score,
            "cost_efficiency_score": profile.cost_efficiency_score,
            "context_fit_score": profile.context_fit_score * skill_match,
            "elo_rating": profile.elo_rating / 2000.0,
            "observation_count": min(profile.observation_count / 100.0, 1.0),
            "signal_recency_days": signal_recency / 30.0,
            "quality_trend_improving": 1.0 if quality_trend > 0 else 0.0,
            "quality_trend_degrading": 1.0 if quality_trend < 0 else 0.0,
            "reliability_trend_improving": 1.0 if reliability_trend > 0 else 0.0,
            "reliability_trend_degrading": 1.0 if reliability_trend < 0 else 0.0,
        }

    @staticmethod
    def features_to_array(features: Dict[str, float]) -> np.ndarray:
        """Convert feature dict to ordered array."""
        return np.array([features.get(name, 0.0) for name in FeatureExtractor.FEATURE_NAMES])


class LearnedAgentRanker:
    """
    XGBoost-based agent ranker that learns optimal feature weights
    from historical execution outcomes.
    """

    def __init__(
        self,
        base_ranker: Optional[AgentRanker] = None,
        model_path: Optional[Path] = None,
        retrain_threshold: int = 100,
    ) -> None:
        self._base_ranker = base_ranker or AgentRanker()
        self._model: Optional[Any] = None
        self._model_path = model_path or Path("data/models/agent_ranker.xgb")
        self._retrain_threshold = retrain_threshold
        self._learned_weights = LearnedWeights()
        self._training_samples: List[TrainingSample] = []
        self._feature_names = FeatureExtractor.FEATURE_NAMES
        self._is_trained = False
        self._xgboost_fallback = not XGBOOST_AVAILABLE

    @property
    def base_ranker(self) -> AgentRanker:
        return self._base_ranker

    @property
    def learned_weights(self) -> LearnedWeights:
        return self._learned_weights

    @property
    def is_trained(self) -> bool:
        return self._is_trained

    def prepare_training_data(
        self,
        signal_store: LearningSignalStore,
        min_samples_per_agent: int = 5,
    ) -> List[TrainingSample]:
        """Extract training samples from signal store."""
        samples = []
        profiles = self._base_ranker.get_all_profiles()

        for agent_id, profile in profiles.items():
            signals = signal_store.get_signals_by_subject(agent_id)
            if len(signals) < min_samples_per_agent:
                continue

            for signal in signals:
                if signal.signal_type != SignalType.QUALITY_SCORE:
                    continue

                features = FeatureExtractor.extract_features(
                    profile, signals, "general", set()
                )
                samples.append(TrainingSample(
                    features=features,
                    target_score=signal.observed_value / 100.0,
                    agent_id=agent_id,
                    task_type=signal.context.get("task_type", "general"),
                    timestamp=signal.collected_at,
                ))

        return samples

    def train(
        self,
        training_samples: List[TrainingSample],
        validation_split: float = 0.2,
        num_boost_round: int = 100,
        early_stopping_rounds: int = 10,
    ) -> LearnedWeights:
        """Train XGBoost model on historical outcomes."""
        if self._xgboost_fallback or not XGBOOST_AVAILABLE:
            return self._learned_weights

        if len(training_samples) < 10:
            raise ValueError("Insufficient training samples (need at least 10)")

        X = np.array([FeatureExtractor.features_to_array(s.features) for s in training_samples])
        y = np.array([s.target_score for s in training_samples])

        split_idx = int(len(X) * (1 - validation_split))
        indices = np.random.permutation(len(X))
        train_idx, val_idx = indices[:split_idx], indices[split_idx:]

        X_train, X_val = X[train_idx], X[val_idx]
        y_train, y_val = y[train_idx], y[val_idx]

        dtrain = xgb.DMatrix(X_train, label=y_train, feature_names=self._feature_names)
        dval = xgb.DMatrix(X_val, label=y_val, feature_names=self._feature_names)

        params = {
            "objective": "reg:squarederror",
            "eval_metric": "rmse",
            "max_depth": 4,
            "learning_rate": 0.1,
            "subsample": 0.8,
            "colsample_bytree": 0.8,
            "min_child_weight": 3,
            "reg_alpha": 0.1,
            "reg_lambda": 1.0,
            "seed": 42,
            "verbosity": 0,
        }

        evals_result = {}
        self._model = xgb.train(
            params,
            dtrain,
            num_boost_round=num_boost_round,
            evals=[(dtrain, "train"), (dval, "val")],
            early_stopping_rounds=early_stopping_rounds,
            evals_result=evals_result,
            verbose_eval=False,
        )

        val_pred = self._model.predict(dval)
        val_rmse = np.sqrt(np.mean((val_pred - y_val) ** 2))

        importance = self._model.get_score(importance_type="gain")
        total_importance = sum(importance.values())
        normalized_importance = {k: v / total_importance for k, v in importance.items()}

        self._learned_weights = LearnedWeights(
            quality_weight=normalized_importance.get("quality_score", 0.3),
            reliability_weight=normalized_importance.get("reliability_score", 0.25),
            latency_weight=normalized_importance.get("latency_score", 0.2),
            cost_efficiency_weight=normalized_importance.get("cost_efficiency_score", 0.15),
            context_fit_weight=normalized_importance.get("context_fit_score", 0.1),
            elo_weight=normalized_importance.get("elo_rating", 0.0),
            feature_importance=normalized_importance,
            model_version=self._learned_weights.model_version + 1,
            trained_at=datetime.now(timezone.utc),
            training_samples=len(training_samples),
            validation_score=1.0 - val_rmse,
        )
        self._is_trained = True
        self._training_samples = training_samples

        return self._learned_weights

    def predict_score(self, features: Dict[str, float]) -> float:
        """Predict composite score using trained model."""
        if not self._is_trained or self._model is None:
            return self._fallback_score(features)

        X = FeatureExtractor.features_to_array(features).reshape(1, -1)
        dmatrix = xgb.DMatrix(X, feature_names=self._feature_names)
        return float(self._model.predict(dmatrix)[0])

    def _fallback_score(self, features: Dict[str, float]) -> float:
        """Fallback to weighted static scores."""
        weights = self._learned_weights
        return (
            weights.quality_weight * features.get("quality_score", 0.5) +
            weights.reliability_weight * features.get("reliability_score", 0.5) +
            weights.latency_weight * features.get("latency_score", 0.5) +
            weights.cost_efficiency_weight * features.get("cost_efficiency_score", 0.5) +
            weights.context_fit_weight * features.get("context_fit_score", 0.5) +
            weights.elo_weight * features.get("elo_rating", 0.75)
        )

    def rank_for_task(
        self,
        task_type: str,
        required_skills: set,
        constraints: Optional[TaskConstraints] = None,
    ) -> List[RankedAgent]:
        """Rank agents using learned model."""
        candidates = [
            (aid, p) for aid, p in self._base_ranker.get_all_profiles().items()
            if not required_skills or required_skills.intersection(p.skill_ids)
        ]

        signals = {}
        for aid, _ in candidates:
            signals[aid] = self._base_ranker._get_signals_for_agent(aid) if hasattr(self._base_ranker, '_get_signals_for_agent') else []

        scored = []
        for aid, profile in candidates:
            features = FeatureExtractor.extract_features(
                profile, signals.get(aid, []), task_type, required_skills
            )
            composite = self.predict_score(features)

            scored.append(RankedAgent(
                agent_id=aid,
                composite_score=composite,
                breakdown={
                    "quality": profile.quality_score,
                    "reliability": profile.reliability_score,
                    "latency": profile.latency_score,
                    "cost_efficiency": profile.cost_efficiency_score,
                    "context_fit": profile.context_fit_score,
                    "elo": profile.elo_rating,
                    "learned_composite": composite,
                },
            ))

        scored.sort(key=lambda r: r.composite_score, reverse=True)
        return scored

    def save_model(self) -> None:
        """Persist model and weights to disk."""
        self._model_path.parent.mkdir(parents=True, exist_ok=True)

        if self._model:
            self._model.save_model(str(self._model_path))

        weights_path = self._model_path.with_suffix(".weights.json")
        with open(weights_path, "w") as f:
            json.dump({
                "quality_weight": self._learned_weights.quality_weight,
                "reliability_weight": self._learned_weights.reliability_weight,
                "latency_weight": self._learned_weights.latency_weight,
                "cost_efficiency_weight": self._learned_weights.cost_efficiency_weight,
                "context_fit_weight": self._learned_weights.context_fit_weight,
                "elo_weight": self._learned_weights.elo_weight,
                "feature_importance": self._learned_weights.feature_importance,
                "model_version": self._learned_weights.model_version,
                "trained_at": self._learned_weights.trained_at.isoformat(),
                "training_samples": self._learned_weights.training_samples,
                "validation_score": self._learned_weights.validation_score,
            }, f, indent=2)

    def load_model(self) -> bool:
        """Load model and weights from disk."""
        if self._xgboost_fallback or not XGBOOST_AVAILABLE:
            return False

        if not self._model_path.exists():
            return False

        try:
            self._model = xgb.Booster()
            self._model.load_model(str(self._model_path))

            weights_path = self._model_path.with_suffix(".weights.json")
            if weights_path.exists():
                with open(weights_path) as f:
                    data = json.load(f)
                self._learned_weights = LearnedWeights(
                    quality_weight=data.get("quality_weight", 0.3),
                    reliability_weight=data.get("reliability_weight", 0.25),
                    latency_weight=data.get("latency_weight", 0.2),
                    cost_efficiency_weight=data.get("cost_efficiency_weight", 0.15),
                    context_fit_weight=data.get("context_fit_weight", 0.1),
                    elo_weight=data.get("elo_weight", 0.0),
                    feature_importance=data.get("feature_importance", {}),
                    model_version=data.get("model_version", 1),
                    trained_at=datetime.fromisoformat(data.get("trained_at", datetime.now(timezone.utc).isoformat())),
                    training_samples=data.get("training_samples", 0),
                    validation_score=data.get("validation_score", 0.0),
                )
            self._is_trained = True
            return True
        except Exception:
            return False

    def should_retrain(self, new_samples_count: int) -> bool:
        """Check if retraining is needed based on new samples."""
        return new_samples_count >= self._retrain_threshold

    def get_feature_importance(self) -> Dict[str, float]:
        """Get feature importance from trained model."""
        if not self._is_trained or self._model is None:
            return {}
        return self._learned_weights.feature_importance

    def get_profile(self, agent_id: str) -> Optional[AgentCapabilityProfile]:
        return self._base_ranker.get_profile(agent_id)

    def get_all_profiles(self) -> Dict[str, AgentCapabilityProfile]:
        return self._base_ranker.get_all_profiles()

    def update_from_signal(self, signal: LearningSignal) -> None:
        """Delegate signal updates to base ranker."""
        self._base_ranker.update_from_signal(signal)


class LearnedAgentRankerAdapter:
    """
    Adapter that integrates LearnedAgentRanker with the existing AgentRanker interface.
    Allows gradual migration from static to learned weights.
    """

    def __init__(self, learned_ranker: LearnedAgentRanker) -> None:
        self._learned_ranker = learned_ranker
        self._fallback_ranker = learned_ranker.base_ranker
        self._use_learned = learned_ranker.is_trained

    @property
    def use_learned(self) -> bool:
        return self._use_learned

    def enable_learned(self) -> None:
        self._use_learned = self._learned_ranker.is_trained

    def disable_learned(self) -> None:
        self._use_learned = False

    def rank_for_task(
        self,
        task_type: str,
        required_skills: set,
        constraints: Optional[TaskConstraints] = None,
    ) -> List[RankedAgent]:
        if self._use_learned and self._learned_ranker.is_trained:
            return self._learned_ranker.rank_for_task(task_type, required_skills, constraints)
        return self._fallback_ranker.rank_for_task(task_type, required_skills, constraints)

    def get_profile(self, agent_id: str) -> Optional[AgentCapabilityProfile]:
        return self._learned_ranker.get_profile(agent_id)

    def get_all_profiles(self) -> Dict[str, AgentCapabilityProfile]:
        return self._learned_ranker.get_all_profiles()

    def update_from_signal(self, signal: LearningSignal) -> None:
        self._learned_ranker.update_from_signal(signal)

    def update_rating(
        self,
        agent_id: str,
        outcome: str,
        opponent_rating: float,
    ) -> float:
        return self._fallback_ranker.update_rating(agent_id, outcome, opponent_rating)