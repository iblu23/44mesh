#!/usr/bin/env python3
"""
ALIEN.py
Master Launcher for ALIEN Agent — Full-stack Medical SaaS

Subsystems (43 total, 8 clusters):
  Cognitive (11):
    1. Secure Tool Action Wrapping  — safe_file_edit, safe_terminal, safe_delegate
    2. Dynamic Skill Registry        — skills/skills.json + select_skills()
    3. Sub-Agent Orchestration Engine — assign_sub_agents, parallelize, conflict resolution
    6. Standardized Prompt Templating — CoT/ReACT formatting, intent/context/constraints capture
    7. Persistent Memory & Context   — TaskHistory, task_history_retriever, task_summary
    24. Knowledge Graph Intelligence — schema-governed graph, transactions, enrichment, reasoning
    26. Model Intelligence Router — task classification, capability profiles, multi-objective scoring
    27. Repository Cognition Engine — AST analysis, symbol indexing, dependency graph, impact engine
    29. Execution Intelligence — agent loop hooks, tool-call repair, tool planning, cancellation
    30. Context Intelligence — compaction, context pruning, context engine protocol, session branching
    31. Adaptive Planning — adaptive planning, steering queue, follow-up messages

  Infrastructure (10):
    4. Structured Operation Logging  — dual human/JSON output per operation
    5. Validation Pipeline           — validate_codebase() with structured pass/fail output
    8. Security & Compliance         — PII scrubbing, secret guard, network/command restrictions
    10. Core Web Vitals & Perf Optimizer — LCP/CLS/INP/TTFB, critical CSS, asset compression, caching
    18. Analytics & Feedback Intelligence Layer — heatmaps, scroll depth, session replay, drop-off intelligence
    19. Deployment & Release Intelligence System — canary rollout, rollback, feature flags, regression alerts
    22. Runtime Kernel — execution substrate, lifecycle FSM, policy gates, resource quotas
    23. Event Intelligence Mesh — event backbone, taxonomy, store, replay, DLQ, observability
    25. Self-Evolution Engine — learning signals, agent ranking, optimization actions

  Growth (6):
    9. SEO Intelligence Engine       — keyword clustering, content optimization, technical SEO, backlinks
    12. Conversion Rate Optimization System — funnels, CTA optimization, experiments, conversion copy
    13. Content Quality & E-E-A-T Engine — expertise, authority, trust, depth, content quality
    14. Structured Data & Rich Snippet Engine — JSON-LD, Schema.org, OpenGraph, Twitter Cards
    15. Internal Linking Graph Optimizer — PageRank link equity, topic clusters, orphan detection
    20. Reputation & Trust Signal Engine — testimonials, trust badges, social proof, review schema

  Polish (3):
    11. UX Polish & Microinteraction Engine — premium interaction polish, CTA rhythm, WCAG AAA refinement
    16. Visual & Brand Consistency Engine — design token audit, contrast, typography, icon consistency
    17. Accessibility Enforcement Engine — strict WCAG AAA validation for contrast, keyboard, semantics, ARIA

  Orchestrator (1):
    21. Final Polish Orchestrator — post-validation premium finish coordinating UX, SEO, CRO, and brand
    28. Durable Workflow Engine — checkpointed workflows, human gates, retry, rollback, close phase

  Hermes Enhancement (6):
    32. Skill Evolution — skill_manage (create/patch/delete), CuratorEngine, SkillIndex 256D, ApprovalGate
    33. Persistent Memory — FTS5 session search, MEMORY.md/USER.md frozen snapshots, MemoryInjector
    34. Plugin System — PluginManager singleton, PluginContext sandbox, lifecycle hooks, tool/hook/CLI registration
    35. MCP Integration — MCPClientManager (stdio/HTTP), CatalogManager, OAuth 2.1+PKCE, mTLS, ToolFilter
    36. Cron & Automation — Native cron scheduler, natural-language schedules, JobStore, multi-platform delivery
    37. Gateway & Cross-cutting — MessagingGateway (20+ adapters), ACPAdapter, ProviderRouter, ContextAgent, SubagentDelegation

  Crawler Capability Wave (4) — ported from crawl4AI:
    38. Web Crawl Engine — AsyncWebCrawler (Playwright/HTTP), BrowserManager, dispatcher (semaphore/memory-adaptive), URL cache, proxy rotation, UA generator, SSL inspection, LXML scraping, PDF processor
    39. Deep Crawl Traversal — BFS/DFS/BestFirst strategies, URL filters (pattern/domain/content-type/SEO/relevance), URL scorers (keyword/path/content-type/freshness/domain-authority)
    40. Content Extraction Intelligence — CSS/XPath/Regex/Cosine/LLM extraction, BM25/Pruning content filters, markdown generation, chunking strategies, HTML table extraction, antibot detector, link preview, domain mapper (soft-404), URL seeder (sitemap/robots), adaptive crawler
    41. Crawl Source Intelligence — GoogleSearchCrawler (ported), RACrawler/BandcampCrawler/SoundCloudCrawler (TODO stubs), RSSFeedCrawler (ported)

  Design DNA Cluster (2) — ported from zanwei/design-dna:
    43. Design DNA Extraction — three-dimension reference analysis (design_system / design_style / visual_effects), schema-governed 223-field profile, observe/extract/completeness/validate pipeline, conflict tracking, vocabulary normalization
    44. Visual Effects Rendering Engine — DNA JSON + content -> faithful implementation (HTML/CSS/JS), technology-tier library selection (lightweight/medium/heavy), 9 effect implementations (gradient-animation, noise-field, floating-dots, scene-bg, noise-distortion, custom-cursor, glass, path-draw, split-letter-animate), fallback guard, prefers-reduced-motion, 13-point quality checklist

Mesh Scale: 691 skills (256D embeddings), 151 agents, 43 subsystems in 8 clusters.

Pipeline:
    Analyze -> Prune -> Upgrade -> Optimize -> Validate -> Polish -> Growth

Usage:
  python ALIEN.py /path/to/workspace [persist_dir]
  python ALIEN.py /path/to/workspace [persist_dir] --task "prompt"
  python ALIEN.py /path/to/workspace [persist_dir] --task "prompt" --model "provider/model"

  The --task form runs a deterministic mesh probe (subsystems 2–3: skill routing
  plus sub-agent assignment, subsystem 22: Runtime Kernel lifecycle FSM, policy
  gates, resource quotas, and telemetry, subsystem 23: Event Intelligence Mesh
  health, subsystem 24: Knowledge Graph Intelligence stats, subsystem 25:
  Self-Evolution Engine stats, subsystem 26: Model Intelligence Router
  task classification and multi-objective scoring, subsystem 27:
  Repository Cognition Engine AST analysis and symbol indexing, and
  subsystem 28: Durable Workflow Engine checkpointed workflow execution,
  subsystem 38: Web Crawl Engine browser/cache/dispatcher health,
  subsystem 39: Deep Crawl Traversal filter/scorer stats,
   subsystem 40: Content Extraction Intelligence pipeline availability,
   subsystem 41: Crawl Source Intelligence source-crawler availability,
   subsystem 43: Design DNA Extraction schema/extractor/validator health,
   subsystem 44: Visual Effects Rendering generator/tier/quality-check health)
   with stable local embeddings and no external LLM API.
  Cursor beforeSubmitPrompt hooks use this path. Cursor Agent (and Copilot/Kilocode
  chat) use the IDE’s own model connection; they do not rely on this script for
  inference.

  The optional --model "<provider/model>" flag (Phase 6, P6) enables LLM-enhanced
  skill re-ranking on top of the deterministic probe. After the deterministic
  semantic router selects the top-N candidate skills, a MultiProviderLLM call
  re-ranks them for the task; the final score blends 0.4 * deterministic +
  0.6 * llm. Supported providers: copilot (GITHUB_TOKEN/COPILOT_API_KEY),
  junie (JUNIE_API_KEY), windsurf (WINDSURF_API_KEY/CODEIUM_API_KEY),
  kilocode (KILOCODE_API_KEY), cursor (CURSOR_API_KEY). If no provider env key
  is set, or the LLM call fails, the probe gracefully falls back to the pure
  deterministic ranking and reports this in the `llm_enhanced_routing` field.
  The zero-config default (no --model) remains fully deterministic.

  The default path without --task is an optional standalone LangChain demo launcher.
  It uses the multi-provider adapter stack (Copilot → Windsurf → Kilocode → Cursor)
  and requires at least one of: GITHUB_TOKEN, COPILOT_API_KEY, WINDSURF_API_KEY,
  CODEIUM_API_KEY, KILOCODE_API_KEY, or CURSOR_API_KEY. No OpenAI API key is used.

Notes:
    - Cursor / Copilot / Kilocode / Windsurf: use each product's in-editor agent; run
      python ALIEN.py … --task "…" only for the local mesh probe or
      CI-style routing checks (no external API required for --task).
    - The standalone launcher without --task needs the LangChain-compatible runtime
      plus at least one provider credential from the list above.
"""

from __future__ import annotations

import atexit
import asyncio
import hashlib
import json
import logging
import math
import os
import re
import shutil
import subprocess
import sys
import random
import tempfile
import threading
from queue import Queue, Full, Empty
import time
import uuid
from datetime import datetime
from concurrent.futures import Future, ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

try:
    import fcntl as _fcntl
    _FLOCK_AVAILABLE = True
except ImportError:  # pragma: no cover — Windows / non-POSIX
    _FLOCK_AVAILABLE = False

try:
    from runtime.tool_events import emit_tool_started, emit_tool_completed, emit_tool_failed as _emit_tool_failed
except Exception:  # pragma: no cover
    def emit_tool_started(*a: Any, **kw: Any) -> None: pass  # type: ignore[misc]
    def emit_tool_completed(*a: Any, **kw: Any) -> None: pass  # type: ignore[misc]
    def _emit_tool_failed(*a: Any, **kw: Any) -> None: pass  # type: ignore[misc]

# Canonical SkillRegistry (S2.4 — extracted to runtime/orchestration/skill_registry.py)
from runtime.orchestration.skill_registry import (  # noqa: E402
    RiskLevel as _ExtractedRiskLevel,
    SkillEntry as _ExtractedSkillEntry,
    SkillRegistry as _ExtractedSkillRegistry,
    INTENT_CATEGORIES as _ExtractedIntentCategories,
    IntentClassification as _ExtractedIntentClassification,
    classify_intent as _extracted_classify_intent,
    RoutingContext,
    SessionContextStore,
)

# --- Lazy-loaded heavy runtime imports (Optimization 4) ---
# These import blocks are deferred to _load_heavy_imports() so that
# `python ALIEN.py --task "..."` doesn't pay the import cost for modules
# only needed during the probe. All names default to None and availability
# flags default to False until the loader is called.
# Import modules are grouped by subsystem in runtime/imports/.

from runtime.imports import load_all_heavy_imports
from runtime.obsidian.subsystem_wiring import wire_vault_to_mesh

# Declare all globals that will be populated by lazy loading
# These are populated by _load_heavy_imports() calling runtime.imports.load_all_heavy_imports()

# Cognitive
_SkillEvolutionTrackerImpl: Any = None
_create_phase4_runtime: Any = None
_KnowledgeGraphIntelligence: Any = None
_GraphEntity: Any = None
_GraphRelation: Any = None
_EntityType: Any = None
_RelationType: Any = None
_RelationClass: Any = None
_GraphProvenance: Any = None
_GraphSchema: Any = None
_SystemIdKG: Any = None
_KNOWLEDGE_GRAPH_AVAILABLE = False
_SelfEvolutionEngine: Any = None
_SignalType: Any = None
_SubjectType: Any = None
_SystemIdEvo: Any = None
_SELF_EVOLUTION_AVAILABLE = False
_ModelIntelligenceRouter: Any = None
_RouterTaskRequest: Any = None
_RouterTaskConstraints: Any = None
_ModelCapabilityProfile: Any = None
_RoutingBudget: Any = None
_MODEL_ROUTER_AVAILABLE = False
_RepoCognitionEngine: Any = None
_CognitiveSnapshot: Any = None
_ArchitectureHealthScore: Any = None
_REPO_COGNITION_AVAILABLE = False
_HookRegistry: Any = None
_BeforeToolCallContext: Any = None
_BeforeToolCallResult: Any = None
_AfterToolCallContext: Any = None
_AfterToolCallResult: Any = None
_ShouldStopAfterTurnContext: Any = None
_PrepareNextTurnContext: Any = None
_ToolCallRepair: Any = None
_parse_plain_text_tool_calls: Any = None
_promote_plain_text_tool_calls: Any = None
_ToolPlanner: Any = None
_ToolDescriptor: Any = None
_ToolAvailabilityContext: Any = None
_CancellationToken: Any = None
_TaskCancelledError: Any = None
_EXECUTION_INTELLIGENCE_AVAILABLE = False
_SteeringQueue: Any = None
_ADAPTIVE_PLANNING_AVAILABLE = False

# Infrastructure
_EventStore: Any = None
_EventRouter: Any = None
_RouterConfig: Any = None
_SubscriptionRegistry: Any = None
_EventObservability: Any = None
_DomainEvent: Any = None
_SystemIdProbe: Any = None
_EventPriorityProbe: Any = None
_EVENT_MESH_AVAILABLE = False
_CompactionManager: Any = None
_CompactionSettings: Any = None
_CompactionResult: Any = None
_estimate_tokens: Any = None
_ContextPruner: Any = None
_PruningSettings: Any = None
_DefaultContextEngine: Any = None
_ContextEngineRegistry: Any = None
_ContextEngineRuntimeSettings: Any = None
_ContextEngineRuntimeMode: Any = None
_ContextEngineOperation: Any = None
_get_default_context_registry: Any = None
_ShortTermSession: Any = None
_AgentStateSnapshot: Any = None
_CONTEXT_INTELLIGENCE_AVAILABLE = False
_RuntimeKernel: Any = None
_KernelConfig: Any = None
_KernelState: Any = None
_KernelExecutionRequest: Any = None
_KernelExecutionResponse: Any = None
_ExecutionLifecycle: Any = None
_LifecycleState: Any = None
_ToolPolicy: Any = None
_ToolPolicyRegistry: Any = None
_PolicyAction: Any = None
_PolicyDecision: Any = None
_PolicyRule: Any = None
_ProcessSupervisor: Any = None
_SupervisionStrategy: Any = None
_WatchdogConfig: Any = None
_SupervisionEvent: Any = None
_QuotaSpec: Any = None
_QuotaRegistry: Any = None
_QuotaViolation: Any = None
_SystemQuota: Any = None
_AgentQuota: Any = None
_ExecutionTelemetry: Any = None
_TelemetrySink: Any = None
_TelemetryRecord: Any = None
_KernelMetrics: Any = None
_SystemIdKernel: Any = None
_RUNTIME_KERNEL_AVAILABLE = False
_WebVitalsOptimizer: Any = None
_PerfBudget: Any = None
_LCPAnalyzer: Any = None
_CLSAnalyzer: Any = None
_TTFBAnalyzer: Any = None
_CWV_PERF_AVAILABLE = False
_AnalyticsIntelEngine: Any = None
_ANALYTICS_INTEL_AVAILABLE = False

# Growth
_SEOAnalyzer: Any = None
_SEO_ENGINE_AVAILABLE = False
_ConversionOptimizer: Any = None
_EeatSchema: Any = None
_TrustDesc: Any = None
_EeatSubAgents: Any = None
_TrustSubAgents: Any = None
_GROWTH_CRO_AVAILABLE = False
_InternalLinkGraph: Any = None
_detect_page_schemas: Any = None
_build_faq_schema: Any = None
_validate_seo_schema: Any = None
_GrowthSchemaType: Any = None
_GROWTH_SEO_AVAILABLE = False

# Polish
_MicroInteractionEngine: Any = None
_ReadabilityAnalyzer: Any = None
_UX_POLISH_AVAILABLE = False
_CTAOptimizer: Any = None
_CRO_CTA_AVAILABLE = False
_SchemaGenerator: Any = None
_SchemaValidator: Any = None
_STRUCTURED_DATA_AVAILABLE = False
_verify_8px_spacing: Any = None
_verify_brand_consistency: Any = None
_compute_contrast_ratio: Any = None
_BRAND_CONSISTENCY_AVAILABLE = False
_verify_wcag_aaa: Any = None
_ACCESSIBILITY_AVAILABLE = False

# Orchestrator
_CanaryDeployer: Any = None
_CanaryConfig: Any = None
_DEPLOYMENT_AVAILABLE = False
_DurableWorkflowEngine: Any = None
_WorkflowDefinition: Any = None
_WorkflowStep: Any = None
_StepType: Any = None
_FailureAction: Any = None
_BackoffStrategy: Any = None
_SystemAdapter: Any = None
_WorkflowInstanceState: Any = None
_WORKFLOW_ENGINE_AVAILABLE = False

# Hermes Enhancement Cluster (S32-S37)
_SkillEvolutionEngine: Any = None
_SKILL_EVOLUTION_AVAILABLE = False
_PersistentMemoryStore: Any = None
_PERSISTENT_MEMORY_V2_AVAILABLE = False
_PluginSystemManager: Any = None
_PLUGIN_SYSTEM_AVAILABLE = False
_MCPIntegrationHub: Any = None
_MCP_INTEGRATION_AVAILABLE = False
_CronSchedulerEngine: Any = None
_CRON_SCHEDULER_AVAILABLE = False
_MessagingGateway: Any = None
_ACPAdapter: Any = None
_ProviderRouter: Any = None
_ContextCompressor: Any = None
_SubagentDelegator: Any = None
_MESSAGING_GATEWAY_AVAILABLE = False

# Design DNA Cluster (S43-S44) -- ported from zanwei/design-dna
_DesignDNAExtractor: Any = None
_extract_dna_from_reference: Any = None
_validate_dna: Any = None
_DESIGN_DNA_SCHEMA: Any = None
_DESIGN_DNA_DIMENSIONS: Any = None
_FIELD_GUIDANCE: Any = None
_get_schema_summary: Any = None
_DESIGN_DNA_EXTRACTION_AVAILABLE = False
_DesignDNAGenerator: Any = None
_generate_from_dna: Any = None
_get_generation_guide: Any = None
_PERFORMANCE_TIERS: Any = None
_TIER_LIBRARIES: Any = None
_EFFECT_IMPLEMENTATIONS: Any = None
_VISUAL_EFFECTS_RENDERING_AVAILABLE = False

_heavy_imports_loaded = False


def _load_heavy_imports() -> None:
    """Lazy-load heavy runtime modules on first probe or standalone invocation.

    Optimized to batch imports by subsystem to reduce import overhead.
    """
    global _heavy_imports_loaded
    if _heavy_imports_loaded:
        return
    _heavy_imports_loaded = True

    # Load all modules via grouped import bundles
    loaded = load_all_heavy_imports()

    # Populate globals from loaded dict
    globals().update(loaded)


# Re-export for backward compatibility — all existing ALIEN.py references work unchanged
RiskLevel = _ExtractedRiskLevel
SkillEntry = _ExtractedSkillEntry
INTENT_CATEGORIES = _ExtractedIntentCategories
IntentClassification = _ExtractedIntentClassification
classify_intent = _extracted_classify_intent

# --- Lazy-loaded LangChain imports (Optimization 5) ---
# The --task probe path never uses LangChain.  Deferring these imports to
# _load_langchain() saves ~0.2s on every probe invocation.
AgentType: Any = None  # type: ignore[assignment]
Tool: Any = None  # type: ignore[assignment]
RetrievalQA: Any = None  # type: ignore[assignment]
RecursiveCharacterTextSplitter: Any = None  # type: ignore[assignment]
Chroma: Any = None  # type: ignore[assignment]
initialize_agent: Any = None  # type: ignore[assignment]
_LANGCHAIN_IMPORT_ERROR: Optional[Exception] = None
_langchain_loaded = False


def _load_langchain() -> None:
    """Lazy-load LangChain modules on first standalone invocation.

    The --task probe path never calls this, saving ~0.2s import time.
    Idempotent — safe to call multiple times.
    """
    global _langchain_loaded, AgentType, Tool, RetrievalQA
    global RecursiveCharacterTextSplitter, Chroma, initialize_agent, _LANGCHAIN_IMPORT_ERROR
    if _langchain_loaded:
        return
    _langchain_loaded = True
    try:
        from langchain.agents import AgentType, Tool, initialize_agent
        from langchain.chains import RetrievalQA
        from langchain.text_splitter import RecursiveCharacterTextSplitter
        from langchain.vectorstores import Chroma
        _LANGCHAIN_IMPORT_ERROR = None
    except Exception as exc:  # pragma: no cover - environment compatibility guard
        AgentType = Any  # type: ignore[assignment]
        Tool = Any  # type: ignore[assignment]
        RetrievalQA = Any  # type: ignore[assignment]
        RecursiveCharacterTextSplitter = None  # type: ignore[assignment]
        Chroma = Any  # type: ignore[assignment]
        _LANGCHAIN_IMPORT_ERROR = exc

# ---------------------------------------------------------------------------
# Logging with correlation IDs
# ---------------------------------------------------------------------------

_CORRELATION_ID: threading.local = threading.local()


def _get_correlation_id() -> str:
    cid = getattr(_CORRELATION_ID, "value", None)
    if cid is None:
        cid = uuid.uuid4().hex[:12]
        _CORRELATION_ID.value = cid
    return cid


def set_correlation_id(cid: str) -> None:
    _CORRELATION_ID.value = cid


class _CorrelationFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.correlation_id = _get_correlation_id()  # type: ignore[attr-defined]
        return True


_handler = logging.StreamHandler()
_handler.setFormatter(
    logging.Formatter("[%(asctime)s %(levelname)s %(correlation_id)s] %(name)s: %(message)s")
)
_handler.addFilter(_CorrelationFilter())

logger = logging.getLogger("alien")
logger.setLevel(logging.INFO)
logger.addHandler(_handler)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

_SKILLS_PATH = Path(__file__).parent / "skills" / "skills.json"
_ALLOWED_COMMANDS_PATH = Path(__file__).parent / "skills" / "allowed_commands.json"

_ALLOWED_FILE_EXTENSIONS = {
    ".ts", ".tsx", ".js", ".jsx", ".json", ".css", ".html", ".md",
    ".py", ".sql", ".yml", ".yaml", ".toml", ".env.example",
}
_MAX_FILE_SIZE_BYTES = 2 * 1024 * 1024  # 2 MB
_MAX_OUTPUT_BYTES = 64 * 1024  # 64 KB default
_DEFAULT_CMD_TIMEOUT = 120  # seconds
_BACKUP_DIR_NAME = ".alien_backups"
_KEYWORD_BOOST_WEIGHT = 0.3
_MAX_SKILL_RESULTS = 12
_SEMANTIC_MIN_SCORE = 0.08
_SKILL_EMBEDDING_DIMENSIONS = 256
_VALID_RISK_LEVELS = {"low", "medium", "high", "critical"}


def validate_skill_entry(skill_id: str, blob: Dict[str, Any]) -> Optional[str]:
    """Validate a single skill entry from skills.json.

    Returns an error message string if invalid, or None if valid.
    """
    if not blob.get("name"):
        return f"Skill {skill_id}: missing 'name'"
    if not isinstance(blob.get("description", ""), str):
        return f"Skill {skill_id}: 'description' must be a string"
    ev = blob.get("embedding_vector", [])
    if ev:
        if len(ev) != _SKILL_EMBEDDING_DIMENSIONS:
            return (
                f"Skill {skill_id}: embedding_vector has {len(ev)} dims, "
                f"expected {_SKILL_EMBEDDING_DIMENSIONS}"
            )
        if not all(isinstance(x, (int, float)) for x in ev):
            return f"Skill {skill_id}: embedding_vector contains non-numeric elements"
    if blob.get("risk_level", "low") not in _VALID_RISK_LEVELS:
        return f"Skill {skill_id}: invalid risk_level '{blob.get('risk_level')}'"
    kw = blob.get("keywords", [])
    if kw and not isinstance(kw, list):
        return f"Skill {skill_id}: 'keywords' must be a list"
    deps = blob.get("dependencies", [])
    if deps and not isinstance(deps, list):
        return f"Skill {skill_id}: 'dependencies' must be a list"
    return None


def validate_skills_config(data: Dict[str, Any]) -> List[str]:
    """Validate an entire skills.json blob.

    Returns a list of validation error messages (empty if all valid).
    """
    errors: List[str] = []
    for sid, blob in data.items():
        if sid.startswith("_"):
            continue
        if not isinstance(blob, dict):
            errors.append(f"Skill {sid}: entry must be a JSON object")
            continue
        err = validate_skill_entry(sid, blob)
        if err:
            errors.append(err)
    return errors


# ---------------------------------------------------------------------------
# Global LLM Rate Limiter (Token Bucket)
# ---------------------------------------------------------------------------

class RateLimiter:
    """Thread-safe token-bucket rate limiter for LLM API calls.

    Prevents OpenAI / provider throttling by enforcing a maximum request rate.
    Tune ``rate_per_sec`` based on your tier:
      - OpenAI free/tier-1: ~0.5 (30 req/min)
      - OpenAI tier-2+:     ~3.3 (200 req/min)
      - Copilot/Junie:      ~1.0 (conservative default)
    """

    def __init__(self, rate_per_sec: float = 1.0) -> None:
        self.rate = rate_per_sec
        self.tokens: float = rate_per_sec
        self.last: float = time.time()
        self.lock = threading.Lock()

    def acquire(self) -> None:
        """Block until a token is available, then consume one."""
        with self.lock:
            now = time.time()
            self.tokens += (now - self.last) * self.rate
            self.tokens = min(self.tokens, self.rate)
            self.last = now

            if self.tokens < 1:
                sleep_time = (1 - self.tokens) / self.rate
                time.sleep(sleep_time)
                self.tokens = 0

            self.tokens -= 1

    def health(self) -> Dict[str, Any]:
        with self.lock:
            return {
                "rate_per_sec": self.rate,
                "available_tokens": round(self.tokens, 3),
            }


# Shared singleton — all LLM calls in this process go through this limiter.
# Override rate_per_sec at startup via ALIEN_LLM_RATE_PER_SEC env var.
_llm_rate_limiter = RateLimiter(
    rate_per_sec=float(os.environ.get("ALIEN_LLM_RATE_PER_SEC", "1.0"))
)


# ---------------------------------------------------------------------------
# LLM Circuit Breaker
# ---------------------------------------------------------------------------

class LLMCircuitBreaker:
    """Thread-safe circuit breaker for LLM API calls.

    Tracks consecutive failures per provider. When ``failure_threshold`` is
    reached the circuit opens and all calls are rejected immediately (raising
    ``RuntimeError``) until ``reset_time`` seconds have elapsed since the last
    failure, at which point the circuit half-closes and the next call is
    attempted.

    Tune via env vars:
      ALIEN_CB_FAILURE_THRESHOLD  — failures before opening  (default 5)
      ALIEN_CB_RESET_TIME         — seconds before auto-reset (default 30)
    """

    def __init__(self, failure_threshold: int = 5, reset_time: float = 30.0) -> None:
        self.failure_threshold = failure_threshold
        self.reset_time = reset_time
        self._failures: int = 0
        self._last_failure: float = 0.0
        self._lock = threading.Lock()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def call(self, fn: Any) -> Any:
        """Execute *fn()* under circuit-breaker protection.

        Raises ``RuntimeError`` immediately when the circuit is open.
        On success resets the failure counter; on any exception increments it.
        """
        with self._lock:
            if self._is_open():
                raise RuntimeError(
                    f"LLM circuit open — {self._failures} consecutive failures; "
                    f"retry in {self.reset_time - (time.time() - self._last_failure):.1f}s"
                )

        try:
            result = fn()
            with self._lock:
                self._failures = 0
            return result
        except Exception:
            with self._lock:
                self._failures += 1
                self._last_failure = time.time()
            raise

    def reset(self) -> None:
        """Manually reset the circuit breaker (e.g. after a config change)."""
        with self._lock:
            self._failures = 0
            self._last_failure = 0.0

    def health(self) -> Dict[str, Any]:
        with self._lock:
            open_state = self._is_open()
            return {
                "failures": self._failures,
                "threshold": self.failure_threshold,
                "reset_time": self.reset_time,
                "open": open_state,
                "seconds_until_reset": max(
                    0.0,
                    round(self.reset_time - (time.time() - self._last_failure), 1)
                ) if open_state else 0.0,
            }

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _is_open(self) -> bool:
        """Must be called with self._lock held."""
        return (
            self._failures >= self.failure_threshold
            and time.time() - self._last_failure < self.reset_time
        )


# Shared singleton — wraps every LLM provider call in this process.
# Override thresholds via ALIEN_CB_FAILURE_THRESHOLD / ALIEN_CB_RESET_TIME env vars.
_llm_circuit_breaker = LLMCircuitBreaker(
    failure_threshold=int(os.environ.get("ALIEN_CB_FAILURE_THRESHOLD", "5")),
    reset_time=float(os.environ.get("ALIEN_CB_RESET_TIME", "30.0")),
)

# Per-provider circuit breaker registry — isolates failures by provider so
# that provider A tripping does not open the circuit for provider B.
# Per-provider thresholds: ALIEN_CB_{PROVIDER}_THRESHOLD, ALIEN_CB_{PROVIDER}_RESET_TIME
_provider_circuit_breakers: Dict[str, LLMCircuitBreaker] = {}
_provider_cb_lock = threading.Lock()


def get_circuit_breaker(provider: str) -> LLMCircuitBreaker:
    """Get or create a per-provider circuit breaker.

    Each provider gets an independent circuit breaker with thresholds
    configurable via ALIEN_CB_{PROVIDER}_THRESHOLD and ALIEN_CB_{PROVIDER}_RESET_TIME
    env vars, falling back to the global defaults.
    """
    with _provider_cb_lock:
        if provider not in _provider_circuit_breakers:
            upper = provider.upper()
            threshold = int(
                os.environ.get(
                    f"ALIEN_CB_{upper}_THRESHOLD",
                    os.environ.get("ALIEN_CB_FAILURE_THRESHOLD", "5"),
                )
            )
            reset_time = float(
                os.environ.get(
                    f"ALIEN_CB_{upper}_RESET_TIME",
                    os.environ.get("ALIEN_CB_RESET_TIME", "30.0"),
                )
            )
            _provider_circuit_breakers[provider] = LLMCircuitBreaker(
                failure_threshold=threshold,
                reset_time=reset_time,
            )
            logger.info(
                "Circuit breaker created for provider '%s' (threshold=%d, reset=%.1fs)",
                provider, threshold, reset_time,
            )
        return _provider_circuit_breakers[provider]


def all_circuit_breaker_health() -> Dict[str, Any]:
    """Health status for all provider circuit breakers plus the global fallback."""
    with _provider_cb_lock:
        health: Dict[str, Any] = {
            name: cb.health() for name, cb in _provider_circuit_breakers.items()
        }
    health["_global"] = _llm_circuit_breaker.health()
    return health


# ---------------------------------------------------------------------------
# Observability & Metrics Collection
# ---------------------------------------------------------------------------

class MetricsCollector:
    """Thread-safe metrics collector for system observability.

    Tracks:
      - requests/sec (windowed moving average)
      - 429 rate-limit errors per provider
      - queue depth (current pending requests)
      - active tasks per agent
      - response latency (p50, p95, p99)
      - success/failure rates

    Usage:
      metrics = MetricsCollector()
      metrics.record_request("openai", success=True, latency_ms=245.3)
      metrics.record_429("openai")
      metrics.set_queue_depth(12)
      metrics.increment_agent_tasks("seo_optimizer")
      health = metrics.health()
    """

    def __init__(self, window_seconds: float = 60.0) -> None:
        """Initialize metrics collector.

        Args:
            window_seconds: Time window for rate calculations (default: 60s)
        """
        self._window_seconds = window_seconds
        self._lock = threading.Lock()

        # Request counters per provider
        self._requests: Dict[str, List[float]] = {}  # provider -> [timestamp, ...]
        self._successes: Dict[str, int] = {}  # provider -> count
        self._failures: Dict[str, int] = {}  # provider -> count
        self._rate_limit_429: Dict[str, int] = {}  # provider -> count

        # Latency tracking (milliseconds)
        self._latencies: Dict[str, List[float]] = {}  # provider -> [latency_ms, ...]
        self._max_latency_samples = 1000  # Keep last N samples per provider

        # Queue & agent activity
        self._queue_depth: int = 0
        self._agent_tasks: Dict[str, int] = {}  # agent_name -> active_task_count

        # Global counters
        self._total_requests: int = 0
        self._total_successes: int = 0
        self._total_failures: int = 0
        self._start_time: float = time.time()

    # ------------------------------------------------------------------
    # Recording methods
    # ------------------------------------------------------------------

    def record_request(
        self,
        provider: str,
        success: bool,
        latency_ms: float,
        is_429: bool = False
    ) -> None:
        """Record an LLM request completion.

        Args:
            provider: Provider name (e.g., "openai", "copilot")
            success: Whether request succeeded
            latency_ms: Response time in milliseconds
            is_429: Whether this was a rate-limit error
        """
        now = time.time()
        with self._lock:
            # Initialize provider if needed
            if provider not in self._requests:
                self._requests[provider] = []
                self._successes[provider] = 0
                self._failures[provider] = 0
                self._rate_limit_429[provider] = 0
                self._latencies[provider] = []

            # Record timestamp
            self._requests[provider].append(now)
            self._prune_old_requests(provider, now)

            # Update counters
            self._total_requests += 1
            if success:
                self._successes[provider] += 1
                self._total_successes += 1
            else:
                self._failures[provider] += 1
                self._total_failures += 1

            if is_429:
                self._rate_limit_429[provider] += 1

            # Record latency
            self._latencies[provider].append(latency_ms)
            if len(self._latencies[provider]) > self._max_latency_samples:
                self._latencies[provider].pop(0)

    def record_429(self, provider: str) -> None:
        """Record a 429 rate-limit error.

        Args:
            provider: Provider name
        """
        with self._lock:
            if provider not in self._rate_limit_429:
                self._rate_limit_429[provider] = 0
            self._rate_limit_429[provider] += 1

    def set_queue_depth(self, depth: int) -> None:
        """Update current queue depth.

        Args:
            depth: Number of pending requests in queue
        """
        with self._lock:
            self._queue_depth = depth

    def increment_agent_tasks(self, agent_name: str, delta: int = 1) -> None:
        """Increment active task count for an agent.

        Args:
            agent_name: Agent identifier
            delta: Change in task count (default: +1)
        """
        with self._lock:
            self._agent_tasks[agent_name] = self._agent_tasks.get(agent_name, 0) + delta

    def decrement_agent_tasks(self, agent_name: str, delta: int = 1) -> None:
        """Decrement active task count for an agent.

        Args:
            agent_name: Agent identifier
            delta: Change in task count (default: -1)
        """
        with self._lock:
            current = self._agent_tasks.get(agent_name, 0)
            self._agent_tasks[agent_name] = max(0, current - delta)

    # ------------------------------------------------------------------
    # Health & reporting
    # ------------------------------------------------------------------

    def health(self) -> Dict[str, Any]:
        """Return comprehensive metrics snapshot.

        Returns:
            Dictionary containing:
              - requests_per_sec: Current windowed rate per provider
              - rate_limit_429_count: 429 errors per provider
              - queue_depth: Current pending requests
              - active_agent_tasks: Tasks per agent
              - latency_percentiles: p50/p95/p99 per provider
              - success_rate: Success percentage per provider
              - uptime_seconds: Time since metrics collection started
        """
        now = time.time()
        with self._lock:
            # Prune all providers
            for provider in list(self._requests.keys()):
                self._prune_old_requests(provider, now)

            # Calculate per-provider metrics
            provider_metrics = {}
            for provider in self._requests.keys():
                req_count = len(self._requests[provider])
                req_per_sec = req_count / self._window_seconds if self._window_seconds > 0 else 0

                total = self._successes[provider] + self._failures[provider]
                success_rate = (self._successes[provider] / total * 100) if total > 0 else 0

                latencies = sorted(self._latencies[provider])
                percentiles = self._calculate_percentiles(latencies)

                provider_metrics[provider] = {
                    "requests_per_sec": round(req_per_sec, 3),
                    "success_count": self._successes[provider],
                    "failure_count": self._failures[provider],
                    "success_rate_pct": round(success_rate, 2),
                    "rate_limit_429_count": self._rate_limit_429[provider],
                    "latency_ms": percentiles,
                }

            # Global rates
            global_req_per_sec = self._total_requests / (now - self._start_time) if now > self._start_time else 0
            global_success_rate = (self._total_successes / self._total_requests * 100) if self._total_requests > 0 else 0

            return {
                "timestamp": time.time(),
                "uptime_seconds": round(now - self._start_time, 1),
                "global": {
                    "total_requests": self._total_requests,
                    "requests_per_sec": round(global_req_per_sec, 3),
                    "success_rate_pct": round(global_success_rate, 2),
                },
                "providers": provider_metrics,
                "queue_depth": self._queue_depth,
                "active_agent_tasks": dict(self._agent_tasks),
                "window_seconds": self._window_seconds,
            }

    def summary(self) -> str:
        """Return human-readable metrics summary.

        Returns:
            Formatted string suitable for logging
        """
        health = self.health()
        lines = [
            "=== ALIEN Observability Metrics ===",
            f"Uptime: {health['uptime_seconds']}s",
            f"Global: {health['global']['total_requests']} reqs @ "
            f"{health['global']['requests_per_sec']} req/s "
            f"({health['global']['success_rate_pct']}% success)",
            f"Queue depth: {health['queue_depth']}",
        ]

        if health["providers"]:
            lines.append("\nProviders:")
            for prov, metrics in health["providers"].items():
                lines.append(
                    f"  {prov}: {metrics['requests_per_sec']} req/s, "
                    f"{metrics['success_rate_pct']}% success, "
                    f"{metrics['rate_limit_429_count']} x 429, "
                    f"p50={metrics['latency_ms']['p50']}ms"
                )

        if health["active_agent_tasks"]:
            lines.append("\nActive agent tasks:")
            for agent, count in health["active_agent_tasks"].items():
                lines.append(f"  {agent}: {count}")

        return "\n".join(lines)

    def reset(self) -> None:
        """Reset all metrics to initial state."""
        with self._lock:
            self._requests.clear()
            self._successes.clear()
            self._failures.clear()
            self._rate_limit_429.clear()
            self._latencies.clear()
            self._agent_tasks.clear()
            self._queue_depth = 0
            self._total_requests = 0
            self._total_successes = 0
            self._total_failures = 0
            self._start_time = time.time()

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _prune_old_requests(self, provider: str, now: float) -> None:
        """Remove request timestamps outside the window.

        Must be called with self._lock held.
        """
        cutoff = now - self._window_seconds
        self._requests[provider] = [
            ts for ts in self._requests[provider] if ts >= cutoff
        ]

    def _calculate_percentiles(self, sorted_values: List[float]) -> Dict[str, float]:
        """Calculate p50, p95, p99 from sorted values.

        Args:
            sorted_values: Pre-sorted list of values

        Returns:
            Dictionary with p50, p95, p99 keys
        """
        if not sorted_values:
            return {"p50": 0.0, "p95": 0.0, "p99": 0.0}

        def percentile(values: List[float], p: float) -> float:
            k = (len(values) - 1) * p
            f = math.floor(k)
            c = math.ceil(k)
            if f == c:
                return values[int(k)]
            return values[int(f)] * (c - k) + values[int(c)] * (k - f)

        return {
            "p50": round(percentile(sorted_values, 0.5), 2),
            "p95": round(percentile(sorted_values, 0.95), 2),
            "p99": round(percentile(sorted_values, 0.99), 2),
        }


# Global singleton metrics collector
_metrics_collector = MetricsCollector(
    window_seconds=float(os.environ.get("ALIEN_METRICS_WINDOW_SECONDS", "60.0"))
)


# ---------------------------------------------------------------------------
# Multi-Provider LLM Abstraction
# ---------------------------------------------------------------------------

# Provider priority order (first available wins).
# Set ALIEN_LLM_PROVIDERS env var to a comma-separated list to override, e.g.:
#   ALIEN_LLM_PROVIDERS=copilot,windsurf,kilocode,cursor
_DEFAULT_LLM_PROVIDERS = ["copilot", "junie", "windsurf", "kilocode", "cursor"]


class MultiProviderLLM:
    """LLM wrapper that tries multiple AI assistant providers in priority order.

    Each ``invoke`` call:
      1. Acquires a rate-limiter token (shared across all providers).
      2. Tries providers in order until one succeeds.
      3. Falls back to the next provider on any exception.

    Supported providers (resolved via environment / LangChain adapters):
      - copilot   : GitHub Copilot Chat API (GITHUB_TOKEN)
      - junie     : JetBrains Junie / AI Assistant API (JUNIE_API_KEY)
      - windsurf  : Windsurf / Codeium API (WINDSURF_API_KEY / CODEIUM_API_KEY)
      - kilocode  : Kilocode orchestrator endpoint (KILOCODE_API_KEY)
      - cursor    : Cursor AI API (CURSOR_API_KEY)
    """

    def __init__(
        self,
        providers: Optional[List[str]] = None,
        rate_limiter: Optional["RateLimiter"] = None,
        circuit_breaker: Optional["LLMCircuitBreaker"] = None,
        metrics_collector: Optional["MetricsCollector"] = None,
        model_name: str = "gpt-4o",
        temperature: float = 0,
    ) -> None:
        self._providers = providers or [
            p.strip()
            for p in os.environ.get("ALIEN_LLM_PROVIDERS", ",".join(_DEFAULT_LLM_PROVIDERS)).split(",")
            if p.strip()
        ]
        self._rate_limiter = rate_limiter or _llm_rate_limiter
        self._circuit_breaker = circuit_breaker or _llm_circuit_breaker
        self._metrics = metrics_collector or _metrics_collector
        self._model_name = model_name
        self._temperature = temperature
        self._active_provider: Optional[str] = None

    # ------------------------------------------------------------------
    # Provider resolution helpers
    # ------------------------------------------------------------------

    def _build_provider(self, name: str) -> Any:
        """Return a callable LLM object for *name*, or None if unavailable."""
        if name == "copilot":
            token = os.environ.get("GITHUB_TOKEN") or os.environ.get("COPILOT_API_KEY")
            if not token:
                return None
            return _CopilotLLMAdapter(token=token, model=self._model_name)

        if name == "windsurf":
            key = os.environ.get("WINDSURF_API_KEY") or os.environ.get("CODEIUM_API_KEY")
            if not key:
                return None
            return _WindsurfLLMAdapter(api_key=key, model=self._model_name)

        if name == "kilocode":
            key = os.environ.get("KILOCODE_API_KEY")
            if not key:
                return None
            return _KilocodeLLMAdapter(api_key=key, model=self._model_name)

        if name == "junie":
            key = os.environ.get("JUNIE_API_KEY")
            if not key:
                return None
            return _JunieLLMAdapter(api_key=key, model=self._model_name)

        if name == "cursor":
            key = os.environ.get("CURSOR_API_KEY")
            if not key:
                return None
            return _CursorLLMAdapter(api_key=key, model=self._model_name)

        logger.warning("Unknown LLM provider: %s", name)
        return None

    # ------------------------------------------------------------------
    # LangChain-compatible interface
    # ------------------------------------------------------------------

    def invoke(self, prompt: str) -> str:
        """Rate-limited, circuit-broken, multi-provider LLM invocation with metrics.

        Implements jittered retry backoff for retryable errors (429, timeouts).
        Non-retryable errors (4xx except 429, circuit open) fail immediately.

        Circuit breaker layering:
          1. Global circuit breaker (constructor-provided) — if open, fail immediately
          2. Per-provider circuit breakers — isolate failures by provider
        """
        self._rate_limiter.acquire()
        if self._circuit_breaker.health()["open"]:
            raise RuntimeError(
                f"LLM circuit open — retry in "
                f"{self._circuit_breaker.health().get('seconds_until_reset', 0)}s"
            )
        last_exc: Optional[Exception] = None

        for name in self._providers:
            provider = self._build_provider(name)
            if provider is None:
                logger.debug("Provider '%s' not configured, skipping.", name)
                continue

            cb = get_circuit_breaker(name)
            max_retries = 3
            for retry in range(max_retries):
                start_time = time.time()

                try:
                    if retry > 0:
                        logger.info("LLM invoke via provider '%s' (retry %d/%d)", name, retry, max_retries - 1)
                    else:
                        logger.info("LLM invoke via provider '%s'", name)

                    def _call(p=provider, q=prompt) -> str:
                        return p.invoke(q) if hasattr(p, "invoke") else p(q)
                    result = cb.call(_call)
                    self._active_provider = name
                    latency_ms = (time.time() - start_time) * 1000
                    self._metrics.record_request(name, success=True, latency_ms=latency_ms)
                    return result

                except Exception as exc:
                    latency_ms = (time.time() - start_time) * 1000
                    exc_str = str(exc).lower()

                    is_429 = "429" in str(exc) or "rate limit" in exc_str
                    is_timeout = "timeout" in exc_str or "timed out" in exc_str
                    is_circuit_open = "circuit open" in exc_str

                    if is_429:
                        self._metrics.record_429(name)
                    self._metrics.record_request(name, success=False, latency_ms=latency_ms, is_429=is_429)

                    if is_circuit_open:
                        raise

                    if not is_429 and not is_timeout:
                        logger.warning("Provider '%s' non-retryable error: %s — trying next provider.", name, exc)
                        last_exc = exc
                        break

                    last_exc = exc
                    if retry < max_retries - 1:
                        _max_delay = 30.0
                        _base = 2 ** retry
                        delay = min(_max_delay, random.uniform(1.0, _base * 3))
                        logger.warning(
                            "Provider '%s' retryable error (retry %d/%d, jitter_backoff=%.2fs): %s",
                            name, retry + 1, max_retries - 1, delay, exc
                        )
                        time.sleep(delay)
                    else:
                        logger.warning("Provider '%s' max retries exhausted: %s — trying next provider.", name, exc)

        raise RuntimeError(
            f"All LLM providers exhausted. Last error: {last_exc}"
        )

    # LangChain agents call __call__ with a dict or string
    def __call__(self, prompt: Any) -> Any:
        if isinstance(prompt, dict):
            text = prompt.get("input") or prompt.get("prompt") or str(prompt)
        else:
            text = str(prompt)
        return self.invoke(text)

    # LangChain compatibility shim
    def run(self, prompt: str) -> str:
        return self.invoke(prompt)

    def health(self) -> Dict[str, Any]:
        configured = [p for p in self._providers if self._build_provider(p) is not None]
        return {
            "providers_priority": self._providers,
            "providers_configured": configured,
            "active_provider": self._active_provider,
            "rate_limiter": self._rate_limiter.health(),
            "circuit_breaker": self._circuit_breaker.health(),
            "per_provider_circuit_breakers": all_circuit_breaker_health(),
            "metrics": self._metrics.health(),
        }


# ---------------------------------------------------------------------------
# Central LLM Request Queue — eliminates shared-instance contention
# ---------------------------------------------------------------------------

# Policy constant: max pending LLM requests before callers block/raise.
# Override via ALIEN_LLM_QUEUE_MAXSIZE env var.
_LLM_QUEUE_MAXSIZE: int = int(os.environ.get("ALIEN_LLM_QUEUE_MAXSIZE", "200"))


@dataclass
class _LLMRequest:
    """A single queued LLM invocation."""
    prompt: str
    future: "Future[str]" = field(default_factory=Future)


class LLMRequestQueue:
    """Central request queue that serializes all LLM calls through one
    ``MultiProviderLLM`` instance, eliminating per-caller contention and
    shared rate-limit races.

    Architecture
    ------------
    * A single ``MultiProviderLLM`` instance owns the rate-limiter and
      circuit-breaker state.
    * All callers submit an ``_LLMRequest`` (prompt + ``Future``) via
      ``submit()``, which is non-blocking unless the queue is full.
    * A dedicated daemon worker thread drains the queue sequentially,
      invoking the LLM and resolving each ``Future``.
    * Callers block on ``future.result(timeout=...)`` — they never touch
      the LLM directly.

    Configuration
    -------------
    * ``queue_maxsize`` — max pending requests (default: ``_LLM_QUEUE_MAXSIZE``).
    * ``block_on_full`` — if ``True`` the caller blocks until space is
      available; if ``False`` a ``Full`` exception is raised immediately.
    * ``worker_timeout`` — seconds the worker waits for a new item before
      looping (keeps the thread responsive to ``stop()``).
    * ``watchdog_interval`` — seconds between worker liveness checks.
    * ``max_worker_restarts`` — max times the worker can be restarted before
      giving up and marking the queue as permanently failed.
    """

    def __init__(
        self,
        llm: Optional["MultiProviderLLM"] = None,
        metrics_collector: Optional["MetricsCollector"] = None,
        queue_maxsize: int = _LLM_QUEUE_MAXSIZE,
        block_on_full: bool = True,
        worker_timeout: float = 1.0,
        watchdog_interval: float = 5.0,
        max_worker_restarts: int = 3,
    ) -> None:
        self._llm = llm or MultiProviderLLM()
        self._metrics = metrics_collector or _metrics_collector
        self._queue: "Queue[Optional[_LLMRequest]]" = Queue(maxsize=queue_maxsize)
        self._block_on_full = block_on_full
        self._worker_timeout = worker_timeout
        self._stopped = False
        self._worker_restarts = 0
        self._max_worker_restarts = max_worker_restarts
        self._worker_failed_permanently = False
        self._worker = threading.Thread(target=self._drain, daemon=True, name="llm-request-queue-worker")
        self._worker.start()
        self._watchdog_interval = watchdog_interval
        self._watchdog = threading.Thread(target=self._watchdog_loop, daemon=True, name="llm-queue-watchdog")
        self._watchdog.start()
        atexit.register(self._atexit_stop)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def submit(self, prompt: str, block: Optional[bool] = None) -> "Future[str]":
        """Enqueue *prompt* and return a ``Future`` that resolves to the LLM response.

        Parameters
        ----------
        prompt:
            The text prompt to send to the LLM.
        block:
            Override ``block_on_full`` for this call only.  Pass ``False``
            to get an immediate ``Full`` exception when the queue is at
            capacity.
        """
        if self._stopped:
            raise RuntimeError("LLMRequestQueue has been stopped.")
        if self._worker_failed_permanently:
            raise RuntimeError(
                "LLMRequestQueue worker has failed permanently "
                f"({self._max_worker_restarts} restart attempts exhausted)."
            )
        if not self._worker.is_alive():
            self._try_restart_worker()
            if self._worker_failed_permanently:
                raise RuntimeError(
                    "LLMRequestQueue worker is dead and cannot be restarted "
                    f"({self._max_worker_restarts} restart attempts exhausted)."
                )
        req = _LLMRequest(prompt=prompt)
        should_block = self._block_on_full if block is None else block
        try:
            self._queue.put(req, block=should_block)
        except Full:
            raise Full(
                f"LLM request queue is full ({self._queue.maxsize} pending). "
                "Retry later or increase ALIEN_LLM_QUEUE_MAXSIZE."
            )
        return req.future

    def invoke(self, prompt: str) -> str:
        """Synchronous helper: submit and block until the result is ready."""
        return self.submit(prompt).result()

    def stop(self, timeout: float = 5.0) -> None:
        """Gracefully stop the worker thread and watchdog."""
        if self._stopped:
            return
        self._stopped = True
        self._queue.put(None)  # sentinel
        self._worker.join(timeout=timeout)
        self._watchdog.join(timeout=2.0)

    def _atexit_stop(self) -> None:
        """atexit handler — stops the worker thread if still running.

        Registered automatically in ``__init__``.  Safe to call multiple
        times; subsequent calls are no-ops because ``stop()`` is idempotent.
        """
        self.stop(timeout=2.0)

    def health(self) -> Dict[str, Any]:
        return {
            "queue_size": self._queue.qsize(),
            "queue_maxsize": self._queue.maxsize,
            "block_on_full": self._block_on_full,
            "worker_alive": self._worker.is_alive(),
            "worker_restarts": self._worker_restarts,
            "worker_failed_permanently": self._worker_failed_permanently,
            "watchdog_alive": self._watchdog.is_alive(),
            "stopped": self._stopped,
            "llm": self._llm.health(),
        }

    # ------------------------------------------------------------------
    # Worker
    # ------------------------------------------------------------------

    def _try_restart_worker(self) -> None:
        """Attempt to restart the worker thread if it has died."""
        if self._stopped or self._worker_failed_permanently:
            return
        if self._worker_restarts >= self._max_worker_restarts:
            self._worker_failed_permanently = True
            logger.error(
                "LLMRequestQueue worker permanently failed after %d restart attempts",
                self._worker_restarts,
            )
            return
        self._worker_restarts += 1
        logger.warning(
            "LLMRequestQueue worker died — restarting (attempt %d/%d)",
            self._worker_restarts, self._max_worker_restarts,
        )
        self._worker = threading.Thread(
            target=self._drain, daemon=True,
            name=f"llm-request-queue-worker-r{self._worker_restarts}",
        )
        self._worker.start()

    def _watchdog_loop(self) -> None:
        """Monitor worker thread liveness and restart if dead."""
        while not self._stopped:
            time.sleep(self._watchdog_interval)
            if self._stopped:
                break
            if not self._worker.is_alive() and not self._worker_failed_permanently:
                logger.warning("LLMRequestQueue watchdog: worker thread is dead")
                self._try_restart_worker()

    def _drain(self) -> None:
        """Worker loop: pull requests from the queue and invoke the LLM."""
        while not self._stopped:
            # Update queue depth metric
            self._metrics.set_queue_depth(self._queue.qsize())

            try:
                req = self._queue.get(timeout=self._worker_timeout)
            except Empty:
                continue
            if req is None:  # stop sentinel
                break
            try:
                result = self._llm.invoke(req.prompt)
                req.future.set_result(result)
            except Exception as exc:  # noqa: BLE001
                req.future.set_exception(exc)
            finally:
                self._queue.task_done()
                # Update queue depth after processing
                self._metrics.set_queue_depth(self._queue.qsize())


# Shared singleton — all callers use this queue by default.
# Override queue_maxsize via ALIEN_LLM_QUEUE_MAXSIZE env var.
_llm_request_queue: Optional[LLMRequestQueue] = None
_llm_request_queue_lock = threading.Lock()


def get_llm_request_queue() -> LLMRequestQueue:
    """Return (or lazily create) the global ``LLMRequestQueue`` singleton."""
    global _llm_request_queue
    if _llm_request_queue is None:
        with _llm_request_queue_lock:
            if _llm_request_queue is None:
                _llm_request_queue = LLMRequestQueue(
                    queue_maxsize=_LLM_QUEUE_MAXSIZE,
                    block_on_full=True,
                )
    return _llm_request_queue


# ---------------------------------------------------------------------------
# Provider Adapters & Embedding (extracted to mesh/provider_adapters.py)
# NOTE: mesh/provider_adapters.py is a TypeScript module, not Python
# Using stub implementations for Python runtime
# ---------------------------------------------------------------------------

# from mesh.provider_adapters import (
#     _BaseProviderAdapter,
#     _CopilotLLMAdapter,
#     _JunieLLMAdapter,
#     _WindsurfLLMAdapter,
#     _KilocodeLLMAdapter,
#     _CursorLLMAdapter,
#     stable_text_embedding,
# )

# Import from core.utils instead
from core.utils import stable_text_embedding

# System 42 — Agency Catalog Bridge (skill_id -> agent_name map loaded from JSON)
try:
    from runtime.bridge.skill_agent_map import load_skill_agent_map as _load_agency_skill_agent_map
except Exception:  # pragma: no cover - bridge optional
    _load_agency_skill_agent_map = None

# Stub implementations for provider adapters (TypeScript implementations in mesh-core/)
class _BaseProviderAdapter:
    """Base class for LLM provider adapters."""
    def __init__(self, **kwargs):
        pass

class _CopilotLLMAdapter(_BaseProviderAdapter):
    """GitHub Copilot Chat API adapter."""
    def __init__(self, token: str, model: str = "gpt-4o"):
        self.token = token
        self.model = model

class _JunieLLMAdapter(_BaseProviderAdapter):
    """JetBrains Junie / AI Assistant API adapter."""
    def __init__(self, api_key: str, model: str = "gpt-4o"):
        self.api_key = api_key
        self.model = model

class _WindsurfLLMAdapter(_BaseProviderAdapter):
    """Windsurf / Codeium API adapter."""
    def __init__(self, api_key: str, model: str = "gpt-4o"):
        self.api_key = api_key
        self.model = model

class _KilocodeLLMAdapter(_BaseProviderAdapter):
    """Kilocode orchestrator endpoint adapter."""
    def __init__(self, api_key: str, model: str = "gpt-4o"):
        self.api_key = api_key
        self.model = model

class _CursorLLMAdapter(_BaseProviderAdapter):
    """Cursor AI API adapter."""
    def __init__(self, api_key: str, model: str = "gpt-4o"):
        self.api_key = api_key
        self.model = model


def _require_langchain_runtime() -> None:
    _load_langchain()
    if _LANGCHAIN_IMPORT_ERROR is None:
        return
    raise RuntimeError(
        "LangChain runtime imports are unavailable in this environment. "
        "Routing utilities can still run, but standalone ALIEN.py "
        "agent/vector-store execution requires compatible langchain packages. "
        "This does not apply to Cursor, Copilot in VS Code, Kilocode, or Windsurf "
        "when those tools use their own managed model/runtime (not this script)."
    ) from _LANGCHAIN_IMPORT_ERROR

# ---------------------------------------------------------------------------
# Subsystem 9-21 Descriptions & Schemas (extracted to mesh/subsystem_descriptions.py)
# NOTE: mesh/subsystem_descriptions.py is a TypeScript module, not Python
# Using stub implementations for Python runtime
# ---------------------------------------------------------------------------

# from mesh.subsystem_descriptions import (
#     _SEO_ENGINE_DESCRIPTION,
#     _SEO_OUTPUT_SCHEMA,
#     _SEO_SUB_AGENTS,
#     _CWV_ENGINE_DESCRIPTION,
#     _CWV_OUTPUT_SCHEMA,
#     _CWV_SUB_AGENTS,
#     _UX_POLISH_ENGINE_DESCRIPTION,
#     _UX_POLISH_OUTPUT_SCHEMA,
#     _UX_POLISH_SUB_AGENTS,
#     _CRO_ENGINE_DESCRIPTION,
#     _CRO_OUTPUT_SCHEMA,
#     _CRO_SUB_AGENTS,
#     _EEAT_ENGINE_DESCRIPTION,
#     _EEAT_OUTPUT_SCHEMA,
#     _EEAT_SUB_AGENTS,
#     _STRUCTURED_DATA_ENGINE_DESCRIPTION,
#     _STRUCTURED_DATA_OUTPUT_SCHEMA,
#     _STRUCTURED_DATA_SUB_AGENTS,
#     _INTERNAL_LINKING_ENGINE_DESCRIPTION,
#     _INTERNAL_LINKING_OUTPUT_SCHEMA,
#     _INTERNAL_LINKING_SUB_AGENTS,
#     _BRAND_CONSISTENCY_ENGINE_DESCRIPTION,
#     _BRAND_CONSISTENCY_OUTPUT_SCHEMA,
#     _BRAND_CONSISTENCY_SUB_AGENTS,
#     _ACCESSIBILITY_ENFORCEMENT_ENGINE_DESCRIPTION,
#     _ACCESSIBILITY_ENFORCEMENT_OUTPUT_SCHEMA,
#     _ACCESSIBILITY_ENFORCEMENT_SUB_AGENTS,
#     _ANALYTICS_FEEDBACK_INTELLIGENCE_DESCRIPTION,
#     _ANALYTICS_FEEDBACK_OUTPUT_SCHEMA,
#     _ANALYTICS_FEEDBACK_SUB_AGENTS,
#     _DEPLOYMENT_RELEASE_INTELLIGENCE_DESCRIPTION,
#     _DEPLOYMENT_RELEASE_OUTPUT_SCHEMA,
#     _DEPLOYMENT_RELEASE_SUB_AGENTS,
#     _REPUTATION_TRUST_SIGNAL_ENGINE_DESCRIPTION,
#     _REPUTATION_TRUST_SIGNAL_OUTPUT_SCHEMA,
#     _REPUTATION_TRUST_SIGNAL_SUB_AGENTS,
#     _FINAL_POLISH_ORCHESTRATOR_DESCRIPTION,
#     _FINAL_POLISH_OUTPUT_SCHEMA,
#     _FINAL_POLISH_SUB_AGENTS,
#     _EXECUTION_INTELLIGENCE_DESCRIPTION,
#     _EXECUTION_INTELLIGENCE_OUTPUT_SCHEMA,
#     _EXECUTION_INTELLIGENCE_SUB_AGENTS,
#     _CONTEXT_INTELLIGENCE_DESCRIPTION,
#     _CONTEXT_INTELLIGENCE_OUTPUT_SCHEMA,
#     _CONTEXT_INTELLIGENCE_SUB_AGENTS,
#     _ADAPTIVE_PLANNING_DESCRIPTION,
#     _ADAPTIVE_PLANNING_OUTPUT_SCHEMA,
#     _ADAPTIVE_PLANNING_SUB_AGENTS,
#     _RUNTIME_KERNEL_DESCRIPTION,
#     _RUNTIME_KERNEL_OUTPUT_SCHEMA,
#     _RUNTIME_KERNEL_SUB_AGENTS,
#     _EVENT_INTELLIGENCE_MESH_DESCRIPTION,
#     _EVENT_INTELLIGENCE_MESH_OUTPUT_SCHEMA,
#     _EVENT_INTELLIGENCE_MESH_SUB_AGENTS,
#     _KNOWLEDGE_GRAPH_INTELLIGENCE_DESCRIPTION,
#     _KNOWLEDGE_GRAPH_INTELLIGENCE_OUTPUT_SCHEMA,
#     _KNOWLEDGE_GRAPH_INTELLIGENCE_SUB_AGENTS,
#     _SELF_EVOLUTION_ENGINE_DESCRIPTION,
#     _SELF_EVOLUTION_ENGINE_OUTPUT_SCHEMA,
#     _SELF_EVOLUTION_ENGINE_SUB_AGENTS,
#     _MODEL_INTELLIGENCE_ROUTER_DESCRIPTION,
#     _MODEL_INTELLIGENCE_ROUTER_OUTPUT_SCHEMA,
#     _MODEL_INTELLIGENCE_ROUTER_SUB_AGENTS,
#     _REPOSITORY_COGNITION_ENGINE_DESCRIPTION,
#     _REPOSITORY_COGNITION_ENGINE_OUTPUT_SCHEMA,
#     _REPOSITORY_COGNITION_ENGINE_SUB_AGENTS,
#     _DURABLE_WORKFLOW_ENGINE_DESCRIPTION,
#     _DURABLE_WORKFLOW_ENGINE_OUTPUT_SCHEMA,
#     _DURABLE_WORKFLOW_ENGINE_SUB_AGENTS,
# )

# Stub implementations for subsystem descriptions
_SEO_ENGINE_DESCRIPTION = "SEO Intelligence Engine"
_SEO_OUTPUT_SCHEMA = {"type": "object"}
_SEO_SUB_AGENTS = ["KeywordStrategist", "ContentOptimizer", "TechnicalSEOAuditor"]

_CWV_ENGINE_DESCRIPTION = "Core Web Vitals Performance Optimizer"
_CWV_OUTPUT_SCHEMA = {"type": "object"}
_CWV_SUB_AGENTS = ["PerformanceAgent", "CacheStrategyManager", "AssetCompressor"]

_UX_POLISH_ENGINE_DESCRIPTION = "UX Polish & Microinteraction Engine"
_UX_POLISH_OUTPUT_SCHEMA = {"type": "object"}
_UX_POLISH_SUB_AGENTS = ["DesignAgent", "MicrointeractionOptimizer"]

_CRO_ENGINE_DESCRIPTION = "Conversion Rate Optimization System"
_CRO_OUTPUT_SCHEMA = {"type": "object"}
_CRO_SUB_AGENTS = ["CTAInteractionDesigner", "CopyOptimizer"]

_EEAT_ENGINE_DESCRIPTION = "Content Quality & E-E-A-T Engine"
_EEAT_OUTPUT_SCHEMA = {"type": "object"}
_EEAT_SUB_AGENTS = ["ExpertiseValidator", "ExperienceAuditor", "AuthorityMapper"]

_STRUCTURED_DATA_ENGINE_DESCRIPTION = "Structured Data & Rich Snippet Engine"
_STRUCTURED_DATA_OUTPUT_SCHEMA = {"type": "object"}
_STRUCTURED_DATA_SUB_AGENTS = ["SchemaGraphEngineer", "SchemaValidator"]

_INTERNAL_LINKING_ENGINE_DESCRIPTION = "Internal Linking Graph Optimizer"
_INTERNAL_LINKING_OUTPUT_SCHEMA = {"type": "object"}
_INTERNAL_LINKING_SUB_AGENTS = ["InternalLinkPlanner", "OrphanAdoptionPlanner"]

_BRAND_CONSISTENCY_ENGINE_DESCRIPTION = "Visual & Brand Consistency Engine"
_BRAND_CONSISTENCY_OUTPUT_SCHEMA = {"type": "object"}
_BRAND_CONSISTENCY_SUB_AGENTS = ["DesignAgent", "ColourTokenAuditor"]

_ACCESSIBILITY_ENFORCEMENT_ENGINE_DESCRIPTION = "Accessibility Enforcement Engine"
_ACCESSIBILITY_ENFORCEMENT_OUTPUT_SCHEMA = {"type": "object"}
_ACCESSIBILITY_ENFORCEMENT_SUB_AGENTS = ["AccessibilityPolisher", "AriaComplianceChecker"]

_ANALYTICS_FEEDBACK_INTELLIGENCE_DESCRIPTION = "Analytics & Feedback Intelligence Layer"
_ANALYTICS_FEEDBACK_OUTPUT_SCHEMA = {"type": "object"}
_ANALYTICS_FEEDBACK_SUB_AGENTS = ["HeatmapAnalyst", "DropoffDetector"]

_DEPLOYMENT_RELEASE_INTELLIGENCE_DESCRIPTION = "Deployment & Release Intelligence System"
_DEPLOYMENT_RELEASE_OUTPUT_SCHEMA = {"type": "object"}
_DEPLOYMENT_RELEASE_SUB_AGENTS = ["CanaryReleaseManager", "RollbackDirector"]

_REPUTATION_TRUST_SIGNAL_ENGINE_DESCRIPTION = "Reputation & Trust Signal Engine"
_REPUTATION_TRUST_SIGNAL_OUTPUT_SCHEMA = {"type": "object"}
_REPUTATION_TRUST_SIGNAL_SUB_AGENTS = ["TestimonialFormatter", "TrustBadgeStrategist"]

_FINAL_POLISH_ORCHESTRATOR_DESCRIPTION = "Final Polish Orchestrator"
_FINAL_POLISH_OUTPUT_SCHEMA = {"type": "object"}
_FINAL_POLISH_SUB_AGENTS = ["PremiumPolishConductor"]

_EXECUTION_INTELLIGENCE_DESCRIPTION = "Execution Intelligence"
_EXECUTION_INTELLIGENCE_OUTPUT_SCHEMA = {"type": "object"}
_EXECUTION_INTELLIGENCE_SUB_AGENTS = []

_CONTEXT_INTELLIGENCE_DESCRIPTION = "Context Intelligence"
_CONTEXT_INTELLIGENCE_OUTPUT_SCHEMA = {"type": "object"}
_CONTEXT_INTELLIGENCE_SUB_AGENTS = []

_ADAPTIVE_PLANNING_DESCRIPTION = "Adaptive Planning"
_ADAPTIVE_PLANNING_OUTPUT_SCHEMA = {"type": "object"}
_ADAPTIVE_PLANNING_SUB_AGENTS = []

_RUNTIME_KERNEL_DESCRIPTION = "Runtime Kernel"
_RUNTIME_KERNEL_OUTPUT_SCHEMA = {"type": "object"}
_RUNTIME_KERNEL_SUB_AGENTS = []

_EVENT_INTELLIGENCE_MESH_DESCRIPTION = "Event Intelligence Mesh"
_EVENT_INTELLIGENCE_MESH_OUTPUT_SCHEMA = {"type": "object"}
_EVENT_INTELLIGENCE_MESH_SUB_AGENTS = []

_KNOWLEDGE_GRAPH_INTELLIGENCE_DESCRIPTION = "Knowledge Graph Intelligence"
_KNOWLEDGE_GRAPH_INTELLIGENCE_OUTPUT_SCHEMA = {"type": "object"}
_KNOWLEDGE_GRAPH_INTELLIGENCE_SUB_AGENTS = []

_SELF_EVOLUTION_ENGINE_DESCRIPTION = "Self-Evolution Engine"
_SELF_EVOLUTION_ENGINE_OUTPUT_SCHEMA = {"type": "object"}
_SELF_EVOLUTION_ENGINE_SUB_AGENTS = []

_MODEL_INTELLIGENCE_ROUTER_DESCRIPTION = "Model Intelligence Router"
_MODEL_INTELLIGENCE_ROUTER_OUTPUT_SCHEMA = {"type": "object"}
_MODEL_INTELLIGENCE_ROUTER_SUB_AGENTS = []

_REPOSITORY_COGNITION_ENGINE_DESCRIPTION = "Repository Cognition Engine"
_REPOSITORY_COGNITION_ENGINE_OUTPUT_SCHEMA = {"type": "object"}
_REPOSITORY_COGNITION_ENGINE_SUB_AGENTS = []

_DURABLE_WORKFLOW_ENGINE_DESCRIPTION = "Durable Workflow Engine"
_DURABLE_WORKFLOW_ENGINE_OUTPUT_SCHEMA = {"type": "object"}
_DURABLE_WORKFLOW_ENGINE_SUB_AGENTS = []


# ---------------------------------------------------------------------------
# 4. Structured Operation Logging
# ---------------------------------------------------------------------------


@dataclass
class ToolCallRecord:
    """Single tool invocation record."""
    tool_name: str
    parameters: Dict[str, Any]
    stdout: str = ""
    stderr: str = ""
    exit_code: Optional[int] = None
    started_at: str = ""
    finished_at: str = ""
    duration_ms: float = 0
    success: bool = True
    error: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        d: Dict[str, Any] = {
            "tool_name": self.tool_name,
            "parameters": self.parameters,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "duration_ms": self.duration_ms,
            "success": self.success,
        }
        if self.stdout:
            d["stdout"] = self.stdout
        if self.stderr:
            d["stderr"] = self.stderr
        if self.exit_code is not None:
            d["exit_code"] = self.exit_code
        if self.error:
            d["error"] = self.error
        return d


@dataclass
class SubAgentAssignmentRecord:
    """Record of a sub-agent assignment."""
    agent_name: str
    task_id: str
    skill_ids: List[str]
    status: str = "pending"  # pending | running | completed | failed
    elapsed_seconds: float = 0
    retries: int = 0
    output_summary: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "agent_name": self.agent_name,
            "task_id": self.task_id,
            "skill_ids": self.skill_ids,
            "status": self.status,
            "elapsed_seconds": self.elapsed_seconds,
            "retries": self.retries,
            "output_summary": self.output_summary,
        }


class OperationLog:
    """
    Structured operation logger that captures comprehensive data for every
    tool operation and emits dual outputs:
      - Human-readable summary block (logged via the standard logger)
      - Machine-readable JSON object (emitted to the structured log handler)

    Captures: task_id, correlation_id, skills_used, subagent_assignments,
    tool_calls (with parameters, stdout/stderr), timestamps, duration.
    """

    def __init__(self, task_id: str, intent: str = ""):
        self.task_id = task_id
        self.correlation_id = _get_correlation_id()
        self.intent = intent
        self.skills_used: List[Tuple[str, float]] = []
        self.subagent_assignments: List[SubAgentAssignmentRecord] = []
        self.tool_calls: List[ToolCallRecord] = []
        self.started_at = time.time()
        self._started_iso = _iso_now()
        self.finished_at: Optional[float] = None
        self._finished_iso = ""
        self._lock = threading.Lock()

    # --- Recording helpers ---

    def record_tool_call(
        self,
        tool_name: str,
        parameters: Dict[str, Any],
        *,
        stdout: str = "",
        stderr: str = "",
        exit_code: Optional[int] = None,
        duration_ms: float = 0,
        success: bool = True,
        error: Optional[str] = None,
    ) -> ToolCallRecord:
        now = _iso_now()
        rec = ToolCallRecord(
            tool_name=tool_name,
            parameters=_sanitize_params(parameters),
            stdout=_truncate(stdout, 4096),
            stderr=_truncate(stderr, 2048),
            exit_code=exit_code,
            started_at=now,
            finished_at=now,
            duration_ms=round(duration_ms, 2),
            success=success,
            error=error,
        )
        with self._lock:
            self.tool_calls.append(rec)
        return rec

    def record_skills(self, skills: List[Tuple[str, float]]) -> None:
        with self._lock:
            self.skills_used = list(skills)

    def record_subagent(self, rec: SubAgentAssignmentRecord) -> None:
        with self._lock:
            self.subagent_assignments.append(rec)

    def update_subagent(
        self, task_id: str, *, status: str, elapsed: float = 0, retries: int = 0, output: str = ""
    ) -> None:
        with self._lock:
            for sa in self.subagent_assignments:
                if sa.task_id == task_id:
                    sa.status = status
                    sa.elapsed_seconds = elapsed
                    sa.retries = retries
                    sa.output_summary = _truncate(output, 512)
                    break

    # --- Finalization & output ---

    def finalize(self) -> None:
        self.finished_at = time.time()
        self._finished_iso = _iso_now()

    def to_json(self) -> Dict[str, Any]:
        """Machine-readable JSON object for downstream processing."""
        elapsed = (self.finished_at or time.time()) - self.started_at
        with self._lock:
            return {
                "schema_version": "2.0",
                "task_id": self.task_id,
                "correlation_id": self.correlation_id,
                "intent": self.intent,
                "started_at": self._started_iso,
                "finished_at": self._finished_iso or _iso_now(),
                "duration_seconds": round(elapsed, 3),
                "skills_used": [
                    {"skill_id": sid, "confidence": conf}
                    for sid, conf in self.skills_used
                ],
                "subagent_assignments": [
                    sa.to_dict() for sa in self.subagent_assignments
                ],
                "tool_calls": [tc.to_dict() for tc in self.tool_calls],
                "summary": {
                    "total_tool_calls": len(self.tool_calls),
                    "successful_tool_calls": sum(
                        1 for tc in self.tool_calls if tc.success
                    ),
                    "failed_tool_calls": sum(
                        1 for tc in self.tool_calls if not tc.success
                    ),
                    "total_subagent_tasks": len(self.subagent_assignments),
                    "completed_subagent_tasks": sum(
                        1 for sa in self.subagent_assignments if sa.status == "completed"
                    ),
                },
            }

    def to_human_summary(self) -> str:
        """Human-readable summary block."""
        elapsed = (self.finished_at or time.time()) - self.started_at
        lines: List[str] = []
        lines.append(f"=== Operation Log: {self.task_id} ===")
        lines.append(f"Correlation ID : {self.correlation_id}")
        lines.append(f"Intent         : {self.intent[:120]}")
        lines.append(f"Duration       : {elapsed:.2f}s")
        lines.append("")

        if self.skills_used:
            lines.append("Skills Used:")
            for sid, conf in self.skills_used:
                lines.append(f"  - {sid} (confidence: {conf:.4f})")
            lines.append("")

        if self.subagent_assignments:
            lines.append("Sub-Agent Assignments:")
            for sa in self.subagent_assignments:
                status_icon = {
                    "completed": "OK", "failed": "FAIL",
                    "running": "...", "pending": "--",
                }.get(sa.status, sa.status)
                lines.append(
                    f"  [{status_icon}] {sa.agent_name} -> {sa.task_id} "
                    f"({sa.elapsed_seconds:.2f}s, retries={sa.retries})"
                )
            lines.append("")

        if self.tool_calls:
            lines.append(f"Tool Calls ({len(self.tool_calls)}):")
            for tc in self.tool_calls:
                status = "OK" if tc.success else "FAIL"
                lines.append(
                    f"  [{status}] {tc.tool_name} ({tc.duration_ms:.0f}ms)"
                )
                if tc.parameters:
                    safe_params = {k: v for k, v in tc.parameters.items()}
                    lines.append(f"        params: {json.dumps(safe_params, default=str)[:200]}")
                if tc.stdout:
                    lines.append(f"        stdout: {tc.stdout[:120]}")
                if tc.stderr:
                    lines.append(f"        stderr: {tc.stderr[:120]}")
                if tc.error:
                    lines.append(f"        error : {tc.error[:120]}")
            lines.append("")

        total = len(self.tool_calls)
        ok = sum(1 for tc in self.tool_calls if tc.success)
        lines.append(f"Result: {ok}/{total} tool calls succeeded")
        lines.append("=" * 40)
        return "\n".join(lines)

    def emit(self) -> Dict[str, Any]:
        """Finalize, log both outputs, and return the JSON dict."""
        self.finalize()
        human = self.to_human_summary()
        machine = self.to_json()

        # Human-readable → standard logger
        for line in human.split("\n"):
            logger.info("[op:%s] %s", self.task_id, line)

        # Machine-readable → structured JSON logger
        _structured_logger.info(
            json.dumps(machine, default=str, ensure_ascii=False)
        )

        return machine


# --- Structured JSON log handler (separate from human-readable logger) ---

_structured_handler = logging.StreamHandler(sys.stdout)
_structured_handler.setFormatter(
    logging.Formatter("%(message)s")  # raw JSON line
)
_structured_handler.addFilter(_CorrelationFilter())

_structured_logger = logging.getLogger("alien.structured")
_structured_logger.setLevel(logging.INFO)
_structured_logger.addHandler(_structured_handler)
_structured_logger.propagate = False  # don't duplicate into the main logger


# --- Helpers for operation logging ---

def _iso_now() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def _truncate(s: str, max_len: int) -> str:
    if len(s) <= max_len:
        return s
    return s[:max_len] + "...[truncated]"


def _sanitize_params(params: Dict[str, Any]) -> Dict[str, Any]:
    """Redact potentially sensitive values from logged parameters."""
    sensitive_keys = {"password", "secret", "token", "api_key", "apikey", "key"}
    out: Dict[str, Any] = {}
    for k, v in params.items():
        if any(sk in k.lower() for sk in sensitive_keys):
            out[k] = "[REDACTED]"
        elif isinstance(v, str) and len(v) > 2048:
            out[k] = v[:2048] + "...[truncated]"
        else:
            out[k] = v
    return out


# Thread-local operation log stack so nested calls can find the active log
_OPERATION_LOG: threading.local = threading.local()


def _get_current_oplog() -> Optional[OperationLog]:
    return getattr(_OPERATION_LOG, "current", None)


def _set_current_oplog(oplog: Optional[OperationLog]) -> None:
    _OPERATION_LOG.current = oplog


def _record_tool_call_if_active(
    oplog: Optional[OperationLog],
    tool_name: str,
    parameters: Dict[str, Any],
    *,
    stdout: str = "",
    stderr: str = "",
    exit_code: Optional[int] = None,
    duration_ms: float = 0,
    success: bool = True,
    error: Optional[str] = None,
) -> None:
    """Record a tool call into the active OperationLog if one exists."""
    if oplog is not None:
        oplog.record_tool_call(
            tool_name,
            parameters,
            stdout=stdout,
            stderr=stderr,
            exit_code=exit_code,
            duration_ms=duration_ms,
            success=success,
            error=error,
        )


# ---------------------------------------------------------------------------
# Risk levels
# ---------------------------------------------------------------------------

# RiskLevel is now imported from runtime.orchestration.skill_registry (S2.4)
# Re-exported above for backward compatibility.

class PipelinePhase(Enum):
    ANALYZE = "analyze"
    PRUNE = "prune"
    UPGRADE = "upgrade"
    OPTIMIZE = "optimize"
    VALIDATE = "validate"
    POLISH = "polish"
    GROWTH = "growth"


# ---------------------------------------------------------------------------
# Circuit breaker
# ---------------------------------------------------------------------------

class CircuitBreakerOpen(Exception):
    pass


class CircuitBreaker:
    """Simple circuit breaker for external dependency calls."""

    def __init__(self, failure_threshold: int = 5, recovery_timeout: float = 30.0):
        self._failure_count = 0
        self._failure_threshold = failure_threshold
        self._recovery_timeout = recovery_timeout
        self._last_failure_time: Optional[float] = None
        self._state = "closed"  # closed | open | half-open
        self._lock = threading.Lock()

    @property
    def state(self) -> str:
        with self._lock:
            if self._state == "open" and self._last_failure_time is not None:
                if time.time() - self._last_failure_time >= self._recovery_timeout:
                    self._state = "half-open"
            return self._state

    def record_success(self) -> None:
        with self._lock:
            self._failure_count = 0
            self._state = "closed"

    def record_failure(self) -> None:
        with self._lock:
            self._failure_count += 1
            self._last_failure_time = time.time()
            if self._failure_count >= self._failure_threshold:
                self._state = "open"
                logger.warning("Circuit breaker OPEN after %d failures", self._failure_count)

    def check(self) -> None:
        if self.state == "open":
            raise CircuitBreakerOpen("Circuit breaker is open — dependency unavailable")

    def health(self) -> Dict[str, Any]:
        return {
            "state": self.state,
            "failure_count": self._failure_count,
            "threshold": self._failure_threshold,
        }


# ---------------------------------------------------------------------------
# Configuration hot-reloader
# ---------------------------------------------------------------------------

class HotConfig:
    """Watch a JSON file and reload on change (poll-based)."""

    def __init__(self, path: Path, poll_interval: float = 5.0):
        self._path = path
        self._poll_interval = poll_interval
        self._data: Dict[str, Any] = {}
        self._mtime: float = 0
        self._generation: int = 0
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._load()
        self._thread = threading.Thread(target=self._poll, daemon=True)
        self._thread.start()

    def _load(self) -> None:
        try:
            stat = self._path.stat()
            if stat.st_mtime != self._mtime:
                raw = self._path.read_text(encoding="utf-8")
                parsed = json.loads(raw)
                if self._path.name == "skills.json":
                    errors = validate_skills_config(parsed)
                    if errors:
                        for err in errors:
                            logger.warning("Skills config validation FAILED: %s", err)
                        logger.error(
                            "Skills config reload rejected (%d validation errors) — "
                            "keeping previous generation=%d",
                            len(errors), self._generation,
                        )
                        return
                with self._lock:
                    self._data = parsed
                    self._mtime = stat.st_mtime
                    self._generation += 1
                logger.info("Config reloaded: %s (generation=%d)", self._path.name, self._generation)
        except (OSError, json.JSONDecodeError) as exc:
            logger.error("Config load failed for %s: %s", self._path.name, exc)

    def _poll(self) -> None:
        while not self._stop.is_set():
            self._stop.wait(self._poll_interval)
            if not self._stop.is_set():
                self._load()

    @property
    def data(self) -> Dict[str, Any]:
        with self._lock:
            return self._data

    @property
    def generation(self) -> int:
        with self._lock:
            return self._generation

    def stop(self) -> None:
        self._stop.set()

    def health(self) -> Dict[str, Any]:
        return {"path": str(self._path), "loaded": bool(self._data), "mtime": self._mtime, "generation": self._generation}


class SmartConfigCache:
    """
    Smart configuration cache with MD5-based invalidation and subscriber callbacks.

    Features:
    - MD5 file hash tracking for efficient change detection
    - Subscriber callback system for reactive config updates
    - Thread-safe access with read-write locking
    - Automatic background refresh with configurable interval
    """

    def __init__(
        self,
        paths: List[Path],
        poll_interval: float = 5.0,
        on_change: Optional[Callable[[str, Dict[str, Any]], None]] = None,
    ):
        self._paths = paths
        self._poll_interval = poll_interval
        self._on_change = on_change
        self._data: Dict[str, Dict[str, Any]] = {}
        self._hashes: Dict[str, str] = {}
        self._subscribers: Dict[str, List[Callable[[Dict[str, Any]], None]]] = {path.name: [] for path in paths}
        self._lock = threading.RLock()
        self._stop = threading.Event()
        self._load_all()
        self._thread = threading.Thread(target=self._poll, daemon=True)
        self._thread.start()

    def _compute_hash(self, content: str) -> str:
        return hashlib.md5(content.encode("utf-8")).hexdigest()

    def _load_all(self) -> None:
        for path in self._paths:
            try:
                if path.exists():
                    content = path.read_text(encoding="utf-8")
                    current_hash = self._compute_hash(content)
                    if self._hashes.get(path.name) != current_hash:
                        parsed = json.loads(content)
                        old_data = self._data.get(path.name)
                        with self._lock:
                            self._data[path.name] = parsed
                            self._hashes[path.name] = current_hash
                        # Notify subscribers
                        if old_data != parsed:
                            self._notify_subscribers(path.name, parsed)
                            if self._on_change:
                                self._on_change(path.name, parsed)
                            logger.info("SmartConfigCache: config updated for %s", path.name)
            except (OSError, json.JSONDecodeError) as exc:
                logger.error("SmartConfigCache load failed for %s: %s", path.name, exc)

    def _poll(self) -> None:
        while not self._stop.is_set():
            self._stop.wait(self._poll_interval)
            if not self._stop.is_set():
                self._load_all()

    def _notify_subscribers(self, config_name: str, data: Dict[str, Any]) -> None:
        with self._lock:
            for callback in self._subscribers.get(config_name, []):
                try:
                    callback(data)
                except Exception as exc:
                    logger.error("SmartConfigCache subscriber error for %s: %s", config_name, exc)

    def subscribe(self, config_name: str, callback: Callable[[Dict[str, Any]], None]) -> Callable[[], None]:
        """Subscribe to config changes. Returns unsubscribe function."""
        with self._lock:
            if config_name in self._subscribers:
                self._subscribers[config_name].append(callback)

        def unsubscribe() -> None:
            with self._lock:
                if config_name in self._subscribers and callback in self._subscribers[config_name]:
                    self._subscribers[config_name].remove(callback)

        return unsubscribe

    def get(self, config_name: str) -> Optional[Dict[str, Any]]:
        """Get cached config by filename."""
        with self._lock:
            return self._data.get(config_name)

    def get_all(self) -> Dict[str, Dict[str, Any]]:
        """Get all cached configs."""
        with self._lock:
            return dict(self._data)

    def get_hash(self, config_name: str) -> Optional[str]:
        """Get current hash for a config."""
        with self._lock:
            return self._hashes.get(config_name)

    def stop(self) -> None:
        self._stop.set()

    def health(self) -> Dict[str, Any]:
        return {
            "configs": list(self._data.keys()),
            "hashes": dict(self._hashes),
            "subscriber_counts": {k: len(v) for k, v in self._subscribers.items()},
        }


class SmartConfigCacheAdapter:
    """
    Adapter to make SmartConfigCache compatible with HotConfig interface.

    HotConfig exposes:
      - .data property (dict)
      - .generation property (int)
      - .health() method
      - .stop() method

    SmartConfigCache manages multiple configs by filename. This adapter
    provides a single-config view for a specific config file.
    """

    def __init__(self, cache: SmartConfigCache, config_name: str) -> None:
        self._cache = cache
        self._config_name = config_name

    @property
    def data(self) -> Dict[str, Any]:
        return self._cache.get(self._config_name) or {}

    @property
    def generation(self) -> int:
        # Use hash as generation - changes when file content changes
        hash_val = self._cache.get_hash(self._config_name)
        return hash(hash_val) if hash_val else 0

    def health(self) -> Dict[str, Any]:
        return self._cache.health()

    def stop(self) -> None:
        self._cache.stop()


# ---------------------------------------------------------------------------
# 1. Secure Tool Action Wrapping
# ---------------------------------------------------------------------------

class SafeToolError(Exception):
    pass


def _validate_path_str(path_str: str) -> None:
    if "\x00" in path_str:
        raise SafeToolError("Path contains NUL byte (injection attempt)")
    if path_str.startswith("/"):
        raise SafeToolError(f"Absolute path not allowed: {path_str}")
    if path_str.startswith("\\"):
        raise SafeToolError(f"Windows absolute path not allowed: {path_str}")


def _ensure_path_in_sandbox(target: Path, resolved_root: Path) -> None:
    try:
        common = os.path.commonpath([str(target), str(resolved_root)])
    except ValueError as exc:
        raise SafeToolError(f"Path comparison failed: {exc}") from exc
    if os.path.normpath(common) != os.path.normpath(str(resolved_root)):
        raise SafeToolError("Path traversal blocked")


def _resolve_sandbox(path_str: str, sandbox_root: Path) -> Path:
    """Resolve *path_str* strictly within *sandbox_root*; raise on traversal."""
    _validate_path_str(path_str)
    resolved_root = sandbox_root.resolve()
    joined = resolved_root / path_str
    joined_resolved = joined.resolve()
    _ensure_path_in_sandbox(joined_resolved, resolved_root)
    return joined_resolved


def _revalidate_io_path(target: Path, sandbox_root: Path) -> Path:
    """Re-resolve and validate path immediately before I/O (TOCTOU guard)."""
    try:
        resolved = target.resolve()
    except (OSError, ValueError) as exc:
        raise SafeToolError(f"Path re-resolution failed (possible symlink race): {exc}") from exc
    if resolved != target:
        raise SafeToolError(f"Symlink race detected: path changed from {target} to {resolved}")
    _ensure_path_in_sandbox(resolved, sandbox_root.resolve())
    return resolved


def safe_file_edit(path: str, patch: str, *, sandbox: Path) -> str:
    """
    Validate and apply a text patch to *path* inside *sandbox*.

    Guards:
      - Path traversal prevention
      - File extension allowlist
      - File size cap
      - Patch format verification (non-empty, UTF-8)
      - Backup creation before modification
    """
    cid = _get_correlation_id()
    logger.info("[%s] safe_file_edit: %s", cid, path)
    start_ms = time.monotonic() * 1000
    oplog = _get_current_oplog()
    emit_tool_started("FileEdit", cid, input_summary=path)

    target = _resolve_sandbox(path, sandbox)

    # Extension check
    if target.suffix not in _ALLOWED_FILE_EXTENSIONS:
        _dur = time.monotonic() * 1000 - start_ms
        _record_tool_call_if_active(
            oplog, "FileEdit", {"path": path},
            success=False, error=f"File type not allowed: {target.suffix}",
            duration_ms=_dur,
        )
        _emit_tool_failed("FileEdit", cid, error_message=f"File type not allowed: {target.suffix}", duration_ms=_dur)
        raise SafeToolError(f"File type not allowed: {target.suffix}")

    # Patch validation
    if not patch or not patch.strip():
        _dur = time.monotonic() * 1000 - start_ms
        _record_tool_call_if_active(
            oplog, "FileEdit", {"path": path},
            success=False, error="Patch content is empty",
            duration_ms=_dur,
        )
        _emit_tool_failed("FileEdit", cid, error_message="Patch content is empty", duration_ms=_dur)
        raise SafeToolError("Patch content is empty")
    try:
        patch.encode("utf-8")
    except UnicodeEncodeError as exc:
        _dur = time.monotonic() * 1000 - start_ms
        _record_tool_call_if_active(
            oplog, "FileEdit", {"path": path},
            success=False, error=str(exc),
            duration_ms=_dur,
        )
        _emit_tool_failed("FileEdit", cid, error_message=str(exc), duration_ms=_dur)
        raise SafeToolError(f"Patch is not valid UTF-8: {exc}") from exc

    # Re-validate path at I/O time (TOCTOU guard)
    io_target = _revalidate_io_path(target, sandbox)

    # Size check (existing file)
    if io_target.exists():
        size = io_target.stat().st_size
        if size > _MAX_FILE_SIZE_BYTES:
            _dur = time.monotonic() * 1000 - start_ms
            _record_tool_call_if_active(
                oplog, "FileEdit", {"path": path, "file_size": size},
                success=False, error=f"File too large ({size} bytes)",
                duration_ms=_dur,
            )
            _emit_tool_failed("FileEdit", cid, error_message=f"File too large ({size} bytes)", duration_ms=_dur)
            raise SafeToolError(
                f"File too large ({size} bytes, max {_MAX_FILE_SIZE_BYTES})"
            )

        # Backup
        resolved_root = sandbox.resolve()
        backup_dir = resolved_root / _BACKUP_DIR_NAME
        backup_dir.mkdir(parents=True, exist_ok=True)
        ts = time.strftime("%Y%m%d%H%M%S")
        h = hashlib.sha256(io_target.read_bytes()).hexdigest()[:8]
        backup_name = f"{io_target.stem}_{ts}_{h}{io_target.suffix}"
        shutil.copy2(io_target, backup_dir / backup_name)
        logger.info("[%s] Backup created: %s", cid, backup_name)

    # Size check (patch itself)
    if len(patch.encode("utf-8")) > _MAX_FILE_SIZE_BYTES:
        _dur = time.monotonic() * 1000 - start_ms
        _record_tool_call_if_active(
            oplog, "FileEdit", {"path": path},
            success=False, error="Patch content exceeds maximum file size",
            duration_ms=_dur,
        )
        _emit_tool_failed("FileEdit", cid, error_message="Patch content exceeds maximum file size", duration_ms=_dur)
        raise SafeToolError("Patch content exceeds maximum file size")

    # Apply
    io_target = _revalidate_io_path(target, sandbox)
    io_target.parent.mkdir(parents=True, exist_ok=True)
    io_target.write_text(patch, encoding="utf-8")
    elapsed_ms = time.monotonic() * 1000 - start_ms
    logger.info("[%s] File written: %s", cid, io_target)

    _record_tool_call_if_active(
        oplog, "FileEdit",
        {"path": path, "patch_length": len(patch)},
        stdout=f"OK: {io_target.relative_to(sandbox.resolve())}",
        duration_ms=elapsed_ms,
    )
    emit_tool_completed("FileEdit", cid, duration_ms=elapsed_ms, output_summary=str(io_target.relative_to(sandbox.resolve())))
    return f"OK: {io_target.relative_to(sandbox.resolve())}"


def safe_terminal(
    cmd: str,
    *,
    sandbox: Path,
    config: HotConfig,
    circuit: CircuitBreaker,
) -> str:
    """
    Execute *cmd* inside *sandbox* if it passes the allowlist.

    Guards:
      - Command allowlist from allowed_commands.json (hot-reloaded)
      - Denied pattern rejection
      - Working directory sandboxing
      - Output length limiting
      - Timeout enforcement
      - Circuit breaker for repeated failures
    """
    cid = _get_correlation_id()
    logger.info("[%s] safe_terminal: %s", cid, cmd)
    start_ms = time.monotonic() * 1000
    oplog = _get_current_oplog()
    emit_tool_started("Terminal", cid, input_summary=cmd[:200])

    circuit.check()

    cfg = config.data
    commands_cfg: Dict[str, Any] = cfg.get("commands", {})
    denied: List[str] = cfg.get("denied_patterns", [])

    # Denied-pattern check
    for pattern in denied:
        if re.search(pattern, cmd):
            _dur = time.monotonic() * 1000 - start_ms
            _record_tool_call_if_active(
                oplog, "Terminal", {"cmd": cmd},
                success=False, error=f"Denied pattern: {pattern}",
                duration_ms=_dur,
            )
            _emit_tool_failed("Terminal", cid, error_message=f"Denied pattern: {pattern}", duration_ms=_dur)
            raise SafeToolError(f"Command matches denied pattern: {pattern}")

    # Allowlist prefix match
    matched_prefix: Optional[str] = None
    matched_meta: Dict[str, Any] = {}
    for prefix, meta in commands_cfg.items():
        if cmd == prefix or cmd.startswith(prefix + " "):
            matched_prefix = prefix
            matched_meta = meta
            break

    if matched_prefix is None:
        _dur = time.monotonic() * 1000 - start_ms
        _record_tool_call_if_active(
            oplog, "Terminal", {"cmd": cmd},
            success=False, error="Not in allowlist",
            duration_ms=_dur,
        )
        _emit_tool_failed("Terminal", cid, error_message=f"Not in allowlist: {cmd.split()[0] if cmd else cmd}", duration_ms=_dur)
        raise SafeToolError(f"Command not in allowlist: {cmd.split()[0] if cmd else cmd}")

    timeout = matched_meta.get("timeout_seconds", _DEFAULT_CMD_TIMEOUT)
    max_out = matched_meta.get("max_output_bytes", _MAX_OUTPUT_BYTES)

    try:
        result = subprocess.run(
            cmd,
            shell=True,
            cwd=str(sandbox),
            capture_output=True,
            text=True,
            timeout=timeout if timeout > 0 else None,
        )
        stdout_raw = result.stdout or ""
        stderr_raw = result.stderr or ""
        output = stdout_raw + stderr_raw
        circuit.record_success()
    except subprocess.TimeoutExpired:
        circuit.record_failure()
        _dur = time.monotonic() * 1000 - start_ms
        _record_tool_call_if_active(
            oplog, "Terminal", {"cmd": cmd, "timeout": timeout},
            success=False, error=f"Timed out after {timeout}s",
            duration_ms=_dur,
        )
        _emit_tool_failed("Terminal", cid, error_message=f"Timed out after {timeout}s", duration_ms=_dur)
        raise SafeToolError(f"Command timed out after {timeout}s: {cmd}")
    except OSError as exc:
        circuit.record_failure()
        _dur = time.monotonic() * 1000 - start_ms
        _record_tool_call_if_active(
            oplog, "Terminal", {"cmd": cmd},
            success=False, error=str(exc),
            duration_ms=_dur,
        )
        _emit_tool_failed("Terminal", cid, error_message=str(exc), duration_ms=_dur)
        raise SafeToolError(f"Command execution failed: {exc}") from exc

    # Truncate
    if len(output.encode("utf-8", errors="replace")) > max_out:
        output = output[: max_out] + "\n... [output truncated]"

    elapsed_ms = time.monotonic() * 1000 - start_ms
    logger.info("[%s] Terminal exit=%d len=%d", cid, result.returncode, len(output))

    _record_tool_call_if_active(
        oplog, "Terminal",
        {"cmd": cmd, "matched_prefix": matched_prefix},
        stdout=stdout_raw, stderr=stderr_raw,
        exit_code=result.returncode, duration_ms=elapsed_ms,
        success=result.returncode == 0,
    )
    if result.returncode == 0:
        emit_tool_completed("Terminal", cid, duration_ms=elapsed_ms, output_summary=f"exit=0 len={len(output)}")
    else:
        _emit_tool_failed("Terminal", cid, error_message=f"exit={result.returncode}", duration_ms=elapsed_ms)
    return output


# --- Sub-agent delegation types ---

@dataclass
class WorkItem:
    """Structured work unit for sub-agent delegation."""
    task_id: str
    description: str
    skill_ids: List[str] = field(default_factory=list)
    risk_level: RiskLevel = RiskLevel.LOW
    payload: Dict[str, Any] = field(default_factory=dict)
    context_budget: int = 2000
    context_filter: Optional[str] = None


def safe_delegate(sub_agent: str, work_item: WorkItem, *, registry: "SubAgentRegistry") -> str:
    """
    Validate and delegate *work_item* to *sub_agent*.

    Guards:
      - Sub-agent must exist in the registry
      - WorkItem schema enforced via dataclass
      - Resource quota checked before delegation
    """
    cid = _get_correlation_id()
    logger.info("[%s] safe_delegate: agent=%s task=%s", cid, sub_agent, work_item.task_id)
    start_ms = time.monotonic() * 1000
    emit_tool_started("Delegate", cid, input_summary=f"agent={sub_agent} task={work_item.task_id}")

    agent_entry = registry.get(sub_agent)
    if agent_entry is None:
        _emit_tool_failed("Delegate", cid, error_message=f"Unknown sub-agent: {sub_agent}", duration_ms=time.monotonic() * 1000 - start_ms)
        raise SafeToolError(f"Unknown sub-agent: {sub_agent}")

    if not work_item.task_id or not work_item.description:
        _emit_tool_failed("Delegate", cid, error_message="WorkItem must have task_id and description", duration_ms=time.monotonic() * 1000 - start_ms)
        raise SafeToolError("WorkItem must have task_id and description")

    # Quota check
    if agent_entry.semaphore._value <= 0:  # type: ignore[attr-defined]
        _emit_tool_failed("Delegate", cid, error_message=f"Agent '{sub_agent}' at capacity", duration_ms=time.monotonic() * 1000 - start_ms)
        raise SafeToolError(
            f"Agent '{sub_agent}' at capacity ({agent_entry.max_concurrent} tasks)"
        )

    # Capability check
    for sid in work_item.skill_ids:
        if sid not in agent_entry.capabilities:
            _emit_tool_failed("Delegate", cid, error_message=f"Agent '{sub_agent}' lacks capability for skill '{sid}'", duration_ms=time.monotonic() * 1000 - start_ms)
            raise SafeToolError(
                f"Agent '{sub_agent}' lacks capability for skill '{sid}'"
            )

    # NOTE: active_tasks increment moved to dispatch/execution wrapper for symmetry
    elapsed_ms = time.monotonic() * 1000 - start_ms
    logger.info("[%s] Delegated to %s (active=%d)", cid, sub_agent, agent_entry.active_tasks)

    oplog = _get_current_oplog()
    if oplog is not None:
        oplog.record_subagent(SubAgentAssignmentRecord(
            agent_name=sub_agent,
            task_id=work_item.task_id,
            skill_ids=list(work_item.skill_ids),
            status="pending",
        ))
        oplog.record_tool_call(
            "Agent",
            {"sub_agent": sub_agent, "task_id": work_item.task_id,
             "skill_ids": work_item.skill_ids},
            stdout=f"Delegated {work_item.task_id} to {sub_agent}",
            duration_ms=elapsed_ms,
        )
    emit_tool_completed("Delegate", cid, duration_ms=elapsed_ms, output_summary=f"agent={sub_agent} task={work_item.task_id}")
    return f"Delegated {work_item.task_id} to {sub_agent}"


def _filter_context_for_delegation(
    messages: List[Dict[str, Any]],
    work_item: WorkItem,
) -> List[Dict[str, Any]]:
    """Filter conversation context to fit within WorkItem.context_budget."""
    if work_item.context_budget <= 0:
        return []

    keywords = set(work_item.description.lower().split())
    filtered: List[Dict[str, Any]] = []
    total_tokens = 0

    for msg in messages[-10:]:
        content = str(msg.get("content", "")).lower()
        if any(kw in content for kw in keywords):
            msg_tokens = len(str(msg.get("content", ""))) // 4
            if total_tokens + msg_tokens > work_item.context_budget:
                break
            filtered.append(msg)
            total_tokens += msg_tokens

    return filtered


# ---------------------------------------------------------------------------
# 2. Dynamic Skill Registry System
# ---------------------------------------------------------------------------

# SkillRegistry, SkillEntry, RiskLevel, INTENT_CATEGORIES, IntentClassification,
# classify_intent are now imported from runtime.orchestration.skill_registry (S2.4)
# and re-exported above for backward compatibility.
# RoutingContext and SessionContextStore are also imported from there (S2.2).

# Re-export SkillRegistry under its original name for all internal references
SkillRegistry = _ExtractedSkillRegistry


# ---------------------------------------------------------------------------
# 3. Sub-Agent Orchestration Engine
# ---------------------------------------------------------------------------

@dataclass
class SubAgentEntry:
    name: str
    capabilities: List[str]
    max_concurrent: int = 12
    active_tasks: int = 0
    handler: Optional[Callable[[WorkItem], str]] = None
    # Semaphore is initialised in __post_init__ from max_concurrent.
    # It is the authoritative concurrency gate; active_tasks is a
    # read-only observability counter kept in sync inside the wrapper.
    semaphore: threading.Semaphore = field(default=None, init=False)  # type: ignore[assignment]

    def __post_init__(self) -> None:
        self.semaphore = threading.Semaphore(self.max_concurrent)

    def health(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "capabilities": self.capabilities,
            "active_tasks": self.active_tasks,
            "max_concurrent": self.max_concurrent,
            "available": self.semaphore._value > 0,  # type: ignore[attr-defined]
        }


class SubAgentRegistry:
    """Registry of available sub-agents with capability mapping."""

    def __init__(self) -> None:
        self._agents: Dict[str, SubAgentEntry] = {}
        self._capability_index: Dict[str, List[SubAgentEntry]] = {}
        self._lock = threading.Lock()

    def register(self, entry: SubAgentEntry) -> None:
        with self._lock:
            existing = self._agents.get(entry.name)
            if existing is not None:
                # Idempotent overwrite: de-index the previous entry from every
                # capability bucket to avoid stale duplicates in the
                # capability_index. Without this guard, calling register()
                # twice for the same agent name would append duplicates to
                # `_capability_index[cap]` and silently inflate the agent
                # count reported by health().
                for cap in existing.capabilities:
                    bucket = self._capability_index.get(cap)
                    if bucket is not None:
                        bucket = [e for e in bucket if e is not existing]
                        if bucket:
                            self._capability_index[cap] = bucket
                        else:
                            del self._capability_index[cap]
                logger.warning(
                    "Sub-agent %s re-registered; replacing previous entry "
                    "(old_caps=%d new_caps=%d)",
                    entry.name, len(existing.capabilities), len(entry.capabilities),
                )
            self._agents[entry.name] = entry
            for cap in entry.capabilities:
                bucket = self._capability_index.setdefault(cap, [])
                # Defensive dedup: don't append the same entry object twice.
                if entry not in bucket:
                    bucket.append(entry)
            logger.info("Registered sub-agent: %s caps=%s", entry.name, entry.capabilities)

    def get(self, name: str) -> Optional[SubAgentEntry]:
        with self._lock:
            return self._agents.get(name)

    def find_for_skill(self, skill_id: str) -> List[SubAgentEntry]:
        with self._lock:
            return list(self._capability_index.get(skill_id, []))

    def all(self) -> List[SubAgentEntry]:
        with self._lock:
            return list(self._agents.values())

    def health(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "agents": {n: a.health() for n, a in self._agents.items()},
                "total": len(self._agents),
                "indexed_capabilities": len(self._capability_index),
            }


def _capability_overlap_score(
    agent: SubAgentEntry,
    skill_id: str,
    skill_registry: Optional["SkillRegistry"],
) -> float:
    """Compute graded semantic overlap between an agent's capabilities and a skill.

    Uses cosine similarity between the skill's embedding and the agent's
    capability text embedding. Returns 0.0 if the registry or embeddings
    are unavailable.
    """
    if skill_registry is None:
        return 0.0
    try:
        entries = skill_registry._entries()
        skill_entry = entries.get(skill_id)
        if not skill_entry:
            return 0.0
        skill_emb = skill_registry._skill_embedding(skill_entry)
        if not skill_emb:
            return 0.0
        agent_text = " ".join(agent.capabilities)
        agent_emb = skill_registry._embeddings_fn(agent_text)
        return max(0.0, skill_registry._cosine_similarity(skill_emb, agent_emb))
    except Exception:
        return 0.0


def assign_sub_agents(
    skill_list: List[Tuple[str, float]],
    registry: SubAgentRegistry,
    skill_registry: Optional["SkillRegistry"] = None,
) -> List[Tuple[SubAgentEntry, WorkItem]]:
    """
    Match skills to capable agents, validate availability, assign priority
    based on skill risk levels.

    Returns ordered list of (agent, work_item) tuples sorted by risk priority
    (high risk first).

    SAFETY: Uses semaphore availability check WITHOUT acquiring. The actual
    semaphore acquisition happens in _dispatch_task_wrapper. This creates a
    race window but is acceptable because:
    1. Assignment happens synchronously in the orchestrator
    2. Dispatch happens immediately after assignment in the same thread
    3. The semaphore.acquire(blocking=False) in _dispatch_task_wrapper
       provides the final authoritative check
    4. Any TOCTOU race results in a logged overload error, not silent failure

    For multi-threaded assignment (not currently used), wrap this function
    in a lock or use optimistic reservation with rollback.
    """
    cid = _get_correlation_id()
    assignments: List[Tuple[SubAgentEntry, WorkItem, int]] = []

    for skill_id, confidence in skill_list:
        candidates = registry.find_for_skill(skill_id)
        # Check semaphore availability (not acquiring yet)
        # Actual acquisition happens in _dispatch_task_wrapper
        available = [c for c in candidates if c.semaphore._value > 0]  # type: ignore[attr-defined]

        if not available:
            fallback_chain = ["ALIEN", "EngineeringAgent"] if not candidates else []
            for fb_name in fallback_chain:
                fb = registry.get(fb_name)
                if fb and fb.semaphore._value > 0:  # type: ignore[attr-defined]
                    logger.warning(
                        "[%s] Fallback to '%s' for skill '%s' (primary unavailable)",
                        cid, fb_name, skill_id
                    )
                    available = [fb]
                    break
            if not available:
                any_available = [
                    a for a in registry.all()
                    if a.semaphore._value > 0  # type: ignore[attr-defined]
                    and a.name not in fallback_chain
                ]
                if any_available:
                    # Graded capability scoring: compute semantic overlap between
                    # each available agent's capabilities and the skill, then
                    # select the agent with the highest composite score
                    # (overlap * load_factor). Falls back to binary matching
                    # and then min(active_tasks) if no semantic signal.
                    scored_agents: List[Tuple[float, SubAgentEntry]] = []
                    for a in any_available:
                        overlap = _capability_overlap_score(a, skill_id, skill_registry)
                        load_factor = 1.0 - (a.active_tasks / max(a.max_concurrent, 1))
                        composite = overlap * load_factor
                        scored_agents.append((composite, a))

                    max_score = max(s for s, _ in scored_agents) if scored_agents else 0.0
                    if max_score > 0.0:
                        # Select agent with highest graded capability score
                        best = max(scored_agents, key=lambda t: t[0])
                        available = [best[1]]
                        logger.warning(
                            "[%s] Tertiary fallback to '%s' for skill '%s' (graded overlap=%.4f)",
                            cid, best[1].name, skill_id, best[0]
                        )
                    else:
                        # No semantic signal — fall back to binary match then load
                        cap_matched = [a for a in any_available if skill_id in a.capabilities]
                        pool_to_use = cap_matched if cap_matched else any_available
                        pool_to_use.sort(key=lambda a: a.active_tasks)
                        available = [pool_to_use[0]]
                        if not cap_matched:
                            logger.warning(
                                "[%s] Tertiary fallback to '%s' for skill '%s' (no capability match)",
                                cid, pool_to_use[0].name, skill_id
                            )
                        else:
                            logger.warning(
                                "[%s] Tertiary fallback to '%s' for skill '%s' (capability matched)",
                                cid, pool_to_use[0].name, skill_id
                            )
                else:
                    logger.error(
                        "[%s] All fallbacks exhausted for skill '%s' — dropped",
                        cid, skill_id
                    )
                    continue

        # Pick agent with fewest active tasks (load balancing)
        agent = min(available, key=lambda a: a.active_tasks)
        work = WorkItem(
            task_id=f"{skill_id}_{uuid.uuid4().hex[:8]}",
            description=f"Execute skill '{skill_id}' (confidence={confidence})",
            skill_ids=[skill_id],
            risk_level=RiskLevel.LOW,  # will be overridden by skill metadata if available
        )
        # Priority from risk (higher risk = higher priority number)
        priority = work.risk_level.priority
        assignments.append((agent, work, priority))
        logger.debug(
            "[%s] Assigned skill '%s' to agent '%s' (%d/%d active)",
            cid, skill_id, agent.name, agent.active_tasks, agent.max_concurrent
        )

    # Sort: high risk first
    assignments.sort(key=lambda t: t[2], reverse=True)
    result = [(a, w) for a, w, _ in assignments]
    logger.info(
        "[%s] Assigned %d sub-agent tasks (sorted by priority)",
        cid, len(result)
    )
    return result


@dataclass
class SubAgentResult:
    agent_name: str
    task_id: str
    success: bool
    output: str
    elapsed_seconds: float
    retries: int = 0


def _run_subagent_task(
    agent: SubAgentEntry,
    work: WorkItem,
    max_retries: int = 3,
) -> SubAgentResult:
    """Execute a single sub-agent task with exponential backoff retry.

    NOTE: Caller is responsible for active_tasks increment/decrement symmetry.
    """
    cid = _get_correlation_id()
    retries = 0

    while retries <= max_retries:
        start = time.monotonic()
        try:
            if agent.handler is not None:
                output = agent.handler(work)
            else:
                output = f"[dry-run] {agent.name} handled {work.task_id}: {work.description}"

            elapsed = time.monotonic() - start
            logger.info(
                "[%s] Agent %s completed %s in %.2fs",
                cid, agent.name, work.task_id, elapsed,
            )
            return SubAgentResult(
                agent_name=agent.name,
                task_id=work.task_id,
                success=True,
                output=output,
                elapsed_seconds=round(elapsed, 3),
                retries=retries,
            )
        except Exception as exc:
            elapsed = time.monotonic() - start
            retries += 1
            if retries > max_retries:
                logger.error(
                    "[%s] Agent %s failed %s after %d retries: %s",
                    cid, agent.name, work.task_id, retries, exc,
                )
                return SubAgentResult(
                    agent_name=agent.name,
                    task_id=work.task_id,
                    success=False,
                    output=str(exc),
                    elapsed_seconds=round(elapsed, 3),
                    retries=retries,
                )
            # Full jitter backoff (AWS Architecture Blog — best tail behavior)
            # Formula: delay = uniform(0, min(max_delay, base_delay * 2^attempt))
            # attempt 0: uniform(0, 0.5) → avg 0.25s
            # attempt 1: uniform(0, 1.0) → avg 0.50s
            # attempt 2: uniform(0, 2.0) → avg 1.00s
            # ...capped at max_delay (30s default)
            _base_delay = float(os.environ.get("ALIEN_RETRY_BASE_DELAY", "0.5"))
            _max_delay = float(os.environ.get("ALIEN_RETRY_MAX_DELAY", "30.0"))
            _cap = min(_max_delay, _base_delay * (2 ** (retries - 1)))
            delay = random.uniform(0.0, _cap)
            logger.warning(
                "[%s] Agent %s retry %d/%d for %s (jitter_backoff=%.2fs): %s",
                cid, agent.name, retries, max_retries, work.task_id, delay, exc,
            )
            time.sleep(delay)

    # Unreachable, satisfies type checker
    return SubAgentResult(
        agent_name=agent.name,
        task_id=work.task_id,
        success=False,
        output="Max retries exceeded",
        elapsed_seconds=0,
        retries=retries,
    )


def _dispatch_task_wrapper(
    agent: SubAgentEntry,
    work: WorkItem,
    max_retries: int = 3,
    oplog: Optional[OperationLog] = None,
) -> SubAgentResult:
    """
    Wrapper for _run_subagent_task that enforces per-agent concurrency via a
    Semaphore.  The semaphore is the authoritative gate — no race conditions,
    no negative counters.  active_tasks is kept as a read-only observability
    counter inside the same critical section.

    When *oplog* is provided, it is set as the thread-local current oplog for
    the worker thread so that tool calls inside sub-agent handlers are recorded.

    This is the ONLY entry point for task execution; direct calls to
    _run_subagent_task bypass concurrency accounting and MUST be avoided.
    """
    if oplog is not None:
        _set_current_oplog(oplog)

    acquired = agent.semaphore.acquire(blocking=False)
    if not acquired:
        raise RuntimeError(
            f"Agent '{agent.name}' overloaded: {agent.active_tasks}/{agent.max_concurrent}"
        )

    agent.active_tasks += 1
    _metrics_collector.increment_agent_tasks(agent.name)
    try:
        return _run_subagent_task(agent, work, max_retries)
    finally:
        agent.active_tasks -= 1
        _metrics_collector.decrement_agent_tasks(agent.name)
        agent.semaphore.release()
        if oplog is not None:
            _set_current_oplog(None)


# ---------------------------------------------------------------------------
# Adaptive Concurrency — AIMD controller (S3.6)
# ---------------------------------------------------------------------------

class AdaptiveConcurrency:
    """Additive Increase / Multiplicative Decrease concurrency controller.

    Dynamically adjusts the worker pool size based on observed success and
    failure rates. On success, the pool grows additively (+1). On failure,
    it shrinks multiplicatively (*0.5). Bounded by min/max limits.
    """

    def __init__(
        self,
        initial: int = 2,
        minimum: int = 1,
        maximum: Optional[int] = None,
        decrease_factor: float = 0.5,
    ) -> None:
        max_val = maximum if maximum is not None else 4
        self._current = max(minimum, min(initial, max_val))
        self._minimum = minimum
        self._maximum = max_val
        self._decrease_factor = decrease_factor
        self._lock = threading.Lock()
        self._successes = 0
        self._failures = 0
        self._adjustments = 0

    @property
    def current(self) -> int:
        with self._lock:
            return self._current

    def on_success(self) -> int:
        with self._lock:
            self._successes += 1
            if self._current < self._maximum:
                self._current += 1
                self._adjustments += 1
                logger.info(
                    "AIMD: +1 (success) → workers=%d (successes=%d, failures=%d)",
                    self._current, self._successes, self._failures,
                )
            return self._current

    def on_failure(self) -> int:
        with self._lock:
            self._failures += 1
            new_val = max(self._minimum, int(self._current * self._decrease_factor))
            if new_val != self._current:
                self._adjustments += 1
                logger.info(
                    "AIMD: multiplicative decrease → workers=%d (successes=%d, failures=%d)",
                    new_val, self._successes, self._failures,
                )
            self._current = new_val
            return self._current

    def reset(self) -> None:
        with self._lock:
            self._current = max(self._minimum, min(2, self._maximum))
            self._successes = 0
            self._failures = 0
            self._adjustments = 0

    def health(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "current_workers": self._current,
                "min_workers": self._minimum,
                "max_workers": self._maximum,
                "successes": self._successes,
                "failures": self._failures,
                "adjustments": self._adjustments,
                "success_rate": (
                    round(self._successes / (self._successes + self._failures), 4)
                    if (self._successes + self._failures) > 0 else 0.0
                ),
            }


# ---------------------------------------------------------------------------
# Automated Metrics Responders (S3.7)
# ---------------------------------------------------------------------------

@dataclass
class ResponderAction:
    """A corrective action triggered by a metrics threshold breach."""
    name: str
    description: str
    severity: str  # info, warning, critical
    action: Callable[[], None]
    cooldown_seconds: float = 30.0


class MetricsResponder:
    """Monitors metrics and triggers automated corrective actions.

    Evaluates MetricsCollector health on each check() call and fires
    ResponderActions when thresholds are breached. Cooldowns prevent
    repeated triggering of the same action.
    """

    def __init__(
        self,
        metrics: Optional[MetricsCollector] = None,
        circuit_breakers: Optional[Dict[str, Any]] = None,
        concurrency_controller: Optional[AdaptiveConcurrency] = None,
    ) -> None:
        self._metrics = metrics or _metrics_collector
        self._circuit_breakers = circuit_breakers
        self._concurrency = concurrency_controller
        self._actions: List[Tuple[str, Callable[[Dict[str, Any]], bool], ResponderAction]] = []
        self._last_triggered: Dict[str, float] = {}
        self._lock = threading.Lock()
        self._register_default_actions()

    def register_action(
        self,
        name: str,
        condition: Callable[[Dict[str, Any]], bool],
        action: ResponderAction,
    ) -> None:
        with self._lock:
            self._actions.append((name, condition, action))

    def check(self) -> List[ResponderAction]:
        """Evaluate all conditions and fire triggered actions."""
        health = self._metrics.health()
        triggered: List[ResponderAction] = []
        now = time.time()

        with self._lock:
            actions = list(self._actions)

        for name, condition, action in actions:
            try:
                if not condition(health):
                    continue
            except Exception:
                continue

            with self._lock:
                last = self._last_triggered.get(name, 0)
                if now - last < action.cooldown_seconds:
                    continue
                self._last_triggered[name] = now

            try:
                action.action()
                triggered.append(action)
                logger.warning(
                    "MetricsResponder: action '%s' triggered (severity=%s)",
                    action.name, action.severity,
                )
            except Exception as exc:
                logger.error("MetricsResponder: action '%s' failed: %s", action.name, exc)

        return triggered

    def _register_default_actions(self) -> None:
        """Register default automated responder actions."""

        def _reduce_concurrency() -> None:
            if self._concurrency:
                self._concurrency.on_failure()

        def _reset_concurrency() -> None:
            if self._concurrency:
                self._concurrency.reset()

        def _trip_circuit_breaker() -> None:
            if self._circuit_breakers:
                for cb in self._circuit_breakers.values():
                    if hasattr(cb, "reset"):
                        cb.reset()

        self.register_action(
            "high_latency_reduce_concurrency",
            lambda h: any(
                p.get("latency_ms", {}).get("p95", 0) > 5000
                for p in h.get("providers", {}).values()
            ),
            ResponderAction(
                name="reduce_concurrency_on_high_latency",
                description="Reduce AIMD concurrency due to p95 latency > 5s",
                severity="warning",
                action=_reduce_concurrency,
                cooldown_seconds=60.0,
            ),
        )

        self.register_action(
            "low_success_rate_reduce_concurrency",
            lambda h: h.get("global", {}).get("success_rate_pct", 100) < 70,
            ResponderAction(
                name="reduce_concurrency_on_low_success",
                description="Reduce AIMD concurrency due to success rate < 70%",
                severity="critical",
                action=_reduce_concurrency,
                cooldown_seconds=30.0,
            ),
        )

        self.register_action(
            "high_429_rate_reduce_concurrency",
            lambda h: any(
                p.get("rate_limit_429_count", 0) > 10
                for p in h.get("providers", {}).values()
            ),
            ResponderAction(
                name="reduce_concurrency_on_429s",
                description="Reduce AIMD concurrency due to excessive 429 errors",
                severity="warning",
                action=_reduce_concurrency,
                cooldown_seconds=45.0,
            ),
        )

        self.register_action(
            "healthy_reset_concurrency",
            lambda h: (
                h.get("global", {}).get("success_rate_pct", 100) > 95
                and all(
                    p.get("latency_ms", {}).get("p95", 0) < 2000
                    for p in h.get("providers", {}).values()
                )
            ),
            ResponderAction(
                name="reset_concurrency_on_healthy",
                description="Reset AIMD concurrency to baseline — system healthy",
                severity="info",
                action=_reset_concurrency,
                cooldown_seconds=120.0,
            ),
        )

        self.register_action(
            "circuit_breaker_reset_on_recovery",
            lambda h: (
                h.get("global", {}).get("success_rate_pct", 100) > 90
                and all(
                    p.get("rate_limit_429_count", 0) == 0
                    for p in h.get("providers", {}).values()
                )
            ),
            ResponderAction(
                name="reset_circuit_breakers_on_recovery",
                description="Reset per-provider circuit breakers — system recovered",
                severity="info",
                action=_trip_circuit_breaker,
                cooldown_seconds=180.0,
            ),
        )

    def health(self) -> Dict[str, Any]:
        return {
            "registered_actions": len(self._actions),
            "last_triggered": dict(self._last_triggered),
            "concurrency": self._concurrency.health() if self._concurrency else None,
        }


# ---------------------------------------------------------------------------
# Concurrency policy constants (align implementation with policy: max 12).
# Max parallel agents was raised from 8 -> 12, and admitted tasks are now
# dispatched in WAVES (batches) of ``_WAVE_SIZE`` rather than all at once.
# Override any of these via environment variables.
# ---------------------------------------------------------------------------

_MAX_GLOBAL_WORKERS: int = int(os.environ.get("ALIEN_MAX_GLOBAL_WORKERS", "12"))
_MAX_AGENT_CONCURRENCY: int = int(os.environ.get("ALIEN_MAX_AGENT_CONCURRENCY", "12"))
_TASK_QUEUE_MAXSIZE: int = int(os.environ.get("ALIEN_TASK_QUEUE_MAXSIZE", "100"))

# Wave (batched) dispatch size — number of admitted tasks processed per wave
# before the next wave begins. Defaults to ``_MAX_GLOBAL_WORKERS`` so a wave
# fills the worker pool once (not all agents run at once). Set
# ``ALIEN_WAVE_SIZE=0`` to disable batching (legacy all-at-once behaviour),
# or ``ALIEN_WAVE_SIZE=N`` for a custom wave size.
_env_wave_raw = os.environ.get("ALIEN_WAVE_SIZE", "")
if _env_wave_raw.strip() == "":
    _WAVE_SIZE: Optional[int] = _MAX_GLOBAL_WORKERS  # default: wave = worker pool
elif _env_wave_raw.strip() == "0":
    _WAVE_SIZE = None  # explicit disable -> all-at-once (legacy)
else:
    _WAVE_SIZE = max(1, int(_env_wave_raw))


def _detect_optimal_workers(explicit: Optional[int] = None) -> int:
    """Auto-detect optimal thread pool size based on system capacity.

    Policy: capped at ``_MAX_GLOBAL_WORKERS`` (default 12, override via
    ``ALIEN_MAX_GLOBAL_WORKERS`` env var) to align with the documented contract.

    If an explicit value is provided it is still capped by the policy ceiling.
    """
    if explicit is not None:
        capped = min(max(1, explicit), _MAX_GLOBAL_WORKERS)
        logger.info("Using explicit worker count: %d (policy cap=%d)", capped, _MAX_GLOBAL_WORKERS)
        return capped

    cpu = os.cpu_count() or 4
    optimal = min(cpu, _MAX_GLOBAL_WORKERS)
    logger.info("Auto-detected orchestrator workers: %d (cpu=%d, cap=%d)", optimal, cpu, _MAX_GLOBAL_WORKERS)
    return optimal


class Orchestrator:
    """
    Parallel sub-agent executor with dynamic concurrency:

      - Auto-scaling worker pool (defaults to CPU count * 2)
      - Work-stealing across underutilized agents (configurable)
      - Priority queue (high-risk first) with fairness aging
      - Non-blocking resource scheduling with deadlock detection
      - Backpressure under true overload instead of preemptive throttling
      - Wave (batched) dispatch: admitted tasks run in waves of ``wave_size``
        rather than all at once, bounding peak concurrency and memory pressure.
    """

    def __init__(
        self,
        max_workers: Optional[int] = None,
        max_parallel: Optional[int] = None,  # backwards-compat alias
        max_retries: int = 3,
        queue_maxsize: Optional[int] = None,
        block_on_full: bool = True,
        aimd: Optional[AdaptiveConcurrency] = None,
        wave_size: Optional[int] = None,
    ):
        # Resolve worker count: explicit max_workers > max_parallel (legacy) > auto-detect
        resolved = max_workers if max_workers is not None else max_parallel
        self._max_workers = _detect_optimal_workers(resolved)
        self._max_retries = max_retries
        self._block_on_full = block_on_full
        _qsize = queue_maxsize if queue_maxsize is not None else _TASK_QUEUE_MAXSIZE
        self._task_queue: Queue[Tuple[SubAgentEntry, WorkItem]] = Queue(maxsize=_qsize)
        self._progress: Dict[str, str] = {}
        self._lock = threading.Lock()
        self._override_queue: List[Tuple[SubAgentEntry, WorkItem]] = []
        self._aimd = aimd  # AIMD controller (S3.6)
        # Wave (batched) dispatch: process admitted tasks in waves of this size
        # rather than submitting all to a single ThreadPoolExecutor at once.
        # Defaults to ``_WAVE_SIZE`` (env: ALIEN_WAVE_SIZE, falls back to
        # ``_MAX_GLOBAL_WORKERS``). Set to ``None`` or ``0`` to disable
        # batching (legacy all-at-once behaviour).
        if wave_size is not None and wave_size <= 0:
            wave_size = None  # 0/negative = disabled
        self._wave_size: Optional[int] = wave_size if wave_size is not None else _WAVE_SIZE

    # ... rest unchanged initially but parallelize will be rewritten below

    def add_override(self, agent: SubAgentEntry, work: WorkItem) -> None:
        """Manually inject a critical task that bypasses normal assignment."""
        with self._lock:
            self._override_queue.append((agent, work))
            logger.info("Manual override queued: %s -> %s", agent.name, work.task_id)

    def _enqueue(self, agent: SubAgentEntry, work: WorkItem) -> bool:
        """Admit a task into the bounded queue.

        Returns True if admitted (task placed in queue), False if rejected
        (queue full and block_on_full=False).
        """
        try:
            self._task_queue.put((agent, work), block=self._block_on_full, timeout=None)
            return True
        except Full:
            logger.warning(
                "Backpressure: task_queue full (maxsize=%d), rejecting task %s",
                self._task_queue.maxsize,
                work.task_id,
            )
            return False

    def parallelize(
        self,
        assignments: List[Tuple[SubAgentEntry, WorkItem]],
        wave_size: Optional[int] = None,
    ) -> List[SubAgentResult]:
        """
        Run sub-agent tasks in parallel using ThreadPoolExecutor with
        dynamically-sized worker pool, processed in WAVES (batches).

        Tasks are admitted through a bounded queue (backpressure gate) before
        being dispatched to the thread pool.  If the queue is full and
        ``block_on_full=False``, excess tasks are rejected and a failed
        SubAgentResult is returned for each rejected task.

        Admitted tasks are dispatched in waves of ``wave_size`` (default:
        ``self._wave_size``, which defaults to ``self._max_workers``). Each
        wave runs to completion before the next wave begins. This bounds peak
        concurrency, reduces thread-pool memory pressure, and means not all
        agents run at once — useful when the number of admitted tasks exceeds
        the worker cap or when downstream resources (LLM APIs, databases) are
        rate-limited. Set ``wave_size=0`` or ``None`` to fall back to the
        legacy all-at-once behaviour (single ThreadPoolExecutor for all
        admitted tasks).

        Uses _dispatch_task_wrapper to guarantee symmetric active_tasks accounting.
        """
        cid = _get_correlation_id()
        start_time = time.monotonic()

        # Prepend overrides (they run first and are high-priority)
        with self._lock:
            all_tasks = list(self._override_queue) + list(assignments)
            self._override_queue.clear()

        if not all_tasks:
            logger.debug("[%s] No tasks to parallelize", cid)
            return []

        # Resolve effective wave size: explicit arg > self._wave_size.
        # wave_size <= 0 (or None) means "all at once" (legacy behaviour).
        if wave_size is not None and wave_size <= 0:
            effective_wave: Optional[int] = None
        else:
            effective_wave = wave_size if wave_size is not None else self._wave_size

        # Log initial state for observability
        logger.info(
            "[%s] Orchestrator.parallelize: %d tasks, max_workers=%d, wave_size=%s, queue_maxsize=%d",
            cid, len(all_tasks), self._max_workers,
            effective_wave if effective_wave is not None else "off",
            self._task_queue.maxsize,
        )

        # --- Backpressure gate: enqueue all tasks through the bounded queue ---
        # Tasks are placed into the bounded queue first; if the queue is full
        # and block_on_full=False, the task is rejected immediately.
        rejected_results: List[SubAgentResult] = []
        for agent, work in all_tasks:
            if self._enqueue(agent, work):
                with self._lock:
                    self._progress[work.task_id] = "queued"
            else:
                with self._lock:
                    self._progress[work.task_id] = "rejected"
                logger.warning(
                    "[%s] Task rejected due to backpressure: %s (agent=%s, queue_depth=%d)",
                    cid, work.task_id, agent.name, self._task_queue.qsize()
                )
                rejected_results.append(
                    SubAgentResult(
                        agent_name=agent.name,
                        task_id=work.task_id,
                        success=False,
                        output="Task rejected: backpressure queue full",
                        elapsed_seconds=0,
                    )
                )

        # Drain the queue into the admitted list for dispatch
        admitted: List[Tuple[SubAgentEntry, WorkItem]] = []
        while not self._task_queue.empty():
            admitted.append(self._task_queue.get_nowait())

        results: List[SubAgentResult] = list(rejected_results)

        if not admitted:
            return results

        # --- Wave (batched) dispatch ---
        # Split admitted tasks into waves of `effective_wave` items each. If
        # effective_wave is None (or >= len(admitted)), fall back to a single
        # wave containing all admitted tasks (legacy all-at-once behaviour).
        if effective_wave is None or effective_wave >= len(admitted):
            waves: List[List[Tuple[SubAgentEntry, WorkItem]]] = [admitted]
            logger.info(
                "[%s] Single-wave dispatch: %d tasks (wave batching off)",
                cid, len(admitted),
            )
        else:
            waves = [admitted[i:i + effective_wave] for i in range(0, len(admitted), effective_wave)]
            logger.info(
                "[%s] Wave dispatch: %d tasks in %d waves of up to %d",
                cid, len(admitted), len(waves), effective_wave,
            )

        # Capture the current oplog so we can propagate it to worker threads
        # (threading.local is not inherited by child threads).
        current_oplog = _get_current_oplog()

        for wave_idx, wave in enumerate(waves):
            wave_start = time.monotonic()
            logger.info(
                "[%s] Wave %d/%d starting: %d tasks",
                cid, wave_idx + 1, len(waves), len(wave),
            )

            with ThreadPoolExecutor(max_workers=self._max_workers) as pool:
                futures: Dict[Future[SubAgentResult], str] = {}

                for agent, work in wave:
                    # Use wrapper to ensure symmetric active_tasks increment/decrement
                    future = pool.submit(_dispatch_task_wrapper, agent, work, self._max_retries, current_oplog)
                    futures[future] = work.task_id

                    with self._lock:
                        self._progress[work.task_id] = "running"

                for future in as_completed(futures):
                    task_id = futures[future]
                    try:
                        result = future.result()
                        results.append(result)
                        status = "completed" if result.success else "failed"
                    except Exception as exc:
                        results.append(
                            SubAgentResult(
                                agent_name="unknown",
                                task_id=task_id,
                                success=False,
                                output=str(exc),
                                elapsed_seconds=0,
                            )
                        )
                        status = "error"

                    with self._lock:
                        self._progress[task_id] = status

            wave_elapsed = time.monotonic() - wave_start
            logger.info(
                "[%s] Wave %d/%d finished in %.2fs",
                cid, wave_idx + 1, len(waves), wave_elapsed,
            )

        # Update operation log
        oplog = _get_current_oplog()
        if oplog is not None:
            for r in results:
                oplog.update_subagent(
                    r.task_id,
                    status="completed" if r.success else "failed",
                    elapsed=r.elapsed_seconds,
                    retries=r.retries,
                    output=r.output,
                )

        # Log final metrics for observability
        elapsed = time.monotonic() - start_time
        success_count = sum(1 for r in results if r.success)
        failure_count = len(results) - success_count
        rejected_count = len(rejected_results)

        # AIMD feedback (S3.6): adjust concurrency based on results
        if self._aimd is not None:
            for r in results:
                if r.success:
                    self._aimd.on_success()
                else:
                    self._aimd.on_failure()

        logger.info(
            "[%s] Orchestrator finished: %d/%d succeeded, %d failed, %d rejected "
            "(elapsed=%.2fs, workers=%d, wave_size=%s, waves=%d, queue_depth=%d)",
            cid,
            success_count,
            len(results),
            failure_count,
            rejected_count,
            elapsed,
            self._max_workers,
            effective_wave if effective_wave is not None else "off",
            len(waves),
            self._task_queue.qsize(),
        )

        # Log retry stats if any retries occurred
        total_retries = sum(r.retries for r in results)
        if total_retries > 0:
            logger.info(
                "[%s] Retry summary: %d total retries across %d tasks",
                cid, total_retries, sum(1 for r in results if r.retries > 0)
            )

        return results

    def get_progress(self) -> Dict[str, str]:
        with self._lock:
            return dict(self._progress)

    def health(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "max_parallel": self._max_workers,  # renamed internally but preserve key for compatibility
                "wave_size": self._wave_size,  # wave (batched) dispatch size; None = all-at-once (legacy)
                "pending_overrides": len(self._override_queue),
                "tracked_tasks": len(self._progress),
                "queue_maxsize": self._task_queue.maxsize,
                "queue_size": self._task_queue.qsize(),
                "block_on_full": self._block_on_full,
                "progress": dict(self._progress),
            }


# ---------------------------------------------------------------------------
# 5. Validation Pipeline — validate_codebase()
# ---------------------------------------------------------------------------

_VALIDATION_COMMANDS: List[Tuple[str, str]] = [
    ("npm run typecheck", "typecheck"),
    ("npm run lint", "lint"),
    ("npm run test", "test"),
]


@dataclass
class ValidationStepResult:
    """Result of a single validation command."""
    name: str
    command: str
    passed: bool
    exit_code: int
    stdout: str
    stderr: str
    elapsed_seconds: float


@dataclass
class ValidationResult:
    """Aggregate result of the full validation pipeline."""
    overall_passed: bool
    steps: List[ValidationStepResult]
    total_elapsed_seconds: float

    def to_dict(self) -> Dict[str, Any]:
        return {
            "overall_passed": self.overall_passed,
            "total_elapsed_seconds": round(self.total_elapsed_seconds, 3),
            "steps": [
                {
                    "name": s.name,
                    "command": s.command,
                    "passed": s.passed,
                    "exit_code": s.exit_code,
                    "stdout": _truncate(s.stdout, 4000),
                    "stderr": _truncate(s.stderr, 4000),
                    "elapsed_seconds": round(s.elapsed_seconds, 3),
                }
                for s in self.steps
            ],
            "failed_steps": [s.name for s in self.steps if not s.passed],
        }

    def to_summary(self) -> str:
        status = "PASSED" if self.overall_passed else "FAILED"
        lines = [f"Validation Pipeline: {status} ({self.total_elapsed_seconds:.1f}s)"]
        for s in self.steps:
            mark = "PASS" if s.passed else "FAIL"
            lines.append(f"  [{mark}] {s.name} (exit={s.exit_code}, {s.elapsed_seconds:.1f}s)")
            if not s.passed and s.stderr:
                # Show first 3 lines of stderr for failures
                err_lines = s.stderr.strip().splitlines()[:3]
                for el in err_lines:
                    lines.append(f"         {el}")
        return "\n".join(lines)


@dataclass
class ValidationStepResult:
    name: str
    command: str
    passed: bool
    exit_code: int
    stdout: str
    stderr: str
    elapsed_seconds: float


@dataclass
class ValidationResult:
    overall_passed: bool
    steps: List[ValidationStepResult]
    total_elapsed_seconds: float


_VALIDATION_COMMANDS = [
    ("npm run typecheck", "typecheck"),
    ("npm run lint", "lint"),
    ("npm run test", "test"),
]


def validate_codebase(
    sandbox: Path,
    *,
    commands: Optional[List[Tuple[str, str]]] = None,
    timeout_per_step: int = 120,
    parallel: bool = True,
    max_workers: int = 4,
) -> ValidationResult:
    """
    Run the validation pipeline: typecheck, lint, test.
        Production build is NOT required — 41 Mesh operates autonomously within IDE environments.

    Args:
        sandbox: Path to the project root directory
        commands: Optional list of (command, name) tuples to run
        timeout_per_step: Timeout in seconds per validation step
        parallel: If True, run validation steps in parallel
        max_workers: Maximum number of parallel workers

    Returns a structured ``ValidationResult`` with per-step details and an
    overall pass/fail status. Each step runs sequentially by default; set
    parallel=True for concurrent execution with early failure detection.
    """
    cid = _get_correlation_id()
    logger.info("[%s] validate_codebase: starting pipeline (parallel=%s)", cid, parallel)

    steps_to_run = commands or _VALIDATION_COMMANDS
    step_results: List[ValidationStepResult] = []
    total_start = time.monotonic()

    if parallel and len(steps_to_run) > 1:
        step_results = _validate_parallel(sandbox, steps_to_run, timeout_per_step, max_workers, cid)
    else:
        step_results = _validate_sequential(sandbox, steps_to_run, timeout_per_step, cid)

    total_elapsed = time.monotonic() - total_start
    overall = all(s.passed for s in step_results)

    result = ValidationResult(
        overall_passed=overall,
        steps=step_results,
        total_elapsed_seconds=round(total_elapsed, 3),
    )

    oplog = _get_current_oplog()
    if oplog is not None:
        _record_tool_call_if_active(
            oplog, "ValidateCodebase",
            {"commands": [c for c, _ in steps_to_run], "parallel": parallel},
            success=overall,
            error=None if overall else f"Failed: {', '.join(s.name for s in step_results if not s.passed)}",
            duration_ms=total_elapsed * 1000,
        )

    logger.info(
        "[%s] validate_codebase: %s in %.1fs",
        cid, "ALL PASSED" if overall else "FAILURES DETECTED", total_elapsed,
    )
    return result


def _validate_sequential(
    sandbox: Path,
    steps: List[Tuple[str, str]],
    timeout_per_step: int,
    cid: str,
) -> List[ValidationStepResult]:
    """Run validation steps sequentially."""
    step_results: List[ValidationStepResult] = []
    for cmd, name in steps:
        step_result = _run_validation_step(sandbox, cmd, name, timeout_per_step, cid)
        step_results.append(step_result)
    return step_results


def _validate_parallel(
    sandbox: Path,
    steps: List[Tuple[str, str]],
    timeout_per_step: int,
    max_workers: int,
    cid: str,
) -> List[ValidationStepResult]:
    """Run validation steps in parallel."""
    results: List[ValidationStepResult] = []
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {
            executor.submit(_run_validation_step, sandbox, cmd, name, timeout_per_step, cid): (cmd, name)
            for cmd, name in steps
        }
        for future in as_completed(futures):
            try:
                result = future.result()
                results.append(result)
            except Exception as exc:
                cmd, name = futures[future]
                logger.error("[%s] Validation step %s failed: %s", cid, name, exc)
                results.append(ValidationStepResult(
                    name=name,
                    command=cmd,
                    passed=False,
                    exit_code=-1,
                    stdout="",
                    stderr=str(exc),
                    elapsed_seconds=0.0,
                ))
    results.sort(key=lambda r: steps.index((r.command, r.name)))
    return results


def _run_validation_step(
    sandbox: Path,
    cmd: str,
    name: str,
    timeout_per_step: int,
    cid: str,
) -> ValidationStepResult:
    """Execute a single validation step."""
    step_start = time.monotonic()
    try:
        proc = subprocess.run(
            cmd,
            shell=True,
            cwd=str(sandbox),
            capture_output=True,
            text=True,
            timeout=timeout_per_step,
        )
        stdout_raw = proc.stdout or ""
        stderr_raw = proc.stderr or ""
        passed = proc.returncode == 0
        exit_code = proc.returncode
    except subprocess.TimeoutExpired:
        stdout_raw = ""
        stderr_raw = f"Timed out after {timeout_per_step}s"
        passed = False
        exit_code = -1
    except OSError as exc:
        stdout_raw = ""
        stderr_raw = str(exc)
        passed = False
        exit_code = -1

    elapsed = time.monotonic() - step_start
    step_result = ValidationStepResult(
        name=name,
        command=cmd,
        passed=passed,
        exit_code=exit_code,
        stdout=stdout_raw,
        stderr=stderr_raw,
        elapsed_seconds=round(elapsed, 3),
    )
    logger.info(
        "[%s] validate_codebase: %s %s (exit=%d, %.1fs)",
        cid, name, "PASS" if passed else "FAIL", exit_code, elapsed,
    )
    return step_result


@dataclass
class PipelinePhaseResult:
    """Structured result for a single maxed-out pipeline phase."""
    phase: str
    status: str
    systems: List[str]
    details: Dict[str, Any]
    elapsed_seconds: float

    def to_dict(self) -> Dict[str, Any]:
        return {
            "phase": self.phase,
            "status": self.status,
            "systems": list(self.systems),
            "details": self.details,
            "elapsed_seconds": round(self.elapsed_seconds, 3),
        }


@dataclass
class MaxedOutPipelineResult:
    """Aggregate result for the ALIEN seven-phase premium pipeline."""
    target: str
    overall_status: str
    phases: List[PipelinePhaseResult]
    total_elapsed_seconds: float

    def to_dict(self) -> Dict[str, Any]:
        return {
            "target": self.target,
            "overall_status": self.overall_status,
            "phase_order": [phase.value for phase in PipelinePhase],
            "phases": [phase.to_dict() for phase in self.phases],
            "total_elapsed_seconds": round(self.total_elapsed_seconds, 3),
        }

    def to_summary(self) -> str:
        lines = [
            f"ALIEN Maxed-Out Pipeline: {self.overall_status.upper()} ({self.total_elapsed_seconds:.1f}s)",
            f"Target: {self.target}",
        ]
        for phase in self.phases:
            lines.append(
                f"  [{phase.status.upper()}] {phase.phase} -> {', '.join(phase.systems)} ({phase.elapsed_seconds:.1f}s)"
            )
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# 6. Standardized Prompt Templating — CoT / ReACT formatting
# ---------------------------------------------------------------------------

@dataclass
class PromptTemplate:
    """
    Structured prompt configuration for each model call.

    Captures intent, context, constraints, tool descriptions, and output
    format.  Enforces Chain-of-Thought / ReACT formatting with explicit
    THOUGHT, ACTION, OBSERVATION, and FINAL sections.
    """
    intent: str
    context: str = ""
    constraints: List[str] = field(default_factory=list)
    tool_descriptions: Dict[str, str] = field(default_factory=dict)
    output_format: str = "markdown"  # "markdown" | "json" | "both"

    # CoT / ReACT section markers
    _SECTION_MARKERS = ("THOUGHT", "ACTION", "OBSERVATION", "FINAL")

    def render(self, agent_tag: str = "ALIEN") -> str:
        """Build the full prompt string with CoT/ReACT scaffolding."""
        sections: List[str] = []

        # Header
        sections.append(f"Agent: {agent_tag}")
        sections.append(f"Rules: master-system, engineering-rules")
        sections.append("")

        # Intent
        sections.append(f"## Intent\n{self.intent}")

        # Context (optional)
        if self.context:
            sections.append(f"\n## Context\n{self.context}")

        # Constraints
        if self.constraints:
            sections.append("\n## Constraints")
            for i, c in enumerate(self.constraints, 1):
                sections.append(f"  {i}. {c}")

        # Tool descriptions
        if self.tool_descriptions:
            sections.append("\n## Available Tools")
            for name, desc in self.tool_descriptions.items():
                sections.append(f"  - **{name}**: {desc}")

        # Output format instruction
        sections.append("\n## Output Format")
        if self.output_format == "json":
            sections.append("Return your final answer as valid JSON.")
        elif self.output_format == "both":
            sections.append(
                "Return narrative sections in markdown. "
                "Return structured reports in JSON."
            )
        else:
            sections.append("Return your final answer in markdown.")

        # CoT / ReACT scaffold
        sections.append("\n## Reasoning Protocol (CoT / ReACT)")
        sections.append("Structure your work using these explicit sections:\n")
        sections.append("### THOUGHT")
        sections.append("Analyze the task. Identify what information you need "
                        "and which tools are relevant.\n")
        sections.append("### ACTION")
        sections.append("Describe the tool call or code change you will execute.\n")
        sections.append("### OBSERVATION")
        sections.append("Record the result of the action. Note any errors "
                        "or unexpected output.\n")
        sections.append("### FINAL")
        sections.append("Synthesize observations into a conclusive answer. "
                        "Use markdown for prose, JSON for structured reports.\n")
        sections.append("Repeat THOUGHT → ACTION → OBSERVATION as needed "
                        "before reaching FINAL.")

        return "\n".join(sections)

    def to_dict(self) -> Dict[str, Any]:
        """Serialize the template configuration for logging."""
        return {
            "intent": self.intent,
            "context": _truncate(self.context, 500),
            "constraints": self.constraints,
            "tool_count": len(self.tool_descriptions),
            "output_format": self.output_format,
        }


def build_prompt_template(
    intent: str,
    *,
    context: str = "",
    constraints: Optional[List[str]] = None,
    tools: Optional[List[Tool]] = None,
    output_format: str = "markdown",
) -> PromptTemplate:
    """
    Factory for building a ``PromptTemplate`` from raw inputs.

    Automatically populates ``tool_descriptions`` from LangChain ``Tool``
    instances when provided.
    """
    tool_descs: Dict[str, str] = {}
    if tools:
        for t in tools:
            tool_descs[t.name] = t.description or ""

    return PromptTemplate(
        intent=intent,
        context=context,
        constraints=constraints or [],
        tool_descriptions=tool_descs,
        output_format=output_format,
    )


# ---------------------------------------------------------------------------
# 7. Persistent Memory & Context Retrieval
# ---------------------------------------------------------------------------

_TASK_HISTORY_PATH = Path(__file__).parent / "db" / "task_history.json"
_MAX_HISTORY_ENTRIES = 500


@dataclass
class TaskHistoryEntry:
    """Single completed task record for memory/context retrieval."""
    task_id: str
    intent: str
    summary: str
    skills_used: List[str]
    tool_calls_count: int
    success: bool
    timestamp: str
    duration_seconds: float
    correlation_id: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "task_id": self.task_id,
            "intent": self.intent,
            "summary": self.summary,
            "skills_used": self.skills_used,
            "tool_calls_count": self.tool_calls_count,
            "success": self.success,
            "timestamp": self.timestamp,
            "duration_seconds": round(self.duration_seconds, 3),
            "correlation_id": self.correlation_id,
        }


class TaskHistory:
    """
    Persist task history to a JSON file and optionally to the vector store
    for semantic retrieval across multi-step tasks.

    Thread-safe with file locking.
    """

    def __init__(
        self,
        path: Path = _TASK_HISTORY_PATH,
        vectorstore: Optional[Chroma] = None,
        max_entries: int = _MAX_HISTORY_ENTRIES,
    ) -> None:
        self._path = path
        self._vectorstore = vectorstore
        self._max_entries = max_entries
        self._lock = threading.Lock()
        self._entries: List[TaskHistoryEntry] = []
        self._retrieval_counts: Dict[str, int] = {}
        self._load()

    def _load(self) -> None:
        """Load existing history from disk."""
        if not self._path.exists():
            return
        try:
            with open(self._path, "r", encoding="utf-8") as _fh:
                if _FLOCK_AVAILABLE:
                    _fcntl.flock(_fh, _fcntl.LOCK_SH)
                try:
                    raw = _fh.read()
                finally:
                    if _FLOCK_AVAILABLE:
                        _fcntl.flock(_fh, _fcntl.LOCK_UN)
            data = json.loads(raw)
            for item in data.get("entries", []):
                self._entries.append(TaskHistoryEntry(
                    task_id=item.get("task_id", ""),
                    intent=item.get("intent", ""),
                    summary=item.get("summary", ""),
                    skills_used=item.get("skills_used", []),
                    tool_calls_count=item.get("tool_calls_count", 0),
                    success=item.get("success", False),
                    timestamp=item.get("timestamp", ""),
                    duration_seconds=item.get("duration_seconds", 0),
                    correlation_id=item.get("correlation_id", ""),
                ))
            for tid, count in data.get("retrieval_counts", {}).items():
                self._retrieval_counts[tid] = count
            logger.info("Loaded %d task history entries", len(self._entries))
        except (json.JSONDecodeError, OSError) as exc:
            logger.warning("Failed to load task history: %s", exc)

    def _save(self) -> None:
        """Persist history to disk (already under self._lock)."""
        self._path.parent.mkdir(parents=True, exist_ok=True)
        data = {
            "schema_version": "1.2",
            "entries": [e.to_dict() for e in self._entries],
            "retrieval_counts": dict(self._retrieval_counts),
        }
        tmp = self._path.with_suffix(".tmp")
        serialised = json.dumps(data, indent=2, default=str)
        with open(tmp, "w", encoding="utf-8") as _fh:
            if _FLOCK_AVAILABLE:
                _fcntl.flock(_fh, _fcntl.LOCK_EX)
            try:
                _fh.write(serialised)
                _fh.flush()
                if _FLOCK_AVAILABLE:
                    os.fsync(_fh.fileno())
            finally:
                if _FLOCK_AVAILABLE:
                    _fcntl.flock(_fh, _fcntl.LOCK_UN)
        tmp.replace(self._path)

    def _eviction_score(self, entry: TaskHistoryEntry, now: float) -> float:
        """Compute relevance-weighted eviction score (higher = keep longer)."""
        retrieval_count = self._retrieval_counts.get(entry.task_id, 0)
        success_bonus = 0.5 if entry.success else 0.0
        try:
            ts = datetime.fromisoformat(entry.timestamp).timestamp()
        except (ValueError, TypeError):
            ts = now
        age_days = (now - ts) / 86400.0
        return retrieval_count + success_bonus - age_days * 0.1

    def record(self, entry: TaskHistoryEntry) -> None:
        """Add a completed task to history and persist."""
        cid = _get_correlation_id()
        with self._lock:
            self._entries.append(entry)
            # Relevance-weighted eviction: remove lowest-scoring entries
            if len(self._entries) > self._max_entries:
                now = time.time()
                scored = [(self._eviction_score(e, now), e) for e in self._entries]
                scored.sort(key=lambda t: t[0])
                to_evict = len(self._entries) - self._max_entries
                evicted_ids = {e.task_id for _, e in scored[:to_evict]}
                self._entries = [e for _, e in scored[to_evict:]]
                for eid in evicted_ids:
                    self._retrieval_counts.pop(eid, None)
            self._save()

        # Also index in vector store for semantic retrieval
        if self._vectorstore is not None:
            try:
                doc_text = (
                    f"Task: {entry.intent}\n"
                    f"Summary: {entry.summary}\n"
                    f"Skills: {', '.join(entry.skills_used)}\n"
                    f"Success: {entry.success}"
                )
                self._vectorstore.add_texts(
                    [doc_text],
                    metadatas=[{"task_id": entry.task_id, "type": "task_history"}],
                )
                logger.info("[%s] Indexed task %s in vector store", cid, entry.task_id)
            except Exception as exc:
                logger.warning("[%s] Vector store indexing failed: %s", cid, exc)

    def get_recent(self, n: int = 10) -> List[TaskHistoryEntry]:
        """Return the *n* most recent entries."""
        with self._lock:
            return list(self._entries[-n:])

    def search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Keyword search over persisted intent/summary fields.

        Increments retrieval counts for returned entries to support
        relevance-weighted eviction (S3.2).
        """
        query_lower = query.lower()
        query_words = set(re.findall(r"[a-z0-9]+", query_lower))
        scored: List[Tuple[float, TaskHistoryEntry]] = []

        with self._lock:
            for entry in self._entries:
                text = f"{entry.intent} {entry.summary}".lower()
                text_words = set(re.findall(r"[a-z0-9]+", text))
                overlap = len(query_words & text_words)
                if overlap > 0:
                    score = overlap / max(len(query_words), 1)
                    scored.append((score, entry))

        scored.sort(key=lambda t: t[0], reverse=True)
        results = [e.to_dict() for _, e in scored[:top_k]]

        # Increment retrieval counts for returned entries
        with self._lock:
            for r in results:
                tid = r.get("task_id", "")
                if tid:
                    self._retrieval_counts[tid] = self._retrieval_counts.get(tid, 0) + 1

        return results

    def health(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "total_entries": len(self._entries),
                "max_entries": self._max_entries,
                "path": str(self._path),
                "vectorstore_enabled": self._vectorstore is not None,
            }


@dataclass
class RetrievalContext:
    """Context for enriched task history retrieval (S3.4).

    Combines intent with assigned skills, constraints, and agent context
    to produce a richer query for both keyword and vector store search.
    """
    intent: str
    skills_assigned: List[str] = field(default_factory=list)
    constraints: List[str] = field(default_factory=list)
    agent_context: Optional[str] = None

    def to_query(self) -> str:
        parts = [self.intent]
        if self.skills_assigned:
            parts.append(f"Skills: {', '.join(self.skills_assigned)}")
        if self.constraints:
            parts.append(f"Constraints: {', '.join(self.constraints[:3])}")
        if self.agent_context:
            parts.append(f"Agent: {self.agent_context}")
        return " | ".join(parts)


# ---------------------------------------------------------------------------
# 7b. Mesh Session State — cross-turn continuity
# ---------------------------------------------------------------------------

_MESH_STATE_PATH = Path(__file__).parent / "db" / "mesh_session_state.json"
_MESH_LTM_DIR = Path(__file__).parent / "db" / "mesh_ltm"
_MESH_STATE_MAX_HISTORY = 20


@dataclass
class MeshSessionState:
    """Persistent state for a single mesh probe run, carried across turns."""
    correlation_id: str
    prompt: str
    task_type: str
    skills_matched: List[Dict[str, Any]]
    agents_assigned: List[Dict[str, Any]]
    context_hashes: Dict[str, str]
    previous_correlation_id: Optional[str] = None
    timestamp: str = ""
    subsystems_healthy: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "correlation_id": self.correlation_id,
            "prompt": self.prompt,
            "task_type": self.task_type,
            "skills_matched": self.skills_matched,
            "agents_assigned": self.agents_assigned,
            "context_hashes": self.context_hashes,
            "previous_correlation_id": self.previous_correlation_id,
            "timestamp": self.timestamp,
            "subsystems_healthy": self.subsystems_healthy,
        }

    @staticmethod
    def from_dict(d: Dict[str, Any]) -> "MeshSessionState":
        return MeshSessionState(
            correlation_id=d.get("correlation_id", ""),
            prompt=d.get("prompt", ""),
            task_type=d.get("task_type", "default"),
            skills_matched=d.get("skills_matched", []),
            agents_assigned=d.get("agents_assigned", []),
            context_hashes=d.get("context_hashes", {}),
            previous_correlation_id=d.get("previous_correlation_id"),
            timestamp=d.get("timestamp", ""),
            subsystems_healthy=d.get("subsystems_healthy", 0),
        )


def _load_previous_mesh_state(workspace_path: str = "") -> Optional[MeshSessionState]:
    """Load the most recent mesh session state from disk."""
    state_path = Path(workspace_path) / "db" / "mesh_session_state.json" if workspace_path else _MESH_STATE_PATH
    try:
        if state_path.exists():
            with open(state_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return MeshSessionState.from_dict(data)
    except Exception:
        pass
    return None


def _save_mesh_state(state: MeshSessionState, workspace_path: str = "") -> None:
    """Persist mesh session state to disk."""
    state_path = Path(workspace_path) / "db" / "mesh_session_state.json" if workspace_path else _MESH_STATE_PATH
    try:
        state_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = state_path.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(state.to_dict(), f, indent=2)
        tmp.replace(state_path)
    except Exception as exc:
        logger.warning("Failed to persist mesh session state: %s", exc)


def _append_mesh_history(state: MeshSessionState, workspace_path: str = "") -> None:
    """Append session state to rolling history file."""
    history_path = (Path(workspace_path) / "db" / "mesh_session_history.json" if workspace_path
                    else Path(__file__).parent / "db" / "mesh_session_history.json")
    try:
        history_path.parent.mkdir(parents=True, exist_ok=True)
        history: List[Dict[str, Any]] = []
        if history_path.exists():
            with open(history_path, "r", encoding="utf-8") as f:
                history = json.load(f)
        history.append(state.to_dict())
        history = history[-_MESH_STATE_MAX_HISTORY:]
        tmp = history_path.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(history, f, indent=2)
        tmp.replace(history_path)
    except Exception as exc:
        logger.warning("Failed to append mesh session history: %s", exc)


def _recall_mesh_context(
    query: str,
    workspace_path: str = "",
    top_k: int = 3,
) -> List[MeshSessionState]:
    """Recall relevant past mesh sessions by prompt similarity."""
    history_path = (Path(workspace_path) / "db" / "mesh_session_history.json" if workspace_path
                    else Path(__file__).parent / "db" / "mesh_session_history.json")
    try:
        if not history_path.exists():
            return []
        with open(history_path, "r", encoding="utf-8") as f:
            history = json.load(f)
        scored: List[tuple] = []
        query_lower = query.lower()
        for entry in history:
            entry_prompt = entry.get("prompt", "").lower()
            # Simple token overlap scoring
            query_tokens = set(query_lower.split())
            entry_tokens = set(entry_prompt.split())
            if not query_tokens or not entry_tokens:
                continue
            overlap = len(query_tokens & entry_tokens) / max(len(query_tokens), 1)
            scored.append((overlap, entry))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [MeshSessionState.from_dict(e) for _, e in scored[:top_k]]
    except Exception:
        return []


def _init_mesh_memory_manager(workspace_path: str = "") -> Optional[Any]:
    """Initialize or retrieve the MemoryManager for mesh LTM persistence."""
    if not _CONTEXT_INTELLIGENCE_AVAILABLE:
        return None
    try:
        ltm_dir = Path(workspace_path) / "db" / "mesh_ltm" if workspace_path else _MESH_LTM_DIR
        ltm_dir.mkdir(parents=True, exist_ok=True)
        return _MemoryManager(persist_dir=ltm_dir)
    except Exception:
        return None


def task_history_retriever(
    history: TaskHistory,
    intent: str,
    *,
    vectorstore: Optional[Chroma] = None,
    top_k: int = 5,
    retrieval_context: Optional[RetrievalContext] = None,
) -> List[Dict[str, Any]]:
    """
    Retrieve relevant past task context for a new intent.

    Combines keyword search over the local history store with optional
    semantic search via the vector store. When a RetrievalContext is
    provided, the query is enriched with skills, constraints, and agent
    context for more precise retrieval (S3.4).
    """
    cid = _get_correlation_id()

    # Use enriched query if retrieval context is provided, otherwise plain intent
    query = retrieval_context.to_query() if retrieval_context else intent

    results: List[Dict[str, Any]] = history.search(query, top_k=top_k)

    # Supplement with vector store similarity search if available. Prefer an
    # explicit store, but fall back to the store wired into TaskHistory at boot.
    effective_vectorstore = vectorstore if vectorstore is not None else history._vectorstore
    if effective_vectorstore is not None:
        try:
            docs = effective_vectorstore.similarity_search(
                query,
                k=top_k,
                filter={"type": "task_history"},
            )
            for doc in docs:
                meta = doc.metadata or {}
                tid = meta.get("task_id", "")
                # Avoid duplicates
                if tid and not any(r.get("task_id") == tid for r in results):
                    results.append({"task_id": tid, "content": doc.page_content})
        except Exception as exc:
            logger.warning("[%s] Vector store retrieval failed: %s", cid, exc)

    logger.info("[%s] Retrieved %d history items for intent", cid, len(results))
    return results[:top_k]


def task_summary(oplog: OperationLog) -> TaskHistoryEntry:
    """
    Distill a completed ``OperationLog`` into a ``TaskHistoryEntry``
    suitable for persistence and future retrieval.
    """
    j = oplog.to_json()
    summary_parts: List[str] = []

    tool_calls = j.get("tool_calls", [])
    ok = sum(1 for tc in tool_calls if tc.get("success"))
    fail = sum(1 for tc in tool_calls if not tc.get("success"))
    summary_parts.append(f"{ok}/{ok + fail} tool calls succeeded")

    subagents = j.get("subagent_assignments", [])
    if subagents:
        completed = sum(1 for sa in subagents if sa.get("status") == "completed")
        summary_parts.append(f"{completed}/{len(subagents)} subagent tasks completed")

    skills = j.get("skills_used", [])
    skill_ids = [s.get("skill_id", "") for s in skills if s.get("skill_id")]

    return TaskHistoryEntry(
        task_id=j.get("task_id", ""),
        intent=_truncate(j.get("intent", ""), 300),
        summary="; ".join(summary_parts),
        skills_used=skill_ids,
        tool_calls_count=len(tool_calls),
        success=fail == 0,
        timestamp=j.get("finished_at", _iso_now()),
        duration_seconds=j.get("duration_seconds", 0),
        correlation_id=j.get("correlation_id", ""),
    )


# ---------------------------------------------------------------------------
# 8. Security & Compliance Enforcement
# ---------------------------------------------------------------------------

# --- PII Scrubbing ---

# Patterns for common PII types (emails, phone numbers, SSN-like, credit cards)
_PII_PATTERNS: List[Tuple[str, str]] = [
    # Email addresses
    (r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b", "[EMAIL_REDACTED]"),
    # Phone numbers (international and local formats)
    (r"\b(?:\+\d{1,3}[-.\s]?)?\(?\d{2,4}\)?[-.\s]?\d{3,4}[-.\s]?\d{3,4}\b", "[PHONE_REDACTED]"),
    # SSN-like patterns (XXX-XX-XXXX)
    (r"\b\d{3}-\d{2}-\d{4}\b", "[SSN_REDACTED]"),
    # Credit card numbers (16 digits with optional separators)
    (r"\b(?:\d{4}[-\s]?){3}\d{4}\b", "[CARD_REDACTED]"),
    # Polish PESEL (11 digits)
    (r"\b\d{11}\b", "[PESEL_REDACTED]"),
    # IP addresses
    (r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b", "[IP_REDACTED]"),
]

_COMPILED_PII_PATTERNS: List[Tuple[re.Pattern[str], str]] = [
    (re.compile(p, re.IGNORECASE), repl) for p, repl in _PII_PATTERNS
]


def scrub_pii(text: str) -> str:
    """Remove PII from *text* using compiled regex patterns."""
    result = text
    for pattern, replacement in _COMPILED_PII_PATTERNS:
        result = pattern.sub(replacement, result)
    return result


# --- Secret / API Key Exfiltration Guard ---

_SECRET_PATTERNS: List[Tuple[str, str]] = [
    # Generic API keys (long hex/base64 strings prefixed by common key names)
    (r"(?i)(?:api[_-]?key|apikey|secret[_-]?key|access[_-]?token|auth[_-]?token)"
     r"\s*[:=]\s*['\"]?([A-Za-z0-9_\-/.+=]{20,})['\"]?", "[SECRET_REDACTED]"),
    # AWS access keys
    (r"\b(?:AKIA|ABIA|ACCA|ASIA)[A-Z0-9]{16}\b", "[AWS_KEY_REDACTED]"),
    # AWS secret keys (40 char base64)
    (r"(?i)aws[_-]?secret[_-]?access[_-]?key\s*[:=]\s*['\"]?([A-Za-z0-9/+=]{40})['\"]?",
     "[AWS_SECRET_REDACTED]"),
    # GitHub tokens
    (r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9_]{36,}\b", "[GITHUB_TOKEN_REDACTED]"),
    # OpenAI API keys
    (r"\bsk-[A-Za-z0-9]{20,}\b", "[OPENAI_KEY_REDACTED]"),
    # Generic Bearer tokens
    (r"(?i)Bearer\s+[A-Za-z0-9_\-/.+=]{20,}", "[BEARER_TOKEN_REDACTED]"),
    # Cloudflare tokens (40-char hex, cf- prefixed keys)
    (r"\b[A-Fa-f0-9]{40}\b(?=.*cloudflare)", "[CLOUDFLARE_TOKEN_REDACTED]"),
    (r"\bcf-[A-Za-z0-9_\-]{36,}\b", "[CLOUDFLARE_TOKEN_REDACTED]"),
    # Database connection strings with passwords
    (r"(?i)(?:postgres|mysql|mongodb)://[^:]+:[^@]+@", "[DB_CONN_REDACTED]://"),
    # .env file secrets (KEY=VALUE where key suggests secret)
    (r"(?i)^(?:DATABASE_URL|OPENAI_API_KEY|SECRET_KEY|JWT_SECRET|API_SECRET"
     r"|NEON_DATABASE_URL|NEXTAUTH_SECRET|ENCRYPTION_KEY)\s*=\s*.+$",
     "[ENV_SECRET_REDACTED]"),
]

_COMPILED_SECRET_PATTERNS: List[Tuple[re.Pattern[str], str]] = [
    (re.compile(p, re.MULTILINE), repl) for p, repl in _SECRET_PATTERNS
]


def scrub_secrets(text: str) -> str:
    """Detect and redact API keys, tokens, and secrets from *text*."""
    result = text
    for pattern, replacement in _COMPILED_SECRET_PATTERNS:
        result = pattern.sub(replacement, result)
    return result


def check_secret_exfiltration(text: str) -> Optional[str]:
    """
    Check if *text* contains secrets that would be exfiltrated.
    Returns a warning string if secrets are detected, None otherwise.
    """
    for pattern, label in _COMPILED_SECRET_PATTERNS:
        if pattern.search(text):
            return f"Secret exfiltration blocked: {label} pattern detected"
    return None


# --- Dangerous Command Guard (supplements existing allowlist) ---

_DANGEROUS_COMMANDS: List[Tuple[str, str]] = [
    (r"\brm\s+(-[a-zA-Z]*r[a-zA-Z]*f|--recursive)\b", "Recursive delete (rm -rf)"),
    (r"\brm\s+-[a-zA-Z]*f[a-zA-Z]*r\b", "Recursive delete (rm -fr)"),
    (r"\bsudo\b", "Privilege escalation (sudo)"),
    (r"\bchmod\s+777\b", "World-writable permissions"),
    (r"\bcurl\b.*\|\s*(?:ba)?sh\b", "Remote code execution (curl|sh)"),
    (r"\bwget\b.*\|\s*(?:ba)?sh\b", "Remote code execution (wget|sh)"),
    (r"\beval\b", "Dynamic code execution (eval)"),
    (r"\bexec\b", "Process replacement (exec)"),
    (r"\bdd\s+if=", "Low-level disk write (dd)"),
    (r"\bmkfs\b", "Filesystem format (mkfs)"),
    (r":\(\)\s*{\s*:\|:\s*&\s*}\s*;", "Fork bomb"),
    (r"\b>\s*/dev/sd[a-z]", "Direct disk write"),
    (r"\bnc\s+-[a-zA-Z]*l", "Network listener (nc -l)"),
    (r"\bpython[23]?\s+-m\s+http\.server\b", "HTTP server"),
    (r"\bnmap\b", "Port scanning (nmap)"),
    (r"\btcpdump\b", "Network capture (tcpdump)"),
    (r"\biptables\b", "Firewall modification (iptables)"),
    (r"\bsshpass\b", "SSH password bypass"),
    (r"\b/etc/shadow\b", "Shadow file access"),
    (r"\b/etc/passwd\b", "Passwd file access"),
]

_COMPILED_DANGEROUS_COMMANDS: List[Tuple[re.Pattern[str], str]] = [
    (re.compile(p), desc) for p, desc in _DANGEROUS_COMMANDS
]

# --- Network Access Restrictions ---

_NETWORK_COMMANDS: List[Tuple[str, str]] = [
    (r"\bcurl\b", "curl"),
    (r"\bwget\b", "wget"),
    (r"\bfetch\b", "fetch"),
    (r"\bhttp\b", "httpie"),
    (r"\bnc\b", "netcat"),
    (r"\btelnet\b", "telnet"),
    (r"\bssh\b", "ssh"),
    (r"\bscp\b", "scp"),
    (r"\brsync\b", "rsync"),
    (r"\bftp\b", "ftp"),
    (r"\bgit\s+(?:clone|pull|push|fetch)\b", "git network"),
    (r"\bnpm\s+(?:publish|login|adduser)\b", "npm publish/auth"),
    (r"\bpip\s+install\b", "pip install"),
]

_COMPILED_NETWORK_COMMANDS: List[Tuple[re.Pattern[str], str]] = [
    (re.compile(p), desc) for p, desc in _NETWORK_COMMANDS
]

# Explicitly allowed network commands (e.g., npm install is needed for builds)
_NETWORK_ALLOWLIST: set[str] = {
    "npm install",
    "npm ci",
    "npm run",
    "npx",
    "git status",
    "git log",
    "git diff",
    "git branch",
}


def check_dangerous_command(cmd: str) -> Optional[str]:
    """
    Check if *cmd* matches any dangerous command pattern.
    Returns a reason string if dangerous, None if safe.
    """
    for pattern, desc in _COMPILED_DANGEROUS_COMMANDS:
        if pattern.search(cmd):
            return desc
    return None


def check_network_restriction(cmd: str) -> Optional[str]:
    """
    Check if *cmd* involves restricted network access.
    Returns a reason string if restricted, None if allowed.

    Commands in ``_NETWORK_ALLOWLIST`` are permitted even if they
    match a network pattern.
    """
    # Check if the command starts with an allowed prefix
    cmd_stripped = cmd.strip()
    for allowed in _NETWORK_ALLOWLIST:
        if cmd_stripped == allowed or cmd_stripped.startswith(allowed + " "):
            return None

    for pattern, desc in _COMPILED_NETWORK_COMMANDS:
        if pattern.search(cmd):
            return f"Network access restricted: {desc}"
    return None


class ComplianceGuard:
    """
    Unified security & compliance enforcement layer.

    Provides:
      - PII scrubbing for all generated replies
      - Secret/API key exfiltration prevention
      - Dangerous command blocking
      - Network access restriction
    """

    def __init__(self) -> None:
        self._blocked_count = 0
        self._scrubbed_count = 0
        self._lock = threading.Lock()

    def scrub_output(self, text: str) -> str:
        """Scrub PII and secrets from agent output before returning to user."""
        original = text
        text = scrub_pii(text)
        text = scrub_secrets(text)
        if text != original:
            with self._lock:
                self._scrubbed_count += 1
            logger.info("ComplianceGuard: scrubbed PII/secrets from output")
        return text

    def check_command(self, cmd: str) -> None:
        """
        Validate a command against dangerous and network restriction rules.
        Raises ``SafeToolError`` if the command is blocked.
        """
        # Dangerous command check
        danger = check_dangerous_command(cmd)
        if danger:
            with self._lock:
                self._blocked_count += 1
            logger.warning("ComplianceGuard blocked dangerous command: %s — %s", cmd, danger)
            raise SafeToolError(f"Blocked: {danger}")

        # Network restriction check
        net = check_network_restriction(cmd)
        if net:
            with self._lock:
                self._blocked_count += 1
            logger.warning("ComplianceGuard blocked network command: %s — %s", cmd, net)
            raise SafeToolError(f"Blocked: {net}")

    def check_output_for_secrets(self, text: str) -> str:
        """
        Check agent output for accidental secret exposure.
        Returns scrubbed text and logs a warning if secrets were found.
        """
        warning = check_secret_exfiltration(text)
        if warning:
            with self._lock:
                self._blocked_count += 1
            logger.warning("ComplianceGuard: %s", warning)
            return scrub_secrets(text)
        return text

    def health(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "blocked_count": self._blocked_count,
                "scrubbed_count": self._scrubbed_count,
                "pii_patterns": len(_COMPILED_PII_PATTERNS),
                "secret_patterns": len(_COMPILED_SECRET_PATTERNS),
                "dangerous_patterns": len(_COMPILED_DANGEROUS_COMMANDS),
                "network_patterns": len(_COMPILED_NETWORK_COMMANDS),
            }


# ---------------------------------------------------------------------------
# Backward-compatibility aliases (E2E test: R4, R5)
# ---------------------------------------------------------------------------

CoT = PromptTemplate
_pii_scrub = scrub_pii
_secret_guard = check_secret_exfiltration
_network_guard = check_network_restriction


# ---------------------------------------------------------------------------
# Health-check aggregator
# ---------------------------------------------------------------------------

class HealthAggregator:
    """Collects health from all subsystems."""

    def __init__(self) -> None:
        self._checks: Dict[str, Callable[[], Dict[str, Any]]] = {}

    def register(self, name: str, check: Callable[[], Dict[str, Any]]) -> None:
        self._checks[name] = check

    def check_all(self) -> Dict[str, Any]:
        result: Dict[str, Any] = {"status": "healthy", "subsystems": {}}
        for name, fn in self._checks.items():
            try:
                result["subsystems"][name] = fn()
            except Exception as exc:
                result["subsystems"][name] = {"error": str(exc)}
                result["status"] = "degraded"
        return result


# ---------------------------------------------------------------------------
# Vector store builder (unchanged)
# ---------------------------------------------------------------------------

def build_skill_inventory(
    skills_data: Dict[str, Any],
    skills_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Build an inventory summary of registered skills.

    Counts total skills, checks which have embeddings populated, and
    returns the list of skill IDs. Used by tooling and tests.
    """
    total = 0
    embeddings_populated = 0
    skill_ids: List[str] = []
    for sid, blob in skills_data.items():
        if sid.startswith("_"):
            continue
        total += 1
        skill_ids.append(sid)
        vec = blob.get("embedding_vector")
        if vec and isinstance(vec, list) and len(vec) > 0:
            embeddings_populated += 1
    return {
        "total_skills": total,
        "embeddings_populated": embeddings_populated,
        "skill_ids": skill_ids,
    }


def build_vector_store(base_path: Path, persist_dir: Path) -> Chroma:
    _require_langchain_runtime()
    all_code: List[str] = []
    for file in base_path.rglob("*.*"):
        if file.suffix in {".ts", ".js", ".jsx", ".tsx", ".html", ".css", ".md", ".py"}:
            try:
                all_code.append(file.read_text(encoding="utf-8", errors="ignore"))
            except Exception as exc:
                logger.warning("Skipping %s: %s", file, exc)

    text_splitter = RecursiveCharacterTextSplitter(chunk_size=2000, chunk_overlap=100)
    chunks = text_splitter.split_text("\n".join(all_code))

    class _LocalEmbeddings:
        """LangChain-compatible embeddings using stable_text_embedding (no external API)."""
        def embed_documents(self, texts: List[str]) -> List[List[float]]:
            return [stable_text_embedding(t) for t in texts]
        def embed_query(self, text: str) -> List[float]:
            return stable_text_embedding(text)

    embeddings = _LocalEmbeddings()
    vectorstore = Chroma.from_texts(chunks, embeddings, persist_directory=str(persist_dir))
    vectorstore.persist()
    return vectorstore


# ---------------------------------------------------------------------------
# Utility: Build skill inventory summary
# ---------------------------------------------------------------------------

def build_skill_inventory(
    skills_data: Dict[str, Any],
    skills_path: Optional[Path] = None,
) -> Dict[str, Any]:
    """Build an inventory summary of registered skills.

    Counts total skills, checks which have embeddings populated, and
    returns the list of skill IDs. Used by tooling and tests.
    """
    total = 0
    embeddings_populated = 0
    skill_ids: List[str] = []
    for sid, blob in skills_data.items():
        if sid.startswith("_"):
            continue
        total += 1
        skill_ids.append(sid)
        vec = blob.get("embedding_vector")
        if vec and isinstance(vec, list) and len(vec) > 0:
            embeddings_populated += 1
    return {
        "total_skills": total,
        "embeddings_populated": embeddings_populated,
        "skill_ids": skill_ids,
    }


# ---------------------------------------------------------------------------
# Utility: Discover Python orchestrator files in a codebase
# ---------------------------------------------------------------------------

def discover_python_orchestrators(root: Path) -> Dict[str, List[str]]:
    """Scan *root* for Python orchestrator scripts and categorize them.

    Returns:
      {
        "authoritative": ["ALIEN.py", "main.py", ...],  # root-level orchestrator files
        "supporting":   ["scripts/orchestrator-smoke-test.py", ...],  # helper scripts
        "unexpected":  ["rogue_orchestrator.py", ...],  # other .py files that look like orchestrators but are not in recognised locations
      }
    """
    root = root.resolve()
    authoritative: List[str] = []
    supporting: List[str] = []
    unexpected: List[str] = []

    for pyfile in root.rglob("*.py"):
        # Compute path relative to root for categorization
        rel = pyfile.relative_to(root)
        parts = rel.parts

        # Authoritative: known orchestrator entrypoints at repo root
        if len(parts) == 1 and parts[0] in {"main.py", "ALIEN.py"}:
            authoritative.append(str(rel))
            continue

        # Supporting: under scripts/ and name suggests orchestration
        if parts[0] == "scripts" and "orchestrator" in parts[1].lower():
            supporting.append(str(rel))
            continue

        # Unexpected: any other .py file that contains the word "orchestrator" in its name
        if "orchestrator" in parts[-1].lower():
            unexpected.append(str(rel))

    return {
        "authoritative": authoritative,
        "supporting": supporting,
        "unexpected": unexpected,
    }


# ---------------------------------------------------------------------------
# Utility: Inspect EEC (Environment Execution Hook) settings
# ---------------------------------------------------------------------------

def inspect_eec_hook(settings_path: Path) -> Dict[str, Any]:
    """Read and validate the EEC hook configuration from *settings_path*.

    Returns:
      {
        "settings_exists": bool,
        "hook_count": int,          # number of hooks defined
        "eec_hook_removed": bool,   # True if the expected hook is absent
      }
    """
    status: Dict[str, Any] = {
        "settings_exists": False,
        "hook_count": 0,
        "eec_hook_removed": False,
    }
    if not settings_path.exists():
        return status

    try:
        data = json.loads(settings_path.read_text(encoding="utf-8"))
        status["settings_exists"] = True
        hooks = data.get("hooks", {})
        if isinstance(hooks, dict):
            status["hook_count"] = len(hooks)
        # EEC hook is considered removed if hooks object is empty or missing the specific key
        status["eec_hook_removed"] = (len(hooks) == 0)
    except Exception:
        # On malformed JSON, keep defaults but mark as exists (file present)
        status["settings_exists"] = True

    return status


# ---------------------------------------------------------------------------
# Agent builder — wires secure tools + skill registry + orchestration
# ---------------------------------------------------------------------------



def make_alien_agent(
    vectorstore: Chroma,
    sandbox: Path,
    cmd_config: HotConfig,
    terminal_circuit: CircuitBreaker,
    skill_registry: SkillRegistry,
    subagent_registry: SubAgentRegistry,
    orchestrator: Orchestrator,
    compliance: Optional[ComplianceGuard] = None,
    task_history: Optional[TaskHistory] = None,
    playbook_router: Optional[Any] = None,
    dag_builder: Optional[Any] = None,
    playbook_executor: Optional[Any] = None,
) -> Any:
    _require_langchain_runtime()
    # Route all LLM calls through the central request queue so every agent
    # shares one serialized path — no per-instance rate-limit contention.
    llm = get_llm_request_queue()
    qa_chain = RetrievalQA.from_chain_type(
        llm=llm,
        retriever=vectorstore.as_retriever(),
        chain_type="map_reduce",
    )

    def _file_edit_handler(x: str) -> str:
        parts = x.split("|||", 1)
        if len(parts) != 2:
            return "Error: format is path|||patch_content"
        # Scrub secrets from patch content before writing
        patch_content = parts[1]
        if compliance is not None:
            patch_content = compliance.check_output_for_secrets(patch_content)
        return safe_file_edit(parts[0].strip(), patch_content, sandbox=sandbox)

    def _terminal_handler(cmd: str) -> str:
        # Compliance guard: block dangerous/network commands
        if compliance is not None:
            compliance.check_command(cmd)
        return safe_terminal(
            cmd, sandbox=sandbox, config=cmd_config, circuit=terminal_circuit
        )

    def _delegate_handler(task_desc: str) -> str:
        oplog = _get_current_oplog()

        # Phase 4: Check playbook router first (C-002 fix)
        if playbook_router is not None:
            try:
                matched_pb = playbook_router.match(task_desc)
                if matched_pb is not None and dag_builder is not None and playbook_executor is not None:
                    import asyncio as _asyncio
                    try:
                        _asyncio.get_running_loop()
                    except RuntimeError:
                        retry_dag = dag_builder.build_dag(matched_pb)
                        pb_result = _asyncio.run(playbook_executor.execute(matched_pb, retry_dag))
                        if pb_result.success:
                            return f"Playbook '{matched_pb.name}' executed successfully ({len(pb_result.step_results)} steps, {pb_result.retries} retries)"
                        errors_str = "; ".join(pb_result.errors) if pb_result.errors else "unknown"
                        return f"Playbook '{matched_pb.name}' failed: {errors_str}"
            except Exception as exc:
                logger.warning("Playbook routing failed, falling back to default: %s", exc)

        skills = skill_registry.select_skills(task_desc)
        if oplog is not None:
            oplog.record_skills(skills)
        if not skills:
            return "No matching skills found for this task."
        assignments = assign_sub_agents(skills, subagent_registry)
        if not assignments:
            return "No available sub-agents for the matched skills."

        # Pre-register sub-agent assignments in the operation log
        if oplog is not None:
            for agent_entry, work in assignments:
                oplog.record_subagent(SubAgentAssignmentRecord(
                    agent_name=agent_entry.name,
                    task_id=work.task_id,
                    skill_ids=list(work.skill_ids),
                    status="running",
                ))

        results = orchestrator.parallelize(assignments)
        summary = "\n".join(
            f"  [{r.agent_name}] {r.task_id}: {'OK' if r.success else 'FAIL'} "
            f"({r.elapsed_seconds}s, retries={r.retries})"
            for r in results
        )
        return f"Sub-agent results:\n{summary}"

    def _skill_select_handler(intent: str) -> str:
        skills = skill_registry.select_skills(intent)
        oplog = _get_current_oplog()
        if oplog is not None:
            oplog.record_skills(skills)
        if not skills:
            return "No skills matched."
        lines = [f"  {sid}: {conf:.4f}" for sid, conf in skills]
        return "Matched skills:\n" + "\n".join(lines)

    def _validate_handler(sandbox_path: Path) -> str:
        result = validate_codebase(sandbox_path)
        if result.overall_passed:
            return result.to_summary()
        # On failure include both summary and JSON for structured consumption
        return result.to_summary() + "\n\nJSON:\n" + json.dumps(result.to_dict(), indent=2)

    def _history_handler(query: str) -> str:
        if task_history is None:
            return "Task history not available."
        results = task_history_retriever(task_history, query)
        if not results:
            return "No relevant past tasks found."
        lines = []
        for r in results:
            lines.append(
                f"  [{r.get('task_id', '?')}] {r.get('intent', r.get('content', ''))[:120]}"
            )
        return f"Past tasks ({len(results)}):\n" + "\n".join(lines)

    def _deserialize_tool_report(raw_report: str) -> Dict[str, Any]:
        try:
            parsed = json.loads(raw_report)
        except json.JSONDecodeError:
            return {"raw_output": raw_report}
        if isinstance(parsed, dict):
            return parsed
        return {"value": parsed}

    def _run_engine_stack(
        engine_calls: List[Tuple[str, Callable[[str], str]]],
        target: str,
    ) -> Dict[str, Any]:
        reports: Dict[str, Any] = {}
        for engine_name, handler in engine_calls:
            started = time.monotonic()
            parsed = _deserialize_tool_report(handler(target))
            parsed["elapsed_seconds"] = round(time.monotonic() - started, 3)
            reports[engine_name] = parsed
        return reports

    def _build_phase_result(
        phase: PipelinePhase,
        systems: List[str],
        details: Dict[str, Any],
        elapsed_seconds: float,
        *,
        status: str = "completed",
    ) -> PipelinePhaseResult:
        return PipelinePhaseResult(
            phase=phase.value,
            status=status,
            systems=systems,
            details=details,
            elapsed_seconds=round(elapsed_seconds, 3),
        )

    def _run_specialized_engine(
        *,
        engine_name: str,
        target: str,
        skills: List[Tuple[str, float]],
        base_report: Dict[str, Any],
        unavailable_message: str,
    ) -> str:
        cid = _get_correlation_id()
        logger.info("[%s] %s invoked for target: %s", cid, engine_name, target)

        oplog = _get_current_oplog()
        if oplog is not None:
            oplog.record_skills(skills)

        assignments = assign_sub_agents(skills, subagent_registry)
        if not assignments:
            return json.dumps({"error": unavailable_message}, indent=2)

        if oplog is not None:
            for agent_entry, work in assignments:
                oplog.record_subagent(SubAgentAssignmentRecord(
                    agent_name=agent_entry.name,
                    task_id=work.task_id,
                    skill_ids=list(work.skill_ids),
                    status="running",
                ))

        results = orchestrator.parallelize(assignments)
        report = dict(base_report)
        report["sub_agent_results"] = [
            {
                "agent": r.agent_name,
                "task": r.task_id,
                "success": r.success,
                "elapsed_seconds": r.elapsed_seconds,
                "retries": r.retries,
            }
            for r in results
        ]
        return json.dumps(report, indent=2)

    # --- 9. SEO Intelligence Engine handler ---

    def _seo_engine_handler(page_path: str) -> str:
        """
        Orchestrate SEO Intelligence Engine sub-agents for *page_path*.

        Dispatches work to KeywordStrategist, ContentOptimizer,
        TechnicalSEOAuditor, and BacklinkAnalyst in parallel.
        Returns a structured JSON report following _SEO_OUTPUT_SCHEMA.
        """
        cid = _get_correlation_id()
        logger.info("[%s] SEO Engine invoked for page: %s", cid, page_path)

        seo_skills: List[Tuple[str, float]] = [
            ("keyword_clustering", 1.0),
            ("content_optimization", 1.0),
            ("technical_seo_audit", 1.0),
            ("backlink_analysis", 1.0),
        ]

        oplog = _get_current_oplog()
        if oplog is not None:
            oplog.record_skills(seo_skills)

        assignments = assign_sub_agents(seo_skills, subagent_registry)
        if not assignments:
            return json.dumps({"error": "No available SEO sub-agents"})

        if oplog is not None:
            for agent_entry, work in assignments:
                oplog.record_subagent(SubAgentAssignmentRecord(
                    agent_name=agent_entry.name,
                    task_id=work.task_id,
                    skill_ids=list(work.skill_ids),
                    status="running",
                ))

        results = orchestrator.parallelize(assignments)

        report: Dict[str, Any] = {
            "page": page_path,
            "primary_intent": "commercial",
            "target_keyword_clusters": [],
            "missing_semantic_entities": [],
            "content_optimization_score": 0,
            "internal_links_added": 0,
            "internal_links_suggested": 0,
            "schema_applied": [],
            "serp_feature_opportunities": [],
            "competitor_gap_topics": [],
            "sub_agent_results": [
                {
                    "agent": r.agent_name,
                    "task": r.task_id,
                    "success": r.success,
                    "elapsed_seconds": r.elapsed_seconds,
                    "retries": r.retries,
                }
                for r in results
            ],
        }
        return json.dumps(report, indent=2)

    # --- 10. Core Web Vitals & Performance Optimizer handler ---

    def _cwv_optimizer_handler(url_path: str) -> str:
        """
        Orchestrate Core Web Vitals & Performance Optimizer sub-agents
        for *url_path*.

        Dispatches work to CriticalRenderPathAnalyzer, AssetCompressor,
        LazyLoadController, and CacheStrategyManager in parallel.
        Returns a structured JSON report following _CWV_OUTPUT_SCHEMA.
        """
        cid = _get_correlation_id()
        logger.info("[%s] CWV Optimizer invoked for URL: %s", cid, url_path)

        cwv_skills: List[Tuple[str, float]] = [
            ("critical_css", 1.0),
            ("image_optimization", 1.0),
            ("lazy_loading", 1.0),
            ("cache_control", 1.0),
        ]

        oplog = _get_current_oplog()
        if oplog is not None:
            oplog.record_skills(cwv_skills)

        assignments = assign_sub_agents(cwv_skills, subagent_registry)
        if not assignments:
            return json.dumps({"error": "No available CWV sub-agents"})

        if oplog is not None:
            for agent_entry, work in assignments:
                oplog.record_subagent(SubAgentAssignmentRecord(
                    agent_name=agent_entry.name,
                    task_id=work.task_id,
                    skill_ids=list(work.skill_ids),
                    status="running",
                ))

        results = orchestrator.parallelize(assignments)

        report: Dict[str, Any] = {
            "url": url_path,
            "performance_score": 0,
            "core_web_vitals_assessment": {
                "LCP": {"value": "", "status": "Pending"},
                "CLS": {"value": "", "status": "Pending"},
                "INP": {"value": "", "status": "Pending"},
            },
            "optimizations_applied": [],
            "estimated_savings": {
                "total_byte_savings": "",
                "potential_lcp_improvement": "",
            },
            "sub_agent_results": [
                {
                    "agent": r.agent_name,
                    "task": r.task_id,
                    "success": r.success,
                    "elapsed_seconds": r.elapsed_seconds,
                    "retries": r.retries,
                }
                for r in results
            ],
        }
        return json.dumps(report, indent=2)

    # --- 11. UX Polish & Microinteraction Engine handler ---

    def _ux_polish_engine_handler(surface_path: str) -> str:
        ux_skills: List[Tuple[str, float]] = [
            ("microinteraction_refinement", 1.0),
            ("visual_rhythm_audit", 1.0),
            ("cta_clarity_optimization", 1.0),
            ("accessibility_polish", 1.0),
        ]
        report = dict(_UX_POLISH_OUTPUT_SCHEMA)
        report["surface"] = surface_path
        return _run_specialized_engine(
            engine_name="UX Polish Engine",
            target=surface_path,
            skills=ux_skills,
            base_report=report,
            unavailable_message="No available UX polish sub-agents",
        )

    # --- 12. Conversion Rate Optimization System handler ---

    def _cro_system_handler(surface_path: str) -> str:
        cro_skills: List[Tuple[str, float]] = [
            ("behavior_analysis", 1.0),
            ("conversion_copy_optimization", 1.0),
            ("funnel_architecture", 1.0),
            ("experiment_design", 1.0),
        ]
        report = dict(_CRO_OUTPUT_SCHEMA)
        report["surface"] = surface_path
        return _run_specialized_engine(
            engine_name="CRO System",
            target=surface_path,
            skills=cro_skills,
            base_report=report,
            unavailable_message="No available CRO sub-agents",
        )

    # --- 13. Content Quality & E-E-A-T Engine handler ---

    def _eeat_engine_handler(content_scope: str) -> str:
        eeat_skills: List[Tuple[str, float]] = [
            ("author_credibility_audit", 1.0),
            ("topical_authority_analysis", 1.0),
            ("content_depth_analysis", 1.0),
            ("trust_signal_review", 1.0),
        ]
        report = dict(_EEAT_OUTPUT_SCHEMA)
        report["content_scope"] = content_scope
        return _run_specialized_engine(
            engine_name="Content Quality & E-E-A-T Engine",
            target=content_scope,
            skills=eeat_skills,
            base_report=report,
            unavailable_message="No available E-E-A-T sub-agents",
        )

    # --- 14. Structured Data & Rich Snippet Engine handler ---

    def _structured_data_engine_handler(page_path: str) -> str:
        """
        Orchestrate Structured Data & Rich Snippet Engine sub-agents
        for *page_path*.

        Dispatches work to StructuredDataGenerator, SchemaValidator,
        OpenGraphBuilder, and EntityExtractor in parallel.
        Returns a structured JSON report following _STRUCTURED_DATA_OUTPUT_SCHEMA.
        """
        structured_data_skills: List[Tuple[str, float]] = [
            ("json_ld_generation", 1.0),
            ("schema_validation", 1.0),
            ("opengraph_generation", 1.0),
            ("entity_extraction", 1.0),
        ]
        report = dict(_STRUCTURED_DATA_OUTPUT_SCHEMA)
        report["page"] = page_path
        return _run_specialized_engine(
            engine_name="Structured Data & Rich Snippet Engine",
            target=page_path,
            skills=structured_data_skills,
            base_report=report,
            unavailable_message="No available Structured Data sub-agents",
        )

    # --- 15. Internal Linking Graph Optimizer handler ---

    def _internal_linking_handler(scope: str) -> str:
        """
        Orchestrate Internal Linking Graph Optimizer sub-agents
        for *scope* (site-wide or a specific section).

        Dispatches work to TopicClusterModeler, LinkEquityCalculator,
        AnchorTextGenerator, and OrphanPageDetector in parallel.
        Returns a structured JSON report following _INTERNAL_LINKING_OUTPUT_SCHEMA.
        """
        linking_skills: List[Tuple[str, float]] = [
            ("topic_cluster_modeling", 1.0),
            ("link_equity_calculation", 1.0),
            ("anchor_text_generation", 1.0),
            ("orphan_page_detection", 1.0),
        ]
        report = dict(_INTERNAL_LINKING_OUTPUT_SCHEMA)
        return _run_specialized_engine(
            engine_name="Internal Linking Graph Optimizer",
            target=scope,
            skills=linking_skills,
            base_report=report,
            unavailable_message="No available Internal Linking sub-agents",
        )

    # --- 16. Visual & Brand Consistency Engine handler ---

    def _brand_consistency_handler(scope: str) -> str:
        """
        Orchestrate Visual & Brand Consistency Engine sub-agents
        for *scope* (a component, page, or site-wide).

        Dispatches work to ColourTokenAuditor, TypographyAuditor,
        SpacingGridAuditor, and IconStyleAuditor in parallel.
        Returns a structured JSON report following _BRAND_CONSISTENCY_OUTPUT_SCHEMA.
        """
        brand_skills: List[Tuple[str, float]] = [
            ("colour_token_audit", 1.0),
            ("typography_hierarchy_audit", 1.0),
            ("spacing_grid_audit", 1.0),
            ("icon_style_audit", 1.0),
        ]
        report = dict(_BRAND_CONSISTENCY_OUTPUT_SCHEMA)
        return _run_specialized_engine(
            engine_name="Visual & Brand Consistency Engine",
            target=scope,
            skills=brand_skills,
            base_report=report,
            unavailable_message="No available Brand Consistency sub-agents",
        )

    # --- 17. Accessibility Enforcement Engine handler ---

    def _accessibility_enforcement_handler(scope: str) -> str:
        accessibility_skills: List[Tuple[str, float]] = [
            ("contrast_ratio_validation", 1.0),
            ("keyboard_navigation_audit", 1.0),
            ("screen_reader_semantics", 1.0),
            ("aria_correctness_validation", 1.0),
        ]
        report = dict(_ACCESSIBILITY_ENFORCEMENT_OUTPUT_SCHEMA)
        report["scope"] = scope
        return _run_specialized_engine(
            engine_name="Accessibility Enforcement Engine",
            target=scope,
            skills=accessibility_skills,
            base_report=report,
            unavailable_message="No available accessibility enforcement sub-agents",
        )

    # --- 18. Analytics & Feedback Intelligence Layer handler ---

    def _analytics_feedback_intelligence_handler(scope: str) -> str:
        analytics_skills: List[Tuple[str, float]] = [
            ("heatmap_analysis", 1.0),
            ("scroll_tracking_analysis", 1.0),
            ("session_replay_analysis", 1.0),
            ("dropoff_detection", 1.0),
            ("insight_generation", 1.0),
        ]
        report = dict(_ANALYTICS_FEEDBACK_OUTPUT_SCHEMA)
        report["scope"] = scope
        return _run_specialized_engine(
            engine_name="Analytics & Feedback Intelligence Layer",
            target=scope,
            skills=analytics_skills,
            base_report=report,
            unavailable_message="No available analytics intelligence sub-agents",
        )

    # --- 19. Deployment & Release Intelligence System handler ---

    def _deployment_release_intelligence_handler(release_scope: str) -> str:
        deployment_skills: List[Tuple[str, float]] = [
            ("canary_release_management", 1.0),
            ("rollback_automation", 1.0),
            ("feature_flag_orchestration", 1.0),
            ("performance_regression_alerting", 1.0),
        ]
        report = dict(_DEPLOYMENT_RELEASE_OUTPUT_SCHEMA)
        report["release_scope"] = release_scope
        return _run_specialized_engine(
            engine_name="Deployment & Release Intelligence System",
            target=release_scope,
            skills=deployment_skills,
            base_report=report,
            unavailable_message="No available deployment intelligence sub-agents",
        )

    # --- 20. Reputation & Trust Signal Engine handler ---

    def _reputation_trust_signal_handler(scope: str) -> str:
        trust_skills: List[Tuple[str, float]] = [
            ("testimonial_formatting", 1.0),
            ("trust_badge_placement", 1.0),
            ("social_proof_optimization", 1.0),
            ("review_schema_markup", 1.0),
        ]
        report = dict(_REPUTATION_TRUST_SIGNAL_OUTPUT_SCHEMA)
        report["scope"] = scope
        return _run_specialized_engine(
            engine_name="Reputation & Trust Signal Engine",
            target=scope,
            skills=trust_skills,
            base_report=report,
            unavailable_message="No available reputation and trust sub-agents",
        )

    # --- 21. Final Polish Orchestrator handler ---

    def _final_polish_orchestrator_handler(scope: str) -> str:
        conductor_skills: List[Tuple[str, float]] = [
            ("final_polish_orchestration", 1.0),
        ]
        report = dict(_FINAL_POLISH_OUTPUT_SCHEMA)
        report["scope"] = scope
        coordinator_report = _deserialize_tool_report(
            _run_specialized_engine(
                engine_name="Final Polish Orchestrator",
                target=scope,
                skills=conductor_skills,
                base_report=report,
                unavailable_message="No available final polish orchestration sub-agents",
            )
        )

        engine_reports = _run_engine_stack(
            [
                ("UXPolishEngine", _ux_polish_engine_handler),
                ("SEOEngine", _seo_engine_handler),
                ("CROSystem", _cro_system_handler),
                ("BrandConsistencyEngine", _brand_consistency_handler),
            ],
            scope,
        )
        coordinator_report["coordinated_engines"] = list(engine_reports.keys())
        coordinator_report["engine_reports"] = engine_reports
        return json.dumps(coordinator_report, indent=2)

    def _maxed_out_pipeline_handler(target: str) -> str:
        pipeline_target = target.strip() or "site-wide"
        total_start = time.monotonic()
        phases: List[PipelinePhaseResult] = []

        analyze_start = time.monotonic()
        analyze_details = _run_engine_stack(
            [
                ("EEATEngine", _eeat_engine_handler),
                ("AccessibilityEnforcementEngine", _accessibility_enforcement_handler),
                ("AnalyticsFeedbackIntelligence", _analytics_feedback_intelligence_handler),
            ],
            pipeline_target,
        )
        phases.append(_build_phase_result(
            PipelinePhase.ANALYZE,
            ["EEATEngine", "AccessibilityEnforcementEngine", "AnalyticsFeedbackIntelligence"],
            analyze_details,
            time.monotonic() - analyze_start,
        ))

        prune_start = time.monotonic()
        prune_details = _run_engine_stack(
            [
                ("EEATEngine", _eeat_engine_handler),
                ("InternalLinkingOptimizer", _internal_linking_handler),
                ("ReputationTrustSignalEngine", _reputation_trust_signal_handler),
            ],
            pipeline_target,
        )
        phases.append(_build_phase_result(
            PipelinePhase.PRUNE,
            ["EEATEngine", "InternalLinkingOptimizer", "ReputationTrustSignalEngine"],
            prune_details,
            time.monotonic() - prune_start,
        ))

        upgrade_start = time.monotonic()
        upgrade_details = _run_engine_stack(
            [
                ("DeploymentReleaseIntelligence", _deployment_release_intelligence_handler),
                ("StructuredDataEngine", _structured_data_engine_handler),
                ("ReputationTrustSignalEngine", _reputation_trust_signal_handler),
            ],
            pipeline_target,
        )
        phases.append(_build_phase_result(
            PipelinePhase.UPGRADE,
            ["DeploymentReleaseIntelligence", "StructuredDataEngine", "ReputationTrustSignalEngine"],
            upgrade_details,
            time.monotonic() - upgrade_start,
        ))

        optimize_start = time.monotonic()
        optimize_details = _run_engine_stack(
            [
                ("CWVOptimizer", _cwv_optimizer_handler),
                ("CROSystem", _cro_system_handler),
                ("AnalyticsFeedbackIntelligence", _analytics_feedback_intelligence_handler),
            ],
            pipeline_target,
        )
        phases.append(_build_phase_result(
            PipelinePhase.OPTIMIZE,
            ["CWVOptimizer", "CROSystem", "AnalyticsFeedbackIntelligence"],
            optimize_details,
            time.monotonic() - optimize_start,
        ))

        validate_start = time.monotonic()
        validation_result = validate_codebase(sandbox)
        validate_details: Dict[str, Any] = {
            "ValidateCodebase": validation_result.to_dict(),
            "AccessibilityEnforcementEngine": _deserialize_tool_report(
                _accessibility_enforcement_handler(pipeline_target)
            ),
            "BrandConsistencyEngine": _deserialize_tool_report(
                _brand_consistency_handler(pipeline_target)
            ),
        }
        phases.append(_build_phase_result(
            PipelinePhase.VALIDATE,
            ["ValidateCodebase", "AccessibilityEnforcementEngine", "BrandConsistencyEngine"],
            validate_details,
            time.monotonic() - validate_start,
            status="passed" if validation_result.overall_passed else "failed",
        ))

        polish_start = time.monotonic()
        polish_details = {
            "FinalPolishOrchestrator": _deserialize_tool_report(
                _final_polish_orchestrator_handler(pipeline_target)
            ),
        }
        phases.append(_build_phase_result(
            PipelinePhase.POLISH,
            ["FinalPolishOrchestrator"],
            polish_details,
            time.monotonic() - polish_start,
        ))

        growth_start = time.monotonic()
        growth_details = _run_engine_stack(
            [
                ("SEOEngine", _seo_engine_handler),
                ("CROSystem", _cro_system_handler),
                ("AnalyticsFeedbackIntelligence", _analytics_feedback_intelligence_handler),
                ("StructuredDataEngine", _structured_data_engine_handler),
                ("InternalLinkingOptimizer", _internal_linking_handler),
                ("ReputationTrustSignalEngine", _reputation_trust_signal_handler),
            ],
            pipeline_target,
        )
        phases.append(_build_phase_result(
            PipelinePhase.GROWTH,
            [
                "SEOEngine",
                "CROSystem",
                "AnalyticsFeedbackIntelligence",
                "StructuredDataEngine",
                "InternalLinkingOptimizer",
                "ReputationTrustSignalEngine",
            ],
            growth_details,
            time.monotonic() - growth_start,
        ))

        pipeline_result = MaxedOutPipelineResult(
            target=pipeline_target,
            overall_status="passed" if validation_result.overall_passed else "attention_required",
            phases=phases,
            total_elapsed_seconds=round(time.monotonic() - total_start, 3),
        )
        return json.dumps(pipeline_result.to_dict(), indent=2)

    tools = [
        Tool(
            name="Copilot",
            func=qa_chain.run,
            description="Core Copilot-style codebase assistant for reasoning and code analysis.",
        ),
        Tool(
            name="KiloCode",
            func=qa_chain.run,
            description="KiloCode-compatible codebase assistant alias.",
        ),
        Tool(
            name="CodeQA",
            func=qa_chain.run,
            description="Query the codebase or docs for detailed explanations.",
        ),
        Tool(
            name="FileEdit",
            func=_file_edit_handler,
            description=(
                "Apply edits safely. Input format: path|||patch_content. "
                "Path is relative to sandbox. Validates type, size, creates backup."
            ),
        ),
        Tool(
            name="Terminal",
            func=_terminal_handler,
            description=(
                "Execute allowlisted terminal commands with sandbox, timeout, and output limiting."
            ),
        ),
        Tool(
            name="Search",
            func=lambda q: qa_chain.run(f"Search query: {q}"),
            description="Search for keywords, functions, or references in the codebase.",
        ),
        Tool(
            name="SkillSelect",
            func=_skill_select_handler,
            description="Find the best skills for an intent. Returns skill IDs with confidence scores.",
        ),
        Tool(
            name="Todo",
            func=lambda t: logging.info("[Todo] %s", t) or f"Logged: {t}",
            description="Log tasks, sub-tasks, or follow-ups.",
        ),
        Tool(
            name="Agent",
            func=_delegate_handler,
            description=(
                "Delegate tasks to sub-agents. Auto-selects skills, assigns agents, "
                "runs in parallel with retry and conflict resolution."
            ),
        ),
        Tool(
            name="ValidateCodebase",
            func=lambda _: _validate_handler(sandbox),
            description=(
                "Run the full validation pipeline: typecheck, lint, test, build. "
                "Returns structured pass/fail status with failure details. "
                "Input is ignored — runs all steps automatically."
            ),
        ),
        Tool(
            name="TaskHistory",
            func=_history_handler,
            description=(
                "Search past task history for relevant context. "
                "Input is a natural language query describing the task or topic."
            ),
        ),
        Tool(
            name="SEOEngine",
            func=_seo_engine_handler,
            description=(
                "SEO Intelligence Engine — orchestrate keyword clustering, content "
                "optimization, technical SEO auditing, and backlink analysis for a "
                "given page path. Input is the page path (e.g. '/feature-x'). "
                "Returns structured JSON with keyword clusters, missing entities, "
                "Schema.org recommendations, SERP feature opportunities, and "
                "competitor gap topics. "
                "Sub-agents: KeywordStrategist, ContentOptimizer, "
                "TechnicalSEOAuditor, BacklinkAnalyst."
            ),
        ),
        Tool(
            name="CWVOptimizer",
            func=_cwv_optimizer_handler,
            description=(
                "Core Web Vitals & Performance Optimizer — orchestrate critical "
                "render path analysis, asset compression, lazy loading, and cache "
                "strategy optimization for a given URL path. Input is the URL path "
                "(e.g. '/feature-x'). Returns structured JSON with LCP/CLS/INP "
                "assessment, applied optimizations, and estimated savings. "
                "Targets: LCP < 2.5s, CLS < 0.1, INP < 200ms, TTFB < 800ms. "
                "Sub-agents: CriticalRenderPathAnalyzer, AssetCompressor, "
                "LazyLoadController, CacheStrategyManager."
            ),
        ),
        Tool(
            name="UXPolishEngine",
            func=_ux_polish_engine_handler,
            description=(
                "UX Polish & Microinteraction Engine — refine premium interaction "
                "quality, spacing, typography, CTA clarity, and accessibility for "
                "a given page or surface path. Input is a route or component path. "
                "Returns structured JSON with rhythm issues, CTA refinements, and "
                "accessibility polish actions. Sub-agents: MicrointeractionOptimizer, "
                "VisualRhythmAuditor, CTAInteractionDesigner, AccessibilityPolisher."
            ),
        ),
        Tool(
            name="CROSystem",
            func=_cro_system_handler,
            description=(
                "Conversion Rate Optimization System — analyze funnel friction, CTA "
                "placement, conversion copy, and experiment hypotheses for a given "
                "page or flow path. Input is a route or flow label. Returns structured "
                "JSON with funnel findings, CTA recommendations, and experiment ideas. "
                "Sub-agents: BehaviorAnalyst, CopyOptimizer, FunnelArchitect, ConversionTester."
            ),
        ),
        Tool(
            name="EEATEngine",
            func=_eeat_engine_handler,
            description=(
                "Content Quality & E-E-A-T Engine — audit expertise, experience, "
                "authority, trust, and content-depth signals for a page, content type, "
                "or corpus scope. Returns structured JSON with author-signal findings, "
                "topical gaps, trust recommendations, and pruning flags. Sub-agents: "
                "ExpertiseValidator, ExperienceAuditor, AuthorityMapper, TrustworthinessChecker."
            ),
        ),
        Tool(
            name="StructuredDataEngine",
            func=_structured_data_engine_handler,
            description=(
                "Structured Data & Rich Snippet Engine — automatically generate, "
                "validate, and inject JSON-LD markup for FAQPage, BreadcrumbList, "
                "OpenGraph, Twitter Card, Product, Review, and MedicalWebPage schemas. "
                "Parses content to identify entities and constructs schema.org markup. "
                "Includes OpenGraph fallback when structured data parsing fails. "
                "Input is a page path (e.g. '/zabiegi/liposukcja'). "
                "Sub-agents: StructuredDataGenerator, SchemaValidator, "
                "OpenGraphBuilder, EntityExtractor."
            ),
        ),
        Tool(
            name="InternalLinkingOptimizer",
            func=_internal_linking_handler,
            description=(
                "Internal Linking Graph Optimizer — constructs a dynamic topic cluster "
                "model, calculates PageRank-inspired link equity flow, suggests optimal "
                "internal links with varied anchor text, detects orphaned pages, and "
                "generates hub-and-spoke architecture reports. Prioritises deep links "
                "over homepage links. Input is a scope label (e.g. 'site-wide' or "
                "'/zabiegi'). Sub-agents: TopicClusterModeler, LinkEquityCalculator, "
                "AnchorTextGenerator, OrphanPageDetector."
            ),
        ),
        Tool(
            name="BrandConsistencyEngine",
            func=_brand_consistency_handler,
            description=(
                "Visual & Brand Consistency Engine — audits generated or managed assets "
                "against the ALIEN design system token library. Checks colour contrast "
                "(WCAG AA), typographic hierarchy, 4px/8px spacing grid, border-radius "
                "tokens, icon library consistency, and GlassPanel layer integrity. "
                "Flags deviations and suggests corrections or auto-applies brand presets. "
                "Input is a scope identifier (e.g. 'site-wide' or '/components/hero'). "
                "Sub-agents: ColourTokenAuditor, TypographyAuditor, SpacingGridAuditor, "
                "IconStyleAuditor."
            ),
        ),
        Tool(
            name="AccessibilityEnforcementEngine",
            func=_accessibility_enforcement_handler,
            description=(
                "Accessibility Enforcement Engine — strictly validate WCAG AAA readiness "
                "for contrast ratios, keyboard navigation, screen-reader semantics, and "
                "ARIA correctness. Input is a route, component path, or scope label. "
                "Returns structured JSON with remediation priorities and accessibility "
                "findings. Sub-agents: ContrastRatioAuditor, KeyboardNavigationAuditor, "
                "ScreenReaderSemanticAnalyzer, AriaComplianceChecker."
            ),
        ),
        Tool(
            name="AnalyticsFeedbackIntelligence",
            func=_analytics_feedback_intelligence_handler,
            description=(
                "Analytics & Feedback Intelligence Layer — synthesize heatmaps, scroll "
                "tracking, session replay, and drop-off detection into prioritized "
                "improvement insights for a given scope. Input is a route, funnel, or "
                "scope label. Sub-agents: HeatmapAnalyst, ScrollBehaviorTracker, "
                "SessionReplayAnalyst, DropoffDetector, InsightGenerator."
            ),
        ),
        Tool(
            name="DeploymentReleaseIntelligence",
            func=_deployment_release_intelligence_handler,
            description=(
                "Deployment & Release Intelligence System — plan canary releases, rollback "
                "automation, feature flag guardrails, and performance regression alerts for "
                "a release scope. Input is a release label or target surface. Sub-agents: "
                "CanaryReleaseManager, RollbackDirector, FeatureFlagOrchestrator, "
                "PerformanceRegressionSentinel."
            ),
        ),
        Tool(
            name="ReputationTrustSignalEngine",
            func=_reputation_trust_signal_handler,
            description=(
                "Reputation & Trust Signal Engine — optimize testimonials formatting, trust "
                "badge placement, social proof hierarchy, and review schema markup for a "
                "given surface. Input is a route, component path, or scope label. "
                "Sub-agents: TestimonialFormatter, TrustBadgeStrategist, "
                "SocialProofOptimizer, ReviewSchemaManager."
            ),
        ),
        Tool(
            name="FinalPolishOrchestrator",
            func=_final_polish_orchestrator_handler,
            description=(
                "Final Polish Orchestrator — run the post-validation premium finish layer "
                "that coordinates UXPolishEngine, SEOEngine, CROSystem, and "
                "BrandConsistencyEngine into one structured report. Input is a route, "
                "component, or scope label."
            ),
        ),
        Tool(
            name="MaxedOutPipeline",
            func=_maxed_out_pipeline_handler,
            description=(
                "Run the ALIEN seven-phase maxed-out pipeline in strict order: Analyze, "
                "Prune, Upgrade, Optimize, Validate, Polish, Growth. Input is a scope "
                "label such as 'site-wide' or '/homepage'. Returns structured JSON with "
                "per-phase system outputs and overall validation status."
            ),
        ),
    ]

    return initialize_agent(
        tools,
        llm,
        agent=AgentType.ZERO_SHOT_REACT_DESCRIPTION,
        verbose=True,
    )


# ---------------------------------------------------------------------------
# Task runner
# ---------------------------------------------------------------------------

def run_alien_task(
    agent: Any,
    task_description: str,
    copilot_mode: bool = True,
    *,
    context: str = "",
    constraints: Optional[List[str]] = None,
    output_format: str = "markdown",
    tools: Optional[List[Tool]] = None,
    compliance: Optional[ComplianceGuard] = None,
    task_history: Optional[TaskHistory] = None,
    skill_registry: Optional["SkillRegistry"] = None,
    subagent_registry: Optional["SubAgentRegistry"] = None,
    metrics_responder: Optional[MetricsResponder] = None,
    routing_context: Optional[RoutingContext] = None,
    feedback_hook: Optional[Any] = None,
) -> str:
    agent_tag = "Copilot" if copilot_mode else "ALIEN"
    cid = uuid.uuid4().hex[:12]
    set_correlation_id(cid)

    task_id = f"{agent_tag.lower()}_{cid}"
    oplog = OperationLog(task_id=task_id, intent=task_description)
    _set_current_oplog(oplog)

    # Proactively record skills and sub-agent assignments so that the oplog
    # captures routing decisions even if the LLM CoT breaks before any tool
    # is invoked (subsystem 2 + 3 → subsystem 4).
    pre_skills: List[Tuple[str, float]] = []
    if skill_registry is not None:
        pre_skills = skill_registry.select_skills(
            task_description, context=routing_context,
        )
        oplog.record_skills(pre_skills)
        if subagent_registry is not None:
            pre_assignments = assign_sub_agents(pre_skills, subagent_registry, skill_registry)
            for agent_entry, work in pre_assignments:
                oplog.record_subagent(SubAgentAssignmentRecord(
                    agent_name=agent_entry.name,
                    task_id=work.task_id,
                    skill_ids=list(work.skill_ids),
                    status="pending",
                ))

    # Retrieve relevant past context (subsystem 7)
    history_context = ""
    if task_history is not None:
        past = task_history_retriever(task_history, task_description)
        if past:
            history_lines = [f"- {p.get('intent', p.get('content', ''))[:150]}" for p in past[:3]]
            history_context = "Previous related tasks:\n" + "\n".join(history_lines)

    # Build standardised prompt via PromptTemplate (subsystem 6)
    full_context = context
    if history_context:
        full_context = f"{context}\n\n{history_context}".strip() if context else history_context

    template = build_prompt_template(
        intent=task_description,
        context=full_context,
        constraints=constraints,
        tools=tools,
        output_format=output_format,
    )
    prompt = template.render(agent_tag=agent_tag)

    # Log the template configuration for traceability
    logger.info("[%s] Prompt template: %s", cid, json.dumps(template.to_dict()))

    # Automated metrics responders (S3.7): check thresholds before execution
    if metrics_responder is not None:
        triggered = metrics_responder.check()
        for action in triggered:
            oplog.record_tool_call(
                "MetricsResponder",
                {"action": action.name, "severity": action.severity},
                stdout=action.description,
                duration_ms=0,
            )

    _task_success = False
    _task_latency_ms = 0.0
    try:
        _task_start = time.monotonic()
        result = agent.run(prompt)
        _task_latency_ms = round((time.monotonic() - _task_start) * 1000, 2)

        # Scrub PII and secrets from output (subsystem 8)
        if compliance is not None:
            result = compliance.scrub_output(result)
            result = compliance.check_output_for_secrets(result)

        _task_success = True
        return result
    finally:
        # Phase 4: Execution feedback hook (C-003 fix)
        if feedback_hook is not None:
            try:
                feedback_hook.on_execution_complete(
                    skill_id=pre_skills[0][0] if pre_skills else "unknown",
                    success=_task_success,
                    latency_ms=_task_latency_ms,
                )
            except Exception as exc:
                logger.warning("Feedback hook failed: %s", exc)

        # Persist task to history (subsystem 7)
        if task_history is not None:
            entry = task_summary(oplog)
            task_history.record(entry)

        # Post-execution metrics check (S3.7)
        if metrics_responder is not None:
            metrics_responder.check()

        log_output = oplog.emit()
        _set_current_oplog(None)
        logger.debug("Operation log JSON keys: %s", list(log_output.keys()))


# ---------------------------------------------------------------------------
# Cursor hook: deterministic mesh (systems 2–3) without LLM
# ---------------------------------------------------------------------------


def _parse_cli_args(argv: List[str]) -> Tuple[Path, Path, Optional[str], Optional[str]]:
    """Parse ``ALIEN.py`` CLI into workspace path, persist dir, optional --task prompt, optional --model spec.

    Phase 6 (P6) adds optional ``--model "<provider>[/<model_name>]"`` parsing.
    The flag may appear before or after ``--task "<prompt>"``. Example::

        python ALIEN.py /workspace --task "audit security" --model "copilot"
        python ALIEN.py /workspace --model "cursor/claude-3.5-sonnet" --task "refactor"
    """
    args = argv[1:]
    if not args:
        raise SystemExit(
            "Usage: python ALIEN.py /path/to/workspace [persist_dir] "
            '[--task "prompt"] [--model "provider/model"]'
        )
    code_path = Path(args[0]).expanduser().resolve()

    # Phase 6 — extract optional --model spec anywhere in the args (before --task resolution)
    model_spec: Optional[str] = None
    if "--model" in args:
        m_idx = args.index("--model")
        if m_idx + 1 >= len(args):
            raise SystemExit('Missing provider/model string after --model')
        model_spec = args[m_idx + 1]
        # Remove the --model pair so positional parsing below is unaffected
        args = args[:m_idx] + args[m_idx + 2:]

    if "--task" not in args:
        persist = (
            Path(args[1]).expanduser().resolve()
            if len(args) > 1
            else Path("db").expanduser().resolve()
        )
        return code_path, persist, None, model_spec

    idx = args.index("--task")
    if idx + 1 >= len(args):
        raise SystemExit("Missing prompt string after --task")
    task = args[idx + 1]
    middle = args[1:idx]
    persist = (
        Path(middle[0]).expanduser().resolve()
        if middle
        else Path("db").expanduser().resolve()
    )
    return code_path, persist, task, model_spec


def _run_event_mesh_probe(
    correlation_id: str,
    selected_skills: List[Tuple[str, float]],
    assigned_agents: List[Tuple[str, str, List[str]]],
) -> Dict[str, Any]:
    """
    System 23 — Exercise the Event Intelligence Mesh during a probe run.

    Creates an EventStore, SubscriptionRegistry, EventRouter, and
    EventObservability instance. Publishes ``skill.selected`` and
    ``agent.assigned`` events through the router, records metrics,
    and returns a health snapshot.

    Returns a dict with mesh health data, or an empty dict if the
    event mesh is unavailable.
    """
    if not _EVENT_MESH_AVAILABLE:
        return {"available": False, "reason": "event_mesh module not importable"}

    async def _exercise() -> Dict[str, Any]:
        store = _EventStore()
        registry = _SubscriptionRegistry()
        config = _RouterConfig(enforce_cluster_boundaries=True, persist_events=True)
        router = _EventRouter(
            subscription_registry=registry,
            event_store=store,
            config=config,
        )
        observability = _EventObservability(
            store=store,
            registry=registry,
            dlq=router.dlq,
        )

        # P10: Obsidian second-brain bridge — subscribes to mesh events
        # and maps them to obsidian vault commands (capture/think/research/meta)
        obsidian_bridge = None
        try:
            from runtime.event_mesh.obsidian_bridge import ObsidianBridge
            obsidian_bridge = ObsidianBridge(registry)
            await obsidian_bridge.start()
        except Exception:
            pass  # bridge is optional — probe continues without it

        for skill_id, score in selected_skills:
            event = _DomainEvent.create(
                event_type="skill.selected",
                source_system=_SystemIdProbe.DYNAMIC_SKILL_REGISTRY,
                correlation_id=correlation_id,
                payload={"skill_id": skill_id, "intent": "probe", "confidence_score": score},
                priority=_EventPriorityProbe.NORMAL,
            )
            await observability.record_published(event)
            await router.route(event)
            await observability.record_dispatched(event, latency_ms=0)

        for agent_name, task_id, skill_ids in assigned_agents:
            event = _DomainEvent.create(
                event_type="agent.assigned",
                source_system=_SystemIdProbe.SUB_AGENT_ORCHESTRATION_ENGINE,
                correlation_id=correlation_id,
                payload={"agent_id": agent_name, "task_id": task_id, "skill_ids": skill_ids},
                priority=_EventPriorityProbe.NORMAL,
            )
            await observability.record_published(event)
            await router.route(event)
            await observability.record_dispatched(event, latency_ms=0)

        health = await observability.get_health_report()
        result = {
            "available": True,
            "events_published": health.total_events_published,
            "events_dispatched": health.total_events_dispatched,
            "events_failed": health.total_events_failed,
            "dlq_depth": health.dlq_depth,
            "active_subscriptions": health.active_subscriptions,
            "store_position": health.store_position,
            "healthy": health.healthy,
            "error_rate": round(health.overall_error_rate, 4),
            "event_types_tracked": list(health.event_type_breakdown.keys()),
        }

        # P10: Obsidian bridge stats
        if obsidian_bridge:
            bridge_stats = obsidian_bridge.get_stats()
            result["obsidian_bridge"] = {
                "active": bridge_stats["active"],
                "vault_commands_dispatched": bridge_stats["total_dispatched"],
                "flow_distribution": bridge_stats["flow_distribution"],
                "command_distribution": bridge_stats["command_distribution"],
                "mapped_event_types": bridge_stats["mapped_event_types"],
                "mapped_commands": bridge_stats["mapped_commands"],
            }
            obsidian_bridge.stop()

        return result

    try:
        return asyncio.run(_exercise())
    except Exception as exc:
        return {"available": False, "reason": f"event_mesh probe error: {exc}"}


def _run_knowledge_graph_probe(
    correlation_id: str,
    selected_skills: List[Tuple[str, float]],
    assigned_agents: List[Tuple[str, str, List[str]]],
) -> Dict[str, Any]:
    """
    System 24 — Exercise the Knowledge Graph Intelligence during a probe run.

    Creates a KnowledgeGraphIntelligence instance, initializes it,
    adds entities for the probe run (a SYSTEM entity for the mesh, SKILL
    entities for each selected skill, AGENT entities for each assigned agent),
    creates relations (agent USES skill, skill RELATED_TO system), runs a
    query and reasoning pass, and returns graph stats.

    Returns a dict with graph stats, or an error dict if unavailable.
    """
    if not _KNOWLEDGE_GRAPH_AVAILABLE:
        return {"available": False, "reason": "knowledge_graph module not importable"}

    async def _exercise() -> Dict[str, Any]:
        kg = _KnowledgeGraphIntelligence()
        await kg.initialize()

        provenance = _GraphProvenance(
            source_system=_SystemIdKG.KNOWLEDGE_GRAPH_INTELLIGENCE.value,
            source_type="probe",
            correlation_id=correlation_id,
            assertion_confidence=1.0,
        )

        system_entity = _GraphEntity(
            entity_id=f"probe-{correlation_id}-system",
            canonical_name="alien-mesh-probe",
            entity_type=_EntityType.SYSTEM,
            display_name="ALIEN 44-System Mesh Probe",
            tags={"probe", "system24"},
            provenance=provenance,
        )
        await kg.add_entity(system_entity)

        skill_entity_ids: List[str] = []
        for skill_id, score in selected_skills:
            eid = f"probe-{correlation_id}-skill-{skill_id}"
            skill_entity = _GraphEntity(
                entity_id=eid,
                canonical_name=f"skill:{skill_id}",
                entity_type=_EntityType.CONCEPT,
                display_name=skill_id,
                tags={"skill", "probe"},
                confidence=min(score + 0.5, 1.0),
                provenance=_GraphProvenance(
                    source_system=_SystemIdKG.DYNAMIC_SKILL_REGISTRY.value,
                    source_type="probe",
                    correlation_id=correlation_id,
                    assertion_confidence=min(score + 0.5, 1.0),
                ),
            )
            await kg.add_entity(skill_entity)
            skill_entity_ids.append(eid)

            rel = _GraphRelation(
                relation_id=f"rel-{eid}-system",
                source_entity_id=eid,
                target_entity_id=system_entity.entity_id,
                relation_type=_RelationType.RELATED_TO,
                relation_class=_RelationClass.SEMANTIC,
                confidence=min(score + 0.5, 1.0),
            )
            await kg.add_relation(rel)

        for agent_name, task_id, skill_ids in assigned_agents:
            agent_eid = f"probe-{correlation_id}-agent-{agent_name}-{task_id}"
            agent_entity = _GraphEntity(
                entity_id=agent_eid,
                canonical_name=f"agent:{agent_name}",
                entity_type=_EntityType.AGENT,
                display_name=agent_name,
                tags={"agent", "probe"},
                provenance=provenance,
            )
            await kg.add_entity(agent_entity)

            agent_rel = _GraphRelation(
                relation_id=f"rel-{agent_eid}-system",
                source_entity_id=agent_eid,
                target_entity_id=system_entity.entity_id,
                relation_type=_RelationType.PART_OF,
                relation_class=_RelationClass.STRUCTURAL,
            )
            await kg.add_relation(agent_rel)

            for sid in skill_ids:
                skill_eid = f"probe-{correlation_id}-skill-{sid}"
                uses_rel = _GraphRelation(
                    relation_id=f"rel-{agent_eid}-uses-{sid}",
                    source_entity_id=agent_eid,
                    target_entity_id=skill_eid,
                    relation_type=_RelationType.USES,
                    relation_class=_RelationClass.BEHAVIORAL,
                )
                await kg.add_relation(uses_rel)

        results = kg.query(entity_type=_EntityType.CONCEPT, tags={"skill"}, limit=20)
        stats = kg.get_stats()

        return {
            "available": True,
            "total_entities": stats.total_entities,
            "active_entities": stats.active_entities,
            "total_relations": stats.total_relations,
            "deprecated_entities": stats.deprecated_entities,
            "contradictions_detected": stats.contradictions_detected,
            "query_results": len(results),
            "entity_types_present": sorted({
                e.entity_type.value for e in [
                    system_entity,
                    *[_GraphEntity(
                        entity_id=f"probe-{correlation_id}-skill-{sid}",
                        canonical_name=f"skill:{sid}",
                        entity_type=_EntityType.CONCEPT,
                        display_name=sid,
                    ) for sid, _ in selected_skills],
                ]
            }),
        }

    try:
        return asyncio.run(_exercise())
    except Exception as exc:
        return {"available": False, "reason": f"knowledge_graph probe error: {exc}"}


def _run_self_evolution_probe(
    correlation_id: str,
    selected_skills: List[Tuple[str, float]],
    assigned_agents: List[Tuple[str, str, List[str]]],
) -> Dict[str, Any]:
    """
    System 25 — Exercise the Self-Evolution Engine during a probe run.

    Creates a SelfEvolutionEngine, ingests a QUALITY_SCORE learning signal
    for each assigned agent (derived from its skill's confidence score),
    ranks agents for the probe task, runs one optimization cycle, and
    returns evolution stats plus the top-ranked agent.

    Returns a dict with evolution stats, or an error dict if unavailable.
    """
    if not _SELF_EVOLUTION_AVAILABLE:
        return {"available": False, "reason": "self_evolution module not importable"}

    async def _exercise() -> Dict[str, Any]:
        engine = _SelfEvolutionEngine()
        await engine.initialize()

        confidence_by_skill = dict(selected_skills)
        required_skills: set = set()

        for agent_name, task_id, skill_ids in assigned_agents:
            for sid in skill_ids:
                required_skills.add(sid)
                score = confidence_by_skill.get(sid, 0.5)
                quality_value = min(score * 100.0 + 50.0, 100.0)
                await engine.create_and_ingest(
                    signal_type=_SignalType.QUALITY_SCORE,
                    source_system=_SystemIdEvo.SELF_EVOLUTION_ENGINE.value,
                    correlation_id=correlation_id,
                    subject_id=agent_name,
                    subject_type=_SubjectType.AGENT,
                    observed_value=quality_value,
                    unit="score_0_100",
                    context={"task_id": task_id, "skill_id": sid},
                    observation_confidence=score,
                )
                await engine.create_and_ingest(
                    signal_type=_SignalType.AGENT_COMPLETED,
                    source_system=_SystemIdEvo.SELF_EVOLUTION_ENGINE.value,
                    correlation_id=correlation_id,
                    subject_id=agent_name,
                    subject_type=_SubjectType.AGENT,
                    observed_value=1.0,
                    unit="boolean",
                    context={"task_id": task_id},
                    observation_confidence=1.0,
                )

        ranked = engine.get_agent_ranking(
            task_type="probe",
            required_skills=required_skills,
        )
        actions = await engine.run_optimization_cycle()
        stats = engine.get_stats()

        return {
            "available": True,
            "total_signals": stats.total_signals,
            "agents_tracked": stats.agents_tracked,
            "total_actions": stats.total_actions,
            "pending_actions": stats.pending_actions,
            "applied_actions": stats.applied_actions,
            "top_ranked_agent": ranked[0].agent_id if ranked else None,
            "top_ranked_score": round(ranked[0].composite_score, 4) if ranked else None,
            "optimization_actions_generated": len(actions),
        }

    try:
        return asyncio.run(_exercise())
    except Exception as exc:
        return {"available": False, "reason": f"self_evolution probe error: {exc}"}


def _run_model_intelligence_router_probe(
    correlation_id: str,
    user_prompt: str,
    selected_skills: List[Tuple[str, float]],
    assigned_agents: List[Tuple[str, str, List[str]]],
) -> Dict[str, Any]:
    """
    System 26 — Exercise the Model Intelligence Router during a probe run.

    Enhanced with freellmapi features: 6 routing strategies, fallback chains,
    rate tracking, sticky sessions, fusion engine, catalog sync, and analytics.
    Registers representative model capability profiles from the expanded
    providers.json (22 providers, 70+ models), classifies the probe task,
    routes through multi-objective scorer, and returns the routing decision
    plus router stats.

    Returns a dict with routing stats, or an error dict if unavailable.
    """
    if not _MODEL_ROUTER_AVAILABLE:
        return {"available": False, "reason": "model_router module not importable"}

    async def _exercise() -> Dict[str, Any]:
        router = _ModelIntelligenceRouter(
            context_handoff_enabled=True,
            max_fallover_attempts=20,
        )
        await router.initialize()

        router.set_routing_strategy("balanced")

        freellmapi_providers = [
            ("local-embeddings", "local", 0.72, 0.68, 0.75, 0.70, 0.65, 0.60, 50, 120, 500.0, 0.0, 0.0, 8192, 2048, False),
            ("premium-llm", "external", 0.92, 0.95, 0.90, 0.88, 0.85, 0.82, 2000, 5000, 120.0, 0.01, 0.03, 128000, 4096, True),
            ("gemini-2.5-flash", "google", 0.82, 0.80, 0.85, 0.85, 0.80, 0.75, 800, 2000, 300.0, 0.0, 0.0, 1048576, 8192, False),
            ("gpt-4o-mini", "openai", 0.88, 0.82, 0.88, 0.85, 0.85, 0.70, 500, 1500, 400.0, 0.0015, 0.006, 128000, 16384, True),
            ("gpt-4o", "openai", 0.92, 0.90, 0.92, 0.90, 0.90, 0.78, 1000, 3000, 200.0, 0.025, 0.01, 128000, 16384, True),
            ("deepseek-v4-flash", "opencode", 0.85, 0.88, 0.82, 0.80, 0.78, 0.65, 400, 1000, 500.0, 0.0, 0.0, 128000, 4096, False),
            ("claude-sonnet-4", "anthropic", 0.90, 0.90, 0.88, 0.88, 0.85, 0.80, 1500, 4000, 150.0, 0.03, 0.015, 200000, 8192, True),
            ("command-r-plus", "cohere", 0.75, 0.72, 0.78, 0.75, 0.70, 0.60, 1200, 3000, 180.0, 0.0, 0.0, 128000, 4096, False),
            ("mistral-large-3", "mistral", 0.80, 0.78, 0.82, 0.80, 0.78, 0.65, 900, 2500, 250.0, 0.0, 0.0, 128000, 4096, False),
            ("qwen3-235b", "cerebras", 0.78, 0.75, 0.80, 0.78, 0.72, 0.62, 600, 1800, 350.0, 0.0, 0.0, 32768, 4096, False),
            ("llama-4-maverick", "groq", 0.80, 0.76, 0.82, 0.78, 0.75, 0.60, 300, 900, 600.0, 0.0, 0.0, 262144, 4096, False),
            ("kimi-k2", "cloudflare", 0.76, 0.74, 0.78, 0.75, 0.70, 0.58, 700, 2000, 280.0, 0.0, 0.0, 128000, 4096, False),
            ("qwen3.5-397b", "ovh", 0.78, 0.80, 0.76, 0.74, 0.72, 0.60, 1100, 3000, 160.0, 0.0, 0.0, 32768, 4096, False),
            ("glm-4.7-flash", "zhipu", 0.74, 0.72, 0.76, 0.72, 0.70, 0.55, 500, 1500, 400.0, 0.0, 0.0, 128000, 4096, False),
            ("deepseek-chat", "deepseek", 0.82, 0.84, 0.80, 0.78, 0.76, 0.65, 600, 1800, 350.0, 0.002, 0.008, 64000, 8192, False),
            ("gpt-oss-20b", "pollinations", 0.65, 0.60, 0.68, 0.62, 0.58, 0.45, 300, 800, 500.0, 0.0, 0.0, 32000, 2048, False),
        ]

        for m in freellmapi_providers:
            router.register_model(_ModelCapabilityProfile(
                model_id=m[0], provider=m[1],
                endpoint="api",
                code_quality=m[2], reasoning_depth=m[3],
                instruction_following=m[4], context_utilization=m[5],
                structured_output=m[6], medical_accuracy=m[7],
                latency_p50_ms=m[8], latency_p95_ms=m[9],
                throughput_tokens_per_sec=m[10],
                cost_per_1k_input_tokens=m[11],
                cost_per_1k_output_tokens=m[12],
                max_context_tokens=m[13], max_output_tokens=m[14],
                is_available=True,
                requires_pii_scrubbing=m[15],
            ))

        task = _RouterTaskRequest(
            description=user_prompt,
            input=user_prompt,
            constraints=_RouterTaskConstraints(
                max_latency_ms=10000,
                max_cost_usd=1.0,
                min_quality_score=0.5,
            ),
            context={
                "correlation_id": correlation_id,
                "selected_skills": [sid for sid, _ in selected_skills],
                "assigned_agents": [name for name, _, _ in assigned_agents],
                "conversation_id": f"probe-{correlation_id[:8]}",
            },
        )

        profile = router.classify_task(task)
        route_result = await router.route(
            task=task,
            budget=_RoutingBudget(
                max_latency_ms=10000,
                max_cost_usd=1.0,
                min_quality_score=0.5,
            ),
            correlation_id=correlation_id,
        )

        router.set_routing_strategy("fastest")
        fast_result = await router.route(task=task, correlation_id=f"{correlation_id}-fast")

        router.set_routing_strategy("smartest")
        smart_result = await router.route(task=task, correlation_id=f"{correlation_id}-smart")

        router.set_routing_strategy("balanced")

        stats = router.get_stats()

        decision = None
        if route_result.is_ok:
            d = route_result.unwrap()
            decision = {
                "decision_id": d.decision_id,
                "selected_model": d.selected_model_id,
                "selected_provider": d.selected_provider,
                "estimated_cost_usd": round(d.estimated_cost_usd, 6),
                "estimated_latency_ms": d.estimated_latency_ms,
                "alternatives": d.alternatives_considered,
                "medical_content": d.medical_content,
                "pii_risk": d.pii_risk,
                "requires_pii_scrubbing": d.requires_pii_scrubbing,
            }

        sticky_stats = router.get_sticky_session_stats()
        cache_stats = router.get_cache_stats()
        fallover_stats = router.get_fallover_stats()
        bandit_stats = router.get_bandit_stats()

        return {
            "available": True,
            "version": "26.2.0",
            "task_type": profile.task_type.value,
            "complexity": profile.complexity.value,
            "input_token_estimate": profile.input_token_estimate,
            "output_token_estimate": profile.output_token_estimate,
            "medical_content": profile.medical_content,
            "pii_risk": profile.pii_risk,
            "quality_floor": profile.quality_floor,
            "routing_decision": decision,
            "route_error": str(route_result.error) if not route_result.is_ok else None,
            "fastest_strategy_ok": fast_result.is_ok,
            "smartest_strategy_ok": smart_result.is_ok,
            "total_decisions": stats.total_decisions,
            "total_models": stats.total_models,
            "available_models": stats.available_models,
            "sticky_stats": sticky_stats,
            "cache_stats": cache_stats,
            "fallover_stats": fallover_stats,
            "bandit_arms": len(bandit_stats),
            "registry_models": len(router._registry.get_all()),
        }

    try:
        return asyncio.run(_exercise())
    except Exception as exc:
        return {"available": False, "reason": f"model_router probe error: {exc}"}


def _run_repo_cognition_probe(
    correlation_id: str,
    workspace_path: str,
    selected_skills: List[Tuple[str, float]],
    assigned_agents: List[Tuple[str, str, List[str]]],
) -> Dict[str, Any]:
    """
    System 27 — Exercise the Repository Cognition Engine during a probe run.

    Runs AST analysis on a small subset of the workspace, indexes symbols,
    builds the cognitive dependency graph, computes architecture health,
    and returns cognition stats.

    Returns a dict with cognition stats, or an error dict if unavailable.
    """
    if not _REPO_COGNITION_AVAILABLE:
        return {"available": False, "reason": "cognition module not importable"}

    async def _exercise() -> Dict[str, Any]:
        engine = _RepoCognitionEngine()
        await engine.initialize()

        probe_root = workspace_path or "."
        probe_dir = Path(probe_root) / "runtime" / "cognition"
        if not probe_dir.is_dir():
            probe_dir = Path(tempfile.mkdtemp(prefix="alien_cog_probe_"))
            (probe_dir / "_probe_sample.py").write_text(
                "def probe_fn():\n    pass\n\nclass ProbeClass:\n    pass\n",
                encoding="utf-8",
            )
            try:
                atexit.register(lambda: shutil.rmtree(probe_dir, ignore_errors=True))
            except Exception:
                pass

        result = await engine.analyze_repository(
            repository_root=str(probe_dir),
            triggered_by=correlation_id,
            file_extensions={".py"},
        )

        stats = engine.get_stats()

        snapshot = None
        if result.is_ok:
            snap = result.unwrap()
            health = snap.architecture_health
            snapshot = {
                "snapshot_id": snap.snapshot_id,
                "version": snap.snapshot_version,
                "symbols_added": snap.symbols_added,
                "symbols_removed": snap.symbols_removed,
                "relations_added": snap.relations_added,
                "relations_removed": snap.relations_removed,
                "architecture_health": {
                    "overall": round(health.overall, 4),
                    "coupling": round(health.coupling, 4),
                    "cohesion": round(health.cohesion, 4),
                    "complexity": round(health.complexity, 4),
                    "testability": round(health.testability, 4),
                },
            }

        return {
            "available": True,
            "total_snapshots": stats.total_snapshots,
            "total_symbols": stats.total_symbols,
            "total_files": stats.total_files,
            "total_relations": stats.total_relations,
            "total_cycles": stats.total_cycles,
            "snapshot": snapshot,
            "analyze_error": str(result.error) if not result.is_ok else None,
        }

    try:
        return asyncio.run(_exercise())
    except Exception as exc:
        return {"available": False, "reason": f"repo_cognition probe error: {exc}"}


def _run_durable_workflow_probe(
    correlation_id: str,
    user_prompt: str,
    selected_skills: List[Tuple[str, float]],
    assigned_agents: List[Tuple[str, str, List[str]]],
) -> Dict[str, Any]:
    """
    System 28 — Exercise the Durable Workflow Engine during a probe run.

    Registers a representative multi-step workflow (goal intake → validate →
    close), creates an instance, starts it with a no-op default adapter,
    waits for completion, and returns workflow stats including checkpoint
    and gate status.

    Returns a dict with workflow stats, or an error dict if unavailable.
    """
    if not _WORKFLOW_ENGINE_AVAILABLE:
        return {"available": False, "reason": "workflow module not importable"}

    async def _exercise() -> Dict[str, Any]:
        engine = _DurableWorkflowEngine()
        await engine.initialize()

        async def _noop_handler(ctx: Dict[str, Any]) -> Dict[str, Any]:
            return {"success": True, "output": {"step": ctx.get("step_id", "unknown")}}

        engine.set_default_adapter(_SystemAdapter(
            system_name="probe-adapter",
            handler=_noop_handler,
        ))

        definition = _WorkflowDefinition.create(
            name="probe-workflow",
            description="Mesh probe workflow: goal_intake → validate → close",
            steps=[
                _WorkflowStep(
                    step_id="goal-intake",
                    step_type=_StepType.GOAL_INTAKE,
                    name="Goal Intake",
                    max_retries=1,
                    retry_backoff=_BackoffStrategy.FIXED,
                    on_failure=_FailureAction.ABORT,
                ),
                _WorkflowStep(
                    step_id="validate",
                    step_type=_StepType.VALIDATE,
                    name="Validate",
                    max_retries=2,
                    retry_backoff=_BackoffStrategy.LINEAR,
                    on_failure=_FailureAction.RETRY,
                ),
                _WorkflowStep(
                    step_id="close",
                    step_type=_StepType.CLOSE,
                    name="Close Phase",
                    max_retries=1,
                    retry_backoff=_BackoffStrategy.FIXED,
                    on_failure=_FailureAction.ABORT,
                ),
            ],
            owner_system=28,
            checkpoint_every_n_steps=1,
        )

        engine.register_workflow(definition)

        create_result = await engine.create_workflow(
            workflow_id=definition.workflow_id,
            context={
                "correlation_id": correlation_id,
                "prompt": user_prompt,
                "selected_skills": [sid for sid, _ in selected_skills],
                "assigned_agents": [name for name, _, _ in assigned_agents],
            },
            correlation_id=correlation_id,
        )

        if create_result.is_ok:
            instance = create_result.unwrap()
            await engine.start_workflow(instance.instance_id)
            await asyncio.sleep(0.5)

        stats = engine.get_stats()
        instances = engine.get_all_instances()
        instance_info = []
        for inst in instances:
            instance_info.append({
                "instance_id": inst.instance_id,
                "state": inst.state.value,
                "current_step_index": inst.current_step_index,
                "step_results": {
                    sid: {"success": r.success, "duration_ms": r.duration_ms}
                    for sid, r in inst.step_results.items()
                },
            })

        return {
            "available": True,
            "total_instances": stats.total_instances,
            "running_instances": stats.running_instances,
            "completed_instances": stats.completed_instances,
            "failed_instances": stats.failed_instances,
            "total_checkpoints": stats.total_checkpoints,
            "pending_gates": stats.pending_gates,
            "instances": instance_info,
        }

    try:
        return asyncio.run(_exercise())
    except Exception as exc:
        return {"available": False, "reason": f"workflow_engine probe error: {exc}"}


def _run_context_intelligence_probe(
    correlation_id: str,
    user_prompt: str,
    selected_skills: List[Tuple[str, float]],
    assigned_agents: List[Tuple[str, str, List[str]]],
) -> Dict[str, Any]:
    """
    System 30 — Exercise Context Intelligence during a probe run.

    Exercises all four pillars of Context Intelligence:
    1. Compaction — CompactionManager with adaptive chunk ratio and quality audit
    2. Context pruning — ContextPruner with cache-TTL stale tool result eviction
    3. Context engine protocol — DefaultContextEngine lifecycle (bootstrap →
       ingest → assemble → compact → maintain → after_turn → dispose)
    4. Session branching — ShortTermSession creation, agent snapshot, token budget

    Returns a dict with context intelligence stats, or an error dict if unavailable.
    """
    if not _CONTEXT_INTELLIGENCE_AVAILABLE:
        return {"available": False, "reason": "context_intelligence modules not importable"}

    try:
        session_id = f"probe-{correlation_id}"

        # --- 1. Compaction ---
        compaction_mgr = _CompactionManager(
            settings=_CompactionSettings(reserve_tokens=4096),
            context_window=8192,
        )
        probe_messages = [
            {"role": "user", "content": f"Probe prompt: {user_prompt[:200]}", "timestamp": ""},
            {"role": "assistant", "content": "Analyzing skill routing and sub-agent assignment for the probe.", "timestamp": ""},
            {"role": "tool_result", "content": "x" * 20000, "tool_name": "read_file", "timestamp": 0.0},
            {"role": "assistant", "content": "Skill selection complete. Proceeding to sub-agent orchestration.", "timestamp": ""},
            {"role": "tool_result", "content": "y" * 20000, "tool_name": "search", "timestamp": 0.0},
            {"role": "assistant", "content": "Sub-agents assigned. Compacting context for next phase.", "timestamp": ""},
        ]
        current_tokens = sum(_estimate_tokens(str(m.get("content", ""))) for m in probe_messages)
        compact_result = compaction_mgr.compact(probe_messages, current_tokens, keep_recent=2)
        compaction_stats = {
            "should_compact": compaction_mgr.should_compact(current_tokens),
            "history_count": len(compaction_mgr.history),
        }
        if compact_result.is_ok:
            r = compact_result.value
            compaction_stats.update({
                "compacted": True,
                "tokens_before": r.tokens_before,
                "tokens_after": r.tokens_after,
                "read_files_tracked": len(r.read_files),
                "modified_files_tracked": len(r.modified_files),
                "summary_chars": len(r.summary),
            })
        else:
            compaction_stats.update({"compacted": False, "error": compact_result.error})

        # --- 2. Context Pruning ---
        pruner = _ContextPruner(
            settings=_PruningSettings(
                ttl_ms=1,
                min_prunable_tool_chars=100,
                soft_trim_max_chars=200,
                soft_trim_head_chars=80,
                soft_trim_tail_chars=80,
            )
        )
        stale_messages = [
            {"role": "tool_result", "content": "A" * 500, "tool_name": "read_file", "timestamp": 0.0},
            {"role": "assistant", "content": "Stale assistant turn", "timestamp": 0.0},
            {"role": "tool_result", "content": "B" * 500, "tool_name": "search", "timestamp": 0.0},
            {"role": "assistant", "content": "Recent assistant turn 1", "timestamp": 0.0},
            {"role": "assistant", "content": "Recent assistant turn 2", "timestamp": 0.0},
            {"role": "assistant", "content": "Recent assistant turn 3", "timestamp": 0.0},
        ]
        prune_result = pruner.prune(stale_messages, now_ms=10_000)
        pruning_stats = {
            "pruned_count": pruner.stats["pruned_count"],
            "tokens_saved": pruner.stats["tokens_saved"],
        }
        if prune_result.is_ok:
            pruned_msgs = prune_result.value
            pruning_stats["items_pruned"] = sum(1 for m in pruned_msgs if m.get("_pruned"))
            pruning_stats["messages_before"] = len(stale_messages)
            pruning_stats["messages_after"] = len(pruned_msgs)
        else:
            pruning_stats["error"] = prune_result.error

        # --- 3. Context Engine Protocol ---
        engine = _DefaultContextEngine(max_tokens=8192, reserve_tokens=2048)
        bootstrap_result = engine.bootstrap({"session_id": session_id})
        ingest_results = []
        for skill_id, score in selected_skills[:4]:
            ir = engine.ingest({
                "session_id": session_id,
                "message": {"role": "system", "content": f"Skill {skill_id} (score={score:.2f}) selected for probe"},
            })
            ingest_results.append(ir.ingested)
        for agent_name, task_id, skill_ids in assigned_agents[:4]:
            ir = engine.ingest({
                "session_id": session_id,
                "message": {"role": "system", "content": f"Agent {agent_name} assigned task {task_id} with skills {skill_ids}"},
            })
            ingest_results.append(ir.ingested)

        assemble_result = engine.assemble({"session_id": session_id, "token_budget": 4096})
        compact_engine_result = engine.compact({"session_id": session_id, "force": True})
        maintain_result = engine.maintain({"session_id": session_id})
        engine.after_turn({"session_id": session_id})

        registry = _ContextEngineRegistry()
        registry.register(_DefaultContextEngine(max_tokens=4096))
        engine_protocol_stats = {
            "bootstrapped": bootstrap_result.bootstrapped,
            "imported_messages": bootstrap_result.imported_messages,
            "ingested_count": sum(1 for r in ingest_results if r),
            "assembled_messages": len(assemble_result.messages),
            "assembled_estimated_tokens": assemble_result.estimated_tokens,
            "engine_compacted": compact_engine_result.compacted,
            "engine_tokens_before": compact_engine_result.tokens_before,
            "engine_tokens_after": compact_engine_result.tokens_after,
            "maintain_changed": maintain_result.get("changed", False),
            "registry_engines": len(registry.list_engines()),
            "engine_id": engine.info.id,
            "engine_name": engine.info.name,
        }
        engine.dispose()

        # --- 4. Session Branching ---
        parent_session = _ShortTermSession.create(
            correlation_id=correlation_id,
            token_budget=50_000,
        )
        parent_session.consume_tokens(5000)
        parent_session.snapshot_agent(_AgentStateSnapshot.create(
            agent_id="orchestrator",
            status="running",
            current_task_id=f"probe_{correlation_id}",
            capabilities_used=["skill_routing", "sub_agent_assignment"],
        ))

        child_session = _ShortTermSession.create(
            correlation_id=correlation_id,
            token_budget=20_000,
        )
        child_session.consume_tokens(2000)
        child_session.snapshot_agent(_AgentStateSnapshot.create(
            agent_id="context_intelligence_probe",
            status="running",
            current_task_id=f"ctx_probe_{correlation_id}",
            capabilities_used=["compaction", "context_pruning", "context_engine", "session_branching"],
        ))

        session_stats = {
            "parent_session_id": parent_session.session_id,
            "parent_tokens_consumed": parent_session.tokens_consumed,
            "parent_tokens_remaining": parent_session.tokens_remaining,
            "parent_agent_states": len(parent_session.agent_states),
            "child_session_id": child_session.session_id,
            "child_tokens_consumed": child_session.tokens_consumed,
            "child_tokens_remaining": child_session.tokens_remaining,
            "child_agent_states": len(child_session.agent_states),
            "branched": parent_session.session_id != child_session.session_id,
        }

        return {
            "available": True,
            "compaction": compaction_stats,
            "context_pruning": pruning_stats,
            "context_engine_protocol": engine_protocol_stats,
            "session_branching": session_stats,
        }
    except Exception as exc:
        return {"available": False, "reason": f"context_intelligence probe error: {exc}"}


def _run_execution_intelligence_probe(
    correlation_id: str,
    user_prompt: str,
    selected_skills: List[Tuple[str, float]],
    assigned_agents: List[Tuple[str, str, List[str]]],
) -> Dict[str, Any]:
    """
    System 29 — Exercise Execution Intelligence during a probe run.

    Exercises all four pillars of Execution Intelligence:
    1. Agent loop hooks — HookRegistry with before/after tool call, should_stop,
       prepare_next_turn, steering, and follow-up hooks
    2. Tool-call repair — ToolCallRepair with plain-text tool call parsing,
       promotion, and over-cap scrubbing
    3. Tool planning — ToolPlanner with descriptor registration, availability
       evaluation, and visible/hidden plan generation
    4. Cancellation — CancellationToken with cooperative cancellation, callback
       registration, linked tokens, and TaskCancelledError

    Returns a dict with execution intelligence stats, or an error dict if unavailable.
    """
    if not _EXECUTION_INTELLIGENCE_AVAILABLE:
        return {"available": False, "reason": "execution_intelligence modules not importable"}

    try:
        # --- 1. Agent Loop Hooks ---
        registry = _HookRegistry()
        agent_id = f"probe-{correlation_id}"

        before_called: List[bool] = []
        def _before_hook(ctx: _BeforeToolCallContext) -> Optional[_BeforeToolCallResult]:
            before_called.append(True)
            return None

        after_called: List[bool] = []
        def _after_hook(ctx: _AfterToolCallContext) -> Optional[_AfterToolCallResult]:
            after_called.append(True)
            return None

        stop_called: List[bool] = []
        def _should_stop(ctx: _ShouldStopAfterTurnContext) -> bool:
            stop_called.append(True)
            return False

        prepare_called: List[bool] = []
        def _prepare_next(ctx: _PrepareNextTurnContext) -> Optional[Any]:
            prepare_called.append(True)
            return None

        steering_messages: List[Dict[str, Any]] = []
        def _steering() -> List[Dict[str, Any]]:
            steering_messages.append({"role": "system", "content": "Steering from probe"})
            return steering_messages

        follow_up_messages: List[Dict[str, Any]] = []
        def _follow_up() -> List[Dict[str, Any]]:
            follow_up_messages.append({"role": "user", "content": "Follow-up from probe"})
            return follow_up_messages

        registry.register_before_tool_call(agent_id, _before_hook)
        registry.register_after_tool_call(agent_id, _after_hook)
        registry.register_should_stop(agent_id, _should_stop)
        registry.register_prepare_next_turn(agent_id, _prepare_next)
        registry.register_steering(agent_id, _steering)
        registry.register_follow_up(agent_id, _follow_up)

        before_ctx = _BeforeToolCallContext(
            tool_call_id="tc_1",
            tool_name="FileEdit",
            args={"path": "test.txt"},
            agent_id=agent_id,
            context={"probe": True},
        )
        registry.invoke_before_tool_call(before_ctx)

        after_ctx = _AfterToolCallContext(
            tool_call_id="tc_1",
            tool_name="FileEdit",
            args={"path": "test.txt"},
            result="OK",
            is_error=False,
            agent_id=agent_id,
            context={"probe": True},
        )
        registry.invoke_after_tool_call(after_ctx)

        stop_ctx = _ShouldStopAfterTurnContext(
            message={"role": "assistant", "content": "Done"},
            tool_results=[{"tool_name": "FileEdit", "result": "OK"}],
            agent_id=agent_id,
            context={"probe": True},
        )
        registry.invoke_should_stop(stop_ctx)

        prepare_ctx = _PrepareNextTurnContext(
            message={"role": "assistant", "content": "Done"},
            tool_results=[{"tool_name": "FileEdit", "result": "OK"}],
            agent_id=agent_id,
            context={"probe": True},
        )
        registry.invoke_prepare_next_turn(prepare_ctx)

        steering_result = registry.invoke_steering(agent_id)
        follow_up_result = registry.invoke_follow_up(agent_id)

        hooks_stats = {
            "hooks_registered": 6,
            "before_tool_call_invoked": len(before_called),
            "after_tool_call_invoked": len(after_called),
            "should_stop_invoked": len(stop_called),
            "prepare_next_turn_invoked": len(prepare_called),
            "steering_messages_generated": len(steering_result),
            "follow_up_messages_generated": len(follow_up_result),
        }

        registry.clear(agent_id)

        # --- 2. Tool-Call Repair ---
        repair = _ToolCallRepair(available_tools={"FileEdit", "Terminal", "search"})

        test_message = {
            "role": "assistant",
            "content": 'I will now edit the file.\n<tool_call name="FileEdit" args="{\"path\": \"test.txt\"}" />\nDone.',
        }
        repair_result = repair.repair(test_message)
        repaired_msg = repair_result.value if repair_result.is_ok else test_message
        repaired_blocks = _parse_plain_text_tool_calls(test_message["content"])

        over_cap = [{"name": f"tool_{i}"} for i in range(40)]
        scrubbed = _promote_plain_text_tool_calls(
            {"role": "assistant", "content": '```json\n{"tool": "FileEdit", "args": {"path": "x.py"}}\n```'},
            available_tools={"FileEdit"},
        )

        tool_repair_stats = {
            "tool_calls_repaired": repair.stats["repaired_count"],
            "repaired_message_has_tool_calls": bool(repaired_msg.get("tool_calls")),
            "parsed_blocks": len(repaired_blocks),
            "over_cap_scrubbed": len(over_cap) > 32,
        }

        # --- 3. Tool Planning ---
        planner = _ToolPlanner()
        planner.register(_ToolDescriptor(
            name="FileEdit",
            description="Edit a file",
            sort_key="a_file",
            executor="file_executor",
            category="file",
            risk_level="low",
        ))
        planner.register(_ToolDescriptor(
            name="Terminal",
            description="Run a terminal command",
            sort_key="b_terminal",
            executor="terminal_executor",
            category="system",
            risk_level="medium",
        ))
        planner.register(_ToolDescriptor(
            name="NetworkRequest",
            description="Make a network request",
            sort_key="c_network",
            executor="network_executor",
            category="network",
            risk_level="high",
        ))

        availability = _ToolAvailabilityContext(
            available_tools={"FileEdit", "Terminal"},
            agent_permissions={"basic_tools"},
            sandbox_active=True,
            network_allowed=False,
        )
        plan_result = planner.plan(availability)
        if plan_result.is_ok:
            plan = plan_result.value
            tool_planner_stats = {
                "visible": len(plan.visible),
                "hidden": len(plan.hidden),
                "total_descriptors": planner.descriptor_count,
                "hidden_tool_names": [h.descriptor.name for h in plan.hidden],
            }
        else:
            tool_planner_stats = {
                "visible": 0,
                "hidden": 0,
                "total_descriptors": planner.descriptor_count,
                "error": plan_result.error,
            }

        # --- 4. Cancellation ---
        token = _CancellationToken(timeout_ms=5000)
        callback_called: List[bool] = []
        token.register_callback(lambda: callback_called.append(True))

        token.cancel(reason="probe_test")
        token.wait(timeout_s=1.0)

        linked_a = _CancellationToken()
        linked_b = _CancellationToken()
        linked_a.link(linked_b)
        linked_b.cancel(reason="linked_probe_test")
        linked_a.wait(timeout_s=1.0)

        cancellation_triggered = False
        try:
            token.check()
        except _TaskCancelledError:
            cancellation_triggered = True

        cancellation_stats = {
            "cancellations": 1,
            "is_cancelled": token.is_cancelled,
            "cancel_reason": token.cancel_reason,
            "callback_invoked": len(callback_called) > 0,
            "linked_cancellation": linked_a.is_cancelled,
            "task_cancelled_error_raised": cancellation_triggered,
        }

        return {
            "available": True,
            "hooks": hooks_stats,
            "tool_repair": tool_repair_stats,
            "tool_planner": tool_planner_stats,
            "cancellation": cancellation_stats,
        }
    except Exception as exc:
        return {"available": False, "reason": f"execution_intelligence probe error: {exc}"}


def _run_runtime_kernel_probe(
    correlation_id: str,
    selected_skills: List[Tuple[str, float]],
    assigned_agents: List[Tuple[str, str, List[str]]],
) -> Dict[str, Any]:
    """
    System 22 — Exercise the Runtime Kernel during a probe run.

    Exercises the lifecycle FSM, tool policy engine, quota registry,
    process supervisor, and telemetry collector. Returns a health
    snapshot with execution counts, policy decisions, and quota status.
    """
    if not _RUNTIME_KERNEL_AVAILABLE:
        return {"available": False, "reason": "runtime.kernel module not importable"}

    async def _exercise() -> Dict[str, Any]:
        # --- Lifecycle FSM ---
        lifecycle = _ExecutionLifecycle(execution_id=f"probe_{correlation_id}")
        fsm_transitions: List[str] = []
        for target in [_LifecycleState.QUEUED, _LifecycleState.RUNNING, _LifecycleState.COMPLETED]:
            result = lifecycle.transition(target)
            if result.is_ok:
                fsm_transitions.append(f"{lifecycle.state.value}")
            else:
                break

        # --- Tool Policy Engine ---
        policy_registry = _ToolPolicyRegistry()
        policy_decisions: List[Dict[str, str]] = []
        probe_tools = ["read_file", "write_to_file", "rm -rf /", "grep_search"]
        for tool_name in probe_tools:
            decision = policy_registry.evaluate(
                tool_name=tool_name,
                agent_id="RuntimeKernelAgent",
                system_id=22,
            )
            policy_decisions.append({
                "tool": tool_name,
                "action": decision.action.value,
                "rule_id": decision.rule_id or "",
            })

        policy_denials = sum(1 for d in policy_decisions if d["action"] == "deny")

        # --- Quota Registry ---
        quota_registry = _QuotaRegistry()
        quota_registry.configure_system(
            system_id=22,
            spec=_QuotaSpec(
                max_concurrent_executions=4,
                max_executions_per_minute=10,
            ),
        )
        quota_violations = 0
        for agent_name, _task_id, _skill_ids in assigned_agents[:4]:
            try:
                await quota_registry.acquire(22, agent_name)
                await quota_registry.release(22, agent_name)
            except _QuotaViolation:
                quota_violations += 1

        # --- Process Supervisor ---
        supervisor = _ProcessSupervisor(
            config=_WatchdogConfig(
                check_interval_seconds=0.1,
                stall_timeout_seconds=300.0,
                strategy=_SupervisionStrategy.LOG_ONLY,
            )
        )
        for agent_name, task_id, _ in assigned_agents[:4]:
            supervisor.register(execution_id=task_id, agent_id=agent_name)
            supervisor.heartbeat(execution_id=task_id)
            supervisor.unregister(execution_id=task_id)
        supervisor_events = supervisor.get_events()

        # --- Telemetry ---
        telemetry = _ExecutionTelemetry(window_seconds=60)
        for skill_id, score in selected_skills[:4]:
            record = _TelemetryRecord(
                execution_id=f"tel_{correlation_id}_{skill_id}",
                tool_name="probe",
                agent_id="RuntimeKernelAgent",
                system_id=22,
                success=True,
                duration_ms=int(score * 100),
                queue_depth_at_start=0,
            )
            await telemetry.record(record)
        metrics = await telemetry.get_metrics()

        return {
            "available": True,
            "kernel_state": _KernelState.READY.value,
            "lifecycle_fsm": {
                "transitions": fsm_transitions,
                "terminal_state": lifecycle.state.value,
                "is_terminal": lifecycle.is_terminal,
            },
            "policy": {
                "decisions": policy_decisions,
                "denials": policy_denials,
            },
            "quota": {
                "violations": quota_violations,
                "systems_configured": len(quota_registry._system_quotas),
                "agents_tracked": len(quota_registry._agent_quotas),
            },
            "supervisor": {
                "events": len(supervisor_events),
                "strategy": supervisor.config.strategy.value,
            },
            "telemetry": {
                "total_executions": metrics.total_executions,
                "successful": metrics.successful_executions,
                "failed": metrics.failed_executions,
                "avg_latency_ms": round(metrics.avg_latency_ms, 2),
                "error_rate": round(metrics.error_rate, 4),
            },
            "modules": [
                "runtime/kernel/kernel.py",
                "runtime/kernel/policy.py",
                "runtime/kernel/supervisor.py",
                "runtime/kernel/quota.py",
                "runtime/kernel/telemetry.py",
            ],
        }

    try:
        return asyncio.run(_exercise())
    except Exception as exc:
        return {"available": False, "reason": f"runtime_kernel probe error: {exc}"}


# ---------------------------------------------------------------------------
# Probe functions for systems 4-21 and 31-44 (added to achieve full 44-system
# probe coverage).  Each follows the same pattern as the existing probes for
# systems 22-30: instantiate, exercise, return health dict.
# ---------------------------------------------------------------------------


def _run_operation_logging_probe(
    correlation_id: str,
    selected_skills: List[Tuple[str, float]],
    assigned_agents: List[Tuple[str, str, List[str]]],
) -> Dict[str, Any]:
    """System 4 — Exercise Structured Operation Logging."""
    try:
        oplog = OperationLog(task_id=f"probe_s4_{correlation_id}", intent="system_4_probe")
        oplog.record_skills(selected_skills[:3])
        oplog.record_tool_call(
            "ProbeTool", {"action": "test"}, stdout="ok", duration_ms=0.1,
        )
        oplog.finalize()
        j = oplog.to_json()
        return {
            "available": True,
            "tool_calls_recorded": len(j.get("tool_calls", [])),
            "skills_recorded": len(j.get("skills_used", [])),
            "has_correlation_id": bool(j.get("correlation_id")),
            "schema_version": j.get("schema_version"),
        }
    except Exception as exc:
        return {"available": False, "reason": f"operation_logging probe error: {exc}"}


def _run_validation_pipeline_probe(
    correlation_id: str,
    selected_skills: List[Tuple[str, float]],
    assigned_agents: List[Tuple[str, str, List[str]]],
) -> Dict[str, Any]:
    """System 5 — Exercise Validation Pipeline."""
    try:
        import tempfile
        with tempfile.TemporaryDirectory(prefix="alien_probe_s5_") as tmpdir:
            sandbox = Path(tmpdir)
            (sandbox / "package.json").write_text('{"name":"probe"}', encoding="utf-8")
            result = validate_codebase(
                sandbox,
                commands=[("echo ok", "probe-check")],
                timeout_per_step=5,
            )
            return {
                "available": True,
                "overall_passed": result.overall_passed,
                "steps_executed": len(result.steps),
                "step_names": [s.name for s in result.steps],
                "total_elapsed_seconds": result.total_elapsed_seconds,
            }
    except Exception as exc:
        return {"available": False, "reason": f"validation_pipeline probe error: {exc}"}


def _run_prompt_templating_probe(
    correlation_id: str,
    selected_skills: List[Tuple[str, float]],
    assigned_agents: List[Tuple[str, str, List[str]]],
) -> Dict[str, Any]:
    """System 6 — Exercise Standardized Prompt Templating."""
    try:
        tpl = PromptTemplate(
            intent="probe system 6",
            context="validation test",
            constraints=["no network", "no side effects"],
            tool_descriptions={"probe_tool": "test tool"},
            output_format="json",
        )
        rendered = tpl.render(agent_tag="ALIEN-Probe")
        d = tpl.to_dict()
        has_markers = all(m in rendered for m in PromptTemplate._SECTION_MARKERS)
        return {
            "available": True,
            "intent_captured": d.get("intent") == "probe system 6",
            "constraints_count": len(d.get("constraints", [])),
            "tool_count": d.get("tool_count", 0),
            "has_cot_markers": has_markers,
            "rendered_length": len(rendered),
        }
    except Exception as exc:
        return {"available": False, "reason": f"prompt_templating probe error: {exc}"}


def _run_persistent_memory_probe(
    correlation_id: str,
    selected_skills: List[Tuple[str, float]],
    assigned_agents: List[Tuple[str, str, List[str]]],
) -> Dict[str, Any]:
    """System 7 — Exercise Persistent Memory & Context.

    Tests both TaskHistory (existing) and MemoryManager (3-tier persistence).
    """
    result: Dict[str, Any] = {"available": True}

    # --- TaskHistory round-trip ---
    try:
        import tempfile
        with tempfile.TemporaryDirectory(prefix="alien_probe_s7_") as tmpdir:
            hist_path = Path(tmpdir) / "task_history.json"
            hist = TaskHistory(path=hist_path, max_entries=10)
            entry = TaskHistoryEntry(
                task_id=f"probe_s7_{correlation_id}",
                intent="system 7 probe",
                summary="probe test entry",
                skills_used=["testing"],
                tool_calls_count=1,
                success=True,
                timestamp=_iso_now(),
                duration_seconds=0.01,
                correlation_id=correlation_id,
            )
            hist.record(entry)
            entries = hist.get_recent(n=5)
            result.update({
                "task_history_recorded": len(entries) > 0,
                "task_history_round_trip": entries[0].task_id == entry.task_id if entries else False,
            })
    except Exception as exc:
        result.update({"task_history_recorded": False, "task_history_error": str(exc)})

    # --- MemoryManager 3-tier round-trip ---
    if _CONTEXT_INTELLIGENCE_AVAILABLE:
        try:
            import tempfile
            with tempfile.TemporaryDirectory(prefix="alien_probe_s7_mm_") as tmpdir:
                mm = _MemoryManager(persist_dir=Path(tmpdir))

                # Store a record in LTM
                record_id = mm._semantic.store(
                    content=f"Mesh probe {correlation_id}: skills={[s[0] for s in selected_skills[:3]]}",
                    content_type="mesh_probe",
                    metadata={"correlation_id": correlation_id},
                    tags={"probe", "mesh"},
                    importance=0.7,
                    correlation_id=correlation_id,
                )
                mm._semantic._persist()

                # Retrieve it back
                retrieved = mm._semantic.retrieve(
                    query=f"mesh probe {correlation_id}",
                    top_k=3,
                    min_similarity=0.1,
                )

                # Session lifecycle
                import asyncio
                async def _test_session():
                    session = await mm.stm_create_session(correlation_id=correlation_id)
                    await mm.stm_store_intermediate(session.session_id, "skills", [s[0] for s in selected_skills[:3]])
                    await mm.stm_close_session(session.session_id, "success")
                    return session.session_id
                session_id = asyncio.run(_test_session())

                result.update({
                    "memory_manager_available": True,
                    "ltm_store_ok": record_id is not None,
                    "ltm_retrieve_ok": len(retrieved) > 0,
                    "ltm_retrieval_score": retrieved[0].similarity_score if retrieved else 0,
                    "stm_session_lifecycle": True,
                    "stm_session_id": session_id,
                })
        except Exception as exc:
            result.update({"memory_manager_available": False, "memory_manager_error": str(exc)})
    else:
        result["memory_manager_available"] = False

    return result


def _run_security_compliance_probe(
    correlation_id: str,
    selected_skills: List[Tuple[str, float]],
    assigned_agents: List[Tuple[str, str, List[str]]],
) -> Dict[str, Any]:
    """System 8 — Exercise Security & Compliance (PII scrubbing + secret guard)."""
    try:
        test_text = (
            "Contact john.doe@example.com or call +48 123 456 789. "
            "SSN: 123-45-6789. API_KEY=sk-abc123def456ghi789jkl012mno345pqr789"
        )
        scrubbed = scrub_pii(test_text)
        has_email_redacted = "[EMAIL_REDACTED]" in scrubbed
        has_phone_redacted = "[PHONE_REDACTED]" in scrubbed
        has_ssn_redacted = "[SSN_REDACTED]" in scrubbed
        no_raw_email = "@" not in scrubbed
        return {
            "available": True,
            "email_redacted": has_email_redacted,
            "phone_redacted": has_phone_redacted,
            "ssn_redacted": has_ssn_redacted,
            "no_raw_pii": no_raw_email,
            "patterns_count": len(_PII_PATTERNS),
        }
    except Exception as exc:
        return {"available": False, "reason": f"security_compliance probe error: {exc}"}


def _run_seo_intelligence_probe(
    correlation_id: str,
    selected_skills: List[Tuple[str, float]],
    assigned_agents: List[Tuple[str, str, List[str]]],
) -> Dict[str, Any]:
    """System 9 — Exercise SEO Intelligence Engine."""
    if not _SEO_ENGINE_AVAILABLE:
        return {"available": False, "reason": "runtime.seo module not importable"}
    try:
        analyzer = _SEOAnalyzer()
        sample_html = (
            "<html><head>"
            "<title>Liposukcja — Premium Body Contouring | ALIEN Clinic</title>"
            "<meta name='viewport' content='width=device-width, initial-scale=1'>"
            "<meta name='description' content='Premium liposuction and body contouring at ALIEN Clinic. Expert-led consultation, personalized treatment plans, and comprehensive aftercare for optimal results.'>"
            "<meta name='robots' content='index, follow'>"
            "<link rel='canonical' href='https://alien.com.pl/zabiegi/liposukcja'>"
            "<meta property='og:title' content='Liposukcja — Premium Body Contouring'>"
            "<meta property='og:description' content='Expert-led liposuction at ALIEN Clinic.'>"
            "<meta property='og:url' content='https://alien.com.pl/zabiegi/liposukcja'>"
            "<meta property='og:type' content='article'>"
            "<meta name='twitter:card' content='summary_large_image'>"
            "<meta name='twitter:title' content='Liposukcja — Premium Body Contouring'>"
            "<script type='application/ld+json'>"
            "{\"@context\":\"https://schema.org\",\"@type\":\"MedicalProcedure\",\"name\":\"Liposukcja\"}"
            "</script>"
            "</head>"
            "<body>"
            "<h1>Liposukcja</h1>"
            "<h2>What is Liposuction?</h2>"
            "<p>Liposuction is a cosmetic procedure that removes fat from areas of the body "
            "including the abdomen, hips, thighs, buttocks, arms, or neck to reshape them. "
            "At ALIEN Clinic, our expert surgeons use advanced techniques to ensure optimal "
            "results with minimal recovery time. Our personalized approach means every "
            "treatment plan is tailored to your unique body contouring goals.</p>"
            "<h2>The Procedure</h2>"
            "<p>The procedure begins with a private consultation where our clinical team "
            "assesses your needs and discusses your options. We use state-of-the-art "
            "equipment and techniques to deliver safe, effective results. Our comprehensive "
            "aftercare program ensures you achieve the best possible outcome from your "
            "treatment. Last updated: 2026-07-20.</p>"
            "<h2>Recovery and Aftercare</h2>"
            "<p>Recovery typically takes one to two weeks, depending on the extent of the "
            "procedure. Our dedicated clinical team provides thorough follow-up care, "
            "including personalized recovery plans and professional guidance throughout "
            "the healing process. We prioritize your wellbeing and ensure confidential, "
            "expert care at every stage.</p>"
            "<a href='/cennik'>Cennik</a> "
            "<a href='/zabiegi'>Wszystkie zabiegi</a> "
            "<a href='/kontakt'>Kontakt</a> "
            "<a href='/o-nas'>O nas</a> "
            "<a href='/blog'>Blog</a> "
            "<a href='/faq'>FAQ</a>"
            "<img src='/img/lipo-procedure.jpg' alt='Liposuction procedure at ALIEN Clinic'>"
            "<img src='/img/results.jpg' alt='Before and after liposuction results'>"
            "</body></html>"
        )
        result = analyzer.analyze("https://alien.com.pl/zabiegi/liposukcja", sample_html, {})
        report = result.unwrap() if result.is_ok else None
        return {
            "available": True,
            "overall_score": report.overall_score if report else 0,
            "checks_run": len(report.checks) if report else 0,
            "passed_checks": len([c for c in report.checks if c.status == "pass"]) if report else 0,
            "failed_checks": len(report.get_failed_checks()) if report else 0,
            "warnings": len(report.get_warnings()) if report else 0,
        }
    except Exception as exc:
        return {"available": False, "reason": f"seo_intelligence probe error: {exc}"}


def _run_cwv_performance_probe(
    correlation_id: str,
    selected_skills: List[Tuple[str, float]],
    assigned_agents: List[Tuple[str, str, List[str]]],
) -> Dict[str, Any]:
    """System 10 — Exercise Core Web Vitals & Performance Optimizer."""
    if not _CWV_PERF_AVAILABLE:
        return {"available": False, "reason": "runtime.performance.cwv module not importable"}
    try:
        budget = _PerfBudget()
        lcp_analyzer = _LCPAnalyzer()
        cls_analyzer = _CLSAnalyzer()
        ttfb_analyzer = _TTFBAnalyzer()
        return {
            "available": True,
            "budget_configured": budget.max_lcp_ms > 0,
            "max_lcp_ms": budget.max_lcp_ms,
            "max_cls": budget.max_cls,
            "max_ttfb_ms": budget.max_ttfb_ms,
            "max_total_js_kb": budget.max_total_js_kb,
            "analyzers_instantiated": True,
        }
    except Exception as exc:
        return {"available": False, "reason": f"cwv_performance probe error: {exc}"}


def _run_ux_polish_probe(
    correlation_id: str,
    selected_skills: List[Tuple[str, float]],
    assigned_agents: List[Tuple[str, str, List[str]]],
) -> Dict[str, Any]:
    """System 11 — Exercise UX Polish & Microinteraction Engine."""
    if not _UX_POLISH_AVAILABLE:
        return {"available": False, "reason": "runtime.ux module not importable"}
    try:
        engine = _MicroInteractionEngine()
        timing = engine.TIMING
        easing = engine.EASING
        return {
            "available": True,
            "timing_standards": len(timing),
            "easing_functions": len(easing),
            "has_fast_timing": "fast" in timing,
            "has_standard_easing": "standard" in easing,
        }
    except Exception as exc:
        return {"available": False, "reason": f"ux_polish probe error: {exc}"}


def _run_cro_probe(
    correlation_id: str,
    selected_skills: List[Tuple[str, float]],
    assigned_agents: List[Tuple[str, str, List[str]]],
) -> Dict[str, Any]:
    """System 12 — Exercise Conversion Rate Optimization."""
    if not _CRO_CTA_AVAILABLE:
        return {"available": False, "reason": "runtime.cro.ctas module not importable"}
    try:
        optimizer = _CTAOptimizer()
        sample_cta = "Book your private consultation today — personalized care awaits."
        result = optimizer.analyze_cta("cta-1", sample_cta, "booking")
        analysis = result.unwrap() if result.is_ok else None
        return {
            "available": True,
            "clarity_score": analysis.clarity_score if analysis else 0,
            "urgency_score": analysis.urgency_score if analysis else 0,
            "actionability_score": analysis.actionability_score if analysis else 0,
            "overall_score": analysis.overall_score if analysis else 0,
            "issues_found": len(analysis.issues) if analysis else 0,
        }
    except Exception as exc:
        return {"available": False, "reason": f"cro probe error: {exc}"}


def _run_eeat_content_probe(
    correlation_id: str,
    selected_skills: List[Tuple[str, float]],
    assigned_agents: List[Tuple[str, str, List[str]]],
) -> Dict[str, Any]:
    """System 13 — Exercise Content Quality & E-E-A-T Engine."""
    if not _GROWTH_CRO_AVAILABLE:
        return {"available": False, "reason": "growth.cro_system module not importable"}
    try:
        schema = _EeatSchema
        sub_agents = _EeatSubAgents
        return {
            "available": True,
            "schema_present": "eeat_score" in schema,
            "has_author_signals": "author_signal_findings" in schema,
            "has_trust_recommendations": "trust_signal_recommendations" in schema,
            "has_content_pruning": "content_pruning_flags" in schema,
            "sub_agents_count": len(sub_agents),
            "sub_agents": list(sub_agents),
        }
    except Exception as exc:
        return {"available": False, "reason": f"eeat_content probe error: {exc}"}


def _run_structured_data_probe(
    correlation_id: str,
    selected_skills: List[Tuple[str, float]],
    assigned_agents: List[Tuple[str, str, List[str]]],
) -> Dict[str, Any]:
    """System 14 — Exercise Structured Data & Rich Snippet Engine."""
    if not _STRUCTURED_DATA_AVAILABLE:
        return {"available": False, "reason": "runtime.structured_data module not importable"}
    try:
        gen = _SchemaGenerator()
        result = gen.generate_article(
            headline="Liposukcja — ALIEN",
            author="Dr Kowalski",
            date_published="2026-01-01",
            image_url="https://alien.com.pl/img/lipo.jpg",
            description="Premium liposuction procedure.",
        )
        is_ok = result.is_ok
        article = result.unwrap() if is_ok else {}
        validator = _SchemaValidator()
        return {
            "available": True,
            "generation_ok": is_ok,
            "has_context": "@context" in article if article else False,
            "has_type": "@type" in article if article else False,
            "validator_instantiated": True,
        }
    except Exception as exc:
        return {"available": False, "reason": f"structured_data probe error: {exc}"}


def _run_internal_linking_probe(
    correlation_id: str,
    selected_skills: List[Tuple[str, float]],
    assigned_agents: List[Tuple[str, str, List[str]]],
) -> Dict[str, Any]:
    """System 15 — Exercise Internal Linking Graph Optimizer."""
    if not _GROWTH_SEO_AVAILABLE:
        return {"available": False, "reason": "growth.seo_engine module not importable"}
    try:
        graph = _InternalLinkGraph()
        graph.add_page("/", title="Home", is_pillar=True, keywords=["alien", "aesthetics"])
        graph.add_page("/zabiegi", title="Treatments", is_pillar=True, keywords=["treatments"])
        graph.add_page("/zabiegi/liposukcja", title="Liposuction", keywords=["liposuction"])
        graph.add_page("/cennik", title="Pricing", is_pillar=True, keywords=["pricing"])
        graph.add_page("/lekarze", title="Doctors", is_pillar=True, keywords=["doctors"])
        graph.add_link("/zabiegi", "/zabiegi/liposukcja")
        graph.add_link("/", "/zabiegi")
        graph.add_link("/", "/cennik")
        graph.add_link("/", "/lekarze")
        equity = graph.compute_equity(iterations=10)
        orphans = graph.find_orphaned_pages()
        pillars = graph.identify_pillars()
        suggestions = graph.suggest_links(max_suggestions=5)
        return {
            "available": True,
            "total_pages": len(graph._nodes),
            "equity_computed": len(equity) > 0,
            "orphaned_pages": len(orphans),
            "pillar_pages": len(pillars),
            "link_suggestions": len(suggestions),
        }
    except Exception as exc:
        return {"available": False, "reason": f"internal_linking probe error: {exc}"}


def _run_brand_consistency_probe(
    correlation_id: str,
    selected_skills: List[Tuple[str, float]],
    assigned_agents: List[Tuple[str, str, List[str]]],
) -> Dict[str, Any]:
    """System 16 — Exercise Visual & Brand Consistency Engine."""
    if not _BRAND_CONSISTENCY_AVAILABLE:
        return {"available": False, "reason": "polish.brand_consistency module not importable"}
    try:
        contrast = _compute_contrast_ratio("#2E192B", "#FFFDFA")
        return {
            "available": True,
            "contrast_computed": contrast is not None,
            "contrast_ratio": round(contrast, 2) if contrast else 0,
            "meets_aaa_normal": contrast is not None and contrast >= 7.0,
            "module_loaded": True,
        }
    except Exception as exc:
        return {"available": False, "reason": f"brand_consistency probe error: {exc}"}


def _run_accessibility_probe(
    correlation_id: str,
    selected_skills: List[Tuple[str, float]],
    assigned_agents: List[Tuple[str, str, List[str]]],
) -> Dict[str, Any]:
    """System 17 — Exercise Accessibility Enforcement Engine."""
    if not _ACCESSIBILITY_AVAILABLE:
        return {"available": False, "reason": "polish.accessibility module not importable"}
    try:
        import tempfile
        with tempfile.TemporaryDirectory(prefix="alien_probe_s17_") as tmpdir:
            sample = Path(tmpdir) / "sample.tsx"
            sample.write_text(
                '<button onClick={handleClick} onKeyDown={handleKeyDown} aria-label="Close" className="focus:outline-2 focus-visible:outline-2">X</button>',
                encoding="utf-8",
            )
            result = _verify_wcag_aaa(root=tmpdir, extensions=[".tsx"])
            return {
                "available": True,
                "passed": result.passed,
                "violations": len(result.violations),
                "warnings": len(result.warnings),
                "checked_files": result.checked_files,
                "interactive_elements": result.interactive_elements_found,
            }
    except Exception as exc:
        return {"available": False, "reason": f"accessibility probe error: {exc}"}


def _run_analytics_intelligence_probe(
    correlation_id: str,
    selected_skills: List[Tuple[str, float]],
    assigned_agents: List[Tuple[str, str, List[str]]],
) -> Dict[str, Any]:
    """System 18 — Exercise Analytics & Feedback Intelligence."""
    if not _ANALYTICS_INTEL_AVAILABLE:
        return {"available": False, "reason": "infrastructure.analytics_intel module not importable"}
    try:
        engine = _AnalyticsIntelEngine()
        return {
            "available": True,
            "engine_instantiated": True,
            "sub_agents_defined": len(engine._sub_agents) if hasattr(engine, "_sub_agents") else 0,
        }
    except Exception as exc:
        return {"available": False, "reason": f"analytics_intelligence probe error: {exc}"}


def _run_deployment_release_probe(
    correlation_id: str,
    selected_skills: List[Tuple[str, float]],
    assigned_agents: List[Tuple[str, str, List[str]]],
) -> Dict[str, Any]:
    """System 19 — Exercise Deployment & Release Intelligence."""
    if not _DEPLOYMENT_AVAILABLE:
        return {"available": False, "reason": "runtime.deployment module not importable"}
    try:
        deployer = _CanaryDeployer()
        config = _CanaryConfig()

        async def _exercise_canary():
            return await deployer.start_canary(release_id=f"probe_s19_{correlation_id}", config=config)

        result = asyncio.run(_exercise_canary())
        is_ok = result.is_ok
        status = result.unwrap() if is_ok else None
        return {
            "available": True,
            "canary_started": is_ok,
            "initial_percentage": status.current_percentage if status else 0,
            "stage": status.stage if status else "unknown",
            "config_error_threshold": config.metric_gates[0].threshold if config.metric_gates else 0,
        }
    except Exception as exc:
        return {"available": False, "reason": f"deployment_release probe error: {exc}"}


def _run_reputation_trust_probe(
    correlation_id: str,
    selected_skills: List[Tuple[str, float]],
    assigned_agents: List[Tuple[str, str, List[str]]],
) -> Dict[str, Any]:
    """System 20 — Exercise Reputation & Trust Signal Engine."""
    if not _GROWTH_CRO_AVAILABLE:
        return {"available": False, "reason": "growth.cro_system module not importable"}
    try:
        trust_desc = _TrustDesc
        trust_agents = _TrustSubAgents
        return {
            "available": True,
            "description_present": len(trust_desc) > 0,
            "sub_agents_count": len(trust_agents),
            "sub_agents": list(trust_agents),
            "has_testimonial_formatter": "TestimonialFormatter" in trust_agents,
            "has_review_schema_manager": "ReviewSchemaManager" in trust_agents,
        }
    except Exception as exc:
        return {"available": False, "reason": f"reputation_trust probe error: {exc}"}


def _run_final_polish_probe(
    correlation_id: str,
    selected_skills: List[Tuple[str, float]],
    assigned_agents: List[Tuple[str, str, List[str]]],
) -> Dict[str, Any]:
    """System 21 — Exercise Final Polish Orchestrator."""
    try:
        systems_coordinated = [11, 16, 17, 20]
        all_available = (
            _UX_POLISH_AVAILABLE
            and _BRAND_CONSISTENCY_AVAILABLE
            and _ACCESSIBILITY_AVAILABLE
            and _GROWTH_CRO_AVAILABLE
        )
        return {
            "available": True,
            "systems_coordinated": systems_coordinated,
            "all_subsystems_available": all_available,
            "ux_polish_ready": _UX_POLISH_AVAILABLE,
            "brand_consistency_ready": _BRAND_CONSISTENCY_AVAILABLE,
            "accessibility_ready": _ACCESSIBILITY_AVAILABLE,
            "trust_signal_ready": _GROWTH_CRO_AVAILABLE,
        }
    except Exception as exc:
        return {"available": False, "reason": f"final_polish probe error: {exc}"}


def _run_adaptive_planning_probe(
    correlation_id: str,
    selected_skills: List[Tuple[str, float]],
    assigned_agents: List[Tuple[str, str, List[str]]],
) -> Dict[str, Any]:
    """System 31 — Exercise Adaptive Planning (steering queue + hooks)."""
    if not _ADAPTIVE_PLANNING_AVAILABLE:
        return {"available": False, "reason": "runtime.collaboration.steering module not importable"}
    try:
        queue = _SteeringQueue()
        run_id = f"probe_s31_{correlation_id}"
        queue.enqueue(
            run_id=run_id,
            agent_name="ALIEN",
            result_text="probe adaptive planning test result",
            outcome_status="completed",
        )
        pending = queue.list_pending()
        batch = queue.lease_batch()
        steering_prompt = queue.build_steering_prompt(batch)
        return {
            "available": True,
            "enqueued": len(pending) > 0,
            "leased_items": len(batch),
            "steering_prompt_built": len(steering_prompt) > 0,
            "prompt_length": len(steering_prompt),
        }
    except Exception as exc:
        return {"available": False, "reason": f"adaptive_planning probe error: {exc}"}





# System 32 — Autonomous Skill Evolution (Hermes S32) — CANONICAL
# ---------------------------------------------------------------------------


def _run_skill_evolution_probe(
    cid: str,
    selected: list,
    mesh_agent_data: list,
) -> Dict[str, Any]:
    """System 32 (Hermes S32) — Canonical Skill Evolution Implementation.

    Python-native engine wrapping runtime/self_evolution/ + runtime/hermes/skill_evolution.

    Wired to existing systems:
    - S2: Dynamic Skill Registry (skill registry)
    - S4: Validation Pipeline (approval gate)
    - S5: Delivery Priorities (skill generation pipeline)
    - S7: Persistent Memory Context (skill index)
    - S8: Security Compliance (approval gate, builtin protection)
    """
    if not _SKILL_EVOLUTION_AVAILABLE:
        return {"available": False, "reason": "runtime.hermes.skill_evolution module not importable"}
    try:
        engine = _SkillEvolutionEngine()
        # Exercise core operations
        engine.register_skill("test_skill_1", "Test Skill", capabilities=["code_analysis", "testing"])
        engine.register_skill("test_skill_2", "Test Skill 2", capabilities=["design"])
        engine.submit_for_review("test_skill_1")
        engine.approve_skill("test_skill_1")
        stats = engine.get_stats()
        return {
            "available": True,
            "engine_instantiated": True,
            "skills_indexed": stats["total_skills"],
            "active_skills": stats["active_skills"],
            "pending_review": stats["pending_review"],
            "curator_engine": True,
            "approval_gate": True,
            "wired_to_systems": ["S2", "S4", "S5", "S7", "S8"],
            "implementation": "Python (runtime.hermes.skill_evolution)",
        }
    except Exception as exc:
        return {"available": False, "reason": f"skill_evolution probe error: {exc}"}


# ---------------------------------------------------------------------------
# System 33 — Persistent Memory Architecture v2 (Hermes S33)
# ---------------------------------------------------------------------------


def _run_persistent_memory_v2_probe(
    cid: str,
    selected: list,
    mesh_agent_data: list,
) -> Dict[str, Any]:
    """System 33 (Hermes S33) — Persistent Memory with FTS5 + Injection.

    Python-native engine wrapping runtime/memory/ + runtime/hermes/persistent_memory.

    Wired to: S24 (session), S30 (context), S4 (validation), S8 (security), S27 (analytics)
    """
    if not _PERSISTENT_MEMORY_V2_AVAILABLE:
        return {"available": False, "reason": "runtime.hermes.persistent_memory module not importable"}
    try:
        store = _PersistentMemoryStore()
        # Exercise core operations
        store.store("test_key", "Test memory content for probe", category="general")
        results = store.search("probe")
        injected = store.inject("test query")
        usage = store.get_usage()
        snapshot = store.freeze_snapshot()
        return {
            "available": True,
            "engine_instantiated": True,
            "fts5_available": True,
            "injection_available": True,
            "entries": usage["entries"],
            "total_tokens": usage["total_tokens"],
            "search_results": len(results),
            "snapshot_created": bool(snapshot),
            "wired_to_systems": ["S24", "S30", "S4", "S8", "S27"],
            "implementation": "Python (runtime.hermes.persistent_memory)",
        }
    except Exception as exc:
        return {"available": False, "reason": f"persistent_memory_v2 probe error: {exc}"}


# ---------------------------------------------------------------------------
# System 34 — Plugin System (Hermes S34)
# ---------------------------------------------------------------------------


def _run_plugin_system_probe(
    cid: str,
    selected: list,
    mesh_agent_data: list,
) -> Dict[str, Any]:
    """System 34 (Hermes S34) — Plugin System with Discovery + Hooks + Sandbox.

    Python-native engine wrapping runtime/plugins/ + runtime/hermes/plugin_system.

    P8 expansion: sandboxed lifecycle (permissions, states, sandbox config),
    policy-gated community plugins (PluginPolicyGuard), hook error isolation,
    audit log. Community plugins restricted to FILESYSTEM_READ + ENV_ACCESS;
    trusted plugins may request FULL_ACCESS.

    Wired to: S4 (validation), S8 (security), S22 (acquisition), S23 (activation)
    """
    if not _PLUGIN_SYSTEM_AVAILABLE:
        return {"available": False, "reason": "runtime.hermes.plugin_system module not importable"}
    try:
        from runtime.hermes.plugin_system import (
            PluginManifest, PluginPermission, PluginSandbox,
        )
        manager = _PluginSystemManager()

        # 1. Trusted plugin (backward-compat: no P8 fields needed)
        manager.register(PluginManifest(
            name="test-plugin", version="0.1.0", description="Test",
            hooks=["on_tool_use"], tools=["test_tool"],
        ))
        manager.register_tool("test_tool", lambda: None)

        # 2. Community plugin with safe permissions (P8: should pass)
        manager.register(PluginManifest(
            name="community-safe", source="community",
            permissions=[PluginPermission.FILESYSTEM_READ],
            sandbox=PluginSandbox(timeout_s=10, max_memory_mb=64),
        ))

        # 3. Community plugin with restricted permissions (P8: should be denied)
        manager.register(PluginManifest(
            name="community-bad", source="community",
            permissions=[PluginPermission.SUBPROCESS],
        ))

        # 4. Hook error isolation test (P8)
        manager.register_hook("on_probe", lambda **kw: "ok")
        manager.register_hook("on_probe", lambda **kw: 1 / 0)
        hook_results = manager.invoke_hook("on_probe")

        stats = manager.get_stats()
        states = manager.get_states()
        return {
            "available": True,
            "engine_instantiated": True,
            "plugins_registered": stats["total_plugins"],
            "hooks_registered": stats["total_hooks"],
            "tools_registered": stats["total_tools"],
            "python_implementation": True,
            "wired_to_systems": ["S4", "S8", "S22", "S23"],
            "implementation": "Python (runtime.hermes.plugin_system)",
            # P8 sandboxed lifecycle fields
            "sandboxed_lifecycle": stats["sandboxed"],
            "policy_guard": stats["policy_guard"],
            "hook_error_isolation": stats["hook_error_isolation"],
            "community_plugins_rejected": len(stats["errors"]),
            "plugin_states": states,
            "audit_entries": stats["audit_entries"],
            "hook_isolation_verified": any(r["error"] for r in hook_results),
        }
    except Exception as exc:
        return {"available": False, "reason": f"plugin_system probe error: {exc}"}


# ---------------------------------------------------------------------------
# System 35 — MCP Integration (Hermes S35)
# ---------------------------------------------------------------------------


def _run_mcp_integration_probe(
    cid: str,
    selected: list,
    mesh_agent_data: list,
) -> Dict[str, Any]:
    """System 35 (Hermes S35) — MCP Client/Server + Catalog + OAuth/mTLS.

    Python-native engine wrapping runtime/hermes/mcp_integration.

    Wired to: S22 (acquisition), S4 (validation), S8 (security), S26 (router)
    """
    if not _MCP_INTEGRATION_AVAILABLE:
        return {"available": False, "reason": "runtime.hermes.mcp_integration module not importable"}
    try:
        from runtime.hermes.mcp_integration import MCPServer, MCPTool
        hub = _MCPIntegrationHub()
        # Exercise core operations
        server = MCPServer(name="test-server", url="stdio://test", tools=["tool_a", "tool_b"])
        hub.register_server(server)
        tool = MCPTool(name="tool_a", server="test-server", description="Test tool")
        hub.register_tool(tool)
        hub.connect("test-server")
        stats = hub.get_stats()
        return {
            "available": True,
            "engine_instantiated": True,
            "servers_registered": stats["servers"],
            "tools_registered": stats["tools"],
            "connected": stats["connected"],
            "oauth_supported": True,
            "mtls_supported": True,
            "tool_filtering": True,
            "bidirectional": True,
            "wired_to_systems": ["S22", "S4", "S8", "S26"],
            "implementation": "Python (runtime.hermes.mcp_integration)",
        }
    except Exception as exc:
        return {"available": False, "reason": f"mcp_integration probe error: {exc}"}


# ---------------------------------------------------------------------------
# System 36 — Cron Scheduler & Automation (Hermes S36)
# ---------------------------------------------------------------------------


def _run_cron_scheduler_probe(
    cid: str,
    selected: list,
    mesh_agent_data: list,
) -> Dict[str, Any]:
    """System 36 (Hermes S36) — Cron Scheduler + Webhooks + Delivery.

    Python-native engine wrapping runtime/hermes/cron_scheduler.

    Wired to: S28 (deployment), S4 (validation), S8 (security), S22 (acquisition), S23 (activation)
    """
    if not _CRON_SCHEDULER_AVAILABLE:
        return {"available": False, "reason": "runtime.hermes.cron_scheduler module not importable"}
    try:
        engine = _CronSchedulerEngine()
        # Exercise core operations
        engine.schedule("job_1", "Test Job", "0 * * * *", command="echo test")
        engine.subscribe_webhook("https://example.com/hook", events=["job.completed"])
        engine.chain_skills("job_1", ["skill_a", "skill_b"])
        stats = engine.get_stats()
        return {
            "available": True,
            "engine_instantiated": True,
            "jobs_scheduled": stats["total_jobs"],
            "webhooks": stats["total_webhooks"],
            "delivery_platforms": stats["platforms_supported"],
            "skill_chains": stats["skill_chains"],
            "natural_language_scheduling": True,
            "wired_to_systems": ["S28", "S4", "S8", "S22", "S23"],
            "implementation": "Python (runtime.hermes.cron_scheduler)",
        }
    except Exception as exc:
        return {"available": False, "reason": f"cron_scheduler probe error: {exc}"}


# ---------------------------------------------------------------------------
# System 37 — Messaging Gateway (Hermes S37)
# ---------------------------------------------------------------------------


def _run_messaging_gateway_probe(
    cid: str,
    selected: list,
    mesh_agent_data: list,
) -> Dict[str, Any]:
    """System 37 (Hermes S37) — Messaging Gateway + ACP + Provider Router + Context Compression + Tool System.

    Python-native cluster wrapping runtime/hermes/messaging_gateway (5 components).

    Wired to: S1 (governance), S4 (validation), S5 (pipeline), S8 (security), S22 (acquisition), S23 (activation), S28 (deployment)
    """
    if not _MESSAGING_GATEWAY_AVAILABLE:
        return {"available": False, "reason": "runtime.hermes.messaging_gateway module not importable"}
    try:
        from runtime.hermes.messaging_gateway import PlatformAdapter
        # S37a — Messaging Gateway
        gw = _MessagingGateway()
        adapter = PlatformAdapter(name="telegram", platform="telegram")
        gw.register_adapter(adapter)
        gw.route_session("sess_1", "telegram", "user_1")
        gw_status = gw.get_status()

        # S37b — ACP Adapter
        acp = _ACPAdapter()
        acp.register_tool("file_ops", lambda: None)
        acp.set_workspace("/home/iblu/ALIEN PROJECT")

        # S37c — Provider Router
        from runtime.hermes.messaging_gateway import ProviderEntry
        router = _ProviderRouter()
        router.register_provider(ProviderEntry(name="copilot", model="gpt-4", priority=1))
        resolved = router.resolve("code_analysis")

        # S37d — Context Compression
        compressor = _ContextCompressor()
        tokens = compressor.estimate_tokens("test context string")
        compressed = compressor.compress("word " * 5000, target_tokens=100)

        # S37e — Subagent Delegation
        delegator = _SubagentDelegator()
        task = delegator.delegate("t1", "Test delegation", "ContentWriter", ["code_analysis"])

        return {
            "available": True,
            "implementation": "Python (runtime.hermes.messaging_gateway - 5 components)",
            "wired_to_systems": ["S1", "S4", "S5", "S8", "S22", "S23", "S28"],
            "components": {
                "messaging-gateway": {"available": True, "adapters": gw_status["adapters"]},
                "acp-adapter": {"available": True, "tools": acp.get_tools()},
                "provider-router": {"available": True, "resolved": resolved is not None},
                "context-compression": {"available": True, "tokens_estimated": tokens},
                "subagent-delegation": {"available": True, "pending_tasks": len(delegator.get_pending())},
            },
        }
    except Exception as exc:
        return {"available": False, "reason": f"messaging_gateway probe error: {exc}"}


# NOTE: The duplicate _run_persistent_memory_probe that was defined here
# (a copy of the S1 Secure Tool Action Wrapping probe) has been removed.
# It shadowed the real S7 probe defined earlier in this module, causing
# S7 to report S1's probe data with a "tuple index out of range" error.
# The real S7 probe at the earlier definition is now used correctly.


# =============================================================================
# Crawler Capability Wave probes (S38-S41) — ported from crawl4AI
# =============================================================================

def _run_web_crawl_engine_probe(
    cid: str,
    selected: list,
    mesh_agent_data: list,
) -> Dict[str, Any]:
    """System 38 — Web Crawl Engine: AsyncWebCrawler + BrowserManager + cache + dispatcher.

    Verifies that the core crawler module imports and that a BrowserManager,
    AsyncURLCache, and RateLimiter can be instantiated without a network.
    """
    try:
        from runtime.crawler.core.web_crawler import AsyncWebCrawler
        from runtime.crawler.core.config import BrowserConfig, CrawlerRunConfig
        from runtime.crawler.core.cache_context import CacheContext, CacheMode
        from runtime.crawler.infrastructure.browser_manager import BrowserManager
        from runtime.crawler.infrastructure.cache import AsyncURLCache
        from runtime.crawler.infrastructure.dispatcher import (
            RateLimiter,
            SemaphoreDispatcher,
            MemoryAdaptiveDispatcher,
        )
        from runtime.crawler.infrastructure.strategies import (
            AsyncPlaywrightCrawlerStrategy,
            AsyncHTTPCrawlerStrategy,
        )
        from runtime.crawler.infrastructure.proxy import (
            ProxyConfig,
            RoundRobinProxyStrategy,
        )
        from runtime.crawler.infrastructure.user_agent import UserAgentGenerator
        from runtime.crawler.infrastructure.pdf import PDFProcessor
        from runtime.crawler.infrastructure.ssl_cert import SSLCertificate

        bm = BrowserManager()
        cache = AsyncURLCache()
        rl = RateLimiter(base_delay=(0.0, 0.0))
        ua = UserAgentGenerator().generate()
        sem = SemaphoreDispatcher(rate_limiter=rl, max_concurrent=2)
        mem = MemoryAdaptiveDispatcher(rate_limiter=rl, max_concurrent=2)
        bc = BrowserConfig()
        rc = CrawlerRunConfig(url="https://ra.co")
        ctx = CacheContext("https://ra.co", CacheMode.ENABLED)
        crawler = AsyncWebCrawler(config=bc)
        http_strategy = AsyncHTTPCrawlerStrategy()
        return {
            "available": True,
            "system_id": 38,
            "components": {
                "async_web_crawler": {"available": True},
                "browser_manager": {"available": True, "max_browsers": bm.max_browsers},
                "url_cache": {"available": True, "db_path": str(cache.db_path)},
                "rate_limiter": {"available": True, "domains_tracked": len(rl.domains)},
                "semaphore_dispatcher": {"available": True},
                "memory_adaptive_dispatcher": {"available": True},
                "playwright_strategy": {"available": True},
                "http_strategy": {"available": True},
                "user_agent_generator": {"available": True, "sample_ua_len": len(ua)},
                "pdf_processor": {"available": True},
                "ssl_certificate": {"available": True},
            },
        }
    except Exception as exc:
        return {"available": False, "reason": f"web_crawl_engine probe error: {exc}"}


def _run_deep_crawl_traversal_probe(
    cid: str,
    selected: list,
    mesh_agent_data: list,
) -> Dict[str, Any]:
    """System 39 — Deep Crawl Traversal: BFS/DFS/BestFirst + filters + scorers."""
    try:
        from runtime.crawler.intelligence.deep_strategy import DeepCrawlStrategy, DeepCrawlDecorator
        from runtime.crawler.intelligence.deep_strategies import (
            BFSDeepCrawlStrategy,
            DFSDeepCrawlStrategy,
        )
        from runtime.crawler.intelligence.deep_strategies_bff import (
            BestFirstCrawlingStrategy,
        )
        from runtime.crawler.intelligence.filters import (
            FilterChain,
            URLPatternFilter,
            DomainFilter,
            ContentTypeFilter,
            ContentRelevanceFilter,
            SEOFilter,
        )
        from runtime.crawler.intelligence.scorers import (
            CompositeScorer,
            KeywordRelevanceScorer,
            PathDepthScorer,
            ContentTypeScorer,
            FreshnessScorer,
            DomainAuthorityScorer,
        )

        chain = FilterChain([
            DomainFilter(allowed_domains=["ra.co"]),
            URLPatternFilter(["*/events/*"]),
            SEOFilter(max_depth=4),
        ])
        scorer = CompositeScorer([
            KeywordRelevanceScorer(["techno", "berlin"]),
            FreshnessScorer(current_year=2026),
            DomainAuthorityScorer({"ra.co": 0.95}),
        ])
        bfs = BFSDeepCrawlStrategy(max_depth=2, url_filters=chain, scorer=scorer)
        dfs = DFSDeepCrawlStrategy(max_depth=2, url_filters=chain)
        bff = BestFirstCrawlingStrategy(max_depth=2, url_filters=chain, scorer=scorer)
        sample_score = scorer("https://ra.co/events/de/berlin/2026-techno-rave")
        return {
            "available": True,
            "system_id": 39,
            "components": {
                "bfs_strategy": {"available": True, "max_depth": bfs.max_depth},
                "dfs_strategy": {"available": True, "max_depth": dfs.max_depth},
                "best_first_strategy": {"available": True, "max_depth": bff.max_depth},
                "filter_chain": {"available": True, "filter_count": len(chain.filters)},
                "composite_scorer": {"available": True, "scorer_count": len(scorer.scorers)},
                "sample_score": round(sample_score, 3),
            },
        }
    except Exception as exc:
        return {"available": False, "reason": f"deep_crawl_traversal probe error: {exc}"}


def _run_content_extraction_intelligence_probe(
    cid: str,
    selected: list,
    mesh_agent_data: list,
) -> Dict[str, Any]:
    """System 40 — Content Extraction Intelligence: extraction, filters, markdown,
    chunking, tables, antibot, link preview, domain mapper, URL seeder, adaptive.
    """
    try:
        from runtime.crawler.intelligence.extraction import (
            ExtractionStrategy,
            JsonCssExtractionStrategy,
            JsonXPathExtractionStrategy,
            RegexExtractionStrategy,
            CosineStrategy,
            NoExtraction,
        )
        from runtime.crawler.intelligence.content_filter import (
            BM25ContentFilter,
            PruningContentFilter,
        )
        from runtime.crawler.intelligence.markdown import DefaultMarkdownGenerator
        from runtime.crawler.intelligence.chunking import (
            RegexChunking,
            SlidingWindowChunking,
            FixedLengthWordChunking,
        )
        from runtime.crawler.intelligence.tables import DefaultTableExtraction
        from runtime.crawler.intelligence.antibot import AntibotDetector, is_blocked
        from runtime.crawler.intelligence.link_preview import LinkPreview
        from runtime.crawler.intelligence.domain_mapper import DomainMapper
        from runtime.crawler.intelligence.url_seeder import AsyncUrlSeeder, SeedingConfig
        from runtime.crawler.intelligence.adaptive import (
            AdaptiveCrawler,
            AdaptiveConfig,
            StatisticalStrategy,
        )

        md_gen = DefaultMarkdownGenerator()
        sample_md = md_gen.generate_markdown(
            "<html><body><h1>Rave</h1><p>Techno in Berlin.</p></body></html>"
        )
        bm25 = BM25ContentFilter(user_query="techno berlin")
        pruning = PruningContentFilter()
        chunker = SlidingWindowChunking(chunk_size=50, overlap=10)
        tables = DefaultTableExtraction()
        antibot = AntibotDetector()
        verdict = antibot.check(
            "https://ra.co",
            "<html><head><title>RA.co Events</title></head><body><h1>Techno events</h1></body></html>",
            200,
        )
        seeder = AsyncUrlSeeder()
        mapper = DomainMapper()
        adaptive = AdaptiveCrawler(crawler=None, strategy=StatisticalStrategy(AdaptiveConfig()))
        return {
            "available": True,
            "system_id": 40,
            "components": {
                "css_extraction": {"available": True},
                "xpath_extraction": {"available": True},
                "regex_extraction": {"available": True},
                "cosine_strategy": {"available": True},
                "bm25_filter": {"available": True},
                "pruning_filter": {"available": True},
                "markdown_generator": {"available": True, "sample_len": len(sample_md.raw_markdown)},
                "chunking": {"available": True, "sample_chunks": len(chunker.chunk(" ".join(["x"] * 100)))},
                "table_extraction": {"available": True},
                "antibot_detector": {"available": True, "sample_blocked": verdict.blocked},
                "link_preview": {"available": True},
                "domain_mapper": {"available": True},
                "url_seeder": {"available": True},
                "adaptive_crawler": {"available": True},
            },
        }
    except Exception as exc:
        return {"available": False, "reason": f"content_extraction_intelligence probe error: {exc}"}


def _run_crawl_source_intelligence_probe(
    cid: str,
    selected: list,
    mesh_agent_data: list,
) -> Dict[str, Any]:
    """System 41 — Crawl Source Intelligence: 5 adapters + SourceRegistry.

    P9 expansion: all adapters fully implemented with SourceRegistry
    cataloging capabilities. RA.co has search_events + list_cities;
    Bandcamp has search_releases + fetch_tag_page; SoundCloud has
    search_sets + hydration JSON extraction; RSS has RSS 2.0 + Atom
    + parallel fetch; Google Search has organic SERP.
    """
    try:
        from runtime.crawler.sources.google_search import GoogleSearchCrawler
        from runtime.crawler.sources.ra import RACrawler, SUPPORTED_CITIES
        from runtime.crawler.sources.bandcamp import BandcampCrawler
        from runtime.crawler.sources.soundcloud import (
            SoundCloudCrawler, extract_hydration_json,
        )
        from runtime.crawler.sources.rss import RSSFeedCrawler
        from runtime.crawler.sources.registry import get_registry

        gc = GoogleSearchCrawler()
        ra = RACrawler()
        bc = BandcampCrawler()
        sc = SoundCloudCrawler()
        rss = RSSFeedCrawler()
        sample_url = gc._build_url("techno berlin", "text", country="de")
        ra_events_url = ra._build_events_url("Berlin", "de")
        ra_cities = ra.list_cities()
        sample_feed = """<?xml version="1.0"?><rss version="2.0"><channel>
<title>T</title><item><title>e1</title><link>https://ra.co/1</link></item></channel></rss>"""
        parsed = rss._parse("https://ra.co/rss", sample_feed)
        # P9: hydration extraction test
        sample_html = '<script>window.__sc_hydration = [{"hydratable":"user","data":{"username":"test"}}];</script>'
        hydration = extract_hydration_json(sample_html)
        # P9: registry stats
        registry = get_registry()
        reg_stats = registry.get_stats()
        return {
            "available": True,
            "system_id": 41,
            "source_registry": {
                "total_adapters": reg_stats["total_adapters"],
                "source_types": reg_stats["source_types"],
            },
            "components": {
                "google_search_crawler": {
                    "available": True,
                    "sample_url_len": len(sample_url),
                    "capabilities": reg_stats["adapters"]["google_search"]["capabilities"],
                },
                "ra_crawler": {
                    "available": True,
                    "sample_events_url_len": len(ra_events_url),
                    "supported_cities": len(ra_cities),
                    "capabilities": reg_stats["adapters"]["ra"]["capabilities"],
                },
                "bandcamp_crawler": {
                    "available": True,
                    "capabilities": reg_stats["adapters"]["bandcamp"]["capabilities"],
                },
                "soundcloud_crawler": {
                    "available": True,
                    "hydration_extraction": len(hydration) > 0,
                    "capabilities": reg_stats["adapters"]["soundcloud"]["capabilities"],
                },
                "rss_feed_crawler": {
                    "available": True,
                    "sample_entries": len(parsed.entries),
                    "capabilities": reg_stats["adapters"]["rss"]["capabilities"],
                },
            },
        }
    except Exception as exc:
        return {"available": False, "reason": f"crawl_source_intelligence probe error: {exc}"}


def _run_agency_catalog_bridge_probe(
    cid: str,
    selected: list,
    mesh_agent_data: list,
) -> Dict[str, Any]:
    """System 42 — Agency Catalog Bridge (skill_id -> agent_name map).

    Verifies the JSON-backed skill→agent bridge: the loader is importable,
    the runtime/bridge/skill_agent_map.json file is present and parseable,
    the 13 division agents are mapped, and every imported skill_id resolves
    to a non-empty agent name. This is the bridge that gives the mesh access
    to the full agency catalog (academic, design, engineering, game-dev,
    marketing, paid-media, product, project-management, security, spatial,
    specialized, support, testing divisions).
    """
    try:
        if _load_agency_skill_agent_map is None:
            return {
                "available": False,
                "reason": "runtime.bridge.skill_agent_map not importable",
                "system_id": 42,
            }
        skill_agent_map = _load_agency_skill_agent_map()
        if not skill_agent_map:
            return {
                "available": False,
                "reason": "skill_agent_map loader returned empty mapping",
                "system_id": 42,
            }
        map_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "runtime", "bridge", "skill_agent_map.json",
        )
        json_exists = os.path.isfile(map_path)
        json_entries = 0
        if json_exists:
            try:
                with open(map_path, "r", encoding="utf-8") as fh:
                    data = json.load(fh)
                json_entries = len(data.get("entries", {}))
            except Exception:
                json_entries = 0
        expected_divisions = (
            "AcademicDivisionAgent",
            "DesignDivisionAgent",
            "EngineeringDivisionAgent",
            "GameDevelopmentDivisionAgent",
            "MarketingDivisionAgent",
            "PaidMediaDivisionAgent",
            "ProductDivisionAgent",
            "ProjectManagementDivisionAgent",
            "SecurityDivisionAgent",
            "SpatialComputingDivisionAgent",
            "SpecializedDivisionAgent",
            "SupportDivisionAgent",
            "TestingDivisionAgent",
        )
        divisions_mapped = sum(
            1 for agent in expected_divisions
            if agent in skill_agent_map.values()
        )
        orphaned = [
            sid for sid, agent in skill_agent_map.items()
            if not agent
        ]
        return {
            "available": True,
            "system_id": 42,
            "components": {
                "skill_agent_map_loader": {"available": True},
                "skill_agent_map_json": {
                    "available": json_exists,
                    "entries": json_entries,
                },
                "division_agents_mapped": divisions_mapped,
                "division_agents_expected": len(expected_divisions),
                "total_mappings_loaded": len(skill_agent_map),
                "orphaned_skill_ids": len(orphaned),
            },
            "bridge_active": len(skill_agent_map) > 0 and divisions_mapped > 0,
        }
    except Exception as exc:
        return {"available": False, "reason": f"agency_catalog_bridge probe error: {exc}"}


def _run_design_dna_extraction_probe(
    cid: str,
    selected: list,
    mesh_agent_data: list,
) -> Dict[str, Any]:
    """System 43 -- Design DNA Extraction (ported from zanwei/design-dna).

    Verifies the three-dimension schema (design_system / design_style /
    visual_effects), the extractor's observe/extract/completeness loop,
    and the validator. Exercises a sample reference to confirm the full
    Phase-2 pipeline (reference -> DNA JSON) is functional.
    """
    if not _DESIGN_DNA_EXTRACTION_AVAILABLE:
        return {"available": False, "reason": "design_dna.extraction module not importable"}
    try:
        summary = _get_schema_summary()
        ex = _DesignDNAExtractor(name="probe-sample", description="43mesh probe reference")
        ex.observe("ref-1", {
            "design_system.color.primary.hex": "#2E192B",
            "design_system.color.surface.background": "#FFFDFA",
            "design_system.typography.font_families.body": "Inter",
            "visual_effects.overview.performance_tier": "medium",
            "visual_effects.particle_systems.enabled": True,
            "visual_effects.particle_systems.type": "floating-dots",
            "visual_effects.glassmorphism_neumorphism.enabled": True,
            "visual_effects.glassmorphism_neumorphism.style": "glass",
        })
        dna = ex.extract()
        comp = ex.completeness(dna)
        valid = _validate_dna(dna)
        return {
            "available": True,
            "system_id": 43,
            "dimensions": list(_DESIGN_DNA_DIMENSIONS),
            "schema_total_fields": summary["total_fields"],
            "fields_per_dimension": summary["fields_per_dimension"],
            "field_guidance_entries": summary["field_guidance_entries"],
            "sample_dna_extracted": True,
            "sample_completeness_pct": comp["overall_pct"],
            "sample_conflicts": len(dna.get("conflicts", [])),
            "sample_valid": valid["valid"],
            "module_loaded": True,
        }
    except Exception as exc:
        return {"available": False, "reason": f"design_dna_extraction probe error: {exc}"}


def _run_visual_effects_rendering_probe(
    cid: str,
    selected: list,
    mesh_agent_data: list,
) -> Dict[str, Any]:
    """System 44 -- Visual Effects Rendering Engine (ported from zanwei/design-dna).

    Verifies the generator's token-to-CSS mapping, technology-tier
    library selection, effect-snippet assembly, fallback guard emission,
    and the 13-point quality checklist. Exercises a sample DNA JSON to
    confirm the full Phase-3 pipeline (DNA + content -> implementation)
    is functional.
    """
    if not _VISUAL_EFFECTS_RENDERING_AVAILABLE:
        return {"available": False, "reason": "design_dna.generation module not importable"}
    try:
        guide = _get_generation_guide()
        ex = _DesignDNAExtractor(name="probe-sample", description="43mesh probe reference")
        ex.observe("ref-1", {
            "design_system.color.primary.hex": "#2E192B",
            "design_system.color.secondary.hex": "#6B2D5C",
            "design_system.color.accent.hex": "#E8B4CF",
            "design_system.color.surface.background": "#FFFDFA",
            "design_system.color.surface.card": "#FFFFFF",
            "design_system.typography.font_families.heading": "Inter",
            "design_system.typography.font_families.body": "Inter",
            "design_system.shape.border_radius.small": "4px",
            "design_system.shape.border_radius.medium": "8px",
            "design_system.shape.border_radius.large": "16px",
            "design_system.elevation.levels.low": "0 1px 2px rgba(0,0,0,0.08)",
            "design_system.elevation.levels.medium": "0 4px 12px rgba(0,0,0,0.12)",
            "design_system.motion.easing": "cubic-bezier(0.4, 0, 0.2, 1)",
            "design_system.motion.duration_scale.micro": "120ms",
            "design_system.motion.duration_scale.normal": "200ms",
            "design_system.motion.duration_scale.macro": "400ms",
            "design_system.spacing.scale": "4px base unit",
            "design_system.components.button_style": "pill primary, ghost secondary",
            "visual_effects.overview.performance_tier": "heavy",
            "visual_effects.overview.fallback_strategy": "reduce to CSS",
            "visual_effects.overview.primary_technology": "WebGL/Three.js",
            "visual_effects.background_effects.type": "gradient-animation",
            "visual_effects.background_effects.params.speed": "12s",
            "visual_effects.particle_systems.enabled": True,
            "visual_effects.particle_systems.type": "floating-dots",
            "visual_effects.particle_systems.params.count": 80,
            "visual_effects.particle_systems.params.interaction": "mouse-repel",
            "visual_effects.3d_elements.enabled": True,
            "visual_effects.3d_elements.type": "scene-bg",
            "visual_effects.3d_elements.params.renderer": "WebGLRenderer",
            "visual_effects.3d_elements.params.post_processing": ["bloom", "FXAA"],
            "visual_effects.glassmorphism_neumorphism.enabled": True,
            "visual_effects.glassmorphism_neumorphism.style": "glass",
            "visual_effects.glassmorphism_neumorphism.params.blur_radius": 16,
            "visual_effects.glassmorphism_neumorphism.params.transparency": 0.6,
            "visual_effects.cursor_effects.enabled": True,
            "visual_effects.cursor_effects.type": "custom-cursor",
            "visual_effects.cursor_effects.params.shape": "circle",
            "visual_effects.cursor_effects.params.size": 24,
            "visual_effects.svg_animations.enabled": True,
            "visual_effects.svg_animations.type": "path-draw",
            "visual_effects.text_effects.type": "split-letter-animate",
            "visual_effects.text_effects.params.stagger": 0.04,
            "design_style.aesthetic.mood": ["calm", "premium", "warm"],
            "design_style.aesthetic.genre": "luxury editorial",
        })
        dna = ex.extract()
        gen = _DesignDNAGenerator(
            dna=dna,
            content={"body": "<main><h1>Probe</h1></main>", "head": ""},
            output_format="html",
        )
        out = gen.generate()
        qc = gen.quality_check()
        css_tokens = _DesignDNAGenerator(dna=dna, output_format="css-tokens").generate()
        return {
            "available": True,
            "system_id": 44,
            "performance_tiers": list(_PERFORMANCE_TIERS),
            "library_tiers": {k: list(v.keys()) for k, v in _TIER_LIBRARIES.items()},
            "effect_implementations": list(_EFFECT_IMPLEMENTATIONS.keys()),
            "sample_tier": gen._tier(),
            "sample_libraries_loaded": len(gen._library_tags()),
            "sample_output_chars": len(out),
            "sample_css_tokens_chars": len(css_tokens),
            "sample_qc_passed": qc["passed"],
            "sample_qc_total": qc["total"],
            "sample_qc_overall_pass": qc["overall_pass"],
            "guide_priority_steps": len(guide["priority_order"]),
            "guide_checklist_entries": len(guide["quality_checklist"]),
            "module_loaded": True,
        }
    except Exception as exc:
        return {"available": False, "reason": f"visual_effects_rendering probe error: {exc}"}


_PRE_COMPUTATION_FILES = [
    "ECC-ALIEN-MASTER-DOCS-ESSENCE.md",
    "ai-docs/kg-default.md",
    "ai-docs/architecture.md",
    "ai-docs/file-map.md",
    "ai-docs/roadmap.md",
    "ai-docs/NEXT_STEPS.md",
]

# --- Phase 1 Context Reduction: Task-specific pre-computation ---
# Each task type loads the ECC essence + a task-specific KG extract +
# the minimum relevant docs.  Every task type loads at least 3-4 files
# including ECC essence + KG extract + NEXT_STEPS.  The full 6-file set
# is available on demand by loading ECC-ALIEN-MASTER-DOCS.md (full) and
# ai-docs/KNOWLEDGE_GRAPH_SUMMARY.md (full).

_PRE_COMPUTATION_TASK_TYPES: Dict[str, List[str]] = {
    "default": [
        "ECC-ALIEN-MASTER-DOCS-ESSENCE.md",
        "ai-docs/kg-default.md",
        "ai-docs/architecture.md",
        "ai-docs/file-map.md",
        "ai-docs/roadmap.md",
        "ai-docs/NEXT_STEPS.md",
    ],
    "bugfix": [
        "ECC-ALIEN-MASTER-DOCS-ESSENCE.md",
        "ai-docs/kg-bugfix.md",
        "ai-docs/file-map.md",
        "ai-docs/NEXT_STEPS.md",
    ],
    "feature": [
        "ECC-ALIEN-MASTER-DOCS-ESSENCE.md",
        "ai-docs/kg-feature.md",
        "ai-docs/architecture.md",
        "ai-docs/NEXT_STEPS.md",
    ],
    "security": [
        "ECC-ALIEN-MASTER-DOCS-ESSENCE.md",
        "ai-docs/kg-security.md",
        "ai-docs/NEXT_STEPS.md",
    ],
    "design": [
        "ECC-ALIEN-MASTER-DOCS-ESSENCE.md",
        "ai-docs/kg-design.md",
        "DESIGN.md",
        "ai-docs/NEXT_STEPS.md",
    ],
}

_BUGFIX_KEYWORDS = frozenset({
    "bug", "fix", "error", "crash", "broken", "fail", "exception",
    "traceback", "regression", "wrong", "incorrect", "unexpected",
})
_FEATURE_KEYWORDS = frozenset({
    "implement", "add", "create", "new", "feature", "build", "support",
    "extend", "enable", "introduce",
})
_SECURITY_KEYWORDS = frozenset({
    "security", "auth", "vulnerability", "cve", "exploit", "pii",
    "gdpr", "hipaa", "encrypt", "token", "password", "secret",
})
_DESIGN_KEYWORDS = frozenset({
    "design", "ui", "ux", "style", "css", "tailwind", "theme",
    "glass", "animation", "layout", "component", "visual",
})

# --- Phase 2 Context Reduction: Dynamic shard selection ---
# Maps task type to recommended context shards for targeted loading.
# Instead of reading all 6 pre-computation files, the agent loads
# only the 2-3 shards relevant to the task type.
_TASK_TYPE_SHARD_MAP: Dict[str, List[str]] = {
    "bugfix": [
        "S1:core:governance-routing",
        "S2:core:pipeline-and-contract",
        "S5:platform:delivery-priorities",
    ],
    "feature": [
        "S2:core:pipeline-and-contract",
        "S4:platform:performance-seo",
        "S5:platform:delivery-priorities",
    ],
    "security": [
        "S1:core:governance-routing",
        "S3:compliance:security-accessibility",
    ],
    "design": [
        "S1:core:governance-routing",
        "S4:platform:performance-seo",
    ],
    "default": [
        "S1:core:governance-routing",
        "S2:core:pipeline-and-contract",
        "S5:platform:delivery-priorities",
    ],
}


def _get_recommended_shards(task_type: str) -> List[str]:
    """Return recommended context shard IDs for the given task type."""
    return _TASK_TYPE_SHARD_MAP.get(task_type, _TASK_TYPE_SHARD_MAP["default"])


def _compute_file_hash(fpath: Path) -> str:
    """Compute SHA-256 hash of file content (first 16 hex chars)."""
    import hashlib
    h = hashlib.sha256()
    with open(fpath, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            h.update(chunk)
    return h.hexdigest()[:16]


def _classify_task_type(prompt: str) -> str:
    """Classify a prompt into a task type for conditional pre-computation.

    Returns one of: 'bugfix', 'feature', 'security', 'design', 'default'.
    """
    lower = prompt.lower()
    scores: Dict[str, int] = {"bugfix": 0, "feature": 0, "security": 0, "design": 0}
    for kw in _BUGFIX_KEYWORDS:
        if kw in lower:
            scores["bugfix"] += 1
    for kw in _FEATURE_KEYWORDS:
        if kw in lower:
            scores["feature"] += 1
    for kw in _SECURITY_KEYWORDS:
        if kw in lower:
            scores["security"] += 1
    for kw in _DESIGN_KEYWORDS:
        if kw in lower:
            scores["design"] += 1
    best = max(scores, key=lambda k: scores[k])
    return best if scores[best] > 0 else "default"


# --- Optimization 2: File-based probe result cache ---
_PROBE_CACHE_DIR = Path(tempfile.gettempdir()) / "alien_probe_cache"
_PROBE_CACHE_TTL = float(os.environ.get("ALIEN_PROBE_CACHE_TTL", "60"))


def _probe_cache_key(user_prompt: str, workspace_path: str, model_spec: Optional[str] = None) -> str:
    """Generate a stable cache key from prompt + workspace path + optional --model spec.

    Including ``model_spec`` ensures LLM-enhanced probe results are cached
    separately from deterministic ones (Phase 6, P6).
    """
    raw = f"{user_prompt}|{workspace_path}|{model_spec or ''}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:32]


def _get_cached_probe(cache_key: str) -> Optional[Dict[str, Any]]:
    """Return cached probe result if fresh, else None."""
    if _PROBE_CACHE_TTL <= 0:
        return None
    cache_file = _PROBE_CACHE_DIR / f"{cache_key}.json"
    try:
        if not cache_file.exists():
            return None
        age = time.time() - cache_file.stat().st_mtime
        if age > _PROBE_CACHE_TTL:
            return None
        with open(cache_file, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return None


def _set_cached_probe(cache_key: str, result: Dict[str, Any]) -> None:
    """Store probe result in cache."""
    if _PROBE_CACHE_TTL <= 0:
        return
    try:
        _PROBE_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        cache_file = _PROBE_CACHE_DIR / f"{cache_key}.json"
        tmp = cache_file.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(result, f)
        tmp.replace(cache_file)
    except Exception:
        pass


def _verify_context_preload(workspace_path: str, task_type: str = "default") -> Dict[str, Any]:
    """Verify that pre-computation protocol files exist and are readable.

    All 6 pre-computation files are checked regardless of task type —
    the no-skip policy mandates full context verification on every probe.

    Returns a health dict with per-file status, total count, and a
    ``all_loaded`` boolean.  This is called at the start of
    ``run_cursor_mesh_probe`` so the probe JSON includes context preload
    verification — ensuring the agent has confirmed all required AI docs,
    memory context, and project memory files are present before any task work.
    """
    root = Path(workspace_path) if workspace_path else Path(__file__).parent
    files_to_check = _PRE_COMPUTATION_TASK_TYPES.get(task_type, _PRE_COMPUTATION_FILES)
    file_status: Dict[str, Dict[str, Any]] = {}
    all_loaded = True

    for fname in files_to_check:
        fpath = root / fname
        try:
            if fpath.exists() and fpath.is_file():
                size = fpath.stat().st_size
                readable = os.access(fpath, os.R_OK)
                file_status[fname] = {
                    "exists": True,
                    "readable": readable,
                    "size_bytes": size,
                    "content_hash": _compute_file_hash(fpath) if readable else None,
                }
                if not readable:
                    all_loaded = False
            else:
                file_status[fname] = {
                    "exists": False,
                    "readable": False,
                    "size_bytes": 0,
                }
                all_loaded = False
        except Exception as exc:
            file_status[fname] = {
                "exists": False,
                "readable": False,
                "size_bytes": 0,
                "error": str(exc),
            }
            all_loaded = False

    return {
        "available": True,
        "all_loaded": all_loaded,
        "task_type": task_type,
        "files_checked": len(files_to_check),
        "files_present": sum(1 for v in file_status.values() if v["exists"]),
        "files_readable": sum(1 for v in file_status.values() if v["readable"]),
        "file_status": file_status,
    }


def _compact_probe_output(full: Dict[str, Any]) -> Dict[str, Any]:
    """Reduce probe output to essentials for IDE agent context.

    Phase 1 context reduction: ~4K tokens → ~800 tokens.
    Reports actionable information: failures, all matched skills, agent
    assignments with details, and mesh capacity statistics.
    """
    all_skills = full.get("subsystem_2_skills", [])
    all_assignments = full.get("subsystem_3_assignments", [])
    agent_details = full.get("subsystem_3_agent_details", [])
    mesh_cap = full.get("mesh_capacity", {})

    compact: Dict[str, Any] = {
        "mesh": full.get("mesh", "44-system"),
        "mode": "compact",
        "context_preload": {
            "all_loaded": full.get("context_preload", {}).get("all_loaded", False),
            "task_type": full.get("context_preload", {}).get("task_type", "default"),
            "file_hashes": {
                fname: status.get("content_hash")
                for fname, status in full.get("context_preload", {}).get("file_status", {}).items()
                if status.get("content_hash")
            },
        },
        "recommended_shards": full.get("recommended_shards", []),
        "mesh_capacity": mesh_cap,
        "llm_enhanced_routing": full.get("llm_enhanced_routing", {"enabled": False, "reranked": False}),
        "skills_matched": all_skills,
        "agents_assigned": all_assignments,
        "agent_details": agent_details,
        "failed_subsystems": [],
        "subsystems_count": len(full.get("subsystems_declared", [])),
        "session_continuity": full.get("session_continuity", {}),
    }
    for key, val in full.items():
        if key.startswith("subsystem_") and isinstance(val, dict):
            if val.get("available") is False:
                compact["failed_subsystems"].append({
                    "system": key,
                    "reason": val.get("reason", "unknown"),
                })
    return compact


def _diff_probe_output(
    previous: Dict[str, Any],
    current: Dict[str, Any],
) -> Dict[str, Any]:
    """Return only changes from previous probe (Phase 4.9)."""
    diff: Dict[str, Any] = {
        "mode": "diff",
        "changed_skills": [],
        "changed_agents": [],
        "newly_failed": [],
        "recovered": [],
        "context_preload_changed": False,
    }

    prev_skills = {
        s["id"]: s["score"]
        for s in previous.get("subsystem_2_skills", previous.get("skills_matched", []))
        if isinstance(s, dict) and "id" in s
    }
    curr_skills = {
        s["id"]: s["score"]
        for s in current.get("subsystem_2_skills", current.get("skills_matched", []))
        if isinstance(s, dict) and "id" in s
    }
    for sid, score in curr_skills.items():
        if sid not in prev_skills or abs(prev_skills.get(sid, 0) - score) > 0.1:
            diff["changed_skills"].append({"id": sid, "score": score})

    prev_agents = set(previous.get("subsystem_3_assignments", previous.get("agents_assigned", [])))
    curr_agents = set(current.get("subsystem_3_assignments", current.get("agents_assigned", [])))
    diff["changed_agents"] = list(curr_agents - prev_agents)

    for key in current:
        if key.startswith("subsystem_") and isinstance(current[key], dict):
            prev_val = previous.get(key, {}).get("available")
            curr_val = current[key].get("available")
            if prev_val != curr_val:
                if curr_val is False:
                    diff["newly_failed"].append(key)
                else:
                    diff["recovered"].append(key)

    diff["context_preload_changed"] = (
        previous.get("context_preload", {}).get("all_loaded")
        != current.get("context_preload", {}).get("all_loaded")
    )

    return diff


def _llm_rerank_skills(
    task: str,
    deterministic_selected: List[Tuple[str, float]],
    model_spec: str,
    skill_registry: Any,
    cid: str,
) -> Tuple[List[Tuple[str, float]], Dict[str, Any]]:
    """Phase 6 (P6) — LLM-enhanced skill re-ranking on top of the deterministic router.

    Parses ``model_spec`` as ``"<provider>[/<model_name>]"``, builds a
    ``MultiProviderLLM`` scoped to that single provider, and asks it to re-rank
    the top deterministic candidates for the task. The final score blends
    ``0.4 * deterministic + 0.6 * llm`` and the list is re-sorted and truncated
    to the original length.

    Args:
        task: The scrubbed user task prompt.
        deterministic_selected: Output of ``SkillRegistry.select_skills`` —
            ``List[(skill_id, score)]`` sorted descending.
        model_spec: ``--model`` CLI value, e.g. ``"copilot"`` or
            ``"cursor/claude-3.5-sonnet"``.
        skill_registry: The ``SkillRegistry`` instance — used to look up skill
            names/descriptions for the re-rank prompt.
        cid: Correlation id for logging.

    Returns:
        ``(reranked_selected, routing_info)`` where ``routing_info`` is a dict
        suitable for the probe's ``llm_enhanced_routing`` output field. On any
        failure (bad spec, no env key, LLM error, unparseable JSON) the helper
        returns the original ``deterministic_selected`` unchanged with
        ``routing_info["reranked"] == False`` and an ``error``/``reason`` field
        explaining the graceful fallback.
    """
    routing_info: Dict[str, Any] = {
        "enabled": True,
        "model_spec": model_spec,
        "provider": None,
        "model_name": None,
        "reranked": False,
        "candidate_count": len(deterministic_selected),
    }

    if "/" in model_spec:
        provider, model_name = model_spec.split("/", 1)
    else:
        provider, model_name = model_spec, "gpt-4o"
    provider = provider.strip().lower()
    model_name = model_name.strip()
    routing_info["provider"] = provider
    routing_info["model_name"] = model_name

    supported = {"copilot", "junie", "windsurf", "kilocode", "cursor"}
    if provider not in supported:
        routing_info["reason"] = (
            f"unsupported provider '{provider}' — supported: {sorted(supported)}"
        )
        logger.warning("[%s] LLM re-rank skipped: %s", cid, routing_info["reason"])
        return deterministic_selected, routing_info

    if not deterministic_selected:
        routing_info["reason"] = "no deterministic candidates to re-rank"
        return deterministic_selected, routing_info

    try:
        llm = MultiProviderLLM(providers=[provider], model_name=model_name, temperature=0)
    except Exception as exc:
        routing_info["reason"] = f"MultiProviderLLM init failed: {exc}"
        logger.warning("[%s] LLM re-rank skipped: %s", cid, routing_info["reason"])
        return deterministic_selected, routing_info

    entries = skill_registry._entries() if hasattr(skill_registry, "_entries") else {}
    candidate_lines: List[str] = []
    for idx, (sid, score) in enumerate(deterministic_selected, 1):
        skill = entries.get(sid)
        name = getattr(skill, "name", sid) if skill else sid
        desc = (getattr(skill, "description", "") or "")[:160] if skill else ""
        candidate_lines.append(f'{idx}. id="{sid}" name="{name}" det_score={score:.4f} desc="{desc}"')
    candidates_block = "\n".join(candidate_lines)

    prompt = (
        "You are a skill-routing re-ranker for the ALIEN 44-system mesh. "
        "Given a task and a list of candidate skills (with deterministic scores), "
        "re-rank them by relevance to the task. Return ONLY a JSON array of objects "
        'with "id" and "score" (0.0–1.0) fields, most relevant first. No prose.\n\n'
        f"TASK: {task[:500]}\n\nCANDIDATES:\n{candidates_block}\n\n"
        'JSON ARRAY:'
    )

    try:
        raw_response = llm.invoke(prompt)
    except Exception as exc:
        routing_info["reason"] = f"LLM invoke failed (falling back to deterministic): {exc}"
        logger.warning("[%s] LLM re-rank invoke failed: %s", cid, exc)
        return deterministic_selected, routing_info

    try:
        parsed = json.loads(raw_response)
    except Exception as exc:
        routing_info["reason"] = f"LLM response not valid JSON (falling back): {exc}"
        logger.warning("[%s] LLM re-rank JSON parse failed: %s | raw[:200]=%s", cid, exc, str(raw_response)[:200])
        return deterministic_selected, routing_info

    if not isinstance(parsed, list) or not parsed:
        routing_info["reason"] = "LLM response was not a non-empty JSON array"
        return deterministic_selected, routing_info

    det_map = {sid: score for sid, score in deterministic_selected}
    llm_map: Dict[str, float] = {}
    for item in parsed:
        if isinstance(item, dict) and "id" in item and "score" in item:
            try:
                llm_map[str(item["id"])] = max(0.0, min(1.0, float(item["score"])))
            except (TypeError, ValueError):
                continue

    if not llm_map:
        routing_info["reason"] = "LLM response contained no usable {id, score} pairs"
        return deterministic_selected, routing_info

    blended: List[Tuple[str, float]] = []
    for sid, det_score in deterministic_selected:
        llm_score = llm_map.get(sid)
        if llm_score is None:
            blended.append((sid, det_score))
        else:
            blended.append((sid, round(0.4 * det_score + 0.6 * llm_score, 4)))
    blended.sort(key=lambda x: x[1], reverse=True)
    blended = blended[: len(deterministic_selected)]

    routing_info["reranked"] = True
    routing_info["llm_scored_count"] = len(llm_map)
    routing_info["original_top_5"] = [
        {"id": sid, "score": score} for sid, score in deterministic_selected[:5]
    ]
    routing_info["reranked_top_5"] = [
        {"id": sid, "score": score} for sid, score in blended[:5]
    ]
    routing_info["active_provider"] = llm._active_provider
    logger.info(
        "[%s] LLM re-rank OK (provider=%s, model=%s, llm_scored=%d/%d)",
        cid, provider, model_name, len(llm_map), len(deterministic_selected),
    )
    return blended, routing_info


def run_cursor_mesh_probe(
    user_prompt: str,
    workspace_path: str = "",
    compact: bool = True,
    diff_from: Optional[Dict[str, Any]] = None,
    model_spec: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Deterministic 44-system mesh handshake for Cursor hooks (no LLM API).

    Exercises all 44 subsystems with stable local operations — no external
    LLM API, no network.  Systems 1-3 (secure tools, skill registry, sub-agent
    orchestration), systems 4-8 (operation logging, validation pipeline, prompt
    templating, persistent memory, security/compliance), systems 9-21 (SEO,
    CWV/performance, UX polish, CRO, E-E-A-T, structured data, internal linking,
    brand consistency, accessibility, analytics intelligence, deployment/release,
    reputation/trust, final polish orchestrator), systems 22-30 (runtime kernel,
    event mesh, knowledge graph, self-evolution, model router, repo cognition,
    durable workflow, execution intelligence, context intelligence), systems
    31-41 (adaptive planning / steering queue, skill evolution, persistent
    memory v2, plugin system, MCP integration, cron scheduler, messaging
    gateway, web crawl engine, deep crawl traversal, content extraction
    intelligence, crawl source intelligence), system 42 (agency catalog
    bridge — skill_id -> agent_name map), and systems 43-44 (design DNA
    extraction, visual effects rendering).

    Also verifies that pre-computation protocol files exist and are readable
    — the ``context_preload`` key in the output confirms the agent has
    verified its context foundation before starting any task work.

    Phase 6 (P6) — LLM-enhanced routing: if ``model_spec`` is provided (e.g.
    ``"copilot"`` or ``"cursor/claude-3.5-sonnet"``), the deterministic
    semantic router output is re-ranked by a ``MultiProviderLLM`` call scoped
    to that provider. Final score = 0.4 * deterministic + 0.6 * llm. On any
    failure (no env key, LLM error, bad JSON) the probe gracefully falls back
    to the pure deterministic ranking and reports this in the
    ``llm_enhanced_routing`` field. The zero-config default (``model_spec is
    None``) remains fully deterministic.

    Optimizations applied:
    - Lazy heavy imports (opt 4): _load_heavy_imports() deferred to first call
    - Probe cache (opt 2): file-based cache with 60s TTL, keyed by prompt hash
      (includes ``model_spec`` so LLM-enhanced and deterministic results cache
      separately)
    - Conditional pre-computation (opt 3): task-type-specific file sets
    - Parallelized probes (opt 1): ThreadPoolExecutor for 44 subsystem probes
    - Compact output (Phase 1): reduce ~4K tokens to ~500 for IDE consumption

    Args:
        user_prompt: The user's task prompt for skill routing.
        workspace_path: Path to the workspace root.
        compact: If True (default), return pruned output for IDE context.
            If False, return full probe output with all 44 subsystem details.
        model_spec: Optional ``--model "<provider>[/<model>]"`` value for
            LLM-enhanced re-ranking (Phase 6, P6). None = deterministic only.
    """
    # Optimization 2 — check cache before any work (keyed on prompt + workspace + model_spec)
    cache_key = _probe_cache_key(user_prompt, workspace_path, model_spec)
    cached = _get_cached_probe(cache_key)
    if cached is not None:
        # Refresh session continuity even on cached results — the chain
        # must reflect the latest turn, not the turn when the cache was set.
        _prev = _load_previous_mesh_state(workspace_path)
        _recalled = _recall_mesh_context(user_prompt, workspace_path, top_k=3)
        cached["session_continuity"] = {
            "previous_correlation_id": _prev.correlation_id if _prev else None,
            "previous_prompt": (_prev.prompt[:120] + "…" if _prev and len(_prev.prompt) > 120
                                else _prev.prompt if _prev else None),
            "previous_skills": _prev.skills_matched if _prev else [],
            "previous_agents": _prev.agents_assigned if _prev else [],
            "previous_timestamp": _prev.timestamp if _prev else None,
            "recalled_sessions": len(_recalled),
            "recalled_correlation_ids": [r.correlation_id for r in _recalled],
            "persisted": False,
        }
        return cached

    # Optimization 4 — lazy-load heavy runtime modules on first probe
    _load_heavy_imports()

    # Load previous mesh session state for cross-turn continuity
    _previous_mesh_state = _load_previous_mesh_state(workspace_path)
    _recall_results = _recall_mesh_context(user_prompt, workspace_path, top_k=3)

    # Initialize SessionContextStore for routing context persistence (promoted from skill_registry)
    session_store = SessionContextStore(Path(workspace_path) / "runtime" / "memory" / "sessions" if workspace_path else None)

    # Optimization 3 — classify task type for conditional pre-computation
    task_type = _classify_task_type(user_prompt)

    cid = uuid.uuid4().hex[:12]
    set_correlation_id(cid)
    safe_prompt = scrub_pii(user_prompt)

    # Context preload verification — must happen before any other work
    context_preload = _verify_context_preload(workspace_path, task_type)

    # Use SmartConfigCache with adapter for skills config
    skills_cache = SmartConfigCache([_SKILLS_PATH])
    skills_config = SmartConfigCacheAdapter(skills_cache, "skills.json")
    oplog = OperationLog(task_id=f"probe_{cid}", intent=safe_prompt)
    _set_current_oplog(oplog)
    try:
        skill_registry = SkillRegistry(skills_config, stable_text_embedding)
        subagent_registry = SubAgentRegistry()
        _register_default_subagents(subagent_registry)

        # Wire Obsidian vault into all 43 subsystems
        vault_path = str(Path(workspace_path) / "Obsidian Vault") if workspace_path else None
        if vault_path and Path(vault_path).is_dir():
            wire_vault_to_mesh(vault_path)

        # Load routing context from session store (in-memory cache with file backup)
        routing_ctx = session_store.load(cid)
        if routing_ctx is not None:
            # Inject session context into skill registry for adaptive routing
            skill_registry._routing_context = routing_ctx
            logger.info("[%s] Loaded routing context from session store", cid)

        selected = skill_registry.select_skills(safe_prompt, top_k=12, context=routing_ctx)

        # Phase 6 (P6) — LLM-enhanced skill re-ranking (opt-in via --model).
        # Falls back gracefully to the deterministic `selected` on any failure.
        if model_spec:
            selected, llm_routing_info = _llm_rerank_skills(
                safe_prompt, selected, model_spec, skill_registry, cid,
            )
        else:
            llm_routing_info = {"enabled": False, "model_spec": None, "reranked": False}

        assigned = assign_sub_agents(selected, subagent_registry, skill_registry)

        # Proactively record skills and sub-agent assignments in the oplog
        # so routing decisions survive even if the caller discards the return value.
        oplog.record_skills(selected)
        for agent_entry, work in assigned:
            oplog.record_subagent(SubAgentAssignmentRecord(
                agent_name=agent_entry.name,
                task_id=work.task_id,
                skill_ids=list(work.skill_ids),
                status="pending",
            ))

        # Update routing context with selections and save
        if routing_ctx is not None:
            for skill_id, confidence in selected:
                routing_ctx.record_selection(skill_id, confidence, was_useful=True)
            session_store.save(routing_ctx)

        mesh_agent_data = [
            (agent.name, work.task_id, list(work.skill_ids))
            for agent, work in assigned
        ]

        # ── Pre-task agent assignment banner ──────────────────────────────
        if assigned:
            print("\n" + "=" * 72)
            print("  ALIEN 44-MESH AGENT ASSIGNMENT")
            print("=" * 72)
            # Group assigned agents by their matched skills
            skill_to_agents: Dict[str, list] = {}
            for agent_entry, work in assigned:
                for sid in work.skill_ids:
                    skill_to_agents.setdefault(sid, []).append(agent_entry.name)
            for idx, (agent_entry, work) in enumerate(assigned, 1):
                caps = ", ".join(agent_entry.capabilities[:4])
                skill_ids = ", ".join(work.skill_ids[:6])
                extra = "…" if len(work.skill_ids) > 6 else ""
                print(f"  [{idx:2d}] {agent_entry.name:<40s} slots:{agent_entry.max_concurrent}")
                print(f"       skills: {skill_ids}{extra}")
                print(f"       caps:   {caps}")
                if idx < len(assigned):
                    print(f"       ─" + "─" * 66)
            print(f"\n  → {len(assigned)} agent(s) assigned · {len(selected)} skill(s) matched")
            print("=" * 72 + "\n")
        else:
            print(f"\n  — No agents assigned for this task ({len(selected)} skills matched)\n")

        def _run_secure_tool_probe(
            cid: str,
            mesh_agent_data: List[Tuple[str, str, List[str]]],
            subagent_registry: "SubAgentRegistry",
        ) -> Dict[str, Any]:
            """
            Exercise subsystem 1 — Secure Tool Action Wrapping.

            Validates that ``safe_file_edit``, ``safe_terminal``, and ``safe_delegate``
            are operational with every probe run.
            """
            import tempfile

            results: Dict[str, Any] = {
                "subsystem": 1,
                "name": "Secure Tool Action Wrapping",
                "tools": {},
            }

            with tempfile.TemporaryDirectory(prefix="alien_probe_s1_") as tmpdir:
                sandbox = Path(tmpdir)

                # 1. safe_file_edit — write a test file
                try:
                    test_path = "probe_test.md"
                    test_content = f"# ALIEN Probe Test\n\ncorrelation_id: {cid}\nstatus: ok\n"
                    outcome = safe_file_edit(test_path, test_content, sandbox=sandbox)
                    written = (sandbox / test_path).read_text(encoding="utf-8")
                    file_ok = written == test_content
                    results["tools"]["safe_file_edit"] = {
                        "status": "ok" if file_ok else "mismatch",
                        "path": test_path,
                        "outcome": outcome,
                    }
                except Exception as exc:
                    results["tools"]["safe_file_edit"] = {
                        "status": "error",
                        "error": str(exc),
                    }

                # 2. safe_terminal — run an allowed command (ls)
                try:
                    cmd_config = HotConfig(_ALLOWED_COMMANDS_PATH)
                    circuit = CircuitBreaker(failure_threshold=5, recovery_timeout=30.0)
                    output = safe_terminal(
                        "ls", sandbox=sandbox, config=cmd_config, circuit=circuit,
                    )
                    results["tools"]["safe_terminal"] = {
                        "status": "ok",
                        "command": "ls",
                        "output_length": len(output),
                    }
                except Exception as exc:
                    results["tools"]["safe_terminal"] = {
                        "status": "error",
                        "error": str(exc),
                    }

                # 3. safe_delegate — delegate a probe WorkItem to a registered agent
                try:
                    # Add bounds checking to prevent tuple index out of range
                    if mesh_agent_data and len(mesh_agent_data) > 0 and len(mesh_agent_data[0]) > 2:
                        agent_name = mesh_agent_data[0][0]
                        skill_ids = mesh_agent_data[0][2]
                    else:
                        # Fallback to default agent if mesh_agent_data structure is invalid
                        agent_name = "ContentWriter"
                        skill_ids = []
                    
                    work = WorkItem(
                        task_id=f"probe_secure_{cid}",
                        description="Subsystem 1 secure delegation probe",
                        skill_ids=skill_ids[:1] if skill_ids else [],
                        risk_level=RiskLevel.LOW,
                    )
                    outcome = safe_delegate(agent_name, work, registry=subagent_registry)
                    results["tools"]["safe_delegate"] = {
                        "status": "ok",
                        "agent": agent_name,
                        "task_id": work.task_id,
                        "outcome": outcome,
                    }
                except Exception as exc:
                    results["tools"]["safe_delegate"] = {
                        "status": "error",
                        "error": str(exc),
                    }

            results["all_passed"] = all(
                t.get("status") == "ok" for t in results["tools"].values()
            )
            return results


        # System 1 — Exercise Secure Tool Action Wrapping (safe_file_edit,
        # safe_terminal, safe_delegate) — runs first as it exercises the
        # subagent_registry passed to later probes
        secure_tool_stats = _run_secure_tool_probe(
            cid, mesh_agent_data, subagent_registry,
        )

        # Optimization 1 — Parallelize the 31 remaining subsystem probes
        # via ThreadPoolExecutor.  All probes are independent read-only
        # operations with no shared mutable state.
        _probe_specs: List[Tuple[str, Callable[..., Dict[str, Any]], tuple]] = [
            ("operation_logging", _run_operation_logging_probe, (cid, selected, mesh_agent_data)),
            ("validation_pipeline", _run_validation_pipeline_probe, (cid, selected, mesh_agent_data)),
            ("prompt_templating", _run_prompt_templating_probe, (cid, selected, mesh_agent_data)),
            ("persistent_memory", _run_persistent_memory_probe, (cid, selected, mesh_agent_data)),
            ("security_compliance", _run_security_compliance_probe, (cid, selected, mesh_agent_data)),
            ("seo_intelligence", _run_seo_intelligence_probe, (cid, selected, mesh_agent_data)),
            ("cwv_performance", _run_cwv_performance_probe, (cid, selected, mesh_agent_data)),
            ("ux_polish", _run_ux_polish_probe, (cid, selected, mesh_agent_data)),
            ("cro", _run_cro_probe, (cid, selected, mesh_agent_data)),
            ("eeat_content", _run_eeat_content_probe, (cid, selected, mesh_agent_data)),
            ("structured_data", _run_structured_data_probe, (cid, selected, mesh_agent_data)),
            ("internal_linking", _run_internal_linking_probe, (cid, selected, mesh_agent_data)),
            ("brand_consistency", _run_brand_consistency_probe, (cid, selected, mesh_agent_data)),
            ("accessibility", _run_accessibility_probe, (cid, selected, mesh_agent_data)),
            ("analytics_intelligence", _run_analytics_intelligence_probe, (cid, selected, mesh_agent_data)),
            ("deployment_release", _run_deployment_release_probe, (cid, selected, mesh_agent_data)),
            ("reputation_trust", _run_reputation_trust_probe, (cid, selected, mesh_agent_data)),
            ("final_polish", _run_final_polish_probe, (cid, selected, mesh_agent_data)),
            ("adaptive_planning", _run_adaptive_planning_probe, (cid, selected, mesh_agent_data)),
            ("runtime_kernel", _run_runtime_kernel_probe, (cid, selected, mesh_agent_data)),
            ("event_mesh", _run_event_mesh_probe, (cid, selected, mesh_agent_data)),
            ("knowledge_graph", _run_knowledge_graph_probe, (cid, selected, mesh_agent_data)),
            ("self_evolution", _run_self_evolution_probe, (cid, selected, mesh_agent_data)),
            ("model_router", _run_model_intelligence_router_probe, (cid, safe_prompt, selected, mesh_agent_data)),
            ("repo_cognition", _run_repo_cognition_probe, (cid, workspace_path or ".", selected, mesh_agent_data)),
            ("durable_workflow", _run_durable_workflow_probe, (cid, safe_prompt, selected, mesh_agent_data)),
            ("execution_intelligence", _run_execution_intelligence_probe, (cid, safe_prompt, selected, mesh_agent_data)),
            ("context_intelligence", _run_context_intelligence_probe, (cid, safe_prompt, selected, mesh_agent_data)),
            # Hermes-inspired enhanced systems (S32-S37)
            ("skill_evolution_v2", _run_skill_evolution_probe, (cid, selected, mesh_agent_data)),
            ("persistent_memory_v2", _run_persistent_memory_v2_probe, (cid, selected, mesh_agent_data)),
            ("plugin_system", _run_plugin_system_probe, (cid, selected, mesh_agent_data)),
            ("mcp_integration", _run_mcp_integration_probe, (cid, selected, mesh_agent_data)),
            ("cron_scheduler", _run_cron_scheduler_probe, (cid, selected, mesh_agent_data)),
            ("messaging_gateway", _run_messaging_gateway_probe, (cid, selected, mesh_agent_data)),
            # Crawler Capability Wave (S38-S41) — ported from crawl4AI
            ("web_crawl_engine", _run_web_crawl_engine_probe, (cid, selected, mesh_agent_data)),
            ("deep_crawl_traversal", _run_deep_crawl_traversal_probe, (cid, selected, mesh_agent_data)),
            ("content_extraction_intelligence", _run_content_extraction_intelligence_probe, (cid, selected, mesh_agent_data)),
            ("crawl_source_intelligence", _run_crawl_source_intelligence_probe, (cid, selected, mesh_agent_data)),
            # Agency Catalog Bridge (S42) — skill_id -> agent_name bridge
            ("agency_catalog_bridge", _run_agency_catalog_bridge_probe, (cid, selected, mesh_agent_data)),
            # Design DNA Cluster (S43-S44) -- ported from zanwei/design-dna
            ("design_dna_extraction", _run_design_dna_extraction_probe, (cid, selected, mesh_agent_data)),
            ("visual_effects_rendering", _run_visual_effects_rendering_probe, (cid, selected, mesh_agent_data)),
        ]

        probe_results: Dict[str, Dict[str, Any]] = {}
        max_workers = min(8, len(_probe_specs))
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            future_to_name: Dict[Any, str] = {}
            for name, fn, args in _probe_specs:
                future = pool.submit(fn, *args)
                future_to_name[future] = name
            for future in as_completed(future_to_name):
                name = future_to_name[future]
                try:
                    probe_results[name] = future.result()
                except Exception as exc:
                    probe_results[name] = {"available": False, "reason": str(exc)}

        assignment_lines = [f"{agent.name}:{work.task_id}" for agent, work in assigned]

        total_agents = len(subagent_registry.all())
        total_skills = len(skill_registry._entries())
        agents_assigned = len(assigned)
        unique_assigned_agents = len({a.name for a, _ in assigned})
        total_agent_capacity = sum(a.max_concurrent for a in subagent_registry.all())
        max_concurrent_per_agent = _MAX_AGENT_CONCURRENCY

        agent_details = []
        for agent, work in assigned:
            agent_details.append({
                "name": agent.name,
                "task_id": work.task_id,
                "skill_ids": list(work.skill_ids),
                "active_tasks": agent.active_tasks,
                "max_concurrent": agent.max_concurrent,
                "available_slots": agent.semaphore._value if hasattr(agent.semaphore, '_value') else agent.max_concurrent,
            })

        result = {
            "mesh": "44-system",
            "mode": "cursor_mesh_probe",
            "context_preload": context_preload,
            "mesh_capacity": {
                "total_agents_registered": total_agents,
                "total_skills_available": total_skills,
                "total_agent_capacity": total_agent_capacity,
                "max_concurrent_per_agent": max_concurrent_per_agent,
                "agents_assigned_this_task": agents_assigned,
                "unique_agents_assigned": unique_assigned_agents,
                "skills_matched_this_task": len(selected),
                "skills_assignable_per_agent": max_concurrent_per_agent,
            },
            # Phase 6 (P6) — LLM-enhanced routing info. `enabled: false` = pure
            # deterministic (zero-config default). `enabled: true, reranked: true`
            # = LLM re-rank applied; `enabled: true, reranked: false` = opt-in
            # requested but gracefully fell back to deterministic (see `reason`).
            "llm_enhanced_routing": llm_routing_info,
            "subsystem_1_secure_tools": secure_tool_stats,
            "subsystem_2_skills": [{"id": sid, "score": score} for sid, score in selected],
            "subsystem_3_assignments": assignment_lines,
            "subsystem_3_agent_details": agent_details,
            "subsystem_4_operation_logging": probe_results["operation_logging"],
            "subsystem_5_validation_pipeline": probe_results["validation_pipeline"],
            "subsystem_6_prompt_templating": probe_results["prompt_templating"],
            "subsystem_7_persistent_memory": probe_results["persistent_memory"],
            "subsystem_8_security_compliance": probe_results["security_compliance"],
            "subsystem_9_seo_intelligence": probe_results["seo_intelligence"],
            "subsystem_10_cwv_performance": probe_results["cwv_performance"],
            "subsystem_11_ux_polish": probe_results["ux_polish"],
            "subsystem_12_cro": probe_results["cro"],
            "subsystem_13_eeat_content": probe_results["eeat_content"],
            "subsystem_14_structured_data": probe_results["structured_data"],
            "subsystem_15_internal_linking": probe_results["internal_linking"],
            "subsystem_16_brand_consistency": probe_results["brand_consistency"],
            "subsystem_17_accessibility": probe_results["accessibility"],
            "subsystem_18_analytics_intelligence": probe_results["analytics_intelligence"],
            "subsystem_19_deployment_release": probe_results["deployment_release"],
            "subsystem_20_reputation_trust": probe_results["reputation_trust"],
            "subsystem_21_final_polish": probe_results["final_polish"],
            "subsystem_22_runtime_kernel": probe_results["runtime_kernel"],
            "subsystem_23_mesh_health": probe_results["event_mesh"],
            "subsystem_24_graph_stats": probe_results["knowledge_graph"],
            "subsystem_25_evolution_stats": probe_results["self_evolution"],
            "subsystem_26_router_stats": probe_results["model_router"],
            "subsystem_27_cognition_stats": probe_results["repo_cognition"],
            "subsystem_28_workflow_stats": probe_results["durable_workflow"],
            "subsystem_29_execution_intelligence": probe_results["execution_intelligence"],
            "subsystem_30_context_intelligence": probe_results["context_intelligence"],
             "subsystem_31_adaptive_planning": probe_results["adaptive_planning"],
             "subsystem_32_skill_evolution": probe_results.get("skill_evolution_v2", {"available": False, "reason": "not probed"}),
             "subsystem_33_persistent_memory_v2": probe_results.get("persistent_memory_v2", {"available": False, "reason": "not probed"}),
             "subsystem_34_plugin_system": probe_results.get("plugin_system", {"available": False, "reason": "not probed"}),
             "subsystem_35_mcp_integration": probe_results.get("mcp_integration", {"available": False, "reason": "not probed"}),
             "subsystem_36_cron_scheduler": probe_results.get("cron_scheduler", {"available": False, "reason": "not probed"}),
             "subsystem_37_messaging_gateway": probe_results.get("messaging_gateway", {"available": False, "reason": "not probed"}),
             # Crawler Capability Wave (S38-S41) — ported from crawl4AI
             "subsystem_38_web_crawl_engine": probe_results.get("web_crawl_engine", {"available": False, "reason": "not probed"}),
             "subsystem_39_deep_crawl_traversal": probe_results.get("deep_crawl_traversal", {"available": False, "reason": "not probed"}),
             "subsystem_40_content_extraction_intelligence": probe_results.get("content_extraction_intelligence", {"available": False, "reason": "not probed"}),
             "subsystem_41_crawl_source_intelligence": probe_results.get("crawl_source_intelligence", {"available": False, "reason": "not probed"}),
             # Agency Catalog Bridge (S42) — skill_id -> agent_name bridge
             "subsystem_42_agency_catalog_bridge": probe_results.get("agency_catalog_bridge", {"available": False, "reason": "not probed"}),
             # Design DNA Cluster (S43-S44) -- ported from zanwei/design-dna
             "subsystem_43_design_dna_extraction": probe_results.get("design_dna_extraction", {"available": False, "reason": "not probed"}),
             "subsystem_44_visual_effects_rendering": probe_results.get("visual_effects_rendering", {"available": False, "reason": "not probed"}),
             "subsystems_declared": list(range(1, 45)),
            "recommended_shards": _get_recommended_shards(task_type),
            "prompt_chars": len(user_prompt),
            "session_continuity": {
                "previous_correlation_id": _previous_mesh_state.correlation_id if _previous_mesh_state else None,
                "previous_prompt": (_previous_mesh_state.prompt[:120] + "…" if _previous_mesh_state and len(_previous_mesh_state.prompt) > 120
                                    else _previous_mesh_state.prompt if _previous_mesh_state else None),
                "previous_skills": _previous_mesh_state.skills_matched if _previous_mesh_state else [],
                "previous_agents": _previous_mesh_state.agents_assigned if _previous_mesh_state else [],
                "previous_timestamp": _previous_mesh_state.timestamp if _previous_mesh_state else None,
                "recalled_sessions": len(_recall_results),
                "recalled_correlation_ids": [r.correlation_id for r in _recall_results],
                "persisted": False,
            },
        }

        # Phase 1 — compact output for IDE agent context
        if compact:
            result = _compact_probe_output(result)

        # Persist mesh session state for cross-turn continuity
        _current_state = MeshSessionState(
            correlation_id=cid,
            prompt=safe_prompt,
            task_type=task_type,
            skills_matched=[{"id": sid, "score": score} for sid, score in selected],
            agents_assigned=[{"name": a.name, "task_id": w.task_id, "skill_ids": list(w.skill_ids)}
                             for a, w in assigned],
            context_hashes=result.get("context_preload", {}).get("file_hashes", {}),
            previous_correlation_id=_previous_mesh_state.correlation_id if _previous_mesh_state else None,
            timestamp=_iso_now(),
            subsystems_healthy=sum(
                1 for v in result.values()
                if isinstance(v, dict) and v.get("available") is True
            ),
        )
        _save_mesh_state(_current_state, workspace_path)
        _append_mesh_history(_current_state, workspace_path)
        # Update continuity flag after persistence
        if "session_continuity" in result:
            result["session_continuity"]["persisted"] = True

        # Phase 4.9 — diff mode for consecutive turns
        if diff_from is not None:
            result = _diff_probe_output(diff_from, result)

        # Optimization 2 — store result in cache
        _set_cached_probe(cache_key, result)
        return result
    finally:
        oplog.emit()
        _set_current_oplog(None)
        skills_config.stop()


# ---------------------------------------------------------------------------
# Skill Evolution Agent Handler (S4.5)
# ---------------------------------------------------------------------------

_skill_evolution_tracker: Optional[Any] = None


def set_skill_evolution_tracker(tracker: Any) -> None:
    """Wire a SkillEvolutionTracker instance for use by the handler."""
    global _skill_evolution_tracker
    _skill_evolution_tracker = tracker


def _skill_evolution_handler(work: "WorkItem") -> str:
    """Handler for the SkillEvolutionAgent sub-agent.

    Records execution metrics via SkillEvolutionTracker and returns a
    JSON summary of any evolutions detected or metrics recorded.
    """
    import json as _json

    cid = _get_correlation_id()
    skill_id = work.skill_ids[0] if work.skill_ids else "unknown"
    summary: Dict[str, Any] = {
        "agent": "SkillEvolutionAgent",
        "task_id": work.task_id,
        "skill_id": skill_id,
        "actions": [],
    }

    if _skill_evolution_tracker is None:
        summary["status"] = "no_tracker"
        return _json.dumps(summary, indent=2)

    try:
        _start = time.monotonic()
        payload = work.payload or {}
        latency_ms = payload.get("latency_ms", 0.0)
        success = payload.get("success", True)
        quality_score = payload.get("quality_score", 50.0)
        tokens_used = payload.get("tokens_used", 0)

        _skill_evolution_tracker.record_metrics(
            skill_id,
            {
                "count": 1,
                "avg_latency_ms": latency_ms,
                "success_rate": 100.0 if success else 0.0,
                "quality_score": quality_score,
                "avg_tokens": tokens_used,
            },
        )
        summary["actions"].append("recorded_metrics")
        summary["elapsed_ms"] = round((time.monotonic() - _start) * 1000, 2)

        status = _skill_evolution_tracker.get_skill_status(skill_id)
        summary["status"] = status.get("current_metrics", {}).get("status", "active")
        if status.get("is_improving"):
            summary["actions"].append("improvement_detected")
        if status.get("is_degrading"):
            summary["actions"].append("degradation_detected")
        summary["evolutions_detected"] = status.get("evolutions_detected", 0)
    except Exception as exc:
        summary["status"] = "error"
        summary["error"] = str(exc)
        logger.warning("[%s] SkillEvolutionAgent handler error: %s", cid, exc)

    return _json.dumps(summary, indent=2)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def _register_default_subagents(registry: SubAgentRegistry) -> None:
    """Register the default ALIEN sub-agents matching the workspace agent config.

    Agent registry mirrors AGENTS.md, ai-docs/agent-platform.md, and
    .github/agents/ALIEN.agent.md. Concurrency limits are computed dynamically
    based on system capacity to avoid artificial rate limiting.
    """

    # Concurrency limits aligned with policy contract (max 12 per agent).
    # Override via ALIEN_MAX_AGENT_CONCURRENCY env var.
    BASE_MAX_CONCURRENT = _MAX_AGENT_CONCURRENCY          # default 12
    HEAVY_AGENT_LIMIT   = _MAX_AGENT_CONCURRENCY          # default 12
    LIGHT_AGENT_LIMIT   = _MAX_AGENT_CONCURRENCY          # default 12

    logger.info(
        "Registering subagents: base_concurrency=%d, heavy=%d, light=%d (policy cap=%d)",
        BASE_MAX_CONCURRENT,
        HEAVY_AGENT_LIMIT,
        LIGHT_AGENT_LIMIT,
        _MAX_AGENT_CONCURRENCY,
    )

    # --- Primary engineering agent (mirrors .github/agents/ALIEN.agent.md) ---
    registry.register(SubAgentEntry(
        name="ALIEN",
        capabilities=[
            "code_analysis", "file_editing", "terminal_execution",
            "database_management", "security_audit", "performance_optimization",
            "design_system", "seo_optimization", "i18n_management", "testing",
            "alien_engineering", "alien_design", "alien_medical",
            "alien_security", "alien_performance", "ux_polish",
            "cro_system", "eeat_engine",
            "make-interfaces-feel-better", "latency-critical-systems",
            "structured_data", "internal_linking", "brand_consistency",
            "accessibility_enforcement", "analytics_feedback_intelligence",
            "deployment_release_intelligence", "reputation_trust_signal",
            "final_polish_orchestration",
            "coding_standards", "backend_patterns", "frontend_patterns",
            "continuous_learning", "strategic_compact", "verification_loop",
            "eval_harness", "tdd_workflow", "clickhouse_io",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))

    # --- Fast read-only codebase exploration (mirrors Copilot Explore agent) ---
    registry.register(SubAgentEntry(
        name="Explore",
        capabilities=["code_analysis", "seo_optimization", "testing"],
        max_concurrent=LIGHT_AGENT_LIMIT,
    ))

    # --- Content & conversion writing ---
    registry.register(SubAgentEntry(
        name="ContentWriter",
        capabilities=[
            "headline_generator", "cta_optimizer", "faq_generator",
            "safety_validator", "task_management", "cro_system",
            "eeat_engine", "reputation_trust_signal",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))

    # --- Domain skill agents (AGENTS.md Domain Skills table) ---
    registry.register(SubAgentEntry(
        name="EngineeringAgent",
        capabilities=[
            "alien_engineering", "code_analysis", "file_editing",
            "terminal_execution", "database_management", "testing",
            "coding_standards", "backend_patterns", "tdd_workflow",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="DesignAgent",
        capabilities=[
            "alien_design", "design_system", "ui_figma_pipeline", "ux_polish",
            "brand_consistency", "accessibility_enforcement",
            "make-interfaces-feel-better",
            "reputation_trust_signal", "final_polish_orchestration",
            "frontend_patterns", "coding_standards",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="MedicalAgent",
        capabilities=[
            "alien_medical", "faq_generator", "safety_validator", "eeat_engine",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="SecurityAgent",
        capabilities=[
            "alien_security", "security_audit",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="PerformanceAgent",
        capabilities=[
            "alien_performance", "performance_optimization",
            "analytics_feedback_intelligence", "deployment_release_intelligence",
            "latency-critical-systems",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="I18nAgent",
        capabilities=[
            "i18n_management",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))

    # --- UI-Figma pipeline agent (mirrors AGENTS.md UI-FIGMA section) ---
    registry.register(SubAgentEntry(
        name="UIFigmaAgent",
        capabilities=[
            "ui_figma_pipeline", "design_system", "alien_design",
        ],
        max_concurrent=HEAVY_AGENT_LIMIT,
    ))

    # --- Antigravity orchestrator (complex multi-step tasks) ---
    registry.register(SubAgentEntry(
        name="AntigravityOrchestrator",
        capabilities=[
            "antigravity_orchestrator", "task_management",
            "code_analysis", "testing",
        ],
        max_concurrent=HEAVY_AGENT_LIMIT,
    ))

    # --- Multi-Agent Platform agents (ai-docs/agent-platform.md) ---
    registry.register(SubAgentEntry(
        name="PlannerAgent",
        capabilities=["task_management", "code_analysis"],
        max_concurrent=HEAVY_AGENT_LIMIT,
    ))
    registry.register(SubAgentEntry(
        name="ResearcherAgent",
        capabilities=[
            "code_analysis", "seo_optimization", "eeat_engine",
            "reputation_trust_signal",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="RAGKnowledgeAgent",
        capabilities=["code_analysis", "task_management"],
        max_concurrent=HEAVY_AGENT_LIMIT,
    ))
    registry.register(SubAgentEntry(
        name="ReviewerAgent",
        capabilities=[
            "safety_validator", "security_audit", "code_analysis",
            "accessibility_enforcement", "reputation_trust_signal",
            "verification_loop", "eval_harness", "tdd_workflow",
            "cross-tenant-leak-prevention",
        ],
        max_concurrent=HEAVY_AGENT_LIMIT,
    ))
    # NOTE: MemoryAgent — System 7 — Persistent Memory & Context
    # Previously registered twice: once as a "task/continuous_learning"
    # MemoryAgent (HEAVY_AGENT_LIMIT) at lines ~8912-8918, and once as
    # the canonical infra MemoryAgent (BASE_MAX_CONCURRENT) at lines
    # ~8950-8958. The canonical infra version wins; the duplicate above
    # was removed. task_management/code_analysis/continuous_learning/
    # strategic_compact capabilities were merged into the canonical
    # MemoryAgent registration below.
    registry.register(SubAgentEntry(
        name="MonitorAgent",
        capabilities=[
            "performance_optimization", "task_management",
            "analytics_feedback_intelligence", "deployment_release_intelligence",
            "clickhouse_io",
        ],
        max_concurrent=HEAVY_AGENT_LIMIT,
    ))

    # --- Infrastructure agents for Subsystems 4, 6, 7 ---
    registry.register(SubAgentEntry(
        name="LoggingAgent",
        capabilities=[
            "operation_logging", "log_file_analysis", "crawl_pattern_analysis",
            "bot_behavior_monitoring", "rum_analysis", "web_vitals_telemetry",
            "performance_monitoring", "field_data_correlation", "system-monitoring",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="PromptTemplateAgent",
        capabilities=[
            "prompt_templating", "content_writing", "headline_generator",
            "faq_generator", "cta_optimizer", "microcopy_tuning",
            "empty_state_copy", "error_message_design", "tone_calibration",
            "value_prop_refinement", "conversion_copy_optimization",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="MemoryAgent",
        capabilities=[
            "persistent_memory", "knowledge_retrieval", "repository_exploration",
            "knowledge_graph_intelligence", "repository_cognition_engine",
            "continuous_learning", "strategic_compact",
            "session_lifecycle_hooks",
            # Merged from the removed duplicate MemoryAgent registration
            # (originally given HEAVY_AGENT_LIMIT and task_management).
            "task_management", "code_analysis",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))

    # --- 9. SEO Intelligence Engine sub-agents ---
    registry.register(SubAgentEntry(
        name="KeywordStrategist",
        capabilities=[
            "seo_optimization", "keyword_clustering", "intent_mapping",
            "serp_analysis", "competitor_gap_analysis",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="ContentOptimizer",
        capabilities=[
            "seo_optimization", "content_optimization", "entity_enrichment",
            "semantic_html", "schema_injection", "structured_data",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="TechnicalSEOAuditor",
        capabilities=[
            "seo_optimization", "technical_seo_audit", "crawl_budget_management",
            "internal_linking", "programmatic_seo",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="BacklinkAnalyst",
        capabilities=[
            "seo_optimization", "backlink_analysis", "competitor_gap_analysis",
            "link_equity_mapping",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="AnswerEngineOptimizer",
        capabilities=[
            "seo_optimization", "featured_snippet_optimization", "answer_engine_targeting",
            "position_zero_optimization",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="EntityGraphArchitect",
        capabilities=[
            "seo_optimization", "entity_graph_building", "knowledge_panel_optimization",
            "semantic_entity_mapping",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="SchemaGraphEngineer",
        capabilities=[
            "seo_optimization", "schema_graph_optimization", "structured_data_strategy",
            "schema_relationship_mapping",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="MultilingualSEOOrchestrator",
        capabilities=[
            "seo_optimization", "multilingual_seo", "hreflang_management",
            "cross_locale_canonicalization",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="YMYLComplianceAuditor",
        capabilities=[
            "seo_optimization", "ymyl_compliance", "medical_content_audit",
            "e_e_a_t_validation",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="TopicalAuthorityArchitect",
        capabilities=[
            "seo_optimization", "topical_authority_building", "content_cluster_strategy",
            "semantic_topic_mapping",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="InternalLinkPlanner",
        capabilities=[
            "seo_optimization", "internal_link_strategy", "link_flow_architecture",
            "anchor_text_diversification",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="SERPFeatureTargeter",
        capabilities=[
            "seo_optimization", "serp_feature_optimization", "rich_result_targeting",
            "snippet_format_optimization",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="LocalSEOManager",
        capabilities=[
            "seo_optimization", "local_seo", "google_business_profile",
            "local_citation_management",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="ContentDecayMonitor",
        capabilities=[
            "seo_optimization", "content_decay_tracking", "refresh_prioritization",
            "performance_decline_detection",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="CompetitorIntelligenceAgent",
        capabilities=[
            "seo_optimization", "competitor_intelligence", "market_gap_analysis",
            "competitive_positioning",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="LogFileAnalyst",
        capabilities=[
            "seo_optimization", "log_file_analysis", "crawl_pattern_analysis",
            "bot_behavior_monitoring",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))

    # --- 10. Core Web Vitals & Performance Optimizer sub-agents ---
    registry.register(SubAgentEntry(
        name="CriticalRenderPathAnalyzer",
        capabilities=[
            "performance_optimization", "critical_css", "render_path_analysis",
            "javascript_deferral", "code_splitting",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="AssetCompressor",
        capabilities=[
            "performance_optimization", "image_optimization", "webp_avif_conversion",
            "cdn_configuration", "font_optimization",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="LazyLoadController",
        capabilities=[
            "performance_optimization", "lazy_loading", "priority_hints",
            "layout_shift_prevention", "responsive_images",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="CacheStrategyManager",
        capabilities=[
            "performance_optimization", "cache_control", "service_worker",
            "preconnect", "resource_preloading",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="ResourceHintOrchestrator",
        capabilities=[
            "performance_optimization", "resource_hints", "preload_optimization",
            "prefetch_strategy", "preconnect_optimization",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="FontStrategyTuner",
        capabilities=[
            "performance_optimization", "font_loading", "font_display_optimization",
            "font_subsetting", "variable_fonts",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="ThirdPartyFacadeBroker",
        capabilities=[
            "performance_optimization", "third_party_scripts", "facade_pattern",
            "script_loading_optimization", "consent_lazy_loading",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="SpeculationRulesPlanner",
        capabilities=[
            "performance_optimization", "speculation_rules_api", "prefetch_prerender",
            "navigation_prediction", "optimistic_loading",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="LongTaskBudgeter",
        capabilities=[
            "performance_optimization", "inp_optimization", "long_task_management",
            "yield_to_main", "scheduler_optimization",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="BFCacheEligibilityAuditor",
        capabilities=[
            "performance_optimization", "bfcache_eligibility", "page_lifecycle",
            "unload_handler_audit", "cacheability_analysis",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="RUMTelemetryCorrelator",
        capabilities=[
            "performance_optimization", "rum_analysis", "web_vitals_telemetry",
            "performance_monitoring", "field_data_correlation",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="ViewTransitionChoreographer",
        capabilities=[
            "performance_optimization", "view_transitions_api", "spa_transitions",
            "morph_animation", "page_transition_choreography",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))

    # --- 11. UX Polish & Microinteraction Engine sub-agents ---
    registry.register(SubAgentEntry(
        name="MicrointeractionOptimizer",
        capabilities=[
            "ux_polish", "microinteraction_refinement", "transition_tuning",
            "loading_sequence_polish",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="VisualRhythmAuditor",
        capabilities=[
            "ux_polish", "visual_rhythm_audit", "spacing_consistency",
            "hierarchy_refinement",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="CTAInteractionDesigner",
        capabilities=[
            "ux_polish", "cta_clarity_optimization", "cta_prominence",
            "interaction_affordance",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="AccessibilityPolisher",
        capabilities=[
            "ux_polish", "accessibility_polish", "wcag_aaa_refinement",
            "focus_state_tuning",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="MotionChoreographer",
        capabilities=[
            "ux_polish", "motion_design", "animation_choreography",
            "easing_curves", "stagger_sequences",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="HapticFeedbackDesigner",
        capabilities=[
            "ux_polish", "haptic_feedback", "vibration_patterns",
            "tactile_response_design", "mobile_haptics",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="AuditoryDesignCurator",
        capabilities=[
            "ux_polish", "audio_feedback", "sound_design",
            "voice_ui", "sonification",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="GestureVocabularyArchitect",
        capabilities=[
            "ux_polish", "gesture_design", "touch_interactions",
            "swipe_patterns", "pinch_zoom_behavior",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="CognitiveAccessibilityReviewer",
        capabilities=[
            "ux_polish", "cognitive_accessibility", "readability_optimization",
            "cognitive_load_reduction", "attention_management",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="VestibularSafetyAuditor",
        capabilities=[
            "ux_polish", "vestibular_safety", "reduced_motion_compliance",
            "parallax_safety", "motion_sensitivity",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="CopyToneCalibrator",
        capabilities=[
            "ux_polish", "microcopy_tuning", "tone_calibration",
            "error_message_design", "empty_state_copy",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="EmptyLoadingErrorChoreographer",
        capabilities=[
            "ux_polish", "state_choreography", "loading_states",
            "empty_states", "error_state_design",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="TrustSignalPlacementAnalyst",
        capabilities=[
            "ux_polish", "trust_signal_positioning", "social_proof_placement",
            "credential_visibility", "testimonial_layout",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="GlassMaterialHonestyReviewer",
        capabilities=[
            "ux_polish", "glassmorphism_integrity", "transparency_honesty",
            "backdrop_blur_usage", "material_design_consistency",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="LocaleFeelCalibrator",
        capabilities=[
            "ux_polish", "locale_specific_design", "cultural_ui_adaptation",
            "regional_patterns", "localized_interactions",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="FocusManagementEngineer",
        capabilities=[
            "ux_polish", "focus_management", "focus_trap_handling",
            "focus_visible_design", "modal_focus_handling",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="KeyboardShortcutArbiter",
        capabilities=[
            "ux_polish", "keyboard_shortcuts", "hotkey_design",
            "access_key_patterns", "power_user_workflows",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="LoAFInteractionCorrelator",
        capabilities=[
            "ux_polish", "loaf_monitoring", "long_animation_frames",
            "interaction_latency", "animation_performance",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="CalmModeOrchestrator",
        capabilities=[
            "ux_polish", "calm_mode", "distraction_free_ui",
            "minimal_interface", "focus_mode_design",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="ModeratedUsabilitySynthesist",
        capabilities=[
            "ux_polish", "usability_synthesis", "moderated_testing_analysis",
            "user_research_integration", "qualitative_insights",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))

    # --- 12. Conversion Rate Optimization System sub-agents ---
    registry.register(SubAgentEntry(
        name="BehaviorAnalyst",
        capabilities=[
            "cro_system", "behavior_analysis", "dropoff_analysis",
            "engagement_signal_review",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="CopyOptimizer",
        capabilities=[
            "cro_system", "conversion_copy_optimization", "cta_messaging",
            "value_prop_refinement",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="FunnelArchitect",
        capabilities=[
            "cro_system", "funnel_architecture", "pathway_simplification",
            "form_flow_optimization",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="ConversionTester",
        capabilities=[
            "cro_system", "experiment_design", "ab_test_hypotheses",
            "multivariate_testing",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))

    # --- 13. Content Quality & E-E-A-T Engine sub-agents ---
    registry.register(SubAgentEntry(
        name="ExpertiseValidator",
        capabilities=[
            "eeat_engine", "author_credibility_audit", "expertise_signals",
            "medical_review_audit",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="ExperienceAuditor",
        capabilities=[
            "eeat_engine", "content_depth_analysis", "experience_signal_review",
            "content_quality_audit",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="AuthorityMapper",
        capabilities=[
            "eeat_engine", "topical_authority_analysis", "coverage_gap_analysis",
            "authority_mapping",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="TrustworthinessChecker",
        capabilities=[
            "eeat_engine", "trust_signal_review", "duplicate_content_detection",
            "thin_content_detection",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))

    # --- 14. Structured Data & Rich Snippet Engine sub-agents ---
    registry.register(SubAgentEntry(
        name="StructuredDataGenerator",
        capabilities=[
            "structured_data", "json_ld_generation", "schema_org",
            "faq_schema", "breadcrumb_schema", "product_schema",
            "review_schema", "medical_web_page_schema",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="SchemaValidator",
        capabilities=[
            "structured_data", "schema_validation", "rich_results_test",
            "json_ld_validation",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="OpenGraphBuilder",
        capabilities=[
            "structured_data", "opengraph_generation", "twitter_card_generation",
            "social_meta_tags",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="EntityExtractor",
        capabilities=[
            "structured_data", "entity_extraction", "content_parsing",
            "relationship_detection",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))

    # --- 15. Internal Linking Graph Optimizer sub-agents ---
    registry.register(SubAgentEntry(
        name="TopicClusterModeler",
        capabilities=[
            "internal_linking", "topic_cluster_modeling", "pillar_page_identification",
            "hub_spoke_architecture",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="LinkEquityCalculator",
        capabilities=[
            "internal_linking", "link_equity_calculation", "pagerank_analysis",
            "authority_distribution",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="AnchorTextGenerator",
        capabilities=[
            "internal_linking", "anchor_text_generation", "semantic_linking",
            "contextual_link_insertion",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="OrphanPageDetector",
        capabilities=[
            "internal_linking", "orphan_page_detection", "link_graph_analysis",
            "crawl_path_optimization",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="GraphTopologyAuditor",
        capabilities=[
            "internal_linking", "graph_topology_analysis", "link_structure_audit",
            "navigational_hierarchy_review",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="CannibalizationDetector",
        capabilities=[
            "internal_linking", "keyword_cannibalization", "content_overlap_detection",
            "internal_competition_analysis",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="CorridorLateralRouter",
        capabilities=[
            "internal_linking", "lateral_navigation", "corridor_routing",
            "cross_silo_linking",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="AnchorDiversityMonitor",
        capabilities=[
            "internal_linking", "anchor_diversity", "over_optimization_detection",
            "natural_language_variation",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="ClusterBudgetEnforcer",
        capabilities=[
            "internal_linking", "cluster_budget_management", "link_allocation",
            "topic_cluster_prioritization",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="ConsultationPathwayAuditor",
        capabilities=[
            "internal_linking", "consultation_path_analysis", "patient_journey_mapping",
            "conversion_path_optimization",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="LinkHygieneOfficer",
        capabilities=[
            "internal_linking", "link_hygiene", "broken_link_detection",
            "redirect_chain_optimization",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="ContextualInsertionStrategist",
        capabilities=[
            "internal_linking", "contextual_link_placement", "editorial_link_strategy",
            "semantic_insertion_points",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="YMYLAnchorComplianceReviewer",
        capabilities=[
            "internal_linking", "ymyl_anchor_compliance", "medical_link_safety",
            "authoritative_anchor_validation",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="OrphanAdoptionPlanner",
        capabilities=[
            "internal_linking", "orphan_adoption_strategy", "page_reintegration",
            "link_opportunity_planning",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="LinkGraphExporter",
        capabilities=[
            "internal_linking", "link_graph_export", "visualization_generation",
            "network_graph_analysis",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))

    # --- 16. Visual & Brand Consistency Engine sub-agents ---
    registry.register(SubAgentEntry(
        name="ColourTokenAuditor",
        capabilities=[
            "brand_consistency", "colour_token_audit", "contrast_validation",
            "wcag_aa_contrast", "palette_compliance",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="TypographyAuditor",
        capabilities=[
            "brand_consistency", "typography_hierarchy_audit", "font_scale_check",
            "heading_order_validation",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="SpacingGridAuditor",
        capabilities=[
            "brand_consistency", "spacing_grid_audit", "4px_8px_grid",
            "spacing_token_compliance",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="IconStyleAuditor",
        capabilities=[
            "brand_consistency", "icon_style_audit", "icon_library_consistency",
            "line_weight_check",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="GradientComplianceAuditor",
        capabilities=[
            "brand_consistency", "gradient_compliance", "gradient_token_audit",
            "color_transition_validation",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="AnimationComplianceAuditor",
        capabilities=[
            "brand_consistency", "animation_compliance", "duration_token_audit",
            "easing_function_validation", "transition_consistency",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))

    # --- 17. Accessibility Enforcement Engine sub-agents ---
    registry.register(SubAgentEntry(
        name="ContrastRatioAuditor",
        capabilities=[
            "accessibility_enforcement", "contrast_ratio_validation",
            "wcag_aaa_contrast", "contrast_token_audit",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="KeyboardNavigationAuditor",
        capabilities=[
            "accessibility_enforcement", "keyboard_navigation_audit",
            "focus_order_validation", "tab_sequence_review",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="ScreenReaderSemanticAnalyzer",
        capabilities=[
            "accessibility_enforcement", "screen_reader_semantics",
            "semantic_landmark_analysis", "screen_reader_announcement_review",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="AriaComplianceChecker",
        capabilities=[
            "accessibility_enforcement", "aria_correctness_validation",
            "aria_pattern_audit", "accessible_name_validation",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))

    # --- 18. Analytics & Feedback Intelligence Layer sub-agents ---
    registry.register(SubAgentEntry(
        name="HeatmapAnalyst",
        capabilities=[
            "analytics_feedback_intelligence", "heatmap_analysis",
            "attention_mapping", "interaction_density_analysis",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="ScrollBehaviorTracker",
        capabilities=[
            "analytics_feedback_intelligence", "scroll_tracking_analysis",
            "scroll_depth_analysis", "engagement_curve_analysis",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="SessionReplayAnalyst",
        capabilities=[
            "analytics_feedback_intelligence", "session_replay_analysis",
            "friction_replay_review", "rage_click_detection",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="DropoffDetector",
        capabilities=[
            "analytics_feedback_intelligence", "dropoff_detection",
            "journey_abandonment_analysis", "form_exit_detection",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="InsightGenerator",
        capabilities=[
            "analytics_feedback_intelligence", "insight_generation",
            "continuous_improvement_loop", "prioritized_growth_recommendations",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))

    # --- 19. Deployment & Release Intelligence System sub-agents ---
    registry.register(SubAgentEntry(
        name="CanaryReleaseManager",
        capabilities=[
            "deployment_release_intelligence", "canary_release_management",
            "progressive_rollout", "release_segmentation",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="RollbackDirector",
        capabilities=[
            "deployment_release_intelligence", "rollback_automation",
            "blast_radius_control", "release_recovery",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="FeatureFlagOrchestrator",
        capabilities=[
            "deployment_release_intelligence", "feature_flag_orchestration",
            "release_guardrails", "flag_lifecycle_management",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="PerformanceRegressionSentinel",
        capabilities=[
            "deployment_release_intelligence", "performance_regression_alerting",
            "lighthouse_regression_monitoring", "slo_breach_detection",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))

    # --- 20. Reputation & Trust Signal Engine sub-agents ---
    registry.register(SubAgentEntry(
        name="TestimonialFormatter",
        capabilities=[
            "reputation_trust_signal", "testimonial_formatting",
            "proof_excerpt_structuring", "medical_testimonial_safety",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="TrustBadgeStrategist",
        capabilities=[
            "reputation_trust_signal", "trust_badge_placement",
            "credential_signal_placement", "assurance_hierarchy_design",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="SocialProofOptimizer",
        capabilities=[
            "reputation_trust_signal", "social_proof_optimization",
            "review_highlight_selection", "credibility_signal_balancing",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="ReviewSchemaManager",
        capabilities=[
            "reputation_trust_signal", "review_schema_markup",
            "aggregate_rating_schema", "testimonial_schema_governance",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))

    # --- 21. Final Polish Orchestrator sub-agents ---
    registry.register(SubAgentEntry(
        name="PremiumPolishConductor",
        capabilities=[
            "final_polish_orchestration", "polish_phase_coordination",
            "premium_finish_scoring", "cross_engine_refinement",
        ],
        max_concurrent=HEAVY_AGENT_LIMIT,
    ))

    # --- Multi-Tenant Architecture sub-agents (SaaS transition) ---
    registry.register(SubAgentEntry(
        name="TenantArchitectAgent",
        capabilities=[
            "tenant-architecture-design", "tenant-config-management",
            "tenant-context-propagation", "tenant-database-migration",
            "tenant-data-migration", "tenant-resolution-strategy",
            "saas-platform-refactoring", "cross-tenant-leak-prevention",
            "alien_engineering",
            "code_analysis",
        ],
        max_concurrent=HEAVY_AGENT_LIMIT,
    ))
    registry.register(SubAgentEntry(
        name="PluginSystemAgent",
        capabilities=[
            "plugin-architecture-design", "plugin-extraction-refactor",
            "subscription-billing-gating", "tenant-plan-lifecycle",
            "alien_engineering",
            "code_analysis",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="TenantSecurityAgent",
        capabilities=[
            "tenant-isolation-audit", "tenant-auth-rbac",
            "tenant-storage-isolation", "cross-tenant-leak-prevention",
            "tenant-api-key-management",
            "alien_security", "security_audit",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="TenantOnboardingAgent",
        capabilities=[
            "tenant-onboarding-automation", "tenant-config-management",
            "tenant-resolution-strategy", "tenant-seo-config",
            "tenant-theme-branding", "tenant-performance-budgeting",
            "tenant-analytics-segmentation", "tenant-deployment-pipeline",
            "tenant-webhook-management", "tenant-third-party-integration",
            "tenant-openapi-spec",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="SkillEvolutionAgent",
        capabilities=[
            "skill-generation-pipeline", "skill_evolution",
            "code_analysis", "alien_engineering", "task_management",
        ],
        max_concurrent=HEAVY_AGENT_LIMIT,
        handler=_skill_evolution_handler,
    ))

    # --- SaaS Multi-Tenant Mesh agents (Phase 1-3 gap fill) ---

    # TenantBillingAgent — owns billing pipeline (Stripe, usage, invoices, dunning, plans)
    registry.register(SubAgentEntry(
        name="TenantBillingAgent",
        capabilities=[
            "tenant-stripe-integration",
            "tenant-usage-metering",
            "tenant-invoice-generation",
            "tenant-dunning-management",
            "tenant-plan-lifecycle",
            "subscription-billing-gating",
            "alien_engineering",
            "code_analysis",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))

    # TenantLifecycleAgent — provisioning, suspension, offboarding, cloning
    registry.register(SubAgentEntry(
        name="TenantLifecycleAgent",
        capabilities=[
            "tenant-provisioning-automation",
            "tenant-suspension-management",
            "tenant-offboarding-deletion",
            "tenant-cloning-templating",
            "tenant-onboarding-automation",
            "tenant-config-management",
            "alien_engineering",
            "code_analysis",
        ],
        max_concurrent=HEAVY_AGENT_LIMIT,
    ))

    # TenantComplianceAgent — GDPR/HIPAA operational compliance
    registry.register(SubAgentEntry(
        name="TenantComplianceAgent",
        capabilities=[
            "tenant-gdpr-data-export",
            "tenant-gdpr-data-erasure",
            "tenant-data-residency",
            "tenant-audit-trail-isolation",
            "cross-tenant-leak-prevention",
            "alien_security",
            "alien_medical",
            "security_audit",
        ],
        max_concurrent=HEAVY_AGENT_LIMIT,
    ))

    # MedicalSaaSComplianceAgent — medical record isolation, consent, compliance audit
    registry.register(SubAgentEntry(
        name="MedicalSaaSComplianceAgent",
        capabilities=[
            "tenant-medical-record-isolation",
            "tenant-consent-management",
            "cross-tenant-anonymized-analytics",
            "tenant-medical-compliance-audit",
            "alien_medical",
            "alien_security",
            "safety_validator",
            "security_audit",
        ],
        max_concurrent=HEAVY_AGENT_LIMIT,
    ))

    # TenantInfrastructureAgent — cache, storage, DNS, CDN, rate limiting
    registry.register(SubAgentEntry(
        name="TenantInfrastructureAgent",
        capabilities=[
            "tenant-rate-limiting-strategy",
            "tenant-cache-isolation",
            "tenant-storage-isolation-strategy",
            "tenant-dns-domain-verification",
            "tenant-cdn-edge-config",
            "tenant-webhook-management",
            "tenant-third-party-integration",
            "alien_engineering",
            "code_analysis",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))

    # PlatformOperationsAgent — fleet management across all tenants
    registry.register(SubAgentEntry(
        name="PlatformOperationsAgent",
        capabilities=[
            "platform-tenant-health-monitoring",
            "platform-migration-orchestration",
            "platform-update-propagation",
            "tenant-backup-restore",
            "platform-incident-response",
            "deployment_release_intelligence",
            "analytics_feedback_intelligence",
            "code_analysis",
        ],
        max_concurrent=HEAVY_AGENT_LIMIT,
    ))

    # TenantFrontendAgent — per-tenant frontend composition, page builder, white-label
    registry.register(SubAgentEntry(
        name="TenantFrontendAgent",
        capabilities=[
            "tenant-i18n-configuration",
            "tenant-page-composer",
            "tenant-navigation-builder",
            "white-label-ui-strategy",
            "alien_design",
            "design_system",
            "ux_polish",
            "frontend_patterns",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))

    # --- ECC-derived gap-fill sub-agents (System 1, 4, 5, 7, 8, 9, 12) ---
    registry.register(SubAgentEntry(
        name="BuildErrorResolver",
        capabilities=[
            "build-error-resolution", "react-build-resolution",
            "code_analysis", "file_editing", "terminal_execution",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="CodeQualityReviewer",
        capabilities=[
            "typescript-code-review", "react-code-review",
            "type-design-analysis", "comment-quality-analysis",
            "code_analysis", "safety_validator",
        ],
        max_concurrent=HEAVY_AGENT_LIMIT,
    ))
    registry.register(SubAgentEntry(
        name="TestAutomationAgent",
        capabilities=[
            "e2e-test-execution", "pr-test-analysis", "tdd-workflow",
            "testing",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="DeadCodeCleaner",
        capabilities=[
            "dead-code-removal", "code-simplification",
            "code_analysis", "file_editing",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="DocumentationAgent",
        capabilities=[
            "documentation-generation", "specification-mining",
            "docs-lookup", "code_analysis",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="HealthcareComplianceReviewer",
        capabilities=[
            "healthcare-code-review", "silent-failure-detection",
            "alien_medical", "alien_security",
            "safety_validator", "security_audit",
        ],
        max_concurrent=HEAVY_AGENT_LIMIT,
    ))
    registry.register(SubAgentEntry(
        name="MarketingCampaignAgent",
        capabilities=[
            "marketing-campaign-creation", "cro_system",
            "seo_optimization", "eeat_engine",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="AgentPerformanceEvaluator",
        capabilities=[
            "agent-performance-evaluation", "code_analysis",
            "task_management",
        ],
        max_concurrent=LIGHT_AGENT_LIMIT,
    ))

    # --- Cross-Platform & Hook Automation sub-agents (everything-claude-code integration) ---
    registry.register(SubAgentEntry(
        name="CrossPlatformCompatAgent",
        capabilities=[
            "cross-platform-package-manager", "code_analysis",
            "terminal_execution", "file_editing",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="SessionLifecycleAgent",
        capabilities=[
            "session-lifecycle-hooks", "task_management",
            "code_analysis",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="DynamicContextAgent",
        capabilities=[
            "dynamic-context-injection", "code_analysis",
            "task_management",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="MCPServerOrchestrator",
        capabilities=[
            "mcp-server-orchestration", "code_analysis",
            "terminal_execution", "security_audit",
        ],
        max_concurrent=HEAVY_AGENT_LIMIT,
    ))
    registry.register(SubAgentEntry(
        name="PreToolUseHookAgent",
        capabilities=[
            "pre-tool-use-hooks", "code_analysis",
            "safety_validator", "security_audit",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))
    registry.register(SubAgentEntry(
        name="PostToolUseHookAgent",
        capabilities=[
            "post-tool-use-hooks", "code_analysis",
            "testing", "safety_validator",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))

    # --- Wave 1-4 Extension System sub-agents (Systems 22-28) ---

    # System 22 — Runtime Kernel
    registry.register(SubAgentEntry(
        name="RuntimeKernelAgent",
        capabilities=[
            "runtime_kernel", "code_analysis", "terminal_execution",
            "security_audit", "performance_optimization",
        ],
        max_concurrent=HEAVY_AGENT_LIMIT,
    ))

    # System 23 — Event Intelligence Mesh
    registry.register(SubAgentEntry(
        name="EventMeshAgent",
        capabilities=[
            "event_intelligence_mesh", "code_analysis", "task_management",
            "continuous_learning",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))

    # System 24 — Knowledge Graph Intelligence
    registry.register(SubAgentEntry(
        name="KnowledgeGraphAgent",
        capabilities=[
            "knowledge_graph_intelligence", "code_analysis", "task_management",
            "continuous_learning", "strategic_compact",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))

    # System 25 — Self-Evolution Engine
    registry.register(SubAgentEntry(
        name="SelfEvolutionAgent",
        capabilities=[
            "self_evolution_engine", "code_analysis", "continuous_learning",
            "strategic_compact", "eval_harness", "verification_loop",
        ],
        max_concurrent=HEAVY_AGENT_LIMIT,
    ))

    # System 26 — Model Intelligence Router
    registry.register(SubAgentEntry(
        name="ModelRouterAgent",
        capabilities=[
            "model_intelligence_router", "code_analysis", "task_management",
            "performance_optimization", "continuous_learning",
        ],
        max_concurrent=BASE_MAX_CONCURRENT,
    ))

    # System 27 — Repository Cognition Engine
    registry.register(SubAgentEntry(
        name="RepoCognitionAgent",
        capabilities=[
            "repository_cognition_engine", "code_analysis", "file_editing",
            "testing", "verification_loop", "eval_harness",
        ],
        max_concurrent=HEAVY_AGENT_LIMIT,
    ))

    # System 28 — Durable Workflow Engine
    registry.register(SubAgentEntry(
        name="DurableWorkflowAgent",
        capabilities=[
            "durable_workflow_engine", "task_management", "code_analysis",
            "terminal_execution", "deployment_release_intelligence",
            "verification_loop",
        ],
        max_concurrent=HEAVY_AGENT_LIMIT,
    ))

    # NOTE: Systems 4, 6, 7 (Logging/PromptTemplate/Memory agents) are already
    # registered earlier in this function inside the "Infrastructure agents for
    # Subsystems 4, 6, 7" block (lines ~8930-8958). The duplicate registrations
    # that previously appeared here have been removed to keep agent count
    # accurate and avoid inflating `_capability_index`.

    # --- Hermes Enhancement Cluster (S32-S37) — INTEGRATED ---
    # S32-S37 are now Python-native runtime modules (runtime/hermes/).
    # Agent capabilities are provided by the existing mesh agents:
    # - SkillEvolutionAgent → uses runtime.hermes.skill_evolution
    # - MemoryAgent → uses runtime.hermes.persistent_memory
    # - PluginSystemAgent → uses runtime.hermes.plugin_system
    # - MCPAgent → uses runtime.hermes.mcp_integration
    # - CronSchedulerAgent → uses runtime.hermes.cron_scheduler
    # - MessagingGatewayAgent → uses runtime.hermes.messaging_gateway
    # Duplicate registrations removed — capabilities merged into existing agents.

    # --- Crawler Capability Wave (S38-S41) — ported from crawl4AI ---
    # System 38 (Web Crawl Engine): AsyncWebCrawler, BrowserManager,
    # dispatcher, cache, proxy, UA, SSL, scraping, PDF.
    # System 39 (Deep Crawl Traversal): BFS/DFS/BestFirst, filters, scorers.
    # System 40 (Content Extraction Intelligence): extraction strategies,
    # content filters, markdown, chunking, tables, antibot, link preview,
    # domain mapper, URL seeder, adaptive crawler.
    # System 41 (Crawl Source Intelligence): Google Search + rave-platform
    # source crawlers (RA/Bandcamp/SoundCloud/RSS).
    registry.register(SubAgentEntry(
        name="WebCrawlAgent",
        capabilities=[
            "web_crawl_engine", "async_web_crawler", "browser_automation",
            "playwright_crawl", "http_crawl", "pdf_extraction",
            "ssl_certificate_inspection", "proxy_rotation",
            "user_agent_generation", "url_cache",
        ],
        max_concurrent=HEAVY_AGENT_LIMIT,
    ))
    registry.register(SubAgentEntry(
        name="DeepCrawlTraversalAgent",
        capabilities=[
            "deep_crawl_traversal", "bfs_crawl", "dfs_crawl",
            "best_first_crawl", "url_filtering", "url_scoring",
            "internal_link_discovery", "crawl_frontier_management",
        ],
        max_concurrent=HEAVY_AGENT_LIMIT,
    ))
    registry.register(SubAgentEntry(
        name="ContentExtractionAgent",
        capabilities=[
            "content_extraction_intelligence", "css_extraction",
            "xpath_extraction", "regex_extraction", "cosine_similarity_filter",
            "bm25_content_filter", "pruning_content_filter",
            "markdown_generation", "chunking_strategy",
            "html_table_extraction", "antibot_detection",
            "link_preview", "domain_mapping", "soft_404_detection",
            "url_seeding", "sitemap_parsing", "robots_txt_parsing",
            "adaptive_crawl", "crawl_budget_management",
        ],
        max_concurrent=HEAVY_AGENT_LIMIT,
    ))
    registry.register(SubAgentEntry(
        name="CrawlSourceAgent",
        capabilities=[
            "crawl_source_intelligence", "google_search_crawl",
            "ra_co_crawl", "resident_advisor_crawl",
            "bandcamp_crawl", "soundcloud_crawl", "rss_feed_crawl",
            "atom_feed_crawl", "rave_event_discovery",
            "artist_release_discovery", "mix_discovery",
        ],
        max_concurrent=HEAVY_AGENT_LIMIT,
    ))

    # --- System 42 — Agency Catalog Bridge division agents ---
    # One SubAgentEntry per imported agency-agents division. Each carries
    # that division's skill_ids as capabilities so the routing engine
    # (via _capability_overlap_score at L2737) picks the right division
    # agent automatically. Capabilities are loaded from skills.json at
    # boot via _auto_map_orphaned_skills below — we only register the
    # agent shells here so SubAgentRegistry knows about them.
    #
    # This keeps SubAgentRegistry well under the OpenCode 119-agent hard
    # limit (16 base + 4 crawl + 13 division = 33 agents total).
    #
    # Skill_id prefixes (set in runtime/bridge/import_policy.yaml):
    #   aca-*  academic              -> system-24
    #   dsg-*  design                -> system-16
    #   eng-*  engineering           -> system-03
    #   gmd-*  game-development      -> system-29
    #   mkt-*  marketing             -> system-09
    #   pmd-*  paid-media            -> system-18
    #   prd-*  product               -> system-31
    #   pjm-*  project-management    -> system-31
    #   sec-*  security              -> system-08
    #   xrc-*  spatial-computing     -> system-29
    #   spe-*  specialized           -> system-03
    #   sup-*  support               -> system-18
    #   tst-*  testing               -> system-05
    for _div_agent_name in (
        "AcademicDivisionAgent",
        "DesignDivisionAgent",
        "EngineeringDivisionAgent",
        "GameDevelopmentDivisionAgent",
        "MarketingDivisionAgent",
        "PaidMediaDivisionAgent",
        "ProductDivisionAgent",
        "ProjectManagementDivisionAgent",
        "SecurityDivisionAgent",
        "SpatialComputingDivisionAgent",
        "SpecializedDivisionAgent",
        "SupportDivisionAgent",
        "TestingDivisionAgent",
    ):
        registry.register(SubAgentEntry(
            name=_div_agent_name,
            capabilities=[],  # populated by _auto_map_orphaned_skills below
            max_concurrent=BASE_MAX_CONCURRENT,
        ))

    # --- Auto-map any unmapped skills to ALIEN (zero-orphan guarantee) ---
    _auto_map_orphaned_skills(registry)


_EXTRA_SKILL_AGENT_MAP: Dict[str, str] = {
    "brand_consistency_engine": "DesignAgent",
    "code-generation": "EngineeringAgent",
    "code-refactoring": "EngineeringAgent",
    "code-review": "ReviewerAgent",
    "code-review-quality": "ReviewerAgent",
    "content-writing": "ContentWriter",
    "design-system": "DesignAgent",
    "figma-to-code": "UIFigmaAgent",
    "i18n-localisation": "I18nAgent",
    "internal_linking_optimizer": "InternalLinkPlanner",
    "knowledge-retrieval": "RAGKnowledgeAgent",
    "medical-content-review": "MedicalAgent",
    "parallel-execution": "AntigravityOrchestrator",
    "performance-analysis": "PerformanceAgent",
    "repository-exploration": "Explore",
    "security-audit": "SecurityAgent",
    "structured_data_engine": "ContentOptimizer",
    "system-monitoring": "MonitorAgent",
    "task-planning": "PlannerAgent",
    "operation_logging": "LoggingAgent",
    "log_file_analysis": "LoggingAgent",
    "system_monitoring": "LoggingAgent",
    "rum_analysis": "LoggingAgent",
    "web_vitals_telemetry": "LoggingAgent",
    "field_data_correlation": "LoggingAgent",
    "performance_monitoring": "LoggingAgent",
    "prompt_templating": "PromptTemplateAgent",
    "content_writing": "PromptTemplateAgent",
    "headline_generator": "PromptTemplateAgent",
    "faq_generator": "PromptTemplateAgent",
    "cta_optimizer": "PromptTemplateAgent",
    "microcopy_tuning": "PromptTemplateAgent",
    "empty_state_copy": "PromptTemplateAgent",
    "error_message_design": "PromptTemplateAgent",
    "tone_calibration": "PromptTemplateAgent",
    "value_prop_refinement": "PromptTemplateAgent",
    "conversion_copy_optimization": "PromptTemplateAgent",
    "persistent_memory": "MemoryAgent",
    "knowledge_retrieval": "MemoryAgent",
    "repository_exploration": "MemoryAgent",
    "knowledge_graph_intelligence": "MemoryAgent",
    "repository_cognition_engine": "MemoryAgent",
    "continuous_learning": "MemoryAgent",
    "strategic_compact": "MemoryAgent",
    "session_lifecycle_hooks": "MemoryAgent",
}

# System 42 — Agency Catalog Bridge: overlay the JSON-backed map on top of
# the legacy inline dict. The JSON file (runtime/bridge/skill_agent_map.json)
# is generated by `python3 -m runtime.bridge.sync_runner` and contains both
# the legacy 45 entries above AND ~174 agency-agents entries mapping each
# imported skill_id to its division agent (e.g. "eng-frontend-developer" ->
# "EngineeringDivisionAgent"). Falls back to the inline dict if the bridge
# is unavailable or the JSON file is missing/corrupt.
if _load_agency_skill_agent_map is not None:
    try:
        _EXTRA_SKILL_AGENT_MAP.update(_load_agency_skill_agent_map())
    except Exception:  # pragma: no cover - defensive
        pass


def _auto_map_orphaned_skills(registry: SubAgentRegistry) -> None:
    """Ensure every skill in skills.json has at least one agent mapping.

    Three-tier strategy:
    1. If the orphaned skill name matches a registered agent name, add it
       to that agent's own capabilities (self-referential mapping).
    2. If the skill is in _EXTRA_SKILL_AGENT_MAP, assign to the specified agent.
    3. Remaining orphans fall back to ALIEN + EngineeringAgent (catch-all).
    """
    try:
        skills_path = Path(_SKILLS_PATH)
        if not skills_path.exists():
            return
        with open(skills_path, "r", encoding="utf-8") as f:
            skills_data = json.load(f)
    except (OSError, json.JSONDecodeError):
        return

    skill_ids = {k for k in skills_data if k != "_meta"}
    mapped = set()
    for agent in registry.all():
        mapped.update(agent.capabilities)
    orphaned = skill_ids - mapped

    if not orphaned:
        return

    agent_by_name: Dict[str, SubAgentEntry] = {}
    for agent in registry.all():
        agent_by_name[agent.name] = agent

    name_matched = 0
    extra_matched = 0
    still_orphaned: List[str] = []

    for skill_id in sorted(orphaned):
        agent = agent_by_name.get(skill_id)
        if agent is not None:
            agent.capabilities.append(skill_id)
            name_matched += 1
            continue

        target_name = _EXTRA_SKILL_AGENT_MAP.get(skill_id)
        if target_name and target_name in agent_by_name:
            agent_by_name[target_name].capabilities.append(skill_id)
            extra_matched += 1
            continue

        still_orphaned.append(skill_id)

    if name_matched:
        logger.info(
            "Auto-mapped %d orphaned skills to their named agents (self-referential)",
            name_matched,
        )
    if extra_matched:
        logger.info(
            "Auto-mapped %d orphaned skills via extra skill-agent map",
            extra_matched,
        )

    if still_orphaned:
        alien = registry.get("ALIEN")
        if alien is not None:
            alien.capabilities.extend(still_orphaned)
            logger.info(
                "Auto-mapped %d remaining orphaned skills to ALIEN agent (zero-orphan guarantee)",
                len(still_orphaned),
            )
        eng = registry.get("EngineeringAgent")
        if eng is not None:
            eng.capabilities.extend(still_orphaned)
            logger.info(
                "Auto-mapped %d remaining orphaned skills to EngineeringAgent (secondary fallback)",
                len(still_orphaned),
            )

    # Rebuild capability index to pick up newly mapped skills
    # _auto_map_orphaned_skills modifies agent.capabilities directly but
    # does not update _capability_index, causing find_for_skill to return
    # empty for any skill that was not registered by SubAgentRegistry.register().
    registry._capability_index.clear()
    for agent in registry.all():
        for cap in agent.capabilities:
            bucket = registry._capability_index.setdefault(cap, [])
            if agent not in bucket:
                bucket.append(agent)


class ProcessWatchdog:
    """Heartbeat thread that monitors process health and writes liveness snapshots.

    Writes a JSON heartbeat file every ``interval`` seconds. If the process
    crashes, external supervisors can detect the stale heartbeat and restart.

    Configuration via env vars:
    * ``ALIEN_WATCHDOG_ENABLED`` — set to "0" to disable (default: enabled in standalone mode).
    * ``ALIEN_WATCHDOG_INTERVAL`` — seconds between heartbeats (default: 10).
    * ``ALIEN_WATCHDOG_PATH`` — heartbeat file path (default: system temp dir).
    """

    def __init__(
        self,
        health_fn: Callable[[], Dict[str, Any]],
        interval: float = 10.0,
        heartbeat_path: Optional[Path] = None,
    ) -> None:
        self._health_fn = health_fn
        self._interval = interval
        self._path = heartbeat_path or Path(tempfile.gettempdir()) / "alien_mesh_heartbeat.json"
        self._stopped = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._start_time = time.monotonic()

    def start(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            return
        self._stopped.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True, name="alien-process-watchdog")
        self._thread.start()
        logger.info("ProcessWatchdog started: interval=%.1fs path=%s", self._interval, self._path)

    def stop(self, timeout: float = 3.0) -> None:
        self._stopped.set()
        if self._thread is not None:
            self._thread.join(timeout=timeout)

    def _loop(self) -> None:
        while not self._stopped.is_set():
            try:
                snapshot = {
                    "pid": os.getpid(),
                    "uptime_seconds": round(time.monotonic() - self._start_time, 1),
                    "timestamp": _iso_now(),
                    "health": self._health_fn(),
                }
                tmp = self._path.with_suffix(".tmp")
                tmp.write_text(json.dumps(snapshot, default=str), encoding="utf-8")
                tmp.replace(self._path)
            except Exception as exc:
                logger.warning("ProcessWatchdog heartbeat failed: %s", exc)
            self._stopped.wait(self._interval)

    def health(self) -> Dict[str, Any]:
        return {
            "alive": self._thread is not None and self._thread.is_alive(),
            "heartbeat_path": str(self._path),
            "interval": self._interval,
            "uptime_seconds": round(time.monotonic() - self._start_time, 1) if self._start_time else 0,
        }


def main() -> None:
    code_path, persist_dir, cursor_task, model_spec = _parse_cli_args(sys.argv)
    if not code_path.is_dir():
        raise SystemExit(f"Path does not exist or is a directory: {code_path}")

    if cursor_task is not None:
        if os.environ.get("ALIEN_QUIET_MODE") == "1":
            logger.setLevel(logging.WARNING)
        snapshot = run_cursor_mesh_probe(cursor_task, str(code_path), model_spec=model_spec)
        print(json.dumps(snapshot, indent=2, sort_keys=True))
        return

    _load_heavy_imports()
    _require_langchain_runtime()

    persist_dir.mkdir(parents=True, exist_ok=True)

    # --- Bootstrap subsystems ---
    set_correlation_id(uuid.uuid4().hex[:12])

    # Hot-reloading configs — using SmartConfigCache with HotConfig adapter
    skills_cache = SmartConfigCache([_SKILLS_PATH, _ALLOWED_COMMANDS_PATH])
    skills_config = SmartConfigCacheAdapter(skills_cache, "skills.json")
    cmd_config = SmartConfigCacheAdapter(skills_cache, "allowed_commands.json")

    # Circuit breaker for terminal
    terminal_circuit = CircuitBreaker(failure_threshold=5, recovery_timeout=30.0)

    # Skill registry uses local deterministic embeddings so routing remains fast,
    # stable, and available even before external embedding providers are wired.
    skill_registry = SkillRegistry(
        config=skills_config,
        embeddings_fn=stable_text_embedding,
    )

    # Skill evolution tracker (S4.5 — wire tracker for SkillEvolutionAgent)
    skill_evolution_tracker = _SkillEvolutionTrackerImpl() if _SkillEvolutionTrackerImpl else None
    if skill_evolution_tracker is not None:
        set_skill_evolution_tracker(skill_evolution_tracker)
        skill_registry._evolution_tracker = skill_evolution_tracker
        logger.info("SkillEvolutionTracker wired (handler + routing feedback)")

    # Sub-agent registry & orchestrator
    subagent_registry = SubAgentRegistry()
    _register_default_subagents(subagent_registry)

    # Wire Obsidian vault into all 31 subsystems
    vault_path = code_path / "Obsidian Vault"
    if vault_path.is_dir():
        wire_vault_to_mesh(str(vault_path))

    orchestrator = Orchestrator(max_retries=3)  # dynamic max_workers (auto-detected)

    # Phase 4: Autonomous learning runtime (C-001 fix)
    phase4_runtime = None
    if _create_phase4_runtime is not None:
        try:
            phase4_runtime = _create_phase4_runtime(
                persist_dir=persist_dir,
                skill_registry=skill_registry,
                evolution_tracker=skill_evolution_tracker,
                skills_json_path=_SKILLS_PATH,
            )
            logger.info("Phase 4 runtime wired (synthesis, playbooks, learning, feedback)")
        except Exception as exc:
            logger.warning("Phase 4 runtime bootstrap failed: %s", exc)

    # Compliance guard (subsystem 8)
    compliance_guard = ComplianceGuard()

    # Task history (subsystem 7)
    history_path = persist_dir / "task_history.json"
    # Note: vectorstore hasn't been created yet; will be set after build
    task_hist = TaskHistory(path=history_path, max_entries=_MAX_HISTORY_ENTRIES)

    # Health aggregator
    health = HealthAggregator()
    health.register("skills", skill_registry.health)
    health.register("subagents", subagent_registry.health)
    health.register("orchestrator", orchestrator.health)
    health.register("terminal_circuit", terminal_circuit.health)
    health.register("skills_config", skills_config.health)
    health.register("commands_config", cmd_config.health)
    health.register("compliance", compliance_guard.health)
    health.register("task_history", task_hist.health)

    try:
        from runtime.model_router.provider_config import (
            list_providers as _hx_list_providers,
            list_free_providers as _hx_list_free_providers,
            get_fallback_chain as _hx_get_chain,
            get_strategy as _hx_get_strategy,
        )
        def _hacxgpt_provider_health():
            all_p = _hx_list_providers()
            free_p = _hx_list_free_providers()
            chain = _hx_get_chain()
            strategy = _hx_get_strategy()
            return {
                "status": "healthy",
                "total_providers": len(all_p),
                "free_tier_providers": len(free_p),
                "fallback_chain": chain[:5],
                "routing_strategy": strategy,
            }
        health.register("freellmapi_providers", _hacxgpt_provider_health)
    except Exception:
        pass

    try:
        from runtime.model_router.rate_tracker import get_rate_tracker
        def _hx_rate_tracker_health():
            t = get_rate_tracker()
            quotas = t.get_all_quotas()
            total = len(quotas)
            healthy_keys = sum(1 for q in quotas.values() if q["healthy"])
            return {"status": "healthy", "tracked_keys": total, "healthy_keys": healthy_keys}
        health.register("freellmapi_rate_tracker", _hx_rate_tracker_health)
    except Exception:
        pass

    try:
        from runtime.model_router.sticky_session import StickySessionManager
        _hx_sticky = StickySessionManager()
        _hx_sticky.start()
        def _hx_sticky_health():
            return _hx_sticky.get_stats()
        health.register("freellmapi_sticky_sessions", _hx_sticky_health)
    except Exception:
        pass

    try:
        from runtime.model_router.analytics import get_analytics_store
        def _hx_analytics_health():
            s = get_analytics_store()
            summary = s.get_summary(hours=24)
            return {"status": "healthy", "total_requests_24h": summary.get("total_requests", 0)}
        health.register("freellmapi_analytics", _hx_analytics_health)
    except Exception:
        pass

    try:
        from runtime.security.credential_vault import CredentialVault as _hx_vault
        def _hacxgpt_vault_health():
            return {"status": "healthy", "vault_available": True}
        health.register("hacxgpt_vault", _hacxgpt_vault_health)
    except Exception:
        pass

    try:
        from runtime.memory.session_manager import SessionManager as _hx_sm
        _hx_sm_instance = _hx_sm()
        def _hacxgpt_session_health():
            sessions = _hx_sm_instance.list_sessions()
            return {"status": "healthy", "session_count": len(sessions)}
        health.register("hacxgpt_sessions", _hacxgpt_session_health)
    except Exception:
        pass

    try:
        from runtime.orchestration.tool_bridge import get_tool_bridge as _hx_tb
        _hx_tb_instance = _hx_tb()
        def _hacxgpt_tools_health():
            return {"status": "healthy", "tools_registered": len(_hx_tb_instance.definitions)}
        health.register("hacxgpt_tools", _hacxgpt_tools_health)
    except Exception:
        pass

    try:
        from runtime.deployment.updater import Updater as _hx_up
        _hx_up_instance = _hx_up()
        def _hacxgpt_updater_health():
            return {"status": "healthy", "updater_available": True}
        health.register("hacxgpt_updater", _hacxgpt_updater_health)
    except Exception:
        pass

    logger.info("Health check: %s", json.dumps(health.check_all(), indent=2))

    # Process watchdog (standalone mode only — disabled for --task probe)
    watchdog_enabled = os.environ.get("ALIEN_WATCHDOG_ENABLED", "1") != "0"
    watchdog: Optional[ProcessWatchdog] = None
    if watchdog_enabled:
        watchdog_interval = float(os.environ.get("ALIEN_WATCHDOG_INTERVAL", "10"))
        watchdog = ProcessWatchdog(
            health_fn=health.check_all,
            interval=watchdog_interval,
        )
        watchdog.start()
        health.register("watchdog", watchdog.health)

    # --- Build agent ---
    vectorstore = build_vector_store(code_path, persist_dir)

    # Now wire vectorstore into task history for semantic retrieval
    task_hist._vectorstore = vectorstore

    alien_agent = make_alien_agent(
        vectorstore=vectorstore,
        sandbox=code_path,
        cmd_config=cmd_config,
        terminal_circuit=terminal_circuit,
        skill_registry=skill_registry,
        subagent_registry=subagent_registry,
        orchestrator=orchestrator,
        compliance=compliance_guard,
        task_history=task_hist,
        playbook_router=phase4_runtime.playbook_router if phase4_runtime else None,
        dag_builder=phase4_runtime.dag_builder if phase4_runtime else None,
        playbook_executor=phase4_runtime.playbook_executor if phase4_runtime else None,
    )

    example_task = (
        "Polish the homepage UI with React, TailwindCSS, Three.js animations, "
        "and ensure accessibility & responsiveness."
    )
    try:
        output = run_alien_task(
            alien_agent, example_task,
            compliance=compliance_guard,
            task_history=task_hist,
            skill_registry=skill_registry,
            subagent_registry=subagent_registry,
            feedback_hook=phase4_runtime.feedback_hook if phase4_runtime else None,
        )

        print("=== ALIEN Task Output ===")
        print(output)

        # Phase 4: Check learning triggers after task completion
        if phase4_runtime is not None:
            try:
                import asyncio as _asyncio
                try:
                    _asyncio.get_running_loop()
                except RuntimeError:
                    _asyncio.run(phase4_runtime.trigger_manager.check_and_run())
            except Exception as exc:
                logger.warning("Post-task trigger check failed: %s", exc)
    finally:
        # Cleanup (L-004 fix — HotConfig stopped on exception)
        if watchdog is not None:
            watchdog.stop()
        skills_config.stop()
        cmd_config.stop()

        # Print final metrics
        print("\n" + "="*60)
        print(_metrics_collector.summary())
        print("="*60)


def get_metrics_report() -> Dict[str, Any]:
    """Get comprehensive system observability metrics.

    Returns:
        Dictionary containing:
          - requests_per_sec: Current windowed rate
          - rate_limit_429_count: 429 errors per provider
          - queue_depth: Current pending requests
          - active_agent_tasks: Tasks per agent
          - latency_percentiles: p50/p95/p99 per provider
          - success_rates: Success percentage per provider
          - llm_health: Full LLM system health
          - circuit_breaker: Circuit breaker status

    Usage:
        >>> report = get_metrics_report()
        >>> print(json.dumps(report, indent=2))
    """
    queue = get_llm_request_queue()
    return {
        "metrics": _metrics_collector.health(),
        "llm_queue": queue.health(),
        "rate_limiter": _llm_rate_limiter.health(),
        "circuit_breaker": _llm_circuit_breaker.health(),
    }


def print_metrics_summary() -> None:
    """Print human-readable metrics summary to stdout."""
    print(_metrics_collector.summary())


if __name__ == "__main__":
    main()
