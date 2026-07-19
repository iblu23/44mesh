// ─── WebhookStore — Persistent CRUD for WebhookSubscription records ────────
// File-based JSON store mirroring the JobStore pattern.
// Manages both subscription metadata and webhook event log.

import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname } from 'node:path';
import { randomUUID, createHmac } from 'node:crypto';
import type {
  WebhookSubscription,
  JobResult,
  EventPayload,
  StoreEntry,
} from '../contracts/interfaces';

interface SubscriptionRecord extends StoreEntry<WebhookSubscription> {
  type: 'webhook_subscription';
}

interface WebhookEventRecord {
  key: string;
  subscriptionId: string;
  event: string;
  payload: string;
  processed: boolean;
  result?: JobResult;
  receivedAt: string;
}

interface StoreSchema {
  version: number;
  subscriptions: SubscriptionRecord[];
  events: WebhookEventRecord[];
}

const CURRENT_VERSION = 1;

export class WebhookStore {
  private dbPath: string;
  private cache: StoreSchema | null = null;
  private initialized = false;

  constructor(dbPath?: string) {
    this.dbPath = dbPath || '.hermes/webhook-store.db.json';
  }

  async initialize(): Promise<void> {
    if (this.initialized) return;

    const dir = dirname(this.dbPath);
    if (!existsSync(dir)) {
      mkdirSync(dir, { recursive: true });
    }

    if (existsSync(this.dbPath)) {
      try {
        const raw = readFileSync(this.dbPath, 'utf-8');
        this.cache = JSON.parse(raw) as StoreSchema;
        if (!this.cache?.subscriptions || !Array.isArray(this.cache.subscriptions)) {
          throw new Error('Invalid store schema');
        }
        if (!Array.isArray(this.cache.events)) {
          this.cache.events = [];
        }
      } catch {
        this.cache = { version: CURRENT_VERSION, subscriptions: [], events: [] };
        this.flush();
      }
    } else {
      this.cache = { version: CURRENT_VERSION, subscriptions: [], events: [] };
      this.flush();
    }

    this.initialized = true;
  }

  private flush(): void {
    if (!this.cache) return;
    writeFileSync(this.dbPath, JSON.stringify(this.cache, null, 2), 'utf-8');
  }

  private assertInitialized(): void {
    if (!this.initialized || !this.cache) {
      throw new Error('WebhookStore not initialized. Call initialize() first.');
    }
  }

  async createSubscription(sub: WebhookSubscription): Promise<string> {
    this.assertInitialized();
    const id = sub.id || randomUUID();
    const now = new Date().toISOString();

    const record: SubscriptionRecord = {
      key: id,
      type: 'webhook_subscription',
      data: {
        ...sub,
        id,
        createdAt: now,
      },
      createdAt: now,
      updatedAt: now,
    };

    this.cache!.subscriptions.push(record);
    this.flush();
    return id;
  }

  async updateSubscription(sub: WebhookSubscription): Promise<void> {
    this.assertInitialized();
    const idx = this.cache!.subscriptions.findIndex((r) => r.key === sub.id);
    if (idx === -1) {
      throw new Error(`Subscription not found: ${sub.id}`);
    }

    this.cache!.subscriptions[idx].data = {
      ...this.cache!.subscriptions[idx].data,
      ...sub,
    };
    this.cache!.subscriptions[idx].updatedAt = new Date().toISOString();
    this.flush();
  }

  async deleteSubscription(id: string): Promise<void> {
    this.assertInitialized();
    const before = this.cache!.subscriptions.length;
    this.cache!.subscriptions = this.cache!.subscriptions.filter((r) => r.key !== id);
    if (this.cache!.subscriptions.length === before) {
      throw new Error(`Subscription not found: ${id}`);
    }
    this.flush();
  }

  async getSubscription(id: string): Promise<WebhookSubscription | undefined> {
    this.assertInitialized();
    const record = this.cache!.subscriptions.find((r) => r.key === id);
    return record?.data;
  }

  async getSubscriptionByName(name: string): Promise<WebhookSubscription | undefined> {
    this.assertInitialized();
    const record = this.cache!.subscriptions.find(
      (r) => r.data.name.toLowerCase() === name.toLowerCase(),
    );
    return record?.data;
  }

  async listSubscriptions(event?: string): Promise<WebhookSubscription[]> {
    this.assertInitialized();
    let subs = this.cache!.subscriptions.map((r) => r.data);

    if (event) {
      subs = subs.filter((s) => s.events.includes(event));
    }

    return subs;
  }

  async logEvent(subscriptionId: string, event: string, payload: unknown): Promise<string> {
    this.assertInitialized();
    const id = randomUUID();

    const record: WebhookEventRecord = {
      key: id,
      subscriptionId,
      event,
      payload: typeof payload === 'string' ? payload : JSON.stringify(payload),
      processed: false,
      receivedAt: new Date().toISOString(),
    };

    this.cache!.events.push(record);
    this.flush();
    return id;
  }

  async markEventProcessed(eventId: string, result: JobResult): Promise<void> {
    this.assertInitialized();
    const event = this.cache!.events.find((e) => e.key === eventId);
    if (!event) {
      throw new Error(`Event not found: ${eventId}`);
    }

    event.processed = true;
    event.result = result;
    this.flush();
  }

  getRecentEvents(limit = 50): WebhookEventRecord[] {
    this.assertInitialized();
    return this.cache!.events.slice(-limit);
  }

  // ─── HMAC verification ─────────────────────────────────────────────────────

  verifySignature(payload: string, signature: string, secret: string): boolean {
    const expected = this.computeHmac(payload, secret);

    // Support both sha256=hex and sha1=hex formats
    if (signature.startsWith('sha256=') || signature.startsWith('sha1=')) {
      return signature === expected;
    }

    // Constant-time comparison for raw hex
    if (expected.length !== signature.length) return false;

    let diff = 0;
    for (let i = 0; i < expected.length; i++) {
      diff |= expected.charCodeAt(i) ^ signature.charCodeAt(i);
    }
    return diff === 0;
  }

  private computeHmac(payload: string, secret: string): string {
    return 'sha256=' + createHmac('sha256', secret).update(payload, 'utf-8').digest('hex');
  }

  // ─── Prompt interpolation ─────────────────────────────────────────────────

  interpolatePrompt(template: string, event: EventPayload): string {
    return template.replace(/\{([^}]+)\}/g, (_match: string, path: string): string => {
      const value = getNestedValue(event, path.trim());
      if (value === undefined || value === null) {
        return _match; // leave unresolved placeholders as-is
      }
      if (typeof value === 'object') {
        return JSON.stringify(value);
      }
      return String(value);
    });
  }

  // ─── Health ────────────────────────────────────────────────────────────────

  getSubscriptionCount(): number {
    this.assertInitialized();
    return this.cache!.subscriptions.length;
  }

  getEventCount(): number {
    this.assertInitialized();
    return this.cache!.events.length;
  }

  isInitialized(): boolean {
    return this.initialized;
  }
}

// ─── Helper: nested path resolution ─────────────────────────────────────────

function getNestedValue(obj: Record<string, unknown>, path: string): unknown {
  const parts = path.split('.');

  // Special handling for common event paths
  if (path === 'event') return obj.event;
  if (path === 'source') return obj.source;
  if (path === 'timestamp') return obj.timestamp;
  if (path === 'rawBody') return obj.rawBody;

  // Navigate nested body paths: pull_request.title, issue.number, etc.
  let current: unknown = obj;
  for (const part of parts) {
    if (current === null || current === undefined) return undefined;
    if (typeof current !== 'object') return undefined;
    current = (current as Record<string, unknown>)[part];
  }
  return current;
}
