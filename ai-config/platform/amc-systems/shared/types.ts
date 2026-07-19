export interface EnforcementResult {
  ok: boolean;
  errors?: string[];
  details?: unknown;
}

export interface ValidationResult {
  valid: boolean;
  issues?: string[];
  details?: unknown;
}

export interface SystemMetadata {
  id: string;
  name: string;
  priority: number;
  dependencies: string[];
}

export interface SystemModule {
  enforce: (input: unknown, context?: unknown) => EnforcementResult;
  validate: (input: unknown, context?: unknown) => ValidationResult;
  metadata: SystemMetadata;
}
