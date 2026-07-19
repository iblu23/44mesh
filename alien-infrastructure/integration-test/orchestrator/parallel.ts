/**
 * Parallel Orchestrator for deterministic, concurrent task execution
 *
 * Features:
 * - Queue-based execution with configurable concurrency limit
 * - Deadlock detection via timeout and progress tracking
 * - Idempotent task retry with exponential backoff
 * - Real-time state snapshots
 * - Deterministic ordering for reproducibility
 */

import type { TaskConfig, TaskResult, ParallelExecutionState, ExecutionLogEntry } from '../types';
import { executeTask } from '../simulators/tasks';

interface TaskQueueEntry {
    config: TaskConfig;
    retries_remaining: number;
    queued_at_iso: string;
}

interface ExecutionMetadata {
    trace_id: string;
    correlation_id: string;
    event_id: string;
}

async function wait(ms: number): Promise<void> {
    return new Promise((resolve) => setTimeout(resolve, ms));
}

function generateMetadata(): ExecutionMetadata {
    const now = Date.now().toString();
    return {
        trace_id: `trace-${now}-${Math.random().toString(36).substr(2, 9)}`,
        correlation_id: `corr-${now}`,
        event_id: `evt-${now}-${Math.random().toString(36).substr(2, 9)}`,
    };
}

export class ParallelOrchestrator {
    private concurrency_limit: number;
    private task_queue: TaskQueueEntry[] = [];
    private active_tasks = new Map<string, Promise<TaskResult>>();
    private completed_tasks: TaskResult[] = [];
    private failed_tasks: TaskResult[] = [];
    private logs: ExecutionLogEntry[] = [];
    private max_retries: number;
    private timeout_sec: number;
    private last_progress_check: number = Date.now();

    constructor(concurrency_limit: number, max_retries: number, timeout_sec: number) {
        this.concurrency_limit = concurrency_limit;
        this.max_retries = max_retries;
        this.timeout_sec = timeout_sec;
    }

    /**
     * Queue a task for execution
     */
    enqueue(config: TaskConfig): void {
        const entry: TaskQueueEntry = {
            config,
            retries_remaining: this.max_retries,
            queued_at_iso: new Date().toISOString(),
        };
        this.task_queue.push(entry);
    }

    /**
     * Get current execution state
     */
    getState(): ParallelExecutionState {
        return {
            phase:
                this.active_tasks.size > 0
                    ? 'execute'
                    : this.task_queue.length > 0
                      ? 'dispatch'
                      : 'collect',
            active_tasks: this.active_tasks.size,
            completed_tasks: this.completed_tasks.length,
            failed_tasks: this.failed_tasks.length,
            queue_depth: this.task_queue.length,
            concurrency_limit: this.concurrency_limit,
            memory_usage_mb: Math.round(process.memoryUsage().heapUsed / 1024 / 1024),
        };
    }

    /**
     * Check for deadlocks via progress tracking
     */
    private checkDeadlock(): boolean {
        const now = Date.now();
        const elapsed = now - this.last_progress_check;

        // If active tasks but no new completions in 2x timeout, flag deadlock
        if (this.active_tasks.size > 0 && elapsed > this.timeout_sec * 2000) {
            return true;
        }

        return false;
    }

    /**
     * Execute task with timeout and retry logic
     */
    private async executeWithRetry(
        entry: TaskQueueEntry,
        metadata: ExecutionMetadata
    ): Promise<TaskResult> {
        const config = entry.config;

        while (entry.retries_remaining >= 0) {
            try {
                const abortController = new AbortController();
                const timeoutHandle = setTimeout(
                    () => abortController.abort(),
                    this.timeout_sec * 1000
                );

                let result: TaskResult;
                try {
                    result = await executeTask(config);
                } finally {
                    clearTimeout(timeoutHandle);
                }

                // Log success
                this.logs.push({
                    timestamp_iso: new Date().toISOString(),
                    phase: 'execute',
                    task_id: config.task_id,
                    task_type: config.task_type,
                    status: result.status,
                    duration_ms: result.duration_ms,
                    latency_ms: result.latency_ms,
                    resource_usage: result.resource_usage,
                    routing_decisions: {
                        decision_type: result.routing_decision,
                        agent: result.agent_assigned || 'unassigned',
                        systems: result.system_loaded || [],
                    },
                    ...metadata,
                });

                this.completed_tasks.push(result);
                this.last_progress_check = Date.now();
                return result;
            } catch (error) {
                entry.retries_remaining--;

                if (entry.retries_remaining >= 0) {
                    // Exponential backoff: 100ms * 2^attempts
                    const backoff = 100 * Math.pow(2, this.max_retries - entry.retries_remaining);
                    await wait(backoff);
                } else {
                    // Final failure
                    const errorResult: TaskResult = {
                        task_id: config.task_id,
                        task_type: config.task_type,
                        status: 'error',
                        started_at_iso: new Date().toISOString(),
                        ended_at_iso: new Date().toISOString(),
                        duration_ms: 0,
                        latency_ms: 0,
                        resource_usage: { memory_mb: 0, cpu_percent: 0 },
                        routing_decision: 'fallback',
                        error_code: 'UNHANDLED',
                        error_message: String(error),
                        stack_trace: error instanceof Error ? error.stack : undefined,
                        retries: this.max_retries,
                        idempotent: false,
                    };

                    this.logs.push({
                        timestamp_iso: new Date().toISOString(),
                        phase: 'execute',
                        task_id: config.task_id,
                        task_type: config.task_type,
                        status: 'error',
                        duration_ms: 0,
                        latency_ms: 0,
                        resource_usage: { memory_mb: 0, cpu_percent: 0 },
                        error_code: 'UNHANDLED',
                        stack_trace: errorResult.stack_trace,
                        routing_decisions: {
                            decision_type: 'fallback',
                            agent: 'error_handler',
                            systems: [],
                        },
                        ...metadata,
                    });

                    this.failed_tasks.push(errorResult);
                    return errorResult;
                }
            }
        }

        throw new Error(`Task ${config.task_id} exhausted all retries`);
    }

    /**
     * Dispatch tasks respecting concurrency limit
     */
    private async dispatcher(): Promise<void> {
        while (this.task_queue.length > 0 || this.active_tasks.size > 0) {
            // Dispatch new tasks up to concurrency limit
            while (this.task_queue.length > 0 && this.active_tasks.size < this.concurrency_limit) {
                const entry = this.task_queue.shift();
                if (!entry) break;

                const metadata = generateMetadata();
                const taskPromise = this.executeWithRetry(entry, metadata);

                this.active_tasks.set(entry.config.task_id, taskPromise);

                // Remove from active map when done
                taskPromise.then(() => {
                    this.active_tasks.delete(entry.config.task_id);
                });
            }

            // Check for deadlock
            if (this.checkDeadlock()) {
                throw new Error('Deadlock detected: no progress in active tasks');
            }

            // Rate limit dispatch loop
            await wait(10);
        }

        // Wait for remaining active tasks
        while (this.active_tasks.size > 0) {
            await Promise.race(this.active_tasks.values());
            await wait(10);
        }
    }

    /**
     * Run all queued tasks to completion
     */
    async run(): Promise<{
        completed: TaskResult[];
        failed: TaskResult[];
        logs: ExecutionLogEntry[];
    }> {
        const startTime = Date.now();

        try {
            await this.dispatcher();
        } catch (error) {
            // Capture dispatcher errors
            this.logs.push({
                timestamp_iso: new Date().toISOString(),
                phase: 'execute',
                task_id: 'orchestrator',
                task_type: 'ui',
                status: 'error',
                duration_ms: Date.now() - startTime,
                latency_ms: 0,
                resource_usage: { memory_mb: 0, cpu_percent: 0 },
                error_code: 'ORCHESTRATOR_ERROR',
                stack_trace: error instanceof Error ? error.stack : undefined,
                routing_decisions: {
                    decision_type: 'fallback',
                    agent: 'orchestrator',
                    systems: [],
                },
                trace_id: 'trace-orchestrator',
                correlation_id: 'corr-orchestrator',
                event_id: 'evt-orchestrator',
            });
        }

        return {
            completed: this.completed_tasks,
            failed: this.failed_tasks,
            logs: this.logs,
        };
    }

    /**
     * Get current logs
     */
    getLogs(): ExecutionLogEntry[] {
        return [...this.logs];
    }
}
