# 44-System Mesh / ALIEN

A production-grade multi-agent AI orchestration platform — **44 interconnected subsystems** across **8 clusters**, coordinating a **903-skill registry** and **168 agents** (2,016 concurrent slots). The mesh is a complete runtime for autonomous AI agent operation: semantic skill routing, event-driven orchestration, persistent memory, knowledge graph intelligence, multi-provider model routing, self-evolution, security compliance, web crawling, content extraction, design DNA extraction, and visual effects rendering.

The canonical launcher is `ALIEN.py` — a single Python 3 entry point that wires all 44 subsystems with deterministic local operations (no external LLM API key required for the probe).

---

## Architecture — 8 clusters, unidirectional flow

```
COGNITIVE (12 systems) ──→ INFRASTRUCTURE (9 systems)
                                     │
                             ┌───────┴────────┐
                             ▼                ▼
                       GROWTH (6)       POLISH (3)
                             │                │
                             └────────┬───────┘
                                      ▼
                              ORCHESTRATOR (2)
                                      │
                                      ▼
                           HERMES ENHANCEMENT (6)
                                      │
                                      ▼
                        CRAWLER CAPABILITY WAVE (4)
                                      │
                                      ▼
                           DESIGN DNA CLUSTER (2)
```

| Cluster | Systems | Purpose |
|---|---|---|
| **Cognitive** | 1–3, 6–7, 24, 26–27, 29–31, 42 | Tool-security wrapping, skill routing, sub-agent orchestration, prompt templating, persistent memory, knowledge graph, model router (16 providers), repository cognition, execution/context intelligence, adaptive planning, **agency catalog bridge** |
| **Infrastructure** | 4–5, 8, 10, 18–19, 22–23, 25 | Structured logging, validation pipeline, security & compliance (PII redaction, secret guard), Core Web Vitals optimizer, analytics, deployment intelligence, runtime kernel (lifecycle FSM, quotas, policy gates), event mesh (pub/sub), self-evolution engine |
| **Growth** | 9, 12–15, 20 | SEO intelligence, conversion-rate optimization, content quality & E-E-A-T, structured data (JSON-LD, Schema.org), internal linking graph, reputation & trust |
| **Polish** | 11, 16–17 | UX microinteractions, visual/brand consistency (8px grid enforcement), WCAG AAA accessibility |
| **Orchestrator** | 21, 28 | Final Polish Orchestrator (meta-layer gatekeeper via Growth + Polish), Durable Workflow engine (checkpointed execution, human gates, retry/rollback) |
| **Hermes Enhancement** | 32–37 | Skill evolution, persistent memory v2 (FTS5), plugin system (sandboxed lifecycle), MCP integration (OAuth 2.1+PKCE, mTLS), cron scheduler, messaging gateway (20+ adapters) |
| **Crawler Capability Wave** | 38–41 | Web crawl engine (browser pool, cache, dispatcher), deep crawl traversal (BFS/DFS, filter/scorer), content extraction intelligence (Markdown, schema.org), crawl source intelligence (registry, policy) |
| **Design DNA** | 43–44 | Design DNA extraction (3-dimension reference analysis: design_system / design_style / visual_effects; 223-field schema-governed profile), visual effects rendering engine (DNA JSON + content → HTML/CSS/JS, tier-aware library selection, 9 effect templates, `prefers-reduced-motion` discipline) |

### 7-Phase Pipeline

```
Analyze → Prune → Upgrade → Optimize → Validate → Polish → Growth
```

### Priority hierarchy

Mesh integrity (44/44 online) > Security/compliance > 7-Phase Pipeline > semantic routing > agent capacity > agency catalog bridge (zero-orphan) > adapter sync

---

## Repository structure

```
44mesh/
├── ALIEN.py                    # Master launcher — all 44 subsystems (~463 KB, single Python entry point)
├── main.py                     # System 21 — FinalPolishOrchestrator
├── runtime/                    # Python runtime — 57+ modules (core mesh engine)
│   ├── interfaces.py           #   Cluster, SystemId, Result[T,E], Subsystem ABC
│   ├── events.py               #   Cluster-isolated event bus
│   ├── bootstrap.py            #   Runtime entry point, wires all modules
│   ├── kernel/                 #   Lifecycle FSM, policy gates, telemetry
│   ├── event_mesh/             #   Event backbone: publisher, store, replay, DLQ
│   ├── memory/                 #   Session manager, compression, 256D embeddings, PII scrub
│   ├── orchestration/          #   Router, planner, scheduler, aggregator, conflict resolution
│   ├── model_router/           #   Multi-provider router (16 providers), capability scoring
│   ├── knowledge/              #   Knowledge graph: schema, enrichment, retrieval, reasoning
│   ├── security/               #   Credential vault, secret management, PII redaction
│   ├── self_evolution/         #   Learning signals, agent ranking, optimization
│   ├── agents/                 #   16 agent types (engineering, performance, planner, RAG, …)
│   ├── workflow/               #   Durable workflow engine, state machines, checkpoints
│   ├── repository/             #   AST analysis, symbol indexing, dependency graphs
│   ├── growth/  ux/  deployment/  hermes/  execution/
│   ├── crawler_wave/           #   Systems 38–41 (crawl4AI port)
│   └── design_dna/             #   Systems 43–44 (design-dna port)
│
├── alien-systems/              # 44 system implementations (one directory per system)
│   └── system-NN-<slug>/       #   e.g. system-01-secure-tool-action-wrapping …
│
├── alien-infrastructure/       # TypeScript/Python infrastructure layer
│   ├── db/  validation/  mcp-integration/  plugin-system/
│   ├── messaging-gateway/  cron-scheduler/  context-compression/  api/
│
├── mesh-core/                  # TypeScript core runtime (@31mesh/core)
├── mesh-flow/                  # Flow decorations (@decorators)
├── mesh-{agents,tools,skills,memory,knowledge,governance,observability}/
│
├── ai-config/                  # Canonical AI/IDE config (single source of truth)
│   ├── docs/  platform/  ide/  prompts/  rules/  contexts/  hooks/  generated/
│   └── PRE_COMPUTATION_INDEXED.md  # Task-typed context index
│
├── obsidian-second-brain/      # 44-command AI-first vault research toolkit (Python)
│
├── skills/                     # Skills registry
│   ├── skills.json             #   903 skills with 256D embeddings
│   └── skill-to-system-map.json
├── core/                       # Shared Python utilities (embeddings, logging)
├── orchestrator/               # Polish conductor entry point
├── db/                         # Session state (JSON persistence)
│
├── .cursor/  .claude/  .zed/  .kilo/  .kilocode/  .opencode/  .continue/  .devin/
├── .github/                    # CI/CD (11 workflows) + Copilot config
│
└── *.md (architecture, design, governance, evolution, guides)
```

---

## Tech stack

| Layer | Technology |
|---|---|
| **AI runtime** | Python 3.11+ |
| **Core runtime** | TypeScript 5.9 (strict), Node.js |
| **Database** | PostgreSQL (Neon) + Drizzle ORM / pgvector |
| **Agent protocol** | A2A (Agent-to-Agent), MCP (Model Context Protocol) |
| **Embeddings** | Deterministic 256D hash embeddings, OpenAI `text-embedding-3-small` |
| **Model router** | 16 providers with capability scoring, cost optimization, sticky sessions |
| **Schema validation** | AJV (JSON Schema — Python), TypeScript types (TS) |
| **Serialization** | JSON, YAML, MsgPack, Protobuf |
| **Testing** | Vitest (TS), pytest (Python) |
| **CI/CD** | GitHub Actions — 11 workflows (lint, test, security, perf, lighthouse, theme) |
| **IDE support** | Cursor, Copilot, Kilocode, Windsurf, Zed, OpenCode, Continue, Devin |

---

## Key systems

- **System 1** — Secure Tool Action Wrapping (`safe_file_edit`, `safe_terminal`, `safe_delegate`)
- **System 2** — Dynamic Skill Registry (903 skills, 256D embeddings, semantic routing)
- **System 21** — Final Polish Orchestrator (meta-layer gatekeeper)
- **System 22** — Runtime Kernel (lifecycle FSM, policy gates, resource quotas)
- **System 23** — Event Intelligence Mesh (pub/sub, replay, DLQ, observability)
- **System 24** — Knowledge Graph Intelligence (schema-governed)
- **System 25** — Self-Evolution Engine (learning signals, agent ranking)
- **System 26** — Model Intelligence Router (16 providers, capability scoring)
- **System 27** — Repository Cognition Engine (AST, symbol indexing, dependency graph)
- **System 28** — Durable Workflow Engine (checkpointed, human gates, retry/rollback)
- **System 32** — Skill Evolution (create/patch/delete, CuratorEngine, 256D SkillIndex)
- **System 42** — Agency Catalog Bridge (skill_id→agent_name, 13 division agents, 305+ mappings, zero-orphan guarantee)
- **Systems 38–41** — Crawler Capability Wave (crawl4AI port)
- **Systems 43–44** — Design DNA extraction + visual effects rendering engine

---

## Quick start

### Run the mesh probe (Python, no dependencies on the target)

```bash
# Probe the current workspace with the conversation as the task
python3 44mesh/ALIEN.py . --task "<describe what you want analysed>"

# Expected output: a JSON envelope + a rendered assignment table:
#   mesh_capacity         → total_agents_registered, total_skills_available, total_agent_capacity
#   llm_enhanced_routing  → {enabled: false, reranked: false} (zero-config deterministic default)
#   skills_matched        → [{id, score}, …]
#   agents_assigned       → [{agent_name, task_id, skill_ids, status}, …]
#   subsystems_count      → 44 (confirms all 44 subsystems registered)
#   failed_subsystems     → [] (each entry should be available:true)
#
# Idempotent: 60s TTL cache in /tmp/alien_probe_cache/.
# Disable cache: ALIEN_PROBE_CACHE_TTL=0
```

### LLM-enhanced routing (opt-in via `--model`, Phase 6 / P6)

The zero-config probe above is fully deterministic (no external API key). To
opt in to LLM-enhanced skill re-ranking, append `--model "<provider>[/<model>]"`:

```bash
# Re-rank the deterministic candidates with GitHub Copilot
python3 44mesh/ALIEN.py . --task "<task>" --model "copilot"

# Or with a specific model name on a provider
python3 44mesh/ALIEN.py . --task "<task>" --model "cursor/claude-3.5-sonnet"
```

| Provider | Env var(s) required |
|----------|---------------------|
| `copilot` | `GITHUB_TOKEN` or `COPILOT_API_KEY` |
| `junie` | `JUNIE_API_KEY` |
| `windsurf` | `WINDSURF_API_KEY` or `CODEIUM_API_KEY` |
| `kilocode` | `KILOCODE_API_KEY` |
| `cursor` | `CURSOR_API_KEY` |

**How it works:** after the deterministic semantic router selects the top-N
candidate skills, a `MultiProviderLLM` call scoped to the chosen provider
re-ranks them for the task. The final score blends `0.4 * deterministic +
0.6 * llm`. **Graceful fallback:** if no env key is set, the LLM call fails,
or the provider is unsupported, the probe falls back to the pure deterministic
ranking and reports this in the `llm_enhanced_routing` field (`enabled: true,
reranked: false, reason: "…"`). The zero-config default remains fully
deterministic. See `ai-config/docs/LLM_ROUTING_GUIDE.md` for the full spec.

### Mesh CLI (TypeScript core)

```bash
mesh init          # Initialize a project with a sample flow
mesh dev           # Watch mode with auto-reload
mesh run <flow>    # Execute a flow
mesh trace         # View execution traces
mesh visualize      # Generate diagrams (Mermaid, GraphViz, Cytoscape.js)
```

### Developer commands

```bash
npm install                       # From root (workspace)
npm run lint && npm run typecheck && npm run build   # Standard validation
npm run test                       # Vitest unit tests
npm run test:coverage              # With coverage
npm run ai-config:sync            # Sync canonical AI/IDE configs to 33 adapters
npm run rules:check               # Verify adapter drift (CI enforces zero drift)
```

---

## Documentation

| File | Description |
|---|---|
| `ARCHITECTURE.md` | Full 44-system architecture, interfaces, data flow (~1,750 lines) |
| `MESH_INDEX.md` | Complete system catalogue with file map & implementation status (~1,082 lines) |
| `MESH_EVOLUTION.md` | Analytics, benchmarking, routing optimization (~634 lines) |
| `21-SYSTEM-MESH-GUIDE.md` | Operational guide for the mesh (~654 lines) |
| `DESIGN.md` | Dual design-system token registry ("Underground Wave Glitch" + "Luminous Clinical Luxury", ~634 lines) |
| `EXECUTION_ARCHITECTURE.md` | Secure execution infrastructure (~702 lines) |
| `ORCHESTRATION_ARCHITECTURE.md` | Agent orchestration, routing, planning (~566 lines) |
| `KNOWLEDGE_ARCHITECTURE.md` | Three-layer memory model, vector embeddings (~508 lines) |
| `ai-config/docs/` | Canonical 44-mesh context docs (ESSENCE, KNOWLEDGE_GRAPH_SUMMARY, NEXT_STEPS, PRE_COMPUTATION_INDEXED) + architecture/roadmap/file-map. Legacy consumer-product content pending cleanup. |
| `ai-config/PRE_COMPUTATION_INDEXED.md` | Task-typed context index (bugfix / feature / security / design / default) |
| `MESH_HEALTH_REPORT_*.md` | System health status reports |

---

## Adapter coverage

`ai-config/` is the canonical source of truth. IDE-specific files (`.cursor/rules`, `.github/copilot-instructions.md`, `.claude`, `.continue`, `.kilocode`, `.opencode`, `.devin`, `.windsurfrules`, …) are **generated adapters** — 33 targets total, kept in sync by `npm run ai-config:sync` and verified by `npm run rules:check` in CI.

---

## License

Proprietary — All rights reserved.