"""
runtime/seo/content.py
Content SEO optimization.

System 09: SEO Intelligence Engine
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from runtime.interfaces import Result


@dataclass
class ContentStructure:
    """Optimized content structure."""

    title: str
    headings: List[Dict[str, Any]] = field(default_factory=list)
    paragraphs: List[str] = field(default_factory=list)
    lists: List[Dict[str, Any]] = field(default_factory=list)
    word_count: int = 0
    readability_score: float = 0.0
    seo_score: float = 0.0


@dataclass
class ContentRecommendation:
    """Content improvement recommendation."""

    category: str
    priority: str  # high, medium, low
    message: str
    action: str


class ContentSEO:
    """
    Content optimization for SEO.

    Features:
    - Content structure analysis
    - Readability scoring
    - SEO content scoring
    - Internal linking suggestions
    - Content length optimization
    - Heading structure validation
    """

    def __init__(self) -> None:
        self._readability_weights = {
            "sentence_length": 0.3,
            "word_complexity": 0.3,
            "paragraph_structure": 0.4,
        }

    def analyze_structure(
        self,
        content: str,
    ) -> Result[ContentStructure, Exception]:
        """Analyze and extract content structure."""
        try:
            # Extract title
            title_match = re.search(r"<h1[^>]*>(.*?)</h1>", content, re.DOTALL)
            title = ""
            if title_match:
                title = re.sub(r"<[^>]+>", "", title_match.group(1)).strip()

            # Extract all headings
            headings = []
            for level in range(1, 7):
                pattern = rf"<h{level}[^>]*>(.*?)</h{level}>"
                matches = re.findall(pattern, content, re.DOTALL | re.IGNORECASE)
                for match in matches:
                    text = re.sub(r"<[^>]+>", "", match).strip()
                    headings.append({
                        "level": level,
                        "text": text,
                        "slug": self._slugify(text),
                    })

            # Extract paragraphs
            paragraphs = re.findall(
                r"<p[^>]*>(.*?)</p>", content, re.DOTALL | re.IGNORECASE
            )
            clean_paragraphs = [
                re.sub(r"<[^>]+>", " ", p).strip()
                for p in paragraphs
            ]
            clean_paragraphs = [p for p in clean_paragraphs if p]

            # Extract lists
            lists = []
            ul_matches = re.findall(
                r"<ul[^>]*>(.*?)</ul>", content, re.DOTALL | re.IGNORECASE
            )
            for ul in ul_matches:
                items = re.findall(r"<li[^>]*>(.*?)</li>", ul, re.DOTALL | re.IGNORECASE)
                lists.append({
                    "type": "unordered",
                    "items": [re.sub(r"<[^>]+>", "", item).strip() for item in items],
                })

            # Calculate word count
            all_text = " ".join(clean_paragraphs)
            word_count = len(all_text.split())

            # Calculate scores
            readability = self._calculate_readability(all_text)
            seo_score = self._calculate_seo_score(content, headings, word_count)

            return Result.ok(
                ContentStructure(
                    title=title,
                    headings=headings,
                    paragraphs=clean_paragraphs,
                    lists=lists,
                    word_count=word_count,
                    readability_score=readability,
                    seo_score=seo_score,
                )
            )

        except Exception as e:
            return Result.err(e)

    def optimize_content(
        self,
        content: str,
        target_keyword: str,
        min_words: int = 500,
    ) -> Result[List[ContentRecommendation], Exception]:
        """
        Generate optimization recommendations for content.

        Returns list of actionable recommendations.
        """
        try:
            structure_result = self.analyze_structure(content)
            if structure_result.error:
                return Result.err(structure_result.error)

            structure = structure_result.value
            recommendations = []

            # Check word count
            if structure.word_count < min_words:
                recommendations.append(
                    ContentRecommendation(
                        category="length",
                        priority="high",
                        message=f"Content too short ({structure.word_count} words, target: {min_words})",
                        action=f"Expand content to at least {min_words} words",
                    )
                )

            # Check heading structure
            h1_count = sum(1 for h in structure.headings if h["level"] == 1)
            if h1_count == 0:
                recommendations.append(
                    ContentRecommendation(
                        category="structure",
                        priority="high",
                        message="Missing H1 heading",
                        action="Add an H1 heading with primary keyword",
                    )
                )
            elif h1_count > 1:
                recommendations.append(
                    ContentRecommendation(
                        category="structure",
                        priority="medium",
                        message=f"Multiple H1 headings ({h1_count})",
                        action="Consolidate to single H1 heading",
                    )
                )

            # Check for target keyword in key places
            content_lower = content.lower()
            keyword_lower = target_keyword.lower()

            if structure.title and keyword_lower not in structure.title.lower():
                recommendations.append(
                    ContentRecommendation(
                        category="keywords",
                        priority="high",
                        message="Primary keyword not in H1/title",
                        action=f"Include '{target_keyword}' in H1 heading",
                    )
                )

            # Check first paragraph
            if structure.paragraphs:
                first_p = structure.paragraphs[0].lower()
                if keyword_lower not in first_p:
                    recommendations.append(
                        ContentRecommendation(
                            category="keywords",
                            priority="medium",
                            message="Primary keyword not in first paragraph",
                            action="Add primary keyword to opening paragraph",
                        )
                    )

            # Check readability
            if structure.readability_score < 60:
                recommendations.append(
                    ContentRecommendation(
                        category="readability",
                        priority="medium",
                        message=f"Readability score low ({structure.readability_score:.0f}/100)",
                        action="Simplify sentences, use shorter words",
                    )
                )

            # Check for lists (good for featured snippets)
            if len(structure.lists) == 0 and structure.word_count > 800:
                recommendations.append(
                    ContentRecommendation(
                        category="formatting",
                        priority="low",
                        message="Long content without lists",
                        action="Add bullet or numbered lists for better scannability",
                    )
                )

            # Check internal links
            internal_links = len(
                re.findall(r'href=["\']/(?!/)[^"\']*["\']', content, re.IGNORECASE)
            )
            if internal_links < 3 and structure.word_count > 500:
                recommendations.append(
                    ContentRecommendation(
                        category="linking",
                        priority="medium",
                        message=f"Few internal links ({internal_links})",
                        action="Add 3-5 relevant internal links",
                    )
                )

            return Result.ok(recommendations)

        except Exception as e:
            return Result.err(e)

    def suggest_internal_links(
        self,
        content: str,
        available_pages: List[Dict[str, str]],
        max_suggestions: int = 5,
    ) -> Result[List[Dict[str, Any]], Exception]:
        """
        Suggest internal linking opportunities.

        Args:
            content: Current page content
            available_pages: List of {url, title, keywords} for other pages
            max_suggestions: Maximum suggestions to return

        Returns:
            List of link suggestions with anchor text recommendations
        """
        try:
            suggestions = []
            content_lower = content.lower()

            for page in available_pages:
                page_keywords = page.get("keywords", "").lower().split(",")
                page_url = page.get("url", "")
                page_title = page.get("title", "")

                # Check if any keyword appears in content
                matches = []
                for keyword in page_keywords:
                    keyword = keyword.strip()
                    if keyword and keyword in content_lower:
                        # Find occurrences
                        count = content_lower.count(keyword)
                        matches.append({"keyword": keyword, "count": count})

                if matches:
                    # Sort by count
                    matches.sort(key=lambda x: x["count"], reverse=True)
                    best_match = matches[0]

                    suggestions.append({
                        "target_url": page_url,
                        "target_title": page_title,
                        "suggested_anchor": best_match["keyword"],
                        "context": f"Appears {best_match['count']} times in content",
                        "priority": "high" if best_match["count"] > 2 else "medium",
                    })

                if len(suggestions) >= max_suggestions:
                    break

            return Result.ok(suggestions)

        except Exception as e:
            return Result.err(e)

    def _calculate_readability(self, text: str) -> float:
        """Calculate simplified readability score (0-100)."""
        if not text:
            return 0

        sentences = re.split(r"[.!?]+", text)
        sentences = [s.strip() for s in sentences if s.strip()]

        if not sentences:
            return 0

        words = text.split()

        # Average sentence length
        avg_sentence_len = len(words) / len(sentences) if sentences else 0

        # Long words (>6 characters)
        long_words = sum(1 for w in words if len(w) > 6)
        long_word_ratio = long_words / len(words) if words else 0

        # Score (higher is easier to read)
        # Ideal: sentences < 20 words, < 20% long words
        sentence_score = max(0, 50 - (avg_sentence_len - 15) * 2)
        word_score = max(0, 50 - (long_word_ratio - 0.2) * 100)

        return min(100, (sentence_score + word_score))

    def _calculate_seo_score(
        self, content: str, headings: List[Dict], word_count: int
    ) -> float:
        """Calculate SEO content score (0-100)."""
        score = 50  # Base score

        # Word count (optimal: 500-1500)
        if 500 <= word_count <= 1500:
            score += 15
        elif word_count >= 300:
            score += 5

        # Heading structure
        h2_count = sum(1 for h in headings if h["level"] == 2)
        if h2_count >= 2:
            score += 10

        # Images (alt tags)
        images = re.findall(r"<img", content, re.IGNORECASE)
        images_with_alt = re.findall(r'<img[^>]*alt=["\'][^"\']+["\']', content, re.IGNORECASE)
        if images and len(images_with_alt) == len(images):
            score += 10

        # Internal links
        internal_links = len(
            re.findall(r'href=["\']/(?!/)[^"\']*["\']', content, re.IGNORECASE)
        )
        if internal_links >= 3:
            score += 10

        # Lists (good for snippets)
        lists = re.findall(r"<(ul|ol)[^>]*>", content, re.IGNORECASE)
        if lists:
            score += 5

        return min(100, score)

    def _slugify(self, text: str) -> str:
        """Convert text to URL slug."""
        text = text.lower()
        text = re.sub(r"[^\w\s-]", "", text)
        text = re.sub(r"[-\s]+", "-", text)
        return text.strip("-")

    def generate_toc(
        self,
        headings: List[Dict[str, Any]],
        max_depth: int = 3,
    ) -> Result[str, Exception]:
        """Generate HTML table of contents from headings."""
        try:
            if not headings:
                return Result.ok("")

            toc_lines = ['<nav class="toc"><ul>']

            current_level = 1
            for heading in headings:
                level = heading["level"]
                if level > max_depth:
                    continue

                text = heading["text"]
                slug = heading.get("slug", self._slugify(text))

                # Handle nesting
                if level > current_level:
                    toc_lines.append("<ul>")
                elif level < current_level:
                    toc_lines.append("</ul>")

                toc_lines.append(
                    f'<li><a href="#{slug}">{text}</a></li>'
                )
                current_level = level

            # Close all open lists
            while current_level > 1:
                toc_lines.append("</ul>")
                current_level -= 1

            toc_lines.append("</ul></nav>")

            return Result.ok("\n".join(toc_lines))

        except Exception as e:
            return Result.err(e)
