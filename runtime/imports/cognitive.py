"""Cognitive subsystem lazy imports."""

from __future__ import annotations

from typing import Any


def load_cognitive_modules() -> dict[str, Any]:
    """Load cognitive subsystem modules. Returns dict of loaded symbols."""
    result: dict[str, Any] = {}

    # Skill evolution
    try:
        from runtime.evolution.skills import SkillEvolutionTracker
        result["_SkillEvolutionTrackerImpl"] = SkillEvolutionTracker
    except Exception:
        result["_SkillEvolutionTrackerImpl"] = None

    try:
        from runtime.phase4.bootstrap import create_phase4_runtime
        result["_create_phase4_runtime"] = create_phase4_runtime
    except Exception:
        result["_create_phase4_runtime"] = None

    # Knowledge Graph
    try:
        from runtime.knowledge import (
            KnowledgeGraphIntelligence,
            GraphEntity,
            GraphRelation,
            EntityType,
            RelationType,
            RelationClass,
            Provenance,
            GraphSchema,
        )
        from runtime.interfaces import SystemId
        result["_KnowledgeGraphIntelligence"] = KnowledgeGraphIntelligence
        result["_GraphEntity"] = GraphEntity
        result["_GraphRelation"] = GraphRelation
        result["_EntityType"] = EntityType
        result["_RelationType"] = RelationType
        result["_RelationClass"] = RelationClass
        result["_GraphProvenance"] = Provenance
        result["_GraphSchema"] = GraphSchema
        result["_SystemIdKG"] = SystemId
        result["_KNOWLEDGE_GRAPH_AVAILABLE"] = True
    except Exception:
        result["_KNOWLEDGE_GRAPH_AVAILABLE"] = False

    # Self Evolution
    try:
        from runtime.self_evolution import (
            SelfEvolutionEngine,
            SignalType,
            SubjectType,
        )
        from runtime.interfaces import SystemId
        result["_SelfEvolutionEngine"] = SelfEvolutionEngine
        result["_SignalType"] = SignalType
        result["_SubjectType"] = SubjectType
        result["_SystemIdEvo"] = SystemId
        result["_SELF_EVOLUTION_AVAILABLE"] = True
    except Exception:
        result["_SELF_EVOLUTION_AVAILABLE"] = False

    # Model Router
    try:
        from runtime.model_router import (
            ModelIntelligenceRouter,
            TaskRequest,
            TaskConstraints,
            ModelCapabilityProfile,
            RoutingBudget,
        )
        result["_ModelIntelligenceRouter"] = ModelIntelligenceRouter
        result["_RouterTaskRequest"] = TaskRequest
        result["_RouterTaskConstraints"] = TaskConstraints
        result["_ModelCapabilityProfile"] = ModelCapabilityProfile
        result["_RoutingBudget"] = RoutingBudget
        result["_MODEL_ROUTER_AVAILABLE"] = True
    except Exception:
        result["_MODEL_ROUTER_AVAILABLE"] = False

    # Repo Cognition
    try:
        from runtime.cognition import (
            RepoCognitionEngine,
            CognitiveSnapshot,
            ArchitectureHealthScore,
        )
        result["_RepoCognitionEngine"] = RepoCognitionEngine
        result["_CognitiveSnapshot"] = CognitiveSnapshot
        result["_ArchitectureHealthScore"] = ArchitectureHealthScore
        result["_REPO_COGNITION_AVAILABLE"] = True
    except Exception:
        result["_REPO_COGNITION_AVAILABLE"] = False

    # Execution Intelligence (hooks, tool repair, tool planner, cancel)
    try:
        from runtime.execution.hooks import (
            HookRegistry,
            BeforeToolCallContext,
            BeforeToolCallResult,
            AfterToolCallContext,
            AfterToolCallResult,
            ShouldStopAfterTurnContext,
            PrepareNextTurnContext,
        )
        from runtime.execution.tool_repair import (
            ToolCallRepair,
            parse_plain_text_tool_call_blocks,
            promote_plain_text_tool_calls,
        )
        from runtime.execution.tool_planner import (
            ToolPlanner,
            ToolDescriptor,
            ToolAvailabilityContext,
        )
        from runtime.execution.cancel import (
            CancellationToken,
            TaskCancelledError,
        )
        result["_HookRegistry"] = HookRegistry
        result["_BeforeToolCallContext"] = BeforeToolCallContext
        result["_BeforeToolCallResult"] = BeforeToolCallResult
        result["_AfterToolCallContext"] = AfterToolCallContext
        result["_AfterToolCallResult"] = AfterToolCallResult
        result["_ShouldStopAfterTurnContext"] = ShouldStopAfterTurnContext
        result["_PrepareNextTurnContext"] = PrepareNextTurnContext
        result["_ToolCallRepair"] = ToolCallRepair
        result["_parse_plain_text_tool_calls"] = parse_plain_text_tool_call_blocks
        result["_promote_plain_text_tool_calls"] = promote_plain_text_tool_calls
        result["_ToolPlanner"] = ToolPlanner
        result["_ToolDescriptor"] = ToolDescriptor
        result["_ToolAvailabilityContext"] = ToolAvailabilityContext
        result["_CancellationToken"] = CancellationToken
        result["_TaskCancelledError"] = TaskCancelledError
        result["_EXECUTION_INTELLIGENCE_AVAILABLE"] = True
    except Exception:
        result["_EXECUTION_INTELLIGENCE_AVAILABLE"] = False

    # Adaptive Planning
    try:
        from runtime.collaboration.steering import SteeringQueue
        result["_SteeringQueue"] = SteeringQueue
        result["_ADAPTIVE_PLANNING_AVAILABLE"] = True
    except Exception:
        result["_ADAPTIVE_PLANNING_AVAILABLE"] = False

    # Deep Crawl Traversal (System 39) + Content Extraction Intelligence (System 40)
    # + Crawl Source Intelligence (System 41) — ported from crawl4AI
    try:
        from runtime.crawler.intelligence.deep_strategy import (
            DeepCrawlStrategy,
            DeepCrawlDecorator,
        )
        from runtime.crawler.intelligence.deep_strategies import (
            BFSDeepCrawlStrategy,
            DFSDeepCrawlStrategy,
        )
        from runtime.crawler.intelligence.deep_strategies_bff import (
            BestFirstCrawlingStrategy,
        )
        from runtime.crawler.intelligence.filters import (
            URLFilter,
            FilterChain,
            URLPatternFilter,
            DomainFilter,
            ContentTypeFilter,
            ContentRelevanceFilter,
            SEOFilter,
            FilterStats,
        )
        from runtime.crawler.intelligence.scorers import (
            URLScorer,
            CompositeScorer,
            KeywordRelevanceScorer,
            PathDepthScorer,
            ContentTypeScorer,
            FreshnessScorer,
            DomainAuthorityScorer,
        )
        from runtime.crawler.intelligence.extraction import (
            ExtractionStrategy,
            NoExtractionStrategy,
            RegexExtractionStrategy,
            JsonCssExtractionStrategy,
            JsonXPathExtractionStrategy,
            CosineStrategy,
            LLMExtractionStrategy,
        )
        from runtime.crawler.intelligence.content_filter import (
            RelevantContentFilter,
            BM25ContentFilter,
            PruningContentFilter,
        )
        from runtime.crawler.intelligence.markdown import (
            MarkdownGenerationStrategy,
            DefaultMarkdownGenerator,
        )
        from runtime.crawler.intelligence.chunking import (
            ChunkingStrategy,
            IdentityChunking,
            RegexChunking,
            NlpSentenceChunking,
            TopicSegmentationChunking,
            FixedLengthWordChunking,
            SlidingWindowChunking,
        )
        from runtime.crawler.intelligence.tables import (
            TableExtractionStrategy,
            DefaultTableExtraction,
            NoTableExtraction,
        )
        from runtime.crawler.intelligence.antibot import (
            AntibotDetector,
            is_blocked,
        )
        from runtime.crawler.intelligence.link_preview import LinkPreview
        from runtime.crawler.intelligence.domain_mapper import DomainMapper
        from runtime.crawler.intelligence.url_seeder import (
            AsyncUrlSeeder,
            SeedingConfig,
        )
        from runtime.crawler.intelligence.adaptive import (
            AdaptiveCrawler,
            AdaptiveConfig,
            CrawlStrategy as AdaptiveCrawlStrategy,
            StatisticalStrategy,
            EmbeddingStrategy,
        )
        from runtime.crawler.sources.google_search import GoogleSearchCrawler
        from runtime.crawler.sources.ra import RACrawler
        from runtime.crawler.sources.bandcamp import BandcampCrawler
        from runtime.crawler.sources.soundcloud import SoundCloudCrawler
        from runtime.crawler.sources.rss import RSSFeedCrawler
        result["_DeepCrawlStrategy"] = DeepCrawlStrategy
        result["_BFSDeepCrawlStrategy"] = BFSDeepCrawlStrategy
        result["_DFSDeepCrawlStrategy"] = DFSDeepCrawlStrategy
        result["_BestFirstCrawlingStrategy"] = BestFirstCrawlingStrategy
        result["_FilterChain"] = FilterChain
        result["_DomainFilter"] = DomainFilter
        result["_SEOFilter"] = SEOFilter
        result["_CompositeScorer"] = CompositeScorer
        result["_KeywordRelevanceScorer"] = KeywordRelevanceScorer
        result["_DomainAuthorityScorer"] = DomainAuthorityScorer
        result["_JsonCssExtractionStrategy"] = JsonCssExtractionStrategy
        result["_JsonXPathExtractionStrategy"] = JsonXPathExtractionStrategy
        result["_RegexExtractionStrategy"] = RegexExtractionStrategy
        result["_BM25ContentFilter"] = BM25ContentFilter
        result["_PruningContentFilter"] = PruningContentFilter
        result["_DefaultMarkdownGenerator"] = DefaultMarkdownGenerator
        result["_DefaultTableExtraction"] = DefaultTableExtraction
        result["_AntibotDetector"] = AntibotDetector
        result["_LinkPreview"] = LinkPreview
        result["_DomainMapper"] = DomainMapper
        result["_AsyncUrlSeeder"] = AsyncUrlSeeder
        result["_AdaptiveCrawler"] = AdaptiveCrawler
        result["_StatisticalStrategy"] = StatisticalStrategy
        result["_GoogleSearchCrawler"] = GoogleSearchCrawler
        result["_RACrawler"] = RACrawler
        result["_BandcampCrawler"] = BandcampCrawler
        result["_SoundCloudCrawler"] = SoundCloudCrawler
        result["_RSSFeedCrawler"] = RSSFeedCrawler
        result["_DEEP_CRAWL_TRAVERSAL_AVAILABLE"] = True
        result["_CONTENT_EXTRACTION_INTELLIGENCE_AVAILABLE"] = True
        result["_CRAWL_SOURCE_INTELLIGENCE_AVAILABLE"] = True
    except Exception:
        result["_DEEP_CRAWL_TRAVERSAL_AVAILABLE"] = False
        result["_CONTENT_EXTRACTION_INTELLIGENCE_AVAILABLE"] = False
        result["_CRAWL_SOURCE_INTELLIGENCE_AVAILABLE"] = False

    return result


__all__ = ["load_cognitive_modules"]