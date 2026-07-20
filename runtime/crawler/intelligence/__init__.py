"""runtime/crawler/intelligence/__init__.py
System 39-40 intelligence: deep crawl, filters, scorers, extraction, content
filter, markdown, chunking, tables, antibot, link preview, domain mapper,
URL seeder, adaptive crawler.
"""

from runtime.crawler.intelligence.adaptive import (
    AdaptiveCrawler,
    AdaptiveConfig,
    CrawlStrategy,
    EmbeddingStrategy,
    StatisticalStrategy,
)
from runtime.crawler.intelligence.antibot import AntibotDetector, is_blocked
from runtime.crawler.intelligence.chunking import (
    ChunkingStrategy,
    FixedLengthWordChunking,
    IdentityChunking,
    NlpSentenceChunking,
    RegexChunking,
    SlidingWindowChunking,
    TopicSegmentationChunking,
)
from runtime.crawler.intelligence.content_filter import (
    BM25ContentFilter,
    PruningContentFilter,
    RelevantContentFilter,
)
from runtime.crawler.intelligence.deep_strategy import (
    DeepCrawlDecorator,
    DeepCrawlStrategy,
)
from runtime.crawler.intelligence.deep_strategies import (
    BFSDeepCrawlStrategy,
    DFSDeepCrawlStrategy,
)
from runtime.crawler.intelligence.deep_strategies_bff import (
    BestFirstCrawlingStrategy,
)
from runtime.crawler.intelligence.domain_mapper import DomainMapper, Soft404Fingerprint
from runtime.crawler.intelligence.extraction import (
    CosineStrategy,
    ExtractionStrategy,
    JsonCssExtractionStrategy,
    JsonXPathExtractionStrategy,
    LLMExtractionStrategy,
    NoExtraction,
    RegexExtractionStrategy,
)
from runtime.crawler.intelligence.filters import (
    ContentRelevanceFilter,
    ContentTypeFilter,
    DomainFilter,
    FilterChain,
    FilterStats,
    SEOFilter,
    URLFilter,
    URLPatternFilter,
)
from runtime.crawler.intelligence.link_preview import LinkPreview
from runtime.crawler.intelligence.markdown import (
    DefaultMarkdownGenerator,
    MarkdownGenerationStrategy,
)
from runtime.crawler.intelligence.scorers import (
    CompositeScorer,
    ContentTypeScorer,
    DomainAuthorityScorer,
    FreshnessScorer,
    KeywordRelevanceScorer,
    PathDepthScorer,
    ScoringStats,
    URLScorer,
)
from runtime.crawler.intelligence.tables import (
    DefaultTableExtraction,
    NoTableExtraction,
    TableExtractionStrategy,
)
from runtime.crawler.intelligence.url_seeder import AsyncUrlSeeder, SeedingConfig

__all__ = [
    "AdaptiveCrawler",
    "AdaptiveConfig",
    "AntibotDetector",
    "BFSDeepCrawlStrategy",
    "BM25ContentFilter",
    "BestFirstCrawlingStrategy",
    "ChunkingStrategy",
    "CompositeScorer",
    "ContentRelevanceFilter",
    "ContentTypeFilter",
    "ContentTypeScorer",
    "CosineStrategy",
    "CrawlStrategy",
    "DFSDeepCrawlStrategy",
    "DeepCrawlDecorator",
    "DeepCrawlStrategy",
    "DefaultMarkdownGenerator",
    "DefaultTableExtraction",
    "DomainAuthorityScorer",
    "DomainFilter",
    "DomainMapper",
    "EmbeddingStrategy",
    "ExtractionStrategy",
    "FilterChain",
    "FilterStats",
    "FixedLengthWordChunking",
    "FreshnessScorer",
    "IdentityChunking",
    "JsonCssExtractionStrategy",
    "JsonXPathExtractionStrategy",
    "KeywordRelevanceScorer",
    "LinkPreview",
    "LLMExtractionStrategy",
    "MarkdownGenerationStrategy",
    "NoExtraction",
    "NoTableExtraction",
    "NlpSentenceChunking",
    "PathDepthScorer",
    "PruningContentFilter",
    "RegexChunking",
    "RegexExtractionStrategy",
    "RelevantContentFilter",
    "SEOFilter",
    "ScoringStats",
    "SeedingConfig",
    "SlidingWindowChunking",
    "Soft404Fingerprint",
    "StatisticalStrategy",
    "AsyncUrlSeeder",
    "TableExtractionStrategy",
    "TopicSegmentationChunking",
    "URLFilter",
    "URLPatternFilter",
    "URLScorer",
    "is_blocked",
]
