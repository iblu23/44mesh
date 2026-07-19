import { resolveAction } from './actionRegistry';
import { validateDag } from './planner';
import { ResourceManager } from './resourceManager';
import type {
    DagDefinition,
    DagNode,
    ExecuteParallelOptions,
    ExecutionOutput,
    ExecutionTraceEvent,
    NodeExecutionResult,
    NodeFailure,
    NodeTiming,
} from './types';

interface RunningTask {
    node: DagNode;
    promise: Promise<
        { ok: true; value: unknown; attempts: number } | { ok: false; error: NodeFailure }
    >;
    startedAtMs: number;
}

function nowMs(): number {
    return Date.now();
}

function sleep(ms: number): Promise<void> {
    return new Promise((resolve) => setTimeout(resolve, ms));
}

function stableNodeSort(a: DagNode, b: DagNode): number {
    return a.id.localeCompare(b.id);
}

function defaultFailure(
    code: string,
    message: string,
    attempts: number,
    cause?: string
): NodeFailure {
    return { code, message, attempts, cause };
}

function createTimeoutPromise(ms: number): Promise<never> {
    return new Promise((_, reject) => {
        setTimeout(() => reject(new Error(`timeout:${ms}`)), ms);
    });
}

function listDescendants(nodesById: Map<string, DagNode>, startId: string): string[] {
    const descendants: string[] = [];
    const queue = [startId];

    while (queue.length > 0) {
        const current = queue.shift() as string;
        for (const [nodeId, node] of nodesById.entries()) {
            if (node.depends_on.includes(current) && !descendants.includes(nodeId)) {
                descendants.push(nodeId);
                queue.push(nodeId);
            }
        }
    }

    return descendants;
}

async function runNodeWithRetries(
    node: DagNode,
    timeoutMs: number,
    attempts: number,
    backoffMs: number,
    results: Record<string, NodeExecutionResult>,
    metadata?: Record<string, unknown>,
    randomSeed?: number
): Promise<{ ok: true; value: unknown; attempts: number } | { ok: false; error: NodeFailure }> {
    let attempt = 0;

    while (attempt <= attempts) {
        attempt += 1;
        try {
            const action = resolveAction(node.action);
            const actionPromise = Promise.resolve(
                action({
                    nodeId: node.id,
                    args: node.args,
                    kwargs: node.kwargs,
                    upstreamResults: results,
                    metadata,
                    seed: randomSeed,
                })
            );
            const value = await Promise.race([actionPromise, createTimeoutPromise(timeoutMs)]);
            return { ok: true, value, attempts: attempt };
        } catch (error) {
            if (attempt > attempts) {
                return {
                    ok: false,
                    error: defaultFailure(
                        'NODE_EXECUTION_FAILED',
                        `Node ${node.id} failed after ${attempt} attempt(s)`,
                        attempt,
                        error instanceof Error ? error.message : String(error)
                    ),
                };
            }
            await sleep(backoffMs * attempt);
        }
    }

    return {
        ok: false,
        error: defaultFailure(
            'NODE_EXECUTION_FAILED',
            `Node ${node.id} failed unexpectedly`,
            attempt
        ),
    };
}

export async function executeParallel(
    dag: DagDefinition,
    limit?: number,
    options: ExecuteParallelOptions = {}
): Promise<ExecutionOutput> {
    // Determine effective parallelism: use provided limit or auto-detect based on hardware.
    // This removes the previous hard-coded default of 4.
    const SAFETY_MAX = 128;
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
    const effectiveLimit = Math.max(1, Math.min(limit ?? DEFAULT_LIMIT, SAFETY_MAX));
    const validation = validateDag(dag);
    if (!validation.valid || !validation.normalized) {
        throw new Error(`Invalid DAG: ${validation.errors.join('; ')}`);
    }

    const nodes = [...validation.normalized.nodes].sort(stableNodeSort);
    const nodesById = new Map(nodes.map((node) => [node.id, node]));
    const inDegree = new Map<string, number>();
    const dependents = new Map<string, string[]>();

    for (const node of nodes) {
        inDegree.set(node.id, node.depends_on.length);
        dependents.set(node.id, []);
    }
    for (const node of nodes) {
        for (const dep of node.depends_on) {
            const row = dependents.get(dep) ?? [];
            row.push(node.id);
            dependents.set(dep, row);
        }
    }

    const resourceNames = [...new Set(nodes.flatMap((node) => Object.keys(node.resources ?? {})))];
    const resourceManager = new ResourceManager(resourceNames);

    const trace: ExecutionTraceEvent[] = [];
    const results: Record<string, NodeExecutionResult> = {};
    const failures: Record<string, NodeFailure> = {};
    const timings: Record<string, NodeTiming> = {};
    const running = new Map<string, RunningTask>();
    const pending = new Set(nodes.map((node) => node.id));
    const ready = nodes.filter((node) => node.depends_on.length === 0);

    const metrics = {
        dagId:
            typeof validation.normalized.metadata?.dagId === 'string'
                ? validation.normalized.metadata.dagId
                : undefined,
        startedAtMs: nowMs(),
        maxConcurrencyObserved: 0,
        nodeTimings: timings,
    };

    for (const node of nodes) {
        timings[node.id] = {
            nodeId: node.id,
            queueWaitMs: 0,
            runtimeMs: 0,
            blockedMs: 0,
        };
    }

    const blockedStart = new Map<string, number>();

    while (pending.size > 0 || running.size > 0) {
        ready.sort(stableNodeSort);

        let scheduledInTick = false;

        for (const node of [...ready]) {
            if (running.size >= effectiveLimit) {
                break;
            }
            if (!pending.has(node.id)) {
                continue;
            }

            const acquisition = resourceManager.tryAcquire(node);
            if (!acquisition.acquired) {
                if (!blockedStart.has(node.id)) {
                    blockedStart.set(node.id, nowMs());
                }
                trace.push({
                    type: 'resource-blocked',
                    nodeId: node.id,
                    atMs: nowMs(),
                    detail: { blockedBy: acquisition.blocked },
                });
                continue;
            }

            const blockedSince = blockedStart.get(node.id);
            if (typeof blockedSince === 'number') {
                timings[node.id].blockedMs += nowMs() - blockedSince;
                blockedStart.delete(node.id);
            }

            const timeoutMs = node.timeout_ms ?? options.defaultTimeoutMs ?? 30000;
            const retryAttempts = node.retry?.attempts ?? options.retryPolicy?.attempts ?? 0;
            const retryBackoff = node.retry?.backoff_ms ?? options.retryPolicy?.backoffMs ?? 200;

            const startedAt = nowMs();
            timings[node.id].startedAtMs = startedAt;
            timings[node.id].queueWaitMs = startedAt - metrics.startedAtMs;

            trace.push({ type: 'scheduled', nodeId: node.id, atMs: startedAt });
            trace.push({ type: 'started', nodeId: node.id, atMs: startedAt });

            const runPromise = runNodeWithRetries(
                node,
                timeoutMs,
                retryAttempts,
                retryBackoff,
                results,
                validation.normalized.metadata,
                options.randomSeed
            );

            running.set(node.id, {
                node,
                promise: runPromise,
                startedAtMs: startedAt,
            });
            ready.splice(
                ready.findIndex((candidate) => candidate.id === node.id),
                1
            );
            scheduledInTick = true;
            metrics.maxConcurrencyObserved = Math.max(metrics.maxConcurrencyObserved, running.size);
        }

        if (running.size === 0 && !scheduledInTick) {
            const remaining = [...pending].filter((id) => !results[id]);
            if (remaining.length > 0) {
                for (const nodeId of remaining) {
                    if (!results[nodeId]) {
                        const failure = defaultFailure(
                            'DEADLOCK_OR_BLOCKED',
                            `Node ${nodeId} is blocked due to unresolved dependencies or resources`,
                            0
                        );
                        failures[nodeId] = failure;
                        results[nodeId] = { status: 'failed', error: failure };
                        trace.push({
                            type: 'failed',
                            nodeId,
                            atMs: nowMs(),
                            detail: { code: failure.code },
                        });
                    }
                    pending.delete(nodeId);
                }
            }
            break;
        }

        if (running.size === 0) {
            continue;
        }

        const race = Promise.race(
            [...running.values()].map(async (task) => ({
                nodeId: task.node.id,
                outcome: await task.promise,
            }))
        );

        const { nodeId, outcome } = await race;
        const runningTask = running.get(nodeId);
        if (!runningTask) {
            continue;
        }

        running.delete(nodeId);
        resourceManager.release(runningTask.node);

        const endedAt = nowMs();
        timings[nodeId].endedAtMs = endedAt;
        timings[nodeId].runtimeMs = endedAt - runningTask.startedAtMs;

        if (outcome.ok) {
            results[nodeId] = {
                status: 'success',
                value: outcome.value,
                attempts: outcome.attempts,
                deterministic: runningTask.node.deterministic ?? true,
            };
            trace.push({
                type: 'completed',
                nodeId,
                atMs: endedAt,
                detail: { attempts: outcome.attempts },
            });

            for (const dependentId of dependents.get(nodeId) ?? []) {
                const current = (inDegree.get(dependentId) ?? 1) - 1;
                inDegree.set(dependentId, current);
                if (current === 0) {
                    const dependentNode = nodesById.get(dependentId);
                    if (dependentNode && pending.has(dependentId)) {
                        ready.push(dependentNode);
                    }
                }
            }
        } else {
            results[nodeId] = { status: 'failed', error: outcome.error };
            failures[nodeId] = outcome.error;
            trace.push({
                type: 'failed',
                nodeId,
                atMs: endedAt,
                detail: { code: outcome.error.code },
            });

            const failFast = options.failFast ?? true;
            if (failFast) {
                for (const descendant of listDescendants(nodesById, nodeId)) {
                    if (!pending.has(descendant) || results[descendant]) {
                        continue;
                    }
                    results[descendant] = {
                        status: 'skipped',
                        reason: `Dependency ${nodeId} failed`,
                    };
                    trace.push({
                        type: 'skipped',
                        nodeId: descendant,
                        atMs: nowMs(),
                        detail: { dependency: nodeId },
                    });
                    pending.delete(descendant);
                    const index = ready.findIndex((candidate) => candidate.id === descendant);
                    if (index >= 0) {
                        ready.splice(index, 1);
                    }
                }
            }
        }

        pending.delete(nodeId);
    }

    const endedAtMs = nowMs();
    return {
        results,
        failures,
        trace,
        metrics: {
            ...metrics,
            endedAtMs,
            totalWallClockMs: endedAtMs - metrics.startedAtMs,
        },
    };
}
