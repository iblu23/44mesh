// ── ACP (Agent Communication Protocol) Adapter ────────────────────────────────
// Core type definitions and interfaces for IDE integration via ACP.
// Inspired by Hermes Agent's ACP implementation, adapted for the ALIEN mesh.
// ACP enables bidirectional communication between IDEs (VSCode, Cursor, Zed,
// JetBrains, Windsurf) and the ALIEN agent mesh over stdio, TCP, or WebSocket.
// ──────────────────────────────────────────────────────────────────────────────

// ── ACP Configuration ─────────────────────────────────────────────────────────

export interface ACPConfig {
  enabled: boolean;
  transport: 'stdio' | 'tcp' | 'websocket';
  port?: number;            // for tcp/websocket
  host?: string;            // default '127.0.0.1'
  allowedOrigins?: string[];
  maxMessageSize: number;   // bytes, default 10MB
  timeoutMs: number;        // default 30000
  logLevel: 'debug' | 'info' | 'warn' | 'error';
}

// ── JSON-RPC Message Types ────────────────────────────────────────────────────

export interface ACPRequest {
  jsonrpc: '2.0';
  id: string | number;
  method: string;
  params?: Record<string, unknown>;
}

export interface ACPResponse {
  jsonrpc: '2.0';
  id: string | number;
  result?: unknown;
  error?: { code: number; message: string; data?: unknown };
}

export interface ACPNotification {
  jsonrpc: '2.0';
  method: string;
  params?: Record<string, unknown>;
}

// ── Capabilities & Editor Info ────────────────────────────────────────────────

export interface ACPCapability {
  name: string;
  version: string;
  description: string;
  tools: string[];
  models?: string[];
  features: string[];
}

export interface ACPEditorInfo {
  name: string;              // 'vscode' | 'zed' | 'jetbrains' | 'cursor' | 'windsurf'
  version: string;
  capabilities: string[];
  workspacePath?: string;
}

// ── Tool Calling ──────────────────────────────────────────────────────────────

export interface ACPToolCall {
  tool: string;
  args: Record<string, unknown>;
  sessionId?: string;
}

export interface ACPToolDefinition {
  name: string;
  description: string;
  inputSchema?: Record<string, unknown>;
  handlerName?: string;
}

// ── Session Management ────────────────────────────────────────────────────────

export interface ACPSession {
  id: string;
  editor: ACPEditorInfo;
  createdAt: string;
  lastActivityAt: string;
  messageCount: number;
  metadata?: Record<string, unknown>;
}

export interface ACPSessionChatMessage {
  role: 'user' | 'assistant' | 'system';
  content: string;
  timestamp: string;
  metadata?: Record<string, unknown>;
}

// ── File Operations ───────────────────────────────────────────────────────────

export interface ACPDiffResult {
  filePath: string;
  diff: string;
  hasChanges: boolean;
  oldLineCount: number;
  newLineCount: number;
}

export interface ACPWriteResult {
  success: boolean;
  path: string;
  byteLength: number;
  created: boolean;
  updated: boolean;
}

export interface ACPFileSearchResult {
  file: string;
  matches: number;
  lines: Array<{ line: number; content: string; context: string }>;
}

export interface ACPCodeSearchResult {
  file: string;
  line: number;
  content: string;
  context: string;
  language?: string;
}

// ── Completions ───────────────────────────────────────────────────────────────

export interface ACPCompletionItem {
  label: string;
  description: string;
  type: 'builtin' | 'skill' | 'file' | 'path' | 'code';
  detail?: string;
}

export interface ACPCodeCompletionParams {
  filePath: string;
  line: number;
  column: number;
  prefix: string;
  language: string;
  maxResults?: number;
}

export interface ACPCodeCompletionResult {
  items: Array<{ text: string; description?: string; score?: number }>;
}

// ── Diagnostics ───────────────────────────────────────────────────────────────

export interface ACPDiagnostic {
  filePath: string;
  line: number;
  column: number;
  severity: 'error' | 'warning' | 'info';
  message: string;
  code?: string;
  source?: string;
}

export interface ACPDiagnosticListResult {
  diagnostics: ACPDiagnostic[];
  count: number;
}

export interface ACPDiagnosticFixResult {
  fixed: boolean;
  fixDescription: string;
  changes?: ACPDiffResult;
}

// ── Standard ACP Methods ──────────────────────────────────────────────────────

export type ACPMethod =
  | 'initialize'              // handshake: editor -> agent
  | 'shutdown'                // graceful shutdown
  | 'tools/list'              // list available tools
  | 'tools/call'              // call a tool
  | 'resources/list'          // list available resources
  | 'resources/read'          // read a resource (e.g., file)
  | 'prompts/get'             // get a prompt template
  | 'notifications/initialized' // editor confirms init
  | 'session/create'          // create a new session
  | 'session/chat'            // send chat message
  | 'session/close'           // close a session
  | 'files/diff'              // get file diff
  | 'files/write'             // write to file
  | 'search/files'            // search files in workspace
  | 'search/code'             // semantic code search
  | 'diagnostics/list'        // list diagnostics
  | 'diagnostics/fix'         // apply auto-fix
  | 'completions/code'        // code completion
  | 'completions/slash'       // slash command completion
  | 'completions/path';       // file path completion

// ── Transport Types ───────────────────────────────────────────────────────────

export type ACPTransportHandler = (request: ACPRequest) => Promise<ACPResponse>;
export type ACPNotificationHandler = (notification: ACPNotification) => void;
export type ACPErrorHandler = (error: Error) => void;
export type ACPCloseHandler = () => void;

// ── ACP Server Options ────────────────────────────────────────────────────────

export interface ACPServerOptions {
  config: ACPConfig;
  transport?: ACPTransportHandler;
  logFn?: (level: string, msg: string, meta?: Record<string, unknown>) => void;
}

// ── JSON-RPC Error Codes ──────────────────────────────────────────────────────

export const ACP_ERROR_CODES = {
  PARSE_ERROR: -32700,
  INVALID_REQUEST: -32600,
  METHOD_NOT_FOUND: -32601,
  INVALID_PARAMS: -32602,
  INTERNAL_ERROR: -32603,
  // ACP-specific
  SESSION_NOT_FOUND: -32000,
  TOOL_NOT_FOUND: -32001,
  TOOL_EXECUTION_ERROR: -32002,
  FILE_NOT_FOUND: -32003,
  FILE_WRITE_ERROR: -32004,
  SEARCH_ERROR: -32005,
  UNAUTHORIZED: -32010,
  RATE_LIMITED: -32029,
} as const;
