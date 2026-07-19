// ── Tool Registry ──────────────────────────────────────────────────────────────
// Central singleton registry for the ALIEN mesh tool system.
// Supports auto-discovery, manual registration, platform gating, group management,
// safe parallel execution, and LLM-consumable schema generation.
// ──────────────────────────────────────────────────────────────────────────────

import {
  DEFAULT_TOOL_REGISTRY_CONFIG,
  DEFAULT_TOOL_EXECUTION_POLICY,
  type ToolDefinition,
  type ToolRegistryConfig,
  type ToolGroup,
  type ToolCallResult,
  type ToolExecutionContext,
  type ToolMetrics,
  type ToolRegistryEvent,
  type ToolRegistryEventHandler,
  type ToolRegistryEventType,
} from '../contracts/interfaces';
import { AutoDiscovery } from './AutoDiscovery';

// ── Logger ────────────────────────────────────────────────────────────────────

const log = {
  info: (msg: string, ...args: unknown[]) => console.error(`[tool-registry] INFO: ${msg}`, ...args),
  warn: (msg: string, ...args: unknown[]) => console.error(`[tool-registry] WARN: ${msg}`, ...args),
  error: (msg: string, ...args: unknown[]) => console.error(`[tool-registry] ERROR: ${msg}`, ...args),
  debug: (msg: string, ...args: unknown[]) => {
    if (process.env.TOOL_REGISTRY_DEBUG) console.error(`[tool-registry] DEBUG: ${msg}`, ...args);
  },
};

// ── Tool Registry ─────────────────────────────────────────────────────────────

export class ToolRegistry {
  private static instance: ToolRegistry;

  private tools: Map<string, ToolDefinition> = new Map();
  private groups: Map<string, ToolGroup> = new Map();
  private metrics: Map<string, ToolMetrics> = new Map();
  private config: ToolRegistryConfig;
  private discovered = false;
  private eventHandlers: Set<ToolRegistryEventHandler> = new Set();
  private activeReads = 0;
  private activeWrites = 0;

  private constructor(config?: Partial<ToolRegistryConfig>) {
    this.config = { ...DEFAULT_TOOL_REGISTRY_CONFIG, ...config };
  }

  /**
   * Get the singleton instance.
   */
  static getInstance(config?: Partial<ToolRegistryConfig>): ToolRegistry {
    if (!ToolRegistry.instance) {
      ToolRegistry.instance = new ToolRegistry(config);
    } else if (config) {
      ToolRegistry.instance.configure(config);
    }
    return ToolRegistry.instance;
  }

  /**
   * Reset the singleton (primarily for testing).
   */
  static resetInstance(): void {
    ToolRegistry.instance = new ToolRegistry();
  }

  /**
   * Update configuration.
   */
  configure(config: Partial<ToolRegistryConfig>): void {
    this.config = { ...this.config, ...config };
  }

  /**
   * Get current configuration.
   */
  getConfig(): ToolRegistryConfig {
    return { ...this.config };
  }

  // ── Events ──────────────────────────────────────────────────────────────────

  onEvent(handler: ToolRegistryEventHandler): void {
    this.eventHandlers.add(handler);
  }

  offEvent(handler: ToolRegistryEventHandler): void {
    this.eventHandlers.delete(handler);
  }

  private emitEvent(
    type: ToolRegistryEventType,
    data?: Partial<ToolRegistryEvent>,
  ): void {
    const event: ToolRegistryEvent = {
      type,
      timestamp: new Date().toISOString(),
      ...data,
    };
    for (const handler of this.eventHandlers) {
      try {
        handler(event);
      } catch (err) {
        log.error(`Event handler error: ${(err as Error).message}`);
      }
    }
  }

  // ── Auto-Discovery ──────────────────────────────────────────────────────────

  /**
   * Run auto-discovery of tools from configured paths.
   */
  async discoverTools(paths?: string[]): Promise<void> {
    if (this.discovered && !paths) {
      log.debug('Tools already discovered. Call forceDiscover() to re-run.');
      return;
    }

    const searchPaths = paths ?? this.config.discoveryPaths;
    const discovery = new AutoDiscovery();
    let totalDiscovered = 0;
    let totalErrors = 0;

    for (const searchPath of searchPaths) {
      try {
        const results = await discovery.scanDirectory(searchPath);
        for (const tool of results) {
          try {
            this.register(tool);
            totalDiscovered++;
          } catch (err) {
            log.warn(`Failed to register discovered tool "${tool.name}": ${(err as Error).message}`);
            totalErrors++;
          }
        }
      } catch (err) {
        log.debug(`Discovery path "${searchPath}" not accessible: ${(err as Error).message}`);
      }
    }

    this.discovered = true;
    log.info(`Discovery complete: ${totalDiscovered} tools registered, ${totalErrors} errors`);

    this.emitEvent('discovery_complete', {
      data: { totalDiscovered, totalErrors, paths: searchPaths },
    });
  }

  /**
   * Force re-discovery even if already discovered.
   */
  async forceDiscover(paths?: string[]): Promise<void> {
    this.discovered = false;
    await this.discoverTools(paths);
  }

  // ── Manual Registration ─────────────────────────────────────────────────────

  /**
   * Register a single tool.
   */
  register(tool: ToolDefinition): void {
    if (this.tools.has(tool.name)) {
      if (this.config.allowOverrides) {
        log.warn(`Overriding existing tool: "${tool.name}"`);
      } else {
        throw new Error(`Tool already registered: "${tool.name}". Set allowOverrides to true to override.`);
      }
    }

    this.validateTool(tool);
    this.tools.set(tool.name, tool);
    this.metrics.set(tool.name, this.createInitialMetrics(tool.name));

    log.debug(`Registered tool: "${tool.name}"`);
    this.emitEvent('tool_registered', { toolName: tool.name, data: { toolset: tool.toolset } });
  }

  /**
   * Register a tool group.
   */
  registerGroup(group: ToolGroup): void {
    if (this.groups.has(group.name)) {
      throw new Error(`Tool group already registered: "${group.name}"`);
    }

    // Validate all tools in the group exist
    for (const toolName of group.tools) {
      if (!this.tools.has(toolName)) {
        log.warn(`Group "${group.name}" references unknown tool: "${toolName}"`);
      }
    }

    this.groups.set(group.name, group);
    log.debug(`Registered tool group: "${group.name}" (${group.tools.length} tools)`);

    this.emitEvent('group_registered', { groupName: group.name, data: { toolCount: group.tools.length } });
  }

  /**
   * Register multiple tools at once.
   */
  registerMany(tools: ToolDefinition[]): void {
    for (const tool of tools) {
      this.register(tool);
    }
  }

  /**
   * Unregister a tool.
   */
  unregister(name: string): boolean {
    const removed = this.tools.delete(name);
    this.metrics.delete(name);
    if (removed) {
      log.debug(`Unregistered tool: "${name}"`);
      this.emitEvent('tool_unregistered', { toolName: name });
    }
    return removed;
  }

  // ── Lookup ──────────────────────────────────────────────────────────────────

  /**
   * Get a tool by name.
   */
  getTool(name: string): ToolDefinition | undefined {
    return this.tools.get(name);
  }

  /**
   * List all registered tools, optionally filtered by platform.
   */
  listTools(platform?: string): ToolDefinition[] {
    const all = Array.from(this.tools.values());
    return platform ? this.filterByPlatform(all, platform) : all;
  }

  /**
   * Search tools by name or description.
   */
  searchTools(query: string): ToolDefinition[] {
    const lower = query.toLowerCase();
    return Array.from(this.tools.values()).filter(
      (tool) =>
        tool.name.toLowerCase().includes(lower) ||
        tool.description.toLowerCase().includes(lower),
    );
  }

  /**
   * Get a tool group by name.
   */
  getGroup(name: string): ToolGroup | undefined {
    return this.groups.get(name);
  }

  /**
   * List all registered groups.
   */
  listGroups(): ToolGroup[] {
    return Array.from(this.groups.values());
  }

  /**
   * Get the total number of registered tools.
   */
  getToolCount(): number {
    return this.tools.size;
  }

  // ── Group Management ────────────────────────────────────────────────────────

  /**
   * Enable a tool group.
   */
  enableGroup(name: string): boolean {
    const group = this.groups.get(name);
    if (!group) return false;
    group.enabled = true;
    this.emitEvent('group_enabled', { groupName: name });
    return true;
  }

  /**
   * Disable a tool group.
   */
  disableGroup(name: string): boolean {
    const group = this.groups.get(name);
    if (!group) return false;
    group.enabled = false;
    this.emitEvent('group_disabled', { groupName: name });
    return true;
  }

  // ── Execution ───────────────────────────────────────────────────────────────

  /**
   * Call a tool by name with arguments and optional execution context.
   */
  async callTool(
    name: string,
    args: Record<string, unknown>,
    context?: ToolExecutionContext,
  ): Promise<ToolCallResult> {
    const startTime = Date.now();

    // Check tool exists
    const tool = this.tools.get(name);
    if (!tool) {
      return this.createErrorResult(name, startTime, `Tool not found: "${name}"`);
    }

    // Platform gating
    if (context?.platform && !this.isToolAvailable(name, context.platform)) {
      return this.createErrorResult(
        name,
        startTime,
        `Tool "${name}" is not available on platform "${context.platform}"`,
      );
    }

    // Check function gating
    if (tool.checkFn) {
      try {
        const available = await tool.checkFn();
        if (!available) {
          return this.createErrorResult(
            name,
            startTime,
            `Tool "${name}" is not currently available (checkFn returned false)`,
          );
        }
      } catch (err) {
        return this.createErrorResult(
          name,
          startTime,
          `Tool "${name}" checkFn failed: ${(err as Error).message}`,
        );
      }
    }

    // Parallel execution safety
    if (!tool.isReadOnly) {
      this.activeWrites++;
    } else {
      this.activeReads++;
    }

    // Apply timeout
    const timeoutMs = context?.timeoutMs ?? tool.timeoutMs ?? DEFAULT_TOOL_EXECUTION_POLICY.defaultTimeoutMs;

    this.emitEvent('tool_called', { toolName: name });

    try {
      const result = await this.executeWithTimeout(tool, args, timeoutMs);

      const durationMs = Date.now() - startTime;
      this.updateMetrics(name, true, durationMs, null);

      this.emitEvent('tool_succeeded', { toolName: name, durationMs });

      return {
        success: true,
        data: result,
        durationMs,
        toolName: name,
      };
    } catch (err) {
      const durationMs = Date.now() - startTime;
      const errorMessage = err instanceof Error ? err.message : 'Unknown tool error';
      this.updateMetrics(name, false, durationMs, errorMessage);

      this.emitEvent('tool_failed', { toolName: name, durationMs, error: errorMessage });

      return {
        success: false,
        error: errorMessage,
        durationMs,
        toolName: name,
      };
    } finally {
      if (!tool.isReadOnly) {
        this.activeWrites--;
      } else {
        this.activeReads--;
      }
    }
  }

  // ── Gating ──────────────────────────────────────────────────────────────────

  /**
   * Check if a tool is available on a given platform.
   */
  isToolAvailable(name: string, platform?: string): boolean {
    const tool = this.tools.get(name);
    if (!tool) return false;

    // If no platform specified or no platform restrictions, it's available
    if (!platform || !tool.platforms || tool.platforms.length === 0) return true;

    // Check platform match
    return tool.platforms.includes(platform) || tool.platforms.includes('all');
  }

  /**
   * Check if a tool group is available on a given platform.
   */
  isToolGroupAvailable(groupName: string, platform?: string): boolean {
    const group = this.groups.get(groupName);
    if (!group || !group.enabled) return false;

    // Check platform overrides
    if (platform && group.platformOverrides) {
      const override = group.platformOverrides[platform];
      if (override !== undefined) return override;
    }

    // Check individual tool availability
    if (platform) {
      return group.tools.some((toolName) => this.isToolAvailable(toolName, platform));
    }

    return true;
  }

  // ── Metrics ─────────────────────────────────────────────────────────────────

  /**
   * Get metrics for a specific tool.
   */
  getToolMetrics(name: string): ToolMetrics | undefined {
    return this.metrics.get(name);
  }

  /**
   * Get metrics for all tools.
   */
  getAllMetrics(): ToolMetrics[] {
    return Array.from(this.metrics.values());
  }

  /**
   * Get the most frequently called tools.
   */
  getTopTools(limit = 10): ToolMetrics[] {
    return Array.from(this.metrics.values())
      .sort((a, b) => b.callCount - a.callCount)
      .slice(0, limit);
  }

  // ── LLM Schema ──────────────────────────────────────────────────────────────

  /**
   * Get tool schemas formatted for LLM consumption.
   * Returns an array of {name, description, parameters} objects.
   */
  getToolSchemas(platform?: string): Array<{ name: string; description: string; parameters: Record<string, unknown> }> {
    const tools = platform ? this.filterByPlatform(Array.from(this.tools.values()), platform) : Array.from(this.tools.values());

    return tools.map((tool) => ({
      name: tool.name,
      description: tool.description,
      parameters: this.formatParametersForLLM(tool.parameters),
    }));
  }

  /**
   * Get tool schemas organized by group.
   */
  getGroupedToolSchemas(platform?: string): Record<string, Array<{ name: string; description: string; parameters: Record<string, unknown> }>> {
    const result: Record<string, Array<{ name: string; description: string; parameters: Record<string, unknown> }>> = {};

    for (const [groupName, group] of this.groups) {
      if (!group.enabled) continue;
      if (platform && !this.isToolGroupAvailable(groupName, platform)) continue;

      const schemas: Array<{ name: string; description: string; parameters: Record<string, unknown> }> = [];

      for (const toolName of group.tools) {
        const tool = this.tools.get(toolName);
        if (tool && (!platform || this.isToolAvailable(toolName, platform))) {
          schemas.push({
            name: tool.name,
            description: tool.description,
            parameters: this.formatParametersForLLM(tool.parameters),
          });
        }
      }

      if (schemas.length > 0) {
        result[groupName] = schemas;
      }
    }

    return result;
  }

  // ── Private ─────────────────────────────────────────────────────────────────

  /**
   * Validate a tool definition before registration.
   */
  private validateTool(tool: ToolDefinition): void {
    if (!tool.name || typeof tool.name !== 'string') {
      throw new Error('Tool must have a valid name (string)');
    }
    if (!tool.description || typeof tool.description !== 'string') {
      throw new Error(`Tool "${tool.name}" must have a valid description (string)`);
    }
    if (typeof tool.handler !== 'function') {
      throw new Error(`Tool "${tool.name}" must have a handler function`);
    }
    if (tool.name.includes(' ')) {
      throw new Error(`Tool name "${tool.name}" must not contain spaces`);
    }
  }

  /**
   * Filter tools by platform.
   */
  private filterByPlatform(tools: ToolDefinition[], platform: string): ToolDefinition[] {
    if (!this.config.platformGating) return tools;

    return tools.filter((tool) => {
      if (!tool.platforms || tool.platforms.length === 0) return true;
      return tool.platforms.includes(platform) || tool.platforms.includes('all');
    });
  }

  /**
   * Execute a tool handler with timeout.
   */
  private async executeWithTimeout(
    tool: ToolDefinition,
    args: Record<string, unknown>,
    timeoutMs: number,
  ): Promise<unknown> {
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        reject(new Error(`Tool "${tool.name}" timed out after ${timeoutMs}ms`));
      }, timeoutMs);

      Promise.resolve(tool.handler(args))
        .then((result) => {
          clearTimeout(timer);
          resolve(result);
        })
        .catch((err) => {
          clearTimeout(timer);
          reject(err);
        });
    });
  }

  /**
   * Format tool parameters for LLM consumption.
   */
  private formatParametersForLLM(
    params: Record<string, ToolDefinition['parameters'][string]>,
  ): Record<string, unknown> {
    const result: Record<string, unknown> = {};
    for (const [key, value] of Object.entries(params)) {
      result[key] = {
        type: value.type,
        description: value.description,
        ...(value.enum ? { enum: value.enum } : {}),
        ...(value.default !== undefined ? { default: value.default } : {}),
        ...(value.required ? { required: true } : {}),
      };
    }
    return result;
  }

  /**
   * Create an error result.
   */
  private createErrorResult(name: string, startTime: number, error: string): ToolCallResult {
    const durationMs = Date.now() - startTime;
    this.updateMetrics(name, false, durationMs, error);
    return { success: false, error, durationMs, toolName: name };
  }

  /**
   * Create initial metrics for a tool.
   */
  private createInitialMetrics(name: string): ToolMetrics {
    return {
      name,
      callCount: 0,
      successCount: 0,
      failureCount: 0,
      avgDurationMs: 0,
      maxDurationMs: 0,
      minDurationMs: 0,
      lastCalledAt: null,
      lastError: null,
    };
  }

  /**
   * Update metrics after a tool call.
   */
  private updateMetrics(
    name: string,
    success: boolean,
    durationMs: number,
    error: string | null,
  ): void {
    const metric = this.metrics.get(name);
    if (!metric) return;

    metric.callCount++;
    if (success) {
      metric.successCount++;
    } else {
      metric.failureCount++;
    }

    // Running average
    metric.avgDurationMs =
      (metric.avgDurationMs * (metric.callCount - 1) + durationMs) / metric.callCount;

    if (durationMs > metric.maxDurationMs) metric.maxDurationMs = durationMs;
    if (metric.minDurationMs === 0 || durationMs < metric.minDurationMs) {
      metric.minDurationMs = durationMs;
    }

    metric.lastCalledAt = new Date().toISOString();
    if (error) metric.lastError = error;
  }
}
