---
trigger: model_decision
description: >-
globs: >-
---

# ALIEN Current Delivery Focus (2026-04-19)

These surfaces are live as of 2026-04-19 (219 commits shipped since 2026-03-29). Before editing, read the linked module docs. Make minimal, additive changes.

## Unified Price List

- Entry: `src/components/UnifiedPriceList.tsx`
- Module: `src/components/pricing/*` (40+ files, tokens, filters, header, rows, skeleton shell, view-models)
- SSE hook: `src/hooks/usePriceListSSE.ts` (WAF flood-rule exempt; keep exemption)
- Persisted expansion: `src/hooks/usePersistedExpandedKeys.ts` (sessionStorage)
- Services: `src/server/services/priceManagementService.ts`, `src/server/services/proceduresService.ts`
- Docs: `src/components/pricing/{CATEGORY_UX_LOGIC,DESIGN_SYSTEM,PRICE_DISPLAY_GUIDE,UNIFIED_PRICELIST_FRONTEND_CONTENT,TEST_PLAN}.md`
- Companion rule: `.cursor/rules/alien-unified-pricelist-doctor-ordering.mdc`

Rules:
- Keep canonical subcategory IDs and the `priceIncludes` field when editing any price entry.
- Currency preference is per-user and persisted client-side via `CurrencySelector`; do not change the preference endpoint contract.
- Doctor filtering/ordering lives in `doctorDisplayOrdering.ts`; preserve deterministic ordering.
- All filter state is URL-synced — do not bypass the URL layer.

## Treatment Procedure Modal

- Entry: `src/features/procedures/components/TreatmentProcedureModal.tsx`
- Supporting: `TreatmentMediaSection.tsx`, `TreatmentStructuredSectionsPanel.tsx`, `StructuredSectionImageCarousel.tsx`, `ProcedureFaqAccordion.tsx`
- Acceptance: `src/features/procedures/components/TreatmentProcedureModal.acceptance.md`

Rules:
- Schema markup is part of the modal; preserve JSON-LD emission.
- Video uploads use multipart flow — do not replace with single-shot upload.
- Media URLs go through safe normalization; never bypass normalization for user-supplied URLs.

## Design system

- Root: `src/design-system/`
- Active primitives: Pagination, RadioGroupField, SectionHeader, SelectField, SwitchField, Tabs, TextAreaField, TextInput, Toast, ValidationMessage
- Multi-step refactor: `ai-docs/design-system-refactor/step-1…12-*`

Rules:
- Add new primitives under `primitives/`, not `components/`.
- Token authority remains `DESIGN.md`; design-system tokens re-export rather than redefine.

## Observability / RUM

- Runtime: `src/components/RealUserMonitoring.tsx`
- Page lifecycle: use `pagehide` / `visibilitychange` for unload-safe dispatch (no `beforeunload` / `unload`).
- Contract: `ai-docs/observability/unified-performance-observability.md`

## ALIEN agent platform (in-repo TypeScript)

- Core: `alien-agents/core/{EngineeringAgent,PlannerAgent,PerformanceAgent,RAGKnowledgeAgent,ReviewerAgent,ParallelExecutionEngine}`
- Specialists: `alien-agents/specialists/{ContentWriter,Design,I18n,Medical,Security,UIFigma}Agent`
- Subagents: `alien-agents/subagents/{Explore,Memory,Monitor,Researcher}Agent`
- Contracts: `alien-agents/contracts/interfaces.ts`, `alien-agents/contracts/schemas.json`
- Validation pipeline: `alien-infrastructure/validation/` (checks a11y/compliance/perf; provenance crypto; reviewer; reporter; persistence store)
- Context shards: `alien-context/shards/*`, `alien-context/summaries/*`
- Encrypted memory: `alien-memory/src/*` (PII redaction + embeddings + governance)

Rules:
- The TypeScript platform is the per-request in-repo workspace; the Python stack (`main.py`, `ALIEN.py`) remains the authoritative runtime.
- Keep `alien-agents/contracts/schemas.json` synced with `skills/skills.json` and the sub-agent registry in `.github/copilot-instructions.md`.
- `alien-memory/` never stores raw PII or medical free text — use the governance + redaction primitives.

## Currency / NBP

- Source: NBP (replaced external feed 2026-03-30). Services in `src/server/services/currency/*`.
- Doc: `ai-docs/currency-exchange-integration.md`

## WAF / rate limiting / CSP

- SSE streams and visit-analytics endpoints are exempt from WAF flood rules (`src/server/security/waf.ts`, `src/middleware/rateLimiting.ts`, `src/proxy.ts`). Do not revert.
- CSP nonce is resolved centrally (`src/app/layout.tsx`); all inline scripts (GTM, GA) must carry the nonce.
- GA measurement ID flows through `NEXT_PUBLIC_GA_MEASUREMENT_ID`.

## Removed / superseded (do NOT reintroduce)

- SEO Rich Blocks feature
- `LoadingOverlay`, `PremiumLoadingOverlay` (→ `ThinkingOverlay`)
- `ProcedureIntentFilterSet`, `ServiceManager`
- External exchange-rate feed (→ NBP)

## Sync requirement

When touching any of the above surfaces, reflect policy changes in:
1. `.github/copilot-instructions.md` (canonical)
2. `.cursor/rules/000-alien-cursor-orchestrator-contract.mdc` (Cursor mirror)
3. `AGENTS.md#Current Delivery Focus`
4. `ai-docs/NEXT_STEPS.md#Recent Delivery`
5. `ai-docs/roadmap.md#Current Focus`
6. Run `npm run rules:materialize` / `npm run rules:check`
