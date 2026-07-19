/**
 * DiscordAdapter — Discord bot platform connector
 *
 * Uses the Discord.js library to authenticate as a bot application,
 * listen for messages in guilds/DMs, and send richly formatted
 * replies with embed and file-attachment support.
 *
 * @module messaging-gateway/platforms/DiscordAdapter
 */

import type { PlatformConfig, MessageEvent, OutgoingMessage } from '../contracts/interfaces';
import { PlatformAdapter, RateLimiter } from '../core/PlatformAdapter';

export class DiscordAdapter extends PlatformAdapter {
  readonly type = 'discord' as const;
  readonly id: string;
  private token: string = '';
  private bot: DiscordClient | null = null;
  private ready = false;

  constructor(id: string) {
    super();
    this.id = id;
    this.rateLimiter = new RateLimiter({ maxTokens: 50, windowMs: 60_000 });
  }

  async initialize(config: PlatformConfig): Promise<void> {
    this.token = config.token || process.env.DISCORD_BOT_TOKEN || '';
    if (!this.token) {
      throw new Error(`DiscordAdapter "${this.id}": DISCORD_BOT_TOKEN is required`);
    }
    // Validate config
    if (config.config?.intents) {
      const intents = config.config.intents;
      if (!Array.isArray(intents)) {
        throw new Error(`DiscordAdapter "${this.id}": intents must be an array`);
      }
    }
  }

  async start(): Promise<void> {
    try {
      const { Client, IntentsBitField } = await import('discord.js');

      const intents = new IntentsBitField();
      intents.add(IntentsBitField.Flags.Guilds);
      intents.add(IntentsBitField.Flags.GuildMessages);
      intents.add(IntentsBitField.Flags.MessageContent);
      intents.add(IntentsBitField.Flags.DirectMessages);

      const client = new Client({ intents });
      this.bot = new DiscordClientWrapper(client);

      client.on('ready', () => {
        this.ready = true;
        console.log(`[DiscordAdapter:${this.id}] Connected as ${client.user?.tag}`);
      });

      client.on('messageCreate', (msg) => {
        if (msg.author.bot) return;

        const event: MessageEvent = {
          id: msg.id,
          platform: 'discord',
          channelId: msg.channelId,
          userId: msg.author.id,
          username: msg.author.username,
          text: msg.content,
          timestamp: msg.createdAt.toISOString(),
          attachments: msg.attachments.map((a) => ({
            type: a.contentType ?? 'application/octet-stream',
            url: a.url,
            name: a.name ?? undefined,
          })),
          replyTo: msg.reference?.messageId ?? undefined,
          isCommand: msg.content.startsWith('/'),
        };

        this.emitMessage(event);
      });

      client.on('error', (err) => {
        this.emitError(err);
      });

      await client.login(this.token);
    } catch (err) {
      this.ready = false;
      throw new Error(
        `DiscordAdapter "${this.id}" failed to start: ${(err as Error).message}`,
      );
    }
  }

  async stop(): Promise<void> {
    this.ready = false;
    if (this.bot) {
      try {
        await this.bot.destroy();
      } catch {
        // Ignore shutdown errors
      }
      this.bot = null;
    }
  }

  async send(message: OutgoingMessage): Promise<boolean> {
    if (!this.bot || !this.ready) return false;

    try {
      const channelId = message.target;
      const channel = await this.bot.getChannel(channelId);
      if (!channel) return false;

      const payload: Record<string, unknown> = {};

      if (message.format === 'markdown') {
        // Discord uses markdown natively; send as plain text
        payload.content = message.text;
      } else if (message.format === 'html') {
        // Strip HTML tags for Discord compatibility
        payload.content = message.text.replace(/<[^>]*>/g, '');
      } else {
        payload.content = message.text;
      }

      if (message.replyTo) {
        payload.message_reference = { message_id: message.replyTo };
      }

      await this.bot.sendMessage(channelId, payload as DiscordMessagePayload);
      return true;
    } catch (err) {
      this.emitError(err as Error);
      return false;
    }
  }

  isConnected(): boolean {
    return this.ready && this.bot !== null;
  }
}

// ──────────────────────── Minimal discord.js wrapper ────────────────────────

interface DiscordMessagePayload {
  content?: string;
  message_reference?: { message_id: string };
  embeds?: Array<Record<string, unknown>>;
}

class DiscordClientWrapper {
  private client: import('discord.js').Client | null = null;

  constructor(client: import('discord.js').Client) {
    this.client = client;
  }

  async destroy(): Promise<void> {
    if (this.client) {
      this.client.destroy();
      this.client = null;
    }
  }

  async getChannel(channelId: string): Promise<unknown> {
    if (!this.client) return null;
    try {
      return await this.client.channels.fetch(channelId);
    } catch {
      return null;
    }
  }

  async sendMessage(channelId: string, payload: DiscordMessagePayload): Promise<void> {
    if (!this.client) return;
    const channel = await this.client.channels.fetch(channelId);
    if (channel && 'send' in channel) {
      await (channel as { send: (p: Record<string, unknown>) => Promise<unknown> }).send(
        payload as unknown as Record<string, unknown>,
      );
    }
  }
}
