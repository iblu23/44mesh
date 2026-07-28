# Phase 12 — Procedure manager system integration (Editor → AI → Validator → Publishing)

## Blueprint

| Module | Responsibility | Primary surfaces |
| --- | --- | --- |
| Editor | Draft state, structured sections, workflow, SEO fields, orchestration snapshots | `ProcedureEditor.tsx` |
| AI | Sequential phases 3–6 via HF-backed route | `/api/ai/procedure-content-generator`, `runOrchestrationPipeline` |
| Validator | Shared SEO rules with publish gate | `validateProcedureSeo`, `proceduresService` |
| Publishing | Persist procedure + treatment; enforce blockers | `createProcedureInService` / `updateProcedureInService` |

## Data flow (sequential)

1. **Draft** — Editor saves form state (local draft + API on save).
2. **AI (optional)** — `runOrchestrationPipeline` calls `generateProcedureAiContent`; abortable; topic fingerprint tracks staleness.
3. **Validator** — `evaluateProcedureIntegration` → `validateProcedureSeo`.
4. **Publishing** — Same critical + score + override rules as server; integration layer mirrors server gate for UX.

## REST contract

- **POST** `/api/admin/procedures/integration-readiness` — JSON body `{ correlationId?, seoOverrideJustification?, lastOrchestrationTopicFingerprint, currentTopicFingerprint, validation }` (see `integrationReadinessRequestSchema` in `payloadSchemas.ts`).
- **Auth** — `settings:manage` JWT (same family as AI admin routes).
- **Response** — `{ success: true, data: ProcedureIntegrationResult }` (see `src/features/procedures/integration/types.ts`).

JSON Schema + example: `phase12-integration-readiness.schema.json`, `phase12-integration-readiness.example.json`.

## Idempotency and failure modes

- Readiness is a **pure read**; safe to retry with the same payload.
- **AI stale**: `lastOrchestrationTopicFingerprint !== null` and `currentTopicFingerprint` differs → `endToEndReady` false until re-run or snapshot restore.
- **Validator critical** → publishing blocked.
- **Score &lt; 70** with `published` or `scheduled` and no `seo_override_justification` → publishing blocked (aligned with `PROCEDURE_SEO_RULES.publishMinScore`).

## Observability

- Structured log: `procedure.integration.readiness` with `correlationId`, `readinessFingerprint`, `endToEndReady`, `moduleSummary`, `actorId` (no raw content in logs).
- Client: stable `correlationId` per editor session (`createIntegrationCorrelationId`).

## Security and privacy

- Admin JWT on integration-readiness route; no PII in AI audit ring buffer (`SafeAuditEvent`).
- Secrets: HF keys and JWT secret via env (see `.env.production.example`).

## Testing

- Unit: `src/features/procedures/integration/__tests__/procedureIntegrationPipeline.test.ts`.
- CI: `npm run ci:phase12:procedure-integration` validates JSON artifacts.
- E2E (manual): open procedure editor → verify Phase 12 strip → run orchestration → confirm AI turns green when fingerprints match → set published with low score → blocked until override.

## Deployment and rollback

- **Deploy**: standard Cloudflare deploy; no migration for this feature.
- **Rollback**: revert deployment; integration-readiness is additive; editor falls back to SEO panel only if strip removed.
- **DR**: Postgres backups per platform policy; procedure content is source of truth in DB.

## Runbooks

| Symptom | Check | Action |
| --- | --- | --- |
| Integration always “stale” | Topic fingerprint vs last orchestration | Re-run “Generate all” or restore snapshot |
| Readiness API 401/403 | JWT role | Use admin with `settings:manage` |
| Publish fails on server but editor shows ready | Duplicate meta flags not sent to API | Ensure save path sends full SEO + treatment |

## Canonical prompt (20010)

Programmatic export: `PROMPT_20010_PHASE12_INTEGRATION` from `src/features/procedures/integration/prompt20010.ts`.
