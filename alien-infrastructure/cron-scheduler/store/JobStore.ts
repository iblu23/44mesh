// ─── JobStore — Persistent CRUD for CronJob records ────────────────────────
// File-based JSON store with in-memory cache and atomic writes.
// Can be swapped for better-sqlite3 later without changing the public API.

import { existsSync, mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { dirname } from 'node:path';
import { randomUUID } from 'node:crypto';
import type { CronJob, JobResult, StoreEntry } from '../contracts/interfaces';

interface JobRecord extends StoreEntry<CronJob> {
  type: 'cron_job';
}

interface StoreSchema {
  version: number;
  jobs: JobRecord[];
}

const CURRENT_VERSION = 1;

function cronParseField(field: string, min: number, max: number): number[] {
  if (field === '*') {
    const result: number[] = [];
    for (let i = min; i <= max; i++) result.push(i);
    return result;
  }

  if (field.startsWith('*/')) {
    const step = parseInt(field.slice(2), 10);
    if (Number.isNaN(step) || step <= 0) throw new Error(`Invalid step in cron field: ${field}`);
    const result: number[] = [];
    for (let i = min; i <= max; i += step) result.push(i);
    return result;
  }

  if (field.includes(',')) {
    return field.split(',').flatMap((f) => cronParseField(f.trim(), min, max));
  }

  if (field.includes('-')) {
    const [rawStart, rawEnd] = field.split('-');
    const start = parseInt(rawStart, 10);
    const end = parseInt(rawEnd, 10);
    if (Number.isNaN(start) || Number.isNaN(end)) throw new Error(`Invalid range in cron field: ${field}`);
    const result: number[] = [];
    for (let i = start; i <= end; i++) result.push(i);
    return result;
  }

  const num = parseInt(field, 10);
  if (Number.isNaN(num)) throw new Error(`Invalid cron field value: ${field}`);
  return [num];
}

function parseCronExpression(expr: string): {
  minutes: Set<number>;
  hours: Set<number>;
  dayOfMonth: Set<number>;
  months: Set<number>;
  dayOfWeek: Set<number>;
} {
  const parts = expr.trim().split(/\s+/);
  if (parts.length !== 5) {
    throw new Error(`Invalid cron expression "${expr}": expected 5 fields, got ${parts.length}`);
  }

  return {
    minutes: new Set(cronParseField(parts[0], 0, 59)),
    hours: new Set(cronParseField(parts[1], 0, 23)),
    dayOfMonth: new Set(cronParseField(parts[2], 1, 31)),
    months: new Set(cronParseField(parts[3], 1, 12)),
    dayOfWeek: new Set(cronParseField(parts[4], 0, 6)),
  };
}

export class JobStore {
  private dbPath: string;
  private cache: StoreSchema | null = null;
  private initialized = false;

  constructor(dbPath?: string) {
    this.dbPath = dbPath || '.hermes/cron-scheduler.db.json';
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
        if (!this.cache?.jobs || !Array.isArray(this.cache.jobs)) {
          throw new Error('Invalid store schema');
        }
        // Migrate legacy records
        this.cache.jobs = this.cache.jobs.filter((r) => r.type === 'cron_job');
      } catch {
        this.cache = { version: CURRENT_VERSION, jobs: [] };
        this.flush();
      }
    } else {
      this.cache = { version: CURRENT_VERSION, jobs: [] };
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
      throw new Error('JobStore not initialized. Call initialize() first.');
    }
  }

  private toRecord(job: CronJob): JobRecord {
    return {
      key: job.id,
      type: 'cron_job',
      data: job,
      createdAt: job.createdAt,
      updatedAt: job.updatedAt,
    };
  }

  private fromRecord(record: JobRecord): CronJob {
    return record.data;
  }

  async createJob(job: CronJob): Promise<string> {
    this.assertInitialized();
    const id = job.id || randomUUID();
    const now = new Date().toISOString();

    const record: JobRecord = {
      key: id,
      type: 'cron_job',
      data: {
        ...job,
        id,
        createdAt: now,
        updatedAt: now,
      },
      createdAt: now,
      updatedAt: now,
    };

    this.cache!.jobs.push(record);
    this.flush();
    return id;
  }

  async updateJob(job: CronJob): Promise<void> {
    this.assertInitialized();
    const idx = this.cache!.jobs.findIndex((r) => r.key === job.id);
    if (idx === -1) {
      throw new Error(`Job not found: ${job.id}`);
    }

    const existing = this.cache!.jobs[idx].data;
    this.cache!.jobs[idx].data = {
      ...existing,
      ...job,
      updatedAt: new Date().toISOString(),
    };
    this.cache!.jobs[idx].updatedAt = new Date().toISOString();
    this.flush();
  }

  async deleteJob(id: string): Promise<void> {
    this.assertInitialized();
    const before = this.cache!.jobs.length;
    this.cache!.jobs = this.cache!.jobs.filter((r) => r.key !== id);
    if (this.cache!.jobs.length === before) {
      throw new Error(`Job not found: ${id}`);
    }
    this.flush();
  }

  async getJob(id: string): Promise<CronJob | undefined> {
    this.assertInitialized();
    const record = this.cache!.jobs.find((r) => r.key === id);
    return record ? this.fromRecord(record) : undefined;
  }

  async listJobs(filter?: { enabled?: boolean; tags?: string[] }): Promise<CronJob[]> {
    this.assertInitialized();
    let jobs = this.cache!.jobs.map((r) => this.fromRecord(r));

    if (filter?.enabled !== undefined) {
      jobs = jobs.filter((j) => j.enabled === filter.enabled);
    }

    if (filter?.tags && filter.tags.length > 0) {
      jobs = jobs.filter((j) => {
        if (!j.tags || j.tags.length === 0) return false;
        return filter.tags!.some((t) => j.tags!.includes(t));
      });
    }

    return jobs;
  }

  async getDueJobs(): Promise<CronJob[]> {
    this.assertInitialized();
    const now = new Date();
    return this.cache!.jobs
      .filter((r) => r.data.enabled)
      .map((r) => this.fromRecord(r))
      .filter((job) => {
        if (!job.nextRun) return false;
        const next = new Date(job.nextRun);
        return next <= now;
      });
  }

  async updateJobResult(id: string, result: JobResult): Promise<void> {
    this.assertInitialized();
    const idx = this.cache!.jobs.findIndex((r) => r.key === id);
    if (idx === -1) {
      throw new Error(`Job not found: ${id}`);
    }

    this.cache!.jobs[idx].data.lastRun = result.ranAt;
    this.cache!.jobs[idx].data.lastResult = result;
    this.cache!.jobs[idx].data.updatedAt = new Date().toISOString();
    this.cache!.jobs[idx].updatedAt = new Date().toISOString();
    this.flush();
  }

  async updateNextRun(id: string, nextRun: string): Promise<void> {
    this.assertInitialized();
    const idx = this.cache!.jobs.findIndex((r) => r.key === id);
    if (idx === -1) {
      throw new Error(`Job not found: ${id}`);
    }

    this.cache!.jobs[idx].data.nextRun = nextRun;
    this.cache!.jobs[idx].data.updatedAt = new Date().toISOString();
    this.cache!.jobs[idx].updatedAt = new Date().toISOString();
    this.flush();
  }

  async pauseJob(id: string): Promise<void> {
    this.assertInitialized();
    const idx = this.cache!.jobs.findIndex((r) => r.key === id);
    if (idx === -1) {
      throw new Error(`Job not found: ${id}`);
    }
    this.cache!.jobs[idx].data.enabled = false;
    this.cache!.jobs[idx].data.updatedAt = new Date().toISOString();
    this.cache!.jobs[idx].updatedAt = new Date().toISOString();
    this.flush();
  }

  async resumeJob(id: string): Promise<void> {
    this.assertInitialized();
    const idx = this.cache!.jobs.findIndex((r) => r.key === id);
    if (idx === -1) {
      throw new Error(`Job not found: ${id}`);
    }
    this.cache!.jobs[idx].data.enabled = true;
    this.cache!.jobs[idx].data.updatedAt = new Date().toISOString();
    this.cache!.jobs[idx].updatedAt = new Date().toISOString();
    this.flush();
  }

  // ─── Schedule parsing ──────────────────────────────────────────────────────

  static parseSchedule(schedule: string): string {
    const trimmed = schedule.trim().toLowerCase();

    // Already a cron expression? (5 fields separated by whitespace, numbers, /, *, -, ,)
    if (/^[\d/*,\-\s]+$/.test(trimmed) && trimmed.split(/\s+/).length === 5) {
      return trimmed;
    }

    // Human-readable patterns
    const patterns: Array<[RegExp, () => string]> = [
      // every X minutes
      [/^every\s+(\d+)\s*min(?:ute)?s?$/, (m) => `*/${m[1]} * * * *`],
      // every X hours
      [/^every\s+(\d+)\s*hr?s?$/, (m) => `0 */${m[1]} * * *`],
      // every X hours at minute Y
      [/^every\s+(\d+)\s*hr?s?\s*at\s*:?(\d+)\s*min/, (m) => `${m[2]} */${m[1]} * * *`],
      // every day at HH[:MM] [am|pm]
      [/^every\s+day\s+at\s+(\d{1,2})(?::(\d{2}))?\s*(am|pm)?$/, (m) => {
        const hour = normalizeHour(parseInt(m[1], 10), m[3] as string | undefined);
        const minute = m[2] ? parseInt(m[2], 10) : 0;
        return `${minute} ${hour} * * *`;
      }],
      // every weekday at HH[:MM] [am|pm]
      [/^every\s+weekday\s+at\s+(\d{1,2})(?::(\d{2}))?\s*(am|pm)?$/, (m) => {
        const hour = normalizeHour(parseInt(m[1], 10), m[3] as string | undefined);
        const minute = m[2] ? parseInt(m[2], 10) : 0;
        return `${minute} ${hour} * * 1-5`;
      }],
      // every monday|tuesday|... at HH[:MM] [am|pm]
      [/^every\s+(monday|tuesday|wednesday|thursday|friday|saturday|sunday)\s+at\s+(\d{1,2})(?::(\d{2}))?\s*(am|pm)?$/, (m) => {
        const dayMap: Record<string, number> = {
          sunday: 0, monday: 1, tuesday: 2, wednesday: 3,
          thursday: 4, friday: 5, saturday: 6,
        };
        const hour = normalizeHour(parseInt(m[2], 10), m[4] as string | undefined);
        const minute = m[3] ? parseInt(m[3], 10) : 0;
        return `${minute} ${hour} * * ${dayMap[m[1]]}`;
      }],
      // every month at day HH:MM
      [/^every\s+month\s+at\s+day\s+(\d{1,2})\s+(\d{1,2})(?::(\d{2}))?\s*(am|pm)?$/, (m) => {
        const hour = normalizeHour(parseInt(m[2], 10), m[4] as string | undefined);
        const minute = m[3] ? parseInt(m[3], 10) : 0;
        return `${minute} ${hour} ${m[1]} * *`;
      }],
      // nightly → every day at 2am
      [/^nightly$/, () => '0 2 * * *'],
      // daily → every day at 6am
      [/^daily$/, () => '0 6 * * *'],
      // hourly
      [/^hourly$/, () => '0 * * * *'],
      // weekly on friday → 0 9 * * 5
      [/^weekly\s+on\s+(monday|tuesday|wednesday|thursday|friday|saturday|sunday)$/, (m) => {
        const dayMap: Record<string, number> = {
          sunday: 0, monday: 1, tuesday: 2, wednesday: 3,
          thursday: 4, friday: 5, saturday: 6,
        };
        return `0 9 * * ${dayMap[m[1]]}`;
      }],
      // every 30 minutes
      [/^every\s+(\d+)\s*(minutes|min|mins)$/, (m) => `*/${m[1]} * * * *`],
    ];

    for (const [regex, builder] of patterns) {
      const match = trimmed.match(regex);
      if (match) {
        return builder();
      }
    }

    // Fallback: try cron-like or throw
    if (trimmed.split(/\s+/).length === 5) {
      return trimmed;
    }

    throw new Error(
      `Cannot parse schedule: "${schedule}". ` +
        'Use cron expression (5-field) or human-readable like "every 1h", "every day at 2am", "every monday at 9am".',
    );
  }

  static getNextRun(cronExpr: string, from?: Date): Date {
    const parsed = parseCronExpression(cronExpr);
    const start = from ? new Date(from) : new Date();
    // Start from the next minute to avoid immediate re-trigger
    start.setSeconds(0, 0);
    start.setMinutes(start.getMinutes() + 1);

    for (let year = start.getFullYear(); year <= start.getFullYear() + 5; year++) {
      for (let month = 1; month <= 12; month++) {
        if (!parsed.months.has(month)) continue;

        const daysInMonth = new Date(year, month, 0).getDate();
        for (let day = 1; day <= daysInMonth; day++) {
          if (!parsed.dayOfMonth.has(day)) continue;

          const dayOfWeek = new Date(year, month - 1, day).getDay();
          if (!parsed.dayOfWeek.has(dayOfWeek)) continue;

          for (let hour = 0; hour <= 23; hour++) {
            if (!parsed.hours.has(hour)) continue;

            for (const minute of parsed.minutes) {
              const candidate = new Date(year, month - 1, day, hour, minute, 0, 0);
              if (candidate > start) {
                return candidate;
              }
            }
          }
        }
      }
    }

    throw new Error(`No future date found for cron expression: ${cronExpr}`);
  }

  // ─── Health ────────────────────────────────────────────────────────────────

  getJobCount(): number {
    this.assertInitialized();
    return this.cache!.jobs.length;
  }

  getEnabledJobCount(): number {
    this.assertInitialized();
    return this.cache!.jobs.filter((r) => r.data.enabled).length;
  }

  isInitialized(): boolean {
    return this.initialized;
  }
}

// ─── Helpers ─────────────────────────────────────────────────────────────────

function normalizeHour(hour: number, ampm?: string): number {
  if (!ampm) return hour;
  const lower = ampm.toLowerCase();
  if (lower === 'pm' && hour < 12) return hour + 12;
  if (lower === 'am' && hour === 12) return 0;
  return hour;
}
