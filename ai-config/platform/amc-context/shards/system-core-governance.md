# Shard Metadata

- shard_id: S1:core:governance-routing
- source_documents: ai-docs/architecture.md, ai-docs/file-map.md
- system_tags: S1,S2,S7
- domain_tags: core,orchestration,routing
- retrieval_class: exact,prefix,dependency
- canonical_priority: 1
- dependencies: S2:core:pipeline-and-contract
- token_count_estimate: 432
- line_count_estimate: 54
- created_at: 2026-04-07T00:00:00Z
- version: 2026.04.07-v1

# Scope

Governance rules for context loading, routing, and no-monolith architecture boundaries.

# Rules

- Use intent-first routing and load only the minimal shard set required for the query.
- Treat system safety constraints as immutable retrieval anchors.
- Preserve deterministic section naming and metadata keys for stable indexing.
- Keep domain ownership boundaries visible for API, service, repository, and UI concerns.

# No Monolith Policy

- If a shard exceeds 300 lines, split by domain or system boundary.
- Absolute ceiling is 800 lines only when a split is impractical.
- This shard remains independently loadable and under threshold.

# Routing Notes

- Preferred retrieval order: exact shard_id, keyword index, prefix/domain index, dependency expansion.
- Dependency expansion defaults to one-hop unless explicitly requested.
- Stable ranking: canonical_priority asc, then shard_id asc.

# Compliance Anchors

- Medical-safe language constraints must remain discoverable.
- Security and accessibility constraints cannot be dropped during compression.
