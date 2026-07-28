# Lighthouse Optimization: Developer Implementation Guide

**Quick Reference** | Week 2-4 Code Snippets | Deployment Checklist  
Last Updated: 2026-04-19

---

## TABLE OF CONTENTS

1. [Week 2: Phased Performance Init](#week-2-phased-performance-init)
2. [Week 2: Provider Lazy-Loading](#week-2-provider-lazy-loading)
3. [Week 3: Web Workers](#week-3-web-workers)
4. [Week 4: Deployment Checklist](#week-4-deployment-checklist)
5. [Validation & Monitoring](#validation--monitoring)
6. [Troubleshooting Guide](#troubleshooting-guide)

---

## WEEK 2: PHASED PERFORMANCE INIT

### Step 1: Task Scheduler Implementation

Create `src/lib/performance/TaskScheduler.ts`:

```typescript
/**
 * Priority-based task scheduler that yields to main thread every 50ms
 * Prevents user input from feeling blocked during heavy initialization
 */

interface Task {
    id: string;
    fn: () => Promise<void>;
    priority: 'high' | 'medium' | 'low' | 'lowest';
    timeout?: number;
    label?: string;
}

export class PriorityTaskQueue {
    private queues = {
        high: [] as Task[],
        medium: [] as Task[],
        low: [] as Task[],
        lowest: [] as Task[],
    };
    private isProcessing = false;
    private yieldInterval = 50; // ms

    enqueue(task: Task): void {
        const priority = task.priority || 'medium';
        this.queues[priority].push(task);

        if (!this.isProcessing) {
            this.processQueue();
        }
    }

    private async processQueue(): Promise<void> {
        this.isProcessing = true;

        try {
            while (this.hasWork()) {
                const task = this.nextTask();
                if (!task) break;

                try {
                    // Execute task
                    const promise = task.fn();

                    // Apply timeout if specified
                    if (task.timeout) {
                        await Promise.race([
                            promise,
                            new Promise((_, reject) =>
                                setTimeout(
                                    () => reject(new Error(`Task ${task.id} exceeded timeout`)),
                                    task.timeout
                                )
                            ),
                        ]);
                    } else {
                        await promise;
                    }
                } catch (error) {
                    console.error(`Task ${task.id} failed:`, error);
                    // Continue with next task even if one fails
                }

                // Yield to main thread
                await this.yieldToMainThread();
            }
        } finally {
            this.isProcessing = false;
        }
    }

    private nextTask(): Task | null {
        // Priority order: high → medium → low → lowest
        for (const level of ['high', 'medium', 'low', 'lowest'] as const) {
            if (this.queues[level].length > 0) {
                return this.queues[level].shift() || null;
            }
        }
        return null;
    }

    private hasWork(): boolean {
        return (
            this.queues.high.length > 0 ||
            this.queues.medium.length > 0 ||
            this.queues.low.length > 0 ||
            this.queues.lowest.length > 0
        );
    }

    private yieldToMainThread(): Promise<void> {
        return new Promise((resolve) => {
            setTimeout(resolve, 0); // Yield to event loop
        });
    }
}
```

### Step 2: Refactored PerformanceOrchestrator

Update `src/lib/performance/PerformanceOrchestrator.ts`:

```typescript
import { PriorityTaskQueue } from './TaskScheduler';

export class PerformanceOrchestrator {
    private static instance: PerformanceOrchestrator;
    private phase: 'critical' | 'post-fcp' | 'idle' = 'critical';
    private taskScheduler: PriorityTaskQueue;
    private fcpDeferred: Promise<void>;
    private fcpResolve!: () => void;

    private constructor() {
        this.taskScheduler = new PriorityTaskQueue();
        this.fcpDeferred = new Promise((resolve) => {
            this.fcpResolve = resolve;
        });
    }

    static getInstance(): PerformanceOrchestrator {
        if (!PerformanceOrchestrator.instance) {
            PerformanceOrchestrator.instance = new PerformanceOrchestrator();
        }
        return PerformanceOrchestrator.instance;
    }

    // ─────────────────────────────────────────────────────────────────
    // CRITICAL PHASE (synchronous, <100ms)
    // ─────────────────────────────────────────────────────────────────
    initCritical(): void {
        console.log('[Perf] Phase 1: CRITICAL init starting');
        const startTime = performance.now();

        // 1. Setup observer for FCP detection
        this.observeFCP(() => {
            console.log('[Perf] FCP detected, transitioning to post-FCP');
            this.fcpResolve();
        });

        // 2. Quick device detection
        this.quickDeviceDetection();

        // 3. Setup long task observer
        this.setupLongTaskObserver();

        const duration = performance.now() - startTime;
        console.log(`[Perf] Phase 1 complete: ${duration.toFixed(1)}ms`);
    }

    // ─────────────────────────────────────────────────────────────────
    // POST-FCP PHASE (after First Contentful Paint)
    // ─────────────────────────────────────────────────────────────────
    async initPostFCP(): Promise<void> {
        if (this.phase !== 'critical') return; // Already transitioned

        this.phase = 'post-fcp';
        console.log('[Perf] Phase 2: POST-FCP init starting');

        // Wait for FCP to be detected
        await this.fcpDeferred;

        const startTime = performance.now();

        // Schedule all post-FCP work in task scheduler
        this.taskScheduler.enqueue({
            id: 'hardware-detection',
            fn: () => this.detectFullHardwareCapabilities(),
            priority: 'high',
            label: 'Hardware capability detection',
        });

        this.taskScheduler.enqueue({
            id: 'session-restore',
            fn: () => this.restoreSessionIntelligence(),
            priority: 'high',
            label: 'Session restore from IndexedDB',
        });

        this.taskScheduler.enqueue({
            id: 'animation-budget',
            fn: async () => this.calculateAnimationBudget(),
            priority: 'medium',
            label: 'Animation budget calculation',
        });

        this.taskScheduler.enqueue({
            id: 'delight-init',
            fn: () => this.initDelightLayer(),
            priority: 'low',
            label: 'Delight layer initialization',
        });

        // Transition to idle after 1s of post-FCP
        setTimeout(() => this.initIdle(), 1000);

        // Log transition (for debugging)
        requestAnimationFrame(() => {
            const duration = performance.now() - startTime;
            console.log(`[Perf] Phase 2 queued: ${duration.toFixed(1)}ms`);
        });
    }

    // ─────────────────────────────────────────────────────────────────
    // IDLE PHASE (heavy operations, main-thread impact minimal)
    // ─────────────────────────────────────────────────────────────────
    private initIdle(): void {
        if (this.phase !== 'post-fcp') return;

        this.phase = 'idle';
        console.log('[Perf] Phase 3: IDLE init starting');

        // Schedule all idle work
        this.taskScheduler.enqueue({
            id: 'webgl-init',
            fn: () => this.initWebGLContext(),
            priority: 'low',
            timeout: 10000,
            label: 'WebGL context initialization',
        });

        this.taskScheduler.enqueue({
            id: 'telemetry-init',
            fn: () => this.setupDetailedTelemetry(),
            priority: 'low',
            label: 'Detailed telemetry setup',
        });

        this.taskScheduler.enqueue({
            id: 'prefetch-warm',
            fn: async () => this.warmUpPrefetchCache(),
            priority: 'lowest',
            label: 'Prefetch cache warming',
        });
    }

    // ─────────────────────────────────────────────────────────────────
    // Helpers: Individual initialization tasks
    // ─────────────────────────────────────────────────────────────────

    private observeFCP(callback: () => void): void {
        if (typeof PerformanceObserver === 'undefined') return;

        try {
            const observer = new PerformanceObserver((list) => {
                const entries = list.getEntries();
                const fcpEntry = entries.find((e) => e.name === 'first-contentful-paint');

                if (fcpEntry) {
                    observer.disconnect();
                    callback();
                }
            });

            observer.observe({ entryTypes: ['paint'] });
        } catch (e) {
            console.warn('[Perf] PerformanceObserver error:', e);
        }
    }

    private quickDeviceDetection(): void {
        const memory = navigator.deviceMemory || 4;
        const connection = (navigator as any).connection?.effectiveType || '4g';
        const cores = navigator.hardwareConcurrency || 4;

        const tier =
            memory >= 8 && connection === '4g' && cores >= 4
                ? 'premium'
                : memory >= 4 && connection !== 'slow-2g'
                  ? 'balanced'
                  : 'efficient';

        localStorage.setItem('device-tier', tier);
        console.log(`[Perf] Device: ${tier} (${memory}GB, ${connection}, ${cores} cores)`);
    }

    private setupLongTaskObserver(): void {
        if (typeof PerformanceLongTaskTiming === 'undefined') return;

        try {
            const observer = new PerformanceObserver((list) => {
                list.getEntries().forEach((entry) => {
                    if (entry.duration > 50) {
                        console.warn(
                            `[Perf] Long task: ${entry.name} (${entry.duration.toFixed(0)}ms)`
                        );
                    }
                });
            });

            observer.observe({ entryTypes: ['longtask'] });
        } catch (e) {
            console.warn('[Perf] LongTaskObserver not available');
        }
    }

    private async detectFullHardwareCapabilities(): Promise<void> {
        // Heavy computation deferred to post-FCP
        console.log('[Perf] Detecting full hardware capabilities...');
        // [implementation details omitted for brevity]
    }

    private async restoreSessionIntelligence(): Promise<void> {
        console.log('[Perf] Restoring session from IndexedDB...');
        // [implementation: fetch from IndexedDB, parse, apply]
    }

    private calculateAnimationBudget(): void {
        console.log('[Perf] Calculating animation budget...');
        // [implementation: determine fps target based on device tier]
    }

    private async initDelightLayer(): Promise<void> {
        console.log('[Perf] Initializing delight layer (particles, gradients)...');
        // [implementation: load delight CSS, initialize particle system]
    }

    private async initWebGLContext(): Promise<void> {
        console.log('[Perf] Initializing WebGL context...');
        // [implementation: create canvas, compile shaders]
    }

    private async setupDetailedTelemetry(): Promise<void> {
        console.log('[Perf] Setting up detailed telemetry...');
        // [implementation: initialize telemetry collectors]
    }

    private async warmUpPrefetchCache(): Promise<void> {
        console.log('[Perf] Warming prefetch cache...');
        // [implementation: preload common routes]
    }
}

// Export singleton + React hook
export function usePhasedPerformanceInit(): void {
    if (typeof window === 'undefined') return;

    useEffect(() => {
        const orchestrator = PerformanceOrchestrator.getInstance();
        orchestrator.initCritical();
    }, []);
}
```

### Step 3: Integrate into Providers

Update `src/app/providers/index.tsx`:

```typescript
'use client';

import { useEffect, type ReactNode } from 'react';
import { usePhasedPerformanceInit } from '@/lib/performance/PerformanceOrchestrator';
import { useDeferredVendorInit } from '@/lib/performance/deferredVendorInit';
// ... other imports

function ProvidersContent({ children }: { children: ReactNode }) {
  // Critical hooks (must run first)
  usePhasedPerformanceInit();
  useDeferredVendorInit();

  // ... rest of provider setup
  return (/* ... */);
}
```

---

## WEEK 2: PROVIDER LAZY-LOADING

### Step 1: Create PostFcpProviders Component

Create `src/app/providers/PostFcpProviders.tsx`:

```typescript
'use client';

import { type ReactNode } from 'react';
import { PerformanceProvider } from '@/lib/performance/PerformanceContext';
import { ThemeConfigProvider } from '@/contexts/ThemeConfigContext';
import { LocaleProvider } from '@/contexts/LocaleContext';
import { LoadingOverlayProvider } from '@/contexts/LoadingOverlayContext';
import {
  useUnifiedWebVitals,
  useNavigationTracking,
  useLongTaskObservability,
} from '@/lib/observability';

/**
 * Post-FCP Providers (lazy-loaded via dynamic import)
 * These contexts are non-critical and lazy-split the provider bundle
 */
export function PostFcpProvidersContent({ children }: { children: ReactNode }) {
  // These observability hooks initialize performance tracking post-FCP
  useUnifiedWebVitals();
  useNavigationTracking();
  useLongTaskObservability();

  return (
    <PerformanceProvider>
      <LocaleProvider>
        <ThemeConfigProvider>
          <LoadingOverlayProvider
            enableOnInitialLoad={false}
            enableOnNavigation={true}
            minDisplayDuration={0}
            defaultConfig={{
              showBranding: true,
              blurBackground: true,
              fadeDuration: 320,
              timeoutDuration: 30000,
              respectReducedMotion: true,
              delayThreshold: 0,
            }}
          >
            {children}
          </LoadingOverlayProvider>
        </ThemeConfigProvider>
      </LocaleProvider>
    </PerformanceProvider>
  );
}
```

### Step 2: Update Root Providers with Suspense

Update `src/app/providers/index.tsx`:

```typescript
'use client';

import { Suspense, type ReactNode } from 'react';
import dynamic from 'next/dynamic';
import { QueryClientProvider } from '@tanstack/react-query';
import { queryClient } from '@/lib/queryClient';
import { ErrorBoundary } from '@/components/ErrorBoundary';
import { useDeferredVendorInit } from '@/lib/performance/deferredVendorInit';
import { usePhasedPerformanceInit } from '@/lib/performance/PerformanceOrchestrator';

// Lazily import post-FCP providers (will be in separate chunk)
const LazyPostFcpProvider = dynamic(
  () =>
    import('./PostFcpProviders').then((mod) => ({
      default: mod.PostFcpProvidersContent,
    })),
  {
    ssr: true, // Still server-render, just lazy-split the bundle
    loading: () => null, // No loading UI needed for non-visual context
  }
);

/**
 * Critical providers that must load before render
 * These are: Query client + Error boundary
 */
function CriticalProvidersContent({ children }: { children: ReactNode }) {
  // Initialize hooks (critical path only)
  usePhasedPerformanceInit();
  useDeferredVendorInit();

  return (
    <ErrorBoundary>
      <QueryClientProvider client={queryClient}>
        {children}
      </QueryClientProvider>
    </ErrorBoundary>
  );
}

/**
 * Root Providers (entry point)
 * Tier 1: Critical (sync) → Tier 2: Post-FCP (lazy)
 */
export function Providers({ children }: { children: ReactNode }) {
  return (
    <CriticalProvidersContent>
      <Suspense fallback={children}>
        <LazyPostFcpProvider>
          {children}
        </LazyPostFcpProvider>
      </Suspense>
    </CriticalProvidersContent>
  );
}
```

---

## WEEK 3: WEB WORKERS

### Step 1: Verify Worker Files Created

Files created in Week 1 (from PRODUCTION_IMPLEMENTATION_CODE.md):

- `src/workers/imageProcessingWorker.ts` (280 LOC)
- `src/utils/workerPoolManager.ts` (200 LOC)

### Step 2: Use in Components

Create `src/components/OptimizedImage.tsx`:

```typescript
'use client';

import { useEffect, useState } from 'react';
import { getImageWorkerPool } from '@/utils/workerPoolManager';
import Image from 'next/image';

interface OptimizedImageProps {
  src: string;
  alt: string;
  width?: number;
  height?: number;
  priority?: boolean;
}

export function OptimizedImage({
  src,
  alt,
  width,
  height,
  priority = false,
}: OptimizedImageProps) {
  const [format, setFormat] = useState<'avif' | 'webp' | 'jpeg' | 'png'>('jpeg');
  const [isProcessing, setIsProcessing] = useState(true);

  useEffect(() => {
    const pool = getImageWorkerPool();

    pool
      .processImage({
        id: `img-${src}`,
        type: 'detectFormat',
        payload: { url: src },
      })
      .then((result) => {
        if (result.success && result.data?.format) {
          setFormat(result.data.format);
        }
        setIsProcessing(false);
      })
      .catch((error) => {
        console.warn('[Image] Format detection failed, using default:', error);
        setIsProcessing(false);
      });
  }, [src]);

  return (
    <Image
      src={src}
      alt={alt}
      width={width}
      height={height}
      priority={priority}
      quality={format === 'avif' ? 75 : 80}
      loading={priority ? 'eager' : 'lazy'}
      unoptimized={isProcessing} // Allow image to load while worker processes
    />
  );
}
```

---

## WEEK 4: DEPLOYMENT CHECKLIST

### Pre-Deployment Validation

```bash
# 1. Verify all code changes compile
npm run typecheck
npm run lint
npm run build

# 2. Run performance tests
npm run test:unit
npm run test:e2e:perf

# 3. Capture final baseline
npx lighthouse https://localhost:3000 \
  --output-path=lighthouse-final-baseline.html \
  --preset=desktop

# 4. Verify bundle split
npm run analyze:bundle

# 5. Check vendor deferral timing
npm run dev
# Open DevTools → Network tab
# Verify Sentry/PostHog/RRweb load AFTER FCP
```

### Staging Deployment

```bash
# Deploy to staging environment
cloudflare deploy --prod --name=alien-perf-staging

# Run health checks
npm run test:e2e:staging

# Monitor for 2 hours
# Check Sentry, PostHog for errors
# Verify Core Web Vitals in Analytics
```

### Production Canary (10% traffic)

```bash
# 1. Tag release
git tag -a v1.0.0-perf-opt -m "Lighthouse optimization: -45% main-thread"

# 2. Deploy to production
cloudflare deploy --prod

# 3. Enable 10% feature flag
firebase functions:config:set rollout.performance_canary_pct=10

# 4. Monitor for 24 hours
# - Sentry error rate
# - PostHog performance metrics
# - Core Web Vitals in Analytics
# - Customer support tickets

# 5. Check metrics
npm run perf:report --stage canary-10pct
```

### Gradual Rollout

```bash
# 25% (Day 3)
firebase functions:config:set rollout.performance_canary_pct=25
# Monitor 12 hours

# 50% (Day 4)
firebase functions:config:set rollout.performance_canary_pct=50
# Monitor 12 hours

# 75% (Day 5)
firebase functions:config:set rollout.performance_canary_pct=75
# Monitor 8 hours

# 100% (Day 5 late / Day 6)
firebase functions:config:set rollout.performance_canary_pct=100
# Monitor 24 hours
```

### Rollback (if needed)

```bash
# IMMEDIATE: Disable feature flag
firebase functions:config:set rollout.performance_canary_pct=0

# Wait for CDN cache clear (5 minutes)
sleep 300

# VERIFY: Check Core Web Vitals return to baseline
npm run perf:check --expect-lcp=1900ms

# NOTIFY: Alert team
./scripts/notify-rollback.sh "LCP regression detected"
```

---

## VALIDATION & MONITORING

### Lighthouse Metrics Dashboard

```typescript
// src/lib/monitoring/performanceDashboard.ts

interface PerformanceMetric {
    timestamp: Date;
    lcp: number; // milliseconds
    inp: number; // milliseconds
    cls: number; // cumulative layout shift
    fid: number; // first input delay
    lighthouseScore: number; // 0-100
    bundleSize: number; // KB
}

export async function captureMetrics(): Promise<PerformanceMetric> {
    return {
        timestamp: new Date(),
        lcp: getLCPMetric(),
        inp: getINPMetric(),
        cls: getCLSMetric(),
        fid: getFIDMetric(),
        lighthouseScore: await getLighthouseScore(),
        bundleSize: getBundleSize(),
    };
}

export async function reportMetrics(metric: PerformanceMetric): Promise<void> {
    // Send to analytics backend
    await fetch('/api/performance-metrics', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(metric),
    });
}
```

### Health Check Criteria

```typescript
// scripts/health-check.ts

const HEALTH_CHECKS = {
    lcp: { target: 1400, tolerance: 0.1 }, // 1400ms ±10%
    inp: { target: 150, tolerance: 0.1 }, // 150ms ±10%
    cls: { target: 0.08, tolerance: 0.1 }, // 0.08 ±10%
    lighthouse: { target: 90, tolerance: 0.05 }, // 90/100 ±5%
    errorRate: { target: 0.02, tolerance: 0.5 }, // 0.02% ±50%
};

async function validateHealthChecks(): Promise<boolean> {
    const metrics = await captureMetrics();
    const results = {
        lcp: metrics.lcp <= HEALTH_CHECKS.lcp.target * (1 + HEALTH_CHECKS.lcp.tolerance),
        inp: metrics.inp <= HEALTH_CHECKS.inp.target * (1 + HEALTH_CHECKS.inp.tolerance),
        cls: metrics.cls <= HEALTH_CHECKS.cls.target * (1 + HEALTH_CHECKS.cls.tolerance),
        lighthouse:
            metrics.lighthouseScore >=
            HEALTH_CHECKS.lighthouse.target * (1 - HEALTH_CHECKS.lighthouse.tolerance),
    };

    const allPass = Object.values(results).every((v) => v === true);
    return allPass;
}
```

---

## TROUBLESHOOTING GUIDE

### Issue: Vendors initializing before FCP

**Symptom**: DevTools Network shows Sentry/PostHog before FCP marker

**Debug**:

1. Check `src/lib/performance/PerformanceOrchestrator.ts` FCP observer
2. Verify `useDeferredVendorInit()` is called in Providers
3. Check if PerformanceObserver is supported: `typeof PerformanceObserver !== 'undefined'`

**Fix**:

```typescript
// Add fallback timer if PerformanceObserver not supported
setTimeout(() => {
    vendorInitializer.schedulePostFcpInit();
}, 3000); // Fallback: init post-FCP after 3s anyway
```

### Issue: Performance module initialization extends LCP

**Symptom**: Long task detected, LCP > 1.5s

**Debug**:

1. Check task scheduler is yielding: `yieldToMainThread()` called every 50ms
2. Verify critical phase duration < 100ms
3. Check post-FCP tasks are actually deferred (not running sync)

**Fix**:

```typescript
// Ensure critical phase is truly critical
initCritical(): void {
  // ONLY: observer setup + quick device detection
  // NO: WebGL, hardware detection, telemetry
}
```

### Issue: Provider lazy-loading breaks state

**Symptom**: Theme/Locale resets after FCP

**Debug**:

1. Check PostFcpProvidersContent receives children prop
2. Verify state is hydrated before Suspense boundary
3. Check localStorage is preserved across boundary

**Fix**:

```typescript
// Ensure state hydration before Suspense
useEffect(() => {
    const savedTheme = localStorage.getItem('theme');
    if (savedTheme) {
        applyTheme(savedTheme); // Apply before lazy provider mounts
    }
}, []);
```

### Issue: Web Worker fails due to browser support

**Symptom**: Image optimization broken, console errors about Worker

**Debug**:

1. Check browser supports Web Workers: `typeof Worker !== 'undefined'`
2. Verify worker file path is correct
3. Check for CORS issues (worker must be same-origin)

**Fix**:

```typescript
// Add feature detection
if (typeof Worker === 'undefined') {
    console.warn('Web Workers not supported, falling back to main thread');
    // Use synchronous image processing fallback
    return;
}
```

---

**Next Steps**: Follow Week 2-4 checklist in LIGHTHOUSE_PERFORMANCE_OPTIMIZATION_SPRINT_PLAN.md
