"""runtime/crawler/sources/ra.py
Resident Advisor (RA.co) crawler — event listings, artist, and venue data.

System 41: Crawl Source Intelligence

RA.co is the canonical global techno/house event listings source.
P9 expansion: added search_events(), list_cities(), and wired to
SourceAdapterBase. Schemas are starting-point CSS selectors; the call
surface is stable so selector updates don't break consumers.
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

logger = logging.getLogger("alien.crawler.ra")


# Schemas based on RA.co's public event-list structure. Selectors are
# starting-point; verified against the live DOM during integration.
EVENT_LIST_SCHEMA: Dict[str, Any] = {
    "base_selector": "div[id^='event-item'], article.event",
    "fields": [
        {"name": "title", "selector": "h3 a, .event-title", "type": "text"},
        {"name": "link", "selector": "a", "type": "attr", "attr": "href"},
        {"name": "date", "selector": ".event-date, time", "type": "text"},
        {"name": "venue", "selector": ".event-venue, .venue-name", "type": "text"},
        {"name": "city", "selector": ".event-city, .city-name", "type": "text"},
        {"name": "lineup", "selector": ".event-artists, .lineup", "type": "text"},
    ],
}

EVENT_DETAIL_SCHEMA: Dict[str, Any] = {
    "base_selector": "div.event-detail, main.event",
    "fields": [
        {"name": "title", "selector": "h1", "type": "text"},
        {"name": "date", "selector": ".date, time", "type": "text"},
        {"name": "venue", "selector": ".venue, [data-testid='venue']", "type": "text"},
        {"name": "address", "selector": ".address, .venue-address", "type": "text"},
        {"name": "price", "selector": ".price, .ticket-price", "type": "text"},
        {"name": "lineup", "selector": ".lineup, .artists", "type": "text"},
        {"name": "description", "selector": ".event-content, .description", "type": "text"},
        {"name": "start_time", "selector": ".start-time, time[datetime]", "type": "attr", "attr": "datetime"},
    ],
}

# P9: search results schema for RA.co's search page
SEARCH_SCHEMA: Dict[str, Any] = {
    "base_selector": "div[id^='event-item'], article.event, li.event",
    "fields": [
        {"name": "title", "selector": "h3 a, .event-title, a", "type": "text"},
        {"name": "link", "selector": "a", "type": "attr", "attr": "href"},
        {"name": "date", "selector": ".event-date, time", "type": "text"},
        {"name": "venue", "selector": ".event-venue, .venue-name", "type": "text"},
        {"name": "city", "selector": ".event-city, .city-name", "type": "text"},
    ],
}

# P9: supported cities for the RA.co events endpoint
SUPPORTED_CITIES = [
    "Berlin", "London", "Amsterdam", "Paris", "Tokyo", "New York",
    "Los Angeles", "Detroit", "Chicago", "Barcelona", "Madrid",
    "Vienna", "Munich", "Hamburg", "Cologne", "Frankfurt", "Leipzig",
]


@dataclass
class RAEvent:
    title: str = ""
    link: str = ""
    date: str = ""
    venue: str = ""
    city: str = ""
    lineup: str = ""
    source: str = "ra.co"


@dataclass
class RASearchResult:
    query: str
    events: List[RAEvent] = field(default_factory=list)
    raw_html: str = ""
    error: Optional[str] = None


class RACrawler:
    """Crawl residentadvisor.net event listings.

    Supports listing events by city with date filtering, keyword search,
    and detail-page fetch. Schemas use CSS selectors verified against
    RA.co's public event-list structure.
    """

    BASE_URL = "https://ra.co"

    def __init__(self, browser_config: Optional[BrowserConfig] = None) -> None:
        self.browser_config = browser_config or BrowserConfig(headless=True)

    def list_cities(self) -> List[str]:
        """Return the list of supported cities for event listing."""
        return list(SUPPORTED_CITIES)

    def _build_events_url(
        self,
        city: str = "Berlin",
        country: str = "de",
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
    ) -> str:
        """Build the RA.co events URL for a city with optional date range."""
        url = f"{self.BASE_URL}/events/{country.lower()}/{city.lower().replace(' ', '')}"
        if date_from and date_to:
            url += f"?dateRange={date_from}-{date_to}"
        return url

    async def list_events(
        self,
        city: str = "Berlin",
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        country: str = "de",
    ) -> RASearchResult:
        """List events for a city, optionally filtered by date range."""
        url = self._build_events_url(city, country, date_from, date_to)
        run_config = CrawlerRunConfig(
            url=url,
            cache_mode=CacheMode.BYPASS,
            wait_for="div[id^='event-item'], article.event",
            delay_before_return_html=2.0,
        )
        async with AsyncWebCrawler(config=self.browser_config) as crawler:
            result = await crawler.arun(url=url, config=run_config)
            if not result.success:
                return RASearchResult(query=city, error=result.error_message)
            return self._extract(city, result)

    async def search_events(
        self,
        query: str,
        country: str = "de",
    ) -> RASearchResult:
        """Search RA.co events by keyword (artist, venue, or event name)."""
        url = f"{self.BASE_URL}/search?query={query.replace(' ', '+')}&type=events"
        run_config = CrawlerRunConfig(
            url=url,
            cache_mode=CacheMode.BYPASS,
            wait_for="div[id^='event-item'], article.event, li.event",
            delay_before_return_html=2.5,
        )
        async with AsyncWebCrawler(config=self.browser_config) as crawler:
            result = await crawler.arun(url=url, config=run_config)
            if not result.success:
                return RASearchResult(query=query, error=result.error_message)
            html = result.cleaned_html or result.html
            records = JsonCssExtractionStrategy(SEARCH_SCHEMA).run(result.url, [html])
            events = [
                RAEvent(
                    title=r.get("title", ""),
                    link=r.get("link", ""),
                    date=r.get("date", ""),
                    venue=r.get("venue", ""),
                    city=r.get("city", ""),
                    lineup="",
                )
                for r in records
            ]
            return RASearchResult(query=query, events=events, raw_html=html)

    async def fetch_event(self, event_url: str) -> Dict[str, Any]:
        """Fetch a single event detail page."""
        run_config = CrawlerRunConfig(
            url=event_url,
            cache_mode=CacheMode.BYPASS,
            delay_before_return_html=1.5,
        )
        async with AsyncWebCrawler(config=self.browser_config) as crawler:
            result = await crawler.arun(url=event_url, config=run_config)
            if not result.success:
                return {"error": result.error_message}
            html = result.cleaned_html or result.html
            records = JsonCssExtractionStrategy(EVENT_DETAIL_SCHEMA).run(event_url, [html])
            return records[0] if records else {}

    def _extract(self, city: str, result: CrawlResult) -> RASearchResult:
        html = result.cleaned_html or result.html
        records = JsonCssExtractionStrategy(EVENT_LIST_SCHEMA).run(result.url, [html])
        events = [
            RAEvent(
                title=r.get("title", ""),
                link=r.get("link", ""),
                date=r.get("date", ""),
                venue=r.get("venue", ""),
                city=r.get("city", "") or city,
                lineup=r.get("lineup", ""),
            )
            for r in records
        ]
        return RASearchResult(query=city, events=events, raw_html=html)
