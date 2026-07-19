import contract from './contract.json';
import type { AgentManifest, AgentResult, InputContext, StatelessExecute, SystemsBinding } from '../../contracts/interfaces';

export const manifest: AgentManifest = contract as AgentManifest;

function validatePreconditions(context: InputContext, systems: SystemsBinding): string[] {
  const errors: string[] = [];
  if (!context.intent || context.intent.trim().length === 0) {
    errors.push('Missing context.intent');
  }
  if (!Array.isArray(systems.allowedSystems) || systems.allowedSystems.length === 0) {
    errors.push('systems.allowedSystems must be non-empty');
  }
  return errors;
}

export const execute: StatelessExecute = async (
  context: InputContext,
  systems: SystemsBinding
): Promise<AgentResult> => {
  const preconditionErrors = validatePreconditions(context, systems);
  if (preconditionErrors.length > 0) {
    return {
      ok: false,
      agentId: manifest.id,
      consumedSystems: [],
      output: {},
      errors: preconditionErrors,
    };
  }

  const allowed = new Set(systems.allowedSystems.map((s) => s.id));
  const consumedSystems = manifest.dependencies.filter((id) => allowed.has(id));

  return {
    ok: true,
    agentId: manifest.id,
    consumedSystems,
    output: {
      responsibility: manifest.responsibility,
      taskId: context.taskId,
      stepId: context.stepId,
      parallelizable: manifest.executionContract.parallelizable,
      idempotent: manifest.executionContract.idempotent,
    },
  };
};
