/**
 * Memory - In-memory storage implementation for development/testing
 */

import {
  MemoryItem,
  ContextQuery,
  ContextResult,
  MemoryScope,
  EmbeddingProvider,
  StorageBackend,
  Language,
  Framework,
} from '../types';

export class InMemoryStorage implements StorageBackend {
  name = 'in_memory';
  private items: Map<string, MemoryItem> = new Map();
  private scopeIndex: Map<MemoryScope, Set<string>> = new Map();
  private languageIndex: Map<string, Set<string>> = new Map();
  private frameworkIndex: Map<string, Set<string>> = new Map();
  private tagIndex: Map<string, Set<string>> = new Map();
  private initialized = false;

  async init(config: Record<string, unknown>): Promise<void> {
    this.initialized = true;
  }

  async initialize(): Promise<void> {
    this.initialized = true;
  }

  async shutdown(): Promise<void> {
    this.items.clear();
    this.scopeIndex.clear();
    this.languageIndex.clear();
    this.frameworkIndex.clear();
    this.tagIndex.clear();
    this.initialized = false;
  }

  async store(item: MemoryItem): Promise<void> {
    this.items.set(item.id, item);
    
    if (!this.scopeIndex.has(item.scope)) {
      this.scopeIndex.set(item.scope, new Set());
    }
    this.scopeIndex.get(item.scope)!.add(item.id);

    if (item.language) {
      if (!this.languageIndex.has(item.language)) {
        this.languageIndex.set(item.language, new Set());
      }
      this.languageIndex.get(item.language)!.add(item.id);
    }

    if (item.framework) {
      if (!this.frameworkIndex.has(item.framework)) {
        this.frameworkIndex.set(item.framework, new Set());
      }
      this.frameworkIndex.get(item.framework)!.add(item.id);
    }

    for (const tag of item.tags) {
      if (!this.tagIndex.has(tag)) {
        this.tagIndex.set(tag, new Set());
      }
      this.tagIndex.get(tag)!.add(item.id);
    }
  }

  async storeBatch(items: MemoryItem[]): Promise<void> {
    for (const item of items) {
      await this.store(item);
    }
  }

  async getById(id: string): Promise<MemoryItem | null> {
    return this.items.get(id) || null;
  }

  async update(id: string, updates: Partial<MemoryItem>): Promise<void> {
    const item = this.items.get(id);
    if (!item) return;
    const updated = { ...item, ...updates, updatedAt: Date.now() };
    this.items.set(id, updated);
  }

  async updateAccess(id: string): Promise<void> {
    const item = this.items.get(id);
    if (!item) return;
    item.metadata.accessedAt = Date.now();
    item.metadata.accessCount = (item.metadata.accessCount || 0) + 1;
    item.lastAccessedAt = Date.now();
    item.updatedAt = Date.now();
    this.items.set(id, item);
  }

  async delete(id: string): Promise<void> {
    const item = this.items.get(id);
    if (!item) return;

    this.items.delete(id);
    this.scopeIndex.get(item.scope)?.delete(id);
    item.language && this.languageIndex.get(item.language)?.delete(id);
    item.framework && this.frameworkIndex.get(item.framework)?.delete(id);
    for (const tag of item.tags) {
      this.tagIndex.get(tag)?.delete(id);
    }
  }

  async deleteByScope(scope: MemoryScope): Promise<number> {
    const ids = this.scopeIndex.get(scope) || new Set();
    let count = 0;
    for (const id of ids) {
      await this.delete(id);
      count++;
    }
    return count;
  }

  async getByScope(scope: MemoryScope, limit?: number): Promise<MemoryItem[]> {
    const ids = this.scopeIndex.get(scope) || new Set();
    const items: MemoryItem[] = [];
    for (const id of ids) {
      const item = this.items.get(id);
      if (item) items.push(item);
      if (limit && items.length >= limit) break;
    }
    return items.sort((a, b) => b.createdAt - a.createdAt);
  }

  async query(query: ContextQuery): Promise<ContextResult> {
    const { scopes, language, framework, tags, limit = 10, minScore = 0.7, queryEmbedding } = query;
    
    let candidateIds = new Set<string>();
    let first = true;

    for (const scope of scopes) {
      const scopeIds = this.scopeIndex.get(scope) || new Set();
      if (first) {
        candidateIds = new Set(scopeIds);
        first = false;
      } else {
        candidateIds = new Set([...candidateIds].filter(id => scopeIds.has(id)));
      }
    }

    if (language) {
      const langIds = this.languageIndex.get(language) || new Set();
      candidateIds = new Set([...candidateIds].filter(id => langIds.has(id)));
    }

    if (framework) {
      const fwIds = this.frameworkIndex.get(framework) || new Set();
      candidateIds = new Set([...candidateIds].filter(id => fwIds.has(id)));
    }

    if (tags && tags.length > 0) {
      for (const tag of tags) {
        const tagIds = this.tagIndex.get(tag) || new Set();
        candidateIds = new Set([...candidateIds].filter(id => tagIds.has(id)));
      }
    }

    const results = [];
    for (const id of candidateIds) {
      const item = this.items.get(id);
      if (!item) continue;

      if (queryEmbedding && queryEmbedding.length > 0) {
        const score = this.cosineSimilarity(queryEmbedding, item.embedding || []);
        if (score >= (minScore || 0.7)) {
          results.push({ item, score });
        }
      } else {
        results.push({ item, score: 1 });
      }
    }

    return {
      items: results
        .sort((a, b) => b.score - a.score)
        .slice(0, limit)
        .map(r => r.item),
      totalCount: results.length,
      queryTimeMs: 0,
    };
  }

  private cosineSimilarity(a: number[], b: number[]): number {
    if (!a || !b || a.length !== b.length) return 0;
    let dot = 0, normA = 0, normB = 0;
    for (let i = 0; i < a.length; i++) {
      dot += a[i] * b[i];
      normA += a[i] * a[i];
      normB += b[i] * b[i];
    }
    return dot / (Math.sqrt(normA) * Math.sqrt(normB));
  }

  async close(): Promise<void> {
    await this.shutdown();
  }

  async getStats(): Promise<any> {
    const byScope: Record<string, number> = {};
    const byLanguage: Record<string, number> = {};
    const byFramework: Record<string, number> = {};

    for (const [scope, ids] of this.scopeIndex) {
      byScope[scope] = ids.size;
    }

    for (const [lang, ids] of this.languageIndex) {
      byLanguage[lang] = ids.size;
    }

    for (const [fw, ids] of this.frameworkIndex) {
      byFramework[fw] = ids.size;
    }

    let storageSizeBytes = 0;
    for (const item of this.items.values()) {
      storageSizeBytes += JSON.stringify(item).length * 2;
    }

    return {
      totalItems: this.items.size,
      byScope,
      byLanguage,
      byFramework,
      storageSizeBytes,
      lastConsolidation: Date.now(),
    };
  }
}

export class LocalEmbedder implements EmbeddingProvider {
  name = 'local';
  dimensions = 384;
  private initialized = false;

  async initialize(): Promise<void> {
    this.initialized = true;
  }

  async shutdown(): Promise<void> {
    this.initialized = false;
  }

  async embed(text: string): Promise<number[]> {
    if (!this.initialized) await this.initialize();
    
    const hash = this.hashString(text);
    const embedding = new Array(this.dimensions).fill(0);
    
    for (let i = 0; i < this.dimensions; i++) {
      embedding[i] = Math.sin(hash + i) * 0.5 + 0.5;
    }
    
    const norm = Math.sqrt(embedding.reduce((sum, val) => sum + val * val, 0));
    return embedding.map(val => val / norm);
  }

  async embedBatch(texts: string[]): Promise<number[][]> {
    return Promise.all(texts.map(t => this.embed(t)));
  }

  getDimensions(): number {
    return this.dimensions;
  }

  private hashString(str: string): number {
    let hash = 0;
    for (let i = 0; i < str.length; i++) {
      const char = str.charCodeAt(i);
      hash = ((hash << 5) - hash) + char;
      hash = hash & hash;
    }
    return hash;
  }
}