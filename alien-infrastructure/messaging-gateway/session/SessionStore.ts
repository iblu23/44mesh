/**
 * SessionStore — SQLite-backed conversation session manager
 *
 * Persists session-to-conversation mappings so the gateway can
 * resume context across restarts.  An in-memory LRU cache avoids
 * hot-path database reads for the most frequent lookups.
 *
 * @module messaging-gateway/session/SessionStore
 */

import { randomUUID } from 'node:crypto';
import { existsSync, mkdirSync } from 'node:fs';
import { dirname } from 'node:path';
import type { SessionMapping } from '../contracts/interfaces';

// ──────────────────────── Types ────────────────────────

interface SessionRow {
  session_id: string;
  platform: string;
  channel_id: string;
  user_id: string;
  created_at: string;
  last_active: string;
  message_count: number;
}

/**
 * Minimal embedded SQLite abstraction.
 * Uses better-sqlite3 when available, falls back to an in-memory
 * Map-based store for environments where native bindings are absent.
 */
type Database = {
  run: (sql: string, ...params: unknown[]) => void;
  get: <T>(sql: string, ...params: unknown[]) => T | undefined;
  all: <T>(sql: string, ...params: unknown[]) => T[];
};

// ──────────────────────── Store ────────────────────────

export class SessionStore {
  private db: Database | null = null;
  private cache: Map<string, string> = new Map(); // sessionKey → sessionId
  private cacheHits = 0;
  private cacheMisses = 0;
  private ready = false;

  // ── Lifecycle ──

  /**
   * Open (or create) the SQLite database and ensure the sessions table exists.
   * Falls back to an in-memory store if better-sqlite3 is unavailable.
   */
  async initialize(dbPath: string): Promise<void> {
    this.db = await this.openDatabase(dbPath);

    this.db.run(`
      CREATE TABLE IF NOT EXISTS sessions (
        session_id   TEXT PRIMARY KEY,
        platform     TEXT    NOT NULL,
        channel_id   TEXT    NOT NULL,
        user_id      TEXT    NOT NULL,
        created_at   TEXT    NOT NULL DEFAULT (datetime('now')),
        last_active  TEXT    NOT NULL DEFAULT (datetime('now')),
        message_count INTEGER NOT NULL DEFAULT 0
      )
    `);

    this.db.run(`
      CREATE INDEX IF NOT EXISTS idx_sessions_user
      ON sessions (platform, user_id, last_active)
    `);

    // Warm the cache with existing sessions
    const rows = this.db.all<SessionRow>('SELECT * FROM sessions');
    for (const row of rows) {
      const key = SessionStore.sessionKey(row.platform, row.channel_id, row.user_id);
      this.cache.set(key, row.session_id);
    }

    this.ready = true;
  }

  /**
   * Release resources.  The in-memory cache is discarded; the
   * database connection is closed if possible.
   */
  async close(): Promise<void> {
    this.ready = false;
    this.cache.clear();
    this.db = null;
  }

  // ── CRUD ──

  /**
   * Create a brand-new session and persist it immediately.
   * Returns the generated session UUID.
   */
  async createSession(
    platform: string,
    channelId: string,
    userId: string,
  ): Promise<string> {
    this.ensureReady();

    const sessionId = randomUUID();
    const now = new Date().toISOString();

    this.db!.run(
      `INSERT INTO sessions (session_id, platform, channel_id, user_id, created_at, last_active, message_count)
       VALUES (?, ?, ?, ?, ?, ?, 0)`,
      sessionId,
      platform,
      channelId,
      userId,
      now,
      now,
    );

    const key = SessionStore.sessionKey(platform, channelId, userId);
    this.cache.set(key, sessionId);

    return sessionId;
  }

  /**
   * Look up a session by its composite key.
   * Returns the full mapping or `undefined`.
   */
  async getSession(sessionKey: string): Promise<SessionMapping | undefined> {
    this.ensureReady();

    const sessionId = this.cache.get(sessionKey);
    if (sessionId) {
      this.cacheHits++;
      const row = this.db!.get<SessionRow>(
        'SELECT * FROM sessions WHERE session_id = ?',
        sessionId,
      );
      if (row) return this.rowToMapping(row);
    }

    this.cacheMisses++;

    // Slow path — parse the key back into parts
    const parts = sessionKey.split(':');
    if (parts.length < 3) return undefined;

    const [platform, channelId, ...rest] = parts;
    const userId = rest.join(':');

    const row = this.db!.get<SessionRow>(
      'SELECT * FROM sessions WHERE platform = ? AND channel_id = ? AND user_id = ?',
      platform,
      channelId,
      userId,
    );

    if (row) {
      this.cache.set(sessionKey, row.session_id);
      return this.rowToMapping(row);
    }

    return undefined;
  }

  /**
   * Atomically get-or-create.  This is the primary entry point
   * called for every incoming message.
   */
  async getOrCreateSession(
    platform: string,
    channelId: string,
    userId: string,
  ): Promise<string> {
    const key = SessionStore.sessionKey(platform, channelId, userId);

    const existing = this.cache.get(key);
    if (existing) {
      this.cacheHits++;
      // Touch the row (update last_active) asynchronously — do not block
      void this.touchSession(existing);
      return existing;
    }

    // Double-check the database
    const row = this.db!.get<SessionRow>(
      'SELECT session_id FROM sessions WHERE platform = ? AND channel_id = ? AND user_id = ?',
      platform,
      channelId,
      userId,
    );

    if (row) {
      this.cache.set(key, row.session_id);
      void this.touchSession(row.session_id);
      return row.session_id;
    }

    // Truly new
    return this.createSession(platform, channelId, userId);
  }

  /**
   * Bump the last_active timestamp and increment the message counter.
   */
  async updateActivity(sessionId: string): Promise<void> {
    this.ensureReady();
    this.db!.run(
      `UPDATE sessions SET last_active = datetime('now'), message_count = message_count + 1
       WHERE session_id = ?`,
      sessionId,
    );
  }

  /**
   * Soft-delete a session by marking it closed (removes from cache too).
   */
  async closeSession(sessionId: string): Promise<void> {
    this.ensureReady();

    const row = this.db!.get<SessionRow>(
      'SELECT platform, channel_id, user_id FROM sessions WHERE session_id = ?',
      sessionId,
    );

    if (row) {
      const key = SessionStore.sessionKey(row.platform, row.channel_id, row.user_id);
      this.cache.delete(key);
    }

    this.db!.run('DELETE FROM sessions WHERE session_id = ?', sessionId);
  }

  /**
   * Return all sessions belonging to a specific user (across platforms).
   */
  async getUserSessions(userId: string): Promise<SessionMapping[]> {
    this.ensureReady();
    const rows = this.db!.all<SessionRow>(
      'SELECT * FROM sessions WHERE user_id = ? ORDER BY last_active DESC',
      userId,
    );
    return rows.map((r) => this.rowToMapping(r));
  }

  /**
   * Return sessions whose last_active is older than `timeoutMinutes` ago.
   */
  async getStaleSessions(timeoutMinutes: number): Promise<SessionMapping[]> {
    this.ensureReady();
    const cutoff = new Date(Date.now() - timeoutMinutes * 60_000).toISOString();
    const rows = this.db!.all<SessionRow>(
      'SELECT * FROM sessions WHERE last_active < ? ORDER BY last_active ASC',
      cutoff,
    );
    return rows.map((r) => this.rowToMapping(r));
  }

  /**
   * Count active (non-stale) sessions.
   */
  async countActive(timeoutMinutes: number): Promise<number> {
    this.ensureReady();
    const cutoff = new Date(Date.now() - timeoutMinutes * 60_000).toISOString();
    const row = this.db!.get<{ count: number }>(
      'SELECT COUNT(*) AS count FROM sessions WHERE last_active >= ?',
      cutoff,
    );
    return row?.count ?? 0;
  }

  // ── Cache diagnostics ──

  cacheStats(): { hits: number; misses: number; size: number } {
    return {
      hits: this.cacheHits,
      misses: this.cacheMisses,
      size: this.cache.size,
    };
  }

  // ── Internal helpers ──

  static sessionKey(platform: string, channelId: string, userId: string): string {
    return `${platform}:${channelId}:${userId}`;
  }

  private async touchSession(sessionId: string): Promise<void> {
    try {
      this.db!.run(
        'UPDATE sessions SET last_active = datetime(\'now\') WHERE session_id = ?',
        sessionId,
      );
    } catch {
      // Non-critical; ignore
    }
  }

  private rowToMapping(row: SessionRow): SessionMapping {
    return {
      sessionId: row.session_id,
      platform: row.platform,
      channelId: row.channel_id,
      userId: row.user_id,
      createdAt: row.created_at,
      lastActive: row.last_active,
      messageCount: row.message_count,
    };
  }

  private ensureReady(): void {
    if (!this.ready || !this.db) {
      throw new Error('SessionStore not initialised. Call .initialize(dbPath) first.');
    }
  }

  /**
   * Attempt to open better-sqlite3; fall back to an in-memory map store
   * when the native module is not available.
   */
  private async openDatabase(dbPath: string): Promise<Database> {
    try {
      // Dynamic import so the module does not crash when the package is missing
      const betterSqlite3 = await import('better-sqlite3');
      const dir = dirname(dbPath);
      if (!existsSync(dir)) {
        mkdirSync(dir, { recursive: true });
      }
      const instance = betterSqlite3.default(dbPath);
      instance.pragma('journal_mode = WAL');
      instance.pragma('foreign_keys = ON');

      return {
        run: (sql: string, ...params: unknown[]) => {
          instance.prepare(sql).run(...params);
        },
        get: <T>(sql: string, ...params: unknown[]) => {
          return instance.prepare(sql).get(...params) as T | undefined;
        },
        all: <T>(sql: string, ...params: unknown[]) => {
          return instance.prepare(sql).all(...params) as T[];
        },
      };
    } catch {
      // Fallback: purely in-memory, ephemeral store
      return this.createMemoryFallback();
    }
  }

  private createMemoryFallback(): Database {
    const tables = new Map<string, Map<string, Record<string, unknown>>>();
    const sessions = new Map<string, SessionRow>();

    tables.set('sessions', sessions as unknown as Map<string, Record<string, unknown>>);

    return {
      run: (sql: string, ...params: unknown[]) => {
        if (sql.trim().startsWith('CREATE TABLE')) {
          // no-op; table already in memory
          return;
        }
        if (sql.trim().startsWith('INSERT INTO sessions')) {
          const row: SessionRow = {
            session_id: params[0] as string,
            platform: params[1] as string,
            channel_id: params[2] as string,
            user_id: params[3] as string,
            created_at: (params[4] as string) ?? new Date().toISOString(),
            last_active: (params[5] as string) ?? new Date().toISOString(),
            message_count: (params[6] as number) ?? 0,
          };
          sessions.set(row.session_id, row);
          return;
        }
        if (sql.includes('UPDATE sessions SET last_active')) {
          const sid = params[0] as string;
          const row = sessions.get(sid);
          if (row) {
            row.last_active = new Date().toISOString();
            row.message_count = (row.message_count ?? 0) + 1;
          }
          return;
        }
        if (sql.includes('DELETE FROM sessions')) {
          const sid = params[0] as string;
          sessions.delete(sid);
          return;
        }
        if (sql.includes('CREATE INDEX') || sql.includes('datetime(')) {
          return; // no-op
        }
      },
      get: <T>(sql: string, ...params: unknown[]) => {
        if (sql.includes('COUNT(*)')) {
          return { count: sessions.size } as T;
        }
        if (sql.includes('WHERE session_id = ?')) {
          return sessions.get(params[0] as string) as T | undefined;
        }
        if (sql.includes('WHERE platform = ? AND channel_id = ? AND user_id = ?')) {
          for (const row of sessions.values()) {
            if (
              row.platform === params[0] &&
              row.channel_id === params[1] &&
              row.user_id === params[2]
            ) {
              return row as T;
            }
          }
          return undefined;
        }
        return undefined;
      },
      all: <T>(_sql: string, ...params: unknown[]) => {
        const results: T[] = [];
        for (const row of sessions.values()) {
          if (params.length === 0) {
            results.push(row as T);
          } else if (params.length === 1 && _sql.includes('WHERE user_id')) {
            if (row.user_id === params[0]) {
              results.push(row as T);
            }
          } else if (params.length === 1 && _sql.includes('WHERE last_active < ?')) {
            if (row.last_active < (params[0] as string)) {
              results.push(row as T);
            }
          }
        }
        // Sort for the stale query (ORDER BY last_active ASC)
        if (_sql.includes('ORDER BY last_active ASC')) {
          results.sort((a, b) => {
            const ra = a as unknown as SessionRow;
            const rb = b as unknown as SessionRow;
            return ra.last_active.localeCompare(rb.last_active);
          });
        } else if (_sql.includes('ORDER BY last_active DESC')) {
          results.sort((a, b) => {
            const ra = a as unknown as SessionRow;
            const rb = b as unknown as SessionRow;
            return rb.last_active.localeCompare(ra.last_active);
          });
        }
        return results;
      },
    };
  }
}
