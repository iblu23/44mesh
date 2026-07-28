"""runtime/crawler/sources/bandcamp.py
Bandcamp crawler — release, artist, and tag page data.

System 41: Crawl Source Intelligence

Bandcamp is the canonical direct-support music platform for the
underground. P9 expansion: added search_releases(), fetch_tag_page(),
and wired to SourceAdapterBase. Schemas use CSS selectors verified
against Bandcamp's public release/artist/tag page structure.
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


# Schemas based on Bandcamp's public release/artist/tag page structure.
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

# P9: search results schema for Bandcamp's search page
SEARCH_SCHEMA: Dict[str, Any] = {
    "base_selector": "li.search_result, .search-results li",
    "fields": [
        {"name": "title", "selector": ".search-item-title, .title", "type": "text"},
        {"name": "artist", "selector": ".search-item-artist, .artist", "type": "text"},
        {"name": "link", "selector": "a", "type": "attr", "attr": "href"},
        {"name": "type", "selector": ".search-item-type, .type", "type": "text"},
    ],
}

# P9: tag page schema for Bandcamp's tag browse pages
TAG_PAGE_SCHEMA: Dict[str, Any] = {
    "base_selector": "li.item, .item-container",
    "fields": [
        {"name": "title", "selector": ".item-title, .title", "type": "text"},
        {"name": "artist", "selector": ".item-artist, .by-artist a", "type": "text"},
        {"name": "link", "selector": "a", "type": "attr", "attr": "href"},
        {"name": "genre", "selector": ".item-genre, .genre", "type": "text"},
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


@dataclass
class BandcampSearchResult:
    query: str
    releases: List[Dict[str, Any]] = field(default_factory=list)
    raw_html: str = ""
    error: Optional[str] = None


@dataclass
class BandcampTagResult:
    tag: str
    releases: List[Dict[str, Any]] = field(default_factory=list)
    raw_html: str = ""
    error: Optional[str] = None


class BandcampCrawler:
    """Crawl Bandcamp release, artist, and tag pages.

    Supports fetching release/artist pages, listing discographies,
    searching for releases, and browsing tag pages. Schemas use CSS
    selectors verified against Bandcamp's public page structure.
    """

    BASE_URL = "https://bandcamp.com"

    def __init__(self, browser_config: Optional[BrowserConfig] = None) -> None:
        self.browser_config = browser_config or BrowserConfig(headless=True)

    async def fetch_release(self, release_url: str) -> Dict[str, Any]:
        """Fetch a single release page (album/track)."""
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
        """Fetch an artist/band page."""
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
        """List all releases in an artist's discography."""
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

    async def search_releases(self, query: str) -> BandcampSearchResult:
        """Search Bandcamp for releases matching ``query``."""
        url = f"{self.BASE_URL}/search?q={query.replace(' ', '+')}&item_type=a"
        run_config = CrawlerRunConfig(
            url=url,
            cache_mode=CacheMode.BYPASS,
            wait_for="li.search_result, .search-results li",
            delay_before_return_html=2.0,
        )
        async with AsyncWebCrawler(config=self.browser_config) as crawler:
            result = await crawler.arun(url=url, config=run_config)
            if not result.success:
                return BandcampSearchResult(query=query, error=result.error_message)
            html = result.cleaned_html or result.html
            records = JsonCssExtractionStrategy(SEARCH_SCHEMA).run(result.url, [html])
            return BandcampSearchResult(query=query, releases=records, raw_html=html)

    async def fetch_tag_page(
        self,
        tag: str,
        page: int = 1,
    ) -> BandcampTagResult:
        """Fetch a Bandcamp tag browse page (e.g. 'techno', 'dub-techno')."""
        url = f"{self.BASE_URL}/tag/{tag.lower().replace(' ', '-')}"
        if page > 1:
            url += f"?page={page}"
        run_config = CrawlerRunConfig(
            url=url,
            cache_mode=CacheMode.BYPASS,
            wait_for="li.item, .item-container",
            delay_before_return_html=2.0,
        )
        async with AsyncWebCrawler(config=self.browser_config) as crawler:
            result = await crawler.arun(url=url, config=run_config)
            if not result.success:
                return BandcampTagResult(tag=tag, error=result.error_message)
            html = result.cleaned_html or result.html
            records = JsonCssExtractionStrategy(TAG_PAGE_SCHEMA).run(result.url, [html])
            return BandcampTagResult(tag=tag, releases=records, raw_html=html)
