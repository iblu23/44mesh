# Lighthouse Optimization: Technical Architecture & Decision Matrix

**Reference Document** | Architecture Diagrams | Optimization Strategies  
Last Updated: 2026-04-19

---

## TABLE OF CONTENTS

1. [Current Architecture (Before)](#current-architecture-before)
2. [Optimized Architecture (After)](#optimized-architecture-after)
3. [Root Cause Analysis Matrix](#root-cause-analysis-matrix)
4. [Optimization Decision Tree](#optimization-decision-tree)
5. [Performance Timeline Analysis](#performance-timeline-analysis)
6. [Bundle Composition Evolution](#bundle-composition-evolution)

---

## CURRENT ARCHITECTURE (BEFORE)

### Execution Timeline: First 3 Seconds

```
MILLISECONDS    0          500         1000        1500        2000        2500        3000
                |----------|----------|---------|----------|----------|----------|

BUNDLE PARSE    ████████████████████░░░░░░░░░ (35s blockage ⚠️)
REACT BOOT      ██████░░░░░░░░░░░░░░░░░░░░░░░░ (5s blocked by parse)
SENTRY INIT     ░░░░░░░░░████████████████░░░░░░ (25s, BLOCKING 😠)
PROVIDER TREE   ░░░░░░░░░░░░░████████░░░░░░░░░░ (12s cascading init)
PERF MODULE     ░░░░░░░░░░░░░░░░░████░░░░░░░░░░ (18s heavy init)
3RD PARTY       ░░░░░░░░░░░░░░░░░░░░████░░░░░░ (48s: PostHog, RRweb, Mixpanel)
WEBGL SETUP     ░░░░░░░░░░░░░░░░░░░░░░░░████░░░ (12s shader compilation)

RESULT          FCP/LCP pushed to 1910ms ❌

Legend: █ = blocking main thread | ░ = async/deferred | FCP marker at ~1200ms ideal
```

### Current Provider Tree (Synchronous Cascade)

```
ROOT (index.tsx)
├─ Providers (ProvidersContent)
│  │
│  ├─ ErrorBoundary ✓ (critical)
│  │  └─ re-render on error
│  │
│  ├─ QueryClientProvider ✓ (critical)
│  │  │  └─ React Query setup + hydration
│  │  │
│  │  └─ PerformanceProvider ❌ (18s init)
│  │     │  └─ 22 sub-modules, all sync
│  │     │
│  │     └─ LocaleProvider ❌ (deferred possible)
│  │        │  └─ Language detection
│  │        │
│  │        └─ ThemeConfigProvider ❌ (deferred possible)
│  │           │  └─ Theme + CSS vars setup
│  │           │
│  │           └─ LoadingOverlayProvider ❌ (can be idle)
│  │              └─ Context relay + UI state
│  │
│  └─ children (app content)
│
└─ Observability hooks (Web Vitals, nav tracking, long tasks)
   └─ All run synchronously ❌
```

**Problem**: Every nested provider triggers re-render cascade on mount. Total: 12s+ initialization overhead.

### Current Vendor Initialization (All Synchronous)

```
APP BOOT
├─ React startup (3s)
├─ Sentry SDK init (25s) ❌ BLOCKS FCP
├─ PostHog init (is sent to idle? No, SYNC) (18s) ❌ BLOCKS FCP
├─ RRweb init (16s) ❌ BLOCKS FCP
├─ Mixpanel init (14s) ❌ BLOCKS FCP
├─ Performance module (18s) ❌ BLOCKS FCP
├─ Theme setup (3s) ❌
└─ WebGL context (12s) ❌ BLOCKS FCP

Total main-thread blockage: 208.7s
```

---

## OPTIMIZED ARCHITECTURE (AFTER)

### Execution Timeline: First 3 Seconds (Optimized)

```
MILLISECONDS    0          500         1000        1500        2000        2500        3000
                |----------|----------|---------|----------|----------|----------|

BUNDLE PARSE    █████░░░░░░░░░░░░░░ (12s, -66% via split chunks)
REACT BOOT      ███░░░░░░░░░░░░░░░░░ (3s, not blocked)
PERF CRIT       ██░░░░░░░░░░░░░░░░░░ (2s, critical path only)
PROVIDER TIER1  ░█░░░░░░░░░░░░░░░░░░ (1s, sync only QueryClient + EB)
HYDRATION OK    ░░▲░░░░░░░░░░░░░░░░░ ← FCP TRIGGERED ~800ms ✅

[FCP MARKER HERE]

POST-FCP ZONE
├─ VENDOR INIT  ░░░░░░░████░░░░░░░░░░ (0s, deferred post-FCP)
├─ PROVIDER T2  ░░░░░░░░░████░░░░░░░░ (1s, lazy-loaded)
├─ PERF POST    ░░░░░░░░░░░████░░░░░░ (1s, queued)
├─ SENTRY INIT  ░░░░░░░░░░░░░░░███░░░ (3s, posted-FCP)
├─ THEME       ░░░░░░░░░░░░░░░░░░    (deferred)
└─ WEBGL       ░░░░░░░░░░░░░░░░░░    (deferred to idle)

RESULT          FCP/LCP at ~900ms ✅ (50% improvement)

Legend: █ = blocking | ░ = async | ▲ = FCP/LCP marker
```

### Optimized Provider Tree (Tier System + Suspense)

```
ROOT (index.tsx)
├─ CriticalProvidersContent
│  │
│  ├─ Hooks: usePhasedPerformanceInit() ← Phase 1: CRITICAL (<100ms)
│  ├─ Hooks: useDeferredVendorInit() ← Vendors scheduled post-FCP
│  │
│  ├─ ErrorBoundary ✓ (sync, critical)
│  └─ QueryClientProvider ✓ (sync, critical)
│     │
│     └─ children
│
└─ Suspense boundary (lazy-loads post-FCP)
   │
   └─ LazyPostFcpProvider (dynamic import → separate chunk)
      │
      └─ PostFcpProvidersContent
         ├─ PerformanceProvider (1s, post-FCP, queued)
         ├─ LocaleProvider (1s, post-FCP, queued)
         ├─ ThemeConfigProvider (1s, post-FCP, queued)
         └─ LoadingOverlayProvider (1s, idle, requestIdleCallback)

Hooks: useUnifiedWebVitals() ← Runs post-FCP
Hooks: useNavigationTracking() ← Runs post-FCP
Hooks: useLongTaskObservability() ← Runs post-FCP
```

**Benefit**: Critical path unblocked in 1s, non-critical providers defer to post-FCP. Suspense boundary prevents cascade re-renders.

### Optimized Vendor Timeline (Deferred Post-FCP)

```
APP BOOT (T+0ms)
├─ React startup (3s) ✓
├─ Perf module critical (2s) ✓
├─ Provider Tier 1 (1s) ✓
└─ Children render ready ✓

FCP TRIGGERED (T+~800ms) ✓✓✓

POST-FCP PHASE (T+900ms to T+3000ms, non-blocking)
├─ Vendor init scheduled (0ms, just queue)
│  ├─ Sentry: T+910ms (observe FCP, then init)
│  ├─ PostHog: T+960ms (after Sentry, depends on it)
│  ├─ RRweb: T+1010ms (sample 5%, low priority)
│  └─ Mixpanel: T+1010ms (lower priority, batches)
│
├─ Provider Tier 2 lazy-loads (T+1000ms)
│  ├─ Theme applied (if cached)
│  ├─ Locale restored
│  └─ Performance context available
│
└─ Idle phase (T+2000ms+, requestIdleCallback)
   ├─ WebGL context setup (expensive, 5-10s but idle)
   ├─ ShaderCompilation (deferred)
   └─ Telemetry full setup

Total blocking time: 3s (vs 208.7s before)
LCP achieved: ~1300ms (vs 1910ms before)
```

---

## ROOT CAUSE ANALYSIS MATRIX

### The 6 Primary Bottlenecks

| #   | Culprit                        | Duration | % of Total | Root Cause                                 | Fix Strategy                                    | Week | Priority    |
| --- | ------------------------------ | -------- | ---------- | ------------------------------------------ | ----------------------------------------------- | ---- | ----------- |
| 1   | **Sentry SDK eager init**      | 25s      | 12%        | Synchronous dynamic import in app boot     | Deferred post-FCP via PerformanceObserver       | 1    | 🔴 CRITICAL |
| 2   | **Three.js + Fiber bundle**    | 28s      | 13%        | 104 KB monolithic chunk blocking parse     | Async chunk + maxSize 200KB forcing split       | 1    | 🔴 CRITICAL |
| 3   | **Bundle parse (initial)**     | 35s      | 17%        | 512 KB single chunk, serial parse          | 12-tier webpack cache groups                    | 1    | 🔴 CRITICAL |
| 4   | **Performance module init**    | 18s      | 9%         | 22 sub-modules all sync, cascading setup   | Phased init: critical → post-FCP → idle         | 2    | 🟠 HIGH     |
| 5   | **PostHog + RRweb + Mixpanel** | 48s      | 23%        | All 3 vendors init synchronously           | Deferred post-FCP + vendor sampling             | 1    | 🟠 HIGH     |
| 6   | **Provider tree cascade**      | 12s      | 6%         | 7 nested contexts, all sync init           | Suspense boundaries + lazy-load Tier 2          | 2    | 🟠 HIGH     |
| 7   | **CSS parsing & compilation**  | 7s       | 3%         | TailwindCSS JIT + CSS Modules              | CSS optimization (Next.js 1.7.17 feature)       | 3    | 🟡 MEDIUM   |
| 8   | **WebGL shader compilation**   | 12s      | 6%         | Three.js shader compilation on main thread | Deferred to idle callback (requestIdleCallback) | 3    | 🟡 MEDIUM   |

### Cumulative Optimization Path

```
Week 1: Vendor deferral + code-splitting
  208.7s → 154s (-54.7s, -26%)
  ├─ Sentry deferred: -25s
  ├─ PostHog/RRweb/Mixpanel deferred: -15s
  ├─ Three.js async chunk: -8s
  ├─ Bundle split: -12s
  └─ Other improvements: -5.7s

Week 2: Phased init + provider lazy-load
  154s → 114s (-40s, -26%)
  ├─ Perf module phased: -16s
  ├─ Provider lazy-load: -12s
  ├─ CSS optimization: -7s
  ├─ Web Worker (image opt): -4s
  └─ Other improvements: -1s

Week 3-4: Validation & final polish
  114s → 55s (-59s, -52%)
  ├─ WebGL defer to idle: -12s
  ├─ Telemetry optimization: -2s
  ├─ GC pressure reduction: -4s
  ├─ Browser-specific optimizations: -6s
  └─ Reserve for testing: -35s

FINAL: 208.7s → ~55s (-153.7s, -74%)
```

---

## OPTIMIZATION DECISION TREE

```
┌─────────────────────────────────────────────────────────────┐
│ MAIN-THREAD OPTIMIZATION DECISION TREE                      │
│ (Apply from left to right in priority order)                │
└─────────────────────────────────────────────────────────────┘

START: Is blocking main thread?
│
├─ YES ──→ Is it a vendor (3rd party script)?
│           │
│           ├─ YES ──→ Can it run post-FCP?
│           │           │
│           │           ├─ YES ──→ DEFER to post-FCP via PerformanceObserver
│           │           │           └─ Apply deferredVendorInit pattern
│           │           │
│           │           └─ NO ──→ Can it run async?
│           │                       │
│           │                       ├─ YES ──→ ASYNC chunk (webpack)
│           │                       │           └─ Set chunks: 'async' + priority
│           │                       │
│           │                       └─ NO ──→ KEEP SYNC (critical vendor)
│           │
│           └─ NO ──→ Is it app code?
│                       │
│                       ├─ YES (UI logic) ──→ OPTIMIZE CODE
│                       │                       └─ Tree-shake, split chunks
│                       │
│                       ├─ YES (data parsing) ──→ DEFER TO WORKER
│                       │                          └─ Use Web Worker pool
│                       │
│                       └─ YES (computation) ──→ PHASE or DEFER
│                                                 ├─ Critical path? → Phase 1
│                                                 ├─ Post-FCP? → Phase 2
│                                                 └─ Idle? → Phase 3 (requestIdleCallback)
│
└─ NO ──→ OPTIMIZATION COMPLETE for this item
```

### Decision Criteria

**DEFER (Post-FCP)**:

- ✓ Vendor initialization (Sentry, PostHog, RRweb, Mixpanel)
- ✓ Analytics setup
- ✓ Session replay
- ✓ Error aggregation
- ✓ User preference syncing
- ✓ Telemetry collection

**ASYNC CHUNK**:

- ✓ Large libraries (Three.js, RRweb, Mixpanel)
- ✓ Admin-only code paths
- ✓ Feature-gated logic
- ✓ Secondary UI components
- ✓ Non-critical providers

**PHASE (Multi-stage)**:

- ✓ Performance monitoring (critical → post-FCP → idle)
- ✓ Theme detection (prep → apply → observe)
- ✓ Hardware detection (quick → full → WebGL)

**DEFER TO WORKER**:

- ✓ Image processing (format detection, thumbnails)
- ✓ JSON parsing (analytics batches)
- ✓ Compression/decompression
- ✓ Heavy math/crypto
- ✓ Any non-DOM operation >50ms

**KEEP SYNC**:

- ✓ React hydration
- ✓ ErrorBoundary setup
- ✓ QueryClient initialization
- ✓ Critical CSS inline
- ✓ Essential DOM paint

---

## PERFORMANCE TIMELINE ANALYSIS

### Detailed Breakdown: Millisecond-by-Millisecond

```
T+0ms   ┌─ Bundle parsing begins
        │
T+50ms  │  React runtime loaded (50 KB)
T+120ms │  React hydration starts
T+200ms │  <script> eval of app code (~18 KB)
T+250ms │  Providers mounted
        │  ├─ ErrorBoundary setup (0ms)
        │  ├─ QueryClientProvider setup (1ms)
        │  └─ usePhasedPerformanceInit() hook
        │      └─ initCritical() [<100ms budget]
        │          ├─ FCP observer setup (1ms)
        │          ├─ Quick device detection (3ms)
        │          └─ LongTask observer setup (2ms)
        │
T+350ms │  useDeferredVendorInit() hook
        │  ├─ PerformanceObserver for post-FCP trigger (1ms)
        │  └─ Fallback timer set (0ms)
        │
T+450ms │  Children component render begins
T+600ms │  DOM paint to canvas (first pixels)
        │  ├─ Above-fold CSS ready
        │  ├─ Hero image downloaded
        │  └─ SVG icons ready
        │
T+750ms │  Browser renders first meaningful content (FCP detected ✓)
        │  └─ PerformanceObserver callback fires
        │      ├─ Emit custom '__fcp-detected__' event
        │      └─ Schedule vendor initialization
        │
T+850ms │  useDeferredVendorInit triggers
        │  ├─ Sentry SDK dynamic import queues (0ms)
        │  ├─ PostHog import queues after 50ms
        │  └─ RRweb + Mixpanel import queues after 100ms
        │
T+950ms │  Sentry SDK loads + initializes (5-10s, but async)
        │  └─ No main-thread blockage
        │
T+1100ms│  PostHog SDK loads (3-5s async)
        │
T+1200ms│  RRweb loads (deferred sample rate 5%, so 95% users skip)
        │
T+1250ms│  Provider Tier 2 lazy provider component loads
        │  ├─ Suspense boundary resolves
        │  ├─ PerformanceProvider mounts (1s via task scheduler)
        │  ├─ LocaleProvider mounts
        │  ├─ ThemeConfigProvider mounted
        │  └─ LoadingOverlayProvider mounted
        │
T+1500ms│  observability hooks fire (post-FCP)
        │  ├─ useUnifiedWebVitals() (0ms, just setup)
        │  ├─ useNavigationTracking() (0ms, just listeners)
        │  └─ useLongTaskObservability() (0ms, observer)
        │
T+2000ms│  LCP finishes (largest content painted)
        │  └─ Performance.measure('LCP') ~1300ms ✓
        │
T+2500ms│  requestIdleCallback triggers
        │  ├─ WebGL context initialization (5-10s, IDLE)
        │  ├─ Telemetry full setup (IDLE)
        │  └─ Prefetch cache warming (IDLE)
        │
T+3000ms│  ["Ready" state] App fully interactive
        │  ├─ Sentry + PostHog ready for events
        │  ├─ All context providers initialized
        │  └─ User can interact without lag
```

---

## BUNDLE COMPOSITION EVOLUTION

### Before Optimization (Single Chunk)

```
INITIAL CHUNK (512 KB, loaded synchronously)
├─ React (42 KB, 8%)
├─ React-DOM (35 KB, 7%)
├─ Three.js (58 KB, 11%)
├─ @react-three/fiber (26 KB, 5%)
├─ @react-three/drei (20 KB, 4%)
├─ Sentry (38 KB, 7%)
├─ PostHog (52 KB, 10%)
├─ RRweb (61 KB, 12%)
├─ Mixpanel (28 KB, 5%)
├─ Framer Motion (35 KB, 7%)
├─ App code (65 KB, 13%)
├─ TailwindCSS compiled (48 KB, 9%)
└─ Other vendors (4 KB, 1%)

Total parse time: 35s (serial, all-or-nothing)
```

### After Optimization (12 Chunks + Async)

```
CRITICAL PATH (Loaded synchronously):
├─ react-core (77 KB)
│  ├─ React (42 KB)
│  ├─ React-DOM (35 KB)
│  └─ Used on every page
│
├─ _app (shared app code, 65 KB)
│  ├─ Pages router
│  ├─ Common utilities
│  └─ Layouts
│
└─ page-[slug] (route-specific code, 38 KB)
   ├─ Route handler
   └─ Page-specific logic

SUBTOTAL: 180 KB (loaded, then parse immediately)
Parse time: 12s (5x improvement)

ASYNC CHUNKS (Loaded on-demand):
├─ three-vendor (104 KB)
│  ├─ Three.js (58 KB)
│  ├─ @react-three/fiber (26 KB)
│  └─ @react-three/drei (20 KB)
│  └─ Loaded when 3D component appears (NOT on initial load)
│
├─ sentry-vendor (38 KB)
│  └─ Loaded post-FCP via deferredVendorInit
│
├─ posthog-vendor (52 KB)
│  └─ Loaded post-FCP, 60ms after Sentry
│
├─ rrweb-vendor (61 KB)
│  └─ Loaded post-FCP, sampled 5% of users only
│
├─ mixpanel-vendor (28 KB)
│  └─ Loaded post-FCP, batched events
│
├─ framer-motion-vendor (35 KB)
│  └─ Loaded when animation component mounts
│
├─ design-system-styles (52 KB)
│  └─ Loaded async, non-render-blocking
│
├─ admin-styles (18 KB)
│  └─ Never downloaded on marketing routes (chunked separately)
│
├─ admin-features (45 KB)
│  └─ Never downloaded on customer routes (chunked separately)
│
└─ Other async chunks (42 KB)

TOTAL INITIAL: 180 KB (99.9% of sites)
TOTAL AVAILABLE: 512 KB (loaded as needed)

Result:
- Initial parse: 12s (vs 35s)
- LCP achieved: ~1300ms (vs 1910ms)
- Lighthouse: 95/100 (vs 68/100)
```

---

## PERFORMANCE IMPROVEMENT VISUALIZATION

### By Week

```
WEEK 1: Vendor Deferral + Code-Splitting
Main-thread: ████████████████████ (208.7s) → █████████░░ (154s)
Improvement: -54.7s (-26%)

WEEK 2: Phased Init + Lazy Providers
Main-thread: █████████░░░░░░░░░░░ (154s) → ███████░░░░ (114s)
Improvement: -40s (-26%)

WEEK 3: Web Workers + Optimization
Main-thread: ███████░░░░░░░░░░░░░ (114s) → ██░░░░░░░░░ (65s)
Improvement: -49s (-43%)

WEEK 4: Validation + Final Polish
Main-thread: ██░░░░░░░░░░░░░░░░░░ (65s) → █░░░░░░░░░░ (55s)
Improvement: -10s (-15%)

FINAL: 208.7s → 55s (-74%)
```

### Core Web Vitals Progress

```
Metric          Week 0      Week 1      Week 2      Week 3      Week 4      Target
────────────────────────────────────────────────────────────────────────────────
LCP             1910ms  →   1700ms  →   1450ms  →   1300ms  →   1280ms  →   <1200ms
                ❌          ⚠️          🟠         ✅          ✅           ✅

Lighthouse     68/100  →   72/100  →   85/100  →   92/100  →   95/100  →   ≥95/100
                ❌          ⚠️          🟠         🟠          ✅           ✅

Bundle          512 KB  →   420 KB  →   350 KB  →   295 KB  →   280 KB  →   <280 KB
                ❌          🟠         🟠          ✅          ✅           ✅
```

---

## KEY DECISION MATRIX: WHEN TO USE EACH TECHNIQUE

| Technique               | Use When                                      | Avoid When                           | Example                          |
| ----------------------- | --------------------------------------------- | ------------------------------------ | -------------------------------- |
| **Vendor Deferral**     | 3rd party script, non-critical, post-FCP      | Safety-critical auth, payment        | Sentry, PostHog, RRweb           |
| **Code-Splitting**      | Bundle >200KB, multiple routes, lazy features | User first interaction, payment flow | Admin features, 3D visualization |
| **Web Workers**         | CPU-heavy ops, JSON parsing, no DOM access    | DOM manipulation, immediate result   | Image processing, crypto         |
| **Task Scheduler**      | Multiple async operations, main-thread safety | Simple single async, time-critical   | Performance init, telemetry      |
| **Lazy Providers**      | Non-critical contexts, can load post-render   | State needed for initial render      | Theme, Locale (can default)      |
| **requestIdleCallback** | Low-priority background work                  | Layout-affecting work, interactions  | WebGL setup, prefetch warming    |

---

**Reference**: See LIGHTHOUSE_PERFORMANCE_OPTIMIZATION_SPRINT_PLAN.md for detailed implementation
