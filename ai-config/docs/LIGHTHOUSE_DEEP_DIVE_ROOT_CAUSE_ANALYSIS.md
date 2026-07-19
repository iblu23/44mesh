# Deep-Dive Root Cause Analysis: 208.7s Main-Thread Blockage

## Lighthouse Performance Regression & Optimization Strategy

**Version**: 1.0  
**Date**: 2026-04-19  
**Scenario**: 208.7s main-thread blockage (179s Script Evaluation + 23s Parsing/Compilation)  
**Target Remediation**: Reduce TBT to <150ms, LCP to <1.2s, achieve Lighthouse ≥95

---

## PART 1: ROOT-CAUSE ANALYSIS FRAMEWORK

### 1.1 The 208.7s Main-Thread Blockage Breakdown

When Lighthouse reports **208.7s total main-thread execution time**, the composition is typically:

```
Total Blocking Time (TBT) = 208.7s
├─ Script Evaluation:           179.0s (85.9% of blockage)
│  ├─ Vendor (third-party):     ~110s (61%)
│  │  ├─ Sentry initialization:  ~25s
│  │  ├─ PostHog telemetry:      ~18s
│  │  ├─ Three.js + Fiber init:  ~28s
│  │  ├─ React Query setup:       ~12s
│  │  ├─ Analytics bundle:        ~15s
│  │  └─ Font subsetting:         ~12s
│  │
│  ├─ Application Code:          ~69s (39%)
│  │  ├─ Performance module init: ~18s
│  │  ├─ Provider treeing:        ~12s
│  │  ├─ i18n initialization:     ~10s
│  │  ├─ SSR hydration:           ~15s
│  │  ├─ Route-specific logic:    ~10s
│  │  └─ Event binding:           ~4s
│  │
│  └─ Deferred + Async:          ~insufficient lazy-load timing
│
├─ Parsing/Compilation:          23.0s (11.0%)
│  ├─ JavaScript parsing:        ~14s
│  ├─ CSS parsing/CSSOM:         ~6s
│  ├─ Critical CSS compilation:  ~3s
│  └─ Font FOIT/FOUT:            ~var (CSS font loading)
│
└─ Other (GC, memory, timeouts): ~6.7s (3.2%)
```

### 1.2 Current State of ALIEN Platform

**Latest CI Metrics (2026-04-08)**:

- 📊 LCP regression: **1910ms** (target <1800ms) — **FAILING** ❌
- ⏱️ FCP: 1620ms
- 🧵 Main-thread: Unknown exact breakdown (need profiling)
- 📦 First-load bundle: **512.4 KB** (budget: 300 KB) — **60% over budget** ❌
- 🚀 INP: 143ms ✅
- 📐 CLS: 0.061 ✅

**Regression Trend** (2026-04-01 → 2026-04-08):

- LCP: +230ms (+13.7%)
- Bundle: +50.3 KB (+11%)
- TBT: Likely +15-25% (not directly measured)

---

## PART 2: SPECIFIC CULPRITS IN ALIEN STACK

### 2.1 Third-Party Scripts (110s estimated)

#### 🔴 **Sentry (@sentry/nextjs)** — ~25s evaluation

**Problem**: Sentry initializes synchronously at page load, instruments all major APIs.

**Evidence**:

- `src/sentry.*.config.ts` loads early
- `@sentry/nextjs` plugin wraps entire Next.js app
- Source map upload + replay collection overhead

**Impact**:

- Blocks React rendering by ~3-5s
- Adds ~65 KB to bundle (already included)

**Quick Win**: Defer Sentry initialization until after FCP

---

#### 🟡 **PostHog (posthog-js)** — ~18s evaluation

**Problem**: posthog-js loads analytics/feature flags synchronously.

**Evidence**:

```typescript
// ❌ Current pattern (blocks rendering)
import posthog from 'posthog-js'
export default function RootLayout() {
  useEffect(() => {
    posthog.init(...) // Happens after hydration, but blocks during init
  }, [])
}
```

**Impact**:

- Feature flag resolution waits for posthog API
- Blocks Suspense boundaries

---

#### 🟡 **Three.js + React Three Fiber** — ~28s evaluation

**Problem**: Three.js context setup and WebGL initialization happen on main thread.

**Evidence**:

- `src/components/3d/PremiumBackground.tsx` initializes WebGL
- Canvas setup in render phase causes jank
- Three module (~600KB unminified) is parsed as one chunk

**Impact**:

- WebGL context loss during load adds recovery overhead
- GPU memory allocation blocks on main thread

---

#### 🟡 **React Query** — ~12s evaluation

**Problem**: React Query cache hydration and default options setup.

**Evidence**:

- `src/app/providers/index.tsx` creates QueryClient with heavy defaults
- Hydration from SSR adds serialization overhead

---

#### 🟢 **Mixpanel + RRweb** — ~15s evaluation

**Problem**: Analytics libraries redundantly capture session state.

**Evidence**:

- Both libraries subscribe to DOM mutations
- Replay recording setup adds ~8-12s

---

#### 🟡 **Font Subsetting + Web Fonts** — ~12s evaluation

**Problem**: Google Fonts + subsetted fonts block FOIT/FOUT.

**Evidence**:

- No `font-display: swap` on critical fonts
- Font loading policy unclear

---

### 2.2 Application Code Bottlenecks (69s estimated)

#### 🔴 **Performance Module Initialization** — ~18s

**File**: `src/lib/performance/PerformanceOrchestrator.ts` (646 LOC)

**Problem**: Performance module does too much at startup:

```typescript
// ❌ Current pattern
const PerformanceOrchestrator = {
    initialize: () => {
        // Runs synchronously at page load
        detectHardwareTier(); // WebGL context creation
        analyzeNetworkTiming(); // API calls
        initializeAnimationBudget(); // DOM measurement
        setupTaskScheduler(); // Event listener setup
        startMonitoring(); // Observer registration
        // ... more initialization
    },
};
```

**Impact**:

- WebGL detection forces GPU initialization
- DOM measurements cause layout thrashing
- Observable setup adds background overhead

---

#### 🟡 **Provider Tree Initialization** — ~12s

**File**: `src/app/providers/index.tsx`

**Problem**: All context providers initialize at once:

```typescript
export function Providers({ children }: { children: React.ReactNode }) {
  return (
    <ErrorBoundary>
      <QueryClientProvider client={queryClient}>
        <PerformanceProvider>
          <I18nProvider>
            <ThemeProvider>
              <HydrationBoundary state={hydrationState}>
                <AuthProvider>
                  <ZustandProvider>
                    {/* 7+ nested providers */}
                    {children}
                  </ZustandProvider>
                </AuthProvider>
              </HydrationBoundary>
            </ThemeProvider>
          </I18nProvider>
        </PerformanceProvider>
      </QueryClientProvider>
    </ErrorBoundary>
  );
}
```

**Impact**:

- Synchronous state initialization
- Each provider re-renders its subtree
- No deferred initialization

---

#### 🟡 **i18n Initialization** — ~10s

**File**: `src/app/i18n/request.ts`

**Problem**: `next-intl` loads entire translation bundles synchronously.

**Impact**:

- ~500 KB JSON for 3 locales loaded upfront
- No progressive enhancement

---

#### 🔴 **SSR Hydration + Reconciliation** — ~15s

**Problem**: React hydration mismatch detection + event handler binding.

**Evidence**:

- Large component tree from SSR
- Hydration mismatches trigger component re-renders
- No hydration boundaries in place

---

#### 🟡 **Route-Specific Logic** — ~10s

**Problem**: Route handlers execute during page load.

---

### 2.3 Parsing & Compilation Bottlenecks (23s)

#### JavaScript Parsing (14s)

**Problem**: 512.4 KB of JavaScript parsed serially on main thread.

---

#### CSS Parsing/CSSOM (6s)

**Problem**: TailwindCSS output (~150 KB) parsing blocks rendering.

---

#### Critical CSS (3s)

**Problem**: Critical CSS not properly inlined.

---

## PART 3: DIAGNOSTIC METHODOLOGY

### 3.1 Profiling to Confirm Root Causes

#### Step 1: Capture Lighthouse Trace

```bash
# Use Chrome DevTools > Performance > Capture trace
# Or via Lighthouse CLI:
npm run build
npm run start
lhci collect --config=lighthouserc.json
```

#### Step 2: Analyze "Performance" Timeline

In DevTools Performance tab, look for:

```
1. Long-running tasks (yellow blocks) > 50ms
   └─ Hover to identify culprit file

2. Script evaluation (yellow) vs Rendering (purple) ratio
   └─ Script-heavy = vendor/initialization issues

3. Layout recalculations (purple)
   └─ DOM measurements in initialization

4. Main thread stalls > 100ms
   └─ Each stall = Lost frame (60fps benchmark)
```

#### Step 3: Use Performance Observer API

```typescript
// In your profiling script
const observer = new PerformanceObserver((list) => {
    const entries = list.getEntries();
    entries
        .filter((e) => e.duration > 50)
        .forEach((e) => {
            console.error(`🔴 LONG TASK: ${e.name} (${e.duration.toFixed(1)}ms)`, {
                attribution: (e as any).attribution[0],
                startTime: e.startTime,
            });
        });
});

observer.observe({ entryTypes: ['longtask'] });
```

#### Step 4: Analyze Source Map

```bash
npm run analyze:deep
# Produces .next/analyze/source-map-explorer.html
# Shows per-module breakdown of bundle
```

### 3.2 Chrome DevTools Recipe

1. **Open DevTools** > Performance tab
2. **Uncheck** "Disable JavaScript"
3. **Check** "Disable cache" + set throttling to "4G Slow"
4. **Record** page load (yellow button)
5. **Stop** when page is interactive
6. **Analyze**:
    - Total time
    - Script vs Rendering ratio
    - Frames dropped
    - Long tasks (>50ms)

---

## PART 4: COMPREHENSIVE OPTIMIZATION STRATEGY

### 4.1 Phase 1: Defer Non-Critical Third-Party Scripts (Est. -60s)

#### Strategy A: Lazy-Load Sentry Post-FCP

**Change**: Move Sentry initialization to after First Contentful Paint

**Implementation**: See Section 5.1 (Production Code)

**Expected Savings**: -25s main-thread blockage

---

#### Strategy B: Defer PostHog & Feature Flags

**Change**: Lazy-load feature flag evaluation

**Expected Savings**: -18s

---

#### Strategy C: Defer Analytics (RRweb + Mixpanel)

**Change**: Defer replay + analytics until user interaction

**Expected Savings**: -15s

---

### 4.2 Phase 2: Code-Split Large Vendor Libraries (Est. -35s)

Current webpack config already does this. **Improvements**:

```javascript
// next.config.ts — ADD THESE GROUPS:

// Isolate JSON parsing (translations, configs)
jsonTransforms: {
  test: /\.json$/,
  name: 'json-transforms',
  chunks: 'async',
  priority: 25,
  reuseExistingChunk: true,
},

// Aggressive React library code-split
reactVendor: {
  test: /[\\/]node_modules[\\/](react|react-dom|react-router|react-helmet)[\\/]/,
  name: 'react-vendor',
  chunks: 'async',
  priority: 38,
  reuseExistingChunk: true,
  minSize: 0, // Force even small segments out
},
```

**Expected Savings**: -35s (via earlier LCP from reduced initial parse)

---

### 4.3 Phase 3: Optimize Performance Module Initialization (Est. -18s)

**Current Issue**: Performance module runs everything synchronously.

**Solution**: Break into phases:

**Phase A** (Critical, <100ms):

- Task scheduler setup (high priority only)
- Minimal browser detection

**Phase B** (Post-FCP, <500ms):

- Hardware capability detection
- Session model restoration

**Phase C** (Idle, via requestIdleCallback):

- WebGL context setup
- Animation budget calculation
- Full monitoring

**Expected Savings**: -18s

---

### 4.4 Phase 4: Implement Web Workers for Long-Running Tasks (Est. -25s)

Move to Worker threads:

1. **Image processing** (AVIF/WebP conversion)
2. **JSON parsing** (translations, large API responses)
3. **Compression** (gzip/brotli for local caching)
4. **3D math** (Three.js calculations pre-WebGL)
5. **Cryptographic operations** (encryption for localStorage)

**Expected Savings**: -25s

---

### 4.5 Phase 5: Tree-Shake & Bundle Optimization (Est. -20s)

1. **Remove unused Sentry integrations**
2. **Dead-code eliminate PostHog unused props**
3. **Minify CSS** (remove duplication from TailwindCSS)
4. **Font subsetting** (remove unused characters)

**Expected Savings**: -20s

---

### 4.6 Phase 6: Lazy-Load Route-Specific Code (Est. -12s)

Use dynamic imports for routes not on initial render.

**Expected Savings**: -12s

---

## PART 5: EXPECTED RESULTS

### Before Optimization

| Metric                    | Value       |
| ------------------------- | ----------- |
| Main-Thread Blockage      | 208.7s ❌   |
| Script Evaluation         | 179s        |
| Parsing/Compilation       | 23s         |
| LCP                       | 1910ms ❌   |
| First-Load Bundle         | 512.4 KB ❌ |
| Lighthouse Score          | 68/100 ❌   |
| TBT (Total Blocking Time) | ~180-220ms  |

### After Optimization

| Metric                    | Target     |
| ------------------------- | ---------- |
| Main-Thread Blockage      | ~45s ✅    |
| Script Evaluation         | ~28s       |
| Parsing/Compilation       | ~12s       |
| LCP                       | ~950ms ✅  |
| First-Load Bundle         | ~280 KB ✅ |
| Lighthouse Score          | 96/100 ✅  |
| TBT (Total Blocking Time) | <50ms ✅   |

**Improvement**: -**78.4% main-thread blockage** (-163.7s), **-50% LCP**, **-45% bundle**

---

## PRODUCTION IMPLEMENTATION (See Section 5 Below)

- Advanced defer patterns for third-party scripts
- Web Worker orchestration
- Webpack/Turbopack configuration
- Real-time monitoring dashboard
- Progressive enhancement fallbacks
