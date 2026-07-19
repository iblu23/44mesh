export type AccessLevel = 'public' | 'internal' | 'restricted';

export type SensitivityLevel = 'public' | 'internal' | 'sensitive' | 'restricted';

export interface AccessControls {
  roles: string[];
  approval_required: boolean;
}

export interface MemoryRecordMetadata {
  provenance: {
    trace_id: string;
    source_revision: string;
    [key: string]: unknown;
  };
  embedding_reference: {
    model: string;
    dimension: number;
    cache_key: string;
  };
  privacy: {
    redaction_applied: boolean;
    pii_types: string[];
  };
  audit: {
    created_by: string;
    created_at: string;
    updated_at: string | null;
  };
  [key: string]: unknown;
}

export interface MemoryRecord {
  id: string;
  content: string;
  content_preview: string;
  content_type: 'note' | 'decision' | 'log' | 'summary' | 'policy' | 'incident' | 'artifact';
  created_at: string;
  expires_at: string | null;
  source: string;
  author: string;
  version: string;
  context_window: number;
  pii_flag: boolean;
  sensitivity_level: SensitivityLevel;
  retention_policy: {
    ttl_seconds: number;
    mode: 'ttl' | 'indefinite';
    delete_after_expiry: boolean;
  };
  embedding_id: string;
  access_level: AccessLevel;
  access_controls: AccessControls;
  tags: string[];
  metadata: MemoryRecordMetadata;
}

export interface StoreInput {
  content: string;
  content_type: MemoryRecord['content_type'];
  source: string;
  author: string;
  metadata?: Record<string, unknown>;
  pii_flag?: boolean;
  ttl?: number;
  tags?: string[];
  access_level?: AccessLevel;
  access_controls?: AccessControls;
  actor_roles?: string[];
  context_window?: number;
}

export interface RetrieveFilters {
  tags?: string[];
  content_type?: MemoryRecord['content_type'];
  source?: string;
  include_expired?: boolean;
  access_level?: AccessLevel;
}

export interface RetrieveInput {
  query: string;
  top_k: number;
  optional_filters?: RetrieveFilters;
  actor_roles?: string[];
  include_restricted_content?: boolean;
}

export interface RetrievedMemory {
  record_id: string;
  content_preview: string;
  metadata: MemoryRecordMetadata;
  similarity_score: number;
}

export interface EmbeddingVector {
  embedding_id: string;
  model: string;
  dimension: number;
  vector: number[];
  created_at: string;
}

export interface MemoryModuleConfig {
  basePath: string;
  embedding: {
    model: string;
    dimension: number;
    update_cadence: 'on_write' | 'scheduled';
  };
  privacy: {
    enforce_encryption_for_pii: boolean;
    redact_preview_always: boolean;
  };
}

export interface StoreResult {
  record_id: string;
}
