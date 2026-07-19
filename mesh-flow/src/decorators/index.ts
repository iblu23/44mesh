/**
 * Flow Decorators - @start, @listen, @router, @parallel, @humanGate decorators
 */

import { 
  FlowBuilder, 
  FlowDecoratorOptions, 
  FlowRoute,
  FlowStepHandler,
  createFlow as coreCreateFlow,
  FlowDefinition
} from './Flow';

const flowRegistry = new Map<string, FlowBuilder>();

export function start(options: FlowDecoratorOptions = {}) {
  return function (target: any, propertyKey: string, descriptor: PropertyDescriptor) {
    const flowId = getFlowId(target);
    let builder = flowRegistry.get(flowId);
    if (!builder) {
      builder = new FlowBuilder(flowId, target.constructor.name, '');
      flowRegistry.set(flowId, builder);
    }
    
    builder.addStartStep(propertyKey, descriptor.value, options);
    return descriptor;
  };
}

export function listen(sourceStep: string | string[], options: FlowDecoratorOptions = {}) {
  return function (target: any, propertyKey: string, descriptor: PropertyDescriptor) {
    const flowId = getFlowId(target);
    let builder = flowRegistry.get(flowId);
    if (!builder) {
      builder = new FlowBuilder(flowId, target.constructor.name, '');
      flowRegistry.set(flowId, builder);
    }

    const sources = Array.isArray(sourceStep) ? sourceStep : [sourceStep];
    for (const source of sources) {
      builder.addListenStep(propertyKey, source, descriptor.value, options);
    }
    return descriptor;
  };
}

export function router(sourceStep: string, routes: FlowRoute[], defaultRoute?: string) {
  return function (target: any, propertyKey: string, descriptor: PropertyDescriptor) {
    const flowId = getFlowId(target);
    let builder = flowRegistry.get(flowId);
    if (!builder) {
      builder = new FlowBuilder(flowId, target.constructor.name, '');
      flowRegistry.set(flowId, builder);
    }

    builder.addRouterStep(`${propertyKey}_router`, sourceStep, routes, defaultRoute);
    return descriptor;
  };
}

export function parallel(sourceSteps: string | string[], options: FlowDecoratorOptions = {}) {
  return function (target: any, propertyKey: string, descriptor: PropertyDescriptor) {
    const flowId = getFlowId(target);
    let builder = flowRegistry.get(flowId);
    if (!builder) {
      builder = new FlowBuilder(flowId, target.constructor.name, '');
      flowRegistry.set(flowId, builder);
    }

    const sources = Array.isArray(sourceSteps) ? sourceSteps : [sourceSteps];
    builder.addParallelStep(propertyKey, sources, descriptor.value, options);
    return descriptor;
  };
}

export function humanGate(sourceStep: string, options: FlowDecoratorOptions = {}) {
  return function (target: any, propertyKey: string, descriptor: PropertyDescriptor) {
    const flowId = getFlowId(target);
    let builder = flowRegistry.get(flowId);
    if (!builder) {
      builder = new FlowBuilder(flowId, target.constructor.name, '');
      flowRegistry.set(flowId, builder);
    }

    builder.addHumanGateStep(propertyKey, sourceStep, descriptor.value, options);
    return descriptor;
  };
}

export function subflow(sourceStep: string, options: FlowDecoratorOptions = {}) {
  return function (target: any, propertyKey: string, descriptor: PropertyDescriptor) {
    const flowId = getFlowId(target);
    let builder = flowRegistry.get(flowId);
    if (!builder) {
      builder = new FlowBuilder(flowId, target.constructor.name, '');
      flowRegistry.set(flowId, builder);
    }

    builder.addSubflowStep(propertyKey, sourceStep, descriptor.value, options);
    return descriptor;
  };
}

export function flow(flowId: string, name: string, description: string) {
  return function (target: any) {
    const builder = flowRegistry.get(flowId);
    if (builder) {
      const definition = builder.build();
      Object.defineProperty(target, '__flowDefinition__', {
        value: definition,
        writable: false,
        enumerable: false,
        configurable: false,
      });
    }
    return target;
  };
}

export function stateSchema(schema: Record<string, any>) {
  return function (target: any) {
    const flowId = getFlowId(target);
    let builder = flowRegistry.get(flowId);
    if (!builder) {
      builder = new FlowBuilder(flowId, target.constructor.name, '');
      flowRegistry.set(flowId, builder);
    }
    builder.setStateSchema({
      type: 'object',
      properties: schema,
      required: Object.keys(schema).filter(k => schema[k].required !== false),
    });
    return target;
  };
}

function getFlowId(target: any): string {
  if (target.__flowId__) return target.__flowId__;
  const flowId = target.constructor.name + '_' + Math.random().toString(36).substr(2, 9);
  target.__flowId__ = flowId;
  return flowId;
}

export function getFlowDefinition(target: any): FlowDefinition | undefined {
  return target.__flowDefinition__;
}

export function getFlowBuilder(flowId: string): FlowBuilder | undefined {
  return flowRegistry.get(flowId);
}

export function clearFlowRegistry(): void {
  flowRegistry.clear();
}

export interface DecoratedFlowClass {
  new (...args: any[]): any;
  __flowDefinition__?: FlowDefinition;
  __flowId__?: string;
}

export function defineFlow<
  TState extends Record<string, any> = Record<string, any>
>(
  flowId: string,
  name: string,
  description: string,
  buildFn: (builder: FlowBuilder) => FlowBuilder
): FlowDefinition {
  return coreCreateFlow(flowId, name, description, buildFn);
}

export function defineFlowClass<
  TState extends Record<string, any> = Record<string, any>
>(
  flowId: string,
  name: string,
  description: string
) {
  return function <T extends { new (...args: any[]): any }>(constructor: T) {
    const builder = new FlowBuilder(flowId, name, description);
    const instance = new constructor();
    
    if (instance.buildFlow) {
      instance.buildFlow(builder);
    }
    
    Object.defineProperty(constructor, '__flowDefinition__', {
      value: builder.build(),
      writable: false,
      enumerable: false,
      configurable: false,
    });
    
    Object.defineProperty(constructor, '__flowId__', {
      value: flowId,
      writable: false,
      enumerable: false,
      configurable: false,
    });

    return constructor;
  };
}

export const or_ = (...conditions: string[]): string => `(${conditions.join(' || ')})`;
export const and_ = (...conditions: string[]): string => `(${conditions.join(' && ')})`;
export const not_ = (condition: string): string => `!(${condition})`;

export { FlowBuilder } from './Flow';
export { FlowDecoratorOptions, FlowRoute, FlowStepHandler, FlowDefinition } from './Flow';