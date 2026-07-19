# Step 6: Performance & UX Optimization

Step 6 defines measurable UX/performance strategy and operational guardrails for components introduced in Step 5.

## Deliverables

- Strategy JSON: `ai-docs/design-system-refactor/step-6-performance-ux-strategy.json`
- This guide: `ai-docs/design-system-refactor/step-6-performance-ux-optimization.md`

## PerformanceStrategy

Primary measurable targets:

1. TTFCP: <= 1200ms desktop, <= 1800ms mobile
1. TTC (consultation completion): <= 90000ms median
1. LCP: <= 1400ms home desktop, <= 1800ms core routes
1. INP: <= 150ms
1. CLS: <= 0.05
1. TTFB: <= 800ms
1. Lighthouse category minimum: 0.90

## UXPatterns

System-wide patterns:

1. Skeleton-first rendering for deferred blocks and form steps.
1. Suspense at section boundaries, not per small child components.
1. Progressive rendering prioritizing trust/CTA content over decorative layers.
1. Lazy loading and virtualization for heavy lists/media.
1. Intent-driven prefetching only for likely next actions.

## InstrumentationPlan

Events to capture:

1. `perf_ttfcp`
1. `perf_ttc_consultation`
1. `perf_web_vitals`
1. `ux_skeleton_reveal`
1. `ux_error_boundary_fallback`

Telemetry integration:

1. Sentry client/server instrumentation via current runtime configs
1. Analytics endpoints: `/api/dashboard/analytics`, `/api/visits`
1. Dashboard stack:
    - Core Web Vitals dashboard
    - Consultation funnel UX dashboard
    - Accessibility regression watch dashboard

## BudgetRules

1. Route JS budgets by route class (home/marketing/consultation/admin)
1. Vendor chunk budgets for react/three/analytics
1. CSS and asset budgets
1. Color usage governance:
    - semantic token usage required
    - raw hex restricted to token files
1. Accessibility regression thresholds set to zero for critical/serious categories

## CIGuardrails

Required checks in CI:

1. `npm run lint`
1. `npm run typecheck`
1. `npm run tokens:validate`
1. `npm run primitives:validate`

Quality gates:

1. Lighthouse and performance-regression workflows must pass.
1. Visual regression thresholds enforce near-zero layout drift.
1. Accessibility checks enforce WCAG AAA and keyboard/focus parity.
1. High-risk surfaces require canary and rollback conditions.

## Implementation Notes

1. Keep Step 6 JSON as the single operational strategy contract.
1. Wire metric events into existing perceived timing and analytics capture points.
1. Block rollout expansion whenever CWV or accessibility budgets regress.
1. Review thresholds quarterly or after major infrastructure changes.
