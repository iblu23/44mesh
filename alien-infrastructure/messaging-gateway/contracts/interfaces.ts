/**
 * Messaging Gateway — Platform Contracts & Type Definitions
 *
 * Defines the complete type surface for the Hermes-inspired messaging gateway:
 * configuration shapes, platform descriptors, message envelopes,
 * session mappings, and runtime metrics.
 *
 * @module messaging-gateway/contracts/interfaces
 */

// ──────────────────────── Configuration ────────────────────────

export interface GatewayConfig {
  /** Master enable/disable switch */
  enabled: boolean;
  /** Port for the API server adapter (when platform type is api_server) */
  listenPort?: number;
  /** Per-platform configuration objects */
  platforms: PlatformConfig[];
  /** Minutes of inactivity before a session is auto-closed */
  sessionTimeout: number;
  /** Maximum concurrent sessions per unique user */
  maxSessionsPerUser: number;
  /**
   * Authorization mode
   * - allowlist: only explicitly listed users may interact
   * - dm_pairing: users must first send a pairing request from a known platform identity
   * - open: any authenticated platform user may interact
   */
  authorization: 'allowlist' | 'dm_pairing' | 'open';
  /** Explicitly allowed user identifiers as "platform:userId" strings */
  allowedUsers?: string[];
  /** Administrative users who can issue control commands */
  adminUsers?: string[];
  /** Enable cron-based periodic broadcasts / maintenance */
  cronEnabled: boolean;
  /** Enable the webhook receiver server */
  webhookEnabled: boolean;
  /** Minimum severity for console / file logging */
  logLevel: 'debug' | 'info' | 'warn' | 'error';
  /** Path to the SQLite database file used for session persistence */
  dbPath: string;
}

export interface PlatformConfig {
  /** Unique logical identifier (e.g. "telegram-main", "discord-support") */
  id: string;
  /** Platform type */
  type: PlatformType;
  /** Whether this adapter instance is active */
  enabled: boolean;
  /** Authentication token (bot token, API key, etc.) — may come from env at runtime */
  token?: string;
  /** Platform-specific configuration bag */
  config?: Record<string, unknown>;
}

export type PlatformType =
  | 'telegram'
  | 'discord'
  | 'slack'
  | 'whatsapp'
  | 'signal'
  | 'matrix'
  | 'email'
  | 'sms'
  | 'webhook'
  | 'api_server';

// ──────────────────────── Runtime envelopes ────────────────────────

export interface MessageEvent {
  /** Unique event identifier (UUID or provider-native ID) */
  id: string;
  /** Originating platform e.g. "telegram" */
  platform: string;
  /** Platform-native channel / group / conversation identifier */
  channelId: string;
  /** Platform-native sender identifier */
  userId: string;
  /** Human-readable display name (may be empty if unavailable) */
  username?: string;
  /** UTF-8 message text */
  text: string;
  /** ISO-8601 timestamp of the original message */
  timestamp: string;
  /** Optional file attachments bundled with the message */
  attachments?: Array<{
    type: string;
    url: string;
    name?: string;
  }>;
  /** ID of the message this is a reply to (if threaded) */
  replyTo?: string;
  /** Whether the message starts with '/' (convention for commands) */
  isCommand: boolean;
}

export interface OutgoingMessage {
  /** Target platform identifier */
  platform: string;
  /** Recipient: channel ID, user ID, webhook URL, etc. */
  target: string;
  /** Body text */
  text: string;
  /** Preferred formatting mode for the platform */
  format?: 'text' | 'markdown' | 'html';
  /** Binary or string attachments to upload alongside the text */
  attachments?: Array<{
    type: string;
    data: Buffer | string;
    name: string;
  }>;
  /** If set, send as a reply to this platform-native message ID */
  replyTo?: string;
}

// ──────────────────────── Session layer ────────────────────────

export interface SessionMapping {
  /** Internal UUID identifying the conversation session */
  sessionId: string;
  /** Platform that owns this session */
  platform: string;
  /** Channel / group / DM identifier */
  channelId: string;
  /** Platform user identifier */
  userId: string;
  /** ISO-8601 creation timestamp */
  createdAt: string;
  /** ISO-8601 last-activity timestamp */
  lastActive: string;
  /** Running count of messages exchanged in this session */
  messageCount: number;
}

// ──────────────────────── Observability ────────────────────────

export interface GatewayMetrics {
  /** Seconds elapsed since gateway start */
  uptime: number;
  /** Currently active (non-stale) sessions */
  activeSessions: number;
  /** Cumulative messages received from all platforms */
  messagesReceived: number;
  /** Cumulative messages sent through all platforms */
  messagesSent: number;
  /** Per-platform error counters */
  errorsByPlatform: Record<string, number>;
  /** Platform IDs that are currently connected */
  connectedPlatforms: string[];
  /** ISO-8601 timestamp of the most recent gateway activity */
  lastActivity: string;
}

// ──────────────────────── Error taxonomy ────────────────────────

export class GatewayError extends Error {
  public readonly code: string;
  public readonly platform?: string;
  public readonly recoverable: boolean;

  constructor(
    message: string,
    code: string,
    options?: { platform?: string; recoverable?: boolean },
  ) {
    super(message);
    this.name = 'GatewayError';
    this.code = code;
    this.platform = options?.platform;
    this.recoverable = options?.recoverable ?? false;
  }
}

export class PlatformConnectionError extends GatewayError {
  constructor(platformId: string, reason: string) {
    super(
      `Platform "${platformId}" connection failed: ${reason}`,
      'PLATFORM_CONNECTION_ERROR',
      { platform: platformId, recoverable: true },
    );
    this.name = 'PlatformConnectionError';
  }
}

export class AuthorizationError extends GatewayError {
  constructor(platform: string, userId: string) {
    super(
      `User "${userId}" on "${platform}" is not authorised`,
      'AUTHORIZATION_ERROR',
      { platform, recoverable: false },
    );
    this.name = 'AuthorizationError';
  }
}

export class SessionLimitError extends GatewayError {
  constructor(userId: string, limit: number) {
    super(
      `User "${userId}" has reached the session limit of ${limit}`,
      'SESSION_LIMIT_ERROR',
      { recoverable: true },
    );
    this.name = 'SessionLimitError';
  }
}

export class RateLimitError extends GatewayError {
  constructor(platformId: string, retryAfterMs: number) {
    super(
      `Rate limited on "${platformId}", retry after ${retryAfterMs}ms`,
      'RATE_LIMIT_ERROR',
      { platform: platformId, recoverable: true },
    );
    this.name = 'RateLimitError';
  }
}
