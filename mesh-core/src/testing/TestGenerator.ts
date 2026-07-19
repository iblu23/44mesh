import type { Language } from '../types';

export type TestFramework = 'vitest' | 'jest' | 'mocha' | 'pytest' | 'go_test' | 'cargo_test' | 'junit' | 'nunit';

export interface TestCase {
  id: string;
  name: string;
  input: unknown;
  expected: unknown;
  assertion: 'equals' | 'throws' | 'matches' | 'truthy' | 'falsy';
}

export interface TestFile {
  path: string;
  language: Language;
  framework: TestFramework;
  content: string;
  testCases: TestCase[];
}

export interface TestRunResult {
  file: string;
  language: Language;
  framework: TestFramework;
  passed: number;
  failed: number;
  total: number;
  durationMs: number;
  output: string;
  errors: string[];
  success: boolean;
}

export interface EvaluationResult {
  compiles: boolean;
  testsPass: boolean;
  lintClean: boolean;
  securityScan: 'pass' | 'warn' | 'fail';
  coverage?: number;
  testResults: TestRunResult[];
  errors: string[];
  score: number;
}

export interface PropertyConfig {
  iterations: number;
  minInputSize: number;
  maxInputSize: number;
  seed?: number;
}

export const DEFAULT_PROPERTY_CONFIG: PropertyConfig = {
  iterations: 100,
  minInputSize: 1,
  maxInputSize: 100,
};

const FRAMEWORK_MAP: Record<string, TestFramework> = {
  typescript: 'vitest',
  javascript: 'vitest',
  python: 'pytest',
  go: 'go_test',
  rust: 'cargo_test',
  java: 'junit',
  csharp: 'nunit',
};

export function defaultFramework(language: Language): TestFramework {
  return FRAMEWORK_MAP[language] || 'vitest';
}

export function generateTestCode(
  functionName: string,
  testCases: TestCase[],
  language: Language,
  framework?: TestFramework,
): string {
  const fw = framework || defaultFramework(language);
  switch (language) {
    case 'typescript':
    case 'javascript':
      return generateJSTest(functionName, testCases, fw);
    case 'python':
      return generatePyTest(functionName, testCases);
    case 'go':
      return generateGoTest(functionName, testCases);
    case 'rust':
      return generateRustTest(functionName, testCases);
    default:
      return generateJSTest(functionName, testCases, 'vitest');
  }
}

function escapeValue(val: unknown): string {
  if (typeof val === 'string') return `"${val.replace(/"/g, '\\"')}"`;
  if (typeof val === 'number') return String(val);
  if (typeof val === 'boolean') return String(val);
  if (val === null) return 'null';
  if (val === undefined) return 'undefined';
  if (Array.isArray(val)) return `[${val.map(escapeValue).join(', ')}]`;
  if (typeof val === 'object') return JSON.stringify(val);
  return String(val);
}

function generateJSTest(functionName: string, cases: TestCase[], framework: TestFramework): string {
  const lines: string[] = [];
  if (framework === 'vitest') {
    lines.push('import { describe, it, expect } from \'vitest\';');
    lines.push(`import { ${functionName} } from '../src/${functionName}';`);
  } else {
    lines.push(`const { ${functionName} } = require('../src/${functionName}');`);
  }
  lines.push('');
  lines.push(`describe('${functionName}', () => {`);
  for (const tc of cases) {
    const escapedInput = escapeValue(tc.input);
    const escapedExpected = escapeValue(tc.expected);
    if (tc.assertion === 'throws') {
      lines.push(`  it('${tc.name}', () => {`);
      lines.push(`    expect(() => ${functionName}(${escapedInput})).toThrow();`);
      lines.push('  });');
    } else if (tc.assertion === 'matches') {
      lines.push(`  it('${tc.name}', () => {`);
      lines.push(`    expect(${functionName}(${escapedInput})).toMatch(/\\/${escapedExpected}\\/);`);
      lines.push('  });');
    } else {
      lines.push(`  it('${tc.name}', () => {`);
      lines.push(`    expect(${functionName}(${escapedInput})).toEqual(${escapedExpected});`);
      lines.push('  });');
    }
  }
  lines.push('});');
  return lines.join('\n');
}

function generatePyTest(functionName: string, cases: TestCase[]): string {
  const lines: string[] = [];
  lines.push('import pytest');
  lines.push(`from src.${functionName} import ${functionName}`);
  lines.push('');
  for (const tc of cases) {
    const escapedInput = escapeValue(tc.input);
    const escapedExpected = escapeValue(tc.expected);
    const name = tc.name.replace(/[^a-zA-Z0-9_]/g, '_').toLowerCase();
    if (tc.assertion === 'throws') {
      lines.push(`def test_${name}():`);
      lines.push('    with pytest.raises(Exception):');
      lines.push(`        ${functionName}(${escapedInput})`);
    } else {
      lines.push(`def test_${name}():`);
      lines.push(`    assert ${functionName}(${escapedInput}) == ${escapedExpected}`);
    }
    lines.push('');
  }
  return lines.join('\n');
}

function generateGoTest(functionName: string, cases: TestCase[]): string {
  const lines: string[] = [];
  lines.push(`package ${functionName}_test`);
  lines.push('');
  lines.push('import (');
  lines.push('    "testing"');
  lines.push(`    "${functionName}"`);
  lines.push(')');
  lines.push('');
  for (const tc of cases) {
    const name = tc.name.replace(/[^a-zA-Z0-9_]/g, '_');
    const escapedInput = escapeValue(tc.input);
    const escapedExpected = escapeValue(tc.expected);
    lines.push(`func Test${name}(t *testing.T) {`);
    lines.push(`    result := ${functionName}(${escapedInput})`);
    lines.push(`    if result != ${escapedExpected} {`);
    lines.push(`        t.Errorf("got %v, want %v", result, ${escapedExpected})`);
    lines.push('    }');
    lines.push('}');
    lines.push('');
  }
  return lines.join('\n');
}

function generateRustTest(functionName: string, cases: TestCase[]): string {
  const lines: string[] = [];
  lines.push('#[cfg(test)]');
  lines.push('mod tests {');
  lines.push('    use super::*;');
  lines.push('');
  for (const tc of cases) {
    const name = tc.name.replace(/[^a-zA-Z0-9_]/g, '_');
    const escapedInput = escapeValue(tc.input);
    const escapedExpected = escapeValue(tc.expected);
    lines.push('    #[test]');
    if (tc.assertion === 'throws') {
      lines.push('    #[should_panic]');
      lines.push(`    fn test_${name}() {`);
      lines.push(`        ${functionName}(${escapedInput});`);
    } else {
      lines.push(`    fn test_${name}() {`);
      lines.push(`        assert_eq!(${functionName}(${escapedInput}), ${escapedExpected});`);
    }
    lines.push('    }');
    lines.push('');
  }
  lines.push('}');
  return lines.join('\n');
}
