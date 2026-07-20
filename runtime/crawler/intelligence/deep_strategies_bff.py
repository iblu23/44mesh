"""runtime/crawler/intelligence/deep_strategies_bff.py
BestFirst deep crawl strategy (priority-queue driven).

System 39: Deep Crawl Traversal
"""

from __future__ import annotations

import heapq
from typing import Any, AsyncGenerator, Dict, List, Optional, Set, Tuple

from runtime.crawler.intelligence.deep_strategy import DeepCrawlStrategy
from runtime.crawler.intelligence.deep_strategies import (
    _make_error_result,
    _normalize,
    _same_host,
)
from runtime.crawler.intelligence.filters import FilterChain
from runtime.crawler.intelligence.scorers import CompositeScorer, URLScorer


class BestFirstCrawlingStrategy(DeepCrawlStrategy):
    """Best-first crawl driven by a URLScorer (priority queue).

    The frontier is a min-heap keyed on the negated score so higher-scoring
    URLs are crawled first. Supports max_depth, max_urls, URL filters, and
    an optional score_threshold (URLs below the threshold are dropped).
    """

    def __init__(
        self,
        max_depth: int = 3,
        max_urls: int = 100,
        url_filters: Optional[FilterChain] = None,
        scorer: Optional[URLScorer] = None,
        include_external: bool = False,
        score_threshold: float = 0.0,
    ) -> None:
        self.max_depth = max(1, max_depth)
        self.max_urls = max(1, max_urls)
        self.url_filters = url_filters
        self.scorer = scorer or CompositeScorer([])
        self.include_external = include_external
        self.score_threshold = score_threshold

    async def can_process_url(self, url: str, depth: int) -> bool:
        if not url or not url.startswith(("http://", "https://")):
            return False
        if depth > self.max_depth:
            return False
        if self.url_filters and not self.url_filters(url):
            return False
        return True

    async def link_discovery(
        self,
        result: Any,
        source_url: str,
        current_depth: int,
        visited: Set[str],
        next_level: List[Tuple[str, str]],
        depths: Dict[str, int],
    ) -> None:
        links = getattr(result, "links", None)
        if links is None:
            return
        candidates = list(getattr(links, "internal", [])) + list(getattr(links, "external", []))
        if not self.include_external:
            candidates = [l for l in candidates if _same_host(getattr(l, "href", "") or "", source_url)]
        for link in candidates:
            href = _normalize(getattr(link, "href", "") or "", source_url)
            if not href or href in visited:
                continue
            score = self.scorer(href) if self.scorer else 0.0
            if score < self.score_threshold:
                continue
            depths[href] = current_depth + 1
            next_level.append((href, source_url))

    async def _arun_batch(
        self,
        start_url: str,
        crawler: Any,
        config: Any,
    ) -> List[Any]:
        visited: Set[str] = set()
        depths: Dict[str, int] = {start_url: 0}
        results: List[Any] = []
        heap: List[Tuple[float, int, str, str]] = [
            (-self.scorer(start_url) if self.scorer else 0.0, 0, start_url, "")
        ]
        counter = 0
        while heap and len(results) < self.max_urls:
            _, depth, url, parent = heapq.heappop(heap)
            if url in visited or not await self.can_process_url(url, depth):
                continue
            visited.add(url)
            try:
                result = await self._fetch(crawler, url, config, parent)
            except Exception:
                continue
            if result is None:
                continue
            results.append(result)
            if depth >= self.max_depth:
                continue
            next_level: List[Tuple[str, str]] = []
            await self.link_discovery(result, url, depth, visited, next_level, depths)
            for child, _ in next_level:
                counter += 1
                score = self.scorer(child) if self.scorer else 0.0
                heapq.heappush(heap, (-score, counter, child, url))
        return results

    async def _arun_stream(
        self,
        start_url: str,
        crawler: Any,
        config: Any,
    ) -> AsyncGenerator[Any, None]:
        visited: Set[str] = set()
        depths: Dict[str, int] = {start_url: 0}
        heap: List[Tuple[float, int, str, str]] = [
            (-self.scorer(start_url) if self.scorer else 0.0, 0, start_url, "")
        ]
        counter = 0
        while heap:
            _, depth, url, parent = heapq.heappop(heap)
            if url in visited or not await self.can_process_url(url, depth):
                continue
            visited.add(url)
            try:
                result = await self._fetch(crawler, url, config, parent)
            except Exception as exc:
                yield _make_error_result(url, str(exc))
                continue
            if result is None:
                continue
            yield result
            if depth >= self.max_depth:
                continue
            next_level: List[Tuple[str, str]] = []
            await self.link_discovery(result, url, depth, visited, next_level, depths)
            for child, _ in next_level:
                counter += 1
                score = self.scorer(child) if self.scorer else 0.0
                heapq.heappush(heap, (-score, counter, child, url))

    async def _fetch(self, crawler: Any, url: str, config: Any, parent: str) -> Any:
        if hasattr(crawler, "arun"):
            return await crawler.arun(url=url, config=config)
        if hasattr(crawler, "fetch"):
            return await crawler.fetch(url)
        raise RuntimeError("crawler exposes neither arun nor fetch")

    async def shutdown(self) -> None:
        return None
