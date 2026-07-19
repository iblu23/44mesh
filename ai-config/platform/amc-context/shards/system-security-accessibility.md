# Shard Metadata

- shard_id: S3:compliance:security-accessibility
- source_documents: ai-docs/architecture.md, ai-docs/file-map.md
- system_tags: S8,S17
- domain_tags: security,privacy,accessibility
- retrieval_class: exact,prefix,dependency
- canonical_priority: 3
- dependencies: S1:core:governance-routing
- token_count_estimate: 401
- line_count_estimate: 57
- created_at: 2026-04-07T00:00:00Z
- version: 2026.04.07-v1

# Scope

Security and accessibility constraints that must survive context compression.

# Security Requirements

- Preserve PII-redaction posture and secret-handling constraints.
- Keep authentication, authorization, and audit constraints discoverable.
- Avoid operational guidance that weakens GDPR/HIPAA posture.

# Accessibility Requirements

- Maintain WCAG AAA emphasis for critical user journeys.
- Keep focus visibility, keyboard access, semantic structure, and reduced-motion parity constraints.

# Compression Guardrails

- Never remove safety-critical or compliance-critical rules.
- Summaries may compress narrative but must preserve actionable constraints.

# Retrieval Guidance

- Queries containing security, auth, PII, privacy, WCAG, aria, or accessibility should retrieve this shard.
