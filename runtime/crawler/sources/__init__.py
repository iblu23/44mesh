"""runtime/crawler/sources/__init__.py
System 41: Crawl Source Intelligence — Google Search + rave-platform stubs.

GoogleSearchCrawler is fully ported; RA/Bandcamp/SoundCloud/RSS are
TODO scaffolds pending per-source schema work.
"""

from runtime.crawler.sources.bandcamp import BandcampCrawler
from runtime.crawler.sources.google_search import GoogleSearchCrawler
from runtime.crawler.sources.ra import RACrawler
from runtime.crawler.sources.rss import RSSFeedCrawler
from runtime.crawler.sources.soundcloud import SoundCloudCrawler

__all__ = [
    "BandcampCrawler",
    "GoogleSearchCrawler",
    "RACrawler",
    "RSSFeedCrawler",
    "SoundCloudCrawler",
]
