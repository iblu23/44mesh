import { MeshState, FlowExecution, Checkpoint } from '../types';
import { PersistenceAdapter } from './Flow';
import * as fs from 'fs/promises';
import * as path from 'path';

export interface JSONPersistenceAdapterOptions {
  baseDir: string;
  pretty?: boolean;
}

export class JSONPersistenceAdapter implements PersistenceAdapter {
  private baseDir: string;
  private pretty: boolean;

  constructor(options: JSONPersistenceAdapterOptions) {
    this.baseDir = options.baseDir;
    this.pretty = options.pretty ?? true;
  }

  private execDir(executionId: string): string {
    return path.join(this.baseDir, executionId);
  }

  private checkpointsDir(executionId: string): string {
    return path.join(this.execDir(executionId), 'checkpoints');
  }

  private execPath(executionId: string): string {
    return path.join(this.execDir(executionId), 'execution.json');
  }

  private checkpointPath(executionId: string, checkpointId: string): string {
    return path.join(this.checkpointsDir(executionId), `${checkpointId}.json`);
  }

  private serialize(data: unknown): string {
    return this.pretty ? JSON.stringify(data, null, 2) : JSON.stringify(data);
  }

  async saveCheckpoint(executionId: string, stepId: string, state: MeshState, metadata: Record<string, unknown>): Promise<string> {
    const checkpointId = `cp_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    const dir = this.checkpointsDir(executionId);
    await fs.mkdir(dir, { recursive: true });
    await fs.writeFile(
      this.checkpointPath(executionId, checkpointId),
      this.serialize({ checkpointId, stepId, state, metadata, timestamp: Date.now() }),
      'utf-8'
    );
    return checkpointId;
  }

  async loadCheckpoint(executionId: string, checkpointId: string): Promise<MeshState | null> {
    try {
      const raw = await fs.readFile(this.checkpointPath(executionId, checkpointId), 'utf-8');
      const data = JSON.parse(raw);
      return data.state as MeshState;
    } catch {
      return null;
    }
  }

  async listCheckpoints(executionId: string): Promise<Checkpoint[]> {
    try {
      const dir = this.checkpointsDir(executionId);
      const files = await fs.readdir(dir);
      const checkpoints: Checkpoint[] = [];
      for (const file of files) {
        if (!file.endsWith('.json')) continue;
        try {
          const raw = await fs.readFile(path.join(dir, file), 'utf-8');
          const data = JSON.parse(raw);
          checkpoints.push({
            id: data.checkpointId,
            stepId: data.stepId,
            state: data.state,
            timestamp: data.timestamp,
            metadata: data.metadata || {},
          });
        } catch {
          continue;
        }
      }
      return checkpoints.sort((a, b) => a.timestamp - b.timestamp);
    } catch {
      return [];
    }
  }

  async saveExecution(execution: FlowExecution): Promise<void> {
    const dir = this.execDir(execution.id);
    await fs.mkdir(dir, { recursive: true });
    await fs.writeFile(this.execPath(execution.id), this.serialize(execution), 'utf-8');
  }

  async loadExecution(executionId: string): Promise<FlowExecution | null> {
    try {
      const raw = await fs.readFile(this.execPath(executionId), 'utf-8');
      return JSON.parse(raw) as FlowExecution;
    } catch {
      return null;
    }
  }

  async deleteExecution(executionId: string): Promise<void> {
    try {
      await fs.rm(this.execDir(executionId), { recursive: true, force: true });
    } catch {
      // ignore
    }
  }
}
