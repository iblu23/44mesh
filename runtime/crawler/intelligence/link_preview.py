"""runtime/crawler/intelligence/link_preview.py
Link preview: extract head metadata for discovered links.

System 40: Content Extraction Intelligence
"""

from __future__ import annotations

import asyncio
import fnmatch
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from runtime.crawler.core.models import Link, Links
from runtime.crawler.intelligence.url_seeder import AsyncUrlSeeder, SeedingConfig


@dataclass
class LinkPreviewConfig:
    """Configuration for link preview extraction."""

    include_patterns: List[str] = field(default_factory=list)
    exclude_patterns: List[str] = field(default_factory=list)
    max_links: int = 50
    concurrency: int = 10
    score_links: bool = True
    query: Optional[str] = None


@dataclass
class LinkPreviewResult:
    url: str
    title: str = ""
    description: str = ""
    og_image: str = ""
    status: str = "unverified"
    score: float = 0.0
    error: Optional[str] = None


_TITLE_RE = re.compile(r"<title[^>]*>([^<]+)</title>", re.IGNORECASE | re.DOTALL)
_META_DESC_RE = re.compile(
    r'<meta\s+(?:[^>]*?\s+)?name=["\']description["\']\s+content=["\']([^"\']+)["\']',
    re.IGNORECASE,
)
_OG_DESC_RE = re.compile(
    r'<meta\s+(?:[^>]*?\s+)?property=["\']og:description["\']\s+content=["\']([^"\']+)["\']',
    re.IGNORECASE,
)
_OG_TITLE_RE = re.compile(
    r'<meta\s+(?:[^>]*?\s+)?property=["\']og:title["\']\s+content=["\']([^"\']+)["\']',
    re.IGNORECASE,
)
_OG_IMAGE_RE = re.compile(
    r'<meta\s+(?:[^>]*?\s+)?property=["\']og:image["\']\s+content=["\']([^"\']+)["\']',
    re.IGNORECASE,
)


def _parse_head(html: str) -> Dict[str, str]:
    head = html[: 200 * 1024]
    title_m = _TITLE_RE.search(head)
    desc_m = _META_DESC_RE.search(head) or _OG_DESC_RE.search(head)
    title_og_m = _OG_TITLE_RE.search(head)
    image_m = _OG_IMAGE_RE.search(head)
    return {
        "title": (title_og_m or title_m).group(1).strip() if (title_og_m or title_m) else "",
        "description": desc_m.group(1).strip() if desc_m else "",
        "og_image": image_m.group(1).strip() if image_m else "",
    }


def _bm25_score(query: str, doc: str) -> float:
    if not query or not doc:
        return 0.0
    q = set(query.lower().split())
    d = doc.lower().split()
    if not d:
        return 0.0
    hits = sum(1 for w in d if w in q)
    return hits / (len(d) ** 0.5)


class LinkPreview:
    """Extract head metadata for a batch of links in parallel.

    Uses AsyncUrlSeeder's HEAD/GET plumbing to fetch link targets,
    parses <title>, meta description, and Open Graph tags, and scores
    each link by relevance to an optional user query.
    """

    def __init__(self, seeder: Optional[AsyncUrlSeeder] = None) -> None:
        self.seeder = seeder
        self._owns_seeder = False

    async def __aenter__(self) -> "LinkPreview":
        await self.start()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        await self.close()

    async def start(self) -> None:
        if not self.seeder:
            self.seeder = AsyncUrlSeeder()
            await self.seeder.__aenter__()
            self._owns_seeder = True

    async def close(self) -> None:
        if self.seeder and self._owns_seeder:
            await self.seeder.__aexit__(None, None, None)
        self.seeder = None
        self._owns_seeder = False

    def _filter_links(
        self,
        links: Links,
        config: LinkPreviewConfig,
    ) -> List[str]:
        candidates: List[str] = []
        for link in list(links.internal) + list(links.external):
            href = link.href
            if not href:
                continue
            if config.include_patterns and not any(fnmatch.fnmatch(href, p) for p in config.include_patterns):
                continue
            if any(fnmatch.fnmatch(href, p) for p in config.exclude_patterns):
                continue
            candidates.append(href)
        return candidates[: config.max_links]

    async def preview(
        self,
        links: Links,
        config: Optional[LinkPreviewConfig] = None,
    ) -> List[LinkPreviewResult]:
        config = config or LinkPreviewConfig()
        await self.start()
        urls = self._filter_links(links, config)
        if not urls:
            return []

        sem = asyncio.Semaphore(config.concurrency)

        async def _one(url: str) -> LinkPreviewResult:
            async with sem:
                return await self._preview_one(url, config)

        return await asyncio.gather(*[_one(u) for u in urls])

    async def _preview_one(
        self,
        url: str,
        config: LinkPreviewConfig,
    ) -> LinkPreviewResult:
        if not self.seeder:
            return LinkPreviewResult(url=url, status="error", error="seeder_unavailable")
        try:
            await self.seeder._ensure_client()
            if self.seeder._client is None:
                return LinkPreviewResult(url=url, status="error", error="no_http_client")
            resp = await self.seeder._client.get(url, follow_redirects=True)
            status = "ok" if resp.status_code < 400 else f"http_{resp.status_code}"
            head = _parse_head(resp.text)
            score = 0.0
            if config.score_links and config.query:
                score = _bm25_score(config.query, f"{head.get('title', '')} {head.get('description', '')}")
            return LinkPreviewResult(
                url=url,
                title=head.get("title", ""),
                description=head.get("description", ""),
                og_image=head.get("og_image", ""),
                status=status,
                score=score,
            )
        except Exception as exc:
            return LinkPreviewResult(url=url, status="error", error=str(exc))
