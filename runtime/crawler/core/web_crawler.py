"""runtime/crawler/core/web_crawler.py
AsyncWebCrawler — the main entry point for the crawler subsystem.

System 38: Web Crawl Engine
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict, List, Optional, Union

from runtime.crawler.core.cache_context import CacheContext, CacheMode
from runtime.crawler.core.config import BrowserConfig, CrawlerRunConfig
from runtime.crawler.core.models import CrawlResult
from runtime.crawler.infrastructure.browser_manager import BrowserManager
from runtime.crawler.infrastructure.cache import AsyncURLCache
from runtime.crawler.infrastructure.scraping import LXMLWebScrapingStrategy
from runtime.crawler.infrastructure.strategies import (
    AsyncCrawlerStrategy,
    AsyncHTTPCrawlerStrategy,
    AsyncPlaywrightCrawlerStrategy,
)
from runtime.crawler.intelligence.deep_strategy import DeepCrawlDecorator

logger = logging.getLogger("alien.crawler.web_crawler")


class AsyncWebCrawler:
    """Top-level crawler. Wraps a fetch strategy with cache, scraping,
    markdown generation, content filtering, table extraction, and
    extraction strategy dispatch.

    Adapted from crawl4ai's AsyncWebCrawler: keeps the arun/arun_many
    public surface, the cache-mode handling, and the deep-crawl
    decorator hook. Drops the LLM and Docker plumbing.
    """

    def __init__(
        self,
        config: Optional[BrowserConfig] = None,
        strategy: Optional[AsyncCrawlerStrategy] = None,
        cache: Optional[AsyncURLCache] = None,
        scraping_strategy: Optional[LXMLWebScrapingStrategy] = None,
        always_bypass_cache: bool = False,
    ) -> None:
        self.browser_config = config or BrowserConfig()
        self._browser_manager = BrowserManager()
        self.strategy = strategy or AsyncPlaywrightCrawlerStrategy(self._browser_manager)
        self.cache = cache or AsyncURLCache()
        self.scraping_strategy = scraping_strategy or LXMLWebScrapingStrategy()
        self.always_bypass_cache = always_bypass_cache
        self._closed = False
        self.arun = DeepCrawlDecorator(self)(self.arun)  # type: ignore[method-assign]

    async def __aenter__(self) -> "AsyncWebCrawler":
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        await self.close()

    async def close(self) -> None:
        if self._closed:
            return
        await self._browser_manager.close_all()
        self._closed = True

    async def arun(
        self,
        url: str,
        config: Optional[CrawlerRunConfig] = None,
    ) -> CrawlResult:
        """Crawl a single URL. Returns a CrawlResult."""
        if not isinstance(url, str) or not url:
            return CrawlResult(url=str(url), success=False, error_message="invalid_url")
        config = config or CrawlerRunConfig(url=url)
        config.url = url

        cache_ctx = CacheContext(
            url=url,
            cache_mode=config.cache_mode,
            always_bypass=self.always_bypass_cache or config.always_bypass_cache,
        )

        if cache_ctx.should_read():
            cached = await self.cache.get(url)
            if cached is not None:
                return _result_from_cache(url, cached)

        return await self._fetch_and_post(url, config, cache_ctx)

    async def arun_many(
        self,
        urls: List[str],
        config: Optional[CrawlerRunConfig] = None,
    ) -> List[CrawlResult]:
        """Crawl many URLs concurrently using asyncio.gather."""
        config = config or CrawlerRunConfig()
        tasks = [self.arun(url, config) for url in urls]
        return await asyncio.gather(*tasks)

    async def afetch(
        self,
        url: str,
        config: Optional[CrawlerRunConfig] = None,
    ) -> CrawlResult:
        """Force HTTP-only fetch (no Playwright). Useful for known-static URLs."""
        http_strategy = AsyncHTTPCrawlerStrategy(
            user_agent=self.browser_config.user_agent or "Mozilla/5.0 (compatible; 37mesh-crawler/1.0)"
        )
        result = await http_strategy.crawl(url, config or CrawlerRunConfig(url=url))
        await self._post_process(result, config or CrawlerRunConfig(url=url), CacheContext(url, CacheMode.BYPASS))
        return result

    async def _fetch_and_post(
        self,
        url: str,
        config: CrawlerRunConfig,
        cache_ctx: CacheContext,
    ) -> CrawlResult:
        result = await self.strategy.crawl(url, config)
        await self._post_process(result, config, cache_ctx)
        return result

    async def _post_process(
        self,
        result: CrawlResult,
        config: CrawlerRunConfig,
        cache_ctx: CacheContext,
    ) -> None:
        if not result.success or not result.html:
            return

        scraped = self.scraping_strategy.scrap(result.url, result.html, base_url=result.url)
        cleaned = scraped.get("cleaned_html")
        if cleaned:
            result.cleaned_html = cleaned
        media = scraped.get("media")
        if media is not None:
            result.media = media
        links = scraped.get("links")
        if links is not None:
            result.links = links

        if config.markdown_generator is not None:
            try:
                result.markdown = config.markdown_generator.generate_markdown(
                    result.html, base_url=result.url
                )
            except Exception as exc:
                logger.debug("markdown generation failed: %s", exc)

        if config.content_filter is not None:
            try:
                chunks = config.content_filter(result.html)
                if chunks:
                    result.fit_html = "\n\n".join(chunks)
            except Exception as exc:
                logger.debug("content filter failed: %s", exc)

        if config.table_extraction is not None:
            try:
                result.tables = config.table_extraction(result.html)
            except Exception as exc:
                logger.debug("table extraction failed: %s", exc)

        if config.extraction_strategy is not None:
            try:
                sections = [result.cleaned_html or result.html]
                records = config.extraction_strategy.run(result.url, sections)
                if records:
                    import json
                    result.extracted_content = json.dumps(records, default=str)
            except Exception as exc:
                logger.debug("extraction strategy failed: %s", exc)

        if cache_ctx.should_write() and result.html:
            try:
                await self.cache.set(
                    url=result.url,
                    content=result.html,
                    headers=result.response_headers or {},
                    status_code=result.status_code or 200,
                    fingerprint=result.head_fingerprint,
                )
                result.cache_status = "miss_written"
            except Exception as exc:
                logger.debug("cache write failed: %s", exc)


def _result_from_cache(url: str, cached: Dict[str, Any]) -> CrawlResult:
    return CrawlResult(
        url=url,
        html=cached.get("content") or "",
        success=True,
        status_code=cached.get("status_code"),
        response_headers=cached.get("headers") or {},
        cache_status="hit",
        cached_at=cached.get("created_at"),
    )
