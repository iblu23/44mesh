# Patient Content Manager — AI SEO Feature Analysis & Integration

## Scope

This document captures:

1. How the existing AI SEO implementation works for the admin system.
2. How the same capabilities are now integrated into the Patient Content Manager.

---

## Existing AI SEO Features (Before Integration)

### 1) One-button assistant functionality

Primary implementations:

- `src/components/admin/AIFormFillButton.tsx`
- `src/app/api/ai/fill-form/route.ts`
- `src/app/api/ai/schemas.ts`

How it works:

- Admin clicks `Wypełnij z AI` in manager forms.
- `AIFormFillButton` opens a modal (or auto-runs with `autoFillText`) and sends text + `formType` to `/api/ai/fill-form`.
- Backend validates payload, applies prompt-injection checks, builds a strict prompt using `FORM_SCHEMAS[formType]`, and calls Hugging Face.
- Returned fields are normalized and mapped back into form state via `onFill`.

Notes:

- `patient_content` schema existed in `src/app/api/ai/schemas.ts` (title/summary/content/category/icon_key).
- Patient Content Manager already used this assistant in modal header.

### 2) JSON schema insertion capability

Primary implementations:

- `src/components/admin/StaffSeoFields.tsx`
- `src/components/admin/local-seo/hooks/useLocalSeoActions.ts`

How it works:

- UI exposes `Inject Schema...` actions.
- For staff, schema is generated with `buildStaffPersonSchema(...)` and inserted into editable JSON textarea.
- For local SEO pages, schema generation adapts by entity type (`procedure`, `staff`, `news`, fallback business schema) and location context.
- JSON can be formatted (`Format JSON`) and validated by live QA (`validateSchemaIdentityGeo` in local SEO editor).

### 3) Hreflang tag insertion feature

Primary implementations:

- `src/components/admin/ProcedureSeoFields.tsx`
- `src/components/admin/StaffSeoFields.tsx`
- `src/components/admin/local-seo/hooks/useLocalSeoActions.ts`
- `src/lib/seoSentinel.ts`

How it works:

- UI exposes `Hreflang Injectjon everywhere` action.
- For procedure/staff editors: action builds a `SeoSentinel` report and copies generated `hreflangSnippet` to clipboard.
- For local SEO editor: action generates hreflang override JSON and inserts it into editable form state.
- `SeoSentinel` also provides reusable `Copy Hreflang Snippet` functionality and scoring impact.

---

## Integration in Patient Content Manager

Updated file:

- `src/components/admin/PatientContentManager.tsx`

Type update:

- `src/services/adminApi/types.ts` (`PatientContent.seo_metadata`) now includes:
    - `schemaMarkup?: unknown`
    - `hreflangOverrides?: unknown`

### Added capabilities

1. **One-button assistant continuity**

- Existing `AIFormFillButton` remains active in patient content modal.
- Mapping was expanded so AI-returned SEO keys (`seoTitle`, `metaDescription`, `focusKeyword`) can populate SEO fields when present.

2. **JSON schema insertion for patient content**

- Added `Inject Schema.org JSON` action under SEO settings.
- Generates schema based on content type:
    - `faq` → `FAQPage`
    - `preparation` → `HowTo`
    - others → `MedicalWebPage`
- Includes canonical URL at `/dla-pacjentow/{slug}` and publisher context.
- Added editable `Schema Markup (JSON-LD)` textarea.
- Added `Format JSON` helper.
- Added save-time JSON validation to prevent invalid persisted SEO metadata.

3. **Hreflang insertion for patient content**

- Added `Hreflang Injectjon everywhere` action under SEO settings.
- Builds locale path overrides for `pl`, `en`, `de`, and `x-default`.
- Stores overrides in SEO metadata (`hreflangOverrides`) as JSON.
- Also copies generated hreflang snippet (from `buildSeoSentinelReport`) to clipboard for immediate reuse.
- Added editable `Hreflang Overrides (JSON)` textarea.

### SeoSentinel wiring improvements

- Patient content sentinel now receives:
    - `schemaMarkup`
    - `hreflangOverrides`
- Canonical path fixed to patient route prefix:
    - from `/pacjenci/...` to `/dla-pacjentow/...`

This keeps scoring aligned with the route used by patient content pages and enables parity with existing SEO toolchain behavior.
