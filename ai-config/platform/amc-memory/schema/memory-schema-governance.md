# Memory Schema Governance

## Versioning and Backward Compatibility

- Current schema id: alien.memory.record.v1.
- Version field uses semantic record version pattern vN.
- Backward compatibility rule:
  - Unknown metadata keys are preserved.
  - Unknown top-level keys are rejected to prevent untracked drift.
- Migration path:
  - Introduce v2 schema file in parallel.
  - Add migration adapter before changing top-level required fields.

## Normalization Rules

- Trim source, author, and tags.
- Lowercase and de-duplicate tags while preserving order.
- Compute stable record id using normalized content plus source and author.
- Generate content_preview from redacted content.
- Default context_window to 4096 if missing.
- Default ttl to 180 days when not provided.

## Validation Rules Summary

- Required fields include provenance, privacy, and audit metadata.
- Max content length is 50000 characters.
- Max preview length is 512 characters.
- Max tags is 64.
- retention_policy.ttl_seconds max is 31536000.
- access level and sensitivity level are constrained enums.

## Auditing, Reindexing, and Lifecycle

- Audit log is append-only at alien-memory/metadata/audit.ndjson.
- Reindex trigger conditions:
  - Embedding model changes.
  - Embedding dimension changes.
  - Content mutation requiring new embedding_id.
- Lifecycle:
  - Expired records are excluded by default at retrieval.
  - delete_after_expiry policy enables purge workers.
  - ttl of zero sets indefinite mode.
