// ---------------------------------------------------------------------------
// Provider Resolution & Model Routing — Type Contracts
// ---------------------------------------------------------------------------
// This module defines the core type contracts for provider resolution,
// credential pooling, model routing, fallback chaining, and auxiliary
// task-specific model selection within the ALIEN mesh.
// ---------------------------------------------------------------------------

/**
 * Supported API modes for provider endpoints.
 * Each mode maps to a distinct request/response protocol.
 */
export type ApiMode =
  | 'chat_completions'   // OpenAI-compatible /chat/completions
  | 'codex_responses'    // Legacy Codex /v1/responses (OpenAI)
  | 'anthropic_messages' // Anthropic /v1/messages
  | 'custom';            // Custom protocol — baseUrl must include path

// ---------------------------------------------------------------------------
// Provider Configuration
// ---------------------------------------------------------------------------

export interface ProviderConfig {
  /** Unique provider identifier (e.g. "openai", "anthropic", "groq") */
  id: string;

  /** Human-readable display name */
  name: string;

  /** API mode determining request protocol */
  apiMode: ApiMode;

  /** Base URL for the provider API (e.g. "https://api.openai.com/v1") */
  baseUrl: string;

  /** Optional default API key (overridden by credential pools if present) */
  apiKey?: string;

  /** Models available through this provider */
  models: string[];

  /** Default model to use when none is specified */
  defaultModel?: string;

  /** Request timeout in milliseconds */
  timeout?: number;

  /** Maximum number of retry attempts on transient failures */
  maxRetries?: number;

  /** Rate limiting configuration */
  rateLimit?: {
    requestsPerSecond: number;
    burstSize: number;
  };
}

// ---------------------------------------------------------------------------
// Credential Management
// ---------------------------------------------------------------------------

export interface ProviderCredentials {
  /** API key for authentication */
  apiKey: string;

  /** Optional per-credential base URL override */
  baseUrl?: string;

  /** OpenAI-style organization ID */
  organization?: string;

  /** OpenAI-style project ID */
  project?: string;
}

export type CredentialStrategy = 'round-robin' | 'priority' | 'failover';

export interface CredentialPool {
  /** Unique pool identifier */
  id: string;

  /** Provider this pool belongs to */
  providerId: string;

  /** Ordered list of credentials in this pool */
  credentials: ProviderCredentials[];

  /** Rotation strategy */
  strategy: CredentialStrategy;

  /** Current index pointer (round-robin) */
  currentIndex: number;

  /** Optional max usage count per credential before rotation */
  maxUsagePerCredential?: number;

  /** Current usage count per credential index */
  usageCounts?: number[];
}

// ---------------------------------------------------------------------------
// Model Routing
// ---------------------------------------------------------------------------

export interface ModelRoute {
  /** Provider identifier */
  providerId: string;

  /** Model name (e.g. "gpt-4o", "claude-sonnet-4-20250514") */
  model: string;

  /** API mode for this route */
  apiMode: ApiMode;

  /** Base URL to call */
  baseUrl: string;

  /** API key to use */
  apiKey: string;

  /** Relative weight for smart routing (higher = preferred) */
  weight?: number;

  /** Optional fallback chain if this route fails */
  fallback?: ModelRoute[];

  /** Estimated cost tier for budget-aware routing */
  costTier?: 'low' | 'medium' | 'high';

  /** Capability tags for capability-based routing */
  capabilities?: string[];
}

export interface RoutingConfig {
  /** Primary route */
  primary: ModelRoute;

  /** Ordered fallback chains (first array tried first) */
  fallbacks: ModelRoute[][];

  /** Whether smart routing (latency/cost-awareness) is enabled */
  smartRouting: boolean;

  /** Task-specific route overrides */
  taskRouting: Record<string, ModelRoute>;
}

// ---------------------------------------------------------------------------
// Auxiliary Task Routing
// ---------------------------------------------------------------------------

export interface AuxiliaryTaskConfig {
  /** Task identifier (e.g. "vision", "summarization", "background_review") */
  task: string;

  /** Provider to use for this task */
  provider: string;

  /** Model to use for this task */
  model: string;

  /** Maximum tokens for this task */
  maxTokens?: number;

  /** Reasoning effort level (for Anthropic extended thinking) */
  reasoningEffort?: 'low' | 'medium' | 'high';

  /** Optional temperature override */
  temperature?: number;

  /** Whether this is a high-priority task */
  priority?: 'normal' | 'high';
}

// ---------------------------------------------------------------------------
// Resolution Result
// ---------------------------------------------------------------------------

export interface ResolutionResult {
  /** Resolved primary route */
  primary: ModelRoute;

  /** Resolved fallback routes */
  fallbacks: ModelRoute[];

  /** Provider configuration used */
  providerConfig: ProviderConfig;

  /** Credential pool used (if any) */
  credentialPoolId?: string;

  /** Resolution duration */
  resolvedAt: string;
}

// ---------------------------------------------------------------------------
// Smart Routing Metrics
// ---------------------------------------------------------------------------

export interface RouteMetrics {
  /** Average latency in milliseconds */
  avgLatencyMs: number;

  /** Error rate (0-1) */
  errorRate: number;

  /** Current load (concurrent requests) */
  currentLoad: number;

  /** Cost per 1K tokens (estimated) */
  costPer1kTokens: number;

  /** Last checked timestamp */
  lastChecked: string;

  /** Whether this endpoint is healthy */
  healthy: boolean;
}

// ---------------------------------------------------------------------------
// Error Types
// ---------------------------------------------------------------------------

export class ProviderResolutionError extends Error {
  constructor(
    message: string,
    public readonly provider: string,
    public readonly model?: string,
    public readonly cause?: Error
  ) {
    super(message);
    this.name = 'ProviderResolutionError';
  }
}

export class CredentialPoolExhaustedError extends Error {
  constructor(
    message: string,
    public readonly poolId: string,
    public readonly providerId: string
  ) {
    super(message);
    this.name = 'CredentialPoolExhaustedError';
  }
}

export class NoFallbackAvailableError extends Error {
  constructor(
    message: string,
    public readonly provider: string,
    public readonly model: string
  ) {
    super(message);
    this.name = 'NoFallbackAvailableError';
  }
}
