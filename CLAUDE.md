# Claude Instructions — ALIEN Luxury Medical Platform

Canonical AI/IDE configuration lives under `ai-config/`. Legacy paths such as `ai-docs/`, `.claude`, `.cursor/rules/`, and `.github/copilot-instructions.md` are generated adapters; run `npm run ai-config:sync` after editing canonical files.

## 1. Master System Prompt

Apply [AI_SYSTEM_PROMPT.md](AI_SYSTEM_PROMPT.md) before any task-specific instruction. These rules are mandatory and cannot be overridden by task context:

- **Tone:** Calm, refined, professional. No hype, exaggeration, slang, or casual phrasing.
- **Medical safety:** Never guarantee results, never diagnose, always acknowledge variability, encourage consultation.
- **Brand:** Premium, exclusive, high-trust. Emphasise expertise and personalised care. No price-focused messaging.
- **Output:** Concise, elegant, structured. Default to safe general phrasing when certainty is limited.
- **Writing tasks:** Use reusable prompt templates in [AI_WRITING_SKILLS.md](AI_WRITING_SKILLS.md).

---

## 2. Pre-Computation Protocol (Context Reduction — load before thinking)

Before generating any code or content, load context using the **progressive 2-wave strategy**
per `ai-config/docs/CONTEXT_REDUCTION_MASTER_PLAN.md`:

**Wave 1 (always — ~2.5K tokens):**
1. `ECC-ALIEN-MASTER-DOCS-ESSENCE.md` — compressed context reduction layer (~200 lines)
2. `ai-docs/kg-<task_type>.md` — task-specific KG extract (bugfix, feature, security, design, default)
3. `ai-docs/NEXT_STEPS.md` — first 100 lines (priorities + status)

**Wave 2 (on demand — ~5-8K tokens, for code changes):**
4. `ai-docs/architecture.md` — first 200 lines (if editing architecture)
5. `ai-docs/file-map.md` — first 100 lines (if searching for files)
6. `ai-docs/roadmap.md` — first 100 lines (if planning or roadmap task)

**Dynamic shard loading:** Load targeted shards from `alien-context/shards/` based on
probe's `recommended_shards` output.

**Indexed alternative:** `ai-config/PRE_COMPUTATION_INDEXED.md` — single indexed file,
read only sections relevant to the task type.

**Hash-based skip:** If probe's `content_hash` matches the previous turn, skip re-reading.
Set `ALIEN_PRECOMPUTATION_FORCE_READ=1` to force full re-read.

**Full context** available on demand: `ECC-ALIEN-MASTER-DOCS.md` (full ~970 lines),
`ai-docs/KNOWLEDGE_GRAPH_SUMMARY.md` (full ~670 lines).

After the graph summary, rely on your **IDE agent** — **Cursor**, **GitHub Copilot**, **Kilocode**, **Windsurf**, or **Zed** — for orchestrated work (each has its own model configuration). Run `python ALIEN.py /home/iblu/ALIEN` (or your checkout path) only when you intentionally use the optional Python launcher or `--task` mesh probe; see `ALIEN.py` docstring.

Canonical orchestration contract: [.github/copilot-instructions.md](.github/copilot-instructions.md).
Workspace governance layer: `.AMCrules`.

---

## 3. Design System Authority

For all UI, design, and front-end work, [DESIGN.md](DESIGN.md) is the canonical source of truth.

1. Follow the semantic design language in `DESIGN.md` before introducing or modifying any visual element.
2. Reuse the ALIEN palette, geometry, depth model, typography, spacing rules, and Canonical Token Registry.
3. Preserve the GlassPanel layering model and transparent header behaviour.
4. Prefer existing repo components and theme tokens over ad hoc styling.
5. If Stitch HTML or screenshots are being converted, map them into the component system while preserving token authority.

**Conflict rule:** `DESIGN.md` overrides generic generation heuristics.

---

## 4. LangChain Orchestrator Runtime

All prompts route through the 31-system orchestrator. Runtime entrypoint:

```text
main.py  →  ALIEN.py  →  run_alien_task()
```

- **Runtime map:** [ALIEN_SUBSYSTEM_MAP.md](ALIEN_SUBSYSTEM_MAP.md) — full line-range index for all 31 subsystems.
- **System 21 entry:** `main.py` (`FinalPolishOrchestrator`; 8 px grid + multi-stage validation).
- **Subsystem summary:** [alien-systems/BOUNDARY_MAP.md](alien-systems/BOUNDARY_MAP.md).
- Keep `ALIEN.py` aligned with `.github/copilot-instructions.md` when subsystem behaviour or compliance rules change.

### 31-System Mesh Reference

| # | System | Runtime location |
| --- | --- | --- |
| 1 | Secure Tool Action Wrapping | `ALIEN.py:1806–2038` |
| 2 | Dynamic Skill Registry | `ALIEN.py:2041–2252` |
| 3 | Sub-Agent Orchestration Engine | `ALIEN.py:2255–2582` |
| 4 | Structured Operation Logging | `ALIEN.py:1341–1605` |
| 5 | Validation Pipeline | `ALIEN.py:2585–2734` |
| 6 | Standardised Prompt Templating | `ALIEN.py:2786–2915` |
| 7 | Persistent Memory & Context | `ALIEN.py:2918–3182` |
| 8 | Security & Compliance Enforcement | `ALIEN.py:3185–3443` |
| 9 | SEO Intelligence Engine | `ALIEN.py:3743–3801` |
| 10 | Core Web Vitals & Performance | `ALIEN.py:3804–3868` |
| 11 | UX Polish & Microinteraction Engine | `ALIEN.py:3870–3888` |
| 12 | Conversion Rate Optimisation | `ALIEN.py:3890–3908` |
| 13 | Content Quality & E-E-A-T | `ALIEN.py:3910–3928` |
| 14 | Structured Data & Rich Snippet Engine | `ALIEN.py:3930–3956` |
| 15 | Internal Linking Graph Optimiser | `ALIEN.py:3958–3984` |
| 16 | Visual & Brand Consistency Engine | `ALIEN.py:3986–4015` |
| 17 | Accessibility Enforcement Engine | `ALIEN.py:4017–4035` |
| 18 | Analytics & Feedback Intelligence | `ALIEN.py:4037–4056` |
| 19 | Deployment & Release Intelligence | `ALIEN.py:4058–4076` |
| 20 | Reputation & Trust Signal Engine | `ALIEN.py:4078–4096` |
| 21 | Final Polish Orchestrator | `ALIEN.py:4098–4133` |

---

## 5. Agent Platform

### In-repo TypeScript layer

| Directory | Role |
| --- | --- |
| `alien-agents/` | Core + specialist + subagent classes, ParallelExecutionEngine |
| `alien-context/` | Pre-computed shards and summaries |
| `alien-infrastructure/validation/` | Deterministic validation pipeline (typecheck, lint, WCAG, PII) |
| `alien-memory/` | Persistent memory with PII redaction, encryption, embeddings |
| `alien-systems/` | Codified implementations of all 31 systems |

Read module READMEs before editing: `alien-agents/README.md`, `alien-infrastructure/validation/README.md`, `alien-memory/README.md`.

### Delegation rules

1. **Detect intent on every prompt** → auto-select skills and sub-agents via semantic intent detection.
2. **Delegate to the correct sub-agent(s)** — do not handle inline when a specialised agent exists.
3. **Always run 6 parallel agents** — every prompt MUST engage at least 6 sub-agents simultaneously, covering different perspectives (engineering, security, performance, design/UX). Max 6 concurrent. No single-agent turns.
4. **Always validate** via the Validation Pipeline after code changes.
5. **Record** skill selections and sub-agent assignments in structured logs.

### Sub-agent registry

| Agent | When to invoke |
| --- | --- |
| **ALIEN** | Default full-stack engineering, all domains |
| **Explore** | Fast read-only codebase search, file discovery |
| **ContentWriter** | Copy, headlines, CTAs, FAQs, safety validation |
| **EngineeringAgent** | Backend, API routes, DB, migrations, SSR/ISR |
| **DesignAgent** | UI, glassmorphism, animations, theme tokens |
| **MedicalAgent** | Patient content, compliance, medical UX |
| **SecurityAgent** | WAF, auth, RBAC, PII, GDPR, threat modelling |
| **PerformanceAgent** | LCP, INP, bundle, caching, Lighthouse |
| **I18nAgent** | Translation, locale routing, next-intl |
| **UIFigmaAgent** | Figma sync, token normalisation, Stitch MCP |
| **AntigravityOrchestrator** | Complex multi-step tasks, visual validation |
| **PlannerAgent** | Task decomposition, workflow graphs |
| **ResearcherAgent** | External research, best practices, advisories |
| **RAGKnowledgeAgent** | Context retrieval, knowledge base, memory |
| **ReviewerAgent** | Code review, quality gates, compliance sign-off |
| **MemoryAgent** | Task history, long-running context persistence |
| **MonitorAgent** | Performance monitoring, anomaly tracking |

---

## 6. Domain Skills

Skills are auto-selected from intent — the user does not activate them manually.

| Skill | Path | Domain |
| --- | --- | --- |
| alien-engineering | `.agents/skills/alien-engineering/SKILL.md` | Architecture, SSR/ISR, DB, testing |
| alien-design | `.agents/skills/alien-design/SKILL.md` | Glassmorphism, UI, theme, animations |
| alien-medical | `.agents/skills/alien-medical/SKILL.md` | Luxury medical UX, branding, accessibility |
| alien-security | `.agents/skills/alien-security/SKILL.md` | WAF, auth, compliance, threat modelling |
| alien-performance | `.agents/skills/alien-performance/SKILL.md` | LCP, INP, FPS, bundle, caching |
| antigravity-orchestrator | `.agents/skills/antigravity-orchestrator/SKILL.md` | Multi-step tasks, visual validation, research |
| ui-figma-pipeline | `.agents/skills/ui-figma-pipeline/SKILL.md` | UI extraction, Figma sync, token normalisation |

---

## 7. Stack Snapshot

| Layer | Technology |
| --- | --- |
| Frontend | Next.js 16.2.1 App Router, TypeScript 5.9.3 strict, TailwindCSS 3.4.19 |
| Runtime | React 19.2.4 |
| State | @tanstack/react-query 5.90.20, zustand 5.0.11, Context |
| 3D | three 0.183.2 + @react-three/fiber 9.5.0 + @react-three/drei 10.7.7 |
| Backend | Next route handlers (App Router), `src/server` controllers/services/repositories |
| Database | PostgreSQL via Neon + pg 8.18.0 + Drizzle ORM 0.45.1 |
| i18n | next-intl 4.8.3 (locales: pl, en, de) |
| Agents | `alien-agents/`, `alien-context/`, `alien-infrastructure/validation/`, `alien-memory/` |
| Observe | @sentry/nextjs 10.46.0 + OpenTelemetry; RUM via `pagehide` / `visibilitychange` |
| Python runtime | `main.py` + `ALIEN.py` (31-system orchestrator, 5 951 lines) |

---

## 8. AI Document Registry

| Document | Purpose |
| --- | --- |
| [AI_SYSTEM_PROMPT.md](AI_SYSTEM_PROMPT.md) | Master identity, tone, medical safety, brand rules — applied first by all agents |
| [DESIGN.md](DESIGN.md) | Canonical design token authority — all UI decisions deferred here |
| [AGENTS.md](AGENTS.md) | Agent configuration, sub-agent registry, delivery focus, mirror policy |
| [AI_CHATBOT.md](AI_CHATBOT.md) | Chatbot implementation details and conversation patterns |
| [AI_WRITING_SKILLS.md](AI_WRITING_SKILLS.md) | Reusable prompt templates for structured copy tasks |
| [ALIEN_AGENT.md](ALIEN_AGENT.md) | Brief agent reference card |
| [ALIEN_SUBSYSTEM_MAP.md](ALIEN_SUBSYSTEM_MAP.md) | Line-range index of all 31 subsystems in `ALIEN.py` |
| [alien-context/shards/](alien-context/shards/) | Pre-computed governance, delivery priority, performance/SEO, pipeline, security shards |
| [alien-context/summaries/](alien-context/summaries/) | Architecture, file-map, roadmap, next-steps summaries |
| [.github/copilot-instructions.md](.github/copilot-instructions.md) | Canonical Copilot/Cursor/Kilocode orchestration contract |
| `.AMCrules` | Workspace-wide governance layer |

---

## Graphify

Before answering architecture questions, read `ai-docs/KNOWLEDGE_GRAPH_SUMMARY.md`. After modifying code, run `/graphify . --update`. The git `post-commit` hook (installed via `graphify hook install`) rebuilds `graphify-out/graph.json` automatically after every commit; `scripts/update-knowledge-graph.sh` syncs the `Obsidian Vault/Knowledge Graph.md` bridge note. See `AGENTS.md#Knowledge Graph & Vault Wiring` for the full 4-component wiring (graphify + Obsidian Vault + obsidian-min + obsidian-second-brain).

---

## 9. Current Delivery Focus (2026-04-19)

Before non-trivial edits, consult the live-surface index in `AGENTS.md#Current Delivery Focus` and `.github/copilot-instructions.md#CURRENT DELIVERY FOCUS`. Active surfaces this cycle:

1. **Unified Price List** — `src/components/UnifiedPriceList.tsx` + `src/components/pricing/*` (40+), SSE via `usePriceListSSE`, NBP exchange rates.
2. **Treatment Procedure Modal** — `src/features/procedures/components/TreatmentProcedureModal.tsx` + structured sections + FAQ + schema markup + multipart video.
3. **Design system scaffold** — `src/design-system/` primitives (Pagination, Tabs, Toast, etc.).
4. **Observability / RUM** — unload-safe telemetry via `pagehide` / `visibilitychange` in `RealUserMonitoring`.
5. **ALIEN agent platform** — `alien-agents/`, `alien-context/`, `alien-infrastructure/validation/`, `alien-memory/`.
6. **Security** — centralised CSP nonce, NBP exchange rates, GDPR retention enforcement, SSE + visit-analytics flood-rule exemptions.
7. **SEO Command Center** — `src/components/admin/seo-command-center/*`, `/api/admin/seo-command-center/*`, `page_seo_overrides` table.

Read module docs before editing active surfaces:
`src/components/pricing/{CATEGORY_UX_LOGIC,DESIGN_SYSTEM,PRICE_DISPLAY_GUIDE}.md`,
`src/features/procedures/components/TreatmentProcedureModal.acceptance.md`,
`alien-agents/README.md`, `alien-infrastructure/validation/README.md`, `alien-memory/README.md`.

### Removed / superseded — do not reintroduce

SEO Rich Blocks · `LoadingOverlay` / `PremiumLoadingOverlay` (→ `ThinkingOverlay`) · `ProcedureIntentFilterSet` · `ServiceManager` · external exchange-rate feed (→ NBP).
