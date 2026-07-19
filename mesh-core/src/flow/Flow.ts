/**
 * MeshFlow - Event-driven orchestration engine for 31 Mesh
 */

import { EventEmitter } from 'events';
import {
  MeshState,
  FlowSpec,
  FlowStep,
  FlowEdge,
  FlowRouter,
  FlowRoute,
  FlowExecution,
  TraceEvent,
  Checkpoint,
  CostBreakdown,
  FlowError,
  CostSnapshot,
  JSONSchema,
  RetryPolicy,
  Language,
  Framework,
} from '../types';

export type FlowStepHandler = (
  state: MeshState,
  execution: FlowExecution,
  context: StepContext
) => Promise<StepResult>;

export interface StepContext {
  stepId: string;
  executionId: string;
  flowId: string;
  retryCount: number;
  startTime: number;
}

export interface StepResult {
  success: boolean;
  output?: unknown;
  stateDiff?: Partial<MeshState['data']>;
  error?: string;
  cost?: CostSnapshot;
  nextSteps?: string[];
}

export interface FlowDecoratorOptions {
  condition?: string;
  dependsOn?: string[];
  retryPolicy?: RetryPolicy;
  timeoutSeconds?: number;
  humanGate?: boolean;
}

export interface DecoratedStep {
  id: string;
  type: 'start' | 'listen' | 'router' | 'parallel' | 'human' | 'subflow';
  handler: FlowStepHandler;
  options: FlowDecoratorOptions;
  sourceStep?: string;
}

export interface DecoratedRouter {
  id: string;
  sourceStep: string;
  routes: FlowRoute[];
  defaultRoute?: string;
}

export interface FlowDefinition {
  id: string;
  name: string;
  description: string;
  stateSchema: JSONSchema;
  steps: Map<string, DecoratedStep>;
  routers: Map<string, DecoratedRouter>;
  edges: FlowEdge[];
}

export interface PersistenceAdapter {
  saveCheckpoint(executionId: string, stepId: string, state: MeshState, metadata: Record<string, unknown>): Promise<string>;
  loadCheckpoint(executionId: string, checkpointId: string): Promise<MeshState | null>;
  listCheckpoints(executionId: string): Promise<Checkpoint[]>;
  saveExecution(execution: FlowExecution): Promise<void>;
  loadExecution(executionId: string): Promise<FlowExecution | null>;
  deleteExecution(executionId: string): Promise<void>;
}

export class MeshFlow extends EventEmitter {
  private definition: FlowDefinition;
  private persistence?: PersistenceAdapter;
  private state: MeshState;
  private execution: FlowExecution;
  private running = false;
  private paused = false;
  private cancelled = false;
  private stepHandlers: Map<string, FlowStepHandler> = new Map();
  private routerEvaluators: Map<string, (state: MeshState) => Promise<string>> = new Map();

  constructor(definition: FlowDefinition, initialState: MeshState, persistence?: PersistenceAdapter) {
    super();
    this.definition = definition;
    this.state = initialState;
    this.persistence = persistence;
    this.execution = this.createExecution();
    for (const [stepId, step] of definition.steps) {
      if (step.handler) {
        this.stepHandlers.set(stepId, step.handler);
      }
    }
  }

  private createExecution(): FlowExecution {
    return {
      id: `exec_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
      flowId: this.definition.id,
      state: { ...this.state },
      status: 'pending',
      startTime: Date.now(),
      checkpoints: [],
      trace: [],
      cost: {
        totalTokensInput: 0,
        totalTokensOutput: 0,
        totalCostUsd: 0,
        byModel: {},
        byStep: {},
        byAgent: {},
      },
      errors: [],
    };
  }

  static createBuilder(flowId: string, name: string, description: string): FlowBuilder {
    return new FlowBuilder(flowId, name, description);
  }

  getState(): MeshState {
    return { ...this.state };
  }

  getExecution(): FlowExecution {
    return { ...this.execution };
  }

  getDefinition(): FlowDefinition {
    return this.definition;
  }

  async start(): Promise<FlowExecution> {
    if (this.running) {
      throw new Error('Flow already running');
    }

    this.running = true;
    this.execution.status = 'running';
    this.emit('start', { executionId: this.execution.id, flowId: this.definition.id });

    try {
      await this.execute();
      this.execution.status = 'completed';
      this.execution.endTime = Date.now();
      this.emit('complete', this.execution);
    } catch (error) {
      this.execution.status = 'failed';
      this.execution.endTime = Date.now();
      this.execution.errors.push({
        stepId: this.execution.currentStep || 'unknown',
        error: error instanceof Error ? error.message : String(error),
        timestamp: Date.now(),
        recoverable: false,
        retryCount: 0,
      });
      this.emit('error', { execution: this.execution, error });
      throw error;
    } finally {
      this.running = false;
      if (this.persistence) {
        await this.persistence.saveExecution(this.execution);
      }
    }

    return this.execution;
  }

  async pause(): Promise<void> {
    if (!this.running || this.paused) return;
    this.paused = true;
    this.execution.status = 'paused';
    this.emit('pause', this.execution);
    
    if (this.persistence && this.execution.currentStep) {
      await this.saveCheckpoint(this.execution.currentStep, 'pause');
    }
  }

  async resume(): Promise<FlowExecution> {
    if (!this.paused) return this.execution;
    this.paused = false;
    this.execution.status = 'running';
    this.emit('resume', this.execution);
    return this.start();
  }

  async cancel(): Promise<void> {
    this.cancelled = true;
    this.execution.status = 'cancelled';
    this.execution.endTime = Date.now();
    this.emit('cancel', this.execution);
    
    if (this.persistence) {
      await this.persistence.saveExecution(this.execution);
    }
  }

  async replayFromStep(stepId: string, modifiedInputs?: Record<string, unknown>): Promise<FlowExecution> {
    const checkpoint = this.execution.checkpoints.find(c => c.stepId === stepId);
    if (!checkpoint) {
      throw new Error(`No checkpoint found for step ${stepId}`);
    }

    const newExecution = this.createExecution();
      newExecution.state = { ...(checkpoint.state as unknown as MeshState) };
    if (modifiedInputs) {
      newExecution.state.data = { ...newExecution.state.data, ...modifiedInputs };
    }
    newExecution.state.version = (checkpoint.state as Record<string, unknown>).version as number + 1;

    this.execution = newExecution;
    this.execution.status = 'running';
    this.running = true;
    this.paused = false;
    this.cancelled = false;

    this.emit('replay', { fromStep: stepId, executionId: this.execution.id });

    try {
      await this.executeFromStep(stepId);
      this.execution.status = 'completed';
      this.execution.endTime = Date.now();
      this.emit('complete', this.execution);
    } catch (error) {
      this.execution.status = 'failed';
      this.execution.endTime = Date.now();
      throw error;
    } finally {
      this.running = false;
      if (this.persistence) {
        await this.persistence.saveExecution(this.execution);
      }
    }

    return this.execution;
  }

  private async execute(): Promise<void> {
    const startSteps = this.getStartSteps();
    if (startSteps.length === 0) {
      throw new Error('No start steps defined');
    }

    for (const step of startSteps) {
      await this.executeStep(step);
    }
  }

  private async executeFromStep(stepId: string): Promise<void> {
    await this.executeStep(stepId);
  }

  private getStartSteps(): string[] {
    const startSteps: string[] = [];
    for (const [stepId, step] of this.definition.steps) {
      if (step.type === 'start') {
        startSteps.push(stepId);
      }
    }
    return startSteps;
  }

  private async executeStep(stepId: string): Promise<void> {
    if (this.cancelled) throw new Error('Flow cancelled');
    while (this.paused) {
      await new Promise(resolve => setTimeout(resolve, 100));
    }

    const step = this.definition.steps.get(stepId);
    if (!step) {
      throw new Error(`Step ${stepId} not found`);
    }

    this.execution.currentStep = stepId;
    const context: StepContext = {
      stepId,
      executionId: this.execution.id,
      flowId: this.definition.id,
      retryCount: 0,
      startTime: Date.now(),
    };

    this.emit('step:start', { stepId, executionId: this.execution.id });
    this.recordTrace(stepId, 'start', undefined);

    let retryCount = 0;
    const maxRetries = step.options.retryPolicy?.maxAttempts || 1;

    while (retryCount <= maxRetries) {
      try {
        if (step.options.humanGate) {
          await this.waitForHumanApproval(stepId);
        }

        const result = await this.runStepHandler(step, context);
        
        if (result.success) {
          this.applyStateDiff(result.stateDiff);
          if (result.cost) {
            this.recordCost(stepId, result.cost);
          }
          this.recordTrace(stepId, 'end', result.output, result.stateDiff, result.cost);
          
          await this.handleStepCompletion(step, result);
          return;
        } else {
          throw new Error(result.error || 'Step failed');
        }
      } catch (error) {
        retryCount++;
        context.retryCount = retryCount;
        
        if (retryCount > maxRetries) {
          this.recordTrace(stepId, 'error', undefined, undefined, undefined, error instanceof Error ? error.message : String(error));
          this.execution.errors.push({
            stepId,
            error: error instanceof Error ? error.message : String(error),
            timestamp: Date.now(),
            recoverable: false,
            retryCount,
          });
          this.emit('step:error', { stepId, error, retryCount });
          throw error;
        }

        const delay = this.calculateBackoff(step.options.retryPolicy, retryCount);
        await new Promise(resolve => setTimeout(resolve, delay));
        this.emit('step:retry', { stepId, retryCount });
      }
    }
  }

  private async runStepHandler(step: DecoratedStep, context: StepContext): Promise<StepResult> {
    const handler = this.stepHandlers.get(step.id);
    if (!handler) {
      throw new Error(`No handler registered for step ${step.id}`);
    }

    const startTime = Date.now();
    try {
      const result = await handler(this.state, this.execution, context);
      return result;
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : String(error),
      };
    }
  }

  private async handleStepCompletion(step: DecoratedStep, result: StepResult): Promise<void> {
    this.emit('step:complete', { stepId: step.id, output: result.output });

    if (step.type === 'router') {
      const router = this.definition.routers.get(step.id);
      if (router) {
        const targetStep = await this.evaluateRouter(router);
        if (targetStep) {
          await this.executeStep(targetStep);
        }
        return;
      }
    }

    if (result.nextSteps && result.nextSteps.length > 0) {
      for (const nextStep of result.nextSteps) {
        await this.executeStep(nextStep);
      }
      return;
    }

    const nextSteps = this.getNextSteps(step.id);
    for (const nextStep of nextSteps) {
      await this.executeStep(nextStep);
    }
  }

  private getNextSteps(stepId: string): string[] {
    const nextSteps: string[] = [];
    for (const edge of this.definition.edges) {
      if (edge.from === stepId) {
        if (!edge.condition || this.evaluateCondition(edge.condition)) {
          nextSteps.push(edge.to);
        }
      }
    }
    return nextSteps;
  }

  private async evaluateRouter(router: DecoratedRouter): Promise<string | null> {
    const evaluator = this.routerEvaluators.get(router.id);
    if (evaluator) {
      return evaluator(this.state);
    }

    for (const route of router.routes) {
      if (this.evaluateCondition(route.condition)) {
        this.recordTrace(router.sourceStep, 'router', { route: route.targetStep, condition: route.condition });
        return route.targetStep;
      }
    }

    if (router.defaultRoute) {
      this.recordTrace(router.sourceStep, 'router', { route: router.defaultRoute, condition: 'default' });
      return router.defaultRoute;
    }

    return null;
  }

  private evaluateCondition(condition: string): boolean {
    try {
      const fn = new Function('state', 'return ' + condition);
      return fn(this.state.data);
    } catch {
      return false;
    }
  }

  private async waitForHumanApproval(stepId: string): Promise<void> {
    this.execution.status = 'paused';
    this.recordTrace(stepId, 'human_gate', { waiting: true });
    this.emit('human_gate', { stepId, executionId: this.execution.id });

    return new Promise((resolve, reject) => {
      const timeout = setTimeout(() => {
        reject(new Error('Human approval timeout'));
      }, 3600000);

      const handler = (data: { stepId: string; approved: boolean }) => {
        if (data.stepId === stepId) {
          clearTimeout(timeout);
          this.off('human_gate_response', handler);
          if (data.approved) {
            this.execution.status = 'running';
            this.recordTrace(stepId, 'human_gate', { approved: true });
            resolve();
          } else {
            this.recordTrace(stepId, 'human_gate', { approved: false });
            reject(new Error('Human rejected'));
          }
        }
      };

      this.on('human_gate_response', handler);
    });
  }

  approveHumanGate(stepId: string, approved: boolean): void {
    this.emit('human_gate_response', { stepId, approved });
  }

  private applyStateDiff(diff?: Partial<MeshState['data']>): void {
    if (!diff) return;
    this.state.data = { ...this.state.data, ...diff };
    this.state.version++;
  }

  private recordCost(stepId: string, cost: CostSnapshot): void {
    this.execution.cost.totalTokensInput += cost.tokensInput;
    this.execution.cost.totalTokensOutput += cost.tokensOutput;
    this.execution.cost.totalCostUsd += cost.costUsd;

    this.execution.cost.byStep[stepId] = cost;
    this.execution.cost.byModel[cost.model] = {
      ...this.execution.cost.byModel[cost.model],
      tokensInput: (this.execution.cost.byModel[cost.model]?.tokensInput || 0) + cost.tokensInput,
      tokensOutput: (this.execution.cost.byModel[cost.model]?.tokensOutput || 0) + cost.tokensOutput,
      costUsd: (this.execution.cost.byModel[cost.model]?.costUsd || 0) + cost.costUsd,
      model: cost.model,
    };
  }

  private recordTrace(
    stepId: string,
    type: TraceEvent['type'],
    output?: unknown,
    stateDiff?: Partial<MeshState['data']>,
    cost?: CostSnapshot,
    error?: string
  ): void {
    const traceEvent: TraceEvent = {
      id: `trace_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`,
      stepId,
      type,
      timestamp: Date.now(),
      output,
      stateDiff: stateDiff ? {
        added: Object.fromEntries(Object.keys(stateDiff).filter(k => !(k in this.state.data)).map(k => [k, stateDiff[k]])),
        modified: Object.keys(stateDiff).filter(k => k in this.state.data).reduce((acc, k) => {
          acc[k] = { old: this.state.data[k], new: stateDiff[k] };
          return acc;
        }, {} as Record<string, { old: unknown; new: unknown }>),
        removed: [],
      } : undefined,
      cost,
    };

    this.execution.trace.push(traceEvent);
    this.emit('trace', traceEvent);
  }

  private calculateBackoff(retryPolicy: RetryPolicy | undefined, attempt: number): number {
    if (!retryPolicy) return 1000;
    const base = retryPolicy.baseDelayMs || 1000;
    switch (retryPolicy.backoff) {
      case 'exponential': return base * Math.pow(2, attempt - 1);
      case 'linear': return base * attempt;
      case 'fixed':
      default: return base;
    }
  }

  async saveCheckpoint(stepId: string, reason: string): Promise<string> {
    if (!this.persistence) {
      throw new Error('Persistence not configured');
    }

    const checkpointId = await this.persistence.saveCheckpoint(
      this.execution.id,
      stepId,
      this.state,
      { reason, timestamp: Date.now() }
    );

    const checkpoint: Checkpoint = {
      id: checkpointId,
      stepId,
      state: { ...this.state },
      timestamp: Date.now(),
      metadata: { reason },
    };

    this.execution.checkpoints.push(checkpoint);
    this.recordTrace(stepId, 'checkpoint', { checkpointId, reason });
    this.emit('checkpoint', checkpoint);

    return checkpointId;
  }

  registerStepHandler(stepId: string, handler: FlowStepHandler): void {
    this.stepHandlers.set(stepId, handler);
  }

  registerRouterEvaluator(routerId: string, evaluator: (state: MeshState) => Promise<string>): void {
    this.routerEvaluators.set(routerId, evaluator);
  }

  setPersistence(adapter: PersistenceAdapter): void {
    this.persistence = adapter;
  }
}

export class FlowBuilder {
  private flowId: string;
  private name: string;
  private description: string;
  private stateSchema: JSONSchema = { type: 'object', properties: {} };
  private steps: Map<string, DecoratedStep> = new Map();
  private routers: Map<string, DecoratedRouter> = new Map();
  private edges: FlowEdge[] = [];

  constructor(flowId: string, name: string, description: string) {
    this.flowId = flowId;
    this.name = name;
    this.description = description;
  }

  setStateSchema(schema: JSONSchema): this {
    this.stateSchema = schema;
    return this;
  }

  addStartStep(
    stepId: string,
    handler: FlowStepHandler,
    options: FlowDecoratorOptions = {}
  ): this {
    const step: DecoratedStep = {
      id: stepId,
      type: 'start',
      handler,
      options: { ...options, dependsOn: [] },
    };
    this.steps.set(stepId, step);
    return this;
  }

  addListenStep(
    stepId: string,
    sourceStep: string,
    handler: FlowStepHandler,
    options: FlowDecoratorOptions = {}
  ): this {
    const step: DecoratedStep = {
      id: stepId,
      type: 'listen',
      handler,
      options: { ...options, dependsOn: [sourceStep] },
    };
    this.steps.set(stepId, step);
    this.edges.push({ from: sourceStep, to: stepId, condition: options.condition });
    return this;
  }

  addRouterStep(
    routerId: string,
    sourceStep: string,
    routes: FlowRoute[],
    defaultRoute?: string
  ): this {
    const router: DecoratedRouter = {
      id: routerId,
      sourceStep,
      routes,
      defaultRoute,
    };
    this.routers.set(routerId, router);

    const step: DecoratedStep = {
      id: routerId,
      type: 'router',
      handler: async () => ({ success: true }),
      options: { dependsOn: [sourceStep] },
    };
    this.steps.set(routerId, step);
    this.edges.push({ from: sourceStep, to: routerId });

    for (const route of routes) {
      this.edges.push({ from: routerId, to: route.targetStep, condition: route.condition });
    }
    if (defaultRoute) {
      this.edges.push({ from: routerId, to: defaultRoute });
    }

    return this;
  }

  addParallelStep(
    stepId: string,
    sourceSteps: string[],
    handler: FlowStepHandler,
    options: FlowDecoratorOptions = {}
  ): this {
    const step: DecoratedStep = {
      id: stepId,
      type: 'parallel',
      handler,
      options: { ...options, dependsOn: sourceSteps },
    };
    this.steps.set(stepId, step);
    for (const source of sourceSteps) {
      this.edges.push({ from: source, to: stepId, condition: options.condition });
    }
    return this;
  }

  addHumanGateStep(
    stepId: string,
    sourceStep: string,
    handler: FlowStepHandler,
    options: FlowDecoratorOptions = {}
  ): this {
    const step: DecoratedStep = {
      id: stepId,
      type: 'human',
      handler,
      options: { ...options, dependsOn: [sourceStep], humanGate: true },
    };
    this.steps.set(stepId, step);
    this.edges.push({ from: sourceStep, to: stepId, condition: options.condition });
    return this;
  }

  addSubflowStep(
    stepId: string,
    sourceStep: string,
    handler: FlowStepHandler,
    options: FlowDecoratorOptions = {}
  ): this {
    const step: DecoratedStep = {
      id: stepId,
      type: 'subflow',
      handler,
      options: { ...options, dependsOn: [sourceStep] },
    };
    this.steps.set(stepId, step);
    this.edges.push({ from: sourceStep, to: stepId, condition: options.condition });
    return this;
  }

  addEdge(from: string, to: string, condition?: string): this {
    this.edges.push({ from, to, condition });
    return this;
  }

  build(): FlowDefinition {
    return {
      id: this.flowId,
      name: this.name,
      description: this.description,
      stateSchema: this.stateSchema,
      steps: this.steps,
      routers: this.routers,
      edges: this.edges,
    };
  }
}

export function createFlow(
  flowId: string,
  name: string,
  description: string,
  buildFn: (builder: FlowBuilder) => FlowBuilder
): FlowDefinition {
  const builder = new FlowBuilder(flowId, name, description);
  return buildFn(builder).build();
}

export const or_ = (...conditions: string[]): string => `(${conditions.join(' || ')})`;
export const and_ = (...conditions: string[]): string => `(${conditions.join(' && ')})`;
export const not_ = (condition: string): string => `!(${condition})`;

export { MeshFlow as Flow };