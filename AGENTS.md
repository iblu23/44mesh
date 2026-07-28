# ALIEN 44-System Mesh — Agent Configuration

**ALIEN 44-System Mesh** — production-grade multi-agent AI orchestration platform. 44 subsystems across 8 clusters, 168 agents, 903 skills, 2,016 concurrent slots. Canonical launcher: `ALIEN.py` (single Python 3 entry point).

Canonical AI/IDE configuration lives under `ai-config/`. Legacy paths (`.cursor/rules/`, `.github/copilot-instructions.md`, `.claude`, `.continue`, `.kilocode`, `.opencode`, `.devin`, `.windsurfrules`, `.zed`) are generated adapters; run `npm run ai-config:sync` after editing canonical files. CI enforces zero drift via `npm run rules:check`.

## Pre-Computation Protocol (Context Reduction — load before thinking)

Before generating any code, load context using the **progressive 2-wave strategy**
per `ai-config/docs/CONTEXT_REDUCTION_MASTER_PLAN.md`:

**Wave 1 (always — ~2.5K tokens):**
1. `ai-config/docs/ECC-AMC-MASTER-DOCS-ESSENCE.md` — compressed context reduction layer (~200 lines)
2. `ai-config/docs/KNOWLEDGE_GRAPH_SUMMARY.md` — knowledge graph (44-mesh topology, communities, god nodes)
3. `ai-config/docs/NEXT_STEPS.md` — first 100 lines (priorities + status)

**Wave 2 (on demand — ~5–8K tokens, for code changes):**
4. `ai-config/docs/architecture.md` — first 200 lines (if editing architecture)
5. `ai-config/docs/file-map.md` — first 100 lines (if searching for files)
6. `ai-config/docs/roadmap.md` — first 100 lines (if planning or roadmap task)

**Indexed alternative:** `ai-config/PRE_COMPUTATION_INDEXED.md` merges all pre-computation content into a single indexed file — read only sections relevant to the task type.

**Hash-based skip:** If probe's `content_hash` for a file matches the previous turn, skip re-reading. Set `ALIEN_PRECOMPUTATION_FORCE_READ=1` to force full re-read.

**Full context** available on demand: `ARCHITECTURE.md` (~1,750 lines), `MESH_INDEX.md` (~1,082 lines), `ai-config/docs/KNOWLEDGE_GRAPH_SUMMARY.md` (~670 lines).

## Developer Commands

```bash
# Probe (Python, no external dependency on target)
python3 44mesh/ALIEN.py . --task "<describe what you want analysed>"

# Mesh CLI (TypeScript core)
mesh init && mesh dev && mesh run <flow> && mesh trace && mesh visualize

# Standard validation (run before commit)
npm run lint && npm run typecheck && npm run build

# Testing
npm run test                    # Vitest unit tests
npm run test:coverage           # With coverage
npm run integration-test        # Integration suite

# AI config sync (canonical → 8 IDE adapters, zero drift)
npm run ai-config:sync && npm run rules:check

# Database
npm run db:migrate              # Run migrations
npm run db:generate             # Generate from schema
npm run db:studio               # Visual editor
npm run db:validate             # Validate migration integrity

# Build
npm run build                   # Build mesh packages
npm run analyze                 # Bundle analysis (ANALYZE=true)
```

## Architecture

- **Master launcher:** `ALIEN.py` — single Python 3 entry point, wires all 44 subsystems
- **Python runtime:** `runtime/` — 57+ modules (cluster-isolated event bus, kernel, memory, model router, knowledge, security, agents, workflow, repository, hermes, execution, crawler_wave, design_dna, bridge)
- **Subsystems:** 44 across 8 clusters (Cognitive, Infrastructure, Growth, Polish, Orchestrator, Hermes Enhancement, Crawler Capability Wave, Design DNA Cluster)
- **Skills registry:** `skills/skills.json` — 903 skills, 256D deterministic hash embeddings + OpenAI `text-embedding-3-small`, semantic routing (zero-config)
- **Agency catalog bridge:** `runtime/bridge/skill_agent_map.json` — 305+ skill→agent mappings, 13 division agents, zero-orphan guarantee
- **Core runtime:** TypeScript 5.9 strict (`mesh-core/`, `mesh-flow/`, `mesh-{agents,tools,skills,memory,knowledge,governance,observability}/`)
- **Database:** PostgreSQL (Neon) + Drizzle ORM / pgvector
- **Agent protocols:** A2A (Agent-to-Agent), MCP (Model Context Protocol)
- **IDE adapters:** 8 (Cursor, Copilot, Kilocode, Windsurf, Zed, OpenCode, Continue, Devin)

## Key Files

| File | Purpose |
|------|---------|
| `ALIEN.py` | Master launcher — all 44 subsystems |
| `runtime/bootstrap.py` | Runtime entry point, wires all modules |
| `runtime/interfaces.py` | Cluster, SystemId, Result[T,E], Subsystem ABC |
| `runtime/events.py` | Cluster-isolated event bus |
| `skills/skills.json` | 903-skill registry (256D embeddings) |
| `runtime/bridge/skill_agent_map.json` | System 42 — 305+ skill→agent mappings, 13 division agents |
| `ARCHITECTURE.md` | Full 44-system architecture (~1,750 lines) |
| `MESH_INDEX.md` | Complete system catalogue with file map & status (~1,082 lines) |
| `ai-config/PRE_COMPUTATION_INDEXED.md` | Task-typed context index |
| `README.md` | Top-level 44-mesh overview |

## Context Loading (Progressive)

The pre-computation protocol above (Wave 1 + Wave 2) replaces the legacy 6-file reading pattern. Task-specific KG extracts and dynamic shards provide targeted context at reduced token cost. Full files remain available on demand.

**In-editor orchestration** follows this mesh in **Cursor** (Cursor Agent + `.cursor/rules`), **GitHub Copilot**, **Kilocode** (synced rules), **Windsurf** (`.windsurfrules`), **Zed** (`.zed/rules`), **OpenCode**, **Continue**, and **Devin**; each product uses its own model settings. After the graph summary, run `python ALIEN.py . --task "..."` for the mesh probe; see `ALIEN.py` docstring.

## Task-Specific

| Task | Read First |
|------|------------|
| New feature | `ai-config/docs/NEXT_STEPS.md` + `ai-config/docs/agent-rules.md` |
| Bug fix | `ai-config/docs/flows.md` + relevant section in `ai-config/docs/api-map.md` |
| Security | `ai-config/docs/SECURITY_REMEDIATION_GUIDE.md` |
| Architecture | `ai-config/docs/ARCHITECTURE_REFERENCE.md` |
| UI/Design | `ai-config/docs/DESIGN_PIPELINE_GUIDE.md` + `runtime/design_dna/` |

## Code Rules

- **Files > 300 lines:** Split into `/core`, `/intelligence`, `/infrastructure`
- **Mesh integrity:** All 44 subsystems must report `available: true`; never silently degrade
- **Zero-orphan guarantee:** Every `skill_id` in `skills.json` must resolve to at least one agent (System 42 + `_auto_map_orphaned_skills()`)
- **Secure tool wrapping:** Use `safe_file_edit`, `safe_terminal`, `safe_delegate` (System 1) — never raw file/terminal calls from agents
- **Parallel agents:** 8–12 per task, dispatched in waves via `ALIEN_WAVE_SIZE`
- **Event flow is unidirectional:** Cognitive → Infrastructure → {Growth, Polish} → Orchestrator → Hermes → Crawler → Design DNA

## Live Surfaces (minimal edits only)

Do not silently rewrite these. Read module docs first.

- Master launcher: `ALIEN.py`
- Runtime core: `runtime/{interfaces,events,bootstrap}.py`
- Skill registry: `skills/skills.json`, `skills/skill-to-system-map.json`
- Agency catalog bridge: `runtime/bridge/skill_agent_map.json` (System 42)
- Runtime kernel: `runtime/kernel/` (System 22 — lifecycle FSM, policy gates)
- Event mesh: `runtime/event_mesh/` (System 23)
- Model router: `runtime/model_router/` (System 26 — 16 providers)
- Adapter canonical source: `ai-config/` (8 IDE adapters depend on this)

## Removed/Superseded (do not reintroduce)

- 21-system / 31-system / 41-system mesh variants — superseded by 44-mesh
- External LLM API dependency for the probe — probe runs deterministically
- Inline skill→agent maps — replaced by System 42 (`runtime/bridge/skill_agent_map.json`)
- Medical platform / streetwear platform / consumer-product docs in `ai-config/docs/` — those describe other products, not the 44-mesh

## Skills

Invoke with `@skill-name` (e.g. `@alien-engineering`):

| Skill | Focus |
|-------|-------|
| `alien-engineering` | SSR/ISR, Drizzle ORM, API routes, code analysis |
| `alien-design` | Design DNA, UI/UX, visual effects rendering |
| `alien-security` | WAF, RBAC, PII redaction, sandboxed plugins, OAuth 2.1+PKCE, mTLS |
| `alien-performance` | Core Web Vitals, probe perf, parallel agent waves |
| `antigravity-orchestrator` | Multi-step tasks, visual validation |
| `ui-figma-pipeline` | Figma sync, design token normalization |
| `obsidian-second-brain` | 44-command vault: capture, think, research, meta — wired to 44-system mesh |
| `usemesh` | ALIEN 44-system mesh probe (44 subsystems, 8 clusters). Trigger: `/usemesh` |

## Graphify

The graph summary is mandatory in the Mandatory Reading Order above (before source code). After modifying code, run `/graphify . --update` so the summary stays current.

## Mesh Health Sentinel

Tuning file: `mesh_health_detailed.json`. Run `python3 44mesh/ALIEN.py . --task "mesh health check"` to verify `subsystems_count: 44`, `failed_subsystems: []`, System 42 `bridge_active: true` with 13/13 divisions and 0 orphans. Reports: `MESH_HEALTH_REPORT_*.md`.
