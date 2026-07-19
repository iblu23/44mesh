import {
  pgTable,
  serial,
  text,
  integer,
  timestamp,
  jsonb,
  uuid,
  index,
  uniqueIndex,
  boolean,
} from 'drizzle-orm/pg-core';

// Agent Sessions Table
export const agentSessions = pgTable(
  'agent_sessions',
  {
    id: serial('id').primaryKey(),
    tenantId: uuid('tenant_id').references(() => tenants.id, { onDelete: 'cascade' }).notNull(),
    sessionId: text('session_id').notNull(),
    agentId: text('agent_id').notNull(),
    userId: text('user_id'),
    status: text('status').default('active').notNull(), // active, completed, failed, expired
    metadata: jsonb('metadata').default({}).notNull(),
    createdAt: timestamp('created_at').defaultNow().notNull(),
    updatedAt: timestamp('updated_at').defaultNow().notNull(),
    completedAt: timestamp('completed_at'),
  },
  (table) => ({
    tenantSessionIdx: uniqueIndex('agent_sessions_tenant_session_idx').on(table.tenantId, table.sessionId),
    tenantIdx: index('agent_sessions_tenant_idx').on(table.tenantId),
    agentIdx: index('agent_sessions_agent_idx').on(table.agentId),
    userIdx: index('agent_sessions_user_idx').on(table.userId),
    statusIdx: index('agent_sessions_status_idx').on(table.status),
  })
);

// Agent Messages Table
export const agentMessages = pgTable(
  'agent_messages',
  {
    id: serial('id').primaryKey(),
    sessionId: integer('session_id').references(() => agentSessions.id, { onDelete: 'cascade' }).notNull(),
    role: text('role').notNull(), // user, assistant, tool, system
    content: text('content').notNull(),
    toolCalls: jsonb('tool_calls').default([]).notNull(),
    toolResults: jsonb('tool_results').default([]).notNull(),
    metadata: jsonb('metadata').default({}).notNull(),
    tokensUsed: integer('tokens_used').default(0).notNull(),
    model: text('model'),
    createdAt: timestamp('created_at').defaultNow().notNull(),
  },
  (table) => ({
    sessionIdx: index('agent_messages_session_idx').on(table.sessionId),
    roleIdx: index('agent_messages_role_idx').on(table.role),
    createdAtIdx: index('agent_messages_created_at_idx').on(table.createdAt),
  })
);

// Agent Runs Table
export const agentRuns = pgTable(
  'agent_runs',
  {
    id: serial('id').primaryKey(),
    tenantId: uuid('tenant_id').references(() => tenants.id, { onDelete: 'cascade' }).notNull(),
    sessionId: integer('session_id').references(() => agentSessions.id, { onDelete: 'cascade' }).notNull(),
    agentId: text('agent_id').notNull(),
    taskId: text('task_id').notNull(),
    stepId: text('step_id'),
    status: text('status').default('pending').notNull(), // pending, running, completed, failed
    input: jsonb('input').default({}).notNull(),
    output: jsonb('output').default({}).notNull(),
    error: text('error'),
    durationMs: integer('duration_ms').default(0).notNull(),
    tokensUsed: integer('tokens_used').default(0).notNull(),
    model: text('model'),
    startedAt: timestamp('started_at').defaultNow().notNull(),
    completedAt: timestamp('completed_at'),
  },
  (table) => ({
    tenantIdx: index('agent_runs_tenant_idx').on(table.tenantId),
    sessionIdx: index('agent_runs_session_idx').on(table.sessionId),
    agentIdx: index('agent_runs_agent_idx').on(table.agentId),
    taskIdx: index('agent_runs_task_idx').on(table.taskId),
    statusIdx: index('agent_runs_status_idx').on(table.status),
    startedAtIdx: index('agent_runs_started_at_idx').on(table.startedAt),
  })
);

// Agent Memory Table (for long-term memory)
export const agentMemory = pgTable(
  'agent_memory',
  {
    id: serial('id').primaryKey(),
    tenantId: uuid('tenant_id').references(() => tenants.id, { onDelete: 'cascade' }).notNull(),
    agentId: text('agent_id').notNull(),
    userId: text('user_id'),
    memoryType: text('memory_type').notNull(), // fact, preference, summary, episode
    content: text('content').notNull(),
    embedding: text('embedding'), // JSON array of numbers
    embeddingModel: text('embedding_model'),
    importance: integer('importance').default(5).notNull(), // 1-10
    tags: jsonb('tags').default([]).notNull(),
    metadata: jsonb('metadata').default({}).notNull(),
    expiresAt: timestamp('expires_at'),
    createdAt: timestamp('created_at').defaultNow().notNull(),
    updatedAt: timestamp('updated_at').defaultNow().notNull(),
  },
  (table) => ({
    tenantIdx: index('agent_memory_tenant_idx').on(table.tenantId),
    agentIdx: index('agent_memory_agent_idx').on(table.agentId),
    userIdx: index('agent_memory_user_idx').on(table.userId),
    typeIdx: index('agent_memory_type_idx').on(table.memoryType),
    expiresAtIdx: index('agent_memory_expires_at_idx').on(table.expiresAt),
  })
);

// Agent Knowledge Table
export const agentKnowledge = pgTable(
  'agent_knowledge',
  {
    id: serial('id').primaryKey(),
    tenantId: uuid('tenant_id').references(() => tenants.id, { onDelete: 'cascade' }).notNull(),
    knowledgeBaseId: text('knowledge_base_id').notNull(),
    content: text('content').notNull(),
    contentType: text('content_type').notNull(), // document, chunk, summary, faq
    source: text('source').notNull(),
    sourceId: text('source_id'),
    embedding: text('embedding'), // JSON array of numbers
    embeddingModel: text('embedding_model'),
    metadata: jsonb('metadata').default({}).notNull(),
    tags: jsonb('tags').default([]).notNull(),
    accessLevel: text('access_level').default('internal').notNull(), // public, internal, restricted
    createdAt: timestamp('created_at').defaultNow().notNull(),
    updatedAt: timestamp('updated_at').defaultNow().notNull(),
  },
  (table) => ({
    tenantIdx: index('agent_knowledge_tenant_idx').on(table.tenantId),
    kbIdx: index('agent_knowledge_kb_idx').on(table.knowledgeBaseId),
    sourceIdx: index('agent_knowledge_source_idx').on(table.source, table.sourceId),
    typeIdx: index('agent_knowledge_type_idx').on(table.contentType),
    accessIdx: index('agent_knowledge_access_idx').on(table.accessLevel),
  })
);

// Agent Tools Table
export const agentTools = pgTable(
  'agent_tools',
  {
    id: serial('id').primaryKey(),
    tenantId: uuid('tenant_id').references(() => tenants.id, { onDelete: 'cascade' }).notNull(),
    name: text('name').notNull(),
    description: text('description').notNull(),
    schema: jsonb('schema').notNull(),
    handler: text('handler').notNull(), // function name or module path
    isEnabled: boolean('is_enabled').default(true).notNull(),
    config: jsonb('config').default({}).notNull(),
    createdAt: timestamp('created_at').defaultNow().notNull(),
    updatedAt: timestamp('updated_at').defaultNow().notNull(),
  },
  (table) => ({
    tenantNameIdx: uniqueIndex('agent_tools_tenant_name_idx').on(table.tenantId, table.name),
    tenantIdx: index('agent_tools_tenant_idx').on(table.tenantId),
    enabledIdx: index('agent_tools_enabled_idx').on(table.isEnabled),
  })
);

// Agent Metrics Table
export const agentMetrics = pgTable(
  'agent_metrics',
  {
    id: serial('id').primaryKey(),
    tenantId: uuid('tenant_id').references(() => tenants.id, { onDelete: 'cascade' }).notNull(),
    agentId: text('agent_id').notNull(),
    metricName: text('metric_name').notNull(),
    metricValue: integer('metric_value').notNull(),
    metricType: text('metric_type').notNull(), // counter, gauge, histogram
    tags: jsonb('tags').default({}).notNull(),
    recordedAt: timestamp('recorded_at').defaultNow().notNull(),
  },
  (table) => ({
    tenantIdx: index('agent_metrics_tenant_idx').on(table.tenantId),
    agentIdx: index('agent_metrics_agent_idx').on(table.agentId),
    nameIdx: index('agent_metrics_name_idx').on(table.metricName),
    recordedAtIdx: index('agent_metrics_recorded_at_idx').on(table.recordedAt),
  })
);

// Agent Knowledge Bases Table
export const agentKnowledgeBases = pgTable(
  'agent_knowledge_bases',
  {
    id: serial('id').primaryKey(),
    tenantId: uuid('tenant_id').references(() => tenants.id, { onDelete: 'cascade' }).notNull(),
    name: text('name').notNull(),
    description: text('description'),
    chunkingStrategy: text('chunking_strategy').default('recursive').notNull(),
    chunkSize: integer('chunk_size').default(1000).notNull(),
    chunkOverlap: integer('chunk_overlap').default(200).notNull(),
    embeddingModel: text('embedding_model').default('text-embedding-3-small').notNull(),
    embeddingDimension: integer('embedding_dimension').default(1536).notNull(),
    documentCount: integer('document_count').default(0).notNull(),
    chunkCount: integer('chunk_count').default(0).notNull(),
    settings: jsonb('settings').default({}).notNull(),
    isActive: boolean('is_active').default(true).notNull(),
    createdAt: timestamp('created_at').defaultNow().notNull(),
    updatedAt: timestamp('updated_at').defaultNow().notNull(),
  },
  (table) => ({
    tenantIdx: index('agent_knowledge_bases_tenant_idx').on(table.tenantId),
    nameIdx: uniqueIndex('agent_knowledge_bases_tenant_name_idx').on(table.tenantId, table.name),
    activeIdx: index('agent_knowledge_bases_active_idx').on(table.isActive),
  })
);

// Tenants table (reference)
export const tenants = pgTable('tenants', {
  id: uuid('id').primaryKey().defaultRandom(),
  name: text('name').notNull(),
  slug: text('slug').notNull().unique(),
  domain: text('domain'),
  settings: jsonb('settings').default({}).notNull(),
  isActive: boolean('is_active').default(true).notNull(),
  createdAt: timestamp('created_at').defaultNow().notNull(),
  updatedAt: timestamp('updated_at').defaultNow().notNull(),
});

// Export types
export type AgentSession = typeof agentSessions.$inferSelect;
export type NewAgentSession = typeof agentSessions.$inferInsert;
export type AgentMessage = typeof agentMessages.$inferSelect;
export type NewAgentMessage = typeof agentMessages.$inferInsert;
export type AgentRun = typeof agentRuns.$inferSelect;
export type NewAgentRun = typeof agentRuns.$inferInsert;
export type AgentMemory = typeof agentMemory.$inferSelect;
export type NewAgentMemory = typeof agentMemory.$inferInsert;
export type AgentKnowledge = typeof agentKnowledge.$inferSelect;
export type NewAgentKnowledge = typeof agentKnowledge.$inferInsert;
export type AgentKnowledgeBase = typeof agentKnowledgeBases.$inferSelect;
export type NewAgentKnowledgeBase = typeof agentKnowledgeBases.$inferInsert;
export type AgentTool = typeof agentTools.$inferSelect;
export type NewAgentTool = typeof agentTools.$inferInsert;
export type AgentMetric = typeof agentMetrics.$inferSelect;
export type NewAgentMetric = typeof agentMetrics.$inferInsert;