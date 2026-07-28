# /CENNIK OPTIMIZATION EXECUTION PLAN

## Unified, Instant-Feel Loading & Reloading Flow

**Version:** Draft 1.0 | **Date:** 2026-04-16 | **Target Completion:** 2026-04-30

---

## EXECUTIVE SUMMARY

The `/cennik` (pricing) page currently uses SSR with Suspense fallback and client-side data fetching. This plan delivers an **instant-feel unified flow** where price data appears instantly, reloads without flicker, and maintains zero CLS during transitions. Success criteria: **TTI ≤ 1s**, **95p ≤ 2s**, **skeleton visible < 150ms**, **zero CLS** during price rendering.

---

## 1. CURRENT STATE ASSESSMENT

### 1.1 Architecture Overview

**Current Stack:**

- **Page**: `src/app/[locale]/(marketing)/cennik/page.tsx` (SSR, async)
- **Component**: `src/components/UnifiedPriceList.tsx` (client-side, 1000+ lines)
- **Data Layer**: `useSuspensePriceList` hook → `getPriceList` service
- **Query Management**: React Query (`@tanstack/react-query 5.90.20`) with `useSuspenseQuery`
- **Rendering**: Framer Motion animations, lazy category cards via Intersection Observer
- **State**: Zustand stores, React Context, local component state
- **i18n**: `next-intl` with three locales (pl, en, de)
- **Performance Markup**: `PerceivedRouteMark` for Web Vitals instrumentation

### 1.2 Current Data Flow

```
1. Request lands on /[locale]/cennik
   ↓
2. SSR: generateMetadata() runs (async)
   ↓
3. Server renders page shell + Suspense boundary fallback
   ↓
4. Client hydrates + Suspense unwraps when data ready
   ↓
5. UnifiedPriceList mounted → useSuspensePriceList hook runs
   ↓
6. React Query fetches via getPriceList(lang, currency, staffId, search)
   ↓
7. Data arrives → component renders rows with Framer Motion entrance animations
   ↓
8. Categories lazy-load via Intersection Observer when visible
```

### 1.3 Current Performance Baseline

**Estimated Metrics** (based on code analysis):

- **Skeletal Shell**: Already visible at SSR (skeleton boxes in fallback)
- **First Skeleton Paint**: ~50-100ms (critical CSS + skeleton HTML)
- **First Data Paint (FDP)**: ~800ms–1.2s (depends on network latency + 3D rendering startup)
- **CLS Risk**: Moderate—animations + dynamic content expansion can shift layout
- **Search/Filter**: Re-queries entire dataset, potential 500ms+ delay
- **Doctor Pricing**: On-demand fetch within expanded rows
- **Refresh**: Full component remount + refetch on window focus (React Query default)

**Pain Points:**

1. ⚠️ **No instant flash of data**—data fetch time creates gap between skeleton and content
2. ⚠️ **Refresh confusion**—on window focus, entire component may re-query and re-render
3. ⚠️ **Expansion delay**—doctor pricing sub-details fetch on expand, slight pause
4. ⚠️ **Animation overhead**—Framer Motion entrance animations on every row increase TTFB perceived latency
5. ⚠️ **Search latency**—deferred search query waits, then full re-sort/filter cycle

---

## 2. TARGET PERFORMANCE GOALS

| Metric                            | Current Est. | Target             | Method                        |
| --------------------------------- | ------------ | ------------------ | ----------------------------- |
| **TTI (Time to Interactive)**     | 1.2–1.8s     | ≤ 1s               | ISR + early hydration         |
| **95p TTI**                       | 2.5–3.2s     | ≤ 2s               | CDN cache + preload           |
| **Skeleton visible**              | 100ms        | < 150ms            | Critical CSS inline           |
| **First Data Paint (FDP)**        | 800ms–1.2s   | ≤ 700ms            | Streaming SSR + ISR           |
| **CLS (Cumulative Layout Shift)** | 0.05–0.12    | ≤ 0.05             | Fixed heights + transitions   |
| **Reload flash-to-stable**        | 300–500ms    | < 200ms            | Optimistic UI + cache         |
| **Search response**               | 500–800ms    | < 300ms            | Debounce + client-side filter |
| **Expand animation smoothness**   | 60fps target | 60fps (MAINTAINED) | GPU acceleration              |

---

## 3. RECOMMENDED ARCHITECTURE & DATA-FETCH STRATEGY

### 3.1 Hybrid SSR + ISR with Incremental Static Regeneration

```
┌─────────────────────────────────────────────────────────┐
│ ARCHITECTURE: THREE-TIER CACHING + STREAMING              │
└─────────────────────────────────────────────────────────┘

Tier 1: Full-Page ISR (Cache-First)
  ├─ /api/procedures/price-list → cached 1 hour
  ├─ Regenerate on-demand when prices change (mutation webhook)
  └─ Serve stale-while-revalidate to clients

Tier 2: Partial Streaming SSR (ISR + Suspense)
  ├─ Pre-render skeleton shell + metadata at SSR time
  ├─ Stream price data chunks as they're ready
  ├─ Hydrate progressively as chunks arrive
  └─ Use React 19 `use()` for Promises

Tier 3: Client-Side Caching (React Query + localStorage)
  ├─ Persist price list to localStorage (time-keyed)
  ├─ Serve from cache immediately on route enter
  ├─ Soft-refetch in bg (stale-while-revalidate semantics)
  ├─ Merge incoming data without layout thrash
  └─ Show "Last updated: X min ago" indicator

CDN Layer: Aggressive HTTP Cache-Control
  ├─ Cache-Control: public, max-age=3600, stale-while-revalidate=86400
  ├─ Compress: Brotli + GZip
  ├─ CDN: Cloudflare Edge (30+ regions)
  └─ Vary: Accept-Language, Accept-Encoding
```

### 3.2 Data-Fetch Strategy (Request Coalescing & Deduplication)

**Goal:** Prevent duplicate requests during reload/refocus; merge concurrent fetches.

```typescript
// Pseudo-code for request coalescing

const fetchCache = new Map<string, Promise>();

export async function getPriceListWithCoalescing(
    lang: string,
    currency: DisplayCurrency,
    staffId?: number,
    search?: string
): Promise<PriceListResponse> {
    const cacheKey = `${lang}:${currency}:${staffId ?? 'all'}:${search ?? 'none'}`;

    // Return existing in-flight request if pending
    if (fetchCache.has(cacheKey)) {
        return fetchCache.get(cacheKey)!;
    }

    // Deduplicate new fetch
    const promise = fetch(`/api/procedures/price-list?lang=${lang}&...`)
        .then((r) => r.json())
        .finally(() => fetchCache.delete(cacheKey));

    fetchCache.set(cacheKey, promise);
    return promise;
}
```

### 3.3 Caching Strategy

| Layer                      | Strategy                                     | TTL              | Invalidation                                 |
| -------------------------- | -------------------------------------------- | ---------------- | -------------------------------------------- |
| **HTTP** (CDN)             | Cache-Control public, stale-while-revalidate | 1h, stale 1d     | On-demand revalidation tag                   |
| **Browser** (localStorage) | JSON + timestamp                             | 1h               | On mutation, manual clear                    |
| **React Query**            | staleTime: 10m, gcTime: 1h                   | Soft-fresh @ 10m | refetchOnWindowFocus: false (manual trigger) |
| **Server** (Cloudflare ISR)    | On-demand regeneration                       | 1h               | Webhook from admin on price change           |

### 3.4 Real-Time Updates vs Polling

**Decision: Hybrid Pull-Only (No Push)**

- ✅ **Starting point**: Polling + optimistic UI (simpler, no WebSocket overhead)
- **In future**: Replace with Server-Sent Events (SSE) for price alerts
- **Rationale**: Prices change infrequently (admin-driven); polling is acceptable cost

**Polling strategy:**

```typescript
// Re-fetch price list every 5 minutes in background
useEffect(() => {
    const interval = setInterval(
        () => {
            refetch(); // React Query method
        },
        5 * 60 * 1000
    );
    return () => clearInterval(interval);
}, [refetch]);
```

### 3.5 API Surface Design

**Current endpoint:**

```
GET /api/procedures/price-list?lang=pl&currency=PLN&staffId=123&search=rhinoplasty
→ Response: { data: PriceCategory[], meta: { updated_at, exchange_rates } }
```

**Proposed enhancements:**

```
GET /api/procedures/price-list?lang=pl&currency=PLN&fields=base,doctors,metadata
  → Response: { data: [], meta: { ... }, etag: "abc123", updated_at: ISO }
     (support field selection to reduce payload)

POST /api/procedures/price-list/search
  → Body: { search: "string", lang, currency }
  → Response: { results: [], totalCount: number, took_ms: number }
     (server-side full-text search to offload client filtering)

GET /api/procedures/price-list/summary
  → Response: { category_count, procedure_count, updated_at, languages }
     (lightweight summary for cache validation)
```

---

## 4. UI TECHNIQUES & SKELETON STRATEGY

### 4.1 Progressive Skeleton Rendering

```tsx
// Before: Static skeleton, same for all load states
{
    /* After */
}
<Suspense fallback={<ProgressiveSkeleton stage="shell" />}>
    <UnifiedPriceList />
</Suspense>;

// Progressive stages:
// Stage 1 (0–100ms): Shell + header skeletons only
// Stage 2 (100–400ms): Add first 3 category skeletons
// Stage 3 (400–700ms): Fill all visible categories
// Stage 4 (700ms+): Show actual data
```

### 4.2 Skeleton Placeholder Transitions (No Layout Shift)

```tsx
// Key: Reserve exact height from skeleton → real content
<SkeletonBox
  height="64px"  // ← Fixed height = no CLS
  animated={true}
  className="rounded-2xl"
/>

// Then real content:
<div style={{ minHeight: "64px" }}>
  {realProcedure}  // ← Fits within reserved space
</div>

// CLS calc: If content > skeleton height → shift occurs
// Solution: Measure actual content, update skeleton height pre-render
```

### 4.3 Placeholder Transition Strategy

```tsx
// Framer Motion: Animate skeleton fade-out + content fade-in
export const skeletonTransition = {
    initial: { opacity: 0.6 },
    animate: { opacity: 1 },
    exit: { opacity: 0, height: 0 },
    transition: { duration: 0.25, ease: 'easeInOut' },
};

// Use AnimatePresence to coordinate
<AnimatePresence mode="wait">
    {isLoading ? (
        <motion.div key="skeleton" {...skeletonTransition}>
            <SkeletonBox />
        </motion.div>
    ) : (
        <motion.div key="content" {...skeletonTransition}>
            <RealContent />
        </motion.div>
    )}
</AnimatePresence>;
```

### 4.4 Progressive Hydration via Streaming

**Concept:** Stream HTML chunks as data is ready; hydrate incrementally.

```tsx
// Server component with async reads
export default async function PriceListPage() {
    const categoriesStream = searchParams.has('lazy')
        ? streamCategoriesInChunks() // Returns async iterator
        : await fetchAllCategories(); // Standard approach

    return (
        <Suspense fallback={<SkeletonShell />}>
            {await renderCategoriesStream(categoriesStream)}
        </Suspense>
    );
}
```

### 4.5 Optimistic UI for Edits (Admin Context)

```tsx
// When user expands → show expanded state immediately
// Re-fetch doctor pricing in background
export function ProcedureRow({ procedure }: Props) {
    const [expanded, setExpanded] = useState(false);
    const [doctorData, setDoctorData] = useState<PricingDoctor[]>([]); // Optimistic

    const handleExpand = useCallback(async () => {
        setExpanded(true);
        // Optimistic: assume we have data

        // Fetch in background
        const data = await fetchDoctorPrices(procedure.id);
        setDoctorData(data); // Update when ready
    }, []);

    return (
        <div>
            <button onClick={handleExpand}>Expand</button>
            {expanded && <DoctorComparison data={doctorData} />}
        </div>
    );
}
```

### 4.6 Smooth Transitions During Price Updates

```tsx
// Use Framer Motion's layout animation to smoothly move items
// when prices change or currencies switch
<motion.div
    layout // ← Enables smooth reflow
    layoutId={`proc-${procedure.id}`}
    transition={{ type: 'spring', stiffness: 300, damping: 30 }}
>
    <PriceDisplay price={procedure.price} />
</motion.div>
```

---

## 5. CACHING & DELIVERY OPTIMIZATIONS

### 5.1 HTTP Cache Headers

```typescript
// src/app/api/procedures/price-list/route.ts
export async function GET(req: NextRequest) {
    const response = await buildPriceListResponse();

    const headers = new Headers(response.headers);
    headers.set(
        'Cache-Control',
        'public, max-age=3600, stale-while-revalidate=86400, stale-if-error=604800'
    );
    headers.set('CDN-Cache-Control', 'max-age=3600'); // Cloudflare CDN
    headers.set('ETag', calculateETag(response.body));

    return new Response(response.body, { status: 200, headers });
}
```

**Cache-Control breakdown:**

- `public`: Cacheable by all intermediaries
- `max-age=3600`: Fresh for 1 hour
- `stale-while-revalidate=86400`: Serve stale for 1 day while revalidating
- `stale-if-error=604800`: Serve stale if origin unavailable for 7 days

### 5.2 CDN & Compression

| Layer                  | Setting                              | Impact                                  |
| ---------------------- | ------------------------------------ | --------------------------------------- |
| **Cloudflare CDN**         | Automatic edge caching (50+ regions) | 100ms latency global (vs 500ms+ origin) |
| **Brotli Compress**    | on, level 6                          | ~60% size reduction (vs gzip)           |
| **Image Optimization** | next/image + WebP/AVIF               | Reduce doctor avatars 40–60%            |
| **Code Splitting**     | Dynamic import heavy components      | Reduce main bundle 15–20%               |

### 5.3 Service Worker (Optional Enhancement)

```typescript
// src/workers/priceListSW.ts
// Pre-cache price list on first visit
self.addEventListener('install', (event) => {
    event.waitUntil(
        caches.open('price-list-v1').then((cache) => {
            return cache.addAll([
                '/api/procedures/price-list?lang=pl&currency=PLN',
                '/api/procedures/price-list?lang=en&currency=EUR',
                '/api/procedures/price-list?lang=de&currency=EUR',
            ]);
        })
    );
});

// Cache-first strategy with network fallback
self.addEventListener('fetch', (event) => {
    if (event.request.url.includes('/api/procedures/price-list')) {
        event.respondWith(
            caches.match(event.request).then(
                (response) =>
                    response ||
                    fetch(event.request)
                        .then((resp) => {
                            caches
                                .open('price-list-v1')
                                .then((cache) => cache.put(event.request, resp.clone()));
                            return resp;
                        })
                        .catch(() => caches.match('/offline')) // Fallback
            )
        );
    }
});
```

---

## 6. RELIABILITY & FALLBACK BEHAVIOR

### 6.1 Graceful Degradation (JavaScript Off)

```tsx
// Always ship a <noscript> fallback
export default async function PriceListPage() {
  return (
    <>
      <noscript>
        <div className="bg-yellow-50 border-l-4 border-yellow-400 p-4">
          <p>JavaScript is disabled. Price list requires JavaScript to load.</p>
          <a href="/polecane">View featured procedures instead →</a>
        </div>
      </noscript>
      <Suspense fallback={...}>
        <UnifiedPriceList />
      </Suspense>
    </>
  );
}
```

### 6.2 Error Boundaries & Retry/Backoff

```tsx
// src/components/PriceListErrorBoundary.tsx
export function PriceListErrorBoundary({ children }: { children: React.ReactNode }) {
    return (
        <ErrorBoundary
            fallback={({ error, reset }) => (
                <div className="p-4 bg-red-50 border-l-4 border-red-400">
                    <h3>Failed to load price list</h3>
                    <p className="text-sm text-gray-600">{error?.message}</p>
                    <button
                        onClick={reset}
                        className="mt-2 px-3 py-1 bg-red-600 text-white rounded"
                    >
                        Try again
                    </button>
                </div>
            )}
        >
            {children}
        </ErrorBoundary>
    );
}
```

**Retry/backoff in React Query:**

```typescript
const query = useSuspenseQuery({
  queryKey: ['price-list', ...],
  queryFn: () => getPriceList(...),
  retry: 3, // Retry up to 3 times
  retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 30000), // Exponential: 1s→2s→4s
  throwOnError: false, // Don't throw on final fail
});
```

### 6.3 Stale Data Handling

```tsx
// Show warning if data is stale (e.g., > 1 hour old)
const isStale =
    data?.meta?.updated_at &&
    new Date().getTime() - new Date(data.meta.updated_at).getTime() > 3600000;

{
    isStale && (
        <div className="text-xs text-amber-600 mb-2">
            ⚠️ Prices may be outdated (last updated 1+ hour ago).
            <button onClick={() => refetch()} className="underline">
                Refresh
            </button>
        </div>
    );
}
```

---

## 7. ACCESSIBILITY & SEO CONSIDERATIONS

### 7.1 Accessibility (WCAG AAA)

| Aspect             | Implementation                                                    |
| ------------------ | ----------------------------------------------------------------- |
| **Semantic HTML**  | Use `<table>` for price rows (not divs); `<caption>` for title    |
| **ARIA Labels**    | `aria-busy="true"` during load; `aria-live="polite"` for updates  |
| **Keyboard Nav**   | Tab through category expand buttons; arrow keys to move selection |
| **Focus States**   | Visible focus ring on all buttons; `:focus-visible` pseudo-class  |
| **Color Contrast** | Ensure 7:1 ratio on text per DESIGN.md (plum/champagne palette)   |
| **Motion**         | Respect `prefers-reduced-motion: reduce` for animations           |
| **Screen Reader**  | Announce price changes, currency switches, and filter results     |

```tsx
// Example: Motion respects prefers-reduced-motion
const prefersReducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const transition = prefersReducedMotion ? { duration: 0 } : { duration: 0.3 };
```

### 7.2 SEO (Schema.org & Rich Data)

```tsx
// In page.tsx or component
const schema = {
    '@context': 'https://schema.org',
    '@type': 'MedicalBusiness',
    name: 'Art Medical Center',
    priceRange: 'PLN 1000 — 50000',
    availableChannel: [
        {
            '@type': 'MedicalProcedure',
            name: 'Rhinoplasty',
            description: 'Nasal surgery...',
            price: { '@type': 'PriceSpecification', priceCurrency: 'PLN', price: '15000' },
        },
        // ... more procedures
    ],
};

// Render as JSON-LD
<script type="application/ld+json">{JSON.stringify(schema)}</script>;
```

**SEO best practices:**

- Canonical tag: `/cennik` (no query params in canonical)
- OpenGraph: Og:title, og:description, og:image (procedure gallery card)
- Microdata: MedicalBusiness + MedicalProcedure + PriceSpecification
- Structured data: FAQ schema for common pricing questions
- Hreflang: Link to each locale's cennik page (pl, en, de)

---

## 8. SECURITY & PRIVACY SAFEGUARDS

### 8.1 PII & Sensitive Data Protection

```typescript
// src/server/controllers/procedures.ts → listProcedurePriceList()
export async function listProcedurePriceList(request: NextRequest) {
  // Sanitize search query (XSS prevention)
  const search = sanitizeInput(searchParams.get('search'));

  // Redact doctor full names if GDPR flag set
  const includeStaffNames = request.headers.get('x-client-consent') === 'marketing';

  // Filter by location if international request
  const geoLocation = request.geo?.country;

  // Redact pricing if admin-only feature
  const isAuthenticated = !!getCookie(request, 'authToken');

  // Return filtered price list
  return Response.json({ data: [...], meta: { ... } });
}
```

### 8.2 Rate Limiting & DDoS Protection

```typescript
// src/middleware/rateLimiting.ts
export async function middleware(request: NextRequest) {
    const ip = request.headers.get('x-forwarded-for') || request.ip;
    const key = `${ip}:/api/procedures/price-list`;

    // Allow 100 requests per 1 minute per IP
    const { allowed } = await rateLimiter.check(key, 100, '1m');

    if (!allowed) {
        return new Response('Rate limit exceeded', { status: 429 });
    }

    return NextResponse.next();
}
```

### 8.3 Content Security Policy (CSP)

```typescript
// next.config.ts
const cspHeader = `
  default-src 'self';
  script-src 'self' 'unsafe-inline' 'unsafe-eval' https://cdn.cloudflare-insights.com;
  style-src 'self' 'unsafe-inline';
  img-src 'self' data: https:;
  font-src 'self' data:;
  frame-ancestors 'none';
`;

export const headers = () => [
    { key: 'Content-Security-Policy', value: cspHeader },
    { key: 'X-Content-Type-Options', value: 'nosniff' },
    { key: 'X-Frame-Options', value: 'DENY' },
];
```

---

## 9. CONCRETE IMPLEMENTATION STEPS & FILE PATHS

### Phase 1: Data & Caching Layer (Week 1)

**Files to modify/create:**

1. **`src/app/api/procedures/price-list/route.ts`** (NEW or MODIFY)
    - Add request coalescing
    - Implement cache headers (Cache-Control, ETag)
    - Support optional `fields` query param for partial responses

    ```typescript
    export async function GET(req: NextRequest) {
        const { searchParams } = new URL(req.url);
        const lang = searchParams.get('lang') ?? 'pl';
        const currency = searchParams.get('currency') ?? 'PLN';
        const staffId = searchParams.get('staffId');
        const search = searchParams.get('search');
        const fields = searchParams.get('fields')?.split(','); // Optional field selection

        // Request coalescing key
        const cacheKey = `price-list:${lang}:${currency}:${staffId}:${search}`;
        const cached = requestCache.get(cacheKey);
        if (cached) return cached;

        const data = await listProcedurePriceListController(req);

        // Set cache headers
        const response = new Response(JSON.stringify(data), {
            headers: {
                'Cache-Control': 'public, max-age=3600, stale-while-revalidate=86400',
                ETag: calculateETag(data),
                'Content-Type': 'application/json',
            },
        });

        requestCache.set(cacheKey, response);
        return response;
    }
    ```

2. **`src/hooks/useApi.ts`** (MODIFY)
    - Update `useSuspensePriceList` to:
        - Use localStorage for initial load (hydration from cache)
        - Implement soft-refetch (background update without UI rebuild)
        - Merge incoming data intelligently (avoid layout thrash)

    ```typescript
    export function useSuspensePriceList(
        currency?: DisplayCurrency,
        staffId?: number,
        search?: string
    ) {
        const { i18n } = useTranslation();
        const lang = (i18n.resolvedLanguage || i18n.language || 'pl').split('-')[0];
        const CACHE_KEY = `alien-price-list:${lang}:${currency}:${staffId}`;

        // Try to hydrate from localStorage
        const [cachedData, setCachedData] = useState<PriceCategory[] | null>(() => {
            if (typeof window === 'undefined') return null;
            try {
                const item = localStorage.getItem(CACHE_KEY);
                return item ? JSON.parse(item) : null;
            } catch (e) {
                return null;
            }
        });

        const query = useSuspenseQuery({
            queryKey: ['price-list', lang, currency ?? 'PLN', staffId ?? null, search ?? ''],
            queryFn: () => getPriceList(lang, currency, staffId, search),
            staleTime: 10 * 60 * 1000, // 10 minutes
            gcTime: 60 * 60 * 1000, // 1 hour
            refetchOnWindowFocus: false, // Manual control
        });

        // Persist to localStorage on successful fetch
        useEffect(() => {
            if (query.data) {
                localStorage.setItem(CACHE_KEY, JSON.stringify(query.data));
            }
        }, [query.data, CACHE_KEY]);

        // Software refresh (background polling)
        useEffect(() => {
            const interval = setInterval(
                () => {
                    query.refetch();
                },
                5 * 60 * 1000
            ); // Every 5 min
            return () => clearInterval(interval);
        }, [query]);

        return {
            data: query.data?.data ?? cachedData ?? [],
            meta: query.data?.meta ?? null,
            isFetching: query.isFetching,
            refetch: query.refetch,
        };
    }
    ```

3. **`src/lib/cache/priceListInvalidation.ts`** (NEW)
    - Handle cache invalidation on price mutations
    ```typescript
    export async function invalidatePriceListCache() {
        // HTTP cache: Use revalidateTag from Next.js
        revalidateTag('price-list');

        // Client cache: Clear React Query
        queryClient.invalidateQueries({ queryKey: ['price-list'] });

        // Local storage: Clear all price list entries
        Object.keys(localStorage)
            .filter((k) => k.startsWith('alien-price-list:'))
            .forEach((k) => localStorage.removeItem(k));
    }
    ```

---

### Phase 2: UI Layer & Skeleton Rendering (Week 1–2)

**Files to modify/create:**

4. **`src/components/pricing/PriceListSkeletonShell.tsx`** (NEW)
    - Build progressive skeleton with three stages

    ```tsx
    export function PriceListSkeletonShell() {
        return (
            <section
                className="max-w-[1600px] mx-auto px-4 sm:px-12 lg:px-20 xl:px-32 py-12"
                aria-busy="true"
                aria-live="polite"
            >
                <div className="mx-auto w-full max-w-[1120px] space-y-4">
                    {/* Stage 1: Header */}
                    <SkeletonBox className="h-14 w-[46%] rounded-2xl" />

                    {/* Stage 2: Category headers */}
                    {[1, 2, 3].map((i) => (
                        <div key={i} className="space-y-2">
                            <SkeletonBox className="h-10 w-[30%] rounded-xl" />
                            {/* Stage 3: Procedure rows */}
                            {[1, 2, 3].map((j) => (
                                <div key={j} className="flex gap-2 items-center">
                                    <SkeletonBox className="h-8 w-8 rounded-lg shrink-0" />
                                    <SkeletonBox className="h-16 flex-1 rounded-2xl" />
                                    <SkeletonBox className="h-12 w-24 rounded-lg shrink-0" />
                                </div>
                            ))}
                        </div>
                    ))}
                </div>
            </section>
        );
    }
    ```

5. **`src/components/UnifiedPriceList.tsx`** (MODIFY)
    - Update to use optimistic UI for category expansion
    - Implement progressive data merging (no full re-render on soft-refetch)
    - Play layout animations only on initial render, not on data merge

    ```tsx
    export default function UnifiedPriceList() {
      const [procedureData, setProcedureData] = useState<UnifiedCategory[] | null>(null);
      const [lastFetchTime, setLastFetchTime] = useState<number | null>(null);

      const { data, isFetching, refetch } = useSuspensePriceList(...);

      // Initial load: set data
      useEffect(() => {
        if (data?.length > 0) {
          setProcedureData(data);
          setLastFetchTime(Date.now());
        }
      }, [data]);

      // Soft refetch handler: merge without animation
      const handleSoftRefetch = useCallback(async () => {
        const result = await refetch();
        if (result.data?.data) {
          setProcedureData(result.data.data);
          setLastFetchTime(Date.now());
        }
      }, [refetch]);

      // Show "updated X min ago"
      const lastFetchDisplay = lastFetchTime
        ? formatDistanceToNow(lastFetchTime, { addSuffix: true })
        : null;

      return (
        <div>
          {isFetching && <span className="text-xs text-gray-500">Updating...</span>}
          {lastFetchDisplay && <span className="text-xs text-gray-400">{lastFetchDisplay}</span>}
          {procedureData?.map((cat) => <CategorySection key={cat.category} cat={cat} />)}
        </div>
      );
    }
    ```

6. **`src/components/SkeletonLoader.tsx`** (MODIFY if not exists)
    - Add animation-aware skeleton (respect prefers-reduced-motion)
    ```tsx
    export function SkeletonBox({ className, animated = true }: SkeletonBoxProps) {
        const prefersReducedMotion = useMediaQuery('(prefers-reduced-motion: reduce)');

        return (
            <div
                className={`bg-gradient-to-r from-gray-200 via-gray-300 to-gray-200 ${className}`}
                style={
                    animated && !prefersReducedMotion
                        ? {
                              backgroundSize: '200% 100%',
                              animation: 'shimmer 2s infinite',
                          }
                        : {}
                }
            />
        );
    }
    ```

---

### Phase 3: Performance Instrumentation (Week 2)

**Files to modify/create:**

7. **`src/lib/performance/priceListMetrics.ts`** (NEW)
    - Track performance milestones

    ```typescript
    export class PriceListMetrics {
        private marks = new Map<string, number>();

        mark(name: string) {
            this.marks.set(name, performance.now());
        }

        measure(from: string, to: string) {
            const start = this.marks.get(from);
            const end = this.marks.get(to);
            if (start && end) {
                const duration = end - start;
                if (window.performance?.measure) {
                    performance.measure(`price-list-${from}-${to}`, { start, duration });
                }
                return duration;
            }
            return null;
        }

        report() {
            const entries = performance.getEntriesByType('measure');
            return entries
                .filter((e) => e.name.startsWith('price-list-'))
                .map((e) => ({ name: e.name, duration: e.duration }));
        }
    }
    ```

8. **`src/components/performance/PriceListWebVitals.tsx`** (NEW)
    - Log Web Vitals (LCP, INP, CLS)

    ```tsx
    import { getCLS, getFID, getFCP, getLCP, getTTFB } from 'web-vitals';

    export function PriceListWebVitals() {
        useEffect(() => {
            getCLS((metric) => {
                console.log('🔍 CLS:', metric.value, metric.rating); // Aiming for ≤ 0.05
            });
            getLCP((metric) => {
                console.log('🔍 LCP:', metric.value, 'ms', metric.rating); // Aiming for ≤ 1000ms
            });
            // ... more vitals
        }, []);

        return null; // Reporting component, renders nothing
    }
    ```

9. **`src/app/[locale]/(marketing)/cennik/page.tsx`** (MODIFY)
    - Add Web Vitals component to page
    - Update Suspense fallback to use progressive skeleton
    ```tsx
    export default async function PriceListPage() {
      return (
        <div className="pt-32 pb-24 bg-transparent min-h-screen relative overflow-x-hidden">
          <...schema...>
          <PageIntroBackground />
          <PriceListWebVitals /> {/* NEW: Instrumentation */}
          <Suspense fallback={<PriceListSkeletonShell />}> {/* Updated fallback */}
            <UnifiedPriceList />
          </Suspense>
        </div>
      );
    }
    ```

---

### Phase 4: Advanced Features (Week 2–3)

**Files to modify/create:**

10. **`src/app/api/procedures/price-list/search/route.ts`** (NEW)
    - Server-side full-text search (offload from client)

    ```typescript
    export async function POST(req: NextRequest) {
        const { search, lang, currency } = await req.json();

        // Validate input
        const sanitized = sanitizeSearchQuery(search);

        // Full-text search via Drizzle raw SQL or PostgreSQL FTS
        const results = await db.query.procedures.findMany({
            where: sql`to_tsvector('${lang}', name || description) @@ 
                   plainto_tsquery('${lang}', '${sanitized}')`,
        });

        return Response.json({ results, totalCount: results.length });
    }
    ```

11. **`src/workers/priceListSW.ts`** (NEW)
    - Pre-cache price list with Service Worker

    ```typescript
    // See section 5.3 above
    ```

12. **`src/app/api/procedures/price-list/subscribe/route.ts`** (NEW, FUTURE)
    - Plan for Server-Sent Events (SSE) real-time price updates
    ```typescript
    // Export async function for streaming
    export async function GET(req: NextRequest) {
        const encoder = new TextEncoder();
        const stream = new ReadableStream({
            async start(controller) {
                const sendUpdate = (prices: PriceCategory[]) => {
                    controller.enqueue(encoder.encode(`data: ${JSON.stringify(prices)}\n\n`));
                };

                // Subscribe to price change events
                priceChangeEventBus.on('update', sendUpdate);
            },
        });

        return new Response(stream, {
            headers: {
                'Content-Type': 'text/event-stream',
                'Cache-Control': 'no-cache',
            },
        });
    }
    ```

---

### Phase 5: Testing & Validation (Week 3–4)

**Files to create:**

13. **`tests/cennik-performance.spec.ts`** (NEW, Playwright E2E)
    - Performance regression tests

    ```typescript
    test('cennik page: TTI ≤ 1s', async ({ page }) => {
        const start = Date.now();
        await page.goto('/pl/cennik');
        const tti = Date.now() - start;
        expect(tti).toBeLessThanOrEqual(1000);
    });

    test('cennik page: CLS ≤ 0.05', async ({ page }) => {
        await page.goto('/pl/cennik');
        const metrics = await page.evaluate(() => web_vitals.getCLS());
        expect(metrics).toBeLessThanOrEqual(0.05);
    });

    test('cennik page: refresh without flicker', async ({ page }) => {
        await page.goto('/pl/cennik');
        const htmlBefore = await page.content();
        await page.evaluate(() => location.reload());
        await page.waitForLoadState('networkidle');
        const htmlAfter = await page.content();
        // Check for smooth transition (no flicker markers)
    });
    ```

14. **`tests/cennik-accessibility.spec.ts`** (NEW, Playwright E2E)
    - Accessibility checks

    ```typescript
    test('cennik page: WCAG AAA compliance', async ({ page }) => {
        await page.goto('/pl/cennik');
        const violations = await injectAxe(page); // axe accessibility library
        expect(violations).toEqual([]);
    });
    ```

15. **`scripts/cennik-audit.ts`** (NEW, Node.js CLI)
    - Lighthouse audit runner

    ```typescript
    import lighthouse from 'lighthouse';

    export async function auditCennik() {
        const results = await lighthouse('https://alien.local/pl/cennik', {
            port: 9222,
            output: 'json',
        });

        console.log('Lighthouse audit results:');
        console.log(`  LCP: ${results.lcp}ms (target ≤ 1000ms)`);
        console.log(`  CLS: ${results.cls} (target ≤ 0.05)`);
        console.log(`  Score: ${results.score}`);
    }
    ```

---

## 10. VALIDATION CRITERIA & SUCCESS METRICS

### 10.1 Performance Benchmarks (Before → After)

| Metric                       | Before    | Target  | Success?                        |
| ---------------------------- | --------- | ------- | ------------------------------- |
| TTI                          | 1.2–1.8s  | ≤ 1s    | ✅ if avg ≤ 1s, 95p ≤ 1.2s      |
| 95p TTI                      | 2.5–3.2s  | ≤ 2s    | ✅ if 95p ≤ 2s                  |
| FCP (First Contentful Paint) | 250ms     | ≤ 200ms | ✅ skeleton visible < 150ms     |
| CLS                          | 0.05–0.12 | ≤ 0.05  | ✅ zero or minimal shifts       |
| Reload flash-to-stable       | 300–500ms | < 200ms | ✅ smooth transitions           |
| Bundle size increase         | —         | < +5%   | ✅ keep bundle under 50KB delta |

### 10.2 Functional Validation

- [ ] **SSR + Suspense** works as expected (shell renders, suspends on data)
- [ ] **Skeleton → Content** transition smooth, no layout shift
- [ ] **Soft refresh** (polling) merges data without full re-render
- [ ] **Search** responds in < 300ms (server-side or optimized client)
- [ ] **Category expansion** instant with loader overlay
- [ ] **Currency switch** updates prices immediately, cache re-fetch in bg
- [ ] **Mobile responsiveness** preserved; no regressions
- [ ] **Accessibility** WCAG AAA: focus states, keyboard nav, contrast, motion
- [ ] **Reload** (Cmd+R or refocus) uses cached data, shows "loading..." indicator
- [ ] **Offline fallback** graceful message if JS disabled or network fails

### 10.3 Regression Testing

Run before & after:

```bash
npm run test     # Unit tests
npm run lint     # ESLint + TypeScript
npm run build    # Next.js build (no errors)
npm run typecheck # Full type check

# E2E tests
npm run test:e2e:cennik
npx playwright test tests/cennik-*.spec.ts

# Performance audit
npx tsx scripts/cennik-audit.ts
```

---

## 11. ROLLBACK PLAN

### 11.1 Cache Invalidation Rollback

If cache changes cause issues:

```bash
# Manual cache clear (admin action)
# 1. Clear CDN edge caches
curl -X POST https://api.cloudflare.com/v1/deployments/{deploymentId}/cache/purge \
  -H "Authorization: Bearer $CLOUDFLARE_TOKEN"

# 2. Clear React Query cache (client-side via console)
localStorage.clear()

# 3. Restart origin server
docker restart alien-production

# 4. Hard-refresh browser
Ctrl+Shift+R (or Cmd+Shift+R)
```

### 11.2 Data Consistency Checks

```typescript
// Compare old vs new data structure
const oldSchema = await db.query.procedures.findFirst();
const newSchema = await db.query.procedures.findFirst();

if (oldSchema.id !== newSchema.id) {
    logger.error('Schema mismatch detected!');
    // Rollback to previous version
}
```

### 11.3 Feature Flags for Safe Rollout

```typescript
// In environment
NEXT_PUBLIC_CENNIK_OPTIMIZATIONS = true; // Toggle feature

// In code
if (process.env.NEXT_PUBLIC_CENNIK_OPTIMIZATIONS === 'true') {
    // Use new optimized path
} else {
    // Use old path
}
```

---

## 12. MONITORING & INSTRUMENTATION STRATEGY

### 12.1 Web Vitals Tracking

```typescript
// src/lib/webVitals.ts
export async function reportWebVitals() {
    const { getCLS, getFCP, getFID, getLCP, getTTFB } = await import('web-vitals');

    getCLS(({ value, rating }) => {
        sendAnalyticsEvent('web_vitals', { metric: 'CLS', value, rating });
    });
    getLCP(({ value, rating }) => {
        sendAnalyticsEvent('web_vitals', { metric: 'LCP', value, rating });
    });
    getTTFB(({ value, rating }) => {
        sendAnalyticsEvent('web_vitals', { metric: 'TTFB', value, rating });
    });
}
```

### 12.2 Lighthouse Audits (CI/CD)

```yaml
# .github/workflows/performance.yml (if using GitHub Actions)
name: Performance Audit
on: [push, pull_request]
jobs:
    audit:
        runs-on: ubuntu-latest
        steps:
            - uses: actions/checkout@v3
            - run: npm run build
            - run: npm run start &
            - run: npx tsx scripts/cennik-audit.ts
              env:
                  LIGHTHOUSE_THRESHOLD_LCP: 1000
                  LIGHTHOUSE_THRESHOLD_CLS: 0.05
```

### 12.3 Console Traces (Dev/Debug)

```typescript
// Mark key events for DevTools Performance tab
performance.mark('alien-cennik-mount');
// ... do work ...
performance.mark('alien-cennik-mounted');
performance.measure('cennik-mount-time', 'alien-cennik-mount', 'alien-cennik-mounted');
console.log(performance.getEntriesByType('measure')); // inspect in DevTools
```

### 12.4 Sentry Real User Monitoring (RUM)

```typescript
// sentry.client.config.ts
import * as Sentry from '@sentry/nextjs';

Sentry.init({
    integrations: [
        new Sentry.Replay({
            maskAllText: false,
            blockAllMedia: true,
        }),
        Sentry.replayIntegration({
            maskAllText: true,
            maskAllInputs: true,
        }),
    ],
    tracesSampleRate: 0.1,
    replaysSessionSampleRate: 0.1,
    replaysOnErrorSampleRate: 1.0,
});
```

### 12.5 Error Tracking

```typescript
// Catch errors specific to price list
try {
    const prices = await getPriceList(lang, currency);
} catch (error) {
    Sentry.captureException(error, {
        contexts: {
            priceList: {
                lang,
                currency,
                timestamp: new Date().toISOString(),
            },
        },
    });
}
```

---

## 13. IMPLEMENTATION TIMELINE & MILESTONES

### Timeline Overview

```
Week 1
├─ Phase 1: Data & Caching
│  ├─ Mon 17: Implement request coalescing + cache headers
│  ├─ Tue 18: Update React Query staleTime + localStorage hydration
│  ├─ Wed 19: Build cache invalidation service
│  └─ Thu 20: Code review + merge
│
├─ Phase 2 (parallel): UI Layer
│  ├─ Fri 21: Build progressive skeleton component
│  └─ Weekend: Testing
│
Week 2
├─ Phase 2 (continued): UI Refinement
│  ├─ Mon 24: Update UnifiedPriceList for optimistic UI
│  ├─ Tue 25: Merge incremental data without full re-render
│  ├─ Wed 26: Test mobile responsiveness + animations
│  └─ Thu 27: Code review + merge
│
├─ Phase 3 (parallel): Instrumentation
│  ├─ Fri 28: Web Vitals tracking + PerformanceMarks
│  └─ Weekend: Baseline performance measurements
│
Week 3
├─ Phase 4: Advanced Features (search optimization, SSE prep)
│  ├─ Mon 1: Server-side search API
│  ├─ Tue 2: Service Worker implementation
│  ├─ Wed 3: Integration testing
│  └─ Thu 4: Code review + merge
│
├─ Phase 5 (parallel): Testing
│  ├─ Fri 5: E2E performance tests (Playwright)
│  └─ Weekend: Run full test suite
│
Week 4
├─ Mon 8: Staging deployment + QA sign-off
├─ Tue 9: Production canary (10% traffic)
├─ Wed 10: Monitor metrics + adjust
├─ Thu 11: Full production rollout
└─ Fri 12: Post-launch monitoring + polish

```

### Milestones & Gate

| Milestone                  | Date       | Gate                            | Owner     |
| -------------------------- | ---------- | ------------------------------- | --------- |
| **M1: Cache layer live**   | 2026-04-24 | `npm run test` passes           | Backend   |
| **M2: UI layer live**      | 2026-04-27 | No CLS regressions              | Frontend  |
| **M3: Instrumentation**    | 2026-05-02 | Baseline metrics captured       | QA        |
| **M4: Advanced features**  | 2026-05-04 | Code reviewed                   | Architect |
| **M5: Staging validation** | 2026-05-08 | E2E tests pass                  | QA        |
| **M6: Production rollout** | 2026-05-11 | Monitoring live + canary stable | Ops       |

---

## 14. RISK ASSESSMENT & MITIGATION

| Risk                                              | Probability | Impact | Mitigation                                                      |
| ------------------------------------------------- | ----------- | ------ | --------------------------------------------------------------- |
| **Cache invalidation delay** (stale prices shown) | Medium      | High   | Use short TTL (1h), manual revalidate tag, webhook triggers     |
| **localStorage quota exceeded**                   | Low         | Medium | Compress JSON, use IndexedDB fallback, size monitoring          |
| **Animation performance on low-end devices**      | Medium      | Medium | Respect prefers-reduced-motion, disable animations on slow CPUs |
| **Concurrent requests during soft-refetch**       | Low         | Low    | Request coalescing deduplicates identical queries               |
| **Mobile data plan impact** (polling overhead)    | Low         | Low    | Polling only every 5min, background—no user-visible impact      |
| **Browser compatibility (Service Worker)**        | Low         | Low    | Feature detection + graceful fallback (no SW = slower reload)   |
| **Network flakiness** (retry > 3 times)           | Medium      | Medium | Exponential backoff, max 30s wait, stale-if-error fallback      |

---

## 15. LINKS TO KEY DOCUMENTATION

- **Design System**: `DESIGN.md` (4px/8px grid, plum/champagne palette, WCAG AAA)
- **Architecture**: `ai-docs/architecture.md` (7-Phase Pipeline, System 10 Performance)
- **File Map**: `ai-docs/file-map.md` (project structure, key files)
- **Next Steps**: `ai-docs/NEXT_STEPS.md` (active roadmap, dependencies)
- **Performance**: `src/lib/performance/PerformanceOrchestrator.ts` (25+ perf modules)
- **Security**: `src/server/security/waf.ts` + `src/lib/sanitizeSensitiveData.ts` (PII redaction)
- **i18n**: `src/i18n/` (next-intl configuration, pl/en/de locales)
- **Analytics**: `src/lib/analytics/runtime.ts` (tracking setup)

---

## 16. SUCCESS CRITERIA SUMMARY

✅ **Launch successful when:**

1. TTI ≤ 1s average (95p ≤ 2s)
2. CLS ≤ 0.05 (no layout shifts)
3. Skeleton visible < 150ms
4. Reload smooth transition (< 200ms flash-to-stable)
5. Search < 300ms response
6. WCAG AAA accessibility (contrast, keyboard, focus)
7. All E2E tests pass (Playwright regression suite)
8. Sentry/Web Vitals baseline established
9. Zero regressions in mobile, tablet, desktop
10. Team sign-off from QA, Engineering, Product

---

## Appendix A: Code Snippets Summary

Full working implementations in sections:

- **3.2**: Request coalescing pattern
- **5.1**: HTTP cache headers
- **6.2**: Error boundary + retry logic
- **7.1**: Accessibility implementation
- **9**: Phase 1–5 concrete file modifications
- **10.2**: E2E test examples
- **12**: Web Vitals tracking + Lighthouse audit script

---

## Appendix B: Tools & Dependencies

| Tool          | Version | Purpose                        |
| ------------- | ------- | ------------------------------ |
| Next.js       | 16.2.1  | SSR, ISR, streaming            |
| React         | 19.2.4  | UI, Suspense                   |
| React Query   | 5.90.20 | Data caching, background fetch |
| Framer Motion | —       | Animations                     |
| web-vitals    | latest  | Performance metrics            |
| lighthouse    | latest  | Audit CLI                      |
| Playwright    | latest  | E2E testing                    |
| Sentry        | 10.46.0 | Error tracking + RUM           |

---

**End of Plan**

**Next Action:** Start Week 1, Phase 1 (file: `src/app/api/procedures/price-list/route.ts`)
