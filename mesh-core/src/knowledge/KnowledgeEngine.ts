import type { Language } from '../types';
import {
  KnowledgeQuery, KnowledgeQueryResult, KnowledgeIndexConfig, DEFAULT_INDEXING_CONFIG,
  KnowledgeSource, KnowledgeDocument,
} from './types';
import { InMemoryKnowledgeStore } from './KnowledgeStore';
import { IndexingPipeline } from './IndexingPipeline';

export class KnowledgeEngine {
  private store: InMemoryKnowledgeStore;
  private pipeline: IndexingPipeline;
  private sources: KnowledgeSource[] = [];

  constructor(config?: Partial<KnowledgeIndexConfig>) {
    this.store = new InMemoryKnowledgeStore();
    this.pipeline = new IndexingPipeline(this.store, config);
  }

  addSource(source: KnowledgeSource): void {
    this.sources.push(source);
  }

  async indexAll(): Promise<void> {
    await this.pipeline.runSources(this.sources);
  }

  async indexFile(filePath: string, content: string, language: Language): Promise<void> {
    const { indexDocument } = await import('./KnowledgeSources');
    const doc = await indexDocument(filePath, content, language, DEFAULT_INDEXING_CONFIG);
    this.store.storeDocument(doc);
  }

  query(query: KnowledgeQuery): KnowledgeQueryResult {
    return this.store.query(query);
  }

  getDocument(path: string): KnowledgeDocument | null {
    return this.store.getDocument(path);
  }

  getStore(): InMemoryKnowledgeStore {
    return this.store;
  }

  getStats(): Record<string, number> {
    return this.store.getStats();
  }

  clear(): void {
    this.store.clear();
  }

  onPipelineEvent(callback: (event: any) => void): void {
    this.pipeline.on('event', callback);
  }
}
