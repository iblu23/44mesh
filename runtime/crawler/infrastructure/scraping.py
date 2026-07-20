"""runtime/crawler/infrastructure/scraping.py
HTML content scraping strategies (LXML-backed).

System 38: Web Crawl Engine
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin, urlparse

from runtime.crawler.core.models import Link, Links, Media, MediaItem


class ContentScrapingStrategy(ABC):
    """Abstract HTML scraper: HTML → ScrapingResult-like dict."""

    @abstractmethod
    def scrap(self, url: str, html: str, **kwargs: Any) -> Dict[str, Any]:
        ...

    def __call__(self, url: str, html: str, **kwargs: Any) -> Dict[str, Any]:
        return self.scrap(url, html, **kwargs)


class LXMLWebScrapingStrategy(ContentScrapingStrategy):
    """LXML-backed scraper: extracts cleaned HTML, media, and links.

    Adapts crawl4ai's LXMLWebScrapingStrategy: keeps the cleaned HTML
    output, image/audio/video discovery, and internal/external link
    classification. Drops the per-element scoring complexity.
    """

    _UNWANTEDED_TAGS = ("script", "style", "noscript", "template", "iframe")

    def __init__(self, word_count_threshold: int = 200) -> None:
        self.word_count_threshold = word_count_threshold

    def scrap(self, url: str, html: str, **kwargs: Any) -> Dict[str, Any]:
        try:
            from lxml import html as lhtml
        except Exception:
            return {
                "cleaned_html": html,
                "success": False,
                "media": Media(),
                "links": Links(),
                "metadata": {"error": "lxml_unavailable"},
            }

        try:
            tree = lhtml.fromstring(html or "<html></html>")
        except Exception:
            return {
                "cleaned_html": "",
                "success": False,
                "media": Media(),
                "links": Links(),
                "metadata": {"error": "parse_failed"},
            }

        base_url = kwargs.get("base_url", url)
        for tag in self._UNWANTEDED_TAGS:
            for el in tree.xpath(f"//{tag}"):
                if el.getparent() is not None:
                    el.getparent().remove(el)

        media = self._extract_media(tree, base_url)
        links = self._extract_links(tree, base_url)
        cleaned = self._cleaned_html(tree)

        return {
            "cleaned_html": cleaned,
            "success": True,
            "media": media,
            "links": links,
            "metadata": {"base_url": base_url},
        }

    def _extract_media(self, tree, base_url: str) -> Media:
        images: List[MediaItem] = []
        for img in tree.xpath("//img"):
            src = img.get("src") or img.get("data-src") or ""
            if src:
                images.append(MediaItem(
                    src=urljoin(base_url, src),
                    alt=img.get("alt", ""),
                    width=int(img.get("width") or 0) or None,
                    height=int(img.get("height") or 0) or None,
                    type="image",
                ))
        videos: List[MediaItem] = []
        for vid in tree.xpath("//video"):
            src = vid.get("src") or ""
            poster = vid.get("poster") or ""
            if src or poster:
                videos.append(MediaItem(
                    src=urljoin(base_url, src) if src else "",
                    type="video",
                    desc=poster,
                ))
        audios: List[MediaItem] = []
        for aud in tree.xpath("//audio"):
            src = aud.get("src") or ""
            if src:
                audios.append(MediaItem(src=urljoin(base_url, src), type="audio"))
        return Media(images=images, videos=videos, audios=audios)

    def _extract_links(self, tree, base_url: str) -> Links:
        base_host = urlparse(base_url).netloc.lower()
        internal: List[Link] = []
        external: List[Link] = []
        for a in tree.xpath("//a[@href]"):
            href = a.get("href", "")
            if not href or href.startswith(("javascript:", "mailto:", "#")):
                continue
            full = urljoin(base_url, href)
            host = urlparse(full).netloc.lower()
            link = Link(
                href=full,
                text=(a.text_content() or "").strip()[:200],
                title=a.get("title", ""),
                base_domain=host,
            )
            if host == base_host:
                internal.append(link)
            else:
                external.append(link)
        return Links(internal=internal, external=external)

    def _cleaned_html(self, tree) -> str:
        try:
            from lxml.html import tostring
            return tostring(tree, encoding="unicode", pretty_print=True)
        except Exception:
            return ""
