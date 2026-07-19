# ALIEN Persistent Memory

This module provides a privacy-preserving persistent memory layer with deterministic storage and similarity retrieval.

## API Surface

- store(input) returns record_id.
- retrieveSimilar(query, top_k, optional_filters) returns ranked memory records with similarity scores.

Implementation entrypoint: alien-memory/src/index.ts.

## Directory Layout

- alien-memory/records: canonical stored memory envelopes.
- alien-memory/embeddings: embedding vectors keyed by embedding_id.
- alien-memory/metadata: metadata summaries and append-only audit log.
- alien-memory/indexes: approximate neighbor buckets for retrieval preselection.
- alien-memory/schema: memory schema definitions.
- alien-memory/examples: example records and retrieval workflow.

## Privacy and Governance

- PII is detected and redacted for preview output.
- PII-marked records can be encrypted at rest when policy requires it.
- Access checks enforce role-based controls and approval requirements.
- Sensitive operations are logged to metadata/audit.ndjson.

## Embedding Integration

Default embedding profile:

- model: local-hash-embed-v1
- dimension: 128
- update cadence: on_write

Embedding IDs are deterministic hashes of normalized content and embedding profile. Reindexing is required when model or dimension changes.

## Data Dictionary

- id: stable deterministic record identifier.
- content: canonical persisted content (or encrypted placeholder).
- content_preview: safe short preview for retrieval responses.
- content_type: semantic content category.
- created_at and expires_at: lifecycle bounds for retention.
- source and author: provenance origin.
- pii_flag and sensitivity_level: privacy classification.
- retention_policy: TTL and deletion behavior.
- embedding_id: linkage to vector record.
- access_level and access_controls: authorization controls.
- metadata.provenance: trace and source revision details.
- metadata.privacy: redaction and PII class indicators.
- metadata.audit: audit metadata for change tracking.

## Failure Modes and Mitigations

- Malformed store input: rejected with explicit validation errors.
- Missing embeddings during retrieval: record skipped and audit event recorded.
- Expired records: excluded unless include_expired filter is true.
- Access denied: restricted records are omitted from results.
- Encryption key issues: decryption fails closed and retrieval returns redacted preview only.

## Metrics to Track

- store latency p50 and p95.
- retrieval latency p50 and p95.
- retrieval throughput (requests per second).
- similarity relevance proxy (top-k hit quality).
- encryption usage rate for pii_flag records.
- redaction event count.
- access denied count.
- missing embedding count.

## Minimal Test Plan

- Store idempotency for duplicate content and metadata.
- PII redaction in content previews.
- Restricted access blocking without approval.
- Retrieval ranking determinism with fixed embeddings.
- Expired record exclusion.
- Missing embedding graceful handling.

## Acceptance Criteria

- Schema validates records and preserves required privacy and provenance fields.
- store and retrieveSimilar work end-to-end with deterministic outputs for identical inputs.
- PII content is never shown unredacted to unauthorized callers.
- Artifacts are persisted under records, embeddings, metadata, and indexes.
- Audit log captures every sensitive write/read decision path.
