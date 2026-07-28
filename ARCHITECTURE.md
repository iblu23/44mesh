# 31-System Mesh — Foundational Architecture

> **Version:** 2026.06.16-v1  
> **Status:** Production-Ready Implementation  
> **Author:** Lead Systems Architect  

---

## 1. Architecture Overview

### 1.1 Purpose

The 31-System Mesh is a production-grade, multi-agent orchestration platform designed for the ALIEN Medical SaaS ecosystem. This document defines the foundational architecture required for all higher-level systems.

### 1.2 Design Principles

| Principle | Description |
|-----------|-------------|
| **Cluster Isolation** | Strict separation between Cognitive, Infrastructure, Growth, Polish, and Orchestrator clusters |
| **Dependency Flow** | Unidirectional dependencies: Cognitive → Infrastructure → Growth/Polish → Orchestrator |
| **Circuit Breaker** | No circular dependencies tolerated; detected at runtime and build time |
| **Event-Driven** | Async event bus for decoupled inter-system communication |
| **Contract-First** | All subsystems implement canonical interfaces defined in `runtime/interfaces.py` |
| **Production-Ready** | Every component includes health checks, metrics, and graceful degradation |

### 1.3 System Topology

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           41-SYSTEM MESH                                     │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐  │
│  │  COGNITIVE  │───▶│INFRASTRUCTUR│───▶│   GROWTH    │───▶│   POLISH    │  │
│  │  (5 Systems)│    │ (6 Systems) │    │ (6 Systems) │    │ (3 Systems) │  │
│  └─────────────┘    └─────────────┘    └─────────────┘    └─────────────┘  │
│         │                  │                  │                  │         │
│         │                  │                  │                  │         │
│         └──────────────────┴──────────────────┴──────────────────┘         │
│                                    │                                       │
│                                    ▼                                       │
│                         ┌─────────────────────┐                            │
│                         │    ORCHESTRATOR    │                            │
│                         │   (System 21)      │                            │
│                         └─────────────────────┘                            │
│                                    │                                       │
│                                    ▼                                       │
│                         ┌─────────────────────┐                            │
│                         │  HERMES ENHANCEMENT │                            │
│                         │  (Systems 32–37)   │                            │
│                         └─────────────────────┘                            │
│                                    │                                       │
│                                    ▼                                       │
│                         ┌─────────────────────┐                            │
│                         │  CRAWLER CAPABILITY │                            │
│                         │   WAVE (S38–S41)   │                            │
│                         └─────────────────────┘                            │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. System Boundaries

### 2.1 Cluster Definitions

#### Cognitive Cluster (Systems 1, 2, 3, 6, 7, 24, 26, 27, 29, 30, 31)

| ID | System | Purpose | Owner |
|----|--------|---------|-------|
| 1 | Secure Tool Action Wrapping | Tool input/output guardrails, action envelope checks | Platform Security Team |
| 2 | Dynamic Skill Registry | Intent routing, skill ranking, dependency expansion | AI Platform Team |
| 3 | Sub-Agent Orchestration Engine | Agent assignment, parallel execution, retry policies | Agent Platform Team |
| 6 | Standardized Prompt Templating | Constraint normalization, deterministic structure | AI Platform Team |
| 7 | Persistent Memory & Context | Scoped memory records, reusable context packets | Agent Platform Team |
| 24 | Knowledge Graph Intelligence | Graph-based knowledge retrieval and reasoning | AI Platform Team |
| 26 | Model Intelligence Router | Provider resolution, credential pools, fallback chains | AI Platform Team |
| 27 | Repository Cognition Engine | Codebase understanding, semantic search, evolution | AI Platform Team |
| 29 | Execution Intelligence | Tool-call repair, planning, cancellation, steering | AI Platform Team |
| 30 | Context Intelligence | Compression, prompt caching, frozen snapshots | AI Platform Team |
| 31 | Adaptive Planning | Dynamic task decomposition, replanning | AI Platform Team |

**Cluster Responsibility:** AI/ML pipeline foundation, skill routing, agent lifecycle management

#### Infrastructure Cluster (Systems 4, 5, 8, 10, 18, 19, 22, 23, 25, 28)

| ID | System | Purpose | Owner |
|----|--------|---------|-------|
| 4 | Structured Operation Logging | Operation event schema, correlation IDs, audit traces | Platform Infrastructure Team |
| 5 | Validation Pipeline | Formal gates, failure aggregation, gate status model | Quality Assurance Team |
| 8 | Security & Compliance Enforcement | PII redaction, secret filtering, compliance classification | Platform Security Team |
| 10 | Core Web Vitals Performance Optimizer | Performance budgets, CWV checks, cache-readiness | Performance Engineering Team |
| 18 | Analytics & Feedback Intelligence | Consent-safe analytics signals, ranked UX insights | Data Engineering Team |
| 19 | Deployment & Release Intelligence | Canary controls, rollback criteria, release safety guards | DevOps Team |
| 22 | Runtime Kernel | Process lifecycle, plugin sandbox, agent runtime | Platform Infrastructure Team |
| 23 | Event Mesh | Cross-system event bus with cluster isolation | Platform Infrastructure Team |
| 25 | Self-Evolution Engine | Autonomous skill creation, curation, background review | AI Platform Team |
| 28 | Durable Workflow Engine | Long-running workflows, state machines, saga patterns | Agent Platform Team |

**Cluster Responsibility:** Observability, security, performance, deployment infrastructure

#### Growth Cluster (Systems 9, 12, 13, 14, 15, 20)

| ID | System | Purpose | Owner |
|----|--------|---------|-------|
| 9 | SEO Intelligence Engine | Search intent mapping, on-page signals, metadata quality | Growth Team |
| 12 | Conversion Rate Optimization | Consultation funnel coherence, CTA sequencing | Growth Team |
| 13 | Content Quality & E-E-A-T | Authority signals, medical-safe copy checks | Content Team |
| 14 | Structured Data & Rich Snippets | Schema generation, rich snippet readiness | Growth Team |
| 15 | Internal Linking Graph Optimizer | Topic graph integrity, link equity, orphan detection | SEO Team |
| 20 | Reputation & Trust Signal Engine | Trust proof integrity, claim safety, reputation coherence | Growth Team |

**Cluster Responsibility:** SEO, conversion optimization, content quality, trust signals

#### Polish Cluster (Systems 11, 16, 17)

| ID | System | Purpose | Owner |
|----|--------|---------|-------|
| 11 | UX Polish & Microinteraction Engine | CTA rhythm, accessibility-safe polish, interaction quality | Design System Team |
| 16 | Visual & Brand Consistency Engine | Token consistency, spacing rhythm, visual governance | Design System Team |
| 17 | Accessibility Enforcement Engine | WCAG AAA checks, keyboard semantics, ARIA behavior | Accessibility Team |

**Cluster Responsibility:** Design system enforcement, accessibility, brand consistency

---

### 2.1.5 Hermes Enhancement Cluster (Systems 32–37)

The Hermes Enhancement Cluster adds 6 new subsystems (S32–S37) inspired by Nous Research's Hermes Agent architecture. These extend the ALIEN mesh with autonomous skill evolution, persistent memory with FTS5 search, plugin system, MCP integration, cron automation, and cross-cutting gateway capabilities.

| ID | System | Purpose | Owner |
|----|--------|---------|-------|
| 32 | Skill Evolution | Autonomous skill creation, patching, curator background review | AI Platform Team |
| 33 | Persistent Memory | FTS5 session search, MEMORY.md/USER.md injection, capacity management | AI Platform Team |
| 34 | Plugin System | Plugin discovery, lifecycle hooks (pre/post tool/LLM/session), tool/CLI registration | Platform Infrastructure Team |
| 35 | MCP Integration | MCP client/server, catalog (trust tiers), OAuth/mTLS, tool filtering, sampling | Platform Infrastructure Team |
| 36 | Cron & Automation | Native cron scheduler, natural-language scheduling, webhook subscriptions, multi-platform delivery | DevOps Team |
| 37 | Gateway & Cross-cutting | Messaging gateway (20+ adapters), ACP/IDE integration, provider router, context compression, subagent delegation | Platform Architecture Team |

**Cluster Responsibility:** Self-improving agent capabilities, persistent memory, extensibility, MCP ecosystem integration, automation, IDE/messaging connectivity

### 2.1.6 Crawler Capability Wave Cluster (Systems 38–41)

The Crawler Capability Wave Cluster adds 4 new subsystems (S38–S41) ported from crawl4AI. These extend the ALIEN mesh with browser-driven web crawling, deep traversal, content extraction, and source intelligence capabilities.

| ID | System | Purpose | Owner |
|----|--------|---------|-------|
| 38 | Web Crawl Engine | Browser pool, cache, dispatcher health for headless crawling | AI Platform Team |
| 39 | Deep Crawl Traversal | Filter/scorer stats, BFS/DFS traversal strategies, depth/budget control | AI Platform Team |
| 40 | Content Extraction Intelligence | Markdown/structured-content pipeline, schema.org extraction, readability scoring | Content Team |
| 41 | Crawl Source Intelligence | Source-crawler availability, source registry, crawl policy enforcement | Growth Team |

**Cluster Responsibility:** Production-grade web crawling, deep traversal, content extraction, and source intelligence for programmatic SEO, research, and knowledge-graph feeding

#### Orchestrator Cluster (System 21)

| ID | System | Purpose | Owner |
|----|--------|---------|-------|
| 21 | Final Polish Orchestrator | Safety-first final synthesis across all systems | Platform Architecture Team |

**Cluster Responsibility:** Meta-layer coordination, completion certification, cross-system orchestration

### 2.2 Boundary Enforcement

Cluster boundaries are enforced at multiple layers:

1. **Import-time enforcement:** Python module structure prevents cross-cluster imports
2. **Runtime enforcement:** `ClusterIsolatedEventBus` validates event flow directions
3. **Build-time enforcement:** `SystemDependencyGraph` validates dependency graph
4. **Test-time enforcement:** Unit tests verify no boundary violations

---

## 3. Interface Definitions

### 3.1 Core Protocols

All subsystems must implement the `Subsystem` abstract base class:

```python
class Subsystem(ABC):
    @property
    @abstractmethod
    def system_id(self) -> SystemId: ...

    @property
    @abstractmethod
    def cluster(self) -> Cluster: ...

    @abstractmethod
    async def initialize(self, config: Dict[str, Any]) -> Result[None, Exception]: ...

    @abstractmethod
    async def execute(self, context: ExecutionContext, input_data: Dict[str, Any]) 
                     -> Result[Dict[str, Any], Exception]: ...

    @abstractmethod
    async def shutdown(self) -> Result[None, Exception]: ...
```

### 3.2 Result Type

Railway-oriented programming for error handling:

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

**Rationale:** Eliminates exception-based control flow, forces explicit error handling, enables composable operations via `map()`, `flatmap()`.

### 3.3 Event System

All inter-system communication uses the event bus:

```python
@dataclass(frozen=True)
class DomainEvent:
    event_id: str
    event_type: str
    timestamp: datetime
    source_system: SystemId
    source_cluster: Cluster
    correlation_id: str
    payload: Dict[str, Any]
    priority: EventPriority
```

**Event Types (Canonical):**

| Category | Event Types |
|----------|-------------|
| Tool | `tool.action.started`, `tool.action.completed`, `tool.action.failed` |
| Skill | `skill.registered`, `skill.selected`, `skill.evolved`, `skill.curated` |
| Agent | `agent.assigned`, `agent.completed`, `agent.failed`, `agent.delegated` |
| Validation | `validation.gate.passed`, `validation.gate.failed` |
| SEO | `seo.analysis.completed`, `content.optimized` |
| Brand | `brand.check.completed`, `contrast.violation.found` |
| Orchestrator | `orchestration.completed`, `completion.certified` |
| Memory | `memory.injected`, `memory.searched`, `memory.compacted` |
| Plugin | `plugin.loaded`, `plugin.unloaded`, `hook.executed`, `tool.registered` |
| MCP | `mcp.server.installed`, `mcp.server.connected`, `mcp.tool.filtered`, `mcp.oauth.completed` |
| Cron | `cron.job.created`, `cron.job.executed`, `cron.webhook.received`, `cron.delivery.completed` |
| Gateway | `gateway.started`, `platform.adapter.connected`, `session.routed`, `provider.resolved` |

### 3.4 Configuration Contract

Hierarchical configuration resolution:

1. **Environment variables** (highest priority): `ALIEN_*`
2. **Local config file**: `config/runtime.json`
3. **Default values** (lowest priority): Schema-defined defaults

All configuration is typed and validated against `ConfigSchema` definitions.

---

## 4. Dependency Map

### 4.1 Explicit Dependencies

The dependency graph is explicitly defined in `runtime/dependency_graph.py`. Key constraints:

```
Cognitive ───────▶ Infrastructure ───────▶ Growth
      │                                    │
      │                                    ▼
      └──────────────────────────────▶ Polish
                                              │
                                              ▼
                                      Orchestrator (21)
                                              │
                                              ▼
                                      Hermes Enhancement (32–37)
                                              │
                                              ▼
                                      Crawler Capability Wave (38–41)
```

**Forbidden Dependencies (Enforced):**

| Violation | Detection |
|-----------|-----------|
| Growth → Cognitive | Build-time error |
| Polish → Cognitive | Build-time error |
| Polish → Growth | Build-time warning |
| Orchestrator → Cognitive | Event-only, no direct dependency |
| Hermes Enhancement → Cognitive | Event-only, no direct dependency |
| Crawler Capability Wave → Cognitive | Event-only, no direct dependency |
| Any circular | Runtime exception + CI failure |

### 4.2 Dependency Chain Example

To find the dependency chain from System 21 (Orchestrator) to System 1 (Secure Tools):

```python
graph = SystemDependencyGraph()
chain = graph.get_dependency_chain(
    SystemId.FINAL_POLISH_ORCHESTRATOR,
    SystemId.SECURE_TOOL_ACTION_WRAPPING
)
# Returns: [21, 5, 4, 1]
```

This represents the path: Orchestrator → Validation → Logging → Secure Tools

### 4.3 Mermaid Diagram Generation

```bash
python -c "from runtime.dependency_graph import SystemDependencyGraph; 
           print(SystemDependencyGraph().to_mermaid())"
```

Generates Mermaid syntax for visualizing the dependency graph.

---

## 5. Service Boundaries

### 5.1 Service Ownership Matrix

| Service | System ID | Owner | SLA | Public APIs |
|---------|-----------|-------|-----|-------------|
| SecureToolService | 1 | Platform Security | 500ms | `safe_file_edit`, `safe_apply_patch` |
| SkillRegistryService | 2 | AI Platform | 100ms | `select_skills`, `get_skill_by_id` |
| SubAgentOrchestrator | 3 | Agent Platform | 200ms | `submit_task`, `get_task_result` |
| LoggingService | 4 | Platform Infrastructure | 50ms | `log_event`, `query_logs` |
| ValidationService | 5 | Quality Assurance | 500ms | `validate_gate` |
| PerformanceService | 10 | Performance Engineering | 2000ms | `measure_cwv`, `optimize_assets` |
| SeoService | 9 | Growth | 1000ms | `analyze_seo`, `optimize_content` |
| BrandService | 16 | Design System | 500ms | `verify_brand_consistency` |
| AccessibilityService | 17 | Accessibility | 1000ms | `audit_accessibility` |
| FinalPolishOrchestrator | 21 | Platform Architecture | 5000ms | `validate_completion` |
| SkillEvolutionService | 32 | AI Platform | 3000ms | `execute_skill_manage`, `run_curator_review` |
| MemoryService | 33 | AI Platform | 1500ms | `inject`, `tool`, `search`, `compact` |
| PluginSystemService | 34 | Platform Infrastructure | 2000ms | `discover_plugins`, `load_plugin`, `run_hook` |
| MCPIntegrationService | 35 | Platform Infrastructure | 5000ms | `catalog_search`, `install`, `configure_auth`, `set_tool_filter` |
| CronSchedulerService | 36 | DevOps | 3000ms | `create_job`, `list_jobs`, `create_webhook` |
| GatewayService | 37 | Platform Architecture | 6000ms | `start_gateway`, `register_adapter`, `resolve_provider` |
| WebCrawlEngineService | 38 | AI Platform | 8000ms | `crawl_url`, `get_cache`, `dispatch_batch` |
| DeepCrawlTraversalService | 39 | AI Platform | 10000ms | `traverse_bfs`, `traverse_dfs`, `score_filter` |
| ContentExtractionService | 40 | Content | 5000ms | `extract_markdown`, `extract_schema`, `score_readability` |
| CrawlSourceIntelligenceService | 41 | Growth | 3000ms | `register_source`, `get_policy`, `list_sources` |

### 5.2 Data Ownership

Each service owns specific data domains:

| Service | Data Owned |
|---------|------------|
| SecureToolService | `tool_audit_log`, `command_execution_log` |
| SkillRegistryService | `skill_registry`, `skill_embeddings` |
| SubAgentOrchestrator | `task_queue`, `agent_assignments` |
| LoggingService | `operation_logs`, `audit_trail` |
| ValidationService | `validation_results`, `gate_status` |
| SeoService | `seo_scores`, `keyword_mappings` |
| BrandService | `design_tokens`, `brand_violations` |
| SkillEvolutionService | `skills_directory`, `skill_index`, `curator_suggestions`, `approval_gate` |
| MemoryService | `session_memory`, `fts_index`, `memory_records`, `user_profile` |
| PluginSystemService | `plugin_manifests`, `loaded_plugins`, `hook_registry`, `tool_registry`, `cli_commands` |
| MCPIntegrationService | `mcp_catalog`, `installed_servers`, `oauth_tokens`, `mtls_certs`, `tool_filters` |
| CronSchedulerService | `job_store`, `webhook_store`, `delivery_log` |
| GatewayService | `platform_adapters`, `session_routes`, `auth_pairs` |

---

## 6. Event Definitions

### 6.1 Event Priority Levels

| Priority | Value | Use Case |
|----------|-------|----------|
| CRITICAL | 0 | Stop-the-world events (completion certification) |
| HIGH | 1 | System integrity events (validation failures) |
| NORMAL | 2 | Standard operational events |
| LOW | 3 | Telemetry and analytics |
| BACKGROUND | 4 | Deferred processing |

### 6.2 Event Schema Validation

All events are validated against canonical schemas at publication time:

```python
validator = EventValidator()
result = validator.validate(event)
if result.is_err:
    logger.warning(f"Event validation failed: {result.error}")
```

### 6.3 Cross-Cluster Event Rules

```python
ALLOWED_CROSS_CLUSTER = {
    Cluster.COGNITIVE: {Cluster.INFRASTRUCTURE},
    Cluster.INFRASTRUCTURE: {Cluster.GROWTH, Cluster.POLISH, Cluster.HERMES_ENHANCEMENT},
    Cluster.GROWTH: {Cluster.ORCHESTRATOR},
    Cluster.POLISH: {Cluster.ORCHESTRATOR},
    Cluster.ORCHESTRATOR: {Cluster.HERMES_ENHANCEMENT},
    Cluster.HERMES_ENHANCEMENT: set(),  # Only receives, no outbound
}
```

Events violating these rules are rejected with `PermissionError`.

---

## 7. Configuration Strategy

### 7.1 Configuration Hierarchy

```
┌─────────────────────────────────────────────────┐
│ Environment Variables (ALIEN_* prefix)            │ ← Highest Priority
├─────────────────────────────────────────────────┤
│ Local Config File (config/runtime.json)           │
├─────────────────────────────────────────────────┤
│ Schema-Defined Defaults                           │ ← Lowest Priority
└─────────────────────────────────────────────────┘
```

### 7.2 Cluster-Specific Schemas

| Cluster | Key Configurations |
|---------|-------------------|
| Cognitive | `SKILL_REGISTRY_PATH`, `MAX_CONCURRENT_TASKS`, `DEFAULT_TASK_TIMEOUT_SECONDS` |
| Infrastructure | `LOG_LEVEL`, `METRICS_WINDOW_SECONDS`, `ENABLE_TELEMETRY` |
| Growth | `SEO_SCORE_THRESHOLD`, `MAX_SKILL_RESULTS`, `SEMANTIC_MIN_SCORE` |
| Polish | `SPACING_GRID_BASE`, `WCAG_TARGET_LEVEL`, `BRAND_TOKEN_REGISTRY_PATH` |
| Security | `PII_REDACTION_ENABLED`, `SECRET_KEY`, `ALLOWED_FILE_EXTENSIONS` |
| Hermes Enhancement | `SKILLS_DIRECTORY`, `MEMORY_DIR`, `FTS_DB_PATH`, `PLUGIN_SOURCES`, `MCP_CATALOG_PATH`, `CRON_TICK_INTERVAL`, `GATEWAY_ADAPTERS` |

### 7.3 Runtime Reload

Configuration can be reloaded without restart:

```python
provider = get_config_provider()
await provider.reload()
```

---

## 8. Risks and Mitigations

### 8.1 Architectural Risks

| Risk | Impact | Mitigation |
|------|--------|------------|
| Circular dependencies | System deadlock | Dependency graph validation at build time |
| Cluster boundary violation | Architectural erosion | Runtime enforcement in `ClusterIsolatedEventBus` |
| Event bus saturation | Memory exhaustion | Priority queues + backpressure handling |
| Configuration drift | Inconsistent behavior | Schema validation + type safety |
| Multi-agent deadlock | Task starvation | Timeout enforcement + circuit breakers |

### 8.2 Operational Risks

| Risk | Impact | Mitigation |
|------|--------|------------|
| Service degradation | Cascade failure | Per-service SLAs + circuit breakers |
| Memory leak in event bus | OOM | Bounded queues + metrics monitoring |
| Correlation ID exhaustion | Trace loss | UUID4 with 12-char truncation |
| Secret exposure in logs | Security breach | Automatic PII redaction |

---

## 9. Implementation Tasks

### 9.1 Completed (This Delivery)

| Task | File | Status |
|------|------|--------|
| Core interfaces | `runtime/interfaces.py` | ✅ |
| Configuration system | `runtime/configuration.py` | ✅ |
| Dependency graph | `runtime/dependency_graph.py` | ✅ |
| Event system | `runtime/events.py` | ✅ |
| Module exports | `runtime/__init__.py` | ✅ |

### 9.2 Integration Tasks (Pending)

| Task | Description | Priority |
|------|-------------|----------|
| Refactor ALIEN.py | Use canonical interfaces | P1 |
| Refactor main.py | Use subsystem base class | P1 |
| Add event bus to core | Wire up AsyncEventBus | P2 |
| Configuration migration | Move hardcoded values to config | P2 |
| Dependency validation CI | Add graph validation to CI | P2 |
| Service health endpoints | Implement health checks | P3 |

---

## 10. Architectural Decisions

### ADR-001: Cluster-Based Organization

**Decision:** Organize 43 systems into 8 clusters based on functional domains.

**Rationale:**
- Cognitive systems form the AI/ML foundation
- Infrastructure provides platform capabilities
- Growth and Polish are consumer-facing optimization layers
- Orchestrator is a meta-layer coordinating all others
- Hermes Enhancement provides plugin, tool, memory, and automation capabilities
- Crawler Capability Wave provides external web intelligence
- Design DNA provides reference-to-implementation visual design pipelines

**Consequences:**
- Clear ownership boundaries
- Enforced dependency direction
- Easier reasoning about change impact

### ADR-002: Unidirectional Dependencies

**Decision:** Dependencies must flow: Cognitive → Infrastructure → Growth/Polish → Orchestrator

**Rationale:**
- Prevents circular dependencies
- Enables clear layering
- Supports incremental deployment

**Consequences:**
- Growth cannot directly use Cognitive systems (must go through Infrastructure)
- Event bus becomes important for cross-cluster communication

### ADR-003: Railway-Oriented Error Handling

**Decision:** Use `Result[T, E]` type instead of exceptions for control flow.

**Rationale:**
- Forces explicit error handling
- Composable error propagation
- Type-safe error channels

**Consequences:**
- Learning curve for developers
- Verbose but explicit code

### ADR-004: Event-Driven Inter-System Communication

**Decision:** All cross-system communication uses async event bus.

**Rationale:**
- Decouples systems
- Enables async processing
- Supports replay and debugging

**Consequences:**
- Eventual consistency
- Event schema maintenance required
- Ordering guarantees must be explicit

### ADR-005: Hierarchical Configuration

**Decision:** Configuration resolution: env > file > default

**Rationale:**
- 12-factor app compliance
- Environment-specific overrides
- Local development ease

**Consequences:**
- Configuration spread across sources
- Need for config validation at startup

---

## 11. Validation

### 11.1 Running Validation

```bash
# Validate dependency graph has no cycles
python -c "
from runtime.dependency_graph import SystemDependencyGraph
graph = SystemDependencyGraph()
cycles = graph.detect_circular()
assert len(cycles) == 0, f'Circular dependencies found: {cycles}'
print('✅ No circular dependencies')
"

# Validate cluster boundaries
python -c "
from runtime.dependency_graph import SystemDependencyGraph
graph = SystemDependencyGraph()
violations = graph.validate_cluster_boundaries()
assert len(violations) == 0, f'Boundary violations: {violations}'
print('✅ No cluster boundary violations')
"

# Validate configuration
python -c "
from runtime.configuration import ConfigurationValidator, HierarchicalConfigProvider
provider = HierarchicalConfigProvider()
validator = ConfigurationValidator(provider)
errors = validator.validate_all()
assert len(errors) == 0, f'Config errors: {errors}'
print('✅ Configuration valid')
"
```

### 11.2 Integration with Existing Code

The existing `ALIEN.py` and `main.py` implement many of these concepts implicitly. The next phase involves:

1. Refactoring to use explicit `Subsystem` base class
2. Replacing ad-hoc configuration with `HierarchicalConfigProvider`
3. Wiring event bus for cross-system communication
4. Adding formal health checks to all services

---

## 12. References

- **System Specifications:** `ai-config/platform/alien-systems/`
- **Boundary Map:** `ai-config/platform/alien-systems/BOUNDARY_MAP.md`
- **Existing Architecture:** `ai-config/docs/architecture.md`
- **Next Steps:** `ai-config/docs/NEXT_STEPS.md`

---

## 13. Appendix: File Map

```
runtime/
├── __init__.py              # Module exports and version
├── interfaces.py            # Core protocols and contracts (incl. evolution subsystems 29-31)
├── configuration.py         # Configuration management (incl. prompt sanitization, ThinkingLevel)
├── dependency_graph.py      # Dependency graph and service boundaries
├── events.py               # Event system implementation
├── memory/
│   ├── manager.py           # 3-tier memory facade (System 7)
│   ├── compaction.py        # Multi-stage compaction manager (S7 extension, v2)
│   ├── context_pruner.py    # Cache-TTL context pruning (S7 extension, v2)
│   ├── context_engine.py    # Pluggable context engine protocol (S7 extension, v2)
│   └── ...                  # working, semantic, episodic, graph, session, templates
├── execution/
│   ├── engine.py            # Execution engine with sandboxing (System 1)
│   ├── hooks.py             # Agent loop hook registry (S3 extension, v2)
│   ├── tool_repair.py       # Tool-call repair utilities (S1 extension, v2)
│   ├── tool_planner.py      # Descriptor-based tool planning (S1 extension, v2)
│   ├── cancel.py            # Cancellation token propagation (S1 extension, v2)
│   └── ...                  # audit, permissions, recovery, resources, sandbox
├── collaboration/
│   ├── blackboard.py        # Shared blackboard
│   ├── steering.py          # Steering queue for mid-run injection (S3 extension, v2)
│   └── ...                  # conflict_bridge, event_bridge
└── orchestration/
    ├── planner.py           # DAG-based task decomposition
    ├── router.py            # Semantic skill routing (256D embeddings)
    └── ...                  # scheduler, aggregator, contracts, skill_registry
```

---

## 14. Evolution (v2 — OpenClaw Capability Extraction)

The following enhancements are derived from OpenClaw's architecture and integrated
into AMC31's existing subsystem boundaries. See `OPENCLAW_CAPABILITY_EXTRACTION.md`
for the full 21-section analysis.

### Optional Evolution Subsystems

| ID | Name | Cluster | Status | Extends |
|----|------|---------|--------|---------|
| 29 | Execution Intelligence | Cognitive | Planned | Systems 1, 3, 6 |
| 30 | Context Intelligence | Cognitive | Planned | System 7 |
| 31 | Adaptive Planning | Cognitive | Planned | System 3 |

### Implemented Modules

| Module | Subsystem | Priority | Source |
|--------|-----------|----------|--------|
| `runtime/memory/compaction.py` | S7 | P0 | OpenClaw compaction-safeguard |
| `runtime/memory/context_pruner.py` | S7 | P0 | OpenClaw context-pruning |
| `runtime/memory/context_engine.py` | S7 | P1 | OpenClaw ContextEngine protocol |
| `runtime/execution/hooks.py` | S3 | P1 | OpenClaw agent loop hooks |
| `runtime/execution/tool_repair.py` | S1 | P1 | OpenClaw tool-call-repair |
| `runtime/execution/tool_planner.py` | S1 | P1 | OpenClaw tool planner |
| `runtime/execution/cancel.py` | S1 | P2 | OpenClaw AbortSignal |
| `runtime/collaboration/steering.py` | S3 | P2 | OpenClaw steering queue |
| `runtime/configuration.py` (extensions) | S6 | P1-P2 | OpenClaw prompt sanitization, ThinkingLevel |

### Architectural Invariants (Unchanged)

- 31+ subsystem mesh structure (now 41 with Hermes cluster + Crawler Capability Wave)
- 7-cluster topology (added Hermes Enhancement as Infrastructure sub-cluster, Crawler Capability Wave as Growth-adjacent sub-cluster)
- Deterministic semantic routing (256D embeddings)
- Skill registry and routing algorithm
- 7-phase pipeline
- 116+ sub-agents and assignments
- ComplianceGuard and medical-grade security
- 3-tier memory architecture (now with FTS5 session search)
- DAG-based task decomposition
- Event bus with cluster isolation
- Result type for railway-oriented error handling

---

## 15. Hermes Enhancement Cluster (v3 — Hermes Agent Integration)

The Hermes Enhancement Cluster adds 6 new subsystems (S32–S37) inspired by the
Nous Research Hermes Agent platform (214k stars, MIT license), providing
production-grade capabilities for skill evolution, persistent memory, plugin
architecture, MCP integration, cron automation, and cross-cutting gateway
services.

| ID | Name | Cluster | Status | Description |
|----|------|---------|--------|-------------|
| 32 | Skill Evolution | Cognitive | **Implemented** | Autonomous skill creation, patching, curator review, Skills Hub integration |
| 33 | Persistent Memory | Cognitive | **Implemented** | FTS5 session search, MEMORY.md/USER.md frozen snapshots, capacity management |
| 34 | Plugin System | Infrastructure | **Implemented** | Plugin discovery (user/project/pip/npm), lifecycle hooks, tool/hook/CLI registration |
| 35 | MCP Integration | Infrastructure | **Implemented** | MCP client/server, catalog with trust tiers, OAuth/mTLS, tool filtering, sampling |
| 36 | Cron & Automation | Infrastructure | **Implemented** | Native cron, natural-language schedules, multi-platform delivery, webhook subscriptions |
| 37 | Gateway & Cross-cutting | Infrastructure | **Implemented** | Messaging gateway (20+ platforms), ACP/IDE integration, provider router, context compression, subagent delegation |

---

## 15.1 Crawler Capability Wave Cluster (v4 — crawl4AI Integration)

The Crawler Capability Wave Cluster adds 4 new subsystems (S38–S41) ported from
the crawl4AI platform, providing production-grade browser-driven web crawling,
deep traversal, content extraction, and source intelligence for programmatic SEO,
research workflows, and knowledge-graph feeding.

| ID | Name | Cluster | Status | Description |
|----|------|---------|--------|-------------|
| 38 | Web Crawl Engine | Infrastructure | **Implemented** | Browser pool (headless Chromium), cache layer, dispatcher health, robots.txt compliance |
| 39 | Deep Crawl Traversal | Infrastructure | **Implemented** | BFS/DFS traversal strategies, filter/scorer stats, depth/budget control, deduplication |
| 40 | Content Extraction Intelligence | Growth | **Implemented** | Markdown/structured-content pipeline, schema.org extraction, readability scoring, chunking |
| 41 | Crawl Source Intelligence | Growth | **Implemented** | Source registry, crawl policy enforcement, source-crawler availability, freshness tracking |

---

## 16. Appendix: File Map

```
runtime/
├── __init__.py              # Module exports and version
├── interfaces.py            # Core protocols and contracts (incl. evolution subsystems 29-31, Hermes 32-37, Crawler Wave 38-41)
├── configuration.py         # Configuration management (incl. prompt sanitization, ThinkingLevel)
├── dependency_graph.py      # Dependency graph and service boundaries
├── events.py               # Event system implementation
├── memory/
│   ├── manager.py           # 3-tier memory facade (System 7)
│   ├── compaction.py        # Multi-stage compaction manager (S7 extension, v2)
│   ├── context_pruner.py    # Cache-TTL context pruning (S7 extension, v2)
│   ├── context_engine.py    # Pluggable context engine protocol (S7 extension, v2)
│   ├── fts5_search.py       # FTS5 full-text search (S33 Hermes)
│   ├── session_store.py     # SQLite session store with lineage (S33 Hermes)
│   ├── memory_tool.py       # Capacity-managed memory tool (S33 Hermes)
│   └── ...                  # working, semantic, episodic, graph, session, templates
├── execution/
│   ├── engine.py            # Execution engine with sandboxing (System 1)
│   ├── hooks.py             # Agent loop hook registry (S3 extension, v2)
│   ├── tool_repair.py       # Tool-call repair utilities (S1 extension, v2)
│   ├── tool_planner.py      # Descriptor-based tool planning (S1 extension, v2)
│   ├── cancel.py            # Cancellation token propagation (S1 extension, v2)
│   ├── skill_evolution.py   # SkillManageTool, CuratorEngine, ApprovalGate (S32 Hermes)
│   └── ...                  # audit, permissions, recovery, resources, sandbox
├── collaboration/
│   ├── blackboard.py        # Shared blackboard
│   ├── steering.py          # Steering queue for mid-run injection (S3 extension, v2)
│   └── ...                  # conflict_bridge, event_bridge
├── plugin_system/
│   ├── plugin_manager.py    # PluginManager singleton (S34 Hermes)
│   ├── plugin_context.py    # PluginContext sandbox (S34 Hermes)
│   ├── hook_engine.py       # Priority-based hook execution (S34 Hermes)
│   ├── discovery.py         # User/project/pip/npm discovery (S34 Hermes)
│   └── ...                  # contracts, examples
├── mcp_integration/
│   ├── client_manager.py    # MCPClientManager (S35 Hermes)
│   ├── catalog_manager.py   # CatalogManager with trust tiers (S35 Hermes)
│   ├── oauth_flow.py        # OAuth 2.1 + PKCE (S35 Hermes)
│   ├── mtls_manager.py      # mTLS certificate handling (S35 Hermes)
│   ├── tool_filter.py       # Per-server tool include/exclude (S35 Hermes)
│   ├── server.py            # ALIEN as MCP server (S35 Hermes)
│   └── ...                  # contracts, security
├── cron_scheduler/
│   ├── job_store.py         # Persistent CRUD for cron jobs (S36 Hermes)
│   ├── webhook_store.py     # Webhook subscription + event log (S36 Hermes)
│   ├── scheduler.py         # Main tick engine (S36 Hermes)
│   ├── webhook_handler.py   # Inbound webhook processing (S36 Hermes)
│   ├── delivery.py          # Multi-platform delivery manager (S36 Hermes)
│   └── ...                  # contracts
├── messaging_gateway/
│   ├── gateway.py           # Main gateway process (S37 Hermes)
│   ├── adapters/            # Telegram, Discord, Slack, WhatsApp, etc. (S37 Hermes)
│   ├── session_router.py    # Unified session key across platforms (S37 Hermes)
│   ├── dm_pairing.py        # Authorization for messaging surfaces (S37 Hermes)
│   └── ...
├── acp_adapter/
│   ├── server.py            # ACP stdio/JSON-RPC server (S37 Hermes)
│   ├── file_ops.py          # File operations via ACP (S37 Hermes)
│   ├── code_search.py       # Code search via ACP (S37 Hermes)
│   └── ...
├── provider_router/
│   ├── resolver.py          # Provider resolution (S37 Hermes)
│   ├── credential_pool.py   # Credential rotation/fallback (S37 Hermes)
│   ├── auxiliary_router.py  # Per-task auxiliary model routing (S37 Hermes)
│   └── ...
├── context_compression/
│   ├── compressor.py        # ContextCompressor (S37 Hermes)
│   ├── prompt_caching.py    # PromptCachingManager (S37 Hermes)
│   ├── token_estimator.py   # TokenEstimator (S37 Hermes)
│   └── ...
├── subagent_delegation/
│   ├── rpc_bridge.py        # RPCToolBridge for subagents (S37 Hermes)
│   └── ...
└── orchestration/
    ├── planner.py           # DAG-based task decomposition
    ├── router.py            # Semantic skill routing (256D embeddings)
    └── ...                  # scheduler, aggregator, contracts, skill_registry

---

## 17. Web Application Architecture (ALIEN PROJECT)

> **Version:** 2026.07.15  
> **Status:** Active Development  
> **Stack Tier:** Next.js 16.2.1 App Router + React 19.2.4 + TypeScript 5.9 strict

### 17.1 Technology Stack

| Layer | Technology | Version |
|-------|-----------|---------|
| Framework | Next.js (App Router) | 16.2.1 |
| UI Library | React | 19.2.4 |
| Language | TypeScript (strict mode) | 5.9.3 |
| Styling | TailwindCSS | 3.4.19 |
| Animation | Framer Motion | 12.29.2 |
| 3D | Three.js / @react-three/fiber | 0.183.2 / 9.5.0 |
| Database ORM | Drizzle ORM | 0.45.1 |
| Database | PostgreSQL (Neon serverless) | via @neondatabase/serverless |
| Validation | Zod | 4.3.6 |
| Auth | JWT + Argon2id + TOTP + WebAuthn | jsonwebtoken 9.x, @node-rs/argon2, @simplewebauthn |
| i18n | next-intl | 4.8.3 |
| State | TanStack React Query / Zustand | 5.90.20 / 5.0.11 |
| Payments | Stripe | 22.x |
| Storage | AWS SDK (Cloudflare R2) | @aws-sdk/client-s3 3.x |
| Observability | Sentry / OpenTelemetry | @sentry/nextjs 10.x |
| Rate Limiting | Upstash Redis | @upstash/ratelimit 2.x |
| Testing | Vitest / Playwright | 4.x / 1.58x |
| E2E | Playwright / Lighthouse / Puppeteer | — |
| Package Manager | pnpm | 10.28.2 |
| Node | — | >=20.x |

### 17.2 Project Structure

```
src/
├── app/                          # Next.js App Router
│   ├── api/                      # REST API route handlers (planned: 186+ endpoints)
│   ├── i18n/                     # next-intl routing + request config
│   ├── [locale]/                 # Locale-scoped routes (pl/en/de)
│   │   ├── (marketing)/          # Public marketing pages
│   │   └── admin/                # Admin dashboard
│   └── (country-markets)/        # International SEO satellite pages
├── components/                   # Shared UI components
│   ├── admin/                    # Admin panel components
│   ├── pricing/                  # Price list components
│   ├── procedures/               # Procedure-related components
│   ├── three-d/                  # 3D/WebGL components
│   └── medical-travel/           # Medical tourism wizard
├── db/                           # Database layer
│   ├── schema.ts                 # Drizzle schema definitions (80+ tables planned)
│   ├── schema/                   # Modular schema files
│   └── migrations/               # Drizzle Kit migrations
├── server/                       # Backend logic
│   ├── controllers/              # Request handlers
│   ├── services/                 # Business logic services
│   ├── repositories/             # Data access layer
│   ├── validators/               # Input validation
│   ├── security/                 # PII scrubber, command whitelist, audit
│   ├── context/                  # Tenant context resolution
│   └── dto/                      # Typed DTOs (44 files: admin, auth, booking, etc.)
├── features/                     # Domain feature modules
│   ├── growth/                   # Growth cluster features
│   └── polish/                   # Polish cluster features
├── lib/                          # Utilities and shared logic
│   ├── observability/            # Sentry, OpenTelemetry tracing
│   └── analytics/                # RUM, analytics services
├── middleware/                    # Modular middleware (15 files)
├── config/                       # Tenant config schemas
│   ├── tenant.schema.ts          # Zod tenant validation
│   ├── tenant.build.ts           # Build-time tenant config
│   └── tenantConfig.ts           # Runtime tenant config
├── design-system/                # Design system (154 files)
│   ├── tokens/                   # Design tokens (colors, typography, spacing)
│   ├── primitives/               # Base primitives catalog
│   ├── components/               # Composed design components
│   ├── motion/                   # Animation presets
│   └── theme/                    # Theme engine
├── stores/                       # Zustand stores (8)
├── hooks/                        # React hooks (59)
├── contexts/                     # React contexts (5)
└── types/                        # Shared TypeScript types
```

### 17.3 Request Flow

```
Request
  → middleware/orchestrator.ts (compose middleware chain)
    → tenant.ts        (resolve tenant context)
    → waf.ts           (WAF security rules)
    → csp.ts           (Content-Security-Policy headers)
    → authentication.ts(JWT verification + RBAC)
    → locale.ts        (i18n locale resolution)
    → rateLimit.ts     (Upstash Redis rate limiting)
    → redirects.ts     (SEO redirects)
    → performance.ts   (Performance budget headers)
  → src/app (SSR/Layouts — server components by default)
    → src/app/api (Route Handlers — REST API)
      → src/server/controllers → services → repositories
        → src/db (Drizzle ORM → Neon PostgreSQL)
```

### 17.4 Security Architecture

| Layer | Mechanism |
|-------|-----------|
| Authentication | JWT (jsonwebtoken) + Argon2id password hashing |
| MFA | TOTP + WebAuthn (passkeys via @simplewebauthn) |
| Authorization | RBAC with role-based access control |
| WAF | Upstash rate limiting + CSP headers |
| Data Protection | PII redaction (src/server/security/piiScrubber.ts) |
| Audit Trail | GDPR/HIPAA-compliant audit logging |
| Secret Management | Secret guard + environment validation |
| Tenant Isolation | Schema-level tenant isolation |

### 17.5 Database Schema (Drizzle ORM)

**80+ tables** across domains:

- **Content** — procedures, services, news, staff, testimonials, FAQ
- **Pricing** — price catalog, doctor overrides, packages
- **SEO** — locations, location-faq, indexation status, duplicate content groups
- **Booking** — consultations, appointments, patient records
- **Analytics** — visits, events, conversion tracking
- **Auth** — users, roles, permissions, sessions, WebAuthn credentials
- **AI** — evolution signals, agent profiles, action log
- **Settings** — tenant config, branding, theme engine
- **Medical Travel** — travel dossiers, concierge data

### 17.6 API Layer

**186+ REST endpoints** organized by domain:

| Domain | Prefix | Examples |
|--------|--------|---------|
| Admin | `/api/admin/*` | users, settings, dashboard |
| Auth | `/api/auth/*` | login, register, webauthn, totp |
| Content | `/api/content/*` | procedures, services, news, staff |
| Pricing | `/api/pricing/*` | catalog, packages, overrides |
| Booking | `/api/bookings/*` | consultations, appointments |
| SEO | `/api/seo/*` | sitemap, schema, locations |
| AI | `/api/ai/*` | agents, generation, evolution |
| Gallery | `/api/gallery/*` | images, albums, media |
| Analytics | `/api/analytics/*` | dashboard, reports, metrics |
| Medical Travel | `/api/medical-travel/*` | dossiers, concierge |
| i18n | `/api/i18n/*` | translations, locales |

### 17.7 i18n Strategy (next-intl)

- **3 languages**: Polish (pl), English (en), German (de)
- **Locale routing**: `/[locale]/` prefix with next-intl
- **International SEO**: Country-market route group `/(country-markets)/` serves English root-level URLs
- **Server Components**: i18n integrated with RSC via next-intl's server-side functions

### 17.8 3D & Visualization (Three.js)

- **Lazy-loaded**: All 3D content excluded from critical path
- **GLTF pipeline**: `.gltf` → `.glb` optimization with @gltf-transform/cli
- **R3F**: @react-three/fiber 9.5 + Drei for declarative Three.js
- **Quality modes**: Adaptive quality based on device capability

### 17.9 Design System

```
src/design-system/
├── tokens/        # Color, typography, spacing, shadow tokens
├── primitives/    # Button, Input, Card, Modal base components
├── components/    # Composed patterns (Header, Footer, Navigation)
├── motion/        # Framer Motion presets, microinteractions
├── a11y/          # Accessibility utilities, WCAG AAA helpers
└── theme/         # Theme engine and brand configuration
```

**Principles:**
- 4px/8px base grid system
- WCAG AAA compliance (contrast > 7:1 on consultation/pricing surfaces)
- Glassmorphism aesthetic with DESIGN.md token enforcement
- `duration-200 ease-in-out` microinteractions
- Medical-safe copy: no guarantees, no diagnosis, variability-aware language

### 17.10 DevOps & CI/CD

| Concern | Tooling |
|---------|---------|
| Package Manager | pnpm 10.x with workspace protocol |
| Linting | ESLint 9.x + Prettier 3.x |
| Type Checking | TypeScript 5.9 strict (`tsc --noEmit`) |
| Testing | Vitest (unit) + Playwright (E2E) |
| Performance | Lighthouse CI, bundle analysis |
| Bundle Analysis | @next/bundle-analyzer + size-limit |
| Database Migrations | Drizzle Kit (generate → migrate → validate) |
| Validation | `npm run db:lint`, `npm run db:validate` |

### 17.11 ALIEN PROJECT — Mesh Integration

The ALIEN PROJECT web application serves as the frontend and API layer for the 31-System Mesh:

```
┌──────────────────────────────────────────────────────────┐
│              ALIEN PROJECT (Web Application)             │
│  ┌─────────────┐  ┌──────────────┐  ┌────────────────┐  │
│  │  Next.js 16  │  │  Drizzle ORM │  │  186+ REST API │  │
│  │  App Router  │  │  PostgreSQL  │  │  endpoints     │  │
│  └──────┬──────┘  └──────┬───────┘  └───────┬────────┘  │
│         │                │                   │           │
│         └────────────────┴───────────────────┘           │
│                          │                                │
│                          ▼                                │
│              ┌─────────────────────┐                      │
│              │   31-System Mesh    │                      │
│              │  (ALIEN - Python)    │                      │
│              │  Agent Orchestration│                      │
│              │  Skill Registry     │                      │
│              │  Evolution Engine   │                      │
│              └─────────────────────┘                      │
└──────────────────────────────────────────────────────────┘
```

### 17.12 Key Architecture Decisions

- **Server Components by default** — client components only when interactivity required
- **Strict TypeScript** — no `any`, full type safety across the stack
- **Drizzle ORM** over Prisma — lighter, SQL-first, no code generation overhead
- **Neon serverless PostgreSQL** — auto-scaling, branching for preview deployments
- **next-intl** — RSC-native i18n with minimal runtime overhead
- **Modular middleware** — each middleware unit independently composable and tenant-aware
- **Lazy 3D** — Three.js never in critical path, quality-mode adaptive loading

---

## 18. Native iOS Application Architecture (ALIEN iOS)

> **Version:** 2026.07.19-v1  
> **Status:** Foundation Design  
> **Stack:** Swift 6 + SwiftUI 6 + Clean Architecture + MVVM  
> **Canonical Layer:** `anonLayer` — Multi-Platform Application Layer  
> **Purpose:** Transform ALIEN from web-singularity to multitask-native by adding a full native iOS client that shares backend with the existing web application.

### 18.1 Architecture Overview

The ALIEN iOS app is a **native SwiftUI application** following **Clean Architecture + MVVM** with Swift Concurrency throughout. It is a full native client consuming the same REST API as the web application, adding platform-native capabilities (push notifications, biometric auth, offline storage, maps, payments).

```
┌──────────────────────────────────────────────────────────────────┐
│                     ALIEN iOS (SwiftUI)                           │
│                                                                   │
│  ┌─────────┐  ┌──────────┐  ┌───────────┐  ┌────────────────┐   │
│  │  Views  │  │ViewModels│  │ UseCases  │  │ Repositories   │   │
│  │ (SwiftUI)│  │ @Observable│  │ (Protocols)│  │ (Implementations)│   │
│  └────┬────┘  └────┬─────┘  └─────┬─────┘  └───────┬────────┘   │
│       │            │              │                 │             │
│       └────────────┴──────────────┴─────────────────┘             │
│                            │                                      │
│                            ▼                                      │
│                   ┌────────────────┐                             │
│                   │   DI Container │ (Swift Dependencies)        │
│                   └────────────────┘                             │
└──────────────────────────────────────────────────────────────────┘
         │                       │                        │
         ▼                       ▼                        ▼
┌─────────────────┐   ┌──────────────────┐   ┌────────────────────┐
│  API Layer       │   │  Local Storage   │   │  Platform Native   │
│  URLSession      │   │  SwiftData       │   │  Keychain + SE     │
│  async/await     │   │  + Cache        │   │  MapKit, APNs      │
└────────┬────────┘   └──────────────────┘   │  Stripe SDK         │
         │                                     └────────────────────┘
         ▼
┌──────────────────────────────────────────────────────────────────┐
│                   41-Mesh Backend (shared)                        │
│  Next.js 16 API Routes (186+ endpoints) — same DB, same auth     │
│  + New: /api/auth/* endpoints for native OAuth2 PKCE flow        │
│  + New: /api/push/* endpoints for APNs device token registration │
└──────────────────────────────────────────────────────────────────┘
```

### 18.2 Technology Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| Language | Swift 6 | Native performance, strict safety |
| UI Framework | SwiftUI 6 | Declarative, adaptive, iOS 19+ |
| Architecture | Clean Architecture + MVVM | Separation of concerns, testability |
| Async Runtime | Swift Concurrency (`async/await`, `Actors`) | Structured concurrency, thread safety |
| Dependency Injection | [Swift Dependencies](https://github.com/pointfreeco/swift-dependencies) | Register-Resolve pattern, testable mocks |
| Networking | `URLSession` + `async/await` | Native HTTP client, Codable serialization |
| Local Database | SwiftData | Declarative models, persistent storage |
| Secure Storage | Keychain + Secure Enclave | Token storage, biometric keys |
| Maps | Apple MapKit | Locations, directions, annotations |
| Payments | Stripe SDK (`stripe-ios`) | Payment sheets, Apple Pay |
| Push | Apple Push Notification Service | Remote notifications via APNs |
| Caching | `URLCache` + SwiftData + Kingfisher | Image caching, response caching |
| Logging | OSLog (Unified Logging) | Structured logging, privacy redaction |
| Testing | XCTest + Swift Testing | Unit, integration, UI tests |
| Minimum Target | iOS 18+ | Latest SwiftUI + Swift 6 features |

### 18.3 Clean Architecture Layers

```
┌──────────────────────────────────────────────────────────────────────┐
│                        Presentation Layer                             │
│  ┌──────────────┐  ┌──────────────┐  ┌───────────────────────────┐  │
│  │ SwiftUI Views│  │  @Observable │  │  ViewModifiers           │  │
│  │ (Screens,    │  │  ViewModels  │  │  (Animations, Layout)    │  │
│  │  Components) │  │  (State)     │  └───────────────────────────┘  │
│  └──────────────┘  └──────┬───────┘                                  │
│                            │ binds                                    │
├────────────────────────────┼─────────────────────────────────────────┤
│                        Domain Layer                                   │
│  ┌──────────────┐  ┌──────┴───────┐  ┌───────────────────────────┐  │
│  │  Entities    │  │  UseCases    │  │  Repository Protocols     │  │
│  │  (Models)    │  │  (Business)  │  │  (Domain Contracts)      │  │
│  └──────────────┘  └──────────────┘  └───────────────────────────┘  │
│                                                                       │
├──────────────────────────────────────────────────────────────────────┤
│                         Data Layer                                    │
│  ┌────────────────┐  ┌────────────────┐  ┌───────────────────────┐  │
│  │  Repository    │  │  Remote Data   │  │  Local Data Source    │  │
│  │  Implementations│  │  Source (API)  │  │  (SwiftData, Cache)  │  │
│  └────────────────┘  └────────────────┘  └───────────────────────┘  │
└──────────────────────────────────────────────────────────────────────┘
```

**Dependency Rule:** Dependencies point inward. Presentation depends on Domain. Data depends on Domain. Domain depends on nothing.

### 18.4 Project Structure

```
ios/
├── ALIEN.xcodeproj
├── ALIEN/
│   ├── ALIENApp.swift                    # App entry point, DI registration
│   ├── AppDelegate.swift                  # APNs registration, lifecycle
│   ├── Info.plist                         # Configuration, entitlements
│   │
│   ├── Presentation/
│   │   ├── App/
│   │   │   ├── RootView.swift            # TabView + navigation router
│   │   │   ├── NavigationRouter.swift    # Deep-link coordinator
│   │   │   └── AppState.swift            # Global app state (auth, etc.)
│   │   ├── Features/
│   │   │   ├── Auth/                     # Login, register, MFA screens
│   │   │   ├── Home/                     # Dashboard, featured content
│   │   │   ├── Events/                   # Event list, detail, map
│   │   │   ├── Artists/                  # Artist profiles, gallery
│   │   │   ├── Mixes/                    # Audio player, playlist
│   │   │   ├── Booking/                  # Consultation booking flow
│   │   │   ├── Payments/                 # Stripe payment sheets
│   │   │   ├── Profile/                  # User profile, settings
│   │   │   └── Map/                      # MapKit locations browser
│   │   ├── Components/                   # Reusable SwiftUI views
│   │   │   ├── Buttons, Cards, Lists
│   │   │   ├── Loaders, EmptyState
│   │   │   ├── MediaPlayer               # Audio player controls
│   │   │   └── MapAnnotation              # Custom map markers
│   │   └── Modifiers/                    # ViewModifiers, animations
│   │
│   ├── Domain/
│   │   ├── Entities/                     # Domain models (Codable)
│   │   │   ├── User.swift
│   │   │   ├── Event.swift
│   │   │   ├── Artist.swift
│   │   │   ├── Mix.swift
│   │   │   └── Booking.swift
│   │   ├── UseCases/                     # Business logic protocols
│   │   │   ├── AuthUseCase.swift
│   │   │   ├── EventUseCase.swift
│   │   │   ├── ArtistUseCase.swift
│   │   │   ├── MixUseCase.swift
│   │   │   └── BookingUseCase.swift
│   │   └── RepositoryProtocols/          # Domain contracts
│   │       ├── AuthRepositoryProtocol.swift
│   │       ├── EventRepositoryProtocol.swift
│   │       ├── ArtistRepositoryProtocol.swift
│   │       ├── MixRepositoryProtocol.swift
│   │       └── BookingRepositoryProtocol.swift
│   │
│   ├── Data/
│   │   ├── Repositories/                 # Concrete implementations
│   │   │   ├── AuthRepository.swift
│   │   │   ├── EventRepository.swift
│   │   │   ├── ArtistRepository.swift
│   │   │   ├── MixRepository.swift
│   │   │   └── BookingRepository.swift
│   │   ├── Remote/
│   │   │   ├── APIClient.swift           # URLSession + async/await
│   │   │   ├── APIEndpoint.swift         # Endpoint definitions
│   │   │   ├── APIDTOs.swift             # Request/response DTOs
│   │   │   └── APIError.swift            # Error handling
│   │   ├── Local/
│   │   │   ├── SwiftDataModels.swift     # @Model definitions
│   │   │   ├── LocalDataSource.swift     # SwiftData CRUD operations
│   │   │   └── CacheManager.swift        # URLCache + image cache
│   │   └── DTOs/                         # Data transfer objects
│   │       ├── AuthDTOs.swift
│   │       ├── EventDTOs.swift
│   │       └── PaginationDTO.swift
│   │
│   ├── Services/
│   │   ├── AuthService.swift             # JWT management, token refresh
│   │   ├── KeychainManager.swift         # Keychain + Secure Enclave
│   │   ├── PushNotificationService.swift # APNs registration + handling
│   │   ├── LocationService.swift         # CLLocationManager wrapper
│   │   ├── PaymentService.swift          # Stripe SDK integration
│   │   ├── MapService.swift              # MapKit + CLGeocoder
│   │   └── DeepLinkService.swift         # Universal link handling
│   │
│   ├── DI/
│   │   └── Dependencies.swift            # Swift Dependencies registration
│   │
│   ├── Extensions/
│   │   ├── Bundle+Info.swift             # Config plist access
│   │   ├── Data+Codable.swift            # JSON encoding/decoding
│   │   ├── Date+Formatters.swift         # Locale-aware date formatting
│   │   └── View+Inspect.swift            # Debug utilities
│   │
│   ├── Resources/
│   │   ├── Assets.xcassets               # App icons, colors, images
│   │   ├── Localization/                 # .stringsdict, .xcstrings
│   │   │   ├── en.lproj/
│   │   │   ├── pl.lproj/
│   │   │   └── de.lproj/
│   │   └── LaunchScreen.storyboard
│   │
│   └── Config/
│       ├── Environment.swift             # Dev/staging/prod config
│       └── Secrets.swift                 # API keys (via xcconfig)
│
├── ALIENWidget/                           # iOS Widget Extension
│   └── UpcomingEventWidget.swift
├── ALIENWatch/                            # watchOS companion app
│   └── (watchOS-specific views)
│
├── ALIENUITests/                          # XCUITest suite
├── ALIENUnitTests/                        # XCTest + Swift Testing
│   ├── DomainTests/                       # UseCase unit tests
│   ├── DataTests/                         # Repository + API tests
│   └── PresentationTests/                 # ViewModel tests
│
├── Configuration/
│   ├── Debug.xcconfig
│   ├── Staging.xcconfig
│   └── Release.xcconfig
│
├── fastlane/
│   ├── Fastfile                           # TestFlight, App Store lanes
│   ├── Appfile
│   ├── Matchfile                          # Code signing
│   └── Deliverfile
│
├── Package.swift                          # SPM dependencies
├── project.yml                            # XcodeGen manifest (optional)
└── Entitlements.plist                     # Capabilities
```

### 18.5 Data Flow Architecture

```
User Action (tap, swipe, pull-to-refresh)
    │
    ▼
View (SwiftUI) ──binds──▶ ViewModel (@Observable)
                            │
                            ▼
                        UseCase (Domain Layer)
                            │
                            ├──▶ Repository Protocol (injected via DI)
                            │
                            ▼
                    Repository Implementation
                            │
                    ┌───────┴───────┐
                    ▼               ▼
            Local Source        Remote Source
            (SwiftData)        (URLSession API)
                    │               │
                    ▼               ▼
            Cache-First         Fetch API
            Return cached       → Parse Codable
            → Refresh bg       → Update SwiftData
            → Notify VM        → Notify VM
```

**Offline-First Strategy:**

1. ViewModel requests data from UseCase
2. UseCase calls Repository
3. Repository first checks SwiftData local cache
4. If cached data exists, return immediately (instant UI)
5. Fetch fresh data from API in background
6. On success, update SwiftData + notify ViewModel
7. On failure (offline), return cached data with stale indicator
8. Seed initial data from bundled JSON on first launch

### 18.6 Authentication & Security Architecture

```
┌────────────────────────────────────────────────────────────────────┐
│                        Authentication Flow                         │
│                                                                    │
│  [Login Screen]                                                    │
│       │ (email + password)                                         │
│       ▼                                                            │
│  AuthViewModel.login()                                              │
│       │                                                            │
│       ▼                                                            │
│  AuthUseCase.login()                                                │
│       │                                                            │
│       ▼                                                            │
│  AuthRepository.login(email, password)                               │
│       │                                                            │
│       ▼                                                            │
│  POST /api/auth/login { email, password, device_id }                │
│       │                                                            │
│       ▼                                                            │
│  Server → validate → return { access_token, refresh_token }         │
│       │                                                            │
│       ▼                                                            │
│  KeychainManager.store(accessToken, refreshToken)                   │
│    └── kSecAttrAccessible = .whenUnlockedThisDeviceOnly             │
│    └── kSecUseDataProtectionKeychain = true                         │
│       │                                                            │
│       ▼                                                            │
│  AppState.isAuthenticated = true → RootView switches to main tabs   │
└────────────────────────────────────────────────────────────────────┘
```

| Layer | Mechanism |
|-------|-----------|
| Token Storage | Keychain with Secure Enclave biometric binding |
| Biometric Auth | `LAContext` + `SecAccessControl` (Face ID / Touch ID) |
| Token Refresh | Automatic via URLSession interceptor pattern |
| Certificate Pinning | `URLSessionDelegate` → `didReceive challenge` → pinned SPKI hashes |
| App Attest | Device attestation via App Attest Service |
| JWT Verification | Server-side only; client stores opaque tokens |
| PII Redaction | OSLog `privacy` annotations; server-side PII scrubber |
| Network Security | ATS enabled (NSAppTransportSecurity) |
| Data Protection | SwiftData stored in `NSFileProtectionComplete` |
| Jailbreak Detection | `FileManager` checks for Cydia, sandbox violations |
| Runtime Integrity | `ptrace(PT_DENY_ATTACH, ...)` for debugger detection |

### 18.7 Dependency Injection (Swift Dependencies)

```swift
// DI/Dependencies.swift

import Dependencies

extension DependencyValues {
    var apiClient: APIClient { self[APIClientKey.self] }
    var authRepository: AuthRepositoryProtocol { self[AuthRepositoryKey.self] }
    var eventRepository: EventRepositoryProtocol { self[EventRepositoryKey.self] }
    var keychainManager: KeychainManager { self[KeychainManagerKey.self] }
    var pushNotificationService: PushNotificationService { self[PushNotificationServiceKey.self] }
    var locationService: LocationService { self[LocationServiceKey.self] }
    var paymentService: PaymentService { self[PaymentServiceKey.self] }
}

// Auto-register at app launch
@main
struct ALIENApp: App {
    init() {
        DependencyRegistration.registerAll()
    }
    // ...
}
```

**Testability:** Tests override `DependencyValues` with mock implementations:

```swift
let mockRepo = MockAuthRepository()
let testState = withDependencies {
    $0.authRepository = mockRepo
} operation: {
    AuthViewModel()
}
```

### 18.8 iOS-Specific Capabilities

| Capability | Implementation | Backend Requirement |
|-----------|---------------|-------------------|
| **Push Notifications** | `UNUserNotificationCenter` + APNs token → POST `/api/push/register` | New `/api/push/*` endpoints, APNs certificate |
| **Apple Pay** | `PKPaymentAuthorizationController` + Stripe SDK | Stripe Apple Pay configuration |
| **Maps & Locations** | `MKMapView` + `CLLocationManager` + `MKLocalSearch` | Geocoded venue data from API |
| **Face ID / Touch ID** | `LAContext.evaluatePolicy(.deviceOwnerAuthenticationWithBiometrics)` | Device-bound session support |
| **Universal Links** | Associated Domains entitlement + `application(_:continue:restorationHandler:)` | `apple-app-site-association` file on server |
| **Widgets** | WidgetKit timeline provider for upcoming events | Calendar endpoint |
| **watchOS** | WKConnectivity + Watch Connectivity session | Shared API models |
| **Audio Streaming** | `AVPlayer` + `MPNowPlayingInfoCenter` + Remote Command Center | Mix streaming endpoint |
| **Offline Mode** | SwiftData + background URLSession for sync | Etag-based conditional requests |
| **Stripe Payments** | `STPAPIClient` + `STPPaymentContext` + Apple Pay | Payment intent endpoint |

### 18.9 Networking Layer (URLSession + async/await)

```swift
// Data/Remote/APIClient.swift

actor APIClient {
    private let session: URLSession
    private let baseURL: URL
    private let decoder: JSONDecoder

    func request<T: Decodable>(
        _ endpoint: APIEndpoint,
        as type: T.Type
    ) async throws -> T {
        var request = URLRequest(url: baseURL.appendingPathComponent(endpoint.path))
        request.httpMethod = endpoint.method.rawValue
        request.setValue("application/json", forHTTPHeaderField: "Content-Type")

        // Attach JWT from Keychain
        if let token = try? await keychainManager.getAccessToken() {
            request.setValue("Bearer \(token)", forHTTPHeaderField: "Authorization")
        }

        // Encode body
        if let body = endpoint.body {
            request.httpBody = try JSONEncoder().encode(body)
        }

        let (data, response) = try await session.data(for: request)

        // Auto-refresh on 401
        guard let httpResponse = response as? HTTPURLResponse else {
            throw APIError.invalidResponse
        }

        switch httpResponse.statusCode {
        case 200...299:
            return try decoder.decode(T.self, from: data)
        case 401:
            try await refreshTokens()
            return try await request(endpoint, as: type) // Retry
        case 429:
            throw APIError.rateLimited
        default:
            throw APIError.serverError(httpResponse.statusCode)
        }
    }
}
```

### 18.10 Local Database (SwiftData Models)

```swift
// Data/Local/SwiftDataModels.swift

import SwiftData

@Model
final class EventModel {
    @Attribute(.unique) var id: Int
    var title: String
    var description: String?
    var date: Date
    var location: String?
    var latitude: Double?
    var longitude: Double?
    var imageURL: URL?
    var isFavorite: Bool
    var lastSynced: Date

    init(id: Int, title: String, date: Date) {
        self.id = id
        self.title = title
        self.date = date
        self.lastSynced = .now
    }
}

@Model
final class ArtistModel {
    @Attribute(.unique) var id: Int
    var name: String
    var bio: String?
    var imageURL: URL?
    var genre: String?
    var isFavorite: Bool
    var lastSynced: Date
}

@Model
final class MixModel {
    @Attribute(.unique) var id: Int
    var title: String
    var artistName: String
    var audioURL: URL
    var duration: TimeInterval
    var lastPlayedPosition: Double?
    var lastSynced: Date
}

@Model
final class CachedResponse {
    @Attribute(.unique) var endpoint: String
    var data: Data
    var lastUpdated: Date
    var expiresAt: Date
}
```

### 18.11 Gap Analysis: Web → Native iOS Migration

| Web Feature | iOS Equivalent | Effort | Priority |
|------------|---------------|--------|----------|
| Next.js API client | `APIClient` (URLSession) | 3 days | P0 |
| React Query cache | SwiftData + URLCache | 5 days | P0 |
| Zustand stores | `@Observable` ViewModels | 5 days | P0 |
| Framer Motion animations | SwiftUI `withAnimation`, `matchedGeometryEffect` | 3 days | P0 |
| TailwindCSS design | SwiftUI modifiers (custom `.cardStyle()`, etc.) | 5 days | P0 |
| i18n (next-intl) | `.xcstrings` + String Catalogs | 2 days | P0 |
| Auth (JWT) | Keychain + LAContext | 5 days | P0 |
| Stripe payments | `stripe-ios` + Apple Pay | 5 days | P1 |
| MapKit locations | `MKMapView` + annotations | 3 days | P1 |
| Push notifications | APNs + UNUserNotificationCenter | 5 days | P1 |
| Audio streaming | AVPlayer + NowPlaying + RemoteControl | 5 days | P1 |
| Offline support | SwiftData + background sync | 7 days | P1 |
| Universal Links | Associated Domains + deep link router | 3 days | P2 |
| Widgets | WidgetKit (upcoming events) | 3 days | P2 |
| watchOS app | WatchKit + WKConnectivity | 7 days | P2 |
| Three.js 3D graphics | SceneKit / Metal (simplified) | 10 days | P3 |
| CSS glitch effects | SpriteKit particle effects | 5 days | P3 |
| SEO infrastructure | **Discard** (web-only) | 0 days | — |

**Overall Reusability:** ~45% of the web codebase logic is portable (API contracts, business logic, data shapes). ~35% needs adaptation (state management patterns → MVVM, animations → SwiftUI). ~20% must be rewritten or discarded (CSS/Three.js rendering, web-only middleware, SEO).

### 18.12 Implementation Roadmap

| Phase | Duration | Deliverables |
|-------|----------|-------------|
| **Phase 1: Foundation** | Weeks 1-3 | Xcode project, DI registration, APIClient, KeychainManager, SwiftData schema, Auth flow (login/register), NavigationRouter |
| **Phase 2: Core Screens** | Weeks 4-6 | Home, Events list/detail, Artists list/detail, Mix player, SwiftData offline cache, pull-to-refresh |
| **Phase 3: Platform Features** | Weeks 7-9 | Push notifications (APNs), MapKit venues, Stripe payments + Apple Pay, universal links, widgets |
| **Phase 4: Polish & Distribution** | Weeks 10-12 | Animations, accessibility (VoiceOver), Fastlane CI/CD, TestFlight beta, App Store submission |

### 18.13 Architecture Decisions

**ADR-006: Native SwiftUI over React Native/Expo**

**Decision:** Build native SwiftUI iOS app instead of cross-platform React Native (Expo).

**Rationale:**
- Full access to Swift 6 concurrency features and SwiftData
- Native SwiftUI animations at 120 Hz ProMotion
- Direct integration with Keychain, Secure Enclave, MapKit, WidgetKit, watchOS
- Better Apple Pay and APNs integration (lower latency)
- Smaller binary size (no JS engine overhead)

**Consequences:**
- Separate codebase from Android (no code sharing)
- Longer initial development time vs Expo
- Must maintain iOS team with Swift expertise

**ADR-007: Clean Architecture + MVVM over MVC or VIPER**

**Decision:** Use Clean Architecture layered over MVVM, not MVC or VIPER.

**Rationale:**
- Separates UI (Presentation), Business (Domain), and Infrastructure (Data)
- UseCases are testable in isolation
- Swift Dependencies enables clean DI and mock injection
- MVVM is SwiftUI-native (no Coordinator boilerplate)

**Consequences:**
- More files and layers than MVC
- Learning curve for team unfamiliar with Clean Architecture

**ADR-008: Swift Dependencies over manual DI or Swinject**

**Decision:** Use [pointfree.co/swift-dependencies](https://github.com/pointfreeco/swift-dependencies) for DI.

**Rationale:**
- Macro-based registration (compile-time safe)
- Built-in test overrides via `withDependencies`
- No runtime crashes from missing registrations
- Lightweight — no runtime reflection

**Consequences:**
- Dependency on PointFree library
- Macro expansion can slow compilation

**ADR-009: SwiftData over CoreData or GRDB**

**Decision:** Use SwiftData for local persistence.|

**Rationale:**
- Swift-native `@Model` macros (no `.xcdatamodeld` files)
- Native async/await with `modelContext`
- Automatic iCloud sync support
- Less boilerplate than CoreData

**Consequences:**
- iOS 17+ minimum deployment target
- Less mature than CoreData for complex migrations
- No multi-window managed object context (single-window SwiftUI)

**ADR-010: URLSession + async/await over Alamofire**

**Decision:** Use native URLSession with Swift Concurrency.

**Rationale:**
- Zero external dependencies
- Full async/await support (Swift 6 native)
- Custom delegate for certificate pinning
- Smaller binary, faster compile times

**Consequences:**
- No automatic retry/backoff (must implement manually)
- No built-in request logging (use OSLog)

### 18.14 Integration with 41-System Mesh

```
┌─────────────────────────────────────────────────────────────────────┐
│                     ALIEN 41-System Mesh                             │
│                                                                    │
│  COGNITIVE ──▶ INFRASTRUCTURE ──▶ GROWTH ──▶ POLISH                │
│       │              │                           │                  │
│       ▼              ▼                           ▼                  │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │                    ORCHESTRATOR (S21)                       │   │
│  └─────────────────────────────────────────────────────────────┘   │
│       │                                                           │
│       ▼                                                           │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │              HERMES ENHANCEMENT (S32–37)                    │   │
│  └─────────────────────────────────────────────────────────────┘   │
│       │                                                           │
│       ▼                                                           │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │           CRAWLER CAPABILITY WAVE (S38–41)                  │   │
│  └─────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────┘
                              │
                              ▼ (REST API via Cloudflare/Next.js)
┌─────────────────────────────────────────────────────────────────────┐
│                     ALIEN iOS (Native Client)                      │
│  ┌─────────────┐  ┌─────────────┐  ┌──────────────────────────┐   │
│  │ Presentation│  │   Domain    │  │   Data Layer             │   │
│  │ (SwiftUI)   │  │  (UseCases) │  │  (API + SwiftData)      │   │
│  └─────────────┘  └─────────────┘  └──────────────────────────┘   │
│              │              │               │                      │
│              └──────────────┴───────────────┘                      │
│                           │                                         │
│                    ┌──────┴──────┐                                  │
│                    │  Platform   │                                  │
│                    │  Native     │                                  │
│                    │  (Keychain, │                                  │
│                    │   MapKit,   │                                  │
│                    │   APNs,     │                                  │
│                    │   Stripe,   │                                  │
│                    │   Apple Pay)│                                  │
│                    └─────────────┘                                  │
└─────────────────────────────────────────────────────────────────────┘
```

**Mesh Systems leveraged by iOS app:**

| Mesh System | iOS Consumer | Notes |
|------------|-------------|-------|
| S2: Dynamic Skill Registry | Content discovery | Feed personalization via skill routing |
| S7: Persistent Memory | SwiftData sync | Session memory across devices |
| S24: Knowledge Graph | Search & recommendations | Graph-based artist/event discovery |
| S8: Security & Compliance | Auth, PII, audit | Token management, audit trail |
| S10: Performance Optimizer | Caching strategy | Cache headers, budget hints |
| S12: CRO | Booking funnel | Funnel-optimized consultation flow |
| S13: Content Quality | Display rendering | Copy validation, medical-safe text |
| S17: Accessibility | VoiceOver | WCAG AAA enforcement metadata |
| S11: UX Polish | Microinteractions | Animation timing, HIG compliance |
| S23: Event Mesh | Real-time updates | Push notifications via event bus bridge |
| S28: Durable Workflow | Offline sync | Background task reconciliation |
| S37: Gateway | Messaging | In-app chat integration |
| S38: Web Crawl Engine | Content discovery | Crawled content ingestion |
| S39: Deep Crawl Traversal | Research | Multi-hop research workflows |
| S40: Content Extraction | Display rendering | Markdown rendering, schema extraction |
| S41: Crawl Source Intelligence | SEO | Source-freshness for programmatic SEO |
| S43: Design DNA Extraction | Design system | Reference → 223-field DNA JSON profile (tokens/style/effects) |
| S44: Visual Effects Rendering | UI rendering | DNA JSON + content → HTML/CSS/JS with WebGL/shaders/particles |

### 18.15 Required Backend Changes

The existing web backend requires these additions to support the native iOS client:

| Priority | Endpoint | Purpose |
|----------|----------|---------|
| P0 | `POST /api/auth/login` | Email/password login, returns JWT pair |
| P0 | `POST /api/auth/register` | User registration |
| P0 | `POST /api/auth/refresh` | Refresh token rotation |
| P0 | `POST /api/auth/logout` | Invalidate session, revoke tokens |
| P0 | `GET /api/auth/me` | Current user profile |
| P1 | `POST /api/auth/device` | Register device-bound session |
| P1 | `POST /api/push/register` | Register APNs device token |
| P1 | `DELETE /api/push/register` | Unregister device token |
| P2 | `GET /api/events/upcoming` | Calendar events for widgets |
| P2 | `GET /api/mixes/stream/:id` | Audio streaming with Range headers |
| P2 | `POST /api/payments/intent` | Stripe payment intent creation |
| P2 | `.well-known/apple-app-site-association` | Universal link verification |
| P3 | `GET /api/analytics/events` | User event tracking endpoint |

### 18.16 Distribution & CI/CD

```
┌──────────────┐     ┌─────────────────┐     ┌──────────────────┐
│  Developer    │────▶│  GitHub Actions  │────▶│  TestFlight      │
│  Xcode 16     │     │  (macOS runner) │     │  (Internal beta) │
└──────────────┘     └─────────────────┘     └──────────────────┘
                           │                           │
                           ▼                           ▼
                     ┌──────────────┐          ┌──────────────────┐
                     │  Fastlane    │          │  App Store       │
                     │  Build + Sign│          │  (Public release)│
                     └──────────────┘          └──────────────────┘
```

| Stage | Tool | Config File |
|-------|------|-------------|
| Dependency resolution | SPM | `Package.swift` |
| Code signing | Fastlane Match | `fastlane/Matchfile` |
| Build | Xcode 16 CLI | `fastlane/Fastfile` |
| Beta distribution | TestFlight + Fastlane | `fastlane/Deliverfile` |
| App Store submission | App Store Connect API | — |
| CI runner | GitHub Actions (macOS-16) | `.github/workflows/ios-*` |
| Versioning | `agvtool` | `Info.plist` |

### 18.17 Minimum Viable Product (MVP) Scope

**P0 — Required for v1.0:**

- Email/password auth with JWT stored in Keychain
- Home feed with upcoming events (SwiftUI List + pull-to-refresh)
- Event detail screen with MapKit venue annotation
- Artist profiles with gallery
- Mix audio player (AVPlayer) with lock screen controls
- Offline-first SwiftData caching for all content
- Basic SwiftUI design system matching web tokens
- Dark/light mode support

**P1 — v1.1:**

- Push notifications (APNs) for event reminders
- Stripe payment sheets + Apple Pay for bookings
- Face ID / Touch ID biometric unlock
- Universal Links from web to app
- iOS Widget (upcoming events)
- Search with autocomplete

**P2 — v2.0:**

- watchOS companion app
- iCloud sync for favorites
- Background audio playback
- Accessibility (VoiceOver, Dynamic Type)
- 3D/SceneKit visualization (simplified web 3D replacement)

---


