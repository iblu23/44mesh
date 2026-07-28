# File Map

**Updated:** 2026-07-04 | **Stack:** Next.js 16.2.1 + React 19.2.4 + TypeScript 5.9.3 + Drizzle ORM 0.45.1

## Top-Level Python Mesh Directories

- `/core`: Registry, Executor, Orchestration (The Brain).
- `/growth`: UX_Polish, SEO_Engine, CRO_System (The Value).
- `/infrastructure`: Performance, Security, Deployment (The Shield).
- `/polish`: Brand Consistency, Accessibility (The Premium Experience).
- `/mesh`: Provider adapters, subsystem descriptions.
- `/runtime`: 31-system mesh runtime (agents, cognition, memory, events, etc.).
- `/lib`: Persistent Memory, Logging (The Memory).

## Core Structure (`src/`)

- `src/app/`: App Router (Pages, Layouts, API — 743+ API route handlers).
    - `src/app/[locale]/(marketing)`: Locale-scoped marketing pages (144 items).
    - `src/app/[locale]/(admin)`: Locale-scoped admin pages (23 items).
    - `src/app/(country-markets)/`: International SEO satellite pages (36 items).
    - `src/app/admin/`: Admin login + observability dashboards.
    - `src/app/api/`: All API route handlers (743 items, 67 endpoint groups).
    - `src/app/providers/`: React providers (Query, FrontendModule, PostFcp, index).
    - `src/app/sitemap*.xml/`, `src/app/robots.ts`: Dynamic SEO files.
    - `src/app/i18n/`: i18n request config.
- `src/components/`: UI (admin, booking, 3d, effects, icons, images, international, landing, loading, medical-travel, motion, performance, shared, cookies, documents, privacy, terms, ui, OurCenter, Services).
- `src/features/`: Feature modules (24 feature directories — admin, agent-platform, auth, background, chatbot, content, core, currency, footer, header, layout, medical-travel, medieval-travel, metadata, navigation, news, plugins, price-management, pricing, procedures, seo, staff, three-d).
- `src/server/`: Backend (controllers, services, repositories, validators, security, integrations, utils, context, orchestrator, events, observability, compliance, cache, rollout, openapi, dto, ai, config).
- `src/server/services/agent-platform/`: Multi-agent environment catalog, orchestration runtime, and memory store.
- `src/db/`: Drizzle schema (248K), connection, helpers, query monitor, schema validation.
- `src/lib/`: Core utilities (185 items — SEO, cache, performance, pricing, security, analytics, cookies, sanitization, observability, video-player, images).
- `src/ai/`: AI utilities and integrations (Cloudflare, HuggingFace).
- `src/hooks/`: React hooks (60+ custom hooks).
- `src/contexts/`: React contexts (CookieConsent, LoadingOverlay, Locale, ThemeConfig).
- `src/stores/`: Zustand stores (cennikFilters, cennikLive, cennikUi, cennikViewPreferences, currency, visualStyles).
- `src/services/`: Multi-tenant DI service layer (97 items — base, container, events, shared, interfaces, auth, booking, contact, news, patient, procedure, staff, billing, pricing, seo, notifications, public, adminApi).
- `src/middleware/`: Middleware modules (15 items — authentication, csp, locale, orchestrator, performance, rateLimit, redirects, tenant, waf, utils, types).
- `src/utils/`: General utilities (37 items — accessibility, browserDetection, cache, cssOptimization, devTools, errorTracking, fastLoadInit, formValidation, hardwareAcceleration, iconLoader, imageOptimization, lazyLoadOptimizer, mediaUrl, memoryMonitor, networkOptimization, performance, performanceMonitoring, performanceOptimizer, prefetchRoutes, resourceHints, responsiveImageUrl, routePreloader, sanitize, serviceWorkerRegistration, structuredData, themeContrast, visualStylesEngine, webgl, workerPoolManager, workerUtils).
- `src/config/`: Configuration files (22 items — tenant schema, branding, features, defaults, navigation, securityDomains, performanceBudgets, seoSentinelProfiles, seoBridge, frontend-modules, themeCache).
- `src/constants/`: Application constants (animations, schemas).
- `src/data/`: Static data (galleryImages, medicalAestheticsPresets, newsData, servicesData, themePresets).
- `src/fonts/`: Custom font files (Inter family — Bold, Light, Medium, Regular, SemiBold).
- `src/i18n/`: Internationalization configuration (index, locales).
- `src/motion/`: Animation/motion utilities (tokens).
- `src/styles/`: CSS styles (12 files — base, components, components.deferred, feature-components, motion, performance-guarded, procedures-glass, responsive.critical, responsive, tokens.generated, utilities, utilities.deferred).
- `src/types/`: Global type definitions (global.d.ts, jsonwebtoken.d.ts, react-devtools.d.ts, seoCombinations, theme).
- `src/workers/`: Web Workers (imageProcessingWorker, photoGridRows.worker, priceCalculation.worker).
- `src/dto/`: Data Transfer Objects (44 items — admin, auth, booking, news, patient, pricing, procedure, seo, service, settings, shared, staff).
- `src/domains/`: Domain modules (seo/ — 32 items: cache, compat, decision, engine, monitoring, profiles, services, types, utils, validators).
- `src/engine/`: Theme engine (theme/ — 44 items: context, factory, hooks, injector, loader, resolver, types, validation).
- `src/modules/`: Feature modules (118 items — booking, branding, contact, gbp, medical-travel, theme).
- `src/plugins/`: Plugin system (config, index, loader, manager, registry, components, __tests__).
- `src/core/`: Core abstractions (api, contexts, hooks, states, ui, utils).
- `src/design-system/`: Design system (154 items — a11y, components, motion, primitives, theme, tokens, utils).
- `src/test/`: Test setup (setup.js, __mocks__).
- `src/tests/`: Feature tests (seo/).
- `src/scripts/`: Inline scripts (analyze-dashboard-data-quality, backfill-analytics-nulls).
- `public/`: Static assets.
- `tests/`: Playwright E2E tests.
- `scripts/`: Database migrations, utilities, security audits (104+ files).
- `drizzle/`: Canonical Drizzle migration files and journal (72 migrations).
- `packages/`: Shared packages (platform-config, plugin-sdk).
- `tenant-assets/`: Per-tenant asset bundles (alien/).
- `env/`: Environment configuration files.

## SaaS Multi-Tenant Files (Phase 1-2 Shipped, Phase 3-7 In Progress)

**Reference:** `SAAS_ARCHITECTURE_ANALYSIS.md` for full architecture details.

### Configuration (Phase 1 — ✅ Shipped)

- `tenant.config.json`: Default ALIEN tenant config (all hardcoded values extracted).
- `src/config/tenant.build.ts`: Tenant config loader (`getTenantConfig()`).
- `src/config/tenant.schema.ts`: Zod validation schema for tenant config.
- `src/config/defaults.ts`: Schema-defined default values (plan feature limits).
- `src/config/features.ts`: `isFeatureEnabled()`, `getEnabledFeatures()` plugin/feature gating helper.
- `src/config/securityDomains.ts`: Per-tenant CSP/WAF domain configuration.
- `src/config/performanceBudgets.ts`: Per-tenant route performance budgets.
- `src/config/navigation.ts`: Dynamic navigation builder (marketing + admin).
- `src/config/navigationConfig.ts`: Navigation configuration (11K LOC).
- `src/config/seoBridge.ts`: SEO configuration bridge between tenant and platform.
- `src/config/brandingLoader.ts` + `brandingCache.ts` + `brandingSchema.ts`: Tenant branding loader with caching.
- `src/config/tenantBranding.ts`: Tenant branding types.
- `src/config/TenantBrandingProvider.tsx`: React context provider for tenant branding.
- `src/config/frontend-modules.defaults.ts` + `frontend-modules.schema.ts`: Frontend module configuration.
- `src/config/themeCache.ts`: Theme caching utility.

### Tenant Context & Middleware (Phase 2-3 — ✅ Shipped)

- `src/server/context/tenantContext.ts`: AsyncLocalStorage tenant context (11K LOC).
- `src/server/context/tenantResolver.ts`: Tenant resolution (subdomain, domain, header, JWT).
- `src/server/context/tenantDiContainer.ts`: Tenant-scoped dependency injection container.
- `src/server/context/tenantScope.ts`: Tenant scope utilities.
- `src/server/context/withTenantRequest.ts`: Tenant request wrapper.
- `src/server/context/getCurrentTenant.ts`: Current tenant accessor.
- `src/server/context/index.ts`: Context barrel export.
- `src/middleware/tenant.ts`: Tenant resolution middleware.
- `src/middleware/waf.ts`: Composable WAF middleware (6K LOC).
- `src/middleware/csp.ts`: Composable CSP middleware (6K LOC).
- `src/middleware/authentication.ts`: Composable auth middleware (8K LOC).
- `src/middleware/locale.ts`: Composable locale middleware (6K LOC).
- `src/middleware/orchestrator.ts`: Middleware orchestrator (9K LOC).
- `src/middleware/performance.ts`: Performance middleware (10K LOC).
- `src/middleware/rateLimit.ts`: Rate limiting middleware (28K LOC).
- `src/middleware/redirects.ts`: Redirect middleware (10K LOC).
- `src/middleware/index.ts`: Middleware barrel export.
- `src/middleware/types.ts` + `utils.ts`: Middleware types and utilities.

### Plugin System (Phase 5 — ✅ Shipped)

- `src/plugins/config.ts`: Plugin configuration (2.3K LOC).
- `src/plugins/registry.ts`: Plugin registry and lifecycle (5.2K LOC).
- `src/plugins/manager.ts`: Plugin manager (11K LOC).
- `src/plugins/loader.ts`: Plugin loader (4.7K LOC).
- `src/plugins/index.ts`: Plugin barrel export.
- `src/plugins/components/`: Plugin UI components.
- `src/plugins/__tests__/`: Plugin tests.
- `src/server/events/eventBus.ts`: Typed event bus for plugin hooks (4K LOC).
- `src/features/plugins/`: Plugin feature module.
- `plugins/README.md`: Plugin authoring guide.

### Theme Factory (Phase 3 — ✅ Shipped)

- `src/design-system/tokens/themeFactory.ts`: Generates presets from tenant branding (8.2K LOC).
- `src/design-system/tokens/tenant-token-loader.ts`: Tenant-specific token loader.
- `src/design-system/tokens/brand.tokens.json`: Brand token definitions.
- `src/design-system/tokens/animation.tokens.json`: Animation token definitions.
- `src/design-system/tokens/layout.tokens.json`: Layout token definitions.
- `src/design-system/tokens/typography.tokens.json`: Typography token definitions.
- `src/design-system/tokens/brand-palette/`: Brand palette tokens (9 items).
- `src/design-system/tokens/themes/`: Theme presets (4 items).
- `src/design-system/tokens/resolver/`: Token resolver (20 items).
- `src/design-system/tokens/component-contracts/`: Component-level token contracts.
- `src/design-system/theme/factory/`: Theme factory (13 items).
- `src/design-system/theme/templates/`: Theme templates (8 items).
- `src/design-system/theme/presets.ts`: Theme presets (28K LOC).
- `src/design-system/theme/template-composer.ts`: Template composer (9K LOC).
- `src/engine/theme/`: Theme engine (44 items — context, factory, hooks, injector, loader, resolver, types, validation).
- `src/modules/theme/`: Theme module (32 items — animations, compat, css-flattener, legacy-adapter, merge, override-schema, palettes, preset-diff, resolver, runtime-resolver, tenant-presets, validator).

### Packages & Templates (Phase 6 — Partial)

- `packages/platform-config/`: TenantConfig types and Zod schemas (✅ Shipped).
- `packages/plugin-sdk/`: Plugin manifest types and hooks for plugin authors (✅ Shipped).
- `packages/create-clinic/`: CLI package for generating client repositories (Planned).
- `templates/`: Clinic templates (Planned).

### Tenant Assets & Scripts

- `tenant-assets/alien/`: ALIEN-specific assets (branding.json, theme-presets.json, tokens/).
- `scripts/seed-tenant.ts`: Create new tenant with default admin and NAP.
- `scripts/migrate-alien-to-tenant.ts`: Migrate existing ALIEN data to `tenant_id = 'alien-default'`.
- `scripts/clone-tenant.ts`: Clone tenant config and data to new tenant.
- `scripts/deploy-tenant.ts`: Deploy specific tenant to Cloudflare.
- `scripts/sync-tenant-assets.ts`: Upload tenant assets to R2.

### Multi-Tenant DI Service Layer (`src/services/` — ✅ Shipped)

- `src/services/base/`: BaseService, BaseServiceContext, ServiceError, contextFactory, requirePermission.
- `src/services/container/`: Service container, registration, tokens.
- `src/services/events/`: EventPublisher, eventMap, types.
- `src/services/shared/`: AuditService, CacheService, UnitOfWork, pagination, txContext.
- `src/services/interfaces/`: 12 service interfaces (IAuditService, IBookingService, ICacheService, IContactService, IEventPublisher, INewsService, IPatientService, IProcedureService, IStaffService, IUnitOfWork, IBillingService).
- `src/services/auth/`: AuthenticationService + interfaces.
- `src/services/booking/`: BookingService + registration + schemas.
- `src/services/contact/`: ContactService + registration + schemas.
- `src/services/news/`: NewsService + registration + schemas.
- `src/services/patient/`: PatientService + registration + schemas.
- `src/services/procedure/`: ProcedureService + registration + schemas.
- `src/services/staff/`: StaffService + registration + schemas.
- `src/services/billing/`: BillingService + registration.
- `src/services/pricing/`: PricingService + strategies + interfaces.
- `src/services/seo/`: SEOService + builders + config + interfaces.
- `src/services/notifications/`: NotificationService + channels + templates + preferences.
- `src/services/public/`: Public staff API.
- `src/services/adminApi/`: Admin API service layer (12 items).
- `src/services/adminApi.ts`: Admin API barrel.
- `src/services/api.ts`: Base API client utilities (15K LOC).
- `src/services/publicApiClient.ts`: Public API client.
- `src/services/galleryApi.ts`: Gallery API service layer.

### Server-Side Tenant Services (`src/server/services/`)

- `src/server/services/tenant/`: Tenant lifecycle (provisioning, clone, suspension, offboarding).
- `src/server/services/billing/`: Billing services (dunning, invoice, planLifecycle, stripe, usageMeter).
- `src/server/services/compliance/`: Compliance services (auditTrail, consentManagement, dataResidency, gdprErasure, gdprExport, medicalRecordIsolation).
- `src/server/services/frontend/`: Frontend services (navigationBuilder, pageComposer, tenantI18n, whiteLabel).
- `src/server/services/infrastructure/`: Infrastructure services (cacheIsolation, cdnEdgeConfig, dnsDomain, rateLimiting, storageIsolation).
- `src/server/services/integration/`: Integration services (apiKeyManagement, openApiSpec, thirdPartyIntegration, webhookManagement).
- `src/server/services/platform/`: Platform services (backupRestore, fleetHealth, incidentResponse, migrationOrchestration, updatePropagation).

## Key Files

- `src/app/layout.tsx`: Root layout (22K LOC).
- `src/app/[locale]/layout.tsx`: Locale-specific layout.
- `src/app/providers/index.tsx`: React providers barrel (Query, FrontendModule, PostFcp).
- `next.config.ts`: Build and security config (includes Sentry wrapping).
- `src/db/schema.ts`: Database schema (248K LOC, Drizzle ORM).
- `src/db/drizzle.ts`: Drizzle connection (11K LOC).
- `src/db/queryMonitor.ts`: Query performance monitor (18K LOC).
- `src/server/config/env.ts`: Zod environment validation (14K LOC).
- `lib/logger.ts`: Structured logging + PII redaction.
- `lib/withErrorHandling.ts`: API error handling wrapper.
- `lib/withApiHandler.ts`: API handler wrapper.
- `lib/withPagination.ts`: Pagination helper.
- `lib/apiResponse.ts`: Standardized API response envelope.
- `src/middleware/rateLimit.ts`: Sliding-window rate limiting middleware (28K LOC).
- `src/middleware/orchestrator.ts`: Middleware orchestrator (9K LOC).
- `src/lib/sanitizeSensitiveData.ts`: PII redaction for logs.
- `src/lib/safeErrorLog.ts`: Safe error logging with allowlisted fields.
- `src/lib/safeLogContext.ts`: Safe metadata allowlisting for GDPR/medical paths.
- `src/lib/safeJson.ts`: Safe JSON parsing.
- `src/server/security/waf.ts`: Web Application Firewall (37K LOC).
- `src/server/security/rbac.ts`: Role-based access control (18K LOC).
- `src/server/security/rbac.middleware.ts`: RBAC middleware (7K LOC).
- `src/server/security/leakScanner.ts`: Secret leak scanner.
- `src/server/validators/security.ts`: Centralized security validators (prompt injection, XSS, HTML sanitization).
- `src/server/config/orchestrator-limits.ts`: Orchestrator rate limits.
- `src/server/openapi/generateSpec.ts`: OpenAPI spec generation (15K LOC).
- `src/server/observability/latency-profiler.ts`: Latency profiler.
- `src/server/observability/priceListObservability.ts`: Price list observability (15K LOC).
- `src/server/compliance/gdpr-retention-policy.ts`: GDPR retention policy (5.4K LOC).
- `src/server/orchestrator/`: Adaptive retry, SLA, circuit breaker.
- `src/server/cache/task-result-cache.ts`: Task result cache.
- `src/server/rollout/cennikOrchestratorRollout.ts`: Price list rollout (11K LOC).
- `DESIGN.md`: Canonical visual token registry.
- `AI_SYSTEM_PROMPT.md`: Master system prompt.
- `.AMCrules`: 31-System governance contract.
- `ai-docs/NEXT_STEPS.md`: Current platform priorities.

## AI Platform

- `src/ai/cloudflare.ts`: Cloudflare AI integration (8.6K LOC).
- `src/ai/huggingface.ts`: HuggingFace AI integration (9.3K LOC).
- `src/ai/index.ts`: AI barrel export.
- `src/app/api/ai/agents/route.ts`: Admin-only multi-agent snapshot and orchestration endpoint.
- `src/app/api/ai/governance/`: AI governance endpoints (3 items).
- `src/server/ai/governance/`: Server-side AI governance module.
- `src/server/services/agent-platform/`: Multi-agent environment (catalog, orchestrator, memoryStore, llmClient).
- `src/features/agent-platform/`: Agent platform feature module (types, validation).
- `src/lib/ai/amcMedicalSeoCoreSystemPrompt.ts`: ALIEN medical SEO AI system prompt (13K LOC).
- `src/server/services/chatbot/`: Chatbot service (chatbotService, contextProvider, promptBuilder, providerClient, newsDraftParser, tenantIntegration, types).
- `src/features/chatbot/`: Chatbot feature module (components, config, types).
- `ai-docs/agent-platform.md`: Connector inventory, runtime guarantees, and startup env requirements.
- `alien-agents/`: Agent platform TypeScript package (contracts, core, mappings).
- `alien-memory/`: Memory system TypeScript package (embeddings, indexes, manifest).
- `alien-infrastructure/`: Infrastructure package (integration-test, mitigations, validation).
- `alien-systems/`: 31-system TypeScript package (shared, system-01 through system-31).

## Library Structure (`src/lib/` — 185 items)

### Core Utilities

- `src/lib/procedureSeo.ts`: SEO utilities for procedures with Polish transliteration and scoring.
- `src/lib/staffSeo.ts`: SEO utilities for staff profiles with Schema.org Physician support.
- `src/lib/seoSentinel.ts`: SEO Sentinel validation engine with profile-based scoring.
- `src/lib/seoQuality.ts`: SEO quality assurance utilities.
- `src/lib/seoQualityScoring.ts`: SEO quality scoring engine (13K LOC).
- `src/lib/seoIndexGovernance.ts`: SEO index governance (17K LOC).
- `src/lib/seoLinkScanner.ts`: SEO link scanner (13K LOC).
- `src/lib/generatePageMetadata.ts`: Page metadata generation with OpenGraph.
- `src/lib/medicalSchema.ts`: Schema.org structured data builders.
- `src/lib/queryClient.ts`: React Query client configuration.
- `src/lib/visitTracking.ts`: Visit analytics tracking.
- `src/lib/jsonLd.ts`: JSON-LD structured data helpers.
- `src/lib/schemaMarkup.ts`: Schema.org markup utilities.
- `src/lib/adminSeoSchema.ts`: Admin SEO schema definitions.
- `src/lib/localSeoOg.ts`: Local SEO OpenGraph helpers.
- `src/lib/geoAuthority.ts`: Geographic authority scoring (52K LOC).
- `src/lib/internationalMarkets.ts`: International market configuration.
- `src/lib/navigationOverlay.ts`: Navigation overlay utilities.
- `src/lib/objectSerialization.ts`: Safe object serialization.
- `src/lib/crossBrowserCompat.ts`: Cross-browser compatibility helpers.
- `src/lib/webauthnClient.ts`: WebAuthn client-side helpers.
- `src/lib/i18n-compat.ts`: i18n compatibility layer.
- `src/lib/procedureCategoryVisuals.ts`: Procedure category visual mappings.
- `src/lib/procedureAnchors.ts`: Procedure anchor utilities.
- `src/lib/procedureTaxonomyI18n.ts`: Procedure taxonomy i18n.
- `src/lib/procedureSeoCommandCenterIntegration.ts`: Procedure SEO Command Center integration (16K LOC).
- `src/lib/canonicalPresets.ts`: Canonical preset definitions (7K LOC).
- `src/lib/contentSeoConfig.ts` + `contentSeoConfig.server.ts`: Content SEO configuration.
- `src/lib/contentSeoAi.server.ts`: Content SEO AI server logic (8K LOC).
- `src/lib/globalSeoConfig.ts` + `globalSeoConfig.server.ts`: Global SEO configuration (16K + 10K LOC).
- `src/lib/pageSeoOverrides.ts` + `pageSeoOverrides.server.ts`: Page SEO overrides (12K + 9K LOC).
- `src/lib/priceListSeoConfig.ts` + `priceListSeoConfig.server.ts`: Price list SEO configuration.
- `src/lib/aiSeoGovernance.ts`: AI SEO governance (19K LOC).
- `src/lib/eatFields.ts`: E-E-A-T field definitions.
- `src/lib/hreflangAudit.ts`: Hreflang audit (12K LOC).
- `src/lib/httpStatusAudit.ts`: HTTP status audit (5.4K LOC).
- `src/lib/redirectAudit.ts`: Redirect audit.
- `src/lib/redirectAliasMetadata.ts`: Redirect alias metadata.
- `src/lib/robotsValidator.ts`: Robots.txt validator (8K LOC).
- `src/lib/sslAudit.ts`: SSL audit (9K LOC).
- `src/lib/structuredDataValidator.ts`: Structured data validator (10K LOC).
- `src/lib/sitemapIntelligence.ts`: Sitemap intelligence (15K LOC).
- `src/lib/sitemapExclude.ts`: Sitemap exclusion rules.
- `src/lib/sitemapFormat.ts`: Sitemap formatting.
- `src/lib/sitemapPing.ts`: Sitemap ping utility.
- `src/lib/sitemapProcedurePolicy.ts`: Sitemap procedure policy.
- `src/lib/sitemapServe.ts`: Sitemap serving.
- `src/lib/sitemapValidator.ts`: Sitemap validator.
- `src/lib/countryMarketSitemap.ts`: Country market sitemap.
- `src/lib/virtualSeoExplorer.ts`: Virtual SEO explorer (15K LOC).
- `src/lib/virtualSeoValidation.ts`: Virtual SEO validation (11K LOC).
- `src/lib/internalLinkGraph.ts`: Internal link graph (16K LOC).
- `src/lib/readabilityPl.ts`: Polish readability scoring.
- `src/lib/localePublicPaths.ts`: Locale public paths (6.4K LOC).
- `src/lib/newsContent.ts`: News content utilities.
- `src/lib/endpointTiers.ts`: API endpoint tier definitions.
- `src/lib/errorDeduplication.ts`: Error deduplication (6.3K LOC).
- `src/lib/eventBus.ts`: Client-side event bus.
- `src/lib/scheduleChunked.ts`: Chunked scheduling utility.
- `src/lib/paginate.ts`: Pagination utilities.
- `src/lib/withApiHandler.ts`: API handler wrapper (4.4K LOC).
- `src/lib/withPagination.ts`: Pagination wrapper.
- `src/lib/apiResponse.ts`: Standardized API response envelope.
- `src/lib/apiUrl.ts`: API URL builder.
- `src/lib/dbSchemaCompatibility.ts`: DB schema compatibility layer.
- `src/lib/fonts.ts`: Font loading utilities.
- `src/lib/currency.ts`: Currency utilities.
- `src/lib/exchangeRateConversion.ts`: Exchange rate conversion.
- `src/lib/cennikCurrencySync.ts`: Price list currency sync.
- `src/lib/fxRevision.ts`: FX revision utility.
- `src/lib/seoOverrideParsers.ts`: SEO override parsers.
- `src/lib/mobileUxConfig.ts` + `mobileUxConfig.server.ts`: Mobile UX configuration.
- `src/lib/next-types.ts`: Next.js type augmentation.
- `src/lib/client-logger.ts`: Client-side logging utilities.
- `src/lib/buildRequestHeaders.ts`: Request header builders.
- `src/lib/logger.ts`: Structured logging + PII redaction (6.6K LOC).
- `src/lib/withErrorHandling.ts`: API error handling wrapper (5.7K LOC).
- `src/lib/safeErrorLog.ts`: Safe error logging.
- `src/lib/safeLogContext.ts`: Safe metadata allowlisting.
- `src/lib/safeJson.ts`: Safe JSON parsing (3.8K LOC).
- `src/lib/sanitizeSensitiveData.ts`: PII pattern redaction.
- `src/lib/runtimeEnv.ts`: Runtime environment validation.
- `src/lib/ai/amcMedicalSeoCoreSystemPrompt.ts`: ALIEN medical SEO AI system prompt (13K LOC).
- `src/lib/video-player/`: Video player components (7 items — core, react, vue, types, index).
- `src/lib/images/`: Image utilities (assetManifestResolver, blurPlaceholders, imageOptimization).

### Pricing & Currency

- `src/lib/pricing/`: Pricing utilities (6 items — displayPrice, taxonomyTranslation, unifiedProcedureGrouping + tests).
- `src/lib/currency.ts`: Currency utilities.
- `src/lib/exchangeRateConversion.ts`: Exchange rate conversion.
- `src/lib/cennikCurrencySync.ts`: Price list currency sync.
- `src/lib/fxRevision.ts`: FX revision utility.
- `src/features/pricing/`: Pricing feature module (60 items — components, config, hooks, services, stores, types, utils, validation).
- `src/features/currency/`: Currency feature module (11 items — components, config, services, types, utils).
- `src/features/price-management/`: Price management feature module (3 items).
- `src/stores/cennikFiltersStore.ts`, `cennikLiveStore.ts`, `cennikUiStore.ts`, `cennikViewPreferencesStore.ts`, `currencyStore.ts`: Price/currency Zustand stores.

### Unified Price List (`src/components/pricing/`)

> See `ai-docs/pricing-system.md` for comprehensive documentation.

| Category                | Files                                                                                                       |
| ----------------------- | ----------------------------------------------------------------------------------------------------------- |
| **Main container**      | `UnifiedPriceList.tsx` (1144 LOC), `UnifiedPriceListServerWrapper.tsx`, `UnifiedPriceListClientIsland.tsx`  |
| **Central export**      | `pricing/index.ts` (104 exports)                                                                            |
| **Header & controls**   | `PricingHeaderPanel.tsx`, `PriceListInteractivePanel.tsx`, `ProcedureSearchBar.tsx`, `CurrencySelector.tsx` |
| **Category navigation** | `CategoryList.tsx`, `CategoryCardHeader.tsx`, `categoryGrouping.ts`, `categoryMetadata.ts`                  |
| **Doctor display**      | `DoctorSelectionCards.tsx`, `DoctorFilter.tsx`, `doctorDisplayOrdering.ts`                                  |
| **Scope badges**        | `priceScopeHeuristics.ts`, `ScopeBadge.tsx`                                                                 |
| **Filter state**        | `priceListFilters.tsx`, `FilterSummary.tsx`                                                                 |
| **Views**               | `ListView.tsx`, `PriceOverview.tsx`, `ViewToggle.tsx`                                                       |
| **Comparison**          | `PhysicianComparison.tsx`                                                                                   |
| **Display**             | `PriceTag.tsx`, `InfoTooltip.tsx`, `priceTypography.ts`                                                     |
| **Design tokens**       | `tokens.ts`                                                                                                 |
| **Decision helper**     | `DecisionHelper.tsx`, `decisionHelperConfig.ts`                                                             |
| **View model**          | `priceListViewModel.ts`                                                                                     |
| **Intro**               | `PriceListIntroSection.tsx`                                                                                 |
| **Footnotes**           | `PriceListFootnotes.tsx`                                                                                    |
| **Skeletons**           | `PriceListHydrationSkeleton.tsx`, `PriceListSkeletonShell.tsx`                                              |

### Price List Hooks (`src/hooks/`)

| Hook                           | Purpose                     |
| ------------------------------ | --------------------------- |
| `usePriceListSSE.ts`           | SSE live updates            |
| `usePersistedExpandedKeys.ts`  | Session storage persistence |
| `usePriceListServerData.ts`    | Server data hydration       |
| `usePersistedPriceListView.ts` | View preference             |
| `usePricelistAnimations.ts`    | Animation config            |

### Price List Server Services (`src/server/services/`)

| Service                           | Purpose                     |
| --------------------------------- | --------------------------- |
| `priceManagementService.ts`       | Admin CRUD                  |
| `proceduresService.ts`            | Procedure management        |
| `procedureDoctorPricesService.ts` | Doctor pricing              |
| `priceListOrchestratorService.ts` | Tiered caching (TIER 1/2/3) |
| `priceListLegacyFetcher.ts`       | Legacy API                  |
| `priceAuditService.ts`            | Audit logging               |

### Price List Stores (`src/stores/`)

| Store                           | Purpose          |
| ------------------------------- | ---------------- |
| `cennikFiltersStore.ts`         | Filter state     |
| `cennikViewPreferencesStore.ts` | View preferences |
| `cennikLiveStore.ts`            | Live SSE state   |
| `cennikUiStore.ts`              | UI state         |

### Price List API Routes

| Endpoint                             | Purpose          |
| ------------------------------------ | ---------------- |
| `/api/procedures/price-list`         | Price list data  |
| `/api/procedures/doctors`            | Pricing doctors  |
| `/api/procedures/price-list/updates` | SSE live updates |
| `/api/price-management/*`            | Admin CRUD       |
| `/api/exchange-rates/*`              | NBP rates        |

### Price List Module Docs

| File                                                           | Purpose                   |
| -------------------------------------------------------------- | ------------------------- |
| `src/components/pricing/CATEGORY_UX_LOGIC.md`                  | Category navigation UX    |
| `src/components/pricing/DESIGN_SYSTEM.md`                      | Design tokens             |
| `src/components/pricing/PRICE_DISPLAY_GUIDE.md`                | Price display rules       |
| `src/components/pricing/UNIFIED_PRICELIST_FRONTEND_CONTENT.md` | Content contract          |
| `src/components/pricing/TEST_PLAN.md`                          | Test plan                 |
| `ai-docs/pricing-system.md`                                    | Comprehensive system docs |

### Performance & Caching

- `src/lib/cache/`: Cache system (17 items — policies, invalidation, memory, redis, distributed, sessions, observability, priceListInvalidation, priceListRealtime, priceListRequestCoalescing, cacheTierTypes, cachingStrategyAdapter).
- `src/lib/caching/tieredCaching.ts`: Tiered caching utility.
- `src/lib/performance/`: 26 performance modules:
    - `PerformanceContext.tsx`: React context for performance state.
    - `adaptiveAssetLoader.ts`: Quality-aware asset loading.
    - `browserCompatibility.ts`: Browser compat checks.
    - `businessMetrics.ts`: Business-level performance metrics.
    - `chaosEngineering.ts`: Performance chaos testing.
    - `deferredVendorInit.ts`: Deferred vendor initialization.
    - `domBatch.ts`: DOM batch operations.
    - `edgeDetection.ts`: Edge/device detection.
    - `hydrationStrategy.tsx`: Progressive hydration control.
    - `idleLoad.ts`: requestIdleCallback deferred loading.
    - `interactionMonitor.ts`: INP and interaction latency tracking.
    - `longTaskObserver.ts`: Long task monitoring.
    - `luxuryRum.ts`: Luxury RUM metrics.
    - `mainThreadScheduler.ts`: Main thread scheduling.
    - `microFrontendIsolation.ts`: Resource isolation.
    - `perceivedPerformance.ts`: Perceived load speed optimization.
    - `perceivedTimingMarks.ts`: Perceived timing marks.
    - `priceListCriticalPath.ts`: Price list critical path.
    - `priceListMetrics.ts`: Price list metrics.
    - `ssrAdaptation.ts`: SSR optimization.
    - `taskScheduler.ts`: Task priority scheduling.
    - `thermalGovernor.ts`: Thermal governor.
    - `workOffloader.ts`: Work offloader.
    - Hooks: `useInteractionMonitor.ts`, `usePerformanceMeasure.ts`, `useTaskScheduler.ts`.

### Security

- `src/lib/security/html.ts`: Server-side HTML sanitization (4.3K LOC).
- `src/lib/security/cspNonce.ts`: CSP nonce utility.
- `src/lib/sanitizeSensitiveData.ts`: PII pattern redaction (email, phone, IP, SSN/PESEL, IBAN, payment card).
- `src/lib/safeErrorLog.ts`: Allowlisted error detail logging.
- `src/lib/safeLogContext.ts`: Safe metadata allowlisting for GDPR/medical paths.
- `src/lib/safeJson.ts`: Safe JSON parsing.

### Analytics & Cookies

- `src/lib/analytics/runtime.ts`: Analytics runtime configuration.
- `src/lib/analytics/featuredProceduresTracking.ts`: Featured procedures tracking.
- `src/lib/analytics/priceListTracking.ts`: Price list tracking.
- `src/lib/analytics/qa.ts`: QA analytics.
- `src/lib/cookies/`: Cookie management utilities (consent, index, types).

### Observability

- `src/lib/observability/`: Observability utilities (9 items — assetManifestLoader, correlation, integration, performanceBudgetLogic, reporter, selectors, trace-context, web-vitals, index).

### Build & Runtime

- `src/lib/buildRequestHeaders.ts`: Request header builders.
- `src/lib/runtimeEnv.ts`: Runtime environment validation.
- `src/lib/client-logger.ts`: Client-side logging utilities.

## Design System (`src/design-system/` — 154 items)

- `src/design-system/a11y/`: Accessibility primitives (FocusTrap, LiveRegion, SkipToContent, VisuallyHidden).
- `src/design-system/components/`: Core components (GlassPanel/, core/ — 52 items).
- `src/design-system/motion/`: Motion utilities (ScrollReveal, variants).
- `src/design-system/primitives/`: UI primitives (Button, Container, ResponsiveGrid, Section).
- `src/design-system/theme/`: Theme system (presets, factory/, templates/, template-composer, template-css, template-types, types).
- `src/design-system/tokens/`: Design tokens (brand, animation, layout, typography, brand-palette/, themes/, resolver/, component-contracts/, themeFactory, tenant-token-loader, types).
- `src/design-system/utils/`: Design system utilities.
- `src/design-system/index.ts`: Barrel export.

## DTO Layer (`src/dto/` — 44 items)

- `src/dto/admin/`: Admin DTOs.
- `src/dto/auth/`: Auth DTOs.
- `src/dto/booking/`: Booking DTOs.
- `src/dto/news/`: News DTOs.
- `src/dto/patient/`: Patient DTOs.
- `src/dto/pricing/`: Pricing DTOs.
- `src/dto/procedure/`: Procedure DTOs.
- `src/dto/seo/`: SEO DTOs (seo.dto, seo.mapper, notifications.dto, notifications.mapper).
- `src/dto/service/`: Service DTOs.
- `src/dto/settings/`: Settings DTOs.
- `src/dto/shared/`: Shared DTOs (common, dateSchemas, filter, pagination, primitives, sanitizers, search, withValidation).
- `src/dto/staff/`: Staff DTOs.
- `src/dto/index.ts`: Barrel export.

## Domain Modules (`src/domains/`)

- `src/domains/seo/`: SEO domain (32 items — cache, compat, decision, engine, monitoring, profiles, services, types, utils, validators).

## Engine (`src/engine/`)

- `src/engine/theme/`: Theme engine (44 items — context, factory, hooks, injector, loader, resolver, types, validation).

## Feature Modules (`src/modules/` — 118 items)

- `src/modules/booking/`: Booking module (api, components, config, services, types, validation, workflow).
- `src/modules/branding/`: Branding module (assets, colors, components, content, identity, resolver, types).
- `src/modules/contact/`: Contact module (components, config, hooks, services, types).
- `src/modules/gbp/`: Google Business Profile module (components, config, hooks, services, types).
- `src/modules/medical-travel/`: Medical travel module (MedicalTravelGate, components, config, hooks, services, types).
- `src/modules/theme/`: Theme module (32 items — animations, compat, css-flattener, legacy-adapter, merge, override-schema, palettes, preset-diff, resolver, runtime-resolver, tenant-presets, validator, typography, spacing).

## Plugin System (`src/plugins/`)

- `src/plugins/config.ts`: Plugin configuration.
- `src/plugins/registry.ts`: Plugin registry and lifecycle.
- `src/plugins/manager.ts`: Plugin manager.
- `src/plugins/loader.ts`: Plugin loader.
- `src/plugins/index.ts`: Barrel export.
- `src/plugins/components/`: Plugin UI components.
- `src/plugins/__tests__/`: Plugin tests.

## Core Abstractions (`src/core/`)

- `src/core/api/`: API abstractions.
- `src/core/contexts/`: Context abstractions.
- `src/core/hooks/`: Hook abstractions.
- `src/core/states/`: State abstractions.
- `src/core/ui/`: UI abstractions.
- `src/core/utils/`: Utility abstractions.
- `src/core/index.ts`: Barrel export.

## Configuration Files (`src/config/` — 22 items)

- `src/config/tenant.build.ts`: Tenant config loader.
- `src/config/tenant.schema.ts`: Zod validation schema for tenant config.
- `src/config/defaults.ts`: Schema-defined default values (plan feature limits).
- `src/config/features.ts`: Feature gating helper.
- `src/config/securityDomains.ts`: Per-tenant CSP/WAF domain configuration.
- `src/config/performanceBudgets.ts`: Per-tenant route performance budgets.
- `src/config/navigation.ts`: Dynamic navigation builder.
- `src/config/navigationConfig.ts`: Navigation configuration (12K LOC).
- `src/config/seoBridge.ts`: SEO bridge between tenant and platform.
- `src/config/seoSentinelProfiles.ts`: SEO Sentinel profile definitions.
- `src/config/brandingLoader.ts` + `brandingCache.ts` + `brandingSchema.ts`: Tenant branding loader.
- `src/config/tenantBranding.ts`: Tenant branding types.
- `src/config/TenantBrandingProvider.tsx`: React context for tenant branding.
- `src/config/frontend-modules.defaults.ts` + `frontend-modules.schema.ts`: Frontend module config.
- `src/config/themeCache.ts`: Theme caching utility.
- `src/config/apiVersions.ts`: API version configuration.
- `src/config/procedureSearchBar.ts`: Procedure search bar config.
- `src/config/__tests__/`: Config tests.

## Server Layer (`src/server/` — 518 items)

### Controllers (`src/server/controllers/` — 15 items)

- `auth.ts` (36K LOC), `baseController.ts`, `booking.ts`, `currencyPreference.ts`, `exchangeRateSettings.ts`
- `exchangeRates.ts`, `news.ts`, `patient.ts`, `procedureDoctorPrices.ts`, `procedureMedia.ts` (13K LOC)
- `procedures.ts` (105K LOC), `services.ts`, `staff.ts` (16K LOC)

### Services (`src/server/services/` — 154 items)

#### Core Services
- `authService.ts`, `bookingService.ts`, `newsService.ts` (14K LOC), `patientService.ts` (16K LOC), `proceduresService.ts` (74K LOC)
- `servicesService.ts`, `staffService.ts` (23K LOC), `staffPublicService.ts`
- `contactMessagesService.ts`, `currencyPreferencesService.ts`
- `exchangeRateService.ts`, `exchangeRateSettingsService.ts`, `exchangeRatesService.ts` (28K LOC)
- `fxMetricsService.ts` (16K LOC), `fxWarmupService.ts` (13K LOC)
- `priceManagementService.ts` (78K LOC), `priceAuditService.ts`, `procedureDoctorPricesService.ts` (22K LOC)
- `procedurePricingSyncService.ts`, `triangleSyncService.ts`
- `priceListOrchestratorService.ts` (26K LOC), `priceListLegacyFetcher.ts`, `priceListSnapshotService.ts` (16K LOC)
- `procedureMediaService.ts` (21K LOC)
- `billingService.ts` (3.6K LOC)
- `clinicNapService.ts` (7K LOC)
- `imageUploadProcessing.ts` (15K LOC)
- `frontendModuleLoader.ts`, `frontendModuleRegistry.service.ts` (8K LOC), `moduleRegistry.service.ts`
- `requestCurrencyResolver.ts`
- `internationalContentService.ts`, `internationalPageData.ts`, `internationalShowcasePricing.ts`
- `medicalContentService.ts`
- `translationIntegrityService.ts` (7.3K LOC)
- `superadminAuditService.ts`
- `theme-override-service.ts` (5.8K LOC)
- `interfaces.ts`, `types.ts`

#### SEO Services
- `localSeoGenerationService.ts` (56K LOC), `localSeoManualSelectionService.ts` (25K LOC), `localSeoVirtualCatalog.ts` (18K LOC), `localSeoWizardService.ts` (12K LOC)
- `locationAiContentService.ts`, `locationIntersectionService.ts` (29K LOC)
- `seoCombinationEngine.ts` (67K LOC), `seoCombinationConfigSchema.ts`
- `seoDataBridge.ts`, `seoGovernanceEngine.ts` (29K LOC), `seoMonitoringService.ts`
- `seoQualityScoringEngine.ts` (22K LOC), `seoScoringJobQueue.ts` (20K LOC)
- `seoTranslationService.ts` (7K LOC)
- `sitemapIntelligenceService.ts` (23K LOC)
- `virtualSeoExplorerService.ts` (41K LOC)
- `pageSeoOverrideV3Service.ts` (20K LOC), `pagesMetadataService.ts` (27K LOC)
- `linkGraphService.ts` (29K LOC)

#### Auth Sub-module (`src/server/services/auth/core/` — 13 items)
- `tokens.ts`, `session.ts`, `passwords.ts`, `webauthn.ts`, `emailVerification.ts`, `adapters.ts`, `legacy.ts`

#### Chatbot Sub-module (`src/server/services/chatbot/` — 12 items)
- `chatbotService.ts` (11K LOC), `contextProvider.ts` (28K LOC), `newsDraftParser.ts`, `promptBuilder.ts` (16K LOC), `providerClient.ts`, `tenantIntegration.ts`, `types.ts`

#### Agent Platform (`src/server/services/agent-platform/` — 6 items)
- `catalog.ts` (18K LOC), `orchestrator.ts` (24K LOC), `memoryStore.ts` (9K LOC), `llmClient.ts` (8.5K LOC)

#### Tenant/Billing/Compliance/Platform/Infrastructure/Integration/Frontend
- `src/server/services/tenant/`: provisioning, clone, suspension, offboarding.
- `src/server/services/billing/`: dunning, invoice, planLifecycle, stripe, usageMeter.
- `src/server/services/compliance/`: auditTrail, consentManagement, dataResidency, gdprErasure, gdprExport, medicalRecordIsolation.
- `src/server/services/platform/`: backupRestore, fleetHealth, incidentResponse, migrationOrchestration, updatePropagation.
- `src/server/services/infrastructure/`: cacheIsolation, cdnEdgeConfig, dnsDomain, rateLimiting, storageIsolation.
- `src/server/services/integration/`: apiKeyManagement, openApiSpec, thirdPartyIntegration, webhookManagement.
- `src/server/services/frontend/`: navigationBuilder, pageComposer, tenantI18n, whiteLabel.
- `src/server/services/base/`: Base service utilities.

### Repositories (`src/server/repositories/` — 61 items)

- `baseRepository.ts`, `createTenantScopedRepository.ts` (8K LOC), `index.ts` (barrel).
- `airports.repository.ts`, `authSecurity.repository.ts` (26K LOC), `authWebauthn.repository.ts` (8K LOC)
- `booking.repository.ts`, `chatbot.repository.ts`, `citations.repository.ts`, `clinicMetadata.repository.ts`, `clinicNap.repository.ts`
- `contactMessages.repository.ts` (8K LOC), `contentLocations.repository.ts`
- `currencyPreferences.repository.ts`, `exchangeRateSettings.repository.ts`, `exchangeRates.repository.ts`
- `faqs.repository.ts`, `founderPhotos.repository.ts`, `frontendModuleConfigs.repository.ts`
- `fxDailySnapshots.repository.ts`, `fxRevisions.repository.ts`
- `gallerySections.repository.ts`, `health.repository.ts`
- `keywordClusters.repository.ts`, `moduleRegistry.repository.ts`
- `news.repository.ts` (9K LOC), `partners.repository.ts`
- `patient.repository.ts` (13K LOC), `patientContent.repository.ts`
- `priceCatalog.repository.ts` (46K LOC), `priceListRepository.ts` (8K LOC)
- `procedureCategories.repository.ts`, `procedureDoctorPrices.repository.ts` (23K LOC), `procedureFaqs.repository.ts`, `procedureMedia.repository.ts` (11K LOC), `procedureRecoveryInfo.repository.ts`, `procedureTreatments.repository.ts`
- `procedures.repository.ts` (75K LOC), `profilesMedia.repository.ts`
- `redirects.repository.ts` (16K LOC), `reorderableEntity.ts`
- `reviewAutomation.repository.ts`, `seoBulkOperations.repository.ts` (9K LOC), `seoCombinations.repository.ts`, `seoCommandCenter.repository.ts` (9K LOC), `seoContentAudit.repository.ts` (15K LOC), `seoIndexStatus.repository.ts`, `seoLinkIssues.repository.ts`
- `services.repository.ts` (7K LOC), `slugCheck.repository.ts`, `specialties.repository.ts`
- `staff.repository.ts` (22K LOC), `testimonials.repository.ts`
- `travelLogistics.repository.ts`, `user.repository.ts` (19K LOC)

### Validators (`src/server/validators/` — 20 items)

- `auth.ts`, `booking.ts` + `booking.test.ts`, `news.ts` + `news.test.ts`, `patient.ts`, `procedures.ts` (19K LOC)
- `security.ts` (7K LOC) + `security.test.ts`: Centralized security validators (prompt injection, XSS, HTML sanitization, date/time schemas).
- `currencyPreference.ts`, `exchangeRateSettings.ts`, `exchangeRates.ts`
- `procedureDoctorPrices.ts` + `procedureDoctorPrices.test.ts`, `contactMessages.ts` + `contactMessages.test.ts`
- `services.ts`, `staff.ts`
- `__tests__/`: Validator tests.

### Security (`src/server/security/` — 24 items)

- `waf.ts` (37K LOC), `passwordPolicy.ts` (9K LOC), `auditSanitizer.ts`, `totp.ts` (4K LOC)
- `passwordHasher.ts`, `encryption.ts`, `emailValidation.ts`, `captcha.ts` (5K LOC)
- `jwtSecret.ts` (3.5K LOC), `authEnv.ts`, `startupConfigValidation.ts`
- `rbac.ts` (18K LOC), `rbac.middleware.ts` (7K LOC): Role-based access control.
- `leakScanner.ts`: Secret leak scanner.
- `securityEventAggregator.ts` (15K LOC): Security event aggregation and reporting.
- `__tests__/`: Security tests (9 items).

### Integrations (`src/server/integrations/`)

- `google-maps/`: Google Maps integration for location services.
- `google-search-console/`: Google Search Console integration.
- `crux/`: CrUX API integration for Core Web Vitals data.

### Utils (`src/server/utils/` — 6 items)

- `distributedRateLimit.ts` (13K LOC): Distributed rate limiting.
- `queryBuilder.ts`: Query builder utility.
- `rateLimit.ts` (12K LOC): Rate limiting utilities (sliding window).
- `safeError.ts`: Safe error handling.
- `validationResponses.ts`: Consistent validation error response formatting.
- `withLogging.ts`: Request logging wrapper.

### Context (`src/server/context/` — 11 items)

- `tenantContext.ts` (12K LOC): AsyncLocalStorage tenant context.
- `tenantResolver.ts` (7K LOC): Tenant resolution.
- `tenantDiContainer.ts` (7K LOC): Tenant DI container.
- `tenantScope.ts`: Tenant scope utilities.
- `withTenantRequest.ts` (4K LOC): Tenant request wrapper.
- `getCurrentTenant.ts` (3.3K LOC): Current tenant accessor.
- `index.ts`: Barrel export.
- `__tests__/`: Context tests (4 items).

### Orchestrator (`src/server/orchestrator/`)

- `adaptive-retry.ts`: Adaptive retry logic.
- `adaptive-sla.ts`: Adaptive SLA management.
- `circuit-breaker.ts`: Circuit breaker pattern.
- `__tests__/`: Orchestrator tests.

### Events (`src/server/events/`)

- `eventBus.ts` (4K LOC): Typed event bus for plugin hooks.

### Observability (`src/server/observability/`)

- `latency-profiler.ts` (3K LOC): Latency profiler.
- `priceListObservability.ts` (15K LOC): Price list observability.
- `__tests__/`: Observability tests.

### Compliance (`src/server/compliance/`)

- `gdpr-retention-policy.ts` (5.4K LOC): GDPR retention policy.
- `__tests__/`: Compliance tests.

### Cache (`src/server/cache/`)

- `task-result-cache.ts` (2.3K LOC): Task result cache.
- `__tests__/`: Cache tests.

### Rollout (`src/server/rollout/`)

- `cennikOrchestratorRollout.ts` (11K LOC): Price list rollout controller.
- `__tests__/`: Rollout tests.

### OpenAPI (`src/server/openapi/`)

- `generateSpec.ts` (15K LOC): OpenAPI spec generation.

### DTO (`src/server/dto/`)

- `bookings.dto.ts`, `common.ts`, `news.dto.ts`, `patients.dto.ts`, `procedures.dto.ts`, `services.dto.ts`, `staff.dto.ts`.

### AI Governance (`src/server/ai/`)

- `governance/`: AI governance module.

### Config (`src/server/config/`)

- `env.ts` (14K LOC): Zod environment validation.
- `orchestrator-limits.ts` (1.7K LOC): Orchestrator rate limits.

## Feature Modules (`src/features/` — 24 modules, 1035 items)

| Feature          | Path                             | Contents                                              |
| ---------------- | -------------------------------- | ----------------------------------------------------- |
| admin            | `src/features/admin/`            | components (476), shell (15), hooks, services, types   |
| agent-platform   | `src/features/agent-platform/`   | types, validation                                      |
| auth             | `src/features/auth/`             | api, components (4), services, types, validation       |
| background       | `src/features/background/`       | components (5), types                                  |
| chatbot          | `src/features/chatbot/`          | components, config (2), types                          |
| content          | `src/features/content/`          | services (2), types (7), validation (6)               |
| core             | `src/features/core/`             | components (151)                                       |
| currency         | `src/features/currency/`         | components (2), config, services (2), types, utils (3) |
| footer           | `src/features/footer/`           | components (3), types                                  |
| header           | `src/features/header/`           | components (4), services, types                        |
| layout           | `src/features/layout/`           | components (7), types                                  |
| medical-travel   | `src/features/medical-travel/`   | hooks, types                                           |
| medieval-travel  | `src/features/medieval-travel/`  | types, validation, services                            |
| metadata         | `src/features/metadata/`         | components, services (5), types                        |
| navigation       | `src/features/navigation/`       | components (7), hooks (2), services (2), types         |
| news             | `src/features/news/`             | seo-utils, types, validation                           |
| plugins          | `src/features/plugins/`          | types                                                  |
| price-management | `src/features/price-management/` | types, validation                                      |
| pricing          | `src/features/pricing/`          | components (48), config (2), hooks, services (2), stores, types (2), utils, validation (2) |
| procedures       | `src/features/procedures/`       | aiOrchestration (11), api, components (22), config (4), hooks, integration (8), mocks, procedureManagerModal (4), services (4), types (4), utils, validation (5), faqModule, faqSnippets |
| seo              | `src/features/seo/`              | components (14), services (12), types (3), validation (2) |
| staff            | `src/features/staff/`            | components (6), config, hooks (2), presentation (9), types |
| three-d          | `src/features/three-d/`          | AdaptiveQualityContext, adaptiveQuality, components (6), config, core (2), hooks, shaders, types |
| _TEMPLATE        | `src/features/_TEMPLATE/`        | Feature module template                                |

## State Management

### Zustand Stores (`src/stores/` — 8 items)

- `cennikFiltersStore.ts`: Price list filter state.
- `cennikLiveStore.ts`: Live SSE state for price list.
- `cennikUiStore.ts`: Price list UI state.
- `cennikViewPreferencesStore.ts`: Price list view preferences.
- `currencyStore.ts`: Currency state (23K LOC).
- `visualStylesStore.ts`: Visual style preferences (19K LOC).
- `index.ts`: Barrel export.
- `__tests__/`: Store tests.

### React Contexts (`src/contexts/` — 5 items)

- `CookieConsentContext.tsx`: GDPR cookie consent state.
- `LoadingOverlayContext.tsx`: Global loading overlay control.
- `LocaleContext.tsx`: Current locale state.
- `ThemeConfigContext.tsx`: Theme configuration.

### Custom Hooks (`src/hooks/` — 60+ hooks)

Key hooks:

- `useApi.ts`, `useContactForm.tsx`, `useGallery.ts`, `useNews.ts`, `useModal.ts`
- `useDoctorPricing.ts`, `useExchangeRates.ts`, `useExchangeRatesPhase5.ts` (19K LOC)
- `useMultiCurrencyPrices.ts` (12K LOC), `useOptimizedCurrency.ts`, `usePriceListSSE.ts`
- `usePriceListServerData.ts` (10K LOC), `usePricingDoctorsServerData.ts`
- `usePersistedExpandedKeys.ts`, `usePersistedPriceListView.ts`, `usePricelistAnimations.ts`
- `useAdaptivePerformance.ts`, `useHardwareCapabilities.ts`, `useOptimizedScroll.ts`
- `useCarouselDrag.ts`, `useFocusTrap.ts`, `useKeyboardNavigation.ts`
- `useIntersectionObserver.ts`, `useReducedMotion.ts`, `useResponsive.ts`
- `useSpecialties.ts`, `useTranslatedContent.ts`, `useViewTransitions.ts`
- `useDebouncedValue.ts`, `useOptimisticMutation.ts`, `useSessionCache.ts`
- `useGalleryNavigation.ts`, `useGallerySections.ts`, `useGalleryPerformance.ts`
- `useNavigationScroll.ts` (11K LOC), `useSectionBackground.ts`, `usePageLoad.ts` (18K LOC)
- `useVisualStyles.ts`, `useProcedureFiltering.tsx`
- `useBranding.ts`, `useFrontendModuleRegistry.ts`, `useDataFetching.ts`
- `useCorrelation.ts`, `useFounderPhotos.ts`, `useGpuObservability.ts`
- `useIntroAnimations.ts`, `useLiveRefresh.ts`, `useManagedSubcategories.ts`
- `useObservabilityData.ts` (12K LOC), `useOptimizedState.ts`, `usePriceWorker.ts`
- `useServerSideSearch.ts`, `useVideoOptimizations.ts`, `useAdminApi.ts`
- `usePerformanceMeasure` (in `src/lib/performance/`)

## Client Services (`src/services/` — 97 items)

### Multi-Tenant DI Service Layer

- `src/services/base/`: BaseService, BaseServiceContext, ServiceError, contextFactory, requirePermission.
- `src/services/container/`: Service container, registration, tokens.
- `src/services/events/`: EventPublisher, eventMap, types.
- `src/services/shared/`: AuditService, CacheService, UnitOfWork, pagination, txContext.
- `src/services/interfaces/`: 12 service interfaces.
- `src/services/auth/`: AuthenticationService + interfaces.
- `src/services/booking/`: BookingService + registration + schemas.
- `src/services/contact/`: ContactService + registration + schemas.
- `src/services/news/`: NewsService + registration + schemas.
- `src/services/patient/`: PatientService + registration + schemas.
- `src/services/procedure/`: ProcedureService + registration + schemas.
- `src/services/staff/`: StaffService + registration + schemas.
- `src/services/billing/`: BillingService + registration.
- `src/services/pricing/`: PricingService + strategies + interfaces.
- `src/services/seo/`: SEOService + builders + config + interfaces.
- `src/services/notifications/`: NotificationService + channels + templates + preferences.
- `src/services/public/`: Public staff API.

### Legacy Client API

- `src/services/api.ts`: Base API client utilities (15K LOC).
- `src/services/adminApi.ts` / `adminApi/`: Admin API service layer (12 items).
- `src/services/publicApiClient.ts`: Public API client.
- `src/services/galleryApi.ts`: Gallery API service layer.

## Database Migration Scripts

- `drizzle/` - Canonical executable Drizzle migrations and journal metadata.
- `db/migrations/README.md` - Migration governance, release gates, cutover, and rollback process.
- `db/migrations/rollbacks/` - Rollback SQL keyed by the latest Drizzle migration tag.
- `scripts/lint-migration-governance.ts` - Enforces migration naming, rollback presence, and no runtime DDL in app code.
- `scripts/rehearse-migration-rollback.ts` - Executes and verifies the latest rollback rehearsal against a target database.

- `scripts/add-procedure-seo-columns.sql`: Adds 11 SEO columns to procedures table (meta_title, meta_description, og_title, og_description, canonical_url, focus_keywords, schema_markup, seo_score, last_seo_check, slug, image_alt).
- `scripts/add-staff-seo-columns.sql`: Adds 12 SEO columns to staff table (includes slug field).
- `scripts/add-patient-content-table.sql`: Creates patient_content table with indexes.
- `scripts/add-location-tables.sql`: Creates location-based SEO tables (locations, content_locations, location_faqs, location_testimonials).
- `scripts/add-ai-content-queue.sql`: Creates AI content generation queue tables.
- `scripts/add-price-catalog-tables.sql`: Creates dedicated price catalog tables and backfills them from procedures plus legacy doctor overrides.
- `scripts/add-doctor-procedure-pricing.sql`: Creates doctor-specific procedure pricing overrides with `(staff_id, procedure_id)` uniqueness.
- `scripts/validate-drizzle-migration.ts`: Validates Drizzle schema against database.
- `scripts/fix-procedure-deletion.js`: Fixes procedure deletion cascading issues.
- `scripts/migrate-media-to-blob.js`: Migrates media storage to blob format.
- `scripts/export-seed-data.js`: Exports seed data for development.
- `scripts/sync-znany-lekarz.js`: Syncs data with Znany Lekarz platform.

## Web Workers (`src/workers/` — 3 items)

- `src/workers/photoGridRows.worker.ts`: Web Worker for photo grid layout calculations.
- `src/workers/imageProcessingWorker.ts`: Web Worker for image processing (5.3K LOC).
- `src/workers/priceCalculation.worker.ts`: Web Worker for price calculations (7K LOC).

## App-Level Components (`src/app/components/`)

- `src/app/components/AnalyticsTracker.tsx`: Analytics tracking component.

## Marketing Routes (`src/app/[locale]/(marketing)/` — 144 items)

The marketing route group contains all public-facing pages with the glassmorphism design system.

### File Structure

```
src/app/[locale]/(marketing)/
├── layout.tsx              # Marketing shell with transparent header
├── layout-optimized.tsx    # Optimized layout variant
├── page.tsx               # Home page with dynamic imports
├── _shell.tsx             # Footer and shell wrapper
├── MarketingShellDeferred.tsx # Deferred shell
├── @modal/                # Parallel route for modals
│   └── (.)zabiegi/
│       └── [slug]/
│           └── page.tsx   # Procedure modal
├── zabiegi/               # Procedures (Polish)
│   ├── page.tsx
│   └── [slug]/
│       ├── page.tsx
│       └── [location]/    # Location-based SEO pages
│           └── page.tsx
├── procedures/            # Procedures (English)
├── zespol/                # Team/Staff (Polish)
│   ├── page.tsx
│   └── [slug]/
├── staff/                 # Staff (English)
├── team/                  # Team alias
├── aktualnosci/           # News (Polish)
│   ├── page.tsx
│   └── [slug]/
├── news/                  # News (English)
├── blog/                  # Blog alias
├── dla-pacjentow/         # Patient info (Polish)
│   ├── page.tsx
│   └── [slug]/
├── patients/              # Patients (English)
├── cennik/                # Pricing
│   └── page.tsx
├── galeria/               # Gallery
│   └── page.tsx
├── kontakt/               # Contact (Polish)
│   └── page.tsx
├── contact/               # Contact (English)
├── konsultacja/           # Consultation (14 items)
├── konsultacje/           # Consultations
├── nasze-centrum/         # Our center
├── services/              # Services listing
├── locations/             # Location pages (4 items)
├── medical-travel/        # Medical travel wizard
├── polityka-prywatnosci/  # Privacy policy
├── polityka-cookies/      # Cookie policy
├── regulamin/             # Terms of service
├── antigravity-test/      # Performance testing
├── plastic-surgery-usa-patients/        # US satellite
├── plastic-surgery-uk-patients/         # UK satellite
├── plastic-surgery-germany-patients/    # DE satellite
└── international-plastic-surgery-poland/ # Intl hub
```

### Country Markets Routes (`src/app/(country-markets)/`)

International SEO satellite pages at root level (outside locale scope):

```
src/app/(country-markets)/
├── _shared/                                     # Shared components
├── breast-augmentation/                         # Procedure hubs
├── facelift/
├── liposuction/
├── rhinoplasty/
├── tummy-tuck/
├── germany/                                     # Country hubs
├── uk/
├── usa/
├── international/
├── poland/
├── germany-vs-poland-plastic-surgery-cost/      # Comparison articles
├── uk-vs-poland-breast-augmentation/
├── usa-vs-europe-facelift-cost/
└── is-plastic-surgery-in-poland-safe/           # Trust content
```

### Marketing Page Implementation

```tsx
// src/app/[locale]/(marketing)/page.tsx
import type { Metadata } from 'next';
import dynamic from 'next/dynamic';
import Hero from '@/components/Hero';
import DeferredHomeSections from '@/components/DeferredHomeSections';

// Dynamic imports for code splitting
const AboutSection = dynamic(() => import('@/components/AboutSection'));
const FeaturedGallery = dynamic(() => import('@/components/FeaturedGallery'));
const Partners = dynamic(() => import('@/components/Partners'));

export async function generateMetadata({ params }): Promise<Metadata> {
    const { locale } = await params;
    return generatePageMetadata({
        /* ... */
    });
}

export default function HomePage() {
    return (
        <>
            <Hero /> {/* Static - critical */}
            <FeaturedGallery /> {/* Dynamic - SSR */}
            <AboutSection /> {/* Dynamic - SSR */}
            <DeferredHomeSections /> {/* Client deferred */}
            <Partners /> {/* Dynamic - SSR */}
        </>
    );
}
```

### Marketing Layout Structure

```tsx
// src/app/[locale]/(marketing)/layout.tsx
export default async function MarketingLayout({
    children,
    modal, // Parallel route slot
}: {
    children: React.ReactNode;
    modal: React.ReactNode;
}) {
    return (
        <div className="min-h-screen bg-transparent">
            <SafePremiumBackground />
            <LandingHeader />
            <main id="main-content">
                <PageTransitionOrchestrator>{children}</PageTransitionOrchestrator>
            </main>
            {modal} {/* Modal parallel route */}
            <MarketingShell year={currentYear} />
        </div>
    );
}
```

### Key Marketing Components

| Component                  | File                                                   | Type   | Purpose                          |
| -------------------------- | ------------------------------------------------------ | ------ | -------------------------------- |
| LandingHeader              | `src/components/LandingHeader.tsx`                     | Client | Transparent scroll-aware header  |
| SafePremiumBackground      | `src/components/SafePremiumBackground.tsx`             | Client | 3D background with fallback      |
| Hero                       | `src/components/Hero.tsx`                              | Client | Hero section with animations     |
| Partners                   | `src/components/Partners.tsx`                          | Client | Partner logos with glassmorphism |
| DeferredHomeSections       | `src/components/DeferredHomeSections.tsx`              | Client | Below-fold lazy loader           |
| PageTransitionOrchestrator | `src/components/motion/PageTransitionOrchestrator.tsx` | Client | Page transition animations       |

### Location-Based Pages

- `src/app/[locale]/(marketing)/zabiegi/[slug]/[location]/page.tsx` - Procedure-location intersection pages
    - Dynamic landing pages for procedure + location combinations
    - Full Schema.org markup with speakable properties
    - AI-generated location-specific content
    - Voice search optimized

### International Patient Pages (Medical Tourism)

**Satellite Pages (Country-Specific Landing Pages):**

| Route                                   | File                                                                         | Target Market         |
| --------------------------------------- | ---------------------------------------------------------------------------- | --------------------- |
| `/plastic-surgery-usa-patients`         | `src/app/[locale]/(marketing)/plastic-surgery-usa-patients/page.tsx`         | American patients     |
| `/plastic-surgery-uk-patients`          | `src/app/[locale]/(marketing)/plastic-surgery-uk-patients/page.tsx`          | British patients      |
| `/plastic-surgery-germany-patients`     | `src/app/[locale]/(marketing)/plastic-surgery-germany-patients/page.tsx`     | German patients       |
| `/international-plastic-surgery-poland` | `src/app/[locale]/(marketing)/international-plastic-surgery-poland/page.tsx` | General international |

**Components (`src/components/international/`):**

| Component                      | File                               | Purpose                                 |
| ------------------------------ | ---------------------------------- | --------------------------------------- |
| `SatellitePageClient`          | `SatellitePageClient.tsx`          | Main client wrapper for satellite pages |
| `InternationalHero`            | `InternationalHero.tsx`            | Hero section with country targeting     |
| `WhyPolandSection`             | `WhyPolandSection.tsx`             | Value proposition for medical tourism   |
| `PricingComparison`            | `PricingComparison.tsx`            | Price comparison by country             |
| `PatientJourneySection`        | `PatientJourneySection.tsx`        | Step-by-step patient journey            |
| `AccommodationRecoverySection` | `AccommodationRecoverySection.tsx` | Stay and recovery information           |
| `InternationalFAQSection`      | `InternationalFAQSection.tsx`      | Country-specific FAQs                   |
| `PillarPageClient`             | `PillarPageClient.tsx`             | Wrapper for pillar content pages        |

**Data (`src/components/international/internationalData.ts`):**

- `CLINIC_INFO` - Clinic metadata (address, airports, languages, certifications)
- `PROCEDURES` - Procedure pricing and recovery info by currency (PLN, EUR, GBP, USD)
- `COUNTRY_CONFIG` - Country-specific configuration (US, UK, DE)
- `USA_FAQS`, `UK_FAQS`, `GERMANY_FAQS` - Country-specific FAQ content
- `RECOVERY_TIMELINE` - Standard recovery phases

## API Routes (`src/app/api/` — 743 items, 67 endpoint groups)

### Core API Groups

- `src/app/api/admin/`: Admin endpoints (114 items — airports, cache, citations, clinic-metadata, clinic-nap, exchange-rates, faqs, frontend-modules, fx, gbp, keyword-clusters, media, module-registry, page-seo, plugins, procedure-faqs, procedure-recovery-info, procedures, redirects, review-automation, security, seo-command-center (41), seo-command-center-v3 (11), seo-governance, seo-quality-scoring, sitemap-intelligence, tenant, tenant-branding, theme (8), travel-logistics, virtual-seo-explorer).
- `src/app/api/ai/`: AI endpoints (17 items — agents, analytics-report, fill-form, fill-form-multilingual, form-schemas, generate-location-content, huggingface, local-seo-assist, location-geo-assist, nap-autofill, observability-summary, procedure-content-generator, schemas).
- `src/app/api/ai-governance/`: AI governance endpoints (3 items).
- `src/app/api/auth/`: Auth endpoints (29 items — 2fa, audit-logs, email-verification, login, logout, me, password, refresh, register, users, webauthn).
- `src/app/api/billing/`: Billing endpoints (2 items).
- `src/app/api/bookings/`: Booking endpoints (8 items).
- `src/app/api/branding/`: Branding endpoints (2 items).
- `src/app/api/chatbot/`: Chatbot endpoints (6 items).
- `src/app/api/consent/`: Consent endpoints.
- `src/app/api/contact/`: Contact endpoints.
- `src/app/api/contact-info/`: Contact info endpoints.
- `src/app/api/content-locations/`: Content location endpoints (5 items).
- `src/app/api/cron/`: Cron job endpoints (3 items).
- `src/app/api/dashboard/`: Dashboard endpoints (9 items).
- `src/app/api/data/`: Data endpoints (3 items).
- `src/app/api/documents/`: Document endpoints.
- `src/app/api/exchange-rates/`: Exchange rate endpoints (4 items).
- `src/app/api/founder-photos/`: Founder photo endpoints (5 items).
- `src/app/api/frontend-modules/`: Frontend module endpoints.
- `src/app/api/fx/`: FX endpoints (2 items).
- `src/app/api/gallery-sections/`: Gallery section endpoints (12 items).
- `src/app/api/health/`: Health check endpoints (2 items).
- `src/app/api/images/`: Image endpoints (6 items).
- `src/app/api/internal/`: Internal endpoints.
- `src/app/api/link-graph/`: Link graph endpoints (4 items).
- `src/app/api/local-seo/`: Local SEO endpoints (6 items).
- `src/app/api/locations/`: Location endpoints (6 items).
- `src/app/api/medieval-travel/`: Medieval travel endpoints (7 items).
- `src/app/api/news/`: News endpoints (3 items).
- `src/app/api/og/`: OpenGraph endpoints.
- `src/app/api/optimize-image/`: Image optimization endpoints.
- `src/app/api/partners/`: Partner endpoints (3 items).
- `src/app/api/patient-content/`: Patient content endpoints (4 items).
- `src/app/api/patients/`: Patient endpoints (8 items).
- `src/app/api/performance-metrics/`: Performance metric endpoints.
- `src/app/api/price-catalog/`: Price catalog endpoints.
- `src/app/api/price-management/`: Price management endpoints (9 items).
- `src/app/api/prices/`: Price endpoints (2 items).
- `src/app/api/privacy/`: Privacy endpoints.
- `src/app/api/procedure-categories/`: Procedure category endpoints (6 items).
- `src/app/api/procedures/`: Procedure endpoints (39 items).
- `src/app/api/profiles-media/`: Profile media endpoints (5 items).
- `src/app/api/section-backgrounds/`: Section background endpoints (2 items).
- `src/app/api/security/`: Security endpoints.
- `src/app/api/seo/`: SEO endpoints.
- `src/app/api/seo-combinations/`: SEO combination endpoints (3 items).
- `src/app/api/services/`: Service endpoints (4 items).
- `src/app/api/sitemap/`: Sitemap endpoints (5 items).
- `src/app/api/specialties/`: Specialty endpoints (4 items).
- `src/app/api/staff/`: Staff endpoints (15 items).
- `src/app/api/telemetry/`: Telemetry endpoints.
- `src/app/api/tenant/`: Tenant endpoints.
- `src/app/api/testimonials/`: Testimonial endpoints (9 items).
- `src/app/api/theme/`: Theme endpoints (3 items).
- `src/app/api/translations/`: Translation endpoints (9 items).
- `src/app/api/unsubscribe/`: Unsubscribe endpoints.
- `src/app/api/url-translations/`: URL translation endpoints (2 items).
- `src/app/api/user/`: User endpoints.
- `src/app/api/v1/`: Versioned API v1 (13 items — bookings, health, news, openapi, patients, procedures, services, staff, themes).
- `src/app/api/visits/`: Visit tracking endpoints (2 items).

### Location-Based SEO APIs

- `src/app/api/locations/route.ts` - Location CRUD (GET/POST)
- `src/app/api/locations/[slug]/route.ts` - Single location operations (GET/PUT/DELETE)
- `src/app/api/content-locations/route.ts` - Content-location mappings
- `src/app/api/ai/generate-location-content/route.ts` - AI content generation
- `src/app/api/sitemap/procedures/route.ts` - Updated to include location URLs

### Pricing & Currency APIs

- `src/app/api/procedures/price-list/route.ts` - Public procedure pricing list (PLN base data + formatted display)
- `src/app/api/exchange-rates/route.ts` - PLN base exchange rates for EUR/USD (public GET, admin PUT)
- `src/app/api/exchange-rates/settings/route.ts` - Margin/rounding settings for commercial FX display (GET, admin PUT)
- `src/app/api/user/preferences/currency/route.ts` - User/visitor preferred display currency endpoint

## Database Schema (`src/db/schema.ts`)

### Location-Based Tables

- `locations` - Geographic entities with SEO metadata
- `content_locations` - Content-location junction table
- `location_faqs` - Location-specific FAQ content
- `location_testimonials` - Regional patient testimonials
- `ai_content_queue` - AI generation job queue
- `indexation_status` - Google index monitoring
- `duplicate_content_groups` - Duplicate detection storage

**Enums Added:**

- `location_type_enum` - city, region, country, metro_area, district
- `content_entity_type_enum` - procedure, staff, news, patient_content, service
- `ai_content_status_enum` - pending, generating, review_required, approved, published, rejected

### Pricing Tables

- `price_catalog_entries` - Dedicated default pricing records for procedures
    - Fields: `procedure_id`, `base_price_pln`, `currency`, `is_active`, `valid_from`, `valid_until`
- `price_catalog_doctor_overrides` - Doctor-specific pricing overrides
    - Fields: `doctor_id`, `procedure_id`, `override_price_pln`, `notes`, `created_at`, `updated_at`
    - Unique constraint on `(doctor_id, procedure_id)`
- `doctor_procedure_prices` - Legacy mirrored override table (backward compatibility)
- `exchange_rates` - Currency exchange rates with PLN as base
    - Fields: `currency_code`, `rate`, `updated_at`
- `exchange_rate_settings` - Commercial FX display settings
    - Fields: `currency_code`, `margin_percentage`, `rounding_precision`, `updated_at`

### Patient Content Tables

- `patient_content` - Patient-facing content (guides, preparation, FAQ, resources)
    - Fields: `content_type` (guide, preparation, faq, resource), `category`, `icon_name`, `file_url`, `download_count`, `seo_score`, `is_published`, `published_at`, `order_index`
    - Supports multi-language translations via `content_translations` table
- `content_translations` - Multi-language content storage

### SEO-Enhanced Tables

- `procedures` - Extended with 11 SEO columns:
    - `meta_title`, `meta_description`, `og_title`, `og_description`, `canonical_url`
    - `focus_keywords`, `schema_markup`, `image_alt`, `slug`
    - `seo_score`, `last_seo_check`
- `staff` - Extended with 12 SEO columns (includes slug field for physician profiles)

## Admin Routes (`src/app/[locale]/(admin)/` — 23 items)

- `src/app/[locale]/(admin)/admin/`: Admin dashboard (20 items — chatbot, contact-messages, dashboard, founder-photos, gallery-sections, news, patient-content, patients, plugins, procedures, seo-command-center, seo-governance, seo-quality-scoring, sitemap-intelligence, staff, testimonials, theme, virtual-seo-explorer, etc.).
- `src/app/[locale]/(admin)/dashboard/`: Dashboard overview.
- `src/app/[locale]/(admin)/login/`: Admin login.
- `src/app/[locale]/(admin)/layout.tsx`: Admin layout.

### Admin Observability Routes (`src/app/admin/observability/` — 7 items)

- `overview/`: Observability overview.
- `vitals/`: Core Web Vitals dashboard.
- `traces/`: Trace viewer.
- `budgets/`: Performance budget monitoring.
- `gpu/`: GPU metrics.
- `react/`: React performance metrics.
- `assets/`: Asset manifest viewer.

### Admin Login (`src/app/admin/login/`)

- `src/app/admin/login/page.tsx`: Standalone admin login page.

### Admin Components (`src/features/admin/` — 492 items)

- `src/features/admin/components/`: 476 admin UI components.
- `src/features/admin/shell/`: 15 shell/layout components.
- `src/features/admin/hooks/`: Admin hooks.
- `src/features/admin/services/`: Admin services.
- `src/features/admin/types/`: Admin types.
- `src/features/admin/index.ts`: Admin barrel export.

**Key Admin Components (in `src/components/admin/`):**

| Component                          | Purpose                                                   |
| ---------------------------------- | --------------------------------------------------------- |
| `AdminDashboard.tsx`               | Main admin dashboard shell                                |
| `AdminLogin.tsx`                   | Admin login page                                          |
| `Dashboard.tsx`                    | Dashboard content                                         |
| `AccountSettings.tsx`              | Admin account settings                                    |
| `AdminSessionManager.tsx`          | Session overview and termination                          |
| `AdminUsersManager.tsx`            | User management with audit trail                          |
| `BookingManager.tsx`               | Booking CRUD and calendar                                 |
| `StaffManager.tsx`                 | Staff profile management                                  |
| `StaffCalendarModal.tsx`           | Staff calendar modal                                      |
| `StaffCertificationsManager.tsx`   | Staff certifications management                           |
| `ProceduresManager.tsx`            | Procedures CRUD                                           |
| `ProcedureEditor.tsx`              | Procedure editing form                                    |
| `ProcedureSeoFields.tsx`           | SEO management for procedures with Polish transliteration |
| `ProcedureCategorySelect.tsx`      | Procedure category selector                               |
| `ProcedureNameSelect.tsx`          | Procedure name selector                                   |
| `ProcedurePricingConfigEditor.tsx` | Procedure pricing configuration                           |
| `StaffSeoFields.tsx`               | SEO management for staff with Physician schema            |
| `PatientsManager.tsx`              | Patient records management                                |
| `PriceManager.tsx`                 | Legacy price manager                                      |
| `PriceManagerUnified.tsx`          | Unified price catalog manager                             |
| `DoctorPriceOverridesManager.tsx`  | Doctor-specific price overrides                           |
| `PatientContentManager.tsx`        | Patient content management                                |
| `NewsManager.tsx`                  | News CRUD                                                 |
| `news-editor/`                     | Block-based news editor directory                         |
| `TestimonialsManager.tsx`          | Testimonials management                                   |
| `GallerySectionsManager.tsx`       | Gallery sections management                               |
| `ImageManager.tsx`                 | Image management                                          |
| `ServiceManager.tsx`               | Services management                                       |
| `ChatbotManager.tsx`               | Chatbot configuration management                          |
| `ClientMessagesManager.tsx`        | Contact message management                                |
| `SectionBackgroundsManager.tsx`    | Section background configuration                          |
| `LocalSeoManager.tsx`              | Local SEO management                                      |
| `local-seo/`                       | Local SEO components directory                            |
| `SeoSentinel.tsx`                  | SEO validation sentinel component                         |
| `TranslationTabs.tsx`              | Multi-language translation tabs                           |
| `ProfilesMediaUploader.tsx`        | Entity media upload                                       |
| `AIFormFillButton.tsx`             | AI-powered form auto-fill                                 |
| `CategoryEditor.tsx`               | Category editing                                          |
| `SaveStatusBar.tsx`                | Save status indicator                                     |
| `AdminCacheNotice.tsx`             | Cache status notice                                       |
| `WebAnalyticsDashboard.tsx`        | Web analytics dashboard                                   |
| `BatchUploadProgressPanel.tsx`     | Batch upload progress display                             |
| `MedicalUploadProgress.tsx`        | Medical image upload progress                             |
| `price-manager/`                   | Price manager sub-components                              |

## Unit/Integration Tests

- `tests/`: Playwright E2E tests.
- `src/test/`: Test setup (setup.js, __mocks__).
- `src/tests/`: Feature tests (seo/).
- `src/components/__tests__/`: UI unit tests.
- `src/server/services/__tests__/`: Service layer tests.
- `src/server/controllers/__tests__/`: Controller tests.
- `src/server/repositories/__tests__/`: Repository tests.
- `src/server/validators/`: Inline test files (`*.test.ts`) for validation.
- `src/server/security/__tests__/`: Security tests (9 items).
- `src/server/context/__tests__/`: Context tests (4 items).
- `src/server/orchestrator/__tests__/`: Orchestrator tests.
- `src/server/observability/__tests__/`: Observability tests.
- `src/server/compliance/__tests__/`: Compliance tests.
- `src/server/cache/__tests__/`: Cache tests.
- `src/server/rollout/__tests__/`: Rollout tests.
- `src/lib/`: Inline test files for utilities (`*.test.ts`).
- `src/lib/__tests__/`: Lib unit tests (14 items).
- `src/hooks/__tests__/`: Hook tests (3 items).
- `src/stores/__tests__/`: Store tests.
- `src/config/__tests__/`: Config tests.
- `src/plugins/__tests__/`: Plugin tests.
- `src/features/procedures/__tests__/`: Procedure feature tests (4 items).
- `src/features/three-d/__tests__/`: 3D feature tests (2 items).
- `src/features/navigation/__tests__/`: Navigation tests (2 items).
- `src/features/metadata/__tests__/`: Metadata tests.
- `src/features/currency/__tests__/`: Currency tests.
- `src/features/_TEMPLATE/`: Feature module template (5 items).
- `src/utils/__tests__/`: Utils tests (2 items).
- `src/design-system/tokens/__tests__/`: Token tests.
- `src/design-system/theme/__tests__/`: Theme tests.
- `src/modules/theme/__tests__/`: Theme module tests (14 items).
- `alien-agents/__tests__/`: Agent decoupling + parallel execution tests.
- `alien-infrastructure/integration-test/__tests__/`: Integration test suite.
- `alien-memory/__tests__/`: Memory system tests.
- `alien-systems/__tests__/`: Systems tests.

---

## Global Brain — 31-System Mesh File Map

Modular architecture derived from `ALIEN.py`.
Each system maps to a specific file in the target directory structure.
149 sub-agents, 625 skills, 31 subsystems, 1192 total concurrent capacity.

### Orchestrator & Entry Point

`main.py` is the canonical repository entrypoint for the extracted subsystem mesh. It exposes System 21 summary and validation utilities directly, and delegates standalone multi-agent runtime execution to `ALIEN.py`.

| System | Name                            | File Path          |
| ------ | ------------------------------- | ------------------ |
| 21     | Final Polish Orchestrator       | `main.py`          |
| —      | Standalone Runtime Orchestrator | `ALIEN.py`           |

### `/core` — The Cognitive Engine (Systems 1, 2, 3, 6, 7)

| System | Name                           | File Path                   |
| ------ | ------------------------------ | --------------------------- |
| 1      | Secure Tool Action Wrapping    | `core/agent_core.py`        |
| 2      | Dynamic Skill Registry         | `core/reasoning_engine.py`  |
| 3      | Sub-Agent Orchestration Engine | `core/tool_orchestrator.py` |
| 6      | Standardized Prompt Templating | `core/reasoning_engine.py`  |
| 7      | Persistent Memory & Context    | `core/memory_system.py`     |
| —      | Shared Utilities & Constants   | `core/utils.py`             |
| —      | Output Evaluation & Refinement | `core/reflection_module.py` |

### `/growth` — The Revenue & Engagement Layer (Systems 9, 12, 13, 14, 15, 20)

| System | Name                               | File Path                      |
| ------ | ---------------------------------- | ------------------------------ |
| 9      | SEO Intelligence Engine            | `growth/seo_engine.py`         |
| 14     | Schema / Structured Data Injection | `growth/seo_engine.py`         |
| 15     | Internal Linking Optimizer         | `growth/seo_engine.py`         |
| 12     | Conversion Rate Optimization (CRO) | `growth/cro_system.py`         |
| 13     | Content Quality & E-E-A-T Engine   | `growth/cro_system.py`         |
| 20     | Trust Signal Generator             | `growth/cro_system.py`         |
| —      | User Modeling & Personalization    | `growth/personalization.py`    |
| —      | Interaction Analytics & Retention  | `growth/engagement_tracker.py` |

### `/polish` — The Premium Experience (Systems 11, 16, 17)

| System | Name                                | File Path                     |
| ------ | ----------------------------------- | ----------------------------- |
| 11     | UX Polish & Microinteraction Engine | `polish/brand_consistency.py` |
| 16     | Brand Consistency & Visual Identity | `polish/brand_consistency.py` |
| 17     | Accessibility (WCAG AAA)            | `polish/accessibility.py`     |
| —      | Frontend Component Integration      | `polish/ui_synergy.py`        |

### `/infrastructure` — The Operational Shield (Systems 4, 5, 8, 10, 18, 19)

| System | Name                                | File Path                              |
| ------ | ----------------------------------- | -------------------------------------- |
| 4      | Structured Operation Logging        | `infrastructure/analytics_intel.py`    |
| 5      | Validation Pipeline                 | `infrastructure/deployment_manager.py` |
| 8      | Security & Compliance Enforcement   | `infrastructure/security_layer.py`     |
| 10     | Core Web Vitals & Performance       | `infrastructure/performance.py`        |
| 18     | Real-time Monitoring & Alerts       | `infrastructure/monitoring_alerts.py`  |
| 19     | Cost Governance & Resource Tracking | `infrastructure/cost_governance.py`    |

### `/config` — Centralized Configuration

| File                 | Purpose                                    |
| -------------------- | ------------------------------------------ |
| `config/settings.py` | Global settings, feature flags, env config |
| `config/prompts/`    | Managed prompt templates & chains          |

## Python Runtime Layer (31-System Mesh)

**Master launcher:** `ALIEN.py` (renamed from `ALIEN_LangChain.py` on 2026-06-27)
**Entry point:** `main.py` (System 21 completion gate)
**Skills registry:** `skills/skills.json` (625 skills, 256D embeddings)
**Sub-agents:** 149 unique registered in `ALIEN.py`
**Max concurrent:** 8 per agent (total capacity: 1192 slots)
**Skill-to-system map:** `skills/skill-to-system-map.json` (626 mappings, 100% coverage)
**Allowed commands:** `skills/allowed_commands.json`

### Core Runtime Packages (`runtime/`)

- `runtime/agents/` — Core agents, specialists, subagents, registry (22 items)
- `runtime/bootstrap.py` — Runtime bootstrap (11K LOC)
- `runtime/configuration.py` — Runtime configuration (22K LOC)
- `runtime/dependency_graph.py` — Dependency graph (37K LOC)
- `runtime/events.py` — Event system (16K LOC)
- `runtime/tool_events.py` — Tool events (5K LOC)
- `runtime/interfaces.py` — Runtime interfaces (23K LOC)
- `runtime/orchestration/` — Parallel execution, DAG planning, task dispatch (10 items)
- `runtime/memory/` — Persistent memory, embeddings, PII redaction, governance (19 items)
- `runtime/validation/` — Validation pipeline, checks, provenance, reviewer (7 items)
- `runtime/collaboration/` — Blackboard, conflict bridge (5 items)
- `runtime/event_mesh/` — Event mesh, pub/sub (8 items)
- `runtime/consolidation/` — Memory consolidation (6 items)
- `runtime/evolution/` — Skill evolution tracker (5 items)
- `runtime/delegation/` — Task delegation (5 items)
- `runtime/execution/` — Execution engine (12 items)
- `runtime/monitoring/` — Runtime monitoring (4 items)
- `runtime/cache/` — Cache manager, strategies (3 items)
- `runtime/config/` — Runtime configuration (2 items)
- `runtime/health/` — Health checks (3 items)
- `runtime/kernel/` — Kernel core (6 items)
- `runtime/logging/` — Structured logging (2 items)
- `runtime/repository/` — Data repository (8 items)
- `runtime/deployment/` — Deployment manager (5 items)
- `runtime/performance/` — Performance optimizer (5 items)
- `runtime/cognition/` — Dependency graph, engine (7 items)
- `runtime/knowledge/` — Knowledge graph (8 items)
- `runtime/model_router/` — Model routing (8 items)
- `runtime/workflow/` — Workflow engine (9 items)
- `runtime/self_evolution/` — Self-evolution system (7 items)
- `runtime/seo/` — SEO runtime (5 items)
- `runtime/structured_data/` — Structured data (4 items)
- `runtime/ux/` — UX runtime (5 items)
- `runtime/cro/` — CRO runtime (5 items)

### Phase 4 Autonomous Learning Packages (2026-06-27)

- `runtime/synthesis/` (9 items) — ToolBlueprint → SynthesizedTool pipeline: ingestor, blueprint_builder, validator, compiler, registry, engine
- `runtime/playbooks/` (9 items) — WorkflowTemplate → Playbook → ExecutionDAG: assembler, validator, generator, router, dag_builder, executor, routing_enhancer
- `runtime/registration/` (5 items) — SynthesizedTool → SkillRegistration: adapter, writer, registrar
- `runtime/learning/` (5 items) — LearningPipeline: pipeline, triggers, feedback
- `runtime/phase4/` (4 items) — Phase4Config, Phase4Runtime, bootstrap factory
- `runtime/phase3/` (4 items) — Phase 3 runtime

### Intelligence & Polish Packages

- `growth/` — SEO engine, CRO system, personalization, engagement tracker
- `polish/` — Brand consistency, accessibility, UI synergy
- `infrastructure/` — Analytics, compliance, cost governance, monitoring, performance, security
- `core/` — Design token registry, engine outputs, utils
- `mesh/` — Provider adapters, subsystem descriptions

### SaaS Phase 8-9 Implementation Plan Documents

- `ai-config/docs/PHASE-8A-ORGANIZATION-BRANDING-CONFIG.md` — TenantConfig extraction, branding decoupling
- `ai-config/docs/PHASE-8B-MEDICAL-CONTENT-BUSINESS-DATA-MIGRATION.md` — Medical content, procedures, staff, pricing migration
- `ai-config/docs/PHASE-8C-NAVIGATION-ROUTING-SEO-CONFIGURATION.md` — Route slug config, nav builder, SEO bridge
- `ai-config/docs/PHASE-8D-CONFIGURATION-CONSOLIDATION-CLEANUP.md` — Config consolidation, dead code removal
- `ai-config/docs/PHASE-9A-API-ARCHITECTURE-STANDARDS.md` — API versioning, response envelope, error mapping
- `ai-config/docs/PHASE-9B-DTO-VALIDATION-LAYER.md` — DTO patterns, Zod validation, request/response typing
- `ai-config/docs/PHASE-9C-PAGINATION-FILTERING-API-DOCS.md` — Pagination, filtering, OpenAPI/Swagger docs

### Source Traceability

All systems originate from `ALIEN.py`. `main.py` is the canonical repo
entrypoint that binds the extracted System 21 validation layer back to the
standalone runtime.

| Monolith Section (Line Range) | Target Module          |
| ----------------------------- | ---------------------- |
| Lines 171–240 (SEO Engine)    | `growth/seo_engine.py` |
| Lines 334–380 (CRO System)    | `growth/cro_system.py` |
| Lines 385–425 (E-E-A-T)       | `growth/cro_system.py` |
| Lines 66–168 (Utils/Consts)   | `core/utils.py`        |
