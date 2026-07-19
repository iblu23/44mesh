export interface ConsolidationResult {
  entries: string[];
  freed: number;
  stats: {
    originalCount: number;
    finalCount: number;
    originalLength: number;
    finalLength: number;
    mergeCount: number;
    removalCount: number;
  };
}

interface TopicGroup {
  prefix: string;
  entries: string[];
}

export class MemoryConsolidator {
  private static readonly TOPIC_PATTERN = /^([A-Za-z][A-Za-z0-9_/-]+?)[:：]/;
  private static readonly DATE_PATTERN = /\b(\d{4}-\d{2}-\d{2}|\d{1,2}\/\d{1,2}\/\d{2,4}|\d{1,2}\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{4})\b/gi;
  private static readonly STALE_THRESHOLD_DAYS = 90;

  async consolidateMemory(
    entries: string[],
    limit: number,
    options?: {
      removeStale?: boolean;
      mergeThreshold?: number;
      preserveCount?: number;
    },
  ): Promise<ConsolidationResult> {
    const opts = {
      removeStale: true,
      mergeThreshold: 3,
      preserveCount: 1,
      ...options,
    };

    const originalCount = entries.length;
    const originalLength = entries.join('\n---\n').length;

    let working = [...entries];
    let mergeCount = 0;
    let removalCount = 0;

    if (opts.removeStale) {
      const filtered = this.removeStaleEntries(working);
      removalCount += working.length - filtered.length;
      working = filtered;
    }

    const duplicatesRemoved = this.removeDuplicateEntries(working);
    removalCount += working.length - duplicatesRemoved.length;
    working = duplicatesRemoved;

    const compacted = this.compactSimilarEntries(working, opts.mergeThreshold);
    mergeCount += working.length - compacted.length;
    working = compacted;

    const groups = this.groupByTopic(working);
    const merged: string[] = [];

    for (const group of groups) {
      if (group.entries.length <= 1) {
        merged.push(group.entries[0]);
      } else if (group.entries.length <= opts.mergeThreshold) {
        const mergedEntry = this.mergeEntriesInGroup(group.entries);
        mergeCount += group.entries.length - 1;
        merged.push(mergedEntry);
      } else {
        const kept = group.entries.slice(0, opts.preserveCount);
        merged.push(...kept);
        removalCount += group.entries.length - opts.preserveCount;
      }
    }

    let result = merged.join('\n---\n');

    if (result.length > limit) {
      const sortedByPriority = this.prioritizeEntries(merged);
      merged.length = 0;
      let runningLength = 0;
      let needTruncation = false;

      for (const entry of sortedByPriority) {
        const entryLen = merged.length > 0 ? entry.length + 5 : entry.length;
        if (runningLength + entryLen <= limit) {
          merged.push(entry);
          runningLength += entryLen;
        } else {
          needTruncation = true;
          break;
        }
      }

      removalCount += sortedByPriority.length - merged.length;
      result = merged.join('\n---\n');

      if (needTruncation && (runningLength + 3) > limit) {
        result = result.substring(0, limit - 3) + '...';
      }
    }

    const finalCount = merged.length;
    const freed = Math.max(0, originalLength - result.length);

    return {
      entries: merged,
      freed,
      stats: {
        originalCount,
        finalCount,
        originalLength,
        finalLength: result.length,
        mergeCount,
        removalCount,
      },
    };
  }

  async compactEntry(existing: string[], newEntry: string): Promise<string> {
    const existingLower = existing.map((e) => e.toLowerCase());

    for (let i = 0; i < existing.length; i++) {
      const entry = existing[i];
      const entryLower = existingLower[i];
      const newLower = newEntry.toLowerCase();

      const sharedPrefix = this.findSharedTopicPrefix(entry, newEntry);
      if (sharedPrefix) {
        const merged = this.smartMerge(entry, newEntry, sharedPrefix);
        return merged;
      }

      if (this.areSemanticallyRelated(entryLower, newLower)) {
        const merged = `${entry}; ${newEntry}`;
        return merged;
      }
    }

    return newEntry;
  }

  private groupByTopic(entries: string[]): TopicGroup[] {
    const groups = new Map<string, string[]>();
    const uncategorized: string[] = [];

    for (const entry of entries) {
      const match = entry.match(MemoryConsolidator.TOPIC_PATTERN);
      if (match) {
        const prefix = match[1].trim().toLowerCase();
        const existing = groups.get(prefix) || [];
        existing.push(entry);
        groups.set(prefix, existing);
      } else {
        uncategorized.push(entry);
      }
    }

    const result: TopicGroup[] = [];
    for (const [prefix, groupEntries] of groups) {
      result.push({ prefix, entries: groupEntries });
    }

    if (uncategorized.length > 0) {
      result.sort((a, b) => b.entries.length - a.entries.length);
      result.push({ prefix: 'general', entries: uncategorized });
    }

    return result;
  }

  private mergeEntriesInGroup(entries: string[]): string {
    if (entries.length === 0) return '';
    if (entries.length === 1) return entries[0];

    const prefix = entries[0].match(MemoryConsolidator.TOPIC_PATTERN)?.[1]?.trim() || '';
    const details: string[] = [];

    for (const entry of entries) {
      const detail = entry
        .replace(MemoryConsolidator.TOPIC_PATTERN, '')
        .trim()
        .replace(/^[:：]\s*/, '');
      details.push(detail);
    }

    if (prefix) {
      return `${prefix}: ${details.join('; ')}`;
    }
    return details.join('; ');
  }

  private prioritizeEntries(entries: string[]): string[] {
    const priorityKeywords = [
      'critical', 'urgent', 'important', 'security', 'compliance',
      'warning', 'bug', 'fix', 'required', 'mandatory',
    ];

    return [...entries].sort((a, b) => {
      const aScore = priorityKeywords.reduce(
        (score, kw) => score + (a.toLowerCase().includes(kw) ? 1 : 0),
        0,
      );
      const bScore = priorityKeywords.reduce(
        (score, kw) => score + (b.toLowerCase().includes(kw) ? 1 : 0),
        0,
      );
      return bScore - aScore;
    });
  }

  private removeStaleEntries(entries: string[]): string[] {
    const now = Date.now();
    const staleThresholdMs = MemoryConsolidator.STALE_THRESHOLD_DAYS * 24 * 60 * 60 * 1000;

    return entries.filter((entry) => {
      const dates = this.extractDates(entry);
      if (dates.length === 0) return true;

      const latestDate = dates[dates.length - 1];
      const timeDiff = now - latestDate.getTime();
      return timeDiff < staleThresholdMs;
    });
  }

  private removeDuplicateEntries(entries: string[]): string[] {
    const seen = new Set<string>();
    const result: string[] = [];

    for (const entry of entries) {
      const normalized = entry.trim().toLowerCase().replace(/\s+/g, ' ');
      if (!seen.has(normalized)) {
        seen.add(normalized);
        result.push(entry);
      }
    }

    return result;
  }

  private compactSimilarEntries(entries: string[], threshold: number): string[] {
    const groups: string[][] = [];
    const assigned = new Set<number>();

    for (let i = 0; i < entries.length; i++) {
      if (assigned.has(i)) continue;

      const group = [entries[i]];
      assigned.add(i);

      for (let j = i + 1; j < entries.length; j++) {
        if (assigned.has(j)) continue;

        if (this.areSemanticallyRelated(entries[i].toLowerCase(), entries[j].toLowerCase())) {
          group.push(entries[j]);
          assigned.add(j);
        }
      }

      groups.push(group);
    }

    const compacted: string[] = [];
    for (const group of groups) {
      if (group.length === 1) {
        compacted.push(group[0]);
      } else if (group.length <= threshold) {
        compacted.push(this.mergeEntriesInGroup(group));
      } else {
        compacted.push(group[0]);
      }
    }

    return compacted;
  }

  private extractDates(entry: string): Date[] {
    const dates: Date[] = [];
    let match: RegExpExecArray | null;

    const datePattern = /(\d{4}-\d{2}-\d{2})/g;
    while ((match = datePattern.exec(entry)) !== null) {
      const parsed = new Date(match[1] + 'T00:00:00Z');
      if (!isNaN(parsed.getTime())) {
        dates.push(parsed);
      }
    }

    dates.sort((a, b) => a.getTime() - b.getTime());
    return dates;
  }

  private findSharedTopicPrefix(a: string, b: string): string | null {
    const prefixA = a.match(MemoryConsolidator.TOPIC_PATTERN)?.[1]?.trim().toLowerCase();
    const prefixB = b.match(MemoryConsolidator.TOPIC_PATTERN)?.[1]?.trim().toLowerCase();

    if (prefixA && prefixB && prefixA === prefixB) {
      return prefixA;
    }

    return null;
  }

  private smartMerge(existing: string, newEntry: string, sharedPrefix: string): string {
    const existingDetail = existing
      .replace(MemoryConsolidator.TOPIC_PATTERN, '')
      .trim()
      .replace(/^[:：]\s*/, '');

    const newDetail = newEntry
      .replace(MemoryConsolidator.TOPIC_PATTERN, '')
      .trim()
      .replace(/^[:：]\s*/, '');

    if (existingDetail.toLowerCase().includes(newDetail.toLowerCase())) {
      return existing;
    }
    if (newDetail.toLowerCase().includes(existingDetail.toLowerCase())) {
      return `${sharedPrefix}: ${newDetail}`;
    }

    return `${sharedPrefix}: ${existingDetail}; ${newDetail}`;
  }

  private areSemanticallyRelated(a: string, b: string): boolean {
    const aTokens = new Set(
      a.split(/\s+/)
        .filter((t) => t.length > 3)
        .map((t) => t.replace(/[^a-z0-9]/g, '')),
    );
    const bTokens = new Set(
      b.split(/\s+/)
        .filter((t) => t.length > 3)
        .map((t) => t.replace(/[^a-z0-9]/g, '')),
    );

    if (aTokens.size === 0 || bTokens.size === 0) return false;

    let intersection = 0;
    for (const token of aTokens) {
      if (bTokens.has(token)) intersection++;
    }

    const union = new Set([...aTokens, ...bTokens]).size;
    const jaccard = union > 0 ? intersection / union : 0;

    return jaccard > 0.3;
  }
}
