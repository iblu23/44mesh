# Lighthouse Audit Summary — 2026-03-16

## Audit Scope

- **Target URL:** `http://localhost:3000/pl`
- **Report source:** `/tmp/lighthouse-report.json`
- **Execution mode:** Lighthouse mobile emulation (default), simulated throttling
- **User agent (host):** HeadlessChrome 145 on Linux
- **Network UA (emulated):** Android Moto G Power (2022), Chrome 136
- **Command used:**

```bash
npx lighthouse http://localhost:3000/pl \
  --output=json \
  --output-path=/tmp/lighthouse-report.json \
  --only-categories=performance,accessibility,best-practices,seo,pwa \
  --chrome-flags="--headless=new --no-sandbox --disable-dev-shm-usage"
```

> Note: Lighthouse reported `pwa` as an unrecognized category in this run, so scored categories were Performance, Accessibility, Best Practices, and SEO.

## Category Scores

| Category       |   Score |
| -------------- | ------: |
| Performance    |  **33** |
| Accessibility  | **100** |
| Best Practices | **100** |
| SEO            | **100** |

## Core Performance Metrics

| Metric                         |        Value | Assessment                |
| ------------------------------ | -----------: | ------------------------- |
| First Contentful Paint (FCP)   |     **2.9s** | Needs improvement         |
| Largest Contentful Paint (LCP) |     **6.3s** | Poor (target < 2.5s)      |
| Speed Index                    |    **19.3s** | Critical                  |
| Total Blocking Time (TBT)      | **24,760ms** | Critical (target < 200ms) |
| Time to Interactive (TTI)      |    **42.6s** | Critical                  |
| Cumulative Layout Shift (CLS)  |     **0.00** | Excellent                 |

## Key Findings (Root Causes)

### 1) Main-thread saturation is the dominant bottleneck

- `Minimize main-thread work`: **78.2s** total
- `Reduce JavaScript execution time`: **8.0s**
- Diagnostics show **4,229 tasks**, with **164 tasks > 50ms**
- Largest JS contributor in bootup audit:
    - `/_next/static/chunks/8138-eadccef1c2764177.js` with very high total CPU time in audit context

**Impact:** Directly drives poor TBT/TTI and degrades perceived responsiveness.

### 2) Render-blocking CSS delays first paint and LCP

- `Eliminate render-blocking resources`: est. **1,450ms** savings
- Blocking CSS examples:
    - `/_next/static/css/cfb17debe63cd544.css` (largest blocking cost)
    - `/_next/static/css/e3beb5bb21d90d47.css`
    - `/_next/static/css/ab4620ce3d8669fa.css`

**Impact:** Delays initial render path and increases LCP/FCP.

### 3) Significant unused CSS/JS payload

- `Reduce unused CSS`: est. **28 KiB** savings (one stylesheet ~**86.6%** unused in this route)
- `Reduce unused JavaScript`: est. **49 KiB** savings
- `Legacy JavaScript`: est. **11–12 KiB** savings

**Impact:** Increases parse/compile/execute time and blocks interactivity.

### 4) LCP element appears to be cookie-consent text block

- LCP element selector points to a cookie banner paragraph (`div.fixed ... p.mt-2`)
- LCP phase breakdown:
    - TTFB: ~**647ms** (10%)
    - **Render delay: ~5,668ms (90%)**

**Impact:** Primary LCP delay is client-side rendering/paint delay, not network fetch delay.

### 5) DOM size is high for mobile baseline

- Total DOM elements: **1,449**
- Max DOM depth: **21**
- Max child elements on one node: **69**

**Impact:** Heavier style/layout work, more expensive reflows, slower interaction readiness.

### 6) Back/Forward cache not usable

- `bf-cache`: 2 failures due `Cache-Control: no-store` on main/JS-linked resources

**Impact:** Slower return navigations; not primary first-load issue but affects UX quality.

## Payload / Request Snapshot

- Total requests: **~135–138**
- Total transfer size: **~2.0 MB**
- Breakdown (transfer):
    - Images: **~986 KB** (71 requests)
    - Scripts: **~493 KB** (30 requests)
    - Fonts: **~241 KB** (15 requests)

## Prioritized Next Steps

### P0 — Immediate (highest ROI, lowest risk)

1. **Reduce blocking JS on landing route (`/pl`)**
    - Audit and split heavy chunk(s), especially `8138-*.js`
    - Defer non-critical client modules (effects/3D/secondary sections) until idle/interaction
    - Keep above-the-fold content server-rendered and minimal

2. **Cut render-blocking CSS in critical path**
    - Extract critical above-the-fold styles for landing shell
    - Defer non-critical CSS tied to below-fold sections/components
    - Re-validate with Lighthouse after each CSS split

3. **Lower immediate DOM cost above the fold**
    - Simplify initial hero/header/cookie-banner DOM on first paint
    - Defer non-essential decorative/interactive subtree mount

**Expected impact:** Strong reduction in TBT/TTI, measurable LCP/FCP gains, improved performance score.

### P1 — Short term

4. **Eliminate unused CSS/JS per route**
    - Route-level code splitting and component-level lazy boundaries
    - Verify dead code paths in marketing page bundles

5. **LCP-specific refinement**
    - Ensure the intended hero element (not cookie banner) becomes LCP candidate
    - Reduce render delay by minimizing synchronous work before first meaningful paint

6. **Font and image budget tuning**
    - Reduce initial font pressure (subset/preload only essential faces)
    - Validate all above-fold images use optimal dimensions and preload strategy

### P2 — Medium term

7. **bfcache compatibility review**
    - Reassess `no-store` usage on non-sensitive resources/routes where policy permits

8. **Performance guardrails in CI**
    - Add Lighthouse CI budget thresholds for mobile route `/pl`
    - Track regressions on TBT/LCP/TTI with PR-level checks

---

## Implementation Updates (2026-03-16)

### ✅ Critical Rendering Optimizations (P0)

**Commit:** `717dbf33` — "feat(performance): implement critical rendering optimizations and lazy loading for improved LCP and FCP"

**Implemented changes:**

1. **New performance components:**
    - `src/components/performance/CriticalSection.tsx` — Critical above-the-fold content
    - `src/components/performance/LandingPreloadHints.tsx` — Resource preload hints
    - `src/components/performance/WebVitalsMonitor.tsx` — Core Web Vitals monitoring

2. **Lazy loading utilities:**
    - `src/lib/performance/idleLoad.ts` — Idle-time lazy loading for non-critical modules

3. **Cookie banner optimization:**
    - Deferred cookie banner rendering to reduce initial LCP impact

4. **Gallery section optimization:**
    - `src/components/landing/GalleryAboutSection.tsx` — Optimized for below-fold loading

5. **Marketing shell optimization:**
    - `src/app/[locale]/(marketing)/_shell.tsx` — Optimized shell structure

**Expected impact:** Reduced TBT/TTI, improved LCP/FCP scores

## Validation Plan (after fixes)

1. Re-run Lighthouse on `http://localhost:3000/pl` with same flags.
2. Compare against this baseline for:
    - TBT, TTI, LCP, Performance score
3. Optional second pass:
    - Desktop preset (`--preset=desktop`) for production parity across user segments.

## Bottom Line

The application is strong on accessibility, SEO, and best-practices, but **mobile runtime performance is critically constrained by main-thread work and render-blocking resources**. Prioritizing JS execution reduction and CSS critical-path optimization should provide the fastest and largest improvements.
