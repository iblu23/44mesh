import { describe, expect, it } from 'vitest';

import { getSystemModule, loadExecutionPlan, resolveDependencyOrder } from '../loader';
import { detectCycleInMetadataMap, runReviewerValidation } from '../reviewer';

describe('System 10 - performance optimizer', () => {
    it('rejects budget violations', async () => {
        const system10 = await getSystemModule('system-10-core-web-vitals-performance-optimizer');

        const result = system10.enforce({
            lcpMs: 2300,
            inpMs: 260,
            cls: 0.14,
            ttfbMs: 900,
        });

        expect(result.ok).toBe(false);
        expect(result.errors?.length).toBeGreaterThan(0);
    });

    it('accepts compliant metrics', async () => {
        const system10 = await getSystemModule('system-10-core-web-vitals-performance-optimizer');

        const result = system10.enforce({
            lcpMs: 1500,
            inpMs: 180,
            cls: 0.08,
            ttfbMs: 600,
            bundleKb: 320,
            imageOptimizationEnabled: true,
            cacheHitRate: 0.82,
        });

        expect(result.ok).toBe(true);
    });
});

describe('System 11 - UX polish', () => {
    it('fails when AAA and focus constraints are violated', async () => {
        const system11 = await getSystemModule('system-11-ux-polish-microinteraction-engine');

        const validation = system11.validate({
            focusVisible: false,
            reducedMotionParity: true,
            minContrastRatio: 4.8,
            spacingScale: 4,
            ctaCount: 3,
            microinteractionDurationsMs: [120, 180, 220],
        });

        expect(validation.valid).toBe(false);
        expect(validation.issues?.some((issue) => issue.includes('Contrast ratio'))).toBe(true);
    });
});

describe('Loader and graph behavior', () => {
    it('loads only requested systems and dependencies', async () => {
        const modules = await loadExecutionPlan(['system-11-ux-polish-microinteraction-engine']);
        const keys = Object.keys(modules);

        expect(keys).toContain('system-10-core-web-vitals-performance-optimizer');
        expect(keys).toContain('system-11-ux-polish-microinteraction-engine');
        expect(keys).not.toContain('system-21-final-polish-orchestrator');
    });

    it('rejects unknown system IDs', async () => {
        await expect(resolveDependencyOrder(['system-99-not-real'])).rejects.toThrow(
            'Unknown system id in plan'
        );
    });

    it('detects artificial cycle graphs', () => {
        const cycle = detectCycleInMetadataMap({
            'system-a': ['system-b'],
            'system-b': ['system-c'],
            'system-c': ['system-a'],
        });

        expect(cycle).not.toBeNull();
        expect(cycle?.[0]).toBe('system-a');
    });
});

describe('Reviewer gate', () => {
    it('passes structural checks and line limits', async () => {
        const report = await runReviewerValidation();

        expect(report.pass).toBe(true);
        expect(report.details.checkedSystems).toBe(21);
        expect(report.details.maxLinesObserved).toBeLessThanOrEqual(300);
    });
});
