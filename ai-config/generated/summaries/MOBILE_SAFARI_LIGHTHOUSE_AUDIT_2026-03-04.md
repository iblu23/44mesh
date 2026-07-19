# Mobile + Safari Performance Audit (2026-03-04)

## Scope

Production profiling on key marketing routes:

- `/pl`
- `/pl/zabiegi`
- `/pl/kontakt`
- `/pl/galeria`

Methods:

- Lighthouse mobile performance sweep (JSON reports in `test-results/lighthouse/*.mobile.json`)
- Lighthouse quality sweep for accessibility/best-practices/SEO (JSON reports in `test-results/lighthouse/*.quality.json`)
- Playwright WebKit runtime profiling (iPhone viewport + Safari UA)

## Lighthouse (Mobile) Results

| Route         | Perf |   FCP |    LCP |    SI |   TBT |   CLS |
| ------------- | ---: | ----: | -----: | ----: | ----: | ----: |
| `/pl`         |   50 | 2.32s |  6.51s | 6.16s | 778ms | 0.003 |
| `/pl/zabiegi` |   37 | 3.11s | 10.50s | 6.78s | 272ms | 0.470 |
| `/pl/kontakt` |   54 | 2.24s |  8.16s | 5.63s | 573ms | 0.009 |
| `/pl/galeria` |   30 | 2.39s |  8.93s | 6.13s | 549ms | 0.609 |

Largest recurring opportunities:

- `render-blocking-resources` (917ms–1306ms)
- `unused-javascript` (180ms–370ms)
- `uses-responsive-images` (70ms–110ms)
- `legacy-javascript` (up to 150ms)

## Lighthouse Quality (Mobile)

| Route         | Accessibility | Best Practices | SEO |
| ------------- | ------------: | -------------: | --: |
| `/pl`         |            82 |            100 |  92 |
| `/pl/zabiegi` |            91 |             96 |  92 |
| `/pl/galeria` |            93 |            100 |  92 |

Top accessibility defects on `/pl`:

- `button-name` (4 items)
- `link-name` (2 items)
- `color-contrast` (1 item)
- `heading-order` (1 item)
- `meta-description`

## WebKit (Safari Engine) Runtime Snapshot

Measured with Playwright WebKit (390x844 viewport, Safari iOS UA):

| Route         | Status | Nav Time |   DCL |  Load | Resources | Transfer |
| ------------- | -----: | -------: | ----: | ----: | --------: | -------: |
| `/pl`         |    200 |   4267ms | 256ms | 335ms |        95 |    703KB |
| `/pl/zabiegi` |    200 |   1494ms |  85ms | 114ms |        72 |     68KB |
| `/pl/kontakt` |    200 |   2002ms |  70ms | 119ms |        70 |     59KB |
| `/pl/galeria` |    200 |   2034ms |  75ms | 113ms |        77 |    146KB |

Safari feature support checks:

- `backdrop-filter`: supported
- `100dvh`: supported
- `-webkit-fill-available`: supported
- Console errors: none

## Prioritized Remediation Backlog

### P0 (highest impact, preserve current premium visuals)

1. **Reduce render-blocking CSS/JS critical path**
    - Inline only truly critical above-fold CSS for `/pl`, defer non-critical style layers where safe.
    - Defer non-essential client bundles in hero/marketing sections with `next/dynamic` and low-priority hydration.
    - Expected impact: **~0.8–1.3s** faster first render window.

2. **Fix CLS on `/pl/zabiegi` and `/pl/galeria`**
    - Reserve fixed media/card heights for above-fold carousels/grids.
    - Ensure all `Image` usage has stable dimensions/sizes and no late font/layout pushes.
    - Expected impact: CLS from **0.47/0.61** toward **<0.10**.

3. **LCP image path hardening**
    - Mark true hero/LCP image as `priority`, verify responsive `sizes`, and use preconnect/preload where beneficial.
    - Ensure no post-load filter/animation delays LCP paint.
    - Expected impact: LCP reduction by **1.0–2.5s** on heavy pages.

### P1 (high value)

4. **Trim unused JS by route**
    - Split heavy motion/effects bundles behind in-view triggers.
    - Keep WebGL/effects disabled on low-power/touch contexts where already guarded.
    - Expected impact: **~180–370ms** lower main-thread pressure.

5. **Accessibility fixes on `/pl`**
    - Add discernible names for icon-only buttons/links.
    - Correct heading hierarchy in hero/section structure.
    - Fix low-contrast token pair(s) while preserving brand palette (token-level tweak, not ad-hoc color changes).
    - Add/verify per-locale meta descriptions.

6. **Safari interaction smoothness pass**
    - Confirm all scroll/gesture handlers are passive unless `preventDefault` is required.
    - Keep blur intensity adaptive for coarse pointers and avoid blur+fixed overuse above fold.

### P2 (strategic optimization)

7. **Route budget policy**
    - Set route budgets for mobile: LCP < 2.5s, CLS < 0.1, TBT < 200ms (lab target).
    - Add CI Lighthouse check for `/pl`, `/pl/zabiegi`, `/pl/galeria` deltas.

8. **Image pipeline refinement**
    - Audit source dimensions and quality settings for gallery/procedure assets.
    - Generate tighter responsive variants for dominant mobile breakpoints.

## Artifact Locations

- Mobile performance reports: `test-results/lighthouse/*.mobile.json`
- Quality reports: `test-results/lighthouse/*.quality.json`
- Bundle analyzer outputs: `.next/analyze/client.html`, `.next/analyze/nodejs.html`, `.next/analyze/edge.html`

## P0 Implementation Completed

Implemented code changes:

1. **Reduced global marketing-route runtime overhead**
    - Removed always-on page transition wrappers from marketing layout.
    - File: `src/app/[locale]/(marketing)/layout.tsx`

2. **Deferred expensive intro background media on mobile/touch contexts**
    - `PageIntroBackground` now delays `PhotoGridCarousel` and skips it on mobile/reduced-motion.
    - File: `src/components/PageIntroBackground.tsx`

3. **Stabilized loading layout for procedures route (CLS fix)**
    - Replaced spinner-only loading state with fixed-height premium skeleton scaffolding.
    - File: `src/components/DetailedProcedures.tsx`

4. **Stabilized loading layout for gallery route (CLS fix)**
    - Replaced compact spinner with fixed grid skeleton and reserved route min-height while lazy gallery hydrates.
    - File: `src/components/Gallery.tsx`, `src/components/Gallery3D.tsx`

5. **Hardened mobile homepage LCP candidate behavior**
    - Mobile now skips the above-fold team carousel in Hero to avoid late lazy-image LCP candidates.
    - File: `src/components/Hero.tsx`

6. **Deferred non-critical homepage sections with skeleton placeholders**
    - Added stable loading placeholders for `FeaturedGallery`, `AboutSection`, and `Partners` dynamic imports.
    - File: `src/app/[locale]/(marketing)/page.tsx`

Validation status:

- `npm run typecheck` ✅
- `npm run lint` ✅ (pre-existing warnings only)
- `npm run build` ✅

## Post-P0 Lighthouse (Mobile) Spot Check

Final measured results:

| Route         | Perf |   FCP |   LCP |   TBT |   CLS |
| ------------- | ---: | ----: | ----: | ----: | ----: |
| `/pl`         |   69 | 2.40s | 5.77s | 194ms | 0.000 |
| `/pl/zabiegi` |   71 | 3.13s | 3.13s | 346ms | 0.000 |
| `/pl/galeria` |   94 | 2.39s | 2.39s | 126ms | 0.000 |

Baseline vs post-P0 (selected deltas):

- `/pl/zabiegi`: Perf **37 → 71**, CLS **0.470 → 0.000**, LCP **10.50s → 3.13s**
- `/pl/galeria`: Perf **30 → 94**, CLS **0.609 → 0.000**, LCP **8.93s → 2.39s**
- `/pl`: Perf **50 → 69**, TBT **778ms → 194ms**, CLS **0.003 → 0.000**, LCP **6.51s → 5.77s**

Generated post-P0 reports:

- `test-results/lighthouse-postp0/*.mobile.json`
