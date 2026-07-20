"""runtime/crawler/intelligence/domain_mapper.py
Domain mapper with soft-404 fingerprinting and feed discovery.

System 40: Content Extraction Intelligence
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set
from urllib.parse import urljoin, urlparse


@dataclass
class Soft404Fingerprint:
    """Signature of a host's soft-404 response."""

    status_code: int = 404
    title_pattern: Optional[str] = None
    body_pattern: Optional[str] = None
    min_body_length: int = 0

    def matches(self, status_code: int, title: str, body: str) -> bool:
        if status_code == self.status_code:
            return True
        if self.title_pattern and re.search(self.title_pattern, title or "", re.IGNORECASE):
            return True
        if self.body_pattern and re.search(self.body_pattern, body or "", re.IGNORECASE):
            return True
        if self.min_body_length and len(body or "") < self.min_body_length:
            return True
        return False


@dataclass
class DomainScanResult:
    domain: str
    urls: List[str] = field(default_factory=list)
    feeds: List[str] = field(default_factory=list)
    soft_404: Optional[Soft404Fingerprint] = None
    error: Optional[str] = None


class DomainMapper:
    """Map a domain: enumerate URLs, find feeds, and learn its soft-404 signature.

    Uses AsyncUrlSeeder for URL discovery and a probe of a guaranteed-404
    path to fingerprint the host's soft-404 behaviour.
    """

    DEFAULT_PROBE_PATH = "/__37mesh_soft404_probe_{token}"

    def __init__(self, seeder: Optional[Any] = None) -> None:
        self.seeder = seeder

    async def map_domain(
        self,
        domain: str,
        max_urls: int = 1000,
        include_feeds: bool = True,
    ) -> DomainScanResult:
        from runtime.crawler.intelligence.url_seeder import (
            AsyncUrlSeeder,
            SeedingConfig,
        )

        owns_seeder = False
        if self.seeder is None:
            self.seeder = AsyncUrlSeeder()
            await self.seeder.__aenter__()
            owns_seeder = True

        try:
            config = SeedingConfig(max_urls=max_urls, verify=False)
            records = await self.seeder.urls(domain, config)
            urls = [r.get("url", "") for r in records if r.get("url")]
            feeds = await self._discover_feeds(domain) if include_feeds else []
            soft_404 = await self._fingerprint_soft_404(domain)
            return DomainScanResult(
                domain=domain,
                urls=urls,
                feeds=feeds,
                soft_404=soft_404,
            )
        except Exception as exc:
            return DomainScanResult(domain=domain, error=str(exc))
        finally:
            if owns_seeder:
                await self.seeder.__aexit__(None, None, None)
                self.seeder = None

    async def _discover_feeds(self, domain: str) -> List[str]:
        if not self.seeder:
            return []
        await self.seeder._ensure_client()
        if self.seeder._client is None:
            return []
        candidates = ["/rss", "/rss.xml", "/feed", "/feed.xml", "/atom.xml", "/feeds/rss"]
        feeds: List[str] = []
        for path in candidates:
            url = urljoin(self._normalise(domain), path)
            try:
                resp = await self.seeder._client.get(url, follow_redirects=True)
                ct = resp.headers.get("content-type", "")
                if resp.status_code < 400 and ("xml" in ct or "rss" in ct or "<rss" in resp.text[:512].lower() or "<feed" in resp.text[:512].lower()):
                    feeds.append(url)
            except Exception:
                continue
        return feeds

    async def _fingerprint_soft_404(self, domain: str) -> Optional[Soft404Fingerprint]:
        if not self.seeder:
            return None
        await self.seeder._ensure_client()
        if self.seeder._client is None:
            return None
        import uuid
        token = uuid.uuid4().hex[:8]
        probe_url = urljoin(self._normalise(domain), self.DEFAULT_PROBE_PATH.format(token=token))
        try:
            resp = await self.seeder._client.get(probe_url, follow_redirects=True)
        except Exception:
            return None

        title_m = re.search(r"<title[^>]*>([^<]+)</title>", resp.text or "", re.IGNORECASE | re.DOTALL)
        title = title_m.group(1).strip() if title_m else ""
        return Soft404Fingerprint(
            status_code=resp.status_code,
            title_pattern=re.escape(title) if title else None,
            min_body_length=0,
        )

    @staticmethod
    def _normalise(domain: str) -> str:
        if domain.startswith(("http://", "https://")):
            parsed = urlparse(domain)
            return f"{parsed.scheme}://{parsed.netloc}"
        return f"https://{domain.strip('/')}"
