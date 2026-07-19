import fs from 'node:fs';
import path from 'node:path';
import { describe, expect, it } from 'vitest';

import { ValidationPipeline } from '../index';

describe('ValidationPipeline', () => {
  it('runs deterministically with the same run id and dry-run input', async () => {
    const runId = 'phase6-deterministic-test';
    const first = await ValidationPipeline.run({ runId, dryRun: true });
    const second = await ValidationPipeline.run({ runId, dryRun: true });

    expect(first.provenance.stageOrder).toEqual(second.provenance.stageOrder);
    expect(first.summary.totalChecks).toEqual(second.summary.totalChecks);
    expect(first.stages.map((s) => s.stage)).toEqual(['performance', 'accessibility', 'compliance']);
  });

  it('persists machine and human reports', async () => {
    const runId = 'phase6-persistence-test';
    const output = await ValidationPipeline.run({ runId, dryRun: true });

    expect(fs.existsSync(output.reports.machinePath)).toBe(true);
    expect(fs.existsSync(output.reports.humanPath)).toBe(true);
  });

  it('emits reviewer certificate with independence validation', async () => {
    const runId = 'phase6-reviewer-test';
    const output = await ValidationPipeline.run({ runId, dryRun: true });

    expect(output.reviewerCertificate.reviewer.length).toBeGreaterThan(0);
    expect(output.reviewerCertificate.signature.length).toBeGreaterThan(10);
    expect(output.reviewerCertificate.accepted).toBe(true);
  });

  it('supports config validation via override file', async () => {
    const tempConfigPath = path.join(process.cwd(), 'alien-infrastructure/validation/examples/test-config.json');
    const output = await ValidationPipeline.run({ configPath: tempConfigPath, runId: 'phase6-config-test', dryRun: true });

    expect(output.provenance.environment).toBe('staging');
    expect(output.provenance.stageOrder).toEqual(['performance', 'accessibility', 'compliance']);
  });
});
