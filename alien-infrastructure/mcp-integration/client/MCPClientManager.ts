// ── MCP Client Manager ───────────────────────────────────────────────────────
// Manages the lifecycle of MCP client connections. Creates transport instances
// per server config, performs the MCP initialize handshake, lists tools/resources/
// prompts, applies tool filtering, and exposes a unified API for tool calls.
// ──────────────────────────────────────────────────────────────────────────────

import { EventEmitter } from 'node:events';
import * as path from 'node:path';
import * as fs from 'node:fs';
import {
  type MCPServerConfig,
  type MCPToolDefinition,
  type MCPResourceDefinition,
  type MCPPromptDefinition,
  type MCPConnectionStatus,
  type MCPMessage,
  type MCPClientManagerOptions,
  type MCPConnection,
} from '../contracts/interfaces';
import { MCPTransport } from './MCPTransport';
import { ToolFilter } from './ToolFilter';

// ── Logger (inline) ──────────────────────────────────────────────────────────

const log = {
  info: (msg: string, ...args: unknown[]) => console.error(`[mcp-client] INFO: ${msg}`, ...args),
  warn: (msg: string, ...args: unknown[]) => console.error(`[mcp-client] WARN: ${msg}`, ...args),
  error: (msg: string, ...args: unknown[]) => console.error(`[mcp-client] ERROR: ${msg}`, ...args),
  debug: (msg: string, ...args: unknown[]) => {
    if (process.env.MCP_CLIENT_DEBUG) console.error(`[mcp-client] DEBUG: ${msg}`, ...args);
  },
};

// ── MCP Client Manager ───────────────────────────────────────────────────────

export class MCPClientManager {
  private connections: Map<string, MCPConnection> = new Map();
  private transportInstances: Map<string, MCPTransport> = new Map();
  private eventEmitter = new EventEmitter();
  private initialized = false;
  private healthCheckInterval: NodeJS.Timeout | null = null;
  private options: Required<MCPClientManagerOptions>;

  static readonly DEFAULT_OPTIONS: Required<MCPClientManagerOptions> = {
    tokenDir: path.join(process.env.HOME || '/tmp', '.alien', 'mcp-tokens'),
    reconnectDelayMs: 2000,
    maxReconnectAttempts: 3,
    tracing: undefined as unknown as MCPClientManagerOptions['tracing'],
  };

  constructor(options?: MCPClientManagerOptions) {
    this.options = {
      ...MCPClientManager.DEFAULT_OPTIONS,
      ...options,
      tracing: options?.tracing ?? undefined,
    } as Required<MCPClientManagerOptions>;

    // Ensure token directory exists
    if (this.options.tokenDir) {
      fs.mkdirSync(this.options.tokenDir, { recursive: true });
    }
  }

  // ── Lifecycle ──────────────────────────────────────────────────────────────

  /**
   * Initialize connections to all configured MCP servers.
   * Validates configs, creates transports, performs MCP handshake,
   * discovers tools, applies filters, and registers everything.
   */
  async initialize(configs: Record<string, MCPServerConfig>): Promise<void> {
    if (this.initialized) {
      log.warn('MCPClientManager already initialized, reloading...');
      await this.disconnectAll();
    }

    const entries = Object.entries(configs);
    log.info(`Initializing ${entries.length} MCP server(s)...`);

    const results = await Promise.allSettled(
      entries.map(([name, config]) => this.connect(name, config))
    );

    const failures = results.filter((r) => r.status === 'rejected');
    if (failures.length > 0) {
      log.warn(`${failures.length}/${entries.length} MCP server(s) failed to connect`);
      for (const f of failures) {
        log.error(`  Connection error: ${(f as PromiseRejectedResult).reason?.message ?? 'Unknown'}`);
      }
    }

    this.initialized = true;

    // Start health check interval (every 30s)
    this.healthCheckInterval = setInterval(() => this.performHealthCheck(), 30000);
    this.healthCheckInterval.unref();

    log.info(`MCPClientManager initialized with ${this.connections.size} active connection(s)`);
  }

  /**
   * Connect to a single MCP server.
   */
  async connect(name: string, config: MCPServerConfig): Promise<MCPConnection> {
    if (this.connections.has(name)) {
      log.warn(`Server "${name}" already connected, disconnecting first`);
      await this.disconnect(name);
    }

    log.info(`Connecting to MCP server "${name}" (transport: ${config.transport})...`);

    // Create transport
    const transport = createTransport(config, {
      maxReconnectAttempts: this.options.maxReconnectAttempts,
      reconnectDelayMs: this.options.reconnectDelayMs,
    });

    // Set up event forwarding
    transport.onMessage((msg) => this.handleServerMessage(name, msg));
    transport.onError((err) => this.handleServerError(name, err));
    transport.onClose(() => this.handleServerClose(name));

    // Connect
    await transport.connect();

    // Perform MCP initialize handshake
    const _initResult = await this.performInitialize(name, transport);

    // List tools
    let tools: MCPToolDefinition[] = [];
    if (config.tools?.resources !== false) {
      tools = await this.listTools(name, transport);
    }

    // Apply tool filtering
    const filterConfig = ToolFilter.parseToolsFilter(config);
    const filteredTools = ToolFilter.applyFullFilter(tools, filterConfig, true);

    // List resources if supported
    let resources: MCPResourceDefinition[] = [];
    if (config.tools?.resources !== false) {
      try {
        resources = await this.listResources(name, transport);
      } catch {
        // Resources are optional
        log.debug(`Server "${name}" does not support resources`);
      }
    }

    // List prompts if supported
    let prompts: MCPPromptDefinition[] = [];
    if (config.tools?.prompts !== false) {
      try {
        prompts = await this.listPrompts(name, transport);
      } catch {
        // Prompts are optional
        log.debug(`Server "${name}" does not support prompts`);
      }
    }

    // Build connection record
    const connection: MCPConnection = {
      config,
      transport,
      tools: filteredTools,
      resources,
      prompts,
      connected: true,
      connectedAt: Date.now(),
      lastActivityAt: Date.now(),
      callCount: 0,
      errorCount: 0,
    };

    this.connections.set(name, connection);
    this.transportInstances.set(name, transport);

    log.info(`Connected to "${name}": ${filteredTools.length} tool(s), ${resources.length} resource(s), ${prompts.length} prompt(s)`);

    this.eventEmitter.emit('connected', { name, toolCount: filteredTools.length });

    return connection;
  }

  /**
   * Disconnect from a single MCP server.
   */
  async disconnect(name: string): Promise<void> {
    const connection = this.connections.get(name);
    if (!connection) return;

    log.info(`Disconnecting from MCP server "${name}"...`);

    try {
      await connection.transport.disconnect();
    } catch (err) {
      log.warn(`Error disconnecting "${name}": ${(err as Error).message}`);
    }

    this.connections.delete(name);
    this.transportInstances.delete(name);
    this.eventEmitter.emit('disconnected', { name });
  }

  /**
   * Disconnect from all servers.
   */
  async disconnectAll(): Promise<void> {
    const names = Array.from(this.connections.keys());
    await Promise.all(names.map((name) => this.disconnect(name)));

    if (this.healthCheckInterval) {
      clearInterval(this.healthCheckInterval);
      this.healthCheckInterval = null;
    }

    this.initialized = false;
    log.info('All MCP connections closed');
  }

  /**
   * Reload all connections (useful after config changes).
   */
  async reload(newConfigs?: Record<string, MCPServerConfig>): Promise<void> {
    // Build config map from current connections if not provided
    const configs: Record<string, MCPServerConfig> = {};
    if (newConfigs) {
      Object.assign(configs, newConfigs);
    } else {
      for (const [name, conn] of this.connections) {
        configs[name] = conn.config;
      }
    }

    await this.disconnectAll();
    await this.initialize(configs);
  }

  // ── Tool Invocation ─────────────────────────────────────────────────────────

  /**
   * Call a tool on a specific MCP server.
   * The toolName should be the ORIGINAL tool name (not the prefixed version).
   */
  async callTool(serverName: string, toolName: string, args: Record<string, unknown>): Promise<unknown> {
    const connection = this.connections.get(serverName);
    if (!connection) throw new Error(`MCP server "${serverName}" not connected`);
    if (!connection.connected) throw new Error(`MCP server "${serverName}" is disconnected`);

    // Verify tool exists
    const tool = connection.tools.find((t) => t.name === toolName);
    if (!tool) {
      throw new Error(`Tool "${toolName}" not found on server "${serverName}". Available tools: ${connection.tools.map((t) => t.name).join(', ')}`);
    }

    connection.callCount++;
    connection.lastActivityAt = Date.now();

    log.info(`Calling tool "${serverName}.${toolName}" with args: ${JSON.stringify(args)}`);

    const response = await connection.transport.send({
      jsonrpc: '2.0',
      method: 'tools/call',
      params: {
        name: toolName,
        arguments: args,
      },
    });

    if (response.error) {
      connection.errorCount++;
      throw new Error(`MCP tool call "${serverName}.${toolName}" failed: ${response.error.message} (code ${response.error.code})`);
    }

    return response.result;
  }

  /**
   * Call a tool using its registered (prefixed) name.
   * Automatically resolves server and original tool name.
   */
  async callRegisteredTool(registeredName: string, args: Record<string, unknown>): Promise<unknown> {
    const resolved = ToolFilter.stripPrefix(registeredName);
    if (!resolved) {
      throw new Error(`Invalid registered tool name: "${registeredName}" (must start with "mcp_")`);
    }
    return this.callTool(resolved.serverName, resolved.toolName, args);
  }

  // ── Resource Operations ─────────────────────────────────────────────────────

  /**
   * Read a resource from an MCP server.
   */
  async readResource(serverName: string, uri: string): Promise<unknown> {
    const connection = this.connections.get(serverName);
    if (!connection) throw new Error(`MCP server "${serverName}" not connected`);

    connection.lastActivityAt = Date.now();

    const response = await connection.transport.send({
      jsonrpc: '2.0',
      method: 'resources/read',
      params: { uri },
    });

    if (response.error) {
      throw new Error(`MCP resource read failed: ${response.error.message}`);
    }

    return response.result;
  }

  /**
   * Subscribe to resource updates from a server.
   */
  async subscribeResource(serverName: string, uri: string): Promise<void> {
    const connection = this.connections.get(serverName);
    if (!connection) throw new Error(`MCP server "${serverName}" not connected`);

    await connection.transport.sendNotification('resources/subscribe', { uri });
    log.info(`Subscribed to resource "${uri}" on "${serverName}"`);
  }

  // ── Prompt Operations ───────────────────────────────────────────────────────

  /**
   * Get a prompt from an MCP server.
   */
  async getPrompt(serverName: string, name: string, args?: Record<string, unknown>): Promise<unknown> {
    const connection = this.connections.get(serverName);
    if (!connection) throw new Error(`MCP server "${serverName}" not connected`);

    connection.lastActivityAt = Date.now();

    const response = await connection.transport.send({
      jsonrpc: '2.0',
      method: 'prompts/get',
      params: { name, arguments: args },
    });

    if (response.error) {
      throw new Error(`MCP prompt get failed: ${response.error.message}`);
    }

    return response.result;
  }

  // ── Status ──────────────────────────────────────────────────────────────────

  /**
   * Get status of a single connection.
   */
  getStatus(name: string): MCPConnectionStatus | undefined {
    const connection = this.connections.get(name);
    if (!connection) return undefined;

    return {
      name,
      connected: connection.connected,
      toolCount: connection.tools.length,
      resourceCount: connection.resources.length,
      promptCount: connection.prompts.length,
      uptime: Date.now() - connection.connectedAt,
      lastPingMs: connection.lastActivityAt > 0 ? Date.now() - connection.lastActivityAt : undefined,
      transport: connection.config.transport,
      error: connection.errorCount > 0 ? `${connection.errorCount} error(s)` : undefined,
    };
  }

  /**
   * List status of all connections.
   */
  listConnections(): MCPConnectionStatus[] {
    return Array.from(this.connections.keys())
      .map((name) => this.getStatus(name))
      .filter((s): s is MCPConnectionStatus => s !== undefined);
  }

  /**
   * Get all registered (prefixed) tool definitions across all servers.
   */
  getRegisteredTools(): MCPToolDefinition[] {
    const result: MCPToolDefinition[] = [];
    for (const [serverName, connection] of this.connections) {
      for (const tool of connection.tools) {
        result.push({
          ...tool,
          name: ToolFilter.prefixToolName(serverName, tool.name),
          serverName,
        });
      }
    }
    return result;
  }

  /**
   * Get all tool definitions grouped by server.
   */
  getToolsByServer(): Map<string, MCPToolDefinition[]> {
    const result = new Map<string, MCPToolDefinition[]>();
    for (const [serverName, connection] of this.connections) {
      result.set(serverName, [...connection.tools]);
    }
    return result;
  }

  /**
   * Get a specific connection by name.
   */
  getConnection(name: string): MCPConnection | undefined {
    return this.connections.get(name);
  }

  // ── Event Handlers ──────────────────────────────────────────────────────────

  /**
   * Listen for connection events.
   */
  on(event: 'connected' | 'disconnected' | 'tool_list_changed', handler: (...args: unknown[]) => void): void {
    this.eventEmitter.on(event, handler);
  }

  /**
   * Handle dynamic tool list changes (notifications/tools/list_changed).
   */
  async handleToolListChanged(serverName: string): Promise<void> {
    const connection = this.connections.get(serverName);
    if (!connection) return;

    log.info(`Tool list changed notification for "${serverName}", refreshing...`);

    const tools = await this.listTools(serverName, connection.transport);
    const filterConfig = ToolFilter.parseToolsFilter(connection.config);
    connection.tools = ToolFilter.applyFullFilter(tools, filterConfig, true);

    log.info(`Refreshed tools for "${serverName}": ${connection.tools.length} tool(s)`);

    this.eventEmitter.emit('tool_list_changed', { serverName, toolCount: connection.tools.length });
  }

  /**
   * Subscribe to notifications from a server.
   */
  async subscribeToNotifications(serverName: string): Promise<void> {
    const connection = this.connections.get(serverName);
    if (!connection) return;

    // The transport's onMessage already handles all incoming notifications
    // (tool list changes, resource updates, etc.) via the event emitter.
    // Server-specific subscription requests (e.g., subscribing to resource
    // updates) are handled by the subscribeResource method.
    log.info(`Notification listener active for "${serverName}"`);
  }

  // ── Private Methods ─────────────────────────────────────────────────────────

  private async performInitialize(serverName: string, transport: MCPTransport): Promise<unknown> {
    log.debug(`Initializing MCP session with "${serverName}"...`);

    const response = await transport.send({
      jsonrpc: '2.0',
      method: 'initialize',
      params: {
        protocolVersion: '0.1.0',
        capabilities: {
          tools: {},
          resources: {},
          prompts: {},
        },
        clientInfo: {
          name: 'alien-mcp-client',
          version: '1.0.0',
        },
      },
    });

    if (response.error) {
      throw new Error(`MCP initialize failed for "${serverName}": ${response.error.message}`);
    }

    // Send initialized notification
    await transport.sendNotification('notifications/initialized');

    log.debug(`MCP session initialized with "${serverName}"`);

    return response.result;
  }

  private async listTools(serverName: string, transport: MCPTransport): Promise<MCPToolDefinition[]> {
    log.debug(`Listing tools for "${serverName}"...`);

    const response = await transport.send({
      jsonrpc: '2.0',
      method: 'tools/list',
      params: {},
    });

    if (response.error) {
      throw new Error(`Failed to list tools for "${serverName}": ${response.error.message}`);
    }

    const result = response.result as { tools?: MCPToolDefinition[] };
    const tools = result?.tools ?? [];

    // Set the server name on each tool
    for (const tool of tools) {
      tool.serverName = serverName;
    }

    log.debug(`Found ${tools.length} tool(s) on "${serverName}"`);

    return tools;
  }

  private async listResources(serverName: string, transport: MCPTransport): Promise<MCPResourceDefinition[]> {
    const response = await transport.send({
      jsonrpc: '2.0',
      method: 'resources/list',
      params: {},
    });

    if (response.error) {
      throw new Error(`Failed to list resources for "${serverName}": ${response.error.message}`);
    }

    const result = response.result as { resources?: MCPResourceDefinition[] };
    return result?.resources ?? [];
  }

  private async listPrompts(serverName: string, transport: MCPTransport): Promise<MCPPromptDefinition[]> {
    const response = await transport.send({
      jsonrpc: '2.0',
      method: 'prompts/list',
      params: {},
    });

    if (response.error) {
      throw new Error(`Failed to list prompts for "${serverName}": ${response.error.message}`);
    }

    const result = response.result as { prompts?: MCPPromptDefinition[] };
    return result?.prompts ?? [];
  }

  private handleServerMessage(serverName: string, msg: MCPMessage): void {
    // Handle server-sent notifications (tool list changes, resource updates, etc.)
    if (msg.method === 'notifications/tools/list_changed') {
      this.handleToolListChanged(serverName).catch((err) => {
        log.error(`Error handling tool list change for "${serverName}": ${err.message}`);
      });
    } else if (msg.method === 'notifications/resources/list_changed') {
      this.eventEmitter.emit('resource_list_changed', { serverName });
    } else if (msg.method === 'notifications/prompts/list_changed') {
      this.eventEmitter.emit('prompt_list_changed', { serverName });
    }
  }

  private handleServerError(serverName: string, err: Error): void {
    const connection = this.connections.get(serverName);
    if (connection) {
      connection.errorCount++;
      connection.lastActivityAt = Date.now();
    }
    log.error(`MCP server "${serverName}" transport error: ${err.message}`);
    this.eventEmitter.emit('error', { serverName, error: err.message });
  }

  private handleServerClose(serverName: string): void {
    const connection = this.connections.get(serverName);
    if (connection) {
      connection.connected = false;
    }
    log.warn(`MCP server "${serverName}" connection closed`);
    this.eventEmitter.emit('disconnected', { serverName });
  }

  private async performHealthCheck(): Promise<void> {
    for (const [name, connection] of this.connections) {
      if (!connection.connected) {
        log.warn(`Health check: "${name}" is disconnected, attempting reconnect...`);
        try {
          await this.connect(name, connection.config);
        } catch (err) {
          log.error(`Health check reconnect failed for "${name}": ${(err as Error).message}`);
        }
        continue;
      }

      // Ping the server with a lightweight tools/list
      try {
        const pingPromise = connection.transport.send({
          jsonrpc: '2.0',
          method: 'tools/list',
          params: {},
          id: `ping_${Date.now()}`,
        });

        const timeout = setTimeout(() => {
          throw new Error('Health check ping timeout');
        }, 5000);

        await pingPromise;
        clearTimeout(timeout);
      } catch {
        log.warn(`Health check ping failed for "${name}", marking as disconnected`);
        connection.connected = false;
      }
    }
  }
}
