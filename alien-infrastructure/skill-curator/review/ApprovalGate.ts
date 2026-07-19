import { mkdir, readdir, readFile, unlink, writeFile } from 'node:fs/promises';
import { join, resolve } from 'node:path';
import { randomUUID } from 'node:crypto';

export interface PendingWrite {
  id: string;
  type: 'skill' | 'memory';
  action: string;
  target: string;
  content: string;
  diff?: string;
  gist: string;
  timestamp: string;
  origin: 'foreground' | 'background';
}

interface StagedWriteRecord {
  id: string;
  type: 'skill' | 'memory';
  action: string;
  target: string;
  content: string;
  diff: string;
  gist: string;
  timestamp: string;
  origin: 'foreground' | 'background';
  status: 'pending' | 'approved' | 'rejected';
  approvedAt?: string;
  rejectedAt?: string;
}

export class ApprovalGate {
  private pendingDir: string;
  private approvedDir: string;
  private rejectedDir: string;

  constructor(baseDir?: string) {
    const dir = baseDir
      ? resolve(baseDir)
      : resolve(process.cwd(), '.alien_optimizer', 'skill-curator');
    this.pendingDir = join(dir, 'pending');
    this.approvedDir = join(dir, 'approved');
    this.rejectedDir = join(dir, 'rejected');
  }

  // ── Lifecycle ───────────────────────────────────────────────────────

  async initialize(): Promise<void> {
    await mkdir(this.pendingDir, { recursive: true });
    await mkdir(this.approvedDir, { recursive: true });
    await mkdir(this.rejectedDir, { recursive: true });
  }

  // ── Stage a write for approval ──────────────────────────────────────

  async stage(write: Omit<PendingWrite, 'id'>): Promise<string> {
    const id = `sk-${randomUUID().slice(0, 12)}`;
    const record: StagedWriteRecord = {
      ...write,
      id,
      diff: write.diff ?? '',
      status: 'pending',
    };

    await writeFile(
      join(this.pendingDir, `${id}.json`),
      JSON.stringify(record, null, 2),
      'utf-8',
    );

    return id;
  }

  // ── Approve / Reject ────────────────────────────────────────────────

  async approve(id: string): Promise<boolean> {
    const record = await this.loadPending(id);
    if (!record) return false;

    record.status = 'approved';
    record.approvedAt = new Date().toISOString();
    await this.moveToDir(record, this.approvedDir);
    return true;
  }

  async reject(id: string): Promise<boolean> {
    const record = await this.loadPending(id);
    if (!record) return false;

    record.status = 'rejected';
    record.rejectedAt = new Date().toISOString();
    await this.moveToDir(record, this.rejectedDir);
    return true;
  }

  // ── List pending ────────────────────────────────────────────────────

  async listPending(): Promise<PendingWrite[]> {
    const files = await this.readJsonFiles<StagedWriteRecord>(this.pendingDir);
    return files.map(this.toPendingWrite);
  }

  async getDiff(id: string): Promise<string> {
    const record = await this.loadPending(id);
    return record?.diff ?? '';
  }

  async approveAll(): Promise<number> {
    const pending = await this.listPending();
    let count = 0;
    for (const item of pending) {
      if (await this.approve(item.id)) count++;
    }
    return count;
  }

  async rejectAll(): Promise<number> {
    const pending = await this.listPending();
    let count = 0;
    for (const item of pending) {
      if (await this.reject(item.id)) count++;
    }
    return count;
  }

  // ── Diagnostics ─────────────────────────────────────────────────────

  async countPending(): Promise<number> {
    const files = await this.readJsonFiles(this.pendingDir);
    return files.length;
  }

  async countApproved(): Promise<number> {
    const files = await this.readJsonFiles(this.approvedDir);
    return files.length;
  }

  async countRejected(): Promise<number> {
    const files = await this.readJsonFiles(this.rejectedDir);
    return files.length;
  }

  async getPendingById(id: string): Promise<PendingWrite | null> {
    const record = await this.loadPending(id);
    return record ? this.toPendingWrite(record) : null;
  }

  // ── Private Helpers ─────────────────────────────────────────────────

  private async loadPending(
    id: string,
  ): Promise<StagedWriteRecord | null> {
    const path = join(this.pendingDir, `${id}.json`);
    try {
      const raw = await readFile(path, 'utf-8');
      return JSON.parse(raw) as StagedWriteRecord;
    } catch {
      return null;
    }
  }

  private async moveToDir(
    record: StagedWriteRecord,
    targetDir: string,
  ): Promise<void> {
    // Remove from pending
    const srcPath = join(this.pendingDir, `${record.id}.json`);
    try {
      await unlink(srcPath);
    } catch {
      // Already removed — continue
    }

    // Write to target dir with status marker
    await writeFile(
      join(targetDir, `${record.id}.json`),
      JSON.stringify(record, null, 2),
      'utf-8',
    );
  }

  private async readJsonFiles<T extends { id: string }>(
    dir: string,
  ): Promise<T[]> {
    try {
      const files = await readdir(dir);
      const results: T[] = [];

      for (const file of files) {
        if (!file.endsWith('.json')) continue;
        try {
          const raw = await readFile(join(dir, file), 'utf-8');
          results.push(JSON.parse(raw) as T);
        } catch {
          // Skip malformed files
          continue;
        }
      }

      return results;
    } catch {
      return [];
    }
  }

  private toPendingWrite(record: StagedWriteRecord): PendingWrite {
    return {
      id: record.id,
      type: record.type,
      action: record.action,
      target: record.target,
      content: record.content,
      diff: record.diff,
      gist: record.gist,
      timestamp: record.timestamp,
      origin: record.origin,
    };
  }
}
