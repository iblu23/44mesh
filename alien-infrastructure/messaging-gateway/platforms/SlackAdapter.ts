/**
 * SlackAdapter — Slack bot / app platform connector
 *
 * Uses the @slack/bolt library to listen for events over Socket Mode
 * or HTTP, respond in threads, and support interactive components.
 *
 * @module messaging-gateway/platforms/SlackAdapter
 */

import type { PlatformConfig, MessageEvent, OutgoingMessage } from '../contracts/interfaces';
import { PlatformAdapter, RateLimiter } from '../core/PlatformAdapter';

export class SlackAdapter extends PlatformAdapter {
  readonly type = 'slack' as const;
  readonly id: string;
  private token: string = '';
  private signingSecret: string = '';
  private app: SlackApp | null = null;
  private ready = false;

  constructor(id: string) {
    super();
    this.id = id;
    this.rateLimiter = new RateLimiter({ maxTokens: 100, windowMs: 60_000 });
  }

  async initialize(config: PlatformConfig): Promise<void> {
    this.token = config.token || process.env.SLACK_BOT_TOKEN || '';
    this.signingSecret = config.config?.signingSecret as string || process.env.SLACK_SIGNING_SECRET || '';

    if (!this.token) {
      throw new Error(`SlackAdapter "${this.id}": SLACK_BOT_TOKEN is required`);
    }
    if (!this.signingSecret) {
      throw new Error(`SlackAdapter "${this.id}": SLACK_SIGNING_SECRET is required`);
    }
  }

  async start(): Promise<void> {
    try {
      const { App } = await import('@slack/bolt');

      const app = new App({
        token: this.token,
        signingSecret: this.signingSecret,
        socketMode: true,
      });

      this.app = new SlackAppWrapper(app);

      app.message(async ({ message }) => {
        const msg = message as {
          type: string;
          text?: string;
          user: string;
          channel: string;
          ts: string;
          thread_ts?: string;
          files?: Array<{ mimetype: string; url_private: string; name?: string }>;
        };

        if (msg.type !== 'message' || !msg.text) return;
        if (msg.subtype === 'bot_message') return;

        const event: MessageEvent = {
          id: msg.ts,
          platform: 'slack',
          channelId: msg.channel,
          userId: msg.user,
          username: undefined, // Slack user info requires additional API call
          text: msg.text,
          timestamp: new Date(parseFloat(msg.ts) * 1000).toISOString(),
          attachments: msg.files?.map((f) => ({
            type: f.mimetype,
            url: f.url_private,
            name: f.name,
          })),
          replyTo: msg.thread_ts,
          isCommand: msg.text.startsWith('/'),
        };

        this.emitMessage(event);
      });

      app.error((err: Error) => {
        this.emitError(err);
      });

      await app.start();
      this.ready = true;
      console.log(`[SlackAdapter:${this.id}] Started in socket mode`);
    } catch (err) {
      this.ready = false;
      throw new Error(
        `SlackAdapter "${this.id}" failed to start: ${(err as Error).message}`,
      );
    }
  }

  async stop(): Promise<void> {
    this.ready = false;
    if (this.app) {
      try {
        await this.app.stop();
      } catch {
        // Ignore shutdown errors
      }
      this.app = null;
    }
  }

  async send(message: OutgoingMessage): Promise<boolean> {
    if (!this.app || !this.ready) return false;

    try {
      const payload: Record<string, unknown> = {
        channel: message.target,
        text: message.text,
      };

      if (message.replyTo) {
        payload.thread_ts = message.replyTo;
      }

      if (message.format === 'markdown') {
        // Slack uses mrkdwn — send as-is
        payload.mrkdwn = true;
      }

      await this.app.sendMessage(payload);
      return true;
    } catch (err) {
      this.emitError(err as Error);
      return false;
    }
  }

  isConnected(): boolean {
    return this.ready && this.app !== null;
  }
}

// ──────────────────────── Minimal @slack/bolt wrapper ────────────────────────

class SlackAppWrapper {
  private app: { stop: () => Promise<void> } | null = null;
  private client: { chat: { postMessage: (p: Record<string, unknown>) => Promise<unknown> } } | null = null;

  constructor(app: { stop: () => Promise<void>; client: { chat: { postMessage: (p: Record<string, unknown>) => Promise<unknown> } } }) {
    this.app = app;
    this.client = app.client;
  }

  async stop(): Promise<void> {
    if (this.app) {
      await this.app.stop();
      this.app = null;
      this.client = null;
    }
  }

  async sendMessage(payload: Record<string, unknown>): Promise<void> {
    if (!this.client) throw new Error('Slack client not available');
    await this.client.chat.postMessage(payload);
  }
}
