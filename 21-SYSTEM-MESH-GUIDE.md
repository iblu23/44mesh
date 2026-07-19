# 31-System Mesh — Complete Guide

> **Version:** 2026.07.03  
> **Package:** `21-system-mesh`  
> **Status:** Production-Ready (31/31 systems fully implemented)  
> **Language:** Python 3.11+

---

## Table of Contents

1. [Executive Summary](#executive-summary)
2. [System Architecture](#system-architecture)
3. [The 31 Subsystems](#the-31-subsystems)
4. [Cluster Communication](#cluster-communication)
5. [Agent System](#agent-system)
6. [Skills & Routing](#skills--routing)
7. [7-Phase Pipeline](#7-phase-pipeline)
8. [Core Files Reference](#core-files-reference)
9. [Security & Compliance](#security--compliance)
10. [Design System](#design-system)
11. [API Quick Reference](#api-quick-reference)

---

## Executive Summary

The **31-System Mesh** is a production-grade, multi-agent intelligent operating system for the ALIEN luxury medical platform. It orchestrates AI-assisted software development within IDE environments through 31 specialized subsystems organized into 5 clusters.

### Key Metrics

| Metric | Value |
|--------|-------|
| Subsystems | 31 (in 5 clusters) |
| Sub-agents | 142 unique (143 registrations) |
| Skills | 359 (33 ALIEN + 326 ECC/other; 256D deterministic embeddings) |
| Total LOC | ~64,400 (runtime 50,212 + external modules 6,823 + ALIEN.py 6,775 + main.py 541) |
| Master Launcher | `ALIEN.py` (6,775 lines) |

---

## System Architecture

### Cluster Topology

```
COGNITIVE (1,2,3,6,7,24,26,27,29,30,31)
  ↓ Events
INFRASTRUCTURE (4,5,8,10,18,19,22,23,25)
  ↓ Events
  ├─→ GROWTH (9,12,13,14,15,20)
  └─→ POLISH (11,16,17)
        ↓ Events
        ORCHESTRATOR (21,28)
```

### Communication Rules

```python
ALLOWED_CROSS_CLUSTER = {
    Cluster.COGNITIVE: {Cluster.INFRASTRUCTURE},
    Cluster.INFRASTRUCTURE: {Cluster.GROWTH, Cluster.POLISH},
    Cluster.GROWTH: {Cluster.ORCHESTRATOR},
    Cluster.POLISH: {Cluster.ORCHESTRATOR},
    Cluster.ORCHESTRATOR: set(),
}
```

---

## The 31 Subsystems

### Cognitive Cluster — AI/ML Foundation

| ID | System | Module | Purpose |
|----|--------|--------|---------|
| 1 | Secure Tool Action Wrapping | `infrastructure/safe_tools.py` | Tool guardrails, hardened sandbox |
| 2 | Dynamic Skill Registry | `runtime/orchestration/skills.py` | Intent routing, skill ranking |
| 3 | Sub-Agent Orchestration | `runtime/orchestration/` | Agent assignment, parallel execution |
| 6 | Standardized Prompt Templating | `runtime/configuration.py` | CoT/ReACT templates |
| 7 | Persistent Memory & Context | `runtime/memory/` | Task history, vector store |
| 24 | Knowledge Graph Intelligence | `runtime/knowledge/` | Entity-relationship graph, reasoning |
| 26 | Model Intelligence Router | `runtime/model_router/` | Task classification, model selection |
| 27 | Repository Cognition Engine | `runtime/cognition/` | AST analysis, symbol indexing |
| 29 | Execution Intelligence | `runtime/execution/intelligence.py` | Tool-call planning, execution hooks |
| 30 | Context Intelligence | `runtime/memory/context.py` | Context compaction, session branching |
| 31 | Adaptive Planning | `runtime/orchestration/steering.py` | Steering queue, follow-up planning |

### Infrastructure Cluster — Observability & Security

| ID | System | Module | Purpose |
|----|--------|--------|---------|
| 4 | Structured Operation Logging | `runtime/execution/audit.py` | Dual logs, correlation IDs |
| 5 | Validation Pipeline | `runtime/validation/pipeline.py` | typecheck→lint→build→test |
| 8 | Security & Compliance | `infrastructure/compliance.py` | PII scrubbing, GDPR/HIPAA |
| 10 | Core Web Vitals | `infrastructure/performance.py`, `runtime/performance/cwv/` | LCP, CLS, INP optimization |
| 18 | Analytics Intelligence | `infrastructure/analytics_intel.py`, `runtime/evolution/analytics.py` | Heatmaps, session replay |
| 19 | Deployment Intelligence | `runtime/deployment/`, `infrastructure/monitoring_alerts.py` | Canary, rollback, flags |
| 22 | Runtime Kernel | `runtime/kernel/` | Sandboxed execution, RBAC, quotas |
| 23 | Event Intelligence Mesh | `runtime/event_mesh/` | Typed events, routing, replay |
| 25 | Self-Evolution Engine | `runtime/self_evolution/` | Agent ranking, routing optimization |

### Growth Cluster — SEO & Conversion

| ID | System | Module | Purpose |
|----|--------|--------|---------|
| 9 | SEO Intelligence Engine | `growth/seo_engine.py` | Keyword clustering, technical SEO |
| 12 | Conversion Rate Optimization | `growth/cro_system.py` | Consultation funnel, CTA |
| 13 | Content Quality & E-E-A-T | `growth/cro_system.py` | Medical-safe copy, authority |
| 14 | Structured Data Engine | `growth/seo_engine.py` | JSON-LD, Schema.org |
| 15 | Internal Linking Optimizer | `runtime/repository/`, `growth/seo_engine.py` | PageRank, orphan detection |
| 20 | Trust Signal Engine | `growth/cro_system.py` | Testimonials, review schema |

### Polish Cluster — Design & Accessibility

| ID | System | Module | Purpose |
|----|--------|--------|---------|
| 11 | UX Polish & Microinteraction | `runtime/ux/` | Hover/focus transitions |
| 16 | Brand Consistency | `polish/brand_consistency.py` | 8px grid, token enforcement |
| 17 | Accessibility Enforcement | `polish/accessibility.py` | WCAG AAA, contrast ≥7:1 |

### Orchestrator Cluster

| ID | System | Module | Purpose |
|----|--------|--------|---------|
| 21 | Final Polish Orchestrator | `main.py` | Completion certification |
| 28 | Durable Workflow Engine | `runtime/workflow/` | Checkpoint-based multi-step workflows |

---

## Cluster Communication

### Event System

```python
# Event Priority Levels
CRITICAL = 0   # Stop-the-world
HIGH = 1       # System integrity
NORMAL = 2     # Standard operations
LOW = 3        # Telemetry
BACKGROUND = 4 # Deferred

# Event Flow Example
User Request
  → System 2 (SkillRegistry)
    → System 3 (SubAgentOrchestrator)
      → System 1 (SafeToolRegistry)
        → EventBus.publish(tool.action.completed)
          → System 4 (Logging)
            → System 5 (Validation)
              → System 21 (FinalPolishOrchestrator)
                → EventBus.publish(completion.certified)
```

---

## Agent System

### Agent Categories (142 Unique Agents)

**Primary Platform Agents (17):**
`ALIEN`, `Explore`, `ContentWriter`, `EngineeringAgent`, `DesignAgent`, `MedicalAgent`, `SecurityAgent`, `PerformanceAgent`, `I18nAgent`, `UIFigmaAgent`, `AntigravityOrchestrator`, `PlannerAgent`, `ResearcherAgent`, `RAGKnowledgeAgent`, `ReviewerAgent`, `MemoryAgent`, `MonitorAgent`

**SEO Sub-Agents (16):**
`KeywordStrategist`, `ContentOptimizer`, `TechnicalSEOAuditor`, `BacklinkAnalyst`, `AnswerEngineOptimizer`, `EntityGraphArchitect`, `SchemaGraphEngineer`, `MultilingualSEOOrchestrator`, `YMYLComplianceAuditor`, `TopicalAuthorityArchitect`, `InternalLinkPlanner`, `SERPFeatureTargeter`, `LocalSEOManager`, `ContentDecayMonitor`, `CompetitorIntelligenceAgent`, `LogFileAnalyst`

**Performance Sub-Agents (12):**
`CriticalRenderPathAnalyzer`, `AssetCompressor`, `LazyLoadController`, `CacheStrategyManager`, `ResourceHintOrchestrator`, `FontStrategyTuner`, `ThirdPartyFacadeBroker`, `SpeculationRulesPlanner`, `LongTaskBudgeter`, `BFCacheEligibilityAuditor`, `RUMTelemetryCorrelator`, `ViewTransitionChoreographer`

**UX Polish Sub-Agents (20):**
`MicrointeractionOptimizer`, `VisualRhythmAuditor`, `CTAInteractionDesigner`, `AccessibilityPolisher`, `MotionChoreographer`, `HapticFeedbackDesigner`, `AuditoryDesignCurator`, `GestureVocabularyArchitect`, `CognitiveAccessibilityReviewer`, `VestibularSafetyAuditor`, `CopyToneCalibrator`, `EmptyLoadingErrorChoreographer`, `TrustSignalPlacementAnalyst`, `GlassMaterialHonestyReviewer`, `LocaleFeelCalibrator`, `FocusManagementEngineer`, `KeyboardShortcutArbiter`, `LoAFInteractionCorrelator`, `CalmModeOrchestrator`, `ModeratedUsabilitySynthesist`

**Internal Linking Sub-Agents (15):**
`TopicClusterModeler`, `LinkEquityCalculator`, `AnchorTextGenerator`, `OrphanPageDetector`, `GraphTopologyAuditor`, `CannibalizationDetector`, `CorridorLateralRouter`, `AnchorDiversityMonitor`, `ClusterBudgetEnforcer`, `ConsultationPathwayAuditor`, `LinkHygieneOfficer`, `ContextualInsertionStrategist`, `YMYLAnchorComplianceReviewer`, `OrphanAdoptionPlanner`, `LinkGraphExporter`

**Accessibility Sub-Agents (4):**
`ContrastRatioAuditor`, `KeyboardNavigationAuditor`, `ScreenReaderSemanticAnalyzer`, `AriaComplianceChecker`

**CRO Sub-Agents (4):**
`BehaviorAnalyst`, `CopyOptimizer`, `FunnelArchitect`, `ConversionTester`

**E-E-A-T Sub-Agents (4):**
`ExpertiseValidator`, `ExperienceAuditor`, `AuthorityMapper`, `TrustworthinessChecker`

**Analytics Sub-Agents (5):**
`HeatmapAnalyst`, `ScrollBehaviorTracker`, `SessionReplayAnalyst`, `DropoffDetector`, `InsightGenerator`

**Structured Data Sub-Agents (4):**
`StructuredDataGenerator`, `SchemaValidator`, `OpenGraphBuilder`, `EntityExtractor`

**Brand Consistency Sub-Agents (6):**
`ColourTokenAuditor`, `TypographyAuditor`, `SpacingGridAuditor`, `IconStyleAuditor`, `GradientComplianceAuditor`, `AnimationComplianceAuditor`

**Trust Signal Sub-Agents (4):**
`TestimonialFormatter`, `TrustBadgeStrategist`, `SocialProofOptimizer`, `ReviewSchemaManager`

**Deployment Sub-Agents (4):**
`CanaryReleaseManager`, `RollbackDirector`, `FeatureFlagOrchestrator`, `PerformanceRegressionSentinel`

**Final Polish (1):**
`PremiumPolishConductor`

**Runtime Subsystem Agents (15):**
`RuntimeKernelAgent`, `EventMeshAgent`, `KnowledgeGraphAgent`, `ModelRouterAgent`, `RepoCognitionAgent`, `DurableWorkflowAgent`, `SelfEvolutionAgent`, `DynamicContextAgent`, `SessionLifecycleAgent`, `SkillEvolutionAgent`, `PreToolUseHookAgent`, `PostToolUseHookAgent`, `MCPServerOrchestrator`, `PluginSystemAgent`, `DocumentationAgent`

**Tenant/Multi-Tenant Agents (3):**
`TenantArchitectAgent`, `TenantOnboardingAgent`, `TenantSecurityAgent`

**Quality & Testing Agents (5):**
`AgentPerformanceEvaluator`, `BuildErrorResolver`, `CodeQualityReviewer`, `DeadCodeCleaner`, `TestAutomationAgent`

**Cross-Cutting Agents (3):**
`CrossPlatformCompatAgent`, `HealthcareComplianceReviewer`, `MarketingCampaignAgent`

### Agent Base Class

```python
class BaseAgent(ABC):
    @property
    @abstractmethod
    def agent_id(self) -> str: ...
    
    @property
    @abstractmethod
    def capabilities(self) -> List[AgentCapability]: ...
    
    async def execute(self, context, input_data) -> Result[AgentResult, Exception]: ...
    async def can_handle(self, task_type: str) -> bool: ...
    async def health_check(self) -> HealthStatus: ...
```

---

## Skills & Routing

### Skills Registry (359 Skills)

All skills have **128-dimensional deterministic embedding vectors** via `stable_text_embedding()` in `core/utils.py`.

**33 ALIEN-specific skills** (risk-aware routing via `skill_risk_map`):

| Risk | Skills |
|------|--------|
| `low` | `code_analysis`, `testing`, `task_management`, `headline_generator`, `cta_optimizer`, `faq_generator` |
| `medium` | `design_system`, `seo_optimization`, `ux_polish`, `alien_performance`, `alien_design`, `alien_medical`, `cro_system`, `eeat_engine`, `structured_data_engine`, `internal_linking_optimizer`, `brand_consistency_engine`, `reputation_trust_signal`, `final_polish_orchestration` |
| `high` | `file_editing`, `terminal_execution`, `security_audit`, `database_management`, `alien_engineering`, `alien_security`, `accessibility_enforcement`, `deployment_release_intelligence`, `antigravity_orchestrator` |

**326 ECC/domain skills** (merged from ECC plugin): coding-standards, api-design, backend-patterns, frontend-patterns, nextjs-turbopack, database-migrations, tdd-workflow, verification-loop, e2e-testing, security-review, security-scan, safety-guard, git-workflow, deployment-patterns, docker-patterns, claude-api, agentic-engineering, autonomous-loops, continuous-learning, eval-harness, deep-research, market-research, strategic-compact, context-budget, token-budget-advisor, design-system, brand-voice, skill-comply, swiftui-patterns, documentation-generation, clickhouse_io, and 297 more.

**Risk distribution (all 359):** low=43, medium=76, high=239, unknown=1

### Routing Algorithm

```python
skill_score = (
    semantic_score    * 0.15 +   # 256D cosine similarity
    description_score * 0.35 +   # Text overlap
    keyword_hint      * 0.50     # Keyword matching
)

# Hybrid mode (TF-IDF + stable hash):
skill_score = (
    semantic_score    * 0.35 +
    description_score * 0.30 +
    keyword_hint      * 0.35
)

# External embedding mode:
skill_score = (
    semantic_score    * 0.75 +
    description_score * 0.20 +
    keyword_hint      * 0.05
)

# No-embedding fallback:
skill_score = description_score * 0.85 + keyword_hint * 0.15
```

### Intent Mapping

| Intent | Skills | Agent |
|--------|--------|-------|
| `hero`, `headline` | `headline_generator`, `cta_optimizer` | ContentWriter |
| `patient`, `faq` | `faq_generator`, `safety_validator` | MedicalAgent |
| `performance`, `lcp` | `alien_performance`, `performance_optimization` | PerformanceAgent |
| `ui`, `glassmorphism` | `alien_design`, `design_system`, `ux_polish` | DesignAgent |
| `schema`, `json-ld` | `structured_data_engine`, `seo_optimization` | ALIEN |
| `auth`, `waf` | `alien_security`, `security_audit` | SecurityAgent |
| `translation`, `i18n` | `i18n_management` | I18nAgent |
| `figma`, `token` | `ui_figma_pipeline`, `alien_design` | UIFigmaAgent |

---

## 7-Phase Pipeline

| Phase | Name | Systems | Action |
|-------|------|---------|--------|
| 1 | **Analyze** | 7 | Check memory; read architecture, roadmap, NEXT_STEPS |
| 2 | **Prune** | 1 | Remove unused imports, dead functions, orphaned files |
| 3 | **Upgrade** | 9, 10 | Check SEO/Perf impact; verify dependency compatibility |
| 4 | **Optimize** | 10 | O(n) efficiency; profile render path; CWV compliance |
| 5 | **Validate** | 5 | `npm run typecheck && npm run lint && npm run test` |
| 6 | **Polish** | 11, 16, 17 | UX Polish, Brand Consistency (8px grid), WCAG AAA |
| 7 | **Growth** | 14, 15 | Inject Schema.org; optimize internal links; verify E-E-A-T |

### UI Completion Gate (Phase 6)

```
┌─────────────────────────────────────────────────┐
│ UI COMPLETION GATE                              │
├─────────────────────────────────────────────────┤
│ System 16 (8px Spacing):   [PASS / FAIL]        │
│ System 17 (WCAG AAA):      [PASS / FAIL]        │
│ Gate Result: [PASS → complete | FAIL → blocked] │
└─────────────────────────────────────────────────┘
```

---

## Core Files Reference

### Entry Points

| File | Lines | Purpose |
|------|-------|---------|
| `ALIEN.py` | 6,775 | Master launcher — all 31 subsystems |
| `main.py` | 541 | System 21 — FinalPolishOrchestrator |

### Runtime Layer (~50,212 LOC, 233 files, 35 directories)

| Directory | LOC | Files | Purpose |
|-----------|-----|-------|---------|
| `runtime/orchestration/` | 4,599 | 10 | Agent routing, skill registry, planner |
| `runtime/validation/` | 3,470 | 7 | Pipeline, security, compliance |
| `runtime/execution/` | 4,853 | 12 | Execution engine, sandbox, hooks |
| `runtime/memory/` | 5,040 | 14 | Vector store, knowledge graph, context |
| `runtime/agents/` | 2,838 | 22 | BaseAgent, core/specialist/sub agents |
| `runtime/kernel/` | 1,129 | 6 | Execution kernel, policy, quota |
| `runtime/event_mesh/` | 1,483 | 8 | Event taxonomy, routing, replay |
| `runtime/knowledge/` | 1,240 | 8 | Knowledge graph, reasoning |
| `runtime/repository/` | 2,922 | 8 | AST analysis, symbol indexing |
| `runtime/workflow/` | 1,152 | 9 | Durable workflow engine |
| `runtime/self_evolution/` | 1,015 | 7 | Agent ranking, optimization |
| `runtime/deployment/` | 969 | 5 | Canary, rollback, verification |
| `runtime/cro/` | 949 | 5 | A/B testing, funnels, CTAs |
| `runtime/seo/` | 1,790 | 5 | SEO analyzer, keywords, metadata |
| `runtime/performance/` | 893 | 5 | CWV optimizer — LCP, CLS, TTFB |
| `runtime/evolution/` | 2,297 | 5 | Analytics, benchmarking |
| `runtime/cognition/` | 925 | 7 | Dependency graph, engine, reasoning |
| `runtime/synthesis/` | 887 | 9 | Output synthesis, aggregation |
| `runtime/model_router/` | 877 | 8 | Task classification, model selection |
| `runtime/delegation/` | 767 | 5 | Agent delegation, capability matching |
| `runtime/consolidation/` | 713 | 6 | Context consolidation, merging |
| `runtime/collaboration/` | 703 | 5 | Blackboard, conflict bridge |
| `runtime/ux/` | 649 | 5 | UX polish, microinteractions |
| `runtime/monitoring/` | 648 | 4 | Health checks, metrics |
| `runtime/structured_data/` | 663 | 4 | JSON-LD, Schema.org generation |
| `runtime/health/` | 528 | 3 | System health, diagnostics |
| `runtime/cache/` | 358 | 3 | Cache manager, strategies |
| `runtime/learning/` | 355 | 5 | Continuous learning, feedback |
| `runtime/phase4/` | 295 | 4 | Phase 4 autonomous learning |
| `runtime/config/` | 272 | 2 | Hierarchical configuration |
| `runtime/phase3/` | 222 | 4 | Phase 3 memory collaboration |
| `runtime/registration/` | 300 | 5 | Agent/skill registration types |
| `runtime/playbooks/` | 801 | 9 | Reusable playbooks |
| `runtime/logging/` | 181 | 2 | Structured logging |
| `runtime/*.py` (root) | 3,285 | 6 | interfaces, events, bootstrap, config |

### Core Contracts

| File | Lines | Purpose |
|------|-------|---------|
| `runtime/interfaces.py` | 788 | `Subsystem`, `Result`, `EventBus` protocols |
| `runtime/dependency_graph.py` | ~1,000 | Cycle detection, Mermaid export |
| `runtime/events.py` | ~450 | `AsyncEventBus`, `ClusterIsolatedEventBus` |

### Cluster Implementations

| File | Size | Purpose |
|------|------|---------|
| `infrastructure/safe_tools.py` | 185 lines | System 1 — tool safety |
| `infrastructure/compliance.py` | 430 lines | System 8 — PII/secrets |
| `infrastructure/analytics_intel.py` | — | System 18 — analytics |
| `infrastructure/monitoring_alerts.py` | — | System 19 — monitoring |
| `polish/brand_consistency.py` | 41KB | Systems 11, 16 — 8px grid, UX polish |
| `polish/accessibility.py` | 9KB | System 17 — WCAG AAA |
| `growth/seo_engine.py` | 41KB | Systems 9, 14, 15 |
| `growth/cro_system.py` | 233 lines | Systems 12, 13, 20 |
| `core/utils.py` | 226 lines | `stable_text_embedding()`, helpers |
| `core/design_token_registry.py` | — | Design token validation |
| `mesh/provider_adapters.py` | — | LLM provider adapters |
| `mesh/subsystem_descriptions.py` | — | Subsystem metadata |

**External modules total:** ~6,823 LOC (growth 1,640 + polish 1,475 + infrastructure 1,894 + core 500 + mesh 1,314)

---

## Security & Compliance

### ComplianceGuard

**PII Patterns:** Email, phone, SSN, credit card, PESEL, DOB, medical records, IP addresses

**Secret Patterns:** API keys, AWS keys, GitHub tokens, OpenAI keys, Bearer tokens, DB URLs

**Dangerous Commands (Blocked):**
- `rm -rf`, `sudo`, `curl | sh`, `eval`, `mkfs`
- Fork bombs, direct disk writes

### Compliance Tiers

| Tier | Vectorstore | Scrubbing | Network Commands |
|------|-------------|-----------|------------------|
| STANDARD | ✅ | ❌ | npm, git status, etc. |
| GDPR | ❌ | ✅ | Restricted npm, git |
| HIPAA | ❌ | ✅ | npm run, git only |

---

## Design System

### ALIEN Glassmorphism Palette

| Token | Value | Usage |
|-------|-------|-------|
| `brand-plum-deep` | `#775262` | Primary brand |
| `brand-champagne` | `#CEA378` | Gold accent |
| `surface-warm-1` | `#FFFDFA` | Primary background |
| `border-glass` | `rgba(206,163,120,0.18)` | Glass borders |

### GlassPanel Layers (L0–L5)

| Layer | CSS |
|-------|-----|
| L0 | `blur-2xl`, ambient gradient |
| L1 | glow gradient |
| L2 | `linear-gradient(135deg, rgba(255,255,255,0.5)...)` |
| L3 | `backdrop-blur-[24px] saturate-[1.45] brightness-[1.01]` |
| L4 | `bg-gradient-to-br from-white/45 via-white/30 to-white/40` |
| L5 | `ellipse at 30% 0%` + `ellipse at 70% 100%` |

### Spacing Grid

- **Base:** 4px — all spacing must be multiples
- **Preferred:** 8px multiples (`p-4`, `p-6`, `p-8`, `gap-4`)
- **Panel radius:** `2rem` (`rounded-[2rem]`)

---

## API Quick Reference

### Subsystem Interface

```python
class Subsystem(ABC):
    @property
    @abstractmethod
    def system_id(self) -> SystemId: ...

    @property
    @abstractmethod
    def cluster(self) -> Cluster: ...

    @abstractmethod
    async def initialize(self, config) -> Result[None, Exception]: ...

    @abstractmethod
    async def execute(self, context, input_data) 
                     -> Result[Dict[str, Any], Exception]: ...

    @abstractmethod
    async def shutdown(self) -> Result[None, Exception]: ...
```

### Result Type

```python
@dataclass(frozen=True)
class Result(Generic[T, E]):
    value: Optional[T] = None
    error: Optional[E] = None
    is_ok: bool = field(init=False)

    @staticmethod
    def ok(value: T) -> Result[T, Any]: ...

    @staticmethod
    def err(error: E) -> Result[Any, E]: ...
```

### System 21 Usage

```python
from main import FinalPolishOrchestrator, TaskType

orchestrator = FinalPolishOrchestrator(workspace_root="/path")
await orchestrator.initialize({})

ok, diagnostic = await orchestrator.validate_completion(
    task_type=TaskType.UI_COMPONENT,
    code_delta=source_code,
    system_artifacts={
        14: {"status": "passed", "detail": "Schema generated"},
        16: {"status": "passed", "detail": "8px grid valid"},
        17: {"status": "passed", "detail": "WCAG AAA passed"},
    }
)

print(diagnostic.to_log_block())
```

### Validation Commands

```bash
# Check for circular dependencies
python -c "
from runtime.dependency_graph import SystemDependencyGraph
graph = SystemDependencyGraph()
assert len(graph.detect_circular()) == 0
print('✅ No circular dependencies')
"

# Generate Mermaid diagram
python -c "
from runtime.dependency_graph import SystemDependencyGraph
print(SystemDependencyGraph().to_mermaid())
"

# Validate skill mappings
python skills/validate-skill-system-map.mjs
```

---

## Index

### Subsystem Index

| ID | Name | Cluster | Status |
|----|------|---------|--------|
| 1 | Secure Tool Action Wrapping | Cognitive | ✅ Full |
| 2 | Dynamic Skill Registry | Cognitive | ✅ Full |
| 3 | Sub-Agent Orchestration | Cognitive | ✅ Full |
| 4 | Structured Operation Logging | Infrastructure | ✅ Full |
| 5 | Validation Pipeline | Infrastructure | ✅ Full |
| 6 | Standardized Prompt Templating | Cognitive | ✅ Full |
| 7 | Persistent Memory & Context | Cognitive | ✅ Full |
| 8 | Security & Compliance | Infrastructure | ✅ Full |
| 9 | SEO Intelligence | Growth | ✅ Full |
| 10 | Core Web Vitals | Infrastructure | ✅ Full |
| 11 | UX Polish & Microinteraction | Polish | ✅ Full |
| 12 | Conversion Rate Optimization | Growth | ✅ Full |
| 13 | Content Quality & E-E-A-T | Growth | ✅ Full |
| 14 | Structured Data Engine | Growth | ✅ Full |
| 15 | Internal Linking Optimizer | Growth | ✅ Full |
| 16 | Brand Consistency | Polish | ✅ Full |
| 17 | Accessibility Enforcement | Polish | ✅ Full |
| 18 | Analytics Intelligence | Infrastructure | ✅ Full |
| 19 | Deployment Intelligence | Infrastructure | ✅ Full |
| 20 | Trust Signal Engine | Growth | ✅ Full |
| 21 | Final Polish Orchestrator | Orchestrator | ✅ Full |
| 22 | Runtime Kernel | Infrastructure | ✅ Full |
| 23 | Event Intelligence Mesh | Infrastructure | ✅ Full |
| 24 | Knowledge Graph Intelligence | Cognitive | ✅ Full |
| 25 | Self-Evolution Engine | Infrastructure | ✅ Full |
| 26 | Model Intelligence Router | Cognitive | ✅ Full |
| 27 | Repository Cognition Engine | Cognitive | ✅ Full |
| 28 | Durable Workflow Engine | Orchestrator | ✅ Full |
| 29 | Execution Intelligence | Cognitive | ✅ Full |
| 30 | Context Intelligence | Cognitive | ✅ Full |
| 31 | Adaptive Planning | Cognitive | ✅ Full |

**Legend:** ✅ Full · 🟡 Partial · 📋 Documentation only

### Evolution (v2 — OpenClaw Capability Extraction)

The following enhancements are derived from OpenClaw's architecture and integrated
into AMC31's existing subsystem boundaries. See `OPENCLAW_CAPABILITY_EXTRACTION.md`
for the full 21-section analysis.

**New Modules (by subsystem):**

- System 7 (Persistent Memory & Context):
  - `runtime/memory/compaction.py` — Multi-stage compaction manager (P0)
  - `runtime/memory/context_pruner.py` — Cache-TTL based context pruning (P0)
  - `runtime/memory/context_engine.py` — Pluggable context engine protocol (P1)
  - `runtime/memory/branching.py` — Session DAG with branching (P2)

- System 1 (Secure Tool Action Wrapping):
  - `runtime/execution/tool_repair.py` — Tool-call repair utilities (P1)
  - `runtime/execution/tool_planner.py` — Descriptor-based tool planning (P1)
  - `runtime/execution/cancel.py` — Cancellation token propagation (P2)

- System 3 (Sub-Agent Orchestration):
  - `runtime/execution/hooks.py` — Agent loop hook registry (P1)
  - `runtime/collaboration/steering.py` — Steering queue (P2)
  - `runtime/orchestration/adaptive.py` — Adaptive planning (P2)
  - `runtime/orchestration/followup.py` — Follow-up message handling (P2)

- System 6 (Standardized Prompt Templating):
  - Prompt sanitization (`sanitizeForPromptLiteral`) (P1)
  - Reasoning level control (`ThinkingLevel`) (P2)

**Optional Subsystems 29–31** extend the Cognitive cluster as additive enhancements.
They do not replace or modify existing subsystem boundaries.

### File Index by Category

**Core Runtime:**
- `runtime/interfaces.py` — Core contracts
- `runtime/dependency_graph.py` — Dependency validation
- `runtime/events.py` — Event bus implementation
- `runtime/configuration.py` — Hierarchical config

**Evolution Modules (v2):**
- `runtime/memory/compaction.py` — Compaction manager (S7 extension)
- `runtime/memory/context_pruner.py` — Context pruning (S7 extension)
- `runtime/memory/context_engine.py` — Context engine protocol (S7 extension)
- `runtime/execution/hooks.py` — Agent loop hooks (S3 extension)
- `runtime/execution/tool_repair.py` — Tool-call repair (S1 extension)
- `runtime/execution/tool_planner.py` — Tool planning (S1 extension)

**Agents:**
- `runtime/agents/base.py` — BaseAgent class
- `runtime/agents/registry.py` — Auto-discovery registry
- `runtime/agents/core/` — Core agents
- `runtime/agents/specialists/` — Specialist agents
- `runtime/agents/subagents/` — Sub-agents

**Skills:**
- `skills/skills.json` — 359 skill definitions (33 ALIEN + 326 ECC/other)
- `skills/skill-to-system-map.json` — System mappings
- `skills/allowed_commands.json` — Command allowlist

**Cluster Implementations:**
- `infrastructure/safe_tools.py` — System 1
- `infrastructure/compliance.py` — System 8
- `infrastructure/analytics_intel.py` — System 18
- `polish/brand_consistency.py` — Systems 11, 16
- `polish/accessibility.py` — System 17
- `growth/seo_engine.py` — Systems 9, 14, 15
- `growth/cro_system.py` — Systems 12, 13, 20

**Documentation:**
- `ECC-ALIEN-MASTER-DOCS.md` — Primary reference
- `MESH_INDEX.md` — System index
- `ARCHITECTURE.md` — Foundational architecture
- `ORCHESTRATION_ARCHITECTURE.md` — Agent orchestration
- `SECURITY_VALIDATION.md` — Security review
- `DESIGN.md` — Visual token registry

---

*End of Document — 31-System Mesh Complete Guide v2026.07.03a*
