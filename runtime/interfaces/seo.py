"""
runtime/interfaces/seo.py
SEO Analyzer abstract interface for subsystems 11, 12, 13, 14.

Provides standardized interface for E-E-A-T compliance, structured data,
internal linking, and authority signals across the mesh.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, List, Optional


@dataclass
class SEORecommendation:
    """A single SEO optimization recommendation."""
    
    category: str  # e.g., "eeat", "structured_data", "internal_linking", "authority"
    severity: str  # high, medium, low
    issue: str
    suggestion: str
    estimated_impact: Optional[float] = None  # 0.0-1.0 score


@dataclass
class SEOBudget:
    """SEO score thresholds and budgets."""
    
    min_eeat_score: float = 0.7
    min_structured_data_coverage: float = 0.9
    min_internal_link_ratio: float = 0.3
    max_orphan_pages: int = 5
    min_authority_score: float = 0.6
    
    def is_within_budget(self, metric: str, value: float) -> bool:
        """Check if a metric value is within budget."""
        budgets = {
            "eeat_score": self.min_eeat_score,
            "structured_data_coverage": self.min_structured_data_coverage,
            "internal_link_ratio": self.min_internal_link_ratio,
            "orphan_pages": self.max_orphan_pages,
            "authority_score": self.min_authority_score,
        }
        threshold = budgets.get(metric)
        if threshold is None:
            return True
        if metric == "orphan_pages":
            return value <= threshold
        return value >= threshold


class SEOAnalyzer(ABC):
    """Abstract base class for SEO analyzers.
    
    All SEO-related subsystems (E-E-A-T, Structured Data, Internal Linking, Authority)
    should implement this interface for consistent integration.
    """
    
    @abstractmethod
    def analyze(self, content: Dict[str, Any]) -> Dict[str, Any]:
        """Analyze SEO metrics and return standardized results.
        
        Args:
            content: Content data including page content, metadata, links, entities
            
        Returns:
            Dictionary with analysis results, scores, and recommendations
        """
        ...
    
    @abstractmethod
    def get_recommendations(self) -> List[SEORecommendation]:
        """Return optimization recommendations based on last analysis."""
        ...
    
    @abstractmethod
    def check_budget(self, budget: SEOBudget) -> List[str]:
        """Verify metrics against SEO budget.
        
        Returns:
            List of budget violation messages (empty if all within budget)
        """
        ...
    
    @property
    @abstractmethod
    def analyzer_id(self) -> str:
        """Unique identifier for this analyzer."""
        ...


class EEATAnalyzer(SEOAnalyzer):
    """Abstract base for E-E-A-T (Experience, Expertise, Authoritativeness, Trustworthiness) analyzers."""
    
    @abstractmethod
    def verify_expertise(
        self, author: Dict[str, Any], content: str
    ) -> Dict[str, Any]:
        """Verify author expertise signals.
        
        Returns:
            Dictionary with expertise score and evidence
        """
        ...
    
    @abstractmethod
    def verify_experience(
        self, content: str, metadata: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Verify first-hand experience signals.
        
        Returns:
            Dictionary with experience score and evidence
        """
        ...
    
    @abstractmethod
    def verify_authority(
        self, author_info: Dict[str, Any], citations: List[str]
    ) -> Dict[str, Any]:
        """Verify authoritativeness signals."""
        ...
    
    @abstractmethod
    def verify_trustworthiness(
        self, content: str, page_info: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Verify trustworthiness signals."""
        ...


class StructuredDataAnalyzer(SEOAnalyzer):
    """Abstract base for structured data / schema.org analyzers."""
    
    @abstractmethod
    def validate_schema(
        self, schema: Dict[str, Any], schema_type: str
    ) -> Dict[str, Any]:
        """Validate structured data against schema type.
        
        Returns:
            Validation result with errors, warnings, and score
        """
        ...
    
    @abstractmethod
    def generate_schema(
        self, 
        content: Dict[str, Any], 
        schema_type: str
    ) -> Dict[str, Any]:
        """Generate structured data for content type.
        
        Args:
            content: Content data (product, article, medical procedure, etc.)
            schema_type: Schema.org type (Product, MedicalProcedure, FAQPage, etc.)
            
        Returns:
            Generated JSON-LD schema
        """
        ...
    
    @abstractmethod
    def extract_entities(self, html: str) -> List[Dict[str, Any]]:
        """Extract schema.org entities from HTML."""
        ...


class InternalLinkingAnalyzer(SEOAnalyzer):
    """Abstract base for internal linking analyzers."""
    
    @abstractmethod
    def analyze_link_graph(
        self, pages: List[Dict[str, Any]], links: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Analyze internal link graph topology.
        
        Returns:
            Analysis with cluster detection, PageRank, orphan pages
        """
        ...
    
    @abstractmethod
    def suggest_links(
        self, 
        source_url: str, 
        target_candidates: List[str],
        context: str
    ) -> List[Dict[str, Any]]:
        """Suggest contextual internal links.
        
        Returns:
            List of link suggestions with anchor text and relevance scores
        """
        ...
    
    @abstractmethod
    def detect_cannibalization(
        self, pages: List[Dict[str, Any]], keywords: List[str]
    ) -> List[Dict[str, Any]]:
        """Detect keyword cannibalization.
        
        Returns:
            List of cannibalization issues with affected pages
        """
        ...


__all__ = [
    "SEORecommendation",
    "SEOBudget",
    "SEOAnalyzer",
    "EEATAnalyzer",
    "StructuredDataAnalyzer",
    "InternalLinkingAnalyzer",
]