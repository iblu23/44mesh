# Procedure Manager Editorial Rewrite Plan

## Scope

Unify create and edit into one editor workspace and introduce structured treatment content with workflow, versioning, auditability, i18n, and import/export.

## Deliverables

1. Data model and migrations

- Added migration: drizzle/0015_procedure_treatment_editorial_workflow.sql
- Added entities in src/db/schema.ts:
    - procedure_treatments
    - procedure_treatment_versions
    - procedure_treatment_comments
    - procedure_treatment_audit_logs
    - enums: procedure_treatment_status, procedure_treatment_block_type
- Added Drizzle relations for treatment/version/comment/audit graph.

2. API contracts

- Extended validation payloads in src/server/validators/procedures.ts:
    - procedureTreatmentSchema
    - procedureTreatmentCommentSchema
    - procedureTreatmentRevertSchema
- New endpoints:
    - GET/POST /api/procedures/[slugOrId]/treatment/versions
    - POST /api/procedures/[slugOrId]/treatment/versions/[versionId]/revert
    - GET /api/procedures/export?format=json|csv
    - POST /api/procedures/import

3. Service and repository workflow

- Repository support in src/server/repositories/procedures.repository.ts:
    - upsertProcedureTreatment
    - getProcedureTreatmentByProcedureId
    - listProcedureTreatmentVersions
    - listProcedureTreatmentComments
    - addProcedureTreatmentComment
    - revertProcedureTreatmentVersion
- Service layer wiring in src/server/services/proceduresService.ts:
    - treatment upsert on create/update
    - treatment inclusion in get by id/slug
    - comments, versions, revert service methods

4. UI specs implemented

- Unified editor entrypoint in src/components/admin/ProceduresManager.tsx:
    - New and Edit both open ProcedureEditor window.
- Extended editor in src/components/admin/ProcedureEditor.tsx:
    - Structured fields:
        - Duration
        - About the procedure
        - Indications
        - Effects
        - Course of procedure
        - Consultation and qualification
        - Preparation for procedure
        - Convalescence
        - Contraindications
        - Possible complications
    - Workflow controls: draft/review/approved/scheduled/published/archived
    - Scheduling controls with dynamic date field
    - Editorial notes, tags, categories, related treatments
    - Rich content blocks for media/diagrams/documents/links
    - Autosave draft to localStorage
    - Inline required validation with visual error cues
    - Version list and explicit revert action
    - Editorial comments stream and add-comment action

5. Localization and translation

- Locale persisted per treatment record.
- API supports locale-specific treatment retrieval and version/comment operations.
- Existing translation pipeline remains source of truth for generic content translation.

6. Security and compliance controls

- Structured validation via Zod on create/update/import and workflow actions.
- Existing auth gates reused for all write operations.
- Existing sanitization and auth wrappers remain in effect.
- Import includes integrity checks for empty payload and duplicate slugs.

7. Testing strategy

- Unit tests:
    - repository version incrementing and revert behavior
    - validators for treatment payload constraints
- Integration tests:
    - treatment workflow endpoint sequence (draft -> review -> approved -> publish)
    - import/export with integrity constraints
- E2E tests:
    - unified editor create flow
    - editor update flow with autosave restore
    - version revert and comment workflow
    - accessibility keyboard path and screen reader labels

8. Performance

- Keep list endpoints unchanged and treatment detail loading localized to procedure detail calls.
- Version/audit tables indexed by procedure, locale, and created_at.
- Future optimization: lazy-load comments and versions only when panel is opened.

9. Rollout and feature flags

- Recommended flag: procedure_editorial_rewrite_v1
- Stage 1: schema + API dark launch
- Stage 2: admin-only UI behind flag
- Stage 3: migrate existing procedures to baseline treatment snapshots
- Stage 4: enable import/export and editor workflow org-wide

## QA Exit Criteria

- Typecheck/lint/build pass.
- Create/edit parity confirmed in unified editor.
- Required treatment fields enforced.
- Workflow status transitions and scheduling persisted.
- Version revert restores snapshot and writes audit record.
- Comments and audit logs captured with actor and timestamp.
- Keyboard navigation and ARIA labels verified on editor controls.
