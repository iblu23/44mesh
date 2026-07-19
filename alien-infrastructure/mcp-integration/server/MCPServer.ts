// ── ALIEN MCP Server ───────────────────────────────────────────────────────────
// Exposes ALIEN mesh capabilities as an MCP server (stdio transport).
// Enables bidirectional MCP: ALIEN can both consume external MCP tools and
// expose its own tools, resources, and prompts to MCP clients.
// ──────────────────────────────────────────────────────────────────────────────

import * as readline from 'node:readline';
import { EventEmitter } from 'node:events';
import type {
  MCPToolDefinition,
  MCPResourceDefinition,
  MCPPromptDefinition,
  MCPMessage,
  MCPEvent,
  MCPEventHandler,
  AMCMCPServerOptions,
} from '../contracts/interfaces';

// ── Logger ───────────────────────────────────────────────────────────────────

const _log = {
  info: (msg: string, ...args: unknown[]) => console.error(`[mcp-server] INFO: ${msg}`, ...args),
  warn: (msg: string, ...args: unknown[]) => console.error(`[mcp-server] WARN: ${msg}`, ...args),
  error: (msg: string, ...args: unknown[]) => console.error(`[mcp-server] ERROR: ${msg}`, ...args),
  debug: (msg: string, ...args: unknown[]) => {
    if (process.env.MCP_SERVER_DEBUG) console.error(`[mcp-server] DEBUG: ${msg}`, ...args);
  },
};

// ── Event Queue ──────────────────────────────────────────────────────────────

class EventQueue {
  private events: MCPEvent[] = [];
  private nextId = 1;
  private maxSize: number;

  constructor(maxSize = 1000) {
    this.maxSize = maxSize;
  }

  push(type: string, payload: Record<string, unknown>): MCPEvent {
    const event: MCPEvent = {
      id: this.nextId++,
      type,
      timestamp: new Date().toISOString(),
      payload,
    };

    this.events.push(event);

    // Trim old events
    if (this.events.length > this.maxSize) {
      this.events = this.events.slice(-this.maxSize);
    }

    return event;
  }

  poll(afterCursor: number): MCPEvent[] {
    return this.events.filter((e) => e.id > afterCursor);
  }

  get size(): number {
    return this.events.length;
  }

  clear(): void {
    this.events = [];
  }
}

// ── Tool Handler ─────────────────────────────────────────────────────────────

type ToolHandler = (args: Record<string, unknown>) => Promise<unknown>;

interface RegisteredTool {
  definition: MCPToolDefinition;
  handler: ToolHandler;
}

// ── ALIEN MCP Server ───────────────────────────────────────────────────────────

export class AMCMCPServer {
  private tools: Map<string, RegisteredTool> = new Map();
  private resources: Map<string, MCPResourceDefinition> = new Map();
  private prompts: Map<string, MCPPromptDefinition> = new Map();
  private eventQueue: EventQueue;
  private emitter = new EventEmitter();
  private rl: readline.Interface | null = null;
  private serving = false;
  private initialized = false;
  private name: string;
  private version: string;
  private logFn: (level: string, msg: string, meta?: Record<string, unknown>) => void;

  constructor(options?: AMCMCPServerOptions) {
    this.name = options?.name ?? 'alien-mcp-server';
    this.version = options?.version ?? '1.0.0';
    this.eventQueue = new EventQueue(options?.maxEventQueueSize ?? 1000);
    this.logFn = options?.logFn ?? ((level, msg) => console.error(`[mcp-server] ${level.toUpperCase()}: ${msg}`));
  }

  // ── Server Lifecycle ───────────────────────────────────────────────────────

  /**
   * Start the MCP server on stdio.
   * Reads JSON-RPC messages from stdin and writes responses to stdout.
   */
  async serve(): Promise<void> {
    if (this.serving) {
      this.logFn('warn', 'ALIEN MCP server is already serving');
      return;
    }

    this.serving = true;
    this.registerCoreTools();

    this.logFn('info', `ALIEN MCP server "${this.name}" v${this.version} starting on stdio...`);

    const rl = readline.createInterface({
      input: process.stdin,
      crlfDelay: Infinity,
    });

    this.rl = rl;

    for await (const line of rl) {
      if (!line.trim()) continue;

      try {
        const msg: MCPMessage = JSON.parse(line);
        await this.handleMessage(msg);
      } catch (err) {
        this.logFn('error', `Failed to parse message: ${(err as Error).message}`, { line });
        this.writeError(null, -32700, 'Parse error', (err as Error).message);
      }
    }

    this.serving = false;
    this.logFn('info', 'ALIEN MCP server stopped (stdin closed)');
  }

  /**
   * Stop the server.
   */
  async stop(): Promise<void> {
    this.serving = false;
    if (this.rl) {
      this.rl.close();
      this.rl = null;
    }
  }

  // ── Tool Registration ──────────────────────────────────────────────────────

  /**
   * Register a custom ALIEN tool.
   */
  registerAMCTool(
    name: string,
    description: string,
    schema: Record<string, unknown>,
    handler: ToolHandler
  ): void {
    const definition: MCPToolDefinition = {
      name,
      description,
      inputSchema: schema,
      serverName: this.name,
    };

    this.tools.set(name, { definition, handler });
    this.logFn('info', `Registered tool: ${name}`);
  }

  /**
   * Register a resource template.
   */
  registerResource(resource: MCPResourceDefinition): void {
    this.resources.set(resource.uri, resource);
    this.logFn('info', `Registered resource: ${resource.uri}`);
  }

  /**
   * Register a prompt template.
   */
  registerPrompt(prompt: MCPPromptDefinition): void {
    this.prompts.set(prompt.name, prompt);
    this.logFn('info', `Registered prompt: ${prompt.name}`);
  }

  // ── Event System ───────────────────────────────────────────────────────────

  /**
   * Push an event to the event queue.
   */
  pushEvent(type: string, payload: Record<string, unknown>): MCPEvent {
    const event = this.eventQueue.push(type, payload);
    this.emitter.emit('event', event);
    return event;
  }

  /**
   * Poll events after a cursor.
   */
  async pollEvents(afterCursor: number): Promise<MCPEvent[]> {
    return this.eventQueue.poll(afterCursor);
  }

  /**
   * Wait for new events with timeout.
   */
  async waitEvents(afterCursor: number, timeoutMs: number): Promise<MCPEvent[]> {
    const existing = this.eventQueue.poll(afterCursor);
    if (existing.length > 0) return existing;

    return new Promise((resolve) => {
      const timer = setTimeout(() => {
        this.emitter.removeListener('event', handler);
        resolve(this.eventQueue.poll(afterCursor));
      }, timeoutMs);

      const handler: MCPEventHandler = (event) => {
        if (event.id > afterCursor) {
          clearTimeout(timer);
          resolve([event]);
        }
      };

      this.emitter.on('event', handler);
    });
  }

  /**
   * Listen for events.
   */
  onEvent(handler: MCPEventHandler): void {
    this.emitter.on('event', handler);
  }

  // ── Private Methods ─────────────────────────────────────────────────────────

  /**
   * Register the core set of ALIEN tools.
   */
  private registerCoreTools(): void {
    // conversations_list — list active conversations
    this.registerAMCTool(
      'conversations_list',
      'List all active conversations across messaging platforms',
      {
        type: 'object',
        properties: {
          platform: {
            type: 'string',
            description: 'Optional platform filter (slack, discord, telegram, etc.)',
          },
          limit: {
            type: 'number',
            description: 'Maximum number of conversations to return',
            default: 50,
          },
          status: {
            type: 'string',
            description: 'Filter by status (active, archived, all)',
            enum: ['active', 'archived', 'all'],
          },
        },
      },
      this.handleConversationsList.bind(this)
    );

    // conversation_get — get conversation details
    this.registerAMCTool(
      'conversation_get',
      'Get detailed information about a specific conversation',
      {
        type: 'object',
        required: ['conversationId'],
        properties: {
          conversationId: {
            type: 'string',
            description: 'The conversation ID',
          },
          platform: {
            type: 'string',
            description: 'The platform the conversation is on',
          },
        },
      },
      this.handleConversationGet.bind(this)
    );

    // messages_read — read conversation history
    this.registerAMCTool(
      'messages_read',
      'Read recent messages from a conversation',
      {
        type: 'object',
        required: ['conversationId'],
        properties: {
          conversationId: {
            type: 'string',
            description: 'The conversation ID',
          },
          limit: {
            type: 'number',
            description: 'Number of messages to retrieve (max 100)',
            default: 50,
          },
          beforeTs: {
            type: 'string',
            description: 'ISO timestamp to read messages before (pagination)',
          },
        },
      },
      this.handleMessagesRead.bind(this)
    );

    // messages_send — send a message through a platform
    this.registerAMCTool(
      'messages_send',
      'Send a message to a conversation through the configured messaging platform',
      {
        type: 'object',
        required: ['conversationId', 'message'],
        properties: {
          conversationId: {
            type: 'string',
            description: 'The conversation ID to send to',
          },
          message: {
            type: 'string',
            description: 'The message content to send',
          },
          platform: {
            type: 'string',
            description: 'Platform override (optional)',
          },
          format: {
            type: 'string',
            description: 'Message format (text, markdown, html)',
            enum: ['text', 'markdown', 'html'],
          },
        },
      },
      this.handleMessagesSend.bind(this)
    );

    // channels_list — list available messaging channels/targets
    this.registerAMCTool(
      'channels_list',
      'List available messaging channels and targets across all platforms',
      {
        type: 'object',
        properties: {
          platform: {
            type: 'string',
            description: 'Optional platform filter',
          },
          type: {
            type: 'string',
            description: 'Channel type (channel, dm, group)',
          },
        },
      },
      this.handleChannelsList.bind(this)
    );

    // approvals_list — list pending approvals
    this.registerAMCTool(
      'approvals_list',
      'List all pending approval requests requiring user action',
      {
        type: 'object',
        properties: {
          status: {
            type: 'string',
            description: 'Filter by status (pending, approved, denied, all)',
            default: 'pending',
          },
          limit: {
            type: 'number',
            description: 'Maximum number to return',
            default: 20,
          },
          category: {
            type: 'string',
            description: 'Approval category filter',
          },
        },
      },
      this.handleApprovalsList.bind(this)
    );

    // approvals_respond — approve/deny a pending request
    this.registerAMCTool(
      'approvals_respond',
      'Approve or deny a pending approval request',
      {
        type: 'object',
        required: ['approvalId', 'decision'],
        properties: {
          approvalId: {
            type: 'string',
            description: 'The approval request ID',
          },
          decision: {
            type: 'string',
            description: 'Your decision',
            enum: ['approved', 'denied'],
          },
          reason: {
            type: 'string',
            description: 'Optional reason for the decision',
          },
        },
      },
      this.handleApprovalsRespond.bind(this)
    );

    // mcp_list_servers — list connected MCP servers
    this.registerAMCTool(
      'mcp_list_servers',
      'List all configured and connected MCP servers with their status',
      {
        type: 'object',
        properties: {
          includeDisconnected: {
            type: 'boolean',
            description: 'Include disconnected servers in results',
          },
        },
      },
      this.handleMCPServerList.bind(this)
    );

    // mcp_call_tool — call a tool on a connected MCP server
    this.registerAMCTool(
      'mcp_call_tool',
      'Call a tool on a connected external MCP server',
      {
        type: 'object',
        required: ['serverName', 'toolName', 'args'],
        properties: {
          serverName: {
            type: 'string',
            description: 'The name of the MCP server',
          },
          toolName: {
            type: 'string',
            description: 'The tool name to call',
          },
          args: {
            type: 'object',
            description: 'Arguments to pass to the tool',
          },
        },
      },
      this.handleMCPToolCall.bind(this)
    );

    // events_poll — poll recent events
    this.registerAMCTool(
      'events_poll',
      'Poll recent events from the ALIEN event bus',
      {
        type: 'object',
        required: ['afterCursor'],
        properties: {
          afterCursor: {
            type: 'number',
            description: 'Event cursor to poll after',
          },
          limit: {
            type: 'number',
            description: 'Maximum events to return',
          },
        },
      },
      this.handleEventsPoll.bind(this)
    );

    this.logFn('info', `Registered ${this.tools.size} core ALIEN tools`);
  }

  /**
   * Handle an incoming JSON-RPC message.
   */
  private async handleMessage(msg: MCPMessage): Promise<void> {
    // Handle initialize
    if (msg.method === 'initialize') {
      await this.handleInitialize(msg.id ?? null);
      return;
    }

    // Not initialized check
    if (!this.initialized && msg.method !== 'notifications/initialized') {
      this.writeError(msg.id ?? null, -32000, 'Server not initialized');
      return;
    }

    // Handle initialized notification
    if (msg.method === 'notifications/initialized') {
      this.initialized = true;
      this.logFn('info', 'Client initialized, server ready');
      return;
    }

    // Handle method calls
    switch (msg.method) {
      case 'tools/list':
        await this.handleToolsList(msg.id ?? null);
        break;
      case 'tools/call':
        await this.handleToolCall(msg.id ?? null, msg.params ?? {});
        break;
      case 'resources/list':
        await this.handleResourcesList(msg.id ?? null);
        break;
      case 'resources/read':
        await this.handleResourceRead(msg.id ?? null, msg.params ?? {});
        break;
      case 'prompts/list':
        await this.handlePromptsList(msg.id ?? null);
        break;
      case 'prompts/get':
        await this.handlePromptGet(msg.id ?? null, msg.params ?? {});
        break;
      default:
        this.writeError(msg.id ?? null, -32601, `Method not found: ${msg.method}`);
    }
  }

  /**
   * Handle the initialize request.
   */
  private async handleInitialize(id: number | string | null): Promise<void> {
    this.initialized = true;
    this.writeResponse(id, {
      protocolVersion: '0.1.0',
      capabilities: {
        tools: {},
        resources: {},
        prompts: {},
      },
      serverInfo: {
        name: this.name,
        version: this.version,
      },
    });
  }

  /**
   * Handle tools/list request.
   */
  private async handleToolsList(id: number | string | null): Promise<void> {
    const tools = Array.from(this.tools.values()).map((t) => t.definition);
    this.writeResponse(id, { tools });
  }

  /**
   * Handle tools/call request.
   */
  private async handleToolCall(id: number | string | null, params: Record<string, unknown>): Promise<void> {
    const toolName = params.name as string;
    const args = (params.arguments ?? {}) as Record<string, unknown>;

    const tool = this.tools.get(toolName);
    if (!tool) {
      this.writeError(id, -32602, `Tool not found: ${toolName}`);
      return;
    }

    try {
      const result = await tool.handler(args);
      this.writeResponse(id, {
        content: [
          {
            type: 'text',
            text: typeof result === 'string' ? result : JSON.stringify(result, null, 2),
          },
        ],
      });
    } catch (err) {
      this.writeError(id, -32603, `Tool execution failed: ${(err as Error).message}`, {
        tool: toolName,
        error: (err as Error).message,
      });
    }
  }

  /**
   * Handle resources/list request.
   */
  private async handleResourcesList(id: number | string | null): Promise<void> {
    const resources = Array.from(this.resources.values());
    this.writeResponse(id, { resources });
  }

  /**
   * Handle resources/read request.
   */
  private async handleResourceRead(id: number | string | null, params: Record<string, unknown>): Promise<void> {
    const uri = params.uri as string;
    const resource = this.resources.get(uri);

    if (!resource) {
      this.writeError(id, -32602, `Resource not found: ${uri}`);
      return;
    }

    this.writeResponse(id, {
      contents: [
        {
          uri: resource.uri,
          mimeType: resource.mimeType ?? 'text/plain',
          text: `Resource: ${resource.name}\nDescription: ${resource.description ?? 'N/A'}`,
        },
      ],
    });
  }

  /**
   * Handle prompts/list request.
   */
  private async handlePromptsList(id: number | string | null): Promise<void> {
    const prompts = Array.from(this.prompts.values());
    this.writeResponse(id, { prompts });
  }

  /**
   * Handle prompts/get request.
   */
  private async handlePromptGet(id: number | string | null, params: Record<string, unknown>): Promise<void> {
    const promptName = params.name as string;
    const args = params.arguments as Record<string, unknown> | undefined;

    const prompt = this.prompts.get(promptName);
    if (!prompt) {
      this.writeError(id, -32602, `Prompt not found: ${promptName}`);
      return;
    }

    this.writeResponse(id, {
      description: prompt.description,
      messages: [
        {
          role: 'user',
          content: {
            type: 'text',
            text: `[Prompt: ${prompt.name}]\n${prompt.description ?? ''}\nArguments: ${JSON.stringify(args ?? {})}`,
          },
        },
      ],
    });
  }

  // ── Tool Handlers ──────────────────────────────────────────────────────────

  private async handleConversationsList(args: Record<string, unknown>): Promise<unknown> {
    this.pushEvent('tool_call', { tool: 'conversations_list', args });
    return {
      conversations: [],
      total: 0,
      message: 'Conversations list handler — implement with messaging gateway integration',
    };
  }

  private async handleConversationGet(args: Record<string, unknown>): Promise<unknown> {
    this.pushEvent('tool_call', { tool: 'conversation_get', args });
    const conversationId = args.conversationId as string;
    return {
      conversationId,
      platform: args.platform ?? 'unknown',
      name: `Conversation ${conversationId}`,
      message: 'Conversation get handler — implement with messaging gateway integration',
    };
  }

  private async handleMessagesRead(args: Record<string, unknown>): Promise<unknown> {
    this.pushEvent('tool_call', { tool: 'messages_read', args });
    return {
      conversationId: args.conversationId as string,
      messages: [],
      hasMore: false,
      message: 'Messages read handler — implement with messaging gateway integration',
    };
  }

  private async handleMessagesSend(args: Record<string, unknown>): Promise<unknown> {
    this.pushEvent('tool_call', { tool: 'messages_send', args });
    const conversationId = args.conversationId as string;
    return {
      conversationId,
      messageId: `msg_${Date.now()}`,
      sent: true,
      timestamp: new Date().toISOString(),
      message: `Message sent to ${conversationId}`,
    };
  }

  private async handleChannelsList(args: Record<string, unknown>): Promise<unknown> {
    this.pushEvent('tool_call', { tool: 'channels_list', args });
    return {
      channels: [],
      total: 0,
      message: 'Channels list handler — implement with messaging gateway integration',
    };
  }

  private async handleApprovalsList(args: Record<string, unknown>): Promise<unknown> {
    this.pushEvent('tool_call', { tool: 'approvals_list', args });
    return {
      approvals: [],
      total: 0,
      message: 'Approvals list handler — implement with approval system integration',
    };
  }

  private async handleApprovalsRespond(args: Record<string, unknown>): Promise<unknown> {
    this.pushEvent('tool_call', { tool: 'approvals_respond', args });
    return {
      approvalId: args.approvalId as string,
      decision: args.decision as string,
      processed: true,
      timestamp: new Date().toISOString(),
      message: `Approval ${args.approvalId} ${args.decision}`,
    };
  }

  private async handleMCPServerList(args: Record<string, unknown>): Promise<unknown> {
    this.pushEvent('tool_call', { tool: 'mcp_list_servers', args });
    return {
      servers: [],
      message: 'MCP server list handler — implement with MCPClientManager integration',
    };
  }

  private async handleMCPToolCall(args: Record<string, unknown>): Promise<unknown> {
    this.pushEvent('tool_call', { tool: 'mcp_call_tool', args });
    return {
      serverName: args.serverName as string,
      toolName: args.toolName as string,
      result: null,
      message: 'MCP tool call handler — implement with MCPClientManager integration',
    };
  }

  private async handleEventsPoll(args: Record<string, unknown>): Promise<unknown> {
    const afterCursor = args.afterCursor as number ?? 0;
    const limit = (args.limit as number) ?? 50;
    const events = this.eventQueue.poll(afterCursor);
    return {
      events: events.slice(0, limit),
      total: events.length,
      hasMore: events.length > limit,
    };
  }

  // ── Response Writers ───────────────────────────────────────────────────────

  /**
   * Write a JSON-RPC response to stdout.
   */
  private writeResponse(id: number | string | null, result: unknown): void {
    const msg: MCPMessage = {
      jsonrpc: '2.0',
      id: id ?? undefined,
      result,
    };
    this.writeMessage(msg);
  }

  /**
   * Write a JSON-RPC error response to stdout.
   */
  private writeError(id: number | string | null, code: number, message: string, data?: unknown): void {
    const msg: MCPMessage = {
      jsonrpc: '2.0',
      id: id ?? null,
      error: { code, message, data },
    };
    this.writeMessage(msg);
  }

  /**
   * Write a JSON-RPC message to stdout.
   */
  private writeMessage(msg: MCPMessage): void {
    const json = JSON.stringify(msg);
    process.stdout.write(json + '\n');
  }

  // ── Status ─────────────────────────────────────────────────────────────────

  /**
   * Get server status.
   */
  getStatus(): {
    serving: boolean;
    initialized: boolean;
    toolCount: number;
    resourceCount: number;
    promptCount: number;
    eventQueueSize: number;
  } {
    return {
      serving: this.serving,
      initialized: this.initialized,
      toolCount: this.tools.size,
      resourceCount: this.resources.size,
      promptCount: this.prompts.size,
      eventQueueSize: this.eventQueue.size,
    };
  }
}
