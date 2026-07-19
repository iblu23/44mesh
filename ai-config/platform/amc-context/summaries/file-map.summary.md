# Summary Metadata

- summary_id: file-map.summary
- source_documents: ai-docs/file-map.md
- derived_shards: S1:core:governance-routing, S2:core:pipeline-and-contract
- token_count_estimate: 298
- created_at: 2026-04-07T00:00:00Z
- version: 2026.04.07-v1

# Intent

Capture ownership boundaries and anti-monolith constraints so context loading stays granular by domain.

# Key Facts

- Repository architecture is layered: core, growth, polish, infrastructure, and feature domains.
- Domain ownership is explicit for auth, API routes, pricing, SEO, admin UI, and market routing.
- Service, repository, utility, and component boundaries are separated to avoid monolith coupling.
- Route handlers should delegate to controller/service/repository layers.
- Module-level decomposition is required as file sizes grow.

# Non-Negotiables

- No monoliths: large files are split by concern and ownership boundaries.
- Context retrieval should load domain-specific shards, not broad folder scans.
- Keep anti-regression constraints linked to validation and governance.

# Active Gaps

- Previously, architectural boundaries were discoverable but not indexed as queryable context units.

# Completion Criteria

- File-ownership and layering constraints are available as independent shards.
- Loader can resolve system/domain scoped context from compact indexes.
