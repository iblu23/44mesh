// ---------------------------------------------------------------------------
// RPC Tool Bridge
// ---------------------------------------------------------------------------
// Provides a registry for RPC tools that subagents can invoke. Tools are
// registered with a name, handler function, and JSON schema. The bridge
// exposes tool schemas for LLM function-calling consumption.
// ---------------------------------------------------------------------------

import {
  type RpcToolCall,
  type RpcToolResult,
  type RpcToolDefinition,
  RpcToolNotFoundError,
} from '../contracts/delegation-interfaces';

// ---------------------------------------------------------------------------
// Internal tool registration
// ---------------------------------------------------------------------------

interface ToolRegistration {
  handler: (args: Record<string, unknown>, taskId?: string) => Promise<unknown>;
  definition: RpcToolDefinition;
  createdAt: number;
}

// ---------------------------------------------------------------------------
// RPCToolBridge
// ---------------------------------------------------------------------------

export class RPCToolBridge {
  private tools: Map<string, ToolRegistration> = new Map();
  private executionLog: Array<{
    toolName: string;
    taskId?: string;
    startedAt: number;
    durationMs: number;
    success: boolean;
  }> = [];

  // ---------------------------------------------------------------
  // Tool Registration
  // ---------------------------------------------------------------

  /**
   * Register an RPC tool with a handler function and schema definition.
   */
  registerTool(
    name: string,
    handler: (args: Record<string, unknown>, taskId?: string) => Promise<unknown>,
    definition: RpcToolDefinition
  ): void {
    if (this.tools.has(name)) {
      throw new Error(`RPC tool '${name}' is already registered`);
    }
    this.tools.set(name, {
      handler,
      definition: {
        ...definition,
        name,
      },
      createdAt: Date.now(),
    });
  }

  /**
   * Register a tool with a simplified interface (auto-generates definition).
   */
  registerSimpleTool(
    name: string,
    description: string,
    handler: (args: Record<string, unknown>, taskId?: string) => Promise<unknown>,
    inputSchema?: Record<string, unknown>
  ): void {
    this.registerTool(name, handler, {
      name,
      description,
      inputSchema: inputSchema ?? {
        type: 'object',
        properties: {},
        additionalProperties: true,
      },
    });
  }

  /**
   * Unregister a tool by name.
   */
  unregisterTool(name: string): void {
    if (!this.tools.has(name)) {
      throw new Error(`RPC tool '${name}' is not registered`);
    }
    this.tools.delete(name);
  }

  /**
   * Check if a tool is registered.
   */
  hasTool(name: string): boolean {
    return this.tools.has(name);
  }

  /**
   * Get a tool's definition.
   */
  getToolDefinition(name: string): RpcToolDefinition | undefined {
    return this.tools.get(name)?.definition;
  }

  // ---------------------------------------------------------------
  // Tool Invocation
  // ---------------------------------------------------------------

  /**
   * Call a registered RPC tool with the given arguments.
   */
  async callTool(request: RpcToolCall): Promise<RpcToolResult> {
    const registration = this.tools.get(request.toolName);
    if (!registration) {
      return {
        success: false,
        data: null,
        error: `RPC tool '${request.toolName}' is not registered`,
      };
    }

    const startedAt = Date.now();

    try {
      const result = await registration.handler(request.args, request.taskId);

      this.executionLog.push({
        toolName: request.toolName,
        taskId: request.taskId,
        startedAt,
        durationMs: Date.now() - startedAt,
        success: true,
      });

      return {
        success: true,
        data: result,
      };
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : String(err);

      this.executionLog.push({
        toolName: request.toolName,
        taskId: request.taskId,
        startedAt,
        durationMs: Date.now() - startedAt,
        success: false,
      });

      return {
        success: false,
        data: null,
        error: errorMessage,
      };
    }
  }

  /**
   * Call a tool and throw on failure (for programmatic use).
   */
  async callToolOrThrow(request: RpcToolCall): Promise<unknown> {
    const result = await this.callTool(request);
    if (!result.success) {
      throw new RpcToolNotFoundError(request.toolName);
    }
    return result.data;
  }

  /**
   * Batch call multiple tools (parallel execution with no dependencies).
   */
  async callToolsParallel(requests: RpcToolCall[]): Promise<Map<string, RpcToolResult>> {
    const results = new Map<string, RpcToolResult>();
    const promises = requests.map(async (request) => {
      const result = await this.callTool(request);
      results.set(request.toolName, result);
    });

    await Promise.all(promises);
    return results;
  }

  // ---------------------------------------------------------------
  // Schema Export
  // ---------------------------------------------------------------

  /**
   * Export all registered tools as an array of JSON schemas for LLM
   * function-calling consumption.
   */
  getToolSchemas(): RpcToolDefinition[] {
    const schemas: RpcToolDefinition[] = [];
    for (const [, registration] of this.tools) {
      schemas.push({ ...registration.definition });
    }
    return schemas;
  }

  /**
   * Get tool schemas formatted as an OpenAI-compatible tools array.
   */
  getOpenAITools(): Array<{
    type: 'function';
    function: {
      name: string;
      description: string;
      parameters: Record<string, unknown>;
    };
  }> {
    return this.getToolSchemas().map((def) => ({
      type: 'function' as const,
      function: {
        name: def.name,
        description: def.description,
        parameters: def.inputSchema as Record<string, unknown>,
      },
    }));
  }

  /**
   * Get tool schemas formatted as an Anthropic-compatible tools array.
   */
  getAnthropicTools(): Array<{
    name: string;
    description: string;
    input_schema: Record<string, unknown>;
  }> {
    return this.getToolSchemas().map((def) => ({
      name: def.name,
      description: def.description,
      input_schema: def.inputSchema as Record<string, unknown>,
    }));
  }

  // ---------------------------------------------------------------
  // Introspection & Management
  // ---------------------------------------------------------------

  /**
   * List all registered tool names.
   */
  listTools(): string[] {
    return Array.from(this.tools.keys());
  }

  /**
   * Get the number of registered tools.
   */
  getToolCount(): number {
    return this.tools.size;
  }

  /**
   * Get execution log for diagnostics.
   */
  getExecutionLog(): ReadonlyArray<{
    toolName: string;
    taskId?: string;
    startedAt: number;
    durationMs: number;
    success: boolean;
  }> {
    return [...this.executionLog];
  }

  /**
   * Clear the execution log.
   */
  clearExecutionLog(): void {
    this.executionLog = [];
  }

  /**
   * Get execution statistics.
   */
  getStats(): {
    totalCalls: number;
    successfulCalls: number;
    failedCalls: number;
    averageDurationMs: number;
    toolsRegistered: number;
  } {
    const totalCalls = this.executionLog.length;
    const successfulCalls = this.executionLog.filter((e) => e.success).length;
    const failedCalls = totalCalls - successfulCalls;
    const totalDuration = this.executionLog.reduce((sum, e) => sum + e.durationMs, 0);
    const averageDurationMs = totalCalls > 0 ? totalDuration / totalCalls : 0;

    return {
      totalCalls,
      successfulCalls,
      failedCalls,
      averageDurationMs,
      toolsRegistered: this.tools.size,
    };
  }
}
