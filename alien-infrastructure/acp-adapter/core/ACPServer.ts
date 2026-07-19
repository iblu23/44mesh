// ── ACP Server ─────────────────────────────────────────────────────────────────
// Core ACP (Agent Communication Protocol) server implementation.
// Handles JSON-RPC message lifecycle, transport abstraction (stdio/tcp/websocket),
// session management, tool registration, and method dispatch.
// Designed for IDE integration with VSCode, Cursor, Zed, JetBrains, Windsurf.
// ──────────────────────────────────────────────────────────────────────────────

import * as net from 'node:net';
import * as readline from 'node:readline';
import { randomUUID } from 'node:crypto';
import {
  ACP_ERROR_CODES,
  type ACPConfig,
  type ACPRequest,
  type ACPResponse,
  type ACPNotification,
  type ACPCapability,
  type ACPEditorInfo,
  type ACPToolDefinition,
  type ACPSession,
  type ACPErrorHandler,
  type ACPCloseHandler,
  type ACPNotificationHandler,
  type ACPServerOptions,
} from '../contracts/interfaces';

// ── Logger ────────────────────────────────────────────────────────────────────

function createLogger(logLevel: string, customLogFn?: (level: string, msg: string, meta?: Record<string, unknown>) => void) {
  const levels = { debug: 0, info: 1, warn: 2, error: 3 };
  const currentLevel = levels[logLevel as keyof typeof levels] ?? levels.info;

  const log = (level: string, msg: string, meta?: Record<string, unknown>) => {
    if (customLogFn) {
      customLogFn(level, msg, meta);
      return;
    }
    const levelNum = levels[level as keyof typeof levels] ?? levels.info;
    if (levelNum < currentLevel) return;
    const prefix = `[acp-server] ${level.toUpperCase()}:`;
    if (meta && Object.keys(meta).length > 0) {
      console.error(prefix, msg, JSON.stringify(meta));
    } else {
      console.error(prefix, msg);
    }
  };

  return {
    debug: (msg: string, meta?: Record<string, unknown>) => log('debug', msg, meta),
    info: (msg: string, meta?: Record<string, unknown>) => log('info', msg, meta),
    warn: (msg: string, meta?: Record<string, unknown>) => log('warn', msg, meta),
    error: (msg: string, meta?: Record<string, unknown>) => log('error', msg, meta),
  };
}

type Logger = ReturnType<typeof createLogger>;

// ── Tool Handler Interface ────────────────────────────────────────────────────

export interface ACPToolHandler {
  handler: (params: Record<string, unknown>, sessionId?: string) => Promise<unknown>;
  description: string;
  schema?: Record<string, unknown>;
}

// ── ACP Server ────────────────────────────────────────────────────────────────

export class ACPServer {
  private config: ACPConfig;
  private log: Logger;
  private tools: Map<string, ACPToolHandler> = new Map();
  private sessions: Map<string, ACPSession> = new Map();
  private editor: ACPEditorInfo | null = null;
  private running = false;
  private initialized = false;
  private tcpServer: net.Server | null = null;
  private rl: readline.Interface | null = null;
  private wsServer: unknown = null; // WebSocketServer; typed loosely to avoid forced dependency
  private errorHandlers: Set<ACPErrorHandler> = new Set();
  private closeHandlers: Set<ACPCloseHandler> = new Set();
  private notificationHandlers: Map<string, Set<ACPNotificationHandler>> = new Map();
  private messageCounter = 0;

  constructor(options: ACPServerOptions) {
    this.config = options.config;
    this.log = createLogger(this.config.logLevel, options.logFn);
  }

  // ── Lifecycle ───────────────────────────────────────────────────────────────

  /**
   * Start the ACP server on the configured transport.
   */
  async start(): Promise<void> {
    if (this.running) {
      this.log.warn('ACP server is already running');
      return;
    }

    this.running = true;
    this.registerBuiltinTools();

    this.log.info(`Starting ACP server (transport: ${this.config.transport})`);

    switch (this.config.transport) {
      case 'stdio':
        await this.startStdio();
        break;
      case 'tcp':
        await this.startTCP();
        break;
      case 'websocket':
        await this.startWebSocket();
        break;
      default:
        throw new Error(`Unsupported transport: ${this.config.transport}`);
    }

    this.log.info('ACP server started', {
      transport: this.config.transport,
      host: this.config.host ?? '127.0.0.1',
      port: this.config.port,
    });
  }

  /**
   * Gracefully stop the ACP server and all sessions.
   */
  async stop(): Promise<void> {
    if (!this.running) return;

    this.log.info('Stopping ACP server...');

    // Close all sessions
    for (const sessionId of this.sessions.keys()) {
      this.sessions.delete(sessionId);
    }

    // Stop transport
    if (this.config.transport === 'stdio' && this.rl) {
      this.rl.close();
      this.rl = null;
    } else if (this.config.transport === 'tcp' && this.tcpServer) {
      await new Promise<void>((resolve) => this.tcpServer!.close(() => resolve()));
      this.tcpServer = null;
    } else if (this.config.transport === 'websocket') {
      // WebSocket close handled by the ws server
    }

    this.running = false;
    this.initialized = false;
    this.editor = null;

    for (const handler of this.closeHandlers) {
      try { handler(); } catch { /* ignore */ }
    }

    this.log.info('ACP server stopped');
  }

  /**
   * Get current server status.
   */
  getStatus(): Record<string, unknown> {
    return {
      running: this.running,
      initialized: this.initialized,
      transport: this.config.transport,
      editor: this.editor,
      toolCount: this.tools.size,
      sessionCount: this.sessions.size,
      uptime: process.uptime(),
    };
  }

  // ── Tool Registration ───────────────────────────────────────────────────────

  /**
   * Register a tool that can be called via ACP.
   */
  registerACPTool(
    name: string,
    handler: ACPToolHandler,
  ): void {
    this.tools.set(name, handler);
    this.log.debug(`Registered ACP tool: ${name}`);
  }

  /**
   * Unregister a previously registered tool.
   */
  unregisterACPTool(name: string): boolean {
    const removed = this.tools.delete(name);
    if (removed) {
      this.log.debug(`Unregistered ACP tool: ${name}`);
    }
    return removed;
  }

  // ── Event Handlers ──────────────────────────────────────────────────────────

  onError(handler: ACPErrorHandler): void {
    this.errorHandlers.add(handler);
  }

  onClose(handler: ACPCloseHandler): void {
    this.closeHandlers.add(handler);
  }

  onNotification(method: string, handler: ACPNotificationHandler): void {
    if (!this.notificationHandlers.has(method)) {
      this.notificationHandlers.set(method, new Set());
    }
    this.notificationHandlers.get(method)!.add(handler);
  }

  // ── Request Handling ────────────────────────────────────────────────────────

  /**
   * Handle an incoming ACP request and return a response.
   */
  async handleRequest(request: ACPRequest): Promise<ACPResponse> {
    this.log.debug(`Handling request: ${request.method}`, { id: request.id });

    // Validate JSON-RPC structure
    if (request.jsonrpc !== '2.0') {
      return this.error(request.id, ACP_ERROR_CODES.INVALID_REQUEST, 'Invalid JSON-RPC version');
    }

    try {
      switch (request.method) {
        // ── Lifecycle ──────────────────────────────────────────────────────
        case 'initialize':
          return await this.handleInitialize(request.params);
        case 'shutdown':
          return await this.handleShutdown(request.id);

        // ── Tools ──────────────────────────────────────────────────────────
        case 'tools/list':
          return this.handleToolsList(request.id);
        case 'tools/call':
          return await this.handleToolCall(request.params, request.id);

        // ── Sessions ───────────────────────────────────────────────────────
        case 'session/create':
          return await this.handleSessionCreate(request.params, request.id);
        case 'session/chat':
          return await this.handleSessionChat(request.params, request.id);
        case 'session/close':
          return await this.handleSessionClose(request.params, request.id);

        // ── Resources ──────────────────────────────────────────────────────
        case 'resources/list':
          return this.handleResourcesList(request.id);
        case 'resources/read':
          return await this.handleResourceRead(request.params, request.id);

        // ── Prompts ────────────────────────────────────────────────────────
        case 'prompts/get':
          return await this.handlePromptsGet(request.params, request.id);

        case 'notifications/initialized':
          return this.handleNotificationInitialized(request.id);

        default:
          return this.error(request.id, ACP_ERROR_CODES.METHOD_NOT_FOUND, `Method not found: ${request.method}`);
      }
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Internal server error';
      this.log.error(`Error handling ${request.method}: ${message}`);
      return this.error(request.id, ACP_ERROR_CODES.INTERNAL_ERROR, message);
    }
  }

  /**
   * Handle an incoming notification (no response expected).
   */
  handleNotification(notification: ACPNotification): void {
    const handlers = this.notificationHandlers.get(notification.method);
    if (handlers) {
      for (const handler of handlers) {
        try {
          handler(notification);
        } catch (err) {
          this.log.error(`Notification handler error: ${(err as Error).message}`);
        }
      }
    }
  }

  // ── Private ─────────────────────────────────────────────────────────────────

  /**
   * Get server capabilities for the initialize response.
   */
  private getCapabilities(): ACPCapability {
    return {
      name: 'ALIEN Mesh',
      version: '1.0.0',
      description: '31-System Universal Software Generation Mesh',
      tools: Array.from(this.tools.keys()),
      features: [
        'sessions',
        'chat',
        'search',
        'files',
        'diagnostics',
        'completions',
        'tools',
        'resources',
        'prompts',
      ],
    };
  }

  /**
   * Get list of registered tools for tools/list.
   */
  private getToolsList(): ACPToolDefinition[] {
    return Array.from(this.tools.entries()).map(([name, handler]) => ({
      name,
      description: handler.description,
      inputSchema: handler.schema,
    }));
  }

  /**
   * Register built-in ACP tools that are always available.
   */
  private registerBuiltinTools(): void {
    this.registerACPTool('acp_status', {
      handler: async () => this.getStatus(),
      description: 'Get the current ACP server status and editor information',
      schema: {
        type: 'object',
        properties: {},
      },
    });

    this.registerACPTool('acp_sessions_list', {
      handler: async () => ({
        sessions: Array.from(this.sessions.values()).map((s) => ({
          id: s.id,
          editor: s.editor.name,
          createdAt: s.createdAt,
          lastActivityAt: s.lastActivityAt,
          messageCount: s.messageCount,
        })),
        count: this.sessions.size,
      }),
      description: 'List all active ACP sessions',
      schema: {
        type: 'object',
        properties: {},
      },
    });

    this.registerACPTool('acp_session_get', {
      handler: async (params) => {
        const sessionId = params.sessionId as string;
        if (!sessionId) throw new Error('sessionId is required');
        const session = this.sessions.get(sessionId);
        if (!session) throw new Error(`Session not found: ${sessionId}`);
        return session;
      },
      description: 'Get details of a specific ACP session',
      schema: {
        type: 'object',
        required: ['sessionId'],
        properties: {
          sessionId: { type: 'string', description: 'The session ID' },
        },
      },
    });

    this.registerACPTool('acp_tools_list', {
      handler: async () => ({
        tools: this.getToolsList(),
        count: this.tools.size,
      }),
      description: 'List all registered ACP tools with their schemas',
      schema: {
        type: 'object',
        properties: {},
      },
    });
  }

  // ── Transport Implementations ───────────────────────────────────────────────

  /**
   * Start stdio transport: read JSON-RPC from stdin, write to stdout.
   */
  private async startStdio(): Promise<void> {
    const rl = readline.createInterface({
      input: process.stdin,
      crlfDelay: Infinity,
    });

    this.rl = rl;

    // Write responses to stdout
    const writeResponse = (response: ACPResponse) => {
      process.stdout.write(JSON.stringify(response) + '\n');
    };

    for await (const line of rl) {
      if (!this.running) break;
      if (!line.trim()) continue;

      try {
        const parsed = JSON.parse(line);

        if (parsed.method && parsed.id !== undefined) {
          // This is a request
          const response = await this.handleRequest(parsed as ACPRequest);
          writeResponse(response);
        } else if (parsed.method && parsed.id === undefined) {
          // This is a notification
          this.handleNotification(parsed as ACPNotification);
        } else {
          writeResponse({
            jsonrpc: '2.0',
            id: parsed.id ?? null,
            error: { code: ACP_ERROR_CODES.INVALID_REQUEST, message: 'Invalid request' },
          });
        }
      } catch (err) {
        writeResponse({
          jsonrpc: '2.0',
          id: null,
          error: { code: ACP_ERROR_CODES.PARSE_ERROR, message: `Parse error: ${(err as Error).message}` },
        });
      }
    }
  }

  /**
   * Start TCP transport: listen on host:port for JSON-RPC connections.
   */
  private async startTCP(): Promise<void> {
    const port = this.config.port ?? 8765;
    const host = this.config.host ?? '127.0.0.1';

    return new Promise((resolve, reject) => {
      this.tcpServer = net.createServer((socket) => {
        let buffer = '';

        socket.on('data', (data: Buffer) => {
          buffer += data.toString();

          // Process complete lines (newline-delimited JSON)
          const lines = buffer.split('\n');
          buffer = lines.pop() ?? '';

          for (const line of lines) {
            if (!line.trim()) continue;

            try {
              const parsed = JSON.parse(line);

              if (parsed.method && parsed.id !== undefined) {
                this.handleRequest(parsed as ACPRequest)
                  .then((response) => {
                    socket.write(JSON.stringify(response) + '\n');
                  })
                  .catch((err) => {
                    socket.write(JSON.stringify({
                      jsonrpc: '2.0',
                      id: parsed.id,
                      error: { code: ACP_ERROR_CODES.INTERNAL_ERROR, message: err.message },
                    }) + '\n');
                  });
              } else if (parsed.method) {
                this.handleNotification(parsed as ACPNotification);
              }
            } catch (err) {
              socket.write(JSON.stringify({
                jsonrpc: '2.0',
                id: null,
                error: { code: ACP_ERROR_CODES.PARSE_ERROR, message: `Parse error: ${(err as Error).message}` },
              }) + '\n');
            }
          }
        });

        socket.on('error', (err) => {
          this.log.error(`TCP socket error: ${err.message}`);
          for (const handler of this.errorHandlers) {
            try { handler(err); } catch { /* ignore */ }
          }
        });

        socket.on('close', () => {
          this.log.debug('TCP socket closed');
        });
      });

      this.tcpServer.on('error', (err) => {
        this.log.error(`TCP server error: ${err.message}`);
        reject(err);
      });

      this.tcpServer.listen(port, host, () => {
        this.log.info(`TCP server listening on ${host}:${port}`);
        resolve();
      });
    });
  }

  /**
   * Start WebSocket transport. Requires the `ws` package to be installed.
   */
  private async startWebSocket(): Promise<void> {
    const port = this.config.port ?? 8765;
    const host = this.config.host ?? '127.0.0.1';

    // Dynamic import of ws to avoid hard dependency
    let wsModule: { WebSocketServer: new (options: Record<string, unknown>) => unknown };
    try {
      wsModule = await import('ws');
    } catch {
      throw new Error(
        'WebSocket transport requires the "ws" package. ' +
        'Install it with: npm install ws'
      );
    }

    const { WebSocketServer } = wsModule;

    return new Promise((resolve, reject) => {
      const wss = new WebSocketServer({ port, host });

      (wss as Record<string, unknown>).on = (
        event: string,
        handler: (...args: unknown[]) => void,
      ) => {
        if (event === 'connection') {
          (wss as Record<string, unknown>)._connectionHandler = handler;
        } else if (event === 'error') {
          (wss as Record<string, unknown>)._errorHandler = handler;
        }
      };

      // We need a minimal WebSocket wrapper. Since ws is dynamically loaded,
      // we use a generic approach.
      (wss as Record<string, unknown>).on('connection', (ws: Record<string, unknown>) => {
        this.log.info('WebSocket client connected');

        const send = (data: string) => {
          if (typeof (ws as Record<string, unknown>).send === 'function') {
            (ws as Record<string, unknown>).send(data);
          }
        };

        (ws as Record<string, unknown>).on = (event: string, handler: (...args: unknown[]) => void) => {
          if (event === 'message') {
            (ws as Record<string, unknown>)._messageHandler = handler;
          } else if (event === 'close') {
            (ws as Record<string, unknown>)._closeHandler = handler;
          } else if (event === 'error') {
            (ws as Record<string, unknown>)._errorHandler = handler;
          }
        };

        (ws as Record<string, unknown>).on('message', (raw: Buffer | string) => {
          const message = raw.toString();

          try {
            const parsed = JSON.parse(message);

            if (parsed.method && parsed.id !== undefined) {
              this.handleRequest(parsed as ACPRequest)
                .then((response) => send(JSON.stringify(response)))
                .catch((err) => {
                  send(JSON.stringify({
                    jsonrpc: '2.0',
                    id: parsed.id,
                    error: { code: ACP_ERROR_CODES.INTERNAL_ERROR, message: err.message },
                  }));
                });
            } else if (parsed.method) {
              this.handleNotification(parsed as ACPNotification);
            }
          } catch (err) {
            send(JSON.stringify({
              jsonrpc: '2.0',
              id: null,
              error: { code: ACP_ERROR_CODES.PARSE_ERROR, message: `Parse error: ${(err as Error).message}` },
            }));
          }
        });

        (ws as Record<string, unknown>).on('close', () => {
          this.log.info('WebSocket client disconnected');
        });

        (ws as Record<string, unknown>).on('error', (err: Error) => {
          this.log.error(`WebSocket error: ${err.message}`);
          for (const handler of this.errorHandlers) {
            try { handler(err); } catch { /* ignore */ }
          }
        });
      });

      (wss as Record<string, unknown>).on('error', (err: Error) => {
        this.log.error(`WebSocket server error: ${err.message}`);
        reject(err);
      });

      // Store reference for stop()
      this.wsServer = wss;

      this.log.info(`WebSocket server listening on ws://${host}:${port}`);
      resolve();
    });
  }

  // ── Method Handlers ─────────────────────────────────────────────────────────

  private async handleInitialize(params?: Record<string, unknown>): Promise<ACPResponse> {
    const editorInfo = params?.editorInfo as ACPEditorInfo | undefined;
    this.editor = editorInfo ?? null;
    this.initialized = true;

    this.log.info('ACP initialized', {
      editor: this.editor?.name ?? 'unknown',
      version: this.editor?.version ?? 'unknown',
    });

    return {
      jsonrpc: '2.0',
      id: 'init',
      result: {
        capabilities: this.getCapabilities(),
        protocolVersion: '0.1.0',
        serverInfo: {
          name: 'ALIEN Mesh',
          version: '1.0.0',
        },
      },
    };
  }

  private async handleShutdown(id: string | number): Promise<ACPResponse> {
    // Schedule shutdown after response is sent
    setImmediate(() => {
      this.stop().catch((err) => {
        this.log.error(`Shutdown error: ${err.message}`);
      });
    });

    return {
      jsonrpc: '2.0',
      id,
      result: { message: 'Server shutting down' },
    };
  }

  private handleToolsList(id: string | number): ACPResponse {
    return {
      jsonrpc: '2.0',
      id,
      result: {
        tools: this.getToolsList(),
      },
    };
  }

  private async handleToolCall(
    params?: Record<string, unknown>,
    id?: string | number,
  ): Promise<ACPResponse> {
    const toolName = params?.tool as string;
    const args = (params?.args as Record<string, unknown>) ?? {};
    const sessionId = params?.sessionId as string | undefined;

    if (!toolName) {
      return this.error(id, ACP_ERROR_CODES.INVALID_PARAMS, 'Tool name is required');
    }

    const tool = this.tools.get(toolName);
    if (!tool) {
      return this.error(id, ACP_ERROR_CODES.TOOL_NOT_FOUND, `Tool not found: ${toolName}`);
    }

    try {
      const result = await tool.handler(args, sessionId);
      return {
        jsonrpc: '2.0',
        id: id ?? this.messageCounter++,
        result,
      };
    } catch (err) {
      const message = err instanceof Error ? err.message : 'Tool execution failed';
      return this.error(id, ACP_ERROR_CODES.TOOL_EXECUTION_ERROR, message);
    }
  }

  private async handleSessionCreate(
    params?: Record<string, unknown>,
    id?: string | number,
  ): Promise<ACPResponse> {
    const editorInfo = (params?.editorInfo as ACPEditorInfo) ?? this.editor;
    if (!editorInfo) {
      return this.error(id, ACP_ERROR_CODES.INVALID_PARAMS, 'Editor info is required for session creation');
    }

    const sessionId = randomUUID();
    const now = new Date().toISOString();

    const session: ACPSession = {
      id: sessionId,
      editor: editorInfo,
      createdAt: now,
      lastActivityAt: now,
      messageCount: 0,
      metadata: params?.metadata as Record<string, unknown> | undefined,
    };

    this.sessions.set(sessionId, session);
    this.log.info(`Session created: ${sessionId}`);

    return {
      jsonrpc: '2.0',
      id: id ?? this.messageCounter++,
      result: session,
    };
  }

  private async handleSessionChat(
    params?: Record<string, unknown>,
    id?: string | number,
  ): Promise<ACPResponse> {
    const sessionId = params?.sessionId as string;
    const message = params?.message as string;

    if (!sessionId) {
      return this.error(id, ACP_ERROR_CODES.INVALID_PARAMS, 'sessionId is required');
    }
    if (!message) {
      return this.error(id, ACP_ERROR_CODES.INVALID_PARAMS, 'message is required');
    }

    const session = this.sessions.get(sessionId);
    if (!session) {
      return this.error(id, ACP_ERROR_CODES.SESSION_NOT_FOUND, `Session not found: ${sessionId}`);
    }

    // Update session activity
    session.lastActivityAt = new Date().toISOString();
    session.messageCount++;

    // For now, echo back — actual chat handling is delegated to the agent
    return {
      jsonrpc: '2.0',
      id: id ?? this.messageCounter++,
      result: {
        sessionId,
        reply: `[ACP] Received message in session ${sessionId}`,
        messageCount: session.messageCount,
      },
    };
  }

  private async handleSessionClose(
    params?: Record<string, unknown>,
    id?: string | number,
  ): Promise<ACPResponse> {
    const sessionId = params?.sessionId as string;

    if (!sessionId) {
      return this.error(id, ACP_ERROR_CODES.INVALID_PARAMS, 'sessionId is required');
    }

    const session = this.sessions.get(sessionId);
    if (!session) {
      return this.error(id, ACP_ERROR_CODES.SESSION_NOT_FOUND, `Session not found: ${sessionId}`);
    }

    this.sessions.delete(sessionId);
    this.log.info(`Session closed: ${sessionId}`);

    return {
      jsonrpc: '2.0',
      id: id ?? this.messageCounter++,
      result: { message: 'Session closed', sessionId },
    };
  }

  private handleResourcesList(id: string | number): ACPResponse {
    return {
      jsonrpc: '2.0',
      id,
      result: {
        resources: [
          {
            uri: 'acp://status',
            name: 'ACP Server Status',
            description: 'Current server status and editor info',
            mimeType: 'application/json',
          },
          {
            uri: 'acp://capabilities',
            name: 'ACP Capabilities',
            description: 'Server capabilities and available features',
            mimeType: 'application/json',
          },
          {
            uri: 'acp://tools',
            name: 'ACP Tools',
            description: 'List of registered tools',
            mimeType: 'application/json',
          },
        ],
      },
    };
  }

  private async handleResourceRead(
    params?: Record<string, unknown>,
    id?: string | number,
  ): Promise<ACPResponse> {
    const uri = params?.uri as string;

    if (!uri) {
      return this.error(id, ACP_ERROR_CODES.INVALID_PARAMS, 'uri is required');
    }

    switch (uri) {
      case 'acp://status':
        return {
          jsonrpc: '2.0',
          id: id ?? this.messageCounter++,
          result: { contents: [{ uri, mimeType: 'application/json', text: JSON.stringify(this.getStatus(), null, 2) }] },
        };
      case 'acp://capabilities':
        return {
          jsonrpc: '2.0',
          id: id ?? this.messageCounter++,
          result: { contents: [{ uri, mimeType: 'application/json', text: JSON.stringify(this.getCapabilities(), null, 2) }] },
        };
      case 'acp://tools':
        return {
          jsonrpc: '2.0',
          id: id ?? this.messageCounter++,
          result: { contents: [{ uri, mimeType: 'application/json', text: JSON.stringify(this.getToolsList(), null, 2) }] },
        };
      default:
        return this.error(id, ACP_ERROR_CODES.FILE_NOT_FOUND, `Resource not found: ${uri}`);
    }
  }

  private async handlePromptsGet(
    params?: Record<string, unknown>,
    id?: string | number,
  ): Promise<ACPResponse> {
    const promptName = params?.name as string;

    const prompts: Record<string, { name: string; description: string; arguments: Array<{ name: string; description: string; required?: boolean }> }> = {
      'acp-welcome': {
        name: 'acp-welcome',
        description: 'Welcome message shown on initial ACP connection',
        arguments: [
          { name: 'editor', description: 'The editor name', required: true },
          { name: 'version', description: 'The editor version' },
        ],
      },
      'acp-help': {
        name: 'acp-help',
        description: 'Help information for using ACP features',
        arguments: [
          { name: 'topic', description: 'Optional help topic (tools, sessions, files, completions)' },
        ],
      },
    };

    if (promptName && prompts[promptName]) {
      return {
        jsonrpc: '2.0',
        id: id ?? this.messageCounter++,
        result: { prompt: prompts[promptName] },
      };
    }

    if (!promptName) {
      return {
        jsonrpc: '2.0',
        id: id ?? this.messageCounter++,
        result: { prompts: Object.values(prompts) },
      };
    }

    return this.error(id, ACP_ERROR_CODES.METHOD_NOT_FOUND, `Prompt not found: ${promptName}`);
  }

  private handleNotificationInitialized(id: string | number): ACPResponse {
    this.initialized = true;
    return {
      jsonrpc: '2.0',
      id,
      result: { message: 'Initialization confirmed' },
    };
  }

  // ── Utility ─────────────────────────────────────────────────────────────────

  private error(
    id: string | number | null | undefined,
    code: number,
    message: string,
    data?: unknown,
  ): ACPResponse {
    return {
      jsonrpc: '2.0',
      id: id ?? this.messageCounter++,
      error: { code, message, data },
    };
  }
}
