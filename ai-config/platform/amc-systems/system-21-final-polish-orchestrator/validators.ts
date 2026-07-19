import { validateMetadataContract, validateTemplateInput } from '../shared/templateValidators';
import type { SystemMetadata, ValidationResult } from '../shared/types';

export function validateInput(input: unknown): ValidationResult {
  return validateTemplateInput(input);
}

export function validateSystemMetadata(metadata: SystemMetadata): ValidationResult {
  return validateMetadataContract(metadata);
}
