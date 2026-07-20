"""runtime/crawler/infrastructure/__init__.py
System 38 infrastructure: browser manager, crawl strategies (Playwright/HTTP),
dispatcher, cache validator, URL cache DB, scraping, PDF, proxy, UA, SSL.
"""

from runtime.crawler.infrastructure.browser_manager import BrowserManager
from runtime.crawler.infrastructure.cache import AsyncURLCache
from runtime.crawler.infrastructure.cache_validator import (
    CacheValidationResult,
    CacheValidator,
    ValidationResult,
)
from runtime.crawler.infrastructure.dispatcher import (
    BaseDispatcher,
    MemoryAdaptiveDispatcher,
    RateLimiter,
    SemaphoreDispatcher,
)
from runtime.crawler.infrastructure.pdf import PDFProcessor
from runtime.crawler.infrastructure.proxy import (
    ProxyConfig,
    ProxyRotationStrategy,
    RoundRobinProxyStrategy,
)
from runtime.crawler.infrastructure.scraping import (
    ContentScrapingStrategy,
    LXMLWebScrapingStrategy,
)
from runtime.crawler.infrastructure.ssl_cert import SSLCertificate
from runtime.crawler.infrastructure.strategies import (
    AsyncCrawlerStrategy,
    AsyncHTTPCrawlerStrategy,
    AsyncPlaywrightCrawlerStrategy,
)
from runtime.crawler.infrastructure.user_agent import (
    UAGen,
    UserAgentGenerator,
    ValidUAGenerator,
)

__all__ = [
    "AsyncCrawlerStrategy",
    "AsyncHTTPCrawlerStrategy",
    "AsyncPlaywrightCrawlerStrategy",
    "AsyncURLCache",
    "BaseDispatcher",
    "BrowserManager",
    "CacheValidationResult",
    "CacheValidator",
    "ContentScrapingStrategy",
    "LXMLWebScrapingStrategy",
    "MemoryAdaptiveDispatcher",
    "PDFProcessor",
    "ProxyConfig",
    "ProxyRotationStrategy",
    "RateLimiter",
    "RoundRobinProxyStrategy",
    "SSLCertificate",
    "SemaphoreDispatcher",
    "UAGen",
    "UserAgentGenerator",
    "ValidUAGenerator",
    "ValidationResult",
]
