// ---------------------------------------------------------------------------
// Subagent Delegation — Type Contracts
// ---------------------------------------------------------------------------
// Defines the interfaces for spawning isolated subagents with RPC tool
// access, skill injection, and credential inheritance from parent agents.
// ---------------------------------------------------------------------------

// ---------------------------------------------------------------------------
// Delegation Task Types
// ---------------------------------------------------------------------------

export interface DelegateTaskInput {
  /** The prompt/instructions for the subagent */
  prompt: string;

  /** Named skills to inject into the subagent's context (SKILL.md files) */
  skills?: string[];

  /** Maximum iterations/turns the subagent may take */
  maxIterations?: number;

  /** Model override for this subagent */
  model?: string;

  /** Provider override for this subagent */
  provider?: string;

  /** Specific credential pool ID to use */
  credentialPoolId?: string;

  /** Whether to inherit credentials from the parent agent (default: true) */
  inheritCredentials?: boolean;

  /** Timeout in milliseconds for the subagent */
  timeoutMs?: number;

  /** Context files to load into the subagent's workspace */
  contextFiles?: string[];

  /** Optional explicit task ID (auto-generated if omitted) */
  taskId?: string;

  /** RPC tools to make available to the subagent */
  rpcTools?: string[];

  /** Temperature override for the subagent */
  temperature?: number;

  /** Maximum tokens for the subagent response */
  maxTokens?: number;

  /** Reasoning effort level (Anthropic extended thinking) */
  reasoningEffort?: 'low' | 'medium' | 'high';
}

export interface DelegateTaskOutput {
  /** Unique task identifier */
  taskId: string;

  /** Final response from the subagent */
  finalResponse: string;

  /** Full message history from the subagent conversation */
  messages: Array<{
    role: string;
    content: string;
    toolCalls?: unknown[];
  }>;

  /** Number of tool calls made by the subagent */
  toolCallCount: number;

  /** Number of API calls made by the subagent */
  apiCallCount: number;

  /** Total execution duration in milliseconds */
  totalDurationMs: number;

  /** Whether the subagent completed successfully */
  success: boolean;

  /** Error message if the subagent failed */
  error?: string;
}

// ---------------------------------------------------------------------------
// RPC Tool Access
// ---------------------------------------------------------------------------

export interface RpcToolCall {
  /** Name of the tool to invoke */
  toolName: string;

  /** Arguments to pass to the tool */
  args: Record<string, unknown>;

  /** Optional task ID for correlation */
  taskId?: string;
}

export interface RpcToolResult {
  /** Whether the tool execution succeeded */
  success: boolean;

  /** Data returned by the tool */
  data: unknown;

  /** Error message if the tool failed */
  error?: string;
}

export interface RpcToolDefinition {
  /** Tool name */
  name: string;

  /** Human-readable description */
  description: string;

  /** JSON Schema for the tool's input parameters */
  inputSchema: Record<string, unknown>;

  /** Whether this tool requires explicit user approval */
  requiresApproval?: boolean;

  /** Maximum execution time in milliseconds */
  timeoutMs?: number;
}

// ---------------------------------------------------------------------------
// Subagent Lifecycle
// ---------------------------------------------------------------------------

export type SubagentStatus =
  | 'pending'
  | 'running'
  | 'completing'
  | 'completed'
  | 'failed'
  | 'timed_out'
  | 'cancelled';

export interface SubagentInstance {
  /** Unique instance identifier */
  instanceId: string;

  /** Task ID this instance is working on */
  taskId: string;

  /** Current status */
  status: SubagentStatus;

  /** ISO timestamp when the subagent was spawned */
  startedAt: string;

  /** ISO timestamp when the subagent completed/failed */
  completedAt?: string;

  /** Parent agent ID */
  parentAgentId: string;

  /** Model assigned to this subagent */
  model: string;

  /** Provider assigned to this subagent */
  provider: string;

  /** Output produced by the subagent */
  output?: DelegateTaskOutput;

  /** Error information if failed */
  error?: string;
}

// ---------------------------------------------------------------------------
// Delegation Orchestrator Configuration
// ---------------------------------------------------------------------------

export interface DelegationConfig {
  /** Maximum number of concurrent subagents */
  maxConcurrent: number;

  /** Default timeout for subagents */
  defaultTimeoutMs: number;

  /** Maximum iterations per subagent */
  defaultMaxIterations: number;

  /** Whether to inherit credentials by default */
  inheritCredentialsByDefault: boolean;

  /** Allowed RPC tools for subagents (empty = all allowed) */
  allowedRpcTools: string[];

  /** Base path for skill files */
  skillsBasePath: string;

  /** Whether to isolate subagent file system access */
  isolateFileSystem: boolean;
}

// ---------------------------------------------------------------------------
// Error Types
// ---------------------------------------------------------------------------

export class DelegationError extends Error {
  constructor(
    message: string,
    public readonly taskId: string,
    public readonly cause?: Error
  ) {
    super(message);
    this.name = 'DelegationError';
  }
}

export class SubagentTimeoutError extends Error {
  constructor(
    message: string,
    public readonly taskId: string,
    public readonly timeoutMs: number
  ) {
    super(message);
    this.name = 'SubagentTimeoutError';
  }
}

export class RpcToolNotFoundError extends Error {
  constructor(
    public readonly toolName: string
  ) {
    super(`RPC tool '${toolName}' not found`);
    this.name = 'RpcToolNotFoundError';
  }
}
