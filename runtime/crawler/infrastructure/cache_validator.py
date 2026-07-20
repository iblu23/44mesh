"""runtime/crawler/infrastructure/cache_validator.py
HEAD-based cache validator: is the cached copy still fresh?

System 38: Web Crawl Engine
"""

from __future__ import annotations

import asyncio
import hashlib
from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, Optional
from urllib.parse import urlparse


class CacheValidationResult(Enum):
    VALID = "valid"
    STALE = "stale"
    NOT_CACHEABLE = "not_cacheable"
    ERROR = "error"


@dataclass
class ValidationResult:
    result: CacheValidationResult
    etag: Optional[str] = None
    last_modified: Optional[str] = None
    fingerprint: Optional[str] = None
    reason: str = ""


class CacheValidator:
    """HEAD-based validator for cached crawl responses.

    Issues a HEAD (or GET with Range) to the URL, hashes the ETag +
    Last-Modified + Content-Length into a fingerprint, and compares it
    against the cached fingerprint. Returns a ValidationResult the
    dispatcher can act on.
    """

    def __init__(
        self,
        timeout: float = 10.0,
        user_agent: Optional[str] = None,
    ) -> None:
        self.timeout = timeout
        self.user_agent = user_agent or (
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
            "(KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36"
        )

    def _is_cacheable(self, url: str) -> bool:
        return url.startswith(("http://", "https://"))

    def _fingerprint(self, headers: Dict[str, str]) -> str:
        etag = headers.get("etag") or headers.get("ETag") or ""
        last_mod = headers.get("last-modified") or headers.get("Last-Modified") or ""
        length = headers.get("content-length") or headers.get("Content-Length") or ""
        raw = f"{etag}|{last_mod}|{length}".encode()
        return hashlib.sha256(raw).hexdigest()

    async def validate(
        self,
        url: str,
        cached_fingerprint: Optional[str] = None,
    ) -> ValidationResult:
        if not self._is_cacheable(url):
            return ValidationResult(result=CacheValidationResult.NOT_CACHEABLE, reason="non_http_url")
        try:
            return await self._validate_with_httpx(url, cached_fingerprint)
        except Exception:
            pass
        try:
            return await self._validate_with_urllib(url, cached_fingerprint)
        except Exception as exc:
            return ValidationResult(result=CacheValidationResult.ERROR, reason=str(exc))

    async def _validate_with_httpx(
        self,
        url: str,
        cached_fingerprint: Optional[str],
    ) -> ValidationResult:
        try:
            import httpx
        except Exception:
            raise

        async with httpx.AsyncClient(
            timeout=self.timeout,
            follow_redirects=True,
            headers={"User-Agent": self.user_agent},
        ) as client:
            resp = await client.head(url)
            headers = dict(resp.headers)
            fingerprint = self._fingerprint(headers)
            etag = headers.get("etag") or headers.get("ETag")
            last_modified = headers.get("last-modified") or headers.get("Last-Modified")
            if cached_fingerprint is None:
                return ValidationResult(
                    result=CacheValidationResult.VALID,
                    etag=etag,
                    last_modified=last_modified,
                    fingerprint=fingerprint,
                    reason="no_cached_fingerprint",
                )
            if fingerprint == cached_fingerprint:
                return ValidationResult(
                    result=CacheValidationResult.VALID,
                    etag=etag,
                    last_modified=last_modified,
                    fingerprint=fingerprint,
                    reason="fingerprint_match",
                )
            return ValidationResult(
                result=CacheValidationResult.STALE,
                etag=etag,
                last_modified=last_modified,
                fingerprint=fingerprint,
                reason="fingerprint_changed",
            )

    async def _validate_with_urllib(
        self,
        url: str,
        cached_fingerprint: Optional[str],
    ) -> ValidationResult:
        import urllib.request

        req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": self.user_agent})
        loop = asyncio.get_event_loop()

        def _do() -> Dict[str, str]:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return dict(resp.headers)

        headers = await loop.run_in_executor(None, _do)
        fingerprint = self._fingerprint(headers)
        etag = headers.get("ETag")
        last_modified = headers.get("Last-Modified")
        if cached_fingerprint is None or fingerprint == cached_fingerprint:
            return ValidationResult(
                result=CacheValidationResult.VALID,
                etag=etag,
                last_modified=last_modified,
                fingerprint=fingerprint,
            )
        return ValidationResult(
            result=CacheValidationResult.STALE,
            etag=etag,
            last_modified=last_modified,
            fingerprint=fingerprint,
            reason="fingerprint_changed",
        )
