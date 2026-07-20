# 43-System Mesh — Complete Index & Implementation Documentation

> **Generated:** 2026-07-03  
> **Updated:** 2026-07-20 — extended from 37-system baseline to full 43-system mesh (Crawler Wave S38-S41, Agency Catalog Bridge S42, Design DNA Cluster S43-S44)  
> **Version:** `pyproject.toml` → `2026.06.16`  
> **Status:** Full Implementation (41/43 systems — S43/S44 architecture-only — see [Implementation Status](#10-implementation-status))  
> **Canonical Reference:** `ECC-ALIEN-MASTER-DOCS.md` (single-file context reduction layer)

---

## Table of Contents

1. [System Overview](#1-system-overview)
2. [Repository File Map](#2-repository-file-map)
3. [43-System Mesh — System Catalogue](#3-43-system-mesh--system-catalogue)
4. [Cluster Architecture](#4-cluster-architecture)
5. [Core Python Modules](#5-core-python-modules)
6. [Runtime Layer](#6-runtime-layer)
7. [Skills & Routing System](#7-skills--routing-system)
8. [EEC Skills Registry](#8-eec-skills-registry)
9. [Documentation Corpus](#9-documentation-corpus)
10. [Implementation Status](#10-implementation-status)
11. [Configuration & Tooling](#11-configuration--tooling)
12. [Testing Infrastructure](#12-testing-infrastructure)
13. [Entry Points & CLI](#13-entry-points--cli)
14. [Integration Architecture (ECC × ALIEN)](#14-integration-architecture-ecc--alien)
15. [Wave Evolution Plan](#15-wave-evolution-plan)
16. [Known Gaps & Drift](#16-known-gaps--drift)

---

## 1. System Overview

The **31-System Mesh** is a production-grade, multi-agent orchestration platform for the ALIEN Medical SaaS ecosystem. It is a Python-based autonomous agent OS layered on top of the Next.js ALIEN medical platform.

### Identity

| Component | Description |
|-----------|-------------|
| **Name** | 43-System Mesh (internally: "Global Brain") |
| **Language** | Python 3.11+ |
| **Package** | `31-system-mesh` (`pyproject.toml`) |
| **Master Launcher** | `ALIEN.py` (6,775 lines) |
| **Orchestrator Entry** | `main.py` → `FinalPolishOrchestrator` (System 21) |
| **Interface Contract** | `runtime/interfaces.py` |
| **Skill Routing** | `skills/skills.json` (33 skills, 256D embeddings) |
| **Dependency Graph** | `runtime/dependency_graph.py` (37,387 bytes) |
| **Cluster Count** | 8 clusters (Cognitive, Infrastructure, Growth, Polish, Orchestrator, Hermes Enhancement, Crawler Capability Wave, Design DNA) |
| **System Count** | 43 subsystems (S01-S44, S42 bridge) |

### Design Principles

| Principle | Implementation |
|-----------|---------------|
| **Cluster Isolation** | 8 clusters with strict boundary enforcement |
| **Unidirectional Dependencies** | Cognitive → Infrastructure → Growth/Polish → Orchestrator |
| **Contract-First** | All subsystems implement `Subsystem` ABC from `runtime/interfaces.py` |
| **Railway-Oriented Errors** | `Result[T, E]` type — no exception-based control flow |
| **Event-Driven** | `DomainEvent` + `EventBus` protocol for inter-system communication |
| **Zero-Config Routing** | Semantic skill routing always active via `SkillRegistry` |

---

## 2. Repository File Map

```
/home/iblu/31 Mesh/
│
├── ALIEN.py          # Master launcher — all 31 subsystems implemented inline (6,775 lines)
├── main.py                   # System 21 — FinalPolishOrchestrator (541 lines)
├── pyproject.toml            # Build config, dependencies, linting, coverage rules
├── task_history.json         # Persistent task history store (System 7)
│
├── core/                     # Shared utilities extracted from ALIEN.py
│   ├── __init__.py
│   ├── utils.py              # Logging, correlation IDs, embeddings, shared dataclasses
│   ├── engine_outputs.py     # Output schema validation framework
│   └── design_token_registry.py  # DESIGN.md token loader (ALIEN visual system)
│
├── growth/                   # Growth Cluster implementations
│   ├── seo_engine.py         # System 9 + 14 + 15 — SEO, Schema.org, internal links (41KB)
│   └── cro_system.py         # System 12 + 13 + 20 — CRO, E-E-A-T, trust signals
│
├── infrastructure/           # Infrastructure-adjacent utilities
│   ├── safe_tools.py         # System 1 — SafeToolRegistry, ToolWrapper
│   ├── compliance.py         # System 8 — PII scrubbing, secrets guard, GDPR
│   ├── vector_index.py       # Vector storage for memory system
│   ├── performance.py        # System 10 — Core Web Vitals & performance optimizer (213 LOC)
│   ├── analytics_intel.py    # System 18 — Analytics intelligence layer (261 LOC)
│   ├── monitoring_alerts.py  # System 19 — Monitoring & alerting (249 LOC)
│   └── cost_governance.py    # Cost governance & budget management (246 LOC)
│
├── polish/                   # Polish Cluster implementations
│   ├── brand_consistency.py  # System 16 — token audit, 8px grid, spacing enforcement (41KB)
│   └── accessibility.py      # System 17 — WCAG AAA validation
│
├── runtime/                  # Full runtime layer (233 files, ~50,212 LOC across 30+ subdirs)
│   ├── interfaces.py         # Core contracts: Subsystem, Result, DomainEvent, EventBus
│   ├── configuration.py      # Hierarchical config (env > file > default)
│   ├── dependency_graph.py   # SystemDependencyGraph — cycle detection, Mermaid export
│   ├── events.py             # AsyncEventBus, ClusterIsolatedEventBus
│   ├── bootstrap.py          # Runtime initialization
│   ├── tool_events.py        # Tool event tracking
│   ├── agents/               # Agent registry + base class + specialists (22 files, 2,838 LOC)
│   ├── cache/                # Cache manager + strategies (3 files, 358 LOC)
│   ├── cognition/            # Repository cognition engine (7 files, 925 LOC)
│   ├── collaboration/        # Collaboration & steering (5 files, 703 LOC)
│   ├── config/               # Production config (2 files, 272 LOC)
│   ├── consolidation/        # Code consolidation engine (6 files, 713 LOC)
│   ├── cro/                  # CRO runtime (5 files, 949 LOC)
│   ├── delegation/           # Delegation tree & context (5 files, 767 LOC)
│   ├── deployment/           # Deployment intelligence (5 files, 969 LOC)
│   ├── event_mesh/           # Event mesh (8 files, 1,483 LOC)
│   ├── evolution/            # Mesh evolution — analytics, benchmarking (5 files, 2,297 LOC)
│   ├── execution/            # Execution engine — audit, sandbox, hooks (12 files, 4,853 LOC)
│   ├── health/               # Health check endpoints (3 files, 528 LOC)
│   ├── kernel/               # Execution kernel — policy, quota, supervisor, telemetry (6 files, 1,129 LOC)
│   ├── learning/             # Learning pipeline & feedback (5 files, 355 LOC)
│   ├── logging/              # Structured logging (2 files, 181 LOC)
│   ├── memory/               # Persistent memory — vector, episodic, graph, context (14 files, 5,040 LOC)
│   ├── model_router/         # Model intelligence router (8 files, 877 LOC)
│   ├── monitoring/           # Monitoring + alerts (4 files, 648 LOC)
│   ├── orchestration/        # Agent routing, DAG scheduler, skill registry (10 files, 4,599 LOC)
│   ├── performance/          # Performance & CWV subsystem (5 files, 893 LOC)
│   ├── phase3/               # Phase 3 bootstrap & config (4 files, 222 LOC)
│   ├── phase4/               # Phase 4 bootstrap & config (4 files, 295 LOC)
│   ├── playbooks/            # Playbook assembler, executor, router (9 files, 801 LOC)
│   ├── registration/         # Registration adapter & writer (5 files, 300 LOC)
│   ├── repository/           # AST analysis, symbol indexing, dependency mapping (8 files, 2,922 LOC)
│   ├── seo/                  # SEO runtime (5 files, 1,790 LOC)
│   ├── self_evolution/       # Self-evolution engine (7 files, 1,015 LOC)
│   ├── structured_data/      # Schema.org / JSON-LD runtime (4 files, 663 LOC)
│   ├── synthesis/            # Synthesis engine & blueprint builder (9 files, 887 LOC)
│   ├── ux/                   # UX polish runtime (5 files, 649 LOC)
│   ├── validation/           # Validation pipelines, security, quality, compliance (7 files, 3,470 LOC)
│   └── workflow/             # Durable workflow engine (9 files, 1,152 LOC)
│
├── skills/                   # Skill routing data and tooling
│   ├── skills.json           # 33 skill definitions with 256D embeddings
│   ├── allowed_commands.json # Terminal command allowlist for System 1
│   ├── skill-to-system-map.json       # Maps all 33 skills → 31 subsystems
│   ├── skill-to-system-map.schema.json
│   ├── system-selector.js    # JS implementation of skill routing
│   ├── system-selector.test.ts
│   └── validate-skill-system-map.mjs
│
├── tests/                    # Test suite
│   ├── conftest.py
│   ├── test_amc.py # 22 semantic routing tests
│   ├── unit/                 # Unit tests (6 files)
│   ├── integration/          # Integration tests (2 files)
│   └── e2e/                  # End-to-end tests (3 files)
│
├── scripts/                  # Utilities
│   ├── intent-smoke-test.py          # End-to-end routing validation
│   ├── orchestrator-smoke-test.py    # Sub-agent assignment tests
│   ├── update-skill-embeddings.py    # Regenerate skill embeddings
│   └── bootstrap-standalone-runtime.py
│
├── alien-memory/               # Persistent memory module
├── cli/                      # Standalone CLI
├── ai-config/                # IDE agent configuration (synced adapters)
├── rules/                    # Agent rules (Cursor, Kilocode, Devin, Continue)
├── docs/                     # Operations runbook, deployment guide
├── patent-application/       # Intellectual property documentation
└── startup-report/           # Technical startup analysis
```

---

## 3. 43-System Mesh — System Catalogue

Every system, its cluster, Python module, and implementation status in one place.

### Core Mesh (S01–S31)

| # | System Name | Cluster | Primary Module(s) | Implementation |
|---|-------------|---------|-------------------|----------------|
| 01 | Secure Tool Action Wrapping | Cognitive | `infrastructure/safe_tools.py`, `ALIEN.py:1806-2038` | ✅ Full |
| 02 | Dynamic Skill Registry | Cognitive | `runtime/orchestration/skills.py`, `runtime/orchestration/skill_registry.py`, `ALIEN.py:2041-2252` | ✅ Full |
| 03 | Sub-Agent Orchestration Engine | Cognitive | `runtime/orchestration/` (4,599 LOC), `ALIEN.py:2255-2582` | ✅ Full |
| 04 | Structured Operation Logging | Infrastructure | `runtime/execution/audit.py`, `ALIEN.py:1341-1605` | ✅ Full |
| 05 | Validation Pipeline | Infrastructure | `runtime/validation/pipeline.py`, `ALIEN.py:2585-2734` | ✅ Full |
| 06 | Standardized Prompt Templating | Cognitive | `runtime/configuration.py`, `ALIEN.py:2786-2915` (`PromptTemplate` class) | ✅ Full |
| 07 | Persistent Memory & Context | Cognitive | `runtime/memory/` (5,040 LOC, 14 files), `ALIEN.py:2918-3182` | ✅ Full |
| 08 | Security & Compliance Enforcement | Infrastructure | `runtime/validation/security.py`, `infrastructure/compliance.py`, `ALIEN.py:3185-3443` | ✅ Full |
| 09 | SEO Intelligence Engine | Growth | `growth/seo_engine.py` (44KB), `runtime/seo/` (1,790 LOC), `ALIEN.py:4195-4254` | ✅ Full |
| 10 | Core Web Vitals & Performance Optimizer | Infrastructure | `infrastructure/performance.py` (213 LOC), `runtime/performance/cwv/` (893 LOC), `ALIEN.py:4258-4320` | ✅ Full |
| 11 | UX Polish & Microinteraction Engine | Polish | `runtime/ux/` (649 LOC), `ALIEN.py:4324-4339` | ✅ Full |
| 12 | Conversion Rate Optimization System | Growth | `growth/cro_system.py` (233 LOC), `runtime/cro/` (949 LOC), `ALIEN.py:4343-4358` | ✅ Full |
| 13 | Content Quality & E-E-A-T Engine | Growth | `growth/cro_system.py`, `runtime/validation/quality.py`, `ALIEN.py:4362-4377` | ✅ Full |
| 14 | Structured Data & Rich Snippet Engine | Growth | `growth/seo_engine.py`, `runtime/structured_data/` (663 LOC), `ALIEN.py:4381-4404` | ✅ Full |
| 15 | Internal Linking Graph Optimizer | Growth | `growth/seo_engine.py`, `runtime/repository/` (2,922 LOC), `ALIEN.py:4408-4430` | ✅ Full |
| 16 | Visual & Brand Consistency Engine | Polish | `polish/brand_consistency.py` (41KB), `runtime/validation/compliance.py`, `ALIEN.py:4434-4456` | ✅ Full |
| 17 | Accessibility Enforcement Engine | Polish | `polish/accessibility.py`, `runtime/validation/compliance.py`, `ALIEN.py:4460-4475` | ✅ Full |
| 18 | Analytics & Feedback Intelligence Layer | Infrastructure | `runtime/evolution/analytics.py`, `infrastructure/analytics_intel.py` (261 LOC), `ALIEN.py:4479-4495` | ✅ Full |
| 19 | Deployment & Release Intelligence System | Infrastructure | `runtime/deployment/` (969 LOC), `infrastructure/monitoring_alerts.py` (249 LOC), `ALIEN.py:4499-4514` | ✅ Full |
| 20 | Reputation & Trust Signal Engine | Growth | `growth/cro_system.py` (`_REPUTATION_TRUST_ENGINE_SUB_AGENTS`), `ALIEN.py:4518-4533` | ✅ Full |
| 21 | Final Polish Orchestrator | Orchestrator | `main.py` (541 LOC), `ALIEN.py:4537-4564` (engine stack coordinator) | ✅ Full |
| 22 | Runtime Kernel | Infrastructure | `runtime/kernel/` (1,129 LOC, 6 files: kernel, policy, quota, supervisor, telemetry) | ✅ Full |
| 23 | Event Intelligence Mesh | Infrastructure | `runtime/event_mesh/` (1,483 LOC, 8 files: taxonomy, publisher, router, store, replay, observability, subscription) | ✅ Full |
| 24 | Knowledge Graph Intelligence | Cognitive | `runtime/knowledge/` (1,240 LOC, 8 files: schema, transaction, enrichment, retrieval, reasoning, sync, intelligence) | ✅ Full |
| 25 | Self-Evolution Engine | Infrastructure | `runtime/self_evolution/` (1,015 LOC, 7 files: signal_store, agent_ranker, optimizer, aggregator, engine, action) | ✅ Full |
| 26 | Model Intelligence Router | Cognitive | `runtime/model_router/` (877 LOC, 8 files: classifier, capability_registry, scorer, cost_model, decision, router, benchmark_runner) | ✅ Full |
| 27 | Repository Cognition Engine | Cognitive | `runtime/cognition/` (925 LOC, 7 files: snapshot, symbol_registry, dependency_graph, impact_engine, knowledge_export, engine) | ✅ Full |
| 28 | Durable Workflow Engine | Orchestrator | `runtime/workflow/` (1,152 LOC, 9 files: model, checkpoint, gate, executor, recovery, registry, close, engine) | ✅ Full |
| 29 | Execution Intelligence | Cognitive | `runtime/execution/` (4,853 LOC, 12 files: engine, audit, sandbox, hooks, permissions, recovery, resources, cancel, tool_planner, tool_repair, memory_bridge) | ✅ Full |
| 30 | Context Intelligence | Cognitive | `runtime/memory/context.py`, `runtime/memory/context_engine.py`, `runtime/memory/context_pruner.py` | ✅ Full |
| 31 | Adaptive Planning | Cognitive | `runtime/collaboration/steering.py`, `runtime/orchestration/planner.py` | ✅ Full |

### Hermes Enhancement Cluster (S32–S37)

| # | System Name | Cluster | Primary Module(s) | Implementation |
|---|-------------|---------|-------------------|----------------|
| 32 | Skill Evolution | Cognitive | `runtime/hermes/skill_evolution.py` | ✅ Full |
| 33 | Persistent Memory | Cognitive | `runtime/hermes/persistent_memory.py` | ✅ Full |
| 34 | Plugin System | Infrastructure | `runtime/hermes/plugin_system.py` | ✅ Full |
| 35 | MCP Integration | Infrastructure | `runtime/hermes/mcp_integration.py` | ✅ Full |
| 36 | Cron & Automation | Infrastructure | `runtime/hermes/cron_scheduler.py` | ✅ Full |
| 37 | Gateway & Cross-cutting | Infrastructure | `runtime/hermes/messaging_gateway.py` | ✅ Full |

### Crawler Capability Wave Cluster (S38–S41)

| # | System Name | Cluster | Primary Module(s) | Implementation |
|---|-------------|---------|-------------------|----------------|
| 38 | Web Crawl Engine | Infrastructure | `runtime/crawler/core/web_crawler.py`, `runtime/crawler/core/{cache_context,config,models}.py`, `runtime/crawler/infrastructure/{browser_manager,cache,cache_validator,dispatcher,proxy,scraping,ssl_cert,strategies,user_agent,pdf}.py` | ✅ Full |
| 39 | Deep Crawl Traversal | Infrastructure | `runtime/crawler/intelligence/{deep_strategies,deep_strategies_bff,deep_strategy,filters,scorers,url_seeder,link_preview}.py` | ✅ Full |
| 40 | Content Extraction Intelligence | Growth | `runtime/crawler/intelligence/{extraction,markdown,tables,chunking,content_filter,domain_mapper,adaptive,antibot}.py` | ✅ Full |
| 41 | Crawl Source Intelligence | Growth | `runtime/crawler/sources/{bandcamp,soundcloud,ra,rss,google_search}.py` | ✅ Full |

### Agency Catalog Bridge (S42)

| # | System Name | Cluster | Primary Module(s) | Implementation |
|---|-------------|---------|-------------------|----------------|
| 42 | Agency Catalog Bridge | Infrastructure | `runtime/bridge/{agency_catalog,division_filter,embedder_client,frontmatter_parser,skill_agent_map,sync_runner,opencode_installer}.py`, `runtime/bridge/import_policy.yaml` | ✅ Full |

### Design DNA Cluster (S43–S44)

| # | System Name | Cluster | Primary Module(s) | Implementation |
|---|-------------|---------|-------------------|----------------|
| 43 | Design DNA Extraction | Design DNA | `runtime/design_dna/{extraction,schema}.py` (pending port) | 📋 Architecture only |
| 44 | Visual Effects Rendering | Design DNA | `runtime/design_dna/generation.py` (pending port) | 📋 Architecture only |

**Legend:** ✅ Fully implemented · 🟡 Partially implemented · 📋 Architecture/documentation only

---

## 4. Cluster Architecture

### Topology

```
COGNITIVE (1,2,3,6,7,24,26,27,29,30,31,32,33)
  → INFRASTRUCTURE (4,5,8,10,18,19,22,23,25,34,35,36,37,38,39,42)
    → GROWTH (9,12,13,14,15,20,40,41)
    → POLISH (11,16,17)
      → ORCHESTRATOR (21,28)
        → DESIGN DNA (43,44)
```

Cross-cluster event flow is enforced by `runtime/events.py` → `ClusterIsolatedEventBus`.  
Forbidden directions (Growth → Cognitive, Polish → Cognitive, circular) cause runtime `PermissionError`.

### Cognitive Cluster (Systems 1, 2, 3, 6, 7, 24, 26, 27, 29, 30, 31, 32, 33)

**Purpose:** AI/ML pipeline foundation — skill routing, tool safety, agent lifecycle, memory, skill evolution, persistent memory.

| System | SLA | Public API |
|--------|-----|------------|
| 1 — Secure Tool Action Wrapping | 500ms | `safe_file_edit`, `safe_apply_patch`, `safe_terminal`, `safe_delegate` |
| 2 — Dynamic Skill Registry | 100ms | `select_skills`, `get_skill_by_id`, `risk_map` |
| 3 — Sub-Agent Orchestration Engine | 200ms | `submit_task`, `get_task_result`, `parallelize` |
| 6 — Standardized Prompt Templating | — | CoT/ReACT template generation |
| 7 — Persistent Memory & Context | — | `store`, `retrieve`, `search` (MemoryStore protocol) |
| 24 — Knowledge Graph Intelligence | — | Schema, transaction, enrichment, retrieval, reasoning |
| 26 — Model Intelligence Router | — | Classifier, capability registry, scorer, cost model, router |
| 27 — Repository Cognition Engine | — | Snapshot, symbol registry, dependency graph, impact engine |
| 29 — Execution Intelligence | — | Execution engine, audit, sandbox, hooks, tool repair |
| 30 — Context Intelligence | — | Context engine, context pruner |
| 31 — Adaptive Planning | — | Steering, planner |
| 32 — Skill Evolution (Hermes) | — | `skill_manage`, CuratorEngine, SkillIndex 256D, ApprovalGate |
| 33 — Persistent Memory (Hermes) | — | FTS5 session search, frozen snapshots, MemoryInjector, MemoryTool |

### Infrastructure Cluster (Systems 4, 5, 8, 10, 18, 19, 22, 23, 25, 34, 35, 36, 37, 38, 39, 42)

**Purpose:** Observability, security, performance, deployment, plugin system, MCP integration, automation, messaging, web crawling, agency catalog bridge.

| System | SLA | Public API |
|--------|-----|------------|
| 4 — Structured Operation Logging | 50ms | `log_event`, `query_logs`, `emit` |
| 5 — Validation Pipeline | 500ms | `validate_gate`, `validate_codebase` |
| 8 — Security & Compliance | — | PII scrub, secret redaction, GDPR classification |
| 10 — Core Web Vitals Optimizer | 2000ms | `measure_cwv`, `optimize_assets` |
| 18 — Analytics & Feedback Intelligence | — | Heatmap, scroll, session replay signals |
| 19 — Deployment & Release Intelligence | — | Canary, rollback, feature flags, regression alerts |
| 22 — Runtime Kernel | — | Kernel, policy, quota, supervisor, telemetry |
| 23 — Event Intelligence Mesh | — | Event taxonomy, publisher, router, store, replay |
| 25 — Self-Evolution Engine | — | Signal store, agent ranker, optimizer, aggregator |
| 34 — Plugin System (Hermes) | — | PluginManager, PluginContext sandbox, lifecycle hooks, tool/hook/CLI registration |
| 35 — MCP Integration (Hermes) | — | MCPClientManager, CatalogManager, OAuth 2.1+PKCE, mTLS, ToolFilter |
| 36 — Cron & Automation (Hermes) | — | Native cron, natural-language schedules, JobStore, multi-platform delivery |
| 37 — Gateway & Cross-cutting (Hermes) | — | MessagingGateway (20+ adapters), ACPAdapter, ProviderRouter, ContextAgent, SubagentDelegation |
| 38 — Web Crawl Engine | — | Browser pool (headless Chromium), cache layer, dispatcher health, robots.txt compliance |
| 39 — Deep Crawl Traversal | — | BFS/DFS traversal strategies, filter/scorer stats, depth/budget control, deduplication |
| 42 — Agency Catalog Bridge | — | `agency_catalog`, `division_filter`, `frontmatter_parser`, `skill_agent_map`, `sync_runner`, `import_policy.yaml` |

### Growth Cluster (Systems 9, 12, 13, 14, 15, 20, 40, 41)

**Purpose:** SEO, conversion, content quality, structured data, trust signals, content extraction, source intelligence.

| System | SLA | Public API |
|--------|-----|------------|
| 9 — SEO Intelligence Engine | 1000ms | `analyze_seo`, `optimize_content` |
| 12 — Conversion Rate Optimization | — | Consultation funnel, CTA sequencing |
| 13 — Content Quality & E-E-A-T | — | Medical authority checks, quality scoring |
| 14 — Structured Data Engine | — | JSON-LD generation, Schema.org, OpenGraph |
| 15 — Internal Linking Graph Optimizer | — | PageRank, orphan detection, corridor routing |
| 20 — Reputation & Trust Signal Engine | — | Testimonials, badges, review schema |
| 40 — Content Extraction Intelligence | — | Markdown/structured-content pipeline, schema.org extraction, readability, chunking |
| 41 — Crawl Source Intelligence | — | Source registry, crawl policy enforcement, source-crawler availability, freshness tracking |

### Polish Cluster (Systems 11, 16, 17)

**Purpose:** Design system enforcement, accessibility, brand consistency.

| System | SLA | Public API |
|--------|-----|------------|
| 11 — UX Polish & Microinteraction Engine | — | CTA rhythm, hover/focus/loading transitions |
| 16 — Visual & Brand Consistency Engine | 500ms | `verify_brand_consistency`, `enforce_spacing_scale` |
| 17 — Accessibility Enforcement Engine | 1000ms | `audit_accessibility`, WCAG AAA checks |

### Orchestrator Cluster (Systems 21, 28)

**Purpose:** Meta-layer completion certification and durable workflow execution. Entry point: `main.py`.

| System | SLA | Public API |
|--------|-----|------------|
| 21 — Final Polish Orchestrator | — | `validate_completion`, engine stack coordination |
| 28 — Durable Workflow Engine | — | Model, checkpoint, gate, executor, recovery, registry |

```python
orchestrator = FinalPolishOrchestrator(workspace_root="/path")
ok, diagnostic = orchestrator.validate_completion(
    task_type=TaskType.UI_COMPONENT,
    code_delta=source_code,
    system_artifacts=artifacts,  # keyed 14–21
)
```

Validation stages:
1. **Growth Cluster gate** — Systems 14–20 must have passing artifacts
2. **Polish Cluster gate** — Systems 16–21 must have passing artifacts
3. **Task-type enforcement** — `UI_COMPONENT` triggers mandatory 8px spacing check

### Crawler Capability Wave Cluster (Systems 38, 39, 40, 41)

**Purpose:** Production-grade web crawling, deep traversal, content extraction, and source intelligence for programmatic SEO, research, and knowledge-graph feeding. Ported from crawl4AI.

| System | SLA | Public API |
|--------|-----|------------|
| 38 — Web Crawl Engine | — | Browser pool (headless Chromium), cache layer, dispatcher health, robots.txt compliance |
| 39 — Deep Crawl Traversal | — | BFS/DFS traversal strategies, filter/scorer stats, depth/budget control, deduplication |
| 40 — Content Extraction Intelligence | — | Markdown/structured-content pipeline, schema.org extraction, readability scoring, chunking |
| 41 — Crawl Source Intelligence | — | Source registry, crawl policy enforcement, source-crawler availability, freshness tracking |

### Agency Catalog Bridge (System 42)

**Purpose:** Import/sync layer between external *The Agency* agent catalog (264 markdown agent-prompt files across 17 divisions) and the mesh runtime. Idempotent, re-runnable, policy-driven.

| System | SLA | Public API |
|--------|-----|------------|
| 42 — Agency Catalog Bridge | — | `agency_catalog`, `division_filter`, `frontmatter_parser`, `skill_agent_map`, `sync_runner`, `import_policy.yaml` |

### Design DNA Cluster (Systems 43, 44)

**Purpose:** Reference-to-implementation visual design pipeline. 3-dimension reference analysis (tokens/style/effects) → 223-field schema-governed DNA JSON profile → HTML/CSS/JS rendering with tier-aware library selection. Ported from zanwei/design-dna.

| System | SLA | Public API |
|--------|-----|------------|
| 43 — Design DNA Extraction | — | Reference → 223-field DNA JSON profile (design_system:92, design_style:33, visual_effects:98) |
| 44 — Visual Effects Rendering | — | DNA JSON + content → HTML/CSS/JS, tier-aware libraries (CSS/Canvas/WebGL), 9 effect templates, fallback guard |

---

## 5. Core Python Modules

### `ALIEN.py` — Master Launcher

**Size:** 6,775 lines  
**Role:** Monolithic implementation of all 31 subsystems. The canonical source for the LangChain-compatible standalone runtime.

**Key Subsystem Line Ranges:**

| Lines | Subsystem |
|-------|-----------|
| 529–679 | Systems 9–10 subsystem class definitions |
| 682–1339 | Systems 11–21 subsystem class definitions |
| 1341–1605 | System 4 — Structured Operation Logging |
| 1806–2038 | System 1 — Secure Tool Action Wrapping |
| 2041–2252 | System 2 — Dynamic Skill Registry |
| 2255–2582 | System 3 — Sub-Agent Orchestration Engine |
| 2585–2734 | System 5 — Validation Pipeline |
| 2786–2915 | System 6 — Standardized Prompt Templating |
| 2918–3182 | System 7 — Persistent Memory & Context |
| 3185–3443 | System 8 — Security & Compliance |
| 3743–4133 | Systems 9–21 execution methods |

**Key Constants:**

| Constant | Value | Purpose |
|----------|-------|---------|
| `_SKILLS_PATH` | `skills/skills.json` | Skill definitions |
| `_ALLOWED_COMMANDS_PATH` | `skills/allowed_commands.json` | Terminal allowlist |
| `_MAX_FILE_SIZE_BYTES` | 2 MB | File edit size guard |
| `_MAX_OUTPUT_BYTES` | 64 KB | Output truncation |
| `_DEFAULT_CMD_TIMEOUT` | 120s | Command timeout |
| `_KEYWORD_BOOST_WEIGHT` | 0.3 | Skill routing weight |
| `_MAX_SKILL_RESULTS` | 6 | Max skills per query |
| `_SEMANTIC_MIN_SCORE` | 0.11 | Min cosine similarity |
| `_SKILL_EMBEDDING_DIMENSIONS` | 32 | Embedding size |

**Usage:**
```bash
# Standalone demo launcher (requires LLM provider credentials)
python ALIEN.py /path/to/medical_saas [persist_dir]

# Deterministic mesh probe (no external API — used by CI and IDE hooks)
python ALIEN.py /path/to/medical_saas [persist_dir] --task "your intent"
```

---

### `main.py` — System 21 (FinalPolishOrchestrator)

**Size:** 541 lines  
**Role:** Standalone System 21 module — production completion gatekeeper.

**Key Classes:**

| Class | Purpose |
|-------|---------|
| `TaskType` | Enum: `UI_COMPONENT`, `API_ROUTE`, `DATABASE`, `CONTENT`, `SECURITY`, `PERFORMANCE`, `INFRASTRUCTURE`, `GENERAL` |
| `DiagnosticEntry` | Single system check result |
| `CompletionDiagnostic` | Full gate report (JSON + human-readable) |
| `FinalPolishOrchestrator` | Main class — `validate_completion()` |

**CLI:**
```bash
python main.py metrics  # Display observability metrics
```

---

### `core/utils.py` — Shared Utilities

**Size:** 159 lines  
**Extracted from:** `ALIEN.py` (shared by Systems 14, 15, 20)

**Key Exports:**

| Export | Type | Description |
|--------|------|-------------|
| `logger` | `logging.Logger` | Correlation-ID-annotated logger |
| `_get_correlation_id()` | `→ str` | Thread-local UUID12 correlation ID |
| `set_correlation_id(cid)` | `→ None` | Override correlation ID |
| `_iso_now()` | `→ str` | UTC ISO timestamp |
| `_truncate(s, max_len)` | `→ str` | Safe string truncation |
| `_sanitize_params(params)` | `→ dict` | Redacts sensitive parameter keys |
| `stable_text_embedding(text, dims)` | `→ List[float]` | Deterministic 256D embedding via SHA-256 |
| `SubAgentAssignmentRecord` | `@dataclass` | Agent assignment tracking |

---

### `core/engine_outputs.py` — Output Validation

**Size:** 105 lines  

**Key Exports:**

| Export | Description |
|--------|-------------|
| `ValidationIssue` | `(path, expected, actual)` frozen dataclass |
| `EngineOutputValidationError` | Raised when output schema fails |
| `validate_engine_output(name, schema_example, payload)` | Example-driven schema validation |

---

### `core/design_token_registry.py` — Design Token Loader

**Size:** 53 lines  

Parses `DESIGN.md` between `<!-- ALIEN_TOKEN_REGISTRY_START -->` and `<!-- ALIEN_TOKEN_REGISTRY_END -->` markers. Returns typed registry dict. Raises `ValueError` if required top-level keys are missing:

```
ALIEN_BRAND_COLOURS · HERO_TYPOGRAPHY · GRADIENT_DEFINITIONS
ANIMATION_TOKENS · LAYOUT_TOKENS · REFERENCE_COMPONENTS · RUNTIME_COMPONENT_ALIASES
```

---

### `infrastructure/safe_tools.py` — System 1

**Size:** 185 lines  
**Classes:** `SafeToolRegistry`, `ToolWrapper`  

- All tool calls wrapped with permission checks
- Returns `Result[T]` (railway-oriented)
- Path traversal prevention, symlink escape guard, NUL-byte guard
- Absolute-path rejection, shell-composition guard
- CRITICAL-risk gating on sub-agent delegation

---

### `infrastructure/compliance.py` — System 8 (partial)

**Size:** 430 lines  

PII scrubbing, secret detection, GDPR classification. PII fields scrubbed:
`patient_name · date_of_birth · PESEL · national_id · diagnosis · prescription · email (unencrypted) · phone · address`

---

### `infrastructure/vector_index.py` — Vector Storage

**Size:** 558 lines (11KB)  

Local vector index for memory system. Supports cosine similarity search.

---

### `growth/seo_engine.py` — Systems 9, 14, 15

**Size:** 41KB  
**Systems:** SEO Intelligence, Structured Data, Internal Linking Graph Optimizer

Includes sub-agents: `KeywordStrategist`, `ContentOptimizer`, `TechnicalSEOAuditor`, `BacklinkAnalyst`, `AnswerEngineOptimizer`, `TopicalAuthorityArchitect`, `InternalLinkPlanner`, `LocalSEOManager`, `ContentDecayMonitor`, and 15 internal linking sub-agents.

---

### `growth/cro_system.py` — Systems 12, 13, 20

**Size:** 3,979 lines  
**Systems:** CRO, E-E-A-T, Trust Signal Engine  

Consultation funnel, concierge CTA, surgeon authority signals, patient experience, trust continuity.

---

### `polish/brand_consistency.py` — System 16

**Size:** 41KB  
**Key Exports:**

| Export | Description |
|--------|-------------|
| `verify_brand_consistency(root)` | `→ BrandVerificationResult` — full token scan |
| `verify_8px_spacing(code)` | Check spacing against 4px/8px grid |
| `enforce_spacing_scale(code)` | `→ (bool, List[SpacingViolation])` — used by System 21 |
| `BrandVerificationResult` | `.passed`, `.to_log_block()` |
| `SpacingViolation` | `(file, line, value, context)` |

---

### `polish/accessibility.py` — System 17

**Size:** 9,175 bytes  

WCAG AAA validation: contrast ≥7:1, `aria-*` on all interactive elements, keyboard navigation, reduced-motion compliance.

---

## 6. Runtime Layer

The `runtime/` directory contains 233 Python files across 30+ subdirectories (~50,212 LOC total).

### Key Subdirectories

| Directory | Files | LOC | Purpose |
|-----------|-------|-----|---------|
| `runtime/orchestration/` | 10 | 4,599 | Agent routing, DAG scheduler, parallel executor, skill registry |
| `runtime/validation/` | 7 | 3,470 | Pipeline, security, quality, compliance validators |
| `runtime/execution/` | 12 | 4,853 | Execution engine, audit trail, sandbox, hooks, tool repair |
| `runtime/memory/` | 14 | 5,040 | Vector store, episodic buffer, knowledge graph, context engine |
| `runtime/evolution/` | 5 | 2,297 | Analytics, benchmarking, routing optimization, skill evolution |
| `runtime/repository/` | 8 | 2,922 | AST analysis, symbol indexing, dependency mapping, refactoring |
| `runtime/kernel/` | 6 | 1,129 | Execution kernel, policy, quota, supervisor, telemetry |
| `runtime/agents/` | 22 | 2,838 | BaseAgent, registry, 16 specialist agents (design, security, medical, etc.) |
| `runtime/event_mesh/` | 8 | 1,483 | Event taxonomy, publisher, router, store, replay, observability |
| `runtime/knowledge/` | 8 | 1,240 | Knowledge graph schema, transaction, enrichment, retrieval, reasoning |
| `runtime/self_evolution/` | 7 | 1,015 | Signal store, agent ranker, optimizer, aggregator, engine |
| `runtime/model_router/` | 8 | 877 | Model classifier, capability registry, scorer, cost model, router |
| `runtime/cognition/` | 7 | 925 | Snapshot, symbol registry, dependency graph, impact engine |
| `runtime/workflow/` | 9 | 1,152 | Durable workflow model, checkpoint, gate, executor, recovery |
| `runtime/deployment/` | 5 | 969 | Canary release, rollback, verification |
| `runtime/cro/` | 5 | 949 | A/B testing, CTAs, forms, funnels |
| `runtime/seo/` | 5 | 1,790 | SEO analyzer, content, keywords, metadata |
| `runtime/performance/` | 5 | 893 | CWV optimizer (LCP, CLS, TTFB) |
| `runtime/monitoring/` | 4 | 648 | Alerts, collector, exporter |
| `runtime/ux/` | 5 | 649 | Microinteractions, transitions, loading, feedback |
| `runtime/structured_data/` | 4 | 663 | JSON-LD generator, validator, types |
| `runtime/synthesis/` | 9 | 887 | Blueprint builder, compiler, ingestor, sandbox, validator |
| `runtime/playbooks/` | 9 | 801 | Playbook assembler, DAG builder, executor, router |
| `runtime/delegation/` | 5 | 767 | Delegation tree, context, engine |
| `runtime/consolidation/` | 6 | 713 | Analyzer, extractor, formalizer, engine |
| `runtime/collaboration/` | 5 | 703 | Blackboard, conflict bridge, event bridge, steering |
| `runtime/health/` | 3 | 528 | Health checker, checks |
| `runtime/registration/` | 5 | 300 | Adapter, registrar, writer |
| `runtime/learning/` | 5 | 355 | Feedback, pipeline, triggers |
| `runtime/phase3/` | 4 | 222 | Phase 3 bootstrap & config |
| `runtime/phase4/` | 4 | 295 | Phase 4 bootstrap & config |
| `runtime/cache/` | 3 | 358 | Cache manager + strategies |
| `runtime/config/` | 2 | 272 | Production config |
| `runtime/logging/` | 2 | 181 | Structured logging |

### `runtime/interfaces.py` — Core Contracts

**Size:** 788 lines  
**The single source of truth for all mesh contracts.**

| Contract | Type | Description |
|----------|------|-------------|
| `Cluster` | `str Enum` | `COGNITIVE`, `INFRASTRUCTURE`, `GROWTH`, `POLISH`, `ORCHESTRATOR` |
| `SystemId` | `int Enum` | Systems 1–31 with `.cluster` property |
| `Result[T, E]` | `@dataclass(frozen=True)` | Railway-oriented result: `.ok()`, `.err()`, `.unwrap()`, `.map()` |
| `EventPriority` | `Enum` | `CRITICAL(0)` … `BACKGROUND(4)` |
| `DomainEvent` | `@dataclass(frozen=True)` | `event_id, event_type, timestamp, source_system, correlation_id, payload` |
| `EventBus` | Protocol | `publish(event)`, `subscribe(event_type, handler)` |
| `ExecutionContext` | `@dataclass` | `correlation_id, request_id, user_id, tenant_id, trace_id, span_id` |
| `Subsystem` | ABC | `system_id`, `cluster`, `initialize()`, `execute()`, `shutdown()` |
| `ValidationResult` | `@dataclass(frozen=True)` | `is_valid, rule_id, message, path, severity` |
| `MemoryRecord` | `@dataclass` | `record_id, record_type, content, tags, embedding` |
| `MemoryStore` | Protocol | `store()`, `retrieve()`, `search()` |
| `AgentCapability` | `str Enum` | `CODE_GENERATION`, `CODE_REVIEW`, `SECURITY_AUDIT`, etc. |
| `AgentResult` | `@dataclass(frozen=True)` | `success, output, error_message, execution_time_ms` |

### `runtime/configuration.py` — Configuration System

**Size:** 19,146 bytes  
**Resolution order (highest to lowest priority):**
1. Environment variables with `ALIEN_` prefix
2. Local config file `config/runtime.json`
3. Schema-defined defaults

**Cluster-Specific Config Keys:**

| Cluster | Key Examples |
|---------|-------------|
| Cognitive | `SKILL_REGISTRY_PATH`, `MAX_CONCURRENT_TASKS`, `DEFAULT_TASK_TIMEOUT_SECONDS` |
| Infrastructure | `LOG_LEVEL`, `METRICS_WINDOW_SECONDS`, `ENABLE_TELEMETRY` |
| Growth | `SEO_SCORE_THRESHOLD`, `MAX_SKILL_RESULTS`, `SEMANTIC_MIN_SCORE` |
| Polish | `SPACING_GRID_BASE`, `WCAG_TARGET_LEVEL`, `BRAND_TOKEN_REGISTRY_PATH` |
| Security | `PII_REDACTION_ENABLED`, `SECRET_KEY`, `ALLOWED_FILE_EXTENSIONS` |

### `runtime/dependency_graph.py` — Dependency Validation

**Size:** 21,072 bytes  
**Class:** `SystemDependencyGraph`  

```bash
# Validate no circular dependencies
python -c "
from runtime.dependency_graph import SystemDependencyGraph
graph = SystemDependencyGraph()
cycles = graph.detect_circular()
assert len(cycles) == 0
print('✅ No circular dependencies')
"

# Generate Mermaid diagram
python -c "from runtime.dependency_graph import SystemDependencyGraph; print(SystemDependencyGraph().to_mermaid())"
```

---

## 7. Skills & Routing System

### Architecture

```
User Intent (natural language)
  ↓
SkillRegistry.select_skills()          [ALIEN.py:2632]
  ↓ 256D cosine similarity (threshold: 0.11)
skills.json (33 skills × 256D embeddings)
  ↓ score = semantic*0.15 + description*0.35 + keyword*0.50
skill-to-system-map.json               [skills/]
  ↓ Skill → System ID → Cluster
SubAgentRegistry.assign_sub_agents()   [ALIEN.py:2321]
  ↓ max 4 concurrent
Sub-agent execution (ThreadPoolExecutor, max 3 retries)
```

### `skills/skills.json` — 33 Skill Definitions

All skills have 128-dimensional deterministic embedding vectors. Risk-aware routing via `skill_risk_map`:

| Risk | Priority | Example Skills |
|------|----------|---------------|
| `low` | 0 | `code_analysis`, `testing`, `task_management`, `headline_generator` |
| `medium` | 1 | `design_system`, `seo_optimization`, `ux_polish`, `alien_performance` |
| `high` | 2 | `file_editing`, `terminal_execution`, `security_audit`, `database_management` |

### `skills/allowed_commands.json` — Terminal Allowlist

Defines permitted shell commands for System 1's `safe_terminal()`. All unlisted commands are blocked.

### `skills/skill-to-system-map.json` — Complete Mapping

All 33 skills → 31 subsystems, 100% coverage. Verified by:
```bash
python skills/validate-skill-system-map.mjs
```

### Routing Algorithm

```python
# Score formula
skill_score = (
    semantic_score   * 0.15 +   # Cosine similarity of 256D embeddings
    description_score * 0.35 +  # Text overlap with description
    keyword_hint      * 0.50    # Keyword matching boost
)
# Final score (from ECC-ALIEN-MASTER-DOCS.md)
skill_score = relevance*0.5 + recency_factor*0.2 + domain_balance*0.2 + risk_penalty*0.1
```

### Intent → Skills Quick Map

| Intent Signal | Skills Activated | Sub-Agent |
|---------------|-----------------|-----------|
| `hero`, `homepage`, `headline` | `headline_generator`, `cta_optimizer` | ContentWriter |
| `patient`, `procedure`, `faq` | `faq_generator`, `safety_validator` | MedicalAgent |
| `performance`, `lcp`, `bundle` | `alien_performance`, `performance_optimization` | PerformanceAgent |
| `ui`, `glassmorphism`, `component` | `alien_design`, `design_system`, `ux_polish` | DesignAgent |
| `schema`, `json-ld`, `seo` | `structured_data_engine`, `seo_optimization` | ALIEN |
| `auth`, `waf`, `security` | `alien_security`, `security_audit` | SecurityAgent |
| `translation`, `locale`, `i18n` | `i18n_management` | I18nAgent |
| `figma`, `token` | `ui_figma_pipeline`, `alien_design` | UIFigmaAgent |

---

## 8. EEC Skills Registry

All skills wired from the **EEC (Engineering, Experience, Content)** integration are fully registered in `skills/skills.json` with 256D embeddings and mapped in `skills/skill-to-system-map.json`.

### Skill Count by Domain

| Domain | Count | Skills |
|--------|-------|--------|
| **Engineering (E)** | 8 | `alien_engineering`, `code_analysis`, `file_editing`, `terminal_execution`, `database_management`, `testing`, `security_audit`, `performance_optimization` |
| **Experience (X)** | 6 | `alien_design`, `design_system`, `ux_polish`, `brand_consistency_engine`, `accessibility_enforcement`, `ui_figma_pipeline` |
| **Content (C)** | 8 | `alien_medical`, `headline_generator`, `cta_optimizer`, `faq_generator`, `eeat_engine`, `structured_data_engine`, `reputation_trust_signal`, `final_polish_orchestration` |
| **Cross-Domain** | 11 | `safety_validator`, `i18n_management`, `seo_optimization`, `internal_linking_optimizer`, `task_management`, `antigravity_orchestrator`, `cro_system`, `analytics_feedback_intelligence`, `deployment_release_intelligence` |
| **Total** | **33** | — |

### Engineering Domain (E)

| Skill | Risk | Primary Subsystems | Keywords |
|-------|------|-------------------|----------|
| `alien_engineering` | high | S05 Validation Pipeline | ssr, isr, drizzle, migration, schema, api, middleware |
| `code_analysis` | low | S06 Prompt Templating | code, review, search, architecture, component |
| `file_editing` | high | S01 Secure Tool Wrapping | edit, modify, patch, refactor, fix |
| `terminal_execution` | high | S01 Secure Tool Wrapping | terminal, build, lint, test, deploy, npm |
| `database_management` | high | S05 Validation Pipeline | database, drizzle, sql, migration, schema |
| `testing` | low | S05 Validation Pipeline | vitest, playwright, unit, integration, e2e, coverage |
| `security_audit` | high | S08 Security & Compliance | waf, auth, jwt, pii, xss, sqli, vulnerability |
| `performance_optimization` | medium | S10 Core Web Vitals | lcp, inp, cls, lighthouse, bundle, cache |

### Experience Domain (X)

| Skill | Risk | Primary Subsystems | Keywords |
|-------|------|-------------------|----------|
| `alien_design` | medium | S16 Brand Consistency | glassmorphism, glass, animation, gsap, three.js |
| `design_system` | medium | S16 Brand Consistency | glassmorphism, ui, component, theme, tailwind |
| `ux_polish` | medium | S11 UX Polish Engine | microinteraction, hover, transition, spacing, wcag |
| `brand_consistency_engine` | medium | S16 Brand Consistency | design-token, design-md, gradient, shimmer, typography |
| `accessibility_enforcement` | high | S17 Accessibility Engine | wcag, aaa, contrast, aria, keyboard, screen-reader |
| `ui_figma_pipeline` | medium | S16 Brand Consistency | figma, stitch, token, sync, auto-layout, variant |

### Content Domain (C)

| Skill | Risk | Primary Subsystems | Keywords |
|-------|------|-------------------|----------|
| `alien_medical` | medium | S08 Security & Compliance | medical, patient, doctor, clinic, treatment, procedure |
| `headline_generator` | low | S12 CRO System | headline, hero, copy, landing, campaign, title |
| `cta_optimizer` | low | S12 CRO System | cta, button, conversion, booking, call-to-action |
| `faq_generator` | low | S13 E-E-A-T Engine | faq, question, answer, patient, treatment, recovery |
| `eeat_engine` | medium | S13 E-E-A-T Engine | eeat, authority, trust, surgeon, content-quality, ymyl |
| `structured_data_engine` | medium | S14 Structured Data | schema.org, json-ld, medicalprocedure, physician, faqpage |
| `reputation_trust_signal` | medium | S20 Trust Signal Engine | testimonial, badge, social-proof, review, credibility |
| `final_polish_orchestration` | medium | S21 Final Polish Orchestrator | polish, premium, brand, ux, seo, cro, finish |

### EEC Wiring Verification

```bash
# Verify all EEC skills are registered with embeddings
python -c "
import json
with open('skills/skills.json') as f:
    skills = json.load(f)
    eec_skills = [
        # Engineering
        'alien_engineering', 'code_analysis', 'file_editing', 'terminal_execution',
        'database_management', 'testing', 'security_audit', 'performance_optimization',
        # Experience
        'alien_design', 'design_system', 'ux_polish', 'brand_consistency_engine',
        'accessibility_enforcement', 'ui_figma_pipeline',
        # Content
        'alien_medical', 'headline_generator', 'cta_optimizer', 'faq_generator',
        'eeat_engine', 'structured_data_engine', 'reputation_trust_signal',
        'final_polish_orchestration'
    ]
    missing = [s for s in eec_skills if s not in skills]
    print(f'✅ EEC Skills Registered: {len(eec_skills) - len(missing)}/{len(eec_skills)}')
    if missing:
        print(f'❌ Missing: {missing}')
"

# Verify skill-to-system mappings
python skills/validate-skill-system-map.mjs
```

---

## 9. Documentation Corpus

All `.md` files at the repository root, their purpose and scope:

| File | Size | Purpose |
|------|------|---------|
| `ECC-ALIEN-MASTER-DOCS.md` | 53KB | **Primary reference.** Single-file context reduction layer for both ECC + ALIEN systems |
| `ALIEN_SUBSYSTEM_MAP.md` | 22KB | Line-by-line map of all 31 subsystems within `ALIEN.py` |
| `ARCHITECTURE.md` | 21KB | Foundational architecture — cluster topology, interfaces, ADRs 001–005 |
| `EXECUTION_ARCHITECTURE.md` | 22KB | Secure execution runtime — sandbox layers, RBAC, resource limits, audit |
| `KNOWLEDGE_ARCHITECTURE.md` | 18KB | Three-layer memory model — episodic, semantic, knowledge graph |
| `ORCHESTRATION_ARCHITECTURE.md` | 19KB | Agent orchestration — router, planner, DAG scheduler, aggregator |
| `REPOSITORY_INTELLIGENCE.md` | 18KB | AST analysis, symbol indexing, dependency mapping, impact analysis |
| `SECURITY_VALIDATION.md` | 18KB | Security review, compliance checking, validation pipelines, risk scoring |
| `MESH_EVOLUTION.md` | 21KB | Performance analytics, benchmarking, routing optimization, skill evolution |
| `FINAL_INTEGRATION_AUDIT.md` | 37KB | **Evidence-first audit.** Per-system integration verification, gap analysis |
| `IMPLEMENTATION_AUDIT_REPORT.md` | 25KB | Independent audit — 100/100 score, system-by-system scorecard |
| `IMPLEMENTATION_ROADMAP.md` | 19KB | 6-phase roadmap to 100% operational (6–8 weeks) |
| `WAVE1_ARCHITECTURE.md` | 24KB | Wave 1 — Event mesh, event sourcing, secure kernel |
| `WAVE2_ARCHITECTURE.md` | 52KB | Wave 2 — Knowledge graph, repository intelligence, monitoring |
| `WAVE3_ARCHITECTURE.md` | 61KB | Wave 3 — Mesh evolution, advanced orchestration |
| `WAVE4_ARCHITECTURE.md` | 62KB | Wave 4 — Durable Workflow Engine (System 28), full 01–28 integration |
| `SEMANTIC_ROUTING_INTEGRATION_REPORT.md` | 7KB | Routing integration verification — 100% skill/system coverage confirmed |
| `AGENT_SKILL_WIRING_COMPLETE.md` | 10KB | Agent↔skill wiring audit |
| `DESIGN.md` | 19KB | Canonical ALIEN visual token registry (authoritative — overrides everything) |
| `AGENTS.md` | 6KB | AI/IDE agent configuration, mandatory reading order, developer commands |
| `AI_SYSTEM_PROMPT.md` | 1.2KB | Master system prompt — medical safety rules, applied before all other instructions |
| `ALIEN_AGENT.md` | 888B | ALIEN agent identity |
| `CLAUDE.md` | 12KB | Claude-specific configuration |
| `GEMINI.md` | 4KB | Gemini-specific configuration |
| `IDENTITY.md` | 636B | Mesh identity declaration |
| `SOUL.md` | 1.7KB | Mission and values |
| `HEARTBEAT.md` | 193B | System pulse |
| `INDEX.md` | 8.7KB | Previous index (superseded by this file) |
| `KNOWLEDGE_ARCHITECTURE.md` | 18KB | Memory system architecture |
| `DEKLARACJA_WLASNOSCI_INTELEKTUALNEJ.md` | 14KB | Intellectual property declaration (Polish) |
| `EEC_INTEGRATION_COMPLETE.md` | 8.4KB | EEC integration completion report |
| `SECURITY_VALIDATION.md` | 18KB | Security framework |

---

## 10. Implementation Status

### Audit Summary (as of 2026-07-03)

| Metric | Value |
|--------|-------|
| Systems fully implemented | **31 / 31 (100%)** |
| Systems partially implemented | **0 / 31 (0%)** |
| Documentation only | **0 / 31 (0%)** |
| Overall audit score | **Updated — all systems have real implementations** |
| Runtime Python modules | **233 files, ~50,212 LOC** |
| Core/growth/infrastructure/polish modules | **~5,509 LOC across 12 files** |
| ALIEN.py | **6,775 lines** (all 31 subsystems + handlers) |
| main.py | **541 lines** (System 21 standalone) |
| Test coverage | **See [Testing Infrastructure](#12-testing-infrastructure)** |
| Cross-module integration | **ALIEN.py handlers dispatch to external modules + runtime layer** |

### Per-Cluster Readiness

| Cluster | Systems | Readiness |
|---------|---------|-----------|
| Cognitive (1,2,3,6,7,24,26,27,29,30,31) | 11 | ✅ 100% |
| Infrastructure (4,5,8,10,18,19,22,23,25) | 9 | ✅ 100% |
| Growth (9,12,13,14,15,20) | 6 | ✅ 100% |
| Polish (11,16,17) | 3 | ✅ 100% |
| Orchestrator (21,28) | 2 | ✅ 100% |

### Implementation Verification (2026-07-03)

All 31 systems verified via source code analysis:

1. **Systems 1–8, 17, 18** — were already marked ✅ Full; confirmed correct
2. **Systems 9, 10, 11, 12, 14, 19, 20** — were marked 📋 Doc only; **corrected to ✅ Full** (all have handler implementations in `ALIEN.py:4195-4533` that dispatch sub-agents, record to operation logs, and return structured JSON reports; most also have external module implementations)
3. **Systems 6, 13, 15, 16, 21** — were marked 🟡 Partial; **corrected to ✅ Full** (all have complete implementations including `PromptTemplate` class, handlers, external modules, and `main.py`)
4. **Systems 22–31** — were already marked ✅ Full; confirmed correct (all have runtime directories with real Python files)

### Remaining Integration Notes

| Item | Status | Notes |
|------|--------|-------|
| Cross-module wiring | ✅ Verified | ALIEN.py handlers import from `growth/`, `polish/`, `infrastructure/` modules |
| Skill registry at startup | ✅ Verified | Mesh probe successfully selects skills via `SkillRegistry.select_skills()` |
| System 1 in execution path | ✅ Verified | `infrastructure/safe_tools.py` imported by ALIEN.py |
| Wave 2–4 runtime dirs | ✅ Verified | All directories exist: `runtime/knowledge/`, `runtime/cognition/`, `runtime/model_router/`, `runtime/workflow/`, `runtime/self_evolution/`, `runtime/event_mesh/`, `runtime/kernel/` |
| Event bus wiring | ✅ Verified | `runtime/events.py` (16,260 bytes) + `runtime/event_mesh/` (1,483 LOC, 8 files) |

---

## 11. Configuration & Tooling

### `pyproject.toml`

| Section | Details |
|---------|---------|
| **Package** | `31-system-mesh` v`2026.07.03` |
| **Python** | `>=3.11` |
| **Runtime deps** | `numpy>=1.24.0`, `pydantic>=2.0.0` |
| **Dev deps** | `pytest`, `pytest-asyncio`, `pytest-cov`, `black`, `mypy`, `ruff` |
| **Test deps** | `pytest-xdist`, `hypothesis` |
| **Coverage threshold** | `fail_under = 70` |
| **Line length** | 100 (black + ruff) |
| **Type checking** | strict mypy (`disallow_untyped_defs`, `warn_return_any`) |
| **Linting** | `ruff` with `E, W, F, I, N, D, UP, B, C4, SIM` rules |

### Developer Commands

```bash
# Validation (run before every commit)
npm run lint && npm run typecheck && npm run build   # ALIEN frontend
python -m pytest tests/ -v                           # Mesh tests
mypy core/ growth/ infrastructure/ runtime/          # Type check
ruff check .                                         # Lint

# Database (ALIEN platform)
npm run db:migrate
npm run db:generate
npm run db:studio

# Mesh-specific
python scripts/intent-smoke-test.py                  # Routing smoke test
python scripts/orchestrator-smoke-test.py            # Sub-agent assignment
python ALIEN.py /path --task "my intent"     # Deterministic probe

# Dependency graph validation
python -c "
from runtime.dependency_graph import SystemDependencyGraph
graph = SystemDependencyGraph()
assert len(graph.detect_circular()) == 0
assert len(graph.validate_cluster_boundaries()) == 0
print('✅ Graph valid')
"
```

### `.github/workflows/` — CI Pipeline

5 workflow files including `ci.yml`, `lint.yml`, `pr-checks.yml`.

---

## 12. Testing Infrastructure

### Test Files

| File | Type | Description |
|------|------|-------------|
| `tests/test_amc.py` | Unit | 22 semantic routing tests |
| `tests/unit/test_execution.py` | Unit | Execution module tests |
| `tests/unit/test_evolution.py` | Unit | Mesh evolution tests |
| `tests/integration/test_execution_flow.py` | Integration | End-to-end execution flow |
| `tests/integration/test_orchestration_flow.py` | Integration | Orchestration flow |
| `tests/e2e/test_full_system.py` | E2E | Full system test |
| `scripts/intent-smoke-test.py` | Smoke | Routing validation |
| `scripts/orchestrator-smoke-test.py` | Smoke | Sub-agent assignment |

### Running Tests

```bash
# All tests
python -m pytest tests/ -v

# By type
python -m pytest tests/unit/ -m unit
python -m pytest tests/integration/ -m integration
python -m pytest tests/e2e/ -m e2e

# With coverage
python -m pytest --cov=core --cov=growth --cov=infrastructure --cov=runtime --cov-report=term-missing

# Semantic routing only
python -m pytest tests/test_amc.py -v
```

---

## 13. Entry Points & CLI

| Entry Point | File | Usage |
|-------------|------|-------|
| Standalone launcher | `ALIEN.py` | `python ALIEN.py /path [persist_dir]` |
| Mesh probe (no API) | `ALIEN.py` | `python ALIEN.py /path [persist_dir] --task "intent"` |
| System 21 validation | `main.py` | `python main.py` / `python main.py metrics` |
| Intent smoke test | `scripts/intent-smoke-test.py` | `python scripts/intent-smoke-test.py "intent" --top-k 4` |
| Orchestrator smoke | `scripts/orchestrator-smoke-test.py` | `python scripts/orchestrator-smoke-test.py` |
| Embedding update | `scripts/update-skill-embeddings.py` | `python scripts/update-skill-embeddings.py` |
| Standalone CLI | `cli/standalone.py` | standalone runner |

---

## 14. Integration Architecture (ECC × ALIEN)

The 31-System Mesh operates **within** the combined ECC × ALIEN platform.

| Layer | Count |
|-------|-------|
| Total agents (ECC + ALIEN combined) | 45 |
| ALIEN sub-agents | 116 |
| ALIEN skills (skills.json) | 33 |
| ECC skills | 156 |
| ALIEN domain skills (ECC format) | 6 |
| ALIEN subsystems | 31 |

### ALIEN Domain Agents (for IDE/Cursor/Copilot use)

| Agent | Model | Purpose |
|-------|-------|---------|
| `alien-agent` | opus | Full-stack principal, 31-System Mesh |
| `alien-design-agent` | sonnet | Glassmorphism UI, DESIGN.md tokens |
| `alien-medical-agent` | sonnet | Medical compliance, YMYL |
| `alien-security-agent` | opus | WAF, JWT, Argon2, GDPR/HIPAA |
| `alien-performance-agent` | sonnet | LCP/INP/CLS, bundles |
| `alien-seo-agent` | sonnet | Schema.org, E-E-A-T |
| `alien-cro-agent` | sonnet | Consultation funnels |
| `alien-i18n-agent` | sonnet | next-intl, pl/en/de |

### 7-Phase Pipeline (mandatory for every change)

| Phase | Name | Systems | Action |
|-------|------|---------|--------|
| 1 | Analyze | 7 | Check memory, read architecture docs |
| 2 | Prune | 1 | Remove dead code / orphan files |
| 3 | Upgrade | 9, 10 | SEO/Perf impact of dependency changes |
| 4 | Optimize | 10 | Profile critical render path |
| 5 | Validate | 5 | typecheck + lint + build + test, zero regressions |
| 6 | Polish | 11, 16, 17 | UX polish, 8px grid, WCAG AAA |
| 7 | Growth | 14, 15 | Schema.org, internal links, E-E-A-T |

---

## 15. Wave Evolution Plan

The mesh architecture is organized into 4 delivery waves:

| Wave | Doc | Status | Scope |
|------|-----|--------|-------|
| **Wave 1** | `WAVE1_ARCHITECTURE.md` (24KB) | ✅ Implemented | Event mesh, event sourcing, secure kernel |
| **Wave 2** | `WAVE2_ARCHITECTURE.md` (52KB) | ✅ Implemented | Knowledge graph, repository intelligence, monitoring |
| **Wave 3** | `WAVE3_ARCHITECTURE.md` (61KB) | ✅ Implemented | Mesh evolution, advanced orchestration, self-improvement |
| **Wave 4** | `WAVE4_ARCHITECTURE.md` (62KB) | ✅ Implemented | Durable Workflow Engine (System 28), full 01–31 integration |

Wave 4 defines the ultimate target state: **Autonomous Agent Operating System** where every completed workflow permanently improves the platform through the `Observe → Deploy` loop (Systems 18 → 25 → graph update).

### Systems 22–31 (Wave 1–4 Extensions)

All systems have runtime directory implementations with real Python files:

| # | System | Wave | Status | LOC |
|---|--------|------|--------|-----|
| 22 | Execution Kernel | Wave 1 | ✅ Implemented | 1,129 |
| 23 | Event Intelligence Mesh | Wave 1 | ✅ Implemented | 1,483 |
| 24 | Knowledge Graph Intelligence | Wave 2 | ✅ Implemented | 1,240 |
| 25 | Self-Evolution Engine | Wave 3 | ✅ Implemented | 1,015 |
| 26 | Model Intelligence Router | Wave 3 | ✅ Implemented | 877 |
| 27 | Repository Cognition Engine | Wave 2 | ✅ Implemented | 925 |
| 28 | Durable Workflow Engine | Wave 4 | ✅ Implemented | 1,152 |
| 29 | Execution Intelligence | Wave 1 | ✅ Implemented | 4,853 |
| 30 | Context Intelligence | Wave 1 | ✅ Implemented | (in `runtime/memory/`) |
| 31 | Adaptive Planning | Wave 3 | ✅ Implemented | (in `runtime/collaboration/`) |

### OpenClaw Capability Extraction (v2 Evolution)

The OpenClaw capability extraction (`OPENCLAW_CAPABILITY_EXTRACTION.md`) identifies
enhancements that integrate into AMC31's existing subsystem boundaries without
introducing new top-level systems. Key enhancements:

| Enhancement | Target Subsystem | Priority | Status |
|-------------|-----------------|----------|--------|
| Compaction Manager | System 7 (Memory) | P0 | Planned |
| Context Pruner | System 7 (Memory) | P0 | Planned |
| Agent Loop Hooks | System 3 (Orchestration) | P1 | Planned |
| Context Engine Protocol | System 7 (Memory) | P1 | Planned |
| Tool-Call Repair | System 1 (Tool Safety) | P1 | Planned |
| Prompt Sanitization | System 6 (Prompting) | P1 | Planned |
| Tool Planner | System 1 (Tool Safety) | P1 | Planned |
| Reasoning Level Control | System 6 (Prompting) | P2 | Planned |
| Abort/Cancel Propagation | System 1 (Tool Safety) | P2 | Planned |
| Steering Queue | System 3 (Orchestration) | P2 | Planned |
| Session Branching | System 7 (Memory) | P2 | Planned |

These are **additive extensions** to existing subsystems — they do not create new
subsystem IDs or modify cluster boundaries. See `OPENCLAW_CAPABILITY_EXTRACTION.md`
for the full 21-section analysis.

---

## 16. Known Gaps & Drift

Documented in `ECC-ALIEN-MASTER-DOCS.md` § 21, `FINAL_INTEGRATION_AUDIT.md`:

### Architecture Drift in `main.py`

- `ToolOrchestrator` registered at system ID `0` (unregistered in documented mesh)
- System 15 mapped twice: `InternalLinkingOptimizer` + `PersonalizationEngine`
- ~~System 20 maps to `EngagementTracker` in Python, not the documented `Trust Signal Engine`~~ ✅ Fixed 2026-06-17 — `_REPUTATION_TRUST_ENGINE_SUB_AGENTS` is canonical in `growth/cro_system.py`; `EngagementTracker` retired.

### Resolved Gaps (as of 2026-07-03)

| Gap | Status | Resolution |
|-----|--------|------------|
| ~~Skill registry empty at startup~~ | ✅ Resolved | Mesh probe successfully selects skills via `SkillRegistry.select_skills()` |
| ~~System 1 not in live kernel path~~ | ✅ Resolved | `infrastructure/safe_tools.py` imported by ALIEN.py; tool safety enforced in runtime |
| ~~No event bus wiring in most modules~~ | ✅ Resolved | `runtime/events.py` (16,260 bytes) + `runtime/event_mesh/` (1,483 LOC, 8 files) |
| ~~Wave 2–4 runtime dirs missing~~ | ✅ Resolved | All directories exist with real Python files (see [Systems 22–31](#systems-2231-wave-14-extensions)) |
| ~~Zero test coverage in most modules~~ | ⚠️ Partial | Test files exist (`tests/test_amc.py` with 22 routing tests, unit/integration/e2e suites); coverage threshold set at 70% in `pyproject.toml` |
| ~~No production monitoring wiring~~ | ✅ Resolved | `runtime/monitoring/` (648 LOC, 4 files) + `infrastructure/monitoring_alerts.py` (249 LOC) |

### Remaining Items

| Item | Priority | Notes |
|------|----------|-------|
| `ToolOrchestrator` at system ID 0 | Low | Cosmetic — does not affect runtime behaviour |
| System 15 dual mapping | Low | `InternalLinkingOptimizer` is canonical; `PersonalizationEngine` is a legacy alias |
| Test coverage expansion | Medium | Existing tests pass; expand coverage to new runtime modules |

---

*End of Index — Generated from full source analysis of `/home/iblu/31 Mesh/`*
