import fs from 'node:fs';
import path from 'node:path';

function ensureDir(dirPath: string): void {
  fs.mkdirSync(dirPath, { recursive: true });
}

function atomicWrite(filePath: string, data: string): void {
  const temp = `${filePath}.tmp`;
  fs.writeFileSync(temp, data, 'utf8');
  fs.renameSync(temp, filePath);
}

export function initializeLayout(basePath: string): void {
  ensureDir(path.join(basePath, 'records'));
  ensureDir(path.join(basePath, 'embeddings'));
  ensureDir(path.join(basePath, 'metadata'));
  ensureDir(path.join(basePath, 'indexes'));
}

export function writeJson(basePath: string, relPath: string, payload: unknown): string {
  const outPath = path.join(basePath, relPath);
  ensureDir(path.dirname(outPath));
  atomicWrite(outPath, JSON.stringify(payload, null, 2));
  return outPath;
}

export function readJson<T>(basePath: string, relPath: string): T | null {
  const filePath = path.join(basePath, relPath);
  if (!fs.existsSync(filePath)) {
    return null;
  }
  return JSON.parse(fs.readFileSync(filePath, 'utf8')) as T;
}

export function listJsonFiles(dirPath: string): string[] {
  if (!fs.existsSync(dirPath)) {
    return [];
  }
  return fs
    .readdirSync(dirPath)
    .filter((name) => name.endsWith('.json'))
    .sort();
}

export function appendAudit(basePath: string, event: Record<string, unknown>): string {
  const logPath = path.join(basePath, 'metadata', 'audit.ndjson');
  fs.appendFileSync(logPath, `${JSON.stringify(event)}\n`, 'utf8');
  return logPath;
}
