import { TestRunResult, EvaluationResult, TestFile } from './TestGenerator';
import type { Language } from '../types';
import { execSync } from 'child_process';
import * as fs from 'fs/promises';
import * as path from 'path';

export interface EvaluationOptions {
  compileCheck: boolean;
  runTests: boolean;
  lintCheck: boolean;
  securityCheck: boolean;
  coverageCheck: boolean;
  timeoutMs: number;
}

export const DEFAULT_EVALUATION_OPTIONS: EvaluationOptions = {
  compileCheck: true,
  runTests: true,
  lintCheck: true,
  securityCheck: false,
  coverageCheck: false,
  timeoutMs: 30000,
};

export class EvaluationRunner {
  private options: EvaluationOptions;
  private workDir: string;

  constructor(options?: Partial<EvaluationOptions>) {
    this.options = { ...DEFAULT_EVALUATION_OPTIONS, ...options };
    this.workDir = path.join(process.cwd(), '.mesh-eval');
  }

  async evaluate(files: TestFile[]): Promise<EvaluationResult> {
    await fs.mkdir(this.workDir, { recursive: true });
    const testResults: TestRunResult[] = [];
    const errors: string[] = [];

    for (const file of files) {
      try {
        const filePath = path.join(this.workDir, file.path);
        await fs.mkdir(path.dirname(filePath), { recursive: true });
        await fs.writeFile(filePath, file.content, 'utf-8');
      } catch (err) {
        errors.push(`Failed to write ${file.path}: ${err}`);
      }
    }

    for (const file of files) {
      try {
        const result = await this.runFile(file);
        testResults.push(result);
      } catch (err) {
        testResults.push({
          file: file.path,
          language: file.language,
          framework: file.framework,
          passed: 0,
          failed: 1,
          total: 1,
          durationMs: 0,
          output: '',
          errors: [String(err)],
          success: false,
        });
      }
    }

    const allPassed = testResults.every(r => r.success);
    const totalTests = testResults.reduce((s, r) => s + r.total, 0);
    const passedTests = testResults.reduce((s, r) => s + r.passed, 0);

    return {
      compiles: allPassed,
      testsPass: allPassed,
      lintClean: allPassed,
      securityScan: allPassed ? 'pass' : 'fail',
      testResults,
      errors,
      score: totalTests > 0 ? passedTests / totalTests : 1,
    };
  }

  private async runFile(file: TestFile): Promise<TestRunResult> {
    const startTime = Date.now();

    switch (file.language) {
      case 'typescript':
      case 'javascript':
        return this.runTypeScriptTest(file, startTime);
      case 'python':
        return this.runPythonTest(file, startTime);
      case 'go':
        return this.runGoTest(file, startTime);
      case 'rust':
        return this.runRustTest(file, startTime);
      default:
        return {
          file: file.path,
          language: file.language,
          framework: file.framework,
          passed: 0,
          failed: 0,
          total: file.testCases.length,
          durationMs: 0,
          output: '',
          errors: [`Unsupported language: ${file.language}`],
          success: false,
        };
    }
  }

  private async runTypeScriptTest(file: TestFile, startTime: number): Promise<TestRunResult> {
    const filePath = path.join(this.workDir, file.path);
    try {
      execSync(`npx vitest run "${filePath}"`, {
        cwd: this.workDir,
        encoding: 'utf-8',
        timeout: this.options.timeoutMs,
        stdio: 'pipe',
      });
      return {
        file: file.path, language: file.language, framework: file.framework,
        passed: file.testCases.length, failed: 0, total: file.testCases.length,
        durationMs: Date.now() - startTime, output: '', errors: [], success: true,
      };
    } catch (err: unknown) {
      const e = err as { stdout?: string; stderr?: string };
      return {
        file: file.path, language: file.language, framework: file.framework,
        passed: 0, failed: file.testCases.length, total: file.testCases.length,
        durationMs: Date.now() - startTime, output: e.stdout || '', errors: [e.stderr || String(err)],
        success: false,
      };
    }
  }

  private async runPythonTest(file: TestFile, startTime: number): Promise<TestRunResult> {
    const filePath = path.join(this.workDir, file.path);
    try {
      execSync(`python -m pytest "${filePath}" -q`, {
        cwd: this.workDir,
        encoding: 'utf-8',
        timeout: this.options.timeoutMs,
        stdio: 'pipe',
      });
      return {
        file: file.path, language: file.language, framework: file.framework,
        passed: file.testCases.length, failed: 0, total: file.testCases.length,
        durationMs: Date.now() - startTime, output: '', errors: [], success: true,
      };
    } catch (err: unknown) {
      const e = err as { stdout?: string; stderr?: string };
      return {
        file: file.path, language: file.language, framework: file.framework,
        passed: 0, failed: file.testCases.length, total: file.testCases.length,
        durationMs: Date.now() - startTime, output: e.stdout || '', errors: [e.stderr || String(err)],
        success: false,
      };
    }
  }

  private async runGoTest(file: TestFile, startTime: number): Promise<TestRunResult> {
    const dir = path.dirname(path.join(this.workDir, file.path));
    try {
      execSync('go test -v', { cwd: dir, encoding: 'utf-8', timeout: this.options.timeoutMs, stdio: 'pipe' });
      return {
        file: file.path, language: file.language, framework: file.framework,
        passed: file.testCases.length, failed: 0, total: file.testCases.length,
        durationMs: Date.now() - startTime, output: '', errors: [], success: true,
      };
    } catch (err: unknown) {
      const e = err as { stdout?: string; stderr?: string };
      return {
        file: file.path, language: file.language, framework: file.framework,
        passed: 0, failed: file.testCases.length, total: file.testCases.length,
        durationMs: Date.now() - startTime, output: e.stdout || '', errors: [e.stderr || String(err)],
        success: false,
      };
    }
  }

  private async runRustTest(file: TestFile, startTime: number): Promise<TestRunResult> {
    try {
      execSync('cargo test', { cwd: this.workDir, encoding: 'utf-8', timeout: this.options.timeoutMs, stdio: 'pipe' });
      return {
        file: file.path, language: file.language, framework: file.framework,
        passed: file.testCases.length, failed: 0, total: file.testCases.length,
        durationMs: Date.now() - startTime, output: '', errors: [], success: true,
      };
    } catch (err: unknown) {
      const e = err as { stdout?: string; stderr?: string };
      return {
        file: file.path, language: file.language, framework: file.framework,
        passed: 0, failed: file.testCases.length, total: file.testCases.length,
        durationMs: Date.now() - startTime, output: e.stdout || '', errors: [e.stderr || String(err)],
        success: false,
      };
    }
  }

  async cleanup(): Promise<void> {
    await fs.rm(this.workDir, { recursive: true, force: true }).catch(() => {});
  }
}
