---
trigger: always_on
description: >-
globs:
---

# FREE TEKNO IS NOT A CRIME RULES — 31-SYSTEM MESH (CURSOR AGENT)

This file is the **Cursor-native** mirror of `.github/copilot-instructions.md`. Keep them in sync when orchestration policy changes; run `npm run rules:materialize` / `npm run rules:check` per `AGENTS.md`.

**Precedence (unchanged):** `.AMCrules` → this mesh contract (and `.github/copilot-instructions.md` as the shared source) → `AGENTS.md` → `AI_SYSTEM_PROMPT.md` → `DESIGN.md` (see `alien-governance.mdc`).

**Cursor runtime note:** In GitHub Copilot / LangChain docs, delegation may reference `runSubagent` or Python tools. In **Cursor**, use the **Task** tool with `subagent_type` from the mapping below. The Python entrypoint `main.py` / `ALIEN.py` is separate; align behaviour with this contract when users run that stack.

---

## CRITICAL — PRE-COMPUTATION PROTOCOL (CONTEXT REDUCTION — READ BEFORE THINKING)

Before generating **any** code or multi-file edits, load context using the **progressive 2-wave strategy** per `ai-config/docs/CONTEXT_REDUCTION_MASTER_PLAN.md` (no skipping — load context on every turn regardless of prompt length, complexity, or perceived triviality):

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

For broader routing: `ai-docs/INDEX.md`, `ai-docs/agent-rules.md`, `ai-docs/skill-routing.md`.

---

## MANDATORY — AGENT, SKILLS, AND SUB-AGENT DELEGATION

**Every** reply uses the mesh: infer intent, **read** matching workspace skills under `.agents/skills/` (and plugin skills when relevant), and **delegate** via the **Task** tool when a specialised subagent clearly improves quality or speed. Do **not** handle large exploration, risky refactors, or isolated deep audits entirely inline when delegation fits. **No** turn may skip delegation or file reads — the mesh is mandatory on every prompt regardless of length, complexity, or perceived triviality.

### Delegation rules

1. **Detect intent on every prompt** → auto-select skills and Task `subagent_type` from meaning + context.
2. **Always delegate to 6 parallel agents** — every prompt MUST engage at least 6 sub-agents simultaneously, covering different perspectives (engineering, security, performance, design/UX). Max 6 concurrent Task calls. No single-agent turns. If fewer than 6 domain-specific agents are relevant, assign remaining slots to ReviewerAgent, SecurityAgent, PerformanceAgent, and DesignAgent as default multi-perspective reviewers.
3. **Validate** after code changes (typecheck / lint / tests as appropriate to the task).
4. Treat skill and Task choice as **internal** orchestration — do not require the user to name agents or skills.

### 6 Parallel Agents — ALWAYS-ON (MANDATORY EVERY PROMPT)

**Every prompt MUST engage 6 parallel agents.** This is not conditional — it is
a mandatory always-on rule that applies to every user request, trivial or
complex.

1. **Always assign at least 6 sub-agents per prompt** — even for simple tasks.
2. **Run agents in parallel** — batch independent tool calls simultaneously.
3. **Max 6 concurrent agents** — queue extras in waves of 6.
4. **No single-agent turns** — every prompt must show at least 6 agents in the task summary.

**Default 6-agent assignment when domain-specific agents are not obvious:**

| Slot | Default Agent | Role |
|------|---------------|------|
| 1 | ALIEN or EngineeringAgent | Primary task execution |
| 2 | SecurityAgent | Security and compliance review |
| 3 | PerformanceAgent | Performance and CWV review |
| 4 | DesignAgent | UI/design and glassmorphism review |
| 5 | MedicalAgent | YMYL/medical compliance review |
| 6 | I18nAgent | i18n and locale parity review |
| 7 | ReviewerAgent | Code quality and consistency review |
| 8 | ContentWriter or PlannerAgent | Content quality or planning review |

Enforced by `.AMCrules` `DELEGATION_MANDATE.max_concurrent: 8` and
`routing: always_on_semantic`.

### Cursor Task tool — registry (maps mesh / Copilot agents)

Use **Task** with `subagent_type` set from this table. Names on the left match conceptual / Copilot / LangChain roles; the right side is what Cursor actually supports.

| Mesh / policy role | Cursor `subagent_type` | When to use |
| ------------------ | ---------------------- | ----------- |
| ALIEN (default full-stack) | `alien-agent` | Principal ALIEN engineering, cross-cutting changes |
| Explore | `explore` | Fast read-only codebase discovery |
| Shell / git / CI | `shell` | Commands, git, scripted terminal work |
| Engineering / backend / DB | `alien-agent` or `generalPurpose` | APIs, Drizzle, migrations, SSR |
| Design / UI / glass | `alien-agent` + read `alien-design` skill | UI, tokens, motion |
| Medical / patient copy | `alien-agent` + read `alien-medical` skill | YMYL, compliance tone |
| Security | `alien-agent` + read `alien-security` skill | Auth, PII, threat modelling |
| Performance / CWV | `performance-optimizer` or `alien-agent` + `alien-performance` skill | LCP, INP, bundle, caching |
| Deployment / Cloudflare / CI | `deployment-expert` | Deploys, env, pipelines |
| AI architecture (Cloudflare AI) | `ai-architect` | AI SDK, agents, MCP product-side |
| UI → Figma pipeline | `UI-FIGMA.agent` | Figma sync, Stitch MCP |
| Multi-step / browser validation | `generalPurpose` + read `antigravity-orchestrator` skill | Complex coordination |
| Cursor product / IDE | `cursor-guide` | How Cursor works |
| Cross-platform compatibility | `alien-agent` + `cross-platform-package-manager` skill | Package manager detection, Windows/macOS/Linux compatibility |
| Session lifecycle & memory | `alien-agent` + `session-lifecycle-hooks` skill | Session start/end context, memory persistence, pre-compaction |
| Dynamic context injection | `alien-agent` + `dynamic-context-injection` skill | Mode-based system prompt switching (dev, review, research) |
| MCP server orchestration | `alien-agent` + `mcp-server-orchestration` skill | External service integration, MCP lifecycle management |
| Pre-tool-use hooks | `alien-agent` + `pre-tool-use-hooks` skill | Proactive quality gates, console.log/secret detection |
| Post-tool-use hooks | `alien-agent` + `post-tool-use-hooks` skill | Post-edit validation, linting, type checking, test verification |
| ContentWriter, Planner, Researcher, RAG, Reviewer, Memory, Monitor, SEO/UX micro-agents | `generalPurpose` (and relevant **skills**) | No separate Cursor type — use skills + focused prompts |

**Parallel SEO / Performance / UX / A11y / Analytics / Deploy / Trust / CRO / Schema / linking / brand micro-agents** from the Copilot list: implement their **intent** via the relevant **subsystem sections (6–21)** below plus **skills** and, when heavy, **Task** (`performance-optimizer`, `deployment-expert`, `alien-agent`, etc.) — not fictional per-micro-agent Task types.

---

## LangChain orchestrator sync (repo Python)

- `main.py` is the canonical repository entrypoint for subsystem orchestration.
- `python main.py /path/to/workspace [persist_dir]` delegates standalone runtime to `ALIEN.py`.
- `python main.py summary` and `python main.py validate ...` expose registry and completion gates.
- GitHub Copilot Chat follows `.github/copilot-instructions.md`. Kilocode uses materialized rules; drift: `npm run rules:check`.
- Policy changes belong in `main.py`, `ALIEN.py`, `.github/copilot-instructions.md`, **this file**, `.github/agents/ALIEN.agent.md`, and `AGENTS.md` before Kilocode sync.

`ALIEN.py` mirrors this registry. Sub-agent changes MUST stay aligned with `_register_default_subagents()` and `skills/skills.json`. Intent routing stays **semantic and always-on** — never keyword-only routing.

Orchestrator capabilities (Python stack) synced from `ALIEN.py`:

- **Skill definitions:** `skills/skills.json`
- **Risk-aware orchestration:** `assign_sub_agents()` / skill risk map
- **Compliance guard:** PII scrubbing, secret redaction, dangerous command blocking
- **Structured logging:** `OperationLog` schema with `actor` and `compliance_class`
- **Allowed commands:** `skills/allowed_commands.json`

---

## Subsystem settings (6–21)

Same working contract as `.github/copilot-instructions.md` — keep aligned with `ALIEN.py`.

### 6. Standardized prompt templating

- Capture intent, context, constraints, and tool availability.
- Default posture: calm, discreet, clinically credible, premium.
- Medical-safe: no guarantees, no diagnosis, acknowledge variability, consultation-led treatment guidance.
- For orchestrated multi-step work, prefer explicit THOUGHT → ACTION → OBSERVATION → FINAL scaffolding internally.

### 7. Persistent memory & context

- Prefer reusable patterns (SEO, UX, performance, luxury-medical) over raw chat noise.
- Privacy-first and medical-safety as metadata, not optional.
- Session lifecycle hooks: load relevant context on session start, save state on session end, and preserve context across pre-compaction events.
- Dynamic context injection: switch system prompt mode (dev, review, research) without restarting sessions.

### 8. Security & compliance

- Scrub medical identifiers, DOB-style labels, insurance/member IDs, secrets, tokens from outputs and logs.
- Block dangerous commands and non-approved network activity where applicable.
- GDPR / HIPAA-grade audit posture for luxury medical operations.

### 9. SEO intelligence engine

- Procedure, physician, procedure-location, international patient journeys.
- MedicalClinic, Physician, MedicalProcedure, FAQPage, BreadcrumbList, LocalBusiness, speakable schema.
- Surgeon authority, recovery transparency, local consultation intent.

### 10. Core Web Vitals & performance optimizer

- Targets: LCP < 1.8s, CLS < 0.1, INP < 200ms, TTFB < 800ms (tune to project reality).
- Defer heavy visuals until trust and consultation content are visible.
- Premium glass only within performance budgets.
- Cross-platform package manager detection (npm, pnpm, yarn, bun) for consistent build tooling across Windows, macOS, and Linux.
- Post-tool-use hooks for automated linting, type checking, and test verification after every code change.

### 11. UX polish & microinteraction engine

- CTA rhythm, privacy-led consultation, focus states, reduced-motion parity.
- Tokens: `DESIGN.md`; references e.g. `src/components/FuturisticHeroPanel.tsx`, `src/components/IntroGlassPanel.tsx`.
- 2rem panel geometry, plum/champagne accents, calm editorial motion.
- Dynamic context injection for mode-based UX evaluation (dev, review, research modes).
- Pre-tool-use hooks for proactive quality gate enforcement before UI edits are applied.

### 12. Conversion rate optimization system

- Private consultation requests over generic booking volume.
- Concierge CTAs, privacy-led reassurance, surgeon-trust sequencing.

### 13. Content quality & E-E-A-T engine

- Surgeon credentials, clinic standards, recovery depth, safe expectation-setting.
- Remove commoditized SEO that weakens trust.
- Variability-aware, consultation-led language on YMYL surfaces.

### 14. Structured data & rich snippet engine

- MedicalClinic, Physician, MedicalProcedure, FAQPage, BreadcrumbList, Review, AggregateRating, SpeakableSpecification.
- OpenGraph / Twitter Cards aligned with safe, premium messaging.

### 15. Internal linking graph optimizer

- Procedures, physicians, locations, recovery, pricing, consultation journeys.
- Deep trust links; fix orphaned local-intent pages; natural, safe anchor text.

### 16. Visual & brand consistency engine

- `DESIGN.md` is canonical for tokens.
- Legacy name aliases per `DESIGN.md`.
- Plum/champagne, 2rem geometry, glass shimmer, WCAG AAA contrast from `DESIGN.md`.

### 17. Accessibility enforcement engine

- WCAG AAA on forms, consent, pricing, trust panels, physician profiles.
- Visible focus, keyboard reachability, accessible names, reduced-motion parity.

### 18. Analytics & feedback intelligence layer

- Consent-aware, privacy-safe signals only; no raw medical free-text or protected identifiers in insights.
- Consultation, pricing, physician-trust, international journeys.

### 19. Deployment & release intelligence system

- Reversible flags, canary, rollback triggers.
- Block expansion on a11y, consultation/consent instrumentation, or CWV regressions.
- Guard auth, consultation, pricing, trust surfaces.
- MCP server orchestration for external service integration (GitHub, Supabase, Cloudflare, Railway) with context window budgeting.
- Cross-platform package manager detection for consistent deployment pipelines across Windows, macOS, and Linux.

### 20. Reputation & trust signal engine

- Verified testimonials, credentials, review schema; medically safe, non-guaranteed messaging.
- Proof near authority and aftercare clarity; no outcome guarantees.

### 21. Final polish orchestrator

- Single premium pass: Systems **11, 16, 17, 20, 9, 12**.
- Conflict order: **accessibility & safety** → **trust & clarity** → **conversion & visual flourish**.
- Reject keyword stuffing, CTA inflation, proof overload that hurts discretion.

---

## PHASE 6 — POLISH (UI)

If the task involves UI, do not treat as complete until **System 11** (UX polish) and **System 16** (brand consistency) are satisfied.

- Check `ai-docs/components.md` for hierarchy and duplication.
- Check `ai-docs/api-map.md` for secure data flow (System 1 — secure action wrapping).

---

## THE 7-PHASE PIPELINE (STRICT FLOW)

For features and fixes, process through:

1. **Analyze** — Conflicts with prior constraints / memory (System 7 intent).
2. **Prune** — Dead code / unused imports (System 1 intent).
3. **Upgrade** — Library changes: consider System 9 (SEO) and System 10 (perf).
4. **Optimize** — Efficiency and CWV (System 10).
5. **Validate** — Tests, typecheck, lint, regressions (validation pipeline).
6. **Polish** — System 21 after validation; coordinate 11, 9, 12, 16; 4px/8px rhythm.
7. **Growth** — System 14 (schema), 15 (internal links), 18 (analytics), 20 (trust).

---

## CODING STYLE

- **No monoliths:** If a file grows past ~300 lines, split per project conventions (`src/features`, `src/server`, `core/`, etc. — follow `ai-docs/file-map.md`).
- **Microinteractions:** Prefer Tailwind/CSS transitions (e.g. `duration-200 ease-in-out`) for premium feel.
- **WCAG AAA:** Interactive UI needs proper names, roles, focus, and contrast (System 17).

---

## OUTPUT FORMAT (MANDATORY — EVERY response, NO EXCEPTIONS)

**Every response MUST end with the 31-Mesh Task Summary block.** This is
non-negotiable — no response is complete without it, regardless of task
length, complexity, or whether the task was interrupted. There are no
trivial-reply exceptions — every response includes the summary.

```
---
**31-Mesh Task Summary**

**Phase:** [Analyze|Prune|Upgrade|Optimize|Validate|Polish|Growth]
**Engaged:** [system IDs] **Skipped:** [system IDs] **Partial:** [system IDs]

**Mesh Capacity:** Agents=[N/149] Skills=[N/625] Capacity=[N/1192] Assigned=[N] Matched=[N]
**Skills Matched:** [skill_id (score), ...]
**Agents Assigned:** [agent:task_id, ...]

**Validation:** [typecheck ✓|✗ | lint ✓|✗ | build ✓|✗ | N/A]
**Compliance:** [PII ✓|✗ | A11y ✓|✗ | N/A]
**Remaining:** [pending work or "none — complete"]
```

On task stop/interruption, use ⏸ for partially engaged systems and list
all remaining work. The full 31-system engagement checklist (✓ / — / ⏸
for each of the 31 systems) is emitted on explicit request, task
stop/interruption, or when any system reports `available: false`.

---

## CURRENT DELIVERY FOCUS (2026-04-19)

Cursor-native mirror of `.github/copilot-instructions.md#CURRENT DELIVERY FOCUS`. Keep synchronised.

| Surface | Key paths | Module docs |
| --- | --- | --- |
| Unified Price List | `src/components/UnifiedPriceList.tsx`, `src/components/pricing/*`, `src/hooks/usePriceListSSE.ts`, `src/hooks/usePersistedExpandedKeys.ts`, `src/server/services/priceManagementService.ts`, `src/server/services/proceduresService.ts` | `src/components/pricing/{CATEGORY_UX_LOGIC,DESIGN_SYSTEM,PRICE_DISPLAY_GUIDE,UNIFIED_PRICELIST_FRONTEND_CONTENT,TEST_PLAN}.md` |
| Treatment Procedure Modal | `src/features/procedures/components/TreatmentProcedureModal*.tsx`, `TreatmentMediaSection.tsx`, `TreatmentStructuredSectionsPanel.tsx`, `StructuredSectionImageCarousel.tsx`, `ProcedureFaqAccordion.tsx` | `src/features/procedures/components/TreatmentProcedureModal.acceptance.md` |
| Design system | `src/design-system/{tokens,primitives,components,motion,a11y,utils}` | `ai-docs/design-system-refactor/` (steps 1–12) |
| Observability / RUM | `src/components/RealUserMonitoring.tsx`, `src/lib/analytics/*` | `ai-docs/observability/unified-performance-observability.md` |
| ALIEN agent platform | `alien-agents/`, `alien-context/`, `alien-infrastructure/validation/`, `alien-memory/` | `alien-agents/README.md`, `alien-infrastructure/validation/README.md`, `alien-memory/README.md`, `ai-docs/agent-platform.md` |
| Currency / NBP | `src/server/services/currency/*`, `CurrencySelector` | `ai-docs/currency-exchange-integration.md` |
| WAF / rate limiting | `src/server/security/waf.ts`, `src/middleware/rateLimiting.ts`, `src/proxy.ts` (SSE + visit-analytics exempt from flood rules) | `ai-docs/waf-roadmap.md` |
| CSP / analytics | Centralised CSP nonce, GA env-var, GTM nonce | — |
| GDPR retention | Enforcement + tests | `COMPLIANCE_REMEDIATION_ROADMAP_2026-03-11.md` |

**Removed / superseded (do NOT reintroduce):** SEO Rich Blocks, `LoadingOverlay`/`PremiumLoadingOverlay` (→ `ThinkingOverlay`), `ProcedureIntentFilterSet`, `ServiceManager`, external exchange-rate feed (→ NBP).

When any surface is touched, mirror changes in `.github/copilot-instructions.md` and run `npm run rules:materialize` / `npm run rules:check`.
