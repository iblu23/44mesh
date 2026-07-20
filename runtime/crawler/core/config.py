"""runtime/crawler/core/config.py
Browser and per-run configuration for the crawler.

System 38: Web Crawl Engine
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Union

from runtime.crawler.core.cache_context import CacheMode
from runtime.crawler.intelligence.deep_strategy import DeepCrawlStrategy
from runtime.crawler.intelligence.extraction import ExtractionStrategy
from runtime.crawler.intelligence.chunking import ChunkingStrategy
from runtime.crawler.intelligence.content_filter import RelevantContentFilter
from runtime.crawler.intelligence.markdown import MarkdownGenerationStrategy
from runtime.crawler.intelligence.tables import TableExtractionStrategy
from runtime.crawler.infrastructure.proxy import ProxyConfig
from runtime.crawler.infrastructure.user_agent import UserAgentGenerator

UrlMatcher = Union[str, Callable[[str], bool], List[Union[str, Callable[[str], bool]]]]


@dataclass
class BrowserConfig:
    """Browser-side configuration shared across many crawl runs.

    Adapted from crawl4ai BrowserConfig — keeps the fields a rave-platform
    crawler needs (headless, viewport, UA, proxy, locale) and drops the
    browser-profiling/CDP plumbing.
    """

    headless: bool = True
    browser_type: str = "chromium"
    viewport_width: int = 1280
    viewport_height: int = 800
    user_agent: Optional[str] = None
    user_agent_mode: str = "random"
    user_agent_generator_config: Optional[Dict[str, Any]] = None
    accept_insecure_certs: bool = False
    java_script_enabled: bool = True
    ignore_robots_txt: bool = False
    proxy_config: Optional[ProxyConfig] = None
    verbose: bool = False
    headers: Dict[str, str] = field(default_factory=dict)
    timeout_ms: int = 30000
    text_mode: bool = False
    light_mode: bool = False
    extra_args: List[str] = field(default_factory=list)
    docker_address: Optional[str] = None
    use_managed_browser: bool = False
    storage_state: Optional[str] = None
    hints: Optional[List[str]] = None

    def __post_init__(self) -> None:
        if self.user_agent is None and self.user_agent_mode:
            try:
                gen = UserAgentGenerator()
                self.user_agent = gen.generate(
                    **(self.user_agent_generator_config or {})
                )
            except Exception:
                self.user_agent = (
                    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36"
                )


@dataclass
class CrawlerRunConfig:
    """Per-run configuration for a single crawl invocation.

    Bundles cache mode, content filtering, extraction, chunking, markdown
    generation, deep-crawl strategy, JS hooks, wait conditions, screenshots,
    PDF capture, and URL matchers for multi-config dispatch.
    """

    url: Optional[str] = None
    cache_mode: CacheMode = CacheMode.ENABLED
    always_bypass_cache: bool = False
    css_selector: Optional[str] = None
    extraction_strategy: Optional[ExtractionStrategy] = None
    chunking_strategy: Optional[ChunkingStrategy] = None
    markdown_generator: Optional[MarkdownGenerationStrategy] = None
    content_filter: Optional[RelevantContentFilter] = None
    table_extraction: Optional[TableExtractionStrategy] = None
    deep_crawl_strategy: Optional[DeepCrawlStrategy] = None
    js_code: Optional[Union[str, List[str]]] = None
    wait_for: Optional[str] = None
    wait_for_timeout_ms: int = 10000
    delay_before_return_html: float = 0.0
    page_timeout_ms: int = 30000
    mean_delay: float = 0.0
    max_range: float = 0.0
    scan_full_page: bool = False
    scroll_delay: float = 0.2
    process_iframes: bool = False
    remove_overlay_elements: bool = False
    simulate_user: bool = False
    override_navigator: bool = False
    screenshot: bool = False
    pdf: bool = False
    capture_network_requests: bool = False
    capture_console_messages: bool = False
    verbose: bool = False
    stream: bool = False
    stream_mode: str = "batch"
    session_id: Optional[str] = None
    magic: bool = False
    extra_args: Dict[str, Any] = field(default_factory=dict)
    url_matcher: Optional[UrlMatcher] = None

    def is_match(self, url: str) -> bool:
        if self.url_matcher is None:
            return True
        matcher = self.url_matcher
        if isinstance(matcher, str):
            return matcher in url
        if callable(matcher):
            return bool(matcher(url))
        if isinstance(matcher, list):
            for item in matcher:
                if isinstance(item, str) and item in url:
                    return True
                if callable(item) and item(url):
                    return True
            return False
        return True
