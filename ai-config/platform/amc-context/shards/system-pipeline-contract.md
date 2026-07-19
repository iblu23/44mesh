# Shard Metadata

- shard_id: S2:core:pipeline-and-contract
- source_documents: ai-docs/architecture.md, ai-docs/roadmap.md
- system_tags: S2,S5,S21
- domain_tags: pipeline,validation,delivery
- retrieval_class: exact,prefix,roadmap
- canonical_priority: 2
- dependencies: S1:core:governance-routing,S5:platform:delivery-priorities
- token_count_estimate: 486
- line_count_estimate: 68
- created_at: 2026-04-07T00:00:00Z
- version: 2026.04.07-v1

# Scope

Canonical 7-phase execution contract and validation gating model for ALIEN tasks.

# Pipeline

1. Analyze
2. Prune
3. Upgrade
4. Optimize
5. Validate
6. Polish
7. Growth

# Phase Guards

- Phase 1 output must produce reduced context graph, shard map, and header schemas.
- Phase 6 must apply System 11 (UX Polish) and System 16 (Brand Consistency) before completion.
- Phase 6 polish uses a 4px/8px spacing rhythm and preserves token consistency.
- Secure action wrapping constraints remain mandatory for data-flow changes.

# Validation Contract

- Required pre-delivery checks: npm run typecheck, npm run lint, npm run build.
- Reviewer gate confirms rule coverage, duplication checks, and critical constraint retention.
- Delivery is blocked if validation gates fail.
- Validation includes duplicate checks and missing critical rule checks.

# Deterministic Execution Rules

- Use ordered phase transitions only.
- Use minimal change sets and preserve architecture boundaries.
- Keep logs and artifacts traceable by source and version metadata.

# Safety and Trust Anchors

- No guarantees, no diagnosis, acknowledge variability, encourage consultation.
- Preserve security, privacy, and accessibility as first-order checks.
- Keep WCAG AAA constraints visible and queryable.

# Completion Criteria

- Plan, execution, validation, and file-level traceability are produced in stable format.
