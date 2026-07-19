# RISK-002 Mitigation: Latency Variance & Adaptive SLA Tuning

**Risk ID:** RISK-002  
**Severity:** 🟡 MEDIUM  
**Baseline (per-task):** p95 <250ms (API), <300ms (UI), <800ms (SEO)  
**Current (API):** p99 was 828ms (10x outlier detected)  
**Status:** In Progress  
**Owner:** PerformanceAgent  
**Timeline:** 2–3 days

---

## Root Cause Analysis

Phase 8 detected one API task with p99 latency of 828ms, 3.3x the p95 baseline of 250ms. This caused 228ms latency stddev (91% of mean), indicating:

1. **Outlier Prevalence:** 5% of tasks hitting rare pathways
2. **Resource Bottlenecks:** One task consuming all available CPU/memory
3. **Network Variance:** No caching; repeated lookups on hot paths

---

## Mitigation Strategy (Phase 1: Profiling & Baselining)

### 1.1 Latency Profiling Module

**File:** `src/server/observability/latency-profiler.ts` (NEW)

```typescript
export interface LatencyMetric {
    task_id: string;
    task_type: string;
    phase: string; // 'dispatch' | 'auth' | 'compute' | 'io' | 'serialize'
    start_ms: number;
    end_ms: number;
    duration_ms: number;
    memory_delta_mb?: number;
    cpu_samples?: number[];
}

/**
 * Profile task execution across micro-phases
 * Identify slowest segment for optimization
 */
export class LatencyProfiler {
    private metrics: LatencyMetric[] = [];

    recordPhase(metric: LatencyMetric) {
        this.metrics.push(metric);
    }

    /**
     * Identify task phasing bottlenecks
     */
    analyzePhaseDistribution(taskType: string): {
        phase: string;
        total_duration_ms: number;
        percentage: number;
    }[] {
        const byPhase = this.metrics
            .filter((m) => m.task_type === taskType)
            .reduce(
                (acc, m) => {
                    if (!acc[m.phase]) acc[m.phase] = 0;
                    acc[m.phase] += m.duration_ms;
                    return acc;
                },
                {} as Record<string, number>
            );

        const totalDuration = Object.values(byPhase).reduce((a, b) => a + b, 0);

        return Object.entries(byPhase)
            .map(([phase, duration]) => ({
                phase,
                total_duration_ms: duration,
                percentage: Math.round((duration / totalDuration) * 10000) / 100,
            }))
            .sort((a, b) => b.total_duration_ms - a.total_duration_ms);
    }

    /**
     * Detect outliers (p99 > baseline × 2)
     */
    detectOutliers(taskType: string, baselineMs: number): LatencyMetric[] {
        const relevant = this.metrics.filter((m) => m.task_type === taskType);
        return relevant.filter((m) => m.duration_ms > baselineMs * 2);
    }
}
```

**Rationale:**

- Identifies which phase (auth/compute/IO) is slow
- Enables targeted optimization (not shotgun)
- Real-time detection of outliers

### 1.2 Outlier Detection & Adaptive Timeout

**File:** `src/server/orchestrator/adaptive-sla.ts` (NEW)

```typescript
/**
 * Adaptive SLA: Dynamically adjust timeout based on observed distribution
 *
 * Formula: SLA_ms = p95 × 1.5 + safety_margin
 * Allows 50% headroom for occasional outliers without being punitive
 */
export class AdaptiveSLA {
    private history: Map<string, number[]> = new Map();

    recordLatency(taskType: string, latencyMs: number) {
        if (!this.history.has(taskType)) {
            this.history.set(taskType, []);
        }
        this.history.get(taskType)!.push(latencyMs);

        // Keep only last 100 samples (sliding window)
        const samples = this.history.get(taskType)!;
        if (samples.length > 100) {
            samples.shift();
        }
    }

    computeAdaptiveSLA(taskType: string): {
        target_sla_ms: number;
        p50_ms: number;
        p95_ms: number;
        p99_ms: number;
    } {
        const samples = this.history.get(taskType) || [];
        if (samples.length < 10) {
            // Fallback to conservative defaults
            return { target_sla_ms: 5000, p50_ms: 0, p95_ms: 0, p99_ms: 0 };
        }

        const sorted = [...samples].sort((a, b) => a - b);
        const p50 = sorted[Math.floor(sorted.length * 0.5)];
        const p95 = sorted[Math.floor(sorted.length * 0.95)];
        const p99 = sorted[Math.floor(sorted.length * 0.99)];

        // Target SLA = p95 × 1.5 + 500ms safety margin
        const targetSLA = Math.round(p95 * 1.5 + 500);

        return { target_sla_ms: targetSLA, p50_ms: p50, p95_ms: p95, p99_ms: p99 };
    }

    /**
     * Flag if p99 is >2× baseline (systematic slow-down)
     */
    hasRegression(taskType: string, baselineP99Ms: number): boolean {
        const sla = this.computeAdaptiveSLA(taskType);
        return sla.p99_ms > baselineP99Ms * 2;
    }
}
```

**Rationale:**

- Timeout tracks actual performance (not static)
- Allows rare outliers without cascading timeouts
- Detects systematic regressions early

### 1.3 Caching Layer for Hot Paths

**File:** `src/server/cache/task-result-cache.ts` (NEW)

```typescript
/**
 * Task result memoization: Cache identical task outputs for 5 minutes
 * Prevents re-computation of expensive operations (e.g., API auth, schema validation)
 */
export class TaskResultCache {
    private cache = new Map<
        string,
        {
            result: unknown;
            timestamp: number;
            ttl_ms: number;
        }
    >();

    private readonly defaultTTL = 5 * 60 * 1000; // 5 minutes

    /**
     * Generate cache key from task config + payload
     * Ensures identical inputs hash to same key
     */
    private generateKey(task: any): string {
        const json = JSON.stringify({
            task_type: task.task_type,
            payload: task.payload,
        });
        return `task-${Buffer.from(json).toString('base64')}`;
    }

    get(task: any): unknown | null {
        const key = this.generateKey(task);
        const entry = this.cache.get(key);

        if (!entry) return null;

        const isExpired = Date.now() - entry.timestamp > entry.ttl_ms;
        if (isExpired) {
            this.cache.delete(key);
            return null;
        }

        return entry.result;
    }

    set(task: any, result: unknown, ttl_ms = this.defaultTTL) {
        const key = this.generateKey(task);
        this.cache.set(key, { result, timestamp: Date.now(), ttl_ms });
    }

    /**
     * Warm cache from Phase 7 memory store (frequently accessed tasks)
     */
    async warmFromMemory(memoryStore: any) {
        const similarTasks = await memoryStore.retrieveSimilar({
            query: 'frequent task patterns',
            top_k: 50,
        });

        for (const memory of similarTasks) {
            if (memory.metadata?.cached_result) {
                this.set(memory.metadata.task_config, memory.metadata.cached_result);
            }
        }
    }
}
```

**Rationale:**

- Reduces p99 latency by avoiding re-computation
- 5-minute TTL prevents stale results
- Leverages Phase 7 memory for warm start

---

## Phase 2: Performance Testing & Validation

### Test: Latency Distribution After Optimization

```bash
npm run integration-test:performance
```

**Expected Results:**

- API p99: 828ms → <500ms (>39% improvement)
- Stddev: 228ms → <100ms (56% improvement)
- Cache hit rate: >30% for hot paths

### Test: Adaptive SLA Correctness

```bash
npm run test -- \
  src/server/orchestrator/__tests__/adaptive-sla.test.ts
```

**Scenarios:**

- SLA increases when p99 drifts up
- SLA converges to stable baseline
- Regression detection triggers at 2× threshold

---

## Deployment Checkpoints

- [ ] Profiler integrated into orchestrator
- [ ] Adaptive SLA live (timeout based on observed latency)
- [ ] Task result cache deployed (5min TTL)
- [ ] Phase 8 test: p95 within baseline, p99 <2× baseline
- [ ] Monitor: Alert if p99 regression detected
- [ ] Rollback: Revert cache if hit-rate <20%

---

## Success Metrics

| Metric         | Baseline | Target | Status         |
| -------------- | -------- | ------ | -------------- |
| API p95        | 250ms    | <250ms | ✅             |
| API p99        | 828ms    | <500ms | 🟡 In Progress |
| Latency Stddev | 228ms    | <100ms | 🟡 In Progress |
| Cache Hit Rate | —        | >30%   | 🟡 In Progress |

---

## Rollback & Safety

If regression detected after deployment:

1. **Immediate:** Disable cache (failover to uncached execution)
2. **Revert:** Disable adaptive timeouts; use static baseline
3. **Analyze:** Review profiler logs for non-determinism
4. **Fix:** Adjust caching TTL or profiler sampling
5. **Retry:** Re-run Phase 8 with verbose logging

---

## Owner Sign-off

**PerformanceAgent Approval:** Pending (estimated 2026-04-11)  
**Estimated Completion:** 2–3 days  
**Expected Latency Improvement:** p99 -39%, stddev -56%
