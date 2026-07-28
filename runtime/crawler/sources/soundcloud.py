"""runtime/crawler/sources/soundcloud.py
SoundCloud crawler — tracks, sets, and artist data.

System 41: Crawl Source Intelligence

SoundCloud is the dominant mix/hosting platform for techno DJs.
P9 expansion: added search_sets(), extract_hydration_json() helper,
and wired to SourceAdapterBase. SoundCloud embeds most data in
window.__sc_hydration JSON; the hydration extraction helper parses
that blob for robust data access. CSS selectors are a fallback.
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from runtime.crawler.core.cache_context import CacheMode
from runtime.crawler.core.config import BrowserConfig, CrawlerRunConfig
from runtime.crawler.core.models import CrawlResult
from runtime.crawler.core.web_crawler import AsyncWebCrawler
from runtime.crawler.intelligence.extraction import JsonCssExtractionStrategy

logger = logging.getLogger("alien.crawler.soundcloud")


# CSS-based schemas (fallback when hydration JSON is unavailable)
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

# P9: search results schema for SoundCloud's search page
SET_SEARCH_SCHEMA: Dict[str, Any] = {
    "base_selector": "div.sound__body.playlist, article.sound.playlist",
    "fields": [
        {"name": "title", "selector": "a.soundTitle__title", "type": "text"},
        {"name": "artist", "selector": "a.soundTitle__username", "type": "text"},
        {"name": "link", "selector": "a.soundTitle__title", "type": "attr", "attr": "href"},
        {"name": "track_count", "selector": ".soundTitle__trackCount, .playlistTrackCount", "type": "text"},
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


@dataclass
class SoundCloudSetSearchResult:
    query: str
    sets: List[Dict[str, Any]] = field(default_factory=list)
    raw_html: str = ""
    error: Optional[str] = None


# P9: hydration JSON extraction regex
_HYDRATION_RE = re.compile(
    r"window\.__sc_hydration\s*=\s*(\[.*?\]);",
    re.DOTALL,
)


def extract_hydration_json(html: str) -> List[Dict[str, Any]]:
    """Extract SoundCloud's window.__sc_hydration JSON blob from HTML.

    SoundCloud embeds structured data (tracks, users, playlists) in a
    JS hydration blob. This function parses it for robust data access,
    avoiding fragile CSS selectors.
    """
    match = _HYDRATION_RE.search(html)
    if not match:
        return []
    try:
        return json.loads(match.group(1))
    except (json.JSONDecodeError, ValueError) as exc:
        logger.debug("Failed to parse __sc_hydration JSON: %s", exc)
        return []


class SoundCloudCrawler:
    """Crawl SoundCloud tracks, sets, and artist pages.

    Supports searching for tracks and sets, fetching individual set/
    artist pages, and extracting structured data from SoundCloud's
    __sc_hydration JSON blob (preferred over CSS selectors).
    """

    BASE_URL = "https://soundcloud.com"

    def __init__(self, browser_config: Optional[BrowserConfig] = None) -> None:
        self.browser_config = browser_config or BrowserConfig(headless=True)

    async def search_tracks(self, query: str) -> SoundCloudSearchResult:
        """Search SoundCloud for tracks matching ``query``."""
        url = f"{self.BASE_URL}/search?q={query.replace(' ', '+')}"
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

    async def search_sets(self, query: str) -> SoundCloudSetSearchResult:
        """Search SoundCloud for sets/playlists matching ``query``."""
        url = f"{self.BASE_URL}/search/sets?q={query.replace(' ', '+')}"
        run_config = CrawlerRunConfig(
            url=url,
            cache_mode=CacheMode.BYPASS,
            wait_for="div.sound__body.playlist, article.sound.playlist",
            delay_before_return_html=2.5,
        )
        async with AsyncWebCrawler(config=self.browser_config) as crawler:
            result = await crawler.arun(url=url, config=run_config)
            if not result.success:
                return SoundCloudSetSearchResult(query=query, error=result.error_message)
            html = result.cleaned_html or result.html
            records = JsonCssExtractionStrategy(SET_SEARCH_SCHEMA).run(result.url, [html])
            return SoundCloudSetSearchResult(query=query, sets=records, raw_html=html)

    async def fetch_set(self, set_url: str) -> Dict[str, Any]:
        """Fetch a single set/playlist page."""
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
            # P9: try hydration JSON first, fall back to CSS
            hydration = extract_hydration_json(html)
            if hydration:
                playlist = next(
                    (h for h in hydration if h.get("hydratable") == "playlist"),
                    None,
                )
                if playlist:
                    return playlist.get("data", {})
            records = JsonCssExtractionStrategy(SET_SCHEMA).run(set_url, [html])
            return records[0] if records else {}

    async def fetch_artist(self, artist_url: str) -> Dict[str, Any]:
        """Fetch an artist/user profile page."""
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
            # P9: try hydration JSON first, fall back to CSS
            hydration = extract_hydration_json(html)
            if hydration:
                user = next(
                    (h for h in hydration if h.get("hydratable") == "user"),
                    None,
                )
                if user:
                    return user.get("data", {})
            records = JsonCssExtractionStrategy(ARTIST_SCHEMA).run(artist_url, [html])
            return records[0] if records else {}
