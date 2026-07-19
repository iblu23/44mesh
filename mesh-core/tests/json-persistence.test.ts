import { describe, it, expect, beforeEach, afterEach } from 'vitest';
import { JSONPersistenceAdapter } from '../src/index';
import * as fs from 'fs/promises';
import * as path from 'path';
import type { FlowExecution, MeshState } from '../src/index';

const TEST_DIR = path.join(process.cwd(), '.mesh-test');

function createSampleState(overrides?: Partial<MeshState>): MeshState {
  return {
    sessionId: 'test-session',
    data: { count: 0 },
    version: 1,
    checkpoints: [],
    projectId: 'test-project',
    metadata: {},
    timestamp: Date.now(),
    ...overrides,
  };
}

function createSampleExecution(id: string, overrides?: Partial<FlowExecution>): FlowExecution {
  return {
    id,
    flowId: 'test-flow',
    state: createSampleState(),
    status: 'completed',
    startTime: Date.now(),
    endTime: Date.now(),
    checkpoints: [],
    trace: [],
    cost: { totalTokensInput: 0, totalTokensOutput: 0, totalCostUsd: 0, byModel: {}, byStep: {}, byAgent: {} },
    errors: [],
    ...overrides,
  };
}

describe('JSONPersistenceAdapter', () => {
  let adapter: JSONPersistenceAdapter;

  beforeEach(async () => {
    await fs.mkdir(TEST_DIR, { recursive: true });
    adapter = new JSONPersistenceAdapter({ baseDir: TEST_DIR, pretty: false });
  });

  afterEach(async () => {
    await fs.rm(TEST_DIR, { recursive: true, force: true }).catch(() => {});
  });

  it('should save and load checkpoints', async () => {
    const state = createSampleState();
    const cpId = await adapter.saveCheckpoint('exec-1', 'step-1', state, { reason: 'test' });
    expect(cpId).toBeTruthy();
    expect(cpId).toMatch(/^cp_/);

    const loaded = await adapter.loadCheckpoint('exec-1', cpId);
    expect(loaded).not.toBeNull();
    expect(loaded!.data.count).toBe(0);
    expect(loaded!.sessionId).toBe('test-session');
  });

  it('should list checkpoints', async () => {
    await adapter.saveCheckpoint('exec-list', 'step-1', createSampleState(), {});
    await adapter.saveCheckpoint('exec-list', 'step-2', createSampleState({ data: { count: 1 } }), {});
    const checkpoints = await adapter.listCheckpoints('exec-list');
    expect(checkpoints).toHaveLength(2);
    expect(checkpoints[0].stepId).toBe('step-1');
    expect(checkpoints[1].stepId).toBe('step-2');
  });

  it('should return empty list for unknown execution', async () => {
    const checkpoints = await adapter.listCheckpoints('nonexistent');
    expect(checkpoints).toEqual([]);
  });

  it('should save and load executions', async () => {
    const exec = createSampleExecution('exec-save-test');
    await adapter.saveExecution(exec);
    const loaded = await adapter.loadExecution('exec-save-test');
    expect(loaded).not.toBeNull();
    expect(loaded!.id).toBe('exec-save-test');
    expect(loaded!.status).toBe('completed');
  });

  it('should return null for missing execution', async () => {
    const loaded = await adapter.loadExecution('nonexistent');
    expect(loaded).toBeNull();
  });

  it('should delete executions', async () => {
    const exec = createSampleExecution('exec-delete-test');
    await adapter.saveExecution(exec);
    await adapter.deleteExecution('exec-delete-test');
    const loaded = await adapter.loadExecution('exec-delete-test');
    expect(loaded).toBeNull();
  });

  it('should persist state data correctly', async () => {
    const state = createSampleState({ data: { items: ['a', 'b', 'c'], count: 3 } });
    const cpId = await adapter.saveCheckpoint('exec-persist', 'step-1', state, { reason: 'test' });
    const loaded = await adapter.loadCheckpoint('exec-persist', cpId);
    expect(loaded).not.toBeNull();
    expect(loaded!.data).toEqual({ items: ['a', 'b', 'c'], count: 3 });
  });
});
