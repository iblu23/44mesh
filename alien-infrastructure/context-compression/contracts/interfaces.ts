// ─── Context Compression & Caching — Central Interfaces ───────────────────
// Hermes Agent–inspired: compression config, cache breakpoints, conversation
// turn representation, and compression result contracts.

export interface CompressionConfig {
  /** Master on/off switch */
  enabled: boolean;
  /** Absolute ceiling (model-dependent).  Claude Sonnet = 200K, etc. */
  maxContextTokens: number;
  /**
   * 0.0–1.0.  When `currentUsage / maxContextTokens` exceeds this value,
   * `shouldCompress()` returns true.
   */
  compressionThreshold: number;
  /** Optional auxiliary model (e.g. "claude-3-haiku") for summarization. */
  summaryModel?: string;
  /** Always keep the first N conversation turns verbatim. */
  preserveFirstTurns: number;
  /** Always keep the last N conversation turns verbatim. */
  preserveLastTurns: number;
  /** Minimum number of turns that must have elapsed since last compression. */
  compressionInterval: number;
  /** Whether to inject Anthropic-style cache_control breakpoints. */
  cacheBreakpoints: boolean;
  /** Insert a cache breakpoint every N turns (only when cacheBreakpoints=true). */
  cacheBreakpointEveryNTurns: number;
}

export interface CompressionResult {
  sessionId: string;
  originalTurns: number;
  compressedTurns: number;
  originalTokens: number;
  compressedTokens: number;
  compressionRatio: number;
  /** Human-readable summaries for each compressed chunk. */
  summaries: Array<{ turnRange: string; summary: string }>;
  /**
   * If the compression creates a new session lineage, the downstream
   * session receives a fresh ID.  Otherwise the parent session is reused.
   */
  newChildSessionId?: string;
}

export interface CacheBreakpointConfig {
  enabled: boolean;
  breakpointStrategy: 'turn-interval' | 'section' | 'manual';
  /** Used when strategy = "turn-interval". */
  turnInterval?: number;
  /**
   * Named sections with an explicit breakpoint flag.  When strategy =
   * "section", each entry with `breakpoint: true` gets a cache_control marker.
   */
  sections?: Array<{ name: string; breakpoint: boolean }>;
}

/** Lightweight representation of a single conversation turn. */
export interface ConversationTurn {
  /** 0-based index within the current session. */
  index: number;
  role: 'user' | 'assistant' | 'system' | 'tool';
  content: string;
  /** Optional structured tool calls (JSON) if role = "assistant". */
  toolCalls?: unknown[];
  /** Pre-computed token count (populated by TokenEstimator if omitted). */
  tokenCount?: number;
  /** ISO-8601 timestamp of the turn. */
  timestamp: string;
}

// ─── Re-export convenience type for agent payloads ───────────────────────

export type CompressionAction =
  | 'compress'
  | 'create_snapshot'
  | 'get_snapshot'
  | 'estimate_tokens'
  | 'add_cache_breakpoints'
  | 'calculate_savings';

export interface CompressionPayload {
  action: CompressionAction;
  sessionId?: string;
  turns?: ConversationTurn[];
  currentTokens?: number;
  systemPrompt?: string;
  breakpoints?: string[];
  cacheConfig?: CacheBreakpointConfig;
}
