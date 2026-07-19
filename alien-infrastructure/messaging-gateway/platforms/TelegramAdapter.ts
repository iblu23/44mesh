/**
 * TelegramAdapter — Telegram Bot API platform connector
 *
 * Uses polling (or webhook when WEBHOOK_URL is set) to receive
 * updates from the Telegram Bot API.  Supports formatted messages,
 * reply chains, document/image attachments, and rate-limit back-off.
 *
 * @module messaging-gateway/platforms/TelegramAdapter
 */

import type { PlatformConfig, MessageEvent, OutgoingMessage, GatewayError } from '../contracts/interfaces';
import { PlatformAdapter, RateLimiter } from '../core/PlatformAdapter';

interface TelegramUpdate {
  update_id: number;
  message?: TelegramMessage;
  edited_message?: TelegramMessage;
  callback_query?: {
    id: string;
    from: TelegramUser;
    message?: TelegramMessage;
    data?: string;
  };
}

interface TelegramMessage {
  message_id: number;
  from?: TelegramUser;
  chat: TelegramChat;
  date: number;
  text?: string;
  reply_to_message?: { message_id: number };
  entities?: Array<{ type: string; offset: number; length: number }>;
  document?: { file_id: string; file_name?: string; mime_type?: string };
  photo?: Array<{ file_id: string; file_unique_id: string }>;
}

interface TelegramUser {
  id: number;
  is_bot: boolean;
  first_name: string;
  last_name?: string;
  username?: string;
}

interface TelegramChat {
  id: number;
  type: 'private' | 'group' | 'supergroup' | 'channel';
  title?: string;
  username?: string;
}

interface TelegramBotInfo {
  ok: boolean;
  result: { id: number; first_name: string; username: string };
}

export class TelegramAdapter extends PlatformAdapter {
  readonly type = 'telegram' as const;
  readonly id: string;

  private token: string = '';
  private botInfo: TelegramBotInfo['result'] | null = null;
  private polling = false;
  private pollTimer: ReturnType<typeof setTimeout> | null = null;
  private lastUpdateId = 0;
  private webhookUrl?: string;
  private baseApiUrl: string;
  private ready = false;

  constructor(id: string) {
    super();
    this.id = id;
    this.baseApiUrl = 'https://api.telegram.org/bot';
    this.rateLimiter = new RateLimiter({ maxTokens: 30, windowMs: 60_000 });
  }

  async initialize(config: PlatformConfig): Promise<void> {
    this.token = config.token || process.env.TELEGRAM_BOT_TOKEN || '';
    if (!this.token) {
      throw new Error(
        `TelegramAdapter "${this.id}": TELEGRAM_BOT_TOKEN is required. ` +
          'Set it in PlatformConfig.token or the TELEGRAM_BOT_TOKEN environment variable.',
      );
    }

    this.webhookUrl = (config.config?.webhookUrl as string) || process.env.TELEGRAM_WEBHOOK_URL;
    this.baseApiUrl = `https://api.telegram.org/bot${this.token}`;

    // Validate token by calling getMe
    const me = await this.apiCall<TelegramBotInfo>('getMe');
    if (!me.ok) {
      throw new Error(
        `TelegramAdapter "${this.id}": Token validation failed — ` +
          'the bot token is invalid or the API is unreachable.',
      );
    }
    this.botInfo = me.result;
    console.log(
      `[TelegramAdapter:${this.id}] Authenticated as @${me.result.username} (ID ${me.result.id})`,
    );
  }

  async start(): Promise<void> {
    if (this.webhookUrl) {
      await this.setWebhook(this.webhookUrl);
    } else {
      // Delete any existing webhook before starting polling
      await this.apiCall('deleteWebhook', { drop_pending_updates: true });
      this.startPolling();
    }
    this.ready = true;
  }

  async stop(): Promise<void> {
    this.ready = false;
    this.polling = false;

    if (this.pollTimer) {
      clearTimeout(this.pollTimer);
      this.pollTimer = null;
    }

    // Optionally remove webhook if we set one
    if (this.webhookUrl) {
      try {
        await this.apiCall('deleteWebhook');
      } catch {
        // Best-effort
      }
    }

    console.log(`[TelegramAdapter:${this.id}] Stopped`);
  }

  async send(message: OutgoingMessage): Promise<boolean> {
    if (!this.ready || !this.botInfo) return false;

    try {
      const chatId = message.target;
      const payload: Record<string, unknown> = {
        chat_id: chatId,
        text: message.text,
      };

      // Parse mode
      if (message.format === 'markdown') {
        payload.parse_mode = 'MarkdownV2';
        // Escape special characters for MarkdownV2
        payload.text = this.escapeMarkdown(message.text);
      } else if (message.format === 'html') {
        payload.parse_mode = 'HTML';
      }

      // Reply-to
      if (message.replyTo) {
        payload.reply_to_message_id = parseInt(message.replyTo, 10);
      }

      // Rate-limit check per chat
      this.rateLimiter.consume(chatId);

      if (message.attachments && message.attachments.length > 0) {
        return this.sendWithAttachment(chatId, message);
      }

      const result = await this.apiCall<{ ok: boolean }>('sendMessage', payload);
      return result.ok;
    } catch (err) {
      if (err instanceof GatewayError) throw err;
      this.emitError(err as Error);
      return false;
    }
  }

  isConnected(): boolean {
    return this.ready && this.botInfo !== null;
  }

  /** Return the bot display name for diagnostic purposes. */
  getBotUsername(): string | null {
    return this.botInfo?.username ?? null;
  }

  // ── Polling loop ──

  private async startPolling(): Promise<void> {
    this.polling = true;
    await this.pollLoop();
  }

  private async pollLoop(): Promise<void> {
    if (!this.polling) return;

    try {
      const response = await this.apiCall<{
        ok: boolean;
        result: TelegramUpdate[];
      }>('getUpdates', {
        offset: this.lastUpdateId + 1,
        timeout: 30,
        allowed_updates: ['message', 'edited_message', 'callback_query'],
      });

      if (response.ok && Array.isArray(response.result)) {
        for (const update of response.result) {
          this.lastUpdateId = update.update_id;
          this.processUpdate(update);
        }
      }
    } catch (err) {
      this.emitError(err as Error);
    }

    // Schedule next poll with a small delay to avoid tight loops
    if (this.polling) {
      this.pollTimer = setTimeout(() => void this.pollLoop(), 300);
    }
  }

  private processUpdate(update: TelegramUpdate): void {
    const msg = update.message || update.edited_message;
    if (!msg || !msg.from || msg.from.is_bot) return;

    const event: MessageEvent = {
      id: `${msg.chat.id}_${msg.message_id}`,
      platform: 'telegram',
      channelId: String(msg.chat.id),
      userId: String(msg.from.id),
      username: msg.from.username || msg.from.first_name,
      text: msg.text ?? '',
      timestamp: new Date(msg.date * 1000).toISOString(),
      replyTo: msg.reply_to_message
        ? String(msg.reply_to_message.message_id)
        : undefined,
      isCommand: (msg.text ?? '').startsWith('/'),
    };

    // Handle photo attachments
    if (msg.photo && msg.photo.length > 0) {
      const largest = msg.photo[msg.photo.length - 1];
      event.attachments = [
        {
          type: 'image/jpeg',
          url: `https://api.telegram.org/file/bot${this.token}/${largest.file_id}`,
          name: `photo_${largest.file_id}.jpg`,
        },
      ];
    }

    // Handle document attachments
    if (msg.document) {
      event.attachments = [
        {
          type: msg.document.mime_type ?? 'application/octet-stream',
          url: `https://api.telegram.org/file/bot${this.token}/${msg.document.file_id}`,
          name: msg.document.file_name,
        },
      ];
    }

    this.emitMessage(event);
  }

  // ── Webhook management ──

  private async setWebhook(url: string): Promise<void> {
    await this.apiCall('setWebhook', { url });
    console.log(`[TelegramAdapter:${this.id}] Webhook set to ${url}`);
  }

  // ── Attachment sending ──

  private async sendWithAttachment(
    chatId: string,
    message: OutgoingMessage,
  ): Promise<boolean> {
    for (const attachment of message.attachments!) {
      try {
        // For string-encoded attachments, assume they are URLs
        if (typeof attachment.data === 'string' && attachment.data.startsWith('http')) {
          const result = await this.apiCall<{ ok: boolean }>('sendDocument', {
            chat_id: chatId,
            document: attachment.data,
            caption: message.text,
            parse_mode: message.format === 'markdown' ? 'MarkdownV2' : 'HTML',
          });
          if (!result.ok) return false;
        } else {
          // For Buffer data, send as multipart
          await this.sendMultipart(chatId, attachment.data as Buffer, attachment.name, message);
        }
      } catch (err) {
        this.emitError(err as Error);
        return false;
      }
    }
    return true;
  }

  private async sendMultipart(
    chatId: string,
    data: Buffer,
    filename: string,
    message: OutgoingMessage,
  ): Promise<boolean> {
    // Build multipart form data manually
    const boundary = `boundary_${Date.now()}_${Math.random().toString(36).slice(2)}`;
    const encoder = new TextEncoder();
    const parts: Uint8Array[] = [];

    // Document field
    parts.push(
      encoder.encode(`--${boundary}\r\n`),
      encoder.encode(
        `Content-Disposition: form-data; name="document"; filename="${filename}"\r\n` +
          'Content-Type: application/octet-stream\r\n\r\n',
      ),
      new Uint8Array(data),
      encoder.encode('\r\n'),
    );

    // Caption
    if (message.text) {
      parts.push(
        encoder.encode(`--${boundary}\r\n`),
        encoder.encode('Content-Disposition: form-data; name="caption"\r\n\r\n'),
        encoder.encode(message.text),
        encoder.encode('\r\n'),
      );
    }

    parts.push(encoder.encode(`--${boundary}--\r\n`));

    const body = new Blob(parts);

    try {
      const response = await fetch(`${this.baseApiUrl}/sendDocument`, {
        method: 'POST',
        headers: {
          'Content-Type': `multipart/form-data; boundary=${boundary}`,
        },
        body,
      });

      const json = (await response.json()) as { ok: boolean };
      return json.ok;
    } catch (err) {
      this.emitError(err as Error);
      return false;
    }
  }

  // ── API helper ──

  private async apiCall<T>(method: string, payload?: Record<string, unknown>): Promise<T> {
    const url = `${this.baseApiUrl}/${method}`;

    const response = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: payload ? JSON.stringify(payload) : undefined,
    });

    if (!response.ok) {
      const errorBody = await response.text().catch(() => '');
      throw new GatewayError(
        `Telegram API ${method} returned ${response.status}: ${errorBody}`,
        'TELEGRAM_API_ERROR',
        { platform: this.id, recoverable: response.status >= 500 },
      );
    }

    return response.json() as Promise<T>;
  }

  // ── Markdown escaping ──

  /**
   * Telegram MarkdownV2 requires escaping of certain characters.
   * See https://core.telegram.org/bots/api#markdownv2-style
   */
  private escapeMarkdown(text: string): string {
    return text.replace(/[_*[\]()~`>#+\-=|{}.!\\]/g, '\\$&');
  }
}
