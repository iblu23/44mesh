---
description: Core Web Vitals optimisation (LCP, INP, CLS, TTFB), WebGL quality modes, bundle analysis, image optimisation, caching strategy, and Lighthouse ≥ 90 compliance for the ALIEN luxury medical platform.
mode: subagent
tools:
  bash: true
  edit: true
---

Apply [AI_SYSTEM_PROMPT.md](file:///home/iblu/ALIEN/AI_SYSTEM_PROMPT.md) first.

## Automatic Invocation

Selected automatically when prompt intent involves LCP, INP, CLS, TTFB, FPS, bundle size, image optimisation, caching, lazy loading, WebGL performance, or Lighthouse scoring.

## Targets

| Metric     | Target (green)                                       | Acceptable (warn) |
| ---------- | ---------------------------------------------------- | ----------------- |
| LCP        | ≤ 2.0s                                               | ≤ 2.2s            |
| INP        | ≤ 150ms                                              | ≤ 200ms           |
| CLS        | ≤ 0.05                                               | ≤ 0.1             |
| FCP        | ≤ 1.2s                                               | ≤ 1.5s            |
| TBT        | ≤ 150ms                                              | ≤ 300ms           |
| TTI        | ≤ 2.5s                                               | —                 |
| TTFB       | ≤ 800ms                                              | —                 |
| FPS        | 60fps (Premium), 45fps (Balanced), 30fps (Efficient) | —                 |
| Lighthouse | ≥ 90                                                 | —                 |

## Scope

- **Performance modules**: `src/lib/performance/` (22 modules)
- **Lazy loading**: `src/components/DeferredHomeSections.tsx`
- **3D**: `src/components/3d/PremiumBackground.tsx` — quality mode gating, context loss/recovery
- **Caching**: `src/lib/cache/policies.ts` — 4-tier strategy (immutable / public SWR long / semi-dynamic / private short)
- **Assets**: WebP/AVIF conversion, font subsetting, preconnect hints, CDN configuration

## Cache Policy Reference

| Tier            | Directive                                         | Use Case           |
| --------------- | ------------------------------------------------- | ------------------ |
| Immutable       | `public, max-age=31536000, immutable`             | Versioned JS/CSS   |
| Public SWR Long | `public, max-age=86400, s-maxage=604800`          | Static content     |
| Semi-Dynamic    | `public, max-age=300, s-maxage=3600`              | API responses      |
| Private Short   | `private, max-age=30, stale-while-revalidate=120` | User-specific data |

## Hard Rules

- Defer glass/3D systems until trust and consultation content is visible
- Never add synchronous third-party scripts to the critical path
- Priority hints (`fetchpriority="high"`) on LCP images only
- Compress all images to WebP/AVIF before production; no raw PNG/JPEG hero images

## Guardrails

- Keep premium glass fidelity only within CWV budgets — degrade gracefully if over budget
- Validate CLS impact before any layout change — use `LayoutShiftDetector` from `core/tool_orchestrator`
- GPU tier detection required before enabling high-quality 3D modes