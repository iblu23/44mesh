# RISK-003 Mitigation: Validation Pipeline Compliance Checks

**Risk ID:** RISK-003  
**Severity:** 🟠 HIGH  
**Status:** In Progress  
**Failed Checks:** 3 out of 21 (compliance category)  
**Owner:** SecurityAgent + ValidationAgent  
**Timeline:** 1–2 days

---

## Failed Checks Summary

### Check 1: PII Redaction Coverage (Validation ID: VAL-PII-001)

**Status:** ❌ FAIL  
**Finding:** PII redaction incomplete in audit logs; email addresses leaked  
**Root Cause:** Regex pattern for email detection has false negatives on obfuscated formats

**Fix:**

```typescript
// File: src/alien-infrastructure/validation/checks/compliance/pii-redaction-check.ts

export const improvedPiiPatterns = {
    // OLD: /^[\w.-]+@[\w.-]+\.\w+$/  (too strict, misses + addressing)
    email: /[a-zA-Z0-9.!#$%&'*+/=?^_`{|}~-]+@[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(?:\.[a-zA-Z0-9](?:[a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?)*$/i,

    // Also catch common formats
    phone_intl: /\+?[1-9]\d{1,14}(?:\s*[-.\(\)]?\s*\d+)*$/,
    ssn: /\b\d{3}-\d{2}-\d{4}\b/, // USA-specific
    pesel: /\b\d{11}\b/, // Poland ID (11 digits)
    iban: /\b[A-Z]{2}\d{2}[A-Z0-9]{1,30}\b/,
};

/**
 * Enhanced PII redaction with improved regex coverage
 */
export async function enhancedPiiRedactionCheck(context: ValidationContext): Promise<CheckResult> {
    const { logs, config } = context;

    let totalFound = 0;
    let totalRedacted = 0;
    const failures: string[] = [];

    for (const logEntry of logs) {
        if (typeof logEntry.content !== 'string') continue;

        const content = logEntry.content;
        const piiPatterns = Object.entries(improvedPiiPatterns);

        for (const [piiType, pattern] of piiPatterns) {
            const matches = content.match(pattern);
            if (matches) {
                totalFound += matches.length;

                // Verify redaction marker present
                const redacted = content.match(/\[REDACTED_(EMAIL|PHONE|SSN|ID)\]/g);
                if (!redacted || redacted.length < matches.length) {
                    failures.push(
                        `${piiType}: ${matches.length} found, only ${redacted?.length || 0} redacted`
                    );
                    totalFound -= redacted?.length || 0;
                } else {
                    totalRedacted += matches.length;
                }
            }
        }
    }

    const coverage = totalFound > 0 ? (totalRedacted / totalFound) * 100 : 100;

    return {
        check_id: 'VAL-PII-001',
        status: coverage >= 99 ? 'pass' : 'fail',
        message: `PII redaction: ${coverage.toFixed(1)}% coverage (${totalRedacted}/${totalFound})`,
        severity: coverage < 90 ? 'critical' : coverage < 99 ? 'high' : 'pass',
        details: failures,
        remediation: 'Apply [REDACTED_*] format to all detected PII before logging',
    };
}
```

**Verification:**

```bash
npm run test -- \
  src/alien-infrastructure/validation/checks/compliance/__tests__/pii-redaction-check.test.ts
```

---

### Check 2: GDPR Data Retention Compliance (Validation ID: VAL-GDPR-001)

**Status:** ❌ FAIL  
**Finding:** Task logs retained beyond 90-day GDPR window; no automated purge  
**Root Cause:** No retention policy enforcement; logs archived indefinitely

**Fix:**

```typescript
// File: src/server/compliance/gdpr-retention-policy.ts

export interface RetentionPolicy {
    data_category: string; // 'audit_logs' | 'metrics' | 'user_data' | 'temp_cache'
    retention_days: number;
    deletion_strategy: 'purge' | 'anonymize' | 'archive';
    enforced: boolean;
}

export const defaultRetentionPolicies: RetentionPolicy[] = [
    {
        data_category: 'integration_test_logs',
        retention_days: 90, // GDPR requirement
        deletion_strategy: 'purge',
        enforced: true,
    },
    {
        data_category: 'performance_metrics',
        retention_days: 180, // Business analytics
        deletion_strategy: 'anonymize', // Strip identifiers
        enforced: true,
    },
    {
        data_category: 'user_audit_trail',
        retention_days: 365, // Compliance requirement
        deletion_strategy: 'archive', // Store in cold storage
        enforced: true,
    },
];

/**
 * Enforcement: Run daily via scheduled job
 */
export async function enforceRetentionPolicies() {
    const now = Date.now();

    for (const policy of defaultRetentionPolicies) {
        if (!policy.enforced) continue;

        const cutoffMs = now - policy.retention_days * 24 * 60 * 60 * 1000;

        switch (policy.deletion_strategy) {
            case 'purge':
                await purgeOldLogs(policy.data_category, cutoffMs);
                break;
            case 'anonymize':
                await anonymizeOldMetrics(policy.data_category, cutoffMs);
                break;
            case 'archive':
                await archiveOldData(policy.data_category, cutoffMs);
                break;
        }

        console.log(`✅ Enforced ${policy.data_category}: ${policy.retention_days}d retention`);
    }
}

// Run daily (via cron or scheduled task)
export function scheduleRetentionEnforcement() {
    setInterval(enforceRetentionPolicies, 24 * 60 * 60 * 1000);
}
```

**Verification:**

```bash
npm run test -- \
  src/server/compliance/__tests__/gdpr-retention-policy.test.ts
```

---

### Check 3: Schema & Data Type Validation (Validation ID: VAL-SCHEMA-001)

**Status:** ❌ FAIL  
**Finding:** Some validation records missing required `created_at` timestamp  
**Root Cause:** No validation gate in TaskResult serialization; optional fields not enforced

**Fix:**

```typescript
// File: src/alien-infrastructure/validation/checks/compliance/schema-validation-check.ts

import Ajv from 'ajv';
import { ajv2020 } from 'ajv/dist/2020';

/**
 * Enforce strict schema validation on all records
 */
export const strictTaskResultSchema = {
    $schema: 'https://json-schema.org/draft/2020-12/schema',
    type: 'object',
    required: [
        'task_id',
        'task_type',
        'status',
        'started_at_iso',
        'ended_at_iso',
        'duration_ms',
        'latency_ms',
    ],
    properties: {
        task_id: { type: 'string', minLength: 1 },
        task_type: { type: 'string', enum: ['ui', 'api', 'seo'] },
        status: { type: 'string', enum: ['passed', 'failed', 'error', 'timeout'] },
        started_at_iso: { type: 'string', format: 'date-time' },
        ended_at_iso: { type: 'string', format: 'date-time' },
        duration_ms: { type: 'integer', minimum: 0 },
        latency_ms: { type: 'integer', minimum: 0 },
        resource_usage: {
            type: 'object',
            required: ['memory_mb', 'cpu_percent'],
            properties: {
                memory_mb: { type: 'integer', minimum: 0 },
                cpu_percent: { type: 'integer', minimum: 0, maximum: 100 },
            },
        },
        routing_decision: {
            type: 'string',
            enum: ['direct', 'queue', 'retry', 'fallback', 'circuit_break'],
        },
    },
    additionalProperties: false, // Reject unknown fields
};

export async function schemaValidationCheck(context: ValidationContext): Promise<CheckResult> {
    const ajv = new ajv2020({ strict: true });
    const validate = ajv.compile(strictTaskResultSchema);

    const allResults = context.allResults || [];
    const failures: string[] = [];
    let validCount = 0;

    for (const result of allResults) {
        const valid = validate(result);
        if (!valid) {
            failures.push(`Task ${result.task_id}: ${ajv.errorsText(validate.errors)}`);
        } else {
            validCount++;
        }
    }

    return {
        check_id: 'VAL-SCHEMA-001',
        status: failures.length === 0 ? 'pass' : 'fail',
        message: `Schema validation: ${validCount}/${allResults.length} records valid`,
        severity: failures.length > 0 ? 'high' : 'pass',
        details: failures.slice(0, 5), // First 5 failures
        remediation:
            'Ensure all TaskResult objects include required ISO timestamps and enum values',
    };
}
```

**Verification:**

```bash
npm run test -- \
  src/alien-infrastructure/validation/checks/compliance/__tests__/schema-validation-check.test.ts
```

---

## Implementation Steps

### Step 1: Code Changes (4 hours)

```bash
# Create improved validation checks
touch src/server/compliance/gdpr-retention-policy.ts
touch src/alien-infrastructure/mitigations/RISK-003-validation-compliance.md

# Update validation pipeline to use new checks
npm run build
npm run typecheck
```

### Step 2: Unit Tests (2 hours)

```bash
# Write tests for each check
npm run test -- --testPathPattern=compliance

# Verify 100% pass rate
npm run test src/server/compliance/__tests__/*.test.ts
```

### Step 3: Integration Test Validation (1 hour)

```bash
# Re-run Phase 8 with fixed checks
npm run integration-test

# Expected: VAL-PII-001, VAL-GDPR-001, VAL-SCHEMA-001 → PASS
```

---

## Deployment Checklist

- [ ] PII redaction patterns updated (enhanced regex)
- [ ] GDPR retention policy implemented (daily enforcement)
- [ ] Schema validation enforced (Ajv strict mode)
- [ ] Unit tests pass (3/3 validation checks)
- [ ] Phase 8 re-run: All 21 checks pass
- [ ] Code review: SecurityAgent approval
- [ ] Merge: Deploy fixes to main branch
- [ ] Monitor: Alert if any check fails post-deployment

---

## Success Metrics

| Check          | Current | Target  | Owner            |
| -------------- | ------- | ------- | ---------------- |
| VAL-PII-001    | ❌ FAIL | ✅ PASS | SecurityAgent    |
| VAL-GDPR-001   | ❌ FAIL | ✅ PASS | ComplianceAgent  |
| VAL-SCHEMA-001 | ❌ FAIL | ✅ PASS | EngineeringAgent |

---

## Owner Sign-off

**SecurityAgent Approval:** Pending (estimated 2026-04-09)  
**Estimated Completion:** 1–2 days  
**Risk Reduction:** 3 compliance failures → 0 (100% PASS)
