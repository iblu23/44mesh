export interface InputContext {
  taskId: string;
  stepId: string;
  intent: string;
  userId?: string;
  correlationId: string;
  timestampIso: string;
  metadata?: Record<string, unknown>;
  payload: Record<string, unknown>;
  dependencies?: Record<string, unknown>;
}

export interface BoundSystem {
  id: string;
  version: string;
  capabilities: string[];
}

export interface SystemsBinding {
  allowedSystems: BoundSystem[];
  capabilityTags: string[];
  denyExternalNetwork?: boolean;
}

export interface RetryPolicy {
  maxRetries: number;
  backoffMs: number[];
  retryOn: string[];
}

export interface FailureMode {
  code: string;
  severity: 'low' | 'medium' | 'high';
  description: string;
}

export interface ExecutionContract {
  preconditions: string[];
  postconditions: string[];
  timeoutMs: number;
  retryPolicy: RetryPolicy;
  parallelizable: boolean;
  idempotent: boolean;
  synchronization: {
    mustRunAfter: string[];
    mustRunBefore: string[];
    exclusiveWith: string[];
  };
  logging: {
    level: 'info' | 'warn' | 'error';
    includeCorrelationId: boolean;
    includeSystemBindings: boolean;
  };
  failureModes: FailureMode[];
}

export interface AgentManifest {
  id: string;
  name: string;
  version: string;
  responsibility: string;
  dependencies: string[];
  inputSchemaRef: string;
  outputSchemaRef: string;
  executionContract: ExecutionContract;
}

export interface AgentResult {
  ok: boolean;
  agentId: string;
  consumedSystems: string[];
  output: Record<string, unknown>;
  errors?: string[];
}

export type StatelessExecute = (
  context: InputContext,
  systems: SystemsBinding
) => Promise<AgentResult>;
