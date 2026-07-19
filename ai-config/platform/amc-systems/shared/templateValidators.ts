import { isRecord, validateMetadataContract as baseValidateMetadataContract } from './contracts';
import type { SystemMetadata, ValidationResult } from './types';

export function validateTemplateInput(input: unknown): ValidationResult {
  if (!isRecord(input)) {
    return {
      valid: false,
      issues: ['Input must be an object for template systems'],
    };
  }

  return {
    valid: true,
    issues: [],
  };
}

export function validateMetadataContract(metadata: SystemMetadata): ValidationResult {
  return baseValidateMetadataContract(metadata);
}
