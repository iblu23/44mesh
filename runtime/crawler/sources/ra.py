"""runtime/crawler/sources/ra.py
Resident Advisor (RA.co) crawler — TODO scaffold.

System 41: Crawl Source Intelligence

RA.co is the canonical global techno/house event listings source.
This stub marks the schema boundaries so a future pass can plug in
field-accurate CSS selectors without restructuring the call surface.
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


# TODO: verify against current RA.co DOM. These selectors are a starting
# guess based on RA's public event-list structure.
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

    TODO: Verify schemas against the live RA.co DOM and wire the
    detail-page fetch. The skeleton below issues a single SERP-style
    crawl and applies the EVENT_LIST_SCHEMA. Date filtering and
    paginated city listings are left as TODO hooks.
    """

    BASE_URL = "https://ra.co"

    def __init__(self, browser_config: Optional[BrowserConfig] = None) -> None:
        self.browser_config = browser_config or BrowserConfig(headless=True)

    async def list_events(
        self,
        city: str = "Berlin",
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
    ) -> RASearchResult:
        # TODO: RA.co uses a JS-rendered event list; verify the URL
        # pattern and the wait_for selector.
        url = f"{self.BASE_URL}/events/de/{city.lower()}"
        if date_from and date_to:
            url += f"?dateRange={date_from}-{date_to}"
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

    async def fetch_event(self, event_url: str) -> Dict[str, Any]:
        # TODO: detail-page extraction with EVENT_DETAIL_SCHEMA.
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
