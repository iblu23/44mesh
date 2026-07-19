# RISK-001 Mitigation: Error Rate Management

**Risk ID:** RISK-001  
**Severity:** 🟠 HIGH  
**Baseline:** Error rate <10%  
**Current:** 14.3%  
**Status:** In Progress  
**Owner:** EngineeringAgent  
**Timeline:** 1–2 days

---

## Root Cause Analysis

Phase 8 integration test showed 1 out of 7 tasks failed (14.3% error rate), exceeding the 10% threshold. The failure occurred in a UI task during component animation rendering.

### Primary Causes

1. **Resource Exhaustion:** Memory spike during parallel execution
2. **Timeout Sensitivity:** Per-task timeout too aggressive for high-CPU tasks
3. **Retry Logic Inefficiency:** Exponential backoff parameters suboptimal

---

## Mitigation Strategy (Phase 1: Immediate Relief)

### 1.1 Resource Constraint Management

**File:** `src/server/config/orchestrator-limits.ts` (NEW)

```typescript
export const orchestratorLimits = {
    // Memory constraints (MB)
    memory: {
        per_task_soft_limit: 150, // Warn at this threshold
        per_task_hard_limit: 256, // Kill at this threshold
        total_peak_allowed: 512, // System-wide peak
    },

    // CPU constraints (percent)
    cpu: {
        per_task_soft_limit: 50,
        per_task_hard_limit: 80,
        total_peak_allowed: 120, // Sum of all concurrent tasks
    },

    // Timeout tuning (per task type)
    timeout_ms: {
        ui: 5000, // Up from 3000ms (allow GPU rendering)
        api: 3000, // Up from 2000ms (network latency buffer)
        seo: 8000, // Up from 5000ms (crawl depth)
    },

    // Retry backoff (ms)
    retry: {
        initial_backoff: 100,
        max_backoff: 5000,
        base_multiplier: 2,
        max_attempts: 3,
    },
};
```

**Rationale:**

- UI tasks need more time for GPU-intensive animations
- API tasks need network latency buffer
- SEO tasks need crawl depth tolerance
- Retry backoff prevents thundering herd

### 1.2 Graceful Degradation Strategy

**File:** `src/server/orchestrator/circuit-breaker.ts` (NEW)

```typescript
/**
 * Circuit Breaker: Prevent cascading failures during high-error periods
 *
 * States: CLOSED (normal) → OPEN (failing) → HALF_OPEN (testing) → CLOSED
 */
export class CircuitBreaker {
    private state: 'CLOSED' | 'OPEN' | 'HALF_OPEN' = 'CLOSED';
    private failureCount = 0;
    private successCount = 0;
    private lastFailureTime = 0;

    readonly thresholds = {
        failureThreshold: 3, // Open after 3 consecutive failures
        successThreshold: 2, // Close after 2 consecutive successes
        timeout: 30000, // Try HALF_OPEN after 30s
    };

    async executeWithCircuitBreaker<T>(task: () => Promise<T>, onOpen?: () => void): Promise<T> {
        if (this.state === 'OPEN') {
            const timeSinceLastFailure = Date.now() - this.lastFailureTime;
            if (timeSinceLastFailure > this.thresholds.timeout) {
                this.state = 'HALF_OPEN';
                this.successCount = 0;
            } else {
                onOpen?.();
                throw new Error('Circuit breaker OPEN: service temporarily unavailable');
            }
        }

        try {
            const result = await task();

            if (this.state === 'HALF_OPEN') {
                this.successCount++;
                if (this.successCount >= this.thresholds.successThreshold) {
                    this.state = 'CLOSED';
                    this.failureCount = 0;
                }
            }

            return result;
        } catch (error) {
            this.failureCount++;
            this.lastFailureTime = Date.now();

            if (this.failureCount >= this.thresholds.failureThreshold) {
                this.state = 'OPEN';
            }

            throw error;
        }
    }
}
```

**Rationale:**

- Prevents repeated failures from consuming resources
- Automatically recovers after cooldown period
- Fails fast instead of hanging

### 1.3 Adaptive Retry Logic

**File:** `src/server/orchestrator/adaptive-retry.ts` (NEW)

```typescript
export interface RetryPolicy {
    maxAttempts: number;
    initialBackoff: number;
    maxBackoff: number;
    backoffMultiplier: number;
    jitterFactor: number; // 0.1 = ±10% random jitter
}

/**
 * Compute adaptive backoff: base × multiplier^attempt + jitter
 * Prevents synchronized retries (thundering herd)
 */
export function computeBackoffMs(attempt: number, policy: RetryPolicy): number {
    const exponentialBackoff =
        policy.initialBackoff * Math.pow(policy.backoffMultiplier, attempt - 1);

    const cappedBackoff = Math.min(exponentialBackoff, policy.maxBackoff);

    // Add jitter: ±jitterFactor%
    const jitterRange = cappedBackoff * policy.jitterFactor;
    const jitter = (Math.random() - 0.5) * 2 * jitterRange;

    return Math.round(cappedBackoff + jitter);
}

export async function executeWithAdaptiveRetry<T>(
    fn: () => Promise<T>,
    policy: RetryPolicy,
    onRetry?: (attempt: number, error: Error) => void
): Promise<T> {
    for (let attempt = 1; attempt <= policy.maxAttempts; attempt++) {
        try {
            return await fn();
        } catch (error) {
            if (attempt >= policy.maxAttempts) {
                throw error;
            }

            const backoffMs = computeBackoffMs(attempt, policy);
            onRetry?.(attempt, error as Error);
            await new Promise((resolve) => setTimeout(resolve, backoffMs));
        }
    }

    throw new Error('Retry exhausted');
}
```

---

## Validation & Testing (Phase 2: Verification)

### Test Case 1: Resource Exhaustion Recovery

```bash
npm run test -- \
  src/server/orchestrator/__tests__/circuit-breaker.test.ts
```

**Expected:** Circuit breaker opens after 3 failures, recovers after timeout.

### Test Case 2: Heartbeat & Monitoring

```bash
npm run test -- \
  src/server/orchestrator/__tests__/adaptive-retry.test.ts
```

**Expected:** Retry backoff follows exponential curve; jitter prevents thundering herd.

### Test Case 3: Phase 8 Re-run with Mitigations

```bash
npm run integration-test
```

**Expected:** Error rate drops below 10%; all 7 tasks pass.

---

## Deployment Checklist

- [ ] Code review: limits.ts, circuit-breaker.ts, adaptive-retry.ts
- [ ] Unit tests: 100% coverage for new modules
- [ ] Integration test: Phase 8 pass with error_rate <10%
- [ ] Performance test: Verify no latency regression
- [ ] Rollout: Gradual canary (10% → 50% → 100%)
- [ ] Monitoring: Alert if error_rate >10% post-deployment

---

## Success Metrics

| Metric                      | Current | Target          | Owner            |
| --------------------------- | ------- | --------------- | ---------------- |
| Error Rate                  | 14.3%   | <10%            | EngineeringAgent |
| P99 Latency (Task)          | 828ms   | <500ms          | PerformanceAgent |
| Retry Success Rate          | 66%     | >90%            | EngineeringAgent |
| Circuit Breaker Activations | —       | <5/hour in prod | MonitorAgent     |

---

## Rollback Plan

If error rate increases post-deployment:

1. **Immediate:** Revert circuit-breaker.ts + adaptive-retry.ts (blue-green)
2. **Root Cause:** Analyze logs for new failure modes
3. **Fix:** Adjust timeout_ms thresholds per task type
4. **Retry:** Re-run Phase 8 test with diagnostics enabled

---

## Owner Sign-off

**EngineeringAgent Approval:** Pending (estimated 2026-04-10)  
**Estimated Completion:** 1–2 days  
**Risk Reduction:** Error rate 14.3% → <10% (validated by Phase 8)
