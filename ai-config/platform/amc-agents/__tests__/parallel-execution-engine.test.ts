import { describe, expect, it } from 'vitest';

import {
    clearActionRegistry,
    executeParallel,
    registerActions,
    type DagDefinition,
    validateDag,
} from '../core/ParallelExecutionEngine';

function sleep(ms: number): Promise<void> {
    return new Promise((resolve) => setTimeout(resolve, ms));
}

describe('ParallelExecutionEngine', () => {
    it('validates acyclic DAGs and rejects cycles', () => {
        const validDag: DagDefinition = {
            nodes: [
                { id: 'A', action: 'noop', args: [], kwargs: {}, depends_on: [] },
                { id: 'B', action: 'noop', args: [], kwargs: {}, depends_on: ['A'] },
            ],
        };

        const cycleDag: DagDefinition = {
            nodes: [
                { id: 'A', action: 'noop', args: [], kwargs: {}, depends_on: ['B'] },
                { id: 'B', action: 'noop', args: [], kwargs: {}, depends_on: ['A'] },
            ],
        };

        expect(validateDag(validDag).valid).toBe(true);
        expect(validateDag(cycleDag).valid).toBe(false);
    });

    it('executes independent nodes in parallel with max limit 4', async () => {
        clearActionRegistry();

        let current = 0;
        let observedMax = 0;

        registerActions({
            slow: async () => {
                current += 1;
                observedMax = Math.max(observedMax, current);
                await sleep(25);
                current -= 1;
                return 'ok';
            },
        });

        const dag: DagDefinition = {
            nodes: [
                { id: 'A', action: 'slow', args: [], kwargs: {}, depends_on: [] },
                { id: 'B', action: 'slow', args: [], kwargs: {}, depends_on: [] },
                { id: 'C', action: 'slow', args: [], kwargs: {}, depends_on: [] },
                { id: 'D', action: 'slow', args: [], kwargs: {}, depends_on: [] },
                { id: 'E', action: 'slow', args: [], kwargs: {}, depends_on: [] },
            ],
        };

        const output = await executeParallel(dag, 4, { failFast: true });
        expect(Object.values(output.results).every((result) => result.status === 'success')).toBe(
            true
        );
        expect(observedMax).toBeLessThanOrEqual(4);
        expect(output.metrics.maxConcurrencyObserved).toBeLessThanOrEqual(4);
    });

    it('propagates failure to descendants in fail-fast mode', async () => {
        clearActionRegistry();
        registerActions({
            boom: async () => {
                throw new Error('kaboom');
            },
            noop: async () => 'ok',
        });

        const dag: DagDefinition = {
            nodes: [
                { id: 'A', action: 'boom', args: [], kwargs: {}, depends_on: [] },
                { id: 'B', action: 'noop', args: [], kwargs: {}, depends_on: ['A'] },
            ],
        };

        const output = await executeParallel(dag, 4, { failFast: true });
        expect(output.results.A.status).toBe('failed');
        expect(output.results.B.status).toBe('skipped');
    });

    it('enforces timeout per node', async () => {
        clearActionRegistry();
        registerActions({
            never: async () => {
                await sleep(100);
                return 'late';
            },
        });

        const dag: DagDefinition = {
            nodes: [
                {
                    id: 'A',
                    action: 'never',
                    args: [],
                    kwargs: {},
                    depends_on: [],
                    timeout_ms: 10,
                },
            ],
        };

        const output = await executeParallel(dag, 4, { failFast: true });
        expect(output.results.A.status).toBe('failed');
        if (output.results.A.status === 'failed') {
            expect(output.results.A.error.cause?.includes('timeout')).toBe(true);
        }
    });

    it('detects blocked deadlock-like state when dependency failures leave pending nodes', async () => {
        clearActionRegistry();
        registerActions({
            boom: async () => {
                throw new Error('boom');
            },
            noop: async () => 'ok',
        });

        const dag: DagDefinition = {
            nodes: [
                {
                    id: 'A',
                    action: 'boom',
                    args: [],
                    kwargs: {},
                    depends_on: [],
                },
                {
                    id: 'B',
                    action: 'noop',
                    args: [],
                    kwargs: {},
                    depends_on: ['A'],
                },
            ],
        };

        const output = await executeParallel(dag, 4, { failFast: false });
        expect(output.results.A.status).toBe('failed');
        expect(output.results.B.status).toBe('failed');
        if (output.results.B.status === 'failed') {
            expect(output.results.B.error.code).toBe('DEADLOCK_OR_BLOCKED');
        }
    });
});
