import { describe, it, expect } from 'vitest';
import {
  generateTestCode,
  defaultFramework,
  EvaluationRunner,
  DEFAULT_EVALUATION_OPTIONS,
  DEFAULT_PROPERTY_CONFIG,
} from '../src/index';
import type { TestCase, TestFile } from '../src/index';

describe('Universal Test Framework', () => {
  describe('defaultFramework', () => {
    it('should return vitest for TypeScript', () => {
      expect(defaultFramework('typescript')).toBe('vitest');
    });
    it('should return pytest for Python', () => {
      expect(defaultFramework('python')).toBe('pytest');
    });
    it('should return go_test for Go', () => {
      expect(defaultFramework('go')).toBe('go_test');
    });
    it('should return cargo_test for Rust', () => {
      expect(defaultFramework('rust')).toBe('cargo_test');
    });
  });

  describe('generateTestCode', () => {
    const cases: TestCase[] = [
      { id: 't1', name: 'should return 3 for 1+2', input: [1, 2], expected: 3, assertion: 'equals' },
      { id: 't2', name: 'should throw for negative', input: -1, expected: null, assertion: 'throws' },
    ];

    it('should generate TypeScript/Vitest tests', () => {
      const code = generateTestCode('add', cases, 'typescript');
      expect(code).toContain("import { describe, it, expect } from 'vitest'");
      expect(code).toContain("import { add } from '../src/add'");
      expect(code).toContain("describe('add'");
      expect(code).toContain('toEqual(3)');
      expect(code).toContain('toThrow()');
    });

    it('should generate Python/pytest tests', () => {
      const code = generateTestCode('add', cases, 'python');
      expect(code).toContain('import pytest');
      expect(code).toContain('from src.add import add');
      expect(code).toContain('def test_');
      expect(code).toContain('pytest.raises');
    });

    it('should generate Go tests', () => {
      const code = generateTestCode('add', cases, 'go');
      expect(code).toContain('package add_test');
      expect(code).toContain('"testing"');
      expect(code).toContain('func Test');
      expect(code).toContain('t.Errorf');
    });

    it('should generate Rust tests', () => {
      const code = generateTestCode('add', cases, 'rust');
      expect(code).toContain('#[cfg(test)]');
      expect(code).toContain('#[test]');
      expect(code).toContain('assert_eq!');
    });

    it('should handle matches assertion', () => {
      const matchCases: TestCase[] = [
        { id: 'm1', name: 'should match pattern', input: 'hello', expected: 'he.*o', assertion: 'matches' },
      ];
      const code = generateTestCode('match', matchCases, 'typescript');
      expect(code).toContain('toMatch');
    });
  });

  describe('EvaluationRunner', () => {
    it('should evaluate test files without running (no actual test runner)', async () => {
      const runner = new EvaluationRunner({ compileCheck: false, runTests: false, lintCheck: false, securityCheck: false, coverageCheck: false, timeoutMs: 1000 });
      const files: TestFile[] = [
        {
          path: 'test/example.test.ts',
          language: 'typescript',
          framework: 'vitest',
          content: 'export {}',
          testCases: [
            { id: 't1', name: 'test', input: 1, expected: 1, assertion: 'equals' },
          ],
        },
      ];
      const result = await runner.evaluate(files);
      expect(result.score).toBeGreaterThanOrEqual(0);
      await runner.cleanup();
    });

    it('should have correct default options', () => {
      expect(DEFAULT_EVALUATION_OPTIONS.timeoutMs).toBe(30000);
      expect(DEFAULT_EVALUATION_OPTIONS.compileCheck).toBe(true);
      expect(DEFAULT_EVALUATION_OPTIONS.runTests).toBe(true);
    });

    it('should have correct property config defaults', () => {
      expect(DEFAULT_PROPERTY_CONFIG.iterations).toBe(100);
      expect(DEFAULT_PROPERTY_CONFIG.seed).toBeUndefined();
    });

    it('should handle unsupported languages gracefully', async () => {
      const runner = new EvaluationRunner({ timeoutMs: 100 });
      const files: TestFile[] = [
        {
          path: 'test/example.rs',
          language: 'rust',
          framework: 'cargo_test',
          content: '#[test] fn t() { assert!(true); }',
          testCases: [{ id: 't1', name: 'test', input: 1, expected: true, assertion: 'equals' }],
        },
      ];
      const result = await runner.evaluate(files);
      // Should not crash, even if cargo test is not available
      expect(result.score).toBeGreaterThanOrEqual(0);
      await runner.cleanup();
    });
  });
});
