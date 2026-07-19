// ─── DeliveryManager — Multi-platform delivery ──────────────────────────────
// Supports: local (file), Telegram, Slack, Discord, SMS, Email, Webhook.
// Each platform checks for required env vars before attempting delivery.

import { mkdir, writeFile } from 'node:fs/promises';
import { join } from 'node:path';
import { homedir } from 'node:os';
import { randomUUID } from 'node:crypto';
import type { DeliveryConfig } from '../contracts/interfaces';

const DELIVERY_BASE_DIR = '.hermes/cron-deliveries';

export class DeliveryManager {
  private deliveryDir: string;

  constructor(deliveryDir?: string) {
    this.deliveryDir = deliveryDir || join(homedir(), DELIVERY_BASE_DIR);
  }

  async deliver(config: DeliveryConfig, content: string, jobName: string): Promise<boolean> {
    try {
      switch (config.type) {
        case 'local':
          return await this.deliverLocal(content, jobName);
        case 'telegram':
          return await this.deliverTelegram(config.target, content, jobName);
        case 'slack':
          return await this.deliverSlack(config.target, content, jobName);
        case 'discord':
          return await this.deliverDiscord(config.target, content, jobName);
        case 'sms':
          return await this.deliverSms(config.target, content);
        case 'email':
          return await this.deliverEmail(config.target, content, jobName);
        case 'webhook':
          return await this.deliverWebhook(config.target, content, jobName);
        default: {
          const exhaustive: never = config.type;
          throw new Error(`Unknown delivery type: ${exhaustive}`);
        }
      }
    } catch (err) {
      const message = err instanceof Error ? err.message : String(err);
      console.error(`[DeliveryManager] ${config.type} delivery failed for "${jobName}": ${message}`);
      throw err;
    }
  }

  // ─── Local (file save) ─────────────────────────────────────────────────────

  private async deliverLocal(content: string, jobName: string): Promise<boolean> {
    const timestamp = new Date().toISOString().replace(/[:.]/g, '-');
    const safeName = jobName.replace(/[^a-zA-Z0-9_-]/g, '_');
    const dir = join(this.deliveryDir);
    await mkdir(dir, { recursive: true });
    const filePath = join(dir, `${safeName}-${timestamp}.md`);
    await writeFile(filePath, content, 'utf-8');
    console.log(`[DeliveryManager] Delivered locally → ${filePath}`);
    return true;
  }

  // ─── Telegram ──────────────────────────────────────────────────────────────

  private async deliverTelegram(
    target: string | undefined,
    content: string,
    jobName: string,
  ): Promise<boolean> {
    const botToken = process.env.TELEGRAM_BOT_TOKEN;
    if (!botToken) {
      throw new Error(
        'Telegram delivery requires TELEGRAM_BOT_TOKEN env var. ' +
          'Set it in .env or export TELEGRAM_BOT_TOKEN=your_token',
      );
    }
    if (!target) {
      throw new Error('Telegram delivery requires a target (chat ID or channel username)');
    }

    const chatId = target.startsWith('@') ? target : target;
    const payload = {
      chat_id: chatId,
      text: content.substring(0, 4096), // Telegram message limit
      parse_mode: 'Markdown',
      disable_web_page_preview: true,
    };

    const url = `https://api.telegram.org/bot${botToken}/sendMessage`;
    const response = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });

    if (!response.ok) {
      const body = await response.text();
      throw new Error(`Telegram API error (${response.status}): ${body}`);
    }

    console.log(`[DeliveryManager] Delivered to Telegram chat "${target}" for job "${jobName}"`);
    return true;
  }

  // ─── Slack ─────────────────────────────────────────────────────────────────

  private async deliverSlack(
    target: string | undefined,
    content: string,
    jobName: string,
  ): Promise<boolean> {
    const webhookUrl = target || process.env.SLACK_WEBHOOK_URL;
    if (!webhookUrl) {
      throw new Error(
        'Slack delivery requires either a webhook URL as target or SLACK_WEBHOOK_URL env var',
      );
    }

    const payload = {
      text: `*${jobName}*`,
      blocks: [
        {
          type: 'header',
          text: { type: 'plain_text', text: `📋 ${jobName}` },
        },
        {
          type: 'section',
          text: { type: 'mrkdwn', text: content.substring(0, 3000) },
        },
        {
          type: 'context',
          elements: [
            {
              type: 'mrkdwn',
              text: `Delivered at ${new Date().toISOString()}`,
            },
          ],
        },
      ],
    };

    const response = await fetch(webhookUrl, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });

    if (!response.ok) {
      const body = await response.text();
      throw new Error(`Slack webhook error (${response.status}): ${body}`);
    }

    console.log(`[DeliveryManager] Delivered to Slack for job "${jobName}"`);
    return true;
  }

  // ─── Discord ───────────────────────────────────────────────────────────────

  private async deliverDiscord(
    target: string | undefined,
    content: string,
    jobName: string,
  ): Promise<boolean> {
    const webhookUrl = target || process.env.DISCORD_WEBHOOK_URL;
    if (!webhookUrl) {
      throw new Error(
        'Discord delivery requires either a webhook URL as target or DISCORD_WEBHOOK_URL env var',
      );
    }

    const payload = {
      username: 'Cron Scheduler',
      embeds: [
        {
          title: `📋 ${jobName}`,
          description: content.substring(0, 4096),
          color: 0x00aaff,
          timestamp: new Date().toISOString(),
          footer: { text: 'ALIEN Cron Scheduler' },
        },
      ],
    };

    const response = await fetch(webhookUrl, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });

    if (!response.ok) {
      const body = await response.text();
      throw new Error(`Discord webhook error (${response.status}): ${body}`);
    }

    console.log(`[DeliveryManager] Delivered to Discord for job "${jobName}"`);
    return true;
  }

  // ─── SMS ───────────────────────────────────────────────────────────────────

  private async deliverSms(target: string | undefined, content: string): Promise<boolean> {
    const accountSid = process.env.TWILIO_ACCOUNT_SID;
    const authToken = process.env.TWILIO_AUTH_TOKEN;
    const fromNumber = process.env.TWILIO_FROM_NUMBER;

    if (!accountSid || !authToken || !fromNumber) {
      throw new Error(
        'SMS delivery requires TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, and TWILIO_FROM_NUMBER env vars',
      );
    }
    if (!target) {
      throw new Error('SMS delivery requires a target phone number');
    }

    const payload = new URLSearchParams({
      To: target,
      From: fromNumber,
      Body: content.substring(0, 1600),
    });

    const credentials = Buffer.from(`${accountSid}:${authToken}`).toString('base64');
    const url = `https://api.twilio.com/2010-04-01/Accounts/${accountSid}/Messages.json`;

    const response = await fetch(url, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded',
        Authorization: `Basic ${credentials}`,
      },
      body: payload.toString(),
    });

    if (!response.ok) {
      const body = await response.text();
      throw new Error(`Twilio API error (${response.status}): ${body}`);
    }

    console.log(`[DeliveryManager] Delivered SMS to "${target}"`);
    return true;
  }

  // ─── Email ─────────────────────────────────────────────────────────────────

  private async deliverEmail(
    target: string | undefined,
    content: string,
    jobName: string,
  ): Promise<boolean> {
    const apiKey = process.env.SENDGRID_API_KEY || process.env.RESEND_API_KEY;
    const fromEmail = process.env.FROM_EMAIL;

    if (!apiKey || !fromEmail) {
      throw new Error(
        'Email delivery requires SENDGRID_API_KEY or RESEND_API_KEY, and FROM_EMAIL env vars',
      );
    }
    if (!target) {
      throw new Error('Email delivery requires a target email address');
    }

    const isSendGrid = !!process.env.SENDGRID_API_KEY;

    if (isSendGrid) {
      const payload = {
        personalizations: [{ to: [{ email: target }] }],
        from: { email: fromEmail },
        subject: `Cron Job: ${jobName}`,
        content: [
          {
            type: 'text/plain',
            value: content.replace(/[#*`]/g, ''), // strip markdown for plaintext
          },
        ],
      };

      const response = await fetch('https://api.sendgrid.com/v3/mail/send', {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${apiKey}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(payload),
      });

      if (!response.ok) {
        const body = await response.text();
        throw new Error(`SendGrid API error (${response.status}): ${body}`);
      }
    } else {
      // Resend
      const payload = {
        from: fromEmail,
        to: [target],
        subject: `Cron Job: ${jobName}`,
        text: content.replace(/[#*`]/g, ''),
      };

      const response = await fetch('https://api.resend.com/emails', {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${apiKey}`,
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(payload),
      });

      if (!response.ok) {
        const body = await response.text();
        throw new Error(`Resend API error (${response.status}): ${body}`);
      }
    }

    console.log(`[DeliveryManager] Delivered email to "${target}" for job "${jobName}"`);
    return true;
  }

  // ─── Webhook (outbound) ────────────────────────────────────────────────────

  private async deliverWebhook(
    target: string | undefined,
    content: string,
    jobName: string,
  ): Promise<boolean> {
    if (!target) {
      throw new Error('Webhook delivery requires a target URL');
    }

    const payload = {
      event: 'cron_job.completed',
      job_name: jobName,
      timestamp: new Date().toISOString(),
      content,
      message_id: randomUUID(),
    };

    const response = await fetch(target, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        'User-Agent': 'ALIEN-CronScheduler/1.0',
        'X-ALIEN-Delivery': 'cron-scheduler',
      },
      body: JSON.stringify(payload),
      // Don't wait more than 15s for outbound webhook
      signal: AbortSignal.timeout(15_000),
    });

    if (!response.ok) {
      const body = await response.text();
      throw new Error(`Outbound webhook error (${response.status}): ${body}`);
    }

    console.log(`[DeliveryManager] Delivered webhook to "${target}" for job "${jobName}"`);
    return true;
  }
}
