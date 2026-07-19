// ── MCP Transport Layer ──────────────────────────────────────────────────────
// Supports stdio (child process) and HTTP (SSE + POST) transports.
// Handles connection lifecycle, message framing, timeouts, and auth integration.
// ──────────────────────────────────────────────────────────────────────────────

import { spawn, type ChildProcess } from 'node:child_process';
import { EventEmitter } from 'node:events';
import * as readline from 'node:readline';
import * as https from 'node:https';
import * as http from 'node:http';
import { createRequire } from 'node:module';
import {
  MCPTransport as MCPTransportBase,
  type MCPMessage,
  type MCPMessageHandler,
  type MCPErrorHandler,
  type MCPCloseHandler,
  type MCPServerConfig,
} from '../contracts/interfaces';

const _require = createRequire(import.meta.url);

// ── Logger (inline, zero-dependency) ─────────────────────────────────────────

const log = {
  info: (msg: string, ...args: unknown[]) => console.error(`[mcp-transport] INFO: ${msg}`, ...args),
  warn: (msg: string, ...args: unknown[]) => console.error(`[mcp-transport] WARN: ${msg}`, ...args),
  error: (msg: string, ...args: unknown[]) => console.error(`[mcp-transport] ERROR: ${msg}`, ...args),
  debug: (msg: string, ...args: unknown[]) => {
    if (process.env.MCP_TRANSPORT_DEBUG) console.error(`[mcp-transport] DEBUG: ${msg}`, ...args);
  },
};

// ── Stdio Transport ──────────────────────────────────────────────────────────

export class StdioMCPTransport extends MCPTransportBase {
  private process: ChildProcess | null = null;
  private rl: readline.Interface | null = null;
  private emitter = new EventEmitter();
  private _isConnected = false;
  private pendingRequests: Map<string | number, { resolve: (msg: MCPMessage) => void; reject: (err: Error) => void; timer: NodeJS.Timeout }> = new Map();
  private disconnectTimer: NodeJS.Timeout | null = null;
  private lifetimeTimer: NodeJS.Timeout | null = null;
  private startupTime = 0;
  private messageBuffer = '';
  private reconnectAttempts = 0;
  private maxReconnectAttempts: number;
  private reconnectDelayMs: number;

  constructor(
    private config: MCPServerConfig,
    private options?: { maxReconnectAttempts?: number; reconnectDelayMs?: number }
  ) {
    super();
    this.maxReconnectAttempts = options?.maxReconnectAttempts ?? 3;
    this.reconnectDelayMs = options?.reconnectDelayMs ?? 2000;
  }

  async connect(): Promise<void> {
    if (this._isConnected) return;

    const cmd = this.config.command;
    if (!cmd) throw new Error(`StdioMCPTransport: no command configured for server "${this.config.name}"`);

    const args = this.config.args ?? [];
    const env = this.buildEnv();

    log.info(`Spawning MCP server "${this.config.name}": ${cmd} ${args.join(' ')}`);

    this.process = spawn(cmd, args, {
      env,
      stdio: ['pipe', 'pipe', 'pipe'],
      shell: false,
    });

    this.startupTime = Date.now();

    // Set up stdout reader
    this.rl = readline.createInterface({
      input: this.process.stdout!,
      crlfDelay: Infinity,
    });

    this.rl.on('line', (line: string) => {
      this.handleLine(line);
    });

    // Stderr passthrough for debugging
    this.process.stderr?.on('data', (data: Buffer) => {
      const text = data.toString().trim();
      if (text) {
        log.debug(`[stderr ${this.config.name}] ${text}`);
      }
    });

    // Handle process exit
    this.process.on('exit', (code, signal) => {
      log.warn(`MCP server "${this.config.name}" exited (code=${code}, signal=${signal})`);
      this._isConnected = false;
      this.rejectAllPending(new Error(`MCP server exited with code ${code}, signal ${signal}`));
      this.emitter.emit('close');

      // Auto-reconnect if configured
      if (this.reconnectAttempts < this.maxReconnectAttempts) {
        this.reconnectAttempts++;
        log.info(`Reconnecting "${this.config.name}" (attempt ${this.reconnectAttempts}/${this.maxReconnectAttempts})...`);
        setTimeout(() => this.connect(), this.reconnectDelayMs * this.reconnectAttempts);
      }
    });

    this.process.on('error', (err) => {
      log.error(`MCP server "${this.config.name}" error: ${err.message}`);
      this.emitter.emit('error', err);
    });

    // Configure idle timeout
    if (this.config.idleTimeoutSeconds && this.config.idleTimeoutSeconds > 0) {
      this.resetIdleTimer();
    }

    // Configure max lifetime
    if (this.config.maxLifetimeSeconds && this.config.maxLifetimeSeconds > 0) {
      this.lifetimeTimer = setTimeout(() => {
        log.info(`Max lifetime reached for "${this.config.name}", recycling connection`);
        this.disconnect().catch(() => {});
      }, this.config.maxLifetimeSeconds * 1000);
      this.lifetimeTimer.unref();
    }

    // Connect timeout
    const connectTimeout = this.config.connectTimeout ?? 15000;
    await new Promise<void>((resolve, reject) => {
      const timeout = setTimeout(() => {
        reject(new Error(`Connect timeout for "${this.config.name}" after ${connectTimeout}ms`));
      }, connectTimeout);

      this.process!.stdin!.on('error', (err) => {
        clearTimeout(timeout);
        reject(err);
      });

      // We consider the process successfully started when it's alive
      // The actual MCP initialize handshake happens in MCPClientManager
      if (this.process!.pid !== undefined) {
        clearTimeout(timeout);
        this._isConnected = true;
        this.reconnectAttempts = 0;
        resolve();
      }
    });
  }

  async disconnect(): Promise<void> {
    this.clearTimers();
    this.rejectAllPending(new Error('Transport disconnected'));

    if (this.rl) {
      this.rl.close();
      this.rl = null;
    }

    if (this.process) {
      try {
        // Send shutdown notification
        this.sendNotification('exit').catch(() => {});
      } catch {
        // Ignore errors during disconnect
      }

      // Give process a chance to exit cleanly
      await new Promise<void>((resolve) => {
        const killTimer = setTimeout(() => {
          try { this.process!.kill('SIGKILL'); } catch { /* ignore */ }
          resolve();
        }, 2000);

        this.process!.on('exit', () => {
          clearTimeout(killTimer);
          resolve();
        });

        try { this.process!.kill('SIGTERM'); } catch { /* ignore */ }
      });

      this.process = null;
    }

    this._isConnected = false;
  }

  async send(message: MCPMessage): Promise<MCPMessage> {
    if (!this._isConnected || !this.process?.stdin?.writable) {
      throw new Error(`Transport not connected for "${this.config.name}"`);
    }

    const id = message.id ?? this.nextId();
    const msg: MCPMessage = { ...message, id };

    return new Promise<MCPMessage>((resolve, reject) => {
      const timeout = this.config.timeout ?? 60000;
      const timer = setTimeout(() => {
        this.pendingRequests.delete(id);
        reject(new Error(`Request "${id}" timed out after ${timeout}ms for "${this.config.name}"`));
      }, timeout);

      this.pendingRequests.set(id, { resolve, reject, timer });
      this.resetIdleTimer();

      const json = JSON.stringify(msg) + '\n';
      log.debug(`[stdout ${this.config.name}] ${json.trim()}`);
      this.process!.stdin!.write(json, 'utf-8');
    });
  }

  async sendNotification(method: string, params?: Record<string, unknown>): Promise<void> {
    if (!this._isConnected || !this.process?.stdin?.writable) return;

    const msg: MCPMessage = {
      jsonrpc: '2.0',
      method,
      params,
    };

    const json = JSON.stringify(msg) + '\n';
    log.debug(`[stdout ${this.config.name}] ${json.trim()}`);
    this.process!.stdin!.write(json, 'utf-8');
  }

  isConnected(): boolean {
    return this._isConnected && this.process !== null && this.process.exitCode === null;
  }

  onMessage(handler: MCPMessageHandler): void {
    this.emitter.on('message', handler);
  }

  onError(handler: MCPErrorHandler): void {
    this.emitter.on('error', handler);
  }

  onClose(handler: MCPCloseHandler): void {
    this.emitter.on('close', handler);
  }

  getPid(): number | undefined {
    return this.process?.pid;
  }

  getUptimeMs(): number {
    return this._isConnected ? Date.now() - this.startupTime : 0;
  }

  // ── Private Helpers ──────────────────────────────────────────────────────

  private buildEnv(): Record<string, string> {
    // Only passthrough explicitly configured env vars
    const env: Record<string, string> = {};
    if (this.config.env) {
      for (const [key, value] of Object.entries(this.config.env)) {
        env[key] = value;
      }
    }
    // Always include PATH for npx/npx resolution
    if (process.env.PATH) env.PATH = process.env.PATH;
    if (process.env.HOME) env.HOME = process.env.HOME;
    if (process.env.NODE_PATH) env.NODE_PATH = process.env.NODE_PATH;
    // Pass API key via env if configured
    if (this.config.auth === 'api_key' && this.config.apiKey) {
      // Map well-known env var names based on server conventions
      const serverEnvKey = this.inferApiKeyEnvVar();
      if (serverEnvKey) env[serverEnvKey] = this.config.apiKey;
    }
    return env;
  }

  private inferApiKeyEnvVar(): string {
    const name = this.config.name.toLowerCase();
    if (name.includes('github')) return 'GITHUB_TOKEN';
    if (name.includes('stripe')) return 'STRIPE_API_KEY';
    if (name.includes('openai')) return 'OPENAI_API_KEY';
    if (name.includes('anthropic')) return 'ANTHROPIC_API_KEY';
    if (name.includes('slack')) return 'SLACK_TOKEN';
    if (name.includes('postgres') || name.includes('supabase')) return 'DATABASE_URL';
    // Default: uppercase server name + _API_KEY
    return `${this.config.name.toUpperCase().replace(/[^A-Z0-9]/g, '_')}_API_KEY`;
  }

private handleLine(line: string): void {
    if (!line.trim()) return;

    log.debug(`[stdin ${this.config.name}] ${line}`);

    try {
      const msg: MCPMessage = JSON.parse(line);
      this.handleMessage(msg);
    } catch {
      log.warn(`Failed to parse MCP message from "${this.config.name}": ${line}`);
    }
  }

  private handleMessage(msg: MCPMessage): void {
    // If this is a response to a pending request, resolve it
    if (msg.id !== undefined && this.pendingRequests.has(msg.id)) {
      const entry = this.pendingRequests.get(msg.id)!;
      clearTimeout(entry.timer);
      this.pendingRequests.delete(msg.id);
      entry.resolve(msg);
      return;
    }

    // Otherwise, emit as a notification/event
    this.emitter.emit('message', msg);
  }

  private resetIdleTimer(): void {
    if (this.disconnectTimer) {
      clearTimeout(this.disconnectTimer);
      this.disconnectTimer = null;
    }

    const idleTimeout = this.config.idleTimeoutSeconds;
    if (idleTimeout && idleTimeout > 0) {
      this.disconnectTimer = setTimeout(() => {
        log.info(`Idle timeout reached for "${this.config.name}", disconnecting`);
        this.disconnect().catch(() => {});
      }, idleTimeout * 1000);
      this.disconnectTimer.unref();
    }
  }

  private clearTimers(): void {
    if (this.disconnectTimer) {
      clearTimeout(this.disconnectTimer);
      this.disconnectTimer = null;
    }
    if (this.lifetimeTimer) {
      clearTimeout(this.lifetimeTimer);
      this.lifetimeTimer = null;
    }
  }

  private rejectAllPending(err: Error): void {
    for (const [_id, entry] of this.pendingRequests) {
      clearTimeout(entry.timer);
      entry.reject(err);
    }
    this.pendingRequests.clear();
  }
}

// ── HTTP Transport ───────────────────────────────────────────────────────────

export class HttpMCPTransport extends MCPTransportBase {
  private emitter = new EventEmitter();
  private _isConnected = false;
  private sseStream: http.ClientRequest | null = null;
  private lastEventId = '';
  private reconnectAttempts = 0;
  private maxReconnectAttempts: number;
  private reconnectDelayMs: number;
  private accessToken: string | null = null;
  private refreshTokenFn: (() => Promise<string>) | null = null;

  constructor(
    private config: MCPServerConfig,
    private options?: {
      maxReconnectAttempts?: number;
      reconnectDelayMs?: number;
      refreshToken?: () => Promise<string>;
    }
  ) {
    super();
    this.maxReconnectAttempts = options?.maxReconnectAttempts ?? 3;
    this.reconnectDelayMs = options?.reconnectDelayMs ?? 2000;
    this.refreshTokenFn = options?.refreshToken ?? null;
  }

  async connect(): Promise<void> {
    if (this._isConnected) return;

    const urlStr = this.config.url;
    if (!urlStr) throw new Error(`HttpMCPTransport: no URL configured for server "${this.config.name}"`);

    const url = new URL(urlStr);
    log.info(`Connecting to MCP server "${this.config.name}" via HTTP: ${urlStr}`);

    // Resolve auth token
    await this.resolveAuthToken();

    // Start SSE connection for receiving messages
    await this.connectSSE(url);

    this._isConnected = true;
    this.reconnectAttempts = 0;
  }

  async disconnect(): Promise<void> {
    this._isConnected = false;

    if (this.sseStream) {
      this.sseStream.destroy();
      this.sseStream = null;
    }
  }

  async send(message: MCPMessage): Promise<MCPMessage> {
    if (!this._isConnected) {
      throw new Error(`HTTP transport not connected for "${this.config.name}"`);
    }

    const urlStr = this.config.url;
    if (!urlStr) throw new Error('No URL configured');

    const id = message.id ?? this.nextId();
    const msg: MCPMessage = { ...message, id };
    const url = new URL(urlStr);

    return new Promise<MCPMessage>((resolve, reject) => {
      const timeout = this.config.timeout ?? 60000;
      const body = JSON.stringify(msg);

      const headers: Record<string, string> = {
        'Content-Type': 'application/json',
        'Content-Length': Buffer.byteLength(body).toString(),
        ...this.config.headers,
      };

      if (this.accessToken) {
        headers['Authorization'] = `Bearer ${this.accessToken}`;
      }

      const options: https.RequestOptions | http.RequestOptions = {
        hostname: url.hostname,
        port: url.port || (url.protocol === 'https:' ? 443 : 80),
        path: url.pathname + url.search,
        method: 'POST',
        headers,
        timeout,
      };

      // Apply mTLS if configured
      this.applyMTLS(options);

      const protocol = url.protocol === 'https:' ? https : http;
      const req = protocol.request(options, (res) => {
        let data = '';
        res.on('data', (chunk: Buffer) => { data += chunk.toString(); });
        res.on('end', () => {
          if (res.statusCode === 401 && this.refreshTokenFn) {
            // Token expired, refresh and retry
            this.refreshTokenFn!()
              .then((newToken) => {
                this.accessToken = newToken;
                this.send(msg).then(resolve).catch(reject);
              })
              .catch(reject);
            return;
          }

          if (res.statusCode && res.statusCode >= 400) {
            reject(new Error(`HTTP ${res.statusCode}: ${data}`));
            return;
          }

          try {
            const response: MCPMessage = JSON.parse(data);
            resolve(response);
          } catch {
            reject(new Error(`Failed to parse MCP response: ${data}`));
          }
        });
      });

      req.on('error', reject);
      req.on('timeout', () => {
        req.destroy();
        reject(new Error(`Request timed out for "${this.config.name}"`));
      });

      req.write(body);
      req.end();
    });
  }

  async sendNotification(method: string, params?: Record<string, unknown>): Promise<void> {
    // Notifications via HTTP are fire-and-forget POSTs
    try {
      await this.send({ jsonrpc: '2.0', method, params });
    } catch {
      // Silently ignore notification failures
    }
  }

  isConnected(): boolean {
    return this._isConnected;
  }

  onMessage(handler: MCPMessageHandler): void {
    this.emitter.on('message', handler);
  }

  onError(handler: MCPErrorHandler): void {
    this.emitter.on('error', handler);
  }

  onClose(handler: MCPCloseHandler): void {
    this.emitter.on('close', handler);
  }

  setAccessToken(token: string): void {
    this.accessToken = token;
  }

  setRefreshToken(fn: () => Promise<string>): void {
    this.refreshTokenFn = fn;
  }

  // ── Private Helpers ──────────────────────────────────────────────────────

  private async resolveAuthToken(): Promise<void> {
    if (this.config.auth === 'api_key' && this.config.apiKey) {
      this.accessToken = this.config.apiKey;
    } else if (this.config.auth === 'oauth') {
      // Token should be pre-resolved by OAuthFlow and set via setAccessToken
      if (!this.accessToken && this.refreshTokenFn) {
        this.accessToken = await this.refreshTokenFn();
      }
    }
  }

  private connectSSE(url: URL): Promise<void> {
    return new Promise((resolve, reject) => {
      const headers: Record<string, string> = {
        Accept: 'text/event-stream',
        'Cache-Control': 'no-cache',
        ...this.config.headers,
      };

      if (this.accessToken) {
        headers['Authorization'] = `Bearer ${this.accessToken}`;
      }

      const options: https.RequestOptions | http.RequestOptions = {
        hostname: url.hostname,
        port: url.port || (url.protocol === 'https:' ? 443 : 80),
        path: url.pathname + url.search,
        method: 'GET',
        headers,
        timeout: 0, // No timeout for SSE
      };

      this.applyMTLS(options);

      const protocol = url.protocol === 'https:' ? https : http;
      const req = protocol.request(options);
      let buffer = '';

      req.on('response', (res) => {
        if (res.statusCode && res.statusCode >= 400) {
          reject(new Error(`SSE connection failed with HTTP ${res.statusCode}`));
          return;
        }

        resolve();

        res.on('data', (chunk: Buffer) => {
          buffer += chunk.toString();
          const events = buffer.split('\n\n');
          buffer = events.pop() ?? '';

          for (const event of events) {
            this.parseSSEEvent(event);
          }
        });
      });

      req.on('error', (err) => {
        this.emitter.emit('error', err);
        if (!this._isConnected) reject(err);
        else this.attemptReconnect();
      });

      req.on('close', () => {
        this._isConnected = false;
        this.emitter.emit('close');
        if (this.reconnectAttempts < this.maxReconnectAttempts) {
          this.attemptReconnect();
        }
      });

      req.end();
      this.sseStream = req;
    });
  }

  private parseSSEEvent(event: string): void {
    const lines = event.split('\n');
    let _eventType = 'message';
    let data = '';
    let id = '';

    for (const line of lines) {
      if (line.startsWith('event: ')) {
        _eventType = line.slice(7).trim();
      } else if (line.startsWith('data: ')) {
        data += line.slice(6);
      } else if (line.startsWith('id: ')) {
        id = line.slice(4).trim();
      }
    }

    if (id) this.lastEventId = id;

    if (!data) return;

    try {
      const msg: MCPMessage = JSON.parse(data);
      this.handleMessage(msg);
    } catch {
      log.warn(`Failed to parse SSE message from "${this.config.name}": ${data}`);
    }
  }

  private handleMessage(msg: MCPMessage): void {
    // SSE delivers both responses (matched by id) and notifications (no id)
    // For HTTP transport, responses come via the SSE stream
    this.emitter.emit('message', msg);
  }

  private attemptReconnect(): void {
    if (this.reconnectAttempts >= this.maxReconnectAttempts) return;
    this.reconnectAttempts++;
    const delay = this.reconnectDelayMs * this.reconnectAttempts;
    log.info(`Reconnecting SSE for "${this.config.name}" (attempt ${this.reconnectAttempts}/${this.maxReconnectAttempts}) in ${delay}ms...`);
    setTimeout(() => {
      if (!this._isConnected && this.config.url) {
        this.connectSSE(new URL(this.config.url)).catch((err) => {
          log.error(`SSE reconnect failed for "${this.config.name}": ${err.message}`);
        });
      }
    }, delay);
  }

  private applyMTLS(options: https.RequestOptions | http.RequestOptions): void {
    if (this.config.auth !== 'mtls') return;

    // Lazy import to avoid circular dependency at module level
    try {
      const { mTLSManager } = _require('../security/mTLSManager') as typeof import('../security/mTLSManager');
      const agentOptions = mTLSManager.createAgentOptions(this.config);
      if (agentOptions) {
        Object.assign(options, agentOptions);
      }
    } catch {
      // mTLS module not available, skip
    }
  }
}

// ── Transport Factory ────────────────────────────────────────────────────────

export function createTransport(
  config: MCPServerConfig,
  options?: { maxReconnectAttempts?: number; reconnectDelayMs?: number }
): MCPTransportBase {
  switch (config.transport) {
    case 'stdio':
      return new StdioMCPTransport(config, options);
    case 'http':
      return new HttpMCPTransport(config, options);
    default:
      throw new Error(`Unsupported transport type: ${(config as MCPServerConfig).transport}`);
  }
}
