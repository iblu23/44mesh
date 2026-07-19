import contract from './contract.json';
import type { AgentManifest, AgentResult, InputContext, SystemsBinding } from '../../contracts/interfaces';

export const manifest: AgentManifest = contract as AgentManifest;

interface EngineeringPlan {
  targetPaths: string[];
  changeSummary: string;
}

function extractPlan(context: InputContext): EngineeringPlan | null {
  const payload = context.payload as { targetPaths?: unknown; changeSummary?: unknown };
  if (!Array.isArray(payload.targetPaths) || typeof payload.changeSummary !== 'string') {
    return null;
  }

  return {
    targetPaths: payload.targetPaths.filter((item): item is string => typeof item === 'string'),
    changeSummary: payload.changeSummary,
  };
}

export async function execute(context: InputContext, systems: SystemsBinding): Promise<AgentResult> {
  const plan = extractPlan(context);
  if (!plan) {
    return {
      ok: false,
      agentId: manifest.id,
      consumedSystems: [],
      output: {},
      errors: ['EngineeringAgent requires payload.targetPaths[] and payload.changeSummary'],
    };
  }

  const availableSystemIds = new Set(systems.allowedSystems.map((s) => s.id));
  const consumedSystems = manifest.dependencies.filter((id) => availableSystemIds.has(id));

  return {
    ok: true,
    agentId: manifest.id,
    consumedSystems,
    output: {
      mode: 'stateless-execute',
      appliedViaDependencyInjection: true,
      changeIntent: plan.changeSummary,
      targetCount: plan.targetPaths.length,
      timeoutMs: manifest.executionContract.timeoutMs,
      retryPolicy: manifest.executionContract.retryPolicy,
    },
  };
}
