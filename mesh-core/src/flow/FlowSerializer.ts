import { FlowDefinition, FlowBuilder } from './Flow';
import type { FlowStepHandler, DecoratedStep, DecoratedRouter, FlowDecoratorOptions } from './Flow';
import type { FlowEdge, FlowRoute } from '../types';

export interface SerializableFlow {
  id: string;
  name: string;
  description: string;
  formatVersion: number;
  steps: SerializableStep[];
  routers: SerializableRouter[];
  edges: SerializableEdge[];
}

export interface SerializableStep {
  id: string;
  type: 'start' | 'listen' | 'router' | 'parallel' | 'human' | 'subflow';
  sourceStep?: string;
  sourceSteps?: string[];
  options?: FlowDecoratorOptions;
  routes?: FlowRoute[];
  defaultRoute?: string;
  handlerCode?: string;
}

export interface SerializableRouter {
  id: string;
  sourceStep: string;
  routes: FlowRoute[];
  defaultRoute?: string;
}

export interface SerializableEdge {
  from: string;
  to: string;
  condition?: string;
}

export class FlowSerializer {
  static toJSON(definition: FlowDefinition, handlerCodes?: Record<string, string>): SerializableFlow {
    const steps: SerializableStep[] = [];
    for (const [stepId, step] of definition.steps) {
      const serialized: SerializableStep = {
        id: stepId,
        type: step.type,
        options: step.options,
        handlerCode: handlerCodes?.[stepId] || step.handler?.toString(),
      };
      if (step.sourceStep) serialized.sourceStep = step.sourceStep;
      if (step.options.dependsOn && step.options.dependsOn.length > 1) {
        serialized.sourceSteps = step.options.dependsOn;
      }
      steps.push(serialized);
    }

    const routers: SerializableRouter[] = [];
    for (const [routerId, router] of definition.routers) {
      routers.push({
        id: routerId,
        sourceStep: router.sourceStep,
        routes: router.routes,
        defaultRoute: router.defaultRoute,
      });
    }

    return {
      id: definition.id,
      name: definition.name,
      description: definition.description,
      formatVersion: 1,
      steps,
      routers,
      edges: definition.edges,
    };
  }

  static fromJSON(json: SerializableFlow, handlerMap?: Record<string, FlowStepHandler>): FlowDefinition {
    const builder = new FlowBuilder(json.id, json.name, json.description);

    const stubHandler: FlowStepHandler = async () => ({ success: true });

    for (const step of json.steps) {
      const handler = handlerMap?.[step.id] || stubHandler;

      switch (step.type) {
        case 'start':
          builder.addStartStep(step.id, handler, step.options);
          break;
        case 'listen':
          if (step.sourceStep) builder.addListenStep(step.id, step.sourceStep, handler, step.options);
          break;
        case 'router':
          builder.addRouterStep(step.id, step.sourceStep || '', step.routes || [], step.defaultRoute);
          break;
        case 'parallel':
          builder.addParallelStep(step.id, step.sourceSteps || [], handler, step.options);
          break;
        case 'human':
          if (step.sourceStep) builder.addHumanGateStep(step.id, step.sourceStep, handler, step.options);
          break;
        case 'subflow':
          if (step.sourceStep) builder.addSubflowStep(step.id, step.sourceStep, handler, step.options);
          break;
      }
    }

    for (const edge of json.edges) {
      builder.addEdge(edge.from, edge.to, edge.condition);
    }

    return builder.build();
  }

  static toJSONString(definition: FlowDefinition, handlerCodes?: Record<string, string>, pretty = true): string {
    return JSON.stringify(FlowSerializer.toJSON(definition, handlerCodes), null, pretty ? 2 : undefined);
  }

  static fromJSONString(json: string, handlerMap?: Record<string, FlowStepHandler>): FlowDefinition {
    const parsed: SerializableFlow = JSON.parse(json);
    return FlowSerializer.fromJSON(parsed, handlerMap);
  }

  static toYAMLString(definition: FlowDefinition): string {
    const serializable = FlowSerializer.toJSON(definition);
    const lines: string[] = [];
    lines.push(`id: "${serializable.id}"`);
    lines.push(`name: "${serializable.name}"`);
    lines.push(`description: "${serializable.description}"`);
    lines.push(`formatVersion: ${serializable.formatVersion}`);
    lines.push('');
    lines.push('steps:');
    for (const step of serializable.steps) {
      lines.push(`  - id: "${step.id}"`);
      lines.push(`    type: ${step.type}`);
      if (step.sourceStep) lines.push(`    sourceStep: "${step.sourceStep}"`);
      if (step.sourceSteps?.length) lines.push(`    sourceSteps: [${step.sourceSteps.map(s => `"${s}"`).join(', ')}]`);
      if (step.routes?.length) {
        lines.push('    routes:');
        for (const r of step.routes) {
          lines.push(`      - condition: "${r.condition ?? ''}"`);
          lines.push(`        targetStep: "${r.targetStep}"`);
        }
      }
      if (step.defaultRoute) lines.push(`    defaultRoute: "${step.defaultRoute}"`);
      if (step.options && Object.keys(step.options).length > 0) {
        lines.push(`    options: ${JSON.stringify(step.options)}`);
      }
    }
    if (serializable.routers.length > 0) {
      lines.push('');
      lines.push('routers:');
      for (const r of serializable.routers) {
        lines.push(`  - id: "${r.id}"`);
        lines.push(`    sourceStep: "${r.sourceStep}"`);
        lines.push('    routes:');
        for (const route of r.routes) {
          lines.push(`      - condition: "${route.condition ?? ''}"`);
          lines.push(`        targetStep: "${route.targetStep}"`);
        }
        if (r.defaultRoute) lines.push(`    defaultRoute: "${r.defaultRoute}"`);
      }
    }
    if (serializable.edges.length > 0) {
      lines.push('');
      lines.push('edges:');
      for (const e of serializable.edges) {
        lines.push(`  - from: "${e.from}"`);
        lines.push(`    to: "${e.to}"`);
        if (e.condition) lines.push(`    condition: "${e.condition}"`);
      }
    }
    return lines.join('\n');
  }
}
