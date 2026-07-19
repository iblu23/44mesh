# Step 8: Refactor & Migration Plan

Step 8 defines a phased, backward-compatible rollout from Step 7 duplication strategy to production adoption.

## Output Files

- Roadmap: `ai-docs/design-system-refactor/step-8-roadmap.json`
- FeatureFlagsPlan: `ai-docs/design-system-refactor/step-8-feature-flags-plan.json`
- DeprecationPolicy: `ai-docs/design-system-refactor/step-8-deprecation-policy.json`
- RiskAssessment: `ai-docs/design-system-refactor/step-8-risk-assessment.json`

## Rollout Principles

1. Safety-first rollout: accessibility and medical safety gates before conversion goals.
1. Backward compatibility by default using adapter exports and progressive migrations.
1. Feature-flagged expansion with measurable rollback triggers at each phase.
1. No-net-new duplication during migration window.

## Phased Roadmap Summary

1. M0: Freeze and baseline
1. M1: High-risk canary (GlassPanel + ModalDialog)
1. M2: Form and theme migration
1. M3: Validator/governance harmonization
1. M4: Deprecation completion and cleanup

Success is measured by:

1. Design-system adoption >= 90% on targeted surfaces
1. Zero high-severity duplicate clusters
1. Stable CWV and accessibility metrics during and after rollout

## Feature Flag Governance

Core migration flags:

1. `surface_glass_consolidation_v1`
1. `surface_modal_consolidation_v1`
1. `system_16_theme_deprecation_v1`
1. `system_11_validator_unification_v1`
1. `surface_form_primitives_adoption_v1`

Rules:

1. Max 5 active migration flags concurrently
1. Every flag has owner, expiry, and rollback triggers
1. No 100% rollout without accessibility and performance gate pass

## Deprecation and Rollback

Deprecation lifecycle:

1. Mark -> 2. Adapter -> 3. Migrate -> 4. Remove

Rollback sequence:

1. Disable failing flag
1. Re-enable legacy adapter path
1. Restore stable release if needed
1. Run focused smoke checks
1. Publish incident and remediation notes

Rollback targets:

1. Time to mitigate <= 30 minutes
1. Time to recover <= 4 hours

## Risk Matrix Coverage

Primary risk classes:

1. Visual drift during GlassPanel consolidation
1. Keyboard/focus regressions during modal unification
1. Theme parity regressions in locale/high-contrast contexts
1. CI noise during validator unification
1. Timeline slip due to dependency coupling

Each risk includes explicit mitigations and fallback options in the machine-readable matrix.
