import type { EnforcementResult, SystemMetadata, ValidationResult } from '../shared/types';
import {
    DEFAULT_BUDGETS,
    evaluateBudgets,
    parsePerformanceInput,
    validateSystemMetadata,
    type PerformanceBudgets,
} from './validators';

export const metadata: SystemMetadata = {
    id: 'system-10-core-web-vitals-performance-optimizer',
    name: 'Core Web Vitals and Performance Optimizer',
    priority: 10,
    dependencies: ['system-05-validation-pipeline', 'system-09-seo-intelligence-engine'],
};

function resolveBudgets(context: unknown): PerformanceBudgets {
    if (typeof context !== 'object' || context === null) {
        return DEFAULT_BUDGETS;
    }

    const maybeBudgets = (context as { budgets?: Partial<PerformanceBudgets> }).budgets;
    if (!maybeBudgets) {
        return DEFAULT_BUDGETS;
    }

    return {
        lcpMs: maybeBudgets.lcpMs ?? DEFAULT_BUDGETS.lcpMs,
        inpMs: maybeBudgets.inpMs ?? DEFAULT_BUDGETS.inpMs,
        cls: maybeBudgets.cls ?? DEFAULT_BUDGETS.cls,
        ttfbMs: maybeBudgets.ttfbMs ?? DEFAULT_BUDGETS.ttfbMs,
    };
}

export function validate(input: unknown, context?: unknown): ValidationResult {
    const issues: string[] = [];
    const parsed = parsePerformanceInput(input);
    if (!parsed.valid) {
        issues.push(...(parsed.issues ?? []));
    }

    const metadataResult = validateSystemMetadata(metadata);
    if (!metadataResult.valid) {
        issues.push(...(metadataResult.issues ?? []));
    }

    if (issues.length > 0 || !parsed.parsed) {
        return {
            valid: false,
            issues,
            details: { systemId: metadata.id },
        };
    }

    const budgetResult = evaluateBudgets(parsed.parsed, resolveBudgets(context));
    const budgetDetails = (budgetResult.details ?? {}) as Record<string, unknown>;

    return {
        valid: budgetResult.valid,
        issues: budgetResult.issues,
        details: {
            systemId: metadata.id,
            ...budgetDetails,
        },
    };
}

export function enforce(input: unknown, context?: unknown): EnforcementResult {
    const validation = validate(input, context);
    if (!validation.valid) {
        return {
            ok: false,
            errors: validation.issues,
            details: validation.details,
        };
    }

    const details = validation.details as { metrics: unknown; budgets: unknown };
    return {
        ok: true,
        details: {
            systemId: metadata.id,
            action: 'accept-performance-profile',
            metrics: details.metrics,
            budgets: details.budgets,
        },
    };
}
