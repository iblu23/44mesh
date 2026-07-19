import Ajv2020 from 'ajv/dist/2020';

import memoryRecordSchema from '../schema/memory-record.schema.json';
import type { MemoryRecord } from './types';

const ajv = new Ajv2020({ allErrors: true, strict: false });
const validate = ajv.compile(memoryRecordSchema);

export function validateMemoryRecord(record: MemoryRecord): { valid: boolean; errors: string[] } {
  const valid = validate(record);
  if (valid) {
    return { valid: true, errors: [] };
  }
  const errors = (validate.errors || []).map((error) => `${error.instancePath} ${error.message || ''}`);
  return { valid: false, errors };
}
