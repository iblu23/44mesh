import type { SystemMetadata, ValidationResult } from './types';
import { isSystemId } from './systemIds';

export function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

export function validateMetadataContract(metadata: SystemMetadata): ValidationResult {
  const issues: string[] = [];

  if (!metadata.id.startsWith('system-')) {
    issues.push('metadata.id must start with "system-"');
  }

  if (!Number.isInteger(metadata.priority) || metadata.priority < 1 || metadata.priority > 21) {
    issues.push('metadata.priority must be an integer from 1..21');
  }

  for (const dep of metadata.dependencies) {
    if (!isSystemId(dep)) {
      issues.push(`Invalid dependency id: ${dep}`);
      continue;
    }
    if (dep === metadata.id) {
      issues.push(`Self dependency is not allowed: ${dep}`);
    }
  }

  return {
    valid: issues.length === 0,
    issues,
    details: { dependencyCount: metadata.dependencies.length },
  };
}
