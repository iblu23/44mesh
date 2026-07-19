# API Map

**Updated:** 2026-07-04 | **Total routes:** 367 (App Router `route.ts`/`route.tsx`)

## Pattern

- All Next APIs live in `src/app/api/**/route.ts` (367 endpoints total).
- Domain-heavy handlers commonly delegate to `src/server/controllers/*`.
- Most handlers expose `{ success, data?, error? }` envelopes.
- Route handlers support standard HTTP methods: GET, POST, PUT, DELETE, PATCH.
- No Express server routes — all API surface is Next.js App Router.

## Route Handler Conventions

### Standard Route Structure

```typescript
// src/app/api/resource/route.ts
import { NextRequest, NextResponse } from 'next/server';
import { withErrorHandling } from '@/lib/withErrorHandling';

export const GET = withErrorHandling(async (request: NextRequest) => {
    const data = await fetchResource();
    return NextResponse.json({ success: true, data });
});

export const POST = withErrorHandling(async (request: NextRequest) => {
    const body = await request.json();
    const data = await createResource(body);
    return NextResponse.json({ success: true, data }, { status: 201 });
});
```

### Dynamic Route Segments

```typescript
// src/app/api/resource/[id]/route.ts
export const GET = withErrorHandling(
    async (request: NextRequest, { params }: { params: Promise<{ id: string }> }) => {
        const { id } = await params;
        const data = await fetchResourceById(id);
        return NextResponse.json({ success: true, data });
    }
);

export const PUT = withErrorHandling(
    async (request: NextRequest, { params }: { params: Promise<{ id: string }> }) => {
        const { id } = await params;
        const body = await request.json();
        const data = await updateResource(id, body);
        return NextResponse.json({ success: true, data });
    }
);

export const DELETE = withErrorHandling(
    async (request: NextRequest, { params }: { params: Promise<{ id: string }> }) => {
        const { id } = await params;
        await deleteResource(id);
        return NextResponse.json({ success: true });
    }
);
```

## Main Domains

### Root (`/`)

- `route.ts` - Root API probe/metadata endpoint.
    - Returns: `{ success: true, timestamp, environment, version }`

### Auth (`auth/*`)

- `auth/login` - User login.
- `auth/logout` - User logout.
- `auth/register` - User registration.
- `auth/me` - Current user info.
- `auth/password` - Password management.
- `auth/refresh` - Token refresh.
- `auth/audit-logs` - Auth audit log access (admin-only).
- `auth/email-verification/resend` - Resend email verification.
- `auth/email-verification/verify` - Verify email token.

#### 2FA / TOTP (`auth/2fa/*`)

- `auth/2fa/setup` - Initialize TOTP setup.
- `auth/2fa/verify` - Verify TOTP code.
- `auth/2fa/disable` - Disable 2FA.
- `auth/2fa/status` - Check 2FA enrollment status.
- `auth/2fa/recovery-codes` - Generate/view recovery codes.

#### WebAuthn (`auth/webauthn/*`)

- `auth/webauthn/register/options` - Get WebAuthn registration options.
- `auth/webauthn/register/verify` - Verify WebAuthn registration.
- `auth/webauthn/authenticate/options` - Get WebAuthn authentication options.
- `auth/webauthn/authenticate/verify` - Verify WebAuthn authentication.
- `auth/webauthn/credentials` - List WebAuthn credentials.
- `auth/webauthn/credentials/revoke` - Revoke a WebAuthn credential.

#### User Management (`auth/users/*`)

- `auth/users` - List users (admin-only).
- `auth/users/[id]` - Single user operations.
- `auth/users/[id]/email` - Update user email.
- `auth/users/[id]/password` - Reset user password.
- `auth/users/[id]/role` - Update user role.
- `auth/users/[id]/sessions` - Manage user sessions.

### Bookings (`bookings/*`)

- `bookings/` - CRUD operations.
- `bookings/[id]` - Single booking operations.
- `bookings/[id]/status` - Booking status updates.
- `bookings/available-slots` - Available time slots.
- `bookings/consultation` - Consultation bookings.
- `bookings/bulk-delete` - Bulk delete operations.

### Staff (`staff/*`)

- `staff/` - CRUD operations.
- `staff/[id]` - Single staff operations.
- `staff/[id]/calendar` - Calendar data.
- `staff/[id]/calendar-availability` - Calendar availability.
- `staff/[id]/available-slots` - Available time slots.
- `staff/[id]/available-dates` - Available dates.
- `staff/[id]/consultation-status` - Consultation status.
- `staff/[id]/blocked-times` - Blocked time management.
- `staff/[id]/blocked-times/[blockedTimeId]` - Single blocked time operations.
- `staff/[id]/certifications/photos` - Manage certification photos.
- `staff/[id]/certifications/photos/[photoId]` - Single certification photo operations.
- `staff/available` - Available staff list.
- `staff/available-at` - Staff availability at specific time.
- `staff/reorder` - Staff ordering.

### Procedures (`procedures/*`)

- `procedures/` - CRUD operations.
- `procedures/[slugOrId]` - Single procedure operations.
- `procedures/[slugOrId]/assign-staff` - Staff assignment.
- `procedures/[slugOrId]/price-history` - Price history.
- `procedures/[slugOrId]/pricing` - Procedure pricing management.
- `procedures/[slugOrId]/toggle-featured` - Toggle featured status.
- `procedures/[slugOrId]/internal-linking/export` - Export internal linking data.
- `procedures/[slugOrId]/media` - Procedure media management.
- `procedures/[slugOrId]/media/[mediaId]` - Single media operations.
- `procedures/[slugOrId]/media/uploads/initiate` - Initiate multipart upload.
- `procedures/[slugOrId]/media/uploads/[uploadId]/abort` - Abort multipart upload.
- `procedures/[slugOrId]/media/uploads/[uploadId]/chunk/[chunkIndex]` - Upload chunk.
- `procedures/[slugOrId]/media/uploads/[uploadId]/complete` - Complete multipart upload.
- `procedures/[slugOrId]/steps` - Procedure steps management.
- `procedures/[slugOrId]/steps/[stepId]` - Single step operations.
- `procedures/[slugOrId]/steps/bulk` - Bulk step operations.
- `procedures/[slugOrId]/steps/reorder` - Step ordering.
- `procedures/[slugOrId]/treatment/versions` - Treatment versioning.
- `procedures/[slugOrId]/treatment/versions/[versionId]/revert` - Revert treatment version.
- `procedures/doctors` - Active doctor list for doctor-specific pricing.
- `procedures/doctor-prices` - List and create doctor-specific price overrides.
- `procedures/doctor-prices/[id]` - Update and delete doctor-specific price overrides.
- `procedures/categories` - Procedure categories.
- `procedures/categories/[category]` - Single category operations.
- `procedures/featured` - Featured procedures.
- `procedures/bulk` - Bulk operations.
- `procedures/bulk-price-update` - Bulk price updates.
- `procedures/reorder` - Procedure ordering.
- `procedures/check-slug` - Validate slug availability.
- `procedures/export` - Export procedures.
- `procedures/import` - Import procedures.
- `procedures/price-list` - Price list.
    - Reads from `price_catalog_entries` and `price_catalog_doctor_overrides`, with procedure associations controlling doctor-specific filtering and legacy pricing mirrored for compatibility.
    - Supports standalone `is_price_list_only` entries that remain hidden from the procedures manager while staying visible in the admin/public price list.
- `procedures/price-list/search` - Search within price list.
- `procedures/price-list/updates` - SSE endpoint for real-time price list updates.
    - Emits `connected` event with revision number.
    - Emits `price-list-updated` event on price changes.

### Price Management (`price-management/*`)

- `price-management` - Admin price catalog management.
    - `GET` list entries, stats, and categories via `action` query params.
    - `POST` create standalone price-list-only entries backed by hidden procedures.
- `price-management/[id]` - `PATCH` update price, display text, and detailed pricing config.
- `price-management/audit` - Price catalog audit trail.
- `price-management/bulk-update` - Bulk price updates.
- `price-management/delete` - Delete price catalog entries.
- `price-management/duplicate` - Duplicate an entry into a standalone price-list-only draft.
- `price-management/export` - Export price catalog data.

### Price Catalog (`price-catalog/*`)

- `price-catalog/[id]/detail` - Single price catalog entry detail.

### Prices (`prices/*`)

- `prices/[entityId]/multi-currency` - Multi-currency price management for an entity.
- `prices/revisions/stream` - SSE stream for price revision updates.

### Procedure Categories (`procedure-categories/*`)

- `procedure-categories/` - CRUD operations.
- `procedure-categories/[id]` - Single category operations.
- `procedure-categories/[id]/background` - Category background image.
- `procedure-categories/[id]/icon` - Category icon.

### Billing (`billing/*`)

- `billing/stripe` - Stripe payment integration.
- `billing/subscription` - Subscription management.

### Exchange Rates (`exchange-rates/*`)

- `exchange-rates/` - Current PLN base conversion rates for EUR and USD.
    - `GET` public: returns current rates with freshness metadata.
    - `PUT` admin-only: updates PLN→EUR/USD rates manually.
- `exchange-rates/settings` - Commercial display settings for FX conversion.
    - `GET` returns margin/rounding settings per target currency.
    - `PUT` admin-only updates margin and rounding settings.

### FX Management (`fx/*`)

- `fx/health` - FX service health check.
- `fx/metrics` - FX service metrics.

### User Preferences (`user/preferences/*`)

- `user/preferences/currency` - Currency display preference management.
    - `GET` resolves preferred currency (admin user or visitor token fallback).
    - `PUT` stores preferred display currency (PLN/EUR/USD).

### Patients (`patients/*`)

- `patients/` - CRUD operations.
- `patients/[patientId]` - Single patient operations.
- `patients/[patientId]/bookings` - Patient bookings.
- `patients/[patientId]/bookings/[bookingId]` - Single patient booking.
- `patients/[patientId]/communications` - Patient communications.
- `patients/[patientId]/send-email` - Send email to patient.
- `patients/[patientId]/send-sms` - Send SMS to patient.

### Availability (`availability/*`)

- `availability/` - Global availability lookup.

### News (`news/*`)

- `news/` - CRUD operations.
- `news/[slug]` - Single news operations.

### Patient Content (`patient-content/*`)

- `patient-content/` - List content with filtering (type, category, published status).
    - Query params: `type`, `category`, `published`, `lang`, `limit`, `page`
- `patient-content/[id]` - Single content operations (GET/PUT/DELETE).

**Content Types:** `guide`, `preparation`, `faq`, `resource`

**Categories:** `before-visit`, `post-op`, `stay`, `finance`, `general`

### Locations (`locations/*`)

Location-based SEO infrastructure for geographic targeting.

- `locations/` - CRUD operations for geographic locations.
    - Query params: `country`, `type`, `isPrimary`, `isActive`, `limit`, `offset`
- `locations/[slug]` - Single location operations (GET/PUT/DELETE).
- `locations/[slug]/content` - Content specific to a location.
- `locations/[slug]/staff` - Staff members available at a location.
- `locations/seed` - Seed location data.

**Location Entity Types:** `city`, `region`, `country`, `metro_area`, `district`

### Content Locations (`content-locations/*`)

Manages relationships between content and geographic locations.

- `content-locations/` - List and create content-location mappings.
    - Query params: `entityType`, `entityId`, `locationId`, `locationSlug`, `aiStatus`
- `content-locations/[id]` - Single mapping operations.
- `content-locations/[id]/revisions` - Content revision history and rollback.
- `content-locations/bulk` - Bulk create/update content-location mappings.
- `content-locations/generate-all` - Generate content for all location combinations.

**Supported Entity Types:** `procedure`, `staff`, `news`, `patient_content`, `service`

### AI (`ai/*`)

- `ai/agents` - Multi-agent environment snapshot and task orchestration.
    - `GET` admin-only: returns environment state, connector readiness, startup checklist, and recent run history.
    - `POST` admin-only: executes a task after payload validation and admin-role verification.
    - Request: `{ task, objective?, domain?, priority?, executionMode?, sourceInputs?, automationActions?, requireHumanReview?, strictSourceValidation?, sessionId?, metadata? }`
    - Features: structured agent messages, reviewer approval gate, runtime memory persistence, vector-sync dispatch via registered ingestion endpoints, native planner/reviewer narratives when direct LLM credentials are configured.
- `ai/analytics-report` - Analytics data aggregation and AI-powered insights.
- `ai/fill-form` - AI form field auto-population.
- `ai/fill-form-multilingual` - Multilingual form filling.
- `ai/form-schemas` - Form schema definitions.
- `ai/generate-location-content` - AI content generation for location pages.
    - Content types: `full_page`, `summary`, `faq`, `meta`, `testimonial_prompt`
    - E-E-A-T compliant with medical disclaimers.
- `ai/local-seo-assist` - AI-assisted local SEO optimization.
- `ai/location-geo-assist` - AI-assisted location geo data.
- `ai/nap-autofill` - AI NAP (Name, Address, Phone) autofill.
- `ai/observability-summary` - AI observability summary.
- `ai/procedure-content-generator` - AI procedure content generation.

### AI Governance (`ai-governance/*`)

- `ai-governance/approvals` - Approve/reject AI-generated content.
- `ai-governance/history` - AI governance action history.
- `ai-governance/rollback` - Rollback AI-generated changes.

### Dashboard (`dashboard/*`)

- `dashboard/stats` - Dashboard statistics.
- `dashboard/revenue` - Revenue data.
- `dashboard/analytics` - Detailed analytics data.
- `dashboard/seo-qa` - SEO quality assurance dashboard.
    - `GET` - SEO quality overview with duplicate detection.
    - `GET ?action=indexation` - Google indexation status.
    - `GET ?action=traffic` - Traffic analytics per page.
    - `GET ?action=ssr-check` - SSR/render quality checks.
    - `POST` - Trigger duplicate content scan.
    - Features: SimHash duplicate detection, GSC integration, SSR schema validation.
- `dashboard/prerequisites` - Dashboard prerequisite checks.
- `dashboard/client-messages` - Client message management.
- `dashboard/client-messages/[id]` - Single client message.
- `dashboard/client-messages/unread-count` - Unread message count.
- `dashboard/client-messages/export` - Export client messages.

### Testimonials (`testimonials/*`)

- `testimonials/` - CRUD operations.
- `testimonials/[id]` - Single testimonial operations.
- `testimonials/[id]/translate` - Translation operations.
- `testimonials/[id]/visibility` - Visibility toggle.
- `testimonials/settings` - Testimonial display settings.
- `testimonials/sync` - Sync operations.

### Services (`services/*`)

- `services/` - CRUD operations.
- `services/[slug]` - Single service operations.
- `services/categories` - Service categories.

### Specialties (`specialties/*`)

- `specialties/` - CRUD operations.
- `specialties/[id]` - Single specialty operations.
- `specialties/reorder` - Specialty ordering.

### Images (`images/*`)

- `images/` - CRUD operations.
- `images/[id]` - Single image operations.
- `images/categories` - Image categories.
- `images/bulk-delete` - Bulk delete images.
- `images/upload` - Single image upload endpoint.
- `images/upload-multiple` - Batch image upload endpoint.

### Gallery Sections (`gallery-sections/*`)

- `gallery-sections/` - CRUD operations.
- `gallery-sections/[sectionKey]` - Single section operations.
- `gallery-sections/[sectionKey]/photos` - Photos management.
- `gallery-sections/[sectionKey]/photos/[photoId]` - Single photo operations.
- `gallery-sections/[sectionKey]/photos/reorder` - Photo ordering.
- `gallery-sections/photos/all` - All photos across sections.

### Section Backgrounds (`section-backgrounds/*`)

- `section-backgrounds/` - CRUD operations.
- `section-backgrounds/[pageKey]` - Single background operations.

### Profiles Media (`profiles-media/*`)

- `profiles-media/[entityType]/[entityId]` - Media links by entity.
- `profiles-media/[entityType]/[entityId]/desc` - Entity description media.
- `profiles-media/[entityType]/[entityId]/profile` - Entity profile media.
- `profiles-media/[entityType]/[entityId]/reorder` - Reorder entity media.
- `profiles-media/item/[id]` - Single media item operations.

### Translations (`translations/*`)

- `translations/config` - Translation configuration.
- `translations/batch` - Batch translation.
- `translations/auto-translate` - Automatic translation.
- `translations/[entityType]/[entityId]` - Entity translations.

### URL Translations (`url-translations/*`)

- `url-translations/` - URL translation management.
- `url-translations/auto-translate` - Automatic URL translation.

### Chatbot (`chatbot/*`)

- `chatbot/status` - Chatbot status and welcome message.
- `chatbot/config` - Chatbot configuration (GET/PUT).
- `chatbot/message` - Send message (POST).
    - Modes: `chat`, `news_draft`, `article_enhance`
    - Supports HuggingFace inference API with key pooling.
    - Default model: `Qwen/Qwen2.5-72B-Instruct`.
- `chatbot/conversations` - Conversation management.

### Sitemap (`sitemap/*`)

- `sitemap/index` - Sitemap index (XML) linking all sitemaps.
- `sitemap/procedures` - Procedures sitemap with localized slugs.
- `sitemap/staff` - Staff profiles sitemap.
- `sitemap/news` - News articles sitemap.
- `sitemap/patients` - Patient content sitemap.

### SEO (`seo/*`)

- `seo/validate` - SEO validation endpoint.

### SEO Combinations (`seo-combinations/*`)

- `seo-combinations/entities` - List entities for SEO combination generation.
- `seo-combinations/generate` - Generate SEO combinations.
- `seo-combinations/preview` - Preview SEO combinations.

### Link Graph (`link-graph/*`)

- `link-graph` - Link graph overview.
- `link-graph/clusters` - Link graph clusters.
- `link-graph/orphans` - Orphaned pages in link graph.
- `link-graph/recommendations` - Internal linking recommendations.

### Local SEO (`local-seo/*`)

- `local-seo/selections` - Local SEO selection management.
- `local-seo/selections/counts` - Selection counts.
- `local-seo/selections/generate` - Generate local SEO selections.
- `local-seo/selections/[id]` - Single selection operations.
- `local-seo/selections/[id]/confirm` - Confirm a selection.
- `local-seo/wizard/create` - Create local SEO wizard.

### Contact (`contact/*`)

- `contact/` - Contact form submission with hCaptcha validation.

### Contact Info (`contact-info/*`)

- `contact-info/` - Clinic contact information management.

### Data (`data/*`)

- `data/` - Utility data endpoint for application configuration.

### Consent (`consent/*`)

- `consent/` - Cookie consent management (GDPR/CCPA compliant).
    - POST: Record consent preferences.
    - Actions: `accept_all`, `reject_all`, `custom`, `withdraw`.
    - Stores: consentId, preferences, region, version.

### Optimize Image (`optimize-image/*`)

- `optimize-image/` - Image optimization with Sharp.
    - Query params: `src` (required), `width` (16-3840, default 1280), `quality` (30-95, default 75), `format` (webp/avif/jpeg).
    - Returns: Optimized image stream with appropriate cache headers.
    - Rate limited per client IP.

### OG (`og/*`)

- `og/` - Open Graph image generation (route.tsx).

### Documents (`documents/*`)

- `documents/stream/[id]` - Secure document streaming with access control.

### Visits (`visits/*`)

- `visits/` - Visit tracking and analytics aggregation.

### Partners (`partners/*`)

- `partners/` - Partner CRUD operations.
- `partners/[id]` - Single partner operations.

### Founder Photos (`founder-photos/*`)

- `founder-photos/` - Founder photo CRUD operations.
- `founder-photos/[id]` - Single founder photo operations.
- `founder-photos/reorder` - Founder photo ordering.

### Branding (`branding/*`)

- `branding/` - Branding configuration management.

### Theme (`theme/*`)

- `theme/` - Theme configuration management.

### Frontend Modules (`frontend-modules/*`)

- `frontend-modules/` - Frontend module configuration.

### Unsubscribe (`unsubscribe/*`)

- `unsubscribe/` - Email unsubscribe endpoint.

### Privacy (`privacy/*`)

- `privacy/requests` - Privacy/GDPR data request handling.

### Security (`security/*`)

- `security/csp-report` - Content Security Policy violation report endpoint.

### Health (`health/*`)

- `health/` - Health check endpoint.
- `health/ready` - Readiness check endpoint.

### Telemetry (`telemetry/*`)

- `telemetry/ingest` - Telemetry data ingestion.

### Performance Metrics (`performance-metrics/*`)

- `performance-metrics/` - Performance metrics collection.

### Internal (`internal/*`)

- `internal/cennik-cache-stats` - Price list cache statistics (internal).

### Cron Jobs (`cron/*`)

- `cron/exchange-rates` - Scheduled exchange rate updates.
- `cron/fx-daily-snapshot` - Daily FX snapshot.
- `cron/publish-scheduled-content` - Publish scheduled content items.

### Doctor Procedure Landing Pages (`doctor-procedure-landing-pages/*`)

- `doctor-procedure-landing-pages/generate` - Generate doctor-procedure landing pages.

### Tenant (`tenant/*`)

- `tenant/admin` - Tenant admin operations.

### Medieval Travel (`medieval-travel/*`)

- `medieval-travel/audit` - Audit trail for travel entities.
- `medieval-travel/audit/archive` - Archive audit entries.
- `medieval-travel/audit/export` - Export audit data.
- `medieval-travel/audit/feed` - Audit feed.
- `medieval-travel/entities/[entity]` - Travel entity CRUD.
- `medieval-travel/entities/[entity]/[id]` - Single travel entity operations.

---

## Admin Domain (`admin/*`)

112 admin-only routes covering SEO command center, theme management, tenant branding, and platform administration.

### Admin Utilities

- `admin/check-slug` - Validate slug uniqueness across entity types.
    - Query: `?slug={slug}&type={procedure|staff|service|news}&exclude_id={id}`
    - Returns: `{ available: boolean, slug: string, type: string }`
- `admin/airports` - Airport management for travel logistics.
- `admin/cache/revalidate` - Cache revalidation.
- `admin/clinic-metadata` - Clinic metadata management.
- `admin/clinic-nap` - Clinic NAP (Name, Address, Phone) management.
- `admin/faqs` - FAQ management.
- `admin/frontend-modules` - Frontend module configuration.
- `admin/media/quotas` - Media storage quotas.
- `admin/module-registry` - Module registry management.
- `admin/plugins` - Plugin management.
- `admin/plugins/[slug]` - Single plugin operations.
- `admin/procedure-faqs` - Procedure FAQ management.
- `admin/procedure-recovery-info` - Procedure recovery information.
- `admin/procedures/integration-readiness` - Procedure integration readiness check.
- `admin/review-automation` - Review automation configuration.
- `admin/travel-logistics` - Travel logistics management.

### Admin Citations

- `admin/citations` - Citation CRUD operations.
- `admin/citations/[id]` - Single citation operations.

### Admin Exchange Rates & FX

- `admin/exchange-rates/refresh` - Force exchange rate refresh.
- `admin/fx/create-table` - Create FX table.
- `admin/fx/refresh` - Force FX refresh.
- `admin/fx/snapshot` - FX snapshot.

### Admin Google Business Profile

- `admin/gbp/auth` - GBP authentication.
- `admin/gbp/disconnect` - Disconnect GBP.
- `admin/gbp/status` - GBP connection status.

### Admin Keyword Clusters

- `admin/keyword-clusters` - Keyword cluster CRUD.
- `admin/keyword-clusters/[id]` - Single keyword cluster operations.

### Admin Page SEO

- `admin/page-seo/cennik` - Page SEO for price list.

### Admin Redirects

- `admin/redirects` - Redirect CRUD operations.
- `admin/redirects/[id]` - Single redirect operations.
- `admin/redirects/stats` - Redirect statistics.

### Admin Security

- `admin/security/events` - Security event monitoring.

### Admin SEO Command Center (`admin/seo-command-center/*`)

Comprehensive SEO management hub with 40+ endpoints.

**Core:**
- `admin/seo-command-center/overview` - SEO overview dashboard.
- `admin/seo-command-center/config` - SEO configuration.
- `admin/seo-command-center/globals` - Global SEO defaults.
- `admin/seo-command-center/monitoring` - SEO monitoring.
- `admin/seo-command-center/weekly-digest` - Weekly SEO digest.

**On-Page & Content:**
- `admin/seo-command-center/content-freshness` - Content freshness scoring.
- `admin/seo-command-center/content-seo-config` - Content SEO configuration.
- `admin/seo-command-center/readability` - Readability analysis.
- `admin/seo-command-center/structured-data` - Structured data management.
- `admin/seo-command-center/schema-defaults` - Default schema templates.
- `admin/seo-command-center/image-alts` - Image alt text audit.
- `admin/seo-command-center/image-alts/suggest` - AI image alt suggestions.

**Technical SEO:**
- `admin/seo-command-center/core-web-vitals` - Core Web Vitals monitoring.
- `admin/seo-command-center/cwv-budgets` - CWV budget configuration.
- `admin/seo-command-center/hreflang` - Hreflang configuration.
- `admin/seo-command-center/http-status-audit` - HTTP status audit.
- `admin/seo-command-center/ssl-audit` - SSL audit.
- `admin/seo-command-center/indexability-audit` - Indexability audit.
- `admin/seo-command-center/indexing-rules` - Indexing rules management.
- `admin/seo-command-center/index-status` - Index status monitoring.
- `admin/seo-command-center/mobile-usability` - Mobile usability audit.
- `admin/seo-command-center/mobile-ux-config` - Mobile UX configuration.
- `admin/seo-command-center/pagespeed-live` - Live PageSpeed insights.
- `admin/seo-command-center/redirect-audit` - Redirect audit.

**Sitemap:**
- `admin/seo-command-center/sitemap` - Sitemap management.
- `admin/seo-command-center/sitemap/dry-run` - Sitemap dry run.
- `admin/seo-command-center/sitemap/ping` - Ping search engines.
- `admin/seo-command-center/sitemap/preview` - Sitemap preview.
- `admin/seo-command-center/sitemap/validate` - Sitemap validation.

**Links:**
- `admin/seo-command-center/link-health` - Link health monitoring.
- `admin/seo-command-center/link-suggestions` - Internal linking suggestions.
- `admin/seo-command-center/keyword-cannibalization` - Keyword cannibalization detection.

**Search Performance:**
- `admin/seo-command-center/search-performance` - Search performance data.

**Robots:**
- `admin/seo-command-center/robots` - Robots.txt management.

**Pages:**
- `admin/seo-command-center/pages` - Page management.
- `admin/seo-command-center/pages/[key]` - Single page SEO operations.
- `admin/seo-command-center/pages/[key]/audit` - Single page SEO audit.

**Bulk Operations:**
- `admin/seo-command-center/bulk` - Bulk SEO operations.
- `admin/seo-command-center/bulk/approvals` - Bulk approval operations.
- `admin/seo-command-center/bulk/changelog` - Bulk changelog.
- `admin/seo-command-center/bulk/presets` - Bulk presets.

### Admin SEO Command Center v3 (`admin/seo-command-center-v3/*`)

Next-generation SEO command center with enhanced override and schema management.

- `admin/seo-command-center-v3/export` - Export SEO config.
- `admin/seo-command-center-v3/hreflang` - Hreflang management.
- `admin/seo-command-center-v3/overrides` - SEO override management.
- `admin/seo-command-center-v3/overrides/procedure` - Procedure-specific overrides.
- `admin/seo-command-center-v3/pages` - Page management.
- `admin/seo-command-center-v3/pages/hierarchy` - Page hierarchy.
- `admin/seo-command-center-v3/pages-metadata` - Page metadata management.
- `admin/seo-command-center-v3/schemas` - Schema management.
- `admin/seo-command-center-v3/schemas/generate` - Generate schemas.
- `admin/seo-command-center-v3/schemas/[id]` - Single schema operations.
- `admin/seo-command-center-v3/stats` - SEO statistics.

### Admin SEO Governance (`admin/seo-governance/*`)

- `admin/seo-governance/decisions` - SEO governance decisions.
- `admin/seo-governance/emergency` - Emergency SEO overrides.
- `admin/seo-governance/rules` - SEO governance rules.
- `admin/seo-governance/simulate` - Simulate governance rules.
- `admin/seo-governance/stats` - Governance statistics.

### Admin SEO Quality Scoring (`admin/seo-quality-scoring/*`)

- `admin/seo-quality-scoring/assess` - Assess SEO quality.
- `admin/seo-quality-scoring/assessments` - Assessment results.
- `admin/seo-quality-scoring/reviews` - SEO quality reviews.
- `admin/seo-quality-scoring/stats` - Quality scoring statistics.

### Admin Sitemap Intelligence (`admin/sitemap-intelligence/*`)

- `admin/sitemap-intelligence/balance` - Sitemap shard balancing.
- `admin/sitemap-intelligence/dashboard` - Sitemap intelligence dashboard.
- `admin/sitemap-intelligence/regenerate` - Regenerate sitemaps.
- `admin/sitemap-intelligence/shards` - Sitemap shard management.
- `admin/sitemap-intelligence/stale` - Stale sitemap detection.

### Admin Virtual SEO Explorer (`admin/virtual-seo-explorer/*`)

- `admin/virtual-seo-explorer/bulk-check` - Bulk SEO checks.
- `admin/virtual-seo-explorer/invalidate` - Cache invalidation.
- `admin/virtual-seo-explorer/resolve` - Resolve SEO data.
- `admin/virtual-seo-explorer/search` - Search SEO data.
- `admin/virtual-seo-explorer/stats` - Explorer statistics.

### Admin Theme Management (`admin/theme/*`)

- `admin/theme` - Theme configuration CRUD.
- `admin/theme/history` - Theme change history.
- `admin/theme/preview` - Theme preview.
- `admin/theme/publish` - Publish theme.
- `admin/theme/revert` - Revert theme.
- `admin/theme/templates` - Theme templates.
- `admin/theme/validate` - Theme validation.

### Admin Tenant Management

- `admin/tenant-branding` - Tenant branding management.
- `admin/tenant/cache-invalidate` - Tenant cache invalidation.

---

## Public API v1 (`v1/*`)

Versioned public API for external consumers. Includes OpenAPI spec generation.

- `v1/health` - Public health check.
- `v1/openapi` - OpenAPI 3.1 specification generation.
- `v1/bookings` - Booking operations.
- `v1/news` - News article listing.
- `v1/news/[slug]` - Single news article.
- `v1/patients` - Patient operations.
- `v1/procedures` - Procedure listing.
- `v1/procedures/[slugOrId]` - Single procedure operations.
- `v1/services` - Service listing.
- `v1/services/[slug]` - Single service operations.
- `v1/staff` - Staff listing.
- `v1/staff/[id]` - Single staff operations.
- `v1/themes/[tenantSlug]/manifest` - Tenant theme manifest.

---

---

## API Response Format

All API endpoints return a standardized response envelope:

```typescript
// Success response
{
    success: true,
    data: T,           // Response data (type varies by endpoint)
    meta?: {           // Optional pagination/metadata
        total: number,
        page: number,
        perPage: number
    }
}

// Error response
{
    success: false,
    error: {
        code: string,      // Error code (e.g., 'VALIDATION_ERROR')
        message: string,   // Human-readable error message
        details?: object   // Additional error context
    }
}
```

---

## Authentication & Authorization

- Admin endpoints require valid session cookie.
- `middleware.ts` handles session validation.
- Role-based access control (RBAC) for write operations.
- `x-request-id` header propagated for tracing.
- 2FA/TOTP and WebAuthn supported for admin accounts.
- Session refresh via `auth/refresh`.

---

## Cross-Cutting

- Per-domain auth helper files enforce access checks.
- Middleware injects `x-request-id` for traceability.
- `src/app/api/_lib/methodNotAllowed.ts` - HTTP method helper.
- Sliding-window rate limiting via `src/middleware/rateLimiting.ts`.
- CORS enforcement via middleware for all `/api/*` routes.
- `withErrorHandling` wrapper used by all route handlers (`lib/withErrorHandling.ts`).
- PII redaction in logs via `lib/logger.ts`.
- Tenant context via `src/server/context/tenantContext.ts` (ALS + DB + cache).

---

## Route Count by Domain

| Domain | Routes |
|--------|--------|
| admin | 112 |
| procedures | 34 |
| auth | 26 |
| staff | 14 |
| v1 | 13 |
| ai | 11 |
| dashboard | 9 |
| price-management | 7 |
| patients | 7 |
| testimonials | 6 |
| medieval-travel | 6 |
| local-seo | 6 |
| images | 6 |
| gallery-sections | 6 |
| bookings | 6 |
| sitemap | 5 |
| profiles-media | 5 |
| locations | 5 |
| content-locations | 5 |
| translations | 4 |
| procedure-categories | 4 |
| link-graph | 4 |
| chatbot | 4 |
| specialties | 3 |
| services | 3 |
| seo-combinations | 3 |
| founder-photos | 3 |
| cron | 3 |
| ai-governance | 3 |
| url-translations | 2 |
| section-backgrounds | 2 |
| prices | 2 |
| patient-content | 2 |
| partners | 2 |
| news | 2 |
| health | 2 |
| fx | 2 |
| exchange-rates | 2 |
| billing | 2 |
| Other (single-route domains) | 21 |
| **Total** | **367** |
