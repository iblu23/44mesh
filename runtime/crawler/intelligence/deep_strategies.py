"""runtime/crawler/intelligence/deep_strategies.py
BFS, DFS, and BestFirst deep crawl strategies.

System 39: Deep Crawl Traversal
"""

from __future__ import annotations

import asyncio
import heapq
from typing import Any, AsyncGenerator, Dict, List, Optional, Set, Tuple
from urllib.parse import urldefrag, urljoin, urlparse

from runtime.crawler.intelligence.deep_strategy import DeepCrawlStrategy
from runtime.crawler.intelligence.filters import FilterChain
from runtime.crawler.intelligence.scorers import CompositeScorer, URLScorer


def _normalize(url: str, base: str = "") -> str:
    if not url:
        return ""
    url = urldefrag(url)[0]
    if base and not url.startswith(("http://", "https://")):
        url = urljoin(base, url)
    return url


def _same_host(a: str, b: str) -> bool:
    return urlparse(a).netloc.lower() == urlparse(b).netloc.lower()


class BFSDeepCrawlStrategy(DeepCrawlStrategy):
    """Breadth-first deep crawl with optional URL filters and scorers."""

    def __init__(
        self,
        max_depth: int = 2,
        max_urls: int = 100,
        url_filters: Optional[FilterChain] = None,
        scorer: Optional[URLScorer] = None,
        include_external: bool = False,
        score_threshold: float = 0.0,
    ) -> None:
        self.max_depth = max(1, max_depth)
        self.max_urls = max(1, max_urls)
        self.url_filters = url_filters
        self.scorer = scorer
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
        internal = getattr(links, "internal", []) or []
        external = getattr(links, "external", []) or []
        candidates = list(internal)
        if self.include_external:
            candidates.extend(external)
        for link in candidates:
            href = _normalize(getattr(link, "href", "") or "", source_url)
            if not href or href in visited:
                continue
            if not self.include_external and not _same_host(href, source_url):
                continue
            if self.scorer is not None:
                score = self.scorer(href)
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
        current_level: List[Tuple[str, str]] = [(start_url, "")]

        for depth in range(self.max_depth + 1):
            if not current_level or len(results) >= self.max_urls:
                break
            tasks: List[Any] = []
            for url, parent in current_level:
                if url in visited or len(results) + len(tasks) >= self.max_urls:
                    continue
                if not await self.can_process_url(url, depth):
                    continue
                visited.add(url)
                tasks.append(self._fetch(crawler, url, config, parent))

            fetched = await asyncio.gather(*tasks, return_exceptions=True)
            next_level: List[Tuple[str, str]] = []

            for result in fetched:
                if isinstance(result, Exception) or result is None:
                    continue
                results.append(result)
                src = getattr(result, "url", "")
                if src:
                    await self.link_discovery(
                        result, src, depth, visited, next_level, depths
                    )
            current_level = next_level

        return results[: self.max_urls]

    async def _arun_stream(
        self,
        start_url: str,
        crawler: Any,
        config: Any,
    ) -> AsyncGenerator[Any, None]:
        visited: Set[str] = set()
        depths: Dict[str, int] = {start_url: 0}
        current_level: List[Tuple[str, str]] = [(start_url, "")]

        for depth in range(self.max_depth + 1):
            if not current_level:
                break
            for url, parent in current_level:
                if url in visited:
                    continue
                if not await self.can_process_url(url, depth):
                    continue
                visited.add(url)
                try:
                    result = await self._fetch(crawler, url, config, parent)
                except Exception as exc:
                    yield _make_error_result(url, str(exc))
                    continue
                if result is not None:
                    yield result
                    src = getattr(result, "url", "")
                    next_level: List[Tuple[str, str]] = []
                    if src:
                        await self.link_discovery(
                            result, src, depth, visited, next_level, depths
                        )
                    current_level = next_level

    async def _fetch(self, crawler: Any, url: str, config: Any, parent: str) -> Any:
        if hasattr(crawler, "arun"):
            return await crawler.arun(url=url, config=config)
        if hasattr(crawler, "fetch"):
            return await crawler.fetch(url)
        raise RuntimeError("crawler exposes neither arun nor fetch")

    async def shutdown(self) -> None:
        return None


class DFSDeepCrawlStrategy(BFSDeepCrawlStrategy):
    """Depth-first variant: recursively expand before moving on.

    Implemented as a depth-bounded recursive walk that yields in DFS
    order. Keeps the same filter/scorer plumbing as BFS.
    """

    async def _arun_batch(
        self,
        start_url: str,
        crawler: Any,
        config: Any,
    ) -> List[Any]:
        visited: Set[str] = set()
        results: List[Any] = []
        await self._dfs(start_url, 0, crawler, config, visited, results)
        return results[: self.max_urls]

    async def _arun_stream(
        self,
        start_url: str,
        crawler: Any,
        config: Any,
    ) -> AsyncGenerator[Any, None]:
        visited: Set[str] = set()
        async for r in self._dfs_stream(start_url, 0, crawler, config, visited):
            yield r

    async def _dfs(
        self,
        url: str,
        depth: int,
        crawler: Any,
        config: Any,
        visited: Set[str],
        results: List[Any],
    ) -> None:
        if url in visited or len(results) >= self.max_urls:
            return
        if not await self.can_process_url(url, depth):
            return
        visited.add(url)
        try:
            result = await self._fetch(crawler, url, config, "")
        except Exception:
            return
        if result is None:
            return
        results.append(result)
        if depth >= self.max_depth:
            return
        next_level: List[Tuple[str, str]] = []
        depths: Dict[str, int] = {}
        await self.link_discovery(result, url, depth, visited, next_level, depths)
        for child_url, _ in next_level:
            await self._dfs(child_url, depth + 1, crawler, config, visited, results)

    async def _dfs_stream(
        self,
        url: str,
        depth: int,
        crawler: Any,
        config: Any,
        visited: Set[str],
    ) -> AsyncGenerator[Any, None]:
        if url in visited or not await self.can_process_url(url, depth):
            return
        visited.add(url)
        try:
            result = await self._fetch(crawler, url, config, "")
        except Exception as exc:
            yield _make_error_result(url, str(exc))
            return
        if result is None:
            return
        yield result
        if depth >= self.max_depth:
            return
        next_level: List[Tuple[str, str]] = []
        depths: Dict[str, int] = {}
        await self.link_discovery(result, url, depth, visited, next_level, depths)
        for child_url, _ in next_level:
            async for r in self._dfs_stream(child_url, depth + 1, crawler, config, visited):
                yield r


def _make_error_result(url: str, error: str) -> Any:
    from runtime.crawler.core.models import CrawlResult

    return CrawlResult(url=url, success=False, error_message=error)
