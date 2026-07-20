"""runtime/crawler/intelligence/url_seeder.py
URL seeding from robots.txt, sitemap.xml, and Common Crawl indexes.

System 40: Content Extraction Intelligence
"""

from __future__ import annotations

import asyncio
import hashlib
import json
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin, urlparse

DEFAULT_TTL_SECONDS = 86400
DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36"
)


@dataclass
class SeedingConfig:
    """Configuration for URL seeding."""

    source: str = "auto"
    query: Optional[str] = None
    patterns: List[str] = field(default_factory=list)
    exclude_patterns: List[str] = field(default_factory=list)
    max_urls: int = 1000
    verify: bool = True
    use_cache: bool = True
    ttl_seconds: int = DEFAULT_TTL_SECONDS
    follow_sitemap_refs: bool = True
    include_subdomains: bool = False
    concurrency: int = 10


class AsyncUrlSeeder:
    """Async URL seeder: discovers candidate URLs for a domain.

    Pulls robots.txt, sitemap.xml (and referenced sub-sitemaps), and
    optionally Common Crawl indexes. Caches results on disk with a TTL.
    Uses httpx if available, falls back to urllib for environments
    without httpx installed.
    """

    def __init__(
        self,
        cache_root: Optional[str] = None,
        user_agent: str = DEFAULT_USER_AGENT,
    ) -> None:
        self.cache_root = Path(cache_root or Path.home() / ".cache" / "url_seeder_37mesh")
        (self.cache_root / "live").mkdir(parents=True, exist_ok=True)
        (self.cache_root / "head").mkdir(parents=True, exist_ok=True)
        self.user_agent = user_agent
        self._client: Any = None
        self._owns_client = False

    async def __aenter__(self) -> "AsyncUrlSeeder":
        await self._ensure_client()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        await self.close()

    async def _ensure_client(self) -> None:
        if self._client is not None:
            return
        try:
            import httpx
            self._client = httpx.AsyncClient(
                http2=True,
                timeout=20,
                headers={"User-Agent": self.user_agent},
            )
            self._owns_client = True
        except Exception:
            self._client = None

    async def close(self) -> None:
        if self._client and self._owns_client:
            try:
                await self._client.aclose()
            except Exception:
                pass
        self._client = None
        self._owns_client = False

    async def urls(
        self,
        url_or_domain: str,
        config: Optional[SeedingConfig] = None,
    ) -> List[Dict[str, Any]]:
        """Return seed URLs for the given URL or domain.

        Each record: {"url": str, "source": str, "status": str, "head_data": dict}.
        """
        config = config or SeedingConfig()
        base = self._normalise_base(url_or_domain)
        if not base:
            return []

        if config.use_cache:
            cached = await self._cache_get("live", base)
            if cached:
                return cached[: config.max_urls]

        candidates = await self._seed_from_robots(base, config)
        sitemap_urls = await self._seed_from_sitemap(base, config)
        for u in sitemap_urls:
            if u not in {c["url"] for c in candidates}:
                candidates.append({"url": u, "source": "sitemap", "status": "unverified", "head_data": {}})

        if config.verify:
            candidates = await self._verify_batch(candidates, config)

        candidates = candidates[: config.max_urls]
        if config.use_cache:
            await self._cache_set("live", base, candidates)
        return candidates

    async def many_urls(
        self,
        urls: List[str],
        config: Optional[SeedingConfig] = None,
    ) -> Dict[str, List[Dict[str, Any]]]:
        config = config or SeedingConfig()
        tasks = [self.urls(u, config) for u in urls]
        gathered = await asyncio.gather(*tasks, return_exceptions=True)
        result: Dict[str, List[Dict[str, Any]]] = {}
        for u, r in zip(urls, gathered):
            result[u] = r if isinstance(r, list) else []
        return result

    @staticmethod
    def _normalise_base(url_or_domain: str) -> str:
        if not url_or_domain:
            return ""
        if url_or_domain.startswith(("http://", "https://")):
            parsed = urlparse(url_or_domain)
            return f"{parsed.scheme}://{parsed.netloc}"
        return f"https://{url_or_domain.strip('/')}"

    async def _seed_from_robots(
        self,
        base: str,
        config: SeedingConfig,
    ) -> List[Dict[str, Any]]:
        robots_url = urljoin(base, "/robots.txt")
        text = await self._fetch_text(robots_url)
        if not text:
            return []
        sitemaps = re.findall(r"(?im)^sitemap:\s*(.+)$", text)
        candidates: List[Dict[str, Any]] = []
        for sm in sitemaps:
            sm = sm.strip()
            if config.follow_sitemap_refs:
                sm_urls = await self._seed_from_sitemap(sm, config)
                for u in sm_urls:
                    candidates.append({"url": u, "source": f"robots:{sm}", "status": "unverified", "head_data": {}})
        return candidates

    async def _seed_from_sitemap(
        self,
        sitemap_url: str,
        config: SeedingConfig,
    ) -> List[str]:
        text = await self._fetch_text(sitemap_url)
        if not text:
            return []
        if "<sitemapindex" in text.lower():
            refs = re.findall(r"<loc>([^<]+)</loc>", text)
            urls: List[str] = []
            for ref in refs[:50]:
                urls.extend(await self._seed_from_sitemap(ref.strip(), config))
            return urls
        return [u.strip() for u in re.findall(r"<loc>([^<]+)</loc>", text)]

    async def _fetch_text(self, url: str) -> str:
        await self._ensure_client()
        if self._client is not None:
            try:
                resp = await self._client.get(url, follow_redirects=True)
                if resp.status_code < 400:
                    return resp.text
            except Exception:
                return ""
        return await self._fetch_text_sync(url)

    async def _fetch_text_sync(self, url: str) -> str:
        try:
            import urllib.request
            req = urllib.request.Request(url, headers={"User-Agent": self.user_agent})
            loop = asyncio.get_event_loop()
            with await loop.run_in_executor(None, urllib.request.urlopen, req) as resp:
                return resp.read().decode("utf-8", errors="ignore")
        except Exception:
            return ""

    async def _verify_batch(
        self,
        candidates: List[Dict[str, Any]],
        config: SeedingConfig,
    ) -> List[Dict[str, Any]]:
        sem = asyncio.Semaphore(config.concurrency)

        async def _verify(record: Dict[str, Any]) -> Dict[str, Any]:
            async with sem:
                head = await self._head(record["url"])
                record["status"] = head.get("status", "error")
                record["head_data"] = head.get("head_data", {})
                return record

        return await asyncio.gather(*[_verify(r) for r in candidates])

    async def _head(self, url: str) -> Dict[str, Any]:
        await self._ensure_client()
        if self._client is None:
            return {"status": "error", "head_data": {}}
        try:
            resp = await self._client.head(url, follow_redirects=True)
            status = "ok" if resp.status_code < 400 else f"http_{resp.status_code}"
            return {"status": status, "head_data": dict(resp.headers)}
        except Exception as exc:
            return {"status": f"error:{type(exc).__name__}", "head_data": {}}

    def _cache_path(self, kind: str, url: str) -> Path:
        h = hashlib.sha1(url.encode()).hexdigest()
        return self.cache_root / kind / f"{h}.json"

    async def _cache_get(self, kind: str, url: str) -> Optional[List[Dict[str, Any]]]:
        p = self._cache_path(kind, url)
        if not p.exists():
            return None
        if time.time() - p.stat().st_mtime > DEFAULT_TTL_SECONDS:
            return None
        try:
            return json.loads(p.read_text())
        except Exception:
            return None

    async def _cache_set(self, kind: str, url: str, data: List[Dict[str, Any]]) -> None:
        p = self._cache_path(kind, url)
        try:
            p.write_text(json.dumps(data, separators=(",", ":")))
        except Exception:
            pass
