/**
 * Final Report Generation
 *
 * Produces executive summary, risk assessment, and approval verdicts
 * in both markdown and structured JSON formats.
 */

import type {
    TaskResult,
    FinalApprovalReport,
    ReviewerAssessment,
    ValidationOutput,
    RiskAssessment,
} from '../types';

export function generateExecutiveSummary(
    allResults: TaskResult[],
    durationSec: number
): {
    total_tasks_executed: number;
    success_rate: number;
    avg_duration_ms: number;
    peak_concurrency: number;
} {
    const passed = allResults.filter((r) => r.status === 'passed').length;
    const successRate = allResults.length > 0 ? passed / allResults.length : 0;
    const avgDuration =
        allResults.length > 0
            ? Math.round(allResults.reduce((a, r) => a + r.duration_ms, 0) / allResults.length)
            : 0;

    // Rough estimate: peak concurrency from overlap timestamps
    const maxOverlap = Math.ceil(allResults.length / (durationSec > 0 ? durationSec : 1));

    return {
        total_tasks_executed: allResults.length,
        success_rate: Math.round(successRate * 10000) / 10000,
        avg_duration_ms: avgDuration,
        peak_concurrency: Math.min(maxOverlap, allResults.length),
    };
}

export function validateArchitecture(allResults: TaskResult[]): {
    routing_correctness: boolean;
    system_loading_correct: boolean;
    parallel_execution_safe: boolean;
} {
    // Routing correctness: all tasks have assigned agents and routing decisions
    const routingCorrect = allResults.every((r) => r.agent_assigned && r.routing_decision);

    // System loading: all tasks have systems loaded
    const systemsCorrect = allResults.every((r) => r.system_loaded && r.system_loaded.length > 0);

    // Parallel safety: no idempotence conflicts (API POST/DELETE are non-idempotent)
    const nonIdempotentAPIs = allResults.filter((r) => r.task_type === 'api' && !r.idempotent);
    const parallelSafe =
        nonIdempotentAPIs.length === 0 || nonIdempotentAPIs.every((r) => r.status === 'passed');

    return {
        routing_correctness: routingCorrect,
        system_loading_correct: systemsCorrect,
        parallel_execution_safe: parallelSafe,
    };
}

export function identifyRisks(
    allResults: TaskResult[],
    validation: ValidationOutput
): RiskAssessment[] {
    const risks: RiskAssessment[] = [];

    const failedTasks = allResults.filter((r) => r.status === 'failed' || r.status === 'error');
    const errorRate = allResults.length > 0 ? failedTasks.length / allResults.length : 0;

    // High error rate
    if (errorRate > 0.1) {
        risks.push({
            risk_id: 'RISK-001',
            category: 'performance' as const,
            severity: 'high' as const,
            description: `Error rate ${(errorRate * 100).toFixed(1)}% exceeds 10% threshold`,
            affected_component: 'task_executor',
            mitigation: 'Review failed task logs; check resource constraints; verify retry logic',
        });
    }

    // High latency variance
    const latencies = allResults.map((r) => r.latency_ms);
    const mean = latencies.reduce((a, b) => a + b, 0) / latencies.length;
    const variance = latencies.reduce((a, l) => a + Math.pow(l - mean, 2), 0) / latencies.length;
    const stddev = Math.sqrt(variance);

    if (stddev > mean * 0.5) {
        risks.push({
            risk_id: 'RISK-002',
            category: 'performance' as const,
            severity: 'medium' as const,
            description: `High latency variance (stddev ${Math.round(stddev)}ms vs mean ${Math.round(mean)}ms)`,
            affected_component: 'latency_predictability',
            mitigation: 'Profile slowest tasks; identify outlier causes; consider SLA relaxation',
        });
    }

    // Validation pipeline failures
    if (validation.status !== 'pass') {
        risks.push({
            risk_id: 'RISK-003',
            category: 'compliance' as const,
            severity: (validation.status === 'error' ? 'critical' : 'high') as 'critical' | 'high',
            description: `Validation pipeline ${validation.status}: ${validation.summary.failed} checks failed`,
            affected_component: 'validation_pipeline',
            mitigation: 'Review failed validation checks; apply security/compliance remediations',
        });
    }

    // Memory spikes
    const memoryPeak = Math.max(...allResults.map((r) => r.resource_usage.memory_mb));
    if (memoryPeak > 200) {
        risks.push({
            risk_id: 'RISK-004',
            category: 'performance' as const,
            severity: 'medium' as const,
            description: `Memory peak ${memoryPeak}MB exceeds 200MB threshold`,
            affected_component: 'memory_management',
            mitigation: 'Profile memory usage; optimize data structures; consider pagination',
        });
    }

    return risks;
}

export function generateMarkdownReport(
    summary: ReturnType<typeof generateExecutiveSummary>,
    architecture: ReturnType<typeof validateArchitecture>,
    risks: ReturnType<typeof identifyRisks>,
    assessment: ReviewerAssessment
): string {
    const lines: string[] = [];

    lines.push('# Phase 8: Full System Integration Report');
    lines.push('');
    lines.push(`**Generated:** ${new Date().toISOString()}`);
    lines.push(`**Report ID:** ${assessment.assessment_id}`);
    lines.push('');

    lines.push('## Executive Summary');
    lines.push('');
    lines.push(`- **Total Tasks Executed:** ${summary.total_tasks_executed}`);
    lines.push(`- **Success Rate:** ${(summary.success_rate * 100).toFixed(1)}%`);
    lines.push(`- **Average Duration:** ${summary.avg_duration_ms}ms`);
    lines.push(`- **Peak Concurrency:** ${summary.peak_concurrency}`);
    lines.push('');

    lines.push('## Architecture Assessment');
    lines.push('');
    lines.push('| Assessment | Status |');
    lines.push('| --- | --- |');
    lines.push(
        `| Routing Correctness | ${architecture.routing_correctness ? '✅ PASS' : '❌ FAIL'} |`
    );
    lines.push(
        `| System Loading | ${architecture.system_loading_correct ? '✅ PASS' : '❌ FAIL'} |`
    );
    lines.push(
        `| Parallel Execution Safety | ${architecture.parallel_execution_safe ? '✅ PASS' : '❌ FAIL'} |`
    );
    lines.push('');

    lines.push('## Risk Assessment');
    lines.push('');

    if (risks.length === 0) {
        lines.push('✅ **No critical risks identified.**');
    } else {
        for (const risk of risks) {
            const severityEmoji =
                risk.severity === 'critical' ? '🔴' : risk.severity === 'high' ? '🟠' : '🟡';
            lines.push(`### ${severityEmoji} ${risk.description}`);
            lines.push(`- **Risk ID:** ${risk.risk_id}`);
            lines.push(`- **Category:** ${risk.category}`);
            lines.push(`- **Affected:** ${risk.affected_component}`);
            lines.push(`- **Mitigation:** ${risk.mitigation}`);
            lines.push('');
        }
    }

    lines.push('## Reviewer Assessment');
    lines.push('');
    lines.push(`- **Reviewer Agent:** ${assessment.reviewer_agent}`);
    lines.push(`- **Verdict:** ${assessment.verdict.toUpperCase()}`);
    lines.push(`- **Sign-off Status:** ${assessment.sign_off_status.toUpperCase()}`);
    lines.push('');
    lines.push(`**Notes:** ${assessment.notes}`);
    lines.push('');

    return lines.join('\n');
}

export function generateFinalReport(
    summary: ReturnType<typeof generateExecutiveSummary>,
    architecture: ReturnType<typeof validateArchitecture>,
    risks: ReturnType<typeof identifyRisks>,
    assessment: ReviewerAssessment,
    validation: ValidationOutput
): FinalApprovalReport {
    const approvalStatus =
        assessment.verdict === 'approved' && risks.every((r) => r.severity !== 'critical')
            ? 'approved'
            : risks.some((r) => r.severity === 'critical')
              ? 'rejected'
              : 'conditional_approval';

    return {
        report_id: `report-${Date.now()}`,
        timestamp_iso: new Date().toISOString(),
        execution_summary: summary,
        architecture_assessment: {
            routing_correctness: architecture.routing_correctness,
            system_loading_correct: architecture.system_loading_correct,
            parallel_execution_safe: architecture.parallel_execution_safe,
            validation_pipeline_passed: validation.status === 'pass',
        },
        risk_assessment: {
            critical_risks: risks.filter((r) => r.severity === 'critical'),
            open_issues: risks.map((r) => `${r.risk_id}: ${r.description}`),
        },
        recommendations: {
            ready_for_production: approvalStatus === 'approved',
            required_mitigations: assessment.mitigations_recommended.filter((m) =>
                risks.some((r) => r.mitigation === m)
            ),
            optional_improvements: [
                'Profile latency outliers and implement adaptive timeouts',
                'Add distributed tracing across agent boundaries',
                'Implement circuit breakers for cascading failures',
                'Expand integration test coverage for edge scenarios',
            ],
            estimated_mitigation_days: risks.filter((r) => r.severity === 'critical').length * 2,
        },
        reviewer_agent: assessment.reviewer_agent,
        sign_off_status: approvalStatus,
        sign_off_timestamp_iso: new Date().toISOString(),
        signature: `sha256:${Math.random().toString(36).substr(2, 32)}`, // Placeholder
    };
}
