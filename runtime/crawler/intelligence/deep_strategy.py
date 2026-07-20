"""runtime/crawler/intelligence/deep_strategy.py
Abstract deep-crawl strategy + decorator.

System 39: Deep Crawl Traversal
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from contextvars import ContextVar
from functools import wraps
from typing import Any, AsyncGenerator, Dict, List, Optional, Set, Tuple


class DeepCrawlDecorator:
    """Decorator that turns AsyncWebCrawler.arun into a deep-crawl aware call.

    If the provided CrawlerRunConfig carries a deep_crawl_strategy, the
    decorator dispatches to that strategy instead of doing a single fetch.
    A ContextVar guards against re-entry while the strategy recursively
    calls arun on discovered links.
    """

    deep_crawl_active: ContextVar[bool] = ContextVar("deep_crawl_active", default=False)

    def __init__(self, crawler: Any) -> None:
        self.crawler = crawler

    def __call__(self, original_arun):
        @wraps(original_arun)
        async def wrapped_arun(url: str, config: Any = None, **kwargs):
            if config and getattr(config, "deep_crawl_strategy", None) and not self.deep_crawl_active.get():
                token = self.deep_crawl_active.set(True)
                try:
                    return await config.deep_crawl_strategy.arun(
                        crawler=self.crawler,
                        start_url=url,
                        config=config,
                    )
                finally:
                    self.deep_crawl_active.reset(token)
            return await original_arun(url, config=config, **kwargs)

        return wrapped_arun


class DeepCrawlStrategy(ABC):
    """Abstract deep crawl strategy.

    Concrete strategies implement:
      - _arun_batch: collect all results, return a list.
      - _arun_stream: yield results as they arrive.
      - can_process_url: gate URL acceptance.
      - link_discovery: extract child links from a CrawlResult.
      - shutdown: clean up.
    """

    @abstractmethod
    async def _arun_batch(
        self,
        start_url: str,
        crawler: Any,
        config: Any,
    ) -> List[Any]:
        ...

    @abstractmethod
    async def _arun_stream(
        self,
        start_url: str,
        crawler: Any,
        config: Any,
    ) -> AsyncGenerator[Any, None]:
        ...

    async def arun(
        self,
        start_url: str,
        crawler: Any,
        config: Optional[Any] = None,
    ) -> Any:
        if config is None:
            raise ValueError("CrawlerRunConfig must be provided")
        if getattr(config, "stream", False):
            return self._arun_stream(start_url, crawler, config)
        return await self._arun_batch(start_url, crawler, config)

    def __call__(self, start_url: str, crawler: Any, config: Any):
        return self.arun(start_url, crawler, config)

    @abstractmethod
    async def can_process_url(self, url: str, depth: int) -> bool:
        ...

    @abstractmethod
    async def link_discovery(
        self,
        result: Any,
        source_url: str,
        current_depth: int,
        visited: Set[str],
        next_level: List[Tuple[str, str]],
        depths: Dict[str, int],
    ) -> None:
        ...

    @abstractmethod
    async def shutdown(self) -> None:
        ...
