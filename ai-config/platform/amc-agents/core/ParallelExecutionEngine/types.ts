export type ResourceAccessMode = 'read' | 'write';

export interface DagNode {
    id: string;
    action: string;
    args: unknown[];
    kwargs: Record<string, unknown>;
    depends_on: string[];
    resources?: Record<string, ResourceAccessMode>;
    deterministic?: boolean;
    timeout_ms?: number;
    retry?: {
        attempts: number;
        backoff_ms: number;
    };
}

export interface DagDefinition {
    nodes: DagNode[];
    metadata?: Record<string, unknown>;
    results?: Record<string, NodeExecutionResult>;
    failures?: Record<string, NodeFailure>;
}

export interface NodeFailure {
    code: string;
    message: string;
    attempts: number;
    cause?: string;
}

export interface NodeExecutionSuccess {
    status: 'success';
    value: unknown;
    attempts: number;
    deterministic: boolean;
}

export interface NodeExecutionFailed {
    status: 'failed';
    error: NodeFailure;
}

export interface NodeExecutionSkipped {
    status: 'skipped';
    reason: string;
}

export type NodeExecutionResult = NodeExecutionSuccess | NodeExecutionFailed | NodeExecutionSkipped;

export interface ExecutionTraceEvent {
    type:
        | 'scheduled'
        | 'started'
        | 'resource-blocked'
        | 'completed'
        | 'failed'
        | 'skipped'
        | 'timeout'
        | 'cancelled';
    nodeId: string;
    atMs: number;
    detail?: Record<string, unknown>;
}

export interface NodeTiming {
    nodeId: string;
    queueWaitMs: number;
    runtimeMs: number;
    blockedMs: number;
    startedAtMs?: number;
    endedAtMs?: number;
}

export interface ExecutionMetrics {
    dagId?: string;
    startedAtMs: number;
    endedAtMs?: number;
    totalWallClockMs?: number;
    maxConcurrencyObserved: number;
    nodeTimings: Record<string, NodeTiming>;
}

export interface ExecutionOutput {
    results: Record<string, NodeExecutionResult>;
    trace: ExecutionTraceEvent[];
    metrics: ExecutionMetrics;
    failures: Record<string, NodeFailure>;
}

export interface RetryPolicy {
    attempts: number;
    backoffMs: number;
}

export interface ExecuteParallelOptions {
    limit?: number;
    defaultTimeoutMs?: number;
    retryPolicy?: RetryPolicy;
    failFast?: boolean;
    randomSeed?: number;
}

export interface ActionContext {
    nodeId: string;
    args: unknown[];
    kwargs: Record<string, unknown>;
    upstreamResults: Record<string, NodeExecutionResult>;
    metadata?: Record<string, unknown>;
    seed?: number;
}

export type ActionCallable = (context: ActionContext) => unknown | Promise<unknown>;

export interface DagValidationResult {
    valid: boolean;
    errors: string[];
    normalized?: DagDefinition;
    topologicalOrder?: string[];
}
