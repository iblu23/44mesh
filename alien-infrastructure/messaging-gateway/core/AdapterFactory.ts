/**
 * AdapterFactory — Platform adapter resolver
 *
 * Maps `PlatformType` discriminators to concrete `PlatformAdapter`
 * instances.  Each new platform adapter must be registered here so
 * the gateway can discover it without a central service locator.
 *
 * @module messaging-gateway/core/AdapterFactory
 */

import type { PlatformType } from '../contracts/interfaces';
import { PlatformAdapter } from './PlatformAdapter';
import { TelegramAdapter } from '../platforms/TelegramAdapter';
import { DiscordAdapter } from '../platforms/DiscordAdapter';
import { SlackAdapter } from '../platforms/SlackAdapter';
import { WebhookAdapter } from '../platforms/WebhookAdapter';
import { ApiServerAdapter } from '../platforms/ApiServerAdapter';

/**
 * Resolve a `PlatformType` to a concrete adapter instance.
 *
 * Each entry is a first-class implementation.  Platforms that are
 * recognised but not yet implemented return a stub that logs a
 * warning on any lifecycle call.
 */
export function createAdapter(type: PlatformType, id: string): PlatformAdapter {
  switch (type) {
    case 'telegram':
      return new TelegramAdapter(id);
    case 'discord':
      return new DiscordAdapter(id);
    case 'slack':
      return new SlackAdapter(id);
    case 'webhook':
      return new WebhookAdapter(id);
    case 'api_server':
      return new ApiServerAdapter(id);
    case 'whatsapp':
      return new StubAdapter(type, id, 'WhatsApp adapter not yet implemented');
    case 'signal':
      return new StubAdapter(type, id, 'Signal adapter not yet implemented');
    case 'matrix':
      return new StubAdapter(type, id, 'Matrix adapter not yet implemented');
    case 'email':
      return new StubAdapter(type, id, 'Email adapter not yet implemented');
    case 'sms':
      return new StubAdapter(type, id, 'SMS adapter not yet implemented');
    default: {
      const exhaustive: never = type;
      throw new Error(`Unsupported platform type: ${exhaustive as string}`);
    }
  }
}

// ──────────────────────── Stub for unimplemented platforms ────────────────────────

class StubAdapter extends PlatformAdapter {
  readonly type: PlatformType;
  readonly id: string;
  private readonly message: string;
  private connected = false;

  constructor(type: PlatformType, id: string, message: string) {
    super();
    this.type = type;
    this.id = id;
    this.message = message;
  }

  async initialize(_config: import('../contracts/interfaces').PlatformConfig): Promise<void> {
    console.warn(`[StubAdapter:${this.id}] ${this.message}`);
  }

  async start(): Promise<void> {
    this.connected = true;
  }

  async stop(): Promise<void> {
    this.connected = false;
  }

  async send(_message: import('../contracts/interfaces').OutgoingMessage): Promise<boolean> {
    console.warn(`[StubAdapter:${this.id}] ${this.message} — cannot send`);
    return false;
  }

  isConnected(): boolean {
    return this.connected;
  }
}
