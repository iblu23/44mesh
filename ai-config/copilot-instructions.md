# ALIEN PROJECT RULES: THE 31-SYSTEM MESH

> **Canonical rules:** Stack, architecture, security, performance, i18n, theme,
> and 31-system mesh rules now live in `ai-config/CANONICAL_RULES.md` (single
> source of truth). This file contains Copilot-specific routing and delegation
> only. Run `npm run ai-config:sync` after editing canonical files.

# CRITICAL: PRE-COMPUTATION PROTOCOL (CONTEXT REDUCTION — READ BEFORE THINKING)

Before generating any code, load context using the **progressive 2-wave strategy**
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

After ingesting the graph summary, **in-editor orchestration** uses this contract in **GitHub Copilot** (VS Code / Copilot Chat), **Cursor** (Cursor Agent + `.cursor/rules`), **Kilocode** (synced `alien.md`), **Windsurf** (Cascade + `.windsurfrules`), and **Zed** (Assistant + `.zed/rules`). Each product uses **its own** model and billing configuration — not repository `OPENAI_API_KEY` for normal IDE chat. Use `python ALIEN.py <workspace_root>` only when you intentionally run the optional standalone LangChain launcher or mesh utilities (see `ALIEN.py` at repo root).

**Mesh probe CLI (no external LLM API):** `python ALIEN.py <workspace_root> [persist_dir] --task "<user prompt>"` runs deterministic routing through subsystem **2** (skill registry) and subsystem **3** (sub-agent assignment) with stable local embeddings. In the ALIEN checkout under **Cursor**, `beforeSubmitPrompt` runs this automatically (see `.cursor/hooks.json`); logs append under `.cursor/hooks/logs/`. **Copilot, Kilocode, Windsurf, and Zed** do not ship that hook — run the same command manually or from automation if you want the probe. The active IDE agent must still apply the full 31-system contract every turn; the probe does not replace any IDE’s model layer.

# MANDATORY: AGENT & SUB-AGENT DELEGATION

**Every reply MUST leverage the agent army.** Do not handle tasks inline when a specialised sub-agent exists.

## Delegation Rules

1. **Detect intent on every prompt** → auto-select skills and sub-agents via semantic intent detection.
2. **Delegate to the correct sub-agent(s)** from the registry below.
3. **Always run 6 parallel agents** — every prompt MUST engage at least 6 sub-agents simultaneously, covering different perspectives (engineering, security, performance, design/UX). Max 6 concurrent. No single-agent turns.
4. **Always validate** via the Validation Pipeline after code changes.
5. **Record** skill selections and sub-agent assignments in structured logs.

### Always-On Routing Policy

- Routing is automatic for every prompt.
- The user does not need to provide keywords, prefixes, activation phrases, or explicit agent selection.
- Infer the task domain from the full request meaning, current workspace context, and recent task history.
- Treat agent and skill selection as internal orchestration, not something the user has to manage.

### 6 Parallel Agents — ALWAYS-ON (MANDATORY EVERY PROMPT)

**Every prompt MUST engage 6 parallel agents.** This is not conditional — it is
a mandatory always-on rule that applies to every user request, trivial or
complex.

1. **Always assign at least 6 sub-agents per prompt** — even for simple tasks,
   assign 6 agents to cover different perspectives.
2. **Run agents in parallel** — batch independent tool calls and agent
   delegations simultaneously. Never serialize agent calls that can run
   concurrently.
3. **Max 6 concurrent agents** — do not exceed 6 simultaneous agent
   delegations. If more than 4 are needed, queue them in waves of 6.
4. **No single-agent turns** — every prompt must show at least 6 agents
   assigned in the task summary. If fewer than 6 agents are relevant, assign
   the remaining slots to ReviewerAgent, SecurityAgent, PerformanceAgent, and
   DesignAgent as default multi-perspective reviewers.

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

## Sub-Agent Registry (use `runSubagent` tool or `Agent` LangChain tool)

| Agent                       | When to Invoke                                  |
| --------------------------- | ----------------------------------------------- |
| **ALIEN**                     | Default full-stack engineering, all domains     |
| **Explore**                 | Fast read-only codebase search, file discovery  |
| **ContentWriter**           | Copy, headlines, CTAs, FAQs, safety validation  |
| **EngineeringAgent**        | Backend, API routes, DB, migrations, SSR/ISR    |
| **DesignAgent**             | UI, glassmorphism, animations, theme tokens     |
| **MedicalAgent**            | Patient content, compliance, medical UX         |
| **SecurityAgent**           | WAF, auth, RBAC, PII, GDPR, threat modeling     |
| **PerformanceAgent**        | LCP, INP, bundle, caching, Lighthouse           |
| **I18nAgent**               | Translation, locale routing, next-intl          |
| **UIFigmaAgent**            | Figma sync, token normalization, Stitch MCP     |
| **AntigravityOrchestrator** | Complex multi-step tasks, visual validation     |
| **PlannerAgent**            | Task decomposition, workflow graphs             |
| **ResearcherAgent**         | External research, best practices, advisories   |
| **RAGKnowledgeAgent**       | Context retrieval, knowledge base, memory       |
| **ReviewerAgent**           | Code review, quality gates, compliance sign-off |
| **MemoryAgent**             | Task history, long-running context persistence  |
| **MonitorAgent**            | Performance monitoring, anomaly tracking        |

### SEO Sub-Agents

KeywordStrategist, ContentOptimizer, TechnicalSEOAuditor, BacklinkAnalyst

### Performance Sub-Agents

CriticalRenderPathAnalyzer, AssetCompressor, LazyLoadController, CacheStrategyManager

### UX Polish & Microinteraction Engine Sub-Agents

MicrointeractionOptimizer, VisualRhythmAuditor, CTAInteractionDesigner, AccessibilityPolisher

### Accessibility Enforcement Engine Sub-Agents

ContrastRatioAuditor, KeyboardNavigationAuditor, ScreenReaderSemanticAnalyzer, AriaComplianceChecker

### Analytics & Feedback Intelligence Layer Sub-Agents

HeatmapAnalyst, ScrollBehaviorTracker, SessionReplayAnalyst, DropoffDetector, InsightGenerator

### Deployment & Release Intelligence System Sub-Agents

CanaryReleaseManager, RollbackDirector, FeatureFlagOrchestrator, PerformanceRegressionSentinel

### Reputation & Trust Signal Engine Sub-Agents

TestimonialFormatter, TrustBadgeStrategist, SocialProofOptimizer, ReviewSchemaManager

### Final Polish Orchestrator Sub-Agents

PremiumPolishConductor

### CRO System Sub-Agents

BehaviorAnalyst, LuxuryCopyStrategist, PatientJourneyArchitect, ConversionExperimentDesigner

### Content Quality & E-E-A-T Engine Sub-Agents

SurgeonAuthorityValidator, PatientExperienceAuditor, MedicalAuthorityMapper, TrustSignalContinuityChecker

### Structured Data & Rich Snippet Engine Sub-Agents

StructuredDataGenerator, SchemaValidator, OpenGraphBuilder, EntityExtractor

### Internal Linking Graph Optimizer Sub-Agents

TopicClusterModeler, LinkEquityCalculator, AnchorTextGenerator, OrphanPageDetector

### Visual & Brand Consistency Engine Sub-Agents

ColourTokenAuditor, TypographyAuditor, SpacingGridAuditor, IconStyleAuditor, GradientComplianceAuditor, AnimationComplianceAuditor

## LangChain Orchestrator Sync

## Canonical Orchestrator Contract

## Authority And Precedence

- `.AMCrules` is the workspace-wide governance layer for every agent, sub-agent, and orchestrator in this repository.
- This file is the source-of-truth orchestration contract for **GitHub Copilot Chat**, **Cursor** (keep `.cursor/rules/*.mdc` aligned), **Kilocode** (materialized under `.kilocode/rules/` plus the user copy from `npm run rules:sync`), **Windsurf** (`.windsurfrules` — synced from `ai-config/rules/windsurfrules` via `npm run ai-config:sync`), and **Zed** (`.zed/rules` — synced from `ai-config/ide/zed/rules` via `npm run ai-config:sync`).
- **Cursor-native mirror:** `.cursor/rules/000-alien-cursor-orchestrator-contract.mdc` — same policy as this file, adapted for Cursor (Task tool, repo-relative paths); update it whenever this file changes materially.
- When both apply, satisfy `.AMCrules` for global safety, phase, and state-machine requirements, then use this file for Copilot / Cursor / Kilocode / Windsurf / Zed routing, sync, and packaging details.

- `main.py` is the canonical repository entrypoint for subsystem orchestration.
- `python main.py /path/to/workspace [persist_dir]` delegates standalone runtime execution to `ALIEN.py`.
- `python main.py summary` and `python main.py validate ...` expose the extracted System 21 registry and completion-gate utilities.
- **GitHub Copilot Chat** must follow this file. **Kilocode** must use the synchronized copies at `.kilocode/rules/alien.md` (via `npm run rules:materialize`) and `~/.kilocode/rules/alien.md` (via `npm run rules:sync`); drift must be checked with `npm run rules:check`. **Windsurf** must stay aligned via `.windsurfrules` after `npm run ai-config:sync`. **Zed** must stay aligned via `.zed/rules` after `npm run ai-config:sync`; drift is checked by `npm run rules:check`.
- Any orchestration-policy change must be reflected in `main.py`, `ALIEN.py`, this file, `.github/agents/ALIEN.agent.md`, `AGENTS.md`, the Cursor mirror (`.cursor/rules/000-alien-cursor-orchestrator-contract.mdc`), Windsurf rules, and Zed rules before declaring sync complete.

The `ALIEN.py` orchestrator mirrors this registry identically. Changes to sub-agents here MUST be reflected in `_register_default_subagents()` and `skills/skills.json`.

Intent routing in `ALIEN.py` is semantic and always on. This file must never drift back to keyword-only or manually activated routing.

Single source-of-truth rule: after every prompt, route execution through the 31-system orchestrator contract (Systems 1-31, with System 21 as final arbitration) via `main.py` -> `ALIEN.py` -> `run_alien_task()`.

Orchestrator capabilities synced from `ALIEN.py`:

- **Skill definitions**: `skills/skills.json` (33 skills, 100% embedding coverage)
- **Risk-aware orchestration**: `assign_sub_agents()` reads per-skill risk levels from `skill_risk_map` propagated by the skill registry
- **Compliance guard**: PII scrubbing (12+ medical PII fields including PESEL, diagnosis, insurance_id), secret redaction, dangerous command blocking
- **Structured logging**: `OperationLog` schema 1.1 with `actor` and `compliance_class` (standard / hipaa / gdpr) for audit trail compliance
- **Allowed commands**: `skills/allowed_commands.json` terminal sandbox (24 commands with risk levels and timeouts)

## Subsystem Settings (6-21)

These settings define the working contract for ALIEN subsystem orchestration and should remain aligned with the implementation in ALIEN.py.

### 6. Standardized Prompt Templating

- Always capture intent, context, constraints, and tool availability.
- Default prompt posture: calm, discreet, clinically credible, premium.
- Preserve medical-safe constraints in every prompt: no guarantees, no diagnosis, acknowledge variability, direct treatment decisions toward consultation.
- Use explicit THOUGHT → ACTION → OBSERVATION → FINAL scaffolding for orchestrated runs.

### 7. Persistent Memory & Context

- Persist task summaries with skills used, sub-agents used, context tags, compliance class, and core constraints.
- Favor reusable context such as SEO, UX, performance, and luxury-medical patterns over raw conversational noise.
- Treat privacy-first and medical-safety constraints as memory metadata, not optional commentary.

### 8. Security & Compliance

- Scrub medical-context identifiers, DOB-style labels, insurance/member identifiers, secrets, and tokens from outputs and logs.
- Block dangerous commands and non-approved network activity.
- Maintain GDPR / HIPAA-grade audit posture for luxury medical operations.

### 9. SEO Intelligence Engine

- Optimize for procedure pages, physician pages, procedure-location intersections, and international patient journeys.
- Prioritize MedicalClinic, Physician, MedicalProcedure, FAQPage, BreadcrumbList, LocalBusiness, and speakable schema.
- Elevate surgeon authority, recovery transparency, and local consultation intent.

### 10. Core Web Vitals & Performance Optimizer

- Performance targets: LCP < 1.8s, CLS < 0.1, INP < 200ms, TTFB < 800ms.
- Defer heavy visual systems until trust and consultation content are visible.
- Preserve premium glass fidelity only inside those budgets.

### 11. UX Polish & Microinteraction Engine

- Refine CTA rhythm, privacy-led consultation affordances, focus states, and reduced-motion parity.
- Align token vocabulary with the Canonical Token Registry in `DESIGN.md`, using `src/components/FuturisticHeroPanel.tsx` and `src/components/IntroGlassPanel.tsx` as implementation references.
- Treat 2rem panel geometry, plum-scale decorative lines, champagne edge accents, and calm editorial motion as first-class system tokens.

### 12. Conversion Rate Optimization System

- Optimize for private consultation requests, not generic booking volume.
- Favor concierge-style CTA language, privacy-led reassurance, and surgeon-trust sequencing over promotional urgency.
- Diagnose confidence drop-off across procedure, physician, pricing, and international-patient pathways.

### 13. Content Quality & E-E-A-T Engine

- Reinforce surgeon credentials, clinic standards, recovery depth, and medically safe expectation-setting.
- Remove commoditized SEO patterns that weaken trust or luxury positioning.
- Require variability-aware language and consultation-led treatment guidance on YMYL surfaces.

### 14. Structured Data & Rich Snippet Engine

- Prioritize MedicalClinic, Physician, MedicalProcedure, FAQPage, BreadcrumbList, Review, AggregateRating, and SpeakableSpecification markup.
- Keep OpenGraph and Twitter Cards aligned with medically safe, premium consultation messaging.
- Prefer schema plans that strengthen procedure, physician, and location intersections.

### 15. Internal Linking Graph Optimizer

- Model internal linking around procedures, physicians, locations, recovery guides, pricing, and consultation journeys.
- Prefer deep trust links over homepage repetition and detect orphaned local-intent pages aggressively.
- Keep anchor text medically safe, natural, and consultation-supportive.

### 16. Visual & Brand Consistency Engine

- Treat the Canonical Token Registry in `DESIGN.md` as the single source of truth for ALIEN visual tokens.
- Use `src/components/FuturisticHeroPanel.tsx` and `src/components/IntroGlassPanel.tsx` as implementation references, and map legacy names `FuturisticHeroHeader` and `IntroPagePanel` through the aliases defined in `DESIGN.md`.
- Enforce the canonical plum/champagne palette, 2rem panel geometry, decorative-line gradients, glass shimmer timing, and WCAG AAA contrast from `DESIGN.md`.

### 17. Accessibility Enforcement Engine

- Enforce WCAG AAA across consultation forms, consent surfaces, pricing disclosures, trust panels, and physician profile interactions.
- Preserve visible focus, keyboard reachability, accessible names, and reduced-motion parity even when premium minimalism would otherwise hide them.
- Prefer remediation that keeps language medically safe, variability-aware, and consultation-led in helper text, validation states, and announcements.

### 18. Analytics & Feedback Intelligence Layer

- Use consent-aware, privacy-safe behavioral signals only; do not route raw medical free-text or protected identifiers into analytics insights.
- Prioritize consultation, pricing, physician-trust, and international-patient journeys when interpreting heatmaps, scroll depth, replay, and drop-off.
- Convert evidence into ranked UX, CRO, and content actions that preserve discretion and premium trust.

### 19. Deployment & Release Intelligence System

- Release high-risk surfaces behind reversible feature flags with canary cohorts and explicit rollback triggers.
- Block rollout expansion when accessibility, consultation completion, consent instrumentation, or Core Web Vitals regress.
- Treat auth, consultation, pricing, and trust content as guarded surfaces requiring safety-first release decisions.

### 20. Reputation & Trust Signal Engine

- Use only verified testimonials, credentials, certifications, and review schema that support medically safe, non-guaranteed messaging.
- Avoid decorative trust clutter; place proof near surgeon authority, consultation reassurance, and aftercare clarity.
- Remove or soften outcome claims that imply guarantees, diagnosis, or unrealistic certainty.

### 21. Final Polish Orchestrator

- Coordinate Systems 11, 16, 17, 20, 9, and 12 as a single premium-finish pass.
- Resolve conflicts in this order: accessibility and safety first, trust and clarity second, conversion and visual flourish third.
- Preserve the luxury-clinic tone by rejecting keyword stuffing, CTA inflation, or proof overload that weakens discretion or elegance.

# THE "PHASE 6: POLISH" REQUIREMENT

If the task involves UI, you are forbidden from finishing until System 11 (UX Polish) and System 16 (Brand Consistency) are applied.

- Check `ai-docs/components.md` for existing hierarchy to prevent duplication.
- Check `ai-docs/api-map.md` to ensure data flow follows the Secure Action Wrapping (System 1).

## THE 7-PHASE PIPELINE (STRICT FLOW)

When I ask for a feature or fix, you must process it through these phases:

1. **Analyze**: Use System 7 (Memory) to see if this task conflicts with previous tasks.
2. **Prune**: Scan for unused imports or dead functions using System 1.
3. **Upgrade**: If using a library, check System 9 (SEO) and System 10 (Perf) for impact.
4. **Optimize**: Ensure $O(n)$ efficiency and Core Web Vitals (System 10) compliance.
5. **Validate**: Run System 5 (Validation Pipeline) to ensure zero regressions.
6. **Polish**: Run System 21 (Final Polish Orchestrator) after validation, coordinating Systems 11, 9, 12, and 16. Use 4px/8px spacing scales.
7. **Growth**: Inject System 14 (Schema), System 15 (Internal Links), System 18 (Analytics), and System 20 (Trust Signals).

## CODING STYLE

- **No Monoliths**: If a file > 300 lines, split it into the `/core`, `/intelligence`, or `/infrastructure` folders.
- **Microinteractions**: Always include Tailwind/CSS transitions (e.g., `duration-200 ease-in-out`) for "Premium" feel.
- **WCAG AAA**: All UI elements MUST have `aria-` attributes and contrast ratios > 7:1.

## OUTPUT FORMAT (MANDATORY — EVERY response, NO EXCEPTIONS)

**Every response MUST end with the 31-Mesh Task Summary block.** This is
non-negotiable — no response is complete without it, regardless of task
length, complexity, or whether the task was interrupted.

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

As of 2026-04-19 these surfaces are live and must not be silently rewritten; read the referenced module docs first and make minimal, additive edits.

| Surface | Key paths | Module docs |
| --- | --- | --- |
| Unified Price List | `src/components/UnifiedPriceList.tsx`, `src/components/pricing/*` (40+), `src/hooks/usePriceListSSE.ts`, `src/hooks/usePersistedExpandedKeys.ts`, `src/server/services/priceManagementService.ts`, `src/server/services/proceduresService.ts` | `src/components/pricing/{CATEGORY_UX_LOGIC,DESIGN_SYSTEM,PRICE_DISPLAY_GUIDE,UNIFIED_PRICELIST_FRONTEND_CONTENT,TEST_PLAN}.md` |
| Treatment Procedure Modal | `src/features/procedures/components/TreatmentProcedureModal.tsx`, `TreatmentMediaSection.tsx`, `TreatmentStructuredSectionsPanel.tsx`, `StructuredSectionImageCarousel.tsx`, `ProcedureFaqAccordion.tsx` | `src/features/procedures/components/TreatmentProcedureModal.acceptance.md` |
| Design system scaffold | `src/design-system/{tokens,primitives,components,motion,a11y,utils}` | `ai-docs/design-system-refactor/` (steps 1–12) |
| Observability / RUM | `src/components/RealUserMonitoring.tsx`, `src/lib/analytics/*` | `ai-docs/observability/unified-performance-observability.md` |
| ALIEN agent platform (in-repo) | `alien-agents/{core,specialists,subagents}`, `alien-agents/core/ParallelExecutionEngine/`, `alien-agents/contracts/`, `alien-context/`, `alien-infrastructure/validation/`, `alien-memory/` | `alien-agents/README.md`, `alien-infrastructure/validation/README.md`, `alien-memory/README.md`, `ai-docs/agent-platform.md` |
| Currency / exchange | NBP source; `src/server/services/currency/*`; `CurrencySelector` | `ai-docs/currency-exchange-integration.md` |
| WAF / rate limiting | SSE + visit-analytics flood-rule exemptions (`src/server/security/waf.ts`, `src/middleware/rateLimiting.ts`, `src/proxy.ts`) | `ai-docs/waf-roadmap.md` |
| CSP / analytics | Centralised CSP nonce (`src/app/layout.tsx`), GA env-var (`NEXT_PUBLIC_GA_MEASUREMENT_ID`), GTM nonce | — |
| GDPR retention | Enforcement + tests (`src/server/security/gdprRetention*`) | `COMPLIANCE_REMEDIATION_ROADMAP_2026-03-11.md` |

### Removed / superseded (do not reintroduce)

- SEO Rich Blocks feature (removed 2026-04-16)
- `LoadingOverlay`, `PremiumLoadingOverlay` → replaced by `ThinkingOverlay`
- `ProcedureIntentFilterSet`, `ServiceManager`
- External exchange-rate feed → migrated to NBP

When editing any surface above, mirror changes into the Cursor contract at `.cursor/rules/000-alien-cursor-orchestrator-contract.mdc`, keep **Windsurf** (`.windsurfrules`), **Zed** (`.zed/rules`), and **Kilocode** rules in sync via `npm run ai-config:sync`, then `npm run rules:materialize` / `npm run rules:check` (and `npm run rules:sync` when updating user Kilocode copies).
