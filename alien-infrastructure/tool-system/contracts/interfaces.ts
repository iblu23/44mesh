// ── Tool System ───────────────────────────────────────────────────────────────
// Core type definitions and interfaces for the ALIEN mesh tool system.
// Provides a registry, auto-discovery, platform gating, and safe parallel execution
// for tools across the entire mesh. Inspired by Hermes Agent's tool architecture.
// ──────────────────────────────────────────────────────────────────────────────

// ── Tool Definition ───────────────────────────────────────────────────────────

export interface ToolParameterProperty {
  type: string;
  description: string;
  enum?: string[];
  default?: unknown;
  required?: boolean;
  items?: ToolParameterProperty; // for array types
  properties?: Record<string, ToolParameterProperty>; // for object types
}

export interface ToolDefinition {
  name: string;
  description: string;
  parameters: Record<string, ToolParameterProperty>;
  handler: Function;
  checkFn?: () => boolean | Promise<boolean>;
  requiresEnv?: string[];
  toolset?: string;
  platforms?: string[];        // which platforms this tool is available on
  timeoutMs?: number;
  isReadOnly?: boolean;        // for parallel execution safety
  version?: string;
  metadata?: Record<string, unknown>;
}

// ── Registry Configuration ───────────────────────────────────────────────────

export interface ToolRegistryConfig {
  autoDiscover: boolean;
  discoveryPaths: string[];
  platformGating: boolean;     // enable different tools on different platforms
  maxTools: number;
  allowOverrides?: boolean;    // allow re-registration with same name
}

// ── Tool Call Result ──────────────────────────────────────────────────────────

export interface ToolCallResult {
  success: boolean;
  data?: unknown;
  error?: string;
  durationMs: number;
  toolName: string;
}

// ── Tool Group ────────────────────────────────────────────────────────────────

export interface ToolGroup {
  name: string;
  description: string;
  tools: string[];
  enabled: boolean;
  platformOverrides?: Record<string, boolean>; // per-platform enable/disable
}

// ── Tool Execution Context ────────────────────────────────────────────────────

export interface ToolExecutionContext {
  userId?: string;
  sessionId?: string;
  correlationId?: string;
  platform?: string;
  workspaceRoot?: string;
  allowedTools?: string[];
  timeoutMs?: number;
  metadata?: Record<string, unknown>;
}

// ── Platform Types ────────────────────────────────────────────────────────────

export type ToolPlatform =
  | 'vscode'
  | 'cursor'
  | 'zed'
  | 'jetbrains'
  | 'windsurf'
  | 'cli'
  | 'web'
  | 'api'
  | 'agent'
  | 'all';

// ── Tool Discovery ────────────────────────────────────────────────────────────

export interface ToolDiscoveryResult {
  filePath: string;
  tools: ToolDefinition[];
  errors: string[];
}

export interface ToolDiscoveryOptions {
  deepScan?: boolean;
  maxDepth?: number;
  includePatterns?: string[];
  excludePatterns?: string[];
}

// ── Tool Execution Policy ─────────────────────────────────────────────────────

export interface ToolExecutionPolicy {
  maxConcurrentReads: number;
  maxConcurrentWrites: number;
  maxQueueSize: number;
  defaultTimeoutMs: number;
  readWriteSeparation: boolean; // don't run reads and writes in parallel
}

// ── Tool Metrics ──────────────────────────────────────────────────────────────

export interface ToolMetrics {
  name: string;
  callCount: number;
  successCount: number;
  failureCount: number;
  avgDurationMs: number;
  maxDurationMs: number;
  minDurationMs: number;
  lastCalledAt: string | null;
  lastError: string | null;
}

// ── Tool Registry Events ──────────────────────────────────────────────────────

export type ToolRegistryEventType =
  | 'tool_registered'
  | 'tool_unregistered'
  | 'tool_called'
  | 'tool_succeeded'
  | 'tool_failed'
  | 'group_registered'
  | 'group_enabled'
  | 'group_disabled'
  | 'discovery_complete'
  | 'error';

export interface ToolRegistryEvent {
  type: ToolRegistryEventType;
  timestamp: string;
  toolName?: string;
  groupName?: string;
  durationMs?: number;
  error?: string;
  data?: unknown;
}

export type ToolRegistryEventHandler = (event: ToolRegistryEvent) => void;

// ── Default Configuration ─────────────────────────────────────────────────────

export const DEFAULT_TOOL_REGISTRY_CONFIG: ToolRegistryConfig = {
  autoDiscover: true,
  discoveryPaths: [
    'tools/',
    'alien-infrastructure/tool-system/',
    'alien-agents/core/*/tools/',
  ],
  platformGating: true,
  maxTools: 1000,
  allowOverrides: false,
};

export const DEFAULT_TOOL_EXECUTION_POLICY: ToolExecutionPolicy = {
  maxConcurrentReads: 10,
  maxConcurrentWrites: 3,
  maxQueueSize: 100,
  defaultTimeoutMs: 30000,
  readWriteSeparation: true,
};
