"""runtime/crawler/intelligence/scorers.py
URL scorers for prioritising the crawl frontier.

System 39: Deep Crawl Traversal
"""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import List, Optional
from urllib.parse import urlparse


@dataclass
class ScoringStats:
    total_urls: int = 0
    scores: List[float] = field(default_factory=list)

    def record(self, score: float) -> None:
        self.total_urls += 1
        self.scores.append(score)

    @property
    def average(self) -> float:
        return sum(self.scores) / len(self.scores) if self.scores else 0.0


class URLScorer(ABC):
    """Abstract URL scorer: returns a non-negative float for a URL."""

    __slots__ = ("name", "stats")

    def __init__(self, name: Optional[str] = None) -> None:
        self.name = name or self.__class__.__name__
        self.stats = ScoringStats()

    @abstractmethod
    def score(self, url: str) -> float:
        ...

    def __call__(self, url: str) -> float:
        s = self.score(url)
        self.stats.record(s)
        return s


class CompositeScorer(URLScorer):
    """Weighted sum of multiple scorers."""

    def __init__(
        self,
        scorers: List[URLScorer],
        weights: Optional[List[float]] = None,
        name: Optional[str] = None,
    ) -> None:
        super().__init__(name=name or "composite")
        self.scorers = list(scorers)
        if weights is None:
            weights = [1.0] * len(self.scorers)
        if len(weights) != len(self.scorers):
            raise ValueError("weights and scorers must have the same length")
        self.weights = weights

    def score(self, url: str) -> float:
        total = 0.0
        for scorer, w in zip(self.scorers, self.weights):
            total += w * scorer(url)
        return total


class KeywordRelevanceScorer(URLScorer):
    """Score by keyword hits in the URL string."""

    def __init__(self, keywords: List[str], weight: float = 1.0, name: Optional[str] = None) -> None:
        super().__init__(name=name or "keyword")
        self.keywords = [k.lower() for k in keywords]
        self.weight = weight

    def score(self, url: str) -> float:
        target = url.lower()
        hits = sum(1 for k in self.keywords if k in target)
        return self.weight * hits


class PathDepthScorer(URLScorer):
    """Prefer shallower URLs (higher score for shorter paths)."""

    def __init__(self, optimal_depth: int = 2, name: Optional[str] = None) -> None:
        super().__init__(name=name or "path_depth")
        self.optimal_depth = optimal_depth

    def score(self, url: str) -> float:
        path = urlparse(url).path.strip("/")
        depth = path.count("/") + 1 if path else 0
        if depth == 0:
            return 0.5
        diff = abs(depth - self.optimal_depth)
        return max(0.0, 1.0 - (diff * 0.25))


class ContentTypeScorer(URLScorer):
    """Prefer HTML content (drops known media/data extensions)."""

    _HIGH_VALUE = {"", "html", "htm", "php", "asp", "aspx", "jsp"}
    _MEDIUM_VALUE = {"xml", "json", "txt", "rss", "atom"}

    def __init__(self, name: Optional[str] = None) -> None:
        super().__init__(name=name or "content_type")

    def score(self, url: str) -> float:
        ext = urlparse(url).path.rsplit(".", 1)[-1].lower() if "." in urlparse(url).path else ""
        if ext in self._HIGH_VALUE:
            return 1.0
        if ext in self._MEDIUM_VALUE:
            return 0.5
        return 0.0


class FreshnessScorer(URLScorer):
    """Bonus for URLs containing a recent year (2024+) or date-like fragment."""

    _YEAR_RE = re.compile(r"(20\d{2})")

    def __init__(self, current_year: Optional[int] = None, name: Optional[str] = None) -> None:
        super().__init__(name=name or "freshness")
        self.current_year = current_year or datetime.now(timezone.utc).year

    def score(self, url: str) -> float:
        years = [int(m) for m in self._YEAR_RE.findall(url)]
        if not years:
            return 0.0
        latest = max(years)
        diff = max(0, self.current_year - latest)
        return max(0.0, 1.0 - (diff * 0.25))


class DomainAuthorityScorer(URLScorer):
    """Heuristic authority score from a host → score map.

    Hosts not in the map get a default. Useful for prioritising known
    rave-platform sources (ra.co, residentadvisor.net, bandcamp.com,
    soundcloud.com, discogs.com, etc.).
    """

    def __init__(
        self,
        authority_map: Optional[dict[str, float]] = None,
        default: float = 0.3,
        name: Optional[str] = None,
    ) -> None:
        super().__init__(name=name or "domain_authority")
        self.authority_map = {k.lower(): v for k, v in (authority_map or {}).items()}
        self.default = default

    def score(self, url: str) -> float:
        host = urlparse(url).netloc.lower()
        if host in self.authority_map:
            return self.authority_map[host]
        for known, value in self.authority_map.items():
            if host.endswith(known):
                return value
        return self.default
