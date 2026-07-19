import contract from './contract.json';
import { clearActionRegistry, registerActions } from './actionRegistry';
import { executeParallel } from './engine';
import { toCanonicalDagJson, validateDag } from './planner';
import type {
    AgentManifest,
    AgentResult,
    InputContext,
    StatelessExecute,
    SystemsBinding,
} from '../../contracts/interfaces';
import type { ActionCallable, DagDefinition } from './types';

export const manifest: AgentManifest = contract as AgentManifest;

function readDagFromContext(context: InputContext): DagDefinition | null {
    const payload = context.payload as { dag?: unknown };
    if (!payload || typeof payload !== 'object' || !payload.dag) {
        return null;
    }
    return payload.dag as DagDefinition;
}

function readActionsFromDependencies(context: InputContext): Record<string, ActionCallable> {
    const dependencies = context.dependencies as { actions?: unknown } | undefined;
    if (
        !dependencies ||
        typeof dependencies.actions !== 'object' ||
        dependencies.actions === null
    ) {
        return {};
    }

    const actions = dependencies.actions as Record<string, unknown>;
    const callableEntries: Array<[string, ActionCallable]> = [];
    for (const [name, value] of Object.entries(actions)) {
        if (typeof value === 'function') {
            callableEntries.push([name, value as ActionCallable]);
        }
    }

    return Object.fromEntries(callableEntries);
}

export const execute: StatelessExecute = async (
    context: InputContext,
    systems: SystemsBinding
): Promise<AgentResult> => {
    const dag = readDagFromContext(context);
    if (!dag) {
        return {
            ok: false,
            agentId: manifest.id,
            consumedSystems: [],
            output: {},
            errors: ['Missing payload.dag in InputContext'],
        };
    }

    const dagValidation = validateDag(dag);
    if (!dagValidation.valid) {
        return {
            ok: false,
            agentId: manifest.id,
            consumedSystems: [],
            output: { errors: dagValidation.errors },
            errors: dagValidation.errors,
        };
    }

    clearActionRegistry();
    registerActions(readActionsFromDependencies(context));

    const limitRaw = (context.payload as { limit?: unknown }).limit;

    // Determine effective parallelism: use provided limit or fall back to a sensible
    // auto-detected default that scales with hardware. This removes the previous
    // artificial hard-cap of 4.
    const getDefaultParallelism = (): number => {
        try {
            // Node.js environment
            // eslint-disable-next-line @typescript-eslint/no-var-requires
            const os = require('os');
            if (os && typeof os.cpus === 'function') {
                const cpuCount = os.cpus().length;
                // For I/O-bound agent work, oversubscribe: 2x CPU, cap at 32
                return Math.min(cpuCount * 2, 32);
            }
        } catch {
            // Fall through
        }
        // Browser or unknown runtime
        return typeof navigator !== 'undefined' && navigator.hardwareConcurrency
            ? Math.min(navigator.hardwareConcurrency * 2, 32)
            : 8;
    };

    const DEFAULT_LIMIT = getDefaultParallelism();
    const SAFETY_CAP = 128; // prevent runaway allocation on huge boxes

    let limit: number;
    if (typeof limitRaw === 'number' && limitRaw > 0) {
        limit = Math.min(limitRaw, SAFETY_CAP);
    } else {
        limit = DEFAULT_LIMIT;
    }

    const run = await executeParallel(dag, limit, {
        limit,
        failFast: true,
        defaultTimeoutMs: 30000,
        retryPolicy: { attempts: 0, backoffMs: 200 },
    });

    const allowedSystems = new Set(systems.allowedSystems.map((entry) => entry.id));
    const consumedSystems = manifest.dependencies.filter((id) => allowedSystems.has(id));

    return {
        ok: true,
        agentId: manifest.id,
        consumedSystems,
        output: {
            canonicalDag: toCanonicalDagJson(dag),
            execution: run,
        },
    };
};

export { executeParallel } from './engine';
export {
    resolveAction,
    registerAction,
    registerActions,
    clearActionRegistry,
} from './actionRegistry';
export { validateDag, toCanonicalDagJson } from './planner';
export type { DagDefinition, DagNode, ExecuteParallelOptions, ExecutionOutput } from './types';
