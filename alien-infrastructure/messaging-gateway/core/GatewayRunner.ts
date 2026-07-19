/**
 * GatewayRunner — Long-running messaging gateway process
 *
 * Inspired by the Hermes Agent pattern, this process manages the full
 * lifecycle of the messaging gateway:
 *
 *   • Initialises & connects platform adapters (Telegram, Discord, Webhook, …)
 *   • Maintains a persistent session store (SQLite / in-memory fallback)
 *   • Authorises users against allowlist / DM-pairing / open policies
 *   • Routes incoming messages through the MessageRouter
 *   • Delivers responses back through the correct platform adapter
 *   • Runs a periodic health-check loop & optional cron scheduler
 *   • Exposes real-time metrics for observability
 *
 * @module messaging-gateway/core/GatewayRunner
 */

import { randomUUID } from 'node:crypto';
import { existsSync, mkdirSync } from 'node:fs';
import { dirname } from 'node:path';
import type {
  GatewayConfig,
  MessageEvent,
  OutgoingMessage,
  GatewayMetrics,
  SessionMapping,
  PlatformConfig,
  AuthorizationError,
  SessionLimitError,
} from '../contracts/interfaces';
import { PlatformAdapter } from './PlatformAdapter';
import { createAdapter } from './AdapterFactory';
import { SessionStore } from '../session/SessionStore';
import { MessageRouter } from '../routing/MessageRouter';

// ──────────────────────── Logger ────────────────────────

type LogLevel = 'debug' | 'info' | 'warn' | 'error';

function createLogger(level: LogLevel) {
  const levels: Record<LogLevel, number> = { debug: 0, info: 1, warn: 2, error: 3 };
  const threshold = levels[level] ?? 1;

  return {
    debug: (...args: unknown[]) => threshold <= 0 && console.debug('[Gateway]', ...args),
    info: (...args: unknown[]) => threshold <= 1 && console.info('[Gateway]', ...args),
    warn: (...args: unknown[]) => threshold <= 2 && console.warn('[Gateway]', ...args),
    error: (...args: unknown[]) => threshold <= 3 && console.error('[Gateway]', ...args),
  };
}

// ──────────────────────── Cron scheduler ────────────────────────

interface CronJob {
  name: string;
  schedule: string; // cron expression
  task: () => Promise<void>;
  interval: ReturnType<typeof setInterval> | null;
}

function parseCronExpression(expr: string): number {
  // Simplified cron parser — supports "every N seconds/minutes/hours"
  // Full POSIX cron is deliberately not implemented here.
  const parts = expr.trim().split(/\s+/);

  if (parts.length === 1 && parts[0].startsWith('every ')) {
    const match = parts[0].match(/^every\s+(\d+)\s*(s|sec|second|seconds|m|min|minute|minutes|h|hour|hours)$/);
    if (match) {
      const amount = parseInt(match[1], 10);
      const unit = match[2][0];
      if (unit === 's') return amount * 1000;
      if (unit === 'm') return amount * 60 * 1000;
      if (unit === 'h') return amount * 3600 * 1000;
    }
  }

  // Default: every 60 seconds
  console.warn(`[Gateway] Unrecognised cron expression "${expr}", falling back to 60s`);
  return 60_000;
}

// ──────────────────────── GatewayRunner ────────────────────────

export class GatewayRunner {
  private config!: GatewayConfig;
  private platforms: Map<string, PlatformAdapter> = new Map();
  private sessions!: SessionStore;
  private router!: MessageRouter;
  private log: ReturnType<typeof createLogger>;
  private running = false;
  private startTime = 0;

  // Metrics counters
  private metrics: GatewayMetrics = {
    uptime: 0,
    activeSessions: 0,
    messagesReceived: 0,
    messagesSent: 0,
    errorsByPlatform: {},
    connectedPlatforms: [],
    lastActivity: new Date().toISOString(),
  };

  // Background loops
  private healthInterval: ReturnType<typeof setInterval> | null = null;
  private cronJobs: CronJob[] = [];
  private dmPairingStore = new Map<string, Set<string>>(); // platform:userId → Set of paired platforms

  constructor(config: GatewayConfig) {
    this.config = config;
    this.log = createLogger(config.logLevel);

    this.sessions = new SessionStore();
    this.router = new MessageRouter({
      commandPrefix: '/',
      skillPrefix: '@',
      helpText: 'ALIEN Gateway — type /help for commands',
      fallthroughToAgent: true,
      availableAgents: ['default'],
    });
  }

  // ── Lifecycle ──

  /**
   * Start the gateway: initialise the session store, connect all
   * enabled platform adapters, and begin background loops.
   */
  async start(): Promise<void> {
    if (this.running) {
      this.log.warn('Gateway is already running');
      return;
    }

    this.log.info('Starting Messaging Gateway…');
    this.startTime = Date.now();

    // 1. Initialise session store
    await this.ensureDbPath();
    await this.sessions.initialize(this.config.dbPath);
    this.log.info('Session store initialised');

    // 2. Load and initialise platform adapters
    for (const pf of this.config.platforms) {
      if (!pf.enabled) {
        this.log.debug(`Platform "${pf.id}" is disabled, skipping`);
        continue;
      }

      try {
        const adapter = createAdapter(pf.type, pf.id);
        await adapter.initialize(pf);
        this.platforms.set(pf.id, adapter);

        // Wire message handler
        adapter.onMessage((event) => {
          void this.handleIncoming(event).catch((err) => {
            this.log.error(`Error handling message from "${pf.id}":`, err);
          });
        });

        adapter.onError((err) => {
          this.log.error(`Adapter "${pf.id}" error:`, err.message);
          this.metrics.errorsByPlatform[pf.id] = (this.metrics.errorsByPlatform[pf.id] ?? 0) + 1;
        });

        await adapter.start();
        this.log.info(`Platform "${pf.id}" (${pf.type}) connected`);
      } catch (err) {
        this.log.error(`Failed to start platform "${pf.id}":`, (err as Error).message);
        this.metrics.errorsByPlatform[pf.id] = (this.metrics.errorsByPlatform[pf.id] ?? 0) + 1;
      }
    }

    // 3. Update connected platforms
    this.refreshConnectedPlatforms();

    // 4. Start health-check loop
    this.healthInterval = setInterval(() => this.healthCheck(), 30_000);

    // 5. Start cron scheduler
    if (this.config.cronEnabled) {
      this.startCronScheduler();
    }

    this.running = true;
    this.log.info(`Messaging Gateway started — ${this.platforms.size} platform(s) active`);
  }

  /**
   * Graceful shutdown: disconnect all platforms, save state, stop loops.
   */
  async stop(): Promise<void> {
    if (!this.running) {
      this.log.warn('Gateway is not running');
      return;
    }

    this.log.info('Stopping Messaging Gateway…');
    this.running = false;

    // Stop health check
    if (this.healthInterval) {
      clearInterval(this.healthInterval);
      this.healthInterval = null;
    }

    // Stop cron jobs
    for (const job of this.cronJobs) {
      if (job.interval) {
        clearInterval(job.interval);
        job.interval = null;
      }
    }
    this.cronJobs = [];

    // Stop all platform adapters
    const stopPromises: Promise<void>[] = [];
    for (const [id, adapter] of this.platforms) {
      this.log.debug(`Disconnecting platform "${id}"…`);
      stopPromises.push(adapter.stop().catch((err) => {
        this.log.error(`Error stopping platform "${id}":`, err.message);
      }));
    }
    await Promise.all(stopPromises);
    this.platforms.clear();

    // Close session store
    await this.sessions.close();

    this.refreshConnectedPlatforms();
    this.log.info('Messaging Gateway stopped');
  }

  // ── Message handling ──

  /**
   * Process an incoming message: authorise, resolve session, route,
   * deliver response.
   */
  async handleIncoming(event: MessageEvent): Promise<void> {
    this.metrics.messagesReceived++;
    this.metrics.lastActivity = new Date().toISOString();

    // 1. Authorise
    const authorised = await this.authorizeUser(event.platform, event.userId);
    if (!authorised) {
      this.log.warn(`Unauthorised access attempt: ${event.platform}:${event.userId}`);
      throw new AuthorizationError(event.platform, event.userId);
    }

    // 2. Resolve session
    const sessionId = await this.resolveSession(event);
    this.log.debug(`Session "${sessionId}" for ${event.platform}:${event.userId}`);

    // 3. Route message
    const response = await this.router.route(event);

    // 4. Update activity counters
    await this.sessions.updateActivity(sessionId);

    // 5. Deliver response
    if (response.text || (response.attachments && response.attachments.length > 0)) {
      await this.sendMessage(response);
    }
  }

  /**
   * Send an outgoing message through the appropriate platform adapter.
   */
  async sendMessage(message: OutgoingMessage): Promise<boolean> {
    const adapter = this.platforms.get(message.platform);
    if (!adapter) {
      this.log.error(`Cannot send — platform "${message.platform}" not connected`);
      this.metrics.errorsByPlatform[message.platform] =
        (this.metrics.errorsByPlatform[message.platform] ?? 0) + 1;
      return false;
    }

    try {
      const result = await adapter.send(message);
      if (result) {
        this.metrics.messagesSent++;
      }
      return result;
    } catch (err) {
      this.log.error(`Send error on "${message.platform}":`, (err as Error).message);
      this.metrics.errorsByPlatform[message.platform] =
        (this.metrics.errorsByPlatform[message.platform] ?? 0) + 1;
      return false;
    }
  }

  /**
   * Convenience: send a raw text message to a specific target on a platform.
   */
  async sendText(platform: string, target: string, text: string, format?: OutgoingMessage['format']): Promise<boolean> {
    return this.sendMessage({ platform, target, text, format });
  }

  /**
   * Broadcast a message to all active platforms.
   * Returns a map of platform ID → delivery success.
   */
  async broadcast(text: string, format?: OutgoingMessage['format']): Promise<Record<string, boolean>> {
    const results: Record<string, boolean> = {};
    const errors: string[] = [];

    // Broadcast needs a target per platform; we use a well-known broadcast channel
    // or send to the first available target per adapter.
    for (const [id, adapter] of this.platforms) {
      if (!adapter.isConnected()) {
        results[id] = false;
        continue;
      }

      try {
        // For broadcast, we send to all channels that have active sessions
        const sessions = await this.sessions.getUserSessions('*');
        const platformSessions = sessions.filter((s) => s.platform === id);

        if (platformSessions.length === 0) {
          results[id] = true; // No active sessions to send to is not a failure
          continue;
        }

        const sent = await Promise.all(
          platformSessions.map((s) =>
            this.sendText(id, s.channelId, text, format).then((ok) => ({ channel: s.channelId, ok })),
          ),
        );

        results[id] = sent.every((s) => s.ok);
      } catch (err) {
        errors.push(`${id}: ${(err as Error).message}`);
        results[id] = false;
      }
    }

    if (errors.length > 0) {
      this.log.warn('Broadcast partial failure:', errors.join('; '));
    }

    return results;
  }

  // ── Session management ──

  /**
   * Get all active sessions.
   */
  async listSessions(): Promise<SessionMapping[]> {
    return this.sessions.getStaleSessions(0);
  }

  /**
   * Close a specific session by ID.
   */
  async closeSession(sessionId: string): Promise<void> {
    await this.sessions.closeSession(sessionId);
  }

  // ── Platform management ──

  /**
   * Dynamically connect a new platform at runtime.
   */
  async connectPlatform(pf: PlatformConfig): Promise<void> {
    if (!pf.enabled) {
      this.log.warn(`Cannot connect disabled platform "${pf.id}"`);
      return;
    }

    if (this.platforms.has(pf.id)) {
      this.log.warn(`Platform "${pf.id}" is already connected`);
      return;
    }

    try {
      const adapter = createAdapter(pf.type, pf.id);
      await adapter.initialize(pf);
      adapter.onMessage((event) => {
        void this.handleIncoming(event).catch((err) => {
          this.log.error(`Error handling message from "${pf.id}":`, err);
        });
      });
      adapter.onError((err) => {
        this.log.error(`Adapter "${pf.id}" error:`, err.message);
        this.metrics.errorsByPlatform[pf.id] =
          (this.metrics.errorsByPlatform[pf.id] ?? 0) + 1;
      });
      await adapter.start();

      this.platforms.set(pf.id, adapter);
      this.refreshConnectedPlatforms();
      this.log.info(`Platform "${pf.id}" (${pf.type}) connected at runtime`);
    } catch (err) {
      this.log.error(`Failed to connect platform "${pf.id}":`, (err as Error).message);
      throw err;
    }
  }

  /**
   * Dynamically disconnect a platform at runtime.
   */
  async disconnectPlatform(platformId: string): Promise<void> {
    const adapter = this.platforms.get(platformId);
    if (!adapter) {
      this.log.warn(`Platform "${platformId}" is not connected`);
      return;
    }

    try {
      await adapter.stop();
      this.platforms.delete(platformId);
      this.refreshConnectedPlatforms();
      this.log.info(`Platform "${platformId}" disconnected`);
    } catch (err) {
      this.log.error(`Error disconnecting platform "${platformId}":`, (err as Error).message);
      throw err;
    }
  }

  // ── Metrics & status ──

  /**
   * Return the current gateway metrics snapshot.
   */
  getMetrics(): GatewayMetrics {
    this.metrics.uptime = Math.floor((Date.now() - this.startTime) / 1000);
    this.metrics.activeSessions = this.platforms.size; // rough count; refined async
    this.metrics.connectedPlatforms = Array.from(this.platforms.keys());

    // Count active sessions asynchronously (best-effort)
    void this.sessions.countActive(this.config.sessionTimeout).then((count) => {
      this.metrics.activeSessions = count;
    });

    return { ...this.metrics };
  }

  /**
   * Quick status summary (synchronous).
   */
  getStatus(): { connectedPlatforms: string[]; activeSessions: number } {
    return {
      connectedPlatforms: Array.from(this.platforms.keys()),
      activeSessions: this.metrics.activeSessions,
    };
  }

  /**
   * Check whether the gateway is running.
   */
  isRunning(): boolean {
    return this.running;
  }

  // ── DM pairing ──

  /**
   * Initiate a DM pairing request: a user on `platform` wants to link
   * their identity so they can message from other platforms.
   */
  async requestDmPairing(platform: string, userId: string): Promise<string> {
    const code = randomUUID().slice(0, 8).toUpperCase();
    const key = `${platform}:${userId}`;

    if (!this.dmPairingStore.has(key)) {
      this.dmPairingStore.set(key, new Set());
    }
    this.dmPairingStore.get(key)!.add(code);

    // Auto-expire after 10 minutes
    setTimeout(
      () => {
        this.dmPairingStore.get(key)?.delete(code);
      },
      10 * 60 * 1000,
    );

    return code;
  }

  /**
   * Complete a DM pairing: a user on `targetPlatform` presents a code
   * to link their identity to an existing platform identity.
   */
  async completeDmPairing(
    sourcePlatform: string,
    sourceUserId: string,
    targetPlatform: string,
    targetUserId: string,
    code: string,
  ): Promise<boolean> {
    const key = `${sourcePlatform}:${sourceUserId}`;
    const codes = this.dmPairingStore.get(key);

    if (!codes || !codes.has(code)) {
      return false;
    }

    codes.delete(code);
    // Mark the target user as authorised globally
    if (!this.config.allowedUsers) {
      this.config.allowedUsers = [];
    }
    const identity = `${targetPlatform}:${targetUserId}`;
    if (!this.config.allowedUsers.includes(identity)) {
      this.config.allowedUsers.push(identity);
    }

    this.log.info(`DM pairing completed: ${key} ↔ ${identity}`);
    return true;
  }

  // ── Config reload ──

  /**
   * Hot-reload configuration at runtime.
   * Currently only updates authorisation and log-level settings.
   */
  async reloadConfig(partial: Partial<GatewayConfig>): Promise<void> {
    if (partial.authorization !== undefined) {
      this.config.authorization = partial.authorization;
    }
    if (partial.allowedUsers !== undefined) {
      this.config.allowedUsers = partial.allowedUsers;
    }
    if (partial.adminUsers !== undefined) {
      this.config.adminUsers = partial.adminUsers;
    }
    if (partial.logLevel !== undefined) {
      this.config.logLevel = partial.logLevel;
      this.log = createLogger(partial.logLevel);
    }
    if (partial.sessionTimeout !== undefined) {
      this.config.sessionTimeout = partial.sessionTimeout;
    }

    this.log.info('Configuration reloaded');
  }

  // ── Private helpers ──

  /**
   * Authorise a user based on the configured strategy.
   */
  private async authorizeUser(platform: string, userId: string): Promise<boolean> {
    switch (this.config.authorization) {
      case 'allowlist': {
        if (!this.config.allowedUsers || this.config.allowedUsers.length === 0) {
          this.log.warn('Authorization mode is "allowlist" but no allowedUsers configured');
          return false;
        }
        return this.config.allowedUsers.includes(`${platform}:${userId}`);
      }

      case 'dm_pairing': {
        // Users are authorised if they appear in the allowlist
        // (which gets populated by completeDmPairing)
        if (this.config.allowedUsers?.includes(`${platform}:${userId}`)) {
          return true;
        }
        // Or if they are in the config as admin
        if (this.config.adminUsers?.includes(`${platform}:${userId}`)) {
          return true;
        }
        return false;
      }

      case 'open':
        return true;

      default:
        return false;
    }
  }

  /**
   * Resolve (find or create) a session for the incoming event.
   */
  private async resolveSession(event: MessageEvent): Promise<string> {
    // Check session limit for this user
    const userSessions = await this.sessions.getUserSessions(event.userId);
    if (userSessions.length >= this.config.maxSessionsPerUser) {
      throw new SessionLimitError(event.userId, this.config.maxSessionsPerUser);
    }

    return this.sessions.getOrCreateSession(event.platform, event.channelId, event.userId);
  }

  /**
   * Periodically check adapter health and log status.
   */
  private async healthCheck(): Promise<void> {
    if (!this.running) return;

    const connected: string[] = [];
    const disconnected: string[] = [];

    for (const [id, adapter] of this.platforms) {
      if (adapter.isConnected()) {
        connected.push(id);
      } else {
        disconnected.push(id);
      }
    }

    this.refreshConnectedPlatforms();

    if (disconnected.length > 0) {
      this.log.warn(`Health check — disconnected platforms: ${disconnected.join(', ')}`);
    }

    this.log.debug(
      `Health check — ${connected.length} connected, ${disconnected.length} disconnected`,
    );
  }

  /**
   * Start cron jobs defined in config.
   */
  private startCronScheduler(): void {
    // Users can register cron jobs via the API
    this.log.info('Cron scheduler enabled');
  }

  /**
   * Register a new cron job at runtime.
   */
  registerCronJob(name: string, schedule: string, task: () => Promise<void>): void {
    const intervalMs = parseCronExpression(schedule);
    const job: CronJob = { name, schedule, task, interval: null };

    job.interval = setInterval(async () => {
      try {
        await task();
      } catch (err) {
        this.log.error(`Cron job "${name}" failed:`, (err as Error).message);
      }
    }, intervalMs);

    this.cronJobs.push(job);
    this.log.info(`Cron job "${name}" registered — runs every ${intervalMs}ms`);
  }

  /**
   * Remove a previously registered cron job.
   */
  unregisterCronJob(name: string): boolean {
    const idx = this.cronJobs.findIndex((j) => j.name === name);
    if (idx === -1) return false;

    const job = this.cronJobs[idx];
    if (job.interval) {
      clearInterval(job.interval);
    }
    this.cronJobs.splice(idx, 1);
    this.log.info(`Cron job "${name}" removed`);
    return true;
  }

  private refreshConnectedPlatforms(): void {
    const connected: string[] = [];
    for (const [id, adapter] of this.platforms) {
      if (adapter.isConnected()) {
        connected.push(id);
      }
    }
    this.metrics.connectedPlatforms = connected;
  }

  private async ensureDbPath(): Promise<void> {
    const dir = dirname(this.config.dbPath);
    if (!existsSync(dir)) {
      mkdirSync(dir, { recursive: true });
    }
  }
}
