"""
runtime/consolidation/
Memory Consolidation — extracts reusable workflow templates from episodes.

Provides:
- ConsolidationEngine: full pipeline orchestrator
- EpisodeAnalyzer: episode clustering and pattern detection
- PatternExtractor: common pattern extraction from clusters
- TemplateFormalizer: pattern → WorkflowTemplate conversion
- ConsolidationResult: pipeline result summary
"""

from runtime.consolidation.analyzer import EpisodeAnalyzer, PatternCandidate
from runtime.consolidation.engine import ConsolidationEngine
from runtime.consolidation.extractor import PatternExtractor
from runtime.consolidation.formalizer import TemplateFormalizer
from runtime.consolidation.result import ConsolidationResult

__all__ = [
    "ConsolidationEngine",
    "EpisodeAnalyzer",
    "PatternExtractor",
    "TemplateFormalizer",
    "PatternCandidate",
    "ConsolidationResult",
]

__version__ = "3.0.0"
