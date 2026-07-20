"""runtime/crawler/core/cache_context.py
Cache mode + cache decision context for crawl operations.

System 38: Web Crawl Engine
"""

from __future__ import annotations

from enum import Enum
from typing import Optional


class CacheMode(Enum):
    """Caching behaviour for a single crawl operation."""

    ENABLED = "enabled"
    DISABLED = "disabled"
    READ_ONLY = "read_only"
    WRITE_ONLY = "write_only"
    BYPASS = "bypass"


class CacheContext:
    """Centralises cache read/write decisions for a URL.

    Encapsulates whether a URL is cacheable (web/local/raw), whether the
    configured CacheMode allows reads or writes, and whether the caller
    requested an unconditional bypass.
    """

    __slots__ = (
        "url",
        "cache_mode",
        "always_bypass",
        "is_cacheable",
        "is_web_url",
        "is_local_file",
        "is_raw_html",
        "_url_display",
    )

    def __init__(
        self,
        url: str,
        cache_mode: CacheMode,
        always_bypass: bool = False,
    ) -> None:
        self.url = url
        self.cache_mode = cache_mode
        self.always_bypass = always_bypass
        self.is_cacheable = url.startswith(("http://", "https://", "file://"))
        self.is_web_url = url.startswith(("http://", "https://"))
        self.is_local_file = url.startswith("file://")
        self.is_raw_html = url.startswith("raw:")
        self._url_display: str = url if not self.is_raw_html else "Raw HTML"

    def should_read(self) -> bool:
        if self.always_bypass or not self.is_cacheable:
            return False
        return self.cache_mode in (CacheMode.ENABLED, CacheMode.READ_ONLY)

    def should_write(self) -> bool:
        if self.always_bypass or not self.is_cacheable:
            return False
        return self.cache_mode in (CacheMode.ENABLED, CacheMode.WRITE_ONLY)

    @property
    def display_url(self) -> str:
        return self._url_display

    @property
    def cache_status_hint(self) -> Optional[str]:
        if self.always_bypass or self.cache_mode == CacheMode.BYPASS:
            return "bypass"
        if not self.is_cacheable:
            return "uncacheable"
        return None
