# Embed Store Search Workflow

## Store Flow

1. Receive content and metadata input.
2. Detect PII and apply redaction.
3. Generate deterministic embedding vector using active profile.
4. Derive embedding_id from model, dimension, and normalized content.
5. Persist:
   - records/<record_id>.json
   - embeddings/<embedding_id>.json
   - metadata/<record_id>.json
   - indexes/ann-index.json
6. Append audit event.

## Retrieve Flow

1. Validate query and top_k.
2. Generate query embedding.
3. Use ANN bucket candidate preselection from ann-index.
4. Load candidate embeddings and compute cosine similarity.
5. Enforce expiry, filters, and access controls.
6. Return top_k with redacted content_preview and metadata.
7. Append audit event.

## Embedding Refresh and Reindex

- Trigger refresh when content changes, model changes, or dimension changes.
- Generate new embedding_id.
- Upsert new embedding file and update index bucket membership.
- Keep old embeddings only during migration windows.
