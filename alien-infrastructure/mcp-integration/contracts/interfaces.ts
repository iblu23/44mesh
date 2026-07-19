// ── ALIEN MCP Integration ──────────────────────────────────────────────────────
// Core type definitions and interfaces for the MCP client/server system.
// Inspired by Hermes Agent's MCP architecture, adapted for the ALIEN medical mesh.
// ──────────────────────────────────────────────────────────────────────────────

// ── Server Configuration ─────────────────────────────────────────────────────

export interface MCPServerOAuthConfig {
  clientId?: string;
  clientSecret?: string;
  scopes?: string[];
  authUrl?: string;
  tokenUrl?: string;
  clientRegistrationUrl?: string;
}

export interface MCPServerToolFilter {
  include?: string[];
  exclude?: string[];
  prompts?: boolean;
  resources?: boolean;
}

export interface MCPServerConfig {
  name: string;
  transport: 'stdio' | 'http';
  command?: string;
  args?: string[];
  url?: string;
  headers?: Record<string, string>;
  env?: Record<string, string>;
  auth?: 'none' | 'oauth' | 'api_key' | 'mtls';
  apiKey?: string;
  oauth?: MCPServerOAuthConfig;
  clientCert?: string | string[];
  clientKey?: string;
  clientKeyPassphrase?: string;
  timeout?: number;
  connectTimeout?: number;
  idleTimeoutSeconds?: number;
  maxLifetimeSeconds?: number;
  enabled?: boolean;
  supportsParallelToolCalls?: boolean;
  tools?: MCPServerToolFilter;
  maxRetries?: number;
  retryDelayMs?: number;
}

// ── Tool / Resource / Prompt Definitions ─────────────────────────────────────

export interface MCPToolDefinition {
  name: string;
  description: string;
  inputSchema: Record<string, unknown>;
  serverName: string;
}

export interface MCPResourceDefinition {
  uri: string;
  name: string;
  description?: string;
  mimeType?: string;
}

export interface MCPPromptArgument {
  name: string;
  description?: string;
  required?: boolean;
}

export interface MCPPromptDefinition {
  name: string;
  description?: string;
  arguments?: MCPPromptArgument[];
}

// ── Catalog ──────────────────────────────────────────────────────────────────

export type MCPTrustLevel = 'builtin' | 'official' | 'trusted' | 'community';

export interface MCPCatalogEntry {
  id: string;
  name: string;
  description: string;
  source: string;
  transport: 'stdio' | 'http';
  command?: string;
  args?: string[];
  url?: string;
  auth?: 'none' | 'oauth' | 'api_key';
  setupNotes?: string;
  trustLevel: MCPTrustLevel;
  tools: { defaultEnabled: string[] };
  manifestVersion: number;
  install?: {
    command?: string;
    args?: string[];
    bootstrap?: string[];
  };
}

// ── Connection Status ────────────────────────────────────────────────────────

export interface MCPConnectionStatus {
  name: string;
  connected: boolean;
  toolCount: number;
  resourceCount: number;
  promptCount: number;
  uptime: number;
  error?: string;
  lastPingMs?: number;
  transport: 'stdio' | 'http';
}

// ── Transport Layer ──────────────────────────────────────────────────────────

export interface MCPMessage {
  jsonrpc: '2.0';
  id?: number | string;
  method?: string;
  params?: Record<string, unknown>;
  result?: unknown;
  error?: { code: number; message: string; data?: unknown };
}

export type MCPMessageHandler = (msg: MCPMessage) => void;
export type MCPErrorHandler = (err: Error) => void;
export type MCPCloseHandler = () => void;

// ── OAuth Types ──────────────────────────────────────────────────────────────

export interface OAuthInitResult {
  authUrl: string;
  state: string;
  codeVerifier: string;
}

export interface OAuthCompleteResult {
  accessToken: string;
  refreshToken?: string;
  expiresAt?: number;
  scope?: string;
}

export interface OAuthTokenCache {
  serverName: string;
  accessToken: string;
  refreshToken?: string;
  expiresAt?: number;
  scope?: string;
  updatedAt: string;
}

// ── mTLS Types ───────────────────────────────────────────────────────────────

export interface mTLSResolvedConfig {
  cert: Buffer;
  key: Buffer;
  passphrase?: string;
}

// ── Server Types (ALIEN as MCP Server) ─────────────────────────────────────────

export interface MCPEvent {
  id: number;
  type: string;
  timestamp: string;
  payload: Record<string, unknown>;
}

export interface MCPEventHandler {
  (event: MCPEvent): void;
}

// ── Tool Filter ──────────────────────────────────────────────────────────────

export interface ToolFilterConfig {
  include?: string[];
  exclude?: string[];
}

// ── MCP Connection Runtime ───────────────────────────────────────────────────

export interface MCPConnection {
  config: MCPServerConfig;
  transport: import('./interfaces').MCPTransport;
  tools: MCPToolDefinition[];
  resources: MCPResourceDefinition[];
  prompts: MCPPromptDefinition[];
  connected: boolean;
  connectedAt: number;
  lastActivityAt: number;
  callCount: number;
  errorCount: number;
}

// ── Forward Reference for Transport ──────────────────────────────────────────

// Note: MCPTransport is the abstract class defined in client/MCPTransport.ts.
// It is re-exported from the index barrel.
export abstract class MCPTransport {
  abstract connect(): Promise<void>;
  abstract disconnect(): Promise<void>;
  abstract send(message: MCPMessage): Promise<MCPMessage>;
  abstract sendNotification(method: string, params?: Record<string, unknown>): Promise<void>;
  abstract isConnected(): boolean;
  abstract onMessage(handler: MCPMessageHandler): void;
  abstract onError(handler: MCPErrorHandler): void;
  abstract onClose(handler: MCPCloseHandler): void;

  protected messageIdCounter = 0;
  protected nextId(): number {
    return ++this.messageIdCounter;
  }
}

// ── Connection Manager Options ───────────────────────────────────────────────

export interface MCPClientManagerOptions {
  tracing?: {
    startSpan: (name: string) => unknown;
    endSpan: (span: unknown) => void;
  };
  tokenDir?: string;
  reconnectDelayMs?: number;
  maxReconnectAttempts?: number;
}

// ── Server Options ───────────────────────────────────────────────────────────

export interface AMCMCPServerOptions {
  name?: string;
  version?: string;
  logFn?: (level: string, msg: string, meta?: Record<string, unknown>) => void;
  maxEventQueueSize?: number;
}
