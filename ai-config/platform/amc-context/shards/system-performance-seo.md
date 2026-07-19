# Shard Metadata

- shard_id: S4:platform:performance-seo
- source_documents: ai-docs/architecture.md, ai-docs/file-map.md, ai-docs/roadmap.md
- system_tags: S9,S10,S14,S15,S20
- domain_tags: performance,seo,schema,linking,trust
- retrieval_class: exact,prefix,dependency
- canonical_priority: 4
- dependencies: S2:core:pipeline-and-contract
- token_count_estimate: 458
- line_count_estimate: 63
- created_at: 2026-04-07T00:00:00Z
- version: 2026.04.07-v1

# Scope

Performance and SEO/trust constraints for content quality, schema, and retrieval-focused optimization.

# Performance Budgets

- LCP < 1.8s
- CLS < 0.1
- INP < 200ms
- TTFB < 800ms

# SEO and Trust Requirements

- Prioritize medically safe, authority-first content structures.
- Keep structured data and internal linking logic explicit and non-spammy.
- Preserve procedure-location and physician-trust retrieval relevance.

# Optimization Constraints

- Context summaries stay concise and avoid redundant prose.
- Retrieval should favor exact and high-priority matches under token budgets.

# Retrieval Guidance

- Queries containing performance, LCP, INP, SEO, schema, links, authority, trust should retrieve this shard.
