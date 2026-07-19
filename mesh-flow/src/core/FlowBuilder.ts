/**
 * FlowBuilder - Fluent API for constructing Flow definitions
 */

import {
  FlowDefinition,
  FlowSpec,
  FlowStep,
  FlowEdge,
  FlowRouter,
  FlowRoute,
  JSONSchema,
  MeshState,
  MeshContext,
  RetryPolicy,
} from '../types';

export interface FlowBuilderOptions {
  stateSchema?: JSONSchema;
}

export class FlowBuilder {
  private flowId: string;
  private name: string;
  private description: string;
  private stateSchema: JSONSchema = { type: 'object', properties: {} };
  private steps: Map<string, FlowStep> = new Map();
  private edges: FlowEdge[] = [];
  private routers: Map<string, FlowRouter> = new Map();
  private stepHandlers: Map<string, (state: MeshState, context: any) => Promise<any>> = new Map();
  private routerEvaluators: Map<string, (state: MeshState) => Promise<string>> = new Map();

  constructor(flowId: string, name: string, description: string, options: FlowBuilderOptions = {}) {
    this.flowId = flowId;
    this.name = name;
    this.description = description;
    if (options.stateSchema) {
      this.stateSchema = options.stateSchema;
    }
  }

  setStateSchema(schema: JSONSchema): this {
    this.stateSchema = schema;
    return this;
  }

  addStartStep(
    stepId: string,
    handler: (state: MeshState, context: any) => Promise<any>,
    options: { condition?: string; retryPolicy?: RetryPolicy; timeoutSeconds?: number } = {}
  ): this {
    const step: FlowStep = {
      id: stepId,
      type: 'crew',
      config: { handler: stepId },
      condition: options.condition,
      retryPolicy: options.retryPolicy,
      timeoutSeconds: options.timeoutSeconds,
    };
    this.steps.set(stepId, step);
    this.stepHandlers.set(stepId, handler);
    return this;
  }

  addListenStep(
    stepId: string,
    sourceStep: string,
    handler: (state: MeshState, context: any) => Promise<any>,
    options: { 
      condition?: string; 
      dependsOn?: string[]; 
      retryPolicy?: RetryPolicy; 
      timeoutSeconds?: number; 
      humanGate?: boolean 
    } = {}
  ): this {
    const step: FlowStep = {
      id: stepId,
      type: 'crew',
      config: { handler: stepId },
      dependsOn: options.dependsOn ? [sourceStep, ...options.dependsOn] : [sourceStep],
      condition: options.condition,
      retryPolicy: options.retryPolicy,
      timeoutSeconds: options.timeoutSeconds,
      humanGate: options.humanGate,
    };
    this.steps.set(stepId, step);
    this.stepHandlers.set(stepId, handler);
    this.edges.push({ from: sourceStep, to: stepId, condition: options.condition });
    return this;
  }

  addParallelStep(
    stepId: string,
    sourceSteps: string[],
    handler: (state: MeshState, context: any) => Promise<any>,
    options: { 
      condition?: string; 
      retryPolicy?: RetryPolicy; 
      timeoutSeconds?: number 
    } = {}
  ): this {
    const step: FlowStep = {
      id: stepId,
      type: 'parallel',
      config: { handler: stepId, sourceSteps },
      dependsOn: sourceSteps,
      condition: options.condition,
      retryPolicy: options.retryPolicy,
      timeoutSeconds: options.timeoutSeconds,
    };
    this.steps.set(stepId, step);
    this.stepHandlers.set(stepId, handler);
    for (const source of sourceSteps) {
      this.edges.push({ from: source, to: stepId, condition: options.condition });
    }
    return this;
  }

  addRouterStep(
    routerId: string,
    sourceStep: string,
    routes: FlowRoute[],
    defaultRoute?: string,
    evaluator?: (state: MeshState) => Promise<string>
  ): this {
    const router: FlowRouter = {
      id: routerId,
      sourceStep,
      routes,
      defaultRoute,
    };
    this.routers.set(routerId, router);
    if (evaluator) {
      this.routerEvaluators.set(routerId, evaluator);
    }
    return this;
  }

  addHumanGateStep(
    stepId: string,
    sourceStep: string,
    handler: (state: MeshState, context: any) => Promise<any>,
    options: { condition?: string; retryPolicy?: RetryPolicy; timeoutSeconds?: number } = {}
  ): this {
    const step: FlowStep = {
      id: stepId,
      type: 'human',
      config: { handler: stepId },
      dependsOn: [sourceStep],
      condition: options.condition,
      retryPolicy: options.retryPolicy,
      timeoutSeconds: options.timeoutSeconds,
      humanGate: true,
    };
    this.steps.set(stepId, step);
    this.stepHandlers.set(stepId, handler);
    this.edges.push({ from: sourceStep, to: stepId, condition: options.condition });
    return this;
  }

  addSubflowStep(
    stepId: string,
    sourceStep: string,
    handler: (state: MeshState, context: any) => Promise<any>,
    options: { condition?: string; retryPolicy?: RetryPolicy; timeoutSeconds?: number } = {}
  ): this {
    const step: FlowStep = {
      id: stepId,
      type: 'subflow',
      config: { handler: stepId, subflowId: stepId },
      dependsOn: [sourceStep],
      condition: options.condition,
      retryPolicy: options.retryPolicy,
      timeoutSeconds: options.timeoutSeconds,
    };
    this.steps.set(stepId, step);
    this.stepHandlers.set(stepId, handler);
    this.edges.push({ from: sourceStep, to: stepId, condition: options.condition });
    return this;
  }

  addEdge(from: string, to: string, condition?: string): this {
    this.edges.push({ from, to, condition });
    return this;
  }

  setRouterEvaluator(routerId: string, evaluator: (state: MeshState) => Promise<string>): this {
    this.routerEvaluators.set(routerId, evaluator);
    return this;
  }

  build(): FlowDefinition {
    const flowSpec: FlowSpec = {
      id: this.flowId,
      name: this.name,
      description: this.description,
      stateSchema: this.stateSchema,
      steps: Array.from(this.steps.values()),
      edges: this.edges,
      routers: Array.from(this.routers.values()),
      metadata: {},
    };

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

  getStepHandler(stepId: string): ((state: MeshState, context: any) => Promise<any>) | undefined {
    return this.stepHandlers.get(stepId);
  }

  getRouterEvaluator(routerId: string): ((state: MeshState) => Promise<string>) | undefined {
    return this.routerEvaluators.get(routerId);
  }

  getSteps(): Map<string, FlowStep> {
    return new Map(this.steps);
  }

  getEdges(): FlowEdge[] {
    return [...this.edges];
  }

  getRouters(): Map<string, FlowRouter> {
    return new Map(this.routers);
  }
}

export function coreCreateFlow(
  flowId: string,
  name: string,
  description: string,
  buildFn: (builder: FlowBuilder) => FlowBuilder
): FlowDefinition {
  const builder = new FlowBuilder(flowId, name, description);
  buildFn(builder);
  return builder.build();
}