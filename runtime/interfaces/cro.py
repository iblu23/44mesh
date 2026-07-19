"""
runtime/interfaces/cro.py
CRO Analyzer abstract interface for subsystems 15, 16, 17.

Provides standardized interface for funnel analysis, form optimization,
experiment design, and conversion rate optimization across the mesh.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, List, Optional


@dataclass
class CRORecommendation:
    """A single CRO optimization recommendation."""
    
    category: str  # funnel, form, experiment, trust, ux
    severity: str  # high, medium, low
    issue: str
    suggestion: str
    estimated_impact: Optional[float] = None  # 0.0-1.0 conversion lift estimate
    confidence: Optional[float] = None  # 0.0-1.0 confidence in estimate


@dataclass
class CROBudget:
    """CRO performance budget thresholds."""
    
    min_funnel_completion_rate: float = 0.15
    max_form_abandonment_rate: float = 0.7
    min_experiment_win_rate: float = 0.3
    min_trust_signal_score: float = 0.6
    min_microconversion_rate: float = 0.05
    
    def is_within_budget(self, metric: str, value: float) -> bool:
        """Check if a metric value is within budget."""
        budgets = {
            "funnel_completion_rate": self.min_funnel_completion_rate,
            "form_abandonment_rate": self.max_form_abandonment_rate,
            "experiment_win_rate": self.min_experiment_win_rate,
            "trust_signal_score": self.min_trust_signal_score,
            "microconversion_rate": self.min_microconversion_rate,
        }
        threshold = budgets.get(metric)
        if threshold is None:
            return True
        if metric == "form_abandonment_rate":
            return value <= threshold
        return value >= threshold


class CROAnalyzer(ABC):
    """Abstract base class for CRO analyzers.
    
    All CRO-related subsystems (Funnel, Form, Experiment, Trust)
    should implement this interface for consistent integration.
    """
    
    @abstractmethod
    def analyze(self, data: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze conversion metrics and return standardized results.
        
        Args:
            data: Conversion data including funnel steps, form events, experiments
            
        Returns:
            Dictionary with analysis results, scores, and recommendations
        """
        ...
    
    @abstractmethod
    def get_recommendations(self) -> List[CRORecommendation]:
        """Return optimization recommendations based on last analysis."""
        ...
    
    @abstractmethod
    def check_budget(self, budget: CROBudget) -> List[str]:
        """Verify metrics against CRO budget.
        
        Returns:
            List of budget violation messages (empty if all within budget)
        """
        ...
    
    @property
    @abstractmethod
    def analyzer_id(self) -> str:
        """Unique identifier for this analyzer."""
        ...


class FunnelAnalyzer(CROAnalyzer):
    """Abstract base for funnel analysis."""
    
    @abstractmethod
    def analyze_funnel(
        self, 
        steps: List[Dict[str, Any]], 
        events: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Analyze multi-step funnel conversion.
        
        Args:
            steps: Funnel step definitions with names and conditions
            events: User event stream
            
        Returns:
            Funnel analysis with drop-off points, completion rates, and segments
        """
        ...
    
    @abstractmethod
    def identify_drop_offs(
        self, funnel_result: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Identify significant drop-off points.
        
        Returns:
            List of drop-off points with severity and suggested fixes
        """
        ...
    
    @abstractmethod
    def segment_conversion(
        self, events: List[Dict[str, Any]], segments: List[str]
    ) -> Dict[str, float]:
        """Calculate conversion rates by segment.
        
        Returns:
            Dictionary mapping segment to conversion rate
        """
        ...


class FormOptimizer(CROAnalyzer):
    """Abstract base for form optimization analysis."""
    
    @abstractmethod
    def analyze_form(
        self, 
        form: Dict[str, Any], 
        interactions: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Analyze form interaction patterns.
        
        Returns:
            Field-level analysis with abandonment, error rates, time-to-complete
        """
        ...
    
    @abstractmethod
    def suggest_field_optimizations(
        self, form_analysis: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Suggest form field optimizations.
        
        Returns:
            List of field-specific suggestions (reorder, remove, change type, etc.)
        """
        ...
    
    @abstractmethod
    def detect_friction_points(
        self, interactions: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Detect user friction in form flow.
        
        Returns:
            Friction points (rage clicks, repeated fields, long pauses, etc.)
        """
        ...


class ExperimentDesigner(CROAnalyzer):
    """Abstract base for A/B test and experiment design."""
    
    @abstractmethod
    def design_experiment(
        self, 
        hypothesis: str, 
        baseline_metric: float, 
        minimum_detectable_effect: float
    ) -> Dict[str, Any]:
        """Design an A/B test experiment.
        
        Args:
            hypothesis: Experiment hypothesis statement
            baseline_metric: Current metric value
            minimum_detectable_effect: Minimum effect size to detect
            
        Returns:
            Experiment design with sample size, duration, variants
        """
        ...
    
    @abstractmethod
    def analyze_results(
        self, 
        variant_data: Dict[str, List[float]], 
        metric: str
    ) -> Dict[str, Any]:
        """Analyze experiment results.
        
        Returns:
            Statistical significance, confidence intervals, recommendation
        """
        ...
    
    @abstractmethod
    def suggest_hypotheses(
        self, 
        funnel_analysis: Dict[str, Any], 
        form_analysis: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Suggest test hypotheses based on funnel/form analysis.
        
        Returns:
            List of hypotheses with expected impact and priority
        """
        ...


class TrustSignalAnalyzer(CROAnalyzer):
    """Abstract base for trust signal analysis (testimonials, badges, reviews)."""
    
    @abstractmethod
    def analyze_trust_signals(
        self, page: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Analyze trust signals on a page.
        
        Returns:
            Trust signal score and missing signal types
        """
        ...
    
    @abstractmethod
    def suggest_trust_signals(
        self, 
        page_type: str, 
        audience: str
    ) -> List[Dict[str, Any]]:
        """Suggest trust signals for page type and audience.
        
        Returns:
            Prioritized list of trust signals to add
        """
        ...


__all__ = [
    "CRORecommendation",
    "CROBudget",
    "CROAnalyzer",
    "FunnelAnalyzer",
    "FormOptimizer",
    "ExperimentDesigner",
    "TrustSignalAnalyzer",
]