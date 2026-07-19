# ALIEN Platform - AI Documentation Index

**Version:** 2026.07.04  
**Last Updated:** 2026-07-04

---

## Quick Navigation

### 🚨 Critical (Read First)

| Document                                                                                                | Purpose                                  | Priority       |
| ------------------------------------------------------------------------------------------------------- | ---------------------------------------- | -------------- |
| [NEXT_STEPS.md](NEXT_STEPS.md)                                                                          | Current priorities and action items      | **START HERE** |
| `.AMCrules` (repo root)                                                                                 | 31-System governance contract            | **MANDATORY**  |
| `AI_SYSTEM_PROMPT.md` (repo root)                                                                       | Master system prompt                     | **MANDATORY**  |
| `AGENTS.md` (repo root)                                                                                 | Agent configuration + dev commands       | **MANDATORY**  |
| `DESIGN.md` (repo root)                                                                                 | Canonical visual token registry          | **MANDATORY**  |
| [SECURITY_REMEDIATION_GUIDE.md](SECURITY_REMEDIATION_GUIDE.md)                                          | Security vulnerabilities and fixes       | **URGENT**     |
| [SECURITY_AUDIT_REPORT_2026-03-05.md](../SECURITY_AUDIT_REPORT_2026-03-05.md)                           | Full security audit findings             | High           |
| [SECURITY_PRE_PENTEST_AUDIT_2026-03-08.md](../SECURITY_PRE_PENTEST_AUDIT_2026-03-08.md)                 | Pre-pentest audit - No-Go decision       | High           |
| [SECURITY_AUDIT_SUMMARY_2026-03-07.md](../SECURITY_AUDIT_SUMMARY_2026-03-07.md)                         | Security audit executive summary         | High           |
| [SECURITY_AUDIT_AND_COMPLIANCE_ASSESSMENT_2026-04-22.md](../SECURITY_AUDIT_AND_COMPLIANCE_ASSESSMENT_2026-04-22.md) | Security + compliance assessment | High           |
| [SECURITY_COMPLIANCE_AUDIT_2026-03-15.md](../SECURITY_COMPLIANCE_AUDIT_2026-03-15.md)                   | Security compliance audit                | Medium         |
| [SECURITY_VALIDATION.md](../SECURITY_VALIDATION.md)                                                     | Security validation results              | Medium         |

### 📚 Core Documentation

| Document                                               | Purpose                                          |
| ------------------------------------------------------ | ------------------------------------------------ |
| [agent-rules.md](agent-rules.md)                       | **MANDATORY**: Agent behavior and workflow rules |
| [architecture.md](architecture.md)                     | System architecture overview                     |
| [ARCHITECTURE_REFERENCE.md](ARCHITECTURE_REFERENCE.md) | Comprehensive technical reference                |
| [file-map.md](file-map.md)                             | File locations and purposes                      |
| [api-map.md](api-map.md)                               | API endpoints and data flow                      |
| [rbac-architecture.md](rbac-architecture.md)           | RBAC roles, permissions, hierarchy               |
| [spa-frontend-route-guards.md](spa-frontend-route-guards.md) | SPA frontend route guards                   |
| [CONTEXT_REDUCTION_MASTER_PLAN.md](CONTEXT_REDUCTION_MASTER_PLAN.md) | Context reduction strategy (2-wave progressive) |
| [PRE_COMPUTATION_INDEXED.md](../PRE_COMPUTATION_INDEXED.md) | Indexed pre-computation (single-file alternative) |
| [QUICK_IMPLEMENTATION_REFERENCE.md](QUICK_IMPLEMENTATION_REFERENCE.md) | Quick implementation patterns               |
| [STABILITY_QUALITY_GUIDE.md](STABILITY_QUALITY_GUIDE.md) | Stability and quality guide                    |
| [KNOWLEDGE_GRAPH_SUMMARY.md](KNOWLEDGE_GRAPH_SUMMARY.md) | Knowledge graph summary                         |

### 🎨 Design & Components

| Document                           | Purpose                          |
| ---------------------------------- | -------------------------------- |
| [components.md](components.md)     | Component hierarchy and patterns |
| [dependencies.md](dependencies.md) | Key dependencies and versions    |
| [glossary.md](glossary.md)         | Terminology and design system    |
| [figma-component-map.md](figma-component-map.md) | Figma component mapping   |
| [DESIGN_PIPELINE_GUIDE.md](DESIGN_PIPELINE_GUIDE.md) | Design pipeline guide    |
| [UX_LUXURY_EXPERIENCE_ANALYSIS.md](UX_LUXURY_EXPERIENCE_ANALYSIS.md) | UX luxury experience analysis |
| [design-system-refactor/](design-system-refactor/) | Design-system refactor artifacts (steps 1–12) |

### 🔄 Workflows & Routing

| Document                             | Purpose                          |
| ------------------------------------ | -------------------------------- |
| [flows.md](flows.md)                 | Critical workflows and processes |
| [roadmap.md](roadmap.md)             | Codebase reading roadmap         |
| [prompts.md](prompts.md)             | Common interaction patterns      |
| [skill-routing.md](skill-routing.md) | Automatic skill selection layer  |
| [skill-map/](skill-map/)             | Skill manifests: assistant, conversion, medical |
| [CONTEXT_REDUCTION_PHASE-1-QUICK-WINS.md](CONTEXT_REDUCTION_PHASE-1-QUICK-WINS.md) | Context reduction Phase 1 |
| [CONTEXT_REDUCTION_PHASE-2-SHARDED-CONTEXT.md](CONTEXT_REDUCTION_PHASE-2-SHARDED-CONTEXT.md) | Context reduction Phase 2 (sharded) |
| [CONTEXT_REDUCTION_PHASE-3-COMPACTION-MEMORY.md](CONTEXT_REDUCTION_PHASE-3-COMPACTION-MEMORY.md) | Context reduction Phase 3 (compaction) |
| [CONTEXT_REDUCTION_PHASE-4-RULES-CROSSCUTTING.md](CONTEXT_REDUCTION_PHASE-4-RULES-CROSSCUTTING.md) | Context reduction Phase 4 (rules) |

### 🌐 Specialized Topics

| Document                                                                                        | Purpose                           |
| ----------------------------------------------------------------------------------------------- | --------------------------------- |
| [chatbot-prompt-inventory.md](chatbot-prompt-inventory.md)                                      | Chatbot prompts and configuration |
| [waf-roadmap.md](waf-roadmap.md)                                                                | WAF and security roadmap          |
| [DOCUMENTATION_AUDIT_REPORT_2026-03-04.md](DOCUMENTATION_AUDIT_REPORT_2026-03-04.md)            | Documentation audit findings      |
| [COMPLIANCE_GAP_ASSESSMENT_2026-03-11.md](../COMPLIANCE_GAP_ASSESSMENT_2026-03-11.md)           | GDPR/HIPAA/ISO compliance gaps    |
| [COMPLIANCE_REMEDIATION_ROADMAP_2026-03-11.md](../COMPLIANCE_REMEDIATION_ROADMAP_2026-03-11.md) | Compliance remediation plan       |
| [SEO_IMPLEMENTATION.md](SEO_IMPLEMENTATION.md)                                                  | SEO implementation guide          |
| [BROWSER_PERFORMANCE_STRATEGY.md](BROWSER_PERFORMANCE_STRATEGY.md)                              | Browser performance strategy      |
| [LIGHTHOUSE_DEEP_DIVE_ROOT_CAUSE_ANALYSIS.md](LIGHTHOUSE_DEEP_DIVE_ROOT_CAUSE_ANALYSIS.md)      | Lighthouse root cause analysis    |
| [LIGHTHOUSE_OPTIMIZATION_EXECUTIVE_SUMMARY.md](LIGHTHOUSE_OPTIMIZATION_EXECUTIVE_SUMMARY.md)    | Lighthouse optimization summary   |
| [NEXTS_CONFIG_WEBPACK_ADVANCED.md](NEXTS_CONFIG_WEBPACK_ADVANCED.md)                            | Next.js + webpack advanced config |
| [DEPLOYMENT_GUIDE_CHECKLIST.md](DEPLOYMENT_GUIDE_CHECKLIST.md)                                  | Deployment guide + checklist      |
| [PRODUCTION_IMPLEMENTATION_CODE.md](PRODUCTION_IMPLEMENTATION_CODE.md)                          | Production implementation code    |
| [CONFIGURATION_MIGRATION_GUIDE.md](CONFIGURATION_MIGRATION_GUIDE.md)                            | Configuration migration guide     |
| [CONTENT_DOMAIN_IMPLEMENTATION_PLAN.md](CONTENT_DOMAIN_IMPLEMENTATION_PLAN.md)                  | Content domain implementation     |
| [internal-linking-indexing-playbook.md](internal-linking-indexing-playbook.md)                  | Internal linking + indexing       |
| [sitemap-google-search-console-playbook.md](sitemap-google-search-console-playbook.md)          | Sitemap + GSC playbook            |
| [patient-content-seo-integration.md](patient-content-seo-integration.md)                        | Patient content SEO integration   |
| [currency-exchange-abuse-analysis-2026-04-22.md](currency-exchange-abuse-analysis-2026-04-22.md) | Currency exchange abuse analysis  |
| [admin-seo-settings-reference.md](admin-seo-settings-reference.md)                              | Admin SEO settings reference      |
| [admin-dashboard-roadmap.md](admin-dashboard-roadmap.md)                                        | Admin dashboard roadmap           |
| [admin-local-seo.md](admin-local-seo.md)                                                        | Admin local SEO                   |
| [admin-bookings-management.md](admin-bookings-management.md)                                    | Admin bookings management         |
| [admin-patients-management.md](admin-patients-management.md)                                    | Admin patients management         |
| [admin-pricing-management.md](admin-pricing-management.md)                                      | Admin pricing management          |
| [admin-procedures-management.md](admin-procedures-management.md)                                | Admin procedures management       |
| [admin-staff-management.md](admin-staff-management.md)                                          | Admin staff management            |
| [admin-news-management.md](admin-news-management.md)                                            | Admin news management             |
| [admin-analytics-premium-redesign.md](admin-analytics-premium-redesign.md)                      | Admin analytics premium redesign  |
| [admin-dashboard.md](admin-dashboard.md)                                                        | Admin dashboard full reference    |
| [observability/](observability/)                                                                | Observability docs (analytics decoupling, cennik perf, unified perf) |
| [audits/](audits/)                                                                              | Audit reports (landing header perf) |
| [procedures/](procedures/)                                                                      | Procedure docs (Phase 12 integration) |

### 🆕 Added 2026-07-04 — 31-System Mesh, SaaS Multi-Tenancy, Context Reduction

| Document / Path | Purpose |
|-----------------|---------|
| `.AMCrules` (repo root) | 424-line governance contract — stack, architecture, DB, API, security, performance, i18n, theme rules |
| `AI_SYSTEM_PROMPT.md` (repo root) | Master system prompt for all AI agents |
| `AGENTS.md` (repo root) | Agent configuration, dev commands, architecture, key files |
| `CLAUDE.md` (repo root) | Claude-specific agent instructions |
| [ECC-ALIEN-MASTER-DOCS-ESSENCE.md](../../ECC-ALIEN-MASTER-DOCS-ESSENCE.md) | Compressed context reduction layer (~200 lines, 2.5K tokens) |
| [PRE_COMPUTATION_INDEXED.md](../PRE_COMPUTATION_INDEXED.md) | Single-file indexed pre-computation (all sections) |
| `alien-context/shards/` (5 files) | Context shards: governance, pipeline, security, performance/SEO, delivery priorities |
| `alien-context/summaries/` (4 files) | Architecture, file-map, next-steps, roadmap summaries |
| `alien-context/changelog.md` | Context-shard changelog |
| `skills/skills.json` | 625 skills with 256D embeddings (was 343) |
| `skills/skill-to-system-map.json` | 626 mappings — 100% skill-to-subsystem coverage (was 70) |
| `skills/allowed_commands.json` | Allowed commands whitelist |
| `ALIEN.py` | 149 unique sub-agents, max concurrent 8, total capacity 1192 |
| `runtime/synthesis/` (8 files) | Phase 4: ToolBlueprint → SynthesizedTool pipeline |
| `runtime/playbooks/` (9 files) | Phase 4: WorkflowTemplate → Playbook → ExecutionDAG |
| `runtime/registration/` (5 files) | Phase 4: SynthesizedTool → SkillRegistration |
| `runtime/learning/` (5 files) | Phase 4: LearningPipeline + triggers + feedback hooks |
| `runtime/phase4/` (4 files) | Phase 4: Config + Runtime + bootstrap factory |
| `runtime/cognition/` (6 files) | Repo cognition — dependency graph, engine |
| `runtime/agents/` | Agent runtime: core, specialists, subagents |
| `runtime/cache/` | Cache manager + strategies |
| `runtime/collaboration/` | Blackboard + conflict bridge |
| `packages/platform-config/` | Canonical TenantConfig Zod schema + tests |
| `packages/plugin-sdk/` | Plugin SDK + tests |
| `eslint-rules/` (12 files) | Custom ESLint rules: no-alien-literals, no-cross-tenant-query, no-deprecated-theme-api, no-direct-db-in-routes, +7 more |
| `src/config/` (17 files) | Tenant config, branding, features, navigation, performance budgets, security domains |
| `src/server/context/` | Tenant context: ALS + DB + file + cache, resolver, DI container, scope |
| `tenant-assets/alien/` | Tenant branding.json, theme-presets.json, tokens/ |
| `src/design-system/` (130 files) | Design system: a11y, components, motion, primitives, theme, tokens, utils |
| `.github/workflows/` (10 files) | CI: security, lint, ci, test, lighthouse, performance-regression, pr-checks, theme-quality, integration-test |
| `scripts/git-hooks/pre-commit` | Pre-commit hook |
| [CONTEXT_REDUCTION_MASTER_PLAN.md](CONTEXT_REDUCTION_MASTER_PLAN.md) | Progressive 2-wave context reduction strategy |
| [CONTEXT_REDUCTION_PHASE-1-QUICK-WINS.md](CONTEXT_REDUCTION_PHASE-1-QUICK-WINS.md) | Phase 1 quick wins |
| [CONTEXT_REDUCTION_PHASE-2-SHARDED-CONTEXT.md](CONTEXT_REDUCTION_PHASE-2-SHARDED-CONTEXT.md) | Phase 2 sharded context |
| [CONTEXT_REDUCTION_PHASE-3-COMPACTION-MEMORY.md](CONTEXT_REDUCTION_PHASE-3-COMPACTION-MEMORY.md) | Phase 3 compaction + memory |
| [CONTEXT_REDUCTION_PHASE-4-RULES-CROSSCUTTING.md](CONTEXT_REDUCTION_PHASE-4-RULES-CROSSCUTTING.md) | Phase 4 rules + cross-cutting |
| `drizzle/0065`–`0072` | Multi-tenancy DB migrations: tenants, tenant_domains, tenant_subscriptions, tenant_usage, tenant_configs, plugin_registry, tenant_plugins, tenant_audit_log, tenant_id columns + indexes |
| `db/migrations/20260704_01_tenant_theme_overrides.sql` | Tenant theme overrides table |

### 🆕 Added 2026-06-27 — SaaS Phase 8-9 Implementation Plans & Phase 4 Learning

| Document | Purpose |
|----------|---------|
| [PHASE-8A-ORGANIZATION-BRANDING-CONFIG.md](PHASE-8A-ORGANIZATION-BRANDING-CONFIG.md) | TenantConfig extraction, branding decoupling, NAP/identity migration |
| [PHASE-8B-MEDICAL-CONTENT-BUSINESS-DATA-MIGRATION.md](PHASE-8B-MEDICAL-CONTENT-BUSINESS-DATA-MIGRATION.md) | Medical content, procedures, staff, pricing data migration to tenant-scoped |
| [PHASE-8C-NAVIGATION-ROUTING-SEO-CONFIGURATION.md](PHASE-8C-NAVIGATION-ROUTING-SEO-CONFIGURATION.md) | Route slug config, nav builder, SEO bridge per tenant |
| [PHASE-8D-CONFIGURATION-CONSOLIDATION-CLEANUP.md](PHASE-8D-CONFIGURATION-CONSOLIDATION-CLEANUP.md) | Config consolidation, dead code removal, final cleanup |
| [PHASE-9A-API-ARCHITECTURE-STANDARDS.md](PHASE-9A-API-ARCHITECTURE-STANDARDS.md) | API versioning, response envelope, error mapping, base utilities |
| [PHASE-9B-DTO-VALIDATION-LAYER.md](PHASE-9B-DTO-VALIDATION-LAYER.md) | DTO patterns, Zod validation, request/response typing |
| [PHASE-9C-PAGINATION-FILTERING-API-DOCS.md](PHASE-9C-PAGINATION-FILTERING-API-DOCS.md) | Pagination, filtering, OpenAPI/Swagger docs generation |
| `runtime/synthesis/` (8 files) | Phase 4: ToolBlueprint → SynthesizedTool pipeline |
| `runtime/playbooks/` (9 files) | Phase 4: WorkflowTemplate → Playbook → ExecutionDAG |
| `runtime/registration/` (5 files) | Phase 4: SynthesizedTool → SkillRegistration |
| `runtime/learning/` (5 files) | Phase 4: LearningPipeline + triggers + feedback hooks |
| `runtime/phase4/` (4 files) | Phase 4: Config + Runtime + bootstrap factory |

### 🆕 Added 2026-06-26 — SaaS Multi-Tenant Architecture

| Document                                                                 | Purpose                                                                          |
| ------------------------------------------------------------------------ | -------------------------------------------------------------------------------- |
| `SAAS_ARCHITECTURE_ANALYSIS.md` (repo root)                              | Full 2097-line SaaS analysis: audit, config strategy, tenancy, plugins, roadmap |
| [architecture.md](architecture.md) → SaaS section                        | SaaS target architecture, module classification, 7-phase roadmap, mesh alignment |
| [roadmap.md](roadmap.md) → SaaS Migration section                        | Phases 1-7 detailed task breakdown with files and validation gates               |
| [NEXT_STEPS.md](NEXT_STEPS.md) → SaaS Platform Transformation            | P6 priority, phase status board, immediate action items, mesh-first execution    |

### 🆕 Added 2026-03-29 → 2026-04-23

| Document                                                                                                 | Purpose                                                                   |
| -------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------- |
| [agent-platform.md](agent-platform.md)                                                                   | In-repo ALIEN multi-agent platform (`alien-agents/`, ParallelExecutionEngine) |
| [admin-analytics-premium-redesign.md](admin-analytics-premium-redesign.md)                               | Admin analytics premium redesign spec                                     |
| [price-manager-subcategories.md](price-manager-subcategories.md)                                         | Managed subcategories flow for PriceManager                               |
| [currency-exchange-integration.md](currency-exchange-integration.md)                                     | NBP exchange-rate source integration + margins                            |
| [procedure-editorial-rewrite-plan.md](procedure-editorial-rewrite-plan.md)                               | Procedure editorial rewrite plan                                          |
| [procedures/PHASE12_INTEGRATION.md](procedures/PHASE12_INTEGRATION.md)                                   | Procedure Phase-12 integration readiness                                  |
| [phase-11-technical-seo.md](phase-11-technical-seo.md)                                                   | Phase-11 technical SEO deliverables                                       |
| [observability/unified-performance-observability.md](observability/unified-performance-observability.md) | Unified performance + RUM observability contract                          |
| [design-system-refactor/](design-system-refactor/)                                                       | Design-system refactor multi-step artifacts (steps 1–12)                  |
| [skill-map/](skill-map/)                                                                                 | Skill manifests: `assistant.json`, `conversion.json`, `medical.json`      |
| **SEO Command Center v2** (2026-04-23)                                                              | 11-panel shell, Google Search Console + GA4 + CrUX, E-A-T signals, sitemap XML, bulk actions |
| **Performance Orchestrator** (2026-04-23)                                                          | Server-side data fetching, no TanStack Query runtime, deferred rendering               |
| **LLM Rate Limiting** (2026-04-23)                                                                    | Circuit breaker pattern for API calls                                         |

### Core platform systems

| Path                                           | Purpose                                                                                   |
| ---------------------------------------------- | ----------------------------------------------------------------------------------------- |
| **Pricing System**                             | Comprehensive pricing system documentation                                                |
| [ai-docs/pricing-system.md](pricing-system.md) | /cennik page, UnifiedPriceList, pricing components, hooks, services, stores, APIs, schema |

### Cross-repo design/agent artifacts (non-`ai-docs/`)

| Path                                                                       | Purpose                               |
| -------------------------------------------------------------------------- | ------------------------------------- |
| `src/components/pricing/UNIFIED_PRICELIST_FRONTEND_CONTENT.md`             | Unified price list content contract   |
| `src/components/pricing/CATEGORY_UX_LOGIC.md`                              | Pricing category UX logic             |
| `src/components/pricing/DESIGN_SYSTEM.md`                                  | Pricing-local design tokens reference |
| `src/components/pricing/PRICE_DISPLAY_GUIDE.md`                            | Price display & currency rules        |
| `src/components/pricing/TEST_PLAN.md`                                      | Unified price list test plan          |
| `src/features/procedures/components/TreatmentProcedureModal.acceptance.md` | Treatment procedure modal acceptance  |
| `alien-agents/README.md`                                                     | Multi-agent platform entry            |
| `alien-context/changelog.md`                                                 | Context-shard changelog               |
| `alien-infrastructure/validation/README.md`                                  | Validation pipeline contract          |
| `alien-memory/README.md`                                                     | Encrypted memory subsystem            |
| `alien-systems/` (16 files)                                                  | 31-system mesh implementations        |
| `alien-systems/BOUNDARY_MAP.md`                                              | 31-system boundary map                |
| `alien-systems/index.ts` + `loader.ts`                                       | 31-system loader + exports            |
| `packages/platform-config/README.md`                                       | Platform config package               |
| `packages/plugin-sdk/README.md`                                            | Plugin SDK package                    |
| `ai-config/CANONICAL_RULES.md`                                             | Canonical AI rules source             |
| `ai-config/README.md`                                                      | AI config overview                    |
| `ai-config/agents/` (4 files)                                              | Agent definitions + subsystem map     |
| `ai-config/contexts/` (3 files)                                            | Dev, research, review contexts        |
| `ai-config/copilot-instructions.md`                                        | Copilot instructions (canonical)      |
| `ai-config/github/`                                                         | GitHub agents, prompts, skills        |
| `ai-config/ide/`                                                            | IDE-specific adapters (78 items)      |
| `ai-config/platform/`                                                       | Platform configs (163 items)          |
| `ai-config/prompts/`                                                        | Prompt templates                      |
| `ai-config/rules/`                                                          | Rule definitions                      |

---

## For Different Tasks

### 🔒 Security Work

1. Read: [SECURITY_REMEDIATION_GUIDE.md](SECURITY_REMEDIATION_GUIDE.md)
2. Read: [SECURITY_AUDIT_REPORT_2026-03-05.md](../SECURITY_AUDIT_REPORT_2026-03-05.md)
3. Read: [SECURITY_PRE_PENTEST_AUDIT_2026-03-08.md](../SECURITY_PRE_PENTEST_AUDIT_2026-03-08.md)
4. Review: [middleware.ts](../middleware.ts)
5. Review: [lib/withErrorHandling.ts](../lib/withErrorHandling.ts)

### 📋 Compliance Work

1. Read: [COMPLIANCE_GAP_ASSESSMENT_2026-03-11.md](../COMPLIANCE_GAP_ASSESSMENT_2026-03-11.md)
2. Read: [COMPLIANCE_REMEDIATION_ROADMAP_2026-03-11.md](../COMPLIANCE_REMEDIATION_ROADMAP_2026-03-11.md)
3. Review: GDPR/HIPAA/ISO 27001 gaps and remediation plan

### ✨ New Features

1. Read: [NEXT_STEPS.md](NEXT_STEPS.md) - Check current priorities
2. Read: [agent-rules.md](agent-rules.md) - Understand workflow
3. Read: [architecture.md](architecture.md) - Understand system
4. Read: [roadmap.md](roadmap.md) - Explore codebase

### 🐛 Bug Fixes

1. Read: [agent-rules.md](agent-rules.md) - Check Debug mode rules
2. Read: [flows.md](flows.md) - Understand affected workflow
3. Read: [api-map.md](api-map.md) or [components.md](components.md) - Find relevant code

### 🏗️ Architecture Changes

1. Read: `.devin/rules/alien-mode-architect.md` - Architecture mode rules
2. Read: [ARCHITECTURE_REFERENCE.md](ARCHITECTURE_REFERENCE.md)
3. Read: [architecture.md](architecture.md)
4. Follow: Output format requirements in architect rules

---

## Stack (DO NOT CHANGE)

| Layer    | Technology                                                                       |
| -------- | -------------------------------------------------------------------------------- |
| Frontend | Next.js 16.2.1 App Router, TypeScript 5.9.3 (strict), TailwindCSS 3.4.19         |
| Runtime  | React 19.2.4                                                                     |
| State    | @tanstack/react-query 5.90.20, zustand 5.0.11, Context                           |
| 3D       | three 0.183.2 + @react-three/fiber 9.5.0                                          |
| Backend  | Next route handlers (App Router), `src/server` controllers/services/repositories |
| Database | PostgreSQL via Neon + pg 8.18.0 + Drizzle ORM 0.45.1                             |
| i18n     | next-intl 4.8.3 (locales: pl, en, de)                                            |
| Mesh     | 31-System Mesh: 149 sub-agents, 625 skills, 1192 capacity, 8 max concurrent     |

❌ NEVER: Prisma, second ORM, Pages Router, legacy Vite expansion

---

## 31-System Mesh

```
COGNITIVE (1,2,3,6,7,24,26,27,29,30,31)
  ↓ Events
INFRASTRUCTURE (4,5,8,10,18,19,22,23,25)
  ↓ Events
  ├─→ GROWTH (9,12,13,14,15,20)
  └─→ POLISH (11,16,17)
        ↓ Events
        ORCHESTRATOR (21,28)
```

- **149 unique sub-agents** in `ALIEN.py` (max concurrent: 8, total capacity: 1192)
- **625 skills** with 256D embeddings in `skills/skills.json`
- **100% skill-to-subsystem mapping** in `skills/skill-to-system-map.json` (626 entries)
- **Semantic routing** — always-on, zero-config intent detection
- **Probe cache** — 60s TTL, parallelized probes (<0.2s warm)
- **Pre-computation** — progressive 2-wave context reduction strategy
- **IDE adapters** — `.windsurfrules`, `.cursor/rules/`, `.devin/rules/`, `.kilocode/rules/`, `.opencode/`, `.continue/rules/`, `.github/copilot-instructions.md` — all synced via `npm run ai-config:sync`

---

## Agent Mode Selection

| Task Type               | Mode         | Rules File                                                    |
| ----------------------- | ------------ | ------------------------------------------------------------- |
| Feature development     | Code         | `.devin/rules/alien-mode-code.md`                               |
| Bug investigation       | Debug        | `.devin/rules/alien-mode-debug.md`                              |
| Architecture planning   | Architect    | `.devin/rules/alien-mode-architect.md`                          |
| Code review             | Review       | `.devin/rules/alien-mode-review.md`                             |
| Security fixes          | Security     | `.devin/rules/alien-security-*.md`                              |
| Performance work        | Performance  | `.devin/rules/alien-mode-performance.md`                        |
| Design/UI work          | Design       | `.devin/rules/alien-mode-design.md`                             |
| Analysis only           | Ask          | —                                                             |
| Multi-step coordination | Orchestrator | `.devin/rules/alien-intent-workflows.md`                        |
| CI/CD work              | DevOps       | —                                                             |

---

## Security Architecture

| Component         | Location                                          | Purpose                                   |
| ----------------- | ------------------------------------------------- | ----------------------------------------- |
| WAF               | `src/server/security/waf.ts`                      | SQLi/XSS/LFI protection, anomaly scoring  |
| Password Policy   | `src/server/security/passwordPolicy.ts`           | NIST SP 800-63B compliance, HIBP checking |
| Audit Sanitizer   | `src/server/security/auditSanitizer.ts`           | PII redaction in audit logs               |
| Authentication    | `middleware.ts`, `src/server/services/auth/core/` | JWT-based auth, RBAC                      |
| 2FA/TOTP          | `src/server/security/totp.ts`                     | Two-factor authentication                 |
| Password Security | `src/server/security/passwordHasher.ts`           | Argon2 hashing                            |
| Encryption        | `src/server/security/encryption.ts`               | Data encryption                           |
| Rate Limiting     | `src/middleware/rateLimiting.ts`                  | Request rate limiting                    |
| HTML Sanitization | `src/lib/security/html.ts`                       | XSS prevention via HTML sanitization     |
| Tenant Context    | `src/server/context/tenantContext.ts`             | ALS + DB + file + cache tenant resolution |
| ESLint Rules      | `eslint-rules/` (12 files)                        | Custom lint rules (no-alien-literals, etc.) |
| Pre-commit Hook   | `scripts/git-hooks/pre-commit`                    | Git pre-commit quality gate              |
| PII Redaction     | `lib/logger.ts`                                   | Log sanitization                          |

### Modular Auth Core (`src/server/services/auth/core/`)

| Module         | Purpose                                    |
| -------------- | ------------------------------------------ |
| `tokens.ts`    | JWT signing, verification, request parsing |
| `session.ts`   | Login, logout, session management          |
| `passwords.ts` | Registration, password change, validation  |
| `webauthn.ts`  | 2FA/WebAuthn registration/authentication   |
| `legacy.ts`    | Backward compatibility wrapper             |

---

## Key Platform Features

### Location-Based SEO

- **Dynamic procedure-location pages**: `/zabiegi/{procedure-slug}/{location-slug}`
- **Schema.org markup** with speakable properties for voice search
- **Service area**: 500km GeoCircle around Szczecin (Poland + Germany)
- **Duplicate detection**: SimHash-based fingerprinting
- **AI content generation**: Queue-based job system

### International Patient Pages (Medical Tourism)

- `/plastic-surgery-usa-patients` - American patients
- `/plastic-surgery-uk-patients` - British patients
- `/plastic-surgery-germany-patients` - German patients
- `/international-plastic-surgery-poland` - General international

### Pricing System

- **Price catalog**: Dedicated pricing records for procedures
- **Doctor overrides**: Individual doctor pricing
- **Currency support**: PLN base with EUR, USD, GBP display
- **Exchange rates**: Commercial margins with configurable rounding
- **Updates (2026-04-23)**: `showFromIndicator`, `showFromLabelDoctor`/`showFromLabelGeneral`, subcategory reordering, Performance Orchestrator

### SEO Command Center v2

- **Dynamic robots.txt**: Generated from database settings
- **Google Search Console API**: Index status monitoring
- **GA4 + CrUX API**: Performance data integration
- **E-A-T signals**: Expert author markup
- **Link health monitoring**: Broken link detection
- **Custom sitemap XML**: Per-entity sitemaps
- **Bulk actions**: Mass edit + changelog

### LLM Rate Limiting

- **Circuit breaker**: Prevents cascade failures
- **Per-endpoint limits**: Configurable rate caps
- **SSE/analytics exemption**: Higher limits for streaming + analytics

### SaaS Multi-Tenancy (2026-07-04)

- **DB foundation**: `drizzle/0065`–`0072` — tenants, tenant_domains, tenant_subscriptions, tenant_usage, tenant_configs, plugin_registry, tenant_plugins, tenant_audit_log
- **Tenant config**: `src/config/` (17 files) — tenant.schema.ts (Zod), defaults.ts, features.ts, branding, navigation, performance budgets, security domains
- **Tenant context**: `src/server/context/` — ALS + DB + file + cache tenant resolution
- **Tenant assets**: `tenant-assets/alien/` — branding.json, theme-presets.json, tokens/
- **Platform packages**: `packages/platform-config/` (canonical TenantConfig), `packages/plugin-sdk/`
- **Tenant theme overrides**: `db/migrations/20260704_01_tenant_theme_overrides.sql`

### 31-System Mesh (2026-07-04)

- **Governance**: `.AMCrules` — 424-line contract (stack, architecture, DB, API, security, performance, i18n, theme)
- **Sub-agents**: 149 unique in `ALIEN.py` (max concurrent: 8, total capacity: 1192)
- **Skills**: 625 with 256D embeddings in `skills/skills.json`
- **Skill-to-subsystem mapping**: 626 entries (100% coverage) in `skills/skill-to-system-map.json`
- **Semantic routing**: Always-on, zero-config intent detection
- **Probe performance**: <0.2s warm (parallelized, cached, lazy imports)
- **Context reduction**: Progressive 2-wave strategy (ECC essence → shards → indexed pre-computation)
- **IDE adapters**: 33+ targets synced via `npm run ai-config:sync`
- **Phase 4 runtime**: `runtime/synthesis/`, `runtime/playbooks/`, `runtime/registration/`, `runtime/learning/`, `runtime/phase4/`

### Design System (2026-07-04)

- **130 files** in `src/design-system/` (was ~20)
- **Directories**: `a11y/`, `components/`, `motion/`, `primitives/`, `theme/`, `tokens/`, `utils/`
- **Storybook integration**: `.storybook/` config

### CI/CD (2026-07-04)

- **10 GitHub workflows**: security, lint, ci, test, lighthouse, performance-regression, performance-native-parity, pr-checks, theme-quality, integration-test
- **Pre-commit hook**: `scripts/git-hooks/pre-commit`
- **12 custom ESLint rules**: `eslint-rules/` — no-alien-literals, no-cross-tenant-query, no-deprecated-theme-api, no-direct-db-in-routes, +7 more

---

## Development Standards

### Architecture Rules

- ✅ Use `src/app` (App Router) exclusively
- ✅ Prefer Server Components by default
- ✅ Client Components only when necessary
- ✅ Follow existing patterns
- ✅ Use `.AMCrules` as canonical governance source
- ❌ Never add Pages Router
- ❌ Never add new backend framework
- ❌ Never use Prisma or additional ORMs
- ❌ Never modify `src/pages` or `legacy/`
- ❌ Never expand legacy Vite app

### Before Finishing (MANDATORY)

```bash
npm run typecheck && npm run lint && npm run build
```

**If any fail → fix before returning.**

### AI Config Sync (after policy changes)

```bash
npm run ai-config:sync
```

---

## Key Files Reference

### High-Value Files (Always Check)

| File                          | Purpose                              |
| ----------------------------- | ------------------------------------ |
| `.AMCrules`                   | 31-System governance contract        |
| `AI_SYSTEM_PROMPT.md`         | Master system prompt                 |
| `AGENTS.md`                   | Agent config + dev commands          |
| `DESIGN.md`                   | Canonical visual token registry      |
| `src/app/layout.tsx`          | Root layout                          |
| `src/app/[locale]/layout.tsx` | Locale layout                        |
| `src/app/providers/index.tsx` | Providers                            |
| `middleware.ts`               | Locale + trace-id + security headers |
| `next.config.ts`              | Build + security config              |
| `lib/logger.ts`               | Logging + PII redaction              |
| `lib/withErrorHandling.ts`    | Error handling                       |
| `src/db/drizzle.ts`           | DB connection                        |
| `src/db/schema.ts`            | DB schema                            |
| `ECC-ALIEN-MASTER-DOCS-ESSENCE.md` | Compressed context reduction layer |
| `ai-config/PRE_COMPUTATION_INDEXED.md` | Indexed pre-computation     |

### Feature High-Value Files

When working with `src/features/{feature}/`:

| File                  | Purpose                    |
| --------------------- | -------------------------- |
| `types/index.ts`      | Feature type definitions   |
| `validation/index.ts` | Input validation logic     |
| `services/index.ts`   | Business logic entry point |

---

## Getting Started

### For New Agents

1. Read: `.AMCrules` - **MANDATORY** - 31-System governance contract
2. Read: `AI_SYSTEM_PROMPT.md` - Master system prompt
3. Read: `AGENTS.md` - Agent configuration + dev commands
4. Read: [agent-rules.md](agent-rules.md) - Agent behavior rules
5. Read: [NEXT_STEPS.md](NEXT_STEPS.md) - Current priorities
6. Read: [architecture.md](architecture.md) - System overview
7. Read: `ECC-ALIEN-MASTER-DOCS-ESSENCE.md` - Compressed context (~2.5K tokens)
8. Select appropriate mode based on task
9. Follow mode-specific rules

### For Existing Agents

1. Check: [NEXT_STEPS.md](NEXT_STEPS.md) - What's changed
2. Review: Recent commits in CHANGELOG.md
3. Verify: Security status in [SECURITY_REMEDIATION_GUIDE.md](SECURITY_REMEDIATION_GUIDE.md)
4. Check: `ECC-ALIEN-MASTER-DOCS-ESSENCE.md` - Compressed context (hash-skip if unchanged)
5. Continue with assigned task

---

## Support

- **Security Issues:** [SECURITY_REMEDIATION_GUIDE.md](SECURITY_REMEDIATION_GUIDE.md)
- **Compliance Questions:** [COMPLIANCE_GAP_ASSESSMENT_2026-03-11.md](../COMPLIANCE_GAP_ASSESSMENT_2026-03-11.md)
- **Architecture Questions:** [ARCHITECTURE_REFERENCE.md](ARCHITECTURE_REFERENCE.md)
- **API Patterns:** [api-map.md](api-map.md)
- **Component Patterns:** [components.md](components.md)
- **Workflows:** [flows.md](flows.md)
- **Mesh/Governance:** `.AMCrules` / `AGENTS.md` / `AI_SYSTEM_PROMPT.md`
- **Design Tokens:** `DESIGN.md`
- **Context Reduction:** [CONTEXT_REDUCTION_MASTER_PLAN.md](CONTEXT_REDUCTION_MASTER_PLAN.md)
- **Pre-computation:** `ECC-ALIEN-MASTER-DOCS-ESSENCE.md` / [PRE_COMPUTATION_INDEXED.md](../PRE_COMPUTATION_INDEXED.md)

---

### Document Status: Active

**Next Review:** 2026-07-18
**Owner:** ALIEN AGENT
