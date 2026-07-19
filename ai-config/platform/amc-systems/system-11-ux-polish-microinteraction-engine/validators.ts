import { isRecord, validateMetadataContract } from '../shared/contracts';
import type { SystemMetadata, ValidationResult } from '../shared/types';

export interface UxInput {
    focusVisible: boolean;
    reducedMotionParity: boolean;
    minContrastRatio: number;
    spacingScale: 4 | 8;
    ctaCount: number;
    microinteractionDurationsMs: number[];
}

export function parseUxInput(input: unknown): ValidationResult & { parsed?: UxInput } {
    if (!isRecord(input)) {
        return { valid: false, issues: ['System 11 input must be an object'] };
    }

    const issues: string[] = [];

    if (typeof input.focusVisible !== 'boolean') {
        issues.push('focusVisible must be boolean');
    }
    if (typeof input.reducedMotionParity !== 'boolean') {
        issues.push('reducedMotionParity must be boolean');
    }
    if (typeof input.minContrastRatio !== 'number' || Number.isNaN(input.minContrastRatio)) {
        issues.push('minContrastRatio must be a finite number');
    }
    if (input.spacingScale !== 4 && input.spacingScale !== 8) {
        issues.push('spacingScale must be 4 or 8');
    }
    if (
        typeof input.ctaCount !== 'number' ||
        !Number.isInteger(input.ctaCount) ||
        input.ctaCount < 1
    ) {
        issues.push('ctaCount must be an integer >= 1');
    }
    if (
        !Array.isArray(input.microinteractionDurationsMs) ||
        input.microinteractionDurationsMs.some((value) => typeof value !== 'number' || value <= 0)
    ) {
        issues.push('microinteractionDurationsMs must be an array of positive numbers');
    }

    if (issues.length > 0) {
        return { valid: false, issues };
    }

    const typedInput = input as {
        focusVisible: boolean;
        reducedMotionParity: boolean;
        minContrastRatio: number;
        spacingScale: 4 | 8;
        ctaCount: number;
        microinteractionDurationsMs: number[];
    };

    const parsed: UxInput = {
        focusVisible: typedInput.focusVisible,
        reducedMotionParity: typedInput.reducedMotionParity,
        minContrastRatio: typedInput.minContrastRatio,
        spacingScale: typedInput.spacingScale,
        ctaCount: typedInput.ctaCount,
        microinteractionDurationsMs: typedInput.microinteractionDurationsMs,
    };

    return {
        valid: true,
        issues: [],
        parsed,
    };
}

export function evaluateUxPolish(input: UxInput): ValidationResult {
    const issues: string[] = [];

    if (!input.focusVisible) {
        issues.push('Visible keyboard focus is required for premium accessibility');
    }
    if (!input.reducedMotionParity) {
        issues.push('Reduced-motion parity is required');
    }
    if (input.minContrastRatio < 7) {
        issues.push(`Contrast ratio ${input.minContrastRatio.toFixed(2)} is below AAA target 7.00`);
    }

    const maxDuration = Math.max(...input.microinteractionDurationsMs);
    if (maxDuration > 400) {
        issues.push(`Microinteraction duration ${maxDuration}ms exceeds 400ms polish threshold`);
    }

    if (input.ctaCount > 5) {
        issues.push('CTA density too high; keep CTA count at or below 5 to preserve clarity');
    }

    return {
        valid: issues.length === 0,
        issues,
        details: {
            spacingScale: input.spacingScale,
            maxDurationMs: maxDuration,
            ctaCount: input.ctaCount,
        },
    };
}

export function validateSystemMetadata(metadata: SystemMetadata): ValidationResult {
    return validateMetadataContract(metadata);
}
