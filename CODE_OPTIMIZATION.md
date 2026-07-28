# ALIEN Platform Code Optimization Report

**Date:** 2026-03-16  
**Platform:** ALIEN Luxury Medical Platform  
**Scope:** Full codebase analysis for optimization opportunities

---

## Executive Summary

This document outlines comprehensive code optimization opportunities identified across the ALIEN platform. The analysis covers frontend components, backend APIs, database queries, dependencies, caching strategies, and performance patterns. All optimizations maintain backward compatibility and preserve the premium visual effects and UX elements.

---

## Recent Updates (2026-03-16)

### ✅ Completed Extractions

| Component                 | Status       | Commit     | Notes                                                    |
| ------------------------- | ------------ | ---------- | -------------------------------------------------------- |
| `adminApi.ts`             | ✅ COMPLETED | `cf54a3da` | Extracted into modular directory structure               |
| `authService.ts`          | ✅ COMPLETED | `3cfc5be4` | Modular auth core with session/tokens/passwords/webauthn |
| Password Policy           | ✅ COMPLETED | `f90959bb` | NIST SP 800-63B compliance                               |
| Audit Sanitizer           | ✅ COMPLETED | `d677b912` | PII redaction enhancements                               |
| JWT Secret                | ✅ COMPLETED | `24ee4e83` | Secure fallback, startup validation                      |
| Performance Optimizations | ✅ COMPLETED | `717dbf33` | Critical rendering, lazy loading, LCP/FCP improvements   |

### 📦 New Performance Infrastructure

- `src/lib/performance/idleLoad.ts` — Idle-time lazy loading
- `src/components/performance/CriticalSection.tsx` — Critical above-the-fold content
- `src/components/performance/LandingPreloadHints.tsx` — Resource preload hints
- `src/components/performance/WebVitalsMonitor.tsx` — Core Web Vitals monitoring

---

## 1. Frontend Performance Optimizations

### 1.1 React Component Optimization

#### Issue: Excessive useEffect Usage

**Location:** Multiple components across `src/components/`

**Current Implementation:**
The codebase contains 200+ `useEffect` hooks, many of which lack proper dependency arrays or could be optimized.

**Impact:** Potential unnecessary re-renders, memory leaks, and performance degradation.

**Recommended Optimization:**

```typescript
// Before (problematic pattern)
useEffect(() => {
    loadData();
});

// After (optimized pattern)
useEffect(() => {
    loadData();
}, []); // Empty deps if run once

// Or use useCallback for function stability
const loadData = useCallback(async () => {
    // fetch logic
}, [dependency]);

useEffect(() => {
    loadData();
}, [loadData]);
```

**Priority:** Medium  
**Effort:** Medium

---

#### Issue: JSON.stringify in Dependency Arrays

**Location:** `src/components/admin/StaffManager.tsx`

**Current Implementation:**

```typescript
const hasChanges = JSON.stringify(staff) !== JSON.stringify(originalStaff);
```

**Impact:** Creates new objects on every render, causing unnecessary effect triggers.

**Recommended Optimization:**

```typescript
// Use deep comparison utility
import { deepEqual } from '@/lib/deepEqual';

const hasChanges = !deepEqual(staff, originalStaff);

// Or use useMemo for derived state
const staffHash = useMemo(() => computeHash(staff), [staff]);
const originalHash = useMemo(() => computeHash(originalStaff), [originalStaff]);
const hasChanges = staffHash !== originalHash;
```

**Priority:** High  
**Effort:** Low

**Implementation Status (2026-03-15):** ✅ Implemented

- Replaced direct `JSON.stringify` equality checks with stable JSON-aware comparison helpers.
- Updated files:
    - `src/components/admin/StaffManager.tsx`
- Current pattern uses `areJsonValuesEqual(...)` and avoids render-time stringify comparisons in change detection.

---

#### Issue: Missing Memoization in Large Components

**Location:** `src/components/Pricing.tsx`, `src/components/StaffCarousel.tsx`

**Current Implementation:**
Large data transformations happening in render body.

**Recommended Optimization:**

```typescript
// Use useMemo for expensive computations
const sortedProcedures = useMemo(() => {
    return procedures.filter((p) => p.isActive).sort((a, b) => a.price - b.price);
}, [procedures]);

// Use useCallback for event handlers passed to children
const handleProcedureClick = useCallback((procedure: Procedure) => {
    setSelectedProcedure(procedure);
}, []);
```

**Priority:** Medium  
**Effort:** Low

**Implementation Status (2026-03-15):** ✅ Implemented

- Replaced raw `console.log/warn/error` calls in active production admin flows with structured client logger calls.
- Added debug-level structured logging for upload diagnostics instead of direct console output.
- Updated files:
    - `src/components/admin/ProceduresManager.tsx`
    - `src/app/[locale]/(admin)/admin/news/create/page.tsx`

---

### 1.2 Image Optimization

#### Current Implementation (Already Optimized)

The platform already has comprehensive image optimization:

- Sharp-based optimization API at `/api/optimize-image`
- WebP/AVIF support with JPEG fallback
- Responsive images via `ResponsiveImage.tsx` and `ProgressiveImage.tsx`
- CDN integration with Cloudflare R2

**Recommendation:** Continue using existing patterns; ensure all new images use the `<ResponsiveImage />` component.

---

### 1.3 Bundle Size Optimization

#### Issue: Heavy Dependencies Not Fully Lazy-Loaded

**Location:** `src/components/3d/`, `src/components/PrismWebGLBackground.tsx`

**Current Implementation:**
Three.js and @react-three/fiber are imported statically in some components.

**Recommended Optimization:**

```typescript
// Already implemented - verify usage
import dynamic from 'next/dynamic';

const PremiumBackground = dynamic(
    () => import('@/components/3d/PremiumBackground'),
    {
        ssr: false,
        loading: () => <PremiumBackgroundFallback />
    }
);
```

**Status:** ✅ Already optimized - verify all 3D components follow this pattern.

---

## 2. Backend/API Optimizations

### 2.1 API Route Performance

#### Issue: Large Chatbot Route

**Location:** `src/app/api/chatbot/message/route.ts` (35,513 chars)

**Impact:** Large route handlers can hit Cloudflare function size limits and increase cold start times.

**Recommended Optimization:**

1. **Extract chatbot logic to service layer:**

```typescript
// src/server/services/chatbotService.ts
export class ChatbotService {
    async processMessage(input: ChatMessage): Promise<ChatResponse> {
        // Business logic here
    }

    async validateSession(sessionId: string): Promise<boolean> {
        // Session validation
    }
}
```

1. **Use route handlers only for request/response handling:**

```typescript
// route.ts - should only handle HTTP concerns
export async function POST(request: NextRequest) {
    const body = await request.json();
    const response = await chatbotService.processMessage(body);
    return NextResponse.json(response);
}
```

**Priority:** High  
**Effort:** Medium

---

#### Issue: Analytics Dashboard Endpoint

**Location:** `src/app/api/dashboard/analytics/route.ts` (40,641 chars)

**Impact:** Large endpoint with complex aggregations may cause slow response times.

**Recommended Optimization:**

1. **Implement query result caching:**

```typescript
const CACHE_TTL = 300; // 5 minutes

export async function GET(request: NextRequest) {
    const cacheKey = `analytics:${request.url}`;
    const cached = await cache.get(cacheKey);

    if (cached && !isStale(cached)) {
        return NextResponse.json(cached.data);
    }

    const data = await fetchAnalyticsData();
    await cache.set(cacheKey, data, CACHE_TTL);

    return NextResponse.json(data);
}
```

1. **Add pagination for large datasets:**

```typescript
export async function GET(request: NextRequest) {
    const { page, limit } = getPaginationParams(request);
    const offset = (page - 1) * limit;

    const data = await db.query.analytics.findMany({
        limit,
        offset,
        // ... ordering and filtering
    });

    return NextResponse.json({
        data,
        pagination: { page, limit, total },
    });
}
```

**Priority:** High  
**Effort:** Medium

---

### 2.2 Database Query Optimization

#### Issue: Potential N+1 Queries

**Location:** Various repository files

**Recommended Pattern:**

```typescript
// Before - N+1 query
const staff = await db.query.staff.findMany();
for (const s of staff) {
    const procedures = await db.query.procedures.findMany({
        where: eq(procedures.staffId, s.id),
    });
}

// After - Single query with JOIN
const staffWithProcedures = await db.query.staff.findMany({
    with: {
        procedures: true,
    },
});
```

**Priority:** High  
**Effort:** Medium

---

#### Issue: Missing Database Indexes

**Location:** `src/db/schema.ts`

**Current Indexes Found:**

- `staff_order_idx`, `staff_active_idx`, `staff_is_doctor_idx`, `staff_slug_idx`
- `news_slug_idx`, `news_published_idx`

**Recommended Additions:**

```typescript
// In schema.ts - add composite indexes for common query patterns
export const bookings = pgTable(
    'bookings',
    {
        // ... columns
    },
    (table) => ({
        staffDateIdx: index('bookings_staff_date_idx').on(table.staffId, table.bookingDate),
        statusIdx: index('bookings_status_idx').on(table.status),
        patientStatusIdx: index('bookings_patient_status_idx').on(table.patientId, table.status),
    })
);
```

**Priority:** High  
**Effort:** Low

**Implementation Status (2026-03-15):** ✅ Implemented

Added in `src/db/schema.ts`:

- `bookings_staff_date_time_idx` on `(staff_id, booking_date, booking_time)`
- `bookings_date_status_idx` on `(booking_date, status)`
- `patient_bookings_patient_date_idx` on `(patient_id, booking_date)`
- `patient_bookings_patient_status_idx` on `(patient_id, status)`

Migration script added:

- `scripts/add-booking-composite-indexes.sql` (idempotent `CREATE INDEX IF NOT EXISTS` statements)

---

### 2.3 Authentication/Authorization Optimization

#### Issue: Repeated Auth Checks

**Location:** Multiple API routes

**Current Pattern:**

```typescript
// Repeated in each route
const session = await getSession(request);
if (!session) {
    return NextResponse.json({ error: 'Unauthorized' }, { status: 401 });
}
```

**Recommended Optimization:**

```typescript
// src/app/api/_lib/authMiddleware.ts
export async function withAuth(request: NextRequest, handler: AuthenticatedHandler) {
    const session = await getSession(request);
    if (!session) {
        return NextResponse.json({ error: 'Unauthorized' }, { status: 401 });
    }
    return handler(request, session);
}

// Usage in routes
export const GET = withAuth(request, async (req, session) => {
    // Authenticated logic
});
```

**Priority:** Medium  
**Effort:** Medium

---

## 3. Caching Strategy Enhancements

### 3.1 Static Content Caching

**Current Implementation (Good):**

- Immutable assets: `max-age=31536000, immutable`
- Public SWR long: `max-age=86400, s-maxage=604800`
- Semi-dynamic: `max-age=300, s-maxage=3600`

**Recommendations:**

1. **Add stale-while-revalidate for static pages:**

```typescript
// src/app/api/procedures/route.ts
export async function GET() {
    const procedures = await getProcedures();

    return NextResponse.json(procedures, {
        headers: {
            'Cache-Control': 'public, max-age=300, s-maxage=3600, stale-while-revalidate=86400',
        },
    });
}
```

1. **Implement Redis caching for dynamic data:**

```typescript
// src/lib/cache/redis.ts
import { Redis } from '@upstash/redis';

const redis = new Redis({
    url: process.env.REDIS_URL!,
    token: process.env.REDIS_TOKEN!,
});

export async function getCachedData<T>(
    key: string,
    fetcher: () => Promise<T>,
    ttl: number
): Promise<T> {
    const cached = await redis.get<T>(key);
    if (cached) return cached;

    const data = await fetcher();
    await redis.set(key, data, { ex: ttl });
    return data;
}
```

**Priority:** Medium  
**Effort:** Medium

---

### 3.2 API Response Caching

**Location:** Heavy read endpoints like `/api/procedures`, `/api/news`, `/api/staff`

**Recommended Implementation:**

```typescript
// src/app/api/procedures/route.ts
export const dynamic = 'force-dynamic';

export async function GET(request: NextRequest) {
    const { searchParams } = new URL(request.url);
    const cacheKey = `procedures:${searchParams.toString()}`;

    // Try cache first
    const cached = await getCachedProcedureList(cacheKey);
    if (cached) return NextResponse.json(cached);

    // Fetch and cache
    const procedures = await fetchProcedures(searchParams);
    await setCachedProcedureList(cacheKey, procedures, 300);

    return NextResponse.json(procedures);
}
```

**Priority:** High  
**Effort:** Medium

---

## 4. Memory & Performance Monitoring

### 4.1 Long Task Observer

**Current Implementation:**
`src/lib/performance/longTaskObserver.ts` already monitors main thread blocking.

**Recommendations:**

1. **Add Core Web Vitals tracking:**

```typescript
// src/lib/performance/webVitals.ts
import { onCLS, onFID, onLCP } from 'web-vitals';

export function reportWebVitals(metric: Metric) {
    // Send to analytics
    sendToAnalytics({
        name: metric.name,
        value: metric.value,
        id: metric.id,
    });
}
```

1. **Add memory monitoring:**

```typescript
// Monitor memory in development
if (process.env.NODE_ENV === 'development') {
    const interval = setInterval(() => {
        const memory = (performance as any).memory;
        if (memory && memory.usedJSHeapSize > memory.jsHeapSizeLimit * 0.9) {
            console.warn('Memory usage high:', memory.usedJSHeapSize / memory.jsHeapSizeLimit);
        }
    }, 30000);
}
```

**Priority:** Low  
**Effort:** Low

---

### 4.2 Console Usage in Production

**Location:** Found 42 occurrences of console.log/warn/error

**Impact:** May leak information in production; affects performance.

**Recommendations:**

1. **Replace with structured logger:**

```typescript
// Before
console.error('Failed to load:', error);

// After
import { log } from '@/lib/logger';
log.error('Failed to load', { error, route: '/api/data' });
```

1. **Add debug flag:**

```typescript
const DEBUG = process.env.NEXT_DEBUG === 'true';

if (DEBUG) {
    console.log('Debug info:', data);
}
```

**Priority:** Medium  
**Effort:** Low

**Implementation Status (2026-03-15):** ✅ Implemented (Repo-wide pass)

- Replaced remaining production `console.*` calls in application source with structured logger usage.
- Cleanup completed across active `src` production areas (components, hooks, contexts, utils, stores, and app client modules).
- Intentional logger internals remain in:
    - `src/lib/client-logger.ts`
    - `lib/logger.ts`

---

## 5. Dependency Analysis

### 5.1 Heavy Runtime Dependencies

**Current Heavy Dependencies:**

- Three.js + @react-three/fiber + @react-three/drei (3D rendering)
- AWS SDK (S3 operations)
- OpenTelemetry packages
- Stripe
- Full `pg` + Drizzle ORM

**Optimization Strategies:**

1. **Verify dynamic imports for heavy libraries:**

```typescript
// Good - already implemented
const PDFViewer = dynamic(() => import('@/components/documents/PDFViewer'), {
    ssr: false,
    loading: () => <Skeleton />
});
```

1. **Tree-shake AWS SDK:**

```typescript
// Import specific S3 commands instead of full SDK
import { S3Client, GetObjectCommand } from '@aws-sdk/client-s3';
```

**Status:** ✅ Largely optimized - verify new code follows pattern.

---

### 5.2 Potential Unused Dependencies

**Review Recommended:**

- `xterm` / `@xterm/*` - Terminal UI (may be for admin tools)
- `ssh2` / `node-ssh` - SSH operations
- `pdf-lib` - PDF generation (verify usage)
- `qrcode` - QR code generation (verify usage)

**Action:** Run dependency audit:

```bash
npm audit
npm dedupe
```

**Priority:** Low  
**Effort:** Low

---

## 6. Code Structure Improvements

### 6.1 Server vs Client Components

**Current Status:** Good - Platform follows Server Components by default pattern.

**Recommendations:**

1. **Verify admin components are properly marked:**

```typescript
// src/components/admin/SomeComponent.tsx
'use client'; // Add directive if contains hooks/interactivity
```

1. **Move data fetching to server components:**

```typescript
// Before - Client component fetches data
export default function Page() {
    const [data, setData] = useState();
    useEffect(() => { fetch('/api/data').then(setData); }, []);

// After - Server component fetches, client displays
export default async function Page() {
    const data = await fetch('/api/data').then(r => r.json());
    return <ClientComponent data={data} />;
}
```

**Priority:** Medium  
**Effort:** Medium

---

### 6.2 Duplicate Code Patterns

**Location:** Multiple admin components with similar data loading patterns

**Recommended Refactor:**

```typescript
// src/lib/useAdminData.ts
export function useAdminData<T>(endpoint: string, options?: UseQueryOptions<T>) {
    return useQuery({
        queryKey: [endpoint],
        queryFn: () => fetch(endpoint).then((r) => r.json()),
        ...options,
    });
}

// Usage in components
const { data, isLoading } = useAdminData('/api/dashboard/stats');
```

**Priority:** Medium  
**Effort:** Medium

---

## 7. Security & Validation

### 7.1 Input Validation

**Current Implementation:** Uses Zod for validation in most places.

**Recommendations:**

1. **Ensure all API routes validate input:**

```typescript
// src/app/api/bookings/route.ts
import { bookingSchema } from '@/server/validators/booking';

export async function POST(request: NextRequest) {
    const body = await request.json();
    const validated = bookingSchema.safeParse(body);

    if (!validated.success) {
        return NextResponse.json(
            { error: 'Validation failed', details: validated.error },
            { status: 400 }
        );
    }

    // Process validated data
}
```

1. **Add rate limiting to sensitive endpoints:**

```typescript
import { rateLimit } from '@/src/server/utils/rateLimit';

const limiter = rateLimit({
    interval: 60 * 1000, // 1 minute
    limit: 10, // 10 requests
});

export async function POST(request: NextRequest) {
    const { success } = await limiter.limit(request.ip!);
    if (!success) {
        return NextResponse.json({ error: 'Too many requests' }, { status: 429 });
    }
    // Process request
}
```

**Status:** ✅ Already implemented in many places - verify comprehensive coverage.

---

## 8. Specific Component Optimizations

### 8.1 LandingHeader.tsx (47,717 chars)

**Issues:**

- Large component file
- Multiple useEffect hooks

**Optimization:**

- Split into smaller sub-components:
    - `HeaderLogo.tsx`
    - `HeaderNavigation.tsx`
    - `HeaderMobileMenu.tsx`
    - `HeaderScrollObserver.tsx`

**Priority:** Low (maintenance)  
**Effort:** High

---

### 8.2 StaffModal.tsx (58,783 chars)

**Issues:**

- Very large modal component
- Multiple responsibilities

**Optimization:**

- Extract to smaller components:
    - `StaffBioSection.tsx`
    - `StaffProceduresList.tsx`
    - `StaffCertifications.tsx`
    - `StaffContactWidget.tsx`

**Priority:** Low (maintenance)  
**Effort:** High

---

### 8.3 Pricing.tsx (50,177 chars)

**Optimization Already Implemented:**

- Uses React Query for data fetching
- Has proper loading states

**Additional Optimization:**

- Add virtualization for large procedure lists:

```typescript
import { FixedSizeList } from 'react-window';

<FixedSizeList
    height={400}
    itemCount={procedures.length}
    itemSize={80}
>
    {({ index, style }) => (
        <ProcedureCard
            procedure={procedures[index]}
            style={style}
        />
    )}
</FixedSizeList>
```

**Priority:** Medium  
**Effort:** Medium

**Implementation Status (2026-03-16):** ✅ Implemented

- Added `@tanstack/react-virtual` for list virtualization across three components.
- **Pricing.tsx**: Categories with >20 items now use a virtualized item renderer (`VirtualizedCategoryItems`). Smaller categories retain Framer Motion animations.
- **BookingManager.tsx**: Desktop table rows are virtualized via padding-row technique when >50 bookings exist. Sticky thead preserved. Small lists render normally.
- **PatientContentManager.tsx**: Content items list is virtualized when >30 items. Dynamic measurement supports inline translation panel expansion.
- Reusable `VirtualizedList` component added at `src/components/ui/VirtualizedList.tsx`.

---

## 9. Infrastructure & Build Optimizations

### 9.1 Build Configuration

**Current Configuration:**

```json
{
    "scripts": {
        "build": "NODE_OPTIONS='--max-old-space-size=6144' next build"
    }
}
```

**Recommendations:**

1. **Add SWC minification:**

```typescript
// next.config.ts
module.exports = {
    swcMinify: true,
    // Already enabled by default in Next.js 15
};
```

1. **Enable experimental optimizations:**

```typescript
// next.config.ts
module.exports = {
    experimental: {
        optimizePackageImports: ['lucide-react', '@dnd-kit/core'],
    },
};
```

**Priority:** Low  
**Effort:** Low

---

### 9.2 TypeScript Optimization

**Current:** Strict mode enabled

**Recommendations:**

1. **Avoid `any` types:**

```typescript
// Before
const data: any = fetchData();

// After
interface ProcedureData {
    id: number;
    name: string;
    price: number;
}
const data: ProcedureData = fetchData();
```

1. **Use satisfies for type inference:**

```typescript
// Good - preserves literal types
const config = {
    maxRetries: 3,
} satisfies Record<string, number>;
```

**Priority:** Medium
**Effort:** Low

---

## 10. Summary of Priorities

| Priority   | Optimization            | Effort | Impact |
| ---------- | ----------------------- | ------ | ------ |
| **HIGH**   | JSON.stringify in deps  | Low    | High   |
| **HIGH**   | Database indexes        | Low    | High   |
| **HIGH**   | API response caching    | Medium | High   |
| **HIGH**   | Extract chatbot service | Medium | Medium |
| **MEDIUM** | Memoization             | Low    | Medium |
| **MEDIUM** | Auth middleware         | Medium | Medium |
| **MEDIUM** | Virtualization          | Medium | Medium |
| **LOW**    | Console cleanup         | Low    | Low    |
| **LOW**    | Component splitting     | High   | Low    |

---

## 11. Implementation Roadmap

### Phase 1: Quick Wins (1-2 days)

1. ✅ Fix JSON.stringify dependency issues
2. ✅ Add missing database indexes
3. ✅ Clean up console statements in production code
4. ✅ Add debug flag guards

### Phase 2: Performance (3-5 days)

1. ✅ Implement API response caching
2. ✅ Add Redis caching layer
3. ✅ Optimize chatbot route
4. ✅ Add virtualization to large lists

**Implementation Status (2026-03-16):** ✅ Completed

- Added distributed API response caching (L1 memory + L2 Redis) to heavy analytics reads in:
    - `src/app/api/dashboard/analytics/route.ts`
- Standardized chatbot config access through cached service layer and reduced repeated DB reads in:
    - `src/server/services/chatbot/chatbotService.ts`
    - `src/app/api/chatbot/status/route.ts`
    - `src/app/api/ai/huggingface-core.ts`
- Added chatbot cache invalidation on config updates:
    - `src/app/api/chatbot/config/route.ts`
    - `src/lib/cache/invalidation.ts`

### Phase 3: Architecture (1-2 weeks)

1. Extract large componentsx
2. Implement auth middleware pattern
3. Add comprehensive monitoring
4. Review and optimize data fetching patterns

---

## 12. Verification Checklist

After implementing optimizations, verify:

- [ ] `npm run typecheck` passes
- [ ] `npm run lint` passes
- [ ] `npm run build` succeeds
- [ ] Lighthouse score ≥ 90
- [ ] No console errors in production
- [ ] Bundle size analysis shows improvement
- [ ] API response times improved
- [ ] All premium visual effects functional

---

## Appendix: Key Files Reference

| File                        | Purpose                     |
| --------------------------- | --------------------------- |
| `src/db/schema.ts`          | Database schema and indexes |
| `lib/logger.ts`             | Structured logging          |
| `lib/withErrorHandling.ts`  | API error handling          |
| `src/lib/cache/policies.ts` | Cache control policies      |
| `middleware.ts`             | Request processing          |
| `src/server/services/*.ts`  | Business logic layer        |
| `src/app/api/*/route.ts`    | API endpoints               |

---

_Document generated: 2026-03-15_
_Platform version: 0.0.0_
_Next.js: 15.5.4 | React: 19.2.4_
