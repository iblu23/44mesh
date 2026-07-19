# Cennik Performance Optimization Validation and Regression Testing Protocol

## Objective

This protocol defines the release-blocking validation process for performance optimization work on the `cennik` route of `artmedicalcenter.com`, with emphasis on:

- reduction of the `analytics-vendor` payload
- elimination of avoidable legacy JavaScript overhead
- preservation of premium UI, motion, and interaction fidelity
- preservation of consent-gated analytics behavior and route functionality

The optimization is considered successful only if performance gains are demonstrated with build artifacts and runtime evidence, while the visual and functional experience remains unchanged.

## Scope

### Primary route under test

- `https://artmedicalcenter.com/cennik`

### Locale parity routes

- `https://artmedicalcenter.com/pl/cennik`
- `https://artmedicalcenter.com/en/cennik`
- `https://artmedicalcenter.com/de/cennik`

### Primary implementation references

- `src/app/[locale]/(marketing)/cennik/page.tsx`
- `src/components/UnifiedPriceList.tsx`
- `src/hooks/usePriceListSSE.ts`
- `src/components/performance/PriceListWebVitals.tsx`
- `src/utils/performanceMonitoring.ts`
- `src/app/components/ConsentGatedAnalytics.tsx`
- `src/app/components/PartytownExperimentBootstrap.tsx`
- `ai-docs/observability/analytics-route-decoupling-validation.md`
- `src/components/pricing/TEST_PLAN.md`

### Implementation note

The repository does not currently contain `src/components/RealUserMonitoring.tsx`. For field telemetry validation, use the live route instrumentation in `src/components/performance/PriceListWebVitals.tsx`, backed by the shared `RealUserMonitoring` utility in `src/utils/performanceMonitoring.ts`.

## Release Gate

The optimization passes only when all four modules in this protocol pass.

### Required evidence package

- before/after bundle analysis artifacts from `.next/analyze`
- before/after chunk and total JS comparison sheet
- PSI audit captures for the production route
- RUM snapshots covering at least one controlled observation window after deployment
- cross-browser execution log with console validation
- regression checklist completion for filters, sorting, currency, SSE, consent, and premium visuals

## Module 1. Build Artifact and Bundle Validation

### Runtime Goal

Prove that the shipped client bundle is smaller in the intended areas, specifically the `analytics-vendor` payload and route-relevant JavaScript for `cennik`, without shifting weight into polyfills or unrelated initial chunks.

### Preconditions

1. Install dependencies.
2. Ensure a clean build output.
3. Capture a baseline from the pre-optimization branch, tag, or artifact set.
4. Capture the optimized build using the same environment and Node version.

### Commands

Run the following on both baseline and optimized revisions:

```bash
npm run analyze
npm run analyze:deep
npm run check:bundle
npm run check:bundle:ci
```

### Artifact inspection targets

Inspect the generated `.next/analyze` directory and preserve the following files for both revisions:

- `.next/analyze/bundle-treemap.html`
- `.next/analyze/bundle-stats.json`
- `.next/analyze/source-map-explorer.html`
- `.next/analyze/source-map-explorer.json`

### Static analysis procedure

1. Open `.next/analyze/bundle-treemap.html` and identify the chunk group labeled `analytics-vendor`.
2. If the chunk name has changed because of hashing or chunk rebalancing, resolve the equivalent bundle by module membership.
3. Confirm that the analytics bundle still contains the expected vendors only when applicable, such as:
    - `posthog-js`
    - `mixpanel-browser`
    - deferred analytics bootstrap code
    - Partytown experiment bootstrap code, when enabled by flags
4. Confirm that `cennik` initial chunks no longer include unnecessary analytics modules before consent and verified interaction.
5. Confirm that route entry chunks for `cennik` are not inflated by unrelated analytics code paths.

### Comparative metrics

Record all values in raw bytes and gzip size where available.

| Metric                           | Baseline | Optimized | Delta | Pass criterion                                  |
| -------------------------------- | -------: | --------: | ----: | ----------------------------------------------- |
| `analytics-vendor` chunk size    |          |           |       | Must decrease                                   |
| Total client-side JS             |          |           |       | Must not increase unless justified and approved |
| Largest single chunk             |          |           |       | Must not exceed budget                          |
| First-load shared JS             |          |           |       | Must not exceed budget                          |
| Polyfills chunk                  |          |           |       | Must stay flat or decrease                      |
| `cennik` route initial chunk set |          |           |       | Must be purged of unnecessary analytics payload |

### Legacy overhead audit

Validate the following explicitly:

1. The polyfills chunk has not grown between baseline and optimized builds.
2. The `cennik` route does not receive advanced analytics vendor code in its initial execution path.
3. Legacy JavaScript bytes reported by PSI do not increase.
4. No new broad-spectrum compatibility package, polyfill entry, or legacy transpilation payload was introduced to offset the optimization.

### CI/CD guardrails

The bundle budgets are enforced by `scripts/check-bundle-size.ts`.

Current global thresholds:

- first-load shared JS: `500 KB` gzip
- largest single chunk: `230 KB` gzip
- total client-side JS: `2500 KB` gzip

Validation rules:

1. `npm run check:bundle` may tolerate a 10% local overflow and is informational during development.
2. `npm run check:bundle:ci` is the release gate and must pass with `0%` overflow.
3. A passing global bundle check does not replace the route-specific `analytics-vendor` comparison. Both must pass.

### Module 1 pass criteria

- `analytics-vendor` is reduced relative to baseline.
- total client-side JS does not regress materially
- polyfills chunk is flat or smaller
- `cennik` initial route chunks are free of unnecessary analytics payload
- `npm run check:bundle:ci` passes without threshold exceptions

### Module 1 fail conditions

- `analytics-vendor` is unchanged or larger without written approval
- polyfills grow as a side effect of the change
- route entry chunks for `cennik` still carry deferred analytics code unnecessarily
- CI bundle enforcement requires manual threshold loosening

## Module 2. Runtime Performance and Observability

### Compatibility Goal

Demonstrate that the bundle reduction produces measurable runtime benefits on the live route, while protecting interaction quality and telemetry integrity.

### Laboratory testing

Run production PSI audits against:

- `https://artmedicalcenter.com/cennik`

Recommended additional parity checks:

- `https://artmedicalcenter.com/pl/cennik`
- `https://artmedicalcenter.com/en/cennik`
- `https://artmedicalcenter.com/de/cennik`

Capture at minimum:

- Legacy JavaScript bytes
- First Contentful Paint
- Largest Contentful Paint
- Total main-thread work
- JavaScript execution time

### PSI execution protocol

1. Run at least 3 PSI measurements per route.
2. Record median and worst observed values.
3. Use the same device class and network assumptions across baseline and optimized comparisons.
4. Preserve the full PSI export or screenshots for audit traceability.

### Target thresholds

The route budget in `next.config.ts` defines:

- LCP: `< 1800ms`
- INP: `< 150ms`
- CLS: `< 0.05`

Use these as the route-specific acceptance criteria. If PSI fluctuates above target, the median of repeated controlled runs must still remain within budget and no regression trend may be present.

### Field testing and RUM validation

Use the live instrumentation on the price list route:

- `src/components/performance/PriceListWebVitals.tsx`
- `src/utils/performanceMonitoring.ts`

Validate:

1. price-list vitals collection initializes successfully on the `cennik` route
2. metrics are reported on `pagehide` and `visibilitychange`
3. no telemetry gap is introduced by deferred analytics initialization
4. route-level metrics remain available in `window.__PRICE_LIST_METRICS__` during debug inspection when enabled

### Interaction analysis

Perform an interaction-focused audit on:

- doctor selection
- search filtering
- category and subcategory toggles
- currency changes
- consultation CTA activation

Confirm:

1. there is zero increase in INP versus baseline
2. no visible increase in interaction delay or deferred paint latency
3. no new long-task clusters appear after route hydration or after first verified interaction
4. advanced vendor initialization on `cennik` does not interfere with the first meaningful interaction

### Analytics and observability checkpoints

Validate the route-decoupling checkpoints described in `ai-docs/observability/analytics-route-decoupling-validation.md`:

- `slim_init_complete`
- `awaiting_verified_interaction`
- `verified_interaction`
- `advanced_init_cennik_interaction`
- `vendor_init`

For `cennik`, the pass condition is strict:

1. slim analytics bootstrap may initialize after consent gates pass
2. advanced vendor initialization must not occur before a trusted click or keydown
3. post-consent analytics fidelity must remain intact after deferral

### Module 2 pass criteria

- PSI shows reduced or unchanged legacy JavaScript bytes
- FCP, LCP, total main-thread work, and JS execution time are improved or neutral
- route budget remains within target or shows no negative trend
- no INP or interaction-latency regression is observed
- RUM telemetry and analytics QA checkpoints remain intact

### Module 2 fail conditions

- legacy JavaScript bytes do not improve or regress materially
- LCP, main-thread work, or JS execution time worsens beyond acceptable variance
- deferred analytics initialization delays user-visible interactions
- telemetry emission, QA checkpoints, or page-lifecycle reporting break

## Module 3. Cross-Browser Compatibility Matrix

### Regression Goal

Verify that the optimization behaves consistently across supported browsers and device classes, with no console instability, no analytics sequencing failures, and no visual degradation.

### Mandatory browser matrix

| Browser                | Platform |
| ---------------------- | -------- |
| Chrome latest stable   | Desktop  |
| Chrome latest stable   | Android  |
| Edge latest stable     | Desktop  |
| Firefox latest stable  | Desktop  |
| Safari 16.4+           | macOS    |
| Safari latest          | macOS    |
| Safari 16.4+ or latest | iOS      |

### Verification criteria per browser

For each browser and device pair, validate all of the following on the `cennik` route:

1. zero runtime console errors
2. no uncaught promise rejections
3. doctor filtering and ordering work as expected
4. search and category filtering work as expected
5. currency switching updates price rendering correctly
6. SSE updates are received when the backend emits `price-list-updated`
7. analytics events fire only after consent and according to deferred-init rules
8. premium UI panels, glass surfaces, transitions, and animations show no visual regressions

### Execution guidance

1. Use production builds only.
2. Validate in real Safari environments for macOS and iOS; do not substitute Chromium emulation.
3. Capture:
    - browser version
    - OS version
    - console log output
    - screenshots before and after interaction
    - short screen recording for deferred analytics and SSE flows when possible

### Visual regression checklist

For each browser, confirm:

- no layout shift in the pricing header or doctor strip
- no broken glass blur, gradient, or border styling
- no degraded animation curve timing
- no font fallback or spacing rhythm drift
- no collapsed or clipped CTA, filter, or pricing panels

### Module 3 pass criteria

- every browser in the matrix completes the flow without runtime errors
- analytics consent and deferred initialization behave consistently
- premium visuals and motion remain visually equivalent to baseline

### Module 3 fail conditions

- any supported browser shows console errors, broken filtering, broken currency rendering, or broken analytics sequencing
- Safari or Firefox shows visual or interaction regressions not present in Chromium

## Module 4. Regression and Constraint Compliance

### Goal

Prove that the optimization did not introduce regressions in pricing functionality, consent compliance, or premium presentation, and certify that the gain came from payload and execution-path changes rather than UI simplification.

### Functional integrity checklist

Validate against the live implementation and the existing pricing test plan in `src/components/pricing/TEST_PLAN.md`.

Required flows:

1. search filters procedures in real time
2. doctor filtering preserves expected ordering and state
3. category and subcategory filters compose correctly with doctor and search filters
4. currency switching updates all displayed values and preserves fallback behavior
5. SSE updates trigger refresh behavior and show the live update notice without page instability
6. consultation CTA remains clickable and tracked

### Consent and security compliance

Validate the following against:

- `src/app/components/ConsentGatedAnalytics.tsx`
- `src/app/components/PartytownExperimentBootstrap.tsx`
- `ai-docs/observability/analytics-route-decoupling-validation.md`

Required outcomes:

1. consent gating behavior is unchanged
2. analytics load only when `hasConsented && preferences.analytics` is satisfied
3. marketing vendors remain suppressed when marketing consent is absent
4. Partytown experiment remains off unless explicit feature flags enable it
5. deferred initialization does not bypass privacy or consent checks

### Visual fidelity certification

Confirm no changes were made to:

- pricing design tokens
- typography scale
- premium motion curves
- glassmorphism layers
- spacing rhythm
- premium components used by the `cennik` route

Evidence sources:

- `src/components/UnifiedPriceList.tsx`
- `src/components/pricing/DESIGN_SYSTEM.md`
- before/after screenshots and recordings

### Constraint verification statement

The optimization may pass only if it can be explicitly certified that it was achieved through the following technical levers only:

- script payload reduction
- execution timing deferral
- route scoping
- dependency entrypoint selection

The optimization must not rely on:

- simplified premium visuals
- downgraded motion quality
- reduced component richness
- disabled interaction affordances
- token or design-system dilution

### Mandatory certification text

Use this release note wording in the QA sign-off:

> Performance gains on `cennik` were achieved through script payload reduction, execution timing deferral, route scoping, and dependency entrypoint selection only. No premium visual elements, motion curves, design tokens, or pricing interactions were simplified, removed, or downgraded.

### Module 4 pass criteria

- all core pricing interactions pass
- consent behavior remains compliant and unchanged
- visual and motion fidelity remain intact
- the optimization strategy can be certified as payload- and execution-path-focused only

### Module 4 fail conditions

- any pricing flow regresses
- any consent or deferred-init rule changes behavior
- any premium visual or motion element is downgraded
- the improvement depends on reducing UI richness rather than reducing JavaScript cost

## Final Sign-Off Template

| Module                                   | Status      | Notes |
| ---------------------------------------- | ----------- | ----- |
| 1. Build Artifact and Bundle Validation  | PASS / FAIL |       |
| 2. Runtime Performance and Observability | PASS / FAIL |       |
| 3. Cross-Browser Compatibility Matrix    | PASS / FAIL |       |
| 4. Regression and Constraint Compliance  | PASS / FAIL |       |

### Final release decision

- Release approved only if all four modules are `PASS`
- Any single `FAIL` blocks release
- Any unresolved discrepancy in bundle attribution, consent behavior, or visual fidelity requires re-test after remediation

## Recommended Execution Order

1. Baseline capture
2. Optimized build capture
3. Module 1 artifact verification
4. Module 2 PSI and RUM validation
5. Module 3 browser matrix execution
6. Module 4 regression and certification sign-off

## Audit Notes

- Use identical environment variables and feature flags for baseline and optimized comparisons.
- If Partytown experiment flags are enabled for testing, repeat the analytics verification with the flags disabled before sign-off.
- Treat any chunk renaming as non-exculpatory. Module membership and route attribution must still prove the payload reduction.
- Preserve all artifacts with timestamps so CI, QA, and engineering can reproduce the conclusion.
