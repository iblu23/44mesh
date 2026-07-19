/**
 * ALIEN Plugin System — PluginManager
 *
 * Central orchestrator that discovers, loads, manages, and tears down
 * plugins. Follows a singleton pattern and provides the runtime API
 * that the agent infrastructure uses to integrate plugin hooks and tools.
 *
 * @module core/PluginManager
 */

import {
  DEFAULT_PLUGIN_CONFIG,
  DEFAULT_PRIORITY,
  type PluginManifest,
  type PluginContext,
  type PluginHookType,
  type PluginDiscoverySource,
  type PluginConfig,
  type ToolSchema,
  type HookEvent,
  type PriorityHandler,
  type LoadedPlugin,
  type PluginHookHandler,
  type PluginLogger,
} from '../contracts/interfaces';
import { discoverFromSource } from '../discovery/sources';
import { HookEngine } from '../hooks/hookEngine';

// ─── Logger ────────────────────────────────────────────────────────────────────

const log = {
  info: (msg: string, ...args: any[]) => console.log(`[plugin:manager] ${msg}`, ...args),
  warn: (msg: string, ...args: any[]) => console.warn(`[plugin:manager] ${msg}`, ...args),
  error: (msg: string, ...args: any[]) => console.error(`[plugin:manager] ${msg}`, ...args),
  debug: (msg: string, ...args: any[]) => {
    if (process.env.DEBUG?.includes('plugin:manager')) {
      console.debug(`[plugin:manager] ${msg}`, ...args);
    }
  },
};

// ─── PluginContext Implementation ──────────────────────────────────────────────

/**
 * Internal implementation of PluginContext provided to each plugin.
 */
class PluginContextImpl implements PluginContext {
  public pluginId: string;
  private _config: Record<string, any> = {};
  private _manager: PluginManager;

  constructor(pluginId: string, manager: PluginManager) {
    this.pluginId = pluginId;
    this._manager = manager;
  }

  registerTool(schema: ToolSchema, handler: Function): void {
    this._manager.registerToolFromPlugin(this.pluginId, schema, handler);
  }

  registerHook(type: PluginHookType, handler: PluginHookHandler): void {
    const manifest = this._manager.getPlugin(this.pluginId)?.manifest;
    const priority = manifest?.priority ?? DEFAULT_PRIORITY;
    this._manager.registerHookFromPlugin(this.pluginId, type, handler, priority);
  }

  registerCliCommand(name: string, handler: Function, description?: string): void {
    this._manager.registerCliCommandFromPlugin(this.pluginId, name, handler, description);
  }

  getConfig(key: string): any {
    return this._config[key];
  }

  setConfig(key: string, value: any): void {
    this._config[key] = value;
  }

  getLogger(): PluginLogger {
    const pluginId = this.pluginId;
    return {
      info: (msg: string, data?: any) => log.info(`[${pluginId}] ${msg}`, data),
      warn: (msg: string, data?: any) => log.warn(`[${pluginId}] ${msg}`, data),
      error: (msg: string, data?: any) => log.error(`[${pluginId}] ${msg}`, data),
      debug: (msg: string, data?: any) => log.debug(`[${pluginId}] ${msg}`, data),
    };
  }
}

// ─── PluginManager ─────────────────────────────────────────────────────────────

export class PluginManager {
  private static instance: PluginManager;

  private plugins: Map<string, LoadedPlugin> = new Map();
  private hooks: Map<PluginHookType, PriorityHandler[]> = new Map();
  private tools: Map<string, { pluginId: string; schema: ToolSchema; handler: Function }> = new Map();
  private cliCommands: Map<string, { pluginId: string; handler: Function; description: string }> = new Map();
  private manifests: Map<string, PluginManifest> = new Map();
  private discovered = false;
  private config: PluginConfig;

  private constructor(config?: Partial<PluginConfig>) {
    this.config = { ...DEFAULT_PLUGIN_CONFIG, ...config };
  }

  // ─── Singleton ─────────────────────────────────────────────────────────────

  /**
   * Get or create the singleton PluginManager instance.
   */
  static getInstance(config?: Partial<PluginConfig>): PluginManager {
    if (!PluginManager.instance) {
      PluginManager.instance = new PluginManager(config);
    } else if (config) {
      // Merge config on subsequent calls
      PluginManager.instance.config = {
        ...PluginManager.instance.config,
        ...config,
      };
    }
    return PluginManager.instance;
  }

  /**
   * Reset the singleton (useful for testing).
   */
  static resetInstance(): void {
    PluginManager.instance = undefined as unknown as PluginManager;
  }

  // ─── Discovery ─────────────────────────────────────────────────────────────

  /**
   * Scan all configured sources for plugin manifests.
   * Returns discovered manifests without loading them.
   */
  async discoverPlugins(): Promise<PluginManifest[]> {
    const allManifests: PluginManifest[] = [];

    for (const source of this.config.sources) {
      try {
        const manifests = await discoverFromSource(source);
        for (const m of manifests) {
          if (!this.manifests.has(m.id)) {
            this.manifests.set(m.id, m);
            allManifests.push(m);
            log.info(`Discovered plugin: ${m.id}@${m.version} (${m.name})`);
          }
        }
      } catch (err: any) {
        log.warn(`Discovery error on source ${source.type}:${source.path}: ${err.message}`);
      }
    }

    this.discovered = true;
    return allManifests;
  }

  /**
   * Idempotent discovery — only scans once.
   */
  async discoverPluginsOnce(): Promise<PluginManifest[]> {
    if (this.discovered) {
      return Array.from(this.manifests.values());
    }
    return this.discoverPlugins();
  }

  // ─── Loading ───────────────────────────────────────────────────────────────

  /**
   * Load a single plugin by ID.
   *
   * Steps:
   *  1. Look up the manifest
   *  2. Check dependencies (requires)
   *  3. Import the entry point module
   *  4. Create a PluginContext
   *  5. Call the plugin's `register(ctx)` function
   *  6. Fire the onPluginLoad hook
   *
   * @throws If the plugin is not found, cannot be imported, or registration fails
   */
  async loadPlugin(id: string): Promise<LoadedPlugin> {
    // Already loaded?
    const existing = this.plugins.get(id);
    if (existing) {
      log.debug(`Plugin already loaded: ${id}`);
      return existing;
    }

    // Ensure discovery has run
    if (!this.discovered) {
      await this.discoverPluginsOnce();
    }

    const manifest = this.manifests.get(id);
    if (!manifest) {
      throw new Error(`Plugin not found: ${id}. Run discoverPlugins() first.`);
    }

    // Check max plugins limit
    if (this.config.maxPlugins > 0 && this.plugins.size >= this.config.maxPlugins) {
      throw new Error(
        `Max plugins (${this.config.maxPlugins}) reached. Cannot load: ${id}`,
      );
    }

    // Check dependencies
    if (manifest.requires && manifest.requires.length > 0) {
      for (const depId of manifest.requires) {
        if (!this.plugins.has(depId)) {
          log.info(`Auto-loading dependency: ${depId} (required by ${id})`);
          await this.loadPlugin(depId);
        }
      }
    }

    log.info(`Loading plugin: ${id}@${manifest.version}`);

    // Import entry point
    let mod: any;
    try {
      mod = await import(/* @vite-ignore */ manifest.entryPoint);
    } catch (err: any) {
      log.error(`Failed to import plugin ${id} from ${manifest.entryPoint}: ${err.message}`);
      throw new Error(`Failed to import plugin ${id}: ${err.message}`);
    }

    if (typeof mod.register !== 'function') {
      throw new Error(
        `Plugin ${id} entry point must export a \`register(ctx)\` function`,
      );
    }

    // Create context & register
    const ctx = new PluginContextImpl(id, this);
    const loadedPlugin: LoadedPlugin = {
      id,
      manifest,
      instance: { register: mod.register },
      context: ctx,
      status: 'loaded',
      loadedAt: new Date(),
    };

    try {
      await Promise.resolve(mod.register(ctx));
      loadedPlugin.status = 'active';

      this.plugins.set(id, loadedPlugin);
      log.info(`Plugin loaded successfully: ${id}@${manifest.version}`);
    } catch (err: any) {
      loadedPlugin.status = 'error';
      loadedPlugin.error = err;
      this.plugins.set(id, loadedPlugin);
      log.error(`Plugin ${id} registration failed: ${err.message}`);
      throw new Error(`Plugin ${id} registration failed: ${err.message}`);
    }

    // Fire onPluginLoad hook (best-effort, does not block)
    try {
      const hookEvent = HookEngine.createEvent('onPluginLoad', {
        pluginId: id,
        manifest,
      });
      const onLoadHandlers = this.getHooks('onPluginLoad');
      if (onLoadHandlers.length > 0) {
        await HookEngine.execute(onLoadHandlers, hookEvent);
      }
    } catch {
      // Silently ignore hook errors during load
    }

    return loadedPlugin;
  }

  /**
   * Unload a plugin. Calls its onPluginUnload hook, removes all
   * registered hooks, tools, and CLI commands.
   */
  async unloadPlugin(id: string): Promise<void> {
    const plugin = this.plugins.get(id);
    if (!plugin) {
      log.warn(`Cannot unload — plugin not loaded: ${id}`);
      return;
    }

    log.info(`Unloading plugin: ${id}`);

    // Fire onPluginUnload hook
    try {
      const hookEvent = HookEngine.createEvent('onPluginUnload', {
        pluginId: id,
        manifest: plugin.manifest,
      });
      const onUnloadHandlers = this.getHooks('onPluginUnload');
      if (onUnloadHandlers.length > 0) {
        await HookEngine.execute(onUnloadHandlers, hookEvent);
      }
    } catch {
      // Best-effort
    }

    // Remove all hooks registered by this plugin
    for (const [, handlers] of this.hooks) {
      const remaining = HookEngine.removePluginHandlers(handlers, id);
      if (remaining.length !== handlers.length) {
        handlers.length = 0;
        handlers.push(...remaining);
      }
    }

    // Remove all tools registered by this plugin
    for (const [toolName, entry] of this.tools) {
      if (entry.pluginId === id) {
        this.tools.delete(toolName);
      }
    }

    // Remove CLI commands
    for (const [cmdName, entry] of this.cliCommands) {
      if (entry.pluginId === id) {
        this.cliCommands.delete(cmdName);
      }
    }

    this.plugins.delete(id);
    log.info(`Plugin unloaded: ${id}`);
  }

  /**
   * Reload all currently loaded plugins (unload + load).
   */
  async reloadAll(): Promise<void> {
    const ids = Array.from(this.plugins.keys());
    log.info(`Reloading all ${ids.length} plugins...`);

    for (const id of ids) {
      await this.unloadPlugin(id);
    }

    for (const id of ids) {
      await this.loadPlugin(id);
    }

    log.info('All plugins reloaded');
  }

  // ─── Accessors ─────────────────────────────────────────────────────────────

  getPlugin(id: string): LoadedPlugin | undefined {
    return this.plugins.get(id);
  }

  listPlugins(): LoadedPlugin[] {
    return Array.from(this.plugins.values());
  }

  listManifests(): PluginManifest[] {
    return Array.from(this.manifests.values());
  }

  getHooks(type: PluginHookType): PriorityHandler[] {
    return this.hooks.get(type) ?? [];
  }

  getTools(): Array<{ name: string; pluginId: string; schema: ToolSchema }> {
    return Array.from(this.tools.entries()).map(([name, entry]) => ({
      name,
      pluginId: entry.pluginId,
      schema: entry.schema,
    }));
  }

  getCliCommands(): Array<{ name: string; pluginId: string; description: string }> {
    return Array.from(this.cliCommands.entries()).map(([name, entry]) => ({
      name,
      pluginId: entry.pluginId,
      description: entry.description,
    }));
  }

  // ─── Hook Execution ────────────────────────────────────────────────────────

  /**
   * Execute all handlers registered for a given hook type.
   * Handlers run in priority order. Supports abort and modification.
   */
  async executeHook(type: PluginHookType, event: HookEvent): Promise<HookEvent> {
    const handlers = this.getHooks(type);

    if (handlers.length === 0) {
      return event;
    }

    return HookEngine.execute(handlers, event);
  }

  /**
   * Convenience: create and execute a hook in one call.
   */
  async runHook(
    type: PluginHookType,
    payload: Record<string, any>,
    correlationId?: string,
  ): Promise<HookEvent> {
    const event = HookEngine.createEvent(type, payload, correlationId);
    return this.executeHook(type, event);
  }

  // ─── Internal Registration Methods ─────────────────────────────────────────

  /**
   * Register a tool from a plugin (called via PluginContext).
   */
  registerToolFromPlugin(
    pluginId: string,
    schema: ToolSchema,
    handler: Function,
  ): void {
    const existing = this.tools.get(schema.name);
    if (existing) {
      log.warn(
        `Tool "${schema.name}" already registered by ${existing.pluginId}. ` +
          `Plugin ${pluginId} is overriding it.`,
      );
    }

    this.tools.set(schema.name, { pluginId, schema, handler });
    log.debug(`[${pluginId}] Registered tool: ${schema.name}`);
  }

  /**
   * Register a hook from a plugin (called via PluginContext).
   */
  registerHookFromPlugin(
    pluginId: string,
    type: PluginHookType,
    handler: PluginHookHandler,
    priority: number = DEFAULT_PRIORITY,
  ): void {
    if (!this.hooks.has(type)) {
      this.hooks.set(type, []);
    }

    const handlers = this.hooks.get(type)!;
    HookEngine.insertHandler(handlers, { pluginId, priority, handler });
    log.debug(`[${pluginId}] Registered hook: ${type} (priority ${priority})`);
  }

  /**
   * Register a CLI command from a plugin.
   */
  registerCliCommandFromPlugin(
    pluginId: string,
    name: string,
    handler: Function,
    description?: string,
  ): void {
    this.cliCommands.set(name, {
      pluginId,
      handler,
      description: description ?? `CLI command from ${pluginId}`,
    });
    log.debug(`[${pluginId}] Registered CLI command: ${name}`);
  }

  // ─── Discovery Sources ─────────────────────────────────────────────────────

  /**
   * Add a custom discovery source at runtime.
   */
  addSource(source: PluginDiscoverySource): void {
    this.config.sources.push(source);
    log.info(`Added discovery source: ${source.type}:${source.path}`);
  }

  /**
   * Get the current plugin system configuration.
   */
  getConfig(): PluginConfig {
    return { ...this.config };
  }

  /**
   * Update the plugin system configuration at runtime.
   */
  updateConfig(patch: Partial<PluginConfig>): void {
    this.config = { ...this.config, ...patch };
    log.info('Plugin config updated');
  }

  /**
   * Get the number of currently loaded plugins.
   */
  get loadedCount(): number {
    return this.plugins.size;
  }

  /**
   * Get the total registered hook count across all types.
   */
  get totalHookCount(): number {
    let count = 0;
    for (const handlers of this.hooks.values()) {
      count += handlers.length;
    }
    return count;
  }

  /**
   * Get the total registered tool count.
   */
  get totalToolCount(): number {
    return this.tools.size;
  }
}
