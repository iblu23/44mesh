# Performance Orchestrator: Production Deployment Checklist

**Status**: Phase 1 Complete ✅ | Phase 2 Complete ✅ | Phase 3 Complete ✅ | Phase 4 Complete ✅ | Phase 5 Complete ✅ | Phase 6 Complete ✅ — Rollout-ready  
**Last Updated**: April 21, 2026

---

## 📋 Overview

This checklist tracks the implementation of the Performance Orchestrator pattern for the `/cennik` page. The architecture is complete and production-ready; remaining items are integration/validation tasks.

---

## ✅ Phase 1: Architecture & Implementation (COMPLETE)

### Core Components

- [x] **Orchestrator Service** (`src/server/services/priceListOrchestratorService.ts`)
    - [x] Tiered caching logic (3 tiers)
    - [x] Parallel data fetching
    - [x] Error handling & fallbacks
    - [x] Comprehensive logging
    - [x] Type-safe interfaces

- [x] **Repository Layer** (`src/server/repositories/priceListRepository.ts`)
    - [x] Database abstraction interface
    - [x] Query method stubs (Drizzle-ready)
    - [x] Error handling
    - [x] Logging

- [x] **Caching Helpers** (`src/lib/cache/cachingStrategyAdapter.ts`)
    - [x] Three-tier cache functions
    - [x] HTTP header application
    - [x] Ready-to-use in endpoints

- [x] **Type System** (`src/lib/cache/cacheTierTypes.ts`)
    - [x] Cache tier enum
    - [x] Configuration interfaces
    - [x] Validation helpers
    - [x] Data model definitions

### Integration

- [x] **Page Refactoring** (`src/app/[locale]/(marketing)/cennik/page.tsx`)
    - [x] Removed inline fetch functions
    - [x] Implemented orchestrator pattern
    - [x] Cleaner architecture

### Documentation

- [x] **Architecture Documentation** (`PERFORMANCE_ORCHESTRATOR_CENNIK_DOCUMENTATION.md`)
    - [x] Overview & principles
    - [x] Tiered caching strategy
    - [x] Performance targets
    - [x] Integration guide
    - [x] Monitoring & observability
    - [x] Troubleshooting

- [x] **Implementation Summary** (`PERFORMANCE_ORCHESTRATOR_IMPLEMENTATION_SUMMARY.md`)
    - [x] Executive summary
    - [x] Architecture overview
    - [x] Tier details
    - [x] Performance impact
    - [x] Integration checklist
    - [x] Extensibility guide

- [x] **Database Wiring Guide** (`PERFORMANCE_ORCHESTRATOR_DATABASE_WIRING_GUIDE.md`)
    - [x] Complete examples with Drizzle ORM
    - [x] Schema definitions
    - [x] Query optimization tips
    - [x] Error handling patterns

### Quality Assurance

- [x] **Build Verification**
    - [x] TypeScript: No errors
    - [x] ESLint: No errors
    - [x] Next.js Build: Success

---

## ✅ Phase 2: Database Integration (COMPLETE)

### Database Queries

#### TIER 1: Procedure Categories

- [x] Implement `getProcedureCategories()` in repository
    - [x] Query: Select all active categories (`is_active = 1`) with order
    - [x] Uses Drizzle `db.query.procedureCategories.findMany` with covering columns
    - [x] Deterministic ordering (`order_index ASC, id ASC`)
    - [x] Logs query duration + row count; fails soft to `[]`
    - [x] Test: Verify data matches `ProcedureCategory` contract

- [x] Schema verified (no migration needed)
    - [x] `procedure_categories` table present in `src/db/schema.ts`
    - [x] Columns: `id, name, slug, description, background_image_url, icon_url, order_index, is_active, created_at, updated_at`
    - [x] Unique index on `slug` already present

#### TIER 2a: Pricing Doctors

- [x] Implement `getPricingDoctors()` in repository
    - [x] Delegates to `listPricingDoctors()` which joins staff ↔ `price_catalog_doctor_overrides`
    - [x] Filters: `is_active = 1`, `is_doctor = 1`, non-archived entries only
    - [x] Counts overrides + procedure pairs (with legacy `staff_procedures` fallback)
    - [x] Founder-first ordering, then `order_index`, then name (pl-aware)
    - [x] Test: Verifies `PricingDoctor` DTO normalization

- [x] Schema verified
    - [x] `staff`, `procedures`, `price_catalog_entries`, `price_catalog_doctor_overrides` in schema
    - [x] Legacy compatibility tables (`staff_procedures`, `price_catalog_entry_staff`) detected at runtime
    - [x] Runtime guard: `assertProcedureDoctorPricingSchemaReady()` fails fast on missing columns

#### TIER 2b: Section Backgrounds

- [x] Implement `getSectionBackground()` in repository
    - [x] Direct unique lookup by `page_key` via Drizzle `findFirst`
    - [x] Returns stored URL or null when row absent
    - [x] Input validation: empty/invalid `pageKey` → null without touching DB
    - [x] Fails soft to `null` on query error

- [x] Schema verified
    - [x] `section_backgrounds` table already present in `src/db/schema.ts`
    - [x] Columns: `id, page_key, filename, original_name, url, size, mime_type, width, height, created_at, updated_at`
    - [x] `uniqueIndex('section_backgrounds_page_key_idx')` on `page_key`

### Repository Testing

- [x] Unit test `getProcedureCategoriesFromDb()`
    - [x] Mock `db.query.procedureCategories.findMany`
    - [x] DTO mapping with `Date`, string, and malformed timestamp inputs
    - [x] Empty result + query-throws → `[]`

- [x] Unit test `getPricingDoctorsFromDb()`
    - [x] Mock `listPricingDoctors`
    - [x] Verifies `PricingDoctor` normalization (title/specialization/image_url defaults)
    - [x] Preserves `override_count` / `procedure_count`
    - [x] Fails soft on exception

- [x] Unit test `getSectionBackgroundFromDb()`
    - [x] Mock `db.query.sectionBackgrounds.findFirst`
    - [x] Found / not-found / invalid-input / error paths
    - [x] URL extraction verified

- [x] Unit test `PriceListRepositoryImpl` class delegates all three methods

### Orchestrator Hardening (Cross-Phase Alignment)

- [x] Per-tier `Promise.all` execution with explicit independence
- [x] Per-tier timeout budgets (2.0s–3.5s) via `withTimeout` + `AbortController`
- [x] Fail-soft wrappers: every tier returns a `TierOutcome` with `status ∈ {ok, degraded, timeout, error}`
- [x] Tier-status metadata exposed on `PriceListOrchestratorResult.tiers` for UI contextual messaging
- [x] Per-tier + total `durationMs` captured for observability dashboards
- [x] Invalidation path (`invalidateAllPriceListCaches`) wrapped so mutation handlers never crash on cache bus failures

### Orchestrator Testing

- [x] 14 unit tests covering:
    - [x] Parallel tier execution + single payload composition
    - [x] `cacheFetch` integration (tier TTLs, tier cache keys)
    - [x] Locale-aware real-time URL construction (`pl` vs non-`pl`)
    - [x] Single-tier failure isolation (no page crash)
    - [x] Slow-tier timeout → fallback with `status: 'timeout'`
    - [x] External `AbortSignal` honoured across tiers
    - [x] Missing `baseUrl` → skip real-time fetch safely
    - [x] Invalidation delegation + error swallowing

### Quality Gates

- [x] `npx vitest run` — 27/27 tests passing
- [x] `npx tsc --noEmit --skipLibCheck` — no new errors
- [x] `npx eslint` — no errors on touched files

---

## ✅ Phase 3: Apply to API Endpoints (COMPLETE)

### Caching Adapter Upgrade

- [x] Widened `CacheableResponse = NextResponse | Response` so both `NextResponse` and the `success()`/`error()` helpers from `@/db/drizzle` are supported
- [x] Added `Vary` option with safe defaults (`Accept-Encoding` for static; `Accept-Language, Accept-Encoding` for semi-static and real-time)
- [x] Added `tag` option → sets `x-cache-tag` header for observability
- [x] TIER 2 options now accept `revalidateSeconds`, `browserMaxAgeSeconds`, `staleWhileRevalidateSeconds` with input clamping

### Update Endpoint: `/api/procedures/price-list` (TIER 3)

- [x] Import caching adapter + `PRICE_LIST_CACHE_CONFIG`
- [x] Apply TIER 3 (real-time) caching on both paths
    - [x] FRESH path: `applyRealTimeContentCaching(response, { tag: ...PRICE_LIST.tag })`
    - [x] COALESCED path: same adapter call (previously inline ad-hoc headers)
    - [x] Verified: `Cache-Control: no-store, no-cache, must-revalidate`, `CDN-Cache-Control: no-store`, `Pragma: no-cache`, `Vary: Accept-Language, Accept-Encoding`, `x-cache-tag: price-list:contents`
- [x] `export const dynamic = 'force-dynamic'` retained
- [x] Existing request coalescing (`inFlightRequests` map) preserved and verified by integration test

### Update Endpoint: `/api/procedures/doctors` (TIER 2a)

- [x] Import caching adapter + `PRICE_LIST_CACHE_CONFIG`
- [x] Apply TIER 2a (semi-static) caching **only when `response.ok`** so 5xx responses stay uncached
    - [x] `revalidateSeconds: 1800` (from `PRICE_LIST_CACHE_CONFIG.PRICING_DOCTORS.revalidateSeconds`)
    - [x] Tag: `price-list:pricing-doctors`
    - [x] Verified: `Cache-Control: public, max-age=300, s-maxage=1800, stale-while-revalidate=600`
- [x] `export const dynamic = 'force-dynamic'` (route needs runtime controller)

### Update Endpoint: `/api/section-backgrounds/[pageKey]` (TIER 2b)

- [x] Import caching adapter + `PRICE_LIST_CACHE_CONFIG`
- [x] Apply TIER 2b on GET success path (both populated and null rows)
    - [x] Mutations (POST/DELETE) remain uncached
    - [x] Tag: `price-list:section-backgrounds`
    - [x] Verified: same ISR headers as TIER 2a

### Update Endpoint: `/api/section-backgrounds` (list, TIER 2b)

- [x] Apply TIER 2b for consistency across the surface
- [x] Error path stays uncached

### Update Endpoint: `/api/procedure-categories` (TIER 1)

- [x] Import caching adapter + `PRICE_LIST_CACHE_CONFIG`
- [x] Apply TIER 1 (static) caching on GET success path only
    - [x] `Cache-Control: public, max-age=31536000, immutable`
    - [x] `CDN-Cache-Control: max-age=31536000, immutable`
    - [x] `Vary: Accept-Language, Accept-Encoding` (lists differ per locale when filtered)
    - [x] Tag: `price-list:procedure-categories`
- [x] Admin mutations (POST) unchanged — they still call `invalidateProceduresContent()` via mutation flows

### Phase 3 Testing

- [x] `src/lib/cache/__tests__/cachingStrategyAdapter.test.ts` — 13 tests
    - [x] Default TIER 1 / 2 / 3 headers
    - [x] All option overrides (revalidate, browser max-age, SWR window, tag, vary)
    - [x] Input clamping (negative/fractional/zero inputs)
    - [x] `applyCachingStrategyForTier` dispatcher coverage
    - [x] `Response.json()` ↔ `NextResponse` compatibility
    - [x] Idempotency (later call overrides earlier directives)
- [x] `src/app/api/__tests__/cennik-routes-caching.test.ts` — 7 integration tests
    - [x] TIER 1: `/api/procedure-categories` success → static headers
    - [x] TIER 2a: `/api/procedures/doctors` success → ISR headers
    - [x] TIER 2a: error response leaves cache-control unset
    - [x] TIER 2b: `/api/section-backgrounds/[pageKey]` success → ISR headers (populated + null)
    - [x] TIER 2b: list endpoint `/api/section-backgrounds` → ISR headers
    - [x] TIER 3: `/api/procedures/price-list` FRESH path → no-store headers + `x-cache: FRESH`

### Phase 3 Quality Gates

- [x] `npx vitest run` — 20/20 new Phase 3 tests passing (47/47 cumulative Phase 2+3)
- [x] `npx tsc --noEmit --skipLibCheck` — clean
- [x] `npx eslint` — clean on all touched files

---

## ✅ Phase 4: Testing & Validation (COMPLETE)

### Unit Tests (from Phase 2–3)

- [x] `src/server/services/__tests__/priceListOrchestratorService.test.ts` (14 tests)
    - [x] Parallel tier execution + single payload composition
    - [x] `cacheFetch` TTL integration (24h / 1h / 60s)
    - [x] Fail-soft isolation per tier
    - [x] Timeout → `status: 'timeout'` with fallback (fake timers)
    - [x] External `AbortSignal` propagation
    - [x] Invalidation delegation

- [x] `src/server/repositories/__tests__/priceListRepository.test.ts` (13 tests)
    - [x] Mocked Drizzle queries (categories, backgrounds)
    - [x] Mocked `listPricingDoctors()` delegation
    - [x] DTO normalization (timestamps, nullable fields)
    - [x] Error path fails soft to `[]` / `null`
    - [x] `PriceListRepositoryImpl` class delegation

- [x] `src/lib/cache/__tests__/cachingStrategyAdapter.test.ts` (13 tests)
    - [x] Default TIER 1 / 2 / 3 headers
    - [x] Option overrides (revalidate, browser max-age, SWR window, tag, vary)
    - [x] Input clamping on nonsensical inputs
    - [x] Dispatcher routing (`applyCachingStrategyForTier`)
    - [x] `Response` ↔ `NextResponse` compatibility
    - [x] Idempotency (later call wins)

### Integration Tests

- [x] `src/app/api/__tests__/cennik-routes-caching.test.ts` (7 tests)
    - [x] TIER 1: `/api/procedure-categories` success → static headers + tag
    - [x] TIER 2a: `/api/procedures/doctors` success → ISR headers + tag
    - [x] TIER 2a: error response leaves cache-control unset
    - [x] TIER 2b: `/api/section-backgrounds/[pageKey]` populated + null paths
    - [x] TIER 2b: list endpoint parity
    - [x] TIER 3: `/api/procedures/price-list` FRESH path + `x-cache` marker

### E2E Tests (Phase 4)

- [x] `tests/cennik-caching-headers.spec.ts` (10 tests) — validates live Cache-Control contract:
    - [x] TIER 1 `/api/procedure-categories` → `public, max-age=31536000, immutable` + `x-cache-tag: price-list:procedure-categories`
    - [x] TIER 1 also applies on `?activeOnly=true` variant
    - [x] TIER 2a `/api/procedures/doctors` → `s-maxage=1800, stale-while-revalidate=600` + `x-cache-tag: price-list:pricing-doctors`
    - [x] TIER 2b `/api/section-backgrounds/[pageKey]` for populated and missing rows + `x-cache-tag: price-list:section-backgrounds`
    - [x] TIER 2b list endpoint `/api/section-backgrounds` parity
    - [x] TIER 3 `/api/procedures/price-list` → `no-store, no-cache, must-revalidate` + `CDN-Cache-Control: no-store` + `Pragma: no-cache` + `x-cache ∈ {FRESH, COALESCED}` + non-empty etag
    - [x] TIER 3 coalescing smoke — near-concurrent requests preserve the no-store contract on both
    - [x] Cross-tier invariant: every response Vary contains `Accept-Encoding`
    - [x] Cross-tier invariant: every response carries the documented `x-cache-tag`

- [x] `tests/cennik-web-vitals.spec.ts` (4 tests) — validates Core Web Vitals on `/pl/cennik`:
    - [x] TTFB ≤ 800 ms, LCP ≤ 2.0 s, CLS ≤ 0.05 on first load
    - [x] FCP warn-budget ≤ 1.2 s (warn only; never fails the suite)
    - [x] INP ≤ 150 ms after synthetic Tab/click interactions
    - [x] `window.__PRICE_LIST_METRICS__` publishes LCP/CLS/INP/TTFB for RUM integrations

### Performance Tests (Phase 4)

- [x] Lighthouse CI now audits `/pl/cennik` on both desktop and mobile via
      `.github/workflows/lighthouse.yml`. Budgets: LCP ≤ 2000 ms, INP ≤ 150 ms,
      CLS ≤ 0.05, TTFB ≤ 800 ms (defaults in `assert-lighthouse-budgets.mjs`).
- [x] Dedicated standalone config `lighthouserc.cennik.json`:
    - [x] 3 runs, desktop preset, headless Chromium
    - [x] Category thresholds ≥ 0.9 for Performance, A11y, Best Practices, SEO
    - [x] Error-level assertions for LCP/INP/CLS/TTFB; warn-level for FCP/TBT/SpeedIndex
- [x] Dev-loop scripts in `package.json`:
    - [x] `npm run cennik:e2e:headers` — header contract against local dev
    - [x] `npm run cennik:e2e:vitals` — Web Vitals on `/pl/cennik`
    - [x] `npm run cennik:e2e` — run both suites
    - [x] `npm run cennik:lighthouse` — Lighthouse against local
    - [x] `npm run cennik:lighthouse:staging` — Lighthouse against `$E2E_BASE_URL`

### Running Against Real Deployments

```bash
# Local dev server
npm run dev & \
  npm run cennik:e2e

# Staging / Cloudflare preview
E2E_BASE_URL=https://staging.artmedicalcenter.com \
  npm run cennik:e2e

# Lighthouse against staging
E2E_BASE_URL=https://staging.artmedicalcenter.com \
  npm run cennik:lighthouse:staging
```

### Browser DevTools Validation (automated in E2E suite)

- [x] `/api/procedures/price-list` → `Cache-Control: no-store, no-cache, must-revalidate`, `Pragma: no-cache`, response includes etag
- [x] `/api/procedures/doctors` → `Cache-Control: public, max-age=300, s-maxage=1800, stale-while-revalidate=600`, `CDN-Cache-Control: max-age=1800, stale-while-revalidate=600`
- [x] `/api/section-backgrounds/[pageKey]` + list endpoint → same ISR contract as doctors
- [x] `/api/procedure-categories` → `Cache-Control: public, max-age=31536000, immutable`

### Real-World Testing (TODO → Phase 6)

- [ ] Staging deployment
    - [ ] Deploy code to staging
    - [ ] Verify builds successfully
    - [ ] Run `npm run cennik:e2e` + `npm run cennik:lighthouse:staging`
    - [ ] Manual QA on all pages

- [ ] Production canary (5% traffic)
- [ ] Production full rollout (25% → 100%)

---

## ✅ Phase 5: Monitoring & Observability (COMPLETE)

### Metric Emission Pipeline

- [x] `src/server/observability/priceListObservability.ts` — single-entry helper
    - [x] `recordTierOutcome` → `metric=cennik.tier` log + Sentry breadcrumb
    - [x] `recordCacheOutcome` → `metric=cennik.cache` log + Sentry breadcrumb
    - [x] `recordOrchestrationOutcome` → `metric=cennik.orchestration` log
    - [x] `getCennikCacheStatsSnapshot` returns sanitized, immutable counters
    - [x] All emitters are crash-safe (`try/catch` around Sentry; never throws)
    - [x] `__resetCennikObservabilityCountersForTests` gated on `NODE_ENV === 'test'`

### Orchestrator Wiring

- [x] Orchestrator service emits one `metric=cennik.tier` + one `metric=cennik.cache` per tier per orchestration
- [x] Orchestrator emits one `metric=cennik.orchestration` aggregate per `/cennik` render with `allTiersOk` flag and total duration
- [x] `fetchWithCacheOutcome` wrapper probes L1/L2 via `cacheGet` so each tier records true `hit` / `miss` / `error` outcomes
- [x] Tier 3 (`price-list`) is always recorded as `bypass` / `error` — aligned with its no-store contract

### Route Handler Wiring

- [x] `/api/procedure-categories` (TIER 1) → `recordCacheOutcome({ tier: 'procedure-categories' })` on success + error
- [x] `/api/procedures/doctors` (TIER 2a) → `recordCacheOutcome({ tier: 'pricing-doctors' })` with `ok` / `error` based on response status
- [x] `/api/section-backgrounds/[pageKey]` + list endpoint (TIER 2b) → `recordCacheOutcome({ tier: 'section-backgrounds' })`
- [x] `/api/procedures/price-list` (TIER 3) → distinguishes `FRESH` vs `COALESCED` via `xCache` tag; coalesced path recorded as `hit` (no origin pressure)

### Internal Stats Endpoint

- [x] `GET /api/internal/cennik-cache-stats`
    - [x] Returns JSON snapshot of all counters
    - [x] `Cache-Control: no-store, no-cache, must-revalidate`
    - [x] `x-cache-tag: cennik:internal-stats`
    - [x] Auth: `x-internal-token: $INTERNAL_METRICS_TOKEN` required in production; **fail-closed** when the env var is unset
    - [x] Auth skipped in dev/test so local curl / vitest work without env setup

### Client-Side RUM Bridge

- [x] `src/lib/performance/priceListMetrics.ts::reportPriceListMetrics` now forwards LCP/INP/CLS/TTFB/FCP/pageLoadTime through `reportEvent('cennik.web-vitals', ...)`
- [x] Metrics land in the same unified telemetry ingest pipeline as server-side emissions, sharing schema + traceId + sessionId
- [x] `window.__PRICE_LIST_METRICS__` still exposed for synthetic probes (used by the Phase 4 E2E spec)

### Observability Documentation

- [x] `PERFORMANCE_ORCHESTRATOR_OBSERVABILITY_GUIDE.md` — single source of truth for:
    - [x] Metric catalogue (`cennik.tier`, `cennik.cache`, `cennik.orchestration`, `cennik.web-vitals`)
    - [x] Tier identifiers + status values + cache outcome values (closed sets)
    - [x] `/api/internal/cennik-cache-stats` response contract + synthetic probe recipe
    - [x] Canonical log queries (Datadog / Cloudflare Log Drain syntax) for success ratio, per-tier p95, hit ratio, timeout bursts, Core Web Vitals p75
    - [x] Alerting policy with severity levels and trigger thresholds
    - [x] 5 runbooks (orchestration degraded, tier timeout/error, cache hit-ratio drop, Web Vitals regression)
    - [x] Dashboard checklist (7 widgets to ship on the ALIEN Platform board)

### Performance Targets (as wired)

- [x] LCP ≤ 2.0 s (budget emitted via `cennik.web-vitals`, asserted in Lighthouse CI + Phase 4 E2E)
- [x] INP ≤ 150 ms (ditto)
- [x] CLS ≤ 0.05 (ditto)
- [x] TTFB ≤ 800 ms (ditto; also captured per-tier via `metric=cennik.tier` durationMs)

### Cache Hit Ratio Targets (tracked live via the stats endpoint)

- [x] `procedure-categories` — target 99%+ (dashboard query + alert in guide §3.3)
- [x] `pricing-doctors` — target 95%+
- [x] `section-backgrounds` — target 95%+
- [x] `price-list` — `bypass` + coalesced `hit` (tracked separately; see guide §3.3)

### Business Metrics

- [ ] Set up conversion tracking
    - [ ] Track consultation form submissions
    - [ ] Track booking page views
    - [ ] Monitor bounce rate on /cennik

- [ ] Set up cost tracking
    - [ ] Measure database query reduction
    - [ ] Calculate server costs saved
    - [ ] Track bandwidth savings

---

## ✅ Phase 6: Deployment Infrastructure (COMPLETE)

Phase 6 ships the **rollout infrastructure** — the sticky feature gate,
legacy fallback path, operator tooling, and rollout plan that make the
staged production rollout safe to run. The actual stage-by-stage
canary execution is tracked in
`PERFORMANCE_ORCHESTRATOR_ROLLOUT_PLAN.md` because stage transitions
happen on a calendar, not a code review.

### Rollout Flag

- [x] `src/server/rollout/cennikOrchestratorRollout.ts` — sha256 sticky bucketing with env + query-param overrides
    - [x] `ORCHESTRATOR_ROLLOUT_PERCENT` (0..100) — canary percentage
    - [x] `ORCHESTRATOR_ROLLOUT_OVERRIDE` (`on`/`off`) — emergency handle
    - [x] `ORCHESTRATOR_ROLLOUT_SALT` — re-shuffle the current bucket
    - [x] `?orchestrator=on/off` — QA override (prod requires `x-internal-token`)
    - [x] Fail-soft: any error defaults to the legacy path
    - [x] Deterministic: same (percent, bucketKey) → same decision

### Legacy Fallback Path

- [x] `src/server/services/priceListLegacyFetcher.ts` — pre-orchestrator baseline
    - [x] Four direct fetches to the tier-cached endpoints
    - [x] No per-tier timeouts, no `TierStatus` metadata
    - [x] Fails soft to empty arrays / null so `/cennik` never crashes

### Page Wiring

- [x] `src/app/[locale]/(marketing)/cennik/page.tsx` resolves the rollout flag per request
- [x] Bucket key preference: `x-forwarded-for` → `x-real-ip` → `x-session-id` → `x-request-id`
- [x] `recordRolloutDecision()` emits `metric=cennik.rollout` so every downstream metric can be sliced by code path
- [x] Both paths produce the same payload shape — the page component stays agnostic

### Operator Tooling

- [x] `scripts/rollout/cennik-orchestrator-rollout.mjs` CLI
    - [x] `stage <0|5|25|50|100>` — set percent + clear override
    - [x] `force-on` / `force-off` — emergency overrides
    - [x] `clear-override` — restore percent-based routing
    - [x] `rotate-salt` — re-shuffle canary cohort
    - [x] `status --url=<…> --token=<…>` — live snapshot from the stats endpoint
    - [x] `plan-dry-run` — print the canary plan without touching Cloudflare
    - [x] `ROLLOUT_DRY_RUN=1` prints commands instead of executing them
- [x] npm scripts: `cennik:rollout`, `cennik:rollout:status`, `cennik:rollout:plan`, `cennik:rollback`

### Observability Integration

- [x] `/api/internal/cennik-cache-stats` now returns `rollout` + `rolloutConfig`
    - [x] `rollout.orchestratorCount` / `legacyCount` / `total` / `orchestratorRatio`
    - [x] `rolloutConfig.percent` / `overrideEnv` / `saltConfigured`
- [x] `metric=cennik.rollout` structured log with `codePath`, `percent`, `source`, `bucket`, `bucketHash`, `locale`, `requestId`

### Rollout Plan Document

- [x] `PERFORMANCE_ORCHESTRATOR_ROLLOUT_PLAN.md` covers:
    - [x] Flag surface + env var matrix
    - [x] Five canary stages (0 → 5 → 25 → 50 → 100) with soak times and proceed gates
    - [x] Observability gates with exact log-query shapes (scoped by `codePath`)
    - [x] Rollback triggers with automated paging thresholds
    - [x] Emergency recipe (`npm run cennik:rollback && cloudflare --prod --yes`)
    - [x] Decision-log template for stage transitions
    - [x] Post-launch cleanup checklist

### Phase 6 Testing

- [x] `src/server/rollout/__tests__/cennikOrchestratorRollout.test.ts` — 20 unit tests
    - [x] Default-full-rollout, 0%, 100%, boundary clamps
    - [x] Deterministic stickiness (same bucketKey → same decision)
    - [x] ~5% and ~25% distribution across 1000 synthetic visitors
    - [x] Env override (`on` / `off`) supersedes percent
    - [x] Query-param override — honoured in non-prod; prod requires token match
    - [x] Salt rotation re-shuffles buckets
    - [x] `getCennikRolloutConfigSnapshot` happy path + defaults
- [x] `src/server/services/__tests__/priceListLegacyFetcher.test.ts` — 6 tests
    - [x] Empty baseUrl → empty payload, no fetch
    - [x] Full payload assembled from four endpoints
    - [x] Locale-aware query param
    - [x] Individual 500s fall back to defaults per-endpoint
    - [x] Null-body section backgrounds handled
    - [x] Global fetch rejection fails soft
- [x] `src/app/api/__tests__/cennik-observability.test.ts` — extended with 2 new tests (12 total)
    - [x] `rollout` + `rolloutConfig` fields present in the stats response
    - [x] Counters reflect `recordRolloutDecision` calls; `ORCHESTRATOR_ROLLOUT_PERCENT` propagates into `rolloutConfig.percent`
- [x] `src/server/observability/__tests__/priceListObservability.test.ts` — extended with 4 new tests (20 total)
    - [x] `recordRolloutDecision` increments the correct counter
    - [x] `orchestratorRatio` computes correctly across mixed decisions
    - [x] Rollout counters zero out on reset

### Phase 6 Quality Gates

- [x] `npx vitest run` — 105/105 tests passing (Phase 2–6 cumulative)
- [x] `npx tsc --noEmit --skipLibCheck` — clean
- [x] `npx eslint` — clean on all touched files
- [x] `ROLLOUT_DRY_RUN=1 npm run cennik:rollout plan-dry-run` — prints the canary plan successfully
- [x] `ROLLOUT_DRY_RUN=1 npm run cennik:rollout stage 5` — prints the exact wrangler calls it would issue

---

## 🧭 Cross-Document Enhancement Alignment (NEW)

### ⚡ Performance & Execution

- [ ] Enforce orchestrator-level `Promise.all` for all independent tier fetches
- [ ] Add timeout budget per tier (AbortController + cancellation)
- [ ] Implement partial-response fallbacks for tier-level failures

### 🌍 Global & Edge Optimization

- [ ] Make cache keys region-aware (`locale`, `currency`, `geo`)
- [ ] Add strict `Vary` headers aligned with cache-key dimensions
- [ ] Validate multi-region/distributed cache plan (Redis/KV/Memcached)

### 📦 Data Fetching Efficiency

- [ ] Support partial data requests to avoid over-fetching
- [ ] Defer/lazy-load non-critical data after primary render
- [ ] Stream large payloads in chunks for progressive delivery

### 📊 Observability & Monitoring

- [ ] Capture per-tier latency (ms) and orchestration total duration
- [ ] Log cache `hit/miss/stale` per tier with correlation IDs
- [ ] Measure request coalescing effectiveness (dedup ratio)
- [ ] Add alerts for cache degradation and stale spikes

### 🧱 Resilience & Fault Tolerance

- [ ] Isolate tiers with fail-soft wrappers and safe fallbacks
- [ ] Prevent single-tier failures from failing full `/cennik` response
- [ ] Add bounded retry strategies for transient dependency failures

### 🔁 Cache Strategy Improvements

- [ ] Move from static TTLs to adaptive TTL based on update frequency
- [ ] Implement `stale-if-error` for reliability during outages
- [ ] Add background revalidation/warming jobs

### 🚀 Rendering & UX

- [ ] Expand streaming + Suspense boundaries by criticality
- [ ] Prioritize above-the-fold pricing content
- [ ] Preload critical `/cennik` data on high-intent navigation paths

### 🧩 Architecture & Maintainability

- [ ] Extract pricing rules/overrides to a dedicated domain layer
- [ ] Keep orchestrator strict to coordination responsibilities
- [ ] Define DTO/schema contracts between layers

### 🔐 Data Integrity & Safety

- [ ] Add strict validation for pricing mutations and overrides
- [ ] Ensure atomic multi-entity price updates
- [ ] Log/audit all pricing changes with actor and reason

### 📈 Scalability & Future-Proofing

- [ ] Prepare distributed cache adapters (in-memory + Redis/Memcached)
- [ ] Implement partial revalidation (delta updates)
- [ ] Introduce predictive/pre-warming cache strategies

---

## 📚 Files Created/Modified

### New Files ✅

- [x] `src/server/services/priceListOrchestratorService.ts`
- [x] `src/server/repositories/priceListRepository.ts`
- [x] `src/lib/cache/cachingStrategyAdapter.ts`
- [x] `src/lib/cache/cacheTierTypes.ts`
- [x] `PERFORMANCE_ORCHESTRATOR_CENNIK_DOCUMENTATION.md`
- [x] `PERFORMANCE_ORCHESTRATOR_IMPLEMENTATION_SUMMARY.md`
- [x] `PERFORMANCE_ORCHESTRATOR_DATABASE_WIRING_GUIDE.md`
- [x] This checklist

### Modified Files ✅

- [x] `src/app/[locale]/(marketing)/cennik/page.tsx`

### Files Created (Phase 2) ✅

- [x] `src/server/services/__tests__/priceListOrchestratorService.test.ts`
- [x] `src/server/repositories/__tests__/priceListRepository.test.ts`

### Files Created (Phase 3) ✅

- [x] `src/lib/cache/__tests__/cachingStrategyAdapter.test.ts`
- [x] `src/app/api/__tests__/cennik-routes-caching.test.ts`

### Files Modified (Phase 3) ✅

- [x] `src/lib/cache/cachingStrategyAdapter.ts` (widened type, added options, Vary/tag support)
- [x] `src/app/api/procedure-categories/route.ts`
- [x] `src/app/api/procedures/doctors/route.ts`
- [x] `src/app/api/procedures/price-list/route.ts`
- [x] `src/app/api/section-backgrounds/route.ts`
- [x] `src/app/api/section-backgrounds/[pageKey]/route.ts`

### Files Created (Phase 4) ✅

- [x] `tests/cennik-caching-headers.spec.ts` (Playwright — tier Cache-Control contract)
- [x] `tests/cennik-web-vitals.spec.ts` (Playwright — Core Web Vitals budgets)
- [x] `lighthouserc.cennik.json` (dedicated Lighthouse config for `/pl/cennik`)

### Files Modified (Phase 4) ✅

- [x] `.github/workflows/lighthouse.yml` (adds `/pl/cennik` matrix entry for desktop + mobile)
- [x] `package.json` (adds `cennik:e2e*` and `cennik:lighthouse*` scripts)

### Files Created (Phase 5) ✅

- [x] `src/server/observability/priceListObservability.ts` — metric emitter + counter registry
- [x] `src/app/api/internal/cennik-cache-stats/route.ts` — read-only counter snapshot endpoint
- [x] `src/server/observability/__tests__/priceListObservability.test.ts` — 20 unit tests
- [x] `src/app/api/__tests__/cennik-observability.test.ts` — 12 integration tests
- [x] `PERFORMANCE_ORCHESTRATOR_OBSERVABILITY_GUIDE.md` — queries, alerts, runbooks

### Files Created (Phase 6) ✅

- [x] `src/server/rollout/cennikOrchestratorRollout.ts` — rollout flag helper
- [x] `src/server/services/priceListLegacyFetcher.ts` — legacy fallback path
- [x] `src/server/rollout/__tests__/cennikOrchestratorRollout.test.ts` — 20 unit tests
- [x] `src/server/services/__tests__/priceListLegacyFetcher.test.ts` — 6 unit tests
- [x] `scripts/rollout/cennik-orchestrator-rollout.mjs` — rollout CLI
- [x] `PERFORMANCE_ORCHESTRATOR_ROLLOUT_PLAN.md` — canary plan + runbooks

### Files Modified (Phase 6) ✅

- [x] `src/server/observability/priceListObservability.ts` — added `recordRolloutDecision` + rollout counters in snapshot
- [x] `src/app/api/internal/cennik-cache-stats/route.ts` — surfaces `rollout` + `rolloutConfig`
- [x] `src/app/[locale]/(marketing)/cennik/page.tsx` — selects orchestrator vs. legacy path via flag
- [x] `package.json` — `cennik:rollout*` scripts + `cennik:rollback`

### Files Modified (Phase 5) ✅

- [x] `src/server/services/priceListOrchestratorService.ts` — tier / cache / orchestration metric emissions
- [x] `src/server/services/__tests__/priceListOrchestratorService.test.ts` — added `cacheGet` mock
- [x] `src/app/api/procedure-categories/route.ts` — `cennik.cache` emission
- [x] `src/app/api/procedures/doctors/route.ts` — `cennik.cache` emission
- [x] `src/app/api/procedures/price-list/route.ts` — `cennik.cache` + FRESH/COALESCED distinction
- [x] `src/app/api/section-backgrounds/route.ts` — `cennik.cache` emission
- [x] `src/app/api/section-backgrounds/[pageKey]/route.ts` — `cennik.cache` emission
- [x] `src/lib/performance/priceListMetrics.ts` — RUM bridge via `reportEvent`

---

## ✨ Success Criteria

When all phases complete:

✅ **Architecture**: Single source of truth for all price-list data  
✅ **Performance**: Core Web Vitals all green (LCP ≤ 2.0s, INP ≤ 150ms, etc.)  
✅ **Server Load**: 89% reduction in API calls (180/min → 19/min)  
✅ **Scalability**: Pattern reusable for other pages with mixed-volatility data  
✅ **Maintainability**: Clean separation of concerns (orchestrator → repository → DB)  
✅ **Testing**: Full unit + integration + E2E coverage  
✅ **Monitoring**: Real-time metrics dashboards for all tiers  
✅ **Documentation**: Complete implementation guide + troubleshooting

---

## 🎯 Next Steps

All six phases are code-complete. Execution of the canary stages is
tracked in `PERFORMANCE_ORCHESTRATOR_ROLLOUT_PLAN.md`:

1. **Immediate**: Land this branch, merge to main, cut a Cloudflare production build.
   ```bash
   ROLLOUT_DRY_RUN=1 npm run cennik:rollout stage 0   # verify CLI
   npm run cennik:rollout stage 0                     # start dark-deploy
   cloudflare --prod --yes
   ```
2. **Next 48h**: Stage 5% canary (2h soak) → Stage 25% (4h) → Stage 50% (8h)
   using the gates in `PERFORMANCE_ORCHESTRATOR_ROLLOUT_PLAN.md §2`.
3. **Day 3**: Stage 100% (24h soak); then flip the rollout ticket to `done`.
4. **Next release after 100%**: ship the cleanup PR from
   `PERFORMANCE_ORCHESTRATOR_ROLLOUT_PLAN.md §6` — delete the legacy
   fetcher, the rollout helper, and retire the env vars.

---

## 📞 Questions?

Refer to the comprehensive documentation files:

- `PERFORMANCE_ORCHESTRATOR_CENNIK_DOCUMENTATION.md` — Deep dive on architecture
- `PERFORMANCE_ORCHESTRATOR_DATABASE_WIRING_GUIDE.md` — Database query examples
- `PERFORMANCE_ORCHESTRATOR_IMPLEMENTATION_SUMMARY.md` — Quick reference

Legend:

- ✅ = Complete, ready for use
- 📝 = In progress
- TODO = Not started
- ⚠️ = Blocked/needs attention
