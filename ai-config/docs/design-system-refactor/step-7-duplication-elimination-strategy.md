# Step 7: Duplication Elimination Strategy

This step operationalizes duplication control for Step 5 components and Step 6 UX/performance strategy.

## Output Files

- Machine-readable plan: `ai-docs/design-system-refactor/step-7-duplication-elimination-plan.json`
- Narrative guidance: `ai-docs/design-system-refactor/step-7-duplication-elimination-strategy.md`

## DuplicationAudit Summary

Primary duplicate clusters identified:

1. Glass surface components split across legacy and core paths.
1. Modal/dialog implementations fragmented by feature.
1. Theme source overlap between legacy theme presets and new token bundles.
1. Validator overlap across token, primitive, and brand consistency checks.
1. Step documentation overlap without a single precedence narrative.

## CentralPrimitivesPlan

Canonical targets:

1. `src/design-system/tokens`
1. `src/design-system/primitives`
1. `src/design-system/components/core`
1. `src/design-system/index.ts` barrel

Migration posture:

1. Consolidate high-risk duplicates first (GlassPanel, ModalDialog, form controls).
1. Provide adapter exports during transition.
1. Enforce no-net-new duplicates through lint and review checks.

## GovernanceModel

Roles and ownership:

1. DesignSystemOwner: primitive/API authority
1. TokenOwner: semantic token authority
1. GovernanceOwner: validation and CI ordering authority
1. FeatureOwner: migration execution and local adoption
1. ReviewerAgent: policy enforcement in PRs

Decision flow:

1. New primitive requests require reuse analysis.
1. Deprecations require replacement path and progress tracking.
1. Breaking changes require migration notes and controlled rollout.

## AdoptionTimeline

Milestones:

1. M1 (Week 1-2): baseline freeze and ownership assignment
1. M2 (Week 3-5): high-risk component consolidation (GlassPanel + modal base)
1. M3 (Week 6-8): form primitive migration into consultation/contact flows
1. M4 (Week 9-10): governance and validator harmonization
1. M5 (Week 11-14): duplicate cleanup and full adoption report

## Reuse Enforcement Rules

1. Import UI building blocks from `@/design-system` barrel in app/features.
1. Do not add primitive-like components outside design-system without approval.
1. Do not introduce raw hex styling in feature/page layers when semantic tokens exist.
1. Every new UI component proposal must include a primitive reuse decision.

## Success Metrics

1. Duplicate cluster count trending downward weekly.
1. Design-system adoption ratio >= 90% for targeted surfaces by M5.
1. Zero high-severity duplicate clusters remaining at end of timeline.
1. CI remains green with consolidated validation chain.
