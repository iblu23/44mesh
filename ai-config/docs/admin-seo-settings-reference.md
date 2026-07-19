# Admin SEO Settings Reference

> Detailed technical reference for every SEO-related setting exposed across the ALIEN admin dashboard.
>
> Scope: admin UI surfaces, field ownership, API/storage mapping, SSR/runtime consumers, permissions, overlaps, and current implementation gaps.

---

## Table of Contents

1. [Purpose](#purpose)
2. [At-a-Glance Map](#at-a-glance-map)
3. [Admin Navigation and Ownership Model](#admin-navigation-and-ownership-model)
4. [SEO Command Center](#seo-command-center)
5. [Local SEO](#local-seo)
6. [Procedures SEO](#procedures-seo)
7. [Staff SEO](#staff-seo)
8. [News SEO](#news-seo)
9. [Patient Content SEO](#patient-content-seo)
10. [Price List SEO (`/cennik`)](#price-list-seo-cennik)
11. [Image Alt Text and SEO-Adjacent Media Fields](#image-alt-text-and-seo-adjacent-media-fields)
12. [Storage and Data Model](#storage-and-data-model)
13. [Runtime Wiring and Precedence](#runtime-wiring-and-precedence)
14. [Permissions and Access Boundaries](#permissions-and-access-boundaries)
15. [Overlaps, Duplication Risks, and Gaps](#overlaps-duplication-risks-and-gaps)
16. [Operator Cheat Sheet](#operator-cheat-sheet)

---

## Purpose

SEO in ALIEN is not managed in a single form. It is split across:

- a superadmin-oriented global hub,
- entity-specific editors,
- local SEO/location tooling,
- a dedicated `/cennik` SEO editor,
- and a few SEO-adjacent media controls.

This document answers four questions:

1. Which admin surface owns which SEO fields?
2. Where is that data stored?
3. Which runtime path consumes it?
4. Where does the UI promise more than the current in-repo backend actually implements?

---

## At-a-Glance Map

```mermaid
flowchart TD
    adminUi[AdminSEOUIs] --> commandCenter[SeoCommandCenter]
    adminUi --> localSeo[LocalSeo]
    adminUi --> entityEditors[EntityEditors]
    adminUi --> priceSeo[PriceListSeo]
    adminUi --> mediaAlt[ImageAltText]

    commandCenter --> siteSettings[site_settings]
    commandCenter --> pageOverrides[page_seo_overrides]
    localSeo --> localTables[locations_content_locations]
    entityEditors --> entityTables[procedures_staff_news_patient_content]
    priceSeo --> priceSetting[price_list_seo_config]
    mediaAlt --> assetFields[image_alt_alt_text]

    siteSettings --> runtime[SSR_MetadataConsumers]
    pageOverrides --> runtime
    localTables --> runtime
    entityTables --> runtime
    priceSetting --> runtime
```

---

## Admin Navigation and Ownership Model

The main admin shell is hash-routed through:

- `src/app/[locale]/(admin)/admin/page.tsx`
- `src/components/admin/AdminDashboard.tsx`

Important SEO-related tabs in `AdminDashboard`:

- `#procedures`
- `#staff`
- `#news`
- `#patient-content`
- `#local-seo`
- `#seo-command-center`
- `#prices`

Important behavior:

- `AdminDashboard.tsx` marks `procedures`, `staff`, `news`, and `local-seo` as `REQUIRED_SCHEMA_TABS`.
- `src/components/admin/adminNavigationAccess.ts` marks `seo-command-center` as `SUPERADMIN_ONLY_NAV_IDS`.
- The Command Center itself also documents read-only access for regular admins and write access for superadmins.

Practical ownership split:

- `SEO Command Center`: global defaults, page-level overrides, robots, sitemap, bulk actions.
- `Local SEO`: city/location metadata and entity x location SEO pages.
- `Procedures`, `Staff`, `News`, `Patient Content`: entity-specific SEO fields.
- `Price list`: dedicated `/cennik` editor.
- `Images` / editor block UIs: alt text and social-preview supporting media fields.

---

## SEO Command Center

Primary files:

- `src/components/admin/seo-command-center/SeoCommandCenter.tsx`
- `src/components/admin/seo-command-center/editors/PageSeoEditor.tsx`
- `src/components/admin/seo-command-center/panels/*.tsx`
- `src/lib/globalSeoConfig.ts`
- `src/lib/pageSeoOverrides.ts`

### Purpose

This is the intended single source of truth for:

- page-level marketing metadata overrides,
- global SEO defaults,
- `robots.txt`,
- sitemap configuration,
- organization-level schema defaults,
- bulk SEO hygiene operations.

### Panels

`SeoCommandCenter.tsx` defines 11 panels:

1. `overview`
2. `basic-on-page`
3. `technical`
4. `mobile-ux`
5. `content`
6. `indexing`
7. `off-page`
8. `advanced`
9. `sitemap`
10. `globals`
11. `bulk`

### Page-level override fields

`PageSeoEditor.tsx` edits `PageSeoOverride` from `src/lib/pageSeoOverrides.ts`:

- `titleTag`
- `metaDescription`
- `canonicalUrl`
- `h1Override`
- `focusKeywords`
- `metaRobots`
- `noindex`
- `ogTitle`
- `ogDescription`
- `ogImageUrl`
- `ogImageAlt`
- `twitterCard`
- `twitterTitle`
- `twitterDescription`
- `hreflangOverrides`
- `schemaMarkup`
- `breadcrumbsEnabled`
- `seoScore`

Supported page keys come from `PAGE_SEO_KEYS` in `src/lib/pageSeoOverrides.ts`, including:

- `home`
- `zabiegi`
- `aktualnosci`
- `dla-pacjentow`
- `zespol`
- `galeria`
- `kontakt`
- `nasze-centrum`
- `konsultacja`
- `cennik`
- `booking`
- `medical-travel`
- international pillar pages
- legal pages

Supported locales are `pl`, `en`, `de`.

### Panel-by-panel ownership

#### Overview

Read-only high-level health:

- average score
- override coverage
- duplicate titles
- missing titles / descriptions
- schema coverage by entity

#### Basic On-Page

Uses `PageSeoEditor` with `sections={['basic']}`:

- `titleTag`
- `metaDescription`
- `canonicalUrl`
- `h1Override`

#### Technical SEO

Uses `TechnicalSeoPanel.tsx` and edits `RobotsTxtConfig`:

- `rules[].userAgent`
- `rules[].allow`
- `rules[].disallow`
- `rules[].crawlDelay`
- `sitemaps`
- `host`
- `customBody`

Also embeds `PageSeoAiAssistant`, which generates page draft SEO by reusing `POST /api/ai/local-seo-assist`.

#### Mobile & UX

Primarily informational / monitoring-oriented. It is part of the UI shell but is not the primary owner of persistent metadata fields in the same way as Basic / Advanced / Technical.

#### Content SEO

`ContentSeoPanel.tsx` does two things:

- shows aggregate missing-title / missing-description / duplicate-title counts,
- deep-links operators to `#procedures`, `#staff`, `#news`, `#patient-content`, `#local-seo`, `#prices`.

It also reuses `PageSeoEditor` with `sections={['content']}` to edit:

- `focusKeywords`

#### Indexing & Visibility

Uses `PageSeoEditor` with indexing-focused sections:

- `metaRobots`
- `noindex`
- `canonicalUrl`

#### Off-Page

Primarily informational. Not the canonical owner of entity or page metadata fields.

#### Advanced

`AdvancedPanel.tsx` owns two layers:

1. global organization schema default:
   - `organizationSchemaJsonLd`
2. page-level advanced overrides via `PageSeoEditor sections={['social', 'schema']}`:
   - `ogTitle`
   - `ogDescription`
   - `ogImageUrl`
   - `ogImageAlt`
   - `twitterCard`
   - `twitterTitle`
   - `twitterDescription`
   - `schemaMarkup`
   - `hreflangOverrides`
   - `breadcrumbsEnabled`

#### Sitemap

Backed by `SitemapConfig` from `src/lib/globalSeoConfig.ts`:

- `enabledSegments`
- `lastmodStrategy`
- `priorityOverrides`

#### Globals

Backed by `GlobalSeoConfig` from `src/lib/globalSeoConfig.ts`:

- `defaultOgImageUrl`
- `defaultTwitterCard`
- `twitterSite`
- `titleTemplate`
- `defaultKeywords`
- `googleSiteVerification`
- `bingSiteVerification`
- `yandexSiteVerification`
- `organizationSchemaJsonLd`
- `defaultBreadcrumbsEnabled`

#### Bulk Actions

`BulkActionsPanel.tsx` exposes these operations:

- find/replace SEO titles for `procedures` or `staff`
- find/replace meta descriptions for `procedures` or `staff`
- set `noindex` on draft pages
- revalidate SEO caches
- clear all `page_seo_overrides`

### AI behavior

`src/components/admin/seo-command-center/pageSeoAiHelpers.ts` confirms:

- the Command Center does not introduce a new AI route,
- it reuses `POST /api/ai/local-seo-assist`,
- the same AI pipeline also powers `/cennik` SEO generation.

### Important implementation note

The Command Center client contract exists in `src/services/adminApi/modules/seo.ts`, but the expected routes under `/api/admin/seo-command-center/*` are not present as `route.ts` files in this repository snapshot.

That gap matters and is documented in the [Overlaps, Duplication Risks, and Gaps](#overlaps-duplication-risks-and-gaps) section.

---

## Local SEO

Primary files:

- `src/components/admin/LocalSeoManager.tsx`
- `src/components/admin/local-seo/LocalSeoManagerContainer.tsx`
- `src/app/api/locations/route.ts`
- `src/app/api/content-locations/[id]/route.ts`

### What this surface manages

Local SEO owns two distinct layers:

1. location master data in `locations`
2. generated entity x location pages in `content_locations`

It also cross-links to the global hub via `#seo-command-center`.

### Location-level fields (`locations`)

`LocalSeoManagerContainer.tsx` exposes location form fields such as:

- `name`
- `slug`
- `type`
- `country`
- `countryCode`
- `region`
- geo / distance / order metadata
- `metaTitle`
- `metaDescription`
- `seoKeywords`

These map to `src/db/schema.ts` `locations` columns:

- `meta_title`
- `meta_description`
- `seo_keywords`

### Local page fields (`content_locations`)

`src/app/api/content-locations/[id]/route.ts` and the editor UI confirm ownership of:

- `titleVariant`
- `descriptionVariant`
- `contentVariant`
- `canonicalUrl`
- `isCanonical`
- `schemaMarkup`
- `hreflangOverrides`
- `ogTitle`
- `ogDescription`
- `ogImageUrl`
- `ogImageAlt`
- `twitterTitle`
- `twitterDescription`
- `twitterImageUrl`
- `focusKeywords`
- `robotsDirectives`
- `h1Override`
- `imageAlt`
- publish / revision metadata

### Extra local SEO operations

The local SEO area also owns:

- AI generation queue / bulk generation
- revision history and rollback
- QA / SEO dashboard data
- translation utilities
- SSR preview device toggles
- `SeoSentinel` scoring / reporting

### APIs used

- `GET/POST /api/locations`
- `PUT/DELETE /api/locations/[slug]`
- `GET/PUT/DELETE /api/content-locations/[id]`
- `POST/DELETE /api/content-locations/generate-all`
- `POST /api/ai/local-seo-assist`
- `GET/POST /api/dashboard/seo-qa`

### Runtime target

This data feeds dynamic localized landing pages such as procedure-location, staff-location, and news-location routes.

---

## Procedures SEO

Primary files:

- `src/components/admin/ProcedureSeoFields.tsx`
- `src/components/admin/ProcedureEditor.tsx`
- `src/db/schema.ts`

### Owned fields

`ProcedureSeoFields.tsx` defines `SeoFormData` with:

- `seo_title`
- `seo_description`
- `seo_keywords`
- `canonical_url`
- `og_title`
- `og_description`
- `og_image_alt`
- `image_alt`
- `schema_markup`

The procedure editor also includes:

- score analysis via `analyzeSeo`
- slug generation helpers
- canonical generation helpers
- `SeoSentinel`
- AI autofill
- JSON-LD generation

### Stored in

Main storage is `procedures`:

- `seo_title`
- `seo_description`
- `seo_keywords`
- `canonical_url`
- `og_title`
- `og_description`
- `og_image_url`
- `og_image_alt`
- `image_alt`
- `seo_score`
- `seo_data`
- `schema_markup`

Additional related table:

- `procedure_seo_metadata`

### Runtime target

Procedure detail pages and procedure-location pages use procedure SEO data and related schema utilities such as `src/lib/procedureSeo.ts`.

---

## Staff SEO

Primary files:

- `src/components/admin/StaffSeoFields.tsx`
- `src/components/admin/StaffManager.tsx`
- `src/db/schema.ts`

### Owned fields

`StaffSeoFields.tsx` defines:

- `seo_title`
- `seo_description`
- `seo_keywords`
- `canonical_url`
- `og_title`
- `og_description`
- `og_image_alt`
- `image_alt`
- `schema_markup`

Additional behaviors:

- slug generation
- slug uniqueness check through `/api/admin/check-slug`
- SEO scoring
- `SeoSentinel`
- AI generation
- person schema generation

### Stored in

`staff` columns:

- `seo_title`
- `seo_description`
- `seo_keywords`
- `canonical_url`
- `og_title`
- `og_description`
- `og_image_url`
- `og_image_alt`
- `image_alt`
- `seo_score`
- `seo_data`

### Runtime target

Staff pages and structured data helpers in `src/lib/staffSeo.ts`.

---

## News SEO

Primary files:

- `src/app/[locale]/(admin)/admin/news/create/page.tsx`
- `src/components/admin/news-editor/SeoScorePanel.tsx`
- `src/db/schema.ts`

Important note:

- The active news SEO authoring flow is the `create` page, with `edit` redirecting there.
- The repo contains additional news-editor components, but this page is the active route-level entry point.

### Owned fields

Repo search within the create page shows these SEO fields:

- `focusKeyword`
- `seoTitle`
- `metaDescription`
- `schemaType`
- `ogTitle`
- `ogDescription`
- `ogImageUrl`
- `twitterTitle`
- `twitterDescription`

Block-level media also exposes:

- image `alt`
- image `caption`

The page includes:

- SERP preview
- social preview
- score panel
- readability / keyword density analysis

### Stored in

`news.seo_metadata` JSON and supporting article fields:

- `seo_metadata`
- `image_alt`
- article title / excerpt / blocks used by preview logic

### Runtime target

News detail pages and sitemap inclusion.

---

## Patient Content SEO

Primary files:

- `src/components/admin/PatientContentManager.tsx`
- `src/db/schema.ts`

### Owned fields

`PatientContentManager.tsx` initializes `seo_metadata` with:

- `seoTitle`
- `metaDescription`
- `focusKeyword`
- `schemaMarkup`
- `hreflangOverrides`

Additional behaviors:

- auto-generated schema helper for the content type
- auto-generated hreflang helper
- `SeoSentinel` report
- translation tabs
- publish / draft workflow

### Stored in

`patient_content.seo_metadata` JSON.

### Runtime target

Patient content listing/detail pages and related sitemap entries.

---

## Price List SEO (`/cennik`)

Primary files:

- `src/components/admin/price-manager/PriceListSeoConfig.tsx`
- `src/app/api/admin/page-seo/cennik/route.ts`
- `src/lib/priceListSeoConfig.server.ts`
- `src/app/[locale]/(marketing)/cennik/page.tsx`

### Owned fields

`PriceListSeoConfig.tsx` manages:

- per-locale `title`
- per-locale `description`
- per-locale `keywords`
- global `jsonLd`
- global `hreflangOverrides`

It also provides:

- default JSON-LD injection
- default hreflang injection
- formatting helpers
- per-locale AI generation via `POST /api/ai/local-seo-assist`

### Stored in

`site_settings` key:

- `price_list_seo_config`

### API

Concrete implemented route:

- `GET /api/admin/page-seo/cennik`
- `PUT /api/admin/page-seo/cennik`

This route:

- requires `requireAdminRole`
- validates JSON-LD and hreflang payloads
- persists through `savePriceListSeoConfig()`

### Runtime target

`src/app/[locale]/(marketing)/cennik/page.tsx` calls `loadPriceListSeoConfig()` and uses it during SSR.

---

## Image Alt Text and SEO-Adjacent Media Fields

This is not a standalone SEO module, but several media surfaces affect SEO:

- `ImageManager` for image alt text management
- News block editor image blocks for article image alt text
- Procedure / staff / local SEO editors for `image_alt` or OG image alt text

These fields influence:

- image search relevance
- accessibility
- Open Graph preview quality

Treat them as SEO-adjacent, not as the primary metadata control plane.

---

## Storage and Data Model

### `site_settings`

Generic key/value table in `src/db/schema.ts`.

SEO-relevant keys confirmed in code:

- `global_seo_defaults`
- `robots_txt_config`
- `sitemap_config`
- `price_list_seo_config`

#### `global_seo_defaults`

Shape from `GlobalSeoConfig`:

- `defaultOgImageUrl`
- `defaultTwitterCard`
- `twitterSite`
- `titleTemplate`
- `defaultKeywords`
- `googleSiteVerification`
- `bingSiteVerification`
- `yandexSiteVerification`
- `organizationSchemaJsonLd`
- `defaultBreadcrumbsEnabled`
- `updatedAt`

#### `robots_txt_config`

Shape from `RobotsTxtConfig`:

- `rules[]`
- `sitemaps`
- `host`
- `customBody`
- `updatedAt`

#### `sitemap_config`

Shape from `SitemapConfig`:

- `enabledSegments`
- `lastmodStrategy`
- `priorityOverrides`
- `updatedAt`

#### `price_list_seo_config`

Managed by the dedicated `/cennik` editor:

- `perLocale.pl.title|description|keywords`
- `perLocale.en.title|description|keywords`
- `perLocale.de.title|description|keywords`
- `jsonLd`
- `hreflangOverrides`
- `updatedAt`

### `page_seo_overrides`

Strongly typed per-page per-locale override table:

- `page_key`
- `locale`
- `title_tag`
- `meta_description`
- `canonical_url`
- `h1_override`
- `focus_keywords`
- `meta_robots`
- `noindex`
- `og_title`
- `og_description`
- `og_image_url`
- `og_image_alt`
- `twitter_card`
- `twitter_title`
- `twitter_description`
- `hreflang_overrides`
- `schema_markup`
- `breadcrumbs_enabled`
- `seo_score`
- `updated_by`

### Entity tables / JSON columns

#### `procedures`

- direct SEO columns plus `schema_markup`, `seo_data`, `seo_score`

#### `staff`

- direct SEO columns plus `seo_data`, `seo_score`

#### `news`

- `seo_metadata` JSON
- `image_alt`

#### `patient_content`

- `seo_metadata` JSON

### Local SEO tables

#### `locations`

- `meta_title`
- `meta_description`
- `seo_keywords`

#### `content_locations`

- local title/description/content variants
- canonical
- OG/Twitter
- schema
- hreflang
- robots
- focus keywords
- H1 override
- publish/revision metadata

---

## Runtime Wiring and Precedence

### Global precedence

`src/lib/globalSeoConfig.ts` documents the intended precedence:

1. hardcoded defaults in `SEO_CONFIG`
2. `global_seo_defaults`
3. `page_seo_overrides`
4. page-specific runtime logic

### Confirmed SSR consumers

#### Root layout

`src/app/layout.tsx` calls:

- `loadGlobalSeoConfig()`

This affects root-level metadata such as:

- title template
- default OG image
- verification tokens
- default Twitter config

#### `robots.txt`

`src/app/robots.ts` calls:

- `loadRobotsTxtConfig()`

Behavior:

- if admin rules exist, they win,
- otherwise hardcoded fallback rules are used.

#### Page-level overrides

Confirmed in-repo `loadPageSeoOverride()` usage exists in:

- `src/app/[locale]/(marketing)/page.tsx`
- `src/app/[locale]/(marketing)/kontakt/page.tsx`
- `src/app/[locale]/(marketing)/galeria/page.tsx`
- `src/app/[locale]/(marketing)/zespol/page.tsx`

Those pages merge admin data with:

- `applyPageSeoOverride(...)`

Important nuance:

- `PAGE_SEO_KEYS` includes many more pages than the current repo search shows as wired runtime consumers.
- That means the model and admin UI are broader than the currently confirmed in-repo page adoption.

#### Price list page

`src/app/[locale]/(marketing)/cennik/page.tsx` calls:

- `loadPriceListSeoConfig()`

This is a concrete, fully wired admin-to-SSR path.

### Caching

#### Global config cache

`src/lib/globalSeoConfig.server.ts` uses `unstable_cache` with:

- `GLOBAL_SEO_CACHE_TAG = 'global-seo-config'`

Related tagged reads:

- global defaults
- robots config
- sitemap config

#### Page override cache

`src/lib/pageSeoOverrides.server.ts` uses `unstable_cache` with:

- `PAGE_SEO_CACHE_TAG = 'page-seo-overrides'`
- page-specific tags like `page-seo-overrides:<pageKey>`

#### Important operational note

The server helpers explicitly say mutators are responsible for:

- `revalidateTag(...)`
- `revalidatePath(...)`

The helper layer does not do this automatically.

### Sitemap config caveat

`loadSitemapConfig()` and `saveSitemapConfig()` are implemented, but a repo search in `src/` did not show a public runtime consumer equivalent to the confirmed `layout`, `robots`, or `/cennik` consumers.

In other words:

- sitemap config storage exists,
- admin client methods exist,
- but confirmed in-repo public runtime usage is not obvious from current search results.

---

## Permissions and Access Boundaries

### Navigation layer

`src/components/admin/adminNavigationAccess.ts`:

- `seo-command-center` is superadmin-only in navigation.
- most entity editors are visible to both `admin` and `superadmin`.

### Route layer

Confirmed route protections:

- `/api/admin/page-seo/cennik` uses `requireAdminRole`
- `/api/dashboard/seo-qa` uses `requireAdminRole`
- `/api/locations*` uses `requireAdmin`
- `/api/content-locations*` uses `requireAdmin`

### UI layer

`SeoCommandCenter.tsx` documents:

- read: any authenticated admin
- write: superadmin only

However, because the expected `/api/admin/seo-command-center/*` route files are not present in this repo snapshot, the UI-level intent is ahead of the confirmed route implementation.

### Practical governance model

- `superadmin`: global SEO defaults, page override policy, robots, sitemap, destructive bulk operations
- `admin`: entity-level SEO editing, local SEO editing, `/cennik` SEO editing, SEO QA access

---

## Overlaps, Duplication Risks, and Gaps

This is the most important operational section.

### 1. SEO Command Center client contract vs in-repo API coverage

`src/services/adminApi/modules/seo.ts` defines methods for:

- `/admin/seo-command-center/overview`
- `/admin/seo-command-center/pages`
- `/admin/seo-command-center/pages/[key]`
- `/admin/seo-command-center/pages/[key]/audit`
- `/admin/seo-command-center/globals`
- `/admin/seo-command-center/robots`
- `/admin/seo-command-center/sitemap`
- `/admin/seo-command-center/schema-defaults`
- `/admin/seo-command-center/bulk`

But a search under `src/app/api` for `seo-command-center` returns no matching `route.ts` files in this repo snapshot.

Implication:

- the UI and API client are designed for a richer backend surface,
- but this repository snapshot does not contain those route handlers,
- so the documentation must treat this as intended/partial architecture, not as fully confirmed route coverage.

### 2. `/cennik` has two SEO control planes

`/cennik` can be affected by:

1. dedicated `price_list_seo_config`
2. page-level `PageSeoOverride` for page key `cennik`

That creates overlap between:

- `#prices` -> `PriceListSeoConfig`
- `#seo-command-center` -> page override editor

Suggested interpretation:

- use `PriceListSeoConfig` as the canonical `/cennik` content-specific editor,
- use Command Center only if the team deliberately wants `/cennik` treated like other pillar pages.

### 3. Page override model is broader than current confirmed runtime adoption

`PAGE_SEO_KEYS` includes many pages, but confirmed `loadPageSeoOverride()` consumers in this repo were found only for:

- home
- kontakt
- galeria
- zespol

and separately `/cennik` uses its own dedicated config path.

Implication:

- some page keys may already be planned and modeled,
- but not every key is currently confirmed as wired into public SSR in this repo snapshot.

### 4. Sitemap config persistence exists, runtime consumption is not clearly wired

The storage and loaders exist:

- `loadSitemapConfig()`
- `saveSitemapConfig()`

But current repo search did not show equivalent runtime consumption in sitemap route handlers.

Implication:

- operators should treat the sitemap panel as partially implemented until verified against the route layer.

### 5. AI generation is centralized, not feature-specific

Both:

- Command Center page SEO AI
- `/cennik` AI generation

reuse:

- `POST /api/ai/local-seo-assist`

This is good for consistency, but it also means AI generation quality and field shape are coupled across multiple admin surfaces.

---

## Operator Cheat Sheet

If you need to change a global title template, default OG image, or verification token:

- go to `#seo-command-center` -> `Globals`
- stored in `site_settings.global_seo_defaults`
- consumed by `src/app/layout.tsx`

If you need to change `robots.txt`:

- go to `#seo-command-center` -> `Technical SEO`
- stored in `site_settings.robots_txt_config`
- consumed by `src/app/robots.ts`

If you need to change page-level SEO for a marketing page such as `home` or `kontakt`:

- go to `#seo-command-center` -> page editor
- stored in `page_seo_overrides`
- only some pages are currently confirmed as wired to SSR in this repo snapshot

If you need to change local landing page SEO for an entity x city page:

- go to `#local-seo`
- stored in `content_locations`
- includes canonical, OG, Twitter, schema, robots, H1, keywords

If you need to change location master metadata:

- go to `#local-seo` -> locations section
- stored in `locations.meta_title`, `locations.meta_description`, `locations.seo_keywords`

If you need to change procedure SEO:

- go to `#procedures`
- stored mainly in `procedures`

If you need to change doctor/staff SEO:

- go to `#staff`
- stored mainly in `staff`

If you need to change article SEO:

- go to the news create/edit route
- stored in `news.seo_metadata`

If you need to change patient guide SEO:

- go to `#patient-content`
- stored in `patient_content.seo_metadata`

If you need to change `/cennik` metadata, hreflang, or JSON-LD:

- go to `#prices`
- stored in `site_settings.price_list_seo_config`
- consumed by `src/app/[locale]/(marketing)/cennik/page.tsx`

If you need to bulk rewrite SEO fields or clear page overrides:

- go to `#seo-command-center` -> `Bulk Actions`
- intended to operate on procedures/staff titles/descriptions and `page_seo_overrides`

---

## Summary

ALIEN currently has a layered admin SEO system, not a single one:

- page/global SEO is modeled around the Command Center,
- entity SEO lives inside each editor,
- local SEO is its own subsystem,
- `/cennik` has a dedicated parallel config path.

The storage and SSR helper layer for modernized SEO controls is largely present. The biggest caveat is that the Command Center client/UI surface is more complete than the in-repo `route.ts` coverage visible in this repository snapshot, so engineers and operators should verify route availability before treating every Command Center action as fully implemented.
