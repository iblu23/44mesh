"""runtime/crawler/sources/__init__.py
System 41: Crawl Source Intelligence — source adapter registry + 5 adapters.

All adapters are implemented and cataloged via SourceRegistry:
    GoogleSearchCrawler — organic SERP results (fully implemented)
    RACrawler — techno/house event listings (P9: search + list + detail)
    BandcampCrawler — releases, artists, tags (P9: search + tag pages)
    SoundCloudCrawler — tracks, sets, artists (P9: hydration JSON + set search)
    RSSFeedCrawler — RSS 2.0 + Atom feeds (fully implemented)
"""

from runtime.crawler.sources.bandcamp import BandcampCrawler
from runtime.crawler.sources.google_search import GoogleSearchCrawler
from runtime.crawler.sources.ra import RACrawler
from runtime.crawler.sources.registry import (
    AdapterCapability,
    SourceAdapterBase,
    SourceRegistry,
    get_registry,
)
from runtime.crawler.sources.rss import RSSFeedCrawler
from runtime.crawler.sources.soundcloud import SoundCloudCrawler

__all__ = [
    "AdapterCapability",
    "BandcampCrawler",
    "GoogleSearchCrawler",
    "RACrawler",
    "RSSFeedCrawler",
    "SoundCloudCrawler",
    "SourceAdapterBase",
    "SourceRegistry",
    "get_registry",
]
