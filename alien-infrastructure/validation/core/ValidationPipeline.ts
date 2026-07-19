import fs from 'node:fs';
import path from 'node:path';

import { getDefaultChecks } from '../checks';
import { loadValidationConfig } from '../config/loader';
import type {
    CheckStatus,
    ValidationCheckDefinition,
    ValidationConfig,
    ValidationDomain,
    ValidationRunOptions,
    ValidationRunOutput,
    ValidationStageResult,
    ValidationSummary,
    ValidationTraceEvent,
} from '../contracts/types';
import { ValidationStore } from '../persistence/store';
import { digestJson, hmacSignature } from '../provenance/crypto';
import { buildHumanReport } from '../reporter/reporter';
import { createReviewerCertificate, validateReviewIndependence } from '../reviewer/reviewerAgent';
import { CheckRegistry } from './checkRegistry';
import { runChecksDeterministic, runWithTimeout } from './runtime';

function nowIso(): string {
    return new Date().toISOString();
}

function aggregateStatus(
    checkStatuses: CheckStatus[]
): Exclude<CheckStatus, 'skipped'> | 'skipped' {
    if (checkStatuses.some((status) => status === 'error')) {
        return 'error';
    }
    if (checkStatuses.some((status) => status === 'fail')) {
        return 'fail';
    }
    if (checkStatuses.every((status) => status === 'skipped')) {
        return 'skipped';
    }
    return 'pass';
}

function createRunId(seed?: string): string {
    if (seed) {
        return seed;
    }
    const stamp = new Date().toISOString().replace(/[-:.TZ]/g, '');
    return `validation-${stamp}`;
}

function summarize(
    stages: ValidationStageResult[],
    startedAt: string,
    endedAt: string
): ValidationSummary {
    const checks = stages.flatMap((stage) => stage.checks);
    const status = stages.some((stage) => stage.status === 'error')
        ? 'error'
        : stages.some((stage) => stage.status === 'fail')
          ? 'fail'
          : 'pass';

    return {
        status,
        totalChecks: checks.length,
        passed: checks.filter((check) => check.status === 'pass').length,
        failed: checks.filter((check) => check.status === 'fail').length,
        skipped: checks.filter((check) => check.status === 'skipped').length,
        errored: checks.filter((check) => check.status === 'error').length,
        startedAt,
        endedAt,
        durationMs: new Date(endedAt).getTime() - new Date(startedAt).getTime(),
    };
}

function sortDomains(config: ValidationConfig): ValidationDomain[] {
    const domains = [...config.stageOrder];
    const deps = config.stageDependencies;

    // Topological sort for dependency-aware ordering
    const sorted: ValidationDomain[] = [];
    const visited = new Set<ValidationDomain>();
    const visiting = new Set<ValidationDomain>();

    function visit(domain: ValidationDomain) {
        if (visited.has(domain)) return;
        if (visiting.has(domain)) {
            throw new Error(`Circular dependency detected in stage dependencies: ${domain}`);
        }
        visiting.add(domain);
        for (const dep of deps[domain] || []) {
            visit(dep);
        }
        visiting.delete(domain);
        visited.add(domain);
        sorted.push(domain);
    }

    for (const domain of domains) {
        visit(domain);
    }

    return sorted;
}

async function executeStage(
    stage: ValidationDomain,
    config: ValidationConfig,
    registry: CheckRegistry,
    store: ValidationStore,
    runId: string,
    dryRun: boolean,
    writeTrace: (event: ValidationTraceEvent) => void,
    _cid: string
): Promise<ValidationStageResult> {
    const stageConfig = config.stages[stage];
    const stageStartedAt = nowIso();
    writeTrace({ at: stageStartedAt, runId, type: 'stage_started', stage });

    if (!stageConfig.enabled) {
        const skippedStage: ValidationStageResult = {
            stage,
            startedAt: stageStartedAt,
            endedAt: nowIso(),
            durationMs: 0,
            status: 'skipped',
            checks: [],
        };
        store.writeJson(runId, `stages/${stage}.json`, skippedStage);
        writeTrace({
            at: skippedStage.endedAt,
            runId,
            type: 'stage_finished',
            stage,
            status: 'skipped',
        });
        return skippedStage;
    }

    const checks = registry.getByDomain(stage);
    const maxParallel = Math.max(
        1,
        Math.min(config.run.maxParallelChecks, checks.length || 1)
    );

    const checkResults = await runWithTimeout(
        runChecksDeterministic(
            checks,
            (_check) => ({
                runId,
                stageId: stage,
                config,
                dryRun,
                nowIso: nowIso(),
            }),
            maxParallel,
            config.retry.maxAttempts,
            config.retry.backoffMs
        ),
        stageConfig.timeoutMs,
        `Stage timed out: ${stage}`
    );

    checkResults.forEach((result) => {
        writeTrace({
            at: result.timestamp,
            runId,
            type: 'check_finished',
            stage,
            check: result.check_name,
            status: result.status,
            durationMs: result.duration_ms,
        });
        store.writeJson(runId, `checks/${stage}-${result.check_name}.json`, result);
    });

    const stageEndedAt = nowIso();
    const stageResult: ValidationStageResult = {
        stage,
        startedAt: stageStartedAt,
        endedAt: stageEndedAt,
        durationMs:
            new Date(stageEndedAt).getTime() - new Date(stageStartedAt).getTime(),
        status: aggregateStatus(checkResults.map((result) => result.status)),
        checks: checkResults,
    };

    store.writeJson(runId, `stages/${stage}.json`, stageResult);
    writeTrace({
        at: stageEndedAt,
        runId,
        type: 'stage_finished',
        stage,
        status: stageResult.status,
    });

    return stageResult;
}

export class ValidationPipeline {
    static async run(options: ValidationRunOptions = {}): Promise<ValidationRunOutput> {
        const config = loadValidationConfig(options.configPath);
        const dryRun = options.dryRun ?? config.run.dryRun;
        const runId = createRunId(options.runId);

        const registry = new CheckRegistry();
        getDefaultChecks().forEach((check: ValidationCheckDefinition) => registry.register(check));

        const store = new ValidationStore(config);
        store.initializeRun(runId);

        const startedAt = nowIso();
        const traceEvents: ValidationTraceEvent[] = [];

        const writeTrace = (event: ValidationTraceEvent): void => {
            traceEvents.push(event);
            store.appendTrace(runId, event);
        };

        writeTrace({
            at: startedAt,
            runId,
            type: 'run_started',
            message: 'Validation run started',
        });

        const stageResults: ValidationStageResult[] = [];

        const runMain = async (): Promise<void> => {
            const sortedStages = sortDomains(config);
            const completed = new Set<ValidationDomain>();
            const pending = new Set(sortedStages);
            const maxParallelStages = config.run.maxParallelStages;

            while (pending.size > 0) {
                // Find stages whose dependencies are all completed
                const ready = sortedStages.filter((stage) =>
                    pending.has(stage) &&
                    (config.stageDependencies[stage] || []).every((dep) => completed.has(dep))
                );

                if (ready.length === 0) {
                    throw new Error('Circular dependency or missing dependency in validation stages');
                }

                // Execute ready stages in parallel (up to maxParallelStages)
                const toExecute = ready.slice(0, maxParallelStages);
                const promises = toExecute.map((stage) =>
                    executeStage(stage, config, registry, store, runId, dryRun, writeTrace, runId)
                );

                const results = await Promise.allSettled(promises);

                for (let i = 0; i < toExecute.length; i++) {
                    const stage = toExecute[i];
                    const result = results[i];

                    if (result.status === 'fulfilled') {
                        stageResults.push(result.value);
                        completed.add(stage);
                        pending.delete(stage);
                    } else {
                        const error = result.reason;
                        console.error(`Stage ${stage} failed: ${error}`);
                        const failedStage: ValidationStageResult = {
                            stage,
                            startedAt: nowIso(),
                            endedAt: nowIso(),
                            durationMs: 0,
                            status: 'error',
                            checks: [],
                        };
                        stageResults.push(failedStage);
                        completed.add(stage);
                        pending.delete(stage);

                        if (!config.run.continueOnFailure) {
                            throw error;
                        }
                    }
                }
            }
        };

        await runWithTimeout(
            runMain(),
            config.run.globalTimeoutMs,
            'Global validation timeout exceeded'
        );

        const endedAt = nowIso();
        const summary = summarize(stageResults, startedAt, endedAt);
        writeTrace({
            at: endedAt,
            runId,
            type: 'run_finished',
            status: summary.status,
            durationMs: summary.durationMs,
        });

        const configDigest = digestJson(config);
        const chainHash = digestJson(traceEvents);
        const manifestPayload = {
            runId,
            summary,
            stageResults,
            configDigest,
            stageOrder: config.stageOrder,
            executionAgent: config.reviewer.executionAgentName,
            reviewerAgent: config.reviewer.reviewerAgentName,
            dryRun,
        };
        const manifestHash = digestJson(manifestPayload);
        const signature = hmacSignature(manifestHash, config.reviewer.signingSecret);

        const independence = validateReviewIndependence(config);
        const certificate = createReviewerCertificate(
            config,
            manifestPayload,
            independence.ok,
            independence.reason
        );

        const output: ValidationRunOutput = {
            summary,
            stages: stageResults,
            provenance: {
                runId,
                pipelineVersion: config.pipelineVersion,
                executionAgent: config.reviewer.executionAgentName,
                reviewerAgent: config.reviewer.reviewerAgentName,
                configDigest,
                stageOrder: config.stageOrder,
                environment: config.environment,
                startedAt,
                endedAt,
                chainHash,
                manifestHash,
                signature,
            },
            reviewerCertificate: certificate,
            reports: {
                machinePath: path.join(store.getRunDir(runId), 'reports', 'report.json'),
                humanPath: path.join(store.getRunDir(runId), 'reports', 'report.md'),
            },
        };

        const humanReport = buildHumanReport(output);
        store.writeJson(runId, 'reports/report.json', output);
        store.writeJson(runId, 'reports/manifest.json', manifestPayload);
        store.writeJson(runId, 'reports/reviewer-certificate.json', certificate);
        store.writeJson(runId, 'reports/provenance.json', output.provenance);
        store.writeJson(runId, 'reports/summary.json', summary);
        store.writeJson(runId, 'reports/trace-events.json', traceEvents);
        store.writeJson(runId, 'reports/human-report-lines.json', humanReport.split('\n'));

        const humanReportPath = path.join(store.getRunDir(runId), 'reports', 'report.md');
        // Preserve plain markdown output for humans while keeping JSON artifacts canonical.
        fs.writeFileSync(humanReportPath, humanReport, 'utf8');

        return output;
    }
}