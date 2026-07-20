"""runtime/crawler/infrastructure/strategies.py
Crawl strategies: Playwright (JS-heavy) and HTTP (lightweight).

System 38: Web Crawl Engine
"""

from __future__ import annotations

import asyncio
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional
from urllib.parse import urlparse

from runtime.crawler.core.cache_context import CacheMode
from runtime.crawler.core.models import CrawlResult


class AsyncCrawlerStrategy(ABC):
    """Abstract crawl strategy: a URL + config → CrawlResult."""

    @abstractmethod
    async def crawl(self, url: str, config: Any) -> CrawlResult:
        ...


class AsyncPlaywrightCrawlerStrategy(AsyncCrawlerStrategy):
    """Playwright-backed strategy: renders JS, waits, scrapes.

    Uses BrowserManager to share browsers across calls. Adapts
    crawl4ai's AsyncPlaywrightCrawlerStrategy — keeps navigation,
    wait_for, JS code execution, screenshot/PDF capture, and
    response-header collection. Drops the consent-popup and overlay
    removal machinery (left as no-op flags).
    """

    def __init__(self, browser_manager: Any) -> None:
        self.browser_manager = browser_manager

    async def crawl(self, url: str, config: Any) -> CrawlResult:
        if not url.startswith(("http://", "https://")):
            return CrawlResult(url=url, success=False, error_message="invalid_url")
        try:
            browser_cfg = getattr(config, "_browser_config", None) or _default_browser_config()
            managed = await self.browser_manager.acquire(browser_cfg)
            page = await managed.new_page()
        except Exception as exc:
            return CrawlResult(url=url, success=False, error_message=f"browser_unavailable: {exc}")

        try:
            if getattr(config, "page_timeout_ms", None):
                page.set_default_timeout(config.page_timeout_ms)

            resp = await page.goto(url, wait_until="domcontentloaded")

            wait_for = getattr(config, "wait_for", None)
            if wait_for:
                try:
                    await page.wait_for_selector(wait_for, timeout=getattr(config, "wait_for_timeout_ms", 10000))
                except Exception:
                    pass

            js_code = getattr(config, "js_code", None)
            js_result: Optional[Dict[str, Any]] = None
            if js_code:
                scripts = js_code if isinstance(js_code, list) else [js_code]
                try:
                    js_result = await page.evaluate("\n".join(scripts)) if scripts else None
                except Exception as exc:
                    js_result = {"error": str(exc)}

            delay = getattr(config, "delay_before_return_html", 0.0) or 0.0
            if delay > 0:
                await asyncio.sleep(delay)

            html = await page.content()
            status_code = resp.status if resp else None
            response_headers = dict(resp.headers) if resp else {}

            screenshot_b64: Optional[str] = None
            if getattr(config, "screenshot", False):
                screenshot_b64 = await page.screenshot(full_page=getattr(config, "scan_full_page", False))

            pdf_bytes: Optional[bytes] = None
            if getattr(config, "pdf", False):
                try:
                    pdf_bytes = await page.pdf()
                except Exception:
                    pdf_bytes = None

            redirected_url = None
            redirected_status = None
            if resp and resp.url and resp.url != url:
                redirected_url = resp.url
                redirected_status = resp.status

            return CrawlResult(
                url=url,
                html=html,
                success=True,
                status_code=status_code,
                response_headers=response_headers,
                screenshot=screenshot_b64,
                pdf=pdf_bytes,
                redirected_url=redirected_url,
                redirected_status_code=redirected_status,
                js_execution_result=js_result,
            )
        except Exception as exc:
            return CrawlResult(url=url, success=False, error_message=str(exc))
        finally:
            try:
                await page.close()
            except Exception:
                pass


class AsyncHTTPCrawlerStrategy(AsyncCrawlerStrategy):
    """httpx-backed strategy: no JS, fast, low memory.

    Falls back to urllib if httpx is not installed. Captures status,
    headers, and body only — no JS, no screenshots, no PDF.
    """

    def __init__(self, user_agent: str = "Mozilla/5.0 (compatible; 37mesh-crawler/1.0)") -> None:
        self.user_agent = user_agent

    async def crawl(self, url: str, config: Any) -> CrawlResult:
        if not url.startswith(("http://", "https://")):
            return CrawlResult(url=url, success=False, error_message="invalid_url")
        try:
            return await self._crawl_with_httpx(url, config)
        except Exception:
            pass
        try:
            return await self._crawl_with_urllib(url, config)
        except Exception as exc:
            return CrawlResult(url=url, success=False, error_message=str(exc))

    async def _crawl_with_httpx(self, url: str, config: Any) -> CrawlResult:
        import httpx

        timeout = getattr(config, "page_timeout_ms", 30000) / 1000.0
        headers = {"User-Agent": self.user_agent}
        async with httpx.AsyncClient(timeout=timeout, follow_redirects=True, headers=headers) as client:
            resp = await client.get(url)
            redirected_url = str(resp.url) if str(resp.url) != url else None
            return CrawlResult(
                url=url,
                html=resp.text,
                success=resp.status_code < 400,
                status_code=resp.status_code,
                response_headers=dict(resp.headers),
                redirected_url=redirected_url,
            )

    async def _crawl_with_urllib(self, url: str, config: Any) -> CrawlResult:
        import urllib.request

        req = urllib.request.Request(url, headers={"User-Agent": self.user_agent})
        loop = asyncio.get_event_loop()

        def _do() -> Dict[str, Any]:
            with urllib.request.urlopen(req, timeout=getattr(config, "page_timeout_ms", 30000) / 1000.0) as resp:
                body = resp.read().decode("utf-8", errors="replace")
                return {
                    "html": body,
                    "status": resp.status,
                    "headers": dict(resp.headers),
                    "url": resp.url,
                }

        data = await loop.run_in_executor(None, _do)
        return CrawlResult(
            url=url,
            html=data["html"],
            success=data["status"] < 400,
            status_code=data["status"],
            response_headers=data["headers"],
            redirected_url=data["url"] if data["url"] != url else None,
        )


def _default_browser_config() -> Any:
    from runtime.crawler.core.config import BrowserConfig

    return BrowserConfig()
