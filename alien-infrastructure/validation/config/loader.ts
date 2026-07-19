import fs from 'node:fs';
import path from 'node:path';
import Ajv from 'ajv';

import type { ValidationConfig } from '../contracts/types';

const DEFAULTS_PATH = path.join(process.cwd(), 'alien-infrastructure/validation/config/defaults.json');
const SCHEMA_PATH = path.join(process.cwd(), 'alien-infrastructure/validation/config/schema.json');

function readJson<T>(filePath: string): T {
  return JSON.parse(fs.readFileSync(filePath, 'utf8')) as T;
}

export function loadValidationConfig(configPath?: string): ValidationConfig {
  const base = readJson<ValidationConfig>(DEFAULTS_PATH);
  const override = configPath ? readJson<Partial<ValidationConfig>>(configPath) : {};
  const merged: ValidationConfig = {
    ...base,
    ...override,
    run: { ...base.run, ...(override.run || {}) },
    retry: { ...base.retry, ...(override.retry || {}) },
    stageOrder: override.stageOrder || base.stageOrder,
    stageDependencies: { ...base.stageDependencies, ...(override.stageDependencies || {}) },
    stages: {
      performance: { ...base.stages.performance, ...(override.stages?.performance || {}) },
      accessibility: { ...base.stages.accessibility, ...(override.stages?.accessibility || {}) },
      compliance: { ...base.stages.compliance, ...(override.stages?.compliance || {}) },
    },
    persistence: { ...base.persistence, ...(override.persistence || {}) },
    reviewer: { ...base.reviewer, ...(override.reviewer || {}) },
  };

  const schema = readJson<object>(SCHEMA_PATH);
  const ajv = new Ajv({ allErrors: true, strict: false });
  const validate = ajv.compile(schema);
  const isValid = validate(merged);
  if (!isValid) {
    const errors = (validate.errors || []).map((e) => `${e.instancePath || '/'} ${e.message || ''}`).join('; ');
    throw new Error(`Invalid validation config: ${errors}`);
  }

  return merged;
}
