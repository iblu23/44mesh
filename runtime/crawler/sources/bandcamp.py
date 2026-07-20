"""runtime/crawler/sources/bandcamp.py
Bandcamp crawler — TODO scaffold.

System 41: Crawl Source Intelligence

Bandcamp is the canonical direct-support music platform for the
underground. This stub marks the release/artist schema boundaries
so a future pass can wire verified selectors.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from runtime.crawler.core.cache_context import CacheMode
from runtime.crawler.core.config import BrowserConfig, CrawlerRunConfig
from runtime.crawler.core.models import CrawlResult
from runtime.crawler.core.web_crawler import AsyncWebCrawler
from runtime.crawler.intelligence.extraction import JsonCssExtractionStrategy

logger = logging.getLogger("alien.crawler.bandcamp")


# TODO: verify against current bandcamp.com DOM.
RELEASE_SCHEMA: Dict[str, Any] = {
    "base_selector": "div.album_view, .album-page",
    "fields": [
        {"name": "title", "selector": "h2.trackTitle, .album-title", "type": "text"},
        {"name": "artist", "selector": "span.albumArtist a, .artist-name", "type": "text"},
        {"name": "release_date", "selector": "meta[itemprop='datePublished']", "type": "attr", "attr": "content"},
        {"name": "tags", "selector": "div.tralbumTags a.tag", "type": "text"},
        {"name": "license", "selector": "div.tralbumData.tralbum-credits", "type": "text"},
    ],
}

ARTIST_SCHEMA: Dict[str, Any] = {
    "base_selector": "div.artist-page, .artist-header",
    "fields": [
        {"name": "name", "selector": "h1, .artist-name", "type": "text"},
        {"name": "location", "selector": "p.bandLocation, .location", "type": "text"},
        {"name": "bio", "selector": "div.bandBio, .bio", "type": "text"},
    ],
}

DISCOGRAPHY_SCHEMA: Dict[str, Any] = {
    "base_selector": "li.music-grid-item",
    "fields": [
        {"name": "title", "selector": "p.title", "type": "text"},
        {"name": "link", "selector": "a", "type": "attr", "attr": "href"},
        {"name": "format", "selector": "span.format", "type": "text"},
    ],
}


@dataclass
class BandcampRelease:
    title: str = ""
    artist: str = ""
    release_date: str = ""
    tags: List[str] = field(default_factory=list)
    license: str = ""
    source: str = "bandcamp.com"


@dataclass
class BandcampDiscographyResult:
    artist_url: str
    releases: List[Dict[str, Any]] = field(default_factory=list)
    raw_html: str = ""
    error: Optional[str] = None


class BandcampCrawler:
    """Crawl Bandcamp release and artist pages.

    TODO: verify selectors against live DOM. Tag pages and search
    results are deliberately not implemented yet (Bandcamp's tag URLs
    are JS-heavy and would need Playwright wait_for tuning).
    """

    BASE_URL = "https://bandcamp.com"

    def __init__(self, browser_config: Optional[BrowserConfig] = None) -> None:
        self.browser_config = browser_config or BrowserConfig(headless=True)

    async def fetch_release(self, release_url: str) -> Dict[str, Any]:
        # TODO: confirm the wait_for selector on release pages.
        run_config = CrawlerRunConfig(
            url=release_url,
            cache_mode=CacheMode.BYPASS,
            wait_for="div.album_view, .album-page",
            delay_before_return_html=1.5,
        )
        async with AsyncWebCrawler(config=self.browser_config) as crawler:
            result = await crawler.arun(url=release_url, config=run_config)
            if not result.success:
                return {"error": result.error_message}
            html = result.cleaned_html or result.html
            records = JsonCssExtractionStrategy(RELEASE_SCHEMA).run(release_url, [html])
            return records[0] if records else {}

    async def fetch_artist(self, artist_url: str) -> Dict[str, Any]:
        run_config = CrawlerRunConfig(
            url=artist_url,
            cache_mode=CacheMode.BYPASS,
            delay_before_return_html=1.5,
        )
        async with AsyncWebCrawler(config=self.browser_config) as crawler:
            result = await crawler.arun(url=artist_url, config=run_config)
            if not result.success:
                return {"error": result.error_message}
            html = result.cleaned_html or result.html
            records = JsonCssExtractionStrategy(ARTIST_SCHEMA).run(artist_url, [html])
            return records[0] if records else {}

    async def list_discography(self, artist_url: str) -> BandcampDiscographyResult:
        # TODO: paginated discography needs scroll handling.
        run_config = CrawlerRunConfig(
            url=artist_url,
            cache_mode=CacheMode.BYPASS,
            delay_before_return_html=2.0,
        )
        async with AsyncWebCrawler(config=self.browser_config) as crawler:
            result = await crawler.arun(url=artist_url, config=run_config)
            if not result.success:
                return BandcampDiscographyResult(artist_url=artist_url, error=result.error_message)
            html = result.cleaned_html or result.html
            records = JsonCssExtractionStrategy(DISCOGRAPHY_SCHEMA).run(result.url, [html])
            return BandcampDiscographyResult(artist_url=artist_url, releases=records, raw_html=html)
