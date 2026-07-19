import { EventEmitter } from 'events';
import { MCPServerConfig, MCPTool, MCPResource, MCPPrompt } from '../types';

export interface MCPClientOptions {
  timeoutSeconds: number;
  retryOnFailure: boolean;
}

export interface ToolCall {
  id: string;
  tool: string;
  args: Record<string, unknown>;
}

export interface ToolResult {
  id: string;
  success: boolean;
  output?: unknown;
  error?: string;
  durationMs: number;
}

export class MCPClient extends EventEmitter {
  private servers: Map<string, MCPServerConnection> = new Map();
  private options: MCPClientOptions;

  constructor(options: MCPClientOptions) {
    super();
    this.options = options;
  }

  async connect(serverConfig: MCPServerConfig): Promise<MCPServerConnection> {
    const conn = new MCPServerConnection(serverConfig);
    this.servers.set(serverConfig.name, conn);
    this.emit('connected', serverConfig.name);
    return conn;
  }

  async disconnect(serverName: string): Promise<void> {
    const conn = this.servers.get(serverName);
    if (conn) {
      await conn.close();
      this.servers.delete(serverName);
      this.emit('disconnected', serverName);
    }
  }

  async callTool(call: ToolCall): Promise<ToolResult> {
    const startTime = Date.now();
    try {
      const server = this.findServerForTool(call.tool);
      const result = await server.execute(call.tool, call.args);
      return {
        id: call.id,
        success: true,
        output: result,
        durationMs: Date.now() - startTime,
      };
    } catch (error) {
      return {
        id: call.id,
        success: false,
        error: error instanceof Error ? error.message : String(error),
        durationMs: Date.now() - startTime,
      };
    }
  }

  private findServerForTool(toolName: string): MCPServerConnection {
    for (const conn of this.servers.values()) {
      if (conn.hasTool(toolName)) return conn;
    }
    throw new Error(`No server found for tool: ${toolName}`);
  }

  getConnectedServers(): string[] {
    return Array.from(this.servers.keys());
  }
}

export class MCPServerConnection {
  config: MCPServerConfig;
  private tools: MCPTool[] = [];
  private resources: MCPResource[] = [];
  private prompts: MCPPrompt[] = [];

  constructor(config: MCPServerConfig) {
    this.config = config;
  }

  async initialize(): Promise<void> {
    if (this.config.transport === 'stdio') {
      await this.initStdio();
    }
  }

  private async initStdio(): Promise<void> {
    // In production, this would spawn the MCP server process
    this.tools = [];
  }

  async execute(toolName: string, args: Record<string, unknown>): Promise<unknown> {
    const tool = this.tools.find(t => t.name === toolName);
    if (!tool) throw new Error(`Tool not found: ${toolName}`);
    return null;
  }

  hasTool(toolName: string): boolean {
    return this.tools.some(t => t.name === toolName);
  }

  async close(): Promise<void> {
    this.tools = [];
    this.resources = [];
    this.prompts = [];
  }
}

export class BuiltinToolRegistry {
  private tools: Map<string, (args: Record<string, unknown>) => Promise<unknown>> = new Map();

  register(name: string, handler: (args: Record<string, unknown>) => Promise<unknown>): void {
    this.tools.set(name, handler);
  }

  async execute(name: string, args: Record<string, unknown>): Promise<unknown> {
    const handler = this.tools.get(name);
    if (!handler) throw new Error(`Built-in tool not found: ${name}`);
    return handler(args);
  }

  hasTool(name: string): boolean {
    return this.tools.has(name);
  }

  listTools(): string[] {
    return Array.from(this.tools.keys());
  }
}

export const builtinToolRegistry = new BuiltinToolRegistry();

export function createFilesystemTools(): BuiltinToolRegistry {
  const registry = new BuiltinToolRegistry();
  registry.register('readFile', async (args) => {
    const { readFile: rf } = await import('fs/promises');
    const content = await rf(args.path as string, 'utf-8');
    return { content, path: args.path, size: content.length };
  });
  registry.register('writeFile', async (args) => {
    const { writeFile: wf, mkdir } = await import('fs/promises');
    const { dirname } = await import('path');
    await mkdir(dirname(args.path as string), { recursive: true });
    await wf(args.path as string, args.content as string, 'utf-8');
    return { path: args.path, written: true };
  });
  registry.register('listDir', async (args) => {
    const { readdir } = await import('fs/promises');
    const entries = await readdir(args.path as string, { withFileTypes: true });
    return entries.map(e => ({ name: e.name, isDirectory: e.isDirectory(), isFile: e.isFile() }));
  });
  registry.register('deleteFile', async (args) => {
    const { unlink } = await import('fs/promises');
    await unlink(args.path as string);
    return { path: args.path, deleted: true };
  });
  registry.register('fileExists', async (args) => {
    const { access } = await import('fs/promises');
    try { await access(args.path as string); return { exists: true }; }
    catch { return { exists: false }; }
  });
  return registry;
}

export function createShellTools(): BuiltinToolRegistry {
  const registry = new BuiltinToolRegistry();
  registry.register('exec', async (args) => {
    const { execSync } = await import('child_process');
    const cmd = args.command as string;
    const cwd = (args.cwd as string) || process.cwd();
    try {
      const stdout = execSync(cmd, { cwd, encoding: 'utf-8', maxBuffer: 10 * 1024 * 1024 });
      return { stdout, stderr: '', exitCode: 0 };
    } catch (error: unknown) {
      const err = error as { stdout?: string; stderr?: string; status?: number };
      return { stdout: err.stdout || '', stderr: err.stderr || String(error), exitCode: err.status ?? 1 };
    }
  });
  registry.register('execAsync', async (args) => {
    const { exec } = await import('child_process');
    const cmd = args.command as string;
    const cwd = (args.cwd as string) || process.cwd();
    return new Promise((resolve) => {
      exec(cmd, { cwd, maxBuffer: 10 * 1024 * 1024 }, (error, stdout, stderr) => {
        resolve({ stdout, stderr, exitCode: error ? (error as unknown as { code?: number }).code ?? 1 : 0 });
      });
    });
  });
  return registry;
}

export function createLSPTools(): BuiltinToolRegistry {
  const registry = new BuiltinToolRegistry();
  registry.register('lint', async (args) => {
    const { execSync } = await import('child_process');
    const filePath = args.filePath as string;
    const tool = (args.linter as string) || 'eslint';
    try {
      const output = execSync(`${tool} "${filePath}"`, { encoding: 'utf-8' });
      return { issues: output, tool, filePath };
    } catch (error: unknown) {
      return { issues: (error as { stdout?: string }).stdout || String(error), tool, filePath };
    }
  });
  registry.register('format', async (args) => {
    const { execSync } = await import('child_process');
    const filePath = args.filePath as string;
    const tool = (args.formatter as string) || 'prettier';
    try {
      execSync(`${tool} --write "${filePath}"`, { encoding: 'utf-8' });
      return { filePath, formatted: true };
    } catch (error: unknown) {
      return { filePath, formatted: false, error: String(error) };
    }
  });
  return registry;
}

export function createGitTools(): BuiltinToolRegistry {
  const registry = new BuiltinToolRegistry();
  registry.register('gitStatus', async (args) => {
    const { execSync } = await import('child_process');
    const cwd = (args.cwd as string) || process.cwd();
    const stdout = execSync('git status --porcelain', { cwd, encoding: 'utf-8' });
    const files = stdout.split('\n').filter(Boolean).map(line => ({
      status: line.substring(0, 2).trim(),
      file: line.substring(3),
    }));
    return { files, workingDir: cwd };
  });
  registry.register('gitLog', async (args) => {
    const { execSync } = await import('child_process');
    const cwd = (args.cwd as string) || process.cwd();
    const maxCount = (args.maxCount as number) || 10;
    const stdout = execSync(`git log --oneline --max-count=${maxCount}`, { cwd, encoding: 'utf-8' });
    const commits = stdout.split('\n').filter(Boolean).map(line => {
      const [hash, ...rest] = line.split(' ');
      return { hash, message: rest.join(' ') };
    });
    return { commits };
  });
  registry.register('gitDiff', async (args) => {
    const { execSync } = await import('child_process');
    const cwd = (args.cwd as string) || process.cwd();
    const target = (args.target as string) || 'HEAD';
    const stdout = execSync(`git diff ${target}`, { cwd, encoding: 'utf-8' });
    return { diff: stdout };
  });
  registry.register('gitBranch', async (args) => {
    const { execSync } = await import('child_process');
    const cwd = (args.cwd as string) || process.cwd();
    const stdout = execSync('git branch --list', { cwd, encoding: 'utf-8' });
    const branches = stdout.split('\n').filter(Boolean).map(b => ({
      name: b.replace('* ', '').trim(),
      current: b.startsWith('*'),
    }));
    return { branches };
  });
  return registry;
}

export function createPackageTools(): BuiltinToolRegistry {
  const registry = new BuiltinToolRegistry();
  registry.register('readPackageJson', async (args) => {
    const { readFile: rf } = await import('fs/promises');
    const cwd = (args.cwd as string) || process.cwd();
    const content = await rf(`${cwd}/package.json`, 'utf-8');
    return JSON.parse(content);
  });
  registry.register('listDependencies', async (args) => {
    const { readFile: rf } = await import('fs/promises');
    const cwd = (args.cwd as string) || process.cwd();
    const content = await rf(`${cwd}/package.json`, 'utf-8');
    const pkg = JSON.parse(content);
    return {
      dependencies: Object.keys(pkg.dependencies || {}),
      devDependencies: Object.keys(pkg.devDependencies || {}),
      peerDependencies: Object.keys(pkg.peerDependencies || {}),
    };
  });
  registry.register('npmInstall', async (args) => {
    const { execSync } = await import('child_process');
    const cwd = (args.cwd as string) || process.cwd();
    const packages = (args.packages as string[]) || [];
    const isDev = args.dev === true;
    const flag = isDev ? ' --save-dev' : '';
    const cmd = packages.length ? `npm install ${packages.join(' ')}${flag}` : 'npm install';
    try {
      const stdout = execSync(cmd, { cwd, encoding: 'utf-8', maxBuffer: 10 * 1024 * 1024 });
      return { success: true, output: stdout };
    } catch (error: unknown) {
      return { success: false, output: (error as { stdout?: string; stderr?: string }).stderr || String(error) };
    }
  });
  return registry;
}
