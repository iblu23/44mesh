import type { Language } from '../types';
import { KnowledgeSource, KnowledgeIndexConfig, DEFAULT_INDEXING_CONFIG, KnowledgeDocument, detectLanguage } from './types';
import { InMemoryKnowledgeStore } from './KnowledgeStore';
import { indexDocument } from './KnowledgeSources';
import { EventEmitter } from 'events';

export interface PipelineEvent {
  type: 'source_start' | 'source_complete' | 'document_indexed' | 'pipeline_complete' | 'error';
  source?: string;
  document?: string;
  language?: string;
  duration?: number;
  total?: number;
  error?: string;
  timestamp: number;
}

export class IndexingPipeline extends EventEmitter {
  private store: InMemoryKnowledgeStore;
  private config: KnowledgeIndexConfig;
  private running = false;

  constructor(store: InMemoryKnowledgeStore, config?: Partial<KnowledgeIndexConfig>) {
    super();
    this.store = store;
    this.config = { ...DEFAULT_INDEXING_CONFIG, ...config };
  }

  private emitEvent(event: PipelineEvent): void {
    this.emit('event', event);
  }

  private async batchProcess(batch: { path: string; content: string; language: import('../types').Language }[]): Promise<KnowledgeDocument[]> {
    const docs: KnowledgeDocument[] = [];
    for (const { path: filePath, content, language } of batch) {
      try {
        const doc = await indexDocument(filePath, content, language, this.config as any);
        docs.push(doc);
        this.emitEvent({
          type: 'document_indexed',
          document: filePath,
          language,
          timestamp: Date.now(),
        });
      } catch (err) {
        this.emitEvent({
          type: 'error',
          document: filePath,
          error: String(err),
          timestamp: Date.now(),
        });
      }
    }
    return docs;
  }

  async runSources(sources: KnowledgeSource[]): Promise<InMemoryKnowledgeStore> {
    this.running = true;
    const startTime = Date.now();
    let totalDocuments = 0;

    for (const source of sources) {
      this.emitEvent({
        type: 'source_start',
        source: source.name,
        timestamp: Date.now(),
      });

      try {
        const documents = await source.fetchDocuments();
        const batches = this.chunkArray(documents, this.config.batchSize);

        for (const batch of batches) {
      const docs = await this.batchProcess(batch as any);
      for (const doc of docs) {
            this.store.storeDocument(doc);
            totalDocuments++;
          }
        }

        this.emitEvent({
          type: 'source_complete',
          source: source.name,
          duration: Date.now() - startTime,
          total: documents.length,
          timestamp: Date.now(),
        });
      } catch (err) {
        this.emitEvent({
          type: 'error',
          source: source.name,
          error: String(err),
          timestamp: Date.now(),
        });
      }
    }

    this.running = false;
    this.emitEvent({
      type: 'pipeline_complete',
      total: totalDocuments,
      duration: Date.now() - startTime,
      timestamp: Date.now(),
    });

    return this.store;
  }

  isRunning(): boolean {
    return this.running;
  }

  private chunkArray<T>(arr: T[], size: number): T[][] {
    const result: T[][] = [];
    for (let i = 0; i < arr.length; i += size) {
      result.push(arr.slice(i, i + size));
    }
    return result;
  }
}
