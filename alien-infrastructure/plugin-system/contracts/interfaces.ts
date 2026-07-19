/**
 * ALIEN Plugin System — Contracts & Interfaces
 *
 * Core types for the Hermes-inspired plugin architecture.
 * Plugins hook into agent lifecycle: tool calls, LLM calls,
 * sessions, memory, context building, and agent lifecycle events.
 *
 * @module contracts/interfaces
 */

// ─── Manifest ──────────────────────────────────────────────────────────────────

/**
 * Plugin manifest — declares metadata, entry point, capabilities.
 * Discovered from package.json, plugin.yaml, or plugin.json files.
 */
export interface PluginManifest {
  /** Globally unique plugin identifier (e.g. "alien-plugin-weather") */
  id: string;
  /** Human-readable name */
  name: string;
  /** Semantic version string */
  version: string;
  /** One-line description of what the plugin does */
  description: string;
  /** Original author/org */
  author?: string;
  /** SPDX license identifier (e.g. "MIT", "Apache-2.0") */
  license?: string;
  /** Path to the module that exports `register(ctx)` */
  entryPoint: string;
  /** Hook types this plugin declares interest in */
  hooks?: PluginHookType[];
  /** Tool names this plugin exposes */
  tools?: string[];
  /** IDs of plugins this plugin depends on */
  requires?: string[];
  /** Load priority — lower numbers load first (default 100) */
  priority?: number;
}

// ─── Hook Types ────────────────────────────────────────────────────────────────

/**
 * All supported plugin hook points in the agent lifecycle.
 *
 * Hooks let plugins observe and optionally modify behaviour at
 * every stage of agent execution.
 */
export type PluginHookType =
  | 'preToolCall'
  | 'postToolCall'
  | 'preLlmCall'
  | 'postLlmCall'
  | 'onSessionStart'
  | 'onSessionEnd'
  | 'onPluginLoad'
  | 'onPluginUnload'
  | 'onContextBuild'
  | 'onMemoryRead'
  | 'onMemoryWrite'
  | 'onAgentStart'
  | 'onAgentComplete';

// ─── Context & Events ──────────────────────────────────────────────────────────

/**
 * PluginContext — the sandboxed API given to every plugin at registration.
 *
 * Through this object a plugin can:
 *  - Register tools with schemas
 *  - Subscribe to lifecycle hooks
 *  - Expose CLI commands
 *  - Read/write its own config namespace
 *  - Log with a prefixed logger
 */
export interface PluginContext {
  /** The ID of the plugin this context belongs to */
  pluginId: string;

  /**
   * Register a tool that the agent can invoke.
   * @param schema  Tool definition including JSON Schema parameters
   * @param handler  Async function that executes the tool
   */
  registerTool(schema: ToolSchema, handler: Function): void;

  /**
   * Subscribe to a lifecycle hook.
   * @param type     The hook point to attach to
   * @param handler  Async handler receiving the HookEvent
   */
  registerHook(type: PluginHookType, handler: PluginHookHandler): void;

  /**
   * Register a CLI command exposed by this plugin.
   * @param name        Command name (e.g. "plugin:weather")
   * @param handler     Async function receiving parsed args
   * @param description Optional help text
   */
  registerCliCommand(name: string, handler: Function, description?: string): void;

  /** Read a value from this plugin's config namespace */
  getConfig(key: string): any;

  /** Write a value to this plugin's config namespace */
  setConfig(key: string, value: any): void;

  /** Get a prefixed logger instance */
  getLogger(): PluginLogger;
}

/**
 * Hook handler signature.
 * Receives the current HookEvent and may return a modified copy.
 * Returning `void` means the event passes through unchanged.
 * Setting `event.abort = true` short-circuits remaining handlers.
 */
export interface PluginHookHandler {
  (event: HookEvent): Promise<HookEvent | void>;
}

/**
 * HookEvent — the payload carried through a hook execution chain.
 *
 * @property type          - Which hook point is being executed
 * @property timestamp     - ISO-8601 timestamp of when the event was created
 * @property correlationId - Traceable ID linking the full request chain
 * @property payload       - Arbitrary data for this hook point
 * @property abort         - Set to `true` in a handler to skip remaining handlers
 * @property modified      - Mutated payload that downstream handlers will receive
 */
export interface HookEvent {
  type: PluginHookType;
  timestamp: string;
  correlationId: string;
  payload: Record<string, any>;
  abort?: boolean;
  modified?: Record<string, any>;
}

// ─── Tools ─────────────────────────────────────────────────────────────────────

/**
 * Schema describing a tool a plugin exposes.
 *
 * @property name         - Tool name (snake_case, unique)
 * @property description  - LLM-facing description of what the tool does
 * @property parameters   - JSON Schema object describing expected arguments
 * @property handler      - Optional handler (can also be passed at registration)
 * @property checkFn      - Optional predicate; tool hidden if returns false
 * @property requiresEnv  - Environment variables the tool needs at runtime
 */
export interface ToolSchema {
  name: string;
  description: string;
  parameters: Record<string, any>;
  handler?: Function;
  checkFn?: () => boolean;
  requiresEnv?: string[];
}

// ─── Logging ───────────────────────────────────────────────────────────────────

/** Prefixed logger given to each plugin via PluginContext */
export interface PluginLogger {
  info(msg: string, data?: any): void;
  warn(msg: string, data?: any): void;
  error(msg: string, data?: any): void;
  debug(msg: string, data?: any): void;
}

// ─── Discovery ─────────────────────────────────────────────────────────────────

/**
 * Where to look for plugins.
 *
 * - `user`   — `~/.config/opencode/plugins/`
 * - `project` — `.opencode/plugins/`
 * - `pip`     — Python entry-point discovery
 * - `npm`     — Node package resolution
 */
export interface PluginDiscoverySource {
  type: 'user' | 'project' | 'pip' | 'npm';
  path: string;
  enabled: boolean;
}

/**
 * Global plugin system configuration.
 */
export interface PluginConfig {
  /** Ordered list of sources to scan */
  sources: PluginDiscoverySource[];
  /** If true, runs discovery automatically on first access */
  autoDiscover: boolean;
  /** Hard limit on concurrently loaded plugins (0 = unlimited) */
  maxPlugins: number;
  /** If true, plugins may modify core behaviour; use with caution */
  allowModifyCore: boolean;
  /** Minimum log level for plugin-generated messages */
  logLevel: 'debug' | 'info' | 'warn' | 'error';
}

// ─── Internal Runtime Types ────────────────────────────────────────────────────

/**
 * Internal wrapper pairing a hook handler with its priority.
 */
export interface PriorityHandler {
  pluginId: string;
  priority: number;
  handler: PluginHookHandler;
}

/**
 * Internal representation of a fully loaded and registered plugin.
 */
export interface LoadedPlugin {
  id: string;
  manifest: PluginManifest;
  instance: { register: (ctx: PluginContext) => void | Promise<void> };
  context: PluginContext;
  status: 'loaded' | 'active' | 'error' | 'disabled';
  error?: Error;
  loadedAt: Date;
}

// ─── Defaults ──────────────────────────────────────────────────────────────────

export const DEFAULT_PLUGIN_CONFIG: PluginConfig = {
  sources: [
    { type: 'user', path: '~/.config/opencode/plugins/', enabled: true },
    { type: 'project', path: '.opencode/plugins/', enabled: true },
    { type: 'npm', path: '', enabled: false },
    { type: 'pip', path: '', enabled: false },
  ],
  autoDiscover: true,
  maxPlugins: 50,
  allowModifyCore: false,
  logLevel: 'info',
};

export const DEFAULT_PRIORITY = 100;
