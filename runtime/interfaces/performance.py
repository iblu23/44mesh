"""
runtime/interfaces/performance.py
Performance Analyzer abstract interface for subsystems 10, 11, 16, 17.

Provides standardized interface for Web Vitals optimization, UX polish,
and accessibility validation across the mesh.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, List, Optional


@dataclass
class PerformanceRecommendation:
    """A single performance optimization recommendation."""
    
    category: str  # lcp, cls, inp, ttfb, fcp, fid
    severity: str  # high, medium, low
    issue: str
    suggestion: str
    estimated_impact: Optional[float] = None  # 0.0-1.0 score


@dataclass
class PerformanceBudget:
    """Performance budget thresholds."""
    
    lcp_ms: int = 2500  # Largest Contentful Paint
    cls_score: float = 0.1  # Cumulative Layout Shift
    inp_ms: int = 200  # Interaction to Next Paint
    ttfb_ms: int = 800  # Time to First Byte
    fcp_ms: int = 1800  # First Contentful Paint
    
    def is_within_budget(self, metric: str, value: float) -> bool:
        """Check if a metric value is within budget."""
        budgets = {
            "lcp": self.lcp_ms,
            "cls": self.cls_score,
            "inp": self.inp_ms,
            "ttfb": self.ttfb_ms,
            "fcp": self.fcp_ms,
        }
        threshold = budgets.get(metric)
        if threshold is None:
            return True
        return value <= threshold


class PerformanceAnalyzer(ABC):
    """Abstract base class for performance analyzers.
    
    All performance-related subsystems (Web Vitals, UX Polish, Accessibility)
    should implement this interface for consistent integration.
    """
    
    @abstractmethod
    def analyze(self, metrics: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze metrics and return standardized results.
        
        Args:
            metrics: Raw metric data including LCP, CLS, INP, TTFB values
            
        Returns:
            Dictionary with analysis results, scores, and recommendations
        """
        ...
    
    @abstractmethod
    def get_recommendations(self) -> List[PerformanceRecommendation]:
        """Return optimization recommendations based on last analysis."""
        ...
    
    @abstractmethod
    def check_budget(self, budget: PerformanceBudget) -> List[str]:
        """Verify metrics against performance budget.
        
        Returns:
            List of budget violation messages (empty if all within budget)
        """
        ...
    
    @property
    @abstractmethod
    def analyzer_id(self) -> str:
        """Unique identifier for this analyzer."""
        ...


class AccessibilityAnalyzer(PerformanceAnalyzer):
    """Abstract base for accessibility analyzers (WCAG AAA compliance)."""
    
    @abstractmethod
    def verify_contrast(
        self, foreground: str, background: str
    ) -> float:
        """Verify color contrast ratio.
        
        Returns:
            Contrast ratio (should be >= 7.0 for WCAG AAA)
        """
        ...
    
    @abstractmethod
    def verify_keyboard_nav(self, element: Dict[str, Any]) -> bool:
        """Verify keyboard navigation support."""
        ...
    
    @abstractmethod
    def verify_aria(self, element: Dict[str, Any]) -> List[str]:
        """Verify ARIA attributes.
        
        Returns:
            List of missing or incorrect ARIA attributes
        """
        ...


class UXPolishAnalyzer(PerformanceAnalyzer):
    """Abstract base for microinteraction analyzers."""
    
    @abstractmethod
    def analyze_interaction(
        self, element: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Analyze interaction microinteractions.
        
        Returns:
            Analysis with timing, transitions, and feedback scores
        """
        ...
    
    @abstractmethod
    def suggest_transitions(
        self, element_type: str
    ) -> Dict[str, str]:
        """Suggest optimal transition values.
        
        Returns:
            Dictionary with duration, easing, and other CSS transition values
        """
        ...


__all__ = [
    "PerformanceRecommendation",
    "PerformanceBudget",
    "PerformanceAnalyzer",
    "AccessibilityAnalyzer",
    "UXPolishAnalyzer",
]