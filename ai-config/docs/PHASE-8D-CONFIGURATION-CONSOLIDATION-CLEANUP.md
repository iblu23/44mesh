# Phase 8D — Configuration Consolidation & Cleanup: Technical Execution Plan

**Created:** 2026-06-26 | **Status:** Planning | **Author:** 31-System Mesh (Senior Architect mode)

---

## Objective

Eliminate configuration redundancy across the ALIEN platform and establish a single source of truth for all tenant-specific settings. Remove legacy ALIEN-only configuration files, consolidate disparate configuration loaders, and enforce strict schema validation on every configuration surface.

**Phase 8A** decoupled branding/identity. **Phase 8B** decoupled medical/business content. **Phase 8D** consolidates the configuration infrastructure itself — the loaders, schemas, env vars, and fallback constants that underpin the entire platform.

---

## Table of Contents

1. [Current State Assessment](#1-current-state-assessment)
2. [Redundancy Inventory](#2-redundancy-inventory)
3. [Task 1 — Redundancy Elimination](#3-task-1--redundancy-elimination)
4. [Task 2 — Environment & Loader Optimization](#4-task-2--environment--loader-optimization)
5. [Task 3 — Validation & Cleanup](#5-task-3--validation--cleanup)
6. [Task 4 — Documentation](#6-task-4--documentation)
7. [Acceptance Criteria Checklist](#7-acceptance-criteria-checklist)
8. [Risk Register](#8-risk-register)
9. [Estimated Timeline](#9-estimated-timeline)
10. [21-Mesh Task Summary](#10-21-mesh-task-summary)

---

## 1. Current State Assessment

### 1.1 Configuration Sources (Current)

The platform currently has **15+ configuration surfaces** with overlapping responsibilities:

| # | Source | Location | Purpose | Issues |
|---|--------|----------|---------|--------|
| 1 | `tenant.config.json` | Project root | ALIEN-specific tenant config (280 lines) | Duplicates defaults, branding/theme overlap, contact/socialLinks overlap |
| 2 | `config/runtime.json` | `config/` | Mesh/platform runtime config (18 lines) | Overlaps tenant.config.json for locales, currency, WAF countries |
| 3 | `packages/platform-config/src/index.ts` | `packages/` | Canonical Zod schema (458 lines) | **Authoritative** — but not all surfaces use it |
| 4 | `src/config/tenant.schema.ts` | `src/config/` | Re-export from platform-config | Clean — bridge layer only |
| 5 | `src/config/defaults.ts` | `src/config/` | Platform fallback defaults (165 lines) | Overlaps tenant.config.json for security, performance, features |
| 6 | `src/config/features.ts` | `src/config/` | Tenant-based feature flag helpers | Clean — uses TenantConfig |
| 7 | `src/config/featureFlags.ts` | `src/config/` | **Separate** env-based SEO feature flags (168 lines) | Divergent system, uses `console.log`, env-var based |
| 8 | `src/config/tenant.build.ts` | `src/config/` | Build-time loader (190 lines) | Hardcoded fallback values duplicate tenant.config.json |
| 9 | `src/config/securityDomains.ts` | `src/config/` | CSP/WAF derivation | Clean — derives from TenantConfig |
| 10 | `src/config/navigation.ts` | `src/config/` | Navigation builder | Clean — derives from TenantConfig |
| 11 | `src/config/performanceBudgets.ts` | `src/config/` | Performance budget resolution | Has own `PLATFORM_DEFAULTS` that differ from `defaults.ts` |
| 12 | `src/config/seoBridge.ts` | `src/config/` | Bridges TenantConfig → legacy `SEO_CONFIG` | Creates a third config layer |
| 13 | `src/config/seoSentinelProfiles.ts` | `src/config/` | SEO sentinel scoring profiles | Standalone — no overlap |
| 14 | `src/config/tenantBranding.ts` | `src/config/` | Branding extractor | Clean — derives from TenantConfig |
| 15 | `src/config/procedureSearchBar.ts` | `src/config/` | UI search bar constants (20 lines) | Standalone — no overlap |

### 1.2 SEO Config Proliferation

Five separate SEO config modules exist alongside the tenant config:

| File | Lines | DB-backed? | Overlap |
|------|-------|-----------|---------|
| `src/lib/seoConfig.ts` | 33 | No | **Deprecated** re-export from `@/domains/seo/services/seoConfig` |
| `src/features/seo/services/seoConfig.ts` | 684+ | No | Hardcoded `DOCTORS`, `PROCEDURES`, `SEO_CONFIG`, locale maps |
| `src/lib/globalSeoConfig.ts` (+ `.server.ts`) | 340 | Yes (`site_settings`) | Global SEO defaults — overlaps `tenant.config.json.seo` |
| `src/lib/contentSeoConfig.ts` (+ `.server.ts`) | 22 | Yes (`site_settings`) | Content freshness config — standalone |
| `src/lib/mobileUxConfig.ts` (+ `.server.ts`) | 66 | Yes (`site_settings`) | Mobile UX config — standalone |
| `src/lib/priceListSeoConfig.ts` (+ `.server.ts`) | 252 | Yes (`site_settings`) | Price list SEO — standalone |
| `src/services/seo/config/GlobalSeoConfigService.ts` | — | Yes | Service layer for global SEO config |
| `src/services/seo/config/RobotsConfigService.ts` | — | Yes | Service layer for robots config |

### 1.3 Environment Variable Surfaces

| File | Lines | Issues |
|------|-------|--------|
| `src/server/config/env.ts` | 274 | **Authoritative** Zod-validated schema |
| `src/lib/runtimeEnv.ts` | 63 | Uses legacy `VITE_` prefixed vars, duplicates `siteUrl`/`siteName` from tenant config |
| `src/server/security/startupConfigValidation.ts` | 60 | Validates `RATE_LIMIT_STORE`, `CRON_SECRET` — not in `env.ts` schema |
| `.env.example` | 221 | Contains `VITE_` prefixed vars (legacy Vite), missing vars from `env.ts` |
| `.env.production.example` | 129 | Clean Next.js format — but missing vars from `.env.example` |
| `.env.local.save` | 55 | **Contains real secrets** — security risk |
| `.env.cloudflare.production` | 74 | **Contains real secrets** — security risk |
| `.env.production.check` | 29 | **Contains real secrets** — security risk |

### 1.4 Deprecated/Duplicate Fields in `tenant.config.json`

The Zod schema in `packages/platform-config/src/index.ts` explicitly marks these as `@deprecated`:

- `branding.themePresetId` → use `theme.presetId`
- `branding.customColors` → use `theme.customColors`
- `branding.fonts` → use `theme.fonts`
- `contact.socialLinks` → use `social.links`

The `normalizeTenantConfig()` function in `tenantContext.ts:49-66` handles migration at runtime, but the source `tenant.config.json` still carries both copies.

---

## 2. Redundancy Inventory

### 2.1 Confirmed Duplications

| ID | What | Location A | Location B | Severity |
|----|------|-----------|-----------|----------|
| R-01 | Locales list (`pl`, `en`, `de`) | `tenant.config.json:107` | `config/runtime.json:9` | Medium |
| R-02 | Default currency (`PLN`) | `tenant.config.json:172` | `config/runtime.json:15` | Low |
| R-03 | WAF allowed countries | `tenant.config.json:185-188` | `config/runtime.json:14` | Medium |
| R-04 | Security defaults | `tenant.config.json:183-218` | `src/config/defaults.ts:18-25` | Medium |
| R-05 | Performance route budgets | `tenant.config.json:231-238` | `src/config/defaults.ts:34-40` | Medium |
| R-06 | Performance route budgets (build) | `tenant.config.json:231-238` | `src/config/tenant.build.ts:166-180` | **High** — different values |
| R-07 | Image/device sizes | `tenant.config.json:239-240` | `src/config/defaults.ts:45-46` | Low |
| R-08 | Feature flags | `tenant.config.json:131-149` | `src/config/defaults.ts:129-147` | Low (defaults are expected) |
| R-09 | Branding/theme fields | `tenant.config.json:15-36` (branding) | `tenant.config.json:87-103` (theme) | **High** — deprecated duplication |
| R-10 | Social links | `tenant.config.json:61-65` (contact.socialLinks) | `tenant.config.json:74-85` (social.links) | **High** — deprecated duplication |
| R-11 | SEO config | `tenant.config.json:115-129` | `src/features/seo/services/seoConfig.ts` (`SEO_CONFIG`) | Medium — bridged by `seoBridge.ts` |
| R-12 | Site URL / site name | `tenant.config.json:116-117` | `src/lib/runtimeEnv.ts:55-57` | Medium — env-based vs config-based |
| R-13 | Feature flag systems | `src/config/features.ts` (tenant-based) | `src/config/featureFlags.ts` (env-based) | **High** — divergent paradigms |
| R-14 | `PLATFORM_DEFAULTS` (perf) | `src/config/performanceBudgets.ts:26-32` | `src/config/defaults.ts:27-47` | Medium — different fallback values |
| R-15 | CSP base sources | `src/config/defaults.ts:79-106` | `src/config/tenant.build.ts:80-108` (fallback) | Low — build-time fallback |
| R-16 | Env var validation | `src/server/config/env.ts` (Zod schema) | `src/server/security/startupConfigValidation.ts` (imperative) | Medium — split validation |

### 2.2 Dead/Legacy Files

| File | Status | Action |
|------|--------|--------|
| `src/lib/seoConfig.ts` | Deprecated re-export (33 lines) | Remove after all imports migrated to `@/domains/seo` |
| `config/runtime.json` | Overlaps tenant config | Merge into tenant config or `defaults.ts` |
| `.env.local.save` | Contains real secrets | **Purge immediately** |
| `.env.cloudflare.production` | Contains real secrets | **Purge immediately** |
| `.env.production.check` | Contains real secrets | **Purge immediately** |
| `vite.config.ts` | Legacy Vite config | Remove (App Router only) |

---

## 3. Task 1 — Redundancy Elimination

### Objective

Identify and remove duplicated constants, duplicate JSON files, and overlapping configuration objects. Every configurable value must map to exactly one source of truth.

### Methodology

- **Static analysis first:** Use `grep_search` and AST-level import tracing to map every configuration read site.
- **Dry-run diff:** Before deleting any file, run `npm run typecheck` to verify no broken imports.
- **Incremental removal:** One redundancy at a time, with typecheck between each removal.

### Sub-steps

#### 1.1 — Remove deprecated `tenant.config.json` field duplicates

**Target:** Eliminate R-09, R-10 (branding/theme and contact/socialLinks duplication)

- **Step 1.1.1:** Remove `branding.themePresetId`, `branding.customColors`, `branding.fonts` from `tenant.config.json` — keep only `theme.*` section
- **Step 1.1.2:** Remove `contact.socialLinks` from `tenant.config.json` — keep only `social.links`
- **Step 1.1.3:** Verify `normalizeTenantConfig()` in `tenantContext.ts:49-66` still handles legacy DB configs that may still carry the old fields (backward compat)
- **Step 1.1.4:** Run `npm run typecheck && npm run lint`

**Tools:** `edit`, `grep_search`
**Risk:** DB-stored tenant configs may still use deprecated fields — `normalizeTenantConfig()` must remain as a migration bridge.

#### 1.2 — Merge `config/runtime.json` into `tenant.config.json` or `defaults.ts`

**Target:** Eliminate R-01, R-02, R-03

- **Step 1.2.1:** Audit all imports of `config/runtime.json` across the codebase
- **Step 1.2.2:** Move `mesh.enabledClusters`, `mesh.defaultAgent`, `mesh.tenantContextPropagation` into `src/config/defaults.ts` as platform constants (not tenant-configurable)
- **Step 1.2.3:** Move `platform.defaultTenantSlug` into `src/config/defaults.ts`
- **Step 1.2.4:** Delete `config/runtime.json`
- **Step 1.2.5:** Run `npm run typecheck && npm run lint`

**Tools:** `grep_search`, `edit`, `run_command`
**Risk:** Python orchestrator (`ALIEN.py`) may read `config/runtime.json` — verify and update Python side if needed.

#### 1.3 — Consolidate performance budget fallbacks

**Target:** Eliminate R-06, R-14

- **Step 1.3.1:** Make `src/config/tenant.build.ts` import `DEFAULT_PERFORMANCE` from `src/config/defaults.ts` instead of defining its own `FALLBACK_BUDGETS`
- **Step 1.3.2:** Remove the hardcoded `FALLBACK_BUDGETS` object from `tenant.build.ts:166-180`
- **Step 1.3.3:** Make `src/config/performanceBudgets.ts` import `DEFAULT_PERFORMANCE` from `defaults.ts` instead of defining its own `PLATFORM_DEFAULTS`
- **Step 1.3.4:** Run `npm run typecheck && npm run lint`

**Tools:** `edit`, `read_file`
**Risk:** Build-time fallback values differ from runtime defaults — ensure the merged values are the more conservative (stricter) ones.

#### 1.4 — Remove deprecated `src/lib/seoConfig.ts` re-export layer

**Target:** Eliminate R-11 partial

- **Step 1.4.1:** Find all 29 files importing from `@/lib/seoConfig` (via grep)
- **Step 1.4.2:** Rewrite each import to use `@/domains/seo/services/seoConfig` or `@/features/seo/services/seoConfig` directly
- **Step 1.4.3:** Delete `src/lib/seoConfig.ts`
- **Step 1.4.4:** Run `npm run typecheck && npm run lint`

**Tools:** `grep_search`, `multi_edit`, `run_command`
**Risk:** 29 files to update — high blast radius. Execute in batches of 5-10 files.

#### 1.5 — Unify feature flag systems

**Target:** Eliminate R-13

- **Step 1.5.1:** Audit all usages of `src/config/featureFlags.ts` (`FEATURE_FLAGS`, `isEnabled`, `shouldUseNewEngine`)
- **Step 1.5.2:** Determine if the SEO engine migration flags are still needed (check if `USE_NEW_SEO_ENGINE` is active)
- **Step 1.5.3a:** If still needed: migrate `FEATURE_FLAGS` into `tenant.config.json.features` or `site_settings` table, remove `featureFlags.ts`
- **Step 1.5.3b:** If dead: delete `src/config/featureFlags.ts` entirely
- **Step 1.5.4:** Remove `console.log` in `EnvironmentFeatureFlags.setValue()` (line 119)
- **Step 1.5.5:** Run `npm run typecheck && npm run lint`

**Tools:** `grep_search`, `edit`, `run_command`
**Risk:** SEO engine migration may be mid-rollout — check with team before removing.

#### 1.6 — Remove `src/lib/runtimeEnv.ts` legacy Vite env access

**Target:** Eliminate R-12

- **Step 1.6.1:** Audit all imports of `runtimeEnv` from `@/lib/runtimeEnv`
- **Step 1.6.2:** Replace `runtimeEnv.siteUrl` with `tenantConfig.seo.siteUrl` via `getTenantSeoConfig()`
- **Step 1.6.3:** Replace `runtimeEnv.siteName` with `tenantConfig.seo.siteName`
- **Step 1.6.4:** Replace `runtimeEnv.apiUrl` with a server-derived value from `getBuildTimeTenantConfig()` or `process.env.NEXT_PUBLIC_API_URL`
- **Step 1.6.5:** Replace `runtimeEnv.gaMeasurementId` with `tenantConfig.seo.googleAnalytics?.measurementId`
- **Step 1.6.6:** Replace `runtimeEnv.googleSiteVerification` with `tenantConfig.seo.verification?.google`
- **Step 1.6.7:** Delete `src/lib/runtimeEnv.ts`
- **Step 1.6.8:** Run `npm run typecheck && npm run lint`

**Tools:** `grep_search`, `multi_edit`, `run_command`
**Risk:** `runtimeEnv` is imported in SSR and client components — ensure tenant config is available in all contexts (server components only; client components need serialized props).

### Task 1 Checklist

- [ ] `tenant.config.json` has no deprecated fields (`branding.themePresetId`, `branding.customColors`, `branding.fonts`, `contact.socialLinks`)
- [ ] `config/runtime.json` is deleted; all values merged into `defaults.ts`
- [ ] `tenant.build.ts` imports from `defaults.ts` — no local fallback budgets
- [ ] `performanceBudgets.ts` imports from `defaults.ts` — no local `PLATFORM_DEFAULTS`
- [ ] `src/lib/seoConfig.ts` is deleted; all imports use `@/domains/seo` or `@/features/seo`
- [ ] `src/config/featureFlags.ts` is deleted or merged into tenant feature system
- [ ] `src/lib/runtimeEnv.ts` is deleted; all env access uses `env.ts` or tenant config
- [ ] `npm run typecheck && npm run lint` passes after each sub-step

---

## 4. Task 2 — Environment & Loader Optimization

### Objective

Prune unused environment variables and consolidate disparate configuration loaders into a unified system.

### Methodology

- **Diff analysis:** Compare `.env.example` and `.env.production.example` against the Zod schema in `env.ts` to find orphaned vars.
- **Usage tracing:** `grep_search` for each env var across `src/` to confirm it's actually read.
- **Loader audit:** Map every code path that loads configuration (build-time, server runtime, client runtime) and ensure each has exactly one entry point.

### Sub-steps

#### 2.1 — Audit and prune environment variables

**Target:** Remove unused env vars, eliminate VITE_ prefix legacy

- **Step 2.1.1:** Extract all env var names from `env.ts` Zod schema (the authoritative list)
- **Step 2.1.2:** Extract all env var names from `.env.example` and `.env.production.example`
- **Step 2.1.3:** Diff the two lists — identify vars in `.env.example` not in `env.ts` (orphans) and vars in `env.ts` not in `.env.example` (missing docs)
- **Step 2.1.4:** For each orphan var, `grep_search` across `src/` to confirm it's truly unused
- **Step 2.1.5:** Remove orphan vars from `.env.example`
- **Step 2.1.6:** Add missing vars to `.env.example` with documentation comments
- **Step 2.1.7:** Remove all `VITE_` prefixed vars from `.env.example` (legacy Vite — replaced by `NEXT_PUBLIC_` prefix)
- **Step 2.1.8:** Grep for `VITE_` usage in `src/` — if any remain (beyond `runtimeEnv.ts` which is being deleted in Task 1), migrate to `NEXT_PUBLIC_` or remove
- **Step 2.1.9:** Merge `.env.example` and `.env.production.example` into a single `.env.example` with clear `[REQUIRED]`, `[OPTIONAL]`, `[SECRET]` annotations
- **Step 2.1.10:** Delete `.env.production.example` (redundant)

**Tools:** `grep_search`, `read_file`, `edit`, `run_command`
**Risk:** Removing a seemingly-unused env var that's read dynamically (e.g., `process.env[varName]`) — trace carefully.

#### 2.2 — Consolidate env validation into `env.ts`

**Target:** Eliminate R-16

- **Step 2.2.1:** Move `CRON_SECRET` validation from `startupConfigValidation.ts` into `env.ts` Zod schema
- **Step 2.2.2:** Move `RATE_LIMIT_STORE` validation from `startupConfigValidation.ts` into `env.ts` Zod schema (with enum validation)
- **Step 2.2.3:** Move `WAF_DISABLE_LOGIN_EXEMPTIONS`, `WAF_AUDIT_LOG_HEADERS`, `WAF_ALLOWED_COUNTRIES`, `WAF_EHR_RATE_LIMIT`, `WAF_EHR_RATE_WINDOW_MS`, `WAF_HTTP_FLOOD_LIMIT`, `WAF_HTTP_FLOOD_WINDOW_MS`, `WAF_VIRTUAL_PATCH_REGEX` into `env.ts` schema
- **Step 2.2.4:** Move `CRUX_API_KEY`, `CRON_SECRET`, `APIFY_TOKEN`, `FIGMA_*`, `GEMINI_*`, `OPENAI_*`, `AMADEUS_*`, `GOOGLE_OAUTH_*`, `GOOGLE_MY_BUSINESS_*`, `MUX_*`, `STRIPE_*`, `TURBO_*` into `env.ts` schema (as optional strings)
- **Step 2.2.5:** Refactor `startupConfigValidation.ts` to call `validateEnv()` and then run only production-specific semantic assertions
- **Step 2.2.6:** Run `npm run typecheck && npm run lint`

**Tools:** `edit`, `read_file`, `run_command`
**Risk:** Adding too many vars to the Zod schema may slow startup — keep schema lean, only validate vars that are actually read.

#### 2.3 — Consolidate configuration loaders

**Target:** Single loader entry point per context (build-time, server runtime, client runtime)

- **Step 2.3.1:** **Build-time loader:** `src/config/tenant.build.ts` → `getBuildTimeTenantConfig()` — already the single entry point. Verify no other build-time config reads exist.
- **Step 2.3.2:** **Server runtime loader:** `src/server/context/tenantContext.ts` → `getTenantConfig()` — already the single entry point. Verify all server code uses this.
- **Step 2.3.3:** **Client runtime:** Audit how tenant config reaches client components — should be via serialized props from Server Components, not direct client-side config reads.
- **Step 2.3.4:** Audit `src/config/seoBridge.ts` — it calls `getTenantConfig()` and merges with legacy `SEO_CONFIG`. After Task 1 removes the legacy re-export, `seoBridge.ts` should derive everything from `TenantConfig` directly.
- **Step 2.3.5:** Simplify `seoBridge.ts` to return a `SEOConfig` shaped object derived entirely from `TenantConfig` — remove the spread of `SEO_CONFIG` hardcoded values
- **Step 2.3.6:** Run `npm run typecheck && npm run lint`

**Tools:** `grep_search`, `edit`, `run_command`
**Risk:** `seoBridge.ts` has a 60s cache — ensure cache invalidation still works after refactor.

#### 2.4 — Purge secret-containing env files

**Target:** Remove `.env.local.save`, `.env.cloudflare.production`, `.env.production.check`

- **Step 2.4.1:** Verify these files are in `.gitignore` (check if already ignored)
- **Step 2.4.2:** If tracked in git, remove from git tracking: `git rm --cached .env.local.save .env.cloudflare.production .env.production.check`
- **Step 2.4.3:** Delete the files from disk
- **Step 2.4.4:** Rotate ALL secrets found in these files (JWT_SECRET, DATABASE_URL, API keys, R2 keys, superadmin password, etc.) — they are compromised
- **Step 2.4.5:** Add `.env.local.save`, `.env.cloudflare.production`, `.env.production.check` to `.gitignore` explicitly
- **Step 2.4.6:** Remove `vite.config.ts` if it exists (legacy Vite config, App Router only)

**Tools:** `run_command`, `edit`
**Risk:** **CRITICAL** — these files contain real production secrets. Rotation is mandatory.

### Task 2 Checklist

- [ ] `.env.example` is the single env var reference — no `.env.production.example`
- [ ] No `VITE_` prefixed env vars remain in codebase
- [ ] All env var validation is in `env.ts` Zod schema
- [ ] `startupConfigValidation.ts` only runs production assertions (no schema validation)
- [ ] Build-time config: single entry via `getBuildTimeTenantConfig()`
- [ ] Server runtime config: single entry via `getTenantConfig()`
- [ ] Client runtime: config via serialized props only
- [ ] `seoBridge.ts` derives from `TenantConfig` only (no legacy `SEO_CONFIG` spread)
- [ ] `.env.local.save`, `.env.cloudflare.production`, `.env.production.check` are deleted and gitignored
- [ ] All compromised secrets have been rotated
- [ ] `vite.config.ts` is removed
- [ ] `npm run typecheck && npm run lint` passes

---

## 5. Task 3 — Validation & Cleanup

### Objective

Implement schema validation to ensure data integrity and remove obsolete ALIEN-only files.

### Methodology

- **Zod enforcement:** Every configuration load path must pass through Zod validation.
- **Automated linting:** Add ESLint rules to prevent direct `process.env` access outside `env.ts`.
- **Dead file purge:** Remove all files identified in the dead/legacy inventory.

### Sub-steps

#### 3.1 — Enforce Zod validation on all config load paths

- **Step 3.1.1:** Verify `getTenantConfig()` in `tenantContext.ts` always calls `tenantConfigSchema.safeParse()` — confirm for both DB and file loaders (already done — verify no bypass paths)
- **Step 3.1.2:** Verify `getBuildTimeTenantConfig()` in `tenant.build.ts` validates the parsed JSON — currently it does NOT validate with Zod. Add `tenantConfigSchema.safeParse()` or a build-time partial schema
- **Step 3.1.3:** Add a build-time partial Zod schema for `BuildTimeTenantConfig` (since not all fields are needed at build time) — or reuse `tenantConfigSchema.partial()`
- **Step 3.1.4:** Verify `site_settings` reads (globalSeoConfig, contentSeoConfig, mobileUxConfig, priceListSeoConfig) all use their respective `normalize*` functions
- **Step 3.1.5:** Add Zod schemas for `GlobalSeoConfig`, `ContentSeoConfig`, `MobileUxConfig`, `PriceListSeoConfig` (currently use TypeScript interfaces only — no runtime validation)
- **Step 3.1.6:** Run `npm run typecheck && npm run lint`

**Tools:** `edit`, `read_file`, `run_command`
**Risk:** Adding Zod validation to build-time config may fail the build if `tenant.config.json` has schema mismatches — fix any issues before merging.

#### 3.2 — Add ESLint rule to prevent direct `process.env` access outside `env.ts`

- **Step 3.2.1:** Create `eslint-rules/no-direct-env-access.mjs` — disallow `process.env.*` reads outside of `src/server/config/env.ts`, `src/instrumentation.ts`, and `next.config.ts`
- **Step 3.2.2:** Register the rule in `eslint.config.js`
- **Step 3.2.3:** Run `npm run lint` — fix all violations by routing through `getEnv()` or `getTenantConfig()`
- **Step 3.2.4:** Add the rule to CI pipeline in `.github/workflows/ci.yml`

**Tools:** `write_to_file`, `edit`, `run_command`
**Risk:** Many files may violate this rule — phase the enforcement as `warn` first, then `error` after all violations are fixed.

#### 3.3 — Remove obsolete ALIEN-only configuration files

- **Step 3.3.1:** Delete `config/runtime.json` (merged in Task 1.2)
- **Step 3.3.2:** Delete `src/lib/seoConfig.ts` (removed in Task 1.4)
- **Step 3.3.3:** Delete `src/lib/runtimeEnv.ts` (removed in Task 1.6)
- **Step 3.3.4:** Delete `src/config/featureFlags.ts` (removed in Task 1.5)
- **Step 3.3.5:** Delete `vite.config.ts` (legacy Vite)
- **Step 3.3.6:** Delete `.env.local.save`, `.env.cloudflare.production`, `.env.production.check` (Task 2.4)
- **Step 3.3.7:** Delete `.env.production.example` (merged in Task 2.1)
- **Step 3.3.8:** Audit `src/lib/seoConfig.ts` `.server.ts` variants — if the base file is deleted, the `.server.ts` variant may also be dead
- **Step 3.3.9:** Run `npm run typecheck && npm run lint && npm run build`

**Tools:** `run_command`, `grep_search`
**Risk:** Verify no dynamic imports reference deleted files before deletion.

#### 3.4 — Add configuration integrity test

- **Step 3.4.1:** Create `src/config/__tests__/config-integrity.test.ts`
- **Step 3.4.2:** Test 1: Assert `tenant.config.json` passes `tenantConfigSchema.parse()`
- **Step 3.4.3:** Test 2: Assert `tenant.config.json` has no deprecated fields (`branding.themePresetId`, `branding.customColors`, `branding.fonts`, `contact.socialLinks`)
- **Step 3.4.4:** Test 3: Assert every key in `tenant.config.json` is defined in the Zod schema (no unknown keys)
- **Step 3.4.5:** Test 4: Assert `defaults.ts` `platformDefaults` passes `tenantConfigSchema.parse()`
- **Step 3.4.6:** Test 5: Assert `getBuildTimeTenantConfig()` returns a valid partial config
- **Step 3.4.7:** Test 6: Assert no `VITE_` prefixed env vars are referenced in `src/`
- **Step 3.4.8:** Run `npm run test`

**Tools:** `write_to_file`, `run_command`
**Risk:** None — tests are additive.

### Task 3 Checklist

- [ ] `getBuildTimeTenantConfig()` validates through Zod
- [ ] All `site_settings` config reads use Zod-validated `normalize*` functions
- [ ] Zod schemas exist for `GlobalSeoConfig`, `ContentSeoConfig`, `MobileUxConfig`, `PriceListSeoConfig`
- [ ] ESLint rule `no-direct-env-access` is registered and enforced
- [ ] All `process.env` reads outside `env.ts`/`instrumentation.ts`/`next.config.ts` are eliminated
- [ ] `config/runtime.json` is deleted
- [ ] `src/lib/seoConfig.ts` is deleted
- [ ] `src/lib/runtimeEnv.ts` is deleted
- [ ] `src/config/featureFlags.ts` is deleted
- [ ] `vite.config.ts` is deleted
- [ ] `.env.local.save`, `.env.cloudflare.production`, `.env.production.check` are deleted
- [ ] `.env.production.example` is deleted
- [ ] Configuration integrity test exists and passes
- [ ] `npm run typecheck && npm run lint && npm run build` passes

---

## 6. Task 4 — Documentation

### Objective

Update all technical documentation to reflect the new consolidated configuration architecture.

### Sub-steps

#### 4.1 — Update configuration architecture documentation

- **Step 4.1.1:** Update `ai-config/docs/architecture.md` — add "Configuration Architecture" section documenting:
  - Single source of truth: `tenant.config.json` → validated by `packages/platform-config` Zod schema
  - Build-time loader: `getBuildTimeTenantConfig()` in `tenant.build.ts`
  - Server runtime loader: `getTenantConfig()` in `tenantContext.ts`
  - Client runtime: serialized props from Server Components
  - Environment variables: `env.ts` Zod schema (authoritative)
  - Platform defaults: `defaults.ts` (non-tenant-specific fallbacks)
- **Step 4.1.2:** Update `ai-config/docs/file-map.md` — remove deleted files, add new test file
- **Step 4.1.3:** Update `AGENTS.md` — update "Key Files" table with new config architecture

**Tools:** `edit`, `read_file`

#### 4.2 — Update `.env.example` with comprehensive documentation

- **Step 4.2.1:** Add section headers: `[Core]`, `[Database]`, `[Auth]`, `[Security]`, `[AI]`, `[Storage]`, `[Integrations]`, `[Observability]`
- **Step 4.2.2:** Annotate each var with `[REQUIRED]`, `[OPTIONAL]`, `[SECRET]`, `[PUBLIC]`
- **Step 4.2.3:** Add cross-reference comments pointing to the Zod schema in `env.ts`
- **Step 4.2.4:** Document the env var lifecycle: which vars are read at build-time, server-runtime, client-runtime

**Tools:** `edit`

#### 4.3 — Update `DESIGN.md` if config tokens are referenced

- **Step 4.3.1:** Check if `DESIGN.md` references `tenant.config.json` or `themePresets.ts` for theme tokens
- **Step 4.3.2:** Update any references to deprecated fields (`branding.customColors` → `theme.customColors`)

**Tools:** `read_file`, `edit`

#### 4.4 — Create configuration migration guide

- **Step 4.4.1:** Create `ai-config/docs/CONFIGURATION_MIGRATION_GUIDE.md`
- **Step 4.4.2:** Document the before/after state for each consolidation
- **Step 4.4.3:** Document how to add a new configuration value (the canonical flow)
- **Step 4.4.4:** Document how to add a new environment variable (add to `env.ts` schema → add to `.env.example` → use via `getEnv()`)
- **Step 4.4.5:** Document how to add a new tenant feature flag (add to `tenantFeatureFlagsSchema` → add to `PLAN_FEATURE_LIMITS` → use via `isFeatureEnabled()`)

**Tools:** `write_to_file`

#### 4.5 — Update `KNOWLEDGE_GRAPH_SUMMARY.md`

- **Step 4.5.1:** Run `/graphify . --update` to regenerate the knowledge graph summary
- **Step 4.5.2:** Verify the summary reflects deleted files and new test file

**Tools:** `run_command`

### Task 4 Checklist

- [ ] `ai-config/docs/architecture.md` has "Configuration Architecture" section
- [ ] `ai-config/docs/file-map.md` reflects deleted files
- [ ] `AGENTS.md` "Key Files" table is updated
- [ ] `.env.example` has comprehensive section headers and annotations
- [ ] `DESIGN.md` has no deprecated field references
- [ ] `ai-config/docs/CONFIGURATION_MIGRATION_GUIDE.md` exists
- [ ] `ai-docs/KNOWLEDGE_GRAPH_SUMMARY.md` is regenerated

---

## 7. Acceptance Criteria Checklist

### AC-1: Every configurable value is mapped to exactly one source of truth

| Config Domain | Source of Truth | Validator | Loader |
|---|---|---|---|
| Tenant identity, branding, contact, SEO | `tenant.config.json` (or DB `tenant_configs`) | `tenantConfigSchema` in `packages/platform-config` | `getTenantConfig()` |
| Platform defaults (non-tenant) | `src/config/defaults.ts` | `tenantConfigSchema` (via `platformDefaults`) | Imported directly |
| Build-time config | `tenant.config.json` via `getBuildTimeTenantConfig()` | `tenantConfigSchema.partial()` | `getBuildTimeTenantConfig()` |
| Environment variables | `process.env` → `env.ts` Zod schema | `serverEnvSchema` in `env.ts` | `getEnv()` / `validateEnv()` |
| SEO global defaults | `site_settings` table (`global_seo_defaults` key) | `globalSeoConfigSchema` (new) | `GlobalSeoConfigService` |
| Content SEO config | `site_settings` table (`content_seo_config` key) | `contentSeoConfigSchema` (new) | Direct read + `normalizeContentSeoConfig()` |
| Mobile UX config | `site_settings` table (`mobile_ux_config` key) | `mobileUxConfigSchema` (new) | Direct read + `normalizeMobileUxConfig()` |
| Price list SEO config | `site_settings` table (`price_list_seo_config` key) | `priceListSeoConfigSchema` (new) | Direct read + `normalizePriceListSeoConfig()` |
| SEO sentinel profiles | `src/config/seoSentinelProfiles.ts` | TypeScript types | Direct import |
| Navigation | `tenant.config.json.navigation` (optional) | `tenantNavigationSchema` | `buildNavigation()` |
| Feature flags (tenant) | `tenant.config.json.features` | `tenantFeatureFlagsSchema` | `isFeatureEnabled()` |
| Performance budgets | `tenant.config.json.performance` | `tenantPerformanceSchema` | `getBudgetForRoute()` |
| Security/CSP | `tenant.config.json.security` | `tenantSecuritySchema` | `buildCspSources()` |
| Search bar UI | `src/config/procedureSearchBar.ts` | TypeScript `as const` | Direct import |

- [ ] No configurable value exists in more than one of the above sources
- [ ] Every config read in `src/` traces to exactly one row in this table

### AC-2: Zero duplicate configurations remain in the codebase

- [ ] `grep_search` for `config/runtime.json` returns 0 results
- [ ] `grep_search` for `@/lib/seoConfig` returns 0 results (after migration)
- [ ] `grep_search` for `@/lib/runtimeEnv` returns 0 results
- [ ] `grep_search` for `@/config/featureFlags` returns 0 results
- [ ] `grep_search` for `VITE_` in `src/` returns 0 results
- [ ] `tenant.config.json` has no deprecated fields
- [ ] `defaults.ts` and `tenant.build.ts` share the same performance budget source
- [ ] No `PLATFORM_DEFAULTS` constant exists in `performanceBudgets.ts`
- [ ] No `FALLBACK_BUDGETS` constant exists in `tenant.build.ts`
- [ ] `seoBridge.ts` does not spread `SEO_CONFIG` hardcoded values

### AC-3: All configuration files pass strict schema validation

- [ ] `tenant.config.json` passes `tenantConfigSchema.parse()`
- [ ] `defaults.ts` `platformDefaults` passes `tenantConfigSchema.parse()`
- [ ] `getBuildTimeTenantConfig()` output passes Zod validation
- [ ] All `site_settings` configs have Zod schemas and pass validation
- [ ] `env.ts` Zod schema covers all env vars read in `src/`
- [ ] ESLint `no-direct-env-access` rule passes with zero violations
- [ ] Configuration integrity test passes (`npm run test`)

### AC-4: All legacy ALIEN-specific configuration files are completely purged

- [ ] `config/runtime.json` — deleted
- [ ] `src/lib/seoConfig.ts` — deleted
- [ ] `src/lib/runtimeEnv.ts` — deleted
- [ ] `src/config/featureFlags.ts` — deleted or merged
- [ ] `vite.config.ts` — deleted
- [ ] `.env.local.save` — deleted and gitignored
- [ ] `.env.cloudflare.production` — deleted and gitignored
- [ ] `.env.production.check` — deleted and gitignored
- [ ] `.env.production.example` — deleted (merged into `.env.example`)
- [ ] All compromised secrets rotated

---

## 8. Risk Register

| ID | Risk | Severity | Likelihood | Mitigation |
|----|------|----------|-----------|------------|
| RISK-01 | Secret exposure from `.env.local.save` / `.env.cloudflare.production` / `.env.production.check` | **Critical** | Certain | Rotate all secrets immediately; purge files; add to `.gitignore` |
| RISK-02 | Breaking 29 imports when removing `src/lib/seoConfig.ts` | High | Medium | Batch migration in groups of 5-10; typecheck after each batch |
| RISK-03 | Build failure from Zod validation of `tenant.config.json` at build-time | Medium | Medium | Fix schema mismatches before enabling validation; use `.partial()` schema |
| RISK-04 | Python orchestrator reads `config/runtime.json` | Medium | Low | Check `ALIEN.py` and `main.py` for `runtime.json` references before deletion |
| RISK-05 | SEO engine migration flags still needed | Medium | Low | Audit `shouldUseNewEngine` usage before removing `featureFlags.ts` |
| RISK-06 | Client components break when `runtimeEnv.ts` is removed | Medium | Medium | Ensure all client-accessed values are passed as serialized props from Server Components |
| RISK-07 | `normalizeTenantConfig()` removed too early — DB configs with deprecated fields break | Medium | Low | Keep `normalizeTenantConfig()` as a permanent migration bridge; only remove the source `tenant.config.json` deprecated fields |
| RISK-08 | ESLint `no-direct-env-access` rule has too many violations to fix in one pass | Low | High | Phase as `warn` first, then `error` after all violations resolved |
| RISK-09 | `seoBridge.ts` refactor breaks SEO metadata generation | Medium | Low | Write integration test for `getTenantSeoConfig()` before refactoring; verify OG tags, canonical URLs, JSON-LD output |
| RISK-10 | Performance budget values change after consolidation (different fallbacks) | Low | Medium | Use the stricter (lower LCP, lower INP) values when merging; run Lighthouse before/after comparison |

---

## 9. Estimated Timeline

| Phase | Duration | Tasks |
|-------|----------|-------|
| Phase 1 — Secret purge & security | 0.5 day | Task 2.4 (purge env files, rotate secrets) |
| Phase 2 — Redundancy elimination | 2-3 days | Task 1.1–1.6 (remove duplicates, merge configs) |
| Phase 3 — Env & loader optimization | 1-2 days | Task 2.1–2.3 (prune env vars, consolidate loaders) |
| Phase 4 — Validation & cleanup | 1-2 days | Task 3.1–3.4 (Zod enforcement, ESLint rule, tests, file purge) |
| Phase 5 — Documentation | 0.5-1 day | Task 4.1–4.5 (update all docs) |
| Phase 6 — Final validation | 0.5 day | `npm run typecheck && npm run lint && npm run build && npm run test` |
| **Total** | **5.5–9 days** | |

---

## 10. 21-Mesh Task Summary

**Phase Status:** Analyze (planning complete, implementation pending)
**Systems Engaged:** 2, 3, 5, 8, 10, 19
**Optimizations Made:** N/A (planning phase — no code changes yet)
**Compliance Check:** System 8 — identified critical secret exposure in `.env.local.save`, `.env.cloudflare.production`, `.env.production.check`; rotation required before any implementation begins

**Skills Selected (Subsystem 2):**
- `dead-code-removal` (confidence: 0.2948)
- `tenant-config-management` (confidence: 0.2895)
- `tenant-deployment-pipeline` (confidence: 0.2886)
- `alien_engineering` (confidence: 0.2395)
- `deployment_release_intelligence` (confidence: 0.2386)
- `code_analysis` (confidence: 0.1895)
- `terminal_execution` (confidence: 0.1886)
- `testing` (confidence: 0.1886)

**Agents Assigned (Subsystem 3):**
- `DeadCodeCleaner` → `dead-code-removal_2111d7dd` — skills: [`dead-code-removal`]
- `TenantArchitectAgent` → `tenant-config-management_326566d2` — skills: [`tenant-config-management`]
- `TenantOnboardingAgent` → `tenant-deployment-pipeline_5f53badb` — skills: [`tenant-deployment-pipeline`]
- `ALIEN` → `alien_engineering_571eb068` — skills: [`alien_engineering`]
- `ALIEN` → `deployment_release_intelligence_542ac1ab` — skills: [`deployment_release_intelligence`]
- `ALIEN` → `code_analysis_6672a783` — skills: [`code_analysis`]
- `ALIEN` → `terminal_execution_ef8e1056` — skills: [`terminal_execution`]
- `ALIEN` → `testing_1a2b6b81` — skills: [`testing`]

**Validation:** Not required — planning document only, no code changes
**Delegation:** Inline — all research and analysis performed directly via tool calls (grep_search, read_file, find_by_name across 30+ configuration files)
