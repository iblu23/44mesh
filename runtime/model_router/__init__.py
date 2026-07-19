"""
runtime/model_router/
System 26 — Model Intelligence Router

Classifies task requirements, benchmarks model capabilities, and selects
the optimal model per task on cost/latency/quality dimensions.

Enhanced with features from freellmapi:
- 18+ free-tier providers with rate limit tracking
- 6 routing strategies (priority, balanced, smartest, fastest, reliable, custom)
- Automatic fallback chains with up to 20 attempts
- Per-key RPM/RPD/TPM/TPD tracking
- Sticky sessions (30-min model stickiness)
- Context handoff on model switch
- Self-updating model catalog
- Multi-model fusion synthesis
- Request analytics with p50/p95 latency
- AES-256-GCM encrypted key storage
- MCP server integration
"""

__version__ = "26.2.0"
__system_id__ = 26

from runtime.model_router.router import (
    ModelIntelligenceRouter,
    RouterStats,
)
from runtime.model_router.classifier import (
    Complexity,
    TaskClassifier,
    TaskConstraints,
    TaskProfile,
    TaskRequest,
    TaskType,
)
from runtime.model_router.capability_registry import (
    ModelCapabilityProfile,
    ModelCapabilityRegistry,
)
from runtime.model_router.scorer import (
    ModelScorer,
    RoutingBudget,
    ScoredModel,
    ScoringWeights,
    RoutingStrategy,
)
from runtime.model_router.decision import RoutingDecision
from runtime.model_router.cost_model import CostEstimate, CostModel
from runtime.model_router.benchmark_runner import BenchmarkRunner, BenchmarkResult
from runtime.model_router.api_engine import (
    Client,
    ChatCompletion,
    ChatCompletionChunk,
    ChatMessage,
    Conversation,
    MessageBuilder,
    Stream,
    ToolCall,
    ToolDefinition,
    ToolExecutor,
)
from runtime.model_router.provider_config import (
    initialize as init_providers,
    get_api_key,
    get_base_url,
    get_fallback_chain,
    get_model,
    get_provider,
    get_provider_config,
    get_rate_limits,
    get_strategy,
    is_free_tier,
    list_free_providers,
    list_models,
    list_providers,
    load_providers,
    save_api_key,
    set_active_model,
    set_active_provider,
    set_fallback_chain,
    set_strategy,
)
from runtime.model_router.rate_tracker import (
    RateTracker,
    KeyQuota,
    get_rate_tracker,
)
from runtime.model_router.catalog_sync import (
    CatalogSyncer,
    CatalogEntry,
)
from runtime.model_router.sticky_session import (
    StickySessionManager,
    StickySession,
)
from runtime.model_router.fusion_engine import (
    FusionEngine,
    FusionDraft,
    FusionResult,
)
from runtime.model_router.analytics import (
    AnalyticsStore,
    RequestLog,
    get_analytics_store,
)

__all__ = [
    "ModelIntelligenceRouter",
    "RouterStats",
    "Complexity",
    "TaskClassifier",
    "TaskConstraints",
    "TaskProfile",
    "TaskRequest",
    "TaskType",
    "ModelCapabilityProfile",
    "ModelCapabilityRegistry",
    "ModelScorer",
    "RoutingBudget",
    "ScoredModel",
    "ScoringWeights",
    "RoutingStrategy",
    "RoutingDecision",
    "CostEstimate",
    "CostModel",
    "BenchmarkRunner",
    "BenchmarkResult",
    "Client",
    "ChatCompletion",
    "ChatCompletionChunk",
    "ChatMessage",
    "Conversation",
    "MessageBuilder",
    "Stream",
    "ToolCall",
    "ToolDefinition",
    "ToolExecutor",
    "init_providers",
    "get_api_key",
    "get_base_url",
    "get_fallback_chain",
    "get_model",
    "get_provider",
    "get_provider_config",
    "get_rate_limits",
    "get_strategy",
    "is_free_tier",
    "list_free_providers",
    "list_models",
    "list_providers",
    "load_providers",
    "save_api_key",
    "set_active_model",
    "set_active_provider",
    "set_fallback_chain",
    "set_strategy",
    "RateTracker",
    "KeyQuota",
    "get_rate_tracker",
    "CatalogSyncer",
    "CatalogEntry",
    "StickySessionManager",
    "StickySession",
    "FusionEngine",
    "FusionDraft",
    "FusionResult",
    "AnalyticsStore",
    "RequestLog",
    "get_analytics_store",
]
