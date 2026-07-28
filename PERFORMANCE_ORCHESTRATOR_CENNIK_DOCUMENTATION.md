# Performance Orchestrator: Tiered Caching Architecture for `/cennik`

## Overview

The Performance Orchestrator implements a **production-grade, tiered caching strategy** for the `/cennik` (pricing) page that optimizes for Core Web Vitals while maintaining data freshness.

### Key Principles

1. **Single Source of Truth**: All price-list data flows through `PriceListOrchestratorService`
2. **Business Logic Decoupling**: Data fetching is abstracted from UI components
3. **Tiered Caching**: Data is cached based on volatility (static → semi-static → real-time)
4. **Scalable Pattern**: Applicable to other mixed-volatility data scenarios

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────┐
│                       /cennik Page                              │
├─────────────────────────────────────────────────────────────────┤
│  src/app/[locale]/(marketing)/cennik/page.tsx                  │
│  - Calls orchestratePriceListDataFetch()                        │
│  - Handles layout & Suspense boundaries                         │
│  - Passes data to UI components                                 │
└──────────────────┬──────────────────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────────────────┐
│           Performance Orchestrator Service                       │
├─────────────────────────────────────────────────────────────────┤
│  src/server/services/priceListOrchestratorService.ts            │
│  - Coordinates all data fetches                                 │
│  - Applies tiered caching logic                                 │
│  - Returns single result object                                 │
│  - Handles errors gracefully                                    │
└──────┬──────────────┬──────────────────┬───────────────┬────────┘
       │              │                  │               │
       ▼              ▼                  ▼               ▼
   TIER 1         TIER 2a            TIER 2b          TIER 3
   Static         Semi-Static        Semi-Static      Real-Time
   ┌─────────┐   ┌──────────┐       ┌──────────┐    ┌────────┐
   │Categories│   │ Doctors  │       │Background│    │Price-  │
   │force-    │   │ISR/      │       │ISR/      │    │List    │
   │cache     │   │revalidate│       │revalidate│    │no-store│
   └──────────┘   └──────────┘       └──────────┘    └────────┘
       │              │                  │               │
       └──────────────┴──────────────────┴───────────────┘
                      │
                      ▼
        ┌──────────────────────────────┐
        │   Repository Layer           │
        │  priceListRepository.ts      │
        │  - Database abstraction      │
        │  - Drizzle ORM queries       │
        │  - Type-safe access          │
        └──────────────────────────────┘
                      │
       ┌──────────────┴──────────────┐
       ▼                             ▼
   Database               External API Endpoints
   PostgreSQL             /api/procedures/price-list
                          /api/procedures/doctors
                          /api/section-backgrounds/*
```

---

## Tiered Caching Strategy

### TIER 1: Static Content (force-cache)

**Data**: Procedure categories

**Characteristics**:

- Immutable or rarely changing
- Same for all users
- Can handle stale data for hours

**Caching Policy**:

- Server-side: 24 hours (cacheFetch TTL)
- Edge/CDN: Unlimited (force-cache)
- Browser: Unlimited (immutable directive)

**Invalidation**:

- Manual only (via `invalidateProceduresContent()`)
- Triggered by: Admin category creation/update

**Implementation**:

```typescript
// In priceListOrchestratorService.ts
private async fetchStaticProcedureCategories(): Promise<ProcedureCategory[]> {
    const cacheKey = buildCacheKey(CACHE_PREFIX.PROCEDURES, { categories: 'active' });

    return cacheFetch(cacheKey,
        () => this.repository.getProcedureCategories(),
        { ttlSeconds: 86400 }  // 24 hours
    );
}
```

**Next.js Directive**:

```typescript
// In API route handlers
export const revalidate = 86400; // 24 hours ISR
```

---

### TIER 2a: Semi-Static Content — Pricing Doctors (ISR)

**Data**: Doctor names, titles, procedure overrides

**Characteristics**:

- Updates periodically (when doctors are assigned/reassigned)
- Same for all users
- Can handle 30-minute staleness

**Caching Policy**:

- Server-side: 1 hour (cacheFetch TTL)
- Edge/CDN: 1 hour (s-maxage) + SWR revalidation
- Browser: 5 minutes (max-age) + SWR revalidation

**Invalidation**:

- Automatic: Every 30 minutes (ISR revalidate)
- Manual: When doctor pricing is updated

**Implementation**:

```typescript
// In priceListOrchestratorService.ts
private async fetchSemiStaticPricingDoctors(): Promise<PricingDoctor[]> {
    const cacheKey = buildCacheKey(CACHE_PREFIX.PROCEDURES,
        { pricing_doctors: 'all' });

    return cacheFetch(cacheKey,
        () => this.repository.getPricingDoctors(),
        { ttlSeconds: 3600 }  // 1 hour
    );
}
```

**Next.js Directive**:

```typescript
// In API route handlers
export const revalidate = 1800; // 30 minutes ISR
response.headers.set('Cache-Control', 'public, max-age=300, s-maxage=3600');
```

---

### TIER 2b: Semi-Static Content — Section Backgrounds (ISR)

**Data**: Dynamic background images for sections

**Characteristics**:

- Updates when admin changes section styling
- Same for all users
- Can handle 30-minute staleness

**Caching Policy**:

- Server-side: 1 hour (cacheFetch TTL)
- Edge/CDN: 1 hour (s-maxage) + SWR revalidation
- Browser: 5 minutes (max-age) + SWR revalidation

**Invalidation**:

- Automatic: Every 30 minutes (ISR revalidate)
- Manual: When backgrounds are updated

**Implementation**:

```typescript
// In priceListOrchestratorService.ts
private async fetchSemiStaticSectionBackground(pageKey: string): Promise<string | null> {
    const cacheKey = buildCacheKey(CACHE_PREFIX.PROCEDURES,
        { section_backgrounds: pageKey });

    return cacheFetch(cacheKey,
        () => this.repository.getSectionBackground(pageKey),
        { ttlSeconds: 3600 }  // 1 hour
    );
}
```

**Next.js Directive**:

```typescript
// In API route handlers
export const revalidate = 1800; // 30 minutes ISR
response.headers.set('Cache-Control', 'public, max-age=300, s-maxage=3600');
```

---

### TIER 3: Real-Time Content (no-store)

**Data**: Price list (procedure prices, currency conversion, doctor overrides)

**Characteristics**:

- Highly volatile (can change multiple times per minute)
- User-specific (different currencies, doctor selections)
- Must always reflect current state

**Caching Policy**:

- Browser: No cache (no-store)
- Edge/CDN: No cache (no-store)
- Server: 60 seconds (for request coalescing only)

**Invalidation**:

- Automatic: Content expires after 60 seconds
- Manual: Immediate via `invalidateProceduresContent()`

**Implementation**:

```typescript
// In priceListOrchestratorService.ts
private async fetchRealTimePriceList(params: PriceListFetchParams): Promise<{...}> {
    try {
        const response = await fetch(`${baseUrl}/api/procedures/price-list`, {
            // no-store for real-time data
            next: { tags: ['price-list'] },
        });
        // ...
    }
}
```

**Next.js Directive**:

```typescript
// In API route handlers
export const dynamic = 'force-dynamic'; // Re-evaluate every request
response.headers.set('Cache-Control', 'no-store, no-cache, must-revalidate');
response.headers.set('Pragma', 'no-cache');
```

**Request Coalescing**:

```typescript
// In /api/procedures/price-list/route.ts
const inFlightRequests = new Map<string, Promise<...>>();

if (inFlightRequests.has(cacheKey)) {
    // Return existing request instead of making duplicate
    return await inFlightRequests.get(cacheKey);
}

const fetchPromise = cacheFetch(cacheKey,
    () => listProcedurePriceList(request),
    { ttlSeconds: 60 }  // 60 seconds for deduplication
);

inFlightRequests.set(cacheKey, fetchPromise);
```

---

## Integration Guide

### 1. Update Page Component

The `/cennik` page now uses the Performance Orchestrator:

```typescript
// src/app/[locale]/(marketing)/cennik/page.tsx
const {
    priceList,
    pricingDoctors,
    sectionBackgroundUrl,
    procedureCategories
} = await orchestratePriceListDataFetch(baseUrl, locale, searchParams);

return (
    <UnifiedPriceListServerWrapper
        initialPriceListData={priceList.data}
        initialPriceListMeta={priceList.meta}
        initialPricingDoctors={pricingDoctors}
        initialSectionBackgroundUrl={sectionBackgroundUrl}
        initialProcedureCategories={procedureCategories}
    />
);
```

### 2. Apply Caching Strategy to API Routes

Update existing endpoint handlers to apply appropriate tiers:

```typescript
// /api/procedures/price-list/route.ts (TIER 3: Real-Time)
applyRealTimeContentCaching(response);

// /api/procedures/doctors/route.ts (TIER 2a: Semi-Static)
applySemiStaticContentCaching(response, { revalidateSeconds: 1800 });

// /api/section-backgrounds/route.ts (TIER 2b: Semi-Static)
applySemiStaticContentCaching(response, { revalidateSeconds: 1800 });

// /api/procedure-categories/route.ts (TIER 1: Static)
applyStaticContentCaching(response);
```

### 3. Implement Repository Layer

The repository abstracts database access:

```typescript
// src/server/repositories/priceListRepository.ts
export class PriceListRepositoryImpl {
    async getProcedureCategories(): Promise<ProcedureCategory[]> {
        // Query Drizzle ORM
        return await db.query.procedureCategories.findMany({...});
    }

    async getPricingDoctors(): Promise<PricingDoctor[]> {
        // Query with doctor overrides
        return await db.query.staff.findMany({...});
    }
}
```

### 4. Handle Invalidation

When data changes (admin updates), trigger invalidation:

```typescript
// In mutation endpoints (create/update/delete)
await orchestrator.invalidateAllPriceListCaches();

// Or use Next.js revalidation
await revalidateTag('price-list:pricing-doctors');
await revalidateTag('price-list:procedure-categories');
```

---

## Performance Targets

### Core Web Vitals

| Metric | Target  | Strategy                                            |
| ------ | ------- | --------------------------------------------------- |
| LCP    | ≤ 2.0s  | Static categories + semi-static doctors cached edge |
| INP    | ≤ 150ms | Request deduplication + in-flight coalescing        |
| CLS    | ≤ 0.05  | Skeleton loading, reserved space for price list     |
| TTFB   | ≤ 800ms | ISR edge caching for semi-static content            |

### Cache Hit Ratios

| Tier                      | Target | Method                                |
| ------------------------- | ------ | ------------------------------------- |
| Categories (Static)       | 99%+   | force-cache + manual invalidation     |
| Doctors (Semi-Static)     | 95%+   | 30-min ISR + SWR pattern              |
| Backgrounds (Semi-Static) | 95%+   | 30-min ISR + SWR pattern              |
| Price List (Real-Time)    | 70%+   | 60s server cache + request coalescing |

---

## Monitoring & Observability

### Metrics to Track

1. **Cache Hit Ratio**: Monitor via CDN/Cloudflare analytics
2. **Response Times**: Track per tier via OpenTelemetry
3. **Request Coalescing**: Count deduplicated requests
4. **Stale Content**: Monitor SWR revalidation frequency

### Logs

```typescript
logger.info('Price list orchestration completed', {
    priceListItemCount: result.priceList.data.length,
    doctorsCount: result.pricingDoctors.length,
    categoriesCount: result.procedureCategories.length,
    cacheStrategy: result.cacheStrategy,
});
```

### Example Queries

```sql
-- Verify categories are being served from cache
SELECT count(*) FROM cache_hits WHERE tag = 'price-list:procedure-categories';

-- Monitor price list updates
SELECT timestamp, update_type, affected_count FROM price_list_mutations
ORDER BY timestamp DESC LIMIT 10;
```

---

## Testing Strategy

### Unit Tests

```typescript
// Test each tier independently
describe('PriceListOrchestratorService', () => {
    it('should cache categories for 24 hours', async () => {
        // Test TIER 1 behavior
    });

    it('should refresh doctors every 30 minutes', async () => {
        // Test TIER 2a behavior
    });

    it('should not cache price list', async () => {
        // Test TIER 3 behavior
    });
});
```

### Integration Tests

```typescript
// Test full orchestration flow
describe('Price list page orchestration', () => {
    it('should fetch all tiers in parallel', async () => {
        const result = await orchestratePriceListDataFetch(...);
        expect(result).toHaveProperty('priceList');
        expect(result).toHaveProperty('pricingDoctors');
        expect(result).toHaveProperty('procedureCategories');
    });
});
```

### E2E Tests (Playwright)

```typescript
// Test from browser perspective
test('should load cennik page with cached data', async ({ page }) => {
    // First load: Fetch all data
    await page.goto('/pl/cennik');
    await page.waitForSelector('[data-testid="price-list"]');

    // Second load (within 30 mins): Should serve cached doctors/backgrounds
    const [response] = await Promise.all([
        page.waitForResponse((r) => r.url().includes('/api/procedures/doctors')),
        page.goto('/pl/cennik'),
    ]);

    expect(response.headers()['cache-control']).toContain('public');
});
```

---

## Troubleshooting

### Issue: Stale Price Data

**Symptoms**: Users see outdated prices after update

**Solution**:

1. Check invalidation trigger is firing: `invalidateProceduresContent()`
2. Verify 60-second server cache is working
3. Clear CDN cache manually if needed

### Issue: Doctors/Backgrounds Not Updating

**Symptoms**: Changes appear after 30+ minutes

**Root Cause**: ISR revalidate interval too long

**Solution**:

1. Reduce revalidateSeconds to 600 (10 mins)
2. Add manual invalidation trigger on admin update
3. Use `revalidateTag()` for immediate updates

### Issue: High TTFB on First Load

**Symptoms**: Slow initial page load

**Solution**:

1. Enable Cloudflare edge caching (s-maxage headers)
2. Parallelize all four tier fetches
3. Use `Suspense` boundaries for skeleton rendering
4. Verify database queries are optimized

---

## Future Enhancements

### 🔄 Data Freshness & Consistency

1. **Replace 60s "real-time" cache with true real-time or versioned cache keys**
   - For high-volatility price data, prefer strict `no-store` end-to-end (browser, edge, server) for truly live reads.
   - If request coalescing remains required, switch from time-based TTL to version-based keys (for example: `price-list:v{dataVersion}:{paramsHash}`) to prevent stale reuse.
2. **Introduce data versioning to eliminate stale reads after mutations**
   - Add monotonic `dataVersion` (or mutation sequence) to pricing entities and include it in orchestrator cache keys.
   - On write operations (create/update/delete), atomically bump version before read-paths are re-enabled.
3. **Add strong consistency option for critical pricing operations**
   - Support `consistency=strong` read mode for admin-critical operations and post-mutation confirmation flows.
   - In strong mode, bypass all intermediate caches and read from primary datasource with latest committed transaction state.

### 🧠 Cache Invalidation Strategy

1. **Implement a data dependency graph (automatic cascade invalidation)**
   - Model dependencies such as `priceList -> doctors -> categories -> sectionBackgrounds` and invalidate downstream caches automatically.
   - Centralize dependency metadata in the orchestrator/repository layer to avoid scattered invalidation logic.
2. **Reduce reliance on manual `revalidateTag()` calls**
   - Move to declarative invalidation policies where mutations emit affected domain entities and the orchestrator resolves target cache tags/keys.
   - Keep manual `revalidateTag()` as fallback only for emergency operations.
3. **Add event-driven invalidation (pub/sub or queue-based)**
   - Publish domain events (`price.updated`, `doctor.assignment.changed`, `category.updated`) from mutation handlers.
   - Subscribe in invalidation workers to perform cross-instance, cross-region cache busting with retry and dead-letter handling.
   - Persist event metadata for observability (latency to invalidate, failed invalidations, replay status).

### ⚡ Performance & Execution

1. **Enforce parallel fetching (`Promise.all`) at orchestrator level**
   - Execute independent tier fetches concurrently with explicit orchestration-level guarantees.
   - Keep dependency-aware sequencing only where data relationships require it.
2. **Add timeouts per tier to prevent slow dependencies blocking response**
   - Define tier-specific timeout budgets (for example: Tier 1/2 up to 1-2s, Tier 3 stricter when real-time path is enabled).
   - Cancel or short-circuit slow tier calls and continue rendering with available data.
3. **Introduce graceful fallbacks for partial failures**
   - Return best-effort response envelopes with fallback data (`lastKnownGood`, defaults, or placeholders) per tier.
   - Surface degraded state metadata to UI for contextual messaging instead of hard failures.

### 🌍 Global & Edge Optimization

1. **Make cache keys region-aware (currency, locale, geo)**
   - Include normalized dimensions in key composition (for example: `currency`, `locale`, `geoRegion`) to avoid cross-region contamination.
2. **Add proper `Vary` headers to avoid incorrect CDN responses**
   - Set `Vary` for relevant selectors (`Accept-Language`, currency hints, geo headers) matching key strategy.
3. **Consider multi-region / edge cache (Redis, KV, etc.)**
   - Evaluate globally replicated cache for semi-static tiers and event-driven invalidation fanout.

### 📦 Data Fetching Efficiency

1. **Avoid over-fetching by supporting partial data requests**
   - Add field/segment selection to orchestrator contracts so consumers request only needed slices.
2. **Enable lazy loading / deferred fetching for non-critical data**
   - Mark below-the-fold and non-blocking sections as deferred, fetched after primary content hydration.
3. **Split large payloads into streamable chunks**
   - Use chunked/streamed responses for heavy catalog payloads to improve time-to-first-meaningful-render.

### 📊 Observability & Monitoring

1. **Track per-tier latency (ms)**
   - Emit structured timing for each tier and orchestration total duration.
2. **Log cache hit/miss/stale per tier**
   - Standardize cache outcome events to compare effectiveness across tiers and regions.
3. **Measure request coalescing effectiveness**
   - Track deduplication ratio and in-flight merge counts to validate coalescing assumptions.
4. **Add alerting for cache degradation or spikes**
   - Trigger alerts on hit-rate drops, stale spikes, timeout surges, and invalidation lag.

### 🧱 Resilience & Fault Tolerance

1. **Isolate tiers with safe fallbacks (fail-soft approach)**
   - Encapsulate tier failures so each tier can degrade independently without collapsing full response.
2. **Prevent single-tier failures from breaking entire page**
   - Return partial success payloads with explicit per-tier status contracts.
3. **Add retry strategies for transient failures**
   - Apply bounded exponential backoff for idempotent reads and circuit-breaker patterns for unstable dependencies.

### 🔁 Cache Strategy Improvements

1. **Move from static TTLs to adaptive TTL based on update frequency**
   - Compute TTL windows from observed mutation cadence and traffic profile per tier.
2. **Introduce `stale-if-error` strategy for better reliability**
   - Serve stale-but-safe data during dependency outages while recovery jobs refresh in background.
3. **Consider background revalidation jobs**
   - Offload warm/revalidation paths to scheduled workers to reduce request-path latency.

### 🚀 Rendering & UX

1. **Expand use of streaming + Suspense boundaries**
   - Partition server rendering into critical and deferred segments with explicit boundaries.
2. **Prioritize above-the-fold data delivery**
   - Ensure hero and first-visible pricing data arrives first; defer non-critical enrichments.
3. **Preload critical data for faster navigation**
   - Trigger early fetch/preload on likely `/cennik` navigations from high-intent user paths.

### 🧩 Architecture & Maintainability

1. **Extract domain logic (pricing rules, overrides) into a dedicated domain layer**
   - Keep price computations and override rules in domain services independent from transport/caching concerns.
2. **Keep orchestrator strictly for coordination, not business logic**
   - Limit orchestrator to composition, parallelism, timeout control, and fallback routing.
3. **Define clear contracts between layers (DTOs / schemas)**
   - Use strict schemas for repository → domain → orchestrator boundaries to prevent coupling drift.

### 🔐 Data Integrity & Safety

1. **Add validation for pricing mutations and overrides**
   - Enforce schema validation and policy checks before persistence.
2. **Ensure atomic updates where multiple entities affect price**
   - Wrap multi-entity writes in transactions to prevent partial or inconsistent pricing states.
3. **Log and audit pricing changes**
   - Persist immutable audit trails (who changed what, when, and why) for compliance and rollback analysis.

### 📈 Scalability & Future-Proofing

1. **Prepare for distributed caching (Redis / Memcached)**
   - Abstract cache adapter interfaces to support local + distributed backends without domain changes.
2. **Add support for partial revalidation (delta updates)**
   - Revalidate only affected catalog partitions instead of full dataset invalidation.
3. **Introduce predictive/pre-warming caching strategies**
   - Pre-warm high-demand segments and likely navigation paths using traffic-driven heuristics.

1. **Distributed Cache**: Add Redis/Memcached for multi-region deployments
2. **Partial Revalidation**: Update only modified doctor prices, not entire catalog
3. **Client-Side Caching**: LocalStorage for price-list with sync strategy
4. **Predictive Caching**: Pre-fetch categories on app load before page navigation
5. **Analytics**: Track cache miss patterns to refine revalidate intervals

---

## References

- [Next.js Data Cache](https://nextjs.org/docs/app/building-your-application/caching#data-cache)
- [HTTP Caching Best Practices](https://web.dev/http-cache/)
- [Stale-While-Revalidate (SWR) Pattern](https://datatracker.ietf.org/doc/html/rfc5861)
- [Core Web Vitals Optimization](https://web.dev/vitals/)
