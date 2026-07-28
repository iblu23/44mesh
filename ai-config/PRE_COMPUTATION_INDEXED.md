# Pre-Computation Index

**Purpose:** Single indexed file with section anchors. Read only relevant
sections based on task type using `read_file` with `offset`/`limit`.

**Usage:** Use the task-type table below to determine which sections to read.

| Task Type | Sections to Read | Est. Lines |
|-----------|------------------|------------|
| bugfix | STACK, MESH, ARCH, FILEMAP, NEXT | ~250 |
| feature | STACK, MESH, ARCH, ROADMAP, NEXT | ~250 |
| security | STACK, MESH, SECURITY, NEXT | ~180 |
| design | STACK, MESH, DESIGN_DNA, FILEMAP | ~200 |
| default | STACK, MESH, ARCH, NEXT | ~220 |

---

## [STACK] Stack Constraints

| Layer | Technology |
|-------|-----------|
| AI runtime | Python 3.11+ (single entry point `ALIEN.py`) |
| Core runtime | TypeScript 5.9 (strict), Node.js |
| Database | PostgreSQL (Neon) + Drizzle ORM / pgvector |
| Agent protocol | A2A (Agent-to-Agent), MCP (Model Context Protocol) |
| Embeddings | Deterministic 256D hash embeddings, OpenAI `text-embedding-3-small` |
| Model router | 16 providers with capability scoring, cost optimization, sticky sessions |
| Schema validation | AJV (JSON Schema — Python), TypeScript types (TS) |
| Serialization | JSON, YAML, MsgPack, Protobuf |
| Testing | Vitest (TS), pytest (Python) |
| CI/CD | GitHub Actions — 11 workflows |
| IDE adapters | Cursor, Copilot, Kilocode, Windsurf, Zed, OpenCode, Continue, Devin |

NEVER: external LLM dependency for the probe, second mesh engine, partial subsystem registration, consumer-product coupling in mesh-core

---

## [MESH] 44-System Mesh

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

- **Cognitive** (1-7, 24, 26-27, 29-31, 42): Tool-security, skill routing, sub-agent orchestration, prompt templating, persistent memory, knowledge graph, model router (16 providers), repository cognition, execution/context intelligence, adaptive planning, agency catalog bridge
- **Infrastructure** (4, 5, 8, 10, 18, 19, 22, 23, 25): Logging, validation, security, performance, analytics, deployment, runtime kernel, event mesh, self-evolution
- **Growth** (9, 12-15, 20): SEO, CRO, content quality, structured data, internal linking, trust
- **Polish** (11, 16, 17): UX microinteractions, brand consistency, accessibility
- **Orchestrator** (21, 28): Final polish gatekeeper, durable workflow
- **Hermes Enhancement** (32-37): Skill evolution, persistent memory v2 (FTS5), plugin system (sandboxed), MCP integration (OAuth 2.1+PKCE, mTLS), cron scheduler, messaging gateway (20+ adapters)
- **Crawler Capability Wave** (38-41): Web crawl engine, deep crawl traversal, content extraction intelligence, crawl source intelligence (crawl4AI port)
- **Design DNA Cluster** (43-44): Design DNA extraction (223-field schema, 3-dim analysis), visual effects rendering (9 templates, prefers-reduced-motion)

**7-Phase Pipeline:** Analyze → Prune → Upgrade → Optimize → Validate → Polish → Growth

**8–12 parallel agents mandatory** on every prompt (max 12 concurrent, dispatched in waves via `ALIEN_WAVE_SIZE`).

**Priority Hierarchy:** Mesh integrity (44/44 online) > Security/compliance > 7-Phase Pipeline > semantic routing > agent capacity > agency catalog bridge (zero-orphan) > adapter sync

---

## [ARCH] Architecture

```
ALIEN.py              Master launcher — all 44 subsystems (~463 KB, single Python entry point)
runtime/              Python runtime — 57+ modules (core mesh engine)
  ├── interfaces.py        Cluster, SystemId, Result[T,E], Subsystem ABC
  ├── events.py           Cluster-isolated event bus
  ├── bootstrap.py        Runtime entry point, wires all modules
  ├── kernel/             System 22 (lifecycle FSM, policy gates, quotas)
  ├── event_mesh/         System 23 (publisher, store, replay, DLQ)
  ├── memory/             Systems 7 + 33 (session, compression, 256D, PII scrub, FTS5)
  ├── orchestration/      System 3 (router, planner, scheduler, aggregator)
  ├── model_router/       System 26 (16 providers, capability scoring)
  ├── knowledge/          System 24 (schema, enrichment, retrieval, reasoning)
  ├── security/           System 8 (credential vault, secret mgmt, PII redaction)
  ├── self_evolution/     System 25 (learning signals, agent ranking)
  ├── agents/             16 agent types (engineering, performance, planner, RAG, …)
  ├── workflow/           System 28 (durable workflow, state machines, checkpoints)
  ├── repository/         System 27 (AST, symbol index, dependency graph)
  ├── growth/  ux/  deployment/  hermes/  execution/
  ├── crawler_wave/       Systems 38–41 (crawl4AI port)
  ├── design_dna/         Systems 43–44 (design-dna port)
  └── bridge/            System 42 (skill_agent_map.json, 305+ mappings)

alien-systems/         44 per-system implementation directories (system-NN-<slug>/)
alien-infrastructure/  TS/Python infra (db, validation, mcp, plugin, cron, gateway, api)
mesh-{core,flow,agents,tools,skills,memory,knowledge,governance,observability}/
ai-config/             Canonical AI/IDE config (single source of truth)
skills/                skills.json (903 skills, 256D) + skill-to-system-map.json
core/                  Shared Python utilities (embeddings, logging)
orchestrator/          Polish conductor entry point
db/                    Session state (JSON persistence)
obsidian-second-brain/ 44-command AI-first vault research toolkit
```

Probe flow: `ALIEN.py . --task "<task>" → load skills.json + bridge/skill_agent_map.json → register 13 division agents + 168 sub-agent registry → select_skills (semantic, top-N) → assign 8–12 parallel agents → execute safe tool calls → emit JSON envelope + assignment table → 60s TTL cache`

---

## [FILEMAP] File Map

| Directory | Purpose |
|-----------|---------|
| `ALIEN.py` | Master launcher — all 44 subsystems (single Python entry point) |
| `runtime/` | Python mesh engine — 57+ modules across all 8 clusters |
| `runtime/interfaces.py` | Cluster, SystemId, Result[T,E], Subsystem ABC |
| `runtime/events.py` | Cluster-isolated event bus |
| `runtime/bootstrap.py` | Runtime entry point, wires all modules |
| `runtime/bridge/` | System 42 — `skill_agent_map.json` (305+ mappings, 13 divisions, zero-orphan) |
| `alien-systems/` | 44 per-system implementations (`system-NN-<slug>/`) |
| `alien-infrastructure/` | TS/Python infra: db, validation, mcp-integration, plugin-system, messaging-gateway, cron-scheduler, context-compression, api |
| `mesh-core/` | TS core runtime (@44mesh/core) |
| `mesh-flow/` | Flow decorations (@decorators) |
| `mesh-{agents,tools,skills,memory,knowledge,governance,observability}/` | TS mesh packages |
| `ai-config/` | Canonical AI/IDE config — single source of truth, 8 IDE adapters |
| `skills/` | skills.json (903 skills, 256D embeddings) + skill-to-system-map.json |
| `core/` | Shared Python utilities (embeddings, logging) |
| `orchestrator/` | Polish conductor entry point |
| `db/` | Session state (JSON persistence) |
| `obsidian-second-brain/` | 44-command AI-first vault research toolkit |

**High-value files:** `ALIEN.py`, `runtime/interfaces.py`, `runtime/events.py`, `runtime/bootstrap.py`, `skills/skills.json`, `runtime/bridge/skill_agent_map.json`, `ARCHITECTURE.md`, `MESH_INDEX.md`, `ai-config/PRE_COMPUTATION_INDEXED.md`, `README.md`

---

## [ROADMAP] Roadmap

| Priority | Area | Status |
|----------|------|--------|
| P0 | Mesh integrity (44/44 subsystems online) | ✅ Complete |
| P1 | Agency Catalog Bridge (System 42) | ✅ Complete — 13 divisions, 305+ mappings, 0 orphans |
| P2 | Skill registry (903 skills, 256D embeddings) | ✅ Complete |
| P3 | Sub-agent pool (168 agents, 2,016 slots) | ✅ Complete |
| P4 | Adapter coverage (8 IDEs, zero drift) | ✅ Complete |
| P5 | Knowledge graph sync (`/graphify . --update`) | ✅ Complete — 10,790 nodes, 55,740 edges, 99 communities |
| P6 | LLM-enhanced routing (opt-in `--model`) | ✅ Complete — 5 providers, graceful fallback, `llm_enhanced_routing` field |
| P7 | Per-system READMEs (43, 44) | ✅ Complete — runtime/design_dna/README.md + expanded alien-systems/READMEs (43, 44) |
| P8 | Plugin system expansion (System 34) | ✅ Complete — PluginPermission (6 scopes), PluginSandbox, PluginState FSM, PluginPolicyGuard, hook error isolation, audit log, plugin-community + plugin-trusted policies |
| P9 | Crawl source registry (System 41) | ✅ Complete — SourceRegistry (5 adapters, 8 capability types), RA.co search/list_cities (17 cities), Bandcamp search/tag pages, SoundCloud search_sets/hydration JSON |
| P10 | Obsidian integration depth | ✅ Complete — ObsidianBridge (34 events → 7 vault commands, 4 flows), EventToCommandMapper (12 categories → capture/think/research/meta) |

Dependency chain: P0→P1→P2→P3→P4 | P5–P10 run in parallel

---

## [NEXT] Next Steps

- ~~P5 Knowledge graph sync~~: ✅ Complete (2026-07-28) — `graphify-out/graph.json` (10,790 nodes, 55,740 edges, 99 communities) + `GRAPH_REPORT.md` + `graph.html`; top god node `Result` (2374°); updated `KNOWLEDGE_GRAPH_SUMMARY.md` with real stats
- ~~P6 LLM-enhanced routing~~: ✅ Complete (2026-07-28) — `--model "<provider>[/<model>]"` flag in `ALIEN.py`; final score = `0.4 * deterministic + 0.6 * llm`; graceful fallback to deterministic on any failure; see `ai-config/docs/LLM_ROUTING_GUIDE.md`
- ~~P7 Per-system READMEs~~: ✅ Complete (2026-07-28) — `runtime/design_dna/README.md` (comprehensive package README: architecture, 223-field schema, 3-dim API, 9 effect templates, 13-pt quality checklist, end-to-end example); expanded `alien-systems/system-43-*` + `system-44-*` READMEs with detailed Runtime API sections (method signatures, merge strategy, `:root` CSS mapping, fallback guard, usage examples)
- ~~P8 Plugin system~~: ✅ Complete (2026-07-28) — expanded `runtime/hermes/plugin_system.py` (PluginPermission 6 scopes, PluginSandbox, PluginState FSM, PluginPolicyGuard, hook error isolation, audit log); tightened `runtime/kernel/policy.py` (PluginPermissionGate, plugin-community DENY-default + plugin-trusted ALLOW-default policies); updated `_run_plugin_system_probe` with sandbox/policy reporting; created `alien-systems/system-34-plugin-system/README.md`
- ~~P9 Crawl source registry~~: ✅ Complete (2026-07-28) — created `runtime/crawler/sources/registry.py` (SourceRegistry, AdapterCapability, SourceAdapterBase); expanded RA.co (`search_events`, `list_cities` 17 cities, `_build_events_url`), Bandcamp (`search_releases`, `fetch_tag_page`), SoundCloud (`search_sets`, `extract_hydration_json` window.__sc_hydration parser); removed all TODO scaffold markers; updated `_run_crawl_source_intelligence_probe` with registry stats + real capabilities; created `alien-systems/system-41-crawl-source-intelligence/README.md`
- ~~P10 Obsidian integration~~: ✅ Complete (2026-07-28) — created `runtime/event_mesh/obsidian_bridge.py` (ObsidianBridge, EventToCommandMapper, VaultFlow, VaultCommand); 34 event types → 7 vault commands across 4 flows (capture/think/research/meta); 12 EventCategory → VaultFlow mappings; bridge subscribes to SubscriptionRegistry `*` pattern; updated `_run_event_mesh_probe` with `obsidian_bridge` stats (vault_commands_dispatched, flow_distribution, command_distribution); created `alien-systems/system-23-event-intelligence-mesh/README.md` with Obsidian bridge section

**Scope control:** Check `ai-config/docs/NEXT_STEPS.md` before starting any new mesh work to prevent scope creep. Mesh scope is fixed at 44 subsystems / 8 clusters — new work expands depth, not count, unless an explicit Wave-5 expansion is approved.

---

## [SECURITY] Security Architecture

| Component | Location |
|-----------|----------|
| Credential Vault | `runtime/security/credential_vault.py` |
| Secret Management | `runtime/security/secret_management.py` |
| PII Redaction | `runtime/memory/` (PII scrub in session logs) |
| Sandboxed Plugin Lifecycle | `alien-infrastructure/plugin-system/` (System 34) |
| MCP Authentication | `alien-infrastructure/mcp-integration/` (OAuth 2.1 + PKCE, mTLS — System 35) |
| Rate Limiting / Quotas | `runtime/kernel/` (policy gates, resource quotas — System 22) |
| Audit Log | `runtime/event_mesh/` (event store + replay + DLQ — System 23) |
| Secure Tool Wrapping | `safe_file_edit`, `safe_terminal`, `safe_delegate` (System 1) |

**PII fields scrubbed:** names, emails (unencrypted), phone numbers, addresses, credentials, tokens.

**Compliance posture:** the mesh does not store regulated personal data; consumer-product integrations are responsible for their own GDPR/HIPAA posture.

---

## [GROWTH] Growth Cluster (Systems 9, 12–15, 20)

- **SEO Intelligence** (System 9): semantic SEO, internal linking graph (directed weighted, PageRank, orphan adoption, cannibalization detection)
- **CRO** (System 12): conversion-rate optimization, funnel analytics
- **Content Quality & E-E-A-T** (System 13): experience/expertise/authoritativeness/trustworthiness signals
- **Structured Data** (System 14): JSON-LD, Schema.org rich snippets
- **Internal Linking** (System 15): directed weighted graph optimizer
- **Reputation & Trust** (System 20): trust signal placement, reputation monitoring

These systems serve the **mesh's consumer-product integrations**, not the mesh engine itself.

---

## [DESIGN_DNA] Design DNA Cluster (Systems 43–44)

- **System 43 — Design DNA Extraction:** 3-dimension reference analysis (`design_system` / `design_style` / `visual_effects`); 223-field schema-governed profile; output is a JSON DNA profile.
- **System 44 — Visual Effects Rendering:** DNA JSON + content → HTML/CSS/JS; tier-aware library selection; 9 effect templates; `prefers-reduced-motion` discipline. Located in `runtime/design_dna/`.
