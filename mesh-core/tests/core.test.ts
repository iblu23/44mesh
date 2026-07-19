import { describe, it, expect, vi, beforeEach } from 'vitest';
import {
  MeshFlow,
  FlowBuilder,
  InMemoryStorage,
  LocalEmbedder,
  AgentRegistry,
  TaskRegistry,
  StandardCapabilities,
  createAgentSpec,
  createTaskSpec,
  A2AClient,
  A2ARegistry,
  A2AServer,
  MCPClient,
  BuiltinToolRegistry,
} from '../src/index';
import type {
  FlowDefinition,
  MeshState,
  A2ANodeConfig,
  MCPServerConfig,
} from '../src/index';

// ────────── MeshFlow Tests ──────────

function createTestFlow(): { flow: FlowDefinition; builder: FlowBuilder } {
  const builder = new FlowBuilder('test-flow', 'Test Flow', 'A test flow');
  builder.setStateSchema({
    type: 'object',
    properties: {
      count: { type: 'number' },
      items: { type: 'array', items: { type: 'string' } },
    },
    required: ['count'],
  });
  return { flow: builder.build(), builder };
}

function createTestState(overrides: Partial<MeshState> = {}): MeshState {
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

describe('MeshFlow', () => {
  it('should create flow from builder', () => {
    const { flow } = createTestFlow();
    expect(flow.id).toBe('test-flow');
    expect(flow.name).toBe('Test Flow');
    expect(flow.steps.size).toBe(0);
  });

  it('should execute a simple step', async () => {
    const { flow, builder } = createTestFlow();
    builder.addStartStep('increment', async (state) => ({
      success: true,
      stateDiff: { count: (state.data.count as number) + 1 },
    }));
    const built = builder.build();
    const state = createTestState();
    const meshFlow = new MeshFlow(built, state);
    meshFlow.registerStepHandler('increment', async (state) => ({
      success: true,
      stateDiff: { count: (state.data.count as number) + 1 },
    }));
    const execution = await meshFlow.start();
    expect(execution.status).toBe('completed');
    expect(meshFlow.getState().data.count).toBe(1);
  });

  it('should execute multiple sequential steps', async () => {
    const builder = new FlowBuilder('multi-step', 'Multi-Step', 'Multi step test');
    builder.addStartStep('step1', async (state) => ({
      success: true,
      stateDiff: { count: 1 },
    }));
    builder.addListenStep('step2', 'step1', async (state) => ({
      success: true,
      stateDiff: { count: (state.data.count as number) + 1 },
    }));
    builder.addListenStep('step3', 'step2', async (state) => ({
      success: true,
      stateDiff: { count: (state.data.count as number) + 1 },
    }));
    const built = builder.build();
    const state = createTestState();
    const meshFlow = new MeshFlow(built, state);
    meshFlow.registerStepHandler('step1', async () => ({
      success: true,
      stateDiff: { count: 1 },
    }));
    meshFlow.registerStepHandler('step2', async (state) => ({
      success: true,
      stateDiff: { count: (state.data.count as number) + 1 },
    }));
    meshFlow.registerStepHandler('step3', async (state) => ({
      success: true,
      stateDiff: { count: (state.data.count as number) + 1 },
    }));
    const execution = await meshFlow.start();
    expect(execution.status).toBe('completed');
    expect(meshFlow.getState().data.count).toBe(3);
  });

  it('should execute router step', async () => {
    const builder = new FlowBuilder('router-flow', 'Router Flow', 'Router test');
    builder.addStartStep('start', async (state) => ({
      success: true,
      stateDiff: { count: 1 },
    }));
    builder.addRouterStep('router', 'start', [
      { condition: 'state.count > 0', targetStep: 'positive' },
    ], 'negative');
    builder.addListenStep('positive', 'router', async (state) => ({
      success: true,
      stateDiff: { result: 'positive' },
    }));
    builder.addListenStep('negative', 'router', async (state) => ({
      success: true,
      stateDiff: { result: 'negative' },
    }));
    const built = builder.build();
    const state = createTestState();
    const meshFlow = new MeshFlow(built, state);
    meshFlow.registerStepHandler('start', async () => ({
      success: true,
      stateDiff: { count: 1 },
    }));
    meshFlow.registerRouterEvaluator('router', async (state) => {
      return (state.data.count as number) > 0 ? 'positive' : 'negative';
    });
    meshFlow.registerStepHandler('positive', async (state) => ({
      success: true,
      stateDiff: { result: 'positive' },
    }));
    meshFlow.registerStepHandler('negative', async (state) => ({
      success: true,
      stateDiff: { result: 'negative' },
    }));
    const execution = await meshFlow.start();
    expect(execution.status).toBe('completed');
    expect(meshFlow.getState().data.result).toBe('positive');
  });

  it('should retry on failure with backoff', async () => {
    const builder = new FlowBuilder('retry-flow', 'Retry Flow', 'Retry test');
    builder.addStartStep('failOnce', async (state) => ({
      success: true,
      stateDiff: { done: true },
    }), { retryPolicy: { maxAttempts: 3, onFailure: 'retry', backoff: 'fixed', baseDelayMs: 10 } });
    const built = builder.build();
    const state = createTestState();
    const meshFlow = new MeshFlow(built, state);
    let attempts = 0;
    meshFlow.registerStepHandler('failOnce', async () => {
      attempts++;
      if (attempts < 2) throw new Error('Temporary failure');
      return { success: true, stateDiff: { done: true } };
    });
    const execution = await meshFlow.start();
    expect(execution.status).toBe('completed');
    expect(attempts).toBe(2);
  });

  it('should track costs', async () => {
    const builder = new FlowBuilder('cost-flow', 'Cost Flow', 'Cost test');
    builder.addStartStep('costStep', async (state) => ({
      success: true,
      stateDiff: { done: true },
    }));
    const built = builder.build();
    const state = createTestState();
    const meshFlow = new MeshFlow(built, state);
    meshFlow.registerStepHandler('costStep', async () => ({
      success: true,
      stateDiff: { done: true },
      cost: { tokensInput: 100, tokensOutput: 50, costUsd: 0.005, model: 'test-model' },
    }));
    const execution = await meshFlow.start();
    expect(execution.cost.totalTokensInput).toBe(100);
    expect(execution.cost.totalTokensOutput).toBe(50);
    expect(execution.cost.totalCostUsd).toBe(0.005);
    expect(execution.cost.byStep['costStep']).toBeDefined();
  });

  it('should create checkpoints', async () => {
    const builder = new FlowBuilder('cp-flow', 'CP Flow', 'Checkpoint test');
    builder.addStartStep('cpStep', async (state) => ({
      success: true,
      stateDiff: { checkpointed: true },
    }));
    const built = builder.build();
    const state = createTestState();
    const meshFlow = new MeshFlow(built, state);
    const mockPersistence = {
      saveCheckpoint: vi.fn().mockResolvedValue('cp-1'),
      loadCheckpoint: vi.fn(),
      listCheckpoints: vi.fn().mockResolvedValue([]),
      saveExecution: vi.fn().mockResolvedValue(undefined),
      loadExecution: vi.fn(),
      deleteExecution: vi.fn(),
    };
    meshFlow.setPersistence(mockPersistence);
    meshFlow.registerStepHandler('cpStep', async () => ({
      success: true,
      stateDiff: { checkpointed: true },
    }));
    await meshFlow.start();
    const cpId = await meshFlow.saveCheckpoint('cpStep', 'test');
    expect(cpId).toBe('cp-1');
    expect(mockPersistence.saveCheckpoint).toHaveBeenCalled();
  });
});

// ────────── AgentRegistry Tests ──────────

describe('AgentRegistry', () => {
  let registry: AgentRegistry;

  beforeEach(() => {
    registry = new AgentRegistry();
  });

  it('should register and retrieve agents', () => {
    const spec = createAgentSpec({
      id: 'test-agent',
      name: 'Test Agent',
      role: 'tester',
    });
    registry.register(spec);
    expect(registry.get('test-agent')).toBe(spec);
  });

  it('should find agents by capability', () => {
    const agent = createAgentSpec({
      id: 'code-agent',
      name: 'Code Agent',
      role: 'developer',
      capabilities: [StandardCapabilities.codeGeneration],
    });
    registry.register(agent);
    const found = registry.findByCapability('code_generation');
    expect(found).toHaveLength(1);
    expect(found[0].id).toBe('code-agent');
  });

  it('should find best match by criteria', () => {
    const tsAgent = createAgentSpec({
      id: 'ts-agent',
      name: 'TS Agent',
      role: 'typescript developer',
      capabilities: [{
        ...StandardCapabilities.codeGeneration,
        languages: ['typescript'],
      }],
    });
    const pyAgent = createAgentSpec({
      id: 'py-agent',
      name: 'Py Agent',
      role: 'python developer',
      capabilities: [{
        ...StandardCapabilities.codeGeneration,
        languages: ['python'],
      }],
    });
    registry.register(tsAgent);
    registry.register(pyAgent);
    const best = registry.findBestMatch({
      capabilities: ['code_generation'],
      language: 'typescript',
    });
    expect(best).not.toBeNull();
    expect(best!.id).toBe('ts-agent');
  });
});

// ────────── TaskRegistry Tests ──────────

describe('TaskRegistry', () => {
  let registry: TaskRegistry;

  beforeEach(() => {
    registry = new TaskRegistry();
  });

  it('should register and retrieve tasks', () => {
    const task = createTaskSpec({
      id: 'task-1',
      name: 'Task 1',
      description: 'First task',
    });
    registry.register(task);
    expect(registry.get('task-1')).toBe(task);
  });

  it('should resolve dependency order', () => {
    registry.register(createTaskSpec({ id: 'a', name: 'A', description: '' }));
    registry.register(createTaskSpec({ id: 'b', name: 'B', description: '', dependsOn: ['a'] }));
    registry.register(createTaskSpec({ id: 'c', name: 'C', description: '', dependsOn: ['b'] }));
    const order = registry.getExecutionOrder(['a', 'b', 'c']);
    expect(order).toEqual(['a', 'b', 'c']);
  });

  it('should detect circular dependencies', () => {
    registry.register(createTaskSpec({ id: 'x', name: 'X', description: '', dependsOn: ['y'] }));
    registry.register(createTaskSpec({ id: 'y', name: 'Y', description: '', dependsOn: ['z'] }));
    registry.register(createTaskSpec({ id: 'z', name: 'Z', description: '', dependsOn: ['x'] }));
    expect(() => registry.getExecutionOrder(['x', 'y', 'z'])).toThrow('Circular dependency');
  });
});

// ────────── InMemoryStorage Tests ──────────

describe('InMemoryStorage', () => {
  let storage: InMemoryStorage;
  let embedder: LocalEmbedder;

  beforeEach(async () => {
    storage = new InMemoryStorage();
    embedder = new LocalEmbedder();
    await storage.initialize();
    await embedder.initialize();
  });

  it('should store and retrieve items', async () => {
    const embedding = await embedder.embed('test content');
    await storage.store({
      id: 'item-1',
      scope: 'SESSION',
      content: 'test content',
      embedding,
      tags: ['test'],
      metadata: {
        source: 'test',
        tags: ['test'],
        importance: 0.8,
        createdAt: Date.now(),
        accessedAt: Date.now(),
        accessCount: 0,
        custom: {},
      },
      language: 'typescript',
      createdAt: Date.now(),
      updatedAt: Date.now(),
      accessCount: 0,
      lastAccessedAt: Date.now(),
    });
    const item = await storage.getById('item-1');
    expect(item).not.toBeNull();
    expect(item!.content).toBe('test content');
  });

  it('should query by scope', async () => {
    const embedding = await embedder.embed('test');
    await storage.store({
      id: 'scope-item',
      scope: 'PROJECT',
      content: 'project data',
      embedding,
      tags: [],
      metadata: { source: 'test', tags: [], importance: 0.5, createdAt: Date.now(), accessedAt: Date.now(), accessCount: 0, custom: {} },
      createdAt: Date.now(),
      updatedAt: Date.now(),
      accessCount: 0,
      lastAccessedAt: Date.now(),
    });
    const result = await storage.query({
      query: 'test',
      scopes: ['PROJECT'],
      limit: 10,
    });
    expect(result.items.length).toBeGreaterThanOrEqual(1);
  });

  it('should delete items by scope', async () => {
    const embedding = await embedder.embed('test');
    await storage.store({
      id: 'delete-me',
      scope: 'SESSION',
      content: 'to delete',
      embedding,
      tags: [],
      metadata: { source: 'test', tags: [], importance: 0.5, createdAt: Date.now(), accessedAt: Date.now(), accessCount: 0, custom: {} },
      createdAt: Date.now(),
      updatedAt: Date.now(),
      accessCount: 0,
      lastAccessedAt: Date.now(),
    });
    const count = await storage.deleteByScope('SESSION');
    expect(count).toBe(1);
    const item = await storage.getById('delete-me');
    expect(item).toBeNull();
  });
});

// ────────── A2AProtocol Tests ──────────

describe('A2AProtocol', () => {
  it('A2AClient should manage nodes', () => {
    const client = new A2AClient({
      meshId: 'test-mesh',
      nodeId: 'client-node',
      endpoint: 'http://localhost:3000',
      capabilities: [],
      skills: [],
      auth: { type: 'none', config: {} },
      security: { mutualTLS: false, tokenRotationHours: 24, auditLog: true },
    });
    const node: A2ANodeConfig = {
      id: 'node-1',
      endpoint: 'http://node1:3001',
      capabilities: ['code_generation'],
      languages: ['typescript'],
      weight: 1,
    };
    client.addNode(node);
    expect(client.getNode('node-1')).toBeDefined();
    expect(client.getHealthyNodes()).toHaveLength(1);
    client.removeNode('node-1');
    expect(client.getNode('node-1')).toBeUndefined();
  });

  it('A2ARegistry should register and find agents', async () => {
    const registry = new A2ARegistry();
    await registry.register({
      id: 'agent-1',
      name: 'Agent 1',
      description: 'Test agent',
      endpoint: 'http://agent1:3001',
      capabilities: [{ name: 'code_generation', description: 'Generate code', inputSchema: { type: 'object' }, outputSchema: { type: 'object' } }],
      skills: [{ id: 'skill-1', name: 'Code Gen', description: 'Generates code', tags: ['code'], examples: [] }],
      authentication: { type: 'none', config: {} },
      metadata: {},
    });
    const found = registry.findByCapability('code_generation');
    expect(found).toHaveLength(1);
    expect(found[0].id).toBe('agent-1');
  });

  it('A2AServer should handle tasks', async () => {
    const server = new A2AServer({
      meshId: 'test-mesh',
      nodeId: 'server-node',
      endpoint: 'http://localhost:3000',
      capabilities: [],
      skills: [],
      auth: { type: 'none', config: {} },
      security: { mutualTLS: false, tokenRotationHours: 24, auditLog: true },
    });
    server.registerHandler('greet', async (input) => ({
      greeting: `Hello, ${input.name}!`,
    }));
    const result = await server.handleTask(
      { id: 'task-1', skillId: 'greet', input: { name: 'World' }, context: {}, priority: 'normal', timeoutSeconds: 30 },
      {}
    );
    expect(result.status).toBe('completed');
    expect(result.output).toEqual({ greeting: 'Hello, World!' });
  });
});

// ────────── MCPToolLayer Tests ──────────

describe('MCPToolLayer', () => {
  it('MCPClient should manage server connections', () => {
    const client = new MCPClient({ timeoutSeconds: 30, retryOnFailure: true });
    expect(client.getConnectedServers()).toEqual([]);
  });

  it('BuiltinToolRegistry should register and execute tools', async () => {
    const registry = new BuiltinToolRegistry();
    registry.register('double', async (args) => (args.value as number) * 2);
    const result = await registry.execute('double', { value: 5 });
    expect(result).toBe(10);
  });
});
