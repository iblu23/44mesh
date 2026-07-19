# 37-System Mesh / ALIEN

**FREE TEKNO IS NOT A CRIME** — Underground Rave Soundsystem Collective Platform.

A production-grade multi-agent AI orchestration platform spanning **37 interconnected subsystems** across **6 clusters**, coordinating **691 skills** and **151 agents**. The mesh provides a complete runtime for autonomous AI agent operation: semantic skill routing, event-driven orchestration, persistent memory, knowledge graph intelligence, multi-provider model routing, self-evolution, security compliance, and more.

---

## Architecture

### 6 Clusters — Unidirectional Dependency Flow

```
COGNITIVE (11 systems) ──→ INFRASTRUCTURE (10 systems)
                                   │
                           ┌───────┴────────┐
                           ▼                ▼
                     GROWTH (6)       POLISH (3)
                           │                │
                           └────────┬───────┘
                                    ▼
                            ORCHESTRATOR (1)
                                    │
                                    ▼
                         HERMES ENHANCEMENTS (6)
```

| Cluster | Systems | Purpose |
|---------|---------|---------|
| **Cognitive** | 1–3, 6–7, 24, 26–27, 29–31 | AI/ML pipeline: tool security, skill routing (691 skills, 256D embeddings), sub-agent orchestration (151 agents), prompt templating, memory, knowledge graph, model router (16 providers), repository cognition, execution/context intelligence, adaptive planning |
| **Infrastructure** | 4–5, 8, 10, 18–19, 22–23, 25 | Structured logging, validation pipeline, security & compliance (PII redaction, secret filtering), Core Web Vitals optimizer, analytics, deployment intelligence, runtime kernel (lifecycle FSM, quotas, policy gates), event mesh (pub/sub), self-evolution engine |
| **Growth** | 9, 12–15, 20 | SEO intelligence, conversion rate optimization, content quality & E-E-A-T, structured data (JSON-LD, Schema.org), internal linking graph, reputation & trust signals |
| **Polish** | 11, 16–17 | UX microinteractions, visual/brand consistency (8px grid enforcement), WCAG AAA accessibility |
| **Orchestrator** | 21, 28 | Final Polish Orchestrator — meta-layer gatekeeper validating completion through Growth + Polish clusters + task-specific rules. Durable workflow engine with checkpointed execution, human gates, retry/rollback |
| **Hermes Enhancement** | 32–37 | Skill evolution, persistent memory v2 (FTS5), plugin system (sandboxed lifecycle), MCP integration (OAuth 2.1+PKCE, mTLS), cron scheduler, messaging gateway (20+ adapters) |

### 7-Phase Pipeline

```
Analyze → Prune → Upgrade → Optimize → Validate → Polish → Growth
```

---

## Repository Structure

```
/
├── ALIEN.py                    # Master launcher — all 37 subsystems (10,818 lines)
├── main.py                     # System 21 — FinalPolishOrchestrator (541 lines)
├── runtime/                    # Python runtime — 57 modules (core mesh engine)
│   ├── interfaces.py           #   Core contracts: Cluster, SystemId, Result[T,E], Subsystem ABC
│   ├── events.py               #   Cluster-isolated event bus
│   ├── bootstrap.py            #   Runtime entry point, wires all modules
│   ├── kernel/                 #   Lifecycle FSM, policy gates, resource quotas, telemetry
│   ├── event_mesh/             #   Event backbone: publisher, store, replay, DLQ, schema registry
│   ├── memory/                 #   Session manager, context compression, embeddings (256D), PII scrubbing
│   ├── orchestration/          #   Router, planner, scheduler, aggregator, conflict resolution
│   ├── model_router/           #   Multi-provider router (16 providers), capability scoring, fusion engine
│   ├── knowledge/              #   Knowledge graph: schema, enrichment, retrieval, reasoning
│   ├── security/               #   Credential vault, secret management, PII redaction
│   ├── self_evolution/         #   Learning signals, agent ranking, optimization
│   ├── agents/                 #   16 agent types (engineering, performance, planner, RAG, etc.)
│   ├── workflow/               #   Durable workflow engine, state machines, checkpoints
│   ├── repository/             #   AST analysis, symbol indexing, dependency graphs
│   ├── growth/                 #   SEO, conversion optimization engines
│   ├── ux/                     #   Microinteraction engine, transitions, readability
│   ├── deployment/             #   Canary rollout, rollback, release intelligence
│   ├── hermes/                 #   Hermes enhancement implementations
│   ├── execution/              #   Sandbox, permissions, audit, recovery
│   └── hermes/                 #   Systems 32–37 implementations
│
├── alien-systems/              # 37 system implementations (one per directory)
│   ├── system-01-secure-tool-action-wrapping/
│   ├── system-02-dynamic-skill-registry/
│   ├── ...
│   └── system-37-messaging-gateway/
│
├── alien-infrastructure/       # TypeScript/Python infrastructure layer
│   ├── db/                     #   Drizzle ORM schemas (PostgreSQL), pgvector knowledge base
│   ├── validation/             #   Deterministic validation pipeline (a11y, performance, compliance)
│   ├── mcp-integration/        #   MCP client/server, OAuth, tool filtering
│   ├── plugin-system/          #   Plugin discovery, lifecycle hooks, sandbox
│   ├── messaging-gateway/      #   Telegram, Discord, Slack, Webhook adapters
│   ├── cron-scheduler/         #   Cron job store, webhook handler, delivery manager
│   ├── context-compression/    #   Context compression utilities
│   └── api/                    #   Agent OS API
│
├── mesh-core/                  # TypeScript core runtime (@31mesh/core)
│   └── src/
│       ├── types/              #   Complete type system (855 lines)
│       ├── flow/               #   Event-driven Flow engine + FlowBuilder + Visualizer
│       ├── agents/             #   Agent registry, task DAG, capability routing
│       ├── tools/              #   MCP tool layer (filesystem, shell, LSP, git, package)
│       ├── skills/             #   Versioned skill packages with semver resolution
│       ├── knowledge/          #   Code knowledge engine, AST parser, chunkers
│       ├── memory/             #   Vector store, OpenAI embedder, local embedder
│       ├── governance/         #   Policy engine, audit log (HMAC chain), secrets, DLP scanner
│       ├── a2a/                #   Agent-to-Agent protocol (capability routing, heartbeat)
│       ├── process/            #   Sequential & hierarchical process patterns
│       ├── testing/            #   Test generator, evaluation runner (TS, Python, Go, Rust, Java, C#)
│       └── cli/                #   CLI: init, dev, run, trace, visualize, export, import
│
├── mesh-flow/                  # TypeScript flow decorations (@decorators)
├── mesh-agents/                # Agent subsystem (scaffold)
├── mesh-tools/                 # Tool subsystem (scaffold)
├── mesh-skills/                # Skills subsystem (scaffold)
├── mesh-memory/                # Memory subsystem (scaffold)
├── mesh-knowledge/             # Knowledge subsystem (scaffold)
├── mesh-governance/            # Governance subsystem (scaffold)
├── mesh-observability/         # Observability subsystem (scaffold)
│
├── ai-config/                  # Canonical AI/IDE configuration (source of truth)
│   ├── docs/                   #   88 documentation files
│   ├── platform/               #   Agent, memory, context, skill definitions
│   ├── ide/                    #   Per-IDE configs (Cursor, OpenCode, Claude, Zed, Kilocode, Continue, Devin)
│   ├── prompts/                #   System prompts, writing skills, chatbot config
│   └── rules/                  #   Governance rules (.AMCrules, .windsurfrules)
│
├── obsidian-second-brain/      # 44-command AI-first vault research toolkit (Python)
│
├── skills/                     # Skills registry
│   ├── skills.json             #   691 skills with 256D embeddings (187,717 lines)
│   └── system-map.json         #   Subsystem-to-skill mapping
│
├── core/                       # Shared Python utilities (embeddings, logging)
├── orchestrator/               # Polish conductor entry point
├── db/                         # Session state (JSON persistence)
│
├── .cursor/                    # Cursor IDE configuration
├── .github/                    # GitHub Actions CI/CD (11 workflows) + Copilot config
├── .claude/                    # Claude Code configuration
├── .zed/                       # Zed editor configuration
├── .kilo/ .kilocode/           # Kilocode configuration
├── .opencode/                  # OpenCode configuration
├── .continue/                  # Continue.dev configuration
├── .devin/                     # Devin configuration
│
├── ARCHITECTURE.md             # Full 37-system architecture (1,726 lines)
├── DESIGN.md                   # Master design token registry (634 lines)
│                               #   "Underground Wave Glitch" (rave) + "Luminous Clinical Luxury" (medical)
├── AGENTS.md                   # Agent configuration & developer commands
├── CLAUDE.md                   # Claude Code instructions
├── MESH_INDEX.md               # Complete system index (1,082 lines)
├── MESH_EVOLUTION.md           # Continuous improvement framework (634 lines)
├── 21-SYSTEM-MESH-GUIDE.md     # 31-system operational guide (654 lines)
├── .ALIENrules                 # 37-system governance contract (650 lines)
└── .AMCrules                   # AMC governance protocol (424 lines)
```

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| **AI Runtime** | Python 3.11+ |
| **Core Runtime** | TypeScript 5.9 (strict), Node.js |
| **Database** | PostgreSQL (Neon) + Drizzle ORM / pgvector |
| **Agent Protocol** | A2A (Agent-to-Agent), MCP (Model Context Protocol) |
| **Embeddings** | Deterministic 256D hash embeddings, OpenAI text-embedding-3-small |
| **Model Router** | 16 providers with capability scoring, cost optimization, sticky sessions |
| **Schema Validation** | AJV (JSON Schema — Python), TypeScript types (TS) |
| **Serialization** | JSON, YAML, MsgPack, Protobuf |
| **Testing** | Vitest (TS), pytest (Python) |
| **CI/CD** | GitHub Actions — 11 workflows (lint, test, security, perf, lighthouse, theme) |
| **IDE Support** | Cursor, Copilot, Kilocode, Windsurf, Zed, OpenCode, Continue, Devin |

---

## Key Systems

- **/use-alien** — 37-system mesh probe with 8 parallel sub-agents, pre-computation context engine
- **/graphify** — Code/docs → knowledge graph → clustered communities → HTML + JSON
- **Obsidian Second Brain** — 44-command vault with capture / think / research / meta workflows
- **Final Polish Orchestrator** (System 21) — Meta-layer gatekeeper for production readiness
- **Runtime Kernel** (System 22) — Lifecycle FSM, policy gates, resource quotas, telemetry
- **Event Intelligence Mesh** (System 23) — Cluster-isolated pub/sub with replay, DLQ, observability
- **Self-Evolution Engine** (System 25) — Learning signals, agent ranking, continuous optimization
- **Model Intelligence Router** (System 26) — Multi-provider AI model routing with capability scoring
- **Skill Evolution** (System 32) — Create/patch/delete skills, CuratorEngine, 256D SkillIndex

---

## Quick Start

```bash
# Python runtime — explore subsystem interfaces
python ALIEN.py /path/to/target --task

# TypeScript mesh-core — build & test
cd mesh-core && npm install && npm test

# Install all TypeScript packages
npm install  # from root (workspace)
```

### Mesh CLI

```bash
mesh init          # Initialize project with sample flow
mesh dev           # Watch mode with auto-reload
mesh run <flow>    # Execute a flow
mesh trace         # View execution traces
mesh visualize     # Generate flow diagrams (Mermaid, GraphViz, Cytoscape.js)
```

### Developer Commands

```bash
npm run lint && npm run typecheck && npm run build  # Standard validation
npm run test                                         # Unit tests (vitest)
npm run test:coverage                                # With coverage
npm run ai-config:sync                               # Sync AI/IDE configs
```

---

## Documentation

| File | Description |
|------|-------------|
| `ARCHITECTURE.md` | Full 37-system architecture, interfaces, data flow (1,726 lines) |
| `MESH_INDEX.md` | Complete system catalogue with file map & implementation status (1,082 lines) |
| `MESH_EVOLUTION.md` | Analytics, benchmarking, routing optimization (634 lines) |
| `21-SYSTEM-MESH-GUIDE.md` | Operational guide for the mesh (654 lines) |
| `DESIGN.md` | Dual design system token registry (634 lines) |
| `EXECUTION_ARCHITECTURE.md` | Secure execution infrastructure (702 lines) |
| `ORCHESTRATION_ARCHITECTURE.md` | Agent orchestration, routing, planning (566 lines) |
| `KNOWLEDGE_ARCHITECTURE.md` | Three-layer memory model, vector embeddings (508 lines) |
| `ai-config/docs/` | 88 documentation files covering architecture, SEO, security, deployment, admin, components |
| `MESH_HEALTH_REPORT_*.md` | System health status reports |

---

## License

Proprietary — All rights reserved.
