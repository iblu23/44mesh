# ALIEN 44-System Mesh — Knowledge Graph Summary

**Generated:** 2026-07-28 | **Updated:** Phase 5 complete — real graph stats from `/graphify . --update` (first full build)
**Scope:** `/home/iblu/BLUSHOP/44mesh` (the canonical 44-mesh repository)
**Graph data:** `graphify-out/graph.json` (10,790 nodes · 55,740 edges · 99 communities) · `graphify-out/GRAPH_REPORT.md` (41 KB audit report) · `graphify-out/graph.html` (interactive viz, 127 community-level aggregated nodes)
**Note:** Run `/graphify . --update` after any `ALIEN.py` or `runtime/` change to refresh the graph.

---

# 🚀 MESH ROAD MAP (Quick Reference)

## HIGH-LEVEL ARCHITECTURE

```
44-mesh (44 subsystems, 8 clusters, 168 agents, 903 skills, 2,016 slots)
├── ALIEN.py              → Master launcher — single Python 3 entry point (~463 KB)
├── runtime/              → Python runtime — 57+ modules (core mesh engine)
│     ├── interfaces.py        Cluster, SystemId, Result[T,E], Subsystem ABC
│     ├── events.py            Cluster-isolated event bus
│     ├── bootstrap.py         Runtime entry point, wires all modules
│     ├── kernel/              System 22 (lifecycle FSM, policy gates, quotas)
│     ├── event_mesh/          System 23 (publisher, store, replay, DLQ)
│     ├── memory/              Systems 7 + 33 (session, compression, 256D, PII scrub, FTS5)
│     ├── orchestration/       System 3 (router, planner, scheduler, aggregator)
│     ├── model_router/        System 26 (16 providers, capability scoring)
│     ├── knowledge/           System 24 (schema, enrichment, retrieval, reasoning)
│     ├── security/            System 8 (credential vault, secret mgmt, PII redaction)
│     ├── self_evolution/      System 25 (learning signals, agent ranking)
│     ├── agents/              16 agent types (engineering, performance, planner, RAG, …)
│     ├── workflow/            System 28 (durable workflow, state machines, checkpoints)
│     ├── repository/          System 27 (AST, symbol index, dependency graph)
│     ├── growth/  ux/  deployment/  hermes/  execution/
│     ├── crawler_wave/        Systems 38–41 (crawl4AI port)
│     ├── design_dna/          Systems 43–44 (design-dna port)
│     └── bridge/              System 42 (skill_agent_map.json, 305+ mappings)
├── alien-systems/         → 44 per-system implementation directories (system-NN-<slug>/)
├── alien-infrastructure/  → TS/Python infra (db, validation, mcp, plugin, cron, gateway, api)
├── mesh-{core,flow,agents,tools,skills,memory,knowledge,governance,observability}/
├── ai-config/             → Canonical AI/IDE config (single source of truth)
├── skills/                → skills.json (903 skills, 256D embeddings) + skill-to-system-map.json
├── core/                  → Shared Python utilities (embeddings, logging)
├── orchestrator/          → Polish conductor entry point
├── db/                    → Session state (JSON persistence)
└── obsidian-second-brain/ → 44-command AI-first vault research toolkit
```

## KEY DIRECTORIES

| Directory | Purpose |
|-----------|---------|
| `/ALIEN.py` | Master launcher — all 44 subsystems, single Python entry point |
| `/runtime` | Python mesh engine — 57+ modules across all 8 clusters |
| `/alien-systems` | 44 per-system implementation directories (`system-NN-<slug>/`) |
| `/alien-infrastructure` | TS/Python infra: db, validation, mcp-integration, plugin-system, messaging-gateway, cron-scheduler, context-compression, api |
| `/mesh-*` | TS core packages (@44mesh/core, @decorators, agents, tools, skills, memory, knowledge, governance, observability) |
| `/ai-config` | Canonical AI/IDE config — single source of truth, 8 IDE adapters |
| `/skills` | 903-skill registry + skill-to-system-map.json |

## CORE MODULES

### 1. ALIEN.py — Master Launcher
- **Wires:** all 44 subsystems (highest degree node in the mesh graph)
- **Cluster fan-out:** Cognitive → Infrastructure → {Growth, Polish} → Orchestrator → Hermes → Crawler → Design DNA
- **Entry:** `python3 ALIEN.py . --task "<task>"` (no external LLM API required)
- **Cache:** 60s TTL in `/tmp/alien_probe_cache/`; disable with `ALIEN_PROBE_CACHE_TTL=0`

### 2. runtime/ — Python Mesh Engine
- **Modules:** 57+
- **God Nodes:** `interfaces.py` (Subsystem ABC), `events.py` (event bus), `bootstrap.py` (wiring)
- **Agent Types:** Engineering, Performance, Planner, RAG (16 total)

### 3. skills/skills.json — Skill Registry
- **Skills:** 903
- **Embeddings:** 256D deterministic hash + OpenAI `text-embedding-3-small`
- **Selection formula:** `semantic_score * 0.15 + description_score * 0.35 + keyword_hint * 0.50`
- **Routing:** Always on, zero-config (semantic)

### 4. runtime/bridge/skill_agent_map.json — System 42 (Agency Catalog Bridge)
- **Mappings:** 305+
- **Division agents:** 13 (Academic, Design, Engineering, GameDevelopment, Marketing, PaidMedia, Product, ProjectManagement, Security, SpatialComputing, Specialized, Support, Testing)
- **Orphans:** 0 (zero-orphan guarantee via `_auto_map_orphaned_skills()`)
- **Fallback:** `ALIEN` (primary), `EngineeringAgent` (secondary) — used only if a skill_id is not in the explicit map

## 8-CLUSTER TOPOLOGY

```
COGNITIVE (1,2,3,6,7,24,26,27,29,30,31,42)
  ↓ Events
INFRASTRUCTURE (4,5,8,10,18,19,22,23,25)
  ↓ Events
  ├─→ GROWTH (9,12,13,14,15,20)
  └─→ POLISH (11,16,17)
        ↓ Events
        ORCHESTRATOR (21,28)
              ↓ Events
              HERMES ENHANCEMENT (32,33,34,35,36,37)
                    ↓ Events
                    CRAWLER CAPABILITY WAVE (38,39,40,41)
                          ↓ Events
                          DESIGN DNA CLUSTER (43,44)
```

| Cluster | Systems | Purpose |
|---------|---------|---------|
| **Cognitive** | 1–3, 6–7, 24, 26–27, 29–31, 42 | Tool-security wrapping, skill routing, sub-agent orchestration, prompt templating, persistent memory, knowledge graph, model router (16 providers), repository cognition, execution/context intelligence, adaptive planning, agency catalog bridge |
| **Infrastructure** | 4–5, 8, 10, 18–19, 22–23, 25 | Structured logging, validation, security & compliance, Core Web Vitals optimizer, analytics, deployment intelligence, runtime kernel (FSM, quotas, policy gates), event mesh (pub/sub, replay, DLQ), self-evolution |
| **Growth** | 9, 12–15, 20 | SEO intelligence, CRO, content quality & E-E-A-T, structured data, internal linking, reputation & trust |
| **Polish** | 11, 16–17 | UX microinteractions, visual/brand consistency, WCAG AAA accessibility |
| **Orchestrator** | 21, 28 | Final Polish Orchestrator, Durable Workflow Engine (checkpointed, human gates, retry/rollback) |
| **Hermes Enhancement** | 32–37 | Skill evolution, persistent memory v2 (FTS5), plugin system (sandboxed), MCP integration (OAuth 2.1+PKCE, mTLS), cron scheduler, messaging gateway (20+ adapters) |
| **Crawler Capability Wave** | 38–41 | Web crawl engine, deep crawl traversal (BFS/DFS), content extraction intelligence, crawl source intelligence (crawl4AI port) |
| **Design DNA** | 43–44 | Design DNA extraction (223-field schema, 3-dimension reference analysis), visual effects rendering (9 effect templates, prefers-reduced-motion discipline) |

## KEY BRIDGE NODES (HIGH BETWEENNESS)

| Node | Betweenness | Connects |
|------|-------------|----------|
| `runtime/events.py` (event bus) | high | All 8 clusters via pub/sub |
| `runtime/bootstrap.py` | high | Wires all 57+ runtime modules |
| `runtime/bridge/skill_agent_map.json` | high | System 42 — agency catalog: skills ↔ 13 division agents |
| `skills/skills.json` | high | Skills registry ↔ semantic router ↔ all 168 agents |
| `runtime/model_router/` | medium | 16 providers ↔ cognitive cluster |
| `runtime/memory/` | medium | Session manager ↔ memory v2 (FTS5) ↔ PII scrub |
| `runtime/event_mesh/` | medium | Event backbone: Cognitive ↔ Infrastructure ↔ Orchestrator |

## KEY PIPELINES

### 1. Mesh Probe Pipeline
```
ALIEN.py . --task "<task>"
  → load skills.json (903 skills)
  → load bridge/skill_agent_map.json (System 42, 305+ mappings)
  → register 13 division agents + 168 sub-agent registry
  → select_skills (semantic, top-N by score)
  → assign sub-agents (8–12 parallel via ALIEN_WAVE_SIZE)
  → execute secure tool calls (safe_file_edit, safe_terminal, safe_delegate)
  → emit JSON envelope + assignment table
  → cache 60s in /tmp/alien_probe_cache/
```

### 2. 7-Phase Pipeline
```
Analyze → Prune → Upgrade → Optimize → Validate → Polish → Growth
   ↑          ↑         ↑          ↑           ↑          ↑         ↑
 Cognitive  Infra    Cognitive   Infra       Infra     Polish    Growth
```

### 3. Sub-Agent Routing
```
select_skills(intent) → top-N skills (score-weighted)
  → bridge.map(skill_id → agent_name)   (System 42)
    → if mapped: assign to division agent
    → if orphan:  _auto_map_orphaned_skills()  → ALIEN, then EngineeringAgent
  → dispatch 8–12 parallel agents
  → aggregate results → operation log (System 4)
```

### 4. Durable Workflow (System 28)
```
workflow.start → checkpoint → human gate (optional) → retry/rollback → workflow.complete
                          ↑
                    event_mesh publish (System 23) → DLQ on failure
```

## KEY FILES

| File | Purpose |
|------|---------|
| `ALIEN.py` | Master launcher — all 44 subsystems (single Python entry point) |
| `runtime/interfaces.py` | Cluster, SystemId, Result[T,E], Subsystem ABC |
| `runtime/events.py` | Cluster-isolated event bus |
| `runtime/bootstrap.py` | Runtime entry point, wires all modules |
| `skills/skills.json` | 903-skill registry (256D embeddings) |
| `runtime/bridge/skill_agent_map.json` | System 42 — 305+ skill→agent mappings, 13 division agents |
| `ARCHITECTURE.md` | Full 44-system architecture (~1,750 lines) |
| `MESH_INDEX.md` | Complete system catalogue with file map & status (~1,082 lines) |
| `ai-config/PRE_COMPUTATION_INDEXED.md` | Task-typed context index |
| `README.md` | Top-level 44-mesh overview |

---

# 📊 DETAILED GRAPH ANALYSIS (Phase 5 — real graphify output)

## Graph Statistics (from `graphify-out/graph.json`, 2026-07-28)

| Metric | Value |
|--------|-------|
| **Nodes** | 10,790 |
| **Edges** | 55,740 |
| **Communities** | 99 |
| **God Nodes** | 10 |
| **Surprising Connections** | 5 |
| **Hyperedges** | 3 |
| **Source files** | 533 (504 code + 29 docs, scoped to mesh engine) |
| **Corpus words** | 413,421 |
| **Extraction** | 26% EXTRACTED · 74% INFERRED · 0% AMBIGUOUS |
| **AST extraction** | 11,108 nodes, 58,895 edges (free, deterministic) |
| **Semantic extraction** | 23 nodes, 25 edges (manual, concept-level) |
| **Token cost** | 0 input · 0 output (AST + manual semantic) |

## Top 10 God Nodes (by degree)

| Degree | Node | Role |
|--------|------|------|
| 2374 | `Result` | Result[T,E] type — used across all 8 clusters |
| 831 | `Polish orchestrator sub-package.` | System 21 — Final Polish Orchestrator |
| 400 | `SystemId` | System identifier enum (44 systems) |
| 355 | `DomainEvent` | Event mesh base type (System 23) |
| 302 | `AsyncWebCrawler` | System 38 — Web Crawl Engine |
| 300 | `CrawlerRunConfig` | System 38 — Crawl configuration |
| 295 | `BrowserConfig` | System 38 — Browser pool configuration |
| 293 | `SkillRegistry` | System 2 — Dynamic Skill Registry |
| 289 | `CacheMode` | System 23 — Event mesh cache mode |
| 277 | `JsonCssExtractionStrategy` | System 40 — Content extraction |

## Surprising Connections (cross-community bridges)

| Source | Relation | Target | Confidence |
|--------|----------|--------|------------|
| ALIEN.py Master Launcher | calls | System 42 Agency Catalog Bridge | INFERRED |
| ALIEN.py Master Launcher | calls | System 43 Design DNA Extraction | INFERRED |
| ALIEN.py Master Launcher | calls | System 44 Visual Effects Rendering | INFERRED |
| Phase 6 LLM-Enhanced Re-Ranking | part_of | ALIEN.py Master Launcher | EXTRACTED |
| make_alien_agent() | calls | tool() (model_router/api_engine.py) | INFERRED |

## Hyperedges (group relationships)

| Hyperedge | Nodes | Confidence |
|-----------|-------|------------|
| Design DNA Pipeline (Extract → Render) | S43, S44, DNA Schema (223 fields), 9 Effect Templates | EXTRACTED 0.95 |
| 44-Mesh 8-Cluster Topology | Cognitive, Infrastructure, Growth, Polish, Orchestrator, Hermes, Crawler, Design DNA | EXTRACTED 1.00 |
| Agency Catalog Bridge Flow | S42, skill_agent_map.json, Zero-Orphan Guarantee | EXTRACTED 0.95 |

## Top 15 Communities (by size, with labels)

| Community | Label | Nodes | Cohesion |
|----------|-------|-------|----------|
| C0 | A/B Testing & CRO | 878 | 0.00 |
| C1 | Alert & Monitoring System | 739 | 0.01 |
| C2 | A2A Agent Communication | — | — |
| C3 | Orchestration & Self-Evolution | — | — |
| C4 | Adapter & Integration Layer | — | — |
| C5 | Probe & Memory System | — | — |
| C6 | Batch Event Processing | — | — |
| C7 | Adaptive Crawler | — | — |
| C8 | Evolution Engine | — | — |
| C9 | Content Chunking | — | — |
| C10 | SEO Intelligence | — | — |
| C11 | Agent Base Classes | — | — |
| C12 | Workflow & Task Management | — | — |
| C13 | Security & Compliance | — | — |
| C14 | Knowledge Graph Intelligence | — | — |

## Suggested Questions (the graph can answer)

1. Why does `Result` connect 13+ communities? (betweenness 0.327 — cross-community bridge)
2. Why does `Polish orchestrator sub-package.` connect 20+ communities? (betweenness 0.226)
3. Are the 2366 inferred relationships involving `Result` actually correct?
4. Are the 770 inferred relationships involving `Polish orchestrator` actually correct?
5. Are the 396 inferred relationships involving `SystemId` actually correct?

## Architecture Gaps (from graph analysis)

| Gap | Severity | Action |
|-----|----------|--------|
| `Result` has 2366 INFERRED edges — needs verification | 🟡 Medium | Review inferred edges in `graphify-out/GRAPH_REPORT.md` |
| `Polish orchestrator` has 770 INFERRED edges | 🟡 Medium | Review cross-community bridges |
| 74% of edges are INFERRED (not EXTRACTED) | 🟢 Low | Expected for AST + manual semantic extraction; will improve with full LLM semantic pass |

## 44 Subsystems (one directory per system in `alien-systems/`)

| # | System | Cluster | Module Location |
|---|--------|---------|------------------|
| 1 | Secure Tool Action Wrapping | Cognitive | `safe_file_edit`, `safe_terminal`, `safe_delegate` |
| 2 | Dynamic Skill Registry | Cognitive | `skills/skills.json`, `runtime/skill_registry/` |
| 3 | Sub-Agent Orchestration | Cognitive | `runtime/orchestration/` |
| 4 | Structured Operation Logging | Infrastructure | `runtime/logging/` |
| 5 | Validation Pipeline | Infrastructure | `runtime/validation/` |
| 6 | Standardized Prompt Templating | Cognitive | `runtime/prompts/` |
| 7 | Persistent Memory & Context | Cognitive | `runtime/memory/` |
| 8 | Security & Compliance | Infrastructure | `runtime/security/` (PII redaction, secret guard) |
| 9 | SEO Intelligence Engine | Growth | `runtime/growth/seo/` |
| 10 | Core Web Vitals & Performance Optimizer | Infrastructure | `runtime/performance/` |
| 11 | UX Polish & Microinteraction Engine | Polish | `runtime/ux/` |
| 12 | Conversion Rate Optimization | Growth | `runtime/growth/cro/` |
| 13 | Content Quality & E-E-A-T Engine | Growth | `runtime/growth/content/` |
| 14 | Structured Data & Rich Snippet Engine | Growth | `runtime/growth/structured_data/` |
| 15 | Internal Linking Graph Optimizer | Growth | `runtime/growth/linking/` |
| 16 | Visual & Brand Consistency Engine | Polish | `runtime/ux/brand/` |
| 17 | Accessibility Enforcement Engine | Polish | `runtime/ux/a11y/` |
| 18 | Analytics & Feedback Intelligence | Infrastructure | `runtime/analytics/` |
| 19 | Deployment & Release Intelligence | Infrastructure | `runtime/deployment/` |
| 20 | Reputation & Trust Signal Engine | Growth | `runtime/growth/trust/` |
| 21 | Final Polish Orchestrator | Orchestrator | `main.py`, `orchestrator/` |
| 22 | Runtime Kernel | Infrastructure | `runtime/kernel/` (FSM, policy gates, quotas) |
| 23 | Event Intelligence Mesh | Infrastructure | `runtime/event_mesh/` (publisher, store, replay, DLQ) |
| 24 | Knowledge Graph Intelligence | Cognitive | `runtime/knowledge/` (schema, enrichment, retrieval, reasoning) |
| 25 | Self-Evolution Engine | Infrastructure | `runtime/self_evolution/` |
| 26 | Model Intelligence Router | Cognitive | `runtime/model_router/` (16 providers, capability scoring) |
| 27 | Repository Cognition Engine | Cognitive | `runtime/repository/` (AST, symbol index, dep graph) |
| 28 | Durable Workflow Engine | Orchestrator | `runtime/workflow/` (checkpoints, human gates, retry/rollback) |
| 29 | Execution Intelligence | Cognitive | `runtime/execution/` |
| 30 | Context Intelligence | Cognitive | `runtime/execution/context/` |
| 31 | Adaptive Planning | Cognitive | `runtime/execution/planning/` |
| 32 | Skill Evolution | Hermes | `runtime/hermes/skill_evolution/` (CuratorEngine, 256D SkillIndex) |
| 33 | Persistent Memory v2 | Hermes | `runtime/hermes/memory_v2/` (FTS5) |
| 34 | Plugin System | Hermes | `alien-infrastructure/plugin-system/` (sandboxed lifecycle) |
| 35 | MCP Integration | Hermes | `alien-infrastructure/mcp-integration/` (OAuth 2.1+PKCE, mTLS) |
| 36 | Cron Scheduler | Hermes | `alien-infrastructure/cron-scheduler/` |
| 37 | Messaging Gateway | Hermes | `alien-infrastructure/messaging-gateway/` (20+ adapters) |
| 38 | Web Crawl Engine | Crawler | `runtime/crawler_wave/engine/` (browser pool, cache, dispatcher) |
| 39 | Deep Crawl Traversal | Crawler | `runtime/crawler_wave/traversal/` (BFS/DFS, filter/scorer) |
| 40 | Content Extraction Intelligence | Crawler | `runtime/crawler_wave/extraction/` (Markdown, schema.org) |
| 41 | Crawl Source Intelligence | Crawler | `runtime/crawler_wave/source/` (registry, policy) |
| 42 | Agency Catalog Bridge | Cognitive | `runtime/bridge/skill_agent_map.json` (305+ mappings, 13 divisions) |
| 43 | Design DNA Extraction | Design DNA | `runtime/design_dna/extraction/` (223-field schema, 3-dim analysis) |
| 44 | Visual Effects Rendering | Design DNA | `runtime/design_dna/rendering/` (9 effect templates, prefers-reduced-motion) |

## 13 Division Agents (System 42)

| Division | Focus |
|----------|-------|
| Academic | Research, citations, literature review |
| Design | UI/UX, design DNA, visual consistency |
| Engineering | SSR/ISR, Drizzle, API routes, code analysis |
| GameDevelopment | Gameplay, physics, asset pipelines |
| Marketing | Campaigns, content marketing, brand voice |
| PaidMedia | Ad campaigns, audience targeting, ROAS |
| Product | Product strategy, roadmaps, prioritization |
| ProjectManagement | Task tracking, milestones, dependencies |
| Security | WAF, RBAC, vulnerability assessment, threat modelling |
| SpatialComputing | XR, AR/VR, spatial UI |
| Specialized | Cross-domain specialty skills |
| Support | Customer support, documentation, onboarding |
| Testing | E2E, unit, integration, TDD workflows |

## Cross-Cluster Event Flow

```
COGNITIVE ──publish──→ INFRASTRUCTURE
                          │
                          ├─→ GROWTH        (SEO/CRO/content signals)
                          └─→ POLISH        (UX/brand/a11y signals)
                                │
                                └─→ ORCHESTRATOR (Final Polish + Durable Workflow)
                                            │
                                            ├─→ HERMES        (skill evolution, memory v2, plugin, MCP, cron, messaging)
                                            └─→ CRAWLER       (crawl → extract → source intelligence)
                                                    │
                                                    └─→ DESIGN DNA   (extract → render)
```

## Adapter Coverage (IDE configs)

`ai-config/` is the canonical source of truth. 8 generated adapters kept in sync by `npm run ai-config:sync`, verified by `npm run rules:check` in CI:

| Adapter | Target |
|---------|--------|
| `.cursor/rules/` | Cursor |
| `.github/copilot-instructions.md` | GitHub Copilot |
| `.claude/` | Claude Code |
| `.continue/` | Continue |
| `.kilocode/` | Kilocode |
| `.opencode/` | OpenCode |
| `.devin/` | Devin |
| `.windsurfrules` | Windsurf |
| `.zed/rules/` | Zed |

## Dev Commands

```bash
# Probe (Python, no target dependency)
python3 44mesh/ALIEN.py . --task "<task>"

# Mesh CLI (TypeScript core)
mesh init && mesh dev && mesh run <flow> && mesh trace && mesh visualize

# Validation
npm run lint && npm run typecheck && npm run build
npm run test && npm run test:coverage

# AI config sync
npm run ai-config:sync && npm run rules:check

# DB
npm run db:migrate && npm run db:generate && npm run db:studio && npm run db:validate
```

## Architecture Gaps

| Gap | Severity | Action |
|-----|----------|--------|
| LLM-enhanced routing is opt-in (`--model`) | 🟡 Medium | Document & default to deterministic probe |
| Design DNA cluster runtime modules need docs | 🟡 Medium | Add per-system READMEs (43, 44) |
| `runtime/bridge/` mapping only 305+ entries | 🟢 Low | Curate new skills via System 32 Skill Evolution |
| `obsidian-second-brain/` integration depth | 🟢 Low | Wire mesh events → vault commands |

---

*Last Updated: 2026-07-28 | 44-mesh canonical topology consolidated. Run `/graphify . --update` to refresh node/edge/community counts from actual code.*
