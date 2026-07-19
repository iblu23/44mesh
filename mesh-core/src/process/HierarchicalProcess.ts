import { FlowBuilder, FlowDefinition } from '../flow/Flow';
import type { FlowStepHandler, StepResult, StepContext } from '../flow/Flow';
import type { MeshState, FlowExecution } from '../types';

export interface WorkerSpec {
  id: string;
  name: string;
  handler: FlowStepHandler;
  options?: Record<string, unknown>;
}

export interface HierarchicalProcessConfig {
  flowId: string;
  name: string;
  description: string;
  managerHandler: FlowStepHandler;
  workers: WorkerSpec[];
  parallelWorkers?: boolean;
}

export class HierarchicalProcess {
  static create(config: HierarchicalProcessConfig): FlowDefinition {
    const { flowId, name, description, managerHandler, workers } = config;
    const parallel = config.parallelWorkers ?? false;

    const builder = new FlowBuilder(flowId, name, description);

    // Manager delegator step: produces a list of which workers to call
    const delegatorStepId = `${flowId}_delegator`;
    builder.addStartStep(
      delegatorStepId,
      async (state, execution, context) => {
        state.data._workerCount = workers.length;
        state.data._workerResults = {};
        state.data._workerErrors = {};
        return managerHandler(state, execution, context);
      }
    );

    // Register each worker
    for (const worker of workers) {
      const workerOpts: Record<string, unknown> = {};
      if (parallel) {
        // In parallel mode, each worker depends only on delegator
        builder.addListenStep(worker.id, delegatorStepId, worker.handler, worker.options as any);
      } else {
        // In sequential mode, chain workers
        const prevWorkerId =
          workers.indexOf(worker) === 0
            ? delegatorStepId
            : workers[workers.indexOf(worker) - 1].id;
        builder.addListenStep(worker.id, prevWorkerId, worker.handler, worker.options as any);
      }
    }

    // Collector step: runs after all workers complete
    const lastWorkerId = workers.length > 0 ? workers[workers.length - 1].id : delegatorStepId;
    const collectorId = `${flowId}_collector`;

    if (parallel) {
      builder.addParallelStep(collectorId, workers.map(w => w.id), async (state) => {
        const results: Record<string, unknown> = {};
        for (const w of workers) {
          results[w.id] = state.data[w.id] || null;
        }
        state.data._workerResults = results;
        return { success: true, stateDiff: { _workerResults: results } as any };
      });
    } else {
      builder.addListenStep(collectorId, lastWorkerId, async (state) => {
        const results: Record<string, unknown> = {};
        for (const w of workers) {
          results[w.id] = state.data[w.id] || null;
        }
        return { success: true, stateDiff: { _workerResults: results } as any };
      });
    }

    return builder.build();
  }
}
