# Phase 8A — Organization & Branding Configuration: Technical Implementation Plan

**Created:** 2026-06-26 | **Status:** Planning | **Author:** 31-System Mesh (Senior Architect mode)

---

## Objective

Decouple all clinic-specific identity and branding elements from the codebase by migrating them to a centralized `TenantConfig` structure. Support zero hardcoding, dynamic updates without redeployment, and multi-tenancy scalability.

---

## Table of Contents

1. [Current State Assessment](#1-current-state-assessment)
2. [Target Schema Structure](#2-target-schema-structure)
3. [Step-by-Step Migration Roadmap](#3-step-by-step-migration-roadmap)
4. [Design Patterns](#4-design-patterns)
5. [Data Flow (End-to-End)](#5-data-flow-end-to-end)
6. [Acceptance Criteria Mapping](#6-acceptance-criteria-mapping)
7. [Risk Assessment](#7-risk-assessment)
8. [Estimated Timeline](#8-estimated-timeline)
9. [Validation Gates](#9-validation-gates)

---

## 1. Current State Assessment

### 1.1 What Already Exists (Infrastructure Ready)

The platform has substantial multi-tenant infrastructure already built:

| Component | Location | Status |
|---|---|---|
| Canonical `TenantConfig` Zod schema | `packages/platform-config/src/index.ts:204-359` | Complete |
| App-layer re-export | `src/config/tenant.schema.ts` | Complete |
| Platform defaults (no clinic identity) | `src/config/defaults.ts` | Complete |
| Tenant context loader (ALS + DB + file + cache) | `src/server/context/tenantContext.ts` | Complete |
| SEO bridge (tenant overlay on legacy config) | `src/config/seoBridge.ts` | Complete |
| Build-time tenant loader | `src/config/tenant.build.ts` | Complete |
| File-based tenant config | `tenant.config.json` | Complete |
| DB tables: `tenants`, `tenantDomains`, `tenantSubscriptions`, `tenantConfigs` | `src/db/schema.ts:4982-5118` | Complete |
| DB-backed NAP service | `src/server/services/clinicNapService.ts` | Complete |
| Admin NAP CRUD API | `src/app/api/admin/clinic-nap/route.ts` | Complete |
| `clinicNapSettings` table (tenant-scoped) | `src/db/schema.ts:3813-3850` | Complete |

### 1.2 What's Hardcoded (The Gaps)

Three separate hardcoded identity sources persist alongside the tenant infrastructure:

**Gap A — `SEO_CONFIG` clinic object** (`src/features/seo/services/seoConfig.ts:682-748`):
- Clinic name, legal name, email, phone, phone2, address, geo, opening hours, priceRange, mapUrl, logo, image, foundingDate, socialLinks, paymentAccepted, currenciesAccepted, medicalSpecialties
- 120+ files import from this source

**Gap B — `DEFAULT_SCHEMA_CONFIG`** (`src/domains/seo/services/advancedSchemaEngine.ts:445-498`):
- Duplicate clinic identity (different address/phone than Gap A — data drift risk)
- Hardcoded `sameAs` social links

**Gap C — `DEFAULT_SCHEMA_CONFIG` in wizard types** (`src/components/admin/local-seo/wizard/types.ts:147-200`):
- Third copy of clinic identity (another different address/phone — data drift)

**Gap D — Scattered hardcoded references:**
- `SchemaMarkupStep.tsx` — hardcoded `https://artmedicalcenter.pl` base URL
- `UnifiedMetadataEditor.tsx` — hardcoded `artmedicalcenter.pl` placeholders
- 120 files reference "Art Medical Center" string literal

**Gap E — Missing schema fields:**
- No `copyright` field in `TenantConfig`
- No `emergencyContact` field in `TenantConfig`
- `socialLinks` nested inside `contact` instead of top-level `social`
- Theme colors nested inside `branding.customColors` instead of top-level `theme`

---

## 2. Target Schema Structure

### 2.1 Schema Evolution Strategy

The current schema has `branding`, `contact`, and `business` as top-level keys. The requested target adds `social` and `theme` as top-level keys. To maintain backward compatibility:

- **`social`** — Elevate from `contact.socialLinks` to a top-level section with richer metadata
- **`theme`** — Elevate from `branding.customColors` + `branding.fonts` + `branding.themePresetId` to a top-level section
- **`contact.socialLinks`** — Keep as deprecated alias, auto-migrated to `social` by the loader
- **`branding.customColors`** — Keep as deprecated alias, auto-migrated to `theme` by the loader

### 2.2 Updated `TenantConfig` Schema

```
TenantConfig
├── branding
│   ├── logoUrl: string (url)
│   ├── logoUrlDark?: string (url)
│   ├── faviconUrl: string (url)
│   ├── toneOfVoice: 'clinical' | 'holistic' | 'premium' | 'boutique'
│   └── copyright?: string                    // NEW
│
├── contact
│   ├── email: string (email)
│   ├── phone: string
│   ├── phoneFormatted: string
│   ├── phone2?: string
│   ├── phone2Formatted?: string
│   ├── address: ClinicAddress
│   ├── geo: { lat: number; lng: number }
│   ├── openingHours?: OpeningHours[]
│   ├── mapUrl?: string (url)
│   └── emergencyContact?: {                  // NEW
│   │     phone?: string
│   │     phoneFormatted?: string
│   │     label?: string                      // i18n key, e.g. "contact.emergencyLabel"
│   │   }
│
├── social                                     // NEW top-level (elevated from contact.socialLinks)
│   ├── links: SocialLink[]
│   └── sameAs?: string[]                     // For Schema.org Organization.sameAs
│
├── business
│   ├── medicalSpecialties?: string[]
│   ├── paymentMethods?: string[]
│   ├── currenciesAccepted?: string[]
│   ├── defaultCurrency: string
│   ├── foundingDate?: string
│   ├── priceRange?: string
│   ├── vatId?: string
│   ├── airports?: Airport[]
│   └── certifications?: string[]
│
└── theme                                      // NEW top-level (elevated from branding)
    ├── presetId: string                       // was branding.themePresetId
    ├── customColors?: ThemeColors             // was branding.customColors
    └── fonts?: { heading: string; body: string; accent?: string }
```

### 2.3 Migration Aliases (Backward Compatibility)

The loader in `tenantContext.ts` will include a normalization step:

```typescript
function normalizeTenantConfig(raw: Record<string, unknown>): Record<string, unknown> {
  // Elevate contact.socialLinks → social.links
  if (raw.contact?.socialLinks && !raw.social) {
    raw.social = { links: raw.contact.socialLinks };
  }
  // Elevate branding.customColors + branding.fonts + branding.themePresetId → theme
  if (raw.branding?.customColors && !raw.theme) {
    raw.theme = {
      presetId: raw.branding.themePresetId ?? 'light',
      customColors: raw.branding.customColors,
      ...(raw.branding.fonts ? { fonts: raw.branding.fonts } : {}),
    };
  }
  return raw;
}
```

This runs before `tenantConfigSchema.safeParse()` in both `loadFromDb()` and `loadFromFile()`.

---

## 3. Step-by-Step Migration Roadmap

### Step 1 — Extend `TenantConfig` Schema (packages/platform-config)

**Files:** `packages/platform-config/src/index.ts`

- Add `social` top-level section with `links` and `sameAs`
- Add `theme` top-level section with `presetId`, `customColors`, `fonts`
- Add `branding.copyright` optional string
- Add `contact.emergencyContact` optional object
- Make `branding.customColors`, `branding.fonts`, `branding.themePresetId` deprecated (still valid, but marked with `.deprecated()` in Zod 4 if available, or JSDoc)
- Make `contact.socialLinks` deprecated (still valid)
- Update `defaultTenantConfig` to include the new sections
- Update `platformDefaults` in `src/config/defaults.ts` to include empty `social` and `theme` defaults

**Effort:** 2-3 hours | **Risk:** Low — additive only, backward compatible

### Step 2 — Add Normalization Layer to Tenant Context Loader

**Files:** `src/server/context/tenantContext.ts`

- Add `normalizeTenantConfig()` function
- Call it before `tenantConfigSchema.safeParse()` in both `loadFromDb()` (line 196) and `loadFromFile()` (line 234)
- This auto-migrates old-format configs to the new schema

**Effort:** 1 hour | **Risk:** Low

### Step 3 — Update `tenant.config.json` to New Schema

**Files:** `tenant.config.json`

- Move `contact.socialLinks` → `social.links`
- Add `social.sameAs` array (for Schema.org)
- Move `branding.customColors` → `theme.customColors`
- Move `branding.fonts` → `theme.fonts`
- Move `branding.themePresetId` → `theme.presetId`
- Add `branding.copyright`: "© {year} Art Medical Center Sp. z o.o."
- Add `contact.emergencyContact`: `{ phone: "+48602000000", phoneFormatted: "+48 602 000 000", label: "contact.emergencyLabel" }`
- Keep old fields as aliases for one migration cycle (remove in Step 8)

**Effort:** 30 min | **Risk:** Low

### Step 4 — Create Tenant Branding Provider (Client-side)

**New file:** `src/config/TenantBrandingProvider.tsx`

This is the **Provider pattern + Dependency Injection** layer that makes tenant config available to client components without prop drilling.

```typescript
'use client';

import { createContext, useContext } from 'react';
import type { TenantConfig } from '@/config/tenant.schema';

interface TenantBrandingContext {
  branding: TenantConfig['branding'];
  contact: TenantConfig['contact'];
  social: TenantConfig['social'];
  business: TenantConfig['business'];
  theme: TenantConfig['theme'];
  seo: TenantConfig['seo'];
}

const TenantContext = createContext<TenantBrandingContext | null>(null);

export function TenantBrandingProvider({ config, children }: {
  config: Pick<TenantConfig, 'branding' | 'contact' | 'social' | 'business' | 'theme' | 'seo'>;
  children: React.ReactNode;
}) {
  return <TenantContext.Provider value={config}>{children}</TenantContext.Provider>;
}

export function useTenantBranding(): TenantBrandingContext {
  const ctx = useContext(TenantContext);
  if (!ctx) throw new Error('useTenantBranding must be used within TenantBrandingProvider');
  return ctx;
}
```

**Wire into `src/app/providers/index.tsx`** — Server Components fetch tenant config via `getTenantConfig()` and pass it as a serialized prop to the provider.

**Effort:** 2 hours | **Risk:** Low

### Step 5 — Create `getTenantBranding()` Server Utility

**New file:** `src/config/tenantBranding.ts`

A typed accessor that extracts branding-relevant fields from `TenantConfig`:

```typescript
import { getTenantConfig } from '@/server/context/tenantContext';
import type { TenantConfig } from './tenant.schema';

export interface TenantBranding {
  clinicName: string;
  legalName: string;
  logoUrl: string;
  logoUrlDark?: string;
  faviconUrl: string;
  copyright?: string;
  email: string;
  phone: string;
  phoneFormatted: string;
  emergencyContact?: TenantConfig['contact']['emergencyContact'];
  address: TenantConfig['contact']['address'];
  socialLinks: TenantConfig['social']['links'];
  openingHours?: TenantConfig['contact']['openingHours'];
  themePresetId: string;
  customColors?: TenantConfig['theme']['customColors'];
  fonts?: TenantConfig['theme']['fonts'];
}

export async function getTenantBranding(): Promise<TenantBranding> {
  const config = await getTenantConfig();
  return {
    clinicName: config.legalName ?? config.displayName,
    legalName: config.legalName ?? config.displayName,
    logoUrl: config.branding.logoUrl,
    logoUrlDark: config.branding.logoUrlDark,
    faviconUrl: config.branding.faviconUrl,
    copyright: config.branding.copyright,
    email: config.contact.email,
    phone: config.contact.phone,
    phoneFormatted: config.contact.phoneFormatted,
    emergencyContact: config.contact.emergencyContact,
    address: config.contact.address,
    socialLinks: config.social?.links ?? config.contact.socialLinks ?? [],
    openingHours: config.contact.openingHours,
    themePresetId: config.theme?.presetId ?? config.branding.themePresetId,
    customColors: config.theme?.customColors ?? config.branding.customColors,
    fonts: config.theme?.fonts ?? config.branding.fonts,
  };
}
```

**Effort:** 1 hour | **Risk:** Low

### Step 6 — Migrate Hardcoded Sources (The Core Refactor)

This is the largest step, broken into sub-tasks by priority:

#### 6a — Deprecate `SEO_CONFIG.clinic` object

**File:** `src/features/seo/services/seoConfig.ts:682-748`

- Replace hardcoded clinic object with empty defaults (or remove entirely)
- All 120+ importers should migrate to `getTenantSeoConfig()` from `src/config/seoBridge.ts` (already exists)
- The `seoBridge.ts` already overlays `TenantConfig` on `SEO_CONFIG` — just needs updating to read from new `social`/`theme` sections
- **Strategy:** Keep `SEO_CONFIG` as a structural fallback with placeholder values only. The `seoBridge` already handles the overlay.

**Effort:** 4-6 hours (120 files, but most just change import source) | **Risk:** Medium — must verify each importer

#### 6b — Migrate `DEFAULT_SCHEMA_CONFIG` in advancedSchemaEngine

**File:** `src/domains/seo/services/advancedSchemaEngine.ts:445-498`

- Replace hardcoded defaults with `defaultTenantConfig` values
- Add a `getSchemaConfigFromTenant()` async function that builds `SchemaConfig` from `getTenantConfig()`
- Callers that currently use `DEFAULT_SCHEMA_CONFIG` synchronously must become async or receive the config via prop

**Effort:** 3-4 hours | **Risk:** Medium — async migration

#### 6c — Migrate `DEFAULT_SCHEMA_CONFIG` in wizard types

**File:** `src/components/admin/local-seo/wizard/types.ts:147-200`

- Replace with import from `getTenantBranding()` or receive via prop from the wizard's server-side parent
- The wizard step `SchemaMarkupStep.tsx` with hardcoded `artmedicalcenter.pl` must receive the base URL from tenant config

**Effort:** 2 hours | **Risk:** Low

#### 6d — Migrate scattered hardcoded references

- `UnifiedMetadataEditor.tsx` — Replace `artmedicalcenter.pl` placeholders with tenant-derived values
- `SchemaMarkupStep.tsx` — Replace hardcoded base URL with `config.seo.siteUrl`
- Any component using `SEO_CONFIG.clinic.name` directly → switch to `useTenantBranding()` or `getTenantBranding()`

**Effort:** 4-6 hours | **Risk:** Low

#### 6e — Migrate Footer copyright

**File:** `src/components/Footer.tsx:450`

Currently uses `t('footer.copyright', { year: currentYear })` — the i18n key likely contains the clinic name. Two options:

1. **Preferred:** Pass `branding.copyright` from tenant config and interpolate in the component
2. **Minimal:** Update the i18n translation to use a placeholder `{clinicName}` that's filled from `useTenantBranding()`

**Effort:** 1 hour | **Risk:** Low

### Step 7 — Update SEO Bridge for New Schema Sections

**File:** `src/config/seoBridge.ts`

- Read `social.links` instead of `contact.socialLinks` (with fallback)
- Read `theme.customColors` instead of `branding.customColors` (with fallback)
- Add `branding.copyright` to the merged config
- Add `contact.emergencyContact` to the merged config

**Effort:** 1 hour | **Risk:** Low

### Step 8 — Add Admin API for Branding/Contact/Social/Theme Updates

**New route:** `src/app/api/admin/tenant-branding/route.ts`

- `GET` — Returns current tenant branding/contact/social/theme/business config
- `PUT` — Updates tenant config overlay in `tenant_configs` table
- Admin-only (reuse `requireAdmin` from existing pattern)
- On successful PUT, invalidate both `tenantContext` cache and `seoBridge` cache
- This enables **dynamic updates without code deployments**

**Effort:** 3-4 hours | **Risk:** Low — follows existing `clinic-nap/route.ts` pattern

### Step 9 — Consolidate `clinicNapSettings` into `tenantConfigs`

The `clinicNapSettings` table is now redundant with `tenantConfigs.config` JSONB overlay. Two options:

1. **Preferred (Phase 8B):** Migrate `clinicNapSettings` data into `tenantConfigs.config` JSONB, then deprecate the table
2. **Minimal (Phase 8A):** Keep `clinicNapSettings` as-is, but have `clinicNapService` read from `getTenantConfig()` first, falling back to the DB table

**Recommendation:** Option 2 for Phase 8A. Option 1 for Phase 8B cleanup.

**Effort:** 2 hours (option 2) | **Risk:** Low

### Step 10 — Add Regression Tests

- Unit test: `normalizeTenantConfig()` correctly elevates `contact.socialLinks` → `social.links`
- Unit test: `normalizeTenantConfig()` correctly elevates `branding.customColors` → `theme.customColors`
- Integration test: `getTenantBranding()` returns expected values from DB-loaded config
- Integration test: `getTenantSeoConfig()` reads from new `social` section
- E2E test: Admin updates branding via API → cache invalidation → next request returns updated values

**Effort:** 3-4 hours | **Risk:** None

---

## 4. Design Patterns

### 4.1 Provider Pattern (Client-side)

```
Server Component (layout.tsx)
  → const config = await getTenantConfig()
  → <TenantBrandingProvider config={config}>
      <ClientComponent />
    </TenantBrandingProvider>
```

Client components call `useTenantBranding()` to access any branding field without prop drilling or direct config imports.

### 4.2 Dependency Injection (Server-side)

```
Route Handler / Server Component
  → const branding = await getTenantBranding()
  → Pass to schema builders, SEO helpers, etc.
```

No static imports of `SEO_CONFIG` — all identity data flows through the DI accessor.

### 4.3 Strategy Pattern (Config Loading)

Already implemented in `tenantContext.ts`:
1. AsyncLocalStorage (per-request) — highest priority
2. In-memory cache (60s TTL)
3. Database (`tenant_configs` table)
4. File (`tenant.config.json`)
5. Platform defaults — lowest priority

### 4.4 Adapter Pattern (Legacy Bridge)

`seoBridge.ts` already implements this — it adapts the `TenantConfig` shape to the legacy `SEOConfig` interface, so 120+ existing importers don't need to change their types, only their import source.

---

## 5. Data Flow (End-to-End)

```
┌─────────────────────────────────────────────────────────────────────┐
│ Configuration Source                                                │
│                                                                     │
│  tenant.config.json (file)  ←→  tenant_configs table (DB JSONB)    │
│         │                              │                            │
│         └──────────┬───────────────────┘                            │
│                    ▼                                                │
│         normalizeTenantConfig()                                     │
│         (elevates social, theme, adds aliases)                     │
│                    │                                                │
│                    ▼                                                │
│         tenantConfigSchema.safeParse()                              │
│         (Zod validation — System 8)                                │
│                    │                                                │
│                    ▼                                                │
│         TenantConfig object (typed, validated)                     │
└────────────────────┬────────────────────────────────────────────────┘
                     │
     ┌───────────────┼───────────────┐
     ▼               ▼               ▼
┌─────────┐  ┌────────────┐  ┌──────────────┐
│ Server  │  │ SEO Bridge │  │ Build-time   │
│ Components│ │            │  │ Loader       │
│         │  │            │  │              │
│ getTenant│  │ getTenant  │  │ tenant.build │
│ Config()│  │ SeoConfig()│  │ .ts          │
│         │  │            │  │              │
│    │    │  │    │       │  │    │         │
│    ▼    │  │    ▼       │  │    ▼         │
│ getTenant│  │ SEOConfig │  │ next.config  │
│ Branding│  │ (merged)  │  │ (remote      │
│ ()      │  │           │  │  patterns,   │
│         │  │           │  │  CSP, etc.)  │
│    │    │  │    │      │  └──────────────┘
│    ▼    │  │    ▼      │
│ TenantBranding│  │ Schema│
│ Provider     │  │ .ts   │
│ (Client)     │  │       │
│    │         │  │ JSON-LD│
│    ▼         │  │ output│
│ useTenantBranding()│    │
│    │         │  │       │
│    ▼         │  │       │
│ UI Components│  │       │
│ (Footer,    │  │       │
│  Header,    │  │       │
│  Contact,   │  │       │
│  Schema)    │  │       │
└─────────┘  └────────────┘
```

**Dynamic update path (no redeploy):**

```
Admin → PUT /api/admin/tenant-branding
  → Validate input (Zod)
  → UPDATE tenant_configs SET config = $1 WHERE tenant_id = $2
  → invalidateTenantCache(slug)
  → invalidateSeoConfigCache()
  → Next request: cache miss → DB reload → new config propagated
```

---

## 6. Acceptance Criteria Mapping

| Criterion | How Satisfied | Verification |
|---|---|---|
| **Zero Hardcoding** | Steps 6a-6d remove all hardcoded clinic identity from `SEO_CONFIG`, `DEFAULT_SCHEMA_CONFIG`, and scattered components | `grep -r "Art Medical Center" src/ --include="*.ts" --include="*.tsx"` returns 0 results outside tests |
| **Dynamic Updates** | Step 8 adds admin API that writes to `tenant_configs` JSONB and invalidates caches | E2E test: PUT new clinic name → next GET returns updated name |
| **Scalability (Multi-tenancy)** | Already supported by `tenantContext.ts` (hostname → slug → tenant row). Each tenant gets its own `tenant_configs` overlay | Integration test: two tenants with different `displayName` values resolve correctly via different hostnames |

---

## 7. Risk Assessment

| Risk | Severity | Mitigation |
|---|---|---|
| 120+ files import `SEO_CONFIG` directly — mass migration could break | Medium | Phase the migration: `seoBridge.ts` already overlays tenant config. Prioritize high-traffic pages first (layout, footer, contact, homepage). Use deprecation warnings. |
| `DEFAULT_SCHEMA_CONFIG` has different address/phone than `SEO_CONFIG` — data drift | Medium | Normalize to `tenant.config.json` as single source of truth. The two hardcoded copies are already inconsistent with each other. |
| Async migration of schema builders | Low | `getTenantSeoConfig()` is already async. Schema builders that use it are already in async contexts (Server Components). |
| `clinicNapSettings` table vs `tenantConfigs` JSONB redundancy | Low | Phase 8A: read from tenant config first, fall back to `clinicNapSettings`. Phase 8B: consolidate. |
| Build-time config (`tenant.build.ts`) can't access DB | None | Already handled — `tenant.build.ts` reads `tenant.config.json` synchronously with `readFileSync`. |

---

## 8. Estimated Timeline

| Step | Description | Effort | Dependencies |
|---|---|---|---|
| 1 | Extend TenantConfig schema | 2-3h | None |
| 2 | Add normalization layer | 1h | Step 1 |
| 3 | Update tenant.config.json | 0.5h | Step 1 |
| 4 | Create TenantBrandingProvider | 2h | Step 1 |
| 5 | Create getTenantBranding() | 1h | Step 1 |
| 6a | Deprecate SEO_CONFIG.clinic | 4-6h | Steps 4-5 |
| 6b | Migrate advancedSchemaEngine | 3-4h | Step 5 |
| 6c | Migrate wizard types | 2h | Step 5 |
| 6d | Migrate scattered references | 4-6h | Steps 4-5 |
| 6e | Migrate Footer copyright | 1h | Step 4 |
| 7 | Update SEO bridge | 1h | Steps 1-2 |
| 8 | Admin API for branding updates | 3-4h | Steps 1-2 |
| 9 | Consolidate clinicNapSettings (option 2) | 2h | Step 5 |
| 10 | Regression tests | 3-4h | All steps |
| **Total** | | **31-44h** | |

---

## 9. Validation Gates

Before merging any step:

```bash
npm run typecheck
npm run lint
npm run build
```

For UI-touching steps (4, 6d, 6e), also run:

```bash
python3 main.py  # System 21 completion gate (Systems 11, 16, 17)
```

---

## 21-Mesh Task Summary

**Phase Status:** Analyze (Phase 1 of 7-Phase Pipeline)
**Systems Engaged:** 2, 3, 7, 8, 9, 10, 11, 14, 16, 17
**Optimizations Made:** N/A (planning phase)
**Compliance Check:** System 8 (PII) — tenant config contains contact data; must not be logged in plaintext. System 17 (Accessibility) — branding changes must preserve WCAG AAA contrast ratios.

**Skills Selected (Subsystem 2):**
- `tenant-theme-branding` (confidence: 0.3856)
- `alien_design` (confidence: 0.3356)
- `design_system` (confidence: 0.2856)
- `code_analysis` (confidence: 0.2356)
- `task_management` (confidence: 0.2413)
- `visa-doc-translate` (confidence: 0.1932)
- `alien_medical` (confidence: 0.1845)
- `safety_validator` (confidence: 0.1345)

**Agents Assigned (Subsystem 3):**
- `TenantOnboardingAgent` → `tenant-theme-branding_81941f4b` — skills: [`tenant-theme-branding`]
- `ALIEN` → `alien_design_7b995759` — skills: [`alien_design`]
- `ALIEN` → `design_system_f1666852` — skills: [`design_system`]
- `ALIEN` → `code_analysis_069f8b6f` — skills: [`code_analysis`]
- `ContentWriter` → `task_management_b03043b3` — skills: [`task_management`]
- `ALIEN` → `visa-doc-translate_b89e4ec5` — skills: [`visa-doc-translate`]
- `ALIEN` → `alien_medical_74864646` — skills: [`alien_medical`]
- `ContentWriter` → `safety_validator_d80b5de5` — skills: [`safety_validator`]

**Validation:** Not required — planning document, no code changes made.
**Delegation:** Inline — no delegation. All analysis performed via direct codebase exploration.
