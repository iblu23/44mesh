import * as crypto from 'crypto';

export interface AuditEntry {
  id: string;
  timestamp: number;
  action: string;
  actor: string;
  resource: string;
  details: Record<string, unknown>;
  severity: 'info' | 'warning' | 'error' | 'critical';
  previousHash: string;
  hash: string;
  signature?: string;
}

export interface AuditQuery {
  actor?: string;
  action?: string;
  resource?: string;
  severity?: AuditEntry['severity'];
  startTime?: number;
  endTime?: number;
  limit: number;
  offset: number;
}

export class AuditLogger {
  private entries: AuditEntry[] = [];
  private previousHash = '0';
  private secretKey?: string;

  constructor(secretKey?: string) {
    this.secretKey = secretKey;
  }

  setSecretKey(key: string): void {
    this.secretKey = key;
  }

  async log(action: string, actor: string, resource: string, details: Record<string, unknown>, severity: AuditEntry['severity'] = 'info'): Promise<AuditEntry> {
    const id = `audit_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    const entry: AuditEntry = {
      id,
      timestamp: Date.now(),
      action,
      actor,
      resource,
      details,
      severity,
      previousHash: this.previousHash,
      hash: '',
    };

    entry.hash = this.computeHash(entry);

    if (this.secretKey) {
      entry.signature = this.computeSignature(entry);
    }

    this.previousHash = entry.hash;
    this.entries.push(entry);

    return entry;
  }

  query(query: AuditQuery): AuditEntry[] {
    let results = [...this.entries];

    if (query.actor) results = results.filter(e => e.actor === query.actor);
    if (query.action) results = results.filter(e => e.action === query.action);
    if (query.resource) results = results.filter(e => e.resource === query.resource);
    if (query.severity) results = results.filter(e => e.severity === query.severity);
    if (query.startTime) results = results.filter(e => e.timestamp >= query.startTime!);
    if (query.endTime) results = results.filter(e => e.timestamp <= query.endTime!);

    return results
      .sort((a, b) => b.timestamp - a.timestamp)
      .slice(query.offset || 0, (query.offset || 0) + query.limit);
  }

  verifyChain(): { valid: boolean; brokenAtIndex?: number; error?: string } {
    let previousHash = '0';

    for (let i = 0; i < this.entries.length; i++) {
      const entry = this.entries[i];
      if (entry.previousHash !== previousHash) {
        return { valid: false, brokenAtIndex: i, error: `Hash chain broken at entry ${i}: expected previousHash ${previousHash}, got ${entry.previousHash}` };
      }
      const expectedHash = this.computeHash(entry);
      if (entry.hash !== expectedHash) {
        return { valid: false, brokenAtIndex: i, error: `Entry ${i} hash mismatch: expected ${expectedHash}, got ${entry.hash}` };
      }
      if (this.secretKey && entry.signature) {
        const expectedSignature = this.computeSignature(entry);
        if (entry.signature !== expectedSignature) {
          return { valid: false, brokenAtIndex: i, error: `Entry ${i} signature mismatch` };
        }
      }
      previousHash = entry.hash;
    }

    return { valid: true };
  }

  getAllEntries(): AuditEntry[] {
    return [...this.entries];
  }

  getStats(): { totalEntries: number; bySeverity: Record<string, number>; byAction: Record<string, number> } {
    const bySeverity: Record<string, number> = {};
    const byAction: Record<string, number> = {};

    for (const entry of this.entries) {
      bySeverity[entry.severity] = (bySeverity[entry.severity] || 0) + 1;
      byAction[entry.action] = (byAction[entry.action] || 0) + 1;
    }

    return { totalEntries: this.entries.length, bySeverity, byAction };
  }

  export(): AuditEntry[] {
    return this.getAllEntries();
  }

  import(entries: AuditEntry[]): void {
    this.entries.push(...entries);
    if (this.entries.length > 0) {
      this.previousHash = this.entries[this.entries.length - 1].hash;
    }
  }

  clear(): void {
    this.entries = [];
    this.previousHash = '0';
  }

  private computeHash(entry: Omit<AuditEntry, 'hash'>): string {
    const data = `${entry.id}|${entry.timestamp}|${entry.action}|${entry.actor}|${entry.resource}|${JSON.stringify(entry.details)}|${entry.severity}|${entry.previousHash}`;
    return crypto.createHash('sha256').update(data).digest('hex');
  }

  private computeSignature(entry: Omit<AuditEntry, 'signature'>): string {
    if (!this.secretKey) return '';
    return crypto.createHmac('sha256', this.secretKey).update(entry.hash).digest('hex');
  }
}

export const auditLogger = new AuditLogger();
