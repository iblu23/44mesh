# ALIEN SEO Implementation — End-to-End Reference

> **Generated:** 2026-04-22  
> **Stack:** Next.js 15.5 App Router · next-intl 4.8.3 · PostgreSQL/Drizzle · Cloudflare  
> **Domain:** artmedicalcenter.com  
> **Locales:** `pl` (default) · `en` · `de`

---

## Table of Contents

1. [Architecture Overview](#1-architecture-overview)
2. [Configuration Layer](#2-configuration-layer)
3. [Metadata & Canonical URLs](#3-metadata--canonical-urls)
4. [Per-Page SEO Overrides (CMS)](#4-per-page-seo-overrides-cms)
5. [Structured Data / JSON-LD](#5-structured-data--json-ld)
6. [Sitemaps](#6-sitemaps)
7. [robots.txt](#7-robotstxt)
8. [hreflang & Multilingual](#8-hreflang--multilingual)
9. [Search Console Integration (GSC)](#9-search-console-integration-gsc)
10. [GA4 Analytics Integration](#10-ga4-analytics-integration)
11. [Chrome UX Report (CrUX)](#11-chrome-ux-report-crux)
12. [SEO Command Center (Admin Hub)](#12-seo-command-center-admin-hub)
13. [Environment Variables](#13-environment-variables)
14. [Known Limitations & Next Steps](#14-known-limitations--next-steps)

---

## 1. Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│  PRECEDENCE (lowest → highest)                              │
│                                                             │
│  1. Hardcoded constants (seoConfig.ts)                      │
│  2. Global SEO defaults  (site_settings.global_seo_defaults)│
│  3. Per-page overrides   (page_seo_overrides DB table)      │
│  4. Dynamic page logic   (slug, hreflang, DB content)       │
└─────────────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────┐
│  DATA INTEGRATIONS                                          │
│                                                             │
│  GSC → /api/admin/seo-command-center/search-performance     │
│  GA4 → same route (merged by pageKey)                       │
│  CrUX → /api/admin/seo-command-center/core-web-vitals       │
└─────────────────────────────────────────────────────────────┘
```

---

## 2. Configuration Layer

### 2.1 Canonical SEO Config

**File:** `src/features/seo/services/seoConfig.ts`  
**Re-exported from:** `src/lib/seoConfig.ts` (backward-compat shim)

| Field | Value |
|---|---|
| `siteName` | `Art Medical Center` (or `NEXT_PUBLIC_SITE_NAME`) |
| `siteUrl` | `https://artmedicalcenter.com` (or `NEXT_PUBLIC_SITE_URL`) |
| `defaultTitle` | `Art Medical Center ALIEN – Plastic Surgery & Aesthetic Medicine Szczecin` |
| `themeColor` | `#6f4d7c` |
| `locale` | `pl_PL` |
| `localeAlternates` | `['en_US', 'de_DE']` |
| `defaultImage` | `{siteUrl}/og-logo-card.png` |

### 2.2 Clinic Entity Data (used in JSON-LD)

```
Name:         ART MEDICAL CENTER ALIEN
Legal name:   Art Medical Center ALIEN
Address:      Mariana Langiewicza 28/U1, 70-263 Szczecin, PL
Geo:          53.42267° N, 14.54060° E
Phone:        +48 91 820 20 20 / +48 797 702 401
Email:        alien@artmedicalcenter.eu
Hours:        Mon–Fri 10:00–17:00
Founded:      2013
Price range:  $$
Payment:      Cash, Credit Card, Debit Card, Bank Transfer
Currencies:   PLN, EUR
```

### 2.3 ccTLD / Locale → Domain Mapping

| Locale | Env var | Fallback |
|---|---|---|
| `pl` | `NEXT_PUBLIC_SITE_URL_PL` | primary `.com` |
| `en` | `NEXT_PUBLIC_SITE_URL_EU` | primary `.com` |
| `de` | `NEXT_PUBLIC_SITE_URL_DE` or `NEXT_PUBLIC_DE_SITE_URL` | primary `.com` |

`x-default` always resolves to `NEXT_PUBLIC_SITE_URL` / `https://artmedicalcenter.com`.

### 2.4 Global SEO Config (DB-backed)

**File:** `src/lib/globalSeoConfig.ts` + `src/lib/globalSeoConfig.server.ts`  
**DB key:** `site_settings.global_seo_defaults`  
**Cache:** `unstable_cache` tagged `global-seo-config` (revalidated on admin save)

Fields persisted:

| Field | Purpose |
|---|---|
| `defaultOgImageUrl` | Fallback OG image for all pages |
| `defaultTwitterCard` | Default Twitter card type (`summary_large_image`) |
| `twitterSite` | Twitter handle (e.g. `@amcszczecin`) |
| `titleTemplate` | Global title template (e.g. `%s \| Art Medical Center`) |
| `defaultKeywords` | Fallback keywords string |
| `googleSiteVerification` | GSC HTML-tag token |
| `bingSiteVerification` | Bing Webmaster token |
| `yandexSiteVerification` | Yandex token |
| `organizationSchemaJsonLd` | Raw Organization/MedicalClinic JSON-LD injected in root layout |
| `defaultBreadcrumbsEnabled` | Toggle global BreadcrumbList injection |

---

## 3. Metadata & Canonical URLs

### 3.1 `generatePageMetadata()`

**File:** `src/lib/generatePageMetadata.ts`

Used in every `generateMetadata()` export of marketing pages. Produces a complete `Metadata` object including:

- Full `<title>` (`{title} | Art Medical Center`)
- `<meta name="description">`
- `<link rel="canonical">`
- `<link rel="alternate" hreflang="…">` for all 3 locales + `x-default`
- OpenGraph (`og:type`, `og:url`, `og:title`, `og:description`, `og:image`, `og:locale`)
- Twitter Card (`summary_large_image`)
- Geo meta tags: `geo.region=PL-32`, `geo.placename=Szczecin`, `ICBM` coordinates
- Optional medical meta: `medical-reviewer`, `last-reviewed`, `content-type`

### 3.2 Robots directives per page

```ts
// indexable pages
robots: { index: true, follow: true,
  googleBot: { index: true, follow: true,
    'max-image-preview': 'large',
    'max-snippet': -1,
    'max-video-preview': -1 } }

// noindex pages (noIndex: true in options)
robots: { index: false, follow: false }
```

### 3.3 Doctor & Procedure static definitions

Hardcoded in `seoConfig.ts` as typed arrays — `DOCTORS[]` (11 doctors) and `PROCEDURES[]` (23 procedures across 9 categories). Used as fallback data when the DB has no content, and as the seed for structured data schemas.

---

## 4. Per-Page SEO Overrides (CMS)

### 4.1 Database

**Table:** `page_seo_overrides`  
**Drizzle migration:** `drizzle/0024_page_seo_overrides.sql`

Each row is scoped by `(page_key, locale)`. Available `page_key` values:

```
home · zabiegi · aktualnosci · dla-pacjentow · zespol · galeria
kontakt · nasze-centrum · konsultacja · cennik · booking
medical-travel · international-plastic-surgery-poland
plastic-surgery-germany-patients · plastic-surgery-uk-patients
plastic-surgery-usa-patients · polityka-prywatnosci
regulamin · polityka-cookies
```

### 4.2 Override fields per row

| Field | Max length | Purpose |
|---|---|---|
| `titleTag` | 200 | `<title>` override |
| `metaDescription` | 400 | `<meta description>` override |
| `canonicalUrl` | 2,000 | explicit canonical |
| `h1Override` | 200 | page heading text |
| `focusKeywords` | 600 | comma-separated; prepended to keywords array |
| `metaRobots` | 80 | e.g. `noindex, nofollow` |
| `noindex` | bool | sets `robots: { index: false }` |
| `ogTitle` | 200 | OG title |
| `ogDescription` | 400 | OG description |
| `ogImageUrl` | 2,000 | OG image URL |
| `ogImageAlt` | 200 | OG image alt text |
| `twitterCard` | 40 | Twitter card type |
| `twitterTitle` | 200 | Twitter title |
| `twitterDescription` | 400 | Twitter description |
| `hreflangOverrides` | 4,000 | raw JSON `{ pl: url, en: url, de: url }` |
| `schemaMarkup` | 20,000 | raw JSON-LD override for page |
| `breadcrumbsEnabled` | bool | toggle BreadcrumbList for page |
| `seoScore` | 0–100 | auto-computed on save |

### 4.3 Score rubric (0–100)

| Signal | Points |
|---|---|
| Title present | 15 |
| Title ≤ 60 chars | +10 |
| Description present | 15 |
| Description ≤ 160 chars | +10 |
| OG title + OG description | 15 |
| OG image URL | 10 |
| Canonical URL | 10 |
| Focus keywords | 5 |
| Valid schema JSON | 10 |

### 4.4 Applying overrides in pages

```ts
// In any generateMetadata() of a pillar page:
const override = await loadPageSeoOverride('home', locale);
return generatePageMetadata(applyPageSeoOverride({
  title: 'Strona Główna',
  description: '…',
  canonical: '/',
  locale,
}, override));
```

**File:** `src/lib/pageSeoOverrides.ts` (`applyPageSeoOverride`)  
**Server loader:** `src/lib/pageSeoOverrides.server.ts` (`loadPageSeoOverride`)

---

## 5. Structured Data / JSON-LD

### 5.1 Component

**File:** `src/components/StructuredData.tsx`

```tsx
<StructuredData data={schema} />               // single schema
<StructuredData data={[s1, s2]} />             // multiple → separate <script> tags
<StructuredData data={[s1, s2]} combine />     // merged into @graph
```

Accepts optional `nonce` for CSP compliance and `scriptId` for deduplication.

### 5.2 Schema builders

**Files:**  
- `src/features/seo/services/medicalSchema.ts` (canonical)  
- `src/lib/medicalSchema.ts` (re-export shim)

| Builder | Schema type | Used on |
|---|---|---|
| `buildMedicalClinicSchema()` | `MedicalClinic` | Root layout (global) |
| `buildPhysicianSchema()` | `Physician` | Root layout + `/zespol` |
| `buildMedicalProcedureSchema()` | `MedicalProcedure` | `/zabiegi/[slug]` |
| `buildFAQSchema()` | `FAQPage` | `/dla-pacjentow` |
| `buildBreadcrumbSchema()` | `BreadcrumbList` | Dynamic pages |
| `buildArticleSchema()` | `Article` | `/aktualnosci/[slug]` |
| `buildWebSiteSchema()` | `WebSite` | Root layout |
| `buildOrganizationSchema()` | `Organization` | Root layout |
| `buildImageGallerySchema()` | `ImageGallery` | `/galeria` |
| `buildLocalBusinessSchema()` | `LocalBusiness` | Root layout |
| `buildLocationAwareProcedureSchema()` | `MedicalProcedure+geo` | Location landing pages |
| `buildServiceAreaSchema()` | `ServiceArea` | Location landing pages |
| `buildLocationFAQSchema()` | `FAQPage` | Location landing pages |
| `combineSchemas()` | merged `@graph` | Any page |

### 5.3 Organization-level JSON-LD (admin-editable)

Stored in `site_settings.global_seo_defaults.organizationSchemaJsonLd`. Injected into root layout only when it parses as valid JSON. Managed from SEO Command Center → Schema Defaults tab.

---

## 6. Sitemaps

### 6.1 Sitemap index

**Route:** `/sitemap.xml`  
Points to all child sitemaps listed in `robots.txt`.

### 6.2 Child sitemaps

| URL | Contents |
|---|---|
| `/sitemap.xml` | Sitemap index |
| `/sitemap-international.xml` | All locales, static pages |
| `/sitemap-pl.xml` | Polish locale |
| `/sitemap-en.xml` | English locale |
| `/sitemap-de.xml` | German locale |
| `/api/sitemap/procedures` | Procedure detail pages |
| `/api/sitemap/staff` | Staff/doctor profile pages |
| `/api/sitemap/news` | News article pages |
| `/api/sitemap/patients` | Patient content pages |
| `/api/sitemap/image` | Image sitemap (procedures, news, staff, patients) |
| `/api/sitemap/news-sitemap` | Google News sitemap (last 48h) |

**Shared logic:** `src/app/sitemap-shared.ts`

### 6.3 Content eligibility filters

| Type | Min words | Additional filters |
|---|---|---|
| Procedures | 80 | `is_active=1`, not archived, `canonical_url` points internally |
| News | 120 | `is_published=1` |
| Patients | 80 | `is_published=1` |
| Staff | 35 | `is_active=1`, `canonical_url` points internally |

### 6.4 Priority map

| Page | Priority | `changefreq` |
|---|---|---|
| Home | 1.0 | weekly |
| Procedures index | 0.95 | weekly |
| News index / Team / Patients / Gallery | 0.9 | weekly |
| Procedure detail | 0.8 | monthly |
| Staff detail | 0.8 | monthly |
| News article | 0.75 | monthly |
| Patient content | 0.7 | monthly |

### 6.5 Sitemap config (DB-backed)

**DB key:** `site_settings.sitemap_config`  
Admin can toggle enabled segments, change `lastmodStrategy` (`updatedAt` | `publishedAt` | `now`), and override per-page priorities.  
Managed from SEO Command Center → Technical SEO tab.

---

## 7. robots.txt

**Route:** `src/app/robots.ts` (Next.js dynamic handler)

**Priority:** Admin-authored DB config → hardcoded fallback.

### 7.1 Hardcoded fallback rules

```
User-agent: *
Allow: / + sitemaps
Disallow: /admin /admin/* /api/* /theme-editor /api-demo

User-agent: Googlebot
Allow: / + sitemaps
Disallow: /admin /admin/* /api/*

User-agent: Bingbot
Allow: / + sitemaps
Disallow: /admin /admin/* /api/*

User-agent: Twitterbot, facebookexternalhit, LinkedInBot
Allow: /
```

### 7.2 Admin override

Stored in `site_settings.robots_txt_config`. Fields: `rules[]` (up to 32), `sitemaps[]`, `host`, `customBody`. Revalidates `robots-txt` cache tag on save. Managed from SEO Command Center → Technical SEO tab.

---

## 8. hreflang & Multilingual

### 8.1 Auto-generated hreflang

`generatePageMetadata()` calls `buildHreflangLanguageUrls(path)` which produces:

```html
<link rel="alternate" hreflang="pl" href="https://artmedicalcenter.com/…" />
<link rel="alternate" hreflang="en" href="https://artmedicalcenter.com/en/…" />
<link rel="alternate" hreflang="de" href="https://artmedicalcenter.com/de/…" />
<link rel="alternate" hreflang="x-default" href="https://artmedicalcenter.com/…" />
```

### 8.2 Slug translations

For dynamic pages (`/zabiegi/[slug]`, `/aktualnosci/[slug]`, `/zespol/[slug]`, `/patients/[slug]`), translated slugs are fetched from `content_translations` (field `slug`, column `lang`) and substituted per locale in sitemaps and canonical URLs.

### 8.3 Per-page hreflang overrides

Admin can supply a raw JSON map via `page_seo_overrides.hreflangOverrides`:

```json
{ "pl": "https://…", "en": "https://…", "de": "https://…", "x-default": "https://…" }
```

### 8.4 Hreflang audit

**Route:** `GET /api/admin/seo-command-center/hreflang`  
Returns audit results for all pages, callable from SEO Command Center → Overview.

---

## 9. Search Console Integration (GSC)

### 9.1 Configuration check

```ts
isGscConfigured() // true when GOOGLE_SERVICE_ACCOUNT_KEY_JSON + GSC_SITE_URL are set
```

### 9.2 Auth flow

Service Account JWT (RS256) → POST `https://oauth2.googleapis.com/token` with scope `webmasters.readonly`. Token cached in-process for 50 min (tokens expire at 60 min).

**Important:** `GOOGLE_SERVICE_ACCOUNT_KEY_JSON` must be base64-encoded JSON containing `client_email` and `private_key` fields (service account key format). The current value is an ADC `authorized_user` token — **this will fail** because the GSC client expects `client_email`/`private_key`. A proper service account key is required once org policy allows it.

### 9.3 Data fetched

`POST /webmasters/v3/sites/{siteUrl}/searchAnalytics/query`  
- Date range: last 28 days
- Dimensions: `page`
- Row limit: 1,000
- Data state: `final`

### 9.4 Output schema (`GscSearchRow`)

```ts
{ pageKey: string, url: string, impressions: number,
  clicks: number, ctr: number, avgPosition: number }
```

URLs are mapped to internal `pageKey` values (e.g. `/cennik` → `cennik`). Locale prefixes (`/pl/`, `/en/`, `/de/`) are stripped before key lookup.

### 9.5 Cache

In-memory, 2-hour TTL. Key: `gsc:perf`.

---

## 10. GA4 Analytics Integration

### 10.1 Configuration check

```ts
isGa4Configured() // true when GOOGLE_SERVICE_ACCOUNT_KEY_JSON + GA4_PROPERTY_ID are set
```

**Property ID:** `526251587`

### 10.2 Auth flow

Same service account JWT as GSC, but scope `analytics.readonly`.

### 10.3 Data fetched

`POST https://analyticsdata.googleapis.com/v1beta/properties/{propertyId}:runReport`  
- Date range: `28daysAgo` → `today`
- Dimensions: `pagePath`
- Metrics: `sessions`, `bounceRate`
- Limit: 1,000 rows

### 10.4 Merged output

The `/search-performance` API route merges GSC and GA4 data by `pageKey`:

```ts
{
  pageKey: string, url: string,
  impressions: number, clicks: number, ctr: number, avgPosition: number,
  sessions: number | null,   // from GA4
  bounceRate: number | null  // from GA4
}
```

GA4-only pages (direct nav, no GSC data) are appended with `impressions=0`.

### 10.5 Cache

In-memory, 2-hour TTL. Key: `ga4:pages`.

---

## 11. Chrome UX Report (CrUX)

### 11.1 Configuration

```ts
isCruxConfigured() // true when CRUX_API_KEY is set
```

**API Key:** `AIzaSyBxVKw5OitdXC28KNHTl9NaT0O2MtfTnoA`  
**Endpoint:** `https://chromeuxreport.googleapis.com/v1/records:queryRecord`  
**GCP project:** `project-de2564ba-e975-4159-a0b`

### 11.2 Pages queried (PHONE form factor)

| pageKey | Path |
|---|---|
| home | `/` |
| zabiegi | `/zabiegi` |
| cennik | `/cennik` |
| kontakt | `/kontakt` |
| aktualnosci | `/aktualnosci` |
| zespol | `/zespol` |

Plus origin-level record (all form factors).

### 11.3 Metrics collected

| Metric | Good threshold | Poor threshold |
|---|---|---|
| LCP | ≤ 2,500ms | > 4,000ms |
| INP | ≤ 200ms | > 500ms |
| CLS | ≤ 0.1 | > 0.25 |
| FCP | ≤ 1,800ms | > 3,000ms |

Each metric returns `{ p75, rating, histogram[] }`.

### 11.4 Cache

In-memory, 4-hour TTL. Returns `dataAvailable: false` for pages with insufficient real-user data (HTTP 404 from CrUX API).

---

## 12. SEO Command Center (Admin Hub)

**Component:** `src/components/admin/seo-command-center/SeoCommandCenter.tsx`  
**Admin path:** `/admin` → SEO Command Center  
**Access control:** Read — any admin. Write — **superadmin only** (enforced server-side on every PUT/POST).  
**Locale switcher:** PL / EN / DE toggle in header — all editors respect the selected locale.  
**Export / Import:** Full config snapshot (globals + robots + sitemap + overview summary) exportable as JSON and re-importable.

---

### 12.1 Navigation panels (12 total)

| # | Panel ID | Label | Source file |
|---|---|---|---|
| 1 | `overview` | Overview | `OverviewPanel.tsx` |
| 2 | `basic-on-page` | Basic On-Page | `BasicOnPagePanel.tsx` |
| 3 | `technical` | Technical SEO | `TechnicalSeoPanel.tsx` |
| 4 | `mobile-ux` | Mobile & UX | `MobileUxPanel.tsx` |
| 5 | `content` | Content SEO | `ContentSeoPanel.tsx` |
| 6 | `indexing` | Indexing & Visibility | `IndexingPanel.tsx` |
| 7 | `off-page` | Off-Page | `OffPagePanel.tsx` |
| 8 | `advanced` | Advanced | `AdvancedPanel.tsx` |
| 9 | `sitemap` | Sitemap | `SitemapPanel.tsx` |
| 10 | `globals` | Globals | `GlobalsPanel.tsx` |
| 11 | `bulk` | Bulk Actions | `BulkActionsPanel.tsx` |
| 12 | `link-health` | Link Health | `LinkHealthPanel.tsx` |

URL hash routing: `#seo-command-center/{panel-id}` (replaceState, no reload).

---

### 12.2 Panel — Overview

**What it shows:**

| Card | Data source | Tone logic |
|---|---|---|
| Average SEO score | `overview.summary.averageScore` / 100 | ≥80 green, ≥60 amber, <60 red |
| Page coverage % | % of pillar pages with ≥1 locale override | ≥70% green, ≥40% amber, <40% red |
| Missing titles / descriptions | Entity-level rollup | 0 = green, any = amber |
| Duplicate titles | Count of shared title tags | 0 = green, any = amber |
| Globals configured | `globalSeoConfig` completeness check | yes/no |
| Sitemap URLs | `sitemap.total` | neutral |
| Broken internal links | `summary.brokenLinks` | 0 = green, any = red |
| Orphan pages | `summary.orphanPages` | 0 = green, any = amber |
| Hreflang issues | `summary.hreflangIssueCount` | 0 = green, any = red |

**Entity health table:** Breakdown per entity type (procedures, staff, news, patient_content, content_locations) showing total, missing title count, missing description count, missing schema count — with direct deep-link to the relevant manager.

**Duplicate titles list:** Shows colliding title strings with the list of pages sharing them.

**Search Console performance table** (inline, lazy-loaded via `adminApi.getSearchPerformance()`):
- Columns: Page · Impressions · Clicks · CTR · Avg position · Sessions (only when GA4 configured)
- Top 15 rows, sorted by impressions descending
- Color-coded avg position: ≤3 green bold, ≤10 amber, >10 red
- Shows "not configured" notice when `GOOGLE_SERVICE_ACCOUNT_KEY_JSON` or `GSC_SITE_URL` missing

**Hreflang audit findings:** Lists hreflang validator issues inline if any exist.

---

### 12.3 Panel — Basic On-Page

**Component:** `PageSeoEditor` (sections: `['basic']`)

Editable per `(pageKey, locale)`:

| Field | Limit | Validation hint |
|---|---|---|
| Title tag | 200 chars | 0/60 char counter; green ≤60, amber >60 |
| Meta description | 400 chars | 120–160 char sweet spot; green 120–160 |
| H1 override | 200 chars | blank = use page default |
| Canonical URL | 2,000 chars | URL input |

**SERP preview:** Live Google-style snippet (URL → title → description) below the form.

**AI generation button ("Generuj z AI"):**
- Calls `POST /api/ai/local-seo-assist` → `generatePageSeoWithAi()`
- Fills title, meta description, focus keywords (and schema/hreflang if current draft is empty)
- **Does not auto-save** — admin must click "Save override"

**Score pill:** Real-time 0–100 score using `buildPageSeoOverrideBreakdown()` (same rubric as DB score).

**Actions:** Save override · Remove (with confirmation dialog) · Reload

---

### 12.4 Panel — Technical SEO

**Component:** `TechnicalSeoPanel.tsx`

Manages the `robots.txt` configuration stored in `site_settings.robots_txt_config`.

**Rule editor fields (per user-agent rule):**
- User-agent selector (free text or preset: `*`, `Googlebot`, `Bingbot`)
- Allow paths list
- Disallow paths list
- Crawl delay (seconds)

**Global settings:**
- Sitemap URL list (up to 10)
- Host directive

**Live preview:** Renders the `robots.txt` output in real time as rules are edited.

**AI SEO Assistant** (`PageSeoAiAssistant.tsx`): Inline assistant at the bottom of the panel. Provides audit suggestions for the current robots.txt configuration.

**Informational notes in panel:**
- Canonical tags auto-generated by `generatePageMetadata()`
- HTTPS enforced by Cloudflare (no server-side redirect needed)
- `X-Robots-Tag` headers not set (meta robots only)

**API:** `GET/PUT /api/admin/seo-command-center/robots`

---

### 12.5 Panel — Mobile & UX

**Component:** `MobileUxPanel.tsx`

Displays **CrUX field data** from `GET /api/admin/seo-command-center/core-web-vitals`:

- **Origin average** — LCP, INP, CLS, FCP with p75 value + `good` / `needs_improvement` / `poor` badge
- **Per-template table** — 6 pages (home, zabiegi, cennik, kontakt, aktualnosci, zespol), PHONE form factor, 28-day rolling window
- Shows "No data" per cell when CrUX has insufficient real-user data (HTTP 404 from API)
- "Not configured" warning when `CRUX_API_KEY` is missing

**External check links:**
- Google PageSpeed Insights (`pagespeed.web.dev`)
- Mobile-Friendly Test (`search.google.com/test/mobile-friendly`)
- Search Console Core Web Vitals report

**Platform safeguards documented in panel:**
- Next.js App Router streaming SSR for TTFB
- `next/image` + Cloudflare Image Optimisation
- `font-display: swap` (no CLS from fonts)
- Interaction-heavy components lazy-loaded

---

### 12.6 Panel — Content SEO

**Component:** `ContentSeoPanel.tsx` + `PageSeoEditor` (sections: `['content']`)

**Stats row:** Missing entity titles · Missing entity descriptions · Duplicate title count

**Deep-links to entity managers:** Procedures · Staff · News · Patient content · Local SEO (locations) · Price list

**Page-level focus keywords editor:** Comma-separated keywords field for each `(pageKey, locale)`, prepended to the page's keywords array during metadata generation.

---

### 12.7 Panel — Indexing & Visibility

**Component:** `IndexingPanel.tsx` + `PageSeoEditor` (sections: `['indexing']`)

Editable per `(pageKey, locale)`:

| Field | Type | Notes |
|---|---|---|
| Meta robots | Select | `index, follow` / `index, nofollow` / `noindex, follow` / `noindex, nofollow` |
| Force noindex | Checkbox | Overrides to `robots: { index: false }` |
| Breadcrumbs enabled | Checkbox | Toggles BreadcrumbList JSON-LD + UI |
| Hreflang overrides | JSON textarea | `{"pl":"…","en":"…","x-default":"…"}` |

---

### 12.8 Panel — Off-Page

**Component:** `OffPagePanel.tsx` (informational, no edit actions)  
Contains guidance on backlinks, brand mentions, and social signals. No direct data source — links to external tools.

---

### 12.9 Panel — Advanced

**Component:** `AdvancedPanel.tsx`

**Section 1 — Global Organization / MedicalClinic JSON-LD:**
- Full-screen monospace textarea for raw JSON-LD
- Live JSON validation (green "Valid JSON" / red "Invalid JSON" indicator)
- Save blocked when JSON is invalid
- Injected on every page via root layout; blank = built-in `MedicalClinic` default
- **API:** `GET/PUT /api/admin/seo-command-center/schema-defaults`

**Section 2 — Per-page Open Graph, Twitter & schema:**  
`PageSeoEditor` (sections: `['social', 'schema']`):

| Field | Notes |
|---|---|
| OG title | |
| OG image URL | URL input |
| OG description | |
| OG image alt text | |
| Twitter card type | `summary` / `summary_large_image` / `app` / `player` |
| Twitter title | |
| Twitter description | |
| Page schema markup | Monospace JSON textarea (20,000 char max); validated on change; injected alongside defaults when valid |

**Social previews:** Facebook/OG card preview + Twitter/X card preview rendered live below the form.

---

### 12.10 Panel — Sitemap

**Component:** `SitemapPanel.tsx`

**Stats row:** Total URLs · Enabled segments count/total · Last-mod strategy

**Segment toggles:** Each sitemap segment has a checkbox + URL count. Disabling removes that segment from the generated XML entirely.

**Last-mod strategy** (3 options, pill selector):
- `updatedAt` — use DB `updated_at` timestamp
- `publishedAt` — use DB `published_at` timestamp
- `now` — always use today's date

**Quick link:** "Open live /sitemap.xml" external link.

**API:** `GET/PUT /api/admin/seo-command-center/sitemap`

---

### 12.11 Panel — Globals

**Component:** `GlobalsPanel.tsx`

**Site-wide defaults section:**

| Field | Input type | Notes |
|---|---|---|
| Title template | Text | e.g. `%s \| Art Medical Center` |
| Default Twitter card | Select | `summary` / `summary_large_image` |
| Default OG image URL | URL | Fallback for all pages |
| Twitter @handle | Text | e.g. `@amcszczecin` |
| Default keywords | Text | Fallback keywords string |
| Default breadcrumbs | Checkbox | Inject BreadcrumbList on every page |

**Webmaster verification section:**

| Field | Purpose |
|---|---|
| Google Search Console | HTML-tag token → `<meta name="google-site-verification">` |
| Bing Webmaster Tools | HTML-tag token → `<meta name="msvalidate.01">` |
| Yandex Webmaster | HTML-tag token → `<meta name="yandex-verification">` |

**API:** `GET/PUT /api/admin/seo-command-center/globals`  
**Persisted:** `site_settings.global_seo_defaults` (Drizzle ORM, cached with `unstable_cache`, tag `global-seo-config`)

---

### 12.12 Panel — Bulk Actions

**Component:** `BulkActionsPanel.tsx`

All bulk actions call `POST /api/admin/seo-command-center/bulk`.

**1. Find & Replace**
- Entity: `procedures` or `staff`
- Target field: `SEO titles` or `Meta descriptions`
- Find / Replace text fields
- Dry-run toggle (default: on — preview without writing)
- Returns affected row count

**2. Set noindex on drafts**
- Marks every unpublished procedure / staff / news row `noindex`
- Safe to re-run (idempotent)

**3. Revalidate SEO caches**
- Force-revalidates: `page-seo`, `global-seo`, `robots` Next.js cache tags
- Use after bulk rewrites or incidents

**4. Clear all overrides** ⚠️ Destructive
- Removes every row from `page_seo_overrides`
- Requires `window.confirm` — cannot be undone
- Hardcoded fallbacks in each `page.tsx` resume immediately

**Result display:** Last action result shown as raw JSON.

---

### 12.13 Panel — Link Health

**Component:** `LinkHealthPanel.tsx`

Two sub-views toggled in header: **Issues** and **Weekly Digest**.

#### Issues view

**Summary cards:** Broken links count · Orphan pages count · By-entity breakdown

**Filter pills:** All · Broken internal link · Orphan page

**Issue list** (up to 200, loaded via `adminApi.getLinkHealth()`):
- Issue type badge: `broken_internal_link` (red) · `soft_404` (amber) · `orphan_page` (purple)
- Source entity label, source title, broken href
- Expandable row: source path, first seen, last scan, HTTP status
- Per-issue "Resolve" button + "Resolve all" button

**Run scan** button → `adminApi.runLinkScan()` → returns `{ newIssues, resolvedIssues, durationMs }`

#### Weekly Digest view

**Current week snapshot:** Open issues · New this week · Resolved · Orphan pages  
**Digest history:** Past digest records as cards showing broken links, orphan pages, new issues, top affected entities  
**Generate digest** button → `adminApi.triggerWeeklyDigest()`  
**API:** `GET /api/admin/seo-command-center/weekly-digest`

---

### 12.14 Complete API route map

| Route | Method(s) | Panel(s) | Auth |
|---|---|---|---|
| `/api/admin/seo-command-center/overview` | GET | Overview | admin |
| `/api/admin/seo-command-center/pages` | GET | Overview, Content, Basic | admin |
| `/api/admin/seo-command-center/pages/[key]` | GET, PUT, DELETE | All editors | superadmin (write) |
| `/api/admin/seo-command-center/globals` | GET, PUT | Globals | superadmin (write) |
| `/api/admin/seo-command-center/schema-defaults` | GET, PUT | Advanced | superadmin (write) |
| `/api/admin/seo-command-center/robots` | GET, PUT | Technical SEO | superadmin (write) |
| `/api/admin/seo-command-center/sitemap` | GET, PUT | Sitemap | superadmin (write) |
| `/api/admin/seo-command-center/hreflang` | GET | Overview | admin |
| `/api/admin/seo-command-center/search-performance` | GET | Overview | admin |
| `/api/admin/seo-command-center/core-web-vitals` | GET | Mobile & UX | admin |
| `/api/admin/seo-command-center/link-health` | GET, POST (scan/resolve) | Link Health | admin / superadmin |
| `/api/admin/seo-command-center/weekly-digest` | GET, POST | Link Health | admin |
| `/api/admin/seo-command-center/bulk` | POST | Bulk Actions | superadmin |
| `/api/admin/page-seo/cennik` | GET, PUT | (cennik-specific) | superadmin (write) |
| `/api/ai/local-seo-assist` | POST | Basic On-Page (AI) | superadmin |
| `/api/dashboard/seo-qa` | GET | Dashboard QA widget | admin |

---

## 13. Environment Variables

### Required (set on Cloudflare production)

| Variable | Value / Source | Used by |
|---|---|---|
| `CRUX_API_KEY` | `AIzaSyBxVKw5OitdXC28KNHTl9NaT0O2MtfTnoA` | CrUX client |
| `GA4_PROPERTY_ID` | `526251587` | GA4 client |
| `GSC_SITE_URL` | `artmedicalcenter.com` | GSC client |
| `GOOGLE_SERVICE_ACCOUNT_KEY_JSON` | base64 ADC creds (see note below) | GSC + GA4 auth |
| `NEXT_PUBLIC_SITE_URL` | `https://artmedicalcenter.com` | Canonical URLs |
| `NEXT_PUBLIC_GOOGLE_SITE_VERIFICATION` | GSC HTML token | Root layout meta |

### Optional (ccTLD multi-domain)

| Variable | Purpose |
|---|---|
| `NEXT_PUBLIC_SITE_URL_PL` | Polish-locale canonical base |
| `NEXT_PUBLIC_SITE_URL_DE` | German-locale canonical base |
| `NEXT_PUBLIC_SITE_URL_EU` | English-locale canonical base |

### ⚠️ Known issue — service account key

`GOOGLE_SERVICE_ACCOUNT_KEY_JSON` is currently populated with an **ADC `authorized_user` credential** (personal OAuth refresh token) because org policy `constraints/iam.disableServiceAccountKeyCreation` blocks service account JSON key creation on project `project-de2564ba-e975-4159-a0b`.

The GSC/GA4 client (`src/server/integrations/google-search-console/client.ts`) calls `loadKey()` which expects the JSON to contain `client_email` and `private_key`. The ADC credential lacks these fields, so **GSC and GA4 integration will return `null`** until a proper service account key is provided.

**Fix options:**
1. Ask org admin to exempt project from `iam.disableServiceAccountKeyCreation`
2. Use Workload Identity Federation (no key file needed)

---

## 14. Known Limitations & Next Steps

| Item | Status | Action |
|---|---|---|
| Service account key blocked by org policy | ❌ Blocking GSC/GA4 | Get org exemption or use WIF |
| GSC property type | Pending | Confirm `sc-domain:artmedicalcenter.com` vs URL-prefix in GSC UI |
| `GOOGLE_SERVICE_ACCOUNT_KEY_JSON` format mismatch | ❌ | Replace with service account key once unblocked |
| Dynamic procedure/news pages `generateMetadata` | ✅ | Uses DB slug + `applyPageSeoOverride` |
| Image sitemap | ✅ | Covers procedures, news, staff, patient_content |
| News sitemap (Google News) | ✅ | Last 48h published articles |
| CrUX PHONE-only | Partial | Desktop form factor not yet queried |
| Local SEO landing pages | ✅ | `medical-travel`, `*-patients` keys in override table |
| Bing/Yandex verification tokens | Pending | Set via SEO Command Center → Globals |
| Schema.org global JSON-LD | Editable | SEO Command Center → Schema Defaults |
