"""runtime/crawler/sources/google_search.py
Google Search crawler: extract organic results, top stories, suggested queries.

System 41: Crawl Source Intelligence

Adapted from crawl4ai's crawlers/google_search/crawler.py: drops the
LLM-driven schema generation (would require subsystem 26) and uses a
fixed CSS schema for organic results, top stories, and related queries.
JS-driven image search is kept as a stub.
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from runtime.crawler.core.cache_context import CacheMode
from runtime.crawler.core.config import BrowserConfig, CrawlerRunConfig
from runtime.crawler.core.models import CrawlResult
from runtime.crawler.core.web_crawler import AsyncWebCrawler
from runtime.crawler.intelligence.extraction import JsonCssExtractionStrategy

logger = logging.getLogger("alien.crawler.google_search")


ORGANIC_SCHEMA: Dict[str, Any] = {
    "base_selector": "div.g, div.MjjYud",
    "fields": [
        {"name": "title", "selector": "h3", "type": "text"},
        {"name": "link", "selector": "a", "type": "attr", "attr": "href"},
        {"name": "snippet", "selector": "div.VwiC3b, span.aCOpRe", "type": "text"},
    ],
}

TOP_STORIES_SCHEMA: Dict[str, Any] = {
    "base_selector": "div.So9e3d, div.mM2pU",
    "fields": [
        {"name": "title", "selector": "g-img + div, div[role='heading']", "type": "text"},
        {"name": "link", "selector": "a", "type": "attr", "attr": "href"},
        {"name": "source", "selector": "div.MCZUlb, div.ZX0T0b", "type": "text"},
    ],
}

SUGGESTED_QUERY_SCHEMA: Dict[str, Any] = {
    "base_selector": "div.r21Kzd, div.zXidDd",
    "fields": [
        {"name": "query", "selector": "a, span", "type": "text"},
    ],
}


@dataclass
class GoogleSearchResult:
    query: str
    organic: List[Dict[str, Any]] = field(default_factory=list)
    top_stories: List[Dict[str, Any]] = field(default_factory=list)
    suggested_queries: List[Dict[str, Any]] = field(default_factory=list)
    raw_html: str = ""
    error: Optional[str] = None


class GoogleSearchCrawler:
    """Crawl Google Search results for a query.

    Search type "text" fetches the default SERP; "image" is stubbed
    (JS rendering paths vary and would need a per-market script).
    """

    BASE_URL = "https://www.google.com/search"

    def __init__(self, browser_config: Optional[BrowserConfig] = None) -> None:
        self.browser_config = browser_config or BrowserConfig(headless=True)

    def _build_url(
        self,
        query: str,
        search_type: str,
        page_start: int = 1,
        page_length: int = 1,
        locale: str = "en",
        country: str = "sg",
    ) -> str:
        params = f"?q={query.replace(' ', '+')}&gl={country}&hl={locale}"
        if search_type == "image":
            params += "&tbs=qdr:d&udm=2"
        if page_start > 1:
            params += f"&start={page_start * 10}"
        if page_length > 1:
            params += f"&num={page_length * 10}"
        return f"{self.BASE_URL}{params}"

    async def search(
        self,
        query: str,
        search_type: str = "text",
        page_start: int = 1,
        page_length: int = 1,
        locale: str = "en",
        country: str = "sg",
        delay_before_return_html: float = 1.0,
    ) -> GoogleSearchResult:
        url = self._build_url(query, search_type, page_start, page_length, locale, country)
        run_config = CrawlerRunConfig(
            url=url,
            cache_mode=CacheMode.BYPASS,
            delay_before_return_html=delay_before_return_html,
        )
        async with AsyncWebCrawler(config=self.browser_config) as crawler:
            result = await crawler.arun(url=url, config=run_config)
            if not result.success:
                return GoogleSearchResult(query=query, error=result.error_message)
            return self._extract(query, result)

    def _extract(self, query: str, result: CrawlResult) -> GoogleSearchResult:
        html = result.cleaned_html or result.html
        if not html:
            return GoogleSearchResult(query=query, raw_html="", error="empty_html")

        organic = JsonCssExtractionStrategy(ORGANIC_SCHEMA).run(result.url, [html])
        top_stories = JsonCssExtractionStrategy(TOP_STORIES_SCHEMA).run(result.url, [html])
        suggested = JsonCssExtractionStrategy(SUGGESTED_QUERY_SCHEMA).run(result.url, [html])

        return GoogleSearchResult(
            query=query,
            organic=organic,
            top_stories=top_stories,
            suggested_queries=suggested,
            raw_html=html,
        )

    def to_json(self, result: GoogleSearchResult) -> str:
        return json.dumps(
            {
                "query": result.query,
                "organic": result.organic,
                "top_stories": result.top_stories,
                "suggested_queries": result.suggested_queries,
                "error": result.error,
            },
            indent=2,
            default=str,
        )
