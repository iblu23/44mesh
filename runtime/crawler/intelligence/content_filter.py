"""runtime/crawler/intelligence/content_filter.py
Relevant-content filters: BM25 and Pruning (BeautifulSoup-backed).

System 40: Content Extraction Intelligence
"""

from __future__ import annotations

import math
import re
from abc import ABC, abstractmethod
from typing import List, Optional, Set

_EXCLUDED_TAGS: Set[str] = {
    "nav", "footer", "header", "aside", "script", "style", "noscript",
    "form", "iframe", "svg", "button",
}

_PRESERVED_TAGS: Set[str] = {
    "article", "main", "section", "div", "p", "table", "ul", "ol",
    "li", "h1", "h2", "h3", "h4", "h5", "h6",
}


class RelevantContentFilter(ABC):
    """Abstract content filter: HTML → list of cleaned text chunks."""

    def __init__(self, user_query: Optional[str] = None) -> None:
        self.user_query = user_query

    @abstractmethod
    def filter_content(self, html: str, min_word_threshold: int = 50) -> List[str]:
        ...

    def __call__(self, html: str, min_word_threshold: int = 50) -> List[str]:
        return self.filter_content(html, min_word_threshold=min_word_threshold)

    def _is_excluded(self, tag_name: str) -> bool:
        return tag_name.lower() in _EXCLUDED_TAGS

    def _extract_text_chunks(self, soup) -> List[str]:
        chunks: List[str] = []
        for tag in soup.find_all(["article", "main", "section", "div", "p"]):
            if self._is_excluded(tag.name or ""):
                continue
            text = tag.get_text(separator=" ", strip=True)
            if text and len(text.split()) >= 5:
                chunks.append(text)
        return chunks


class BM25ContentFilter(RelevantContentFilter):
    """Rank text chunks against the user query using BM25."""

    def __init__(
        self,
        user_query: Optional[str] = None,
        bm25_threshold: float = 1.0,
    ) -> None:
        super().__init__(user_query=user_query)
        self.bm25_threshold = bm25_threshold

    def filter_content(self, html: str, min_word_threshold: int = 50) -> List[str]:
        try:
            from bs4 import BeautifulSoup
        except Exception:
            return []

        soup = BeautifulSoup(html, "lxml")
        body = soup.body or soup
        chunks = self._extract_text_chunks(body)
        if not chunks:
            return []
        if not self.user_query:
            return [c for c in chunks if len(c.split()) >= min_word_threshold]

        scores = self._bm25(self.user_query, chunks)
        scored = sorted(zip(chunks, scores), key=lambda x: x[1], reverse=True)
        return [c for c, s in scored if s >= self.bm25_threshold]

    @staticmethod
    def _bm25(query: str, documents: List[str], k1: float = 1.5, b: float = 0.75) -> List[float]:
        query_terms = set(re.findall(r"\w+", query.lower()))
        if not query_terms or not documents:
            return [0.0] * len(documents)

        tokenized = [re.findall(r"\w+", d.lower()) for d in documents]
        n = len(documents)
        avg_len = sum(len(t) for t in tokenized) / n if n else 0.0
        df: dict[str, int] = {}
        for toks in tokenized:
            for term in set(toks):
                df[term] = df.get(term, 0) + 1

        scores: List[float] = []
        for toks in tokenized:
            doc_len = len(toks)
            score = 0.0
            for term in query_terms:
                if term not in df:
                    continue
                tf = toks.count(term)
                idf = math.log(1 + (n - df[term] + 0.5) / (df[term] + 0.5))
                denom = tf + k1 * (1 - b + b * (doc_len / avg_len if avg_len else 0))
                score += idf * (tf * (k1 + 1)) / denom if denom else 0.0
            scores.append(score)
        return scores


class PruningContentFilter(RelevantContentFilter):
    """Density-based pruning: drop nodes whose text/link ratio is too low.

    A simplified port of crawl4ai's PruningContentFilter — keeps nodes
    that look like real content (high text density, preserved tag name,
    reasonable word count).
    """

    def __init__(
        self,
        user_query: Optional[str] = None,
        min_word_threshold: int = 50,
        threshold: float = 0.45,
        threshold_type: str = "fixed",
    ) -> None:
        super().__init__(user_query=user_query)
        self.min_word_threshold = min_word_threshold
        self.threshold = threshold
        self.threshold_type = threshold_type

    def filter_content(self, html: str, min_word_threshold: int = 50) -> List[str]:
        try:
            from bs4 import BeautifulSoup
        except Exception:
            return []

        soup = BeautifulSoup(html, "lxml")
        for tag in soup.find_all(["script", "style", "noscript"]):
            tag.decompose()
        body = soup.body or soup

        chunks: List[str] = []
        for tag in body.find_all(_PRESERVED_TAGS):
            text = tag.get_text(separator=" ", strip=True)
            if not text or len(text.split()) < min_word_threshold:
                continue
            score = self._composite_score(tag)
            if score >= self.threshold:
                chunks.append(text)

        if not chunks:
            fallback = body.get_text(separator=" ", strip=True)
            if fallback:
                chunks.append(fallback)
        return chunks

    @staticmethod
    def _composite_score(tag) -> float:
        text = tag.get_text(separator=" ", strip=True)
        text_len = len(text)
        if text_len == 0:
            return 0.0
        tag_len = len(str(tag))
        link_text_len = sum(
            len(t.get_text(strip=True)) for t in tag.find_all("a")
        )
        density = text_len / max(1, tag_len)
        link_ratio = link_text_len / text_len
        score = density * (1.0 - link_ratio)
        return min(1.0, max(0.0, score))
