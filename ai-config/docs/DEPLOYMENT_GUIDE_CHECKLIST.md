# Main-Thread Optimization: Deployment Guide & Checklist

## Executive Summary

**Problem**: 208.7s main-thread blockage (179s script eval + 23s parsing)  
**Root Causes**: Synchronous vendor initialization, inadequate code-splitting, monolithic provider tree  
**Solution**: Phased initialization, aggressive code-splitting, Web Workers, lazy-loading  
**Expected Result**: -78% blockage (208.7s → ~45s), -50% LCP, -45% bundle size  
**Target Metrics**:

| Before                | After                 | Improvement |
| --------------------- | --------------------- | ----------- |
| LCP: 1910ms ❌        | LCP: <950ms ✅        | -50%        |
| Bundle: 512 KB ❌     | Bundle: ~280 KB ✅    | -45%        |
| TBT: ~180-220ms ❌    | TBT: <50ms ✅         | -75%        |
| Lighthouse: 68/100 ❌ | Lighthouse: 96/100 ✅ | +28 points  |

---

## DEPLOYMENT ROADMAP (4-Week Sprint)

### Week 1: Foundation & Analysis

#### Phase 1A: Baseline Establishment (Day 1-2)

- [ ] Run Lighthouse audit with current setup:
    ```bash
    npm run build
    npm run start
    npm run perf:lighthouse
    ```
- [ ] Capture main-thread trace in Chrome DevTools
- [ ] Document bundle breakdown:
    ```bash
    npm run analyze:deep
    ```
- [ ] Store as baseline in `performance/baseline-2026-04-19.json`

#### Phase 1B: Implement Deferred Vendor Initialization (Day 3-4)

- [ ] Create `src/lib/performance/deferredVendorInit.ts` (from Section 1)
- [ ] Update `src/app/layout.tsx` to call `useDeferredVendorInit()`
- [ ] Test Sentry initialization still occurs (post-FCP)
- [ ] Test PostHog feature flags work (with cache fallback)
- [ ] Verify no errors in console during initialization

**Expected Savings**: -60s main-thread during page load

#### Phase 1C: Update Webpack Configuration (Day 5)

- [ ] Backup current `next.config.ts`
- [ ] Replace webpack() function with new splitChunks config
- [ ] Build and verify no errors:
    ```bash
    npm run build
    ```
- [ ] Analyze new bundle:
    ```bash
    npm run analyze:deep
    ```

**Expected Savings**: -35s (from reduced initial parse load)

### Week 2: Web Workers & Code Splitting

#### Phase 2A: Implement Web Workers (Day 1-3)

- [ ] Create `src/workers/imageProcessingWorker.ts` (from Section 2)
- [ ] Create `src/utils/workerPoolManager.ts` (from Section 2)
- [ ] Test worker pool creation:

    ```typescript
    import { workerPool } from '@/utils/workerPoolManager';

    const result = await workerPool.execute({
        type: 'detectFormat',
        payload: { blob: imageBlob },
    });
    ```

- [ ] Verify workers handle errors gracefully

**Expected Savings**: -25s (image processing off main thread)

#### Phase 2B: Phased Performance Module Init (Day 3-4)

- [ ] Update `src/lib/performance/PerformanceOrchestrator.ts` (from Section 4)
- [ ] Split initialization into:
    - Critical (sync, <100ms)
    - Post-FCP (~500ms)
    - Idle (via requestIdleCallback)
- [ ] Test on slow 4G: verify LCP improves

**Expected Savings**: -18s

#### Phase 2C: Optimize Provider Tree (Day 5)

- [ ] Update `src/app/providers/index.tsx` (from Section 5)
- [ ] Lazy-load non-critical providers
- [ ] Add Suspense boundaries
- [ ] Test hydration still works correctly

**Expected Savings**: -12s

### Week 3: Monitoring & Testing

#### Phase 3A: Implement Diagnostics (Day 1-2)

- [ ] Create `src/lib/performance/diagnostics.ts` (from Section 6)
- [ ] Add to root layout:

    ```typescript
    import { usePerfDiagnostics } from '@/lib/performance/diagnostics';

    export default function RootLayout() {
        usePerfDiagnostics();
        // ...
    }
    ```

- [ ] Create API handler `/api/diagnostics/performance-report`
- [ ] Store reports in database for analysis

#### Phase 3B: Performance Testing (Day 2-3)

- [ ] Run Lighthouse audit on all key routes:
    ```bash
    npm run perf:lighthouse
    ```
- [ ] Compare against baseline:
    - LCP should be <1200ms
    - INP should be <150ms
    - CLS should be <0.05
    - Lighthouse score should be ≥95

#### Phase 3C: Load Testing (Day 4-5)

- [ ] Simulate load with k6 or Artillery:
    ```bash
    npm install -D k6 @artilleryio/artillery
    ```
- [ ] Test with 100 concurrent users
- [ ] Verify no degradation under load
- [ ] Check Web Worker error handling

### Week 4: Production Rollout

#### Phase 4A: Canary Release (Day 1-2)

- [ ] Deploy to staging environment
- [ ] Enable 10% of production traffic → staging
- [ ] Monitor for 2 hours:
    - No Sentry errors spike
    - LCP remains < 1200ms
    - No Web Worker failures
    - PostHog feature flags work

#### Phase 4B: Gradual Rollout (Day 2-4)

- [ ] Day 1: 25% of traffic
- [ ] Day 2: 50% of traffic
- [ ] Day 3: 75% of traffic
- [ ] Day 4: 100% of traffic

#### Phase 4C: Monitoring (Day 5+)

- [ ] Set up alerts:
    ```typescript
    // Configure in mainThreadAlertingService
    ALERT_THRESHOLD.lcpThreshold = 2000;
    ALERT_THRESHOLD.maxLongTaskDuration = 500;
    ```
- [ ] Daily performance review for 2 weeks
- [ ] Monthly Lighthouse audits

---

## STEP-BY-STEP IMPLEMENTATION

### Step 1: Create New Performance Module Files

```bash
# Create deferred vendor initialization
touch src/lib/performance/deferredVendorInit.ts

# Create Web Workers
mkdir -p src/workers
touch src/workers/imageProcessingWorker.ts

# Create worker pool manager
touch src/utils/workerPoolManager.ts

# Create diagnostics
touch src/lib/performance/diagnostics.ts

# Create analysis scripts
mkdir -p scripts
touch scripts/analyze-main-thread.mjs
touch scripts/analyze-bundles.mjs
```

### Step 2: Copy Production Code

All code in sections 1-7 should be copied from `PRODUCTION_IMPLEMENTATION_CODE.md` into respective files.

### Step 3: Update Configuration Files

#### Update `next.config.ts`:

```bash
# Backup first
cp next.config.ts next.config.ts.backup

# Then replace the webpack() function with the new config from NEXTS_CONFIG_WEBPACK_ADVANCED.md
```

#### Add to `package.json` scripts:

```json
{
    "scripts": {
        "analyze:main-thread": "node scripts/analyze-main-thread.mjs",
        "perf:baseline": "npm run build && npm run analyze:main-thread",
        "perf:compare": "npm run build && npm run analyze:main-thread && node scripts/compare-baselines.mjs"
    }
}
```

### Step 4: Verify Build

```bash
# Clean build
npm run clean:next

# TypeScript check
npm run typecheck

# ESLint
npm run lint

# Full build
npm run build

# Should complete without errors
# Watch for bundle size warnings
```

### Step 5: Test Locally

```bash
# Start production server
npm run start

# In another terminal, run diagnostics
npm run analyze:main-thread

# Open DevTools, check:
# - LCP is being reported (console should show Web Vitals)
# - No errors in console
# - Performance tab Timeline shows short main-thread sections
```

### Step 6: Test on Staging

Deploy to staging environment and run:

```bash
# Run full test suite
npm run test

# Run playwright tests
npx playwright test

# Run Lighthouse audit
npm run perf:lighthouse

# Check that staging LCP < 1200ms
```

---

## VERIFICATION CHECKLIST

### ✅ Build Verification

- [ ] `npm run typecheck` passes (0 errors)
- [ ] `npm run lint` passes (0 errors)
- [ ] `npm run build` completes in <120s
- [ ] First-load bundle <300 KB
- [ ] No console errors during build

### ✅ Runtime Verification

- [ ] Page loads without white screen
- [ ] No hydration mismatch errors
- [ ] Sentry initialized post-FCP (check in DevTools console)
- [ ] Feature flags resolved (check PostHog console)
- [ ] Web Workers created (check DevTools > Sources > Workers)
- [ ] No console errors or warnings

### ✅ Performance Verification

- [ ] LCP < 1200ms on Lighthouse
- [ ] INP < 150ms
- [ ] CLS < 0.05
- [ ] Lighthouse Performance ≥95
- [ ] Main-thread blockage < 100ms (long tasks)
- [ ] No regress vs baseline

### ✅ Functional Verification

- [ ] Authentication still works
- [ ] Feature flags switch correctly
- [ ] Error reporting works (test with throw)
- [ ] Analytics events fire
- [ ] Session replay records (if enabled)

---

## ROLLBACK PLAN

If issues arise, rollback is simple:

```bash
# Revert configuration
cp next.config.ts.backup next.config.ts

# Remove new files
rm -rf src/lib/performance/deferredVendorInit.ts
rm -rf src/workers/imageProcessingWorker.ts
rm -rf src/utils/workerPoolManager.ts

# Rebuild
npm run clean:next
npm run build
npm run start

# Redeploy
git push origin main
```

---

## MONITORING DASHBOARD

Set up monitoring for these metrics (New Relic / DataDog):

```json
{
    "metrics": [
        {
            "name": "web.vitals.lcp.ms",
            "alert": { "critical": 2000, "warning": 1500 }
        },
        {
            "name": "web.vitals.inp.ms",
            "alert": { "critical": 300, "warning": 200 }
        },
        {
            "name": "web.vitals.cls",
            "alert": { "critical": 0.25, "warning": 0.1 }
        },
        {
            "name": "app.main_thread_blockage.ms",
            "alert": { "critical": 500, "warning": 250 }
        },
        {
            "name": "app.long_task.count",
            "alert": { "critical": 10, "warning": 5 }
        },
        {
            "name": "worker.error.rate",
            "alert": { "critical": 0.05, "warning": 0.01 }
        }
    ]
}
```

---

## PERFORMANCE BUDGET ENFORCEMENT

### CI/CD Compliance Checks

Add to your CI pipeline:

```bash
#!/bin/bash
# scripts/ci/performance-gate.sh

set -e

npm run build

# Check bundle size
if [ "$(stat -f%z .next/static/chunks/_app.js 2>/dev/null || stat -c%s .next/static/chunks/_app.js)" -gt 500000 ]; then
  echo "❌ FAILED: _app.js exceeds 500 KB budget"
  exit 1
fi

# Run Lighthouse
npm run analyze:main-thread

# Compare to baseline
node scripts/compare-baselines.mjs

echo "✅ Performance gates passed"
```

### PR Checks

Add to GitHub Actions (`github/workflows/performance.yml`):

```yaml
name: Performance Gate

on: [pull_request]

jobs:
    performance:
        runs-on: ubuntu-latest
        steps:
            - uses: actions/checkout@v3
            - uses: actions/setup-node@v3
              with:
                  node-version: '18'

            - name: Install dependencies
              run: npm ci

            - name: Build
              run: npm run build

            - name: Analyze
              run: npm run perf:baseline

            - name: Compare baseline
              run: node scripts/compare-baselines.mjs

            - name: Comment on PR
              if: always()
              uses: actions/github-script@v6
              with:
                  script: |
                      const fs = require('fs');
                      const report = JSON.parse(fs.readFileSync('.next/analyze/main-thread-report.json'));
                      gh.rest.issues.createComment({
                        issue_number: context.issue.number,
                        owner: context.repo.owner,
                        repo: context.repo.repo,
                        body: `## Performance Report\n\n- LCP: ${report.lcp}ms\n- INP: ${report.inp}ms\n- Bundle: ${report.bundle}KB`
                      });
```

---

## EXPECTED METRICS AFTER DEPLOYMENT

### Loading Performance

| Metric    | Before | After  | Change         |
| --------- | ------ | ------ | -------------- |
| LCP (p50) | 1910ms | 950ms  | -50% ✅        |
| LCP (p75) | 2380ms | 1200ms | -50% ✅        |
| FCP       | 1620ms | 820ms  | -49% ✅        |
| TTFB      | 790ms  | 780ms  | —% (no change) |

### Bundle Performance

| Metric               | Before  | After   | Change  |
| -------------------- | ------- | ------- | ------- |
| First-Load (initial) | 512 KB  | 280 KB  | -45% ✅ |
| Total Client JS      | 2488 KB | 1900 KB | -24% ✅ |
| Max Chunk            | 236 KB  | 150 KB  | -36% ✅ |

### Main-Thread Performance

| Metric              | Before | After | Change  |
| ------------------- | ------ | ----- | ------- |
| Script Evaluation   | 179s   | ~45s  | -75% ✅ |
| Parsing/Compilation | 23s    | ~8s   | -65% ✅ |
| Total Main-Thread   | 208.7s | ~55s  | -74% ✅ |
| Long Tasks (>50ms)  | 15-20  | 2-3   | -85% ✅ |

### Interaction Performance

| Metric            | Before | After | Change      |
| ----------------- | ------ | ----- | ----------- |
| INP (p50)         | 143ms  | 85ms  | -41% ✅     |
| INP (p75)         | 250ms  | 120ms | -52% ✅     |
| First Input Delay | Varies | <20ms | Improved ✅ |

### User Perception

| Metric                 | Before | After  | Change            |
| ---------------------- | ------ | ------ | ----------------- |
| Perceived Speed (2s)   | Slow   | Fast   | Major improvement |
| Core Web Vitals Score  | FAIL   | PASS   | ✅                |
| Lighthouse Performance | 68/100 | 96/100 | +28 points ✅     |

---

## POST-DEPLOYMENT (Week 1-4)

### Daily Monitoring (Week 1)

```bash
# Daily review at 9 AM
npm run perf:compare

# Check for regressions:
git log --oneline -n 20 | head -10  # Recent commits
```

### Weekly Reviews (Week 2-4)

- [ ] Review Lighthouse scores (3x per week)
- [ ] Check error rate in Sentry
- [ ] Verify PostHog feature flags working
- [ ] Monitor bundle size trends
- [ ] Review Web Worker performance

### Monthly Baseline Update (Week 5+)

```bash
# Update baseline with new data
npm run perf:baseline

# If regression detected >5%, investigate:
npm run analyze:main-thread
# Check which file/vendor regressed
```

---

## TROUBLESHOOTING

### Issue: Sentry not initializing

**Symptom**: Errors not being reported to Sentry

**Solution**:

1. Check browser console for initialization errors
2. Verify `NEXT_PUBLIC_SENTRY_DSN` env var is set
3. Check that `waitForVendor('sentry')` completes
4. Add manual initialization fallback:
    ```typescript
    setTimeout(() => {
        if (!window.__SENTRY_INITIALIZED__) {
            vendorInitializer.initSentryDeferred();
        }
    }, 5000);
    ```

### Issue: Web Workers failing silently

**Symptom**: Images not being processed, no errors

**Solution**:

1. Check DevTools > Sources > Workers (should show worker thread)
2. Enable verbose logging:
    ```typescript
    workerPool.enableDebug = true;
    ```
3. Check network requests for worker.js 404s
4. Verify worker hasn't crashed (browser console for worker errors)

### Issue: LCP regressed instead of improved

**Symptom**: After changes, LCP is worse

**Solution**:

1. Check if Sentry init is blocking LCP (should be post-FCP)
2. Run `npm run analyze:main-thread` to identify culprit
3. Check for new bundle chunks in critical path
4. Verify Critical CSS is being inlined (not deferred)
5. Check CDN caching headers

### Issue: Feature flags not working

**Symptom**: PostHog feature flags not resolving

**Solution**:

1. Ensure PostHog init completes: `await vendorInitializer.waitForVendor('posthog')`
2. Check for localStorage "posthog_cached_flags"
3. Add manual flag resolution:
    ```typescript
    const defaultFlags = {
        'new-pricing-flow': false,
        'disable-3d': false,
    };
    ```

---

## SUPPORT & ESCALATION

| Issue                              | Owner     | Escalation |
| ---------------------------------- | --------- | ---------- |
| Performance regression >10%        | Perf team | CTO        |
| Web Worker crashes >1%             | Frontend  | DevOps     |
| Sentry not receiving errors        | Backend   | Security   |
| PostHog feature flag delays >500ms | Analytics | PM         |
