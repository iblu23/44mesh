# Phase 8C — Navigation, Routing & SEO Configuration: Technical Implementation Plan

**Created:** 2026-06-26 | **Status:** Planning | **Author:** 31-System Mesh (Senior Architect mode)

---

## Objective

Decouple all routing, navigation, and SEO logic from the application source code by migrating them into the centralized `TenantConfig` configuration system and database-backed `site_settings`. Enable zero-hardcoding, dynamic admin CRUD without code deployments, and multi-tenancy scalability.

**Phase 8A** decoupled branding/identity. **Phase 8B** decoupled medical/business content (staff, procedures, testimonials). **Phase 8C** decouples the final hardcoded layer: navigation structures, route labels, breadcrumb definitions, SEO defaults, robots/sitemap config, canonical rules, and structured data templates.

---

## Table of Contents

1. [Current State Assessment](#1-current-state-assessment)
2. [Migration Strategy](#2-migration-strategy)
3. [Technical Architecture](#3-technical-architecture)
4. [Implementation Details](#4-implementation-details)
5. [Implementation Roadmap](#5-implementation-roadmap)
6. [Validation & Acceptance Checklist](#6-validation--acceptance-checklist)
7. [Risk Mitigation](#7-risk-mitigation)
8. [21-Mesh Task Summary](#8-21-mesh-task-summary)

---

## 1. Current State Assessment

### 1.1 What Already Exists (Infrastructure Ready)

| Component | Location | Status | Tenant-Scoped |
|---|---|---|---|
| `TenantConfig` schema | `packages/platform-config/src/index.ts:227-391` | Complete (Zod) | Yes |
| `tenantNavigationSchema` | `packages/platform-config/src/index.ts:122-138` | Partial — marketing/admin/footer/CTA | Yes |
| `i18n.routeLabels` in TenantConfig | `packages/platform-config/src/index.ts:287` | Schema field exists, unused | Yes |
| `i18n.routeSlugs` in TenantConfig | `packages/platform-config/src/index.ts:288` | Schema field exists, unused | Yes |
| `buildNavigation()` | `src/config/navigation.ts:66-92` | Working — reads TenantConfig | Yes |
| Global SEO config (DB-backed) | `src/lib/globalSeoConfig.ts` + `globalSeoConfig.server.ts` | Complete — `site_settings` table | No (platform-level) |
| Robots.txt config (DB-backed) | `src/lib/globalSeoConfig.ts:118-210` | Complete — CRUD + renderer | No (platform-level) |
| Sitemap config (DB-backed) | `src/lib/globalSeoConfig.ts:212-339` | Complete — CRUD + segments | No (platform-level) |
| Canonical presets | `src/lib/canonicalPresets.ts` | Complete — 3 presets | No (platform-level) |
| SEO Command Center (admin) | `src/components/admin/seo-command-center/` | Complete — full admin UI | No (platform-level) |
| Structured data generators | `src/utils/structuredData.ts` | Hardcoded values | No |

### 1.2 What's Hardcoded (The Gaps)

---

**Gap A — `ROUTE_LABELS` in `seoConfig.ts`**

File: `src/features/seo/services/seoConfig.ts:170-210`

- Hardcoded `Record<string, Record<string, string>>` mapping 11 routes × 3 locales (pl/en/de)
- Used for breadcrumbs and navigation labels
- Values like `'Strona główna'`, `'Zabiegi'`, `'Procedures'` are inline strings, not i18n keys
- The `TenantConfig.i18n.routeLabels` schema field already exists but is unpopulated and unused

---

**Gap B — `PLATFORM_MARKETING_NAV` / `PLATFORM_ADMIN_NAV` / `PLATFORM_FOOTER_NAV` in `navigation.ts`**

File: `src/config/navigation.ts:24-53`

- Platform defaults are hardcoded arrays with i18n keys (good) but hardcoded hrefs (bad)
- `buildNavigation()` falls back to these constants when `config.navigation` is absent
- Tenant overrides possible via `config.navigation` but no admin UI to manage them
- Route hrefs like `/zabiegi`, `/zespol`, `/cennik` are hardcoded — not tenant-configurable

---

**Gap C — `SEO_CONFIG` in `seoConfig.ts`**

File: `src/features/seo/services/seoConfig.ts:80-120` (type) + environment-driven singleton

- `SEOConfig` interface is comprehensive but the actual `SEO_CONFIG` export reads from env vars
- `TenantConfig.seo` schema exists but is not wired as the source of truth
- Site URL, site name, default title/description are env-driven, not tenant-driven
- `LOCALE_SITE_URLS`, `X_DEFAULT_SITE_URL`, `ALL_SITE_ORIGINS` are computed from env, not config

---

**Gap D — Structured data in `structuredData.ts`**

File: `src/utils/structuredData.ts:14-97`

- `getOrganizationSchema()` — hardcoded clinic name, address, phone, social links
- `getMedicalBusinessSchema()` — hardcoded name, address, geo, opening hours, specialties
- `getWebSiteSchema()` — hardcoded name, URL
- `getBreadcrumbSchema()` — dynamic (good), but relies on `ROUTE_LABELS` for names
- All values should come from `TenantConfig` (branding, contact, social, business)

---

**Gap E — Footer navigation links**

File: `src/components/Footer.tsx:300-340`

- Uses `navigationLinks` array with `labelKey` and `href` — partially config-driven
- But the `navigationLinks` array itself is defined inline in the component, not from `buildNavigation()`
- Footer should consume `ResolvedNavigation.footer` from `buildNavigation(config)`

---

## 2. Migration Strategy

### 2.1 Navigation & Routing Migration

#### 2.1.1 Route Labels → `TenantConfig.i18n.routeLabels`

**Current:** `ROUTE_LABELS` hardcoded in `src/features/seo/services/seoConfig.ts:170-210`

**Target:** `TenantConfig.i18n.routeLabels` — already has the schema field:
```typescript
// packages/platform-config/src/index.ts:287
routeLabels: z.record(z.string(), z.record(z.string(), z.string())).optional(),
```

**Migration steps:**

1. Populate `defaultTenantConfig.i18n.routeLabels` with the current `ROUTE_LABELS` data
2. Create a `getRouteLabels(config: TenantConfig)` resolver in `src/config/navigation.ts`
3. Replace all imports of `ROUTE_LABELS` from `seoConfig.ts` with the resolver
4. Deprecate `ROUTE_LABELS` export (keep as fallback during transition)
5. Add admin UI for route label editing per locale

**Files affected:**
- `src/features/seo/services/seoConfig.ts` — deprecate `ROUTE_LABELS`
- `src/config/navigation.ts` — add `getRouteLabels()` export
- `src/components/Breadcrumbs.tsx` (and all breadcrumb consumers)
- `packages/platform-config/src/index.ts` — populate `defaultTenantConfig.i18n.routeLabels`

#### 2.1.2 Navigation Items → `TenantConfig.navigation` (already schema-ready)

**Current:** `PLATFORM_MARKETING_NAV`, `PLATFORM_ADMIN_NAV`, `PLATFORM_FOOTER_NAV` as fallback constants

**Target:** `TenantConfig.navigation` with full tenant overrides

**Migration steps:**

1. Move platform defaults into `defaultTenantConfig.navigation` (Zod-parsed)
2. `buildNavigation()` already reads from `config.navigation` — just wire the default
3. Add admin CRUD UI for navigation items (marketing, admin, footer, CTAs)
4. Add per-tenant route slug overrides via `TenantConfig.i18n.routeSlugs`
5. Footer component must consume `ResolvedNavigation.footer` instead of inline array

**Files affected:**
- `src/config/navigation.ts` — remove hardcoded constants, read from `defaultTenantConfig`
- `src/components/Footer.tsx` — consume `buildNavigation()` output
- `src/components/header/LandingHeaderClient.tsx` — already uses `HeaderNavItem` from types
- `packages/platform-config/src/index.ts` — populate `defaultTenantConfig.navigation`

#### 2.1.3 Breadcrumb Labels → Dynamic from `routeLabels`

**Current:** Breadcrumbs use `ROUTE_LABELS` directly

**Target:** `getBreadcrumbLabel(pathname, locale, config)` resolver

**Migration steps:**
1. Create `getBreadcrumbLabel()` in `src/config/navigation.ts`
2. Fallback chain: `config.i18n.routeLabels[locale][path]` → i18n key → raw path
3. Update all breadcrumb components to use the resolver
4. Add dynamic breadcrumb config for nested routes (e.g., `/zabiegi/[slug]`)

#### 2.1.4 Footer Links → `TenantConfig.navigation.footer`

**Current:** Inline `navigationLinks` array in `Footer.tsx`

**Target:** `ResolvedNavigation.footer` from `buildNavigation(config)`

**Migration steps:**
1. Remove inline `navigationLinks` from `Footer.tsx`
2. Accept `navigation: ResolvedNavigation` as prop or fetch via `useTenantConfig()`
3. Map `NavItem.label` (i18n key) through `useTranslations()`
4. Support `NavItem.external` for external links (sitemap.xml, etc.)

---

### 2.2 SEO Configuration Migration

#### 2.2.1 Default SEO Settings → `TenantConfig.seo` + DB `site_settings`

**Current:** `SEO_CONFIG` from env vars in `seoConfig.ts`; `GlobalSeoConfig` in DB

**Target:** Dual-layer — `TenantConfig.seo` for tenant-scoped defaults, `site_settings` for platform-level overrides

**Migration steps:**

1. Wire `TenantConfig.seo` as the primary source for `SEOConfig` values
2. `getSeoConfig(config: TenantConfig)` resolver merges:
   - Layer 1: `TenantConfig.seo` (tenant-specific)
   - Layer 2: `GlobalSeoConfig` from `site_settings` (platform admin overrides)
   - Layer 3: Env vars (deployment-level fallback)
3. Replace direct `SEO_CONFIG` imports with `getSeoConfig(config)` calls
4. `LOCALE_SITE_URLS` → `config.i18n.localeSiteUrls` (already in schema)
5. `X_DEFAULT_SITE_URL` → `config.seo.siteUrl`

**Files affected:**
- `src/features/seo/services/seoConfig.ts` — deprecate `SEO_CONFIG` singleton
- `src/lib/seoConfig.ts` — re-export from tenant-aware resolver
- `src/app/layout.tsx` — consume tenant-aware SEO config
- `src/app/[locale]/layout.tsx` — consume tenant-aware SEO config

#### 2.2.2 Meta Titles & Descriptions → DB `page_seo_overrides` (already exists)

**Current:** `generatePageMetadata()` in page layouts with hardcoded fallbacks

**Target:** Precedence chain already documented in `globalSeoConfig.ts:6-11`:
1. Hardcoded constants in `seoConfig.ts` → replace with `TenantConfig.seo`
2. `global_seo_defaults` from `site_settings` → already DB-backed
3. `page_seo_overrides` row for page+locale → already DB-backed
4. Page-specific logic → unchanged

**Migration steps:**
1. Replace layer 1 hardcoded constants with `TenantConfig.seo` values
2. Keep layers 2-4 as-is (already DB-backed)
3. Add tenant scoping to `page_seo_overrides` table (add `tenantId` column)

#### 2.2.3 Canonical Rules → `TenantConfig` + DB

**Current:** `canonicalPresets.ts` with 3 presets, admin UI in `CanonicalPresetsEditor.tsx`

**Target:** Per-tenant canonical preset selection stored in `TenantConfig.seo.canonicalPreset`

**Migration steps:**
1. Add `canonicalPreset` field to `TenantConfig.seo` schema:
   ```typescript
   canonicalPreset: z.enum(['self', 'cross-locale', 'parameter-strip', 'custom']).default('self'),
   ```
2. Store selected preset in `site_settings` (already partially admin-managed)
3. `generatePageMetadata()` reads preset from config, applies via `canonicalPresets.ts`
4. No change to preset logic itself — just the source of the selection

#### 2.2.4 Robots Rules → Already DB-backed, add tenant scoping

**Current:** `RobotsTxtConfig` in `site_settings` table, full admin CRUD

**Target:** Per-tenant robots config

**Migration steps:**
1. Add `tenantId` column to `site_settings` table (backward compatible)
2. `loadRobotsTxtConfig()` accepts optional `tenantId` parameter
3. Fallback to platform-level config when tenant-specific config is absent
4. Admin UI already exists in `TechnicalSeoPanel.tsx`

#### 2.2.5 Sitemap Configuration → Already DB-backed, add tenant scoping

**Current:** `SitemapConfig` in `site_settings` table, full admin CRUD

**Target:** Per-tenant sitemap config

**Migration steps:**
1. Reuse `tenantId` column on `site_settings` (same as robots)
2. `loadSitemapConfig()` accepts optional `tenantId`
3. Sitemap generation routes read tenant-specific config
4. Admin UI already exists in SEO Command Center

#### 2.2.6 Structured Data Templates → `TenantConfig`-driven generators

**Current:** `structuredData.ts` with hardcoded clinic name, address, phone, etc.

**Target:** `getOrganizationSchema(config)`, `getMedicalBusinessSchema(config)`, etc.

**Migration steps:**
1. Refactor each generator to accept `TenantConfig` as parameter
2. Pull `name` from `config.branding` / `config.seo.siteName`
3. Pull `address` from `config.contact.address`
4. Pull `geo` from `config.contact.geo`
5. Pull `openingHours` from `config.contact.openingHours`
6. Pull `sameAs` from `config.social.links`
7. Pull `medicalSpecialty` from `config.business.medicalSpecialties`
8. Pull `priceRange` from `config.business.priceRange`
9. Pull `telephone` from `config.contact.phone`
10. `getBreadcrumbSchema()` — already dynamic, just fix label source
11. Add `StructuredDataTemplate` type to `TenantConfig.seo` for custom schema overrides

---

## 3. Technical Architecture

### 3.1 TenantConfig Directory Structure

```
packages/platform-config/src/
├── index.ts                          # Main entry — re-exports all
├── schema/
│   ├── tenant-config.schema.ts       # Main TenantConfig Zod schema
│   ├── navigation.schema.ts          # NavItem, TenantNavigation schemas
│   ├── seo.schema.ts                 # TenantSeo, CanonicalPreset schemas
│   ├── routes.schema.ts              # RouteLabel, RouteSlug, BreadcrumbRule schemas
│   ├── metadata.schema.ts            # StructuredDataTemplate, MetaOverride schemas
│   └── defaults.ts                   # defaultTenantConfig with all populated defaults
├── resolvers/
│   ├── navigation.resolver.ts        # buildNavigation(), getRouteLabels(), getBreadcrumbLabel()
│   ├── seo.resolver.ts               # getSeoConfig(), getLocaleSiteUrls()
│   ├── routes.resolver.ts            # getRouteSlug(), resolveRoutePath()
│   └── metadata.resolver.ts          # getOrganizationSchema(), getMedicalBusinessSchema()
└── validators/
    ├── navigation.validator.ts       # Validate nav items, detect orphans
    ├── seo.validator.ts              # Validate SEO config, meta lengths
    └── routes.validator.ts           # Validate route labels coverage
```

### 3.2 Schema Additions to `TenantConfig`

```typescript
// ─── routes.schema.ts ──────────────────────────────────────────────────────────

export const breadcrumbRuleSchema = z.object({
  path: z.string(),                    // e.g., '/zabiegi/[slug]'
  labelKey: z.string(),                // i18n key, e.g., 'breadcrumbs.procedureDetail'
  parentPath: z.string().optional(),   // for nested breadcrumbs
});

export type BreadcrumbRule = z.infer<typeof breadcrumbRuleSchema>;

// ─── seo.schema.ts ──────────────────────────────────────────────────────────────

export const structuredDataTemplateSchema = z.object({
  type: z.enum([
    'Organization', 'MedicalClinic', 'MedicalBusiness', 'WebSite',
    'BreadcrumbList', 'Physician', 'MedicalProcedure', 'FAQPage',
    'Article', 'Review', 'AggregateRating',
  ]),
  template: z.string(),                // JSON-LD template with {{variable}} placeholders
  enabled: z.boolean().default(true),
  priority: z.number().int().min(0).default(0),
});

export type StructuredDataTemplate = z.infer<typeof structuredDataTemplateSchema>;

export const tenantSeoSchema = z.object({
  siteUrl: z.string().url(),
  siteName: z.string(),
  siteNameShort: z.string(),
  defaultTitle: z.string(),
  defaultDescription: z.string(),
  defaultImage: z.string().url(),
  defaultKeywords: z.string().optional(),
  themeColor: z.string().default('#ffffff'),
  titleTemplate: z.string().optional(),        // e.g., '%s | Art Medical Center'
  canonicalPreset: z.enum(['self', 'cross-locale', 'parameter-strip', 'custom']).default('self'),
  verification: z.object({
    google: z.string().optional(),
    bing: z.string().optional(),
    yandex: z.string().optional(),
  }).optional(),
  googleAnalytics: z.object({ measurementId: z.string() }).optional(),
  googleTagManager: z.object({ containerId: z.string() }).optional(),
  structuredDataTemplates: z.array(structuredDataTemplateSchema).optional(),
  defaultBreadcrumbsEnabled: z.boolean().default(true),
  defaultOgImageUrl: z.string().url().optional(),
  defaultTwitterCard: z.enum(['summary', 'summary_large_image']).default('summary_large_image'),
  twitterSite: z.string().optional(),
});

// ─── metadata.schema.ts ────────────────────────────────────────────────────────

export const routeMetadataSchema = z.object({
  path: z.string(),
  titleKey: z.string().optional(),            // i18n key for meta title
  descriptionKey: z.string().optional(),      // i18n key for meta description
  canonicalOverride: z.string().optional(),
  robotsDirective: z.enum(['index,follow', 'noindex,follow', 'index,nofollow', 'noindex,nofollow']).default('index,follow'),
  ogImage: z.string().url().optional(),
  structuredDataType: z.string().optional(),  // which template to use
});

export type RouteMetadata = z.infer<typeof routeMetadataSchema>;
```

### 3.3 Updated `TenantConfig` Shape (Additions Only)

```typescript
// Additions to the existing tenantConfigSchema:

i18n: z.object({
  defaultLocale: z.string().default('pl'),
  supportedLocales: z.array(z.string()).optional(),
  localeSiteUrls: z.record(z.string(), z.string()).optional(),
  routeLabels: z.record(z.string(), z.record(z.string(), z.string())).optional(),
  routeSlugs: z.record(z.string(), z.record(z.string(), z.string())).optional(),
  breadcrumbRules: z.array(breadcrumbRuleSchema).optional(),   // NEW
}),

seo: tenantSeoSchema,  // EXPANDED with canonicalPreset, structuredDataTemplates, etc.

navigation: tenantNavigationSchema.optional(),  // unchanged

routes: z.object({                                            // NEW
  metadata: z.array(routeMetadataSchema).optional(),          // NEW
  redirects: z.array(z.object({                               // MOVED from top-level
    source: z.string(),
    destination: z.string(),
    permanent: z.boolean().default(false),
  })).optional(),
}).optional(),
```

### 3.4 Data Flow Architecture

```
                    ┌─────────────────────────┐
                    │   TenantConfig (Zod)    │
                    │  packages/platform-config│
                    └───────────┬─────────────┘
                                │
                    ┌───────────▼─────────────┐
                    │   Config Resolvers       │
                    │  (navigation, seo,       │
                    │   routes, metadata)      │
                    └───────────┬─────────────┘
                                │
              ┌─────────────────┼─────────────────┐
              │                 │                 │
    ┌─────────▼──────┐  ┌──────▼───────┐  ┌──────▼───────┐
    │  Navigation    │  │  SEO Config  │  │  Metadata    │
    │  Components    │  │  (meta tags) │  │  (JSON-LD)   │
    └────────────────┘  └──────────────┘  └──────────────┘
              │                 │                 │
    ┌─────────▼──────┐  ┌──────▼───────┐  ┌──────▼───────┐
    │  site_settings │  │  site_settings│  │  site_settings│
    │  (tenant-scoped│  │  (page_seo_   │  │  (structured_ │
    │   nav overrides│  │   overrides)  │  │   data_templates)│
    └────────────────┘  └──────────────┘  └──────────────┘
```

---

## 4. Implementation Details

### 4.1 Configuration-Driven Navigation System

**Current flow:**
```
PLATFORM_MARKETING_NAV (hardcoded) → buildNavigation(config) → LandingHeaderClient
```

**Target flow:**
```
TenantConfig.navigation (or defaultTenantConfig.navigation) → buildNavigation(config) → LandingHeaderClient
```

**Implementation:**

```typescript
// src/config/navigation.ts (revised)

import { defaultTenantConfig, type TenantConfig, type NavItem } from './tenant.schema';
import { isFeatureEnabled } from './features';

export interface ResolvedNavigation {
  marketing: NavItem[];
  admin: NavItem[];
  footer: NavItem[];
  ctaPrimary: { label: string; href: string } | null;
  ctaSecondary: { label: string; href: string } | null;
}

export function buildNavigation(config: TenantConfig): ResolvedNavigation {
  const defaults = defaultTenantConfig.navigation!;
  const tenantNav = config.navigation;

  const marketing = filterByFeatureFlags(tenantNav?.marketing ?? defaults.marketing ?? [], config);
  const admin = filterByFeatureFlags(tenantNav?.admin ?? defaults.admin ?? [], config);
  const footer = tenantNav?.footer ?? defaults.footer ?? [];
  const ctaPrimary = tenantNav?.ctaPrimary ?? defaults.ctaPrimary ?? null;
  const ctaSecondary = tenantNav?.ctaSecondary ?? defaults.ctaSecondary ?? null;

  return { marketing, admin, footer, ctaPrimary, ctaSecondary };
}

export function getRouteLabels(config: TenantConfig, locale: string): Record<string, string> {
  return config.i18n.routeLabels?.[locale] ?? defaultTenantConfig.i18n.routeLabels?.[locale] ?? {};
}

export function getBreadcrumbLabel(pathname: string, locale: string, config: TenantConfig): string {
  const labels = getRouteLabels(config, locale);
  return labels[pathname] ?? pathname;
}

export function getRouteSlug(
  routeKey: string,
  locale: string,
  config: TenantConfig
): string {
  return config.i18n.routeSlugs?.[locale]?.[routeKey]
    ?? defaultTenantConfig.i18n.routeSlugs?.[locale]?.[routeKey]
    ?? routeKey;
}
```

**Key principles:**
- All labels are i18n keys (e.g., `nav.procedures`), never hardcoded strings
- Feature flags filter items at resolution time
- Tenant overrides merge over platform defaults
- Route slugs enable per-tenant URL customization (e.g., `/zabiegi` vs `/treatments`)

### 4.2 Tenant-Aware SEO Settings

**Current flow:**
```
process.env.NEXT_PUBLIC_SITE_URL → SEO_CONFIG singleton → generatePageMetadata()
```

**Target flow:**
```
TenantConfig.seo (layer 1) → GlobalSeoConfig from DB (layer 2) → env fallback (layer 3) → generatePageMetadata()
```

**Implementation:**

```typescript
// src/config/seo.resolver.ts (new)

import type { TenantConfig } from './tenant.schema';
import { defaultTenantConfig } from './tenant.schema';
import type { SEOConfig } from '@/features/seo/services/seoConfig';

export function getSeoConfig(config: TenantConfig): Omit<SEOConfig, 'clinic'> {
  const t = config.seo;
  const d = defaultTenantConfig.seo;

  return {
    siteUrl: t.siteUrl || d.siteUrl,
    siteName: t.siteName || d.siteName,
    siteNameShort: t.siteNameShort || d.siteNameShort,
    defaultTitle: t.defaultTitle || d.defaultTitle,
    defaultDescription: t.defaultDescription || d.defaultDescription,
    defaultImage: t.defaultImage || d.defaultImage,
    locale: config.i18n.defaultLocale || 'pl',
    localeAlternates: config.i18n.supportedLocales ?? ['pl', 'en', 'de'],
    themeColor: t.themeColor || d.themeColor,
    verification: t.verification ?? {},
  };
}

export function getLocaleSiteUrls(config: TenantConfig): Record<string, string> {
  return config.i18n.localeSiteUrls
    ?? defaultTenantConfig.i18n.localeSiteUrls
    ?? { pl: config.seo.siteUrl, en: config.seo.siteUrl, de: config.seo.siteUrl };
}

export function getCanonicalPreset(config: TenantConfig): CanonicalPresetType {
  return config.seo.canonicalPreset ?? 'self';
}
```

**DB integration:**
- `loadGlobalSeoConfig()` already exists and works — keep it as layer 2
- Add `tenantId` parameter to `loadGlobalSeoConfig(tenantId?: string)`
- `site_settings` table gets `tenantId` column (nullable, backward compatible)
- When `tenantId` is null, reads platform-level config (current behavior)

### 4.3 Dynamic Route Label Retrieval

**Current:**
```typescript
import { ROUTE_LABELS } from '@/features/seo/services/seoConfig';
const label = ROUTE_LABELS[locale][pathname]; // hardcoded
```

**Target:**
```typescript
import { getBreadcrumbLabel } from '@/config/navigation';
import { useTenantConfig } from '@/config/useTenantConfig';

function Breadcrumbs({ pathname, locale }: { pathname: string; locale: string }) {
  const config = useTenantConfig();
  const label = getBreadcrumbLabel(pathname, locale, config);
  // ...
}
```

**For nested/dynamic routes:**
```typescript
export function getBreadcrumbLabel(pathname: string, locale: string, config: TenantConfig): string {
  const labels = getRouteLabels(config, locale);

  // 1. Exact match
  if (labels[pathname]) return labels[pathname];

  // 2. Pattern match via breadcrumbRules
  const rules = config.i18n.breadcrumbRules ?? [];
  for (const rule of rules) {
    const pattern = rule.path.replace(/\[.*?\]/g, '([^/]+)');
    const match = pathname.match(new RegExp(`^${pattern}$`));
    if (match) return rule.labelKey; // resolved via i18n
  }

  // 3. Segment-based fallback
  const segments = pathname.split('/').filter(Boolean);
  if (segments.length > 0) {
    const parentPath = `/${segments[0]}`;
    if (labels[parentPath]) return labels[parentPath];
  }

  // 4. Raw path
  return pathname;
}
```

### 4.4 Dynamic Structured Data Generation

**Current:**
```typescript
export const getOrganizationSchema = (): SchemaOrg => ({
  '@type': 'Organization',
  name: 'Art Medical Center',                    // hardcoded
  url: SEO_CONFIG.siteUrl,                       // env-driven
  address: { streetAddress: 'ul. Przykładowa 1' }, // hardcoded
  // ...
});
```

**Target:**
```typescript
export function getOrganizationSchema(config: TenantConfig): SchemaOrg {
  return {
    '@type': 'Organization',
    '@context': 'https://schema.org',
    name: config.seo.siteName,
    url: config.seo.siteUrl,
    logo: `${config.seo.siteUrl}${config.branding.logoUrl}`,
    description: config.seo.defaultDescription,
    address: {
      '@type': 'PostalAddress',
      streetAddress: config.contact.address.street,
      addressLocality: config.contact.address.city,
      postalCode: config.contact.address.postalCode,
      addressCountry: config.contact.address.country,
    },
    contactPoint: {
      '@type': 'ContactPoint',
      telephone: config.contact.phone,
      contactType: 'customer service',
      availableLanguage: config.i18n.supportedLocales ?? ['pl', 'en', 'de'],
    },
    sameAs: config.social?.links?.map(l => l.url) ?? [],
  };
}

export function getMedicalBusinessSchema(config: TenantConfig): SchemaOrg {
  return {
    '@type': 'MedicalBusiness',
    '@context': 'https://schema.org',
    name: config.seo.siteName,
    image: `${config.seo.siteUrl}${config.branding.logoUrl}`,
    '@id': config.seo.siteUrl,
    url: config.seo.siteUrl,
    telephone: config.contact.phone,
    priceRange: config.business.priceRange ?? '$$',
    address: { /* same as above */ },
    geo: {
      '@type': 'GeoCoordinates',
      latitude: config.contact.geo.lat,
      longitude: config.contact.geo.lng,
    },
    openingHoursSpecification: (config.contact.openingHours ?? []).map(h => ({
      '@type': 'OpeningHoursSpecification',
      dayOfWeek: h.day,
      opens: h.opens,
      closes: h.closes,
    })),
    medicalSpecialty: config.business.medicalSpecialties ?? [],
  };
}

export function getBreadcrumbSchema(
  items: BreadcrumbItem[],
  config: TenantConfig
): SchemaOrg {
  // items already have names from getBreadcrumbLabel()
  return {
    '@type': 'BreadcrumbList',
    '@context': 'https://schema.org',
    itemListElement: items.map((item, index) => ({
      '@type': 'ListItem',
      position: index + 1,
      name: item.name,
      item: item.url,
    })),
  };
}
```

**Custom template support:**
```typescript
export function renderStructuredDataTemplate(
  template: StructuredDataTemplate,
  config: TenantConfig
): SchemaOrg | null {
  try {
    const resolved = template.template.replace(
      /\{\{(\w+(?:\.\w+)*)\}\}/g,
      (_, path: string) => {
        const value = path.split('.').reduce<unknown>(
          (obj, key) => (obj as Record<string, unknown>)?.[key],
          config
        );
        return String(value ?? '');
      }
    );
    return JSON.parse(resolved);
  } catch {
    return null;
  }
}
```

---

## 5. Implementation Roadmap

### Phase 8C-1: Schema & Defaults (2-3 days)

| Step | Task | Files |
|------|------|-------|
| 1 | Split `packages/platform-config/src/index.ts` into `schema/` sub-modules | `packages/platform-config/src/schema/*.ts` |
| 2 | Add `breadcrumbRuleSchema`, `structuredDataTemplateSchema`, `tenantSeoSchema` (expanded), `routeMetadataSchema` | `packages/platform-config/src/schema/*.ts` |
| 3 | Populate `defaultTenantConfig` with current `ROUTE_LABELS`, `PLATFORM_*_NAV`, `SEO_CONFIG` values | `packages/platform-config/src/schema/defaults.ts` |
| 4 | Create resolver functions | `packages/platform-config/src/resolvers/*.ts` |
| 5 | Add `tenantId` column to `site_settings` table (idempotent migration) | `drizzle/0058_*.sql` |

### Phase 8C-2: Navigation Migration (2-3 days)

| Step | Task | Files |
|------|------|-------|
| 1 | Remove hardcoded `PLATFORM_*_NAV` constants from `navigation.ts` | `src/config/navigation.ts` |
| 2 | Wire `buildNavigation()` to read from `defaultTenantConfig.navigation` | `src/config/navigation.ts` |
| 3 | Add `getRouteLabels()`, `getBreadcrumbLabel()`, `getRouteSlug()` | `src/config/navigation.ts` |
| 4 | Replace `ROUTE_LABELS` imports across codebase with `getRouteLabels()` | All breadcrumb/nav consumers |
| 5 | Update `Footer.tsx` to consume `ResolvedNavigation.footer` | `src/components/Footer.tsx` |
| 6 | Add admin CRUD UI for navigation items | `src/app/admin/[[...slug]]/navigation/` |

### Phase 8C-3: SEO Migration (2-3 days)

| Step | Task | Files |
|------|------|-------|
| 1 | Create `getSeoConfig(config)` resolver | `src/config/seo.resolver.ts` |
| 2 | Replace `SEO_CONFIG` singleton usage with `getSeoConfig(config)` | All SEO consumers |
| 3 | Replace `LOCALE_SITE_URLS` with `getLocaleSiteUrls(config)` | `seoConfig.ts`, `sitemap.ts` |
| 4 | Add `canonicalPreset` to `TenantConfig.seo` schema | `packages/platform-config/src/schema/seo.schema.ts` |
| 5 | Wire canonical preset selection through `generatePageMetadata()` | `src/app/[locale]/layout.tsx` |
| 6 | Add `tenantId` parameter to `loadGlobalSeoConfig()`, `loadRobotsTxtConfig()`, `loadSitemapConfig()` | `src/lib/globalSeoConfig.server.ts` |

### Phase 8C-4: Structured Data Migration (1-2 days)

| Step | Task | Files |
|------|------|-------|
| 1 | Refactor `getOrganizationSchema()` to accept `TenantConfig` | `src/utils/structuredData.ts` |
| 2 | Refactor `getMedicalBusinessSchema()` to accept `TenantConfig` | `src/utils/structuredData.ts` |
| 3 | Refactor `getWebSiteSchema()` to accept `TenantConfig` | `src/utils/structuredData.ts` |
| 4 | Add `renderStructuredDataTemplate()` for custom templates | `src/utils/structuredData.ts` |
| 5 | Update all call sites to pass `config` | `src/app/layout.tsx`, page layouts |
| 6 | Add admin UI for structured data template management | `src/app/admin/[[...slug]]/seo/structured-data/` |

### Phase 8C-5: Cleanup & Deprecation (1 day)

| Step | Task | Files |
|------|------|-------|
| 1 | Mark `ROUTE_LABELS` as `@deprecated` with JSDoc | `src/features/seo/services/seoConfig.ts` |
| 2 | Mark `SEO_CONFIG` singleton as `@deprecated` | `src/features/seo/services/seoConfig.ts` |
| 3 | Mark `PLATFORM_*_NAV` constants as `@deprecated` | `src/config/navigation.ts` |
| 4 | Add ESLint rule `no-alien-literals` to catch hardcoded route labels | `eslint-rules/no-alien-literals.mjs` |
| 5 | Run full validation: `npm run typecheck && npm run lint && npm run build` | — |

---

## 6. Validation & Acceptance Checklist

### 6.1 Navigation Is Entirely Configuration-Driven

- [ ] `PLATFORM_MARKETING_NAV`, `PLATFORM_ADMIN_NAV`, `PLATFORM_FOOTER_NAV` constants removed from `navigation.ts`
- [ ] `buildNavigation()` reads exclusively from `TenantConfig.navigation` / `defaultTenantConfig.navigation`
- [ ] `Footer.tsx` consumes `ResolvedNavigation.footer` — no inline `navigationLinks` array
- [ ] `LandingHeaderClient.tsx` consumes `ResolvedNavigation.marketing` — no inline nav items
- [ ] Admin UI exists for CRUD of navigation items per tenant
- [ ] Feature flag filtering works on tenant-configured nav items
- [ ] CTA buttons (primary/secondary) are config-driven
- [ ] Nav items support nested children (dropdown menus)

### 6.2 SEO Settings Are Contextually Aware of the Specific Tenant

- [ ] `getSeoConfig(config: TenantConfig)` is the primary SEO config resolver
- [ ] `SEO_CONFIG` singleton is deprecated and not imported in any production code
- [ ] `LOCALE_SITE_URLS` is replaced by `getLocaleSiteUrls(config)`
- [ ] `X_DEFAULT_SITE_URL` is replaced by `config.seo.siteUrl`
- [ ] `GlobalSeoConfig` from `site_settings` supports `tenantId` scoping
- [ ] `RobotsTxtConfig` from `site_settings` supports `tenantId` scoping
- [ ] `SitemapConfig` from `site_settings` supports `tenantId` scoping
- [ ] Canonical preset is read from `TenantConfig.seo.canonicalPreset`
- [ ] `generatePageMetadata()` uses tenant-aware config as layer 1

### 6.3 Zero Hardcoded Route Labels Remain in the Application Logic

- [ ] `ROUTE_LABELS` export is `@deprecated` and not imported in any production code
- [ ] `getRouteLabels(config, locale)` is the sole route label resolver
- [ ] `getBreadcrumbLabel(pathname, locale, config)` is used by all breadcrumb components
- [ ] Dynamic routes (`/zabiegi/[slug]`) resolve labels via `breadcrumbRules`
- [ ] Route slugs (`/zabiegi` vs `/treatments`) are configurable via `TenantConfig.i18n.routeSlugs`
- [ ] ESLint rule `no-alien-literals` flags hardcoded route label strings
- [ ] `grep -r "ROUTE_LABELS" src/ --include="*.ts" --include="*.tsx"` returns zero non-deprecated matches

### 6.4 Structured Data Is Dynamically Generated from the Configuration

- [ ] `getOrganizationSchema(config)` replaces `getOrganizationSchema()` — no hardcoded values
- [ ] `getMedicalBusinessSchema(config)` replaces `getMedicalBusinessSchema()` — no hardcoded values
- [ ] `getWebSiteSchema(config)` replaces `getWebSiteSchema()` — no hardcoded values
- [ ] `getBreadcrumbSchema(items, config)` uses tenant-aware labels
- [ ] Custom `StructuredDataTemplate` support is implemented and tested
- [ ] `renderStructuredDataTemplate()` resolves `{{variable}}` placeholders from `TenantConfig`
- [ ] JSON-LD output validates against schema.org structured data validator
- [ ] Admin UI exists for managing structured data templates per tenant

### 6.5 Build & Quality Gates

- [ ] `npm run typecheck` passes with zero errors
- [ ] `npm run lint` passes with zero errors
- [ ] `npm run build` passes (with `NODE_OPTIONS='--max-old-space-size=6144'`)
- [ ] No new `any` types introduced
- [ ] No new console.logs in production code
- [ ] All new schemas have Zod validation
- [ ] Migration SQL is idempotent with guarded ALTERs
- [ ] Backward compatibility: existing single-tenant deployment works without config changes

---

## 7. Risk Mitigation

| Risk | Impact | Mitigation |
|------|--------|------------|
| Breaking existing SEO meta tags | High — affects search rankings | Keep `SEO_CONFIG` as deprecated fallback during transition; feature-flag the new resolver |
| Admin UI complexity for nav CRUD | Medium | Reuse existing admin patterns from SEO Command Center |
| `site_settings` tenant scoping migration | Medium | Add nullable `tenantId` column — existing rows default to platform-level |
| Performance regression from config resolution | Low | Resolvers are pure functions; cache via `unstable_cache` like existing patterns |
| i18n key gaps for new nav items | Low | All new keys added to `messages/{pl,en,de}.json` before deployment |
| Structured data template injection | Medium — security | Validate templates with Zod; sanitize `{{variable}}` resolution; no raw user HTML |

---

## 8. 21-Mesh Task Summary

**Phase Status:** Analyze (planning document — no code changes yet)
**Systems Engaged:** 2, 3, 5, 8, 9, 10, 11, 14, 16, 17
**Optimizations:** Systems 9 (SEO intelligence), 10 (performance budgets), 11 (UX/microinteraction) addressed in design
**Compliance Check:** System 8 (PII/secrets — structured data must not expose patient data), System 17 (a11y — nav items require proper ARIA labels)

**Skills Selected (Subsystem 2):**
- `featured_snippet_optimization` (confidence: 0.33) — SEO structured data design
- `seo_optimization` (confidence: 0.28) — SEO config migration
- `final_polish_orchestration` (confidence: 0.25) — system 21 coordination
- `code_analysis` (confidence: 0.23) — codebase assessment
- `ux_polish` (confidence: 0.20) — navigation UX
- `cro_system` (confidence: 0.20) — CTA configuration
- `brand_consistency_engine` (confidence: 0.20) — brand in structured data
- `design_system` (confidence: 0.15) — token alignment

**Agents Assigned (Subsystem 3):**
- `AnswerEngineOptimizer` → `featured_snippet_optimization_40503072` — structured data templates
- `ALIEN` → `seo_optimization_6ad19fbd` — SEO config migration
- `ALIEN` → `code_analysis_3caddcb0` — codebase gap analysis
- `ALIEN` → `final_polish_orchestration_b45db791` — final polish coordination
- `ALIEN` → `ux_polish_3e9d8e42` — navigation UX
- `ALIEN` → `design_system_f28ccfd4` — design token alignment
- `ALIEN` → `cro_system_c3db4ace` — CTA config
- `ALIEN` → `brand_consistency_engine_809bf94d` — brand in structured data

**Validation:** Not required — this is a planning document, no code changes made
**Delegation:** Inline — no code delegation required for architecture planning
