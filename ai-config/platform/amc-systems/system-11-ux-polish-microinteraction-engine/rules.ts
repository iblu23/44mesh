import type { EnforcementResult, SystemMetadata, ValidationResult } from '../shared/types';
import { evaluateUxPolish, parseUxInput, validateSystemMetadata } from './validators';

export const metadata: SystemMetadata = {
    id: 'system-11-ux-polish-microinteraction-engine',
    name: 'UX Polish and Microinteraction Engine',
    priority: 11,
    dependencies: ['system-10-core-web-vitals-performance-optimizer'],
};

export function validate(input: unknown, _context?: unknown): ValidationResult {
    const issues: string[] = [];
    const parsed = parseUxInput(input);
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

    const polish = evaluateUxPolish(parsed.parsed);
    const polishDetails = (polish.details ?? {}) as Record<string, unknown>;
    return {
        valid: polish.valid,
        issues: polish.issues,
        details: {
            systemId: metadata.id,
            ...polishDetails,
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

    return {
        ok: true,
        details: {
            systemId: metadata.id,
            action: 'approve-ux-polish-bundle',
            ...(validation.details ?? {}),
        },
    };
}
