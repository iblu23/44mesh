/**
 * Phase 8: Full System Integration Types
 *
 * Defines domain models for task simulation, execution, metrics, and auditable logging.
 * All structures support deterministic execution with fixed seeds and provide full traceability.
 */

export type TaskType =
    | 'ui'
    | 'api'
    | 'seo'
    // Hermes Enhancement Cluster (S32-S37)
    | 'plugin_skill'      // S34 -> S32: Plugin hooks drive skill curation
    | 'memory_context'    // S33 -> S37: FTS5 + compression + caching
    | 'mcp_routing'       // S35 -> S37: Catalog + provider resolution
    | 'cron_messaging'    // S36 -> S37: Scheduler + delivery + gateway
    | 'tool_discovery'    // S37 -> S34: AutoDiscovery + gating + RPC bridge
    | 'acp_tool'           // S37 -> S35: ACP transport + path guard + slash
    | 'full_lifecycle';   // S37 <-> all: end-to-end through every subsystem
export type TaskStatus = 'pending' | 'running' | 'passed' | 'failed' | 'timeout' | 'error';
export type RoutingDecision = 'direct' | 'queue' | 'retry' | 'fallback' | 'circuit_break';
export type ParallelPhase = 'dispatch' | 'execute' | 'collect' | 'aggregate';

/** Synthetic task configuration with deterministic seed */
export interface TaskConfig {
    task_id: string;
    task_type: TaskType;
    payload: Record<string, unknown>;
    deterministic_seed: number;
    latency_mean_ms: number;
    latency_stddev_ms: number;
    failure_rate: number;
    description?: string;
}

/** Task execution result */
export interface TaskResult {
    task_id: string;
    task_type: TaskType;
    status: TaskStatus;
    started_at_iso: string;
    ended_at_iso: string;
    duration_ms: number;
    latency_ms: number;
    resource_usage: {
        memory_mb: number;
        cpu_percent: number;
    };
    routing_decision: RoutingDecision;
    agent_assigned?: string;
    system_loaded?: string[];
    error_code?: string;
    error_message?: string;
    stack_trace?: string;
    retries: number;
    idempotent: boolean;
}

/** Structured execution log entry */
export interface ExecutionLogEntry {
    timestamp_iso: string;
    phase: ParallelPhase | 'validation' | 'review';
    task_id: string;
    task_type: TaskType;
    status: TaskStatus;
    duration_ms: number;
    latency_ms: number;
    resource_usage: {
        memory_mb: number;
        cpu_percent: number;
    };
    error_code?: string;
    stack_trace?: string;
    routing_decisions: {
        decision_type: RoutingDecision;
        agent: string;
        systems: string[];
    };
    trace_id: string;
    correlation_id: string;
    event_id: string;
}

/** Performance metrics */
export interface PerformanceMetrics {
    timestamp_iso: string;
    task_type: TaskType;
    count: number;
    throughput_per_second: number;
    latency: {
        min_ms: number;
        p50_ms: number;
        p95_ms: number;
        p99_ms: number;
        max_ms: number;
        mean_ms: number;
    };
    error_rate: number;
    resource_utilization: {
        memory_peak_mb: number;
        cpu_mean_percent: number;
    };
}

/** Parallel execution state */
export interface ParallelExecutionState {
    phase: ParallelPhase;
    active_tasks: number;
    completed_tasks: number;
    failed_tasks: number;
    queue_depth: number;
    concurrency_limit: number;
    memory_usage_mb: number;
}

/** Validation run output (from ValidationPipeline) */
export interface ValidationOutput {
    run_id: string;
    status: 'pass' | 'fail' | 'error';
    summary: {
        total_checks: number;
        passed: number;
        failed: number;
        errored: number;
    };
    duration_ms: number;
    provenance: {
        config_digest: string;
        signature: string;
    };
    reviewer_certificate?: {
        reviewer_agent: string;
        independence_verified: boolean;
        artifact_digest: string;
    };
}

/** ReviewerAgent assessment */
export interface ReviewerAssessment {
    assessment_id: string;
    timestamp_iso: string;
    reviewer_agent: string;
    verdict: 'approved' | 'rejected' | 'approved_with_notes';
    risks_identified: RiskAssessment[];
    mitigations_recommended: string[];
    sign_off_status: 'pending' | 'verified' | 'requires_escalation';
    notes: string;
    evidence: {
        execution_logs_reviewed: boolean;
        metrics_baseline_comparison: string;
        regressions_found: string[];
        corrective_actions: string[];
    };
}

export interface RiskAssessment {
    risk_id: string;
    category: 'routing' | 'concurrency' | 'performance' | 'security' | 'compliance';
    severity: 'low' | 'medium' | 'high' | 'critical';
    description: string;
    affected_component: string;
    mitigation: string;
}

/** Final approval report */
export interface FinalApprovalReport {
    report_id: string;
    timestamp_iso: string;
    execution_summary: {
        total_tasks_executed: number;
        success_rate: number;
        avg_duration_ms: number;
        peak_concurrency: number;
    };
    architecture_assessment: {
        routing_correctness: boolean;
        system_loading_correct: boolean;
        parallel_execution_safe: boolean;
        validation_pipeline_passed: boolean;
    };
    risk_assessment: {
        critical_risks: RiskAssessment[];
        open_issues: string[];
    };
    recommendations: {
        ready_for_production: boolean;
        required_mitigations: string[];
        optional_improvements: string[];
        estimated_mitigation_days: number;
    };
    reviewer_agent: string;
    sign_off_status: 'approved' | 'conditional_approval' | 'rejected';
    sign_off_timestamp_iso: string;
    signature: string;
}

/** Artifacts archive metadata */
export interface ArchiveManifest {
    archive_id: string;
    created_at_iso: string;
    description: string;
    files: {
        name: string;
        path: string;
        compressed_bytes: number;
        checksum_sha256: string;
    }[];
    reproducibility: {
        environment_snapshot: Record<string, string>;
        data_seed: number;
        command_line: string;
        run_duration_sec: number;
    };
}

/** Integration test configuration */
export interface IntegrationTestConfig {
    test_id: string;
    environment: 'development' | 'staging' | 'production_simulation';
    deterministic_seed: number;
    concurrency_limit: number;
    timeout_per_task_sec: number;
    total_timeout_sec: number;
    tasks: TaskConfig[];
    validation_config_path?: string;
    reviewer_mode: 'full' | 'light' | 'skip';
    archive_output_dir: string;
}

/** Data schema for synthetic task payloads */
export interface UITaskPayload {
    page_path: string;
    component_count: number;
    animation_complexity: 'simple' | 'moderate' | 'complex';
    viewport_width: number;
    viewport_height: number;
    locale: string;
}

export interface APITaskPayload {
    endpoint_path: string;
    method: 'GET' | 'POST' | 'PUT' | 'DELETE';
    auth_required: boolean;
    content_type: string;
    request_body?: Record<string, unknown>;
    expected_status: number;
}

export interface SEOTaskPayload {
    url: string;
    crawl_depth: number;
    follow_redirects: boolean;
    respect_robots_txt: boolean;
    extract_structured_data: boolean;
    check_image_alt_text: boolean;
}
