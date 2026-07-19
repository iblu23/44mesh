import { drizzle } from 'drizzle-orm/node-postgres';
import { Pool } from 'pg';
import { eq, and, desc, sql, ilike, or, gte, lte } from 'drizzle-orm';
import {
  agentSessions,
  agentMessages,
  agentRuns,
  agentMemory,
  agentKnowledge,
  agentKnowledgeBases,
  agentTools,
  agentMetrics,
  type AgentSession,
  type NewAgentSession,
  type AgentMessage,
  type NewAgentMessage,
  type AgentRun,
  type NewAgentRun,
  type AgentMemory,
  type NewAgentMemory,
  type AgentKnowledge,
  type NewAgentKnowledge,
  type AgentKnowledgeBase,
  type NewAgentKnowledgeBase,
  type AgentTool,
  type NewAgentTool,
  type AgentMetric,
  type NewAgentMetric,
} from './agent-schema';

export interface StorageConfig {
  connectionString?: string;
  pool?: Pool;
}

export class PostgresAgentStorage {
  private db: ReturnType<typeof drizzle>;
  private config: StorageConfig;

  constructor(config: StorageConfig = {}) {
    this.config = config;
    const pool = config.pool || new Pool({
      connectionString: config.connectionString || process.env.DATABASE_URL,
    });
    this.db = drizzle(pool);
  }

  // Session Management
  async createSession(session: NewAgentSession): Promise<AgentSession> {
    const result = await this.db.insert(agentSessions).values(session).returning();
    return result[0];
  }

  async getSession(sessionId: string): Promise<AgentSession | null> {
    const result = await this.db
      .select()
      .from(agentSessions)
      .where(eq(agentSessions.sessionId, sessionId))
      .limit(1);
    return result[0] ?? null;
  }

  async getSessionById(id: number): Promise<AgentSession | null> {
    const result = await this.db
      .select()
      .from(agentSessions)
      .where(eq(agentSessions.id, id))
      .limit(1);
    return result[0] ?? null;
  }

  async updateSession(sessionId: string, updates: Partial<AgentSession>): Promise<void> {
    await this.db
      .update(agentSessions)
      .set({ ...updates, updatedAt: new Date() })
      .where(eq(agentSessions.sessionId, sessionId));
  }

  async deleteSession(sessionId: string): Promise<void> {
    await this.db.delete(agentSessions).where(eq(agentSessions.sessionId, sessionId));
  }

  async listSessions(tenantId?: string, userId?: string, limit = 50): Promise<AgentSession[]> {
    const conditions = [];
    if (tenantId) conditions.push(eq(agentSessions.tenantId, tenantId));
    if (userId) conditions.push(eq(agentSessions.userId, userId));

    return this.db
      .select()
      .from(agentSessions)
      .where(conditions.length > 0 ? and(...conditions) : undefined)
      .orderBy(desc(agentSessions.updatedAt))
      .limit(limit);
  }

  async searchSessions(query: string, tenantId?: string, userId?: string, limit = 10): Promise<AgentSession[]> {
    const conditions = [
      or(
        ilike(agentSessions.sessionId, `%${query}%`),
        sql`${agentSessions.metadata}::text ILIKE ${`%${query}%`}`
      )!
    ];

    if (tenantId) conditions.push(eq(agentSessions.tenantId, tenantId));
    if (userId) conditions.push(eq(agentSessions.userId, userId));

    return this.db
      .select()
      .from(agentSessions)
      .where(and(...conditions))
      .orderBy(desc(agentSessions.updatedAt))
      .limit(limit);
  }

  // Message Management
  async addMessage(message: NewAgentMessage): Promise<AgentMessage> {
    const result = await this.db.insert(agentMessages).values(message).returning();
    return result[0];
  }

  async getMessages(sessionId: string, limit = 100): Promise<AgentMessage[]> {
    return this.db
      .select()
      .from(agentMessages)
      .where(eq(agentMessages.sessionId, sessionId))
      .orderBy(desc(agentMessages.createdAt))
      .limit(limit);
  }

  async deleteMessages(sessionId: string): Promise<void> {
    await this.db.delete(agentMessages).where(eq(agentMessages.sessionId, sessionId));
  }

  // Run Management
  async createRun(run: NewAgentRun): Promise<AgentRun> {
    const result = await this.db.insert(agentRuns).values(run).returning();
    return result[0];
  }

  async getRun(runId: number): Promise<AgentRun | null> {
    const result = await this.db.select().from(agentRuns).where(eq(agentRuns.id, runId)).limit(1);
    return result[0] ?? null;
  }

  async updateRun(runId: number, updates: Partial<AgentRun>): Promise<void> {
    await this.db.update(agentRuns).set(updates).where(eq(agentRuns.id, runId));
  }

  async completeRun(runId: number, output: Record<string, unknown>, durationMs: number, tokensUsed: number): Promise<void> {
    await this.db
      .update(agentRuns)
      .set({
        status: 'completed',
        output,
        durationMs,
        tokensUsed,
        completedAt: new Date(),
      })
      .where(eq(agentRuns.id, runId));
  }

  async failRun(runId: number, error: string, durationMs: number): Promise<void> {
    await this.db
      .update(agentRuns)
      .set({
        status: 'failed',
        error,
        durationMs,
        completedAt: new Date(),
      })
      .where(eq(agentRuns.id, runId));
  }

  async listRuns(
    sessionId?: number,
    agentId?: string,
    status?: string,
    limit = 50
  ): Promise<AgentRun[]> {
    const conditions = [];
    if (sessionId) conditions.push(eq(agentRuns.sessionId, sessionId));
    if (agentId) conditions.push(eq(agentRuns.agentId, agentId));
    if (status) conditions.push(eq(agentRuns.status, status));

    return this.db
      .select()
      .from(agentRuns)
      .where(conditions.length > 0 ? and(...conditions) : undefined)
      .orderBy(desc(agentRuns.startedAt))
      .limit(limit);
  }

  // Memory Management
  async storeMemory(memory: NewAgentMemory): Promise<AgentMemory> {
    const result = await this.db.insert(agentMemory).values(memory).returning();
    return result[0];
  }

  async getMemory(memoryId: number): Promise<AgentMemory | null> {
    const result = await this.db.select().from(agentMemory).where(eq(agentMemory.id, memoryId)).limit(1);
    return result[0] ?? null;
  }

  async searchMemory(
    queryEmbedding: number[],
    tenantId: string,
    options?: {
      agentId?: string;
      userId?: string;
      memoryType?: string;
      minImportance?: number;
      limit?: number;
    }
  ): Promise<AgentMemory[]> {
    const { agentId, userId, memoryType, minImportance = 1, limit = 10 } = options ?? {};

    const conditions = [
      eq(agentMemory.tenantId, tenantId),
      gte(agentMemory.importance, minImportance),
    ];

    if (agentId) conditions.push(eq(agentMemory.agentId, agentId));
    if (userId) conditions.push(eq(agentMemory.userId, userId));
    if (memoryType) conditions.push(eq(agentMemory.memoryType, memoryType));

    const embeddingJson = JSON.stringify(queryEmbedding);
    const similarity = sql`1 - (${agentMemory.embedding} <=> ${embeddingJson}::vector)`;

    return this.db
      .select()
      .from(agentMemory)
      .where(and(...conditions, sql`${similarity} > 0.7`))
      .orderBy(desc(similarity))
      .limit(limit);
  }

  async listMemory(tenantId: string, options?: { agentId?: string; userId?: string; limit?: number }): Promise<AgentMemory[]> {
    const { agentId, userId, limit = 50 } = options ?? {};
    const conditions = [eq(agentMemory.tenantId, tenantId)];
    if (agentId) conditions.push(eq(agentMemory.agentId, agentId));
    if (userId) conditions.push(eq(agentMemory.userId, userId));

    return this.db
      .select()
      .from(agentMemory)
      .where(and(...conditions))
      .orderBy(desc(agentMemory.createdAt))
      .limit(limit);
  }

  async deleteMemory(memoryId: number): Promise<void> {
    await this.db.delete(agentMemory).where(eq(agentMemory.id, memoryId));
  }

  async cleanupExpiredMemory(): Promise<number> {
    const result = await this.db
      .delete(agentMemory)
      .where(and(lte(agentMemory.expiresAt, new Date()), sql`${agentMemory.expiresAt} IS NOT NULL`));
    return result.rowCount ?? 0;
  }

  // Knowledge Management
  async addKnowledge(knowledge: NewAgentKnowledge): Promise<AgentKnowledge> {
    const result = await this.db.insert(agentKnowledge).values(knowledge).returning();
    return result[0];
  }

  async getKnowledge(knowledgeId: number): Promise<AgentKnowledge | null> {
    const result = await this.db.select().from(agentKnowledge).where(eq(agentKnowledge.id, knowledgeId)).limit(1);
    return result[0] ?? null;
  }

  async searchKnowledge(
    queryEmbedding: number[],
    tenantId: string,
    options?: {
      knowledgeBaseId?: string;
      contentType?: string;
      accessLevel?: string;
      tags?: string[];
      limit?: number;
    }
  ): Promise<AgentKnowledge[]> {
    const { knowledgeBaseId, contentType, accessLevel = 'internal', tags, limit = 10 } = options ?? {};

    const conditions = [
      eq(agentKnowledge.tenantId, tenantId),
      eq(agentKnowledge.accessLevel, accessLevel),
    ];

    if (knowledgeBaseId) conditions.push(eq(agentKnowledge.knowledgeBaseId, knowledgeBaseId));
    if (contentType) conditions.push(eq(agentKnowledge.contentType, contentType));
    if (tags && tags.length > 0) {
      conditions.push(sql`${agentKnowledge.tags} && ${tags}`);
    }

    const embeddingJson = JSON.stringify(queryEmbedding);
    const similarity = sql`1 - (${agentKnowledge.embedding} <=> ${embeddingJson}::vector)`;

    return this.db
      .select()
      .from(agentKnowledge)
      .where(and(...conditions, sql`${similarity} > 0.7`))
      .orderBy(desc(similarity))
      .limit(limit);
  }

  async hybridSearch(
    queryEmbedding: number[],
    queryText: string,
    tenantId: string,
    options?: {
      knowledgeBaseId?: string;
      vectorWeight?: number;
      bm25Weight?: number;
      limit?: number;
    }
  ): Promise<AgentKnowledge[]> {
    const { knowledgeBaseId, vectorWeight = 0.7, bm25Weight = 0.3, limit = 10 } = options ?? {};

    const conditions = [eq(agentKnowledge.tenantId, tenantId)];
    if (knowledgeBaseId) conditions.push(eq(agentKnowledge.knowledgeBaseId, knowledgeBaseId));

    const embeddingJson = JSON.stringify(queryEmbedding);
    const vectorSimilarity = sql`1 - (${agentKnowledge.embedding} <=> ${embeddingJson}::vector)`;
    const bm25Score = sql`ts_rank_cd(to_tsvector('polish', ${agentKnowledge.content}), plainto_tsquery('polish', ${queryText}))`;

    const hybridScore = sql`${vectorWeight} * ${vectorSimilarity} + ${bm25Weight} * ${bm25Score}`;

    return this.db
      .select()
      .from(agentKnowledge)
      .where(and(...conditions))
      .orderBy(desc(hybridScore))
      .limit(limit);
  }

  async listKnowledge(
    tenantId: string,
    options?: { knowledgeBaseId?: string; limit?: number; offset?: number }
  ): Promise<AgentKnowledge[]> {
    const { knowledgeBaseId, limit = 50, offset = 0 } = options ?? {};
    const conditions = [eq(agentKnowledge.tenantId, tenantId)];
    if (knowledgeBaseId) conditions.push(eq(agentKnowledge.knowledgeBaseId, knowledgeBaseId));

    return this.db
      .select()
      .from(agentKnowledge)
      .where(and(...conditions))
      .orderBy(desc(agentKnowledge.createdAt))
      .limit(limit)
      .offset(offset);
  }

  async deleteKnowledge(knowledgeId: number): Promise<void> {
    await this.db.delete(agentKnowledge).where(eq(agentKnowledge.id, knowledgeId));
  }

  async deleteKnowledgeBySource(knowledgeBaseId: string, source: string, sourceId?: string): Promise<number> {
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

    await this.db
      .update(agentKnowledgeBases)
      .set({ updatedAt: new Date() })
      .where(eq(agentKnowledgeBases.id, knowledgeBaseId));

    return updated;
  }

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

  // Knowledge Base Management
  async createKnowledgeBase(kb: NewAgentKnowledgeBase): Promise<AgentKnowledgeBase> {
    const result = await this.db.insert(agentKnowledgeBases).values(kb).returning();
    return result[0];
  }

  async getKnowledgeBase(kbId: string): Promise<AgentKnowledgeBase | null> {
    const result = await this.db.select().from(agentKnowledgeBases).where(eq(agentKnowledgeBases.id, kbId)).limit(1);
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
    await this.db.update(agentKnowledgeBases).set({ ...updates, updatedAt: new Date() }).where(eq(agentKnowledgeBases.id, kbId));
  }

  async deleteKnowledgeBase(kbId: string): Promise<void> {
    await this.db.delete(agentKnowledgeBases).where(eq(agentKnowledgeBases.id, kbId));
  }

  // Tool Management
  async createTool(tool: NewAgentTool): Promise<AgentTool> {
    const result = await this.db.insert(agentTools).values(tool).returning();
    return result[0];
  }

  async getTool(toolId: number): Promise<AgentTool | null> {
    const result = await this.db.select().from(agentTools).where(eq(agentTools.id, toolId)).limit(1);
    return result[0] ?? null;
  }

  async getToolByName(tenantId: string, name: string): Promise<AgentTool | null> {
    const result = await this.db
      .select()
      .from(agentTools)
      .where(and(eq(agentTools.tenantId, tenantId), eq(agentTools.name, name)))
      .limit(1);
    return result[0] ?? null;
  }

  async updateTool(toolId: number, updates: Partial<AgentTool>): Promise<void> {
    await this.db.update(agentTools).set({ ...updates, updatedAt: new Date() }).where(eq(agentTools.id, toolId));
  }

  async deleteTool(toolId: number): Promise<void> {
    await this.db.delete(agentTools).where(eq(agentTools.id, toolId));
  }

  async listTools(tenantId: string, enabledOnly = true): Promise<AgentTool[]> {
    const conditions = [eq(agentTools.tenantId, tenantId)];
    if (enabledOnly) conditions.push(eq(agentTools.isEnabled, true));

    return this.db
      .select()
      .from(agentTools)
      .where(and(...conditions))
      .orderBy(desc(agentTools.createdAt));
  }

  // Metrics
  async recordMetric(metric: NewAgentMetric): Promise<AgentMetric> {
    const result = await this.db.insert(agentMetrics).values(metric).returning();
    return result[0];
  }

  async getMetrics(
    tenantId: string,
    agentId: string,
    metricName: string,
    startDate: Date,
    endDate: Date
  ): Promise<AgentMetric[]> {
    return this.db
      .select()
      .from(agentMetrics)
      .where(
        and(
          eq(agentMetrics.tenantId, tenantId),
          eq(agentMetrics.agentId, agentId),
          eq(agentMetrics.metricName, metricName),
          gte(agentMetrics.recordedAt, startDate),
          lte(agentMetrics.recordedAt, endDate)
        )
      )
      .orderBy(desc(agentMetrics.recordedAt));
  }

  async getAggregatedMetrics(
    tenantId: string,
    agentId: string,
    metricName: string,
    startDate: Date,
    endDate: Date
  ): Promise<{ count: number; sum: number; avg: number; min: number; max: number }> {
    const result = await this.db
      .select({
        count: sql<number>`count(*)`,
        sum: sql<number>`sum(${agentMetrics.metricValue})`,
        avg: sql<number>`avg(${agentMetrics.metricValue})`,
        min: sql<number>`min(${agentMetrics.metricValue})`,
        max: sql<number>`max(${agentMetrics.metricValue})`,
      })
      .from(agentMetrics)
      .where(
        and(
          eq(agentMetrics.tenantId, tenantId),
          eq(agentMetrics.agentId, agentId),
          eq(agentMetrics.metricName, metricName),
          gte(agentMetrics.recordedAt, startDate),
          lte(agentMetrics.recordedAt, endDate)
        )
      );
    return result[0] ?? { count: 0, sum: 0, avg: 0, min: 0, max: 0 };
  }

  // Embedding generation
  private async generateEmbedding(text: string): Promise<number[]> {
    const response = await fetch(`${process.env.EMBEDDING_API_URL || 'http://localhost:8000'}/embed`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ text, model: process.env.EMBEDDING_MODEL || 'text-embedding-3-small' }),
    });
    const data = await response.json();
    return data.embedding;
  }

  private async generateEmbeddings(texts: string[]): Promise<number[][]> {
    const response = await fetch(`${process.env.EMBEDDING_API_URL || 'http://localhost:8000'}/embed/batch`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ texts, model: process.env.EMBEDDING_MODEL || 'text-embedding-3-small' }),
    });
    const data = await response.json();
    return data.embeddings;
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

  // Close pool
  async close(): Promise<void> {
    if (this.config.pool) {
      await this.config.pool.end();
    }
  }
}

export function createPostgresStorage(config: StorageConfig = {}): PostgresAgentStorage {
  return new PostgresAgentStorage(config);
}