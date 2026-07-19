export type ValidationDomain = 'performance' | 'accessibility' | 'compliance';

export type CheckStatus = 'pass' | 'fail' | 'skipped' | 'error';

export interface ValidationCheckInput {
  runId: string;
  stageId: ValidationDomain;
  config: ValidationConfig;
  dryRun: boolean;
  nowIso: string;
}

export interface ValidationCheckResult {
  check_name: string;
  domain: ValidationDomain;
  version: string;
  status: CheckStatus;
  details: string;
  metrics: Record<string, number>;
  duration_ms: number;
  artifacts: string[];
  timestamp: string;
  remediation?: string[];
  risk_level?: 'low' | 'medium' | 'high' | 'critical';
}

export interface ValidationCheckDefinition {
  name: string;
  description: string;
  domain: ValidationDomain;
  input_spec: Record<string, string>;
  criteria: Record<string, number | string | boolean>;
  timeoutMs?: number;
  retries?: number;
  parallelSafe?: boolean;
  run: (input: ValidationCheckInput) => Promise<ValidationCheckResult>;
  to_report: (result: ValidationCheckResult) => {
    human: string;
    machine: ValidationCheckResult;
  };
}

export interface ValidationStageResult {
  stage: ValidationDomain;
  startedAt: string;
  endedAt: string;
  durationMs: number;
  status: Exclude<CheckStatus, 'skipped'> | 'skipped';
  checks: ValidationCheckResult[];
}

export interface ValidationSummary {
  status: 'pass' | 'fail' | 'error';
  totalChecks: number;
  passed: number;
  failed: number;
  skipped: number;
  errored: number;
  startedAt: string;
  endedAt: string;
  durationMs: number;
}

export interface ValidationRunProvenance {
  runId: string;
  pipelineVersion: string;
  executionAgent: string;
  reviewerAgent: string;
  configDigest: string;
  stageOrder: ValidationDomain[];
  environment: string;
  startedAt: string;
  endedAt: string;
  chainHash: string;
  manifestHash: string;
  signature: string;
}

export interface ValidationRunOutput {
  summary: ValidationSummary;
  stages: ValidationStageResult[];
  provenance: ValidationRunProvenance;
  reviewerCertificate: ReviewerCertificate;
  reports: {
    humanPath: string;
    machinePath: string;
  };
}

export interface ReviewerCertificate {
  reviewer: string;
  accepted: boolean;
  reason: string;
  artifactDigest: string;
  signature: string;
  issuedAt: string;
}

export interface ValidationConfig {
    schemaVersion: string;
    pipelineVersion: string;
    environment: string;
    run: {
        globalTimeoutMs: number;
        continueOnFailure: boolean;
        maxParallelChecks: number;
        maxParallelStages: number;
        dryRun: boolean;
    };
    retry: {
        maxAttempts: number;
        backoffMs: number;
    };
    stageOrder: ValidationDomain[];
    stageDependencies: Record<ValidationDomain, ValidationDomain[]>;
    stages: Record<ValidationDomain, ValidationStageConfig>;
    persistence: {
        baseDir: string;
    };
    reviewer: {
        required: boolean;
        reviewerAgentName: string;
        executionAgentName: string;
        signingSecret: string;
    };
}

export interface ValidationRunOptions {
  configPath?: string;
  dryRun?: boolean;
  runId?: string;
}

export interface ValidationTraceEvent {
  at: string;
  type:
    | 'run_started'
    | 'stage_started'
    | 'check_started'
    | 'check_finished'
    | 'stage_finished'
    | 'run_finished';
  runId: string;
  stage?: ValidationDomain;
  check?: string;
  status?: CheckStatus;
  durationMs?: number;
  message?: string;
}
