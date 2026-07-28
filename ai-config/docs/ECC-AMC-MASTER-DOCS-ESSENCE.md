# ALIEN 44-System Mesh — Essence Reference

**Version:** 44-Mesh 2026.07.28
**Purpose:** Compressed context reduction layer (~2.5K tokens). Load full docs (`architecture.md`, `MESH_INDEX.md`, `ARCHITECTURE.md`) only when detailed subsystem/agent/skill routing is needed.

---

## Stack (DO NOT CHANGE)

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

❌ NEVER: external LLM dependency for the probe, second mesh engine, partial subsystem registration, consumer-product coupling in mesh-core

---

## Priority Hierarchy

1. Mesh integrity — all 44 subsystems `available: true` (non-negotiable)
2. Security / compliance (PII redaction, secret guard, sandboxed plugins)
3. 7-Phase Pipeline (Analyze → Prune → Upgrade → Optimize → Validate → Polish → Growth)
4. Semantic skill routing (zero-config, always on)
5. Agent capacity (8–12 parallel slots per task, dispatched in waves via `ALIEN_WAVE_SIZE`)
6. Agency Catalog Bridge (System 42) — zero-orphan guarantee for skill_id → agent_name routing
7. Adapter sync — `ai-config/` is canonical, generated adapters must not drift

**Three non-negotiables:** Mesh integrity · Security/compliance · Semantic routing

---

## 44-System Mesh (cluster topology)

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

- **Cognitive** (1-7, 24, 26-27, 29-31, 42): AI/ML, skill routing, agent orchestration, memory, knowledge graph, model router, repository cognition, execution/context intelligence, adaptive planning, **agency catalog bridge**
- **Infrastructure** (4, 5, 8, 10, 18, 19, 22, 23, 25): Logging, validation, security, performance, analytics, deployment, runtime kernel, event mesh, self-evolution
- **Growth** (9, 12-15, 20): SEO, CRO, content quality, structured data, internal linking, trust
- **Polish** (11, 16, 17): UX microinteractions, brand consistency, accessibility
- **Orchestrator** (21, 28): Final polish gatekeeper, durable workflow
- **Hermes Enhancement** (32-37): Skill evolution, persistent memory v2, plugin system, MCP integration, cron scheduler, messaging gateway
- **Crawler Capability Wave** (38-41): Web crawl engine, deep crawl traversal, content extraction intelligence, crawl source intelligence (ported from crawl4AI)
- **Design DNA Cluster** (43-44): Design DNA extraction (223-field schema-governed profile, 3-dimension reference analysis), visual effects rendering (DNA JSON + content → HTML/CSS/JS, 9 effect templates, `prefers-reduced-motion` discipline)

---

## 7-Phase Pipeline

Analyze → Prune → Upgrade → Optimize → Validate → Polish → Growth

---

## Mesh Capacity (full power)

| Metric | Value |
|--------|-------|
| Subsystems | 44 (across 8 clusters) |
| Agents registered | 168 |
| Skills available | 903 (256D embeddings) |
| Total agent capacity | 2,016 concurrent slots |
| Max concurrent per agent | 12 |
| Skills assignable per agent | 12 |
| Division agents (System 42) | 13 |
| Skill → agent mappings (System 42) | 305+ |
| Orphaned skill_ids | 0 (zero-orphan guarantee) |

---

## Agency Catalog Bridge (System 42)

Loads `runtime/bridge/skill_agent_map.json` (305+ entries) at boot, registers **13 division agents**: Academic, Design, Engineering, GameDevelopment, Marketing, PaidMedia, Product, ProjectManagement, Security, SpatialComputing, Specialized, Support, Testing. Overlays legacy inline `_EXTRA_SKILL_AGENT_MAP`. `_auto_map_orphaned_skills()` ensures every `skill_id` in `skills.json` resolves to at least one agent (zero-orphan guarantee). Without System 42, imported agency skills fall back to `ALIEN` / `EngineeringAgent` catch-all.

---

## Skills Routing

- 903 skills with 256D deterministic hash embeddings + OpenAI `text-embedding-3-small`
- Risk profile: low / medium / high / unknown
- Selection: `semantic_score * 0.15 + description_score * 0.35 + keyword_hint * 0.50`
- Always on, zero-config

---

## Architecture & File Map

```
ALIEN.py              Master launcher — all 44 subsystems (~463 KB, single Python entry point)
runtime/              Python runtime — 57+ modules (core mesh engine)
  ├── interfaces.py       Cluster, SystemId, Result[T,E], Subsystem ABC
  ├── events.py           Cluster-isolated event bus
  ├── bootstrap.py        Runtime entry point, wires all modules
  ├── kernel/             System 22 (lifecycle FSM, policy gates, telemetry)
  ├── event_mesh/         System 23 (publisher, store, replay, DLQ)
  ├── memory/             System 7 + 33 (session, compression, 256D, PII scrub, FTS5)
  ├── orchestration/      System 3 (router, planner, scheduler, aggregator)
  ├── model_router/       System 26 (16 providers, capability scoring)
  ├── knowledge/          System 24 (schema, enrichment, retrieval, reasoning)
  ├── security/          System 8 (credential vault, secret mgmt, PII redaction)
  ├── self_evolution/    System 25 (learning signals, agent ranking)
  ├── agents/            16 agent types (engineering, performance, planner, RAG, …)
  ├── workflow/          System 28 (durable workflow, state machines, checkpoints)
  ├── repository/        System 27 (AST, symbol index, dependency graph)
  ├── growth/  ux/  deployment/  hermes/  execution/
  ├── crawler_wave/      Systems 38–41 (crawl4AI port)
  ├── design_dna/        Systems 43–44 (design-dna port)
  └── bridge/           System 42 (skill_agent_map.json, 305+ mappings)

alien-systems/          44 system implementations (one directory per system)
  └── system-NN-<slug>/ e.g. system-01-secure-tool-action-wrapping …

alien-infrastructure/   TypeScript/Python infra layer
  ├── db/ validation/ mcp-integration/ plugin-system/
  ├── messaging-gateway/ cron-scheduler/ context-compression/ api/

mesh-core/              TS core runtime (@44mesh/core)
mesh-flow/              Flow decorations (@decorators)
mesh-{agents,tools,skills,memory,knowledge,governance,observability}/

ai-config/              Canonical AI/IDE config (single source of truth)
  ├── docs/  platform/  ide/  prompts/  rules/  contexts/  hooks/  generated/
  └── PRE_COMPUTATION_INDEXED.md

skills/                 Skills registry
  ├── skills.json           903 skills, 256D embeddings
  └── skill-to-system-map.json
core/                   Shared Python utilities (embeddings, logging)
orchestrator/           Polish conductor entry point
db/                     Session state (JSON persistence)
obsidian-second-brain/  44-command AI-first vault research toolkit
```

---

## High-Value Files (Always Read Before Editing)

| File | Purpose |
|------|---------|
| `ALIEN.py` | Master launcher — all 44 subsystems, single Python entry point |
| `runtime/bootstrap.py` | Runtime entry point — wires all modules |
| `runtime/interfaces.py` | Cluster, SystemId, Result[T,E], Subsystem ABC |
| `runtime/events.py` | Cluster-isolated event bus |
| `skills/skills.json` | 903-skill registry (256D embeddings) |
| `runtime/bridge/skill_agent_map.json` | System 42 — 305+ skill→agent mappings, 13 division agents |
| `ARCHITECTURE.md` | Full 44-system architecture (~1,750 lines) |
| `MESH_INDEX.md` | Complete system catalogue with file map & status (~1,082 lines) |
| `ai-config/PRE_COMPUTATION_INDEXED.md` | Task-typed context index |

---

## Security Architecture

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

## Performance Targets (mesh runtime)

| Metric | Target |
|--------|--------|
| Probe cold | < 1.0s |
| Probe warm | < 0.2s |
| Full 44-probe (non-compact, parallel) | ~5–6s |
| Cache TTL | 60s (`/tmp/alien_probe_cache/`, override `ALIEN_PROBE_CACHE_TTL=0`) |
| Parallel agents per task | 8–12 (via `ALIEN_WAVE_SIZE`) |

External LLM API call: not required for the probe. To enable LLM-enhanced routing: `python3 ALIEN.py . --task "..." --model "<provider/model>"`.

---

## Active Priorities

| Priority | Area | Status |
|----------|------|--------|
| P0 | Mesh integrity (44/44 systems online) | ✅ Complete |
| P1 | Agency Catalog Bridge (System 42) | ✅ Complete — 13/13 divisions, 305+ mappings, 0 orphans |
| P2 | Skill registry growth | ✅ Complete — 903 skills, 256D embeddings |
| P3 | Sub-agent pool | ✅ Complete — 168 agents, 2,016 slots |
| P4 | Adapter coverage (8 IDEs) | ✅ Complete |
| P5 | Knowledge graph sync (`/graphify . --update`) | ✅ Complete |

---

## Dev Commands

```bash
# Probe (Python, no external dependency on target)
python3 44mesh/ALIEN.py . --task "<describe what you want analysed>"

# Mesh CLI (TypeScript core)
mesh init && mesh dev && mesh run <flow> && mesh trace && mesh visualize

# Standard validation
npm install && npm run lint && npm run typecheck && npm run build
npm run test && npm run test:coverage

# AI config sync (canonical → 8 adapters, zero drift)
npm run ai-config:sync && npm run rules:check

# DB
npm run db:migrate && npm run db:generate && npm run db:studio && npm run db:validate
```
