/**
 * WebhookAdapter — Generic HTTP webhook ingress/egress platform connector
 *
 * Listens for incoming webhook POST requests on a configurable port and
 * routes them into the gateway as `MessageEvent` objects.  Outbound
 * messages are delivered as HTTP POST requests to arbitrary target URLs.
 *
 * This adapter is the universal bridge for platforms that do not have a
 * dedicated adapter yet — any service that can send a JSON POST can
 * push messages into the mesh.
 *
 * Supported incoming routes:
 *   POST /webhook/:platform  — Receive a message from an external service
 *   GET  /health             — Health check
 *
 * @module messaging-gateway/platforms/WebhookAdapter
 */

import { createServer, type IncomingMessage, type ServerResponse } from 'node:http';
import type { PlatformConfig, MessageEvent, OutgoingMessage } from '../contracts/interfaces';
import { PlatformAdapter, RateLimiter } from '../core/PlatformAdapter';

interface WebhookPayload {
  /** User identifier (maps to MessageEvent.userId) */
  userId?: string;
  /** Display name */
  username?: string;
  /** Message body */
  text: string;
  /** Optional channel/room identifier (defaults to "default") */
  channelId?: string;
  /** Optional ID of the message being replied to */
  replyTo?: string;
  /** Optional message ID (auto-generated if omitted) */
  id?: string;
  /** Attachments */
  attachments?: Array<{ type: string; url: string; name?: string }>;
}

export class WebhookAdapter extends PlatformAdapter {
  readonly type = 'webhook' as const;
  readonly id: string;

  private server: ReturnType<typeof createServer> | null = null;
  private port: number;
  private webhookSecret: string = '';
  private ready = false;
  /** Registered outbound webhook URLs, keyed by target identifier */
  private outboundTargets = new Map<string, string>();

  constructor(id: string) {
    super();
    this.id = id;
    this.port = 9090;
    this.rateLimiter = new RateLimiter({ maxTokens: 300, windowMs: 60_000 });
  }

  async initialize(config: PlatformConfig): Promise<void> {
    this.port = (config.config?.port as number) ?? 9090;
    this.webhookSecret = config.token || process.env.WEBHOOK_SECRET || '';

    // Register outbound targets from config
    if (config.config?.outboundTargets) {
      const targets = config.config.outboundTargets as Record<string, string>;
      for (const [key, url] of Object.entries(targets)) {
        if (typeof url === 'string') {
          this.outboundTargets.set(key, url);
        }
      }
    }

    if (!this.webhookSecret) {
      console.warn(
        `[WebhookAdapter:${this.id}] No webhook secret configured. ` +
          'Set WEBHOOK_SECRET or provide token in config for request validation.',
      );
    }
  }

  async start(): Promise<void> {
    return new Promise((resolve, reject) => {
      try {
        this.server = createServer((req, res) => this.handleRequest(req, res));

        this.server.listen(this.port, () => {
          this.ready = true;
          console.log(`[WebhookAdapter:${this.id}] Listening on port ${this.port}`);
          resolve();
        });

        this.server.on('error', (err: Error) => {
          this.emitError(err);
          if (!this.ready) reject(err);
        });
      } catch (err) {
        reject(err);
      }
    });
  }

  async stop(): Promise<void> {
    this.ready = false;
    if (this.server) {
      return new Promise((resolve) => {
        this.server!.close(() => {
          this.server = null;
          resolve();
        });
      });
    }
  }

  async send(message: OutgoingMessage): Promise<boolean> {
    // If target is a known outbound target key, resolve it
    const url = this.outboundTargets.get(message.target) || message.target;

    if (!url || (!url.startsWith('http://') && !url.startsWith('https://'))) {
      this.emitError(
        new GatewayError(
          `WebhookAdapter "${this.id}": No valid target URL for "${message.target}"`,
          'WEBHOOK_INVALID_TARGET',
          { platform: this.id },
        ),
      );
      return false;
    }

    try {
      this.rateLimiter.consume(url);

      const body = JSON.stringify({
        text: message.text,
        format: message.format ?? 'text',
        replyTo: message.replyTo,
        attachments: message.attachments?.map((a) => ({
          type: a.type,
          name: a.name,
          // For Buffer data, base64-encode it
          data: a.data instanceof Buffer ? a.data.toString('base64') : a.data,
        })),
        timestamp: new Date().toISOString(),
      });

      const controller = new AbortController();
      const timeout = setTimeout(() => controller.abort(), 15_000);

      const response = await fetch(url, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'User-Agent': 'ALIEN-MessagingGateway/1.0',
          ...(this.webhookSecret ? { 'X-Webhook-Secret': this.webhookSecret } : {}),
        },
        body,
        signal: controller.signal,
      });

      clearTimeout(timeout);
      return response.ok;
    } catch (err) {
      if (err instanceof GatewayError) throw err;
      this.emitError(err as Error);
      return false;
    }
  }

  isConnected(): boolean {
    return this.ready && this.server !== null;
  }

  /**
   * Register a new outbound webhook target at runtime.
   * Returns the previous URL for that key, if any.
   */
  registerOutboundTarget(key: string, url: string): string | undefined {
    const prev = this.outboundTargets.get(key);
    this.outboundTargets.set(key, url);
    return prev;
  }

  /**
   * Remove a registered outbound target.
   */
  unregisterOutboundTarget(key: string): boolean {
    return this.outboundTargets.delete(key);
  }

  /** List all registered outbound targets (keys only). */
  listOutboundTargets(): string[] {
    return Array.from(this.outboundTargets.keys());
  }

  // ── Private HTTP handling ──

  private async handleRequest(req: IncomingMessage, res: ServerResponse): Promise<void> {
    this.setCorsHeaders(res);

    if (req.method === 'OPTIONS') {
      res.writeHead(204);
      res.end();
      return;
    }

    // GET /health → health check
    if (req.method === 'GET' && req.url === '/health') {
      res.writeHead(200, { 'Content-Type': 'application/json' });
      res.end(
        JSON.stringify({
          status: 'ok',
          adapter: this.id,
          uptime: process.uptime(),
          outboundTargets: this.outboundTargets.size,
        }),
      );
      return;
    }

    // POST /webhook/:platform → receive ingress message
    const webhookMatch = req.url?.match(/^\/webhook\/([a-zA-Z0-9_-]+)$/);
    if (req.method === 'POST' && webhookMatch) {
      const platformName = webhookMatch[1];
      await this.handleWebhookPost(req, res, platformName);
      return;
    }

    // POST /webhook/ (no platform) → use "webhook" as default
    if (req.method === 'POST' && (req.url === '/webhook' || req.url === '/webhook/')) {
      await this.handleWebhookPost(req, res, 'webhook');
      return;
    }

    res.writeHead(404, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ error: 'Not found. Use POST /webhook/:platform or GET /health' }));
  }

  private async handleWebhookPost(
    req: IncomingMessage,
    res: ServerResponse,
    platformName: string,
  ): Promise<void> {
    try {
      // Validate webhook secret if configured
      if (this.webhookSecret) {
        const headerSecret = this.getHeader(req, 'x-webhook-secret');
        if (headerSecret !== this.webhookSecret) {
          res.writeHead(401, { 'Content-Type': 'application/json' });
          res.end(JSON.stringify({ error: 'Invalid or missing X-Webhook-Secret' }));
          return;
        }
      }

      const body = await this.readBody(req);
      const payload = body as WebhookPayload;

      if (!payload.text) {
        res.writeHead(400, { 'Content-Type': 'application/json' });
        res.end(
          JSON.stringify({
            error: 'Missing required field: text',
            hint: 'Send a JSON body with at least a "text" field.',
          }),
        );
        return;
      }

      const event: MessageEvent = {
        id: payload.id ?? `wh_${Date.now()}_${Math.random().toString(36).slice(2, 10)}`,
        platform: platformName,
        channelId: payload.channelId ?? 'default',
        userId: payload.userId ?? 'webhook',
        username: payload.username ?? `${platformName}-webhook`,
        text: payload.text,
        timestamp: new Date().toISOString(),
        attachments: payload.attachments,
        replyTo: payload.replyTo,
        isCommand: payload.text.startsWith('/'),
      };

      this.emitMessage(event);

      res.writeHead(200, { 'Content-Type': 'application/json' });
      res.end(JSON.stringify({ status: 'accepted', eventId: event.id }));
    } catch (err) {
      res.writeHead(400, { 'Content-Type': 'application/json' });
      res.end(JSON.stringify({ error: (err as Error).message }));
    }
  }

  private readBody(req: IncomingMessage): Promise<unknown> {
    return new Promise((resolve, reject) => {
      const chunks: Buffer[] = [];
      req.on('data', (chunk: Buffer) => chunks.push(chunk));
      req.on('end', () => {
        const raw = Buffer.concat(chunks).toString('utf-8');
        if (!raw) {
          reject(new Error('Empty request body'));
          return;
        }
        try {
          resolve(JSON.parse(raw));
        } catch {
          reject(new Error('Invalid JSON in request body'));
        }
      });
      req.on('error', reject);
    });
  }

  private getHeader(req: IncomingMessage, name: string): string | undefined {
    const value = req.headers[name];
    if (Array.isArray(value)) return value[0];
    return value;
  }

  private setCorsHeaders(res: ServerResponse): void {
    res.setHeader('Access-Control-Allow-Origin', '*');
    res.setHeader('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
    res.setHeader('Access-Control-Allow-Headers', 'Content-Type, X-Webhook-Secret');
  }
}
