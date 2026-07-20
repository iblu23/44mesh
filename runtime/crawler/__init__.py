"""System 38-41: Web Crawl & Extraction Intelligence subsystems.

Provides external web crawling, deep traversal, content extraction, and
source-specific crawlers (Google Search, RA/Bandcamp/SoundCloud/RSS stubs)
for the FREE TEKNO platform. Adapted from crawl4AI to 37mesh conventions.

Systems:
    38 — WEB_CRAWL_ENGINE: AsyncPlaywright/HTTP crawl strategies, dispatcher, cache.
    39 — DEEP_CRAWL_TRAVERSAL: BFS/DFS/BestFirst deep crawl, filters, scorers.
    40 — CONTENT_EXTRACTION_INTELLIGENCE: Extraction, content filter, markdown,
         chunking, tables, antibot, link preview, domain mapper, url seeder,
         adaptive crawler.
    41 — CRAWL_SOURCE_INTELLIGENCE: Google Search + rave-platform source stubs.
"""

from runtime.crawler.core.cache_context import CacheContext, CacheMode
from runtime.crawler.core.config import BrowserConfig, CrawlerRunConfig
from runtime.crawler.core.models import (
    CrawlResult,
    Link,
    Links,
    MarkdownResult,
    Media,
    MediaItem,
)
from runtime.crawler.core.web_crawler import AsyncWebCrawler

__all__ = [
    "AsyncWebCrawler",
    "BrowserConfig",
    "CrawlResult",
    "CrawlerRunConfig",
    "CacheContext",
    "CacheMode",
    "Link",
    "Links",
    "MarkdownResult",
    "Media",
    "MediaItem",
]
