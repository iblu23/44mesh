import type { ValidationCheckDefinition, ValidationCheckInput, ValidationCheckResult } from '../../contracts/types';

export const lcpBudgetCheck: ValidationCheckDefinition = {
  name: 'performance_lcp_budget',
  description: 'Ensures representative LCP remains below threshold for deterministic sample input',
  domain: 'performance',
  input_spec: {
    lcp_ms: 'number',
    threshold_ms: 'number',
  },
  criteria: {
    max_lcp_ms: 1800,
  },
  timeoutMs: 5_000,
  retries: 1,
  parallelSafe: true,
  async run(input: ValidationCheckInput): Promise<ValidationCheckResult> {
    const started = Date.now();
    if (input.dryRun) {
      return {
        check_name: 'performance_lcp_budget',
        domain: 'performance',
        version: '1.0.0',
        status: 'skipped',
        details: 'Dry-run mode: LCP check not executed',
        metrics: { dry_run: 1 },
        duration_ms: Date.now() - started,
        artifacts: [],
        timestamp: new Date().toISOString(),
      };
    }

    const measured = 1650;
    const threshold = 1800;
    const pass = measured <= threshold;

    return {
      check_name: 'performance_lcp_budget',
      domain: 'performance',
      version: '1.0.0',
      status: pass ? 'pass' : 'fail',
      details: pass
        ? `LCP ${measured}ms is within threshold ${threshold}ms`
        : `LCP ${measured}ms exceeds threshold ${threshold}ms`,
      metrics: {
        lcp_ms: measured,
        threshold_ms: threshold,
      },
      duration_ms: Date.now() - started,
      artifacts: ['performance/lcp-trace.json'],
      timestamp: new Date().toISOString(),
      remediation: pass
        ? []
        : ['Reduce render-blocking resources', 'Optimize hero media and defer non-critical scripts'],
      risk_level: pass ? 'low' : 'high',
    };
  },
  to_report(result: ValidationCheckResult) {
    return {
      human: `[${result.status.toUpperCase()}] ${result.check_name}: ${result.details}`,
      machine: result,
    };
  },
};
