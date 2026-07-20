"""runtime/crawler/sources/soundcloud.py
SoundCloud crawler — TODO scaffold.

System 40: Crawl Source Intelligence

SoundCloud is the dominant mix/hosting platform for techno DJs.
This stub marks the track/set/artist schema boundaries for a
future selector-verification pass.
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

logger = logging.getLogger("alien.crawler.soundcloud")


# TODO: SoundCloud is a JS-heavy SPA. Most data is in window.__sc_hydration
# JSON; a robust extractor should parse that instead of CSS selectors.
# The schema below is a starting-point placeholder.
TRACK_SCHEMA: Dict[str, Any] = {
    "base_selector": "div.sound__body, article.sound",
    "fields": [
        {"name": "title", "selector": "a.soundTitle__title, h2.soundTitle__title", "type": "text"},
        {"name": "artist", "selector": "a.soundTitle__username, .soundTitle__username", "type": "text"},
        {"name": "link", "selector": "a.soundTitle__title", "type": "attr", "attr": "href"},
        {"name": "duration", "selector": "time.soundTitle__duration", "type": "text"},
        {"name": "genre", "selector": "a.soundTitle__tag, .soundTitle__tagContainer a", "type": "text"},
    ],
}

SET_SCHEMA: Dict[str, Any] = {
    "base_selector": "div.sound__body.playlist, article.sound.playlist",
    "fields": [
        {"name": "title", "selector": "a.soundTitle__title", "type": "text"},
        {"name": "artist", "selector": "a.soundTitle__username", "type": "text"},
        {"name": "track_count", "selector": ".soundTitle__trackCount, .playlistTrackCount", "type": "text"},
    ],
}

ARTIST_SCHEMA: Dict[str, Any] = {
    "base_selector": "div.userProfile, .userInfo",
    "fields": [
        {"name": "name", "selector": "h2.userProfile__userName, .userInfo__username", "type": "text"},
        {"name": "bio", "selector": "div.userProfile__bio, .userInfo__bio", "type": "text"},
        {"name": "location", "selector": "div.userProfile__location, .userInfo__location", "type": "text"},
        {"name": "followers", "selector": "div.userProfile__followers, .userInfo__followers", "type": "text"},
    ],
}


@dataclass
class SoundCloudTrack:
    title: str = ""
    artist: str = ""
    link: str = ""
    duration: str = ""
    genre: str = ""
    source: str = "soundcloud.com"


@dataclass
class SoundCloudSearchResult:
    query: str
    tracks: List[SoundCloudTrack] = field(default_factory=list)
    raw_html: str = ""
    error: Optional[str] = None


class SoundCloudCrawler:
    """Crawl SoundCloud tracks, sets, and artist pages.

    TODO: SoundCloud embeds most data in `window.__sc_hydration` JSON.
    The robust path is to evaluate JS to pull that blob, then JSON-parse
    it. The CSS-based approach here is a starting placeholder.
    """

    BASE_URL = "https://soundcloud.com"

    def __init__(self, browser_config: Optional[BrowserConfig] = None) -> None:
        self.browser_config = browser_config or BrowserConfig(headless=True)

    async def search_tracks(self, query: str) -> SoundCloudSearchResult:
        url = f"{self.BASE_URL}/search?q={query.replace(' ', '+')}"
        # TODO: tune wait_for and JS extraction once DOM is verified.
        run_config = CrawlerRunConfig(
            url=url,
            cache_mode=CacheMode.BYPASS,
            wait_for="div.sound__body, article.sound",
            delay_before_return_html=2.5,
        )
        async with AsyncWebCrawler(config=self.browser_config) as crawler:
            result = await crawler.arun(url=url, config=run_config)
            if not result.success:
                return SoundCloudSearchResult(query=query, error=result.error_message)
            html = result.cleaned_html or result.html
            records = JsonCssExtractionStrategy(TRACK_SCHEMA).run(result.url, [html])
            tracks = [
                SoundCloudTrack(
                    title=r.get("title", ""),
                    artist=r.get("artist", ""),
                    link=r.get("link", ""),
                    duration=r.get("duration", ""),
                    genre=r.get("genre", ""),
                )
                for r in records
            ]
            return SoundCloudSearchResult(query=query, tracks=tracks, raw_html=html)

    async def fetch_set(self, set_url: str) -> Dict[str, Any]:
        run_config = CrawlerRunConfig(
            url=set_url,
            cache_mode=CacheMode.BYPASS,
            delay_before_return_html=2.0,
        )
        async with AsyncWebCrawler(config=self.browser_config) as crawler:
            result = await crawler.arun(url=set_url, config=run_config)
            if not result.success:
                return {"error": result.error_message}
            html = result.cleaned_html or result.html
            records = JsonCssExtractionStrategy(SET_SCHEMA).run(set_url, [html])
            return records[0] if records else {}

    async def fetch_artist(self, artist_url: str) -> Dict[str, Any]:
        run_config = CrawlerRunConfig(
            url=artist_url,
            cache_mode=CacheMode.BYPASS,
            delay_before_return_html=2.0,
        )
        async with AsyncWebCrawler(config=self.browser_config) as crawler:
            result = await crawler.arun(url=artist_url, config=run_config)
            if not result.success:
                return {"error": result.error_message}
            html = result.cleaned_html or result.html
            records = JsonCssExtractionStrategy(ARTIST_SCHEMA).run(artist_url, [html])
            return records[0] if records else {}
