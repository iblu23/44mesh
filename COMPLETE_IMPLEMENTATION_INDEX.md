# 31-System Mesh — Complete Implementation Index

> **Generated:** 2026-06-16  
> **Scope:** Every implementation file connected to the ALIEN Mesh system  
> **Purpose:** Single-source reference for all subsystem implementations, APIs, data models, and file locations

---

## Table of Contents

1. [System Overview](#1-system-overview)
2. [Runtime Core (`runtime/`)](#2-runtime-core)
3. [Execution Engine (`runtime/execution/`)](#3-execution-engine)
4. [Agent Platform (`runtime/agents/`)](#4-agent-platform)
5. [Orchestration Layer (`runtime/orchestration/`)](#5-orchestration-layer)
6. [Event Mesh (`runtime/event_mesh/`)](#6-event-mesh)
7. [Validation Pipeline (`runtime/validation/`)](#7-validation-pipeline)
8. [Memory System (`runtime/memory/`)](#8-memory-system)
9. [SEO & Growth (`runtime/seo/`, `runtime/cro/`, `growth/`)](#9-seo--growth)
10. [Performance & CWV (`runtime/performance/`)](#10-performance--cwv)
11. [UX & Microinteractions (`runtime/ux/`)](#11-ux--microinteractions)
12. [Structured Data (`runtime/structured_data/`)](#12-structured-data)
13. [Deployment Intelligence (`runtime/deployment/`)](#13-deployment-intelligence)
14. [Repository Intelligence (`runtime/repository/`)](#14-repository-intelligence)
15. [Evolution & Self-Improvement (`runtime/evolution/`)](#15-evolution--self-improvement)
16. [Kernel & Supervision (`runtime/kernel/`)](#16-kernel--supervision)
17. [Monitoring & Health (`runtime/monitoring/`, `runtime/health/`)](#17-monitoring--health)
18. [Infrastructure Layer (`infrastructure/`)](#18-infrastructure-layer)
19. [Core Utilities (`core/`)](#19-core-utilities)
20. [Polish Cluster (`polish/`)](#20-polish-cluster)
21. [Growth Cluster (`growth/`)](#21-growth-cluster)
22. [Skills & Routing (`skills/`)](#22-skills--routing)
23. [Master Launcher (`ALIEN.py`)](#23-master-launcher)
24. [Final Polish Orchestrator (`main.py`)](#24-final-polish-orchestrator)
25. [CLI & Scripts](#25-cli--scripts)
26. [Tests](#26-tests)
27. [Configuration & Build](#27-configuration--build)
28. [IDE Rules & Adapters](#28-ide-rules--adapters)
29. [Documentation & IP](#29-documentation--ip)

---

## 1. System Overview

### Architecture

The 31-System Mesh is a **production-grade multi-agent orchestration platform** organised into 6 clusters with unidirectional dependency flow:

```
Cognitive (5 systems) → Infrastructure (6 systems) → Growth (6 systems) / Polish (3 systems) → Orchestrator (1 system) → Hermes Enhancement (6 systems)
```

### Cluster Topology

| Cluster | Systems | Responsibility |
|---------|---------|----------------|
| **Cognitive** | 1, 2, 3, 6, 7 | Tool security, skill registry, agent orchestration, prompt templating, memory |
| **Infrastructure** | 4, 5, 8, 10, 18, 19 | Logging, validation, security/compliance, CWV, analytics, deployment |
| **Growth** | 9, 12, 13, 14, 15, 20 | SEO, CRO, E-E-A-T, structured data, internal linking, trust signals |
| **Polish** | 11, 16, 17 | UX microinteractions, brand consistency, accessibility enforcement |
| **Orchestrator** | 21 | Final Polish Orchestrator — meta-layer completion gatekeeper |

### Key Metrics

| Parameter | Value |
|-----------|-------|
| Numbered subsystems | 21 |
| Registered sub-agents | 53+ core / 116 full |
| Total skills | 189 (33 ALIEN + 156 ECC) |
| Embedding dimensions | 32 (deterministic) |
| Semantic threshold | 0.11 cosine |
| Max concurrent tasks | 4 |
| Default timeout | 120s |

---

## 2. Runtime Core

**Path:** `runtime/`  
**Role:** Foundational contract layer — all subsystems conform to these interfaces.

| File | Size | Purpose |
|------|------|---------|
| `__init__.py` | 3.4 KB | Module exports, version `2026.06.16`, cluster topology |
| `interfaces.py` | 21.8 KB | Core protocols: `Subsystem`, `Result[T,E]`, `DomainEvent`, `EventBus`, `Cluster`, `SystemId`, `ExecutionContext`, `MemoryRecord`, `MemoryStore`, `TaskDefinition`, `TaskResult`, `ValidationRule`, `Validator`, `ServiceContainer`, `SubAgentOrchestrator` |
| `configuration.py` | 19.1 KB | `HierarchicalConfigProvider`, `EnvironmentConfigProvider`, `FileConfigProvider`, `ConfigurationValidator`, cluster-specific schemas |
| `dependency_graph.py` | 21.1 KB | `SystemDependencyGraph` — cycle detection, cluster boundary validation, Mermaid generation, `ServiceBoundary` definitions |
| `events.py` | 15.4 KB | `AsyncEventBus`, `ClusterIsolatedEventBus`, `EventValidator`, `SystemEventTypes`, event factory functions |
| `bootstrap.py` | 7.5 KB | System bootstrap/startup sequence |

### Core Interfaces

```python
class Subsystem(ABC):
    system_id: SystemId
    cluster: Cluster
    async def initialize(config) -> Result[None, Exception]
    async def execute(context, input_data) -> Result[Dict, Exception]
    async def shutdown() -> Result[None, Exception]

class Result(Generic[T, E]):       # Railway-oriented error handling
    .ok(value), .err(error), .unwrap(), .map(fn)

class DomainEvent:                 # All inter-system communication
    event_id, event_type, timestamp, source_system, source_cluster,
    correlation_id, payload, priority

class SystemId(int, Enum):         # 1–21 canonical IDs
class Cluster(str, Enum):          # cognitive, infrastructure, growth, polish, orchestrator
class EventPriority(Enum):         # CRITICAL(0)..BACKGROUND(4)
```

---

## 3. Execution Engine

**Path:** `runtime/execution/`  
**System:** 1 (Secure Tool Action Wrapping)  
**Role:** Multi-layer sandboxed execution with RBAC, resource limits, audit, and rollback.

| File | Size | Purpose |
|------|------|---------|
| `__init__.py` | 2.3 KB | Public API exports |
| `engine.py` | 21.0 KB | `ExecutionEngine` — main entry: `execute_file_edit()`, `execute_command()`, `execute_with_transaction()` |
| `sandbox.py` | 22.4 KB | `CompositeSandbox` — filesystem, network, process isolation; `FileSystemSandbox`, path traversal prevention |
| `permissions.py` | 14.3 KB | `PermissionChecker`, RBAC roles (guest/developer/senior_dev/admin/system), `ScopedPermission` |
| `resources.py` | 17.2 KB | `ResourceMonitor`, `ResourceLimits` (CPU, memory, disk, network, timeout), kill switch |
| `audit.py` | 24.2 KB | `AuditLogger` — structured tamper-evident chain logging with SHA-256 hash chain |
| `recovery.py` | 22.5 KB | `RecoveryManager` — checkpoints, rollback strategies (full/incremental/selective/compensating), `Transaction` |
| `memory_bridge.py` | 11.3 KB | Bridge between execution engine and persistent memory system |

### Security Layers

1. **Permissions** — RBAC check before execution
2. **Sandboxing** — Path traversal prevention, file type validation
3. **Resource Limits** — rlimits, timeout handlers
4. **Process Isolation** — Separate process, minimal env, no shell
5. **Network Isolation** — Disabled by default, host allowlist
6. **Audit** — Immutable logs with cryptographic chaining

---

## 4. Agent Platform

**Path:** `runtime/agents/`  
**Systems:** 2 (Skill Registry), 3 (Sub-Agent Orchestration)  
**Role:** Agent lifecycle, registration, specialisation, and sub-agent delegation.

| File | Size | Purpose |
|------|------|---------|
| `__init__.py` | 2.0 KB | Agent platform exports |
| `base.py` | 7.8 KB | `BaseAgent` abstract class — common lifecycle, hooks |
| `registry.py` | 9.1 KB | `AgentRegistry` — dynamic agent registration, capability matching |

### Core Agents (`runtime/agents/core/`)

| File | Size | Agent | Capability |
|------|------|-------|------------|
| `engineering.py` | 7.1 KB | EngineeringAgent | Code generation, refactoring, API design |
| `parallel.py` | 4.6 KB | ParallelAgent | Concurrent task execution coordinator |
| `performance.py` | 4.4 KB | PerformanceAgent | CWV optimization, bundle analysis |
| `planner.py` | 4.4 KB | PlannerAgent | Task decomposition, dependency planning |
| `rag.py` | 3.8 KB | RAGAgent | Retrieval-augmented generation with codebase context |
| `reviewer.py` | 4.9 KB | ReviewerAgent | Code review, quality assessment |

### Specialist Agents (`runtime/agents/specialists/`)

| File | Size | Agent | Domain |
|------|------|-------|--------|
| `design.py` | 4.0 KB | DesignAgent | Glassmorphism, DESIGN.md tokens, Tailwind |
| `figma.py` | 5.3 KB | FigmaAgent | Figma sync, design token normalization |
| `i18n.py` | 3.9 KB | I18nAgent | Multi-locale content (pl/en/de) |
| `medical.py` | 5.9 KB | MedicalAgent | YMYL E-E-A-T, patient-safe content, GDPR |
| `security.py` | 6.2 KB | SecurityAgent | WAF, JWT/Argon2/TOTP, RBAC, compliance |
| `writer.py` | 3.7 KB | WriterAgent | Content generation, medical-safe copy |

### Sub-Agents (`runtime/agents/subagents/`)

| File | Size | Sub-Agent | Role |
|------|------|-----------|------|
| `explore.py` | 3.9 KB | ExploreSubAgent | Codebase exploration, file discovery |
| `memory.py` | 3.8 KB | MemorySubAgent | Memory retrieval and storage |
| `monitor.py` | 3.9 KB | MonitorSubAgent | System health and performance monitoring |
| `researcher.py` | 4.6 KB | ResearcherSubAgent | External research, documentation lookup |

---

## 5. Orchestration Layer

**Path:** `runtime/orchestration/`  
**System:** 3 (Sub-Agent Orchestration Engine)  
**Role:** Task decomposition, agent routing, scheduling, aggregation, conflict resolution.

| File | Size | Purpose |
|------|------|---------|
| `__init__.py` | 2.7 KB | Orchestration exports |
| `router.py` | 17.3 KB | `AgentRouter` — intent scoring, capability matching, best-agent selection |
| `planner.py` | 17.9 KB | `TaskPlanner` — DAG construction, dependency analysis, subtask creation |
| `scheduler.py` | 21.3 KB | `TaskScheduler` — parallel execution, priority queues, timeout enforcement |
| `aggregator.py` | 14.3 KB | `ResultAggregator` — multi-agent output synthesis, merge strategies |
| `conflict.py` | 15.8 KB | `ConflictResolver` — divergent output handling, voting, preference policies |
| `contracts.py` | 10.6 KB | Orchestration data contracts (TaskSpec, AgentAssignment, ExecutionTrace) |
| `integration.py` | 15.7 KB | Integration with external systems and event bus |
| `skills.py` | 22.5 KB | `SkillMatcher` — dynamic skill discovery, embedding-based routing |

### Orchestration Pipeline

```
INPUT TASK → ROUTER (score agents) → PLANNER (build DAG) → SCHEDULER (execute) → AGGREGATOR (synthesize) → OUTPUT
```

---

## 6. Event Mesh

**Path:** `runtime/event_mesh/`  
**System:** 4 (Structured Operation Logging)  
**Role:** Decoupled inter-system communication with cluster isolation, replay, and observability.

| File | Size | Purpose |
|------|------|---------|
| `__init__.py` | 2.1 KB | Event mesh exports |
| `taxonomy.py` | 15.9 KB | Complete event type taxonomy — all canonical event types for 31 systems |
| `publisher.py` | 4.8 KB | `EventPublisher` — validated event emission |
| `subscription.py` | 5.7 KB | `SubscriptionManager` — event handler registration, pattern matching |
| `router.py` | 6.4 KB | `EventRouter` — cluster-aware event routing, boundary enforcement |
| `store.py` | 6.0 KB | `EventStore` — persistent event storage, query API |
| `replay.py` | 7.0 KB | `EventReplayer` — event replay for debugging, time-travel |
| `observability.py` | 5.6 KB | `EventObserver` — metrics, latency tracking, dead letter queue |

### Cross-Cluster Event Rules

```
Cognitive → Infrastructure → Growth/Polish → Orchestrator
```
Events violating direction are rejected with `PermissionError`.

---

## 7. Validation Pipeline

**Path:** `runtime/validation/`  
**System:** 5 (Validation Pipeline)  
**Role:** Formal quality gates, failure aggregation, risk assessment.

| File | Size | Purpose |
|------|------|---------|
| `__init__.py` | 2.5 KB | Validation exports |
| `pipeline.py` | 16.6 KB | `ValidationPipeline` — gate orchestration, pass/fail aggregation |
| `quality.py` | 14.5 KB | `QualityValidator` — code quality checks, complexity metrics |
| `compliance.py` | 19.7 KB | `ComplianceValidator` — GDPR/HIPAA checks, PII scanning |
| `security.py` | 16.9 KB | `SecurityValidator` — vulnerability checks, secret detection |
| `risk.py` | 14.4 KB | `RiskAssessor` — change risk scoring, impact estimation |
| `enforcement.py` | 14.4 KB | `EnforcementEngine` — blocking vs advisory violations |

---

## 8. Memory System

**Path:** `runtime/memory/`  
**System:** 7 (Persistent Memory & Context)  
**Role:** Scoped memory records, episodic recall, semantic search, graph-based context.

| File | Size | Purpose |
|------|------|---------|
| `__init__.py` | 2.0 KB | Memory system exports |
| `context.py` | 9.1 KB | `ContextManager` — scoped context packets, session management |
| `episodic.py` | 14.6 KB | `EpisodicMemory` — task-level memory records, recall by relevance |
| `graph.py` | 19.9 KB | `KnowledgeGraph` — entity-relationship memory, graph queries |
| `lifecycle.py` | 15.2 KB | `MemoryLifecycle` — retention policies, garbage collection, archival |
| `semantic.py` | 16.7 KB | `SemanticMemory` — embedding-based memory search, clustering |

### Additional Memory (`alien-memory/`)

| File | Purpose |
|------|---------|
| `manifest.json` | Memory system manifest and configuration |
| `README.md` | Memory system documentation |
| `CHANGELOG.md` | Memory system changelog |
| `__tests__/memory.test.ts` | Memory integration tests |
| `examples/` | Example memory records, privacy impact templates |

---

## 9. SEO & Growth

### Runtime SEO (`runtime/seo/`)

**System:** 9 (SEO Intelligence Engine)

| File | Size | Purpose |
|------|------|---------|
| `analyzer.py` | 24.9 KB | `SEOAnalyzer` — comprehensive on-page SEO scoring, SERP analysis |
| `content.py` | 14.2 KB | `ContentOptimizer` — entity enrichment, semantic gap detection |
| `keywords.py` | 9.2 KB | `KeywordStrategyEngine` — keyword clustering, intent mapping |
| `metadata.py` | 10.0 KB | `MetadataGenerator` — title/description generation, canonical URLs |

### Runtime CRO (`runtime/cro/`)

**System:** 12 (Conversion Rate Optimization)

| File | Size | Purpose |
|------|------|---------|
| `funnels.py` | 5.5 KB | `FunnelAnalyzer` — drop-off diagnosis, pathway simplification |
| `ctas.py` | 7.7 KB | `CTAOptimizer` — placement, priority, messaging |
| `forms.py` | 7.8 KB | `FormOptimizer` — field reduction, progressive disclosure |
| `ab_testing.py` | 7.8 KB | `ABTestDesigner` — hypothesis generation, experiment design |

### Growth Module (`growth/`)

**Systems:** 9, 12, 13, 14, 15, 20

| File | Size | Purpose |
|------|------|---------|
| `seo_engine.py` | 1281 lines | **System 9** (SEO Intelligence), **System 14** (Structured Data), **System 15** (Internal Linking) — full implementations |
| `cro_system.py` | 123 lines | **System 12** (CRO), **System 13** (E-E-A-T), **System 20** (Trust Signals) — descriptions, schemas, sub-agent definitions |

### Key APIs (growth/seo_engine.py)

- `detect_page_schemas(page_path, content)` → `StructuredDataResult`
- `build_faq_schema(qa_pairs)` → `GeneratedSchema`
- `build_breadcrumb_schema(items)` → `GeneratedSchema`
- `build_product_schema(name, description, ...)` → `GeneratedSchema`
- `build_medical_web_page_schema(name, description, ...)` → `GeneratedSchema`
- `build_local_business_schema(name, ...)` → `GeneratedSchema`
- `validate_schema(schema)` → `List[str]`
- `render_json_ld_script_tags(result)` → `str`
- `render_meta_tags(result)` → `str`
- `InternalLinkGraph` class — PageRank-inspired equity flow, orphan detection

---

## 10. Performance & CWV

**Path:** `runtime/performance/`  
**System:** 10 (Core Web Vitals Performance Optimizer)

### CWV Module (`runtime/performance/cwv/`)

| File | Size | Purpose |
|------|------|---------|
| `optimizer.py` | 11.2 KB | `CWVOptimizer` — orchestrates all CWV checks |
| `lcp.py` | 4.2 KB | `LCPAnalyzer` — Largest Contentful Paint optimization |
| `cls.py` | 6.0 KB | `CLSAnalyzer` — Cumulative Layout Shift detection |
| `ttfb.py` | 6.6 KB | `TTFBAnalyzer` — Time To First Byte optimization |

---

## 11. UX & Microinteractions

**Path:** `runtime/ux/`  
**System:** 11 (UX Polish & Microinteraction Engine)

| File | Size | Purpose |
|------|------|---------|
| `microinteractions.py` | 7.3 KB | `MicrointeractionEngine` — CTA rhythm, interaction quality |
| `transitions.py` | 5.0 KB | `TransitionValidator` — duration-200, ease-in-out enforcement |
| `loading.py` | 4.2 KB | `LoadingStateManager` — skeleton screens, thinking overlays |
| `feedback.py` | 3.3 KB | `FeedbackEngine` — user feedback micro-animations |

---

## 12. Structured Data

**Path:** `runtime/structured_data/`  
**System:** 14 (Structured Data & Rich Snippet Engine)

| File | Size | Purpose |
|------|------|---------|
| `generator.py` | 6.4 KB | `SchemaGenerator` — JSON-LD auto-generation |
| `types.py` | 3.8 KB | Schema type definitions (FAQPage, Product, etc.) |
| `validator.py` | 9.9 KB | `SchemaValidator` — Google Rich Results compliance |

---

## 13. Deployment Intelligence

**Path:** `runtime/deployment/`  
**System:** 19 (Deployment & Release Intelligence)

| File | Size | Purpose |
|------|------|---------|
| `canary.py` | 6.3 KB | `CanaryDeployment` — progressive rollout controls |
| `release.py` | 6.4 KB | `ReleaseManager` — release coordination, feature flags |
| `rollback.py` | 7.3 KB | `RollbackManager` — automated rollback criteria |
| `verification.py` | 8.3 KB | `DeploymentVerifier` — post-deploy health checks |

---

## 14. Repository Intelligence

**Path:** `runtime/repository/`  
**System:** Cross-cutting intelligence layer

| File | Size | Purpose |
|------|------|---------|
| `analyzer.py` | 15.9 KB | `RepositoryAnalyzer` — codebase structure analysis |
| `ast_parser.py` | 13.1 KB | `ASTParser` — language-aware code parsing |
| `impact.py` | 15.4 KB | `ImpactAnalyzer` — change-impact assessment |
| `indexer.py` | 9.1 KB | `RepositoryIndexer` — file indexing for fast search |
| `mapper.py` | 12.3 KB | `DependencyMapper` — import/export graph construction |
| `memory_sync.py` | 12.4 KB | `MemorySync` — sync repository state to memory system |
| `refactor.py` | 15.6 KB | `RefactorEngine` — automated refactoring suggestions |

---

## 15. Evolution & Self-Improvement

**Path:** `runtime/evolution/`  
**Role:** Self-optimisation, benchmarking, skill evolution.

| File | Size | Purpose |
|------|------|---------|
| `analytics.py` | 15.8 KB | `EvolutionAnalytics` — performance trend analysis |
| `benchmarks.py` | 16.8 KB | `BenchmarkRunner` — standardised capability benchmarks |
| `optimization.py` | 20.2 KB | `OptimizationEngine` — self-tuning parameters |
| `skills.py` | 15.7 KB | `SkillEvolution` — skill performance tracking, promotion/demotion |

---

## 16. Kernel & Supervision

**Path:** `runtime/kernel/`  
**Role:** System supervisor, policy enforcement, resource quotas.

| File | Size | Purpose |
|------|------|---------|
| `kernel.py` | 14.7 KB | `MeshKernel` — core system supervisor, lifecycle management |
| `policy.py` | 6.3 KB | `PolicyEngine` — runtime policy enforcement |
| `quota.py` | 6.3 KB | `QuotaManager` — resource allocation per agent/task |
| `supervisor.py` | 4.4 KB | `Supervisor` — health watchdog, restart policies |
| `telemetry.py` | 5.3 KB | `TelemetryCollector` — system-wide metrics collection |

---

## 17. Monitoring & Health

### Monitoring (`runtime/monitoring/`)

| File | Size | Purpose |
|------|------|---------|
| `collector.py` | 6.5 KB | `MetricsCollector` — metric aggregation |
| `alerts.py` | 10.4 KB | `AlertManager` — threshold-based alerting |
| `exporter.py` | 3.8 KB | `MetricsExporter` — export to external systems |

### Health (`runtime/health/`)

| File | Size | Purpose |
|------|------|---------|
| `checker.py` | 4.9 KB | `HealthChecker` — periodic system health assessment |
| `checks.py` | 10.7 KB | Individual health check implementations |

### Logging (`runtime/logging/`)

| File | Size | Purpose |
|------|------|---------|
| `structured.py` | 4.9 KB | Structured JSON logging with correlation IDs |

### Cache (`runtime/cache/`)

| File | Size | Purpose |
|------|------|---------|
| `manager.py` | — | Cache lifecycle management |
| `strategies.py` | — | Cache eviction strategies |

---

## 18. Infrastructure Layer

**Path:** `infrastructure/`  
**Systems:** 1, 4, 8

| File | Size | Purpose |
|------|------|---------|
| `safe_tools.py` | 216 lines | **System 1** — `safe_file_edit()`, `safe_write_text()`, `safe_apply_patch()`, path traversal prevention, file type validation, backup creation |
| `compliance.py` | 291 lines | **System 8** — `ComplianceGuard`, PII redaction (email/phone/SSN/PESEL/DOB/IP), secret filtering, dangerous command blocking, network restrictions, GDPR/HIPAA tier policies |
| `vector_index.py` | 356 lines | Vector store management — `DeterministicEmbeddings`, incremental indexing, manifest-based deduplication, `build_vector_store()`, `query_vector_store()` |

### ComplianceGuard API

```python
guard = ComplianceGuard(tier="gdpr")
guard.scrub_output(text)           # PII + secret removal
guard.check_command(cmd)           # Blocks dangerous commands
guard.check_output_for_secrets(text)  # Blocks secret exfiltration
guard.health()                     # Status report
```

### Compliance Tiers

| Tier | Vectorstore | Network | PII Patterns |
|------|-------------|---------|--------------|
| Standard | Yes | npm/git allowed | Base (email, phone, SSN, etc.) |
| GDPR | No | Restricted | Base + address, session IDs |
| HIPAA | No | Minimal | Base + clinical codes, PHI |

---

## 19. Core Utilities

**Path:** `core/`  
**Role:** Shared utilities across all subsystems.

| File | Size | Purpose |
|------|------|---------|
| `__init__.py` | 2 bytes | Package marker |
| `utils.py` | 159 lines | Correlation ID management, logging with `_CorrelationFilter`, `stable_text_embedding()` (128-dim deterministic), `_sanitize_params()`, `SubAgentAssignmentRecord` |
| `design_token_registry.py` | 53 lines | `load_design_token_registry()` — parses `DESIGN.md` for canonical ALIEN tokens (colours, typography, gradients, animations, layout) |
| `engine_outputs.py` | 105 lines | `validate_engine_output()` — schema-by-example validation, `EngineOutputValidationError` |

### Constants

- `_SKILL_EMBEDDING_DIMENSIONS = 128`
- `_SEMANTIC_MIN_SCORE = 0.11`
- `_MAX_SKILL_RESULTS = 6`
- `_KEYWORD_BOOST_WEIGHT = 0.3`

---

## 20. Polish Cluster

**Path:** `polish/`  
**Systems:** 11, 16, 17

### `brand_consistency.py` (1194 lines)

**Systems 11 + 16** — Visual & Brand Consistency Engine + UX Polish

**Capabilities:**
- 4px/8px spacing grid compliance scanning
- Semantic colour-token usage validation
- WCAG AA/AAA contrast ratio computation
- Typography scale adherence (rem-based)
- GlassPanel layer-model integrity (L0–L5)
- Microinteraction presence detection
- Icon library consistency (single library enforcement)
- Border-radius token compliance
- Hard-coded hex colour detection with nearest-token suggestion
- Auto-correction preset generation

**Key APIs:**
- `enforce_spacing_scale(code_delta)` → `(bool, List[SpacingViolation])`
- `verify_brand_consistency(root)` → `BrandVerificationResult`
- `compute_contrast_ratio(hex_fg, hex_bg)` → `float`
- `check_contrast_compliance(fg, bg, level, large_text)` → `(bool, ratio)`

**Design Token Library (ALIEN_BRAND_COLOURS):**
- `brand-plum-deep: #775262`
- `brand-plum-dark: #5B3B4A`
- `surface-warm-1: #FFFDFA`
- `brand-champagne: #CEA378`
- `text-primary: #2E192B`
- `glass-white-10: rgba(255,255,255,0.1)`
- (+ 9 more tokens)

### `accessibility.py` (275 lines)

**System 17** — Accessibility Enforcement (WCAG AAA)

**Checks:**
- Interactive element aria-* presence
- Image alt-text validation
- Keyboard navigation support (tabIndex, onKeyDown)
- Focus indicator detection
- prefers-reduced-motion respect

**Key API:**
- `verify_wcag_aaa(root, extensions)` → `AccessibilityVerificationResult`

---

## 21. Growth Cluster

**Path:** `growth/`  
**Systems:** 9, 12, 13, 14, 15, 20

### `seo_engine.py` (1281 lines)

Implements three full subsystems:

**System 9 — SEO Intelligence Engine**
- Keyword clustering by search intent
- Programmatic SEO page generation
- SERP feature targeting
- Sub-agents: KeywordStrategist, ContentOptimizer, TechnicalSEOAuditor, BacklinkAnalyst

**System 14 — Structured Data & Rich Snippet Engine**
- JSON-LD generation (FAQPage, BreadcrumbList, Product, Review, MedicalWebPage, LocalBusiness, HowTo, Article, VideoObject)
- OpenGraph + Twitter Card meta generation
- Google Rich Results compliance validation
- Speakable property injection for voice search
- Sub-agents: StructuredDataGenerator, SchemaValidator, OpenGraphBuilder, EntityExtractor

**System 15 — Internal Linking Graph Optimizer**
- PageRank-inspired link equity flow calculation
- Topic cluster model (pillar + spoke identification)
- Orphaned page detection
- Hub-and-spoke architecture reporting
- Sub-agents: TopicClusterModeler, LinkEquityCalculator, AnchorTextGenerator, OrphanPageDetector

### `cro_system.py` (123 lines)

**System 12 — CRO:** Funnel diagnosis, CTA optimization, copy experiments
- Sub-agents: BehaviorAnalyst, CopyOptimizer, FunnelArchitect, ConversionTester

**System 13 — E-E-A-T:** Author credibility, topical authority, content depth
- Sub-agents: ExpertiseValidator, ExperienceAuditor, AuthorityMapper, TrustworthinessChecker

**System 20 — Trust Signals:** Composite of CRO + E-E-A-T sub-agents

---

## 22. Skills & Routing

**Path:** `skills/`  
**System:** 2 (Dynamic Skill Registry)

| File | Size | Purpose |
|------|------|---------|
| `skills.json` | — | All 189 skill definitions with embeddings |
| `skill-to-system-map.json` | 1341 lines | Skill → System routing map with dependencies, composition rules, intent hints |
| `allowed_commands.json` | — | Safe terminal command allowlist |
| `system-selector.js` | — | Runtime system selector logic |
| `validate-skill-system-map.mjs` | — | Schema validation for skill-system map |

### Routing Schema

Each skill maps to:
- **requiredSystems** — must be active
- **optionalSystems** — enhance output if available
- **composedSystems** — systems that collaborate
- **dependencies** — other skills needed first
- **intentHints** — keyword triggers for selection

### Skill Categories (28 registered skills)

| Skill | Primary System |
|-------|---------------|
| `file_editing` | System 1 |
| `terminal_execution` | System 1 |
| `code_analysis` | System 6 |
| `task_management` | System 3 |
| `seo_optimization` | System 9 |
| `performance_optimization` | System 10 |
| `ux_polish` | System 11 |
| `cro_system` | System 12 |
| `eeat_engine` | System 13 |
| `structured_data_engine` | System 14 |
| `internal_linking_optimizer` | System 15 |
| `brand_consistency_engine` | System 16 |
| `accessibility_enforcement` | System 17 |
| `analytics_feedback_intelligence` | System 18 |
| `deployment_release_intelligence` | System 19 |
| `reputation_trust_signal` | System 20 |
| `final_polish_orchestration` | System 21 |
| `alien_design` | System 16 |
| `alien_engineering` | System 5 |
| `alien_medical` | System 8 |
| `alien_performance` | System 10 |
| `alien_security` | System 8 |
| `antigravity_orchestrator` | System 3 |
| `safety_validator` | System 8 |
| `security_audit` | System 8 |
| `database_management` | System 5 |
| `i18n_management` | System 13 |
| `ui_figma_pipeline` | System 16 |

---

## 23. Master Launcher

**Path:** `ALIEN.py`  
**Size:** 224.6 KB  
**Role:** Monolithic launcher containing all 31 subsystems implemented inline.

This is the original "Global Brain" implementation — a single-file orchestrator that:
- Implements all 31 subsystem logic
- Contains 53+ sub-agent definitions
- Manages skill routing via deterministic embeddings
- Provides the `get_metrics_report()` and `print_metrics_summary()` observability APIs
- Handles task persistence and history

The modular `runtime/` layer is the refactored successor architecture.

---

## 24. Final Polish Orchestrator

**Path:** `main.py`  
**Size:** 541 lines  
**System:** 21 (Final Polish Orchestrator)  
**Role:** Completion gatekeeper — certifies tasks as production-ready.

### API

```python
orchestrator = FinalPolishOrchestrator(workspace_root="/path")
ok, diagnostic = orchestrator.validate_completion(
    task_type=TaskType.UI_COMPONENT,
    code_delta=source_code,
    system_artifacts=artifacts_dict,
)
```

### Validation Stages

1. **Growth Cluster verification** (Systems 14–20) — all must have passing artifacts
2. **Polish Cluster verification** (Systems 16–21) — all must have passing artifacts
3. **Task-type-specific enforcement:**
   - `UI_COMPONENT` → mandatory 8px grid spacing check
   - `API_ROUTE` → (planned: OpenAPI schema check)
   - Others → pass by default

### Task Types

`UI_COMPONENT`, `API_ROUTE`, `DATABASE`, `CONTENT`, `SECURITY`, `PERFORMANCE`, `INFRASTRUCTURE`, `GENERAL`

---

## 25. CLI & Scripts

### CLI (`cli/standalone.py`)

```bash
python ALIEN.py /workspace --task "Implement feature X"
python ALIEN.py /workspace --task-file task.md
echo "Fix bug" | python ALIEN.py /workspace --stdin
python ALIEN.py /workspace --compliance-class gdpr
```

### Scripts (`scripts/`)

| File | Purpose |
|------|---------|
| `bootstrap-standalone-runtime.py` | Creates venv, installs dependencies (modern/legacy profiles) |
| `intent-smoke-test.py` | Smoke test for intent routing |
| `orchestrator-smoke-test.py` | Smoke test for orchestration pipeline |
| `update-skill-embeddings.py` | Recomputes deterministic embeddings for all skills |

---

## 26. Tests

**Path:** `tests/`

| Directory | Files | Coverage |
|-----------|-------|----------|
| `tests/unit/` | `test_evolution.py`, `test_execution.py`, + 6 more | Individual module tests |
| `tests/integration/` | `test_execution_flow.py`, `test_orchestration_flow.py` | Cross-module flows |
| `tests/e2e/` | `test_execution_flow.py`, `test_full_system.py`, + 2 more | Full pipeline tests |
| `tests/` | `conftest.py`, `test_amc.py` | Shared fixtures, launcher tests |

### Test Configuration

- Framework: pytest + pytest-asyncio
- Coverage target: ≥ 70%
- Markers: `unit`, `integration`, `e2e`, `slow`, `security`

---

## 27. Configuration & Build

### `pyproject.toml`

- **Name:** `31-system-mesh`
- **Version:** `2026.06.16`
- **Python:** ≥ 3.11
- **Dependencies:** numpy ≥ 1.24.0, pydantic ≥ 2.0.0
- **Dev tools:** black, mypy, ruff, pytest, hypothesis
- **Line length:** 100
- **Type checking:** strict (disallow_untyped_defs, disallow_incomplete_defs)

### Configuration Hierarchy

```
Environment Variables (ALIEN_* prefix)  ← Highest
Local Config (config/runtime.json)
Schema-Defined Defaults               ← Lowest
```

### Key Environment Variables

| Variable | Cluster | Purpose |
|----------|---------|---------|
| `SKILL_REGISTRY_PATH` | Cognitive | Path to skills.json |
| `MAX_CONCURRENT_TASKS` | Cognitive | Max parallel tasks (default: 4) |
| `DEFAULT_TASK_TIMEOUT_SECONDS` | Cognitive | Task timeout (default: 120) |
| `LOG_LEVEL` | Infrastructure | Logging level |
| `SEO_SCORE_THRESHOLD` | Growth | Minimum SEO score |
| `SEMANTIC_MIN_SCORE` | Growth | Cosine similarity threshold |
| `WCAG_TARGET_LEVEL` | Polish | AAA target |
| `PII_REDACTION_ENABLED` | Security | Enable PII scrubbing |

---

## 28. IDE Rules & Adapters

### Rules (`rules/`)

| IDE | Path | Files |
|-----|------|-------|
| Cursor | `rules/cursor/` | 19 `.mdc` files |
| Devin/Windsurf | `rules/devin/` | 19 `.md` files |
| Kilocode | `rules/kilocode/` | 9 `.md` files (alien, architect, code, etc.) |
| Continue | `rules/continue/` | Continue IDE rules |

### AI Config (`ai-config/`)

| Path | Purpose |
|------|---------|
| `ai-config/agents/` | Agent contract docs (AGENTS.md, ALIEN_AGENT.md, CLAUDE.md) |
| `ai-config/docs/` | Architecture, skill-routing, roadmap, NEXT_STEPS, knowledge graph |
| `ai-config/github/` | GitHub Copilot instructions + skill adapters |
| `ai-config/ide/agents/skills/` | IDE skill definitions (alien-design, alien-engineering, alien-medical, etc.) |
| `ai-config/platform/alien-systems/` | Full specifications for all 31 systems |
| `ai-config/platform/alien-agents/` | Agent contracts and specialist definitions |

---

## 29. Documentation & IP

### Architecture Documents

| File | Size | Topic |
|------|------|-------|
| `ARCHITECTURE.md` | 21.5 KB | Foundational architecture, interfaces, dependency map |
| `EXECUTION_ARCHITECTURE.md` | 21.9 KB | Secure execution runtime, sandbox, RBAC |
| `ORCHESTRATION_ARCHITECTURE.md` | 19.4 KB | Agent orchestration, routing, scheduling |
| `KNOWLEDGE_ARCHITECTURE.md` | 18.3 KB | Knowledge management, memory architecture |
| `MESH_EVOLUTION.md` | 21.2 KB | System evolution strategy |
| `WAVE1_ARCHITECTURE.md` | 24.5 KB | Wave 1 implementation details |
| `WAVE2_ARCHITECTURE.md` | 52.3 KB | Wave 2 implementation details |
| `WAVE3_ARCHITECTURE.md` | 61.2 KB | Wave 3 implementation details |
| `WAVE4_ARCHITECTURE.md` | 61.6 KB | Wave 4 implementation details |
| `ECC-ALIEN-MASTER-DOCS.md` | 53.4 KB | Single-file context reduction layer |

### Audit & Validation

| File | Size | Topic |
|------|------|-------|
| `FINAL_INTEGRATION_AUDIT.md` | 37.5 KB | Integration completeness audit |
| `IMPLEMENTATION_AUDIT_REPORT.md` | 25.1 KB | Implementation quality audit |
| `SECURITY_VALIDATION.md` | 17.7 KB | Security posture validation |
| `IMPLEMENTATION_ROADMAP.md` | 18.7 KB | Delivery roadmap |
| `REPOSITORY_INTELLIGENCE.md` | 18.2 KB | Repository analysis report |

### Integration Reports

| File | Size | Topic |
|------|------|-------|
| `AGENT_SKILL_WIRING_COMPLETE.md` | 10.2 KB | Agent-skill wiring verification |
| `EEC_INTEGRATION_COMPLETE.md` | 8.4 KB | EEC integration report |
| `SEMANTIC_ROUTING_INTEGRATION_REPORT.md` | 7.1 KB | Semantic routing verification |

### Identity & Soul

| File | Purpose |
|------|---------|
| `IDENTITY.md` | System identity declaration |
| `SOUL.md` | System philosophy and design principles |
| `HEARTBEAT.md` | Liveness indicator |
| `DESIGN.md` | Canonical visual token registry (18.9 KB) |

### Intellectual Property

| Path | Purpose |
|------|---------|
| `patent-application/01-PODANIE.md` | Patent filing |
| `patent-application/02-OPIS-WYNALAZKU.md` | Full invention description |
| `patent-application/03-ZASTRZEZENIA-PATENTOWE.md` | Patent claims |
| `patent-application/04-SKROT-OPISU.md` | Description summary |
| `startup-report/DOKUMENT_REFERENCYJNY_21_SYSTEM_MESH.md` | Formal IP/Scientific specification |
| `startup-report/README_TECHNICAL_SPEC.md` | Technical specification |
| `DEKLARACJA_WLASNOSCI_INTELEKTUALNEJ.md` | Intellectual property declaration |

---

## 7-Phase Pipeline

The complete system processes tasks through this pipeline:

| Phase | Systems Invoked | Action |
|-------|----------------|--------|
| **ANALYZE** | 13, 17, 18 | E-E-A-T audit, accessibility scan, analytics |
| **PRUNE** | 13, 15, 20 | Content dedup, orphan links, trust gaps |
| **UPGRADE** | 19, 14, 20 | Deploy readiness, structured data, reputation |
| **OPTIMIZE** | 10, 12, 18 | CWV budgets, CRO funnels, feedback loops |
| **VALIDATE** | 5, 17, 16 | Quality gates, WCAG AAA, brand tokens |
| **POLISH** | 21 | Final Polish Orchestrator certification |
| **GROWTH** | 9, 12, 18, 14, 15, 20 | SEO, conversion, structured data, linking |

---

## Total File Inventory

| Category | Files | Total Size |
|----------|-------|------------|
| Runtime core | 5 | ~81 KB |
| Execution engine | 7 | ~133 KB |
| Agent platform | 16 | ~84 KB |
| Orchestration | 8 | ~137 KB |
| Event mesh | 7 | ~51 KB |
| Validation | 6 | ~96 KB |
| Memory | 5 | ~76 KB |
| SEO/CRO runtime | 8 | ~87 KB |
| Performance/CWV | 4 | ~28 KB |
| UX | 4 | ~20 KB |
| Structured data | 3 | ~20 KB |
| Deployment | 4 | ~28 KB |
| Repository | 7 | ~94 KB |
| Evolution | 4 | ~68 KB |
| Kernel | 5 | ~37 KB |
| Monitoring/Health | 5 | ~26 KB |
| Infrastructure | 3 | ~863 lines |
| Core utilities | 3 | ~317 lines |
| Polish | 2 | ~1469 lines |
| Growth | 2 | ~1404 lines |
| Skills/routing | 5 | ~1341+ lines |
| Master launcher | 1 | 224.6 KB |
| Orchestrator (main) | 1 | 541 lines |
| CLI/Scripts | 5 | ~228 lines + |
| Tests | 12+ | — |
| Documentation | 30+ | ~600+ KB |
| **TOTAL** | **~160+ implementation files** | **~1.5+ MB code** |

---

*End of Complete Implementation Index*
