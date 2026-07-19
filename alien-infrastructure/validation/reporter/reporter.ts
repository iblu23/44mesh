import path from 'node:path';

import type { ValidationRunOutput, ValidationStageResult } from '../contracts/types';

function summarizeStage(stage: ValidationStageResult): string {
  const failCount = stage.checks.filter((check) => check.status === 'fail').length;
  const errorCount = stage.checks.filter((check) => check.status === 'error').length;
  return `- ${stage.stage}: ${stage.status} (${stage.checks.length} checks, ${failCount} fail, ${errorCount} error)`;
}

export function buildHumanReport(output: ValidationRunOutput): string {
  const header = [
    '# Validation Pipeline Report',
    '',
    `Run ID: ${output.provenance.runId}`,
    `Environment: ${output.provenance.environment}`,
    `Pipeline Version: ${output.provenance.pipelineVersion}`,
    `Status: ${output.summary.status}`,
    `Duration: ${output.summary.durationMs}ms`,
    '',
    '## Stages',
    ...output.stages.map(summarizeStage),
    '',
    '## Reviewer Certificate',
    `Reviewer: ${output.reviewerCertificate.reviewer}`,
    `Accepted: ${output.reviewerCertificate.accepted}`,
    `Reason: ${output.reviewerCertificate.reason}`,
  ];

  const checkLines = output.stages.flatMap((stage) => {
    const title = ['', `### ${stage.stage}`];
    const lines = stage.checks.map((check) => `- [${check.status}] ${check.check_name}: ${check.details}`);
    return [...title, ...lines];
  });

  return [...header, ...checkLines, ''].join('\n');
}

export function resolveReportPaths(baseDir: string): { machinePath: string; humanPath: string } {
  return {
    machinePath: path.join(baseDir, 'reports', 'report.json'),
    humanPath: path.join(baseDir, 'reports', 'report.md'),
  };
}
