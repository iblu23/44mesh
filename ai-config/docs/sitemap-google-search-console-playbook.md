# XML Sitemap to Google Search Console: End-to-End Playbook (PL origin + EN/DE)

## 1. Why the sitemap matters

A sitemap is not a ranking boost by itself. It is a controlled discovery map that tells Google which URLs are eligible to be crawled and indexed.

For a multilingual medical platform, the sitemap is critical because it:

- Reduces discovery delay for new or updated pages
- Signals canonical and alternate language relationships (pl, en, de)
- Protects crawl budget by excluding low-value URL patterns
- Helps Search Console validate indexing health at scale

If your sitemap includes weak pages, Google spends crawl budget on noise instead of high-value treatment and trust pages.

## 2. Index-worthy URL policy (mandatory criteria)

Only include URLs that satisfy all rules below.

### Include URL if all are true

- Returns HTTP 200
- Is canonical (self-canonical or canonical target)
- Is indexable (no noindex, not blocked by robots)
- Has unique, substantial content (not thin template pages)
- Is published/active in CMS state
- Is intended for organic acquisition

### Exclude URL if any are true

- Duplicate variant of another canonical page
- Thin page (insufficient unique text)
- Non-canonical URL pointing elsewhere
- Draft/unpublished/archived/deleted content
- Filter/facet/session/search parameter pages
- Utility/admin/auth/API endpoints

## 3. Multilingual strategy for this project

Primary origin is Poland with language support for English and German.

- Primary origin: PL
- Locales: pl, en, de
- x-default points to EN public route
- Locale-aware canonical and hreflang must align between page metadata and sitemap entries

In this repository, sitemap generation is split into:

**Sitemap index & locale sitemaps:**
- Master index: `src/app/sitemap.xml/route.ts` — uses `loadSitemapConfig()` with `enabledSegments` to control which child sitemaps appear
- Locale files: `src/app/sitemap-pl.xml/route.ts`, `src/app/sitemap-en.xml/route.ts`, `src/app/sitemap-de.xml/route.ts`
- International sitemap: `src/app/sitemap-international.xml/route.ts` — country market pages via `getCompleteInternationalSitemapEntries()`
- Shared generator: `src/app/sitemap-shared.ts` (940 lines — locale, procedures, staff, image, news, video builders)
- Custom override resolution: `src/lib/sitemapServe.ts` — `resolveSitemapBody()` prefers admin-authored custom XML from DB, validates with `validateSitemapXml()`, falls back to generated XML
- Sitemap config: `src/lib/globalSeoConfig.server.ts` — `loadSitemapConfig()` / `saveSitemapConfig()` with `enabledSegments` control

**Dedicated entity sitemaps:**
- Procedures: `src/app/procedures-sitemap.xml/route.ts` — uses `buildProceduresSitemapXml()` with seo_score-based priority
- Staff: `src/app/staff-sitemap.xml/route.ts` — uses `buildStaffSitemapXml()` with seo_score-based priority
- Local SEO: `src/app/local-seo-sitemap.xml/route.ts` — sitemap index referencing virtual shards (`/local-seo-sitemap/{n}.xml`)
- Image: `src/app/image-sitemap.xml/route.ts` — `buildImageSitemapXml()` for procedures, news, staff, patient_content images
- News (Google News format): `src/app/news-sitemap.xml/route.ts` — `buildNewsSitemapXml()` with 48-hour window, `news:` namespace
- Video: `src/app/video-sitemap.xml/route.ts` — `buildVideoSitemapXml()` for procedure media assets and location testimonials

**API sitemap routes:**
- API sitemap index: `src/app/api/sitemap/index/route.ts` — lists all sitemap URLs unconditionally
- Procedures API: `src/app/api/sitemap/procedures/route.ts`
- Staff API: `src/app/api/sitemap/staff/route.ts`
- News API: `src/app/api/sitemap/news/route.ts` — PL-only, 120-word threshold
- Patients API: `src/app/api/sitemap/patients/route.ts` — PL-only, 80-word threshold

**Policy & validation:**
- Procedure eligibility: `src/lib/sitemapProcedurePolicy.ts` — `isProcedureDetailEligibleForSitemap()`, `isProcedureLocationPathEligibleForSitemap()`, `resolveMaxLocationUrlsPerProcedure()`
- XML validation: `src/lib/sitemapValidator.ts`
- Format detection: `src/lib/sitemapFormat.ts`
- Robots: `src/app/robots.ts` — admin override via `loadRobotsTxtConfig()` from `site_settings` table

**Sitemap intelligence:**
- Intelligence service: `src/server/services/sitemapIntelligenceService.ts` — enterprise crawl intelligence with shards, health metrics, diffs
- Types: `src/lib/sitemapIntelligence.ts`

## 4. What was implemented for crawl-budget hygiene

The sitemap logic enforces index-worthiness at generation time across multiple layers.

### 4.1 Locale sitemap filtering (src/app/sitemap-shared.ts → buildLocaleSitemapXml)

- Excludes archived procedures (`COALESCE(p.is_archived, 0) = 0`)
- Excludes non-canonical procedure URLs via `isProcedureDetailEligibleForSitemap()` — procedures are included regardless of body word count (only canonical + active checks)
- Excludes non-canonical staff URLs via `isCanonicalForInternalPath()`
- Excludes thin pages by minimum word-count thresholds:
    - News: 120 words (`MIN_NEWS_WORDS`)
    - Patient content: 80 words (`MIN_PATIENT_WORDS`)
    - Staff profiles: 35 words (`MIN_STAFF_WORDS`)
    - Procedures: no word count threshold (active + canonical only, per `sitemapProcedurePolicy.ts`)
- Removes duplicate slugs after translation mapping via `dedupeBySlug()`
- Translates slugs for non-PL locales via `content_translations` table (`applySlugTranslations()`)
- Uses `Promise.allSettled()` for resilient loading — individual entity failures don't break the whole sitemap
- Static pages included with `NEXT_PUBLIC_DEPLOYMENT_DATE` as lastmod (defaults to today)
- Static pages: home (/), /news, /procedures, /patients, /team, /konsultacja, /nasze-centrum, /kontakt, /cennik, /galeria, plus 4 international satellite pages
- Cache headers: `public, max-age=3600, s-maxage=3600` (1 hour); errors return `no-store`

### 4.2 Procedure-location sitemap controls (src/app/sitemap-shared.ts → loadContentLocations)

- Excludes archived procedures (`COALESCE(p.is_archived, 0) = 0`)
- Excludes deleted/unpublished location variants (`COALESCE(cl.is_deleted, 0) = 0`, `COALESCE(cl.is_published, 1) = 1`)
- Excludes URLs with robots noindex directives (`LOWER(cl.robots_directives) NOT LIKE '%noindex%'`)
- Excludes non-canonical location variants via `isProcedureLocationPathEligibleForSitemap()`
- No word count threshold for location variants (filtering is canonical + noindex + published only)
- Deduplicates intersection URLs via `seenPaths` Set
- Caps location URLs per procedure to preserve crawl budget
    - Env var: `SITEMAP_MAX_LOCATION_URLS_PER_PROCEDURE`
    - Default: 0 (unlimited — include all published procedure×location URLs)
    - Set to a positive integer to enable per-procedure capping
- Translates procedure slugs for non-PL locales via `content_translations` table

### 4.3 Custom sitemap override system (src/lib/sitemapServe.ts)

- Admin-authored custom XML overrides stored in `site_settings` table via `loadCustomSitemapXml()`
- `resolveSitemapBody()` prefers valid custom XML over generated XML
- Validates custom XML with `validateSitemapXml()` and `looksLikeFlattenedSitemapText()`
- Rejects flattened plain-text overrides (common admin mistake)
- Falls back to generated XML if custom override is invalid or missing
- Logs rejection with `log.warn()` when custom override is invalid
- Applied to all locale sitemaps (pl, en, de)

### 4.4 Sitemap config management (src/lib/globalSeoConfig.server.ts)

- `loadSitemapConfig()` reads `sitemap_config` from `site_settings` table
- `enabledSegments` array controls which child sitemaps appear in the master index
- Segments: `international`, `en`, `pl`, `de`, `root`, `procedures`, `staff`, `news`, `patients`, `image-sitemap`, `news-sitemap`, `video-sitemap`
- `saveSitemapConfig()` writes config and invalidates cache via `revalidateTag()`
- Cached via `unstable_cache` with `GLOBAL_SEO_CACHE_TAG` and `sitemap-config` tags
- Admin can toggle individual sitemap segments on/off without code changes

### 4.5 Dedicated entity sitemaps

**Procedures sitemap** (`/procedures-sitemap.xml` → `buildProceduresSitemapXml()`):
- PL-only, includes procedure detail pages + procedure×location intersections
- Priority based on `seo_score`: >70 → 0.8, otherwise 0.7
- Includes `/procedures` index page with priority 0.95
- Same canonical, noindex, archived, cap controls as locale sitemaps

**Staff sitemap** (`/staff-sitemap.xml` → `buildStaffSitemapXml()`):
- PL-only, 35-word minimum bio threshold
- Priority based on `seo_score`: >70 → 0.8, otherwise 0.7
- Includes `/team` index page with priority 0.95

**Image sitemap** (`/image-sitemap.xml` → `buildImageSitemapXml()`):
- Covers procedures, news, staff, patient_content images
- Uses `image:` namespace with `image:loc`, `image:title`, `image:caption`, `image:geo_location`
- Geo location: "Szczecin, Zachodniopomorskie, Poland"
- Only includes entities with non-empty `image_url`

**News sitemap** (`/news-sitemap.xml` → `buildNewsSitemapXml()`):
- Google News format with `news:` namespace
- Only includes news published within last 48 hours
- Covers all locales (pl, en, de) with per-locale publication language tag
- Publication name: "Art Medical Center"

**Video sitemap** (`/video-sitemap.xml` → `buildVideoSitemapXml()`):
- Uses `video:` namespace
- Sources: `procedure_media_assets` (media_type='video', status='active') and `location_testimonials` (is_published=1, video_url not null)
- Includes `video:content_loc`, `video:title`, `video:description`, `video:thumbnail_loc`, `video:duration`, `video:publication_date`
- Marks all videos as family_friendly=yes, requires_subscription=no

### 4.6 International sitemap (src/app/sitemap-international.xml/route.ts)

- Uses `getCompleteInternationalSitemapEntries()` from `src/lib/countryMarketSitemap.ts`
- EN site URL as base
- Covers international satellite pages (plastic-surgery-poland, germany-patients, uk-patients, usa-patients)
- Static lastmod via `NEXT_PUBLIC_DEPLOYMENT_DATE`

### 4.7 Local SEO virtual shards (src/app/local-seo-sitemap.xml/route.ts)

- Sitemap index referencing virtual shards: `/local-seo-sitemap/{n}.xml`
- Shard count from `getVirtualLocalSeoShardInfo()` in `src/server/services/localSeoVirtualCatalog.ts`
- Each shard is a separate XML file with location-based URLs

### 4.8 Sitemap Intelligence Service (src/server/services/sitemapIntelligenceService.ts)

Enterprise-grade sitemap management with health metrics (Systems 9, 14):
- Shard management: `sitemap_shards` table with type, locale, status, URL count, size
- URL entries: `sitemap_url_entries` table with per-URL quality_score, health_status, procedure_slug, location_slug
- Health metrics: `sitemap_health_metrics` table with score, by_health breakdown (ok/warning/critical)
- Diff tracking: `sitemap_diffs` table for comparing sitemap versions
- Config: MAX_URLS_PER_SHARD=45000, MAX_SHARD_SIZE_BYTES=45MB, STALE_THRESHOLD_DAYS=90
- Functions: `getShards()`, `getShardDetail()`, `getUrlEntry()`, `searchUrls()`
- Anomaly detection and stale URL identification
- Regeneration job tracking

### 4.9 robots.txt admin override (src/app/robots.ts)

- Admin-authored rules stored in `site_settings` table via `loadRobotsTxtConfig()`
- Admin config takes priority when valid (rules + sitemaps)
- Hardcoded fallback with user-agent-specific rules:
    - `*`: allow all public + sitemap endpoints, disallow `/admin`, `/api/*`, `/theme-editor`, `/api-demo`
    - `Googlebot`, `Bingbot`: allow all public + sitemaps, disallow `/admin`, `/api/*`
    - Social crawlers (Twitterbot, facebookexternalhit, LinkedInBot): allow `/`
- Sitemap references in robots.txt include all 11 sitemap endpoints
- Admin can override host directive

## 5. Pre-submission audit workflow

Run this workflow before submitting or resubmitting sitemap files.

### Step 1: Validate technical quality

- Confirm pages are indexable (no noindex)
- Confirm canonical target equals indexed URL intent
- Confirm each URL returns 200
- Confirm hreflang cluster completeness for pl, en, de, x-default

### Step 2: Validate sitemap files

Check each sitemap endpoint in browser or curl:

**Master index & locale sitemaps:**
- /sitemap.xml
- /sitemap-pl.xml
- /sitemap-en.xml
- /sitemap-de.xml
- /sitemap-international.xml

**Dedicated entity sitemaps:**
- /procedures-sitemap.xml
- /staff-sitemap.xml
- /local-seo-sitemap.xml
- /image-sitemap.xml
- /news-sitemap.xml
- /video-sitemap.xml

**API sitemap routes:**
- /api/sitemap/index
- /api/sitemap/procedures
- /api/sitemap/staff
- /api/sitemap/news
- /api/sitemap/patients

**Robots:**
- /robots.txt

### Step 3: Remove duplicate and weak pages before inclusion

Use operational checks:

- Duplicate clusters from duplicate_content_groups
- Canonical correctness from indexation_status
- Low-value intersections from content_locations

Suggested SQL checks:

1. Duplicate clusters not resolved:
   SELECT id, canonical_url, similarity_score, resolution
   FROM duplicate_content_groups
   WHERE resolved_at IS NULL
   ORDER BY similarity_score DESC;

2. Potential non-canonical indexation issues:
   SELECT url, canonical_url, is_canonical_correct, http_status
   FROM indexation_status
   WHERE is_canonical_correct = 0 OR (http_status IS NOT NULL AND http_status <> 200)
   ORDER BY updated_at DESC
   LIMIT 200;

3. Thin location variants:
   SELECT entity_type, entity_id, location_id,
   LENGTH(TRIM(COALESCE(description_variant, '') || ' ' || COALESCE(content_variant, '') || ' ' || COALESCE(ai_generated_content, ''))) AS text_len
   FROM content_locations
   WHERE entity_type = 'procedure'
   AND COALESCE(is_deleted, 0) = 0
   AND COALESCE(is_published, 1) = 1
   ORDER BY text_len ASC
   LIMIT 200;

## 6. Google Search Console submission (production)

### Step 1: Choose property type correctly

For PL-origin with EN/DE supported, use both where possible:

- Domain Property (recommended): captures all protocols/subdomains
- URL-prefix properties (operational):
    - https://your-pl-origin-domain
    - https://your-en-origin-domain (if separate origin)
    - https://your-de-origin-domain (if separate origin)

### Step 2: Submit only the master sitemap index

In each relevant property:

1. Open Search Console
2. Navigate to Sitemaps
3. Enter sitemap URL: https://<origin>/sitemap.xml
4. Click Submit

The sitemap index references locale and entity sitemaps. Do not manually submit every child sitemap unless troubleshooting.

### Step 3: Verify discovery and processing

After submission, confirm:

- Status: Success
- Discovered URLs trend increases
- No parsing or fetch errors
- Last read timestamp updates

### Step 4: Trigger faster recrawl for critical URLs

For high-priority updated pages:

1. Use URL Inspection
2. Enter canonical URL
3. Click Request Indexing

Use this for priority treatment pages, physician profiles, and key trust pages only.

## 7. Post-submission monitoring cadence

### Daily (light)

- Check sitemap fetch status and processing errors
- Check indexing spikes/drops for critical sections

### Weekly (operational)

- Review excluded URLs by reason
- Review canonical mismatch reports
- Review duplicate content clusters
- Recalculate crawl-budget allocation for intersections

### Monthly (governance)

- Tune thin-content thresholds if quality drift appears
- Tune SITEMAP_MAX_LOCATION_URLS_PER_PROCEDURE based on crawl stats and index quality
- Revalidate hreflang clusters across pl/en/de/x-default

## 8. Troubleshooting matrix

### Sitemap submitted but URLs not indexed

Check:

- URL is canonical target
- URL is not thin or duplicate
- URL is not blocked/noindex
- Internal linking to URL exists
- Page quality and trust signals are sufficient

### Wrong language URL indexed

Check:

- hreflang cluster for pl/en/de/x-default
- canonical is self-referential per locale version
- sitemap hreflang entries match page head alternates

### Too many low-value URLs discovered

Check:

- Intersection cap (SITEMAP_MAX_LOCATION_URLS_PER_PROCEDURE)
- thin-content threshold effectiveness
- duplicate slug generation from translation layer

## 9. End-to-end execution checklist

- [ ] Ensure production env is correct for locale origins (PL primary, EN/DE supported)
- [ ] Validate sitemap index and all child sitemap endpoints
- [ ] Confirm only index-worthy URLs are emitted
- [ ] Submit /sitemap.xml in GSC properties
- [ ] Validate processing status and discovered URL trend
- [ ] Request indexing only for top-priority pages
- [ ] Monitor weekly and tune thresholds/caps

## 10. Operational references

**Sitemap routes:**
- Master index: `src/app/sitemap.xml/route.ts`
- Locale sitemaps: `src/app/sitemap-pl.xml/route.ts`, `src/app/sitemap-en.xml/route.ts`, `src/app/sitemap-de.xml/route.ts`
- International: `src/app/sitemap-international.xml/route.ts`
- Procedures: `src/app/procedures-sitemap.xml/route.ts`
- Staff: `src/app/staff-sitemap.xml/route.ts`
- Local SEO: `src/app/local-seo-sitemap.xml/route.ts`
- Image: `src/app/image-sitemap.xml/route.ts`
- News (Google News): `src/app/news-sitemap.xml/route.ts`
- Video: `src/app/video-sitemap.xml/route.ts`

**API routes:**
- API index: `src/app/api/sitemap/index/route.ts`
- Procedures API: `src/app/api/sitemap/procedures/route.ts`
- Staff API: `src/app/api/sitemap/staff/route.ts`
- News API: `src/app/api/sitemap/news/route.ts`
- Patients API: `src/app/api/sitemap/patients/route.ts`

**Core libraries:**
- Shared generator (940 lines): `src/app/sitemap-shared.ts`
- Custom override resolution: `src/lib/sitemapServe.ts`
- Sitemap config: `src/lib/globalSeoConfig.server.ts`
- Procedure eligibility policy: `src/lib/sitemapProcedurePolicy.ts`
- XML validation: `src/lib/sitemapValidator.ts`
- Format detection: `src/lib/sitemapFormat.ts`
- Sitemap intelligence types: `src/lib/sitemapIntelligence.ts`
- Country market sitemap: `src/lib/countryMarketSitemap.ts`

**Services:**
- Sitemap intelligence: `src/server/services/sitemapIntelligenceService.ts`
- Local SEO virtual catalog: `src/server/services/localSeoVirtualCatalog.ts`
- SEO config (site URLs): `src/domains/seo/services/seoConfig.ts`

**Other:**
- Robots directives: `src/app/robots.ts`
- Canonical/hreflang URL builders: `src/lib/localePublicPaths.ts`
- SEO Command Center sitemap admin: `src/app/api/admin/seo-command-center/sitemap/route.ts`
- SEO Command Center sitemap preview: `src/app/api/admin/seo-command-center/sitemap/preview/route.ts`
- SEO Command Center sitemap dry-run: `src/app/api/admin/seo-command-center/sitemap/dry-run/route.ts`
- SEO Command Center sitemap validate: `src/app/api/admin/seo-command-center/sitemap/validate/route.ts`
