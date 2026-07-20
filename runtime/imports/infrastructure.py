"""Infrastructure subsystem lazy imports."""

from typing import Any


def load_infrastructure_modules() -> dict[str, Any]:
    """Load infrastructure subsystem modules. Returns dict of loaded symbols."""
    result: dict[str, Any] = {}

    # Event Mesh
    try:
        from runtime.event_mesh import (
            EventStore,
            EventRouter,
            RouterConfig,
            SubscriptionRegistry,
            EventObservability,
        )
        from runtime.interfaces import DomainEvent, SystemId, EventPriority
        result["_EventStore"] = EventStore
        result["_EventRouter"] = EventRouter
        result["_RouterConfig"] = RouterConfig
        result["_SubscriptionRegistry"] = SubscriptionRegistry
        result["_EventObservability"] = EventObservability
        result["_DomainEvent"] = DomainEvent
        result["_SystemIdProbe"] = SystemId
        result["_EventPriorityProbe"] = EventPriority
        result["_EVENT_MESH_AVAILABLE"] = True
    except Exception:
        result["_EVENT_MESH_AVAILABLE"] = False

    # Context Intelligence (Memory)
    try:
        from runtime.memory.compaction import (
            CompactionManager,
            CompactionSettings,
            CompactionResult,
            estimate_tokens,
        )
        from runtime.memory.context_pruner import (
            ContextPruner,
            EffectiveContextPruningSettings,
        )
        from runtime.memory.context_engine import (
            DefaultContextEngine,
            ContextEngineRegistry,
            ContextEngineRuntimeSettings,
            ContextEngineRuntimeMode,
            ContextEngineOperation,
            get_default_registry,
        )
        from runtime.memory.session import (
            ShortTermSession,
            AgentStateSnapshot,
        )
        from runtime.memory.manager import MemoryManager
        result["_MemoryManager"] = MemoryManager
        result["_CompactionManager"] = CompactionManager
        result["_CompactionSettings"] = CompactionSettings
        result["_CompactionResult"] = CompactionResult
        result["_estimate_tokens"] = estimate_tokens
        result["_ContextPruner"] = ContextPruner
        result["_PruningSettings"] = EffectiveContextPruningSettings
        result["_DefaultContextEngine"] = DefaultContextEngine
        result["_ContextEngineRegistry"] = ContextEngineRegistry
        result["_ContextEngineRuntimeSettings"] = ContextEngineRuntimeSettings
        result["_ContextEngineRuntimeMode"] = ContextEngineRuntimeMode
        result["_ContextEngineOperation"] = ContextEngineOperation
        result["_get_default_context_registry"] = get_default_registry
        result["_ShortTermSession"] = ShortTermSession
        result["_AgentStateSnapshot"] = AgentStateSnapshot
        result["_CONTEXT_INTELLIGENCE_AVAILABLE"] = True
    except Exception:
        result["_CONTEXT_INTELLIGENCE_AVAILABLE"] = False

    # Runtime Kernel
    try:
        from runtime.kernel import (
            RuntimeKernel,
            KernelConfig,
            KernelState,
            ExecutionRequest,
            ExecutionResponse,
            ExecutionLifecycle,
            LifecycleState,
            ToolPolicy,
            ToolPolicyRegistry,
            PolicyAction,
            PolicyDecision,
            PolicyRule,
            ProcessSupervisor,
            SupervisionStrategy,
            WatchdogConfig,
            SupervisionEvent,
            QuotaSpec,
            QuotaRegistry,
            QuotaViolation,
            SystemQuota,
            AgentQuota,
            ExecutionTelemetry,
            TelemetrySink,
            TelemetryRecord,
            KernelMetrics,
        )
        from runtime.interfaces import SystemId
        result["_RuntimeKernel"] = RuntimeKernel
        result["_KernelConfig"] = KernelConfig
        result["_KernelState"] = KernelState
        result["_KernelExecutionRequest"] = ExecutionRequest
        result["_KernelExecutionResponse"] = ExecutionResponse
        result["_ExecutionLifecycle"] = ExecutionLifecycle
        result["_LifecycleState"] = LifecycleState
        result["_ToolPolicy"] = ToolPolicy
        result["_ToolPolicyRegistry"] = ToolPolicyRegistry
        result["_PolicyAction"] = PolicyAction
        result["_PolicyDecision"] = PolicyDecision
        result["_PolicyRule"] = PolicyRule
        result["_ProcessSupervisor"] = ProcessSupervisor
        result["_SupervisionStrategy"] = SupervisionStrategy
        result["_WatchdogConfig"] = WatchdogConfig
        result["_SupervisionEvent"] = SupervisionEvent
        result["_QuotaSpec"] = QuotaSpec
        result["_QuotaRegistry"] = QuotaRegistry
        result["_QuotaViolation"] = QuotaViolation
        result["_SystemQuota"] = SystemQuota
        result["_AgentQuota"] = AgentQuota
        result["_ExecutionTelemetry"] = ExecutionTelemetry
        result["_TelemetrySink"] = TelemetrySink
        result["_TelemetryRecord"] = TelemetryRecord
        result["_KernelMetrics"] = KernelMetrics
        result["_SystemIdKernel"] = SystemId
        result["_RUNTIME_KERNEL_AVAILABLE"] = True
    except Exception:
        result["_RUNTIME_KERNEL_AVAILABLE"] = False

    # CWV Performance
    try:
        from runtime.performance.cwv.optimizer import (
            WebVitalsOptimizer,
            PerformanceBudget,
        )
        from runtime.performance.cwv.lcp import LCPAnalyzer
        from runtime.performance.cwv.cls import CLSAnalyzer
        from runtime.performance.cwv.ttfb import TTFBAnalyzer
        result["_WebVitalsOptimizer"] = WebVitalsOptimizer
        result["_PerfBudget"] = PerformanceBudget
        result["_LCPAnalyzer"] = LCPAnalyzer
        result["_CLSAnalyzer"] = CLSAnalyzer
        result["_TTFBAnalyzer"] = TTFBAnalyzer
        result["_CWV_PERF_AVAILABLE"] = True
    except Exception:
        result["_CWV_PERF_AVAILABLE"] = False

    # Analytics Intel (System 18)
    try:
        from runtime.analytics.intel import AnalyticsIntelEngine
        result["_AnalyticsIntelEngine"] = AnalyticsIntelEngine
        result["_ANALYTICS_INTEL_AVAILABLE"] = True
    except Exception:
        result["_ANALYTICS_INTEL_AVAILABLE"] = False

    # Deployment & Release Intelligence
    try:
        from runtime.deployment import (
            CanaryDeployer,
            CanaryConfig,
            ReleaseManager,
            RollbackManager,
            DeploymentVerifier,
        )
        result["_CanaryDeployer"] = CanaryDeployer
        result["_CanaryConfig"] = CanaryConfig
        result["_ReleaseManager"] = ReleaseManager
        result["_RollbackManager"] = RollbackManager
        result["_DeploymentVerifier"] = DeploymentVerifier
        result["_DEPLOYMENT_AVAILABLE"] = True
    except Exception:
        result["_DEPLOYMENT_AVAILABLE"] = False

    # Web Crawl Engine (System 38) — ported from crawl4AI
    try:
        from runtime.crawler.core.web_crawler import AsyncWebCrawler
        from runtime.crawler.core.config import BrowserConfig, CrawlerRunConfig
        from runtime.crawler.core.cache_context import CacheContext, CacheMode
        from runtime.crawler.core.models import CrawlResult
        from runtime.crawler.infrastructure.browser_manager import (
            BrowserManager,
            ManagedBrowser,
        )
        from runtime.crawler.infrastructure.cache import AsyncURLCache
        from runtime.crawler.infrastructure.cache_validator import (
            CacheValidator,
            ValidationResult,
            CacheValidationResult,
        )
        from runtime.crawler.infrastructure.dispatcher import (
            BaseDispatcher,
            SemaphoreDispatcher,
            MemoryAdaptiveDispatcher,
            RateLimiter,
        )
        from runtime.crawler.infrastructure.strategies import (
            AsyncCrawlerStrategy,
            AsyncPlaywrightCrawlerStrategy,
            AsyncHTTPCrawlerStrategy,
        )
        from runtime.crawler.infrastructure.proxy import (
            ProxyConfig,
            ProxyRotationStrategy,
            RoundRobinProxyStrategy,
        )
        from runtime.crawler.infrastructure.user_agent import (
            UserAgentGenerator,
            ValidUAGenerator,
        )
        from runtime.crawler.infrastructure.scraping import (
            LXMLWebScrapingStrategy,
        )
        from runtime.crawler.infrastructure.pdf import PDFProcessor
        from runtime.crawler.infrastructure.ssl_cert import SSLCertificate
        result["_AsyncWebCrawler"] = AsyncWebCrawler
        result["_CrawlerBrowserConfig"] = BrowserConfig
        result["_CrawlerRunConfig"] = CrawlerRunConfig
        result["_CacheContext"] = CacheContext
        result["_CrawlerCacheMode"] = CacheMode
        result["_CrawlResult"] = CrawlResult
        result["_CrawlerBrowserManager"] = BrowserManager
        result["_ManagedBrowser"] = ManagedBrowser
        result["_AsyncURLCache"] = AsyncURLCache
        result["_CacheValidator"] = CacheValidator
        result["_CacheValidationResult"] = ValidationResult
        result["_BaseDispatcher"] = BaseDispatcher
        result["_SemaphoreDispatcher"] = SemaphoreDispatcher
        result["_MemoryAdaptiveDispatcher"] = MemoryAdaptiveDispatcher
        result["_CrawlerRateLimiter"] = RateLimiter
        result["_AsyncPlaywrightCrawlerStrategy"] = AsyncPlaywrightCrawlerStrategy
        result["_AsyncHTTPCrawlerStrategy"] = AsyncHTTPCrawlerStrategy
        result["_ProxyConfig"] = ProxyConfig
        result["_RoundRobinProxyStrategy"] = RoundRobinProxyStrategy
        result["_UserAgentGenerator"] = UserAgentGenerator
        result["_LXMLWebScrapingStrategy"] = LXMLWebScrapingStrategy
        result["_PDFProcessor"] = PDFProcessor
        result["_SSLCertificate"] = SSLCertificate
        result["_WEB_CRAWL_ENGINE_AVAILABLE"] = True
    except Exception:
        result["_WEB_CRAWL_ENGINE_AVAILABLE"] = False

    return result


__all__ = ["load_infrastructure_modules"]
