# Flows

## Page Render (Marketing)

1. Request enters Next.js App Router.
2. Rate limiting checked via `src/middleware/rateLimiting.ts` (sliding-window).
3. Locale is resolved (`pl/en/de`), request id attached, security headers set, CORS enforced.
4. Root + locale layouts load providers (QueryClient, ThemeConfig, FontSettings, Locale).
5. Marketing layout renders shell (LandingHeader, Footer, Partners) and lazy client modules.
6. `DeferredHomeSections` loads below-fold content after initial paint.

## Data Fetch (Client -> API)

1. Client component/hook requests `/api/*`.
2. Handler performs validation/auth checks (via `src/server/validators/*` or inline).
3. Cache headers applied via `src/lib/cache/policies.ts` based on endpoint type.
4. DB/services execute via `src/server/repositories/*` and `src/server/services/*`.
5. Response envelope `{ success, data?, error? }` returned.
6. UI updates via React Query/local state.

## Image Optimization Flow

1. Image component requests `/api/optimize-image?src={url}&width={w}&format={fmt}`.
2. API validates source URL against allowed hosts (artmedicalcenter.com, R2).
3. Rate limit checked via `src/server/utils/rateLimit.ts`.
4. Sharp processes image (resize, format conversion, quality optimization).
5. Optimized image returned with `Cache-Control: public, max-age=31536000, immutable`.

## Admin Content Update

1. Admin manager submits PATCH/POST/DELETE to domain endpoint.
2. API validates via `src/server/validators/*`.
3. Controller in `src/server/controllers/*` processes request.
4. Repository in `src/server/repositories/*` mutates DB rows.
5. Optional media links updated via profiles-media API.
6. Cache invalidation triggered for affected entities.
7. Client refreshes local list/cache via React Query invalidation.

## Booking Flow

1. User selects service via `ServiceStep` component.
2. `DateTimeStep` fetches available slots from `/api/bookings/available-slots` or `/api/staff/[id]/available-slots`.
3. `DetailsStep` collects user information.
4. `PaymentStep` creates payment intent via `/api/payments/create-intent`.
5. `ConfirmationStep` confirms booking and payment.

## Chatbot

1. `ChatWidget` checks `/api/chatbot/status`.
2. On user message, POST to `/api/chatbot/message`.
3. UI appends assistant reply or fallback contact guidance.

## Cookie Consent Flow

1. User lands on page; consent status checked.
2. If no valid consent, banner displayed.
3. User action (accept/reject/custom) POSTs to `/api/consent`.
4. Consent recorded with ID, preferences, region, version.
5. Analytics scripts loaded conditionally based on consent.

## SEO/Sitemap Flow

1. Search engine requests `/sitemap.xml`.
2. `src/app/api/sitemap/index/route.ts` returns sitemap index XML.
3. Search engine follows links to entity sitemaps (procedures, staff, news).
4. Each sitemap returns URLs with `lastmod` and `priority`.
5. Dynamic pages use `src/lib/generatePageMetadata.ts` for metadata.

## Feature Module Pattern

Each feature under `src/features/{feature}/` contains:

- `types/` - TypeScript type definitions
- `validation/` - Zod schemas and validation logic
- `services/` - client-side service functions
- `api/handlers.ts` - API handler functions (optional)
- `components/` - feature-specific React components (optional)
- `index.ts` - barrel export file

## Server Layer Pattern

Under `src/server/`:

- `controllers/` - request handlers (auth, booking, news, patient, procedures, services, staff)
- `services/` - business logic (authService, bookingService, newsService, patientService, proceduresService, servicesService, staffService, staffPublicService)
- `repositories/` - data access (booking, news, patient, procedures, services, staff, user)
- `validators/` - input validation (auth, booking, news, patient, procedures, services, staff)
- `utils/` - utilities (rateLimit, withLogging)

## International Patient (Medical Tourism) Flow

### Landing Page Flow

1. User from target country (US/UK/DE) arrives at satellite page.
2. Server Component renders with country-specific metadata (SEO-optimized titles, descriptions, keywords).
3. Schema.org JSON-LD injected for MedicalClinic and FAQPage structured data.
4. `SatellitePageClient` hydrates with country-specific configuration from `COUNTRY_CONFIG`.
5. Sections render in sequence: Hero → WhyPoland → Pricing → Journey → Accommodation → FAQ.
6. Global LLM chatbot widget (`ChatWidget`) is available via marketing shell.

### LLM Chatbot Flow

1. `ChatWidget` checks `/api/chatbot/status`.
2. User sends a message through `/api/chatbot/message`.
3. Backend applies configured system prompts and clinic context.
4. Hugging Face model returns assistant response.
5. Widget renders reply (or fallback contact guidance if AI is disabled).

### Patient Journey Steps

```
1. Inquiry Phase
   ├── Website chatbot widget or contact form
   ├── Initial procedure questions
   └── Cost estimate provision

2. Consultation Phase
   ├── Virtual consultation scheduling
   ├── Medical history review
   └── Procedure recommendation

3. Travel Planning
   ├── Airport guidance (SZZ or BER)
   ├── Accommodation recommendations
   └── Transfer arrangements

4. Procedure Phase
   ├── Pre-op preparation
   ├── Surgery day
   └── Immediate post-op care

5. Recovery Phase
   ├── Clinic stay or nearby accommodation
   ├── Follow-up appointments
   └── Travel clearance for return
```

## SEO Management Flow

### Procedure/Staff SEO Update Flow

1. Admin opens Procedure or Staff editor.
2. `ProcedureSeoFields` or `StaffSeoFields` component mounts.
3. Real-time SEO analysis runs on current field values.
4. Visual score meters update with color coding.
5. Admin can:
    - Manually edit fields with character counters
    - Click "AI Generate" to auto-populate from content
    - Check slug availability (debounced API call)
6. On save, SEO score stored in database (`seo_score` column).
7. `last_seo_check` timestamp updated.

### Content Publishing with SEO Sentinel

1. Admin attempts to publish content.
2. `seoSentinel.ts` validates against profile thresholds.
3. If score below minimum:
    - Publish blocked
    - Specific improvement recommendations shown
4. If score acceptable:
    - Content published
    - Sitemap regeneration triggered
    - Indexation status queued for monitoring

## Patient Content Management Flow

### Content Creation Flow

1. Admin opens Patient Content Manager.
2. Clicks "Add Content" → type selection (guide/preparation/faq/resource).
3. Category assigned (before-visit/post-op/stay/finance/general).
4. Content entered with TranslationTabs for multi-language support.
5. Icon selected from Lucide icon set.
6. Optional file attachment uploaded.
7. SEO metadata configured via embedded SEO fields.
8. Publish scheduled or immediate.
9. `order_index` automatically assigned for sorting.

### Content Display Flow

1. Patient visits `/dla-pacjentow` page.
2. Server fetches published content filtered by locale.
3. Content grouped by category.
4. Cards render with icon, title, excerpt.
5. Click navigates to detail page with full content.
6. Downloadable resources tracked via `download_count`.

## News Block Editor Flow

### Content Creation Flow

1. Admin opens News Editor (`/admin/news/create`).
2. BlockEditor initializes with empty paragraph block.
3. Admin adds blocks via toolbar or slash commands.
4. Each block wrapped in `BlockWrapper` (sortable DnD).
5. Content editable via `EditableContent` with cursor preservation.
6. Inline formatting toolbar appears on text selection.
7. Changes pushed to undo/redo history stack.
8. HTML serialization for database storage on save.

### Paste Handling Flow

1. User pastes from Word/Google Docs.
2. `html-parser.ts` sanitizes and converts to blocks.
3. Block structure preserved (headings, lists, paragraphs).
4. Styling stripped to maintain design system consistency.
5. Converted blocks inserted at cursor position.

## Medical Travel Wizard Flow

### Concierge Experience

1. Patient navigates to `/medical-travel` page.
2. `WizardShell` initializes with phase state from `medicalTravelWizardStore` (zustand).
3. `WizardPhaseIndicator` shows current progress.
4. Patient progresses through phases:
    - Phase 1: Procedure selection and initial inquiry
    - Phase 2: Medical history and consultation scheduling
    - Phase 3: Travel planning (airport, accommodation, transfers)
    - Phase 4: Cost estimation with `CostComparisonWidget`
    - Phase 5: Dossier generation via `TravelDossier`
5. `ConciergeChat` provides AI-assisted guidance throughout.
6. Travel dossier generated via `/api/medical-travel/dossier/`.
7. Maps integration via `/api/medical-travel/maps/`.

## Currency Conversion Flow

### Display Price Calculation

1. User selects preferred currency via `CurrencySelector` component.
2. Preference stored via `/api/user/preferences/currency` (admin user or visitor token).
3. `useExchangeRates` hook fetches current rates from `/api/exchange-rates/`.
4. `src/lib/pricing/displayPrice.ts` applies conversion:
    - Base price in PLN from `price_catalog_entries`.
    - Exchange rate from `exchange_rates` table.
    - Commercial margin from `exchange_rate_settings`.
    - Rounding per currency configuration.
5. Formatted price displayed with original PLN reference.
6. Doctor-specific overrides from `price_catalog_doctor_overrides` applied when relevant.

## Country Markets (International SEO) Flow

1. Search engine or user arrives at country-market URL (e.g., `/breast-augmentation/germany/`).
2. `src/app/(country-markets)/_shared/` layout renders.
3. Page components load country/procedure-specific content.
4. Schema.org structured data injected for MedicalProcedure + LocalBusiness.
5. Internal links guide users to locale-scoped marketing pages for deeper engagement.

## CSP Reporting Flow

1. Browser detects Content Security Policy violation.
2. Browser sends report to `/api/security/csp-report/`.
3. Report logged with violation details for security monitoring.

## Rate Limiting Flow

1. Request enters `middleware.ts`.
2. `src/middleware/rateLimiting.ts` classifies route (public read/write, authenticated).
3. Sliding-window counter checked against endpoint-specific limits.
4. If within limits: request proceeds, rate-limit headers added to response.
5. If exceeded: 429 response with `Retry-After`, `X-RateLimit-*` headers.
6. Differentiated tiers: public write (stricter), public read (moderate), authenticated (permissive).

## SaaS Multi-Tenancy Flow

### Tenant Resolution

1. Request enters Edge middleware or Node.js route handler.
2. `tenantResolver.ts` resolves tenant identity via multi-signal priority:
    - `x-tenant-slug` header (set by Edge middleware or internal calls)
    - `x-tenant-id` header (UUID-based lookup)
    - JWT `tid` claim from Bearer token or `admin_token` cookie
    - Host subdomain (`<slug>.domain.tld`)
    - `TENANT_SLUG` environment variable
    - Platform default (`alien`)
3. `tenantContext.ts` loads `TenantConfig` via 4-tier hierarchy:
    - AsyncLocalStorage (already bound for current request — O(1))
    - In-memory cache (60s TTL, keyed by slug)
    - Database (`tenant_domains` → `tenants` + `tenant_subscriptions` + `tenant_configs`)
    - File (`tenant.config.json`)
    - Platform defaults (`src/config/defaults.ts`)
4. Config validated through Zod (`tenantConfigSchema`).
5. `withTenantRequest()` wraps route handler: resolves tenant, loads config, binds to ALS, creates tenant DI container, registers all services.

### Tenant-Scoped Data Access

1. `getTenantScope()` returns `{ tenantId, filter, isSystem }` from ALS context.
2. Repository layer applies `WHERE tenant_id = ?` via `scope.filter(column)` on every tenant-scoped table.
3. `systemScope()` bypasses tenant filtering for platform-level operations.
4. `scopeFromTenantId()` creates explicit scope for cross-tenant admin operations.

### Tenant Schema (DB)

- `tenants` — identity, branding, contact, locale, timezone
- `tenant_domains` — custom domain mapping with SSL provisioning state
- `tenant_subscriptions` — plan (essential/professional/enterprise), limits, billing cycle
- `tenant_configs` — JSONB config overlay per tenant
- `tenant_audit_log` — per-tenant audit trail with actor, action, before/after state
- `tenant_usage` — resource consumption tracking

## Admin Authentication Flow

### Login Flow

1. Admin submits email + password via `AdminLogin` component.
2. `POST /api/admin/auth/login` → `AuthenticationService.login()`.
3. `loginInService()` in `legacy.ts`:
    - Superadmin bootstrap check (creates superadmin if none exists)
    - User lookup by email
    - Account lock check (exponential backoff after 5+ failed attempts)
    - Password verification via `verifyAdminPassword()` (Argon2id primary, bcrypt fallback with auto-rehash)
    - Email verification check
    - TOTP 2FA validation (if enabled): `validateSecondFactorForUser()`
        - TOTP code with ±1 skew window
        - Backup/recovery codes (single-use, consumed on success)
        - Progressive rate limiting on TOTP attempts
    - Device fingerprint derivation (SHA-256 of IP + UA + accept-language + client fingerprint)
    - Session creation with refresh token hash
    - Suspicious login detection (unknown fingerprint or new /24 subnet)
    - Audit event emission + superadmin audit if applicable
    - Security webhook notification on brute-force threshold (8+ failures)
4. Returns `{ accessToken, refreshToken, user }` with `suspiciousLogin` flag.

### Token Management

- Access token: JWT signed with `JWT_SECRET`, TTL 900s (configurable via `AUTH_ACCESS_TOKEN_TTL`)
- Refresh token: 48-byte random base64url, SHA-256 hashed at rest, TTL 7 days
- Token verification: Bearer header or `admin_access_token` cookie (with `admin_token` legacy fallback)
- Step-up token: Short-lived JWT for privileged operations (WebAuthn-verified, TTL 300s)

### MFA Flow

- **TOTP**: `totp.ts` generates/verifies 6-digit codes (30s step, ±1 skew)
- **Backup codes**: 10 single-use codes, encrypted at rest, consumed on use
- **WebAuthn**: Hardware key registration/authentication via `@simplewebauthn/server`
- **Step-up**: Privileged operations (user registration, deletion) require WebAuthn step-up token if hardware key is registered

### Session Management

- `AdminSessionManager` client component manages idle timeout, warning dialog, cross-tab sync via `BroadcastChannel`
- Session timeout configurable (default 30min, extended for superadmin)
- Refresh token rotation on session refresh
- `revokeAllSessionsForUser()` for password change / admin force-logout

### Password Security

- Hashing: Argon2id (`@node-rs/argon2`) with configurable memory cost, time cost, parallelism
- Legacy bcrypt hashes auto-migrated to Argon2id on successful login (`requiresRehash` flag)
- Password policy: offline checks (length, complexity) + online breach check + password history (depth configurable)
- Superadmin: bootstrap via `SUPERADMIN_EMAIL` / `SUPERADMIN_PASSWORD` env vars, login aliases supported

### RBAC

- Roles: `superadmin`, `admin`, `staff`
- `getPermissionsForRole()` returns role-based permissions
- DB-stored permissions merged with role permissions
- Route-level guards: `requireAdminRole()`, `requireSuperAdminOnly()`

## SEO Command Center Flow

### Unified Config Management

1. Admin opens SEO Command Center (`/admin/seo-command-center`).
2. `GET /api/admin/seo-command-center/config` loads unified config:
    - `globals` — default OG image, title template, organization schema JSON-LD
    - `robots` — rules array, sitemap URLs, rendered preview
    - `sitemap` — priority settings, change frequency
    - `indexingRules` — noindex patterns, canonical overrides
3. `PUT /api/admin/seo-command-center/config` (superadmin only) saves sections independently.
4. Cache invalidated via `revalidateTag` for affected tags.

### Page SEO Overrides

1. `GET /api/admin/seo-command-center/pages/[key]` loads overrides per page key × locale.
2. Each override contains: `titleTag`, `metaDescription`, `hreflangOverrides`, `schemaMarkup`, `seoScore`.
3. `PUT` (superadmin only) saves overrides with validation (title ≤200 chars, description ≤400 chars, valid JSON schema).
4. `DELETE` (superadmin only) removes overrides for specified locales.
5. Cache invalidated per page key + locale via `revalidateTag` and `revalidatePath`.
6. `scorePageSeoOverride()` calculates real-time SEO score.

### Bulk Operations

1. `POST /api/admin/seo-command-center/bulk` (superadmin only) executes bulk actions:
    - `find_replace_titles` / `find_replace_descriptions` — plain or regex find/replace across entities (procedures, staff, news, patient_content)
    - `set_noindex_draft_pages` — bulk noindex on draft patient content
    - `clear_all_overrides` — wipe all page SEO overrides (requires `confirm: true`)
    - `revalidate_seo_caches` — cache invalidation by tag, path, or template
    - `hreflang_resync` — regenerate content_translations for locale consistency
2. Approval threshold: operations affecting >50 rows require pending approval workflow.
3. Dry-run mode returns preview rows without mutation.
4. All bulk actions logged via `insertBulkActionLog()`.

### Overview Dashboard

1. `GET /api/admin/seo-command-center/overview` aggregates:
    - Average SEO score across all page overrides
    - Page coverage percentage (overrides vs expected rows)
    - Duplicate title detection
    - Entity health (missing titles, descriptions, schema)
    - Schema coverage by entity
    - Broken internal links + orphan pages
    - Hreflang audit report
2. Data fetched in parallel via `Promise.all`.

### SEO Sentinel Validation

1. `buildSeoSentinelReport()` in `seoSentinel.ts` evaluates content against profile-specific thresholds.
2. Profiles: `default`, `procedures`, `staff`, `news`, `local-seo`, `patient-content` (configured in `seoSentinelProfiles.ts`).
3. Checks: meta title (30-60 chars), meta description (80-160 chars), H1 presence, slug optimization, schema markup, hreflang.
4. Score → level: green (≥threshold.green), yellow (≥threshold.yellow), red (<threshold.yellow).
5. `canPublish` gate: score ≥ publish threshold AND zero errors.
6. Local-seo profile adds aggregate-rating and keyword-cluster checks.

## Unified Price List Flow

### Server-Side Data Orchestration

1. Request enters `/cennik` route → `_PriceListServer` async server component.
2. Rollout gate (`resolveCennikOrchestratorRollout`) determines code path: `orchestrator` or `legacy`.
3. **Orchestrator path**: `priceListOrchestratorService` fetches price list, doctors, categories, section background via tiered API calls with timeout/error handling.
4. **Legacy path**: `priceListLegacyFetcher` fetches same data via direct API calls.
5. Fail-soft: if primary path returns empty data, fallback path is attempted.
6. Rollout decision logged via `recordRolloutDecision()` for observability.
7. Data passed to `UnifiedPriceList` client component as initial props.

### Client-Side Rendering

1. `UnifiedPriceList` hydrates with SSR data.
2. Zustand stores manage state:
    - `useCennikFiltersStore` — search query, selected doctor, currency
    - `useCennikLiveStore` — live price updates, SSE status
    - `useCennikUiStore` — hydration state, list ready, currency switch in-flight
3. URL search params synced with filter state (`usePriceListFilterUrlSync`).
4. Web Worker (`usePriceWorker`) performs price calculations off main thread.
5. Currency conversion via `useExchangeRates` hook + `displayPrice.ts`.
6. Doctor-specific pricing via `useDoctorPricing` hook.
7. Interactive panel and footnotes lazy-loaded via `next/dynamic`.
8. Analytics tracking deferred via `loadPriceListTracking()`.

### SSE Live Updates

1. `usePriceListSSE` hook opens `EventSource` to `/api/procedures/price-list/updates`.
2. Server sends `connected` event with initial revision snapshot.
3. Polling interval (2s) checks `getPriceListRealtimeSnapshot()` for revision changes.
4. On revision change, `price-list-updated` event sent with new snapshot.
5. Heartbeat sent every 15s.
6. Client reconnects with exponential backoff (1.5s × 2^attempt, max 15s + jitter).
7. Reconnect loop telemetry emitted after 5+ attempts in 60s window.
8. Visibility-aware: SSE connection closed when tab hidden, reopened on visible.
9. Probe mode (`?probe=1`) for CI/load testing without persistent connection.

## Observability & RUM Flow

### Client-Side Telemetry

1. `reporter.ts` queues unified events with W3C trace context (traceId, spanId, sessionId).
2. Events batched in queue, flushed every 5s or when queue exceeds 50 events.
3. Flush via `navigator.sendBeacon` (preferred) or `fetch` with `keepalive` fallback.
4. `pagehide` event triggers final flush.
5. Feature-gated by `NEXT_PUBLIC_OBS_ENABLED=1`.
6. Sampling rate configurable via `NEXT_PUBLIC_OBS_SAMPLE_RATE` (default 0.2).

### Event Types

- `web_vital` — LCP, INP, CLS, TTFB, FCP with rating (good/needs-improvement/poor)
- `react_commit` — component mount/update timing
- `gpu_frame` — WebGL FPS, frame time, draw calls, quality mode
- `session_score` — composite FPS/INP/stability score
- `navigation_transition` — route/tab/modal transition timing
- `long_task` — main thread tasks >50ms
- `http_client_rate_limited` — HTTP 429 detection
- `http_client_fetch_failed` — fetch error detection
- `http_client_fetch_burst` — concurrent fetch burst during hydration
- `hydration_timing` — time to hydration complete
- `ui_stall_window` — long task summary via PerformanceObserver
- `sse_connected` / `sse_error` / `sse_reconnect_loop` — SSE connection telemetry

### Server-Side Ingest

1. `POST /api/telemetry/ingest` accepts batched events.
2. Each event validated against schema (schemaVersion, eventType, measurements).
3. Rate limited per session ID (120 events/minute).
4. Server context enriched: masked IP (first 2 octets), commit SHA, release tag.
5. Events routed to backends with sampling (web_vital/long_task always, others 20%).
6. Cache hit ratio and transition percentiles (p75, p95) computed in batch.

### Trace Context

- `trace-context.ts` manages W3C-compliant trace IDs (32-char hex) and span IDs (16-char hex).
- Session ID persists across navigations via `sessionStorage`.
- `startNavigation()` creates new trace per hard/soft navigation.
- `getTraceHeaders()` returns `traceparent` header for outbound request correlation.
- `injectTraceContext()` parses incoming `traceparent` for SSR correlation.

### RUM Component

1. `RealUserMonitoring` component initializes on client mount.
2. `performanceMonitoring.ts` tracks: page visibility, user interactions, JS errors, unhandled rejections.
3. Periodic updates sent every 30s via `sendBeacon`.
4. `pagehide` / `visibilitychange` triggers final flush.
5. Web Vitals monitor collects LCP, INP, CLS, TTFB, FCP.

## Plugin System Flow

### Plugin Discovery

1. `loader.ts` scans `plugins/` directory for subdirectories containing `manifest.ts`.
2. Each manifest validated: must have `id`, `name`, `version`, `minPlatformVersion`, `plan`.
3. Returns `DiscoveredPlugin[]` with path + manifest.

### Plugin Loading & Lifecycle

1. `PluginManager` (per-tenant singleton) orchestrates loading:
    - Combines DB-backed (`tenant_plugins` table) and config-file (`plugins.config.json`) enable states.
    - Env requirements checked (`manifest.requires.env`).
    - Plugin module dynamically imported via `import()`. 
    - Plugin context built: tenantId, config, eventBus adapter, logger adapter, slotRenderer.
    - `init()` → `onEnable()` lifecycle hooks called.
    - Dependency check: required plugins must be in loaded set.
    - Failed plugins deactivated with error isolation (no stack trace leakage).
2. `SlotRegistry` registers React components into UI extension slots.
3. `PluginProvider` + `usePlugins` / `useSlotComponents` hooks expose plugins to React tree.
4. `PluginErrorBoundary` isolates plugin render failures.

### Tenant Plugin Registry (DB)

- `plugin_registry` — global plugin catalog (slug, displayName, category, dependencies, plan inclusion, addon pricing)
- `plugin_versions` — versioned releases with semver, release notes, config schema, artifact URL, checksum
- `tenant_plugins` — per-tenant enable/disable state with config overlay, addon flag, version pinning
- `registry.ts` provides: `getEnabledPlugins()`, `getAllTenantPlugins()`, `enablePlugin()`, `disablePlugin()`, `updatePluginConfig()`

### Plugin Config Sources

1. DB-backed: `tenant_plugins.config` JSONB column (per-tenant, admin-managed).
2. File-backed: `plugins.config.json` (deployment overrides, local dev).
3. DB config takes precedence over file config.
4. Config file cached with 30s TTL.
