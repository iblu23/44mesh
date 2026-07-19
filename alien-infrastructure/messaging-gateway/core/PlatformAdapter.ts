/**
 * PlatformAdapter — Abstract base class for all messaging platform connectors
 *
 * Defines the lifecycle contract (initialize → start → stop) and the
 * common message-passing interface.  Each platform variant (Telegram,
 * Discord, Webhook, etc.) provides its own concrete implementation.
 *
 * @module messaging-gateway/core/PlatformAdapter
 */

import type {
  PlatformConfig,
  PlatformType,
  MessageEvent,
  OutgoingMessage,
} from '../contracts/interfaces';

// ──────────────────────── Rate limiter ────────────────────────

export interface RateLimiterOptions {
  /** Max number of outbound messages allowed in the window */
  maxTokens: number;
  /** Window duration in milliseconds */
  windowMs: number;
}

interface TokenBucket {
  tokens: number;
  lastRefill: number;
}

/**
 * Simple token-bucket rate limiter per destination.
 */
export class RateLimiter {
  private readonly maxTokens: number;
  private readonly windowMs: number;
  private readonly buckets = new Map<string, TokenBucket>();

  constructor(options: RateLimiterOptions) {
    this.maxTokens = options.maxTokens;
    this.windowMs = options.windowMs;
  }

  /**
   * Consume one token for `key`.  Throws `RateLimitError` when the
   * bucket is empty; the caller should honour `retryAfterMs`.
   */
  consume(key: string): void {
    const now = Date.now();
    let bucket = this.buckets.get(key);

    if (!bucket) {
      bucket = { tokens: this.maxTokens, lastRefill: now };
      this.buckets.set(key, bucket);
    }

    // Refill tokens based on elapsed time
    const elapsed = now - bucket.lastRefill;
    const refill = Math.floor(elapsed / this.windowMs) * this.maxTokens;
    if (refill > 0) {
      bucket.tokens = Math.min(this.maxTokens, bucket.tokens + refill);
      bucket.lastRefill = now;
    }

    if (bucket.tokens <= 0) {
      const retryAfterMs = this.windowMs - (now - bucket.lastRefill);
      throw new RateLimitError(key, Math.max(retryAfterMs, 100));
    }

    bucket.tokens--;
  }

  /** Reset all buckets (e.g. on reconnect). */
  reset(): void {
    this.buckets.clear();
  }

  /** Return diagnostic info about the current bucket state. */
  diagnostics(): Record<string, { tokens: number; lastRefill: number }> {
    const snapshot: Record<string, { tokens: number; lastRefill: number }> = {};
    for (const [key, bucket] of this.buckets) {
      snapshot[key] = { tokens: bucket.tokens, lastRefill: bucket.lastRefill };
    }
    return snapshot;
  }
}

// ──────────────────────── Abstract adapter ────────────────────────

export abstract class PlatformAdapter {
  /** Platform type discriminator (e.g. "telegram") */
  abstract readonly type: PlatformType;
  /** Logical identifier supplied in PlatformConfig.id */
  abstract readonly id: string;

  /** Per-adapter rate limiter — subclasses should initialise in initialize() */
  protected rateLimiter: RateLimiter = new RateLimiter({ maxTokens: 30, windowMs: 60_000 });

  /** Internal message subscriber */
  private messageHandler: ((event: MessageEvent) => void) | null = null;
  /** Internal error subscriber */
  private errorHandler: ((err: Error) => void) | null = null;

  // ── Lifecycle (must override) ──

  /**
   * Validate config, acquire resources, authenticate with the remote platform.
   * Must NOT block the event loop for more than a few seconds.
   */
  abstract initialize(config: PlatformConfig): Promise<void>;

  /**
   * Begin consuming messages from the platform.  Incoming messages
   * MUST be forwarded via the protected `emitMessage` callback.
   */
  abstract start(): Promise<void>;

  /**
   * Gracefully disconnect.  In-flight messages should be drained before
   * the returned promise settles.
   */
  abstract stop(): Promise<void>;

  /**
   * Deliver `message` to the platform.
   * Returns `true` on successful delivery, `false` on non-fatal failure.
   */
  abstract send(message: OutgoingMessage): Promise<boolean>;

  /**
   * Returns `true` when the adapter has an active connection to the platform.
   * Used by the health-check loop.
   */
  abstract isConnected(): boolean;

  // ── Event bus (subclass calls these) ──

  /**
   * Subclasses call this from their platform-specific event listener
   * to feed incoming messages into the gateway.
   */
  protected emitMessage(event: MessageEvent): void {
    if (this.messageHandler) {
      this.messageHandler(event);
    }
  }

  /**
   * Subclasses call this to report non-fatal errors (connection blips,
   * deserialisation failures, etc.).
   */
  protected emitError(err: Error): void {
    if (this.errorHandler) {
      this.errorHandler(err);
    }
  }

  /**
   * Register the gateway's incoming-message callback.
   * Only one handler is supported per adapter.
   */
  onMessage(handler: (event: MessageEvent) => void): void {
    this.messageHandler = handler;
  }

  /**
   * Register the gateway's error callback.
   */
  onError(handler: (err: Error) => void): void {
    this.errorHandler = handler;
  }
}
