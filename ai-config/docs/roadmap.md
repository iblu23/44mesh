# Codebase Roadmap

**Updated:** 2026-07-04 | **Stack:** Next.js 16.2.1 + React 19.2.4 + TypeScript 5.9.3 + Drizzle ORM 0.45.1

A comprehensive guide for reading and understanding the ALIEN luxury medical platform codebase. This roadmap provides a logical flow for code exploration, starting from foundational components and progressing to more complex modules.

---

## Purpose

This roadmap helps developers and AI systems understand the codebase hierarchy and dependencies efficiently, reducing context requirements and improving comprehension speed.

---

## Reading Order

### Phase 1: Foundation (Start Here)

Read these files first to understand the core architecture and configuration:

1. **`src/app/layout.tsx`** - Root layout, providers setup, font configuration
2. **`src/app/[locale]/layout.tsx`** - Locale-specific layout, i18n providers
3. **`src/app/providers/index.tsx`** - All React providers (Query, Theme, etc.)
4. **`next.config.ts`** - Next.js configuration, redirects, headers, Sentry wrapping

### Phase 2: Configuration & Utilities

5. **`lib/logger.ts`** - Logging utilities, request tracking
6. **`lib/withErrorHandling.ts`** - API error handling wrapper
7. **`src/db/drizzle.ts`** - Database connection and configuration
8. **`src/db/schema.ts`** - Database schema definitions (Drizzle ORM, 248K LOC)
9. **`src/data/themePresets.ts`** - Theme configuration, color palettes
10. **`.AMCrules`** - 31-System governance contract (canonical authority for all IDE adapters)
11. **`DESIGN.md`** - Canonical visual token registry

### Phase 3: Core Application Structure

12. **`src/app/[locale]/page.tsx`** - Homepage entry point
13. **`src/app/[locale]/(marketing)/layout.tsx`** - Marketing pages layout shell
14. **`src/components/LandingHeader.tsx`** - Primary navigation header
15. **`src/components/Footer.tsx`** - Footer component

### Phase 4: Design System Components

16. **`src/components/shared/GlassPanel.tsx`** - Core glassmorphism component
17. **`src/components/Hero.tsx`** - Hero section with premium design
18. **`src/components/StaffCarousel.tsx`** - Staff showcase with glassmorphism
19. **`src/design-system/`** - Design system (154 files — a11y, components, motion, primitives, theme, tokens, utils)

### Phase 5: Feature Components

20. **`src/components/Partners.tsx`** - Partners/logo section
21. **`src/components/Services.tsx`** - Services listing
22. **`src/components/Testimonials.tsx`** - Testimonials with glassmorphism
23. **`src/components/News.tsx`** - News/Blog section
24. **`src/components/FeaturedGallery.tsx`** - Gallery showcase

### Phase 6: API & Server Layer

25. **`src/app/api/`** - API route handlers (366 route files, 67 endpoint groups)
26. **`src/server/controllers/`** - API request handlers
27. **`src/server/services/`** - Business logic layer (25+ service files + tenant/billing/compliance/frontend/infrastructure/integration/platform sub-services)
28. **`src/server/repositories/`** - Data access layer (18+ repository files)
29. **`src/server/validators/`** - Input validation (Zod schemas)
30. **`src/server/security/`** - Security modules (12+ files — WAF, JWT, Argon2, TOTP, PII redaction)
31. **`src/server/context/`** - Tenant context layer (ALS + DB + file + cache — tenantContext, tenantResolver, tenantDiContainer, tenantScope, withTenantRequest)

### Phase 7: Feature Modules (24 directories)

32. **`src/features/index.ts`** - Feature exports
33. **`src/features/booking/`** - Booking feature (types, validation, services, API, components)
34. **`src/features/auth/`** - Authentication feature (types, validation, services, API, components)
35. **`src/features/content/`** - Content feature (types, validation, services)
36. **`src/features/procedures/`** - Procedures feature (types, validation, services, api, components)
37. **`src/features/medical-travel/`** - Medical travel feature (types, validation, services)
38. **`src/features/medieval-travel/`** - Medieval travel feature (types, validation, services)
39. **`src/features/news/`** - News feature (types, validation, seo-utils)
40. **`src/features/price-management/`** - Price management feature (types, validation)
41. **`src/features/seo/`** - SEO feature (types, validation, services)
42. **`src/features/agent-platform/`** - Agent platform feature (types, validation)
43. **`src/features/admin/`** - Admin feature module
44. **`src/features/chatbot/`** - Chatbot feature module
45. **`src/features/currency/`** - Currency feature module
46. **`src/features/pricing/`** - Pricing feature module
47. **`src/features/plugins/`** - Plugin system feature module
48. **`src/features/staff/`** - Staff feature module
49. **`src/features/three-d/`** - 3D background feature module
50. **`src/features/background/`** - Background feature module
51. **`src/features/header/`** - Header feature module
52. **`src/features/footer/`** - Footer feature module
53. **`src/features/layout/`** - Layout feature module
54. **`src/features/navigation/`** - Navigation feature module
55. **`src/features/metadata/`** - Metadata feature module
56. **`src/features/core/`** - Core feature module

### Phase 8: 3D & Effects

57. **`src/components/3d/PremiumBackground.tsx`** - 3D background component
58. **`src/components/effects/`** - Visual effects (GlassElevation, etc.)

### Phase 9: Admin & Booking

59. **`src/components/admin/`** - Admin dashboard components (including SEO Command Center)
60. **`src/components/booking/`** - Booking flow components

### Phase 10: Medical Travel & International

61. **`src/components/medical-travel/`** - Medical travel wizard components
62. **`src/components/international/`** - International patient page components
63. **`src/app/(country-markets)/`** - Country market satellite pages

### Phase 11: State Management & Middleware

64. **`src/stores/`** - Zustand stores (cennikFilters, cennikLive, cennikUi, cennikViewPreferences, currency, visualStyles)
65. **`src/middleware/`** - Middleware modules (12 files — authentication, csp, locale, orchestrator, performance, rateLimit, redirects, tenant, waf, utils, types)
66. **`src/services/`** - Multi-tenant DI service layer (97 items — base, container, events, shared, interfaces, auth, booking, contact, news, patient, procedure, staff, billing, pricing, seo, notifications, public, adminApi)
67. **`src/config/`** - Configuration files (20 items — tenant schema, branding, features, defaults, navigation, securityDomains, performanceBudgets, seoSentinelProfiles, seoBridge, frontend-modules, themeCache)

### Phase 12: SaaS Multi-Tenant Configuration (✅ Shipped)

**Shipped 2026-06-27 → 2026-07-04.** All ALIEN-specific values extracted to tenant config.

68. **`tenant.config.json`** — ALIEN tenant config with full NAP, branding, subscription, features
69. **`src/config/tenant.schema.ts`** — Zod validation schema for tenant config
70. **`src/config/tenant.build.ts`** — Tenant config loader (`getTenantConfig()`)
71. **`src/config/defaults.ts`** — Schema-defined default values (plan feature limits)
72. **`src/config/features.ts`** — `isFeatureEnabled()`, `getEnabledFeatures()` plugin/feature gating
73. **`src/config/brandingLoader.ts`** + **`brandingCache.ts`** + **`brandingSchema.ts`** — Tenant branding loader with caching
74. **`src/config/TenantBrandingProvider.tsx`** — React context provider for tenant branding
75. **`src/config/navigationConfig.ts`** + **`navigation.ts`** — Dynamic navigation builder (marketing + admin)
76. **`src/config/securityDomains.ts`** — Per-tenant CSP/WAF domain configuration
77. **`src/config/performanceBudgets.ts`** — Per-tenant route performance budgets
78. **`src/config/frontend-modules.defaults.ts`** + **`frontend-modules.schema.ts`** — Frontend module configuration
79. **`src/config/themeCache.ts`** — Theme caching utility
80. **`tenant-assets/alien/`** — ALIEN-specific assets (branding.json, theme-presets.json, tokens/)
81. **`packages/platform-config/`** — Canonical TenantConfig Zod schema + re-exports
82. **`packages/plugin-sdk/`** — Plugin manifest types and hooks for plugin authors

### Phase 12b: SaaS Phase 8-9 Implementation Plans (Reference)

**Added 2026-06-27.** Detailed technical implementation plans for SaaS multi-tenant transformation.

83. **`ai-config/docs/PHASE-8A-ORGANIZATION-BRANDING-CONFIG.md`** — TenantConfig extraction, branding decoupling, NAP/identity migration
84. **`ai-config/docs/PHASE-8B-MEDICAL-CONTENT-BUSINESS-DATA-MIGRATION.md`** — Medical content, procedures, staff, pricing data migration
85. **`ai-config/docs/PHASE-8C-NAVIGATION-ROUTING-SEO-CONFIGURATION.md`** — Route slug config, nav builder, SEO bridge per tenant
86. **`ai-config/docs/PHASE-8D-CONFIGURATION-CONSOLIDATION-CLEANUP.md`** — Config consolidation, dead code removal, final cleanup
87. **`ai-config/docs/PHASE-9A-API-ARCHITECTURE-STANDARDS.md`** — API versioning (`/api/v1`), response envelope, error mapping
88. **`ai-config/docs/PHASE-9B-DTO-VALIDATION-LAYER.md`** — DTO patterns, Zod validation, request/response typing
89. **`ai-config/docs/PHASE-9C-PAGINATION-FILTERING-API-DOCS.md`** — Pagination, filtering, OpenAPI/Swagger docs

### Phase 13: Autonomous Learning & Mesh Runtime

**Updated 2026-07-04.** Python runtime layer for autonomous tool synthesis and playbook execution.

90. **`ALIEN.py`** — Master launcher, 149 sub-agents, 625 skills, 31 subsystems, 8 max concurrent per agent
91. **`main.py`** — System 21 completion gate (FinalPolishOrchestrator)
92. **`runtime/synthesis/`** — ToolBlueprint → SynthesizedTool pipeline (8 files)
93. **`runtime/playbooks/`** — WorkflowTemplate → Playbook → ExecutionDAG (9 files)
94. **`runtime/registration/`** — SynthesizedTool → SkillRegistration (5 files)
95. **`runtime/learning/`** — LearningPipeline + triggers + feedback hooks (5 files)
96. **`runtime/phase4/`** — Phase4Config + Phase4Runtime + bootstrap (4 files)
97. **`skills/skills.json`** — 625-skill registry with 256D embeddings, 100% system-mapped
98. **`skills/skill-to-system-map.json`** — 626 mappings (625 skills + _meta), 0 orphans
99. **`scripts/orchestrator-smoke-test.py`** — Mesh smoke test (boot + routing + handoff)
100. **`.AMCrules`** — 424-line governance contract (stack, architecture, DB, API, security, performance, i18n, theme rules)
101. **`alien-agents/`** — In-repo agent platform (5 core + 6 specialists + 4 subagents + ParallelExecutionEngine)
102. **`alien-context/`** — Sharded context summaries (governance, pipeline, security, performance, delivery)
103. **`alien-infrastructure/validation/`** — A11y/compliance/perf checks + reviewer + reporter + provenance crypto
104. **`alien-memory/`** — Encrypted memory with PII redaction + embeddings + governance
105. **`alien-systems/`** — 31-system mesh system definitions (shared contracts, system IDs, validators, loader)

### Phase 14: Multi-Tenant DI Service Layer (✅ Shipped)

**Shipped 2026-07-04.** Tenant-scoped dependency injection and service layer.

106. **`src/services/base/`** — BaseService, BaseServiceContext, ServiceError, contextFactory, requirePermission
107. **`src/services/container/`** — Service container, registration, tokens
108. **`src/services/events/`** — EventPublisher, eventMap, types
109. **`src/services/shared/`** — AuditService, CacheService, UnitOfWork, pagination, txContext
110. **`src/services/interfaces/`** — 12 service interfaces (IAuditService, IBookingService, ICacheService, etc.)
111. **`src/services/{auth,booking,contact,news,patient,procedure,staff,billing,pricing,seo,notifications}/`** — Domain services with registration + schemas
112. **`src/services/public/`** — Public staff API
113. **`src/services/adminApi/`** — Admin API service layer (12 items)

### Phase 15: Server-Side Tenant Services (✅ Shipped)

**Shipped 2026-07-04.** Server-side services for multi-tenant platform operations.

114. **`src/server/services/tenant/`** — Tenant lifecycle (provisioning, clone, suspension, offboarding)
115. **`src/server/services/billing/`** — Billing services (dunning, invoice, planLifecycle, stripe, usageMeter)
116. **`src/server/services/compliance/`** — Compliance services (auditTrail, consentManagement, dataResidency, gdprErasure, gdprExport, medicalRecordIsolation)
117. **`src/server/services/frontend/`** — Frontend services (navigationBuilder, pageComposer, tenantI18n, whiteLabel)
118. **`src/server/services/infrastructure/`** — Infrastructure services (cacheIsolation, cdnEdgeConfig, dnsDomain, rateLimiting, storageIsolation)
119. **`src/server/services/integration/`** — Integration services (apiKeyManagement, openApiSpec, thirdPartyIntegration, webhookManagement)
120. **`src/server/services/platform/`** — Platform services (backupRestore, fleetHealth, incidentResponse, migrationOrchestration, updatePropagation)

### Phase 16: Plugin System (✅ Shipped)

**Shipped 2026-07-04.** Plugin architecture for extensible multi-tenant platform.

121. **`src/plugins/config.ts`** — Plugin configuration (2.3K LOC)
122. **`src/plugins/registry.ts`** — Plugin registry and lifecycle (5.2K LOC)
123. **`src/plugins/manager.ts`** — Plugin manager (11K LOC)
124. **`src/plugins/loader.ts`** — Plugin loader (4.7K LOC)
125. **`src/plugins/components/`** — Plugin UI components
126. **`src/server/events/eventBus.ts`** — Typed event bus for plugin hooks (4K LOC)
127. **`plugins/README.md`** — Plugin authoring guide

### Phase 17: Theme Factory & Engine (✅ Shipped)

**Shipped 2026-07-04.** Per-tenant theme generation and token system.

128. **`src/design-system/tokens/themeFactory.ts`** — Generates presets from tenant branding (8.2K LOC)
129. **`src/design-system/tokens/tenant-token-loader.ts`** — Tenant-specific token loader
130. **`src/design-system/tokens/brand.tokens.json`** — Brand token definitions
131. **`src/design-system/tokens/{animation,layout,typography}.tokens.json`** — Token definitions
132. **`src/design-system/tokens/themes/`** — Theme presets (4 items)
133. **`src/design-system/theme/factory/`** — Theme factory (13 items)
134. **`src/design-system/theme/templates/`** — Theme templates (8 items)
135. **`src/engine/theme/`** — Theme engine (44 items — context, factory, hooks, injector, loader, resolver, types, validation)
136. **`src/modules/theme/`** — Theme module (32 items — animations, compat, css-flattener, legacy-adapter, merge, override-schema, palettes, preset-diff, resolver, runtime-resolver, tenant-presets, validator)

### Phase 18: CI/CD & Security Hardening (✅ Shipped)

**Shipped 2026-07-04.** CI workflows, custom ESLint rules, pre-commit hooks.

137. **`.github/workflows/`** — 10 CI workflows (ci, security, lint, test, lighthouse, integration-test, performance-regression, performance-native-parity, pr-checks, theme-quality)
138. **`eslint-rules/`** — 11 custom ESLint rules (no-alien-literals, no-cross-tenant-query, no-deprecated-theme-api, no-direct-db-in-routes, + 7 more)
139. **`scripts/git-hooks/pre-commit`** — Pre-commit hook for code quality
140. **`src/server/security/rateLimiting.ts`** — LLM rate limiting (circuit breaker pattern)

---

## File Categories

### Configuration Files

- `next.config.ts` - Next.js configuration (build + security + Sentry + cache headers)
- `src/db/schema.ts` - Database schema (248K LOC, Drizzle ORM)
- `src/data/themePresets.ts` - Theme configuration
- `package.json` - Dependencies (66 runtime + 57 dev)
- `.AMCrules` - 31-System governance contract (canonical authority)
- `tenant.config.json` - ALIEN tenant config (NAP, branding, subscription, features)
- `src/config/tenant.schema.ts` - Zod validation for tenant config
- `src/config/securityDomains.ts` - Per-tenant CSP/WAF domains
- `src/config/performanceBudgets.ts` - Per-tenant route performance budgets
- `DESIGN.md` - Canonical visual token registry
- `AI_SYSTEM_PROMPT.md` - Master system prompt

### Layout & Shell

- `src/app/layout.tsx` - Root layout (22K LOC)
- `src/app/[locale]/layout.tsx` - Locale layout
- `src/app/[locale]/(marketing)/layout.tsx` - Marketing layout
- `src/app/(country-markets)/_shared/` - Country markets shared layout
- `src/app/providers/index.tsx` - React providers (Query, FrontendModule, PostFcp)

### Core Components

- `LandingHeader`, `MedicalHeader` - Navigation
- `Footer` - Footer
- `Hero`, `HeroSection`, `InternationalHero` - Hero sections
- `GlassPanel` - Design system component
- `UnifiedPriceList` - Primary pricing surface (40+ pricing modules)
- `TreatmentProcedureModal` - Procedure detail with schema + video
- `ThinkingOverlay` - Loading state (replaces LoadingOverlay/PremiumLoadingOverlay)

### Feature Components

- `StaffCarousel`, `Staff` - Staff features
- `Partners` - Partners section
- `Services`, `FeaturedProcedures` - Service listing
- `Testimonials`, `News`, `Gallery` - Content sections
- `Contact`, `ContactForm` - Contact features
- `BookingWidget` - Booking widget
- `FivePillarsSection` - 3D walkthrough
- `HeartbeatSeparator` - EKG + GPU accel + BPM drift
- `SmartImage` - Progressive image loading

### Admin Components

- `AdminDashboard`, `AdminLogin` - Admin shell
- `BookingManager`, `StaffManager`, `ProceduresManager` - Management
- `PatientsManager`, `TestimonialsManager` - Content management
- `PriceManagerUnified`, `DoctorPriceOverridesManager` - Pricing
- `LocalSeoManager`, `SeoSentinel` - SEO management
- `AdminSessionManager`, `AdminUsersManager` - User/session management
- `WebAnalyticsDashboard` - Analytics
- `ChatbotManager`, `ClientMessagesManager` - Communication
- `seo-command-center/*` - 11-panel SEO Command Center (GSC + GA4 + CrUX)
- `NewsBlockEditor` - News block editor

### API & Backend

- `src/app/api/**/route.ts` - API endpoints (366 route files, 67 endpoint groups)
- `src/server/controllers/` - Request handlers
- `src/server/services/` - Business logic (25+ service files + tenant/billing/compliance/frontend/infrastructure/integration/platform)
- `src/server/repositories/` - Data access (18+ repository files)
- `src/server/security/` - Security modules (12+ files — WAF, JWT, Argon2, TOTP, PII redaction)
- `src/server/context/` - Tenant context layer (ALS + DB + file + cache)
- `src/server/integrations/` - External integrations (Google Maps)
- `src/server/dto/` - Data Transfer Objects (44 items)
- `src/server/openapi/` - OpenAPI/Swagger specs
- `src/dto/` - Client-side DTOs (44 items — admin, auth, booking, news, patient, pricing, procedure, seo, service, settings, shared, staff)

### 3D & Effects

- `src/components/3d/*` - Three.js/R3F components (three 0.183.2 + @react-three/fiber 9.5.0 + @react-three/drei 10.7.7)
- `src/components/effects/*` - Visual effects

### Multi-Tenant & SaaS

- `src/config/` - Tenant config, branding, features, navigation, security domains (20 items)
- `src/server/context/` - Tenant context layer (ALS + DB + file + cache)
- `src/services/` - Multi-tenant DI service layer (97 items)
- `src/server/services/{tenant,billing,compliance,frontend,infrastructure,integration,platform}/` - Server-side tenant services
- `src/plugins/` - Plugin system (config, registry, manager, loader, components)
- `src/middleware/{tenant,waf,csp,authentication,locale,cache,rateLimit}.ts` - Composable middleware (12 files)
- `packages/{platform-config,plugin-sdk}/` - Shared packages
- `tenant-assets/alien/` - Per-tenant asset bundles

### CI/CD & Quality

- `.github/workflows/` - 10 CI workflows
- `eslint-rules/` - 11 custom ESLint rules
- `scripts/git-hooks/pre-commit` - Pre-commit hook
- `drizzle/` - 65 Drizzle migrations (0000-0064 + 0065-0072 multi-tenancy)
- `db/migrations/` - 3 SQL migrations (price catalog, news featured, tenant theme overrides)

---

## Dependencies Flow

```
User Request
    ↓
src/middleware/{rateLimit,tenant,waf,csp,auth,locale}.ts (composable middleware chain)
    ↓
src/app/layout.tsx (providers)
    ↓
Page Component (Server Component — SSR by default)
    ↓
Client Components (interactive — only when necessary)
    ↓
API Calls (src/app/api/* — 366 route files, 67 endpoint groups)
    ↓
Server Layer (controllers → services → repositories)
    ↓
Database (Drizzle ORM → PostgreSQL via Neon)
```

**Tenant-aware flow:** `tenantResolver.ts → tenantContext.ts (ALS) → tenantDiContainer.ts → domain service → repository (tenant-scoped)`

---

## Design System Flow

```
Theme Configuration
    ↓ (themePresets.ts)
Color Palette (CSS Variables)
    ↓
GlassPanel Component
    ↓ (multi-layer glassmorphism)
Enhanced Components
    ↓ (StaffCarousel, Hero, etc.)
Marketing Pages
```

---

## API Pattern

All API endpoints follow this pattern:

1. **Request** → `src/app/api/[domain]/route.ts`
2. **Validation** → `src/server/validators/[domain].ts`
3. **Controller** → `src/server/controllers/[domain]Controller.ts`
4. **Service** → `src/server/services/[domain]Service.ts`
5. **Repository** → `src/server/repositories/[domain]Repository.ts`
6. **Response** → `{ success: boolean, data?: T, error?: string }`

---

## Common Tasks & File References

### Adding a New API Endpoint

1. Read: `src/app/api/` structure
2. Read: `lib/withErrorHandling.ts`
3. Read: `src/server/validators/` examples
4. Create: `src/app/api/[domain]/route.ts`

### Adding a New Component

1. Read: `src/components/shared/GlassPanel.tsx`
2. Read: Existing component patterns (e.g., `StaffCarousel.tsx`)
3. Create: New component following glassmorphism patterns
4. Add: Export to relevant barrel file

### Modifying the Design System

1. Read: `src/data/themePresets.ts`
2. Read: `src/components/shared/GlassPanel.tsx`
3. Read: `src/components/StaffCarousel.tsx` (example implementation)
4. Update: CSS variables or component styles

### Database Changes

1. Read: `src/db/schema.ts`
2. Read: `drizzle.config.ts`
3. Create: Migration script (idempotent SQL)
4. Run: `npm run db:migrate`

### Adding a Feature Module

1. Read: `src/features/index.ts`
2. Read: Existing feature (e.g., `src/features/booking/`)
3. Create: New feature following pattern
4. Export: Add to `src/features/index.ts`

---

## High-Value Files Summary

| Priority | File                                   | Why                                      |
| -------- | -------------------------------------- | ---------------------------------------- |
| 1        | `src/app/layout.tsx`                   | Root of all rendering (22K LOC)           |
| 2        | `src/app/providers/index.tsx`          | State providers (Query, FrontendModule)  |
| 3        | `next.config.ts`                       | Build + security + Sentry configuration  |
| 4        | `.AMCrules`                            | 31-System governance contract            |
| 5        | `DESIGN.md`                            | Canonical visual token registry           |
| 6        | `lib/logger.ts`                        | Logging + PII redaction                   |
| 7        | `lib/withErrorHandling.ts`             | Error handling pattern                    |
| 8        | `src/db/drizzle.ts`                    | Database connection (11K LOC)            |
| 9        | `src/db/schema.ts`                     | Data model (248K LOC, Drizzle ORM)       |
| 10       | `src/data/themePresets.ts`             | Design tokens                             |
| 11       | `src/components/shared/GlassPanel.tsx` | Core UI component                         |
| 12       | `tenant.config.json`                   | ALIEN tenant config (NAP, branding, features) |
| 13       | `src/config/tenant.schema.ts`          | Zod validation for tenant config          |
| 14       | `src/server/context/tenantContext.ts`  | Tenant context (ALS + DB + file + cache)  |
| 15       | `AI_SYSTEM_PROMPT.md`                  | Master system prompt                      |

---

## Quick Reference

### For AI Agents

**Pre-computation protocol (progressive 2-wave strategy — mandatory before any action):**

**Wave 1 (always — ~2.5K tokens):**
1. `ECC-ALIEN-MASTER-DOCS-ESSENCE.md` — compressed context reduction layer
2. `ai-docs/kg-<task_type>.md` — task-specific KG extract (bugfix, feature, security, design, default)
3. `ai-docs/NEXT_STEPS.md` — first 100 lines (priorities + status)

**Wave 2 (on demand — ~5-8K tokens, for code changes):**
4. `ai-docs/architecture.md` — first 200 lines (if editing architecture)
5. `ai-config/docs/file-map.md` — first 100 lines (if searching for files)
6. `ai-config/docs/roadmap.md` — first 100 lines (if planning or roadmap task)

**Indexed alternative:** `ai-config/PRE_COMPUTATION_INDEXED.md` — single indexed file with section anchors

**Dynamic shards:** `alien-context/shards/` — load based on probe's `recommended_shards`

**Full context on demand:** `ECC-ALIEN-MASTER-DOCS.md` (~970 lines), `ai-docs/KNOWLEDGE_GRAPH_SUMMARY.md` (~670 lines)

**Additional reference files:**
1. `ai-docs/api-map.md`
2. `ai-docs/components.md`
3. `ai-docs/flows.md`
4. `ai-docs/glossary.md`
5. `ai-config/docs/dependencies.md`

### For Developers

When starting a new task:

1. Read relevant high-value files
2. Search for existing patterns
3. Plan minimal changes
4. Implement and verify

---

## Additional Resources

- **Rules**: `.AMCrules` (canonical authority) → `.github/copilot-instructions.md` → `AGENTS.md` → `AI_SYSTEM_PROMPT.md` → `DESIGN.md`
- **Changelog**: `ai-docs/COMPLETED_WORK.md` (delivery archive), `ai-docs/NEXT_STEPS.md` (active roadmap)
- **Testing**: `playwright.config.ts`, `vitest.config.ts` — 234 test files (was 79)
- **CI/CD**: `.github/workflows/` — 10 workflows (ci, security, lint, test, lighthouse, integration-test, performance-regression, performance-native-parity, pr-checks, theme-quality)
- **ESLint**: `eslint-rules/` — 11 custom rules
- **Pre-commit**: `scripts/git-hooks/pre-commit`
- **Context reduction**: `ai-config/docs/CONTEXT_REDUCTION_MASTER_PLAN.md`, `ai-config/PRE_COMPUTATION_INDEXED.md`
- **Mesh**: `ALIEN.py` (149 agents, 625 skills, 31 subsystems), `skills/skills.json`, `skills/skill-to-system-map.json`

---

## Notes

- This roadmap is designed to minimize context requirements
- Start with Phase 1 and progress sequentially
- Skip phases only when you have specific knowledge requirements
- Always verify changes with `npm run typecheck && npm run lint && npm run build`

---

## Current Focus (2026-07-04)

Since 2026-04-23 the repository has undergone major SaaS multi-tenant transformation, 31-system mesh expansion, and CI/CD hardening. Read these when working in the affected areas:

### SaaS Multi-Tenant Foundation (✅ Shipped)

- **DB migrations:** `drizzle/0065`-`0072` (tenants, tenant_domains, tenant_subscriptions, tenant_usage, tenant_configs, plugin_registry, plugin_versions, tenant_plugins, tenant_audit_log, tenant_id columns, backfill, indexes, composite uniques, medical content migration, GBP updates, frontend module configs)
- **Tenant config:** `tenant.config.json`, `src/config/tenant.schema.ts` (Zod), `src/config/tenant.build.ts` (loader), `src/config/defaults.ts` (plan limits), `src/config/features.ts` (feature gating)
- **Tenant context:** `src/server/context/` — `tenantContext.ts` (ALS + DB + file + cache), `tenantResolver.ts`, `getCurrentTenant.ts`, `tenantDiContainer.ts`, `tenantScope.ts`, `withTenantRequest.ts`
- **Tenant branding:** `src/config/tenantBranding.ts`, `TenantBrandingProvider.tsx`, `brandingLoader.ts`, `brandingCache.ts`, `brandingSchema.ts`
- **Tenant assets:** `tenant-assets/alien/` (branding.json, theme-presets.json, tokens/)
- **Theme overrides:** `db/migrations/20260704_01_tenant_theme_overrides.sql`, `src/config/themeCache.ts`
- **Platform package:** `packages/platform-config/` (canonical TenantConfig Zod schema)
- **Plugin SDK:** `packages/plugin-sdk/` (manifest types + hooks)
- **Navigation config:** `src/config/navigationConfig.ts`, `src/config/navigation.ts`
- **Frontend modules:** `src/config/frontend-modules.defaults.ts`, `frontend-modules.schema.ts`
- **Security domains:** `src/config/securityDomains.ts` (per-tenant CSP/WAF)
- **Performance budgets:** `src/config/performanceBudgets.ts` (per-tenant route budgets)

### 31-System Mesh Expansion (✅ Shipped)

- **`.AMCrules`** — 424-line governance contract (stack, architecture, DB, API, security, performance, i18n, theme rules)
- **Skills:** 343 → 625 in `skills/skills.json` (256D embeddings, 100% system-mapped, 0 orphans)
- **Sub-agents:** 129 → 149 in `ALIEN.py` (8 max concurrent each, 1192 total capacity)
- **Mesh probe:** Parallelized (ThreadPoolExecutor max_workers=8), file-based cache (60s TTL), lazy imports, task-type classification. Probe time: ~40s → <1s cold, <0.2s warm
- **IDE adapters:** `.windsurfrules`, `.cursor/rules/`, `.devin/rules/`, `.kilocode/rules/`, `.opencode/`, `.continue/rules/`, `.github/copilot-instructions.md` — all synced via `npm run ai-config:sync` (33+ targets)
- **Skills expansion:** `alien-design`, `alien-engineering`, `alien-medical`, `alien-security`, `alien-performance` under `.agents/skills/`
- **Context reduction:** Progressive 2-wave strategy, `ECC-ALIEN-MASTER-DOCS-ESSENCE.md`, `ai-config/PRE_COMPUTATION_INDEXED.md`, `alien-context/shards/`

### Multi-Tenant DI Service Layer (✅ Shipped)

- `src/services/base/` — BaseService, ServiceError, contextFactory, requirePermission
- `src/services/container/` — Service container, registration, tokens
- `src/services/interfaces/` — 12 service interfaces
- `src/services/{auth,booking,contact,news,patient,procedure,staff,billing,pricing,seo,notifications}/` — Domain services
- `src/server/services/{tenant,billing,compliance,frontend,infrastructure,integration,platform}/` — Server-side tenant services

### Plugin System (✅ Shipped)

- `src/plugins/` — config, registry, manager, loader, components, __tests__
- `src/server/events/eventBus.ts` — Typed event bus for plugin hooks
- `src/features/plugins/` — Plugin feature module

### Theme Factory & Engine (✅ Shipped)

- `src/design-system/tokens/themeFactory.ts` — Generates presets from tenant branding
- `src/design-system/theme/{factory,templates,presets.ts,template-composer.ts}` — Theme factory pipeline
- `src/engine/theme/` — Theme engine (44 items)
- `src/modules/theme/` — Theme module (32 items)

### CI/CD & Security Hardening (✅ Shipped)

- **CI workflows:** 10 in `.github/workflows/` (ci, security, lint, test, lighthouse, integration-test, performance-regression, performance-native-parity, pr-checks, theme-quality)
- **ESLint rules:** 11 custom rules in `eslint-rules/` (no-alien-literals, no-cross-tenant-query, no-deprecated-theme-api, no-direct-db-in-routes, + 7 more)
- **Pre-commit:** `scripts/git-hooks/pre-commit`
- **Security:** Bandit + safety + dependency checks (daily 2AM UTC), admin auth hardening, superadmin audit logging

### Phase 4 Autonomous Learning (✅ Shipped)

- `runtime/synthesis/` (8 files) — ToolBlueprint → SynthesizedTool pipeline
- `runtime/playbooks/` (9 files) — WorkflowTemplate → Playbook → ExecutionDAG
- `runtime/registration/` (5 files) — SynthesizedTool → SkillRegistration
- `runtime/learning/` (5 files) — LearningPipeline + triggers + feedback hooks
- `runtime/phase4/` (4 files) — Phase4Config + Phase4Runtime + bootstrap
- Tests: 59 unit + 6 integration (all passing)

### Design System Expansion (✅ Shipped)

- `src/design-system/` — 154 files (was ~20). Directories: `a11y/`, `components/`, `motion/`, `primitives/`, `theme/`, `tokens/`, `utils/`
- Primitives: Pagination, RadioGroupField, SectionHeader, SelectField, SwitchField, Tabs, TextAreaField, TextInput, Toast, ValidationMessage
- Storybook integration

### Unified Price List (primary product surface)

- Entry: `src/components/UnifiedPriceList.tsx`
- Module: `src/components/pricing/` (40+ files) — header, filters, controls, rows, skeletons, tokens, view-models
- Services: `src/server/services/priceManagementService.ts`, `src/server/services/proceduresService.ts`
- Live updates: `src/hooks/usePriceListSSE.ts`, `src/hooks/usePersistedExpandedKeys.ts`
- Currency: `src/components/pricing/CurrencySelector.tsx`, `src/server/services/currency/*` (NBP source)
- Docs: `src/components/pricing/{CATEGORY_UX_LOGIC,DESIGN_SYSTEM,PRICE_DISPLAY_GUIDE,UNIFIED_PRICELIST_FRONTEND_CONTENT,TEST_PLAN}.md`
- Cursor rule: `.cursor/rules/alien-unified-pricelist-doctor-ordering.mdc`

### Treatment Procedure Modal

- Entry: `src/features/procedures/components/TreatmentProcedureModal.tsx`
- Supporting: `TreatmentMediaSection.tsx`, `TreatmentStructuredSectionsPanel.tsx`, `StructuredSectionImageCarousel.tsx`, `ProcedureFaqAccordion.tsx`
- Schema markup + multipart video upload support

### SEO Command Center v2 (superadmin hub)

- Entry: `src/components/admin/seo-command-center/*`
- Features: 11-panel shell, dynamic `robots.txt` from DB, Google Search Console + GA4 + CrUX API integration
- E-A-T signals, link health monitoring, custom sitemap XML management, bulk actions + changelog

### Performance Orchestrator

- Entry: `src/lib/performance/PerformanceOrchestrator.ts`
- Server-side data fetching orchestration, no TanStack Query runtime, deferred rendering
- Caching strategies with database integration, optimized hooks for price list

### Observability & RUM

- Runtime: page-lifecycle unload-safe telemetry (`pagehide` / `visibilitychange`) in RealUserMonitoring
- WAF/Rate-limit tuning: SSE streams and visit analytics exempt from flood rules

### ALIEN Agent Platform (in-repo)

- Core: `alien-agents/core/{EngineeringAgent, PlannerAgent, PerformanceAgent, RAGKnowledgeAgent, ReviewerAgent, ParallelExecutionEngine}`
- Specialists: `alien-agents/specialists/{ContentWriter, Design, I18n, Medical, Security, UIFigma}Agent/`
- Subagents: `alien-agents/subagents/{Explore, Memory, Monitor, Researcher}Agent/`
- Contracts & schemas: `alien-agents/contracts/`
- Validation pipeline: `alien-infrastructure/validation/` (a11y/compliance/perf checks + reviewer + reporter + provenance crypto)
- Context shards: `alien-context/` (5 shards: governance/pipeline/security/performance/delivery)
- Encrypted memory: `alien-memory/` (PII redaction + embeddings + governance)
- **31-System Mesh** (System 1-31): 7-phase pipeline from analyze to growth

### Platform Scale (2026-07-04)

| Metric | Count |
|--------|-------|
| API Route Files | 366 unique `route.ts` under `src/app/api` |
| TS/TSX Source Files | 2,451 |
| Test Files | 234 (was 79) |
| Drizzle Migrations | 65 (0000-0064 + 0065-0072 multi-tenancy) |
| DB Migrations | 3 (price catalog, news featured, tenant theme overrides) |
| Feature Modules | 24 directories |
| Design-system Files | 154 |
| Pricing Components | 40+ |
| Mesh Sub-agents | 149 (8 max concurrent each, 1192 total capacity) |
| Mesh Skills | 625 (256D embeddings, 100% system-mapped) |
| CI Workflows | 10 |
| ESLint Custom Rules | 11 |
| Runtime Packages | synthesis(8) + playbooks(9) + registration(5) + learning(5) + phase4(4) + cognition(4) + agents(16) + cache(3) |

### Removed / superseded

- SEO Rich Blocks feature, `LoadingOverlay`/`PremiumLoadingOverlay` (→ `ThinkingOverlay`), `ProcedureIntentFilterSet`, `ServiceManager`, external exchange-rate feed (→ NBP)
- When editing legacy files in these areas, verify they still import the removed symbols before making changes.

---

## SaaS Multi-Tenant Migration Roadmap (Phases 1-7)

**Reference:** `SAAS_ARCHITECTURE_ANALYSIS.md` | **Status:** Phase 1-2 ✅ Shipped, Phase 3-5 ✅ Shipped, Phase 6-7 In Progress

The platform is transforming from a single-clinic implementation into a reusable **ALIEN Platform** master codebase. Each phase is backward-compatible for the existing ALIEN production deployment.

### Phase 1 — Configuration Extraction ✅ Shipped

**Risk:** Low | **Benefit:** High | **Status:** ✅ Complete (2026-07-04)

All ALIEN-specific values moved from source code into `tenant.config.json` and `tenant-assets/`.

- ✅ `tenant.config.json` + `tenant-assets/alien/` — ALIEN tenant config with all current hardcoded values
- ✅ `src/config/tenant.build.ts` + `tenant.schema.ts` + `defaults.ts` — `getTenantConfig()` with Zod validation and env fallback
- ✅ `src/config/features.ts` — `isFeatureEnabled()` helper for plugin gating
- ✅ `src/config/navigationConfig.ts` + `navigation.ts` — Dynamic navigation builder
- ✅ `src/config/securityDomains.ts` — Per-tenant CSP/WAF domain configuration
- ✅ `src/config/performanceBudgets.ts` — Per-tenant route performance budgets
- ✅ `src/config/brandingLoader.ts` + `TenantBrandingProvider.tsx` — Tenant branding with caching
- ✅ `src/config/frontend-modules.defaults.ts` + `frontend-modules.schema.ts` — Frontend module configuration
- ✅ `packages/platform-config/` — Canonical TenantConfig Zod schema

**Gates:** ✅ `typecheck`, `lint`, `build`, SEO/schema parity on ALIEN staging

### Phase 2 — Database Multi-Tenancy ✅ Shipped

**Risk:** High (data migration) | **Benefit:** High | **Status:** ✅ Complete (2026-07-04)

- ✅ `tenants`, `tenant_domains`, `tenant_subscriptions`, `tenant_usage`, `tenant_configs`, `plugin_registry`, `plugin_versions`, `tenant_plugins`, `tenant_audit_log` tables (drizzle/0065)
- ✅ `tenant_id` on all business tables (drizzle/0066) — nullable → backfilled (drizzle/0067) → indexed (drizzle/0068) → composite uniques (drizzle/0069)
- ✅ Medical content + business data migration (drizzle/0070)
- ✅ GBP business updates (drizzle/0071)
- ✅ Frontend module configs (drizzle/0072)
- ✅ Tenant theme overrides (`db/migrations/20260704_01_tenant_theme_overrides.sql`)
- ✅ `src/server/context/tenantContext.ts` — ALS + DB + file + cache
- ✅ `scripts/migrate-alien-to-tenant.ts` — all existing rows assigned to `alien-default`

**Gates:** ✅ DB migration tests, data isolation audit, regression tests on ALIEN staging

### Phase 3 — Middleware & Configuration Runtime ✅ Shipped

**Risk:** Medium | **Benefit:** High | **Status:** ✅ Complete (2026-07-04)

- ✅ Split monolithic `middleware.ts` → `src/middleware/{tenant,waf,csp,authentication,locale,orchestrator,performance,rateLimit,redirects,utils,types}.ts` (12 files)
- ✅ `src/server/context/tenantContext.ts` — subdomain, custom domain, header, JWT resolution
- ✅ Dynamic CSP/WAF from `src/config/securityDomains.ts`
- ✅ Theme factory: `src/design-system/tokens/themeFactory.ts` + `src/design-system/theme/factory/` + `src/engine/theme/` + `src/modules/theme/`
- ✅ `src/config/navigation.ts` — marketing nav and admin sidebar from config + plugins
- ⚠️ API v1 versioning: `src/app/api/v1/` — planned (not yet shipped)

**Gates:** ✅ Lighthouse CI, WAF/CSP header tests, tenant resolution tests, build clean

### Phase 4 — Multi-Tenancy UI & Billing ✅ Shipped (Partial)

**Risk:** Medium | **Benefit:** High | **Status:** ✅ Server-side shipped, UI pending

- ✅ `src/server/services/billing/` — Billing services (dunning, invoice, planLifecycle, stripe, usageMeter)
- ✅ `src/services/billing/` — BillingService + registration
- ✅ `src/server/services/tenant/` — Tenant lifecycle (provisioning, clone, suspension, offboarding)
- ✅ `src/server/services/compliance/` — Compliance services (auditTrail, consentManagement, dataResidency, gdprErasure, gdprExport, medicalRecordIsolation)
- ⚠️ Tenant-aware admin dashboard — `src/app/[locale]/(admin)/tenants/` — planned
- ⚠️ Tenant onboarding wizard — planned
- ⚠️ Superadmin RBAC UI — planned

**Gates:** Server-side tests pass; UI gates pending

### Phase 5 — Plugin Architecture ✅ Shipped

**Risk:** Medium | **Benefit:** Medium | **Status:** ✅ Complete (2026-07-04)

- ✅ Plugin manifest + registry — `src/plugins/config.ts`, `registry.ts`, `manager.ts`, `loader.ts`
- ✅ Typed event bus — `src/server/events/eventBus.ts` — sync handlers
- ✅ Plugin feature module — `src/features/plugins/`
- ✅ Plugin SDK — `packages/plugin-sdk/`
- ⚠️ Extract chatbot → `plugins/chatbot/` — planned
- ⚠️ Extract SEO Command Center → `plugins/seo-command-center/` — planned
- ⚠️ Extract medical travel → `plugins/medical-travel/` — planned
- ⚠️ Extract 3D background → `plugins/three-d-background/` — planned
- ⚠️ Plugin admin UI — `src/components/admin/PluginManager.tsx` — planned

**Gates:** ✅ Plugin load tests, event bus tests, build with plugins enabled

### Phase 6 — Master Codebase Template Generation (Planned)

**Risk:** Low | **Benefit:** High | **Status:** 📋 Planning

- 📋 CLI generator — `packages/create-clinic/` — `npx create-clinic --config ./tenant.config.json`
- 📋 Template repo structure — `templates/{default,medical,service}/`
- 📋 Cloudflare deployment automation — `scripts/deploy-tenant.ts`
- 📋 Asset sync — `scripts/sync-tenant-assets.ts` — upload to R2
- 📋 Master→client sync strategy — `.github/workflows/sync-template.yml`, `docs/MASTER_SYNC.md`

**Gates:** Generate a test clinic, run build, verify unique tenant config, deploy to staging

### Phase 7 — Production Hardening (Planned)

**Risk:** Low | **Benefit:** Medium | **Status:** 📋 Planning

- 📋 E2E multi-tenant tests — `tests/e2e/tenant-isolation.spec.ts`, `onboarding.spec.ts`
- 📋 Data isolation audit — `scripts/tenant-isolation-audit.ts`
- 📋 Multi-tenant load testing — `scripts/load/multi-tenant-capacity.k6.js`
- 📋 GDPR per-tenant review — `docs/GDPR_TENANT_GUIDE.md`
- 📋 Per-tenant monitoring dashboards — `observability/dashboards/tenant-overview.json`
- 📋 Onboarding/offboarding runbook — `docs/TENANT_ONBOARDING_RUNBOOK.md`

**Gates:** All CI checks pass, isolation audit passes, load test passes, GDPR review signed off

### Remaining Effort

Phase 1-5: ✅ Complete | Phase 6-7: ~19 engineering days remaining (~4 weeks / 1 engineer)
