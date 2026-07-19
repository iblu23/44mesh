# Summary Metadata

- summary_id: architecture.summary
- source_documents: ai-docs/architecture.md
- derived_shards: S2:core:pipeline-and-contract, S4:platform:performance-seo
- token_count_estimate: 282
- created_at: 2026-04-07T00:00:00Z
- version: 2026.04.07-v1

# Intent

Preserve the ALIEN 31-system execution contract and 7-phase operating flow in a compact, query-first format.

# Key Facts

- The 7-phase pipeline is strict and ordered: Analyze, Prune, Upgrade, Optimize, Validate, Polish, Growth.
- Security and accessibility are first-order constraints, not optional polish.
- Performance budgets are explicit: LCP < 1.8s, CLS < 0.1, INP < 200ms, TTFB < 800ms.
- Brand/UX systems require consistent token use and premium, restrained interaction patterns.
- Validation is mandatory before completion, with operational checks for type, lint, and build.

# Non-Negotiables

- Keep medical-safe language: no guarantees, no diagnosis, acknowledge variability, direct decisions to consultation.
- Keep privacy and PII redaction requirements visible and queryable.
- Keep deterministic phase and gate naming for retrieval stability.

# Active Gaps

- Context reduction previously depended on a monolithic source file.
- Cross-system retrieval did not guarantee deterministic minimal context assembly.

# Completion Criteria

- Shards expose system-level constraints independently.
- Pipeline and safety constraints are retrievable via direct query without full-doc loading.
