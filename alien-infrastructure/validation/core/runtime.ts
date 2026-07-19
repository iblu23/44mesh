import type { ValidationCheckDefinition, ValidationCheckInput, ValidationCheckResult } from '../contracts/types';

export async function runWithTimeout<T>(task: Promise<T>, timeoutMs: number, timeoutMessage: string): Promise<T> {
  let timeout: NodeJS.Timeout | undefined;
  const timeoutPromise = new Promise<never>((_, reject) => {
    timeout = setTimeout(() => reject(new Error(timeoutMessage)), timeoutMs);
  });
  try {
    return await Promise.race([task, timeoutPromise]);
  } finally {
    if (timeout) {
      clearTimeout(timeout);
    }
  }
}

export async function runCheckWithRetry(
  check: ValidationCheckDefinition,
  input: ValidationCheckInput,
  attempts: number,
  backoffMs: number,
): Promise<ValidationCheckResult> {
  let lastError: unknown;
  const maxAttempts = Math.max(1, attempts);

  for (let attempt = 1; attempt <= maxAttempts; attempt += 1) {
    const started = Date.now();
    try {
      const result = await runWithTimeout(
        check.run(input),
        check.timeoutMs || 30_000,
        `Check timed out: ${check.name}`,
      );
      return { ...result, duration_ms: result.duration_ms || Date.now() - started };
    } catch (error) {
      lastError = error;
      if (attempt < maxAttempts) {
        const waitMs = backoffMs * 2 ** (attempt - 1);
        await new Promise((resolve) => setTimeout(resolve, waitMs));
      }
    }
  }

  const message = lastError instanceof Error ? lastError.message : 'Unknown check error';
  return {
    check_name: check.name,
    domain: check.domain,
    version: '1.0.0',
    status: 'error',
    details: message,
    metrics: {},
    duration_ms: 0,
    artifacts: [],
    timestamp: new Date().toISOString(),
  };
}

export async function runChecksDeterministic(
  checks: ValidationCheckDefinition[],
  inputFactory: (check: ValidationCheckDefinition) => ValidationCheckInput,
  maxParallel: number,
  attempts: number,
  backoffMs: number,
): Promise<ValidationCheckResult[]> {
  const sorted = [...checks].sort((a, b) => a.name.localeCompare(b.name));
  const results: Array<ValidationCheckResult | undefined> = new Array(sorted.length);
  const parallel = Math.max(1, maxParallel);

  for (let i = 0; i < sorted.length; i += parallel) {
    const slice = sorted.slice(i, i + parallel);
    const chunkResults = await Promise.all(
      slice.map((check) => runCheckWithRetry(check, inputFactory(check), attempts, backoffMs)),
    );
    chunkResults.forEach((result, idx) => {
      results[i + idx] = result;
    });
  }

  return results.filter((result): result is ValidationCheckResult => Boolean(result));
}
