"""runtime/crawler/intelligence/filters.py
URL filters for deep crawl traversal.

System 39: Deep Crawl Traversal
"""

from __future__ import annotations

import fnmatch
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Optional, Pattern, Sequence, Union
from urllib.parse import urlparse


@dataclass
class FilterStats:
    total_urls: int = 0
    passed_urls: int = 0
    rejected_urls: int = 0

    def update(self, passed: bool) -> None:
        self.total_urls += 1
        if passed:
            self.passed_urls += 1
        else:
            self.rejected_urls += 1


class URLFilter(ABC):
    """Abstract URL filter: returns True if a URL should be crawled."""

    __slots__ = ("name", "stats")

    def __init__(self, name: Optional[str] = None) -> None:
        self.name = name or self.__class__.__name__
        self.stats = FilterStats()

    @abstractmethod
    def apply(self, url: str) -> bool:
        ...

    def __call__(self, url: str) -> bool:
        result = self.apply(url)
        self.stats.update(result)
        return result


class FilterChain:
    """Apply a list of filters; URL must pass ALL filters to be accepted."""

    def __init__(self, filters: Optional[Sequence[URLFilter]] = None) -> None:
        self.filters: tuple[URLFilter, ...] = tuple(filters or [])
        self.stats = FilterStats()

    def add_filter(self, filter_: URLFilter) -> "FilterChain":
        self.filters = self.filters + (filter_,)
        return self

    def apply(self, url: str) -> bool:
        self.stats.total_urls += 1
        for f in self.filters:
            if not f(url):
                self.stats.rejected_urls += 1
                return False
        self.stats.passed_urls += 1
        return True

    def __call__(self, url: str) -> bool:
        return self.apply(url)


class URLPatternFilter(URLFilter):
    """Include/exclude URL pattern filter.

    Patterns can be glob (default) or regex. A URL passes if it matches
    an include pattern (or no include patterns given) and does not match
    any exclude pattern.
    """

    def __init__(
        self,
        patterns: Union[str, List[str]],
        use_glob: bool = True,
        reverse: bool = False,
        name: Optional[str] = None,
    ) -> None:
        super().__init__(name=name)
        if isinstance(patterns, str):
            patterns = [patterns]
        self.patterns = list(patterns)
        self.use_glob = use_glob
        self.reverse = reverse
        self._compiled: List[Pattern[str]] = []
        for p in self.patterns:
            if use_glob:
                self._compiled.append(re.compile(fnmatch.translate(p)))
            else:
                self._compiled.append(re.compile(p))

    def _matches(self, url: str) -> bool:
        return any(rx.search(url) for rx in self._compiled)

    def apply(self, url: str) -> bool:
        matched = self._matches(url)
        if self.reverse:
            return not matched
        return matched if self.patterns else True


class DomainFilter(URLFilter):
    """Allow or block specific domains."""

    def __init__(
        self,
        allowed_domains: Optional[List[str]] = None,
        blocked_domains: Optional[List[str]] = None,
        name: Optional[str] = None,
    ) -> None:
        super().__init__(name=name)
        self.allowed = {d.lower() for d in (allowed_domains or [])}
        self.blocked = {d.lower() for d in (blocked_domains or [])}

    def apply(self, url: str) -> bool:
        host = urlparse(url).netloc.lower()
        if host in self.blocked:
            return False
        if self.allowed and host not in self.allowed:
            return False
        return True


class ContentTypeFilter(URLFilter):
    """Allow or block URL paths by file extension (acts as a pre-fetch CT guess)."""

    def __init__(
        self,
        allowed: Optional[List[str]] = None,
        blocked: Optional[List[str]] = None,
        name: Optional[str] = None,
    ) -> None:
        super().__init__(name=name)
        self.allowed = {e.lower().lstrip(".") for e in (allowed or [])}
        self.blocked = {e.lower().lstrip(".") for e in (blocked or [])}

    def apply(self, url: str) -> bool:
        path = urlparse(url).path.lower()
        ext = path.rsplit(".", 1)[-1] if "." in path else ""
        if ext and ext in self.blocked:
            return False
        if self.allowed and ext and ext not in self.allowed:
            return False
        return True


class ContentRelevanceFilter(URLFilter):
    """Keyword-based URL relevance: pass if URL or query-string contains a keyword."""

    def __init__(
        self,
        keywords: List[str],
        threshold: int = 1,
        case_insensitive: bool = True,
        name: Optional[str] = None,
    ) -> None:
        super().__init__(name=name)
        self.keywords = [k.lower() if case_insensitive else k for k in keywords]
        self.threshold = threshold
        self.case_insensitive = case_insensitive

    def apply(self, url: str) -> bool:
        target = url.lower() if self.case_insensitive else url
        hits = sum(1 for k in self.keywords if k in target)
        return hits >= self.threshold


class SEOFilter(URLFilter):
    """SEO-friendly URL filter — drops crawl-sink URLs (sessions, fragments, etc.)."""

    def __init__(
        self,
        max_depth: int = 5,
        drop_extensions: Optional[List[str]] = None,
        drop_query_keys: Optional[List[str]] = None,
        name: Optional[str] = None,
    ) -> None:
        super().__init__(name=name)
        self.max_depth = max_depth
        self.drop_extensions = {
            "pdf", "zip", "tar", "gz", "rar", "7z", "exe", "dmg",
            "jpg", "jpeg", "png", "gif", "webp", "svg", "mp4", "mp3",
            "wav", "ogg", "webm", "mov", "avi",
        } | {e.lower().lstrip(".") for e in (drop_extensions or [])}
        self.drop_query_keys = {
            "sessionid", "sid", "phpsessid", "utm_source", "utm_medium",
            "utm_campaign", "utm_term", "utm_content",
        } | {k.lower() for k in (drop_query_keys or [])}

    def apply(self, url: str) -> bool:
        parsed = urlparse(url)
        ext = parsed.path.rsplit(".", 1)[-1].lower() if "." in parsed.path else ""
        if ext in self.drop_extensions:
            return False
        depth = parsed.path.strip("/").count("/") + 1
        if depth > self.max_depth:
            return False
        if parsed.fragment:
            return False
        query_keys = {k.lower() for k in (parsed.query.split("&") if parsed.query else [])}
        query_keys = {k.split("=", 1)[0] for k in query_keys if k}
        if query_keys & self.drop_query_keys:
            return False
        return True
