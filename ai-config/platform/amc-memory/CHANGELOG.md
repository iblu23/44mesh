# Changelog

## Phase 7 - Persistent Memory System

### Added

- New memory namespace at alien-memory with isolated directories for records, embeddings, metadata, and indexes.
- Machine-readable memory schema in JSON Schema and YAML forms.
- Serialization-oriented MemoryRecord model with provenance, privacy, and audit metadata.
- Deterministic embedding integration with embedding_id linkage and cosine retrieval scoring.
- Public APIs:
  - store(record-like input) -> stable record_id
  - retrieveSimilar(query, top_k, optional_filters) -> ranked memory records with similarity scores
- PII detection/redaction and optional encryption at rest for sensitive records.
- Access control checks for restricted memory retrieval.
- Append-only audit events for store and retrieval operations.
- Retrieval example showing redaction and permission behavior.

### Rationale

Phase 7 introduces durable, auditable memory retrieval to reduce regressions and enable context-aware decisions while preserving privacy and governance boundaries.
