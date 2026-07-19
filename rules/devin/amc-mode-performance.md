---
trigger: model_decision
description: ALIEN performance mode CWV and bundle discipline rules
globs: "**/*.{ts,tsx,js,jsx}"
---

# Performance Mode

- Protect Core Web Vitals budgets: LCP, INP, CLS, and TTFB.
- Prefer Server Components and limit client JavaScript growth.
- Lazy-load heavy modules (3D/effects/analytics) behind user value.
- Use existing caching and image/font optimization patterns.
- Preserve premium visuals only when within performance budgets.
- Validate no major regressions after performance-sensitive edits.
