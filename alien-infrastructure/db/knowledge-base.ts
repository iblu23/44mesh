import { drizzle } from 'drizzle-orm/node-postgres';
import { Pool } from 'pg';
import { eq, and, desc, sql } from 'drizzle-orm';
import {
  agentKnowledge,
  agentKnowledgeBases,
  type AgentKnowledge,
  type NewAgentKnowledge,
  type AgentKnowledgeBase,
  type NewAgentKnowledgeBase,
} from './agent-schema';

export interface KnowledgeConfig {
  connectionString?: string;
  pool?: Pool;
  embeddingModel?: string;
  embeddingDimension?: number;
  embeddingApiUrl?: string;
}

export interface SearchOptions {
  knowledgeBaseId?: string;
  contentType?: string;
  accessLevel?: string;
  tags?: string[];
  source?: string;
  limit?: number;
  minSimilarity?: number;
  metadata?: Record<string, unknown>;
}

export interface ChunkingOptions {
  strategy: 'fixed' | 'recursive' | 'semantic' | 'agentic' | 'document';
  chunkSize?: number;
  chunkOverlap?: number;
  separators?: string[];
}

export class PgVectorKnowledgeBase {
  private db: ReturnType<typeof drizzle>;
  private config: KnowledgeConfig;
  private chunkingStrategies: Map<string, ChunkingStrategy>;

  constructor(config: KnowledgeConfig = {}) {
    this.config = {
      embeddingModel: config.embeddingModel || process.env.EMBEDDING_MODEL || 'text-embedding-3-small',
      embeddingDimension: config.embeddingDimension || 1536,
      embeddingApiUrl: config.embeddingApiUrl || process.env.EMBEDDING_API_URL || 'http://localhost:8000',
      ...config,
    };

    const pool = config.pool || new Pool({
      connectionString: config.connectionString || process.env.DATABASE_URL,
    });
    this.db = drizzle(pool);

    this.chunkingStrategies = new Map([
      ['fixed', new FixedSizeChunking()],
      ['recursive', new RecursiveChunking()],
      ['semantic', new SemanticChunking()],
      ['agentic', new AgenticChunking()],
      ['document', new DocumentChunking()],
    ]);
  }

  // Knowledge Base Management
  async createKnowledgeBase(kb: NewAgentKnowledgeBase): Promise<AgentKnowledgeBase> {
    const result = await this.db.insert(agentKnowledgeBases).values(kb).returning();
    return result[0];
  }

  async getKnowledgeBase(kbId: string): Promise<AgentKnowledgeBase | null> {
    const result = await this.db
      .select()
      .from(agentKnowledgeBases)
      .where(eq(agentKnowledgeBases.id, kbId))
      .limit(1);
    return result[0] ?? null;
  }

  async listKnowledgeBases(tenantId: string): Promise<AgentKnowledgeBase[]> {
    return this.db
      .select()
      .from(agentKnowledgeBases)
      .where(eq(agentKnowledgeBases.tenantId, tenantId))
      .orderBy(desc(agentKnowledgeBases.createdAt));
  }

  async updateKnowledgeBase(kbId: string, updates: Partial<AgentKnowledgeBase>): Promise<void> {
    await this.db
      .update(agentKnowledgeBases)
      .set({ ...updates, updatedAt: new Date() })
      .where(eq(agentKnowledgeBases.id, kbId));
  }

  async deleteKnowledgeBase(kbId: string): Promise<void> {
    await this.db.delete(agentKnowledgeBases).where(eq(agentKnowledgeBases.id, kbId));
  }

  // Document Ingestion
  async ingestDocument(
    kbId: string,
    document: {
      content: string;
      contentType: string;
      source: string;
      sourceId?: string;
      metadata?: Record<string, unknown>;
      tags?: string[];
      accessLevel?: string;
      chunking?: ChunkingOptions;
    }
  ): Promise<AgentKnowledge[]> {
    const kb = await this.getKnowledgeBase(kbId);
    if (!kb) throw new Error(`Knowledge base ${kbId} not found`);

    const strategy = this.chunkingStrategies.get(document.chunking?.strategy || kb.chunkingStrategy || 'recursive');
    if (!strategy) throw new Error(`Unknown chunking strategy: ${document.chunking?.strategy}`);

    const chunks = await strategy.chunk(document.content, document.chunking || {
      strategy: document.chunking?.strategy || 'recursive',
      chunkSize: document.chunking?.chunkSize || 1000,
      chunkOverlap: document.chunking?.chunkOverlap || 200,
    });

    const embeddings = await this.generateEmbeddings(chunks.map(c => c.content));

    const results: AgentKnowledge[] = [];
    for (let i = 0; i < chunks.length; i++) {
      const chunk = chunks[i];
      const embedding = embeddings[i];

      const knowledge: NewAgentKnowledge = {
        tenantId: kb.tenantId,
        knowledgeBaseId: kbId,
        content: chunk.content,
        contentType: document.contentType,
        source: document.source,
        sourceId: document.sourceId,
        embedding: JSON.stringify(embedding),
        embeddingModel: this.config.embeddingModel,
        metadata: {
          ...document.metadata,
          chunkIndex: i,
          totalChunks: chunks.length,
          chunkStart: chunk.start,
          chunkEnd: chunk.end,
        },
        tags: document.tags || [],
        accessLevel: document.accessLevel || 'internal',
      };

      const result = await this.db.insert(agentKnowledge).values(knowledge).returning();
      results.push(result[0]);
    }

    await this.updateKnowledgeBase(kbId, {
      documentCount: sql`${agentKnowledgeBases.documentCount} + 1`,
      chunkCount: sql`${agentKnowledgeBases.chunkCount} + ${chunks.length}`,
      updatedAt: new Date(),
    });

    return results;
  }

  async ingestFromUrl(
    kbId: string,
    url: string,
    options?: {
      contentType?: string;
      metadata?: Record<string, unknown>;
      tags?: string[];
      accessLevel?: string;
    }
  ): Promise<AgentKnowledge[]> {
    const response = await fetch(url);
    const content = await response.text();

    const metadata = {
      ...options?.metadata,
      url,
      fetchedAt: new Date().toISOString(),
      contentLength: content.length,
    };

    return this.ingestDocument(kbId, {
      content,
      contentType: options?.contentType || 'web',
      source: 'url',
      sourceId: url,
      metadata,
      tags: options?.tags,
      accessLevel: options?.accessLevel,
    });
  }

  async ingestFromFile(
    kbId: string,
    file: Buffer,
    filename: string,
    options?: {
      contentType?: string;
      metadata?: Record<string, unknown>;
      tags?: string[];
      accessLevel?: string;
    }
  ): Promise<AgentKnowledge[]> {
    const content = await this.parseFile(file, filename);

    return this.ingestDocument(kbId, {
      content,
      contentType: options?.contentType || 'document',
      source: 'file',
      sourceId: filename,
      metadata: { ...options?.metadata, filename, size: file.length },
      tags: options?.tags,
      accessLevel: options?.accessLevel,
    });
  }

  // Search
  async search(
    query: string,
    tenantId: string,
    options: SearchOptions = {}
  ): Promise<{ results: AgentKnowledge[]; queryEmbedding: number[] }> {
    const {
      knowledgeBaseId,
      contentType,
      accessLevel = 'internal',
      tags,
      source,
      limit = 10,
      minSimilarity = 0.7,
      metadata,
    } = options;

    const queryEmbedding = await this.generateEmbedding(query);
    const embeddingJson = JSON.stringify(queryEmbedding);

    const conditions = [
      eq(agentKnowledge.tenantId, tenantId),
      eq(agentKnowledge.accessLevel, accessLevel),
    ];

    if (knowledgeBaseId) conditions.push(eq(agentKnowledge.knowledgeBaseId, knowledgeBaseId));
    if (contentType) conditions.push(eq(agentKnowledge.contentType, contentType));
    if (source) conditions.push(eq(agentKnowledge.source, source));
    if (tags && tags.length > 0) {
      conditions.push(sql`${agentKnowledge.tags} && ${tags}`);
    }
    if (metadata) {
      for (const [key, value] of Object.entries(metadata)) {
        conditions.push(sql`${agentKnowledge.metadata}->>${key} = ${value}`);
      }
    }

    const similarity = sql`1 - (${agentKnowledge.embedding} <=> ${embeddingJson}::vector)`;

    const results = await this.db
      .select({
        ...agentKnowledge,
        similarity,
      })
      .from(agentKnowledge)
      .where(and(...conditions, sql`${similarity} > ${minSimilarity}`))
      .orderBy(desc(similarity))
      .limit(limit);

    return { results: results as AgentKnowledge[], queryEmbedding };
  }

  async hybridSearch(
    query: string,
    tenantId: string,
    options: SearchOptions & { bm25Weight?: number; vectorWeight?: number } = {}
  ): Promise<{ results: AgentKnowledge[]; queryEmbedding: number[] }> {
    const { bm25Weight = 0.3, vectorWeight = 0.7, ...searchOptions } = options;

    const queryEmbedding = await this.generateEmbedding(query);
    const embeddingJson = JSON.stringify(queryEmbedding);

    const conditions = [
      eq(agentKnowledge.tenantId, tenantId),
      eq(agentKnowledge.accessLevel, searchOptions.accessLevel || 'internal'),
    ];

    if (searchOptions.knowledgeBaseId) {
      conditions.push(eq(agentKnowledge.knowledgeBaseId, searchOptions.knowledgeBaseId));
    }

    const vectorSimilarity = sql`1 - (${agentKnowledge.embedding} <=> ${embeddingJson}::vector)`;
    const bm25Score = sql`ts_rank_cd(to_tsvector('polish', ${agentKnowledge.content}), plainto_tsquery('polish', ${query}))`;

    const hybridScore = sql`${vectorWeight} * ${vectorSimilarity} + ${bm25Weight} * ${bm25Score}`;

    const results = await this.db
      .select({
        ...agentKnowledge,
        vectorSimilarity,
        bm25Score,
        hybridScore,
      })
      .from(agentKnowledge)
      .where(and(...conditions))
      .orderBy(desc(hybridScore))
      .limit(searchOptions.limit || 10);

    return { results: results as AgentKnowledge[], queryEmbedding };
  }

  // Knowledge Entry Management
  async getEntry(entryId: number): Promise<AgentKnowledge | null> {
    const result = await this.db.select().from(agentKnowledge).where(eq(agentKnowledge.id, entryId)).limit(1);
    return result[0] ?? null;
  }

  async updateEntry(entryId: number, updates: Partial<AgentKnowledge>): Promise<void> {
    await this.db.update(agentKnowledge).set({ ...updates, updatedAt: new Date() }).where(eq(agentKnowledge.id, entryId));
  }

  async deleteEntry(entryId: number): Promise<void> {
    await this.db.delete(agentKnowledge).where(eq(agentKnowledge.id, entryId));
  }

  async deleteEntriesBySource(knowledgeBaseId: string, source: string, sourceId?: string): Promise<number> {
    const conditions = [eq(agentKnowledge.knowledgeBaseId, knowledgeBaseId), eq(agentKnowledge.source, source)];
    if (sourceId) conditions.push(eq(agentKnowledge.sourceId, sourceId));

    const result = await this.db.delete(agentKnowledge).where(and(...conditions));
    return result.rowCount ?? 0;
  }

  async rebuildEmbeddings(knowledgeBaseId: string): Promise<number> {
    const entries = await this.db
      .select()
      .from(agentKnowledge)
      .where(eq(agentKnowledge.knowledgeBaseId, knowledgeBaseId));

    const contents = entries.map(e => e.content);
    const embeddings = await this.generateEmbeddings(contents);

    let updated = 0;
    for (let i = 0; i < entries.length; i++) {
      await this.db
        .update(agentKnowledge)
        .set({ embedding: JSON.stringify(embeddings[i]), updatedAt: new Date() })
        .where(eq(agentKnowledge.id, entries[i].id));
      updated++;
    }

    await this.updateKnowledgeBase(knowledgeBaseId, { updatedAt: new Date() });
    return updated;
  }

  // Statistics
  async getStats(knowledgeBaseId: string): Promise<{
    documentCount: number;
    chunkCount: number;
    totalContentLength: number;
    contentTypes: Record<string, number>;
    sources: Record<string, number>;
  }> {
    const entries = await this.db
      .select()
      .from(agentKnowledge)
      .where(eq(agentKnowledge.knowledgeBaseId, knowledgeBaseId));

    const stats = {
      documentCount: 0,
      chunkCount: entries.length,
      totalContentLength: 0,
      contentTypes: {} as Record<string, number>,
      sources: {} as Record<string, number>,
    };

    const docIds = new Set<string>();
    for (const entry of entries) {
      if (entry.sourceId) docIds.add(entry.sourceId);
      stats.totalContentLength += entry.content.length;
      stats.contentTypes[entry.contentType] = (stats.contentTypes[entry.contentType] || 0) + 1;
      stats.sources[entry.source] = (stats.sources[entry.source] || 0) + 1;
    }
    stats.documentCount = docIds.size;

    return stats;
  }

  // Embedding generation
  private async generateEmbedding(text: string): Promise<number[]> {
    const response = await fetch(`${this.config.embeddingApiUrl}/embed`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text, model: this.config.embeddingModel }),
    });
    const data = await response.json();
    return data.embedding;
  }

  private async generateEmbeddings(texts: string[]): Promise<number[][]> {
    const response = await fetch(`${this.config.embeddingApiUrl}/embed/batch`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ texts, model: this.config.embeddingModel }),
    });
    const data = await response.json();
    return data.embeddings;
  }

  // File parsing
  private async parseFile(file: Buffer, filename: string): Promise<string> {
    const ext = filename.split('.').pop()?.toLowerCase();

    switch (ext) {
      case 'pdf':
        return `[PDF content from ${filename}]`;
      case 'docx':
        return `[DOCX content from ${filename}]`;
      case 'txt':
      case 'md':
      case 'json':
      case 'csv':
        return file.toString('utf-8');
      default:
        return file.toString('utf-8');
    }
  }

  // Health check
  async healthCheck(): Promise<{ healthy: boolean; latencyMs: number }> {
    const start = Date.now();
    try {
      await this.db.execute(sql`SELECT 1`);
      return { healthy: true, latencyMs: Date.now() - start };
    } catch {
      return { healthy: false, latencyMs: Date.now() - start };
    }
  }
}

// Chunking Strategies
interface ChunkingStrategy {
  chunk(text: string, options: ChunkingOptions): Promise<Array<{ content: string; start: number; end: number }>>;
}

class FixedSizeChunking implements ChunkingStrategy {
  async chunk(text: string, options: ChunkingOptions): Promise<Array<{ content: string; start: number; end: number }>> {
    const chunkSize = options.chunkSize || 1000;
    const overlap = options.chunkOverlap || 200;
    const chunks: Array<{ content: string; start: number; end: number }> = [];

    for (let i = 0; i < text.length; i += chunkSize - overlap) {
      const end = Math.min(i + chunkSize, text.length);
      chunks.push({
        content: text.slice(i, end),
        start: i,
        end,
      });
      if (end === text.length) break;
    }

    return chunks;
  }
}

class RecursiveChunking implements ChunkingStrategy {
  async chunk(text: string, options: ChunkingOptions): Promise<Array<{ content: string; start: number; end: number }>> {
    const chunkSize = options.chunkSize || 1000;
    const overlap = options.chunkOverlap || 200;
    const separators = options.separators || ['\n\n', '\n', '. ', ' ', ''];

    function splitText(text: string, separators: string[]): string[] {
      if (separators.length === 0) return [text];
      const separator = separators[0];
      const parts = text.split(separator);
      if (parts.length === 1) return splitText(text, separators.slice(1));

      const chunks: string[] = [];
      let current = '';
      for (const part of parts) {
        if (current.length + part.length + separator.length <= chunkSize) {
          current += (current ? separator : '') + part;
        } else {
          if (current) chunks.push(current);
          current = part;
        }
      }
      if (current) chunks.push(current);
      return chunks;
    }

    const initialChunks = splitText(text, separators);
    const chunks: Array<{ content: string; start: number; end: number }> = [];
    let position = 0;

    for (const chunk of initialChunks) {
      if (chunk.length <= chunkSize) {
        chunks.push({ content: chunk, start: position, end: position + chunk.length });
      } else {
        for (let i = 0; i < chunk.length; i += chunkSize - overlap) {
          const end = Math.min(i + chunkSize, chunk.length);
          chunks.push({ content: chunk.slice(i, end), start: position + i, end: position + end });
        }
      }
      position += chunk.length + 1;
    }

    return chunks;
  }
}

class SemanticChunking implements ChunkingStrategy {
  async chunk(text: string, options: ChunkingOptions): Promise<Array<{ content: string; start: number; end: number }>> {
    return new RecursiveChunking().chunk(text, options);
  }
}

class AgenticChunking implements ChunkingStrategy {
  async chunk(text: string, options: ChunkingOptions): Promise<Array<{ content: string; start: number; end: number }>> {
    return new RecursiveChunking().chunk(text, options);
  }
}

class DocumentChunking implements ChunkingStrategy {
  async chunk(text: string, options: ChunkingOptions): Promise<Array<{ content: string; start: number; end: number }>> {
    const chunks: Array<{ content: string; start: number; end: number }> = [];
    const sections = text.split(/\n#{1,6}\s+/);

    let position = 0;
    for (const section of sections) {
      if (section.trim()) {
        chunks.push({ content: section.trim(), start: position, end: position + section.length });
      }
      position += section.length + 1;
    }

    return chunks.length > 0 ? chunks : new RecursiveChunking().chunk(text, options);
  }
}

export function createKnowledgeBase(config: KnowledgeConfig = {}): PgVectorKnowledgeBase {
  return new PgVectorKnowledgeBase(config);
}