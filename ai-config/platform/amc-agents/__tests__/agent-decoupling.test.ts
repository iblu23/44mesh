import { describe, expect, it } from 'vitest';

import { validateAgentDecoupling } from '../validation/validate-agent-decoupling';
import { execute as executeEngineering } from '../core/EngineeringAgent';

describe('alien-agents decoupling validation', () => {
  it('passes static decoupling checks', async () => {
    const report = await validateAgentDecoupling();
    expect(report.pass).toBe(true);
    expect(report.checkedAgents).toBeGreaterThanOrEqual(15);
  });

  it('EngineeringAgent uses execute(context, systems) contract', async () => {
    const result = await executeEngineering(
      {
        taskId: 't-1',
        stepId: 's-1',
        intent: 'implement phase 3',
        correlationId: 'corr-123456',
        timestampIso: new Date().toISOString(),
        payload: {
          targetPaths: ['alien-agents/core/EngineeringAgent/index.ts'],
          changeSummary: 'apply scaffold',
        },
      },
      {
        allowedSystems: [
          {
            id: 'system-05-validation-pipeline',
            version: '1.0.0',
            capabilities: ['validate'],
          },
          {
            id: 'system-10-core-web-vitals-performance-optimizer',
            version: '1.0.0',
            capabilities: ['performance-budget'],
          },
        ],
        capabilityTags: ['stateless', 'injected-dependencies'],
      }
    );

    expect(result.ok).toBe(true);
    expect(result.output.appliedViaDependencyInjection).toBe(true);
  });
});
