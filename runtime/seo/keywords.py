"""
runtime/seo/keywords.py
Keyword research and analysis.

System 09: SEO Intelligence Engine
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Set, Tuple

from runtime.interfaces import Result


@dataclass
class KeywordMetrics:
    """Metrics for a keyword."""

    keyword: str
    search_volume: int = 0  # Monthly searches (estimated)
    difficulty: int = 50  # 0-100 ranking difficulty
    cpc: float = 0.0  # Cost per click
    competition: str = "medium"  # low, medium, high


@dataclass
class KeywordAnalysis:
    """Complete keyword analysis."""

    primary_keyword: str
    secondary_keywords: List[str] = field(default_factory=list)
    related_keywords: List[KeywordMetrics] = field(default_factory=list)
    density_analysis: Dict[str, float] = field(default_factory=dict)
    recommendations: List[str] = field(default_factory=list)


class KeywordResearch:
    """
    Keyword research and analysis tool.

    Features:
    - Keyword extraction from content
    - Density analysis
    - Related keyword suggestions
    - Long-tail keyword discovery
    - Competitor keyword analysis
    """

    # Common stop words to exclude
    STOP_WORDS: Set[str] = {
        "the", "a", "an", "and", "or", "but", "in", "on", "at", "to", "for",
        "of", "with", "by", "from", "as", "is", "was", "are", "be", "been",
        "have", "has", "had", "do", "does", "did", "will", "would", "could",
        "should", "may", "might", "must", "can", "need", "shall", "this",
        "that", "these", "those", "i", "you", "he", "she", "it", "we", "they",
    }

    def __init__(self) -> None:
        self._keyword_database: Dict[str, KeywordMetrics] = {}

    def extract_keywords(
        self,
        content: str,
        max_keywords: int = 20,
        min_length: int = 3,
    ) -> Result[List[Tuple[str, int]], Exception]:
        """
        Extract keywords from content.

        Returns list of (keyword, frequency) tuples sorted by frequency.
        """
        try:
            # Clean and tokenize
            text = content.lower()
            # Remove HTML tags
            text = re.sub(r"<[^>]+>", " ", text)
            # Extract words
            words = re.findall(r"\b[a-z]+\b", text)

            # Filter stop words and short words
            filtered = [
                w for w in words
                if w not in self.STOP_WORDS and len(w) >= min_length
            ]

            # Count frequencies
            word_counts = Counter(filtered)

            # Get top keywords
            top_keywords = word_counts.most_common(max_keywords)

            return Result.ok(top_keywords)

        except Exception as e:
            return Result.err(e)

    def analyze_density(
        self,
        content: str,
        keywords: List[str],
    ) -> Result[Dict[str, float], Exception]:
        """
        Calculate keyword density for given keywords.

        Returns dictionary of keyword -> density percentage.
        """
        try:
            # Clean content
            text = content.lower()
            text = re.sub(r"<[^>]+>", " ", text)
            words = re.findall(r"\b[a-z]+\b", text)
            total_words = len(words)

            if total_words == 0:
                return Result.ok({})

            # Calculate density for each keyword
            densities = {}
            for keyword in keywords:
                keyword_lower = keyword.lower()
                # Count exact matches and variations
                count = sum(
                    1 for word in words
                    if keyword_lower in word or word in keyword_lower
                )
                density = (count / total_words) * 100
                densities[keyword] = round(density, 2)

            return Result.ok(densities)

        except Exception as e:
            return Result.err(e)

    def get_suggestions(
        self,
        seed_keyword: str,
        count: int = 10,
    ) -> Result[List[KeywordMetrics], Exception]:
        """
        Get related keyword suggestions.

        Simulates keyword research tool with generated suggestions.
        """
        try:
            suggestions = []

            # Generate variations
            variations = [
                f"{seed_keyword} guide",
                f"{seed_keyword} tutorial",
                f"{seed_keyword} best practices",
                f"how to {seed_keyword}",
                f"{seed_keyword} examples",
                f"{seed_keyword} vs",
                f"best {seed_keyword}",
                f"{seed_keyword} tools",
                f"learn {seed_keyword}",
                f"{seed_keyword} 2024",
            ]

            for i, kw in enumerate(variations[:count]):
                # Simulate metrics
                volume = max(100, 10000 - (i * 800))
                difficulty = min(100, 30 + (i * 5))

                suggestions.append(
                    KeywordMetrics(
                        keyword=kw,
                        search_volume=volume,
                        difficulty=difficulty,
                        cpc=round(0.5 + (i * 0.3), 2),
                        competition="medium" if difficulty < 60 else "high",
                    )
                )

            return Result.ok(suggestions)

        except Exception as e:
            return Result.err(e)

    def analyze_competitor_keywords(
        self,
        competitor_content: List[str],
        target_keywords: List[str],
    ) -> Result[Dict[str, Any], Exception]:
        """
        Analyze competitor content for keyword usage.

        Returns comparison metrics.
        """
        try:
            all_keywords = []
            for content in competitor_content:
                result = self.extract_keywords(content, max_keywords=50)
                if result.is_ok and result.value:
                    all_keywords.extend([k[0] for k in result.value])

            # Count competitor keywords
            competitor_counts = Counter(all_keywords)

            # Find gaps
            competitor_top = set(k for k, _ in competitor_counts.most_common(30))
            target_set = set(k.lower() for k in target_keywords)
            gaps = competitor_top - target_set

            # Find opportunities (keywords competitors use heavily)
            opportunities = [
                {"keyword": k, "frequency": c}
                for k, c in competitor_counts.most_common(10)
                if k not in target_set
            ]

            return Result.ok({
                "competitor_keyword_count": len(competitor_counts),
                "your_keywords": len(target_keywords),
                "gaps": list(gaps)[:10],
                "opportunities": opportunities,
                "overlap": len(competitor_top & target_set),
            })

        except Exception as e:
            return Result.err(e)

    def full_analysis(
        self,
        content: str,
        primary_keyword: str,
    ) -> Result[KeywordAnalysis, Exception]:
        """
        Perform complete keyword analysis.

        Returns comprehensive analysis with recommendations.
        """
        try:
            # Extract top keywords
            keywords_result = self.extract_keywords(content, max_keywords=30)
            if keywords_result.error:
                return Result.err(keywords_result.error)

            extracted = keywords_result.value or []

            # Analyze density
            top_words = [k[0] for k in extracted[:10]]
            density_result = self.analyze_density(content, top_words)
            densities = density_result.value or {}

            # Get suggestions
            suggestions_result = self.get_suggestions(primary_keyword, count=15)
            suggestions = suggestions_result.value or []

            # Find secondary keywords (extracted but not primary)
            secondary = [
                k for k, _ in extracted[:5]
                if k != primary_keyword.lower()
            ]

            # Generate recommendations
            recommendations = []

            primary_density = densities.get(primary_keyword.lower(), 0)
            if primary_density < 0.5:
                recommendations.append(
                    f"Increase primary keyword usage (current: {primary_density}%, target: 1-2%)"
                )
            elif primary_density > 3:
                recommendations.append(
                    f"Reduce primary keyword density (current: {primary_density}%, risk of over-optimization)"
                )

            if len(secondary) < 3:
                recommendations.append(
                    "Add more related/secondary keywords for semantic relevance"
                )

            return Result.ok(
                KeywordAnalysis(
                    primary_keyword=primary_keyword,
                    secondary_keywords=secondary,
                    related_keywords=suggestions,
                    density_analysis=densities,
                    recommendations=recommendations,
                )
            )

        except Exception as e:
            return Result.err(e)
