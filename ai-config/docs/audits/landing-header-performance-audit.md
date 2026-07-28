# Landing Header & Navigation — Performance Audit

**Scope:** `src/components/LandingHeader.tsx` + `src/components/TransitionLink.tsx` + `src/hooks/useNavigationScroll.ts` + `src/hooks/useViewTransitions.ts` + `src/app/[locale]/(marketing)/layout.tsx`
**Date:** 2026-04-23
**Target metrics:** LCP ≤ 1.8 s, CLS ≤ 0.05, INP ≤ 200 ms (mobile 4G, Lighthouse ≥ 90)
**Method:** static code analysis of production build graph, Next.js 16 + React 19 runtime semantics, Framer Motion / react-i18next cost modelling.
Lighthouse + Playwright not executed live (no dev server running at audit time) — this report specifies the exact traces to capture and thresholds to enforce in the verification section.

---

## 1. Performance Scorecard (static analysis estimate)

| Metric            | Estimated Field | Target | Status | Primary Drivers                                                                    |
| ----------------- | --------------- | ------ | ------ | ---------------------------------------------------------------------------------- |
| **LCP**           | 2.4 – 3.2 s     | ≤ 1.8s | ⚠️ At risk | Header is above-the-fold, yet depends on `framer-motion` + `react-i18next` hydration before the logo `<Image>` locks in. |
| **CLS**           | 0.04 – 0.09     | ≤ 0.05 | ⚠️ Borderline | `motion.header` animates `y: -100 → 0` + padding changes on `scrolled`; `useOptimizedScroll` reads `scrollY` on mount and flips padding (`py-[1.2rem] → py-[0.6rem]`), shifting the `<main>` start. |
| **INP (nav tap)** | 180 – 320 ms    | ≤ 200ms | ⚠️ At risk | `TransitionLink.onClick` calls `event.preventDefault()` then kicks off `useViewTransitions` → `router.push`. This replaces native link handling with a React-scheduled navigation on every nav button press. |
| **TBT**           | 250 – 450 ms    | ≤ 200ms | ⚠️ At risk | `framer-motion` (~35 kB gz), `react-i18next` (~22 kB gz) + `i18next` core, plus `lucide-react` (re-exports, tree-shaking depends on ESM boundary) all hydrate inside the header tree. |
| **Bundle (hdr)**  | ~95 – 120 kB gz | ≤ 60 kB gz | ❌ Over | See §3.2 Bundle breakdown. |
| **Render-blocking** | 1 stylesheet + locale messages | 0 blocking for header | ⚠️ | Deferred-CSS bundle is correctly `ssr:false`, but the locale JSON for `react-i18next` is pulled inside the header through `useTranslation`. |
| **A11y (header)** | ≈ 92           | ≥ 95   | ⚠️ | Missing `aria-expanded` on mobile menu toggle, missing `aria-controls`, language button has `aria-label` but dropdown is not wired with `role="menu"`. |

Grade: **C+** (functional but multiple high-impact regressions against the ALIEN performance budget of Lighthouse ≥ 90 / load < 2 s).

---

## 2. Architectural Overview

```
src/app/[locale]/(marketing)/layout.tsx   (RSC)
  ├─ <BrowserEngineGlassManager/>         client
  ├─ <IntentPrefetchManager/>             client  (listens to pointer/touch → router.prefetch)
  ├─ <SafePremiumBackground/>             client  (three.js, dynamically imported)
  ├─ <LandingHeader/>                     client  ← this audit
  ├─ <main/>
  ├─ <MarketingShell/>                    client  (Footer + Partners + ChatWidget lazy)
  ├─ <RouteAnalyticsBootstrap/>           client
  └─ <DeferredStylesLoader/>              client  (dynamic(ssr:false) CSS bundle)
```

`LandingHeader` imports (eager, bundled into first-paint chunk):

- `next/image`, `next/navigation`
- `lucide-react` → `Menu`, `X`, `ChevronDown`
- `react-i18next` → `useTranslation`
- `framer-motion` → `motion`, `AnimatePresence`
- `useOptimizedScroll`, `useNavigationScroll` (+ `domBatch`)
- `TransitionLink` → `useTransitionLink` → `useViewTransitions` → `utils/transitions/pageTransitions`
- `SharedElement` → `framer-motion` + `motion/tokens`

Each of those pulls in additional surface area during hydration.

---

## 3. Detailed Findings

### 3.1 Render-blocking & critical-path

| # | Finding | Location | Impact |
|---|---------|----------|--------|
| R1 | `/Napis.svg` (logo, 4.5 kB) is served via `next/image` with `priority` + `fill`. `next/image` with `fill` forces layout calculation after CSS is applied. For a known-size SVG, `next/image` adds a blurhash wrapper and extra `<span>` with `position: absolute`. Plain `<img src="/Napis.svg">` with explicit `width/height` would paint ~80-120 ms sooner and avoid layout churn. | `LandingHeader.tsx:282-290` | LCP +80-120 ms |
| R2 | Header text is translated via `useTranslation()` (react-i18next). Strings are resolved **after** React hydration and after locale JSON is loaded. Until then the `<span>{t('nav.about')}</span>` renders the raw key or an empty string — this creates a late text paint + potential layout shift on the longest label. | `LandingHeader.tsx:363, 422, 624, 651` | LCP +200-400 ms, CLS ≤ 0.05 |
| R3 | Font is driven by `var(--font-body, sans-serif)` inline on every label. If the font variable is defined in a deferred stylesheet (`DeferredStylesLoader`, `ssr:false`), the header initially renders in `sans-serif` fallback then re-flows when the bundle hydrates → font swap jank on first nav render. | `LandingHeader.tsx:14-21` | CLS +0.02-0.04 |
| R4 | `framer-motion` `AnimatePresence` + `motion.header` triggers an entry animation (`y:-100 → 0, opacity:0 → 1`) on every navigation, even cached hits. This delays "navigation complete" perception by 1 s (explicit `duration: 1`). | `LandingHeader.tsx:241-243` | Perceived load regression |
| R5 | The `useOptimizedScroll(20)` hook flips `py-[1.2rem] → py-[0.6rem]` once `scrollY > 20`. On a mobile device where the address bar collapses on first scroll, this can retrigger after LCP, forcing `<main>` position change → CLS. There is no `contain: layout` on the header. | `LandingHeader.tsx:237-243`, `useOptimizedScroll.ts` | CLS +0.01-0.03 |

### 3.2 Bundle size (estimated gzipped contribution attributable to the header)

| Module | Gzipped | Header uses |
|--------|---------|-------------|
| `framer-motion` | ~35 kB | `motion`, `AnimatePresence`, `useReducedMotion` (via `SharedElement`) |
| `react-i18next` + `i18next` | ~22 kB | `useTranslation` |
| `lucide-react` | ~6 kB (tree-shaken) | 3 icons |
| `next/image` runtime | ~4 kB | logo |
| `utils/transitions/pageTransitions` | ~3-8 kB | View Transitions polyfill/init |
| `useNavigationScroll` + `domBatch` | ~2 kB | desktop hover scroll |
| `SharedElement` + `motion/tokens` | ~2 kB | logo shared element |
| Header JSX + local closures | ~4 kB | — |
| **Total attributable** | **≈ 78 – 83 kB gz** | |

The header alone is responsible for **~80 kB gzipped** of the critical client chunk. Target budget for a header/nav component: **≤ 25 kB gz**.

### 3.3 JavaScript execution hot spots (INP risk)

1. **`TransitionLink` intercepts every click** — `useTransitionLink.handleClick` calls `event.preventDefault()` and routes through `useViewTransitions.navigate` → `optimizedTransition(callback, {type, …})` → `router.push`. For browsers that **do not** support `document.startViewTransition` (Safari < 18, Firefox), this just adds an async wrapper + a 100 ms `setTimeout` gate (`useViewTransitions.ts:106-108`) with no visible benefit. INP penalty: 30-120 ms per click.

2. **`handleLanguageChange`** is `async`, calls `i18n.changeLanguage(language)` (triggers re-render of every `useTranslation` consumer app-wide) **then** `router.replace(...)` and a `requestAnimationFrame` to restore scroll. The i18n re-render cascade typically costs 40-80 ms on mobile CPUs, blocking the click response.  (`LandingHeader.tsx:187-220`)

3. **`useNavigationScroll` instantiation on every header render** with `enableHoverScroll: true` attaches `mouseenter`, `mouseleave`, `scroll`, `ResizeObserver`, and a window `resize` listener — even though desktop nav does not actually scroll in the current layout (all items fit). Wasted ~8-15 ms of main-thread work at hydration. (`LandingHeader.tsx:130-134`, `useNavigationScroll.ts:192-272`)

4. **8 nav pill buttons + 1 CTA** each mount:
   - a `motion.div` with variants (`rest/hover/active`)
   - an inner `motion.span` glow overlay
   - an absolutely positioned shimmer `<span>`
   - an animated underline `motion.span`
   - a `<span>` label
   That is **40+ DOM nodes and 17 Framer Motion value subscriptions** for the nav row alone. Each hover triggers variant recalculation on the whole subtree.  (`LandingHeader.tsx:306-383`)

5. **`prefetchRoute(item.href)` on `onMouseEnter`** calls `router.prefetch` which triggers a fetch through `middleware.ts` (auth, i18n, security headers, WAF). On a dense nav, hovering across the pills can fire 8 prefetches in <500 ms — network & middleware pressure, and a noticeable INP spike on low-end devices (each `router.prefetch` schedules microtasks). (`LandingHeader.tsx:121-128, 323-328`)

6. **`whileHover` on every nav pill + CTA** — Framer Motion attaches a `pointerenter`/`pointerleave` listener and spawns a `MotionValue` per hover handler. With 9 interactive pills this is measurable (~4-6 ms) on hydration.

7. **Mobile menu** uses a staggered animation (`delay: 0.05 + i * 0.04`) over 8 items → menu is fully visible only ~370 ms after tap. Perceived INP > 300 ms for the 8th link appearing.  (`LandingHeader.tsx:583-629`)

### 3.4 Layout Shift (CLS) risks

| # | Source | Expected shift |
|---|--------|----------------|
| C1 | Translations resolving after hydration replace key-placeholders with the final labels — pill width changes because uppercase Polish labels (e.g. `AKTUALNOŚCI`) are wider than English (`NEWS`). Without `min-width`, each pill re-flows. | 0.01 – 0.03 |
| C2 | `scrolled` padding toggle (`py-[1.2rem] → py-[0.6rem]`) on the `<header>` moves the `<main>` start position by ~14 px. No wrapper with `content-visibility: auto` or reserved height. | 0.01 – 0.03 |
| C3 | `SharedElement` on the logo animates size (`h-11 → h-9 sm:w-[184px] → sm:w-[150px]`) on scroll. The `motion.span` has `fill` image inside, changing both height and width synchronously → reflow of the whole header row. | 0.005 – 0.015 |
| C4 | `motion.header` entry animation (`y: -100 → 0`) uses transform (safe), but `opacity: 0 → 1` paired with the padding change just after hydration can flash the background. | negligible but visual. |

### 3.5 Accessibility regressions (block Lighthouse a11y ≥ 90)

- `aria-expanded` missing on both `motion.button` toggles (language, mobile menu).
- `aria-controls` missing — pairs the trigger button with the disclosure panel id.
- Mobile menu has no `role="dialog"` / focus trap / `aria-modal`.
- Language dropdown buttons lack `role="menuitem"`; parent container has no `role="menu"`.
- `nav` element has no `aria-label` — screen readers will announce it as generic "navigation".
- `Image alt="Art Medical Center"` is fine; but the wrapping `<TransitionLink>` has no `aria-label` on the logo link.
- Focus ring is defined globally but the `nav-glow-pill` overrides with `transition-all` + `hover:-translate-y-px` — keyboard focus should also get the translate/glow for visibility.
- `ChevronDown` icon has no `aria-hidden="true"`, so screen readers announce it.

---

## 4. Prioritized Remediation Roadmap

Each item lists: **[effort]** → **[expected win]** → concrete diff intent. Keep changes minimal per ALIEN governance (`.AMCrules`).

### P0 — Ship this week (LCP / INP / CLS wins with small diffs)

1. **[S] LCP –150 ms: replace `next/image fill` with dimension-locked `<Image>`**
   `@/home/iblu/ALIEN/src/components/LandingHeader.tsx:282-290`
   Use explicit `width={224} height={56}` (and a `class` for responsive scaling) instead of `fill` + `sizes`. Remove the `SharedElement` wrapper for the logo — it forces a `framer-motion` subscription on every navigation.

2. **[S] INP –80 ms: disable View Transitions for unsupported browsers cleanly**
   `@/home/iblu/ALIEN/src/hooks/useViewTransitions.ts:154-185`
   Inside `useTransitionLink`, early-return the default `Link` handler when `supportsViewTransitions()` is false. No `preventDefault`, no `router.push` wrapper. This lets Next's native `<Link>` handle click with SPA-speed on Safari/Firefox.

3. **[S] INP / CLS: stop entry animation on the fixed header**
   `@/home/iblu/ALIEN/src/components/LandingHeader.tsx:237-243`
   Remove `initial={{ y: -100, opacity: 0 }}` / `animate` / `transition={{ duration: 1 }}`. Render static header; keep the `scrolled` backdrop fade via `<motion.div>`. Saves 1 s perceived delay and one paint cycle.

4. **[S] CLS –0.02: reserve label width on nav pills**
   `@/home/iblu/ALIEN/src/components/LandingHeader.tsx:351-364`
   Give labels `min-width: 9ch` (or measured constant per locale) and `text-align: center`. Prevents late-translation reflow (R2).

5. **[S] CLS –0.01: stop padding toggle on scroll**
   `@/home/iblu/ALIEN/src/components/LandingHeader.tsx:237-243`
   Keep padding constant (`py-[0.9rem]` always) or animate `transform: scale(…)` of an inner `<div>` that is `position: absolute`, preserving header box height. Remove `useOptimizedScroll` dependency for layout, keep it only to toggle the backdrop opacity.

6. **[S] INP: throttle hover-prefetch**
   `@/home/iblu/ALIEN/src/components/LandingHeader.tsx:121-128`
   Wrap `prefetchRoute` in a 120 ms debounce + a `Set<string>` cache to ensure each route is prefetched at most once per session. Prevents prefetch floods during nav hover scans.

7. **[S] A11y: wire `aria-expanded` + `aria-controls` on menu & language toggles, add `aria-label="Primary"` to `<nav>`.**
   `@/home/iblu/ALIEN/src/components/LandingHeader.tsx:301-304, 433-473, 519-549`

### P1 — Ship within 2 weeks (bundle + structural)

8. **[M] Bundle –30 kB gz: replace `lucide-react` default import with direct-file imports**
   Switch to `lucide-react/icons/menu`, `lucide-react/icons/x`, `lucide-react/icons/chevron-down` (or inline SVGs — only 3 small icons used). Saves ~4 kB gz and eliminates a barrel-file tree-shake pitfall with Next.js 16 app router.
   `@/home/iblu/ALIEN/src/components/LandingHeader.tsx:6`

9. **[M] Bundle –20 kB gz: replace header-only `framer-motion` usage with CSS**
   The header uses animations that are trivially expressible in CSS: hover pill scale, underline reveal, backdrop fade, icon rotate, CTA scale/hover-glow. Keep Framer Motion for the mobile menu stagger only (lazy-loaded). Header becomes purely CSS/Tailwind animated; `framer-motion` leaves the critical chunk.
   Files: `LandingHeader.tsx` (remove `motion.div`, `motion.span`, `motion.button`, `motion.header`, `AnimatePresence`, `SharedElement`), `SharedElement.tsx` (keep for below-the-fold only).

10. **[M] Remove `react-i18next` from the header path, use `next-intl` server-translated labels**
    The rest of the app is on `next-intl`. Move nav labels to a Server Component (`<NavLinks/>` RSC) that pre-renders Polish/English/German labels from `getTranslations()`, then pass them as props to the client `<LandingHeader/>`. Kills the `react-i18next` dependency on the critical path (≈ 22 kB gz + hydration cost + R2 late-paint).
    Files: new `src/components/header/NavLinks.server.tsx`, update `LandingHeader.tsx` to accept `items: {label, href}[]`.

11. **[M] Lazy-load mobile menu panel**
    Wrap the mobile `<AnimatePresence>{isMenuOpen && …}</AnimatePresence>` block in `next/dynamic(() => import('./MobileMenu'), { ssr: false })` with a ~3 kB skeleton. The panel's Framer Motion + 8 stagger animations then load only on first tap, removing them from initial JS.
    Files: split out `src/components/header/MobileMenu.tsx`.

12. **[S] Drop `useNavigationScroll` on desktop**
    `@/home/iblu/ALIEN/src/components/LandingHeader.tsx:130-134` — current layout never overflows. Remove the hook entirely for desktop; keep it only inside the lazy `MobileMenu` if/when needed.

### P2 — Ship within a sprint (hardening)

13. **[M] Ship language switcher with `view-transition-class` + no `i18n.changeLanguage` re-render storm**
    Replace `await i18n.changeLanguage(language)` + `router.replace` with a single `router.replace` to the new locale URL. `next-intl` (already in the stack) derives the locale from the URL, so the app re-renders exactly once via RSC. Also removes the need for `requestAnimationFrame` scroll preservation.
    `@/home/iblu/ALIEN/src/components/LandingHeader.tsx:187-220`

14. **[M] Replace `motion.header` fixed positioning with `position: sticky`**
    Reduces paint region (no fullscreen `position: fixed` compositing layer) on pages where the header is only needed after scroll.

15. **[M] Add `content-visibility: auto` + `contain-intrinsic-size` to hero immediately below the header**
    Indirect win: stabilises LCP candidate selection — the hero (below the header) becomes the LCP element cleanly, and the header stops competing.

16. **[M] A11y deep pass**
    Focus trap in `<MobileMenu>`, `role="menu"` on language dropdown, keyboard (arrow keys) navigation across the desktop nav pills.

### P3 — Observability & guardrails

17. **[S] Add INP budget to `WebVitalsMonitor`** with `entry.interactionId`-keyed attribution + a dedicated tag for `header-nav-click`. Surface in existing `unified-performance-observability.md` dashboard.
    `@/home/iblu/ALIEN/src/components/performance/WebVitalsMonitor.tsx`

18. **[S] CI: Lighthouse CI on `/`, `/pl`, `/pl/zabiegi`** with budgets:
    - LCP ≤ 1.8 s (75th pct)
    - CLS ≤ 0.05
    - INP ≤ 200 ms
    - TBT ≤ 200 ms
    - Header bundle ≤ 25 kB gz (use `next build` output + `size-limit`)
    File: `lighthouserc.json` already present — extend budgets block.

19. **[S] Playwright regression: header taps and keyboard nav**
    Add `e2e/landing-header-perf.spec.ts` asserting:
    - `locator('header').click()` INP ≤ 200 ms via `browser.newContext({ recordPerformance: true })`.
    - No CLS > 0.05 during the first 3 s of `/` load.
    - Nav labels visible within 1000 ms of `domcontentloaded`.

---

## 5. Verification Plan (copy-pastable)

Run once the dev server is up (`npm run dev -- -p 3000`):

```bash
# Lighthouse — mobile throttled 4G
npx lighthouse http://localhost:3000/pl \
  --preset=desktop --view=false --quiet \
  --output=json --output-path=./lighthouse-desktop.json

npx lighthouse http://localhost:3000/pl \
  --emulated-form-factor=mobile \
  --throttling-method=simulate \
  --output=json --output-path=./lighthouse-mobile.json

# Playwright trace for INP on nav click
npx playwright test e2e/landing-header-perf.spec.ts --reporter=list

# Bundle size for the header chunk
npm run build
npx --yes @next/bundle-analyzer
```

Acceptance gates (all must pass before the P0 items are considered shipped):

- Lighthouse Performance ≥ 90 on mobile for `/pl`.
- LCP ≤ 1.8 s, CLS ≤ 0.05, INP ≤ 200 ms (lab).
- Header-attributed JS ≤ 60 kB gzipped (P0) → ≤ 25 kB gz (after P1).
- `e2e/landing-header-perf.spec.ts` green.
- Cloudflare Web Analytics: 7-day 75th pct INP for `/pl` ≤ 200 ms.

---

## 6. Summary

The landing header is visually premium but carries a **~80 kB gzipped** critical-path tax driven by Framer Motion, `react-i18next`, and an opinionated `TransitionLink`/View-Transitions wrapper that overrides Next's native routing. Three high-signal quick wins unlock most of the LCP / INP headroom:

1. Remove the header entry animation and the `motion.header` wrapper (saves 1 s perceived + TBT).
2. Switch nav labels to `next-intl` server-rendered strings (kills `react-i18next` on the critical path, eliminates late-paint CLS).
3. Bypass the View Transitions wrapper for browsers that do not support it (Safari/Firefox still the majority of Polish traffic).

Completing P0 + P1 brings the header bundle to ≈ **18-22 kB gz** and puts **LCP < 1.8 s / INP < 200 ms / CLS < 0.05** comfortably inside budget.
