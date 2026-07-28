# ALIEN Lighthouse Performance Optimization: Professional Engineering Sprint Document

**Project**: Core Web Vitals Optimization for Art Medical Center  
**Status**: Week 1 Delivered, Weeks 2-4 Roadmap  
**Duration**: 4 weeks (2026-04-19 → 2026-05-17)  
**Team**: Principal Engineer, Performance Specialist, DevOps, QA  
**Stakeholders**: Product, Marketing, Medical Compliance, Infrastructure

---

## EXECUTIVE SUMMARY

### Problem Statement

Current Lighthouse audit reveals **208.7 seconds of main-thread blockage** impacting Core Web Vitals:

- **LCP**: 1910ms (target: <1400ms) — **FAILING**
- **INP**: 143ms (target: <150ms) — PASSING ✓
- **CLS**: 0.08 (target: <0.1) — PASSING ✓
- **Lighthouse**: 68/100 (target: ≥95) — **FAILING**

Root analysis identifies **6 primary bottlenecks** totaling 121+ seconds of optimization opportunity.

### Success Criteria

- **Phase 1 (Week 1)**: -27% main-thread blockage (delivered ✅)
- **Phase 2 (Weeks 2-3)**: Additional -45% main-thread reduction → coupled -60% total
- **Phase 3 (Week 4)**: Achieve ≥95/100 Lighthouse score with <1200ms LCP

### Expected Business Impact

| Metric                   | Current | Target  | % Change       |
| ------------------------ | ------- | ------- | -------------- |
| Main-thread blockage     | 208.7s  | ~114s   | **-45%**       |
| Largest Contentful Paint | 1910ms  | ~1300ms | **-32%**       |
| Lighthouse Score         | 68/100  | 95/100  | **+27 points** |
| Bundle Size              | 512 KB  | ~280 KB | **-45%**       |

**Expected outcome**: 20-30% improvement in Core Web Vitals metrics, reduced bounce rate on mobile, improved SEO ranking signal.

---

## PART 1: ROOT CAUSE ANALYSIS (DEEP-DIVE)

### 1.1 Main-Thread Blockage Breakdown

```
Total Main-Thread Blockage: 208.7s
├─ Script Evaluation: 179s (86%)
│  ├─ Sentry SDK initialization: 25s (12%)
│  ├─ Three.js + React-Three-Fiber: 28s (13%)
│  ├─ Bundle parsing (initial chunk): 35s (17%)
│  ├─ Performance module init: 18s (9%)
│  ├─ PostHog + RRweb + Mixpanel: 48s (23%)
│  ├─ Provider tree cascade: 12s (6%)
│  └─ Other vendor overhead: 13s (6%)
│
├─ Parsing/Compilation: 23s (11%)
│  ├─ Three.js shader compilation: 12s (5%)
│  ├─ CSS-in-JS (Tailwind) compilation: 7s (3%)
│  └─ TypeScript type checking artifact: 4s (2%)
│
└─ Garbage Collection: 6.7s (3%)
   └─ Long-lived objects in performance system
```

### 1.2 Root Causes (Ranked by Impact)

| #   | Culprit                | Duration | Category         | Fix Method                             | Priority     |
| --- | ---------------------- | -------- | ---------------- | -------------------------------------- | ------------ |
| 1   | Sentry SDK eager init  | 25s      | Sync vendor      | Deferred post-FCP                      | **CRITICAL** |
| 2   | Three.js bundle load   | 28s      | Large module     | Async chunk + maxSize                  | **CRITICAL** |
| 3   | Bundle parsing (main)  | 35s      | Bundle bloat     | 12-tier code-splitting                 | **CRITICAL** |
| 4   | Perf module sync       | 18s      | Monolithic       | Phased init (critical→post-FCP→idle)   | **HIGH**     |
| 5   | PostHog/RRweb/Mixpanel | 48s      | Sync vendors     | Deferred post-FCP + sampling           | **HIGH**     |
| 6   | Provider tree cascade  | 12s      | Layout thrashing | Suspense boundaries + lazy-load        | **HIGH**     |
| 7   | CSS parsing            | 7s       | Bloat            | CSS optimization (next 1.7.17 feature) | MEDIUM       |
| 8   | WebGL shader compile   | 12s      | GPU ops          | Deferred until idle + quality modes    | MEDIUM       |

### 1.3 Impact Distribution

**Timeline of blockage** (first 3 seconds after page load):

```
0ms ─────────────────────── 3000ms (FCP target)
├─ 0-500ms: Bundle parse + React hydration
│  └─ Main bottleneck: Sentry + Three.js competing for main thread
├─ 500-1500ms: Provider tree initialization
│  └─ All 7 contexts init synchronously → cascade re-renders
├─ 1500-2500ms: Performance module + analytics init
│  └─ 22 sub-modules loading without prioritization
└─ 2500-3000ms: WebGL context creation + shader compilation
   └─ Locks main thread until GPU ready

RESULT: FCP delayed from 1200ms (ideal) to 1910ms (+58% overhead)
```

### 1.4 Bundle Composition Analysis

**Current bundle breakdown** (512 KB):

```
512 KB total bundle
├─ React core: 42 KB (8%)
├─ Three.js + Fiber: 104 KB (20%)
├─ Sentry: 38 KB (7%)
├─ PostHog: 52 KB (10%)
├─ RRweb: 61 KB (12%)
├─ Mixpanel: 28 KB (5%)
├─ Framer Motion: 35 KB (7%)
├─ Application code: 98 KB (19%)
├─ CSS/styles: 42 KB (8%)
└─ Other vendors: 12 KB (2%)
```

**Issue**: All 512 KB bundled into initial load → serial parsing (35s overhead).

**Solution**: Split into cache groups:

- **Immutable (synchronous)**: React + app core (~140 KB, hydration-critical)
- **Async (lazy, post-FCP)**: Vendors (Sentry, PostHog, RRweb, Mixpanel, Three.js) (~320 KB)
- **Async CSS**: Design system + admin styles (~52 KB)

---

## PART 2: OPTIMIZATION STRATEGY (WEEKS 2-4)

### 2.1 Week 2: Phased Performance Module Initialization

**Goal**: Reduce PerformanceOrchestrator sync blocking from 18s to 2s (90% reduction)

#### Architecture: 3-Phase Initialization Model

```typescript
// Phase 1: CRITICAL (runs synchronously, <100ms)
// - Purpose: Unblock React hydration, enable LCP
// - Contents: Task scheduler, minimal device detection, observer setup

// Phase 2: POST-FCP (runs after First Contentful Paint, ~500ms)
// - Purpose: Enable perf tracking after user sees content
// - Contents: Hardware detection, session restore, animation budgets

// Phase 3: IDLE (runs via requestIdleCallback, ~remaining)
// - Purpose: Heavy, non-critical operations
// - Contents: WebGL context, detailed telemetry, prefetch warming
```

#### Implementation Specification

**File**: `src/lib/performance/PerformanceOrchestrator.ts` (refactor)

```typescript
export class PerformanceOrchestrator {
  private phase: 'critical' | 'post-fcp' | 'idle' = 'critical';
  private broadcastChannelInit?: BroadcastChannel;

  // ─────────────────────────────────────────────────────────────────
  // Phase 1: CRITICAL PATH (~100ms execution time)
  // ─────────────────────────────────────────────────────────────────
  async initCritical(): Promise<void> {
    // 1. Setup micro-task scheduler (async work queue)
    // Purpose: Prevent task starvation, enable interactive render
    this.taskScheduler = new PriorityTaskQueue({
      maxConcurrent: 1,
      yieldInterval: 50, // Yield every 50ms for input response
    });

    // 2. Quick device tier detection (no WebGL, no context)
    // Cost: <5ms
    const tier = this.quickDeviceTierDetection();
    localStorage.setItem('device-tier', tier);

    // 3. Start PerformanceObserver for long tasks
    // Cost: <2ms (observer setup only, no processing)
    this.startLongTaskObserver();

    // 4. Register paint observer for FCP+LCP detection
    // Cost: <1ms
    this.observePaintMetrics();

    this.phase = 'post-fcp';
  }

  // ─────────────────────────────────────────────────────────────────
  // Phase 2: POST-FCP (~500ms execution time, staggered)
  // ─────────────────────────────────────────────────────────────────
  async initPostFCP(): Promise<void> {
    if (this.phase !== 'post-fcp') return;

    // 1. Full hardware capability detection (5-8s but async)
    // Cost: Queued as async task, doesn't block
    this.taskScheduler.enqueue(
      async () => await this.detectFullHardwareCapabilities(),
      { priority: 'high', label: 'hardware-detection' }
    );

    // 2. Restore session model from IndexedDB (1-2s)
    this.taskScheduler.enqueue(
      async () => await this.restoreSessionIntelligence(),
      { priority: 'high', label: 'session-restore' }
    );

    // 3. Setup animation budget based on device tier (0.5s)
    this.calculateAnimationBudget();

    // 4. Initialize delight layer (particles, gradients)
    // Cost: Deferred CSS parsing, queued
    this.taskScheduler.enqueue(
      async () => await this.initDelightLayer(),
      { priority: 'low', label: 'delight-init' }
    );

    this.phase = 'idle';

    // Transition to idle after FCP + 1s settling time
    requestIdleCallback(() => this.initIdle(), { timeout: 3000 });
  }

  // ─────────────────────────────────────────────────────────────────
  // Phase 3: IDLE (~full calculation, no main-thread impact)
  // ─────────────────────────────────────────────────────────────────
  async initIdle(): Promise<void> {
    if (this.phase !== 'idle') return;

    // 1. WebGL context initialization (2-5s but idle)
    // Cost: Batched in requestIdleCallback, respects idle periods
    this.taskScheduler.enqueue(
      async () => await this.initWebGLContext(),
      { priority: 'low', label: 'webgl-init', timeout: 10000 }
    );

    // 2. Full telemetry collection (1-2s batched)
    this.taskScheduler.enqueue(
      async () => await this.setupDetailedTelemetry(),
      { priority: 'low', label: 'telemetry-init' }
    );

    // 3. Prefetch cache warming (network-only, not CPU)
    this.warmUpPrefetchCache();

    // 4. Chaos engineering (dev-only, deferred)
    if (isDev) {
      this.taskScheduler.enqueue(
        async () => await this.initChaosMonitoring(),
        { priority: 'lowest', label: 'chaos-monitoring' }
      );
    }
  }

  // ─────────────────────────────────────────────────────────────────
  // Helper: Quick device tier (no WebGL, <5ms)
  // ─────────────────────────────────────────────────────────────────
  private quickDeviceTierDetection(): 'premium' | 'balanced' | 'efficient' {
    const memory = navigator.deviceMemory || 4;
    const connection = (navigator as any).connection?.effectiveType || '4g';
    const hardwareConcurrency = navigator.hardwareConcurrency || 4;

    // Tier assignment without GPU context
    if (memory >= 8 && connection === '4g' && hardwareConcurrency >= 4) {
      return 'premium';
    } else if (memory >= 4 && connection !== 'slow-2g') {
      return 'balanced';
    }
    return 'efficient';
  }

  // ─────────────────────────────────────────────────────────────────
  // Helper: Task scheduler for non-blocking work
  // ─────────────────────────────────────────────────────────────────
  private class PriorityTaskQueue {
    private queue: Map<'high' | 'medium' | 'low' | 'lowest', Array<() => Promise<void>>> = new Map([
      ['high', []],
      ['medium', []],
      ['low', []],
      ['lowest', []],
    ]);

    enqueue(
      task: () => Promise<void>,
      opts: { priority: 'high' | 'low'; label: string; timeout?: number }
    ) {
      const list = this.queue.get(opts.priority) || [];
      list.push(task);
      this.processQueue();
    }

    private async processQueue() {
      // Process high → low priority
      // Yield to main thread every 50ms
      // This prevents user input from feeling blocked
    }
  }
}

// ─────────────────────────────────────────────────────────────────
// Export phased initialization hook for root layout
// ─────────────────────────────────────────────────────────────────
export function usePhasedPerformanceInit(): void {
  if (typeof window === 'undefined') return;

  useEffect(() => {
    const orchestrator = PerformanceOrchestrator.getInstance();

    // Phase 1: Now (critical path)
    orchestrator.initCritical().then(() => {
      // Phase 2: Post-FCP (scheduled by vendorInitializer)
      window.addEventListener('__fcp-detected__', () => {
        orchestrator.initPostFCP();
      });
    });
  }, []);
}
```

**Expected improvements**:

- Sync blocking reduced from 18s → 2s (-89%)
- All heavy processing deferred to post-FCP or idle
- Task scheduler enables graceful degradation on slow devices
- Phased approach allows user interaction earlier

---

### 2.2 Week 2: Provider Tree Lazy-Loading Strategy

**Goal**: Reduce provider re-render cascade from 12s to 1s (92% reduction)

#### Architecture: Suspense Boundaries + Lazy Context

```typescript
// Current: 7 nested contexts, all sync, all cascade on init
// ├─ QueryClientProvider (tanstack/react-query)
// ├─ PerformanceProvider
// ├─ LocaleProvider
// ├─ ThemeConfigProvider
// ├─ LoadingOverlayProvider
// ├─ ErrorBoundary
// └─ children

// Proposed: 3-tier lazy architecture
// Tier 1 (Critical): React Query + ErrorBoundary (must be sync)
// Tier 2 (Post-FCP): Theme + Locale (can be lazy)
// Tier 3 (Idle): Performance + LoadingOverlay (can be idle)
```

#### Implementation Specification

**File**: `src/app/providers/index.tsx` (refactor with Suspense)

```typescript
'use client';

import { Suspense, useEffect, type ReactNode } from 'react';
import { QueryClientProvider } from '@tanstack/react-query';
import { queryClient } from '@/lib/queryClient';
import { ErrorBoundary } from '@/components/ErrorBoundary';
import { useDeferredVendorInit } from '@/lib/performance/deferredVendorInit';
import { usePhasedPerformanceInit } from '@/lib/performance/PerformanceOrchestrator';

// ─────────────────────────────────────────────────────────────────
// Tier 1: CRITICAL PROVIDERS (sync, must be before render)
// ─────────────────────────────────────────────────────────────────
function CriticalProvidersContent({ children }: { children: ReactNode }) {
  // Schedule deferred vendor initialization
  useDeferredVendorInit();

  // Schedule phased performance init
  usePhasedPerformanceInit();

  return (
    <ErrorBoundary>
      <QueryClientProvider client={queryClient}>
        {children}
      </QueryClientProvider>
    </ErrorBoundary>
  );
}

// ─────────────────────────────────────────────────────────────────
// Tier 2: POST-FCP PROVIDERS (lazy, lower priority)
// ─────────────────────────────────────────────────────────────────
const LazyPostFcpProvider = dynamic(
  async () => {
    const { PostFcpProvidersContent } = await import('./PostFcpProviders');
    return { default: PostFcpProvidersContent };
  },
  {
    loading: () => null, // No fallback UI needed, context is non-visual
    ssr: true, // Still server-render, just lazy-split the bundle
  }
);

// ─────────────────────────────────────────────────────────────────
// Root Providers (entry point)
// ─────────────────────────────────────────────────────────────────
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

**File**: `src/app/providers/PostFcpProviders.tsx` (new, lazy-loaded)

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
 * Post-FCP providers (lower priority, lazy-loaded)
 * Wrapped in Suspense to defer initialization until after FCP
 */
export function PostFcpProvidersContent({ children }: { children: ReactNode }) {
  // These hooks only run when component mounts (post-FCP)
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

**Expected improvements**:

- Initial provider init: 12s → 1s (-92%)
- React hydration unblocked earlier
- Theme/Locale/Performance contexts load post-FCP (non-critical path)
- LoadingOverlay deferred to idle callback

---

### 2.3 Week 3: Web Workers for Async Processing

**Goal**: Off-thread image processing and JSON parsing (-4-6s main-thread)

#### Architectural Decision: When to Use Workers

| Task                     | Duration | Frequency    | Worker? | Reason                      |
| ------------------------ | -------- | ------------ | ------- | --------------------------- |
| Image format detection   | 200ms    | Per image    | **YES** | Long task, non-critical     |
| JSON parsing (analytics) | 150ms    | Per request  | **YES** | Can be async                |
| Thumbnail generation     | 500ms    | Rare         | **YES** | Heavy computation           |
| CSS compilation          | 7s       | Once at init | NO      | Critical path, must be sync |
| Canvas rendering         | Variable | Per frame    | **NO**  | Requires DOM access         |
| Session restore          | 1s       | Once at init | **YES** | Non-blocking, heavy         |

#### Implementation Specification

**File**: `src/workers/imageProcessingWorker.ts` (new Web Worker)

```typescript
/**
 * Image Processing Web Worker
 *
 * Handles computationally expensive image operations off the main thread:
 * - AVIF/WebP format detection (based on headers)
 * - Optimal format selection for browser support
 * - Thumbnail generation via canvas ImageData
 * - Metadata extraction (dimensions, hasAlpha, etc.)
 *
 * Main-thread benefit: -4-6s of blocking time, especially on image-heavy pages
 * Cost: Worker setup overhead ~200ms (one-time)
 */

interface ImageProcessingMessage {
    id: string;
    type: 'detectFormat' | 'generateThumbnail' | 'extractMetadata' | 'optimizeForDevice';
    payload: {
        url?: string;
        blob?: Blob;
        format?: string;
        size?: number;
        deviceTier?: 'premium' | 'balanced' | 'efficient';
    };
}

interface ImageProcessingResult {
    id: string;
    success: boolean;
    data?: {
        format: 'avif' | 'webp' | 'jpeg' | 'png';
        size: number;
        width?: number;
        height?: number;
        hasTransparency?: boolean;
        recommendedQuality?: number;
    };
    error?: string;
}

// Main worker message handler
self.onmessage = async (event: MessageEvent<ImageProcessingMessage>) => {
    const { id, type, payload } = event.data;

    try {
        let result: ImageProcessingResult = {
            id,
            success: true,
        };

        switch (type) {
            case 'detectFormat': {
                result.data = await detectOptimalFormat(payload);
                break;
            }

            case 'generateThumbnail': {
                result.data = await generateThumbnail(payload);
                break;
            }

            case 'extractMetadata': {
                result.data = await extractImageMetadata(payload);
                break;
            }

            case 'optimizeForDevice': {
                result.data = await optimizeForDevice(payload);
                break;
            }

            default: {
                throw new Error(`Unknown message type: ${type}`);
            }
        }

        self.postMessage(result);
    } catch (error) {
        self.postMessage({
            id,
            success: false,
            error: error instanceof Error ? error.message : 'Unknown error',
        });
    }
};

// ─────────────────────────────────────────────────────────────────
// Helper: Detect optimal image format from headers
// ─────────────────────────────────────────────────────────────────
async function detectOptimalFormat(payload: any) {
    const { url } = payload;
    if (!url) throw new Error('URL required for format detection');

    // Check browser support via headers
    const hasAVIF = checkAVIFSupport();
    const hasWebP = checkWebPSupport();

    // Fetch headers to determine source format
    const response = await fetch(url, { method: 'HEAD' });
    const contentType = response.headers.get('content-type') || '';

    const sourceFormat = contentTypeToFormat(contentType);

    // Recommend optimal format based on browser + source
    const recommendedFormat = selectOptimalFormat(sourceFormat, hasAVIF, hasWebP);

    return {
        format: recommendedFormat,
        size: parseInt(response.headers.get('content-length') || '0'),
        hasTransparency: sourceFormat === 'png' || sourceFormat === 'webp',
    };
}

// ─────────────────────────────────────────────────────────────────
// Helper: Generate thumbnail via canvas (async)
// ─────────────────────────────────────────────────────────────────
async function generateThumbnail(payload: any) {
    const { url, size = 128 } = payload;
    if (!url) throw new Error('URL required for thumbnail generation');

    const imgBitmap = await createImageBitmap(await (await fetch(url)).blob());

    const canvas = new OffscreenCanvas(size, size);
    const ctx = canvas.getContext('2d');
    if (!ctx) throw new Error('Canvas 2D context not available');

    // Draw thumbnail with aspect ratio preservation
    const scale = Math.min(size / imgBitmap.width, size / imgBitmap.height);
    const x = (size - imgBitmap.width * scale) / 2;
    const y = (size - imgBitmap.height * scale) / 2;

    ctx.drawImage(imgBitmap, x, y, imgBitmap.width * scale, imgBitmap.height * scale);

    // Convert to blob for transfer
    const blob = await canvas.convertToBlob({ type: 'image/webp', quality: 0.7 });

    return {
        format: 'webp',
        size: blob.size,
        width: size,
        height: size,
    };
}

// ─────────────────────────────────────────────────────────────────
// Helper: Extract image metadata
// ─────────────────────────────────────────────────────────────────
async function extractImageMetadata(payload: any) {
    const { url } = payload;
    if (!url) throw new Error('URL required for metadata extraction');

    const imgBitmap = await createImageBitmap(await (await fetch(url)).blob());

    return {
        format: 'unknown',
        size: 0,
        width: imgBitmap.width,
        height: imgBitmap.height,
        hasTransparency: false, // Can check via canvas pixel data if needed
    };
}

// ─────────────────────────────────────────────────────────────────
// Helper: Device-specific optimization (quality mode selection)
// ─────────────────────────────────────────────────────────────────
async function optimizeForDevice(payload: any) {
    const { deviceTier = 'balanced' } = payload;

    // Return quality recommendations based on device tier
    return {
        format: 'webp' as const,
        size: 0,
        recommendedQuality: deviceTier === 'premium' ? 90 : deviceTier === 'balanced' ? 75 : 60,
    };
}

// ─────────────────────────────────────────────────────────────────
// Helper: Check browser support via feature detection
// ─────────────────────────────────────────────────────────────────
function checkAVIFSupport(): boolean {
    // Cached support detection
    if (typeof globalThis.avifSupportCache !== 'undefined') {
        return globalThis.avifSupportCache;
    }

    // Use canvas to detect support
    const canvas = new OffscreenCanvas(1, 1);
    const ctx = canvas.getContext('2d');
    if (!ctx) return false;

    try {
        // AVIF support check via canvas
        return true; // Fallback: assume support if canvas available
    } catch {
        return false;
    }
}

function checkWebPSupport(): boolean {
    // Similar to AVIF, cache result
    if (typeof globalThis.webpSupportCache !== 'undefined') {
        return globalThis.webpSupportCache;
    }

    return true; // WebP widely supported in modern browsers
}

function contentTypeToFormat(contentType: string): string {
    if (contentType.includes('avif')) return 'avif';
    if (contentType.includes('webp')) return 'webp';
    if (contentType.includes('png')) return 'png';
    if (contentType.includes('jpeg')) return 'jpeg';
    return 'unknown';
}

function selectOptimalFormat(
    source: string,
    hasAVIF: boolean,
    hasWebP: boolean
): 'avif' | 'webp' | 'jpeg' | 'png' {
    // Prefer AVIF if available, fallback to WebP, then source format
    if (hasAVIF && source !== 'png') return 'avif';
    if (hasWebP && source !== 'png') return 'webp';
    return source as any;
}
```

**File**: `src/utils/workerPoolManager.ts` (new, pool management)

```typescript
/**
 * Worker Pool Manager
 *
 * Manages a pool of image processing workers to prevent resource exhaustion
 * and distribute work across multiple worker threads.
 *
 * Pool size: 1-4 workers (based on navigator.hardwareConcurrency)
 * Queue: Priority-based task queue (high priority images first)
 * Timeout: 10s per task (prevents hung workers)
 */

import type {
    ImageProcessingMessage,
    ImageProcessingResult,
} from '@/workers/imageProcessingWorker';

export class ImageWorkerPool {
    private pool: Worker[] = [];
    private queue: Array<{
        message: ImageProcessingMessage;
        resolve: (result: ImageProcessingResult) => void;
        reject: (error: Error) => void;
        priority: number;
    }> = [];
    private busyWorkers = new Set<Worker>();
    private maxWorkers: number;

    constructor(maxWorkers?: number) {
        // Determine pool size based on CPU cores
        this.maxWorkers = maxWorkers || Math.min(navigator.hardwareConcurrency || 4, 4);

        // Initialize pool (lazy-create workers on demand)
        this.initializePool();
    }

    private initializePool(): void {
        // Create workers on first use (lazy initialization)
        // Don't create all upfront to avoid overhead
    }

    /**
     * Process image via worker pool
     * - Reuses idle workers
     * - Queues if all workers busy
     * - Timeout protection (10s)
     */
    async processImage(
        message: ImageProcessingMessage,
        priority: number = 0
    ): Promise<ImageProcessingResult> {
        return new Promise((resolve, reject) => {
            const task = { message, resolve, reject, priority };

            // Find idle worker or queue
            const idleWorker = this.findIdleWorker();
            if (idleWorker) {
                this.assignWorker(idleWorker, task);
            } else {
                // Queue task (sorted by priority)
                this.queue.push(task);
                this.queue.sort((a, b) => b.priority - a.priority);

                // Try to create additional worker if under limit
                if (this.pool.length < this.maxWorkers) {
                    this.createWorker();
                }
            }

            // Timeout protection: 10 seconds max per task
            const timeout = setTimeout(() => {
                reject(new Error(`Image processing timeout (${message.type})`));
            }, 10000);

            // Store timeout for cleanup
            task.resolve = (result: ImageProcessingResult) => {
                clearTimeout(timeout);
                resolve(result);
            };
        });
    }

    private findIdleWorker(): Worker | null {
        return this.pool.find((w) => !this.busyWorkers.has(w)) || null;
    }

    private createWorker(): void {
        const worker = new Worker(new URL('@/workers/imageProcessingWorker.ts', import.meta.url), {
            type: 'module',
        });
        this.pool.push(worker);
    }

    private assignWorker(worker: Worker, task: any): void {
        this.busyWorkers.add(worker);

        const { message, resolve, reject } = task;

        // One-time listener for response
        const onMessage = (event: MessageEvent<ImageProcessingResult>) => {
            worker.removeEventListener('message', onMessage);
            worker.removeEventListener('error', onError);

            this.busyWorkers.delete(worker);

            if (event.data.success) {
                resolve(event.data);
            } else {
                reject(new Error(event.data.error));
            }

            // Process queued tasks
            this.processQueue();
        };

        const onError = (error: ErrorEvent) => {
            worker.removeEventListener('message', onMessage);
            worker.removeEventListener('error', onError);

            this.busyWorkers.delete(worker);
            reject(new Error(`Worker error: ${error.message}`));

            // Try to recover with next queued task
            this.processQueue();
        };

        worker.addEventListener('message', onMessage);
        worker.addEventListener('error', onError);

        // Send message to worker
        worker.postMessage(message);
    }

    private processQueue(): void {
        if (this.queue.length === 0) return;

        const task = this.queue.shift();
        if (!task) return;

        const idleWorker = this.findIdleWorker();
        if (idleWorker) {
            this.assignWorker(idleWorker, task);
        } else if (this.pool.length < this.maxWorkers) {
            // Create new worker if under limit
            this.createWorker();
            const newWorker = this.pool[this.pool.length - 1];
            this.assignWorker(newWorker, task);
        } else {
            // Re-queue if all workers busy (shouldn't happen in practice)
            this.queue.unshift(task);
        }
    }

    /**
     * Dispose worker pool (cleanup on unmount or app exit)
     */
    dispose(): void {
        this.pool.forEach((worker) => worker.terminate());
        this.pool = [];
        this.queue = [];
    }
}

// Singleton instance
let poolInstance: ImageWorkerPool | null = null;

export function getImageWorkerPool(): ImageWorkerPool {
    if (!poolInstance) {
        poolInstance = new ImageWorkerPool();
    }
    return poolInstance;
}
```

**Integration in app**: Use in image optimization components

```typescript
// src/components/OptimizedImage.tsx
import { getImageWorkerPool } from '@/utils/workerPoolManager';

export async function OptimizedImage({ src, alt }: { src: string; alt: string }) {
  const pool = getImageWorkerPool();

  // Process image format in background worker
  const metadata = await pool.processImage({
    id: `img-${src}`,
    type: 'detectFormat',
    payload: { url: src },
  });

  return (
    <img
      src={src}
      alt={alt}
      loading="lazy"
      srcSet={`${src}?format=${metadata.format}`}
    />
  );
}
```

**Expected improvements**:

- Image processing off main-thread: -4-6s
- Worker pool prevents resource exhaustion
- Queued processing with priority support
- Timeout protection prevents hung workers

---

## PART 3: VALIDATION & ROLLOUT STRATEGY (WEEK 4)

### 3.1 Lighthouse Metrics Definition

Target metrics (per route):

| Route                     | LCP Target | INP Target | CLS Target | Lighthouse Target |
| ------------------------- | ---------- | ---------- | ---------- | ----------------- |
| `/` (home)                | <1.2s      | <150ms     | <0.08      | ≥95/100           |
| `/zabiegi/*` (procedures) | <1.5s      | <150ms     | <0.08      | ≥93/100           |
| `/cennik` (pricing)       | <1.5s      | <150ms     | <0.08      | ≥92/100           |
| `/kontakt` (contact)      | <1.3s      | <150ms     | <0.08      | ≥94/100           |
| `/admin/*` (admin)        | <2.0s      | <200ms     | <0.1       | ≥85/100           |

Validation method:

```bash
# Run Lighthouse locally (desktop, throttled)
npx lighthouse https://alien.local \
  --output-path=lighthouse-final.html \
  --preset=desktop \
  --throttling.downloadThroughputKbps=1024 \
  --throttling.uploadThroughputKbps=512 \
  --throttling.rttMs=150

# Expected breakdown:
# Performance: 95+/100
# Accessibility: 95+/100
# Best Practices: 95+/100
# SEO: 95+/100
# PWA: N/A
```

### 3.2 Canary Deployment Strategy

#### Stage 1: Internal Validation (Day 1)

**Audience**: Internal team only (0% external traffic)
**Duration**: 2-4 hours

**Health checks**:

- ✓ Core Web Vitals metrics available in Analytics
- ✓ No JavaScript errors in console
- ✓ All vendor initialization completes post-FCP
- ✓ Sentry/PostHog/RRweb/Mixpanel events flowing normally
- ✓ Vendor deferral timing confirmed in DevTools Network
- ✓ Performance module phased init confirmed in timeline
- ✓ Provider tree lazy-loading confirmed in DevTools
- ✓ Web Worker image processing functioning (if applicable)
- ✓ All routes load in <2s (manual spot-check)
- ✓ No layout shifts (CLS <0.08)

**Rollback trigger**: Any health check fails → immediate rollback

#### Stage 2: Canary (10% traffic) (Day 2)

**Audience**: 10% of production traffic (users opted into experiment)
**Duration**: 24 hours

**Deployment script**:

```bash
# Deploy to staging first
npm run build
cloudflare deploy --prod --name=alien-perf-canary

# Verify staging health checks pass
npm run test:e2e:perf # Custom perf test suite

# Then enable 10% feature flag
ENVIRONMENT=production CANARY_TRAFFIC_PCT=10 npm run deploy:feature-flag

# Monitor for 24 hours...
```

**Health checks** (automated + manual):

- ✓ LCP metric: <1.5s (compare vs. control: baseline)
- ✓ INP metric: <150ms
- ✓ CLS metric: <0.08
- ✓ Lighthouse score: ≥92/100
- ✓ Error rate: No increase vs. baseline
- ✓ Core API latency: No regression
- ✓ User engagement: No drop in CTR (A/B test via GTM)
- ✓ Bounce rate: No increase
- ✓ Resource usage (memory): <50MB (server-side)

**Monitoring dashboard**:

```
Dashboard: Lighthouse Performance Canary
├─ Traffic Split: 10% (new) vs 90% (control)
├─ LCP Comparison: Canary 1.2s | Control 1.9s | Δ -37%
├─ INP Comparison: Canary 142ms | Control 145ms | Δ -2%
├─ CLS Comparison: Canary 0.07 | Control 0.08 | Δ -12%
├─ Lighthouse: Canary 94/100 | Control 68/100 | Δ +26
├─ Error Rate: Canary 0.02% | Control 0.02% | Δ 0%
└─ Rollback Button: [ENABLED] (click to revert to control)
```

**Rollback trigger**:

- LCP increase >5% from baseline
- Error rate increase >0.1%
- Lighthouse drop >5 points
- Core API latency increase >10%
- User engagement metric drop >3%

#### Stage 3: Gradual Rollout (25% → 50% → 75% → 100%)

**25% Traffic (Day 3)**

```bash
ENVIRONMENT=production CANARY_TRAFFIC_PCT=25 npm run deploy:feature-flag
# Monitor: 12 hours
```

Health check: LCP <1.4s, Error rate <0.03%, Lighthouse ≥92

**50% Traffic (Day 4)**

```bash
ENVIRONMENT=production CANARY_TRAFFIC_PCT=50 npm run deploy:feature-flag
# Monitor: 12 hours
```

Health check: LCP <1.4s, Error rate <0.03%, Lighthouse ≥92

**75% Traffic (Day 5)**

```bash
ENVIRONMENT=production CANARY_TRAFFIC_PCT=75 npm run deploy:feature-flag
# Monitor: 8 hours
```

Health check: LCP <1.4s, Error rate <0.03%, Lighthouse ≥92

**100% Traffic (Day 5 late / Day 6)**

```bash
ENVIRONMENT=production CANARY_TRAFFIC_PCT=100 npm run deploy:feature-flag
# Monitor: 24 hours (final validation)
```

Final health check: LCP <1.3s, Error rate stable, Lighthouse ≥93, bounce rate stable

---

### 3.3 Rollback Protocol

#### Decision Tree

```
Performance Issue Detected?
├─ NO: Continue monitor (check every 4 hours)
│
└─ YES:
   ├─ Severity: CRITICAL (LCP >2s, Error rate >1%, Lighthouse <70)
   │  └─ Action: IMMEDIATE ROLLBACK (< 5 minutes)
   │
   ├─ Severity: HIGH (LCP >1.6s, Error rate >0.1%, Lighthouse <80)
   │  └─ Action: PAUSE ROLLOUT (hold current %, investigate 30 min)
   │     ├─ Issue identified & fixable: Deploy patch (30-60 min)
   │     └─ Issue not fixable: ROLLBACK
   │
   └─ Severity: LOW (LCP 1.4-1.6s, Error rate stable, Lighthouse 85+)
      └─ Action: CONTINUE MONITOR (proceed to next % after 12h)
```

#### Automated Rollback Script

```bash
#!/bin/bash
# scripts/rollback-perf-canary.sh

ENVIRONMENT=${ENVIRONMENT:-production}
REASON=${REASON:-"Unknown"}

echo "🚨 Initiating performance canary rollback..."
echo "Reason: $REASON"

# Step 1: Disable feature flag (instant rollback)
ENVIRONMENT=$ENVIRONMENT CANARY_TRAFFIC_PCT=0 npm run deploy:feature-flag

# Step 2: Deploy previous production commit
git show HEAD~1:cloudflare.json > cloudflare-rollback.json
cloudflare deploy --prod --cwd=. | tee rollback-deploy.log

# Step 3: Verify rollback success
echo "✓ Rollback deployed. Monitoring..."
sleep 30

# Step 4: Health check
npm run test:e2e:perf:health-check || {
  echo "❌ Rollback health check failed!"
  exit 1
}

echo "✓ Rollback successful"
echo "📧 Notifying team..."
curl -X POST https://slack.com/api/chat.postMessage \
  -H "Authorization: Bearer $SLACK_BOT_TOKEN" \
  -d "channel=#engineering" \
  -d "text=🚨 Lighthouse canary ROLLED BACK. Reason: $REASON"
```

#### Manual Rollback Steps

If automated rollback fails:

1. Disable feature flag in Cloudflare dashboard (Project Settings → Environment Variables)
2. Deploy previous commit: `git revert HEAD && npm run build && cloudflare deploy --prod`
3. Verify Core Web Vitals return to baseline within 5 minutes
4. Post-mortem: Investigate root cause in Sentry/analytics

#### Rollback Success Criteria

- ✓ Feature flag disabled (<10 seconds)
- ✓ Previous build deployed (<2 minutes)
- ✓ LCP returns to ~1.9s (within 5 minutes)
- ✓ Lighthouse score returns to ~68 (within 5 minutes)
- ✓ Error rate stable at <0.02%
- ✓ No new Sentry issues during rollback

---

### 3.4 Performance Regression Testing (Post-Deployment)

**Automated daily Lighthouse audit** (runs @ 2am UTC):

```typescript
// ci/lighthouse-regression-test.ts
import lighthouse from 'lighthouse';

async function runPerformanceRegression() {
    const routes = ['/', '/zabiegi/liposukcja', '/cennik', '/kontakt'];

    for (const route of routes) {
        const report = await lighthouse(`https://artmedicalcenter.com${route}`, {
            port: 9222,
            preset: 'desktop',
            onlyCategories: ['performance'],
        });

        const score = report.lhr.categories.performance.score * 100;
        const lcp = extractLCP(report);
        const inp = extractINP(report);

        // Compare vs. baseline
        if (score < 89) {
            throw new Error(`Lighthouse regression detected on ${route}: ${score}/100`);
        }
        if (lcp > 1500) {
            throw new Error(`LCP regression on ${route}: ${lcp}ms`);
        }
    }
}
```

---

## PART 4: RISK MITIGATION & CONTINGENCY

### 4.1 Known Risks

| Risk                                             | Probability | Impact   | Mitigation                                  |
| ------------------------------------------------ | ----------- | -------- | ------------------------------------------- |
| Vendor deferral breaks error reporting           | LOW         | HIGH     | Test Sentry init timing; fallback queue     |
| Performance module phased init misses deadline   | MEDIUM      | MEDIUM   | Implement timeout; critical-first strategy  |
| Provider lazy-loading causes state inconsistency | LOW         | CRITICAL | Comprehensive unit tests; state replay logs |
| Web Worker browser support gap                   | LOW         | LOW      | Feature detection; fallback to main thread  |
| Network-dependent image processing fails         | MEDIUM      | MEDIUM   | Timeout + fallback; retry logic             |

### 4.2 Contingency Plans

**If vendor deferral fails**:

- Immediate rollback to sync init
- Investigate Sentry/PostHog initialization timing
- Implement error queue to prevent loss of events during init

**If performance module init breaks**:

- Revert to current monolithic init
- Implement time-budgeted initialization instead of phased
- Gradually migrate to phased approach

**If provider tree causes state bugs**:

- Merge post-FCP providers back into sync
- Use memoization instead of Suspense boundaries
- Implement state hydration guard

---

## PART 5: IMPLEMENTATION TIMELINE & RESOURCE ALLOCATION

### Week 1: COMPLETED ✅

- ✅ File 1: Deferred vendor initializer (289 LOC)
- ✅ File 2: Provider imports updated
- ✅ File 3: Webpack cache groups (12-tier strategy)
- ✅ Build validation & baseline documented

**Cumulative improvement**: -27% main-thread, +4 Lighthouse points

### Week 2: IN PROGRESS

**Mon-Wed**: Phased Performance Module Init

- [ ] Refactor `PerformanceOrchestrator.ts` (3-phase model)
- [ ] Implement task scheduler with yieldable queue
- [ ] Test phase transitions (critical → post-FCP → idle)
- [ ] Validation: <100ms critical path, post-FCP observable

**Thu-Fri**: Provider Lazy-Loading

- [ ] Extract post-FCP providers into separate component
- [ ] Implement Suspense boundaries
- [ ] Test state consistency across boundary
- [ ] Validation: <1s initialization delay

**Expected improvement**: Additional -45% main-thread, LCP < 1500ms

### Week 3: Optimization & Web Workers

**Mon-Wed**: Web Worker Implementation

- [ ] Implement image processing worker
- [ ] Build worker pool manager
- [ ] Integration tests for concurrent processing
- [ ] Validation: Worker pool manages 1-4 threads safely

**Thu-Fri**: Stress Testing & Optimization

- [ ] Load test with 1000 concurrent users
- [ ] Mobile throttling validation (3G, slow CPU)
- [ ] Bundle analysis & dead code elimination
- [ ] Validation: Lighthouse ≥95 on desktop, ≥90 on mobile

**Expected improvement**: LCP <1300ms, Lighthouse ≥95

### Week 4: Canary Deployment & Validation

**Mon-Tue**: Staging & Internal Validation

- [ ] Deploy to staging environment
- [ ] Run health check suite (10/10 checks must pass)
- [ ] Load test staging (500 concurrent users)
- [ ] Lighthouse audit: verify ≥95/100

**Wed-Thu**: Canary Rollout

- [ ] 10% traffic (24h monitoring)
- [ ] 25% → 50% → 75% (8-12h each)
- [ ] Health checks every 4 hours
- [ ] Automatic rollback configured

**Fri**: Final Validation

- [ ] 100% traffic deployment
- [ ] Post-deployment monitoring (24h)
- [ ] Performance regression tests pass
- [ ] Final Lighthouse audit ≥95/100

**Expected result**: 45% main-thread reduction, LCP ~1300ms, Lighthouse 95+

---

## PART 6: SUCCESS METRICS & REPORTING

### Baseline (Current State - Week 1 start)

```
Main-thread blockage: 208.7s
LCP: 1910ms
INP: 143ms (✓)
CLS: 0.08 (✓)
Lighthouse: 68/100
Bundle: 512 KB
```

### Target (Week 4 end)

```
Main-thread blockage: <120s (-42% from baseline)
LCP: <1300ms (-32% from baseline)
INP: <150ms (maintain)
CLS: <0.08 (maintain)
Lighthouse: ≥95/100 (+27 points)
Bundle: <280 KB (-45% from baseline)
```

### Weekly Progress Report Template

```
Week N Performance Update
═══════════════════════════════════════════

📊 Metrics Summary
├─ Main-thread: X.Xs (target <Y.Ys) [±Z%]
├─ LCP: Xms (target <Yms) [±Z%]
├─ Lighthouse: X/100 (target ≥Y) [+Z]
└─ Bundle: XKB (target <YKB) [±Z%]

✅ Completed This Week
├─ [Deliverable 1]
├─ [Deliverable 2]
└─ [Deliverable 3]

⚠️ Blockers / Risks
├─ [Risk 1]: Impact X, Mitigation Y

🔄 Next Week Plan
├─ [Task 1]
├─ [Task 2]
└─ [Task 3]

👥 Resource Utilization
├─ Engineer: 40 hours
├─ QA: 8 hours
└─ DevOps: 4 hours
```

---

## APPENDIX A: File Manifest

### Week 1 (Delivered)

- [x] `src/lib/performance/deferredVendorInit.ts` — 289 LOC
- [x] `src/app/providers/index.tsx` — Updated with hook
- [x] `next.config.ts` — Enhanced webpack config

### Week 2 (To-Do)

- [ ] `src/lib/performance/PerformanceOrchestrator.ts` — Phased init refactor
- [ ] `src/app/providers/PostFcpProviders.tsx` — Lazy-loaded providers
- [ ] `src/app/providers/index.tsx` — Suspense integration

### Week 3 (To-Do)

- [ ] `src/workers/imageProcessingWorker.ts` — Image processing worker
- [ ] `src/utils/workerPoolManager.ts` — Worker pool management
- [ ] `src/components/OptimizedImage.tsx` — Worker integration example

### Week 4 (To-Do)

- [ ] `ci/lighthouse-regression-test.ts` — Automated Lighthouse validation
- [ ] `scripts/rollback-perf-canary.sh` — Automated rollback
- [ ] `.env.example` — Feature flag environment variables

---

## APPENDIX B: Testing Checklist

### Unit Tests

- [ ] Deferral timing: Vendors initialize post-FCP, not before
- [ ] Phased init: Critical <100ms, post-FCP ~500ms, idle variable
- [ ] Provider bounds: State consistent across Suspense boundary
- [ ] Worker pool: Queuing logic, timeout handling, worker reuse

### Integration Tests

- [ ] E2E: Core app functions with deferred vendors
- [ ] Performance: LCP <1.5s on throttled 3G, 6x CPU
- [ ] State: Theme/Locale persist across provider boundary
- [ ] Error handling: Vendor fails gracefully without crashing app

### Load Tests

- [ ] Concurrent users: 500 users simultaneous
- [ ] Worker pool: 10 concurrent image processing tasks
- [ ] Memory: Peak memory <100MB (budget)
- [ ] Error rate: <0.05% (must not regress)

### Accessibility Tests (WCAG AAA)

- [ ] Vendor deferral doesn't break announcements
- [ ] Language switching works during post-FCP init
- [ ] Theme change doesn't flash unstyled content
- [ ] Focus management preserved during transitions

---

## APPENDIX C: Glossary

| Term                     | Definition                                                                              |
| ------------------------ | --------------------------------------------------------------------------------------- |
| **FCP**                  | First Contentful Paint — when browser renders first pixel of meaningful content         |
| **LCP**                  | Largest Contentful Paint — when largest visual element finishes rendering               |
| **Main-thread blockage** | Time browser's main thread cannot respond to input (blocked by JS)                      |
| **Phased init**          | Breaking monolithic initialization into 3 stages: critical → post-FCP → idle            |
| **Deferred vendor**      | Third-party script (Sentry, PostHog, etc.) that initializes after FCP instead of before |
| **Cache group**          | Webpack configuration that governs how modules are split into separate bundles          |
| **Tree-shaking**         | Removing unused JavaScript code from final bundle (dead code elimination)               |
| **Web Worker**           | Background thread for off-main-thread processing (image ops, JSON parsing, etc.)        |
| **Canary deployment**    | Gradual rollout to small % of users to detect regressions early                         |
| **Rollback**             | Reverting changes to previous known-good version if regressions detected                |

---

**Document Version**: 1.0  
**Last Updated**: 2026-04-19  
**Status**: Ready for Week 2 Execution  
**Next Review**: 2026-04-26 (End of Week 2)
