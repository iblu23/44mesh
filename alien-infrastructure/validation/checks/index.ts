import { contrastCheck } from './accessibility/contrastCheck';
import { piiRedactionCheck } from './compliance/piiRedactionCheck';
import { lcpBudgetCheck } from './performance/lcpBudgetCheck';
import { extensionSystemsValidationCheck } from './extensionSystemsValidationCheck';
import type { ValidationCheckDefinition } from '../contracts/types';

export function getDefaultChecks(): ValidationCheckDefinition[] {
  return [lcpBudgetCheck, contrastCheck, piiRedactionCheck, extensionSystemsValidationCheck];
}
