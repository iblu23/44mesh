import fs from 'node:fs';
import path from 'node:path';

import type { ValidationConfig, ValidationTraceEvent } from '../contracts/types';

function ensureDir(dirPath: string): void {
  fs.mkdirSync(dirPath, { recursive: true });
}

function atomicWrite(filePath: string, content: string): void {
  const tempPath = `${filePath}.tmp`;
  fs.writeFileSync(tempPath, content, 'utf8');
  fs.renameSync(tempPath, filePath);
}

export class ValidationStore {
  constructor(private readonly config: ValidationConfig) {}

  getRunDir(runId: string): string {
    return path.join(process.cwd(), this.config.persistence.baseDir, runId);
  }

  initializeRun(runId: string): void {
    const root = this.getRunDir(runId);
    ensureDir(root);
    ensureDir(path.join(root, 'checks'));
    ensureDir(path.join(root, 'reports'));
  }

  writeJson(runId: string, relativePath: string, payload: unknown): string {
    const outputPath = path.join(this.getRunDir(runId), relativePath);
    ensureDir(path.dirname(outputPath));
    atomicWrite(outputPath, JSON.stringify(payload, null, 2));
    return outputPath;
  }

  appendTrace(runId: string, event: ValidationTraceEvent): string {
    const logPath = path.join(this.getRunDir(runId), 'events.ndjson');
    ensureDir(path.dirname(logPath));
    fs.appendFileSync(logPath, `${JSON.stringify(event)}\n`, 'utf8');
    return logPath;
  }
}
