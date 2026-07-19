import { FlowBuilder, FlowDefinition } from '../flow/Flow';
import type { FlowStepHandler, FlowDecoratorOptions } from '../flow/Flow';

export interface SequentialStepSpec {
  id: string;
  name: string;
  handler: FlowStepHandler;
  options?: FlowDecoratorOptions;
}

export class SequentialProcess {
  static create(
    flowId: string,
    name: string,
    description: string,
    steps: SequentialStepSpec[]
  ): FlowDefinition {
    if (steps.length === 0) {
      throw new Error('SequentialProcess requires at least one step');
    }

    const builder = new FlowBuilder(flowId, name, description);
    const first = steps[0];
    builder.addStartStep(first.id, first.handler, first.options);

    for (let i = 1; i < steps.length; i++) {
      const prev = steps[i - 1];
      const curr = steps[i];
      builder.addListenStep(curr.id, prev.id, curr.handler, curr.options);
    }

    return builder.build();
  }

  static fromStrings(
    flowId: string,
    name: string,
    description: string,
    stepHandlers: Record<string, string>
  ): FlowDefinition {
    const steps: SequentialStepSpec[] = Object.entries(stepHandlers).map(
      ([id, handlerCode]) => ({
        id,
        name: id,
        handler: (async (s, e, c) =>
          new Function(
            'state',
            'execution',
            'context',
            `return (${handlerCode})(state, execution, context)`
          )(s, e, c)) as FlowStepHandler,
      })
    );
    return SequentialProcess.create(flowId, name, description, steps);
  }
}
