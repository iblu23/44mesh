"""runtime/crawler/infrastructure/browser_manager.py
Browser lifecycle management for Playwright strategies.

System 38: Web Crawl Engine
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger("alien.crawler.browser_manager")


class ManagedBrowser:
    """Tracks a single Playwright browser + context + pages.

    Lazy-creates the browser on first use. Closes gracefully on
    shutdown. Thread-safe via an asyncio.Lock.
    """

    def __init__(
        self,
        browser_type: str = "chromium",
        headless: bool = True,
        user_agent: Optional[str] = None,
        viewport: Dict[str, int] = None,
        proxy: Optional[Dict[str, Any]] = None,
        storage_state: Optional[str] = None,
    ) -> None:
        self.browser_type = browser_type
        self.headless = headless
        self.user_agent = user_agent
        self.viewport = viewport or {"width": 1280, "height": 800}
        self.proxy = proxy
        self.storage_state = storage_state
        self._playwright: Any = None
        self._browser: Any = None
        self._context: Any = None
        self._pages: List[Any] = []
        self._lock = asyncio.Lock()

    async def start(self) -> None:
        async with self._lock:
            if self._browser is not None:
                return
            try:
                from playwright.async_api import async_playwright
            except Exception as exc:
                raise RuntimeError(
                    "playwright not installed. Run: pip install playwright && playwright install"
                ) from exc
            self._playwright = await async_playwright().start()
            browser_launcher = getattr(self._playwright, self.browser_type, self._playwright.chromium)
            launch_kwargs: Dict[str, Any] = {"headless": self.headless}
            if self.proxy:
                launch_kwargs["proxy"] = self.proxy
            self._browser = await browser_launcher.launch(**launch_kwargs)
            context_kwargs: Dict[str, Any] = {"viewport": self.viewport}
            if self.user_agent:
                context_kwargs["user_agent"] = self.user_agent
            if self.storage_state:
                context_kwargs["storage_state"] = self.storage_state
            self._context = await self._browser.new_context(**context_kwargs)

    async def new_page(self) -> Any:
        await self.start()
        page = await self._context.new_page()
        self._pages.append(page)
        return page

    async def close(self) -> None:
        async with self._lock:
            for page in list(self._pages):
                try:
                    await page.close()
                except Exception:
                    pass
            self._pages.clear()
            if self._context is not None:
                try:
                    await self._context.close()
                except Exception:
                    pass
                self._context = None
            if self._browser is not None:
                try:
                    await self._browser.close()
                except Exception:
                    pass
                self._browser = None
            if self._playwright is not None:
                try:
                    await self._playwright.stop()
                except Exception:
                    pass
                self._playwright = None

    @property
    def is_running(self) -> bool:
        return self._browser is not None


class BrowserManager:
    """Pool of ManagedBrowser instances keyed by browser config signature.

    Lets a long-running dispatcher reuse a single browser for many
    crawls instead of relaunching per URL. Adapts crawl4ai's
    BrowserManager — drops the CDP caching and managed-browser-CLI
    plumbing.
    """

    def __init__(self, max_browsers: int = 4) -> None:
        self.max_browsers = max(1, max_browsers)
        self._pool: Dict[str, ManagedBrowser] = {}
        self._lock = asyncio.Lock()

    @staticmethod
    def _signature(config: Any) -> str:
        parts = [
            getattr(config, "browser_type", "chromium"),
            str(getattr(config, "headless", True)),
            getattr(config, "user_agent", "") or "",
            str(getattr(config, "viewport_width", 1280)),
            str(getattr(config, "viewport_height", 800)),
        ]
        proxy = getattr(config, "proxy_config", None)
        if proxy is not None:
            parts.append(proxy.server)
        return "|".join(parts)

    async def acquire(self, config: Any) -> ManagedBrowser:
        sig = self._signature(config)
        async with self._lock:
            mb = self._pool.get(sig)
            if mb is None:
                if len(self._pool) >= self.max_browsers:
                    await self._evict_oldest()
                proxy_dict = None
                proxy = getattr(config, "proxy_config", None)
                if proxy is not None:
                    proxy_dict = {
                        "server": proxy.server,
                        "username": proxy.username,
                        "password": proxy.password,
                    }
                mb = ManagedBrowser(
                    browser_type=getattr(config, "browser_type", "chromium"),
                    headless=getattr(config, "headless", True),
                    user_agent=getattr(config, "user_agent", None),
                    viewport={
                        "width": getattr(config, "viewport_width", 1280),
                        "height": getattr(config, "viewport_height", 800),
                    },
                    proxy=proxy_dict,
                    storage_state=getattr(config, "storage_state", None),
                )
                self._pool[sig] = mb
            await mb.start()
            return mb

    async def _evict_oldest(self) -> None:
        if not self._pool:
            return
        oldest_sig = next(iter(self._pool))
        mb = self._pool.pop(oldest_sig)
        try:
            await mb.close()
        except Exception as exc:
            logger.warning("Failed to close evicted browser %s: %s", oldest_sig, exc)

    async def close_all(self) -> None:
        async with self._lock:
            for sig, mb in list(self._pool.items()):
                try:
                    await mb.close()
                except Exception as exc:
                    logger.warning("Failed to close browser %s: %s", sig, exc)
            self._pool.clear()

    async def __aenter__(self) -> "BrowserManager":
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        await self.close_all()
