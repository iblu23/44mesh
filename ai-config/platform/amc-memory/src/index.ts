import path from 'node:path';

import { canAccess } from './access';
import { decryptString, encryptString, stableRecordId } from './crypto';
import { buildEmbedding, cosineSimilarity } from './embeddings';
import { detectPii, previewText, redactPii } from './pii';
import { appendAudit, initializeLayout, listJsonFiles, readJson, writeJson } from './storage';
import { validateMemoryRecord } from './schema';
import type {
  EmbeddingVector,
  MemoryModuleConfig,
  MemoryRecord,
  RetrieveInput,
  RetrievedMemory,
  StoreInput,
  StoreResult,
} from './types';

const defaultConfig: MemoryModuleConfig = {
  basePath: path.join(process.cwd(), 'alien-memory'),
  embedding: {
    model: 'local-hash-embed-v1',
    dimension: 256,
    update_cadence: 'on_write',
  },
  privacy: {
    enforce_encryption_for_pii: true,
    redact_preview_always: true,
  },
};

interface StoredRecordEnvelope {
  record: MemoryRecord;
  encrypted_content?: {
    iv: string;
    authTag: string;
    ciphertext: string;
  };
}

function normalizeTags(tags?: string[]): string[] {
  if (!tags) {
    return [];
  }
  const output: string[] = [];
  const seen = new Set<string>();
  for (const tag of tags) {
    const normalized = tag.trim().toLowerCase();
    if (!normalized || seen.has(normalized)) {
      continue;
    }
    seen.add(normalized);
    output.push(normalized);
  }
  return output;
}

function calculateExpiry(createdAtIso: string, ttl: number): string {
  return new Date(new Date(createdAtIso).getTime() + ttl * 1000).toISOString();
}

function isExpired(record: MemoryRecord): boolean {
  if (!record.expires_at) {
    return false;
  }
  return new Date(record.expires_at).getTime() < Date.now();
}

function buildRecord(input: StoreInput, config: MemoryModuleConfig): { record: MemoryRecord; plainContent: string } {
  const now = new Date().toISOString();
  const ttl = input.ttl ?? 60 * 60 * 24 * 180;
  const piiScan = detectPii(input.content);
  const piiFlag = Boolean(input.pii_flag || piiScan.piiDetected);
  const redacted = piiFlag ? redactPii(input.content) : input.content;
  const recordId = stableRecordId(redacted, input.source, input.author);
  const embedding = buildEmbedding(redacted, config.embedding);

  const record: MemoryRecord = {
    id: recordId,
    content: redacted,
    content_preview: previewText(config.privacy.redact_preview_always ? redactPii(redacted) : redacted),
    content_type: input.content_type,
    created_at: now,
    expires_at: ttl > 0 ? calculateExpiry(now, ttl) : null,
    source: input.source.trim(),
    author: input.author.trim(),
    version: 'v1',
    context_window: input.context_window ?? 4096,
    pii_flag: piiFlag,
    sensitivity_level: piiFlag ? 'restricted' : 'internal',
    retention_policy: {
      ttl_seconds: ttl,
      mode: ttl > 0 ? 'ttl' : 'indefinite',
      delete_after_expiry: true,
    },
    embedding_id: embedding.embedding_id,
    access_level: input.access_level ?? (piiFlag ? 'restricted' : 'internal'),
    access_controls: input.access_controls ?? {
      roles: piiFlag ? ['security', 'reviewer', 'compliance'] : ['engineering', 'reviewer'],
      approval_required: piiFlag,
    },
    tags: normalizeTags(input.tags),
    metadata: {
      provenance: {
        trace_id: String(input.metadata?.trace_id || `trace-${recordId.slice(-6)}`),
        source_revision: String(input.metadata?.source_revision || 'rev-1'),
      },
      embedding_reference: {
        model: config.embedding.model,
        dimension: config.embedding.dimension,
        cache_key: `cache-${embedding.embedding_id}`,
      },
      privacy: {
        redaction_applied: piiFlag,
        pii_types: piiScan.piiTypes,
      },
      audit: {
        created_by: input.author,
        created_at: now,
        updated_at: null,
      },
      ...(input.metadata || {}),
    },
  };

  return { record, plainContent: input.content };
}

function validateInput(input: StoreInput): void {
  if (!input.content || input.content.trim().length === 0) {
    throw new Error('Invalid input: content is required');
  }
  if (!input.source || input.source.trim().length === 0) {
    throw new Error('Invalid input: source is required');
  }
  if (!input.author || input.author.trim().length === 0) {
    throw new Error('Invalid input: author is required');
  }
}

function validateRetrieveInput(input: RetrieveInput): void {
  if (!input.query || input.query.trim().length === 0) {
    throw new Error('Invalid retrieve input: query is required');
  }
  if (!Number.isInteger(input.top_k) || input.top_k <= 0 || input.top_k > 100) {
    throw new Error('Invalid retrieve input: top_k must be between 1 and 100');
  }
}

function loadEnvelope(basePath: string, recordId: string): StoredRecordEnvelope | null {
  return readJson<StoredRecordEnvelope>(basePath, `records/${recordId}.json`);
}

function loadEmbedding(basePath: string, embeddingId: string): EmbeddingVector | null {
  return readJson<EmbeddingVector>(basePath, `embeddings/${embeddingId}.json`);
}

function checkFilters(record: MemoryRecord, filters: RetrieveInput['optional_filters']): boolean {
  if (!filters) {
    return true;
  }
  if (filters.content_type && record.content_type !== filters.content_type) {
    return false;
  }
  if (filters.source && record.source !== filters.source) {
    return false;
  }
  if (filters.access_level && record.access_level !== filters.access_level) {
    return false;
  }
  if (filters.tags && filters.tags.length > 0) {
    const tagSet = new Set(record.tags);
    if (!filters.tags.every((tag) => tagSet.has(tag.toLowerCase()))) {
      return false;
    }
  }
  return true;
}

export class MemoryStore {
  private readonly config: MemoryModuleConfig;

  constructor(config: Partial<MemoryModuleConfig> = {}) {
    this.config = {
      ...defaultConfig,
      ...config,
      embedding: { ...defaultConfig.embedding, ...(config.embedding || {}) },
      privacy: { ...defaultConfig.privacy, ...(config.privacy || {}) },
    };
    initializeLayout(this.config.basePath);
  }

  async store(input: StoreInput): Promise<StoreResult> {
    validateInput(input);
    const { record, plainContent } = buildRecord(input, this.config);

    const validation = validateMemoryRecord(record);
    if (!validation.valid) {
      throw new Error(`Record schema validation failed: ${validation.errors.join('; ')}`);
    }

    const existing = loadEnvelope(this.config.basePath, record.id);
    if (existing) {
      appendAudit(this.config.basePath, {
        at: new Date().toISOString(),
        action: 'store_idempotent_hit',
        record_id: record.id,
      });
      return { record_id: record.id };
    }

    const embedding = buildEmbedding(record.content, this.config.embedding);
    writeJson(this.config.basePath, `embeddings/${embedding.embedding_id}.json`, embedding);

    const encryptedContent =
      record.pii_flag && this.config.privacy.enforce_encryption_for_pii
        ? encryptString(plainContent)
        : undefined;

    if (encryptedContent) {
      record.content = '[ENCRYPTED_CONTENT]';
      record.content_preview = previewText(redactPii(plainContent));
    }

    writeJson(this.config.basePath, `records/${record.id}.json`, {
      record,
      encrypted_content: encryptedContent,
    });
    writeJson(this.config.basePath, `metadata/${record.id}.json`, {
      embedding_id: embedding.embedding_id,
      pii_flag: record.pii_flag,
      expires_at: record.expires_at,
      tags: record.tags,
      access_level: record.access_level,
      source: record.source,
      content_type: record.content_type,
      created_at: record.created_at,
    });

    const indexFile = 'indexes/ann-index.json';
    const index = readJson<Record<string, string[]>>(this.config.basePath, indexFile) || {};
    const bucket = embedding.embedding_id.slice(0, 6);
    index[bucket] = Array.from(new Set([...(index[bucket] || []), record.id])).sort();
    writeJson(this.config.basePath, indexFile, index);

    appendAudit(this.config.basePath, {
      at: new Date().toISOString(),
      action: 'store',
      record_id: record.id,
      pii_flag: record.pii_flag,
      embedding_id: embedding.embedding_id,
    });

    return { record_id: record.id };
  }

  async retrieveSimilar(input: RetrieveInput): Promise<RetrievedMemory[]> {
    validateRetrieveInput(input);
    const queryEmbedding = buildEmbedding(input.query, this.config.embedding);
    const index = readJson<Record<string, string[]>>(this.config.basePath, 'indexes/ann-index.json') || {};
    const queryBucket = queryEmbedding.embedding_id.slice(0, 6);
    const candidateIds = index[queryBucket] || [];
    const recordFiles =
      candidateIds.length > 0
        ? candidateIds.map((id) => `${id}.json`)
        : listJsonFiles(path.join(this.config.basePath, 'records'));

    const actorRoles = input.actor_roles || [];
    const output: RetrievedMemory[] = [];

    for (const file of recordFiles) {
      const recordId = file.replace(/\.json$/, '');
      const envelope = loadEnvelope(this.config.basePath, recordId);
      if (!envelope) {
        continue;
      }

      const { record } = envelope;
      if (!input.optional_filters?.include_expired && isExpired(record)) {
        continue;
      }
      if (!checkFilters(record, input.optional_filters)) {
        continue;
      }

      const permitted = canAccess(
        record.access_level,
        record.access_controls,
        actorRoles,
        Boolean(input.include_restricted_content),
      );

      if (!permitted) {
        continue;
      }

      const embedding = loadEmbedding(this.config.basePath, record.embedding_id);
      if (!embedding) {
        appendAudit(this.config.basePath, {
          at: new Date().toISOString(),
          action: 'retrieve_missing_embedding',
          record_id: record.id,
          embedding_id: record.embedding_id,
        });
        continue;
      }

      const score = cosineSimilarity(queryEmbedding.vector, embedding.vector);
      const rawContent =
        envelope.encrypted_content && input.include_restricted_content
          ? decryptString(envelope.encrypted_content)
          : record.content;
      const preview = record.pii_flag ? previewText(redactPii(rawContent)) : previewText(rawContent);

      output.push({
        record_id: record.id,
        content_preview: preview,
        metadata: record.metadata,
        similarity_score: score,
      });
    }

    output.sort((a, b) => b.similarity_score - a.similarity_score || a.record_id.localeCompare(b.record_id));

    appendAudit(this.config.basePath, {
      at: new Date().toISOString(),
      action: 'retrieve',
      query_length: input.query.length,
      top_k: input.top_k,
      returned: Math.min(input.top_k, output.length),
    });

    return output.slice(0, input.top_k);
  }
}

export async function store(input: StoreInput): Promise<StoreResult> {
  const memory = new MemoryStore();
  return memory.store(input);
}

export async function retrieveSimilar(
  query: RetrieveInput['query'],
  top_k: RetrieveInput['top_k'],
  optional_filters?: RetrieveInput['optional_filters'],
): Promise<RetrievedMemory[]> {
  const memory = new MemoryStore();
  return memory.retrieveSimilar({ query, top_k, optional_filters });
}
