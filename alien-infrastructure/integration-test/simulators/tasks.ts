/**
 * Deterministic task simulators for UI, API, and SEO workloads
 *
 * All simulators use fixed seeds and generate deterministic latency, failures, and resource usage.
 * No external API calls; all behavior is synthetic and reproducible.
 */

import type { APITaskPayload, TaskConfig, TaskResult, RoutingDecision } from '../types';

/** Seeded pseudorandom number generator for determinism */
class SeededRandom {
    private seed: number;

    constructor(seed: number) {
        this.seed = seed;
    }

    next(): number {
        this.seed = (this.seed * 9301 + 49297) % 233280;
        return this.seed / 233280;
    }

    nextGaussian(): number {
        const u1 = this.next();
        const u2 = this.next();
        // Box-Muller transform
        return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
    }

    nextInt(max: number): number {
        return Math.floor(this.next() * max);
    }
}

/** Simulate task routing decision based on config */
function routeTask(seed: number): RoutingDecision {
    const rng = new SeededRandom(seed);
    const roll = rng.next();

    if (roll < 0.7) return 'direct';
    if (roll < 0.85) return 'queue';
    if (roll < 0.95) return 'retry';
    if (roll < 0.99) return 'fallback';
    return 'circuit_break';
}

/** Select agent based on task type and routing */
function assignAgent(taskType: string, _routing: RoutingDecision): string {
    const agents: Record<string, string[]> = {
        ui: ['DesignAgent', 'UIFigmaAgent', 'MicrointeractionOptimizer'],
        api: ['EngineeringAgent', 'SecurityAgent', 'PerformanceAgent'],
        seo: ['KeywordStrategist', 'ContentOptimizer', 'TechnicalSEOAuditor'],
    };

    const candidates = agents[taskType] || ['ALIEN'];
    const seeds = taskType === 'ui' ? 42 : taskType === 'api' ? 314 : 271;
    const rng = new SeededRandom(seeds);
    return candidates[rng.nextInt(candidates.length)];
}

/** Load systems based on task type and agent */
function loadSystems(_taskType: string, agent: string): string[] {
    const systemSets: Record<string, string[]> = {
        DesignAgent: ['System 11', 'System 16', 'System 17'], // UX Polish, Brand Consistency, Accessibility
        UIFigmaAgent: ['System 14', 'System 15', 'System 16'], // Structured Data, Internal Linking, Brand
        MicrointeractionOptimizer: ['System 11', 'System 18'], // UX Polish, Analytics
        EngineeringAgent: ['System 1', 'System 3', 'System 10'], // Secure Actions, Upgrade, Performance
        SecurityAgent: ['System 8', 'System 6', 'System 7'], // Security, Templating, Memory
        PerformanceAgent: ['System 10', 'System 4', 'System 5'], // Performance, Optimize, Validate
        KeywordStrategist: ['System 9', 'System 14', 'System 15'], // SEO, Schema, Links
        ContentOptimizer: ['System 9', 'System 13', 'System 14'], // SEO, Content Quality, Schema
        TechnicalSEOAuditor: ['System 9', 'System 10', 'System 15'], // SEO, Performance, Links
        ALIEN: ['System 1', 'System 2', 'System 3', 'System 4', 'System 5', 'System 6'], // Default: broad load
    };

    return systemSets[agent] || ['System 1', 'System 5'];
}

/** Generate latency with optional outliers using Box-Muller */
function generateLatency(config: TaskConfig, seed: number): number {
    const rng = new SeededRandom(seed);
    const gaussian = rng.nextGaussian();
    const latency = Math.max(10, config.latency_mean_ms + gaussian * config.latency_stddev_ms);

    // Rare outliers (5% of tasks)
    if (rng.next() < 0.05) {
        return latency * 10;
    }

    return Math.round(latency);
}

/** Yield to simulate async work */
async function simulateWork(delayMs: number): Promise<void> {
    return new Promise((resolve) => setTimeout(resolve, Math.max(0, delayMs)));
}

/**
 * Simulate a UI task (component rendering, animation performance, viewport timing)
 */
export async function simulateUITask(config: TaskConfig): Promise<TaskResult> {
    const startedAt = new Date();
    const started_at_iso = startedAt.toISOString();
    const routing = routeTask(config.deterministic_seed);
    const agent = assignAgent('ui', routing);
    const systems = loadSystems('ui', agent);

    const latency = generateLatency(config, config.deterministic_seed + 1000);
    await simulateWork(Math.min(latency, 500)); // Cap simulation time

    const rng = new SeededRandom(config.deterministic_seed + 2000);
    const failureRoll = rng.next();
    const failed = failureRoll < config.failure_rate;

    const endedAt = new Date();
    const ended_at_iso = endedAt.toISOString();
    const duration_ms = endedAt.getTime() - startedAt.getTime();

    return {
        task_id: config.task_id,
        task_type: 'ui',
        status: failed ? 'failed' : 'passed',
        started_at_iso,
        ended_at_iso,
        duration_ms,
        latency_ms: latency,
        resource_usage: {
            memory_mb: Math.round(50 + rng.nextGaussian() * 10),
            cpu_percent: Math.round(Math.max(10, 30 + rng.nextGaussian() * 8)),
        },
        routing_decision: routing,
        agent_assigned: agent,
        system_loaded: systems,
        error_code: failed ? 'RENDER_TIMEOUT' : undefined,
        error_message: failed ? 'Component animation exceeded LCP budget during render' : undefined,
        retries: rng.nextInt(3),
        idempotent: true,
    };
}

/**
 * Simulate an API task (authentication, request validation, response)
 */
export async function simulateAPITask(config: TaskConfig): Promise<TaskResult> {
    const startedAt = new Date();
    const started_at_iso = startedAt.toISOString();
    const payload = config.payload as unknown as APITaskPayload;
    const routing = routeTask(config.deterministic_seed);
    const agent = assignAgent('api', routing);
    const systems = loadSystems('api', agent);

    const latency = generateLatency(config, config.deterministic_seed + 3000);
    await simulateWork(Math.min(latency, 500));

    const rng = new SeededRandom(config.deterministic_seed + 4000);
    const failureRoll = rng.next();
    const failed = failureRoll < config.failure_rate;

    const endedAt = new Date();
    const ended_at_iso = endedAt.toISOString();
    const duration_ms = endedAt.getTime() - startedAt.getTime();

    return {
        task_id: config.task_id,
        task_type: 'api',
        status: failed ? 'failed' : 'passed',
        started_at_iso,
        ended_at_iso,
        duration_ms,
        latency_ms: latency,
        resource_usage: {
            memory_mb: Math.round(80 + rng.nextGaussian() * 15),
            cpu_percent: Math.round(Math.max(5, 40 + rng.nextGaussian() * 10)),
        },
        routing_decision: routing,
        agent_assigned: agent,
        system_loaded: systems,
        error_code: failed ? 'AUTH_FAILURE' : undefined,
        error_message: failed ? 'JWT token verification failed or expired' : undefined,
        retries: rng.nextInt(2),
        idempotent: payload.method !== 'POST' && payload.method !== 'DELETE',
    };
}

/**
 * Simulate an SEO task (crawl, content indexation, schema validation)
 */
export async function simulateSEOTask(config: TaskConfig): Promise<TaskResult> {
    const startedAt = new Date();
    const started_at_iso = startedAt.toISOString();
    const routing = routeTask(config.deterministic_seed);
    const agent = assignAgent('seo', routing);
    const systems = loadSystems('seo', agent);

    const latency = generateLatency(config, config.deterministic_seed + 5000);
    await simulateWork(Math.min(latency, 500));

    const rng = new SeededRandom(config.deterministic_seed + 6000);
    const failureRoll = rng.next();
    const failed = failureRoll < config.failure_rate;

    const endedAt = new Date();
    const ended_at_iso = endedAt.toISOString();
    const duration_ms = endedAt.getTime() - startedAt.getTime();

    return {
        task_id: config.task_id,
        task_type: 'seo',
        status: failed ? 'failed' : 'passed',
        started_at_iso,
        ended_at_iso,
        duration_ms,
        latency_ms: latency,
        resource_usage: {
            memory_mb: Math.round(120 + rng.nextGaussian() * 20),
            cpu_percent: Math.round(Math.max(15, 50 + rng.nextGaussian() * 12)),
        },
        routing_decision: routing,
        agent_assigned: agent,
        system_loaded: systems,
        error_code: failed ? 'CRAWL_BLOCKED' : undefined,
        error_message: failed
            ? 'robots.txt disallows crawl path or crawl depth exceeded'
            : undefined,
        retries: rng.nextInt(2),
        idempotent: true,
    };
}

/**
 * Execute a task based on its type
 */
export async function executeTask(config: TaskConfig): Promise<TaskResult> {
    switch (config.task_type) {
        case 'ui':
            return simulateUITask(config);
        case 'api':
            return simulateAPITask(config);
        case 'seo':
            return simulateSEOTask(config);
        default:
            throw new Error(`Unknown task type: ${config.task_type}`);
    }
}
