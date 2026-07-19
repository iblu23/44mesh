// ─── Cron Scheduler & Automation — Type Contracts ───────────────────────────
// Hermes-inspired: native cron + natural-language scheduling + multi-platform delivery

export interface CronJob {
  id: string;
  name: string;
  schedule: string; // cron expression or human-readable interval
  prompt: string; // the instruction for the agent
  skills?: string[]; // skills to load for this job
  script?: string; // Python script to run before agent (stdout becomes context)
  delivery: DeliveryConfig;
  enabled: boolean;
  createdAt: string;
  updatedAt: string;
  lastRun?: string;
  lastResult?: JobResult;
  nextRun?: string;
  maxRetries?: number;
  timeoutMs?: number;
  tags?: string[];
}

export interface DeliveryConfig {
  type: 'telegram' | 'discord' | 'slack' | 'sms' | 'email' | 'local' | 'webhook';
  target?: string; // channel ID, phone number, email, etc.
  format?: 'text' | 'markdown' | 'html';
  silentOnNoChange?: boolean; // [SILENT] pattern — no notification if no change detected
}

export interface JobResult {
  success: boolean;
  ranAt: string;
  durationMs: number;
  output?: string;
  error?: string;
  toolCallCount: number;
  apiCallCount: number;
  modelUsed?: string;
  tokenUsage?: { prompt: number; completion: number; total: number };
}

export interface WebhookSubscription {
  id: string;
  name: string;
  events: string[]; // e.g. ["pull_request", "issues"]
  prompt: string; // template with event variable interpolation
  skills?: string[];
  delivery: DeliveryConfig;
  hmacSecret?: string;
  enabled: boolean;
  createdAt: string;
  lastTriggered?: string;
}

export interface EventPayload {
  event: string;
  source: string;
  headers: Record<string, string>;
  body: Record<string, unknown>;
  rawBody: string;
  timestamp: string;
}

export interface StoreEntry<T> {
  key: string;
  data: T;
  createdAt: string;
  updatedAt: string;
}

export interface SchedulerConfig {
  tickIntervalMs: number;
  dbPath: string;
  deliveryDir: string;
  maxConcurrentJobs: number;
  defaultTimeoutMs: number;
  defaultMaxRetries: number;
}

export const DEFAULT_SCHEDULER_CONFIG: SchedulerConfig = {
  tickIntervalMs: 60_000,
  dbPath: '.hermes/cron-scheduler.db.json',
  deliveryDir: '.hermes/cron-deliveries',
  maxConcurrentJobs: 5,
  defaultTimeoutMs: 120_000,
  defaultMaxRetries: 3,
};

export interface ScheduleParseResult {
  expression: string;
  humanReadable: string;
}
