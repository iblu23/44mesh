/**
 * ApiServerAdapter — REST API server platform connector
 *
 * Exposes a lightweight HTTP server that lets external services push
 * messages into the gateway via POST /api/v1/messages and receive
 * responses.  This is useful for custom integrations, webhook relays,
 * and programmatic access.
 *
 * @module messaging-gateway/platforms/ApiServerAdapter
 */

import { createServer, type IncomingMessage, type ServerResponse } from 'node:http';
import type { PlatformConfig, MessageEvent, OutgoingMessage } from '../contracts/interfaces';
import { PlatformAdapter, RateLimiter } from '../core/PlatformAdapter';

export class ApiServerAdapter extends PlatformAdapter {
  readonly type = 'api_server' as const;
  readonly id: string;

  private server: ReturnType<typeof createServer> | null = null;
  private port: number;
  private apiKey: string = '';
  private ready = false;

  constructor(id: string) {
    super();
    this.id = id;
    this.port = 9091;
    this.rateLimiter = new RateLimiter({ maxTokens: 200, windowMs: 60_000 });
  }

  async initialize(config: PlatformConfig): Promise<void> {
    this.port = (config.config?.port as number) ?? 9091;
    this.apiKey = config.token || process.env.API_SERVER_KEY || '';

    if (!this.apiKey) {
      console.warn(
        `[ApiServerAdapter:${this.id}] No API key configured; all requests will be accepted. ` +
          'Set API_SERVER_KEY or provide token in config.',
      );
    }
  }

  async start(): Promise<void> {
    return new Promise((resolve, reject) => {
      try {
        this.server = createServer((req, res) => this.handleRequest(req, res));

        this.server.listen(this.port, () => {
          this.ready = true;
          console.log(`[ApiServerAdapter:${this.id}] Listening on port ${this.port}`);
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
    // The API server adapter is primarily an *ingress* adapter.
    // Outbound messages are sent as HTTP POST to message.target.
    if (!message.target) return false;

    try {
      const url = new URL(message.target);
      const controller = new AbortController();
      const timeout = setTimeout(() => controller.abort(), 10_000);

      const body = JSON.stringify({
        text: message.text,
        format: message.format ?? 'text',
        replyTo: message.replyTo,
        attachments: message.attachments?.map((a) => ({
          type: a.type,
          name: a.name,
          data: a.data instanceof Buffer ? a.data.toString('base64') : a.data,
        })),
      });

      const response = await fetch(url.toString(), {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          ...(this.apiKey ? { Authorization: `Bearer ${this.apiKey}` } : {}),
        },
        body,
        signal: controller.signal,
      });

      clearTimeout(timeout);
      return response.ok;
    } catch (err) {
      this.emitError(err as Error);
      return false;
    }
  }

  isConnected(): boolean {
    return this.ready && this.server !== null;
  }

  // ── Private HTTP handling ──

  private async handleRequest(req: IncomingMessage, res: ServerResponse): Promise<void> {
    this.setCorsHeaders(res);

    // Handle CORS preflight
    if (req.method === 'OPTIONS') {
      res.writeHead(204);
      res.end();
      return;
    }

    // Health check
    if (req.method === 'GET' && req.url === '/health') {
      res.writeHead(200, { 'Content-Type': 'application/json' });
      res.end(JSON.stringify({ status: 'ok', adapter: this.id }));
      return;
    }

    // POST /api/v1/messages — receive incoming messages
    if (req.method === 'POST' && req.url === '/api/v1/messages') {
      await this.handleIncomingMessage(req, res);
      return;
    }

    // POST /api/v1/webhook/:channel — webhook-style ingress
    if (req.method === 'POST' && req.url?.startsWith('/api/v1/webhook/')) {
      await this.handleWebhookIngress(req, res);
      return;
    }

    // Not found
    res.writeHead(404, { 'Content-Type': 'application/json' });
    res.end(JSON.stringify({ error: 'Not found' }));
  }

  private async handleIncomingMessage(req: IncomingMessage, res: ServerResponse): Promise<void> {
    try {
      const body = await this.readBody(req);

      // Validate API key
      if (this.apiKey) {
        const auth = req.headers.authorization;
        if (!auth || auth !== `Bearer ${this.apiKey}`) {
          res.writeHead(401, { 'Content-Type': 'application/json' });
          res.end(JSON.stringify({ error: 'Unauthorized' }));
          return;
        }
      }

      const data = body as {
        channelId?: string;
        userId?: string;
        text?: string;
        username?: string;
      };

      if (!data.channelId || !data.userId || !data.text) {
        res.writeHead(400, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({ error: 'Missing required fields: channelId, userId, text' }));
        return;
      }

      const event: MessageEvent = {
        id: `api_${Date.now()}_${Math.random().toString(36).slice(2, 10)}`,
        platform: 'api_server',
        channelId: data.channelId,
        userId: data.userId,
        username: data.username,
        text: data.text,
        timestamp: new Date().toISOString(),
        isCommand: data.text.startsWith('/'),
      };

      this.emitMessage(event);

      res.writeHead(200, { 'Content-Type': 'application/json' });
      res.end(JSON.stringify({ status: 'accepted', eventId: event.id }));
    } catch (err) {
      res.writeHead(400, { 'Content-Type': 'application/json' });
      res.end(JSON.stringify({ error: (err as Error).message }));
    }
  }

  private async handleWebhookIngress(req: IncomingMessage, res: ServerResponse): Promise<void> {
    try {
      const channelId = req.url!.replace('/api/v1/webhook/', '');
      const body = await this.readBody(req);

      const data = body as {
        userId?: string;
        text?: string;
        username?: string;
      };

      if (!data.text) {
        res.writeHead(400, { 'Content-Type': 'application/json' });
        res.end(JSON.stringify({ error: 'Missing required field: text' }));
        return;
      }

      const event: MessageEvent = {
        id: `wh_${Date.now()}_${Math.random().toString(36).slice(2, 10)}`,
        platform: 'api_server',
        channelId,
        userId: data.userId ?? 'webhook',
        username: data.username ?? 'Webhook',
        text: data.text,
        timestamp: new Date().toISOString(),
        isCommand: data.text.startsWith('/'),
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
        try {
          resolve(JSON.parse(raw));
        } catch {
          reject(new Error('Invalid JSON body'));
        }
      });
      req.on('error', reject);
    });
  }

  private setCorsHeaders(res: ServerResponse): void {
    res.setHeader('Access-Control-Allow-Origin', '*');
    res.setHeader('Access-Control-Allow-Methods', 'GET, POST, OPTIONS');
    res.setHeader('Access-Control-Allow-Headers', 'Content-Type, Authorization');
  }
}
