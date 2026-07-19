# Large Components Extraction Report

Date: 2026-03-16  
Scope: `src/**`, `lib/**`, `middleware.ts`, `next.config.ts`, and document section sizing from `CODE_OPTIMIZATION.md`

## Method

- Measured module size by **character count** and **line count**.
- Captured module dependencies from static `import ... from ...` edges.
- Estimated centrality using **inbound import count** (fan-in).
- Grouped results by architectural layer: Components, API Routes, Server, Data/Lib, and Documents.

## 1) Largest Modules (Codebase)

| Module                                                   | Layer              | Size (chars / lines) | Imports | Inbound | Primary Functionality                                          |
| -------------------------------------------------------- | ------------------ | -------------------: | ------: | ------: | -------------------------------------------------------------- |
| `src/components/admin/PriceManagerUnified.tsx`           | Admin UI           |      165,008 / 3,240 |       8 |       0 | Unified admin price catalog + pricing config workflows         |
| `src/components/admin/LocalSeoManager.tsx`               | Admin UI           |      156,090 / 2,972 |       8 |       0 | Local SEO operations and SEO Sentinel integration              |
| `src/services/adminApi.ts`                               | Service/API client |      124,620 / 3,992 |       3 |      59 | Shared admin API client used across admin modules              |
| `src/app/[locale]/(admin)/admin/news/create/page.tsx`    | Admin page         |      123,050 / 2,518 |      14 |       0 | News creation/editor orchestration with DnD + SEO helpers      |
| `src/components/admin/ProcedurePricingConfigEditor.tsx`  | Admin UI           |       94,931 / 1,702 |       2 |       2 | Detailed procedure pricing configuration editor                |
| `src/db/schema.ts`                                       | Data model         |       94,106 / 2,285 |       2 |       5 | Core Drizzle schema (tables, enums, indexes, relations)        |
| `src/components/admin/ProceduresManager.tsx`             | Admin UI           |       86,771 / 1,611 |      12 |       0 | Procedure CRUD + SEO + translation + category management       |
| `src/data/themePresets.ts`                               | Design system      |       78,375 / 2,036 |       1 |       1 | Theme preset definitions and tokenized visual variants         |
| `src/server/services/authService.ts`                     | Server service     |       74,344 / 2,389 |      18 |       7 | Auth/session/verification/2FA/security-critical business logic |
| `src/components/admin/news-editor/NewsArticleEditor.tsx` | Admin UI           |       70,817 / 1,518 |      19 |       0 | Block editor-based news authoring + SEO/translation tools      |

> **📦 UPDATE 2026-03-16:** The `adminApi.ts` has been successfully refactored (commit `cf54a3da`). The monolithic file is now replaced by:
>
> - `src/services/adminApi/index.ts` - backward-compatible export surface
> - `src/services/adminApi/core/client.ts` - fetch wrappers
> - `src/services/adminApi/core/types.ts` - shared DTOs
> - `src/services/adminApi/modules/pricing.ts`, `procedures.ts`, `staff.ts`, `news.ts`, `seo.ts` - domain modules

## 2) Large API Route Handlers

| Route Module                                                | Size (chars / lines) | Key Dependencies                                                      | Functionality                                       |
| ----------------------------------------------------------- | -------------------: | --------------------------------------------------------------------- | --------------------------------------------------- |
| `src/app/api/dashboard/analytics/route.ts`                  |       41,267 / 1,104 | `@/db/drizzle`, `@/lib/cache/distributed`, `@/app/api/_lib/adminAuth` | Analytics aggregation + cached admin dashboard data |
| `src/app/api/dashboard/seo-qa/route.ts`                     |         25,382 / 728 | `@/db/drizzle`, `@/lib/seoQuality`, `@/lib/seoConfig`                 | SEO QA analytics, duplication/indexation insights   |
| `src/app/api/translations/[entityType]/[entityId]/route.ts` |         20,819 / 559 | `@/db/drizzle`, `@/lib/logger`, translations auth/constants           | Translation CRUD/review/publish authorization flow  |
| `src/app/api/translations/auto-translate/route.ts`          |         18,139 / 457 | `@/db/drizzle`, `next/cache`, translations auth                       | Auto-translation pipeline endpoint                  |
| `src/app/api/ai/generate-location-content/route.ts`         |         18,103 / 450 | `zod`, `@/db/drizzle`, `lib/withErrorHandling`                        | AI generation for location-content SEO              |

## 3) Large Server Modules

| Module                                             | Size (chars / lines) | Key Dependencies                                      | Functionality                                                 |
| -------------------------------------------------- | -------------------: | ----------------------------------------------------- | ------------------------------------------------------------- |
| `src/server/services/authService.ts`               |       74,344 / 2,389 | JWT, nodemailer, security modules, repositories       | Authentication, sessions, verification, WebAuthn/TOTP support |
| `src/server/controllers/procedures.ts`             |       55,312 / 1,377 | auth, procedures service, cache invalidation, pricing | Procedures controller orchestration + auth + pricing logic    |
| `src/server/repositories/procedures.repository.ts` |       46,304 / 1,327 | `pg`, `@/db/drizzle`, price catalog repo              | Procedure persistence/query layer                             |
| `src/server/services/priceManagementService.ts`    |       35,238 / 1,030 | pricing domains + currency + db                       | Price management business workflows                           |
| `src/server/services/localSeoGenerationService.ts` |       32,548 / 1,178 | `@/db/drizzle`, `@/lib/logger`                        | Local SEO content generation workflows                        |

> **📦 UPDATE 2026-03-16:** The auth service has been modularized (commit `3cfc5be4`). New structure:
>
> - `src/server/services/auth/core/session.ts` - Login, logout, session management
> - `src/server/services/auth/core/tokens.ts` - JWT signing, verification
> - `src/server/services/auth/core/passwords.ts` - Registration, password change
> - `src/server/services/auth/core/webauthn.ts` - 2FA/WebAuthn support
> - `src/server/services/auth/core/emailVerification.ts` - Email verification
> - `src/server/services/auth/index.ts` - Public facade

## 4) Large Data/Library Modules

| Module                     | Size (chars / lines) | Inbound | Functionality                                          |
| -------------------------- | -------------------: | ------: | ------------------------------------------------------ |
| `src/db/schema.ts`         |       94,106 / 2,285 |       5 | Global relational schema and index definitions         |
| `src/lib/geoAuthority.ts`  |         44,459 / 941 |      27 | Geographic authority and locale/SEO geographic mapping |
| `src/lib/medicalSchema.ts` |       36,473 / 1,112 |      22 | Structured medical schema generation (JSON-LD)         |
| `src/lib/seoConfig.ts`     |         27,598 / 767 |      29 | Canonical SEO config and site-url rules                |
| `src/lib/staffSeo.ts`      |         27,465 / 841 |       7 | Staff SEO scoring/transforms and metadata tooling      |

## 5) Dependency Hubs (High Centrality)

These modules are not always large, but they are highly connected and should be treated as high-impact extraction boundaries:

| Hub Module                             | Inbound Imports | Role                                       |
| -------------------------------------- | --------------: | ------------------------------------------ |
| `src/app/api/_lib/methodNotAllowed.ts` |             156 | Shared API method guard helper             |
| `src/db/drizzle.ts`                    |             117 | DB connection and query entry point        |
| `lib/logger.ts`                        |             106 | Server logging + sanitization root         |
| `src/lib/logger.ts`                    |              97 | Logger alias layer used by `src/*` modules |
| `src/lib/client-logger.ts`             |              59 | Client logging abstraction                 |
| `src/services/adminApi.ts`             |              59 | Primary admin frontend API gateway         |

## 6) Relationship Map (Condensed)

```mermaid
flowchart TD
  UI[Admin Components\nPriceManagerUnified, LocalSeoManager, ProceduresManager, NewsEditor] --> API_CLIENT[src/services/adminApi.ts]
  API_CLIENT --> API_ROUTES[src/app/api/**/route.ts]
  API_ROUTES --> CTRL[src/server/controllers/*]
  CTRL --> SVC[src/server/services/*]
  SVC --> REPO[src/server/repositories/*]
  REPO --> DB[src/db/drizzle.ts]
  DB --> SCHEMA[src/db/schema.ts]

  SEO_UI[LocalSeoManager] --> SEO_LIB[src/lib/seoConfig.ts & seoQuality/seoSentinel]
  SEO_LIB --> SEO_API[src/app/api/dashboard/seo-qa/route.ts]

  AUTH_API[src/app/api/auth/*] --> AUTH_CTRL[src/server/controllers/auth.ts]
  AUTH_CTRL --> AUTH_SVC[src/server/services/authService.ts]
  AUTH_SVC --> SECURITY[src/server/security/*]
```

## 7) Document-Level Large Sections (`CODE_OPTIMIZATION.md`)

| Section                                    | Span (lines) | Size (lines) | Functionality                                   |
| ------------------------------------------ | ------------ | -----------: | ----------------------------------------------- |
| `## 2. Backend/API Optimizations`          | L172–L380    |          209 | API/service/database optimization plan          |
| `## 1. Frontend Performance Optimizations` | L15–L171     |          157 | React/render and UI performance recommendations |
| `### 1.1 React Component Optimization`     | L17–L128     |          112 | Hook usage, memoization, dependency safety      |
| `### 2.1 API Route Performance`            | L174–L267    |           94 | Large route decomposition and caching guidance  |
| `## 3. Caching Strategy Enhancements`      | L381–L468    |           88 | SWR/Redis/API caching strategy                  |

## 8) Extraction Candidates (Highest ROI)

For immediate decomposition into smaller modules while preserving behavior:

1. `src/services/adminApi.ts` (high size + very high fan-in)
2. `src/components/admin/PriceManagerUnified.tsx` (largest UI module)
3. `src/components/admin/LocalSeoManager.tsx` (large UI + SEO coupling)
4. `src/server/services/authService.ts` (security-critical + broad dependency surface)
5. `src/app/api/dashboard/analytics/route.ts` (large route handler with aggregation/caching concerns)

## 9) Raw Data Reference

- Source inventory JSON: `summaries/large-components-inventory.raw.json`
- This report is derived directly from that measured dataset.

## 10) Step-by-Step Extraction Plan (Top 5 Candidates)

This plan is ordered by risk and dependency impact, so high fan-in modules are decomposed first with compatibility shims.

### 10.1 `src/services/adminApi.ts` (Foundational) — ✅ COMPLETED

**Status:** ✅ EXTRACTED (2026-03-15, commit `cf54a3da`)

**Original profile:** 3,992 lines, 124,620 chars, inbound 59 (critical shared hub).

**New structure implemented:**

- `src/services/adminApi/index.ts` — backward-compatible export surface
- `src/services/adminApi/core/client.ts` — fetch wrappers, headers, response normalization
- `src/services/adminApi/core/types.ts` — shared DTOs and API envelopes
- `src/services/adminApi/modules/pricing.ts` — price management API
- `src/services/adminApi/modules/procedures.ts` — procedure management API
- `src/services/adminApi/modules/staff.ts` — staff management API
- `src/services/adminApi/modules/news.ts` — news management API
- `src/services/adminApi/modules/seo.ts` — SEO management API

**Tests added:**

- `src/services/adminApi/__tests__/modules.smoke.test.ts` — smoke tests for high-traffic calls

---

### 10.2 `src/components/admin/PriceManagerUnified.tsx` (Largest UI module)

**Current profile:** 3,240 lines, 165,008 chars.

**Target structure:**

- `src/components/admin/price-manager/PriceManagerContainer.tsx` (state orchestration)
- `src/components/admin/price-manager/PriceFilters.tsx`
- `src/components/admin/price-manager/PriceListTable.tsx`
- `src/components/admin/price-manager/PriceEditorPanel.tsx`
- `src/components/admin/price-manager/hooks/usePriceManagerState.ts`
- `src/components/admin/price-manager/hooks/usePriceManagerActions.ts`

**Sequence:**

1. Extract pure view sections first (filters/list/editor) with prop-driven contracts.
2. Move derived selectors and reducer-like state transitions into hooks.
3. Keep container in original file temporarily; then slim wrapper delegates to extracted modules.
4. Validate identical rendering and behavior in admin flows.

**Dependency boundary:** Keep `ProcedurePricingConfigEditor` integration unchanged and passed through container props.

---

### 10.3 `src/components/admin/LocalSeoManager.tsx` (Large UI + SEO coupling)

**Current profile:** 2,972 lines, 156,090 chars.

**Target structure:**

- `src/components/admin/local-seo/LocalSeoManagerContainer.tsx`
- `src/components/admin/local-seo/LocationGrid.tsx`
- `src/components/admin/local-seo/ContentQualityPanel.tsx`
- `src/components/admin/local-seo/GenerationQueuePanel.tsx`
- `src/components/admin/local-seo/hooks/useLocalSeoData.ts`
- `src/components/admin/local-seo/hooks/useLocalSeoActions.ts`

**Sequence:**

1. Separate data loading/mutations from rendering.
2. Extract queue/status widgets as independent presentational components.
3. Isolate SEO scoring/advice composition into a single utility/hook adapter.
4. Keep existing sentinel/SEO utility usage intact; no algorithm changes.

**Dependency boundary:** `seoSentinel`, `procedureSeo`, `staffSeo`, and `seoConfig` remain authoritative sources; extraction only relocates orchestration code.

---

### 10.4 `src/server/services/authService.ts` (Security-critical) — ✅ COMPLETED

**Status:** ✅ EXTRACTED (2026-03-16, commit `3cfc5be4`)

**Original profile:** 2,389 lines, 74,344 chars, 18 imports.

**New structure implemented:**

- `src/server/services/auth/core/session.ts` — Login, logout, session overview
- `src/server/services/auth/core/tokens.ts` — JWT signing, verification, request parsing
- `src/server/services/auth/core/passwords.ts` — Registration, password change, strength validation
- `src/server/services/auth/core/emailVerification.ts` — Email verification flow
- `src/server/services/auth/core/webauthn.ts` — 2FA/WebAuthn registration/authentication
- `src/server/services/auth/core/adapters.ts` — Adapter layer for backward compatibility
- `src/server/services/auth/core/legacy.ts` — Legacy wrapper for backward compatibility
- `src/server/services/auth/index.ts` — Public service facade

**Tests added:**

- `src/server/services/auth/core/__tests__/session.test.ts`
- `src/server/services/auth/core/__tests__/tokens.test.ts`
- `src/server/services/auth/core/__tests__/passwords.test.ts`
- `src/server/services/auth/core/__tests__/emailVerification.test.ts`
- `src/server/services/auth/core/__tests__/webauthn.test.ts`

---

### 10.5 `src/app/api/dashboard/analytics/route.ts` (Large route handler)

**Current profile:** 1,104 lines, 41,267 chars.

**Target structure:**

- `src/server/services/dashboardAnalyticsService.ts` (business/aggregation logic)
- `src/server/services/dashboardAnalytics/cache.ts` (cache key policy + TTL)
- `src/server/services/dashboardAnalytics/queries.ts` (query composition)
- `src/app/api/dashboard/analytics/route.ts` (thin transport/auth/response layer)

**Sequence:**

1. Extract read-only query builders and aggregation functions.
2. Move cache policies to dedicated helper module.
3. Reduce route handler to input parsing, auth check, service call, response envelope.
4. Add route-level tests for cache hit/miss and auth error paths.

**Dependency boundary:** Maintain API response contract and existing query param semantics.

---

### 10.6 Cross-Candidate Rollout Order

| #   | Candidate                      | Status         | Commit     |
| --- | ------------------------------ | -------------- | ---------- |
| 1   | `adminApi.ts`                  | ✅ COMPLETED   | `cf54a3da` |
| 2   | `authService.ts`               | ✅ COMPLETED   | `3cfc5be4` |
| 3   | `PriceManagerUnified.tsx`      | 🔄 IN PROGRESS | —          |
| 4   | `LocalSeoManager.tsx`          | 🔄 IN PROGRESS | —          |
| 5   | `dashboard/analytics/route.ts` | ⏳ PENDING     | —          |

Rationale: shared client hub first, then security-critical service, then largest UI surfaces, then route-level decomposition that depends on stable service boundaries.

### 10.7 Verification Gate for Each Extraction Step

- Run targeted tests for modified area first.
- Then run: `npm run typecheck && npm run lint && npm run build`.
- Confirm no API envelope regressions for touched endpoints (`{ success, data?, error? }`).
- Confirm no auth/session behavior drift for auth-related work.
