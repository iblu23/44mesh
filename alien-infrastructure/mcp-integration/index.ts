// ── ALIEN MCP Integration Barrel ───────────────────────────────────────────────
// Central export point for the MCP integration system.
// ──────────────────────────────────────────────────────────────────────────────

// Contracts
export type {
  MCPServerConfig,
  MCPServerOAuthConfig,
  MCPServerToolFilter,
  MCPToolDefinition,
  MCPResourceDefinition,
  MCPPromptDefinition,
  MCPPromptArgument,
  MCPCatalogEntry,
  MCPTrustLevel,
  MCPConnectionStatus,
  MCPMessage,
  MCPMessageHandler,
  MCPErrorHandler,
  MCPCloseHandler,
  OAuthInitResult,
  OAuthCompleteResult,
  OAuthTokenCache,
  mTLSResolvedConfig,
  MCPEvent,
  MCPEventHandler,
  ToolFilterConfig,
  MCPConnection,
  MCPClientManagerOptions,
  AMCMCPServerOptions,
} from './contracts/interfaces';

export { MCPTransport } from './contracts/interfaces';

// Client
export { MCPClientManager } from './client/MCPClientManager';
export {
  StdioMCPTransport,
  HttpMCPTransport,
  createTransport,
} from './client/MCPTransport';
export { ToolFilter } from './client/ToolFilter';

// Catalog
export { CatalogManager } from './catalog/CatalogManager';

// Security
export { OAuthFlow } from './security/OAuthFlow';
export { mTLSManager } from './security/mTLSManager';

// Server
export { AMCMCPServer } from './server/MCPServer';
