"""runtime/crawler/core/models.py
Crawl result and content models.

System 38: Web Crawl Engine
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class MediaItem:
    src: str = ""
    alt: str = ""
    desc: str = ""
    score: int = 0
    type: str = "image"
    group_id: int = 0
    width: Optional[int] = None
    height: Optional[int] = None
    format: Optional[str] = None


@dataclass
class Media:
    images: List[MediaItem] = field(default_factory=list)
    videos: List[MediaItem] = field(default_factory=list)
    audios: List[MediaItem] = field(default_factory=list)
    tables: List[Dict[str, Any]] = field(default_factory=list)


@dataclass
class Link:
    href: str = ""
    text: str = ""
    title: str = ""
    base_domain: str = ""
    intrinsic_score: Optional[float] = None
    contextual_score: Optional[float] = None
    total_score: Optional[float] = None


@dataclass
class Links:
    internal: List[Link] = field(default_factory=list)
    external: List[Link] = field(default_factory=list)


@dataclass
class MarkdownResult:
    raw_markdown: str = ""
    markdown_with_citations: str = ""
    references_markdown: str = ""
    fit_markdown: Optional[str] = None
    fit_html: Optional[str] = None

    def __str__(self) -> str:
        return self.raw_markdown


@dataclass
class CrawlResult:
    """Outcome of a single crawl attempt.

    Adapted from crawl4ai's CrawlResult: keeps the fields the FREE TEKNO
    platform needs (html, markdown, media, links, status, error) without
    the pydantic plumbing.
    """

    url: str
    html: str = ""
    success: bool = False
    cleaned_html: Optional[str] = None
    fit_html: Optional[str] = None
    media: Media = field(default_factory=Media)
    links: Links = field(default_factory=Links)
    markdown: Optional[MarkdownResult] = None
    extracted_content: Optional[str] = None
    screenshot: Optional[str] = None
    pdf: Optional[bytes] = None
    metadata: Optional[Dict[str, Any]] = None
    error_message: Optional[str] = None
    session_id: Optional[str] = None
    response_headers: Optional[Dict[str, str]] = None
    status_code: Optional[int] = None
    redirected_url: Optional[str] = None
    redirected_status_code: Optional[int] = None
    downloaded_files: Optional[List[str]] = None
    network_requests: Optional[List[Dict[str, Any]]] = None
    console_messages: Optional[List[Dict[str, Any]]] = None
    tables: List[Dict[str, Any]] = field(default_factory=list)
    head_fingerprint: Optional[str] = None
    cached_at: Optional[float] = None
    cache_status: Optional[str] = None
    crawl_stats: Optional[Dict[str, Any]] = None

    @property
    def is_cached(self) -> bool:
        return self.cache_status in ("hit", "hit_validated", "hit_fallback")

    def to_dict(self) -> Dict[str, Any]:
        return {
            "url": self.url,
            "success": self.success,
            "status_code": self.status_code,
            "error_message": self.error_message,
            "cache_status": self.cache_status,
            "redirected_url": self.redirected_url,
            "markdown": self.markdown.raw_markdown if self.markdown else None,
            "media_count": (
                len(self.media.images) + len(self.media.videos) + len(self.media.audios)
            ),
            "internal_links": len(self.links.internal),
            "external_links": len(self.links.external),
        }
