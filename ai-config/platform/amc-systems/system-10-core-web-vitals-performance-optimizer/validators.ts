import { isRecord, validateMetadataContract } from '../shared/contracts';
import type { SystemMetadata, ValidationResult } from '../shared/types';

export interface PerformanceBudgets {
    lcpMs: number;
    inpMs: number;
    cls: number;
    ttfbMs: number;
}

export interface PerformanceInput {
    lcpMs: number;
    inpMs: number;
    cls: number;
    ttfbMs: number;
    bundleKb?: number;
    imageOptimizationEnabled?: boolean;
    cacheHitRate?: number;
}

export const DEFAULT_BUDGETS: PerformanceBudgets = {
    lcpMs: 1800,
    inpMs: 200,
    cls: 0.1,
    ttfbMs: 800,
};

export function parsePerformanceInput(
    input: unknown
): ValidationResult & { parsed?: PerformanceInput } {
    if (!isRecord(input)) {
        return { valid: false, issues: ['System 10 input must be an object'] };
    }

    const required = ['lcpMs', 'inpMs', 'cls', 'ttfbMs'] as const;
    const issues: string[] = [];

    for (const key of required) {
        if (typeof input[key] !== 'number' || Number.isNaN(input[key])) {
            issues.push(`${key} must be a finite number`);
        }
    }

    if (
        typeof input.bundleKb !== 'undefined' &&
        (typeof input.bundleKb !== 'number' || input.bundleKb <= 0)
    ) {
        issues.push('bundleKb must be a positive number when provided');
    }

    if (
        typeof input.cacheHitRate !== 'undefined' &&
        (typeof input.cacheHitRate !== 'number' || input.cacheHitRate < 0 || input.cacheHitRate > 1)
    ) {
        issues.push('cacheHitRate must be in the range 0..1 when provided');
    }

    if (
        typeof input.imageOptimizationEnabled !== 'undefined' &&
        typeof input.imageOptimizationEnabled !== 'boolean'
    ) {
        issues.push('imageOptimizationEnabled must be boolean when provided');
    }

    if (issues.length > 0) {
        return { valid: false, issues };
    }

    const typedInput = input as {
        lcpMs: number;
        inpMs: number;
        cls: number;
        ttfbMs: number;
        bundleKb?: number;
        imageOptimizationEnabled?: boolean;
        cacheHitRate?: number;
    };

    const parsed: PerformanceInput = {
        lcpMs: typedInput.lcpMs,
        inpMs: typedInput.inpMs,
        cls: typedInput.cls,
        ttfbMs: typedInput.ttfbMs,
        bundleKb: typeof typedInput.bundleKb === 'number' ? typedInput.bundleKb : undefined,
        imageOptimizationEnabled:
            typeof typedInput.imageOptimizationEnabled === 'boolean'
                ? typedInput.imageOptimizationEnabled
                : undefined,
        cacheHitRate:
            typeof typedInput.cacheHitRate === 'number' ? typedInput.cacheHitRate : undefined,
    };

    return { valid: true, parsed, issues: [] };
}

export function evaluateBudgets(
    metrics: PerformanceInput,
    budgets: PerformanceBudgets
): ValidationResult {
    const issues: string[] = [];

    if (metrics.lcpMs > budgets.lcpMs) {
        issues.push(`LCP ${metrics.lcpMs}ms exceeds budget ${budgets.lcpMs}ms`);
    }
    if (metrics.inpMs > budgets.inpMs) {
        issues.push(`INP ${metrics.inpMs}ms exceeds budget ${budgets.inpMs}ms`);
    }
    if (metrics.cls > budgets.cls) {
        issues.push(`CLS ${metrics.cls.toFixed(3)} exceeds budget ${budgets.cls.toFixed(3)}`);
    }
    if (metrics.ttfbMs > budgets.ttfbMs) {
        issues.push(`TTFB ${metrics.ttfbMs}ms exceeds budget ${budgets.ttfbMs}ms`);
    }

    return {
        valid: issues.length === 0,
        issues,
        details: {
            metrics,
            budgets,
        },
    };
}

export function validateSystemMetadata(metadata: SystemMetadata): ValidationResult {
    return validateMetadataContract(metadata);
}
