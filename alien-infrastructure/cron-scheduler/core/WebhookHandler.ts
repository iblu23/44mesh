// ─── WebhookHandler — Inbound webhook event processing ──────────────────────
// Receives external events (GitHub, GitLab, custom), matches subscriptions,
// verifies HMAC signatures, interpolates prompts, and triggers job execution.

import { createHmac } from 'node:crypto';
import type {
  WebhookSubscription,
  EventPayload,
  CronJob,
  JobResult,
} from '../contracts/interfaces';
import { WebhookStore } from '../store/WebhookStore';
import { Scheduler } from './Scheduler';

export interface WebhookResult {
  processed: number;
  results: Array<{ subscription: string; accepted: boolean; reason?: string }>;
}

export class WebhookHandler {
  private store: WebhookStore;
  private scheduler: Scheduler;

  constructor(store: WebhookStore, scheduler: Scheduler) {
    this.store = store;
    this.scheduler = scheduler;
  }

  async handleWebhook(
    event: string,
    headers: Record<string, string>,
    body: unknown,
  ): Promise<WebhookResult> {
    const rawBody = typeof body === 'string' ? body : JSON.stringify(body);
    const parsedBody = typeof body === 'object' && body !== null ? (body as Record<string, unknown>) : {};

    // 1. Find subscriptions matching this event
    const subs = await this.store.listSubscriptions(event);

    if (subs.length === 0) {
      return { processed: 0, results: [] };
    }

    // 2. Build event payload
    const payload: EventPayload = {
      event,
      source: headers['user-agent'] || headers['User-Agent'] || 'unknown',
      headers: normalizeHeaders(headers),
      body: parsedBody,
      rawBody,
      timestamp: new Date().toISOString(),
    };

    const results: Array<{ subscription: string; accepted: boolean; reason?: string }> = [];

    for (const sub of subs) {
      if (!sub.enabled) {
        results.push({ subscription: sub.name, accepted: false, reason: 'subscription_disabled' });
        continue;
      }

      // 3. Verify HMAC signature (if configured)
      if (sub.hmacSecret) {
        const signature =
          headers['x-hub-signature-256'] ||
          headers['X-Hub-Signature-256'] ||
          headers['x-signature'] ||
          headers['X-Signature'] ||
          '';

        if (!signature) {
          results.push({
            subscription: sub.name,
            accepted: false,
            reason: 'missing_signature',
          });
          continue;
        }

        const isValid = this.store.verifySignature(rawBody, signature, sub.hmacSecret);
        if (!isValid) {
          results.push({
            subscription: sub.name,
            accepted: false,
            reason: 'invalid_signature',
          });
          continue;
        }
      }

      // 4. Log the event
      const eventId = await this.store.logEvent(sub.id, event, parsedBody);

      // 5. Interpolate prompt with event data
      const interpolatedPrompt = this.store.interpolatePrompt(sub.prompt, payload);

      // 6. Execute asynchronously
      this.executeWebhookJob(sub, interpolatedPrompt, eventId).catch((err) => {
        console.error(
          `[WebhookHandler] Execution error for subscription "${sub.name}":`,
          (err as Error).message,
        );
      });

      results.push({ subscription: sub.name, accepted: true });
    }

    return { processed: results.length, results };
  }

  private async executeWebhookJob(
    sub: WebhookSubscription,
    prompt: string,
    eventId: string,
  ): Promise<void> {
    const job: CronJob = {
      id: `webhook_${sub.id}_${Date.now()}`,
      name: `webhook:${sub.name}`,
      schedule: 'webhook', // special marker
      prompt,
      skills: sub.skills,
      delivery: sub.delivery,
      enabled: true,
      createdAt: new Date().toISOString(),
      updatedAt: new Date().toISOString(),
      maxRetries: 1,
      timeoutMs: 60_000,
    };

    try {
      const result = await this.scheduler.executeJob(job);

      // Log result to webhook_events table
      await this.store.markEventProcessed(eventId, result);
    } catch (err) {
      const errorResult: JobResult = {
        success: false,
        ranAt: new Date().toISOString(),
        durationMs: 0,
        error: (err as Error).message,
        toolCallCount: 0,
        apiCallCount: 0,
      };

      try {
        await this.store.markEventProcessed(eventId, errorResult);
      } catch {
        // Best-effort
      }
    }
  }

  // ─── HMAC Computation (public for testing) ─────────────────────────────────

  static computeHmac(payload: string, secret: string): string {
    return createHmac('sha256', secret).update(payload, 'utf-8').digest('hex');
  }

  // ─── Health ────────────────────────────────────────────────────────────────

  getStatus(): { subscriptionCount: number; eventCount: number } {
    return {
      subscriptionCount: this.store.getSubscriptionCount(),
      eventCount: this.store.getEventCount(),
    };
  }
}

// ─── Helpers ─────────────────────────────────────────────────────────────────

function normalizeHeaders(headers: Record<string, string>): Record<string, string> {
  const normalized: Record<string, string> = {};
  for (const [key, value] of Object.entries(headers)) {
    normalized[key.toLowerCase()] = value;
  }
  return normalized;
}
