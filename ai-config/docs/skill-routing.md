# Automatic Skill Routing — Context Reduction Layer

**Version:** 2026-03-30

This layer enables always-on automatic selection of skills and sub-agents based on the meaning of each prompt. The user does not need to specify keywords, activation phrases, or explicit agent names. It reduces prompt complexity, cuts token usage, ensures consistent orchestration, and improves output quality without additional prompt engineering.

---

## Table of Contents

1. [Overview](#overview)
2. [Execution Flow](#execution-flow)
3. [Skill Map](#skill-map)
4. [Intent Detection](#intent-detection)
5. [Matching Rules](#matching-rules)
6. [Fallback Behaviour](#fallback-behaviour)
7. [Constraints](#constraints)
8. [Examples](#examples)
9. [Output Behaviour](#output-behaviour)
10. [Registered Skills](#registered-skills)
11. [Future Enhancements](#future-enhancements)

---

## Overview

### Problem

Manual routing syntax and explicit skill selection create friction and produce inconsistent routing:

```text
Reference:
  agent: conversion
  rules: tone, medical
  skills: headline-generator, cta-optimizer

Task:
Improve homepage hero section
```

### Solution

Omit `skills` and omit activation phrases. The system infers the correct skills and sub-agents from the prompt intent automatically:

```text
Reference:
  agent: conversion
  rules: tone, medical

Task:
Improve homepage hero section
```

The system infers the task is conversion-copy work, resolves the relevant writing skills, and executes them automatically.

### Impact

| Metric                    | Before             | After         |
| ------------------------- | ------------------ | ------------- |
| Tokens per request        | Baseline           | 50–70% fewer  |
| Skill consistency         | Manual, varied     | Deterministic |
| Prompt engineering effort | Every request      | Near zero     |
| Output quality            | Operator-dependent | Standardised  |

---

## Execution Flow

```
1. Apply rules       → AI_SYSTEM_PROMPT.md + agent-specific rules
2. Load agent        → Select agent context (conversion, medical, assistant)
3. Detect intent     → Infer task domain semantically from prompt + workspace context
4. Select skills     → Rank skills by semantic similarity and capability fit
5. Execute skills    → Run matched skills in sequence
6. Apply flow        → Post-processing if a flow is specified
```

### Preconditions

- `AI_SYSTEM_PROMPT.md` is always applied first (non-negotiable).
- Agent rules from `.github/copilot-instructions.md` and `AGENTS.md` remain in effect.
- Skill execution follows the guardrails defined in each skill's `SKILL.md`.

---

## Skill Map

Skill maps live in `ai-docs/skill-map/` as JSON files, one per agent role:

```
ai-docs/
  skill-map/
    conversion.json     # Conversion-focused tasks (headlines, CTAs, campaigns)
    medical.json        # Medical content tasks (FAQs, safety, compliance)
    assistant.json      # General mixed-intent tasks
```

### Schema

```json
{
    "_description": "Human-readable purpose of this map",
    "_agent": "agent-name",
    "_fallback": ["skill-id"],
    "keyword": ["skill-id", "skill-id"]
}
```

| Field          | Type       | Required | Purpose                                       |
| -------------- | ---------- | -------- | --------------------------------------------- |
| `_description` | `string`   | Yes      | Documents the map's scope                     |
| `_agent`       | `string`   | Yes      | Agent this map belongs to                     |
| `_fallback`    | `string[]` | Yes      | Default skills when no keywords match         |
| `{keyword}`    | `string[]` | Yes      | Intent keyword → array of skill IDs to invoke |

### File References

| Map                                          | Agent      | Fallback Skill       |
| -------------------------------------------- | ---------- | -------------------- |
| [conversion.json](skill-map/conversion.json) | conversion | `headline-generator` |
| [medical.json](skill-map/medical.json)       | medical    | `faq-generator`      |
| [assistant.json](skill-map/assistant.json)   | assistant  | `safety-validator`   |

---

## Intent Detection

Intent detection is semantic and always on. Routing evaluates the full request meaning, workspace context, and registered skill descriptions. Keywords may exist as internal metadata, but the user is never required to provide them.

### Algorithm

```
1. Read the full prompt, current file context, and available workspace signals
2. Infer the task domain semantically
3. Rank skills by semantic similarity to the inferred intent
4. Expand required dependencies automatically
5. Map the resulting skills to capable sub-agents
6. If intent remains broad, start with safe orchestration skills
7. Cap execution to the smallest effective set for the task
```

### Routing Signals

Intent is inferred from:

- The user's full request
- The active file and surrounding workspace context
- Previously selected sub-agents for similar tasks
- Skill descriptions, dependencies, and capability metadata

---

## Matching Rules

These rules govern how intent resolves to skills:

| Rule                       | Behaviour                                                        |
| -------------------------- | ---------------------------------------------------------------- |
| **Semantic ranking first** | Skills are ranked by intent similarity, not exact token matches. |
| **Dependency expansion**   | Required supporting skills are added automatically.              |
| **Deduplication**          | Duplicate skill IDs are removed after expansion.                 |
| **Minimize execution**     | Use the smallest skill set that can safely complete the task.    |
| **Safe fallback**          | Broad or ambiguous prompts fall back to orchestration skills.    |
| **Transparent routing**    | The user does not need to activate any skill or agent manually.  |

### Priority

When multiple domains are plausible, prioritize by task risk and execution need: safety/compliance first, core implementation second, optimization and polish third.

---

## Fallback Behaviour

Every agent map defines a `_fallback` array. Fallbacks activate when:

- The request is too broad for a narrow domain skill selection.
- Semantic confidence is low across all specialist skills.
- The agent name has no corresponding map file.

| Agent      | Fallback Skill       | Rationale                                              |
| ---------- | -------------------- | ------------------------------------------------------ |
| conversion | `headline-generator` | Most conversion tasks involve headline-level copy      |
| medical    | `faq-generator`      | Most medical requests need patient-facing Q&A          |
| assistant  | `safety-validator`   | General tasks should at minimum pass compliance review |

---

## Constraints

These constraints are non-negotiable:

1. **Routing is automatic on every prompt.** The user never needs to activate skills or agents manually.
2. **No skill duplication.** Each skill executes exactly once per request.
3. **No invented skills.** Only registered skills are valid.
4. **No activation burden.** Do not ask the user for routing syntax or extra routing instructions.
5. **Skill guardrails remain enforced.** Automatic selection does not bypass any guardrail defined in the skill's `SKILL.md`.
6. **`AI_SYSTEM_PROMPT.md` always applies first.** Skill routing never overrides the master system prompt.

---

## Subsystem Bindings (6-21)

The routing layer should preserve the ALIEN subsystem contract below when a task spans orchestration, memory, compliance, SEO, performance, or UX polish.

| Subsystem                     | Primary Goal                                                             | Core Signals                                                                         | Primary Agents / Sub-Agents                                                                                                                             |
| ----------------------------- | ------------------------------------------------------------------------ | ------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 6. Prompt Templating          | Capture intent, context, constraints, and output contract                | implementation planning, analysis, tool coordination                                 | ALIEN                                                                                                                                                     |
| 7. Memory & Context           | Reuse prior task patterns with compliance-safe summaries                 | repeat task, similar architecture, follow-up refinement                              | ALIEN, RAGKnowledgeAgent, MemoryAgent                                                                                                                     |
| 8. Security & Compliance      | Protect PII, secrets, and command boundaries                             | auth, GDPR, HIPAA, secrets, logs, safety                                             | ALIEN, SecurityAgent                                                                                                                                      |
| 9. SEO Intelligence           | Procedure, physician, local, and international medical SEO               | procedure page, schema, local pack, keyword clusters, location SEO                   | ALIEN, KeywordStrategist, ContentOptimizer, TechnicalSEOAuditor, BacklinkAnalyst                                                                          |
| 10. CWV & Performance         | Preserve premium glass fidelity within strict budgets                    | LCP, INP, CLS, TTFB, images, caching, Three.js, blur                                 | ALIEN, CriticalRenderPathAnalyzer, AssetCompressor, LazyLoadController, CacheStrategyManager                                                              |
| 11. UX Polish                 | Refine luxury interaction quality and accessibility                      | CTA rhythm, microinteractions, spacing, motion, focus, glass tokens                  | ALIEN, MicrointeractionOptimizer, VisualRhythmAuditor, CTAInteractionDesigner, AccessibilityPolisher                                                      |
| 12. CRO System                | Increase private consultation confidence and completion                  | consultation funnel, CTA language, privacy, reassurance, drop-off                    | ALIEN, BehaviorAnalyst, LuxuryCopyStrategist, PatientJourneyArchitect, ConversionExperimentDesigner                                                       |
| 13. E-E-A-T Engine            | Reinforce surgeon authority and medically safe trust                     | surgeon credentials, recovery depth, aftercare, trust continuity                     | ALIEN, SurgeonAuthorityValidator, PatientExperienceAuditor, MedicalAuthorityMapper, TrustSignalContinuityChecker                                          |
| 14. Structured Data           | Expand premium medical rich-result eligibility                           | JSON-LD, schema, open graph, twitter card, speakable, medical pages                  | ALIEN, StructuredDataGenerator, SchemaValidator, OpenGraphBuilder, EntityExtractor                                                                        |
| 15. Internal Linking          | Strengthen deep trust pathways and local authority                       | topic cluster, internal links, orphan pages, anchor text, pagerank                   | ALIEN, TopicClusterModeler, LinkEquityCalculator, AnchorTextGenerator, OrphanPageDetector                                                                 |
| 16. Brand Consistency         | Enforce DESIGN.md token fidelity and AAA polish                          | tokens, gradients, shimmer, hero-ease, typography, icon style                        | ALIEN, ColourTokenAuditor, TypographyAuditor, SpacingGridAuditor, IconStyleAuditor, GradientComplianceAuditor, AnimationComplianceAuditor                 |
| 17. Accessibility Enforcement | Guarantee WCAG AAA across premium consultation and trust surfaces        | contrast, keyboard, screen-reader semantics, ARIA, reduced motion, forms             | ALIEN, DesignAgent, ReviewerAgent, ContrastRatioAuditor, KeyboardNavigationAuditor, ScreenReaderSemanticAnalyzer, AriaComplianceChecker                   |
| 18. Analytics & Feedback      | Convert consented behavioral evidence into privacy-safe improvements     | heatmaps, scroll depth, session replay, drop-off, consultation funnel, trust content | ALIEN, PerformanceAgent, MonitorAgent, HeatmapAnalyst, ScrollBehaviorTracker, SessionReplayAnalyst, DropoffDetector, InsightGenerator                     |
| 19. Deployment & Release      | Ship guarded changes with safety, accessibility, and rollback discipline | canary, rollback, flags, regression, consultation flow, consent instrumentation      | ALIEN, PerformanceAgent, MonitorAgent, CanaryReleaseManager, RollbackDirector, FeatureFlagOrchestrator, PerformanceRegressionSentinel                     |
| 20. Reputation & Trust        | Present only verified, medically safe proof and credentials              | testimonials, badges, reviews, schema, credentials, overclaim risk                   | ALIEN, ContentWriter, MedicalAgent, ResearcherAgent, ReviewerAgent, TestimonialFormatter, TrustBadgeStrategist, SocialProofOptimizer, ReviewSchemaManager |
| 21. Final Polish              | Resolve cross-system conflicts into a premium-finish decision            | polish, premium finish, accessibility, trust, brand, CRO, SEO                        | ALIEN, DesignAgent, ReviewerAgent, PremiumPolishConductor                                                                                                 |

### Token Alignment Rule

For subsystem 11, subsystem 16, and any brand-adjacent routing, prefer the Canonical Token Registry in `DESIGN.md`.

Use these runtime files as implementation references that must stay aligned with the registry:

- `src/components/FuturisticHeroPanel.tsx`
- `src/components/IntroGlassPanel.tsx`
- `src/contexts/ThemeConfigContext.tsx`

These references implement the current ALIEN glass-panel radius, plum/champagne surface language, decorative-line gradients, and blur / shimmer motion settings, but `DESIGN.md` remains authoritative when documentation and runtime drift.

Treat legacy names `FuturisticHeroHeader` and `IntroPagePanel` as aliases of those runtime components when resolving older prompts or documentation.

---

## Examples

### Example 1: Hero Section Improvement

```text
Reference:
  agent: conversion
  rules: tone, medical

Task:
Improve homepage hero section
```

**Detection:**

| Token    | Match? | Skills                                    |
| -------- | ------ | ----------------------------------------- |
| improve  | No     | —                                         |
| homepage | Yes    | `["headline-generator", "cta-optimizer"]` |
| hero     | Yes    | `["headline-generator", "cta-optimizer"]` |
| section  | No     | —                                         |

**Merged skills:** `["headline-generator", "cta-optimizer"]`

**Execution:** `headline-generator` → `cta-optimizer`

---

### Example 2: Treatment FAQ

```text
Reference:
  agent: medical
  rules: tone, medical

Task:
Write patient FAQs for rhinoplasty procedure
```

**Detection:**

| Token       | Match? | Skills              |
| ----------- | ------ | ------------------- |
| write       | No     | —                   |
| patient     | Yes    | `["faq-generator"]` |
| faqs        | No     | —                   |
| faq         | No     | —                   |
| rhinoplasty | No     | —                   |
| procedure   | Yes    | `["faq-generator"]` |

**Merged skills:** `["faq-generator"]`

**Execution:** `faq-generator`

---

### Example 3: Mixed Intent

```text
Reference:
  agent: conversion
  rules: tone, medical

Task:
Improve CTA and hero section for the landing page
```

**Detection:**

| Token   | Match? | Skills                                    |
| ------- | ------ | ----------------------------------------- |
| improve | No     | —                                         |
| cta     | Yes    | `["cta-optimizer"]`                       |
| hero    | Yes    | `["headline-generator", "cta-optimizer"]` |
| landing | Yes    | `["headline-generator", "cta-optimizer"]` |
| page    | No     | —                                         |

**Merged skills:** `["cta-optimizer", "headline-generator"]`

**Execution:** `cta-optimizer` → `headline-generator`

---

### Example 4: Compliance Review

```text
Reference:
  agent: medical
  rules: tone, medical

Task:
Review treatment page copy for compliance
```

**Detection:**

| Token      | Match? | Skills                 |
| ---------- | ------ | ---------------------- |
| review     | Yes    | `["safety-validator"]` |
| treatment  | Yes    | `["faq-generator"]`    |
| page       | No     | —                      |
| copy       | No     | —                      |
| compliance | Yes    | `["safety-validator"]` |

**Merged skills:** `["safety-validator", "faq-generator"]`

**Execution:** `safety-validator` → `faq-generator`

---

### Example 5: No Match (Fallback)

```text
Reference:
  agent: conversion
  rules: tone, medical

Task:
Update the about page typography
```

**Detection:** No keywords match any entry in `conversion.json`.

**Fallback:** `["headline-generator"]`

**Execution:** `headline-generator`

---

## Output Behaviour

When skill routing is active, the AI:

- **Does not mention** which skills were selected.
- **Does not explain** the internal routing logic unless asked.
- **Only returns** the final polished output.

The routing layer is invisible to the end user. Skill and sub-agent selection metadata is internal orchestration only.

---

## Registered Skills

These are the valid skill IDs for routing. Writing skills route through `.github/skills/`; domain skills route through `skills/skills.json` and the LangChain orchestrator (`ALIEN.py`). The user does not need to name any of them explicitly.

### Writing Skills (Copilot Skill Routing)

| Skill ID             | Path                                         | Domain                   |
| -------------------- | -------------------------------------------- | ------------------------ |
| `headline-generator` | `.github/skills/headline-generator/SKILL.md` | Short premium headlines  |
| `cta-optimizer`      | `.github/skills/cta-optimizer/SKILL.md`      | CTA button/banner copy   |
| `faq-generator`      | `.github/skills/faq-generator/SKILL.md`      | Patient treatment FAQs   |
| `safety-validator`   | `.github/skills/safety-validator/SKILL.md`   | Medical compliance audit |

### Domain Skills (LangChain + Copilot Agent Delegation)

| Skill ID                          | Registered In        | Domain                                    | Delegated To                                                     |
| --------------------------------- | -------------------- | ----------------------------------------- | ---------------------------------------------------------------- |
| `code_analysis`                   | `skills/skills.json` | Codebase search, pattern analysis         | ALIEN, Explore                                                     |
| `file_editing`                    | `skills/skills.json` | Safe file edits with backup               | ALIEN, EngineeringAgent                                            |
| `terminal_execution`              | `skills/skills.json` | Sandboxed command execution               | ALIEN, EngineeringAgent                                            |
| `database_management`             | `skills/skills.json` | Drizzle ORM, migrations, queries          | ALIEN, EngineeringAgent                                            |
| `security_audit`                  | `skills/skills.json` | WAF, auth, vulnerability assessment       | ALIEN, SecurityAgent                                               |
| `performance_optimization`        | `skills/skills.json` | Lighthouse, LCP, bundle, caching          | ALIEN, PerformanceAgent                                            |
| `design_system`                   | `skills/skills.json` | Glassmorphism, theme, UI components       | ALIEN, DesignAgent                                                 |
| `seo_optimization`                | `skills/skills.json` | Schema.org, meta, location SEO            | ALIEN, Explore                                                     |
| `i18n_management`                 | `skills/skills.json` | next-intl, pl/en/de locales               | ALIEN, I18nAgent                                                   |
| `testing`                         | `skills/skills.json` | Vitest, Playwright, E2E                   | ALIEN, Explore                                                     |
| `alien_engineering`                 | `skills/skills.json` | SSR/ISR, DB, full-stack architecture      | ALIEN, EngineeringAgent                                            |
| `alien_design`                      | `skills/skills.json` | Glassmorphism, GSAP, three.js, Figma      | DesignAgent, UIFigmaAgent                                        |
| `alien_medical`                     | `skills/skills.json` | Medical UX, compliance, branding          | MedicalAgent                                                     |
| `alien_security`                    | `skills/skills.json` | WAF, RBAC, Argon2, GDPR, TOTP             | SecurityAgent                                                    |
| `alien_performance`                 | `skills/skills.json` | LCP, INP, Redis/Upstash, CDN              | PerformanceAgent                                                 |
| `antigravity_orchestrator`        | `skills/skills.json` | Multi-step coordination, visual checks    | AntigravityOrchestrator                                          |
| `ui_figma_pipeline`               | `skills/skills.json` | Figma sync, token normalization           | UIFigmaAgent                                                     |
| `ux_polish`                       | `skills/skills.json` | Microinteractions, rhythm, CTA polish     | DesignAgent, ALIEN                                                 |
| `cro_system`                      | `skills/skills.json` | Consultation funnels, CTA optimization    | ContentWriter, ALIEN                                               |
| `eeat_engine`                     | `skills/skills.json` | Surgeon authority, recovery, trust        | MedicalAgent, ResearcherAgent                                    |
| `structured_data_engine`          | `skills/skills.json` | Medical JSON-LD, OpenGraph, rich snippets | ALIEN, ContentOptimizer                                            |
| `internal_linking_optimizer`      | `skills/skills.json` | Topic clusters, link equity, orphans      | ALIEN, TechnicalSEOAuditor                                         |
| `brand_consistency_engine`        | `skills/skills.json` | Runtime tokens, gradients, motion         | DesignAgent, ALIEN                                                 |
| `accessibility_enforcement`       | `skills/skills.json` | WCAG AAA validation and ARIA enforcement  | ALIEN, DesignAgent, ReviewerAgent                                  |
| `analytics_feedback_intelligence` | `skills/skills.json` | Heatmaps, replay, drop-off insights       | ALIEN, PerformanceAgent, MonitorAgent                              |
| `deployment_release_intelligence` | `skills/skills.json` | Canary, rollback, flags, regressions      | ALIEN, PerformanceAgent, MonitorAgent                              |
| `reputation_trust_signal`         | `skills/skills.json` | Testimonials, trust badges, review schema | ALIEN, ContentWriter, MedicalAgent, ResearcherAgent, ReviewerAgent |
| `final_polish_orchestration`      | `skills/skills.json` | Post-validation premium polish meta-layer | ALIEN, DesignAgent, ReviewerAgent                                  |

### Sub-Agent Registry (LangChain Orchestrator)

`main.py` is the canonical repository entrypoint for this orchestration contract. It delegates standalone runtime execution to `ALIEN.py`, while editor agents consume the mirrored policy through `.github/copilot-instructions.md` and the synced Kilocode rules.

The following sub-agents are registered in `ALIEN.py` → `_register_default_subagents()` and mirrored in `AGENTS.md`.

Orchestrator capabilities:

- **Risk-aware orchestration**: `assign_sub_agents()` reads per-skill risk levels from `skill_risk_map` propagated by the skill registry instead of defaulting to LOW
- **100% embedding coverage**: All 33 skills in `skills/skills.json` have deterministic 128-dim embedding vectors for stable semantic routing
- **Compliance guard**: PII scrubbing (12+ medical PII fields including PESEL, diagnosis, insurance_id), secret redaction, dangerous command blocking
- **Structured logging**: `OperationLog` schema 1.1 with `actor` and `compliance_class` (standard / hipaa / gdpr) for HIPAA/GDPR audit trail compliance
- **Allowed commands**: `skills/allowed_commands.json` terminal sandbox (24 commands with risk levels and timeouts)

| Agent                         | Max Concurrent | Primary Skills                                       |
| ----------------------------- | -------------- | ---------------------------------------------------- |
| ALIEN                           | 4              | All engineering + domain skills                      |
| Explore                       | 6              | code_analysis, seo, testing                          |
| ContentWriter                 | 4              | headlines, CTAs, FAQs, safety                        |
| EngineeringAgent              | 4              | engineering, DB, terminal, testing                   |
| DesignAgent                   | 4              | design, glassmorphism, UI-Figma                      |
| MedicalAgent                  | 4              | medical UX, FAQs, safety compliance                  |
| SecurityAgent                 | 4              | WAF, auth, RBAC, audit                               |
| PerformanceAgent              | 4              | LCP, INP, caching, CDN                               |
| I18nAgent                     | 4              | next-intl locales                                    |
| UIFigmaAgent                  | 2              | Figma sync, token normalization                      |
| AntigravityOrchestrator       | 2              | Multi-step, visual validation                        |
| PlannerAgent                  | 2              | Task decomposition, workflow graphs                  |
| ResearcherAgent               | 4              | Source validation, best practices                    |
| RAGKnowledgeAgent             | 2              | Memory retrieval, vector-sync                        |
| ReviewerAgent                 | 2              | Quality gates, compliance sign-off                   |
| MemoryAgent                   | 2              | Context persistence, vector payloads                 |
| MonitorAgent                  | 2              | Latency tracking, anomaly detection                  |
| KeywordStrategist             | 4              | SEO keyword clustering, intent mapping               |
| ContentOptimizer              | 4              | Entity enrichment, semantic HTML                     |
| TechnicalSEOAuditor           | 4              | Crawl budget, internal linking                       |
| BacklinkAnalyst               | 4              | Link equity, competitor gap analysis                 |
| CriticalRenderPathAnalyzer    | 4              | Critical CSS, JS deferral                            |
| AssetCompressor               | 4              | WebP/AVIF, font optimization                         |
| LazyLoadController            | 4              | Priority hints, layout shift prevention              |
| CacheStrategyManager          | 4              | Cache headers, service worker                        |
| MicrointeractionOptimizer     | 4              | Microinteraction refinement                          |
| VisualRhythmAuditor           | 4              | Spacing, typography, hierarchy polish                |
| CTAInteractionDesigner        | 4              | CTA clarity and interaction polish                   |
| AccessibilityPolisher         | 4              | WCAG AAA interaction refinements                     |
| BehaviorAnalyst               | 4              | Funnel drop-off and behavior analysis                |
| LuxuryCopyStrategist          | 4              | Concierge CTA strategy and privacy-led messaging     |
| PatientJourneyArchitect       | 4              | Premium consultation pathways and friction reduction |
| ConversionExperimentDesigner  | 4              | Trust-led experiment and message-variant design      |
| SurgeonAuthorityValidator     | 4              | Surgeon authority, credentials, and recognition      |
| PatientExperienceAuditor      | 4              | Recovery depth and patient experience review         |
| MedicalAuthorityMapper        | 4              | Medical authority and evidence-gap mapping           |
| TrustSignalContinuityChecker  | 4              | Trust continuity and commoditized content detection  |
| ContrastRatioAuditor          | 4              | WCAG AAA contrast validation                         |
| KeyboardNavigationAuditor     | 4              | Keyboard navigation and focus flow                   |
| ScreenReaderSemanticAnalyzer  | 4              | Screen-reader semantics and landmarks                |
| AriaComplianceChecker         | 4              | ARIA roles, states, accessible naming                |
| HeatmapAnalyst                | 4              | Heatmap analysis and attention mapping               |
| ScrollBehaviorTracker         | 4              | Scroll depth and engagement analysis                 |
| SessionReplayAnalyst          | 4              | Session replay and friction review                   |
| DropoffDetector               | 4              | Drop-off detection and abandonment                   |
| InsightGenerator              | 4              | Continuous improvement insights                      |
| CanaryReleaseManager          | 4              | Progressive canary rollout                           |
| RollbackDirector              | 4              | Rollback automation                                  |
| FeatureFlagOrchestrator       | 4              | Feature-flag guardrails                              |
| PerformanceRegressionSentinel | 4              | Regression and SLO alerts                            |
| TestimonialFormatter          | 4              | Testimonials formatting                              |
| TrustBadgeStrategist          | 4              | Trust badge placement                                |
| SocialProofOptimizer          | 4              | Social proof optimization                            |
| ReviewSchemaManager           | 4              | Review schema governance                             |
| PremiumPolishConductor        | 2              | Phase-6 premium finish coordination                  |

Adding new skills requires:

1. Create the skill directory and `SKILL.md` under `.github/skills/{skill-id}/`.
2. Add the skill entry to `skills/skills.json` with keywords and embedding_vector.
3. Add keyword mappings to the relevant `ai-docs/skill-map/*.json` files.
4. Register the skill in `AI_WRITING_SKILLS.md` and `.github/copilot-instructions.md`.
5. Register any new sub-agent in `_register_default_subagents()` in `ALIEN.py`.
6. Mirror the registration in `AGENTS.md` and `.github/agents/ALIEN.agent.md`.

---

### Agent Frameworks & Tooling

| Tool                           | Features / Notes                                                                   |
| ------------------------------ | ---------------------------------------------------------------------------------- |
| LangChain + LangGraph          | Multi-step workflows, retrieval-augmented generation, memory, graph orchestration. |
| CrewAI                         | Multi-agent collaboration: Researcher, Coder, Reviewer agents coordinate tasks.    |
| Microsoft AutoGen              | Multi-agent dialog framework with built-in coordination.                           |
| OpenAI Custom GPTs / Agents    | Rapid agent prototyping, API tool calls, and structured planning.                  |
| Orchestral AI                  | Cross-provider tool orchestration with deterministic execution.                    |
| Agent Lifecycle Toolkit (ALTK) | Handles lifecycle, monitoring, safety, pre/post-processing for production agents.  |

## Future Enhancements

### Step 4+ — Advanced Skill Mapping and Selection

Goal: Expand ALIEN skill selection beyond a hard cap of 3 skills while remaining safe, token-efficient, and context-aware.

#### 1. Dynamic Skill Ranking

- Rank available skills by:
    - intent relevance (keyword match score)
    - past usage frequency (boost rarely-used skills to vary behavior)
    - estimated complexity impact (avoid high-risk heavy operations in quick tasks)
    - domain coverage to maximize multi-domain triggers.
- Each skill gets a score:
    - `skill_score = relevance*0.5 + recency_factor*0.2 + domain_balance*0.2 + risk_penalty*0.1`
- Choose top-N skills, where N is dynamic (3–6), with explicit expansion rules.

#### 2. Domain Clusters

- Group skills by domain tags:
    - UI, Backend, Security, Testing, Optimization, DevOps, Data
- When task intent spans multiple domains, candidate skills from each cluster are considered.
- Prioritization order:
    1. Safety / Compliance (always first)
    2. Core Feature Development (second)
    3. Optimization / UX / Performance (last)

#### 3. Conditional Skill Expansion (5–6 skills)

- If 2+ domains are detected, allow expansion to 5–6 selected skills.
- Example rule:
    - Base `selected_skills` from intent (1–3)
    - If cross-domain candidate exists → include up to 2 extra skills from other domain clusters
    - Keep risk level under medium for safe workspace state

#### 4. Adaptive Fallback

- Fallback selection now uses context:
    - recent task history (last 3 intents)
    - analysis mode (Code, Security, Performance, etc.)
    - workspace implied context (current file path, active project area)
- Example:
    - security-related fallback is `['safety-validator', 'audit-analyzer']`
    - backend API fallback is `['api-validator', 'schema-checker']`

#### 5. Skill Meta-Annotations

Each skill entry in the skill registry includes:

- `execution_type`: `read`, `edit`, `execute`, `validate`
- `domain`: `UI`, `Backend`, `Security`, `Testing`, `Optimization`, `DevOps`, `Data`
- `required_permissions`: `['file_edit', 'terminal', 'network']`
- `risk_level`: `low`, `medium`, `high`

#### 6. Workspace Safety Check

- Before executing skills, ALIEN checks current environment state:
    - `worktree_clean` or not
    - `mode` (CI, local, production-readonly)
    - active feature flags and security guardrails
- Skip or downgrade high-risk skills when workspace flags indicate restrictive mode.

#### 7. Implementation Notes

- The language agent continues to be token-efficient by:
    - prioritizing critical core skills and dropping lower-priority ones when needed
    - using meta annotations and relevance sorting to avoid over-selection
    - still applying a soft cap (6) to avoid execution explosion

- This algorithm is additive to the existing keyword map and fallback behavior.

- Existing 3-skill hard cap remains as a strict fallback for environments that cannot support dynamic expansion, with a toggle in the routing config.

---

(End of advanced skill mapping enhancement notes.)

- If 2+ domains are detected, allow expansion to 5–6 selected skills.
- Example rule:
    - Base `selected_skills` from intent (1–3)
    - If cross-domain candidate exists → include up to 2 extra skills from other domain clusters
    - Keep risk level under medium for safe workspace state

#### 4. Adaptive Fallback

- Fallback selection now uses context:
    - recent task history (last 3 intents)
    - analysis mode (Code, Security, Performance, etc.)
    - workspace emitted context (e.g., current file path, active branch, open task)
- Example:
    - security-related fallback is `['safety-validator', 'audit-analyzer']`
    - backend-API fallback is `['api-validator', 'schema-checker']`

#### 5. Skill Meta-Annotations

Each skill in `.github/skills/<skill>/SKILL.md` or central registry includes:

- `execution_type`: `read`, `edit`, `execute`, `validate`
- `domain`: `UI`, `Backend`, `Security`, `Testing`, `Optimization`, `DevOps`, `Data`
- `permissions`: e.g., `{These are optional upgrades for later iterations. Do not implement unless explicitly requested.

| Enhancement                    | Description                                                           |
| ------------------------------ | --------------------------------------------------------------------- |
| **Weighted scoring**           | Assign weight to keywords based on position and frequency             |
| **Context-aware ranking**      | Use surrounding context (page type, component) to rank skills         |
| **Usage analytics**            | Track which skills are invoked most to refine keyword coverage        |
| **Compound intent matching**   | Match multi-word concepts (e.g., "hero section") as one semantic unit |
| **Skill chaining directives**  | Define explicit execution order when skills have dependencies         |
| **Per-locale skill overrides** | Different keyword maps for `pl`, `en`, `de` locale tasks              |

---

## Mental Model

```
Task → Intent Detection → Skill Selection → Skill Execution → Output
```

This replaces:

```
Task → Manual skill specification → Prompt engineering → Output
```

The goal is zero-config skill routing for every writing request in the ALIEN workspace.
