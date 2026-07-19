---
trigger: model_decision
description: Performance optimization rules for the ALIEN platform
---

# Performance Optimization

## Targets

- Lighthouse >= 90
- LCP < 1.8s
- CLS < 0.1
- INP < 200ms
- TTFB < 800ms
- Load < 2s

## Optimization Strategies

### Bundle Size
- Minimize client JS bundles
- Lazy load heavy components (3D, charts)
- Use dynamic imports for non-critical paths
- Avoid heavy dependencies

### Rendering
- Prefer SSR/Server Components by default
- Client Components only when necessary (interactivity, hooks, browser APIs)
- Use `next/dynamic` for code splitting
- Optimize images with `next/image`

### Caching
- Use ISR for static-heavy pages
- Redis/Upstash for server-side caching
- Browser cache headers for static assets
- Service worker for offline-capable resources

### Core Web Vitals
- Defer heavy visuals until trust and consultation content are visible
- Premium glass effects only within performance budgets
- Use `loading="lazy"` for below-the-fold images
- Preload critical fonts and hero images

## Build Troubleshooting

If build fails:
1. Use `/build-fix` workflow
2. Analyze error messages
3. Fix incrementally
4. Verify after each fix

For ALIEN: use `NODE_OPTIONS='--max-old-space-size=6144' npm run build`

## Notes

- Run `npm run analyze` for bundle analysis (ANALYZE=true)
- Monitor real user metrics via `src/components/RealUserMonitoring.tsx`
- Keep WebGL quality modes adaptive to device capability
