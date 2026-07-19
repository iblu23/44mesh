import type { EnforcementResult, SystemMetadata, ValidationResult } from '../shared/types';
import { validateInput, validateSystemMetadata } from './validators';

export const metadata: SystemMetadata = {
  id: 'system-15-internal-linking-graph-optimizer',
  name: 'Internal Linking Graph Optimizer',
  priority: 15,
  dependencies: ['system-09-seo-intelligence-engine', 'system-14-structured-data-rich-snippet-engine'],
};

export function validate(input: unknown, _context?: unknown): ValidationResult {
  const issues: string[] = [];
  const inputResult = validateInput(input);
  if (!inputResult.valid) {
    issues.push(...(inputResult.issues ?? []));
  }

  const metadataResult = validateSystemMetadata(metadata);
  if (!metadataResult.valid) {
    issues.push(...(metadataResult.issues ?? []));
  }

  return {
    valid: issues.length === 0,
    issues,
    details: {
      systemId: metadata.id,
      template: true,
    },
  };
}

export function enforce(input: unknown, context?: unknown): EnforcementResult {
  const validation = validate(input, context);
  if (!validation.valid) {
    return {
      ok: false,
      errors: validation.issues,
      details: validation.details,
    };
  }

  return {
    ok: true,
    details: {
      systemId: metadata.id,
      note: 'Template system scaffold; add domain-specific enforce logic.',
    },
  };
}
