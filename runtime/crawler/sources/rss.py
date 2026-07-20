"""runtime/crawler/sources/rss.py
RSS/Atom feed crawler.

System 41: Crawl Source Intelligence

Unlike RA/Bandcamp/SoundCloud, RSS is a fully implemented source:
feeds are XML, parseable with stdlib. This module fetches a feed,
parses it into FeedEntry records, and exposes a parallel fetch
helper for entry bodies (delegated to AsyncWebCrawler).
"""

from __future__ import annotations

import asyncio
import logging
import re
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional
from xml.etree import ElementTree as ET

from runtime.crawler.core.cache_context import CacheMode
from runtime.crawler.core.config import CrawlerRunConfig
from runtime.crawler.core.web_crawler import AsyncWebCrawler

logger = logging.getLogger("alien.crawler.rss")


@dataclass
class FeedEntry:
    title: str = ""
    link: str = ""
    description: str = ""
    published: str = ""
    guid: str = ""
    author: str = ""
    categories: List[str] = field(default_factory=list)
    source: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "title": self.title,
            "link": self.link,
            "description": self.description,
            "published": self.published,
            "guid": self.guid,
            "author": self.author,
            "categories": self.categories,
            "source": self.source,
        }


@dataclass
class RSSFeedResult:
    feed_url: str
    title: str = ""
    entries: List[FeedEntry] = field(default_factory=list)
    raw_xml: str = ""
    error: Optional[str] = None


class RSSFeedCrawler:
    """Fetch and parse an RSS/Atom feed.

    Uses httpx if available, falls back to urllib. Parses with stdlib
    ElementTree; handles both RSS 2.0 (item) and Atom (entry) elements.
    Entry bodies are NOT fetched here — call fetch_entry_body() for that.
    """

    USER_AGENT = "Mozilla/5.0 (compatible; 37mesh-rss/1.0)"

    def __init__(self, user_agent: Optional[str] = None) -> None:
        self.user_agent = user_agent or self.USER_AGENT

    async def fetch(self, feed_url: str) -> RSSFeedResult:
        text = await self._fetch_text(feed_url)
        if not text:
            return RSSFeedResult(feed_url=feed_url, error="fetch_failed")
        return self._parse(feed_url, text)

    async def fetch_many(
        self,
        feed_urls: List[str],
        concurrency: int = 8,
    ) -> List[RSSFeedResult]:
        sem = asyncio.Semaphore(concurrency)

        async def _one(url: str) -> RSSFeedResult:
            async with sem:
                return await self.fetch(url)

        return await asyncio.gather(*[_one(u) for u in feed_urls])

    async def fetch_entry_body(self, entry: FeedEntry) -> Dict[str, Any]:
        if not entry.link:
            return {"error": "no_link"}
        run_config = CrawlerRunConfig(
            url=entry.link,
            cache_mode=CacheMode.ENABLED,
            delay_before_return_html=0.5,
        )
        async with AsyncWebCrawler() as crawler:
            result = await crawler.arun(url=entry.link, config=run_config)
            if not result.success:
                return {"error": result.error_message}
            return {
                "url": result.url,
                "title": entry.title,
                "markdown": result.markdown.raw_markdown if result.markdown else "",
                "html": result.html,
                "fetched_at": datetime.utcnow().isoformat(),
            }

    async def _fetch_text(self, url: str) -> str:
        try:
            import httpx
            async with httpx.AsyncClient(
                timeout=20, follow_redirects=True, headers={"User-Agent": self.user_agent}
            ) as client:
                resp = await client.get(url)
                if resp.status_code < 400:
                    return resp.text
        except Exception:
            pass
        try:
            import urllib.request

            req = urllib.request.Request(url, headers={"User-Agent": self.user_agent})
            loop = asyncio.get_event_loop()

            def _do() -> str:
                with urllib.request.urlopen(req, timeout=20) as resp:
                    return resp.read().decode("utf-8", errors="replace")

            return await loop.run_in_executor(None, _do)
        except Exception as exc:
            logger.warning("RSS fetch failed for %s: %s", url, exc)
            return ""

    def _parse(self, feed_url: str, xml_text: str) -> RSSFeedResult:
        try:
            root = ET.fromstring(xml_text)
        except ET.ParseError as exc:
            return RSSFeedResult(feed_url=feed_url, raw_xml=xml_text, error=f"parse_error: {exc}")

        tag = root.tag.lower()
        if tag.endswith("rss"):
            return self._parse_rss(feed_url, xml_text, root)
        if tag.endswith("feed"):
            return self._parse_atom(feed_url, xml_text, root)
        return RSSFeedResult(feed_url=feed_url, raw_xml=xml_text, error="unknown_feed_format")

    def _strip_ns(self, tag: str) -> str:
        return tag.split("}", 1)[-1].lower() if "}" in tag else tag.lower()

    def _text(self, parent: ET.Element, name: str) -> str:
        for child in parent:
            if self._strip_ns(child.tag) == name:
                return (child.text or "").strip()
        return ""

    def _parse_rss(self, feed_url: str, xml_text: str, root: ET.Element) -> RSSFeedResult:
        channel = root.find("channel")
        if channel is None:
            return RSSFeedResult(feed_url=feed_url, raw_xml=xml_text, error="no_channel")
        feed_title = self._text(channel, "title")
        entries: List[FeedEntry] = []
        for item in channel.findall("item"):
            entry = FeedEntry(
                title=self._text(item, "title"),
                link=self._text(item, "link"),
                description=self._text(item, "description"),
                published=self._text(item, "pubDate"),
                guid=self._text(item, "guid"),
                author=self._text(item, "author") or self._text(item, "dc:creator"),
                categories=[(c.text or "").strip() for c in item if self._strip_ns(c.tag) == "category"],
                source=feed_url,
            )
            entries.append(entry)
        return RSSFeedResult(feed_url=feed_url, title=feed_title, entries=entries, raw_xml=xml_text)

    def _parse_atom(self, feed_url: str, xml_text: str, root: ET.Element) -> RSSFeedResult:
        feed_title = self._text(root, "title")
        entries: List[FeedEntry] = []
        for entry_el in root:
            if self._strip_ns(entry_el.tag) != "entry":
                continue
            link = ""
            for link_el in entry_el:
                if self._strip_ns(link_el.tag) == "link" and link_el.get("href"):
                    link = link_el.get("href") or ""
                    break
                if self._strip_ns(link_el.tag) == "link" and not link and (link_el.text or "").strip():
                    link = link_el.text.strip()
            categories = [
                (c.get("term") or c.text or "").strip()
                for c in entry_el
                if self._strip_ns(c.tag) == "category"
            ]
            entries.append(
                FeedEntry(
                    title=self._text(entry_el, "title"),
                    link=link,
                    description=self._text(entry_el, "summary") or self._text(entry_el, "content"),
                    published=self._text(entry_el, "published") or self._text(entry_el, "updated"),
                    guid=self._text(entry_el, "id"),
                    author=self._text(entry_el, "name"),
                    categories=[c for c in categories if c],
                    source=feed_url,
                )
            )
        return RSSFeedResult(feed_url=feed_url, title=feed_title, entries=entries, raw_xml=xml_text)
