import { describe, it, expect } from 'vitest';
import {
  createFilesystemTools,
  createShellTools,
  createGitTools,
  createLSPTools,
  createPackageTools,
} from '../src/index';
import * as fs from 'fs/promises';
import * as path from 'path';

const TEST_DIR = path.join(process.cwd(), '.mesh-test-tools');

describe('MCP Tool Implementations', () => {
  describe('createFilesystemTools', () => {
    let tools: ReturnType<typeof createFilesystemTools>;

    beforeEach(() => {
      tools = createFilesystemTools();
    });

    it('should have all filesystem tool handlers', () => {
      expect(tools.hasTool('readFile')).toBe(true);
      expect(tools.hasTool('writeFile')).toBe(true);
      expect(tools.hasTool('listDir')).toBe(true);
      expect(tools.hasTool('deleteFile')).toBe(true);
      expect(tools.hasTool('fileExists')).toBe(true);
      expect(tools.listTools()).toHaveLength(5);
    });

    it('should write and read a file', async () => {
      await fs.mkdir(TEST_DIR, { recursive: true });
      const filePath = path.join(TEST_DIR, 'test.txt');
      const writeResult = await tools.execute('writeFile', { path: filePath, content: 'hello world' });
      expect(writeResult).toHaveProperty('written', true);

      const readResult = await tools.execute('readFile', { path: filePath });
      expect(readResult).toHaveProperty('content', 'hello world');
      expect(readResult).toHaveProperty('path', filePath);

      await fs.rm(TEST_DIR, { recursive: true, force: true }).catch(() => {});
    });

    it('should list directory contents', async () => {
      await fs.mkdir(TEST_DIR, { recursive: true });
      await fs.writeFile(path.join(TEST_DIR, 'a.txt'), 'a');
      await fs.writeFile(path.join(TEST_DIR, 'b.txt'), 'b');
      const result = await tools.execute('listDir', { path: TEST_DIR });
      expect(result).toBeInstanceOf(Array);
      expect(result).toHaveLength(2);
      await fs.rm(TEST_DIR, { recursive: true, force: true }).catch(() => {});
    });

    it('should check file existence', async () => {
      await fs.mkdir(TEST_DIR, { recursive: true });
      const filePath = path.join(TEST_DIR, 'exists.txt');
      const before = await tools.execute('fileExists', { path: filePath });
      expect(before).toEqual({ exists: false });

      await fs.writeFile(filePath, 'test');
      const after = await tools.execute('fileExists', { path: filePath });
      expect(after).toEqual({ exists: true });

      await fs.rm(TEST_DIR, { recursive: true, force: true }).catch(() => {});
    });
  });

  describe('createShellTools', () => {
    let tools: ReturnType<typeof createShellTools>;

    beforeEach(() => {
      tools = createShellTools();
    });

    it('should have shell tool handlers', () => {
      expect(tools.hasTool('exec')).toBe(true);
      expect(tools.hasTool('execAsync')).toBe(true);
    });

    it('should execute a command', async () => {
      const result = await tools.execute('exec', { command: 'echo hello' });
      expect(result).toHaveProperty('stdout');
      expect(result).toHaveProperty('exitCode', 0);
      expect((result as { stdout: string }).stdout.trim()).toBe('hello');
    });

    it('should handle command failure', async () => {
      const result = await tools.execute('exec', { command: 'exit 1' });
      expect(result).toHaveProperty('exitCode');
    });
  });

  describe('createGitTools', () => {
    let tools: ReturnType<typeof createGitTools>;

    beforeEach(() => {
      tools = createGitTools();
    });

    it('should have git tool handlers', () => {
      expect(tools.hasTool('gitStatus')).toBe(true);
      expect(tools.hasTool('gitLog')).toBe(true);
      expect(tools.hasTool('gitDiff')).toBe(true);
      expect(tools.hasTool('gitBranch')).toBe(true);
    });
  });

  describe('createLSPTools', () => {
    let tools: ReturnType<typeof createLSPTools>;

    beforeEach(() => {
      tools = createLSPTools();
    });

    it('should have lsp tool handlers', () => {
      expect(tools.hasTool('lint')).toBe(true);
      expect(tools.hasTool('format')).toBe(true);
    });
  });

  describe('createPackageTools', () => {
    let tools: ReturnType<typeof createPackageTools>;

    it('should have package tool handlers', () => {
      tools = createPackageTools();
      expect(tools.hasTool('readPackageJson')).toBe(true);
      expect(tools.hasTool('listDependencies')).toBe(true);
      expect(tools.hasTool('npmInstall')).toBe(true);
    });
  });
});
