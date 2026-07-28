"""runtime/crawler/sources/registry.py
System 41 — Crawl Source Intelligence: Source Adapter Registry.

Catalogs all source adapters (Google Search, RA.co, Bandcamp, SoundCloud,
RSS/Atom) with capability metadata so the mesh can discover which sources
support which operations (search, list, fetch, fetch_many) and route
crawl requests accordingly.

Phase 9 (P9) expansion:
    * SourceAdapterBase — common interface for all adapters
    * SourceRegistry — catalog with capability introspection
    * AdapterCapability — enum of operations an adapter supports
    * get_registry() — global singleton accessor
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Type


class AdapterCapability(str, Enum):
    """Operations a source adapter may support."""

    SEARCH = "search"
    LIST = "list"
    FETCH = "fetch"
    FETCH_MANY = "fetch_many"
    FETCH_DETAIL = "fetch_detail"
    TAG_SEARCH = "tag_search"
    DATE_FILTER = "date_filter"
    PAGINATION = "pagination"


@dataclass
class AdapterInfo:
    """Metadata about a registered source adapter."""

    name: str
    source_type: str  # "google_search" | "ra" | "bandcamp" | "soundcloud" | "rss"
    adapter_class: Type
    capabilities: List[AdapterCapability] = field(default_factory=list)
    base_url: str = ""
    description: str = ""
    requires_js: bool = False
    config_fields: List[str] = field(default_factory=list)


class SourceAdapterBase:
    """Common interface for all source adapters.

    Adapters inherit from this base and override the methods they support.
    The SourceRegistry introspects capabilities via ``adapter_info()``.
    """

    @classmethod
    def adapter_info(cls) -> AdapterInfo:
        """Return metadata about this adapter. Override in subclasses."""
        raise NotImplementedError

    async def search(self, query: str, **kwargs: Any) -> Any:
        """Search the source for items matching ``query``."""
        raise NotImplementedError(f"{self.__class__.__name__} does not support search")

    async def list_items(self, **kwargs: Any) -> Any:
        """List items (events, releases, tracks) from the source."""
        raise NotImplementedError(f"{self.__class__.__name__} does not support list")

    async def fetch(self, url: str, **kwargs: Any) -> Any:
        """Fetch a single item by URL."""
        raise NotImplementedError(f"{self.__class__.__name__} does not support fetch")

    async def fetch_many(self, urls: List[str], **kwargs: Any) -> List[Any]:
        """Fetch multiple items by URL."""
        raise NotImplementedError(f"{self.__class__.__name__} does not support fetch_many")


class SourceRegistry:
    """Registry of source adapters with capability introspection.

    Call ``register()`` to add an adapter, ``get()`` to retrieve one by
    source type, and ``list_sources()`` to see all registered adapters.
    """

    def __init__(self) -> None:
        self._adapters: Dict[str, AdapterInfo] = {}

    def register(
        self,
        name: str,
        source_type: str,
        adapter_class: Type,
        capabilities: List[AdapterCapability],
        base_url: str = "",
        description: str = "",
        requires_js: bool = False,
        config_fields: Optional[List[str]] = None,
    ) -> bool:
        """Register a source adapter. Returns False if already registered."""
        if source_type in self._adapters:
            return False
        self._adapters[source_type] = AdapterInfo(
            name=name,
            source_type=source_type,
            adapter_class=adapter_class,
            capabilities=capabilities,
            base_url=base_url,
            description=description,
            requires_js=requires_js,
            config_fields=config_fields or [],
        )
        return True

    def get(self, source_type: str) -> Optional[AdapterInfo]:
        """Get adapter info by source type."""
        return self._adapters.get(source_type)

    def get_adapter_class(self, source_type: str) -> Optional[Type]:
        """Get the adapter class by source type."""
        info = self._adapters.get(source_type)
        return info.adapter_class if info else None

    def list_sources(self) -> List[str]:
        """Return all registered source types."""
        return list(self._adapters.keys())

    def list_capabilities(self, source_type: str) -> List[str]:
        """Return capability strings for a source type."""
        info = self._adapters.get(source_type)
        return [c.value for c in info.capabilities] if info else []

    def supports(self, source_type: str, capability: AdapterCapability) -> bool:
        """Check if a source supports a capability."""
        info = self._adapters.get(source_type)
        return capability in info.capabilities if info else False

    def get_stats(self) -> Dict[str, Any]:
        """Return summary stats for all registered adapters."""
        return {
            "total_adapters": len(self._adapters),
            "source_types": list(self._adapters.keys()),
            "adapters": {
                st: {
                    "name": info.name,
                    "capabilities": [c.value for c in info.capabilities],
                    "base_url": info.base_url,
                    "requires_js": info.requires_js,
                    "description": info.description,
                }
                for st, info in self._adapters.items()
            },
        }


# =============================================================================
# Global registry singleton
# =============================================================================

_registry: Optional[SourceRegistry] = None


def get_registry() -> SourceRegistry:
    """Get the global source registry, populating defaults on first call."""
    global _registry
    if _registry is not None:
        return _registry
    _registry = SourceRegistry()
    _install_defaults(_registry)
    return _registry


def _install_defaults(reg: SourceRegistry) -> None:
    """Register all built-in source adapters."""
    from runtime.crawler.sources.google_search import GoogleSearchCrawler
    from runtime.crawler.sources.ra import RACrawler
    from runtime.crawler.sources.bandcamp import BandcampCrawler
    from runtime.crawler.sources.soundcloud import SoundCloudCrawler
    from runtime.crawler.sources.rss import RSSFeedCrawler

    reg.register(
        name="Google Search",
        source_type="google_search",
        adapter_class=GoogleSearchCrawler,
        capabilities=[
            AdapterCapability.SEARCH,
            AdapterCapability.PAGINATION,
        ],
        base_url="https://www.google.com/search",
        description="Organic SERP results, top stories, suggested queries",
        requires_js=False,
        config_fields=["country", "locale", "search_type"],
    )
    reg.register(
        name="Resident Advisor",
        source_type="ra",
        adapter_class=RACrawler,
        capabilities=[
            AdapterCapability.LIST,
            AdapterCapability.FETCH,
            AdapterCapability.FETCH_DETAIL,
            AdapterCapability.DATE_FILTER,
            AdapterCapability.SEARCH,
        ],
        base_url="https://ra.co",
        description="Techno/house event listings, venue and artist data",
        requires_js=True,
        config_fields=["city", "date_from", "date_to", "country"],
    )
    reg.register(
        name="Bandcamp",
        source_type="bandcamp",
        adapter_class=BandcampCrawler,
        capabilities=[
            AdapterCapability.FETCH,
            AdapterCapability.LIST,
            AdapterCapability.FETCH_DETAIL,
            AdapterCapability.TAG_SEARCH,
        ],
        base_url="https://bandcamp.com",
        description="Underground music releases, artist discographies, tag pages",
        requires_js=True,
        config_fields=["artist_url", "release_url", "tag"],
    )
    reg.register(
        name="SoundCloud",
        source_type="soundcloud",
        adapter_class=SoundCloudCrawler,
        capabilities=[
            AdapterCapability.SEARCH,
            AdapterCapability.FETCH,
            AdapterCapability.FETCH_DETAIL,
        ],
        base_url="https://soundcloud.com",
        description="DJ mixes, tracks, sets, artist profiles",
        requires_js=True,
        config_fields=["query", "set_url", "artist_url"],
    )
    reg.register(
        name="RSS/Atom",
        source_type="rss",
        adapter_class=RSSFeedCrawler,
        capabilities=[
            AdapterCapability.FETCH,
            AdapterCapability.FETCH_MANY,
        ],
        base_url="",
        description="RSS 2.0 and Atom feed parsing with parallel fetch",
        requires_js=False,
        config_fields=["feed_url", "concurrency"],
    )


__all__ = [
    "SourceAdapterBase",
    "SourceRegistry",
    "AdapterInfo",
    "AdapterCapability",
    "get_registry",
]
