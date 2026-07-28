# ALIEN Platform — SaaS Architecture Analysis & Master Codebase Strategy

**Date:** 2026-06-26 | **Scope:** Full-stack audit & migration roadmap  
**Current:** Single-clinic (Art Medical Center, Szczecin) | **Target:** Multi-tenant / multi-clinic SaaS platform  
**Approach:** Master codebase (`ALIEN Platform`) as the canonical template for generating independent client repositories

---

## Executive Summary

The current ALIEN codebase is a production-grade luxury medical platform built on Next.js 16, React 19, TypeScript strict, Drizzle ORM, and PostgreSQL (Neon). It contains 200+ API routes, 400+ components, a design system, AI chatbot, medical-travel wizard, SEO Command Center, and multi-agent runtime. However, it is still organized as a single-clinic implementation: clinic identity, NAP, doctor profiles, procedure catalog, route slugs, themes, and integrations are hardcoded or duplicated in TypeScript files.

The objective of this analysis is to convert the project into a reusable **ALIEN Platform** — a master codebase that can rapidly generate deployments for multiple medical clinics and, eventually, other service-based businesses. The recommended architecture is a **monorepo with tenant overlays**: the master repo contains all platform code, shared packages, and plugin infrastructure; each client deployment is derived from the master via a configuration overlay (`tenant.config.json` + `tenant-assets/`) and its own repository fork or generated project. This preserves backward compatibility for ALIEN while enabling new clinics to be onboarded without modifying the core source.

This document analyzes every architectural layer, classifies modules into core/client/plugin categories, defines a configuration and multi-tenancy strategy, proposes concrete refactoring steps with exact file references, and maps the entire transformation to the ALIEN 31-System Mesh.

---

## 1. Architecture Audit

### 1.1 Clinic-Specific Logic Identified

| Location | Lines | Type | Evidence |
|----------|-------|------|----------|
| `src/features/seo/services/seoConfig.ts` | 1-778 | Hardcoded SEO config | `primarySiteUrl` defaults to `https://artmedicalcenter.com` at line 131-135; `DOCTORS` array (line 208-300) contains 11 ALIEN doctors; `PROCEDURES` array (line 328-678) contains 22 ALIEN procedures; `ROUTE_LABELS` (line 164-204) hardcodes Polish/English/German breadcrumb labels |
| `src/constants/schemas.ts` | 1-72 | Hardcoded JSON-LD | `medicalClinicSchema` object contains literal ALIEN address, phone `+48797702401`, email `alien@artmedicalcenter.com`, founder `dr n. med. Artur Śliwiński`, founding date `2013`, `sameAs` Facebook/Instagram URLs (lines 15-71) |
| `src/components/international/internationalData.ts` | 30-49 | Hardcoded clinic info | `CLINIC_INFO` uses `SEO_CONFIG.clinic.name`, airport `Szczecin-Goleniów (SZZ)`, alternate `Berlin Brandenburg (BER)`, founder `dr n. med. Artur Śliwiński`, certifications referencing NFZ and Polish standards (lines 30-49) |
| `next.config.ts` | 41-57 | Polish route performance budgets | `ROUTE_PERFORMANCE_BUDGETS` keys include `/cennik`, `/zabiegi`, `/zespol`, `/kontakt`, `/konsultacja`, `/nasze-centrum` (lines 41-57) |
| `next.config.ts` | 135-168 | ALIEN domain image allowlist | `remotePatterns` includes `pub-565505291ace4bbfb86082c8367bf66c.r2.dev`, `artmedicalcenter.com`, `*.artmedicalcenter.com`, `cdn.artmedicalcenter.com` (lines 135-168) |
| `src/middleware.ts` | 29-46 | Country-market landing map | `MARKET_TO_LEGACY_LANDING` maps `poland`, `uk`, `germany`, `usa` to `/international-plastic-surgery-poland`, `/plastic-surgery-uk-patients`, etc. (lines 29-46) |
| `.env.example` | 7-16 | ALIEN defaults | `VITE_SITE_URL=https://artmedicalcenter.com`, `NEXT_PUBLIC_SITE_URL=https://artmedicalcenter.com`, ccTLDs `artmedicalcenter.pl`, `.de`, `.eu` (lines 7-16) |
| `.env.example` | 20-31 | ALIEN auth defaults | `SUPERADMIN_EMAIL=admin@artmedicalcenter.com`, `NEXT_PUBLIC_SUPERADMIN_EMAIL_HINT=admin@artmedicalcenter.com`, `AUTH_WEBAUTHN_RP_NAME="ALIEN Admin"`, `AUTH_TOTP_ISSUER="ALIEN Admin"` (lines 20-31) |
| `src/data/themePresets.ts` | full file | Brand palette | 2036-line file containing 6 presets with ALIEN-specific beige/plum/champagne colors (`brand-plum-deep`, `brand-champagne`, etc.) |
| `src/components/ChatWidget.tsx` | 12 matches | ALIEN chatbot UI | Luxury-styled widget referencing ALIEN branding and clinic-specific context |
| `src/components/pricing/PriceListFootnotes.tsx` | 12 matches | Polish price disclaimers | Clinic-specific footnote copy for Polish price list |
| `src/components/ConsultationPage.tsx` | 11 matches | ALIEN consultation copy | Clinic-specific consultation content and imagery |

### 1.2 Hardcoded Values by Category

**Branding & Identity**
- `artmedicalcenter.com` — 15+ occurrences across `.env.example`, `next.config.ts`, `seoConfig.ts`, chatbot prompts, and international pages.
- `ALIEN` / `Art Medical Center` — used in logo alt text, TOTP issuer, WebAuthn RP name, email templates, review automation subject line (`Jak oceniasz wizytę w ALIEN?`), and structured data.
- `ALIEN Admin` — hardcoded `AUTH_TOTP_ISSUER` and `AUTH_WEBAUTHN_RP_NAME` in `.env.example`.

**Location & Contact**
- Address: `Mariana Langiewicza 28/U1`, `Szczecin`, `70-263`, `PL` in `src/constants/schemas.ts` and `seoConfig.ts`.
- Phone: `+48797702401` in `schemas.ts` and `seoConfig.ts`.
- Email: `alien@artmedicalcenter.com` in `schemas.ts` and `.env.example` (SMTP examples).
- Airport: `SZZ`, `BER` in `internationalData.ts` and chatbot context provider.

**Routes & Slugs**
- Polish filesystem routes: `/zabiegi`, `/zespol`, `/cennik`, `/aktualnosci`, `/galeria`, `/kontakt`, `/dla-pacjentow`, `/nasze-centrum`, `/konsultacja` (visible in `src/app/[locale]/(marketing)/`).
- English aliases coexist: `/procedures`, `/staff`, `/team`, `/news`, `/contact`, `/patients`, `/services` — creating route duplication.
- Route labels for breadcrumbs are hardcoded in `seoConfig.ts` instead of i18n message files.

**Domains & Storage**
- `pub-565505291ace4bbfb86082c8367bf66c.r2.dev` still present in `next.config.ts` remotePatterns (line 146), despite the recommended migration to per-tenant R2 configuration.
- `artmedicalcenter.com` and `*.artmedicalcenter.com` in image allowlist (lines 150-163).

### 1.3 Architectural Bottlenecks Preventing Reuse

1. **Single-database, no tenant isolation** — `src/db/schema.ts` (4888 lines) defines 70+ tables; none have `tenant_id`. The `clinic_nap_settings` table is single-row and assumes one clinic. `admin_users` has no organization association. JWT payload is `{ userId, role }` only.
2. **SEO config as TypeScript constants** — `src/features/seo/services/seoConfig.ts` (778 lines) embeds NAP, doctors, procedures, and route labels. This file is imported by dozens of components, making it impossible to change per deployment without source edits.
3. **Polish-first routing with duplicated aliases** — Marketing routes are baked into the filesystem under Polish slugs with English aliases as parallel directories. Adding a new language or changing slugs requires adding/removing directories and rewrites.
4. **Monolithic middleware** — `src/middleware.ts` is 1122 lines and combines WAF, rate limiting, locale detection, cache control, redirects, CSP nonce propagation, performance canary headers, and geo-market routing. It is not composable and cannot be configured per tenant.
5. **No centralized configuration loader** — Configuration is scattered across `.env.example`, `site_settings` table, `seoConfig.ts`, `next.config.ts`, `middleware.ts`, and component constants. There is no unified `getTenantConfig()` abstraction.
6. **Storage keys are not tenant-scoped** — R2 keys, cache keys, and logs do not include a tenant identifier, making multi-tenant data isolation impossible without schema changes.
7. **No plugin/extension boundary** — Features like AI chatbot, medical travel wizard, SEO Command Center, 3D background, and AI form fill are deeply embedded in the codebase. They cannot be enabled/disabled per clinic without source edits.
8. **Repository as single-client artifact** — The repo is currently a single-client application. There is no master/template repository structure, no CLI generator, and no mechanism to propagate platform updates to client forks without merge conflicts.

### 1.4 Duplicated Code That Should Become Shared Modules

| Duplication | Current Locations | Recommended Consolidation |
|-------------|-------------------|---------------------------|
| **Clinic NAP** | `seoConfig.ts`, `schemas.ts`, `advancedSchemaEngine.ts`, `internationalData.ts`, `ClinicNapManager.tsx` | Single source: `clinic_nap_settings` table + `src/server/services/clinicNapService.ts` + `useClinicNap()` hook |
| **Doctor profiles** | `seoConfig.ts:208-300` (DOCTORS array), `staff` table, `src/data/staffData.ts` | Use `staff` table only; generate SEO/doctor schema from DB rows via `src/server/services/staffSeoService.ts` |
| **Procedure catalog** | `seoConfig.ts:328-678` (PROCEDURES array), `procedures` table, `internationalData.ts` (PROCEDURES recovery) | Use `procedures` table only; derive recovery/travel data from procedure records or a `procedure_recovery_info` table |
| **Route labels** | `seoConfig.ts:164-204` (ROUTE_LABELS), `messages/*.json` | Move all route labels to `messages/pl.json`, `messages/en.json`, `messages/de.json` under a `routes.*` namespace |
| **Theme presets** | `src/data/themePresets.ts` (2036 lines), `site_settings` theme presets, `ThemeConfigContext` | Create generic `themeTemplates.ts` + `themeFactory.ts` that generate presets from tenant branding config; keep ALIEN palette as one preset |
| **CSP domains** | `middleware.ts` CSP arrays, `next.config.ts` remotePatterns, `src/lib/security-headers.ts` | Centralize in `src/config/securityDomains.ts` with per-tenant overrides |
| **Performance budgets** | `ROUTE_PERFORMANCE_BUDGETS` in `next.config.ts` | Move to `src/config/performanceBudgets.ts` and allow tenant override per route slug |

---

## 2. Core vs Client Separation

The master codebase must be partitioned into **Core Platform**, **Configurable Modules**, **Client-Specific Extensions**, and **Plugin Candidates**. Each category has a clear ownership boundary and a migration path.

### 2.1 Core Platform (shared by every deployment, no client data)

| Module | Key Files | Why it is core |
|--------|-----------|----------------|
| Auth & RBAC | `src/server/services/auth/core/`, `src/server/security/`, `middleware.ts` auth checks | Identity, sessions, password policy, 2FA, WebAuthn, and WAF are universal security primitives. Multi-tenancy adds `tenant_id` scoping but does not change the core logic. |
| Middleware composition | `src/middleware.ts` (after refactoring), `src/middleware/*` | Locale routing, rate limiting, security headers, and request-ID propagation are universal. The current monolith must be split into composable middleware units. |
| Database layer | `src/db/schema.ts`, `src/db/drizzle.ts`, `drizzle.config.ts` | Schema definition, connection pooling, and migration framework are core. Tenant isolation is added via `tenant_id` columns. |
| API error envelope | `src/lib/withErrorHandling.ts` | The `{ success, data?, error? }` response envelope is the platform-wide contract. |
| Structured logging & PII redaction | `src/lib/logger.ts`, `src/lib/safeErrorLog.ts`, `src/lib/sanitizeSensitiveData.ts` | Logging infrastructure is universal; tenant context is added as a metadata field. |
| i18n framework | `src/app/i18n/request.ts`, `src/app/i18n/routing.ts`, `messages/*.json` | Locale detection, routing, and message loading are core. Message content is tenant-configurable. |
| Admin shell | `src/app/[locale]/(admin)/`, `src/components/admin/AdminDashboard.tsx` | The admin dashboard layout, navigation shell, and RBAC-gated pages are core. The sidebar items must be generated from enabled features/plugins. |
| Booking engine | `src/server/services/bookingService.ts`, `src/server/repositories/booking.repository.ts` | Appointment scheduling, availability, and conflict detection are universal medical-clinic operations. |
| Patient management | `src/server/services/patientService.ts`, `src/server/repositories/patient.repository.ts` | Patient records, communications, and GDPR data handling are core. |
| Content translation | `contentTranslations` table, `src/server/services/translationIntegrityService.ts` | Multi-language content storage is core; translation values are tenant-specific. |
| Observability & RUM | `src/lib/observability/*`, `src/lib/performance/*`, `src/components/performance/*` | Telemetry, performance orchestrator, and Web Vitals monitoring are universal. Events must carry `tenant_id`. |
| Cache policies | `src/lib/cache/policies.ts`, `src/lib/cache/invalidation.ts` | Cache-Control and invalidation strategies are core; keys become tenant-scoped. |
| GDPR compliance | `src/server/compliance/gdpr-retention-policy.ts`, `src/app/api/privacy/*` | Data retention, subject requests, and consent are core; DPO and policy text are tenant-configurable. |

**Note:** `src/server/repositories/crudFactory.ts` is currently a 32-line stub with unimplemented throw statements. It is **not** a real shared CRUD factory. It should either be removed or implemented as a generic Drizzle-based CRUD factory with tenant scoping.

### 2.2 Configurable Modules (core logic, tenant-specific data)

| Module | What becomes configurable | Key files to refactor |
|--------|--------------------------|-----------------------|
| SEO engine | Site URL, clinic NAP, doctors, procedures, keywords, hreflang, social links | `src/features/seo/services/seoConfig.ts`, `src/lib/medicalSchema.ts`, `src/domains/seo/services/advancedSchemaEngine.ts` |
| Theme & design tokens | Brand colors, typography, glassmorphism tokens, border radius, animation speed | `src/data/themePresets.ts`, `src/contexts/ThemeConfigContext.tsx`, `DESIGN.md`, `tailwind.config.js` |
| Pricing & currency | Default currency, exchange-rate source, margin, rounding, display format | `src/lib/pricing/*`, `src/components/pricing/*`, `src/server/services/exchangeRateService.ts` |
| i18n locales | Supported locales, default locale, locale-to-domain mapping | `src/app/i18n/routing.ts`, `messages/*.json`, `next.config.ts` ccTLD config |
| Route structure | Page slugs, available sections, landing page set | `src/app/[locale]/(marketing)/*`, `next.config.ts` rewrites, `src/config/navigation.ts` (to create) |
| CSP & security domains | Third-party script/frame/image sources, allowed countries | `src/middleware.ts` CSP arrays, `next.config.ts` remotePatterns, `src/lib/security-headers.ts` |
| WAF rules | Allowed countries, anomaly threshold, rate limits | `src/server/security/waf.ts`, `src/middleware/rateLimiting.ts` |
| Feature flags | Chat, analytics, error tracking, medical travel, SEO Command Center, 3D background | New `src/config/features.ts` + `tenant.config.json` |
| Notification channels | SMTP, SMS, Slack, review-request templates | `src/server/services/notification/*` (to create) |

### 2.3 Client-Specific Extensions (ALIEN only, extracted from core)

| Module | Current files | Migration action |
|--------|---------------|------------------|
| ALIEN doctor profiles | `src/features/seo/services/seoConfig.ts:208-300` (DOCTORS array), `src/data/staffData.ts` | Delete TypeScript arrays; populate `staff` table with ALIEN data; generate schema from DB. |
| ALIEN procedure catalog | `src/features/seo/services/seoConfig.ts:328-678` (PROCEDURES array) | Delete array; populate `procedures` table with ALIEN data; generate SEO/procedure schema from DB. |
| ALIEN international patient content | `src/components/international/internationalData.ts`, `src/app/[locale]/(marketing)/plastic-surgery-*-patients/*` | Convert to a plugin or configurable content module; airport and travel data move to `tenant.config.json` or a `clinic_locations` table. |
| ALIEN brand assets | `public/images/`, `public/partners/`, `public/icons/` | Move to `tenant-assets/alien/` overlay; keep generic fallbacks in `public/` of the core repo. |
| ALIEN redirects | `next.config.ts` redirect section (historically lines 595-679) | Move to `tenant.config.json` `redirects` array and generate rewrites at build time. |
| ALIEN country markets | `src/app/(country-markets)/*` | Keep as optional module; enable only for clinics with medical-tourism plugin. |
| Polish route filesystem | `src/app/[locale]/(marketing)/zabiegi/`, `zespol/`, `cennik/`, etc. | Phase 1: keep as ALIEN default. Phase 3: introduce canonical `_pages/procedures` and generate Polish/English/Custom slugs via rewrites. |

### 2.4 Plugin Candidates (removable from core)

| Feature | Current Location | Rationale | Extraction complexity |
|---------|-----------------|-----------|----------------------|
| AI chatbot | `src/app/api/chatbot/*`, `src/server/services/chatbot/*`, `src/components/ChatWidget.tsx`, `src/components/admin/ChatbotManager.tsx` | Not every clinic needs a public AI chatbot; requires OpenAI/Gemini keys and RAG context. | Medium — needs plugin API for RAG context injection and widget slot. |
| SEO Command Center | `src/components/admin/seo-command-center/*`, `src/app/api/admin/seo-command-center/*` (20+ routes), `src/components/admin/seo-command-center-v3/*` | Premium SEO tooling; may be gated by subscription plan. | Medium — large UI surface and API graph. |
| Medical travel wizard | `src/features/medical-travel/*`, `src/components/medical-travel/*`, `src/stores/medicalTravelWizardStore.ts` | Only for clinics targeting international patients. | Medium — has dedicated store, validation, and services. |
| Google Business Profile sync | `src/app/api/admin/gbp/*`, `src/server/integrations/google/*` (if present), `src/components/admin/local-seo/GbpIntegrationPanel.tsx` | Optional local-SEO integration. | Low — isolated integration layer. |
| 3D premium background | `src/components/3d/*`, `src/components/SafePremiumBackground.tsx`, `src/components/PremiumBackground.tsx` | Luxury visual effect; adds ~200KB+ bundle and WebGL complexity. | Low — replace with configurable background component. |
| AI form fill | `src/app/api/ai/*`, `src/components/admin/AIFormFillButton.tsx` | Optional AI-assisted content creation; depends on LLM providers. | Low — admin-only feature. |
| Currency / FX system | `src/server/services/exchangeRateService.ts`, `src/app/api/exchange-rates/*`, `src/components/pricing/CurrencySelector.tsx` | Only for clinics displaying multi-currency prices. | Medium — pricing module has deep integration. |
| Performance orchestrator / A/B testing | `src/lib/performance/PerformanceOrchestrator.ts`, `src/lib/performance/*` | Advanced optimization; may be overkill for smaller clinics. | High — performance code is woven into many pages. |
| Country-market satellite pages | `src/app/(country-markets)/*` | International SEO pages; only relevant for medical tourism. | Medium — standalone route group. |

---

## 3. Configuration Strategy

All client-specific values should be extracted from source code and centralized in a typed, validated configuration system. The configuration is loaded at runtime (and optionally at build time) and injected into every layer: middleware, API routes, services, components, and the 31-System Mesh runtime.

### 3.1 Tenant Configuration Schema

```typescript
// src/config/tenant.schema.ts
interface TenantConfig {
  tenantId: string;
  slug: string;
  displayName: string;
  legalName: string;
  isActive: boolean;
  subscription: {
    plan: 'essential' | 'professional' | 'enterprise';
    status: 'active' | 'trialing' | 'past_due' | 'cancelled';
    maxAdmins: number;
    maxStorageGb: number;
    features: string[];
  };
  branding: {
    logoUrl: string;
    logoUrlDark?: string;
    faviconUrl: string;
    themePresetId: string;
    customColors?: Partial<ThemeColors>;
    fonts?: { heading: string; body: string; accent?: string };
    toneOfVoice?: 'clinical' | 'holistic' | 'premium' | 'boutique';
  };
  contact: {
    email: string;
    phone: string;
    phoneFormatted: string;
    phone2?: string;
    phone2Formatted?: string;
    address: ClinicAddress;
    geo: GeoCoordinates;
    openingHours: OpeningHours[];
    socialLinks: SocialLink[];
    mapUrl?: string;
  };
  i18n: {
    defaultLocale: string;
    supportedLocales: string[];
    localeSiteUrls?: Record<string, string>;
    routeLabels: Record<string, Record<string, string>>;
    routeSlugs: Record<string, Record<string, string>>; // e.g. procedures: { pl: 'zabiegi', en: 'procedures' }
  };
  seo: {
    siteUrl: string;
    siteName: string;
    siteNameShort: string;
    defaultTitle: string;
    defaultDescription: string;
    defaultImage: string;
    themeColor: string;
    verification: { google?: string };
    googleAnalytics?: { measurementId: string };
  };
  features: {
    chatbot: boolean;
    medicalTravel: boolean;
    seoCommandCenter: boolean;
    threeDBackground: boolean;
    currencyConversion: boolean;
    aiFormFill: boolean;
    reviewAutomation: boolean;
    gbpSync: boolean;
    countryMarkets: boolean;
  };
  business: {
    medicalSpecialties: string[];
    paymentMethods: string[];
    currenciesAccepted: string[];
    defaultCurrency: string;
    foundingDate: string;
    priceRange: string;
  };
  security: {
    wafAllowedCountries: string[];
    wafAnomalyThreshold: number;
    cspExtraSources?: { script?: string[]; frame?: string[]; img?: string[]; connect?: string[] };
  };
  deployment: {
    r2Bucket: string;
    r2PublicUrl: string;
    customDomain?: string;
    cloudflareProjectId?: string;
  };
  integrations: {
    openAi?: { apiKey?: string; model?: string };
    gemini?: { apiKey?: string };
    sentry?: { dsn?: string };
    smtp?: { host: string; port: number; from: string; user?: string; pass?: string };
    hCaptcha?: { siteKey: string; secretKey: string };
    googleMaps?: { apiKey: string };
    googleSearchConsole?: { serviceAccountKeyJson?: string; siteUrl?: string };
  };
  notifications: {
    reviewRequestEmailSubject?: string;
    reviewRequestEmailTemplateHtml?: string;
    contactFormRecipient?: string;
    medicalTravelDossierEmail?: string;
  };
  redirects: { source: string; destination: string; permanent?: boolean }[];
  assets: {
    publicDir: string; // points to tenant-assets/{slug}/public
  };
}
```

### 3.2 Configuration Loading Hierarchy

The configuration system merges layers in the following order (highest wins):

1. **Database `tenants.config` JSONB** — admin-editable at runtime; overrides everything.
2. **Tenant overlay file** — `tenant.config.json` + `tenant-assets/{slug}/` in the client repo.
3. **Environment variables** — `NEXT_PUBLIC_SITE_URL`, `NEXT_PUBLIC_*`, server-only secrets.
4. **Mesh runtime config** — `config/runtime.json` for mesh-wide defaults.
5. **Schema-defined defaults** — `src/config/defaults.ts` for the platform baseline.

```typescript
// src/config/tenant.ts
import { AsyncLocalStorage } from 'async_hooks';
import { tenantConfigSchema } from './tenant.schema';
import { defaultConfig } from './defaults';

export const tenantContext = new AsyncLocalStorage<TenantConfig>();

export async function getTenantConfig(request?: Request): Promise<TenantConfig> {
  const cached = tenantContext.getStore();
  if (cached) return cached;

  const resolved = await resolveTenant(request);
  const fromEnv = loadEnvOverrides();
  const fromFile = await loadTenantFile(resolved.slug);
  const fromDb = await loadTenantFromDb(resolved.tenantId);

  const merged = tenantConfigSchema.parse({
    ...defaultConfig,
    ...fromEnv,
    ...fromFile,
    ...fromDb,
    tenantId: resolved.tenantId,
    slug: resolved.slug,
  });

  tenantContext.enterWith(merged);
  return merged;
}
```

### 3.3 Tenant Resolution Strategy

```typescript
// src/server/context/tenantContext.ts
export interface ResolvedTenant {
  tenantId: string;
  slug: string;
  source: 'subdomain' | 'custom-domain' | 'header' | 'jwt' | 'default';
}

export async function resolveTenant(request: Request): Promise<ResolvedTenant> {
  const url = new URL(request.url);
  const host = url.hostname;

  // 1. Subdomain: {tenant}.platform.com
  if (host.endsWith('.platform.com')) {
    const slug = host.split('.')[0];
    return lookupTenantBySlug(slug);
  }

  // 2. Custom domain CNAME mapping
  const customDomain = await db.query.tenantDomains.findFirst({ where: eq(tenantDomains.domain, host) });
  if (customDomain) return { tenantId: customDomain.tenantId, slug: customDomain.slug, source: 'custom-domain' };

  // 3. Header override (admin preview / API)
  const headerTenant = request.headers.get('x-tenant-id') || request.headers.get('x-tenant-slug');
  if (headerTenant) return lookupTenantBySlug(headerTenant);

  // 4. JWT claim (admin session)
  const tokenTenant = getTenantFromJwt(request);
  if (tokenTenant) return tokenTenant;

  // 5. Default tenant (ALIEN) for single-tenant deployments
  return { tenantId: 'alien-default', slug: 'alien', source: 'default' };
}
```

### 3.4 Files to Create, Modify, or Delete

| File | Action | Concrete Steps |
|------|--------|----------------|
| `src/config/tenant.ts` | **Create** | `getTenantConfig()` loader using `AsyncLocalStorage`; cache with `lru-cache` (server) and React Context (client). |
| `src/config/tenant.schema.ts` | **Create** | Zod schema for `TenantConfig`; validate on every load; fail loudly in production if required fields missing. |
| `src/config/defaults.ts` | **Create** | Platform defaults: default locale `pl`, fallback colors, default WAF countries, default features. |
| `src/config/features.ts` | **Create** | `isFeatureEnabled(feature, tenantConfig)` helper; feature map with plan gating. |
| `src/config/navigation.ts` | **Create** | Build marketing nav and admin sidebar from `tenantConfig.features`, `routeSlugs`, and plugin registry. |
| `src/config/securityDomains.ts` | **Create** | Merge base CSP domains with `tenantConfig.security.cspExtraSources`; used by middleware and security headers. |
| `tenant.config.json` | **Create (ALIEN)** | Initial ALIEN tenant config containing all current hardcoded values. |
| `tenant-assets/alien/` | **Create** | ALIEN-specific public assets: logos, favicons, partner images, team photos, custom fonts. |
| `src/features/seo/services/seoConfig.ts` | **Refactor** | Replace `DOCTORS`, `PROCEDURES`, `ROUTE_LABELS`, and hardcoded NAP with `getTenantConfig()` + DB reads. |
| `src/constants/schemas.ts` | **Delete or refactor** | Remove hardcoded `medicalClinicSchema`; replace with `buildMedicalClinicSchema(tenantConfig, clinicNap)`. |
| `src/middleware.ts` | **Modify** | Split into composable middleware; read CSP/WAF/allowed countries from tenant config; remove `MARKET_TO_LEGACY_LANDING` hardcoding. |
| `src/server/services/clinicNapService.ts` | **Modify** | Replace `SEO_CONFIG` fallback with `clinic_nap_settings` table read scoped to tenant. |
| `next.config.ts` | **Modify** | Remove hardcoded domains from `remotePatterns`; generate from `tenantConfig.deployment`; move `ROUTE_PERFORMANCE_BUDGETS` to `src/config/performanceBudgets.ts`. |
| `src/app/layout.tsx` | **Modify** | Read `tenantConfig.branding` and `tenantConfig.seo` to set `<html>` metadata, theme variables, and OG defaults. |

---

## 4. Business Logic Refactoring

The business-logic layer must move from a single-clinic imperative style to a tenant-aware, strategy-driven, event-driven architecture. The following patterns should be applied consistently.

### 4.1 Pattern Catalogue

| Pattern | Where to apply | Current files | Implementation target |
|---------|---------------|---------------|----------------------|
| **Strategy** | SEO schema generation | `src/domains/seo/services/advancedSchemaEngine.ts` (DEFAULT_SCHEMA_CONFIG), `src/lib/medicalSchema.ts`, `src/constants/schemas.ts` | `SchemaStrategyFactory.createFromTenant(config).buildMedicalClinicSchema()` returns JSON-LD based on `tenantConfig` and `clinic_nap_settings`. |
| **Repository + tenant scoping** | All data access | `src/server/repositories/*.repository.ts`, `src/server/services/*Service.ts` | Every repository query receives `tenantId` from `getTenantContext()` or the service layer. Composite unique indexes become `(tenant_id, slug)`. |
| **Factory** | Theme generation | `src/data/themePresets.ts`, `src/contexts/ThemeConfigContext.tsx` | `ThemeFactory.generatePresets(branding)` returns a set of OKLCH/rgb presets from tenant brand colors, keeping ALIEN palette as one preset. |
| **Adapter** | Notifications / integrations | SMTP env vars, `src/server/services/notification/email.ts` (if exists) | Define `NotificationAdapter` interface; implement `SmtpAdapter`, `ResendAdapter`, `SlackAdapter`, `AwsSesAdapter`. Tenant config selects the adapter via `integrations.smtp`. |
| **Event Bus** | Audit, analytics, side effects | `src/lib/observability/store.ts`, `src/server/compliance/auditLogger.ts` | `EventBus.publish('booking:created', payload)` triggers audit log, RUM event, review request, and plugin hooks. |
| **DI Container** | Service composition | None — currently direct imports | `src/server/container.ts` builds tenant-scoped service instances per request: `container.forTenant(tenantId).bookingService`. |
| **Decorator / Middleware** | Tenant context propagation | `src/lib/withErrorHandling.ts` | Wrap every route handler with `withTenantContext(handler)` that resolves tenant, sets `AsyncLocalStorage`, and injects tenant into logs. |
| **Pipeline / Chain of Responsibility** | Content validation | `src/domains/seo/services/seoQualityGate.ts` | `SeoValidationPipeline` runs content quality, medical safety, and hreflang checks in sequence. |
| **Observer** | Real-time sync | `src/server/integrations/google-search-console/client.ts` | Subscribe to `content:published` event to trigger sitemap ping and GSC URL submission. |

### 4.2 Service Layer Refactoring Plan

The current code mixes Express-style controllers with Next.js App Router route handlers. The target is a clean service/repository boundary where route handlers only delegate to services.

| Current pattern | Problem | Target pattern | Example files |
|-----------------|---------|----------------|---------------|
| Direct Drizzle/SQL in route handlers | Duplication, no tenant scoping | `Service` + `Repository` with tenant context | `src/app/api/procedures/route.ts` → `src/server/services/procedureService.ts` → `src/server/repositories/procedure.repository.ts` |
| `crudFactory.ts` stub | Not implemented | Either delete it or implement a generic Drizzle CRUD factory with `tenantId` and validation hooks. | `src/server/repositories/crudFactory.ts` |
| Hardcoded schema building | Cannot reuse for other clinics | `SchemaService` with tenant config and DB-backed entities | `src/lib/medicalSchema.ts` → `src/server/services/seo/schemaBuilderService.ts` |
| Direct notification calls | Cannot switch provider | `NotificationService` with adapter injection | `src/app/api/contact/route.ts` → `src/server/services/notificationService.ts` |
| Hardcoded pricing/FX | Single currency | `PricingEngine` with currency strategy | `src/lib/pricing/*`, `src/server/services/exchangeRateService.ts` |

### 4.3 Concrete Implementation Steps for Business Logic

1. **Create `src/server/context/tenantContext.ts`** with `AsyncLocalStorage<TenantContext>` and helper `getTenantContext()`.
2. **Create `src/server/container.ts`** as a factory that, given `tenantId`, returns service instances wired to the correct repositories and config.
3. **Refactor `src/lib/medicalSchema.ts`** into `src/server/services/seo/schemaBuilderService.ts` that accepts `TenantConfig` and `ClinicNap` and returns `MedicalClinic`, `Physician`, `MedicalProcedure`, `FAQPage`, and `BreadcrumbList` schemas.
4. **Delete `src/constants/schemas.ts` or replace** its `medicalClinicSchema` export with a dynamic builder that calls `SchemaBuilderService`.
5. **Replace direct DB calls** in the highest-traffic API routes (`/api/staff`, `/api/procedures`, `/api/bookings`, `/api/patients`) with service methods that read `tenantId` from context.
6. **Implement event bus** at `src/server/events/eventBus.ts` with typed events and synchronous local listeners; later extend to async worker queue.
7. **Create notification adapter interface** and migrate email sending in contact, booking, and review flows to use it.
8. **Create `src/lib/performance/PerformanceBudgetRegistry.ts`** that reads tenant-specific route budgets from `tenantConfig` and falls back to platform defaults.

---

## 5. Multi-Tenancy Design

### 5.1 Tenancy Model: Shared Database, Row-Level Isolation

**Recommendation:** Use a **shared PostgreSQL database with row-level isolation** for the first phase of the SaaS transformation. This model balances cost, operational simplicity, and compliance.

**Rationale:**
- The target scale is 10-100 clinics initially, not thousands.
- All clinics operate under the same GDPR/HIPAA compliance baseline.
- Neon’s pooled connection model (`-pooler` host) handles serverless concurrency efficiently.
- A shared schema allows a single migration pipeline and a single observability/backup surface.
- Row-level isolation is sufficient for medical data when combined with application-level tenant scoping, request validation, and optional PostgreSQL RLS.

**Future options:** When a clinic needs physical isolation or a large-scale multi-tenant SaaS is required, support a **database-per-tenant** mode via the `tenants` table `database_url` field. The core code should be connection-agnostic by using a `tenantDatabaseConnection` resolver.

### 5.2 New Tenant Tables

```sql
-- Master tenant record
CREATE TABLE tenants (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    slug TEXT NOT NULL UNIQUE,
    display_name TEXT NOT NULL,
    legal_name TEXT,
    config JSONB NOT NULL DEFAULT '{}',
    is_active BOOLEAN NOT NULL DEFAULT true,
    onboarding_status TEXT NOT NULL DEFAULT 'pending',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Custom domain / subdomain mapping for tenant resolution
CREATE TABLE tenant_domains (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    domain TEXT NOT NULL,
    is_primary BOOLEAN NOT NULL DEFAULT false,
    verified_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    UNIQUE (tenant_id, domain),
    UNIQUE (domain)
);

-- Subscription and billing tracking (Stripe-ready)
CREATE TABLE tenant_subscriptions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL UNIQUE REFERENCES tenants(id) ON DELETE CASCADE,
    plan TEXT NOT NULL,
    status TEXT NOT NULL,
    stripe_customer_id TEXT,
    stripe_subscription_id TEXT,
    current_period_start TIMESTAMPTZ,
    current_period_end TIMESTAMPTZ,
    cancel_at_period_end BOOLEAN NOT NULL DEFAULT false,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Usage metering for billing and quotas
CREATE TABLE tenant_usage (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE,
    period_start TIMESTAMPTZ NOT NULL,
    period_end TIMESTAMPTZ NOT NULL,
    storage_bytes BIGINT NOT NULL DEFAULT 0,
    api_requests BIGINT NOT NULL DEFAULT 0,
    bookings_created BIGINT NOT NULL DEFAULT 0,
    emails_sent BIGINT NOT NULL DEFAULT 0,
    unique_visitors BIGINT NOT NULL DEFAULT 0,
    UNIQUE (tenant_id, period_start)
);
```

### 5.3 Tables Requiring `tenant_id`

The `tenant_id` column should be added to every table that stores clinic-specific or tenant-specific data. The migration should be **idempotent and backward-compatible**: add nullable columns first, backfill with the default ALIEN tenant, then enforce `NOT NULL` in a subsequent migration.

**P0 — Core business entities (add `tenant_id` first):**
- `staff` (line 140 of `schema.ts`) — employees belong to one clinic.
- `procedures` (line 244) — procedure catalog per clinic.
- `services` (line 220) — services per clinic.
- `news` (line 188) — blog/news per clinic.
- `bookings` — appointments per clinic.
- `patients` — patient records per clinic.
- `contact_messages` — contact form submissions per clinic.
- `admin_users` — admin accounts belong to one tenant (or cross-tenant `superadmin` can be a separate table).
- `testimonials` — reviews per clinic.
- `price_catalog_entries` — price list entries per clinic.
- `clinic_nap_settings` (line 3791) — already clinic-specific; change from single-row to per-tenant single-row.
- `staff_calendar` and `staff_blocked_times` — schedules per clinic.

**P1 — Content and media (add after P0):**
- `gallery_sections`, `gallery_section_photos` — galleries per clinic.
- `images` — uploaded media per clinic.
- `procedure_categories` — taxonomy per clinic.
- `specialties` — specialties per clinic.
- `section_backgrounds` — page backgrounds per clinic.
- `theme_presets` — tenant-scoped theme presets; default presets are global.
- `content_translations` — translations per tenant content.
- `site_settings` — key/value settings per tenant.

**P2 — Analytics and optional features (add when feature is tenant-scoped):**
- `chatbot_conversations` — chat logs per tenant.
- `site_visits`, `site_visit_events` — analytics per tenant.
- `review_requests`, `review_automation_config` — review automation per tenant.
- `audit_logs` — already should include `tenant_id` in log payload.

**Global tables (no `tenant_id` needed):**
- `exchange_rates`, `fx_daily_snapshots` — shared reference data.
- `media_quota_policies` — platform-wide policies.
- `tenants`, `tenant_domains`, `tenant_subscriptions`, `tenant_usage` — platform meta tables.

### 5.4 Index and Unique Constraint Changes

Replace single-column unique indexes with composite `(tenant_id, ...)` unique indexes where appropriate:

```sql
-- Example migrations
ALTER TABLE staff DROP CONSTRAINT staff_slug_idx;
CREATE UNIQUE INDEX staff_tenant_slug_idx ON staff (tenant_id, slug);

ALTER TABLE procedures DROP CONSTRAINT procedures_slug_idx;
CREATE UNIQUE INDEX procedures_tenant_slug_idx ON procedures (tenant_id, slug);

ALTER TABLE services DROP CONSTRAINT services_slug_idx;
CREATE UNIQUE INDEX services_tenant_slug_idx ON services (tenant_id, slug);

ALTER TABLE news DROP CONSTRAINT news_slug_idx;
CREATE UNIQUE INDEX news_tenant_slug_idx ON news (tenant_id, slug);
```

### 5.5 Auth and Authorization Changes

**JWT payload changes:**
```typescript
interface TokenPayload {
  userId: number;
  email: string;
  role: 'superadmin' | 'admin' | 'user';
  tenantId: string;
  permissions: string[];
  iat: number;
  exp: number;
}
```

- **Superadmin accounts** can belong to a special `platform` tenant or have a `tenantId: null` and cross-tenant permissions.
- **Clinic admins** belong to a single `tenantId`. If a user needs access to multiple clinics, create separate admin records or a junction table `admin_users_tenants` with roles per tenant.
- **Tenant resolution** in `middleware.ts` and `src/server/context/tenantContext.ts` must happen before auth checks so the correct JWT secret/scope is applied.
- **Files to modify:** `src/server/services/auth/core/generateToken.ts`, `src/server/security/jwtSecret.ts`, `src/server/services/authService.ts`, `middleware.ts`, `src/lib/withErrorHandling.ts`.

### 5.6 Tenant Context Propagation

Every request should resolve and cache the tenant in `AsyncLocalStorage`. All services and repositories read the current tenant from context rather than accepting it as a parameter in every call.

```typescript
// src/server/context/tenantContext.ts
import { AsyncLocalStorage } from 'async_hooks';
import type { TenantConfig } from '@/config/tenant.schema';

export interface TenantContext {
  tenantId: string;
  slug: string;
  config: TenantConfig;
  resolvedAt: Date;
}

export const tenantContext = new AsyncLocalStorage<TenantContext>();

export function getTenantContext(): TenantContext {
  const ctx = tenantContext.getStore();
  if (!ctx) throw new Error('Tenant context not available');
  return ctx;
}

export function withTenantContext<T>(
  ctx: TenantContext,
  fn: () => Promise<T>
): Promise<T> {
  return tenantContext.run(ctx, fn);
}
```

Wrap all API route handlers and Server Actions with `withTenantContext`.

### 5.7 Storage, Cache, and Logging Isolation

**R2 / object storage:**
- Prefix all keys with `{tenant_id}/`. Example: `alien-default/uploads/optimized/hero.jpg`.
- Update `src/lib/r2.ts` `generateR2Key()` and `r2KeyFromUrl()` to include tenant prefix.
- Update `next.config.ts` remotePatterns to derive from `tenantConfig.deployment.r2PublicUrl` rather than hardcoded domains.

**Cache:**
- Prefix Redis/Cloudflare cache keys with `tenant:{tenant_id}:`.
- Update `src/lib/cache/policies.ts` and `src/lib/cache/invalidation.ts` to include tenant in cache keys.
- Personalized APIs (bookings, patients) should never be cached across tenants.

**Logging and observability:**
- Add `tenantId` and `tenantSlug` fields to every structured log entry in `src/lib/logger.ts`.
- Update `src/lib/observability/schema.ts` and `src/lib/observability/store.ts` to include tenant fields in telemetry events.
- Add `tenantId` to Sentry tags and error boundaries.

### 5.8 Billing and Plan Gating

- Create `tenant_subscriptions` and `tenant_usage` tables (see 5.2).
- Implement `isFeatureEnabled(feature, tenantConfig)` in `src/config/features.ts` that checks both the `tenantConfig.features` flag and the subscription plan.
- Example gating:
  - `essential`: core website, booking, patient management.
  - `professional`: + AI chatbot, review automation, SEO Command Center.
  - `enterprise`: + medical travel, multi-domain, dedicated support, custom SLA.
- Expose a superadmin page at `src/app/admin/tenants/[tenantId]/subscription/page.tsx` to manage plans.

### 5.9 Data Isolation and Security Rules

- **Least privilege:** Admin users can only read/write data for their own `tenantId`.
- **Repository enforcement:** Every repository query must include `eq(table.tenantId, getTenantContext().tenantId)`.
- **WAF/Rate limits:** Per-tenant rate limits derived from `tenantConfig.security` and plan.
- **Optional PostgreSQL RLS:** For defense-in-depth, add RLS policies that compare `tenant_id` to `current_setting('app.current_tenant_id')`. Set the setting in `src/db/drizzle.ts` before each transaction.

---

## 6. Plugin & Extension Architecture

Plugins allow optional, high-value features to be enabled per tenant without bloating the core platform. The architecture follows a **manifest + registry + lifecycle** pattern with clearly defined extension points.

### 6.1 Plugin Manifest Schema

```typescript
// src/plugins/pluginManifest.schema.ts
export interface PluginManifest {
  id: string;
  name: string;
  version: string;
  description: string;
  author: string;
  minPlatformVersion: string;
  plan: 'essential' | 'professional' | 'enterprise' | 'optional';
  provides: {
    apiRoutes?: { method: string; path: string; file: string }[];
    adminPages?: { path: string; labelKey: string; icon: string; requiredPermission?: string }[];
    components?: { slot: string; component: string; lazy: boolean }[];
    databaseMigrations?: string[];
    eventHandlers?: string[];
    schemas?: string[];
  };
  requires?: {
    platform: string;
    plugins?: string[];
    env?: string[];
  };
  configSchema?: ZodSchema;
}
```

### 6.2 Extension Points (Hooks)

Plugins subscribe to platform events via the event bus. The core platform emits the following events, and plugins can register synchronous or asynchronous handlers:

| Event | Payload | Typical Plugin Use |
|-------|---------|--------------------|
| `booking:created` | `{ bookingId, tenantId, patientId, staffId, serviceId }` | Review request automation, calendar sync, CRM integration |
| `booking:confirmed` | `{ bookingId, tenantId, ... }` | SMS reminder, email notification, staff alert |
| `patient:created` | `{ patientId, tenantId }` | CRM push, GDPR consent workflow, intake form |
| `contact:received` | `{ contactId, tenantId, channel }` | Lead capture, email routing, Slack notification |
| `content:published` | `{ entityType, entityId, tenantId, locales }` | Sitemap update, GSC submission, CDN cache invalidation |
| `admin:login` | `{ userId, tenantId, method }` | Audit log, security alert, MFA enforcement |
| `seo:metadata` (transform) | `{ entityType, entityId, metadata, tenantId }` | AI optimization, keyword injection, compliance check |
| `tenant:configUpdated` | `{ tenantId, changedFields }` | Cache invalidation, CDN purge, background revalidation |

### 6.3 Plugin Registry and Lifecycle

```typescript
// src/plugins/registry.ts
export interface PluginRegistryEntry {
  id: string;
  tenantId: string;
  isEnabled: boolean;
  config: Record<string, unknown>;
  installedVersion: string;
  installedAt: Date;
}

export async function loadPlugins(tenantId: string): Promise<LoadedPlugin[]> {
  const entries = await db.query.pluginRegistry.findMany({
    where: (table, { and, eq }) => and(eq(table.tenantId, tenantId), eq(table.isEnabled, true)),
  });
  return entries.map((entry) => loadPluginModule(entry));
}

export function registerPluginHooks(plugins: LoadedPlugin[], eventBus: EventBus) {
  for (const plugin of plugins) {
    for (const handler of plugin.manifest.provides.eventHandlers ?? []) {
      eventBus.subscribe(handler.event, handler.fn);
    }
  }
}
```

**Database tables:**
- Extend or create `plugin_registry` with `tenant_id UUID`, `plugin_id TEXT`, `is_enabled BOOLEAN`, `config JSONB`, `installed_version TEXT`, `installed_at TIMESTAMPTZ`.
- Add `plugin_migrations` to track per-plugin migration history per tenant.

### 6.4 UI Slots and Lazy Loading

Plugins inject UI components into named slots via lazy loading to avoid increasing the core bundle.

```typescript
// src/plugins/slots.ts
export const SLOTS = {
  MARKETING_FOOTER: 'marketing-footer',
  CHAT_WIDGET: 'chat-widget',
  ADMIN_SIDEBAR: 'admin-sidebar',
  ADMIN_DASHBOARD_WIDGETS: 'admin-dashboard-widgets',
  PROCEDURE_DETAIL_EXTRA: 'procedure-detail-extra',
  PATIENT_PORTAL_EXTRA: 'patient-portal-extra',
  HOME_HERO_OVERLAY: 'home-hero-overlay',
} as const;
```

Example plugin registration:
```typescript
// plugins/chatbot/manifest.ts
export const manifest: PluginManifest = {
  id: 'chatbot',
  name: 'AI Chatbot',
  provides: {
    apiRoutes: [
      { method: 'GET', path: '/api/chatbot/status', file: './routes/status.ts' },
      { method: 'POST', path: '/api/chatbot/message', file: './routes/message.ts' },
    ],
    adminPages: [{ path: '/admin/chatbot', labelKey: 'admin.nav.chatbot', icon: 'Bot' }],
    components: [{ slot: 'chat-widget', component: 'ChatWidget', lazy: true }],
  },
};
```

### 6.5 Concrete Plugin Extraction Plan

| Feature | Current location | New plugin path | Steps |
|---------|-----------------|-----------------|-------|
| **AI Chatbot** | `src/app/api/chatbot/*`, `src/server/services/chatbot/*`, `src/components/ChatWidget.tsx`, `src/components/admin/ChatbotManager.tsx` | `plugins/chatbot/` | Move API routes, services, UI components, and admin page into plugin. Register slot `chat-widget`. |
| **SEO Command Center** | `src/components/admin/seo-command-center/*`, `src/app/api/admin/seo-command-center/*`, `src/components/admin/seo-command-center-v3/*` | `plugins/seo-command-center/` | Move all SEO tooling APIs and admin UI into plugin. Gated by plan. |
| **Medical Travel Wizard** | `src/features/medical-travel/*`, `src/components/medical-travel/*`, `src/stores/medicalTravelWizardStore.ts` | `plugins/medical-travel/` | Move wizard store, validation, services, and page wrappers into plugin. |
| **GBP Sync** | `src/app/api/admin/gbp/*`, `src/components/admin/local-seo/GbpIntegrationPanel.tsx` | `plugins/gbp-sync/` | Move Google Business Profile integration into plugin. |
| **3D Premium Background** | `src/components/3d/*`, `src/components/SafePremiumBackground.tsx`, `src/components/PremiumBackground.tsx` | `plugins/three-d-background/` | Move WebGL components into plugin; core keeps a lightweight fallback background. |
| **AI Form Fill** | `src/app/api/ai/*` (admin assistants), `src/components/admin/AIFormFillButton.tsx` | `plugins/ai-form-fill/` | Move AI-assisted content creation into plugin. |
| **Currency / FX** | `src/server/services/exchangeRateService.ts`, `src/app/api/exchange-rates/*`, `src/components/pricing/CurrencySelector.tsx` | `plugins/currency-conversion/` | Move multi-currency display and rate fetching into plugin. |
| **Country Markets** | `src/app/(country-markets)/*` | `plugins/country-markets/` | Move international satellite pages into plugin. |
| **Review Automation** | `src/server/services/reviewAutomationService.ts`, `review_automation_config` table, `review_requests` table | `plugins/review-automation/` | Move post-visit review request flow into plugin. |

### 6.6 Plugin Architecture & 31-System Mesh Integration

The 31-System Mesh's orchestrator should treat plugins as first-class subsystems. Each plugin can register its own health checks, metrics, and allowed commands with the mesh:

```json
{
  "plugin": "chatbot",
  "subsystem": "AI architecture",
  "healthEndpoint": "/api/health/chatbot",
  "allowedCommands": ["npm run test:chatbot"]
}
```

---

## 7. Database Refactoring

### 7.1 Normalization Priorities

1. **Remove `DOCTORS` from code** (`seoConfig.ts:208-300`) → use `staff` table only.
2. **Remove `PROCEDURES` from code** (`seoConfig.ts:328-678`) → use `procedures` table only; add recovery/travel fields as needed.
3. **Remove `ROUTE_LABELS` from code** → move to `messages/pl.json`, `messages/en.json`, `messages/de.json` under `routes.*`.
4. **Consolidate clinic NAP** → `clinic_nap_settings` table becomes the single source, scoped to `tenant_id`.
5. **Move static procedure recovery data** from `internationalData.ts` (`PROCEDURES` array) to either the `procedures` table or a new `procedure_recovery_info` table.
6. **Eliminate duplicate schema markup** (`constants/schemas.ts`) → generate from `SchemaBuilderService`.

### 7.2 Schema Changes in `src/db/schema.ts`

**Add new tables at the top of the file:**
- `tenants` (see section 5.2)
- `tenant_domains`
- `tenant_subscriptions`
- `tenant_usage`
- `plugin_registry` (or extend existing module registry)
- `plugin_migrations`

**Add `tenant_id` column to existing tables:**

```typescript
// src/db/schema.ts — add to every business table
import { uuid } from 'drizzle-orm/pg-core';

const tenantIdColumn = (tableName: string) =>
  uuid('tenant_id')
    .notNull()
    .references(() => tenants.id, { onDelete: 'cascade' });

// Example: staff table
export const staff = pgTable(
  'staff',
  {
    id: serial('id').primaryKey(),
    tenantId: tenantIdColumn('staff'),im
    // ... existing columns
  },
  (table) => ({
    tenantOrderIdx: index('staff_tenant_order_idx').on(table.tenantId, table.orderIndex),
    tenantSlugIdx: uniqueIndex('staff_tenant_slug_idx').on(table.tenantId, table.slug),
  })
);
```

**Update `clinic_nap_settings`:**
```typescript
export const clinicNapSettings = pgTable('clinic_nap_settings', {
  id: serial('id').primaryKey(),
  tenantId: uuid('tenant_id').notNull().references(() => tenants.id, { onDelete: 'cascade' }).unique(),
  // ... existing columns
});
```

**Update `admin_users`:**
```typescript
export const adminUsers = pgTable(
  'admin_users',
  {
    id: serial('id').primaryKey(),
    tenantId: uuid('tenant_id').references(() => tenants.id, { onDelete: 'cascade' }),
    // ... existing columns
  },
  (table) => ({
    tenantEmailIdx: uniqueIndex('admin_users_tenant_email_idx').on(table.tenantId, table.email),
  })
);
```

### 7.3 Migration Strategy (backward-compatible, idempotent)

**Phase 1: Foundation (non-breaking)**
1. Create `tenants`, `tenant_domains`, `tenant_subscriptions`, `tenant_usage` tables.
2. Insert default ALIEN tenant with `id = 'alien-default'`, `slug = 'alien'`, `config = {}`.
3. Add `tenant_id` columns to all P0 tables as **nullable** with foreign keys.
4. Backfill `tenant_id` with `'alien-default'` for all existing rows.
5. Update Drizzle schema definitions to include `tenant_id` but keep nullable for rollback.

**Phase 2: Enforce tenant isolation (non-breaking after backfill)**
1. Change `tenant_id` columns to `NOT NULL` on P0 tables.
2. Drop single-column unique indexes on `slug`, `email`, etc., and replace with composite `(tenant_id, ...)` unique indexes.
3. Update `clinic_nap_settings` to one row per tenant by adding `tenant_id` unique constraint.
4. Update `site_settings` to include `tenant_id` and make `key` unique per tenant: `(tenant_id, key)`.
5. Update `theme_presets` to include `tenant_id` with global defaults having `tenant_id = null`.

**Phase 3: Optional features and RLS (non-breaking)**
1. Add `tenant_id` to P1/P2 tables (gallery, media, translations, analytics, chatbot).
2. Backfill and enforce `NOT NULL`.
3. Add PostgreSQL Row-Level Security policies as defense-in-depth:
```sql
ALTER TABLE staff ENABLE ROW LEVEL SECURITY;
CREATE POLICY staff_tenant_isolation ON staff
  USING (tenant_id = current_setting('app.current_tenant_id')::UUID);
```
4. Update `src/db/drizzle.ts` to execute `SET app.current_tenant_id = ...` before each transaction when RLS is enabled.

**Phase 4: Cleanup (breaking — schedule with migration window)**
1. Remove legacy single-column unique indexes after composite indexes are in production.
2. Archive old Express/Prisma migration scripts if still present in `drizzle/`.
3. Validate all queries use tenant context.

### 7.4 Drizzle Repository Updates

All repositories must be updated to include tenant scoping. Example pattern:

```typescript
// src/server/repositories/staff.repository.ts
import { getTenantContext } from '@/server/context/tenantContext';

export async function findStaffById(id: number) {
  const { tenantId } = getTenantContext();
  return db.query.staff.findFirst({
    where: (table, { and, eq }) => and(eq(table.id, id), eq(table.tenantId, tenantId)),
  });
}

export async function findStaffList() {
  const { tenantId } = getTenantContext();
  return db.query.staff.findMany({
    where: (table, { eq }) => eq(table.tenantId, tenantId),
    orderBy: (table, { asc }) => asc(table.orderIndex),
  });
}
```

### 7.5 Seeding and Onboarding Data

Create tenant-aware seed scripts:
- `scripts/seed-tenant.ts` — creates a new tenant, default admin user, and minimal clinic NAP from a template.
- `scripts/migrate-alien-to-tenant.ts` — migrates existing ALIEN data to `tenant_id = 'alien-default'`.
- `scripts/clone-tenant.ts` — clones one tenant's configuration and content into a new tenant (useful for franchise deployments).

---

## 8. API Standardization

### 8.1 Current State (Good Foundation)

The codebase already has a strong API foundation:
- ✅ 200+ route handlers with a consistent `{ success, data?, error? }` response envelope.
- ✅ `withErrorHandling()` wrapper in `src/lib/withErrorHandling.ts`.
- ✅ Auth helpers in `src/server/security/` and route-specific auth checks.
- ✅ `x-request-id` propagation via middleware and logs.
- ✅ Direct use of Drizzle ORM in most App Router routes.

However, the API layer lacks:
- API versioning
- A centralized DTO/transform layer
- Tenant context injection
- Per-tenant rate limits
- OpenAPI/schema documentation
- Consistent pagination across all list endpoints

### 8.2 Versioning Strategy

Introduce **versioned API routes** while keeping existing routes backward-compatible during the transition.

```
Current:  /api/staff
Target:   /api/v1/staff

Next.js route files:
  src/app/api/v1/staff/route.ts        → canonical v1 handler
  src/app/api/staff/route.ts           → re-export / compatibility shim for 6 months
```

Implementation:
1. Create `src/app/api/v1/` directory structure mirroring the existing `src/app/api/` tree.
2. Move canonical handlers to `/api/v1/`; existing routes become thin re-exports or redirects.
3. Update internal fetch calls to use `/api/v1/...` once the migration window closes.
4. Document deprecation schedule in `docs/api/DEPRECATION_SCHEDULE.md`.

### 8.3 Tenant Context Injection

Create a `withTenantContext` wrapper that runs before `withErrorHandling` on every route:

```typescript
// src/lib/withTenantContext.ts
import { withErrorHandling } from './withErrorHandling';
import { getTenantConfig } from '@/config/tenant';
import { tenantContext, resolveTenant } from '@/server/context/tenantContext';

export function withTenantContext(handler: (req: NextRequest) => Promise<NextResponse>) {
  return withErrorHandling(async (req: NextRequest) => {
    const resolved = await resolveTenant(req);
    const config = await getTenantConfig(req);
    return tenantContext.run({ ...resolved, config, resolvedAt: new Date() }, () => handler(req));
  });
}
```

Apply it to all public and admin API routes:
```typescript
// src/app/api/v1/staff/route.ts
import { withTenantContext } from '@/lib/withTenantContext';

export const GET = withTenantContext(async (req) => {
  const staff = await staffService.list();
  return successResponse(staff);
});
```

### 8.4 DTO and Validation Layer

Create a shared DTO layer:

```typescript
// src/server/dto/staff.dto.ts
import { z } from 'zod';

export const createStaffSchema = z.object({
  name: z.string().min(1).max(200),
  title: z.string().min(1).max(200),
  specialization: z.string().optional(),
  tenantId: z.string().uuid().optional(), // injected by context, not client
});

export type CreateStaffDto = z.infer<typeof createStaffSchema>;
```

Files to create:
- `src/server/dto/staff.dto.ts`
- `src/server/dto/procedures.dto.ts`
- `src/server/dto/bookings.dto.ts`
- `src/server/dto/patients.dto.ts`
- `src/server/dto/news.dto.ts`
- `src/server/dto/services.dto.ts`
- `src/server/dto/common.ts` — pagination, sorting, locale params

Use these DTOs in route handlers and Server Actions to validate inputs before passing to services.

### 8.5 Pagination Standard

Standardize all list endpoints to return:

```typescript
{
  success: true,
  data: T[],
  pagination: {
    page: number;
    pageSize: number;
    totalCount: number;
    totalPages: number;
    hasMore: boolean;
  }
}
```

Create a helper in `src/lib/paginate.ts`:
```typescript
export function paginate<T>(items: T[], page: number, pageSize: number) {
  const totalCount = items.length; // or query count
  const totalPages = Math.ceil(totalCount / pageSize);
  return {
    page,
    pageSize,
    totalCount,
    totalPages,
    hasMore: page < totalPages,
  };
}
```

### 8.6 Rate Limiting and Quotas

Current rate limits are global. Move to per-tenant, plan-aware limits.

```typescript
// src/server/utils/rateLimit.ts
export function getRateLimitPolicy(tenantConfig: TenantConfig, plan: string) {
  const plans = {
    essential: { requestsPerMinute: 60, burst: 10 },
    professional: { requestsPerMinute: 300, burst: 30 },
    enterprise: { requestsPerMinute: 1200, burst: 100 },
  };
  return plans[plan] ?? plans.essential;
}
```

Update `src/middleware/rateLimiting.ts` and `src/server/utils/rateLimit.ts` to include `tenantId` in the rate-limit key.

### 8.7 OpenAPI / Schema Documentation

- Add `src/app/api/openapi/route.ts` that generates an OpenAPI 3.1 document from the DTO schemas.
- Add a CI step (`npm run openapi:validate`) that fails if any public route is missing a DTO or response schema.
- Publish the OpenAPI spec to `public/openapi.json` for third-party integrations.

### 8.8 Files to Create or Modify

| File | Action |
|------|--------|
| `src/lib/withTenantContext.ts` | Create wrapper that resolves tenant and runs handler in context |
| `src/app/api/v1/` | Create versioned route tree (mirror existing routes) |
| `src/server/dto/*.dto.ts` | Create DTOs for all major entities |
| `src/lib/paginate.ts` | Create pagination helper |
| `src/server/utils/rateLimit.ts` | Modify to include tenant/plan in rate-limit keys |
| `src/app/api/openapi/route.ts` | Generate OpenAPI spec from DTOs |
| `src/middleware.ts` | Use `withTenantContext` or equivalent for all API routes |
| `src/lib/withErrorHandling.ts` | Ensure `tenantId` is included in error logs |

---

## 9. Frontend Modularization

The frontend must move from a static, single-clinic page structure to a **configurable, tenant-aware page composition system**. The key principles are: (1) core layouts and components are generic, (2) page sections and routes are configured by tenant, (3) plugins inject UI only into declared slots, and (4) all heavy/optional UI is lazy-loaded.

### 9.1 Route Slug Strategy

**Problem:** Polish slugs are baked into the filesystem (`/zabiegi`, `/cennik`, `/zespol`, `/nasze-centrum`), while English aliases are duplicated as parallel directories (`/procedures`, `/services`, `/staff`, `/team`, `/news`, `/contact`). This makes per-tenant customization and new-language support impossible without source changes.

**Phase 1 — Configurable rewrites (non-breaking):**
- Keep the existing Polish directories as the canonical page implementations.
- Generate `next.config.ts` rewrites from `tenantConfig.i18n.routeSlugs` so each tenant can expose different slugs per locale without changing files.
- Example: for a German clinic, `/zabiegi` can be rewritten to `/eingriffe` based on `routeSlugs.procedures.de = 'eingriffe'`.

**Phase 2 — Canonical page directory (medium effort):**
- Move page implementations to locale-agnostic canonical paths:
  - `src/app/[locale]/(marketing)/_pages/procedures/` (procedures list)
  - `src/app/[locale]/(marketing)/_pages/procedure/[slug]/` (procedure detail)
  - `src/app/[locale]/(marketing)/_pages/staff/` (team)
  - `src/app/[locale]/(marketing)/_pages/pricing/` (price list)
  - `src/app/[locale]/(marketing)/_pages/news/` (news)
  - `src/app/[locale]/(marketing)/_pages/contact/` (contact)
  - `src/app/[locale]/(marketing)/_pages/gallery/` (gallery)
- The visible Polish/English/German route directories become thin re-export aliases or are removed in favor of rewrites.

**Phase 3 — Dynamic page assembly (long-term):**
- Page sections become configurable blocks stored in the database (`page_sections` table) per tenant and locale.
- A `PageComposer` component renders sections from tenant config, enabling non-developers to customize landing pages.

### 9.2 Component Classification

| Group | Current location | Category | Action |
|-------|------------------|----------|--------|
| Layout shell | `src/app/[locale]/(marketing)/layout.tsx`, `src/app/[locale]/(marketing)/_shell.tsx` | Core | Make configurable via `tenantConfig.branding`; keep structure generic. |
| Header / Footer | `src/components/LandingHeader.tsx`, `src/components/Footer.tsx` | Core | Accept logo, nav, social links, and contact info from tenant config. |
| Premium background | `src/components/3d/*`, `src/components/SafePremiumBackground.tsx` | Plugin | Move to `plugins/three-d-background/`; core uses a lightweight CSS fallback. |
| Price list | `src/components/UnifiedPriceList.tsx`, `src/components/pricing/*` | Core | Universal; accept currency/format from tenant config. |
| Procedure detail | `src/components/ProcedureDetail.tsx`, `src/features/procedures/components/TreatmentProcedureModal.tsx` | Core | Accept content from DB; allow plugin injection in `procedure-detail-extra` slot. |
| Staff / Team | `src/components/StaffGrid.tsx`, `src/components/TeamSection.tsx` | Core | Render from `staff` table; no hardcoded doctors. |
| Admin dashboard | `src/components/admin/AdminDashboard.tsx`, `src/app/[locale]/(admin)/*` | Core | Sidebar items generated from enabled features/plugins. |
| International pages | `src/components/international/*`, `src/app/[locale]/(marketing)/plastic-surgery-*-patients/*` | Plugin | Move to `plugins/medical-travel/` and `plugins/country-markets/`. |
| Chat widget | `src/components/ChatWidget.tsx` | Plugin | Render via `chat-widget` slot only when plugin enabled. |
| SEO Command Center UI | `src/components/admin/seo-command-center/*` | Plugin | Move to plugin; admin shell renders via plugin registry. |
| Booking / Consultation | `src/components/BookingWidget.tsx`, `src/components/ConsultationPage.tsx` | Core | Universal; accept availability rules from tenant config. |
| Partners | `src/components/Partners.tsx` | Configurable | Accept partner list from `partners` table or tenant config. |

### 9.3 Theme Modularization

Refactor `src/data/themePresets.ts` (2036 lines) into a generic theme system:

```typescript
// src/design-system/tokens/themeTemplates.ts
export const themeTemplates = {
  light: { /* generic light OKLCH tokens */ },
  dark: { /* generic dark OKLCH tokens */ },
  midnight: { /* generic midnight OKLCH tokens */ },
  luxury: { /* generic luxury clinic tokens */ },
  medical: { /* high-contrast accessible medical tokens */ },
};

// src/design-system/tokens/themeFactory.ts
export function buildThemePresets(branding: TenantConfig['branding']): ThemePreset[] {
  const base = themeTemplates[branding.themePresetId] ?? themeTemplates.light;
  return applyBrandColors(base, branding.customColors);
}
```

Files to create:
- `src/design-system/tokens/themeTemplates.ts` — generic templates with no ALIEN branding.
- `src/design-system/tokens/themeFactory.ts` — generates presets from tenant brand colors.
- `src/design-system/tokens/amcPreset.ts` — ALIEN palette as a tenant-specific preset.
- `src/contexts/ThemeConfigContext.tsx` — modified to load presets from `getTenantConfig()` or DB, not from hardcoded file.

### 9.4 Navigation Configuration

Create a centralized navigation builder:

```typescript
// src/config/navigation.ts
export function buildMarketingNav(tenantConfig: TenantConfig): NavItem[] {
  const enabledRoutes = [
    { id: 'home', path: '/', i18nKey: 'nav.home', default: true },
    { id: 'procedures', path: `/${tenantConfig.i18n.routeSlugs.procedures}`, i18nKey: 'nav.procedures', default: true },
    { id: 'staff', path: `/${tenantConfig.i18n.routeSlugs.staff}`, i18nKey: 'nav.staff', default: true },
    { id: 'pricing', path: `/${tenantConfig.i18n.routeSlugs.pricing}`, i18nKey: 'nav.pricing', default: true },
    { id: 'gallery', path: `/${tenantConfig.i18n.routeSlugs.gallery}`, i18nKey: 'nav.gallery', default: false },
    { id: 'news', path: `/${tenantConfig.i18n.routeSlugs.news}`, i18nKey: 'nav.news', default: false },
    { id: 'contact', path: `/${tenantConfig.i18n.routeSlugs.contact}`, i18nKey: 'nav.contact', default: true },
  ];

  return enabledRoutes.filter((route) => isRouteEnabled(route.id, tenantConfig));
}

export function buildAdminSidebar(tenantConfig: TenantConfig, plugins: LoadedPlugin[]): AdminNavItem[] {
  const coreItems = [
    { path: '/admin/dashboard', labelKey: 'admin.nav.dashboard', icon: 'LayoutDashboard' },
    { path: '/admin/staff', labelKey: 'admin.nav.staff', icon: 'Users' },
    { path: '/admin/procedures', labelKey: 'admin.nav.procedures', icon: 'Stethoscope' },
    { path: '/admin/bookings', labelKey: 'admin.nav.bookings', icon: 'Calendar' },
    { path: '/admin/patients', labelKey: 'admin.nav.patients', icon: 'UserCircle', plan: 'professional' },
  ];

  const pluginItems = plugins.flatMap((p) => p.manifest.provides.adminPages ?? []);

  return [...coreItems, ...pluginItems].filter((item) => isFeatureEnabled(item.id ?? item.path, tenantConfig));
}
```

### 9.5 Page Composition and Lazy Loading

- Wrap every page in a `MarketingPage` shell that reads `tenantConfig` and renders only enabled sections.
- Lazy-load heavy components via `dynamic()` with `ssr: false`:
  - 3D background (`plugins/three-d-background/`)
  - Chat widget (`plugins/chatbot/`)
  - Photo carousels and lightboxes
  - Admin plugin pages
- Use `Suspense` boundaries with skeletons that match the design system.

### 9.6 i18n Message Restructuring

Move all tenant-facing strings into `messages/*.json` and add a `routes` namespace for route labels and slugs:

```json
// messages/pl.json (excerpt)
{
  "nav": {
    "home": "Strona główna",
    "procedures": "Zabiegi",
    "staff": "Zespół",
    "pricing": "Cennik",
    "gallery": "Galeria",
    "news": "Aktualności",
    "contact": "Kontakt"
  },
  "routes": {
    "procedures": "zabiegi",
    "staff": "zespol",
    "pricing": "cennik",
    "gallery": "galeria",
    "news": "aktualnosci",
    "contact": "kontakt"
  }
}
```

Delete `ROUTE_LABELS` from `seoConfig.ts` and read from `messages` via `next-intl`.

### 9.7 Files to Create or Modify

| File | Action |
|------|--------|
| `src/config/navigation.ts` | Create marketing nav and admin sidebar builders |
| `src/design-system/tokens/themeTemplates.ts` | Create generic theme templates |
| `src/design-system/tokens/themeFactory.ts` | Create factory that builds presets from tenant branding |
| `src/design-system/tokens/amcPreset.ts` | Extract ALIEN palette into a tenant-specific preset |
| `src/contexts/ThemeConfigContext.tsx` | Modify to load presets from tenant config/DB |
| `src/app/[locale]/(marketing)/_pages/*` | Create canonical page implementations (Phase 2) |
| `next.config.ts` | Generate locale-aware rewrites from `tenantConfig.i18n.routeSlugs` |
| `messages/pl.json`, `messages/en.json`, `messages/de.json` | Add `routes.*` and `nav.*` namespaces; remove hardcoded route labels |
| `src/components/LandingHeader.tsx` | Accept nav items from `useNavigation()` |
| `src/components/Footer.tsx` | Accept contact/social/logo from tenant config |
| `src/components/Partners.tsx` | Accept partner list from tenant config or DB |

---

## 10. Technical Debt (Prioritized by Impact)

### P1 — Blocks SaaS Conversion (must be resolved before onboarding a second clinic)

| Issue | Current files | Why it blocks SaaS | Effort | Remediation |
|-------|---------------|--------------------|--------|-------------|
| Hardcoded clinic NAP/identity in TypeScript | `src/features/seo/services/seoConfig.ts`, `src/constants/schemas.ts`, `src/components/international/internationalData.ts` | A second clinic cannot change address, phone, doctors, or procedures without editing source code. | 2-3d | Move to `tenant.config.json` + `clinic_nap_settings` table + `staff`/`procedures` tables. |
| No tenant isolation in database | `src/db/schema.ts` (4888 lines), all repositories | All data is shared implicitly; no row-level isolation. | 3-5d | Add `tenants` table, add `tenant_id` to all business tables, update repositories. |
| Polish route slugs baked into filesystem | `src/app/[locale]/(marketing)/zabiegi/`, `cennik/`, `zespol/`, `nasze-centrum/`, etc. | Cannot change route slugs per locale or tenant without adding/removing directories. | 2-3d | Phase 1: generate rewrites from config. Phase 2: move to canonical `_pages` directory. |
| Monolithic middleware | `src/middleware.ts` (1122 lines) | WAF, auth, locale, cache, CSP, redirects, and performance headers are tightly coupled; cannot be configured per tenant. | 2-3d | Split into `src/middleware/*` composable units: `waf.ts`, `auth.ts`, `locale.ts`, `cache.ts`, `csp.ts`, `tenant.ts`. |
| Admin auth without tenant scoping | `src/server/services/auth/core/generateToken.ts`, `src/server/security/jwtSecret.ts`, all `requireAdmin()` | A single admin account can access all clinics; no org boundary. | 2-3d | Add `tenantId` to JWT payload; scope all admin APIs and repositories to tenant. |
| Hardcoded storage domains | `next.config.ts` lines 135-168 | R2 bucket and clinic domains are hardcoded; new clinic needs different storage. | 1d | Generate `remotePatterns` from `tenantConfig.deployment.r2PublicUrl` and custom domain. |

### P2 — Quality & Maintainability (high priority, can be parallelized)

| Issue | Current files | Why it matters | Effort | Remediation |
|-------|---------------|----------------|--------|-------------|
| Monolithic theme file | `src/data/themePresets.ts` (2036 lines) | ALIEN-specific colors and tokens hardcoded; difficult to generate new clinic themes. | 1-2d | Refactor into `themeTemplates.ts`, `themeFactory.ts`, `amcPreset.ts`. |
| SEO config duplicates database | `seoConfig.ts` DOCTORS/PROCEDURES vs `staff`/`procedures` tables | Source of truth conflict; DB updates don't reflect in SEO without code changes. | 1-2d | Delete arrays; generate schema and SEO metadata from DB. |
| 40+ hardcoded redirects | `next.config.ts` redirect section | ALIEN-specific redirect rules cannot be reused. | 1d | Move to `tenantConfig.redirects` and generate at build time. |
| Hardcoded CSP sources | `src/middleware.ts` lines 193-255 | Third-party domains are fixed per deployment. | 1d | Centralize in `src/config/securityDomains.ts` with tenant overrides. |
| ALIEN-specific env defaults | `.env.example` | New deployments inherit ALIEN URLs and credentials by default. | 0.5d | Replace defaults with placeholders; add `tenant.config.json` for ALIEN values. |
| `crudFactory.ts` is a stub | `src/server/repositories/crudFactory.ts` | Advertised as a shared CRUD factory but throws on every call. | 1d | Either implement it with tenant scoping or delete it and use explicit repositories. |
| Legacy Express/Vite remnants | `src/pages/`, `src/services/`, `src/hooks/`, `src/utils/` | Hybrid architecture creates confusion and duplicated patterns. | 3-5d | Migrate remaining wrappers to App Router; delete or archive legacy pages. |

### P3 — Scalability & Platform Maturity (required for true SaaS scale)

| Issue | Why it matters | Effort | Remediation |
|-------|----------------|--------|-------------|
| No event bus | Side effects are scattered; plugins cannot react to lifecycle events. | 2-3d | Implement `src/server/events/eventBus.ts` with typed events. |
| No plugin system | Optional features are embedded in core; cannot enable per tenant. | 3-5d | Implement plugin manifest, registry, slots, and lifecycle. |
| Storage/cache keys not tenant-scoped | Cross-tenant data leakage risk; cache collisions. | 1d | Prefix R2 keys and cache keys with tenant ID. |
| No DI container | Services are imported directly; hard to test and mock. | 2-3d | Create `src/server/container.ts` with tenant-scoped service resolution. |
| No tenant usage tracking | Cannot enforce quotas or bill by usage. | 2-3d | Create `tenant_usage` table and meter storage, API, bookings, emails. |
| No API versioning | Public API changes are breaking for integrations. | 2-3d | Introduce `/api/v1/` canonical routes with compatibility shims. |
| No OpenAPI documentation | Third-party integrations and admin clients lack contract. | 2-3d | Generate OpenAPI from DTOs and publish `public/openapi.json`. |
| No centralized configuration validation | Config errors are caught at runtime or not at all. | 1-2d | Add Zod schema for `TenantConfig` and validate at build + runtime. |

### P4 — Performance & Security Debt (ongoing)

| Issue | Current files | Remediation |
|-------|---------------|-------------|
| 3D background always loaded | `src/components/3d/*`, `PremiumBackground.tsx` | Make it a plugin and lazy-load only when `features.threeDBackground` is enabled. |
| Heavy client bundle from legacy wrappers | `src/app/[locale]/(marketing)/page.tsx` imports legacy Vite components | Migrate pages to Server Components where possible; keep only interactivity in Client Components. |
| Chatbot RAG context hardcoded | `src/server/services/chatbot/contextProvider.ts` | Move clinic context to tenant-configurable RAG source. |
| WAF allowed countries hardcoded | `src/middleware.ts`, `.env.example` | Read from `tenantConfig.security.wafAllowedCountries`. |

---

## 11. Migration Roadmap

The roadmap follows the **7-Phase Pipeline** with tenant awareness as a cross-cutting concern. Each phase is designed to be backward-compatible for the existing ALIEN production deployment.

### Phase 1 — Configuration Extraction (2-3 weeks)

**Complexity:** Low | **Risk:** Low | **Benefit:** High | **Master Codebase Checkpoint:** All ALIEN-specific values live in `tenant.config.json` and tenant-assets.

| Task | Files | Effort | Deliverable |
|------|-------|--------|-------------|
| Create `tenant.config.json` for ALIEN | `tenant.config.json`, `tenant-assets/alien/` | 1d | ALIEN tenant config with all current hardcoded values |
| Create config loader + Zod schema | `src/config/tenant.ts`, `src/config/tenant.schema.ts`, `src/config/defaults.ts` | 2d | `getTenantConfig()` with validation and env fallback |
| Refactor `seoConfig.ts` | `src/features/seo/services/seoConfig.ts` | 2d | NAP, doctors, procedures, route labels read from config/DB |
| Move doctors/procedures to DB | `src/db/schema.ts`, `src/data/staffData.ts`, seed scripts | 2d | `staff` and `procedures` tables populated with ALIEN data; TypeScript arrays deleted |
| Move route labels to i18n | `messages/pl.json`, `messages/en.json`, `messages/de.json` | 0.5d | `nav.*` and `routes.*` namespaces |
| Replace hardcoded schema | `src/constants/schemas.ts`, `src/lib/medicalSchema.ts` | 1d | Dynamic schema builder from config/DB |
| Clean `.env.example` | `.env.example` | 0.5d | Placeholder defaults; ALIEN values moved to tenant config |
| Build `isFeatureEnabled` helper | `src/config/features.ts` | 0.5d | Feature flag system for plugins |

**Total: ~8 days**

**Validation gates:** `npm run typecheck`, `npm run lint`, `npm run build`, manual SEO/schema parity check on ALIEN staging.

### Phase 2 — Database Multi-Tenancy (3-4 weeks)

**Complexity:** Medium | **Risk:** High (data migration)** | **Benefit:** High | **Master Codebase Checkpoint:** All business tables carry `tenant_id` and default tenant is ALIEN.

| Task | Files | Effort | Deliverable |
|------|-------|--------|-------------|
| Create tenant meta tables | `src/db/schema.ts`, migrations | 1d | `tenants`, `tenant_domains`, `tenant_subscriptions`, `tenant_usage` |
| Add `tenant_id` to P0 tables | schema + migrations for `staff`, `procedures`, `services`, `news`, `bookings`, `patients`, `admin_users`, `contact_messages`, `testimonials`, `price_catalog_entries`, `clinic_nap_settings` | 3d | Nullable columns added, backfilled with ALIEN tenant, enforced `NOT NULL` |
| Update unique indexes | migration scripts | 1d | Composite `(tenant_id, slug)` unique indexes |
| Update repositories | `src/server/repositories/*.repository.ts` | 3d | All queries scoped to `getTenantContext().tenantId` |
| Update auth/JWT | `src/server/services/auth/core/generateToken.ts`, `src/server/security/jwtSecret.ts`, middleware | 2d | JWT carries `tenantId`; admin APIs enforce tenant boundary |
| Scope storage/cache/logs | `src/lib/r2.ts`, `src/lib/cache/*`, `src/lib/logger.ts` | 2d | Tenant-prefixed keys and log fields |
| Seed/migrate ALIEN data | `scripts/migrate-alien-to-tenant.ts` | 1d | All existing rows assigned to `alien-default` tenant |

**Total: ~14 days**

**Validation gates:** DB migration tests, data isolation audit (superadmin cannot see other tenant data), regression tests on ALIEN staging.

### Phase 3 — Middleware & Configuration Runtime (2-3 weeks)

**Complexity:** Medium | **Risk:** Medium | **Benefit:** High | **Master Codebase Checkpoint:** Middleware is composable and tenant-configurable.

| Task | Files | Effort | Deliverable |
|------|-------|--------|-------------|
| Split monolithic middleware | `src/middleware.ts` → `src/middleware/tenant.ts`, `waf.ts`, `csp.ts`, `auth.ts`, `locale.ts`, `cache.ts`, `rateLimit.ts` | 3d | Composable middleware units with clear responsibilities |
| Tenant resolution | `src/server/context/tenantContext.ts`, `src/middleware/tenant.ts` | 2d | Subdomain, custom domain, header, and JWT resolution |
| Dynamic CSP/WAF | `src/config/securityDomains.ts`, `src/middleware/csp.ts`, `src/middleware/waf.ts` | 2d | CSP and WAF rules from tenant config |
| Theme factory | `src/design-system/tokens/themeTemplates.ts`, `themeFactory.ts`, `amcPreset.ts` | 2d | Generic themes + ALIEN preset |
| Navigation builder | `src/config/navigation.ts` | 1d | Marketing nav and admin sidebar from config + plugins |
| API v1 versioning | `src/app/api/v1/` | 1d | Versioned routes with compatibility shims |

**Total: ~11 days**

**Validation gates:** Lighthouse CI, WAF/CSP header tests, tenant resolution tests, build clean.

### Phase 4 — Multi-Tenancy UI & Billing (2-3 weeks)

**Complexity:** High | **Risk:** Medium | **Benefit:** High | **Master Codebase Checkpoint:** Superadmin can create and manage tenants from the admin UI.

| Task | Files | Effort | Deliverable |
|------|-------|--------|-------------|
| Tenant-aware admin dashboard | `src/app/[locale]/(admin)/tenants/`, `src/components/admin/AdminDashboard.tsx` | 3d | Tenant list, create/edit tenant, subscription management |
| Add `tenant_id` to P1/P2 tables | schema + migrations for gallery, media, translations, analytics, chatbot | 2d | Optional features scoped to tenant |
| Subscription/billing tables | `src/db/schema.ts`, `src/server/services/billingService.ts` | 2d | Stripe-ready subscription and usage tables |
| Per-tenant rate limits | `src/server/utils/rateLimit.ts`, `src/middleware/rateLimiting.ts` | 1d | Plan-aware rate limiting |
| Superadmin RBAC | `src/server/services/auth/core/permissions.ts`, `middleware.ts` | 2d | Cross-tenant superadmin vs clinic admin separation |
| Tenant onboarding flow | `src/app/[locale]/(admin)/onboarding/page.tsx` | 2d | Wizard to create tenant, admin user, and NAP |

**Total: ~13 days**

**Validation gates:** Role-based access tests, tenant isolation tests, billing table integrity tests.

### Phase 5 — Plugin Architecture (3-4 weeks)

**Complexity:** High | **Risk:** Medium | **Benefit:** Medium | **Master Codebase Checkpoint:** Core platform has no ALIEN-specific optional features; plugins are optional per tenant.

| Task | Files | Effort | Deliverable |
|------|-------|--------|-------------|
| Plugin manifest + registry | `src/plugins/pluginManifest.schema.ts`, `src/plugins/registry.ts`, `plugin_registry` table | 3d | Plugin system core |
| Event bus | `src/server/events/eventBus.ts` | 2d | Typed event bus with sync handlers |
| Extract chatbot | `plugins/chatbot/` | 2d | Chatbot as optional plugin |
| Extract SEO Command Center | `plugins/seo-command-center/` | 3d | Premium SEO tooling as plugin |
| Extract medical travel | `plugins/medical-travel/` | 2d | International patient wizard as plugin |
| Extract 3D background | `plugins/three-d-background/` | 1d | WebGL background as plugin |
| Plugin admin UI | `src/components/admin/PluginManager.tsx` | 2d | Enable/disable plugins per tenant |

**Total: ~15 days**

**Validation gates:** Plugin load tests, event bus tests, build with all plugins disabled and enabled.

### Phase 6 — Master Codebase Template Generation (2-3 weeks)

**Complexity:** Medium | **Risk:** Low | **Benefit:** High | **Master Codebase Checkpoint:** A new clinic can be generated from the master repo in minutes.

| Task | Files | Effort | Deliverable |
|------|-------|--------|-------------|
| CLI generator | `packages/create-clinic/` or `cli/create-clinic.ts` | 3d | `npx create-clinic --config ./tenant.config.json` |
| Template repo structure | `templates/default/`, `templates/medical/`, `templates/service/` | 2d | Reusable project templates |
| Cloudflare deployment automation | `scripts/deploy-tenant.ts` | 2d | Create Cloudflare project, env vars, domain, deploy |
| Asset sync | `scripts/sync-tenant-assets.ts` | 1d | Upload tenant assets to R2 and configure public URLs |
| Master→client sync strategy | `.github/workflows/sync-template.yml`, `docs/MASTER_SYNC.md` | 2d | Documented strategy for propagating updates |

**Total: ~10 days**

**Validation gates:** Generate a test clinic, run build, verify unique tenant config, deploy to staging.

### Phase 7 — Production Hardening (2-3 weeks)

**Complexity:** Medium | **Risk:** Low | **Benefit:** Medium | **Master Codebase Checkpoint:** Platform is ready for multiple production clinics.

| Task | Files | Effort | Deliverable |
|------|-------|--------|-------------|
| E2E multi-tenant tests | `tests/e2e/tenant-isolation.spec.ts`, `tests/e2e/onboarding.spec.ts` | 3d | Playwright tests covering tenant isolation and onboarding |
| Data isolation audit | `scripts/tenant-isolation-audit.ts` | 1d | Automated check that no query leaks across tenants |
| Multi-tenant load testing | `scripts/load/multi-tenant-capacity.k6.js` | 2d | k6 script simulating concurrent tenants |
| GDPR per-tenant review | `docs/GDPR_TENANT_GUIDE.md`, compliance tests | 1d | DPO, consent, data export/deletion per tenant |
| Monitoring dashboards | `observability/dashboards/tenant-overview.json` | 1d | Per-tenant telemetry dashboard |
| Onboarding/offboarding runbook | `docs/TENANT_ONBOARDING_RUNBOOK.md` | 1d | Step-by-step process for new and departing clinics |

**Total: ~9 days**

**Validation gates:** All CI checks pass, isolation audit passes, load test passes, GDPR review signed off.

### Estimated Total Effort

- **Total engineering days:** ~80 days
- **With 1 senior engineer:** ~16-18 weeks (including validation and buffer)
- **With 2 senior engineers in parallel:** ~8-10 weeks
- **With 3 engineers (backend, frontend, DevOps):** ~6-8 weeks

---

## 12. Final Deliverables

### 12.1 Target Architecture (textual)

```
┌──────────────────────────────────────────────────────────────────┐
│                     ALIEN SaaS Platform                            │
├──────────────────────────────────────────────────────────────────┤
│  EDGE LAYER (Cloudflare Edge / Middleware)                           │
│  ┌─────────┐ ┌──────┐ ┌─────┐ ┌────────┐ ┌──────────────────┐  │
│  │ Tenant  │ │ WAF  │ │ CSP │ │ Auth   │ │ Rate Limiting    │  │
│  │ Resolve │ │      │ │     │ │ (JWT)  │ │ (per-tenant)     │  │
│  └─────────┘ └──────┘ └─────┘ └────────┘ └──────────────────┘  │
├──────────────────────────────────────────────────────────────────┤
│  APP LAYER (Next.js App Router)                                  │
│  ┌──────────────────┐ ┌──────────────────┐ ┌─────────────────┐  │
│  │ Marketing Pages  │ │ Admin Dashboard  │ │ API Routes      │  │
│  │ (configurable    │ │ (plugin-aware    │ │ (tenant-scoped, │  │
│  │  slugs/sections) │ │  sidebar)        │ │  versioned)     │  │
│  └──────────────────┘ └──────────────────┘ └─────────────────┘  │
├──────────────────────────────────────────────────────────────────┤
│  SERVICE LAYER                                                   │
│  ┌───────────┐ ┌──────────┐ ┌──────────┐ ┌──────────────────┐  │
│  │ Tenant    │ │ Booking  │ │ Patient  │ │ Content/SEO      │  │
│  │ Config    │ │ Service  │ │ Service  │ │ Service          │  │
│  └───────────┘ └──────────┘ └──────────┘ └──────────────────┘  │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ Plugin System (event bus, hooks, component slots)         │   │
│  └──────────────────────────────────────────────────────────┘   │
├──────────────────────────────────────────────────────────────────┤
│  DATA LAYER                                                      │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────────────┐  │
│  │ Drizzle  │ │ R2       │ │ Cache    │ │ Event Bus        │  │
│  │ ORM +    │ │ Storage  │ │ (tenant  │ │ (audit, hooks)   │  │
│  │ tenant   │ │ (scoped) │ │  scoped) │ │                  │  │
│  │ scoping  │ │          │ │          │ │                  │  │
│  └──────────┘ └──────────┘ └──────────┘ └──────────────────┘  │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │ PostgreSQL (Neon) — shared DB, tenant_id row isolation    │   │
│  └──────────────────────────────────────────────────────────┘   │
└──────────────────────────────────────────────────────────────────┘
```

### 12.2 Folder Structure Proposal

```
src/
  app/
    api/v1/                    # Versioned API routes
    [locale]/
      (admin)/                 # Admin pages
      (marketing)/             # Public pages (slug rewrites per tenant)
    i18n/
    providers/
  config/
    tenant.ts                  # Tenant config loader
    tenant.schema.ts           # Zod validation
    defaults.ts                # Default values
    navigation.ts              # Dynamic nav builder
  db/
    schema.ts                  # With tenant_id columns
    drizzle.ts
  server/
    context/
      tenantContext.ts         # AsyncLocalStorage tenant context
    controllers/
    repositories/              # All with tenant scoping
    services/
    dto/                       # Standardized DTOs
    events/
      eventBus.ts              # Event bus for plugins
    adapters/
      notification.ts          # Notification adapter pattern
    container.ts               # Simple DI container
  features/
    seo/                       # SEO reads from config/DB
  plugins/                     # Plugin loading infrastructure
  data/
    themeTemplates.ts          # Generic templates
    themeFactory.ts            # Generates from tenant branding
packages/
  plugin-sdk/                  # Plugin manifest types, hooks
  platform-config/             # TenantConfig types, Zod schemas
```

### 12.3 Propagation Strategy (Master → Client Repos)

**Recommended: Monorepo with tenant config overlays**

1. **Master repo** contains all platform code + plugin packages
2. Each client gets a `tenant.config.json` + `tenant-assets/` directory
3. CI/CD reads tenant config → builds with tenant-specific env/rewrites
4. Cloudflare project per tenant, same repo, different build config
5. Shared `packages/` published to private npm for clients wanting separate repos

**Sync strategy for separate repos:**
- Use git subtree or npm packages for shared platform code
- Tenant repos contain only: `tenant.config.json`, `tenant-assets/`, overrides
- Platform updates published as semver packages; tenants upgrade at their pace
- Breaking changes documented in CHANGELOG with migration guides

### 12.4 Technology Improvements

| Current | Recommended | Rationale |
|---------|------------|-----------|
| No API versioning | `/api/v1/` prefix | Safe breaking changes |
| Direct repo imports | Simple DI container | Testability, tenant isolation |
| Hardcoded CSP | Config-driven CSP builder | Per-tenant third-party integrations |
| Single JWT secret | Per-tenant or namespaced secrets | Tenant isolation |
| No event system | Lightweight event bus | Plugin architecture, decoupling |
| No usage tracking | `tenant_usage` table | Billing, quota enforcement |

### 12.5 Long-Term Evolution Strategy

1. **Year 1:** Phases 1-4 — config extraction, tenant isolation, multi-tenancy
2. **Year 1-2:** Phases 5-7 — plugin system, template generation, hardening
3. **Year 2:** Expand beyond medical — abstract "MedicalClinic" to "ServiceBusiness"
4. **Year 2-3:** Marketplace for plugins; third-party developers can build extensions
5. **Year 3+:** Consider microservices extraction for booking, patient, billing if scale demands

### 12.6 Prioritized TODO List

1. ☐ Create `src/config/tenant.ts` + `tenant.schema.ts` + `defaults.ts`
2. ☐ Create `tenant.config.json` with current ALIEN values
3. ☐ Refactor `seoConfig.ts` — replace hardcoded constants with config reads
4. ☐ Delete `DOCTORS` array — use `staff` table for SEO
5. ☐ Delete `PROCEDURES` array — use `procedures` table for SEO
6. ☐ Replace `DEFAULT_SCHEMA_CONFIG` with tenant-config factory
7. ☐ Move `ROUTE_LABELS` to `messages/*.json`
8. ☐ Clean `.env.example` of ALIEN-specific defaults
9. ☐ Create `tenants` table + migration
10. ☐ Add `tenant_id` to P0 tables (staff, procedures, bookings, patients, etc.)
11. ☐ Add `tenantId` to JWT payload
12. ☐ Create `src/server/context/tenantContext.ts`
13. ☐ Thread `tenantId` through all repositories
14. ☐ Scope R2 keys by tenant
15. ☐ Scope cache keys by tenant
16. ☐ Split `middleware.ts` into composable modules
17. ☐ Build tenant config admin UI
18. ☐ Dynamic CSP/WAF from tenant config
19. ☐ Theme factory from tenant branding
20. ☐ Tenant resolution (subdomain/domain)
21. ☐ Subscription/billing tables
22. ☐ Super-admin management panel
23. ☐ Plugin manifest + registry + event bus
24. ☐ Extract chatbot, SEO CC, medical travel as plugins
25. ☐ CLI template generator
26. ☐ E2E multi-tenant tests
27. ☐ Tenant onboarding runbook

**Total estimated effort: ~79 engineering days (~16 weeks with 1 engineer)**

---

## 13. 31-System Mesh Alignment Analysis

The 31-System Mesh is the production-grade multi-agent orchestration platform governing all ALIEN engineering. This section maps the SaaS transformation against each mesh cluster and subsystem, identifying alignment, gaps, and required mesh-level changes.

### 13.1 Mesh Topology vs SaaS Architecture

```
31-SYSTEM MESH CLUSTERS                    SAAS TRANSFORMATION LAYER
─────────────────────────                  ────────────────────────────
COGNITIVE (1,2,3,6,7)          ◄──────────  Tenant Config Resolution
  1. Secure Tool Wrapping                   (tenant context in all tool actions)
  2. Dynamic Skill Registry                 (per-tenant skill activation)
  3. Sub-Agent Orchestration                (tenant-scoped task queues)
  6. Prompt Templating                      (tenant brand voice in prompts)
  7. Persistent Memory                      (tenant-scoped memory records)

INFRASTRUCTURE (4,5,8,10,18,19) ◄─────────  Multi-Tenancy Core
  4. Structured Logging                     (tenant_id in all log events)
  5. Validation Pipeline                    (per-tenant gate thresholds)
  8. Security & Compliance                  (tenant-scoped PII, RBAC)
  10. CWV Performance                       (per-tenant budgets)
  18. Analytics Intelligence                (tenant-isolated metrics)
  19. Deployment Intelligence               (per-tenant canary/rollback)

GROWTH (9,12,13,14,15,20)      ◄──────────  Client Configuration
  9. SEO Intelligence                       (per-tenant keywords, schema)
  12. CRO System                            (per-tenant funnel config)
  13. E-E-A-T Engine                        (tenant medical credentials)
  14. Structured Data                       (per-tenant JSON-LD from DB)
  15. Internal Linking                      (per-tenant link graph)
  20. Trust Signals                         (per-tenant testimonials/certs)

POLISH (11,16,17)              ◄──────────  Branding & Theme
  11. UX Microinteractions                  (theme-driven CTA rhythm)
  16. Brand Consistency                     (per-tenant design tokens)
  17. Accessibility                         (universal — no tenant change)

ORCHESTRATOR (21)              ◄──────────  Completion Gatekeeper
  21. Final Polish                          (tenant-aware certification)
```

### 13.2 Per-Subsystem Impact Assessment

#### Cognitive Cluster

| System | Impact | Required Changes | Priority |
|--------|--------|-----------------|----------|
| **S1 — Secure Tool Wrapping** | **Medium** | Tool actions must propagate `tenantId` context. `safe_file_edit` and `safe_apply_patch` envelope checks need tenant-scoped path validation (prevent cross-tenant file access). | P2 |
| **S2 — Dynamic Skill Registry** | **High** | Skills must become tenant-activatable. `skills.json` gains a `requiredFeature` field mapping to `TenantConfig.features.*`. The `select_skills()` function filters by tenant's enabled features before ranking. | P2 |
| **S3 — Sub-Agent Orchestration** | **High** | Task queues and agent assignments must carry `tenantId`. `assign_sub_agents()` must not cross tenant boundaries. Parallel execution respects per-tenant concurrency limits. | P3 |
| **S6 — Prompt Templating** | **Medium** | System prompts reference clinic-specific tone. Template variables must include `{clinic_name}`, `{clinic_specialty}`, `{brand_voice}` from tenant config rather than hardcoded "Art Medical Center" references. | P1 |
| **S7 — Persistent Memory** | **High** | `task_history.json` and all memory records must be tenant-scoped. `TaskHistory` class needs `tenant_id` field. Memory retrieval filters by tenant. Cross-tenant memory access is a security violation. | P3 |

#### Infrastructure Cluster

| System | Impact | Required Changes | Priority |
|--------|--------|-----------------|----------|
| **S4 — Structured Logging** | **High** | Every `OperationLog` entry must include `tenant_id`. Correlation IDs become `{tenant_slug}:{uuid}`. Log queries filter by tenant for admin dashboards. Maps directly to `src/lib/logger.ts` changes. | P1 |
| **S5 — Validation Pipeline** | **Medium** | Gate thresholds may vary by tenant subscription plan (e.g., enterprise gets stricter CWV gates). `validate_gate()` accepts tenant context. The existing `alien-infrastructure/validation/` pipeline adds tenant awareness. | P2 |
| **S8 — Security & Compliance** | **Critical** | PII redaction rules remain universal. RBAC must enforce tenant boundaries — an admin user with `tenantId=A` must never access `tenantId=B` resources. This is the **security foundation** of multi-tenancy. Maps to: `src/server/security/*`, `src/middleware.ts`, JWT claims. | P0 |
| **S10 — CWV Performance** | **Low** | Performance budgets (`ROUTE_PERFORMANCE_BUDGETS` in `next.config.ts`) become per-tenant configurable. Most optimization is universal. Lighthouse CI runs per-tenant deployment. | P3 |
| **S18 — Analytics Intelligence** | **High** | All analytics events (`site_visits`, `site_visit_events`) must be tenant-scoped. Dashboards show only tenant-owned data. Consent signals are per-tenant. Maps to observability layer changes. | P2 |
| **S19 — Deployment Intelligence** | **High** | Canary rollouts and feature flags become per-tenant. Rollback triggers must not affect other tenants. Feature flag evaluation: `isFeatureEnabled(flag, tenantId)`. Maps to `src/server/rollout/*`. | P3 |

#### Growth Cluster

| System | Impact | Required Changes | Priority |
|--------|--------|-----------------|----------|
| **S9 — SEO Intelligence** | **Critical** | This is the **most impacted system**. All SEO config is currently hardcoded (`seoConfig.ts:682-748`). Must become fully dynamic: site URL, clinic NAP, doctors, procedures, keywords — all from DB per tenant. Route labels from i18n. Hreflang from tenant locale config. | P0 |
| **S12 — CRO System** | **Medium** | Funnel definitions, CTA copy, and consultation flow become tenant-configurable. The concierge/consultation booking path adapts to each clinic's specialties. | P2 |
| **S13 — E-E-A-T Engine** | **Medium** | Authority signals (doctor credentials, certifications, founding date) come from per-tenant `staff` table and `clinic_nap_settings`. Medical-safe copy rules remain universal. | P1 |
| **S14 — Structured Data** | **Critical** | `DEFAULT_SCHEMA_CONFIG` and `medicalClinicSchema` must be generated from DB per tenant. JSON-LD (MedicalClinic, Physician, FAQPage, BreadcrumbList) reads from tenant config + DB tables. No more hardcoded schema constants. | P0 |
| **S15 — Internal Linking** | **Low** | Link graph is already per-content-entity. Once content is tenant-scoped, linking graph inherits isolation automatically. Orphan detection runs per-tenant. | P3 |
| **S20 — Trust Signals** | **Medium** | Testimonials, review schema (rating 4.8, 127 reviews hardcoded in `advancedSchemaEngine.ts`), trust badges — all from per-tenant DB. No hardcoded review stats. | P1 |

#### Polish Cluster

| System | Impact | Required Changes | Priority |
|--------|--------|-----------------|----------|
| **S11 — UX Microinteractions** | **Low** | CTA rhythm and interaction patterns are design-system-level. They adapt via theme tokens which become per-tenant. No structural change needed. | P3 |
| **S16 — Brand Consistency** | **High** | The `DESIGN.md` token registry and `themePresets.ts` must become tenant-driven. `verify_brand_consistency()` in the Python runtime must read tenant tokens. The `BrandVerificationResult` validates against tenant-specific color palette, not hardcoded ALIEN beige/plum. | P1 |
| **S17 — Accessibility** | **None** | WCAG AAA enforcement is universal. No tenant-specific accessibility rules. Remains unchanged. | — |

#### Orchestrator

| System | Impact | Required Changes | Priority |
|--------|--------|-----------------|----------|
| **S21 — Final Polish Orchestrator** | **Medium** | `FinalPolishOrchestrator.validate_completion()` must accept tenant context. Completion certification includes tenant-specific brand checks. The `CompletionDiagnostic` dataclass gains `tenant_id` field. Spacing violations validate against tenant's grid base (if customized). | P2 |

### 13.3 7-Phase Pipeline — SaaS Adaptation

| Phase | Current Behavior | SaaS Adaptation |
|-------|-----------------|-----------------|
| **ANALYZE** | Checks E-E-A-T, accessibility, analytics against ALIEN standards | Loads tenant config first; validates against tenant-specific E-E-A-T signals (staff credentials from DB) |
| **PRUNE** | Removes dead code, detects orphan pages | Orphan detection per-tenant; pruning only affects tenant-scoped content |
| **UPGRADE** | Library upgrades, schema changes | Migrations must be tenant-safe (add `tenant_id` columns backward-compatibly) |
| **OPTIMIZE** | CWV budgets, critical CSS, caching | Performance budgets configurable per tenant; cache keys tenant-scoped |
| **VALIDATE** | typecheck + lint + build + tests | Tests must exercise multi-tenant isolation; tenant context fixtures |
| **POLISH** | Brand consistency, UX rhythm, spacing | Validates against tenant design tokens, not hardcoded ALIEN palette |
| **GROWTH** | SEO, CRO, structured data, trust signals | All growth metrics scoped to tenant; schema from DB not code |

### 13.4 Skill Registry — Feature Gating

The `skills/skills.json` (33 ALIEN skills + 156 ECC skills) must support feature-gated activation:

```json
{
  "id": "seo_command_center_optimization",
  "requiredFeature": "seoCommandCenter",
  "systems": [9, 14, 15],
  "description": "..."
}
```

**Routing logic change in `select_skills()`:**
```python
def select_skills(intent: str, tenant_config: TenantConfig) -> List[Skill]:
    candidates = semantic_match(intent, all_skills)
    return [s for s in candidates if s.requiredFeature is None 
            or tenant_config.features.get(s.requiredFeature, False)]
```

### 13.5 Event Bus — Tenant-Scoped Events

The `ClusterIsolatedEventBus` (defined in `runtime/events.py`) must propagate tenant context:

```python
@dataclass(frozen=True)
class DomainEvent:
    event_id: str
    event_type: str
    timestamp: datetime
    source_system: SystemId
    source_cluster: Cluster
    correlation_id: str
    tenant_id: str             # ← NEW: tenant isolation
    payload: Dict[str, Any]
    priority: EventPriority
```

**Cross-tenant event isolation rule:** Events published with `tenant_id=A` are never delivered to subscribers in `tenant_id=B` context.

### 13.6 Configuration Hierarchy — Mesh + SaaS Merged

```
┌──────────────────────────────────────────────────────┐
│ Tenant-specific override (DB: tenants.config JSONB)  │ ← Highest
├──────────────────────────────────────────────────────┤
│ Environment Variables (ALIEN_* / NEXT_PUBLIC_*)         │
├──────────────────────────────────────────────────────┤
│ Local Config File (tenant.config.json)                │
├──────────────────────────────────────────────────────┤
│ Mesh Runtime Config (config/runtime.json)             │
├──────────────────────────────────────────────────────┤
│ Schema-Defined Defaults (src/config/defaults.ts)      │ ← Lowest
└──────────────────────────────────────────────────────┘
```

This extends the mesh's existing ADR-005 (Hierarchical Configuration) with a tenant-specific top layer.

### 13.7 Boundary Enforcement — Multi-Tenant Addition

The mesh enforces cluster boundaries via `ClusterIsolatedEventBus`. For SaaS, add a **Tenant Boundary** enforcement layer:

| Boundary | Enforcement Point | Violation Response |
|----------|------------------|--------------------|
| **Cluster** | `runtime/events.py` — event flow direction | `PermissionError` |
| **Tenant** | `src/server/context/tenantContext.ts` — data access | 403 Forbidden + security audit event |
| **Feature** | `select_skills()` — skill activation | Skill filtered from results |
| **Subscription** | `tenant_subscriptions.plan` — API access | 402 Payment Required |

### 13.8 ALIEN.py — Required Modifications

The master launcher (`ALIEN.py`, 6536 lines) needs these changes for SaaS:

| Area | Current | Required |
|------|---------|----------|
| `_register_default_subagents()` | Fixed agent registry | Add `tenant_context` param; filter agents by tenant features |
| `select_skills()` | Returns all matching skills | Filter by `tenant_config.features` |
| `assign_sub_agents()` | Global task queue | Tenant-scoped queues with isolation |
| `OperationLog` schema | `actor` field | Add `tenant_id` field |
| `_SKILL_EMBEDDING_DIMENSIONS` | 256D global | No change (embeddings are universal) |
| PII scrubbing | Global rules | Per-tenant PII categories (some clinics handle different data types) |
| `allowed_commands.json` | Global allowlist | Extend with per-tenant command restrictions |

### 13.9 Mesh-Aligned Migration Phases

Mapping the SaaS roadmap to mesh clusters affected:

| SaaS Phase | Mesh Clusters Affected | Systems Modified |
|------------|----------------------|------------------|
| **Phase 1 (Config extraction)** | Growth, Polish | S9, S14, S16, S20 |
| **Phase 2 (Core refactoring)** | Infrastructure | S4, S5, S8, S18, S19 |
| **Phase 3 (Config system)** | All | S6 (templates), S16 (brand), S21 (certification) |
| **Phase 4 (Multi-tenancy)** | Cognitive, Infrastructure | S1, S3, S7, S8, S4 |
| **Phase 5 (Plugin arch)** | Cognitive | S2, S3 (skill registry + agent orchestration) |
| **Phase 6 (Template gen)** | Orchestrator | S19, S21 |
| **Phase 7 (Hardening)** | Infrastructure | S5, S8, S17 |

### 13.10 Risk Assessment (Mesh-Specific)

| Risk | Mesh System | Impact | Mitigation |
|------|-------------|--------|------------|
| Tenant data leak via cached skill results | S2, S7 | Critical | Tenant-scoped cache keys; memory isolation in `TaskHistory` |
| Cross-tenant event delivery | S4, S18 | High | `tenant_id` mandatory on all `DomainEvent`; bus enforces isolation |
| Brand verification using wrong tokens | S16, S21 | Medium | `verify_brand_consistency()` accepts `TenantTokens` param |
| SEO schema hardcoded fallback activated | S9, S14 | High | Remove all fallback constants; fail loudly if tenant config missing |
| Agent assigned to wrong tenant task | S3 | Critical | Task queue isolation; agent context carries verified `tenant_id` |
| Logging exposes cross-tenant data | S4, S8 | Critical | PII redaction + tenant-id filtering in all log queries |

### 13.11 Validation Gates — SaaS Extension

The mesh's System 5 (Validation Pipeline) needs new gates for multi-tenancy:

```python
MULTI_TENANT_GATES = [
    "tenant_isolation_test",       # No cross-tenant data access in queries
    "tenant_config_completeness",  # All required config fields populated
    "tenant_branding_consistency", # Theme tokens validate against DESIGN.md structure
    "tenant_schema_migration",     # tenant_id columns exist and are NOT NULL
    "tenant_subscription_valid",   # Tenant subscription active, not expired
]
```

These gates run as part of the **VALIDATE** phase for any tenant-scoped change.

### 13.12 Summary — Mesh Alignment Score

| Cluster | Alignment | Gap Size | Key Action |
|---------|-----------|----------|------------|
| **Cognitive** | 40% | Large | Tenant context propagation through skills, agents, memory |
| **Infrastructure** | 60% | Medium | Tenant-scoped logging, RBAC boundaries, analytics isolation |
| **Growth** | 20% | **Critical** | All SEO/CRO/schema systems read from hardcoded constants |
| **Polish** | 70% | Small | Brand tokens need tenant parameterization |
| **Orchestrator** | 50% | Medium | Completion certification needs tenant context |

**Overall mesh readiness for SaaS: ~45%**

The Growth cluster is the biggest gap — System 9 (SEO) and System 14 (Structured Data) are fully hardcoded to ALIEN. Infrastructure has good foundations (logging, security) but lacks tenant isolation. Cognitive needs tenant context threading but the architecture supports it cleanly. Polish is mostly ready since the theme system already supports multiple presets.

### 13.13 Recommended Mesh-First Execution Order

1. **S8 (Security)** — Add tenant RBAC to auth + middleware (foundation for everything)
2. **S9 + S14 (SEO + Schema)** — Extract hardcoded data to DB/config (biggest gap)
3. **S4 (Logging)** — Add `tenant_id` to all logs (observability foundation)
4. **S16 (Brand)** — Parameterize design tokens (enables multi-brand)
5. **S2 (Skill Registry)** — Feature-gate skills per tenant
6. **S3 + S7 (Agents + Memory)** — Tenant-scoped orchestration
7. **S21 (Orchestrator)** — Tenant-aware completion certification

---

## 14. Master Codebase Strategy: Generating Independent Client Repositories

The central requirement is to convert the ALIEN codebase from a single-client artifact into a **reusable master platform** that can generate independent client repositories with minimal source changes. This section defines the recommended strategy, repository structure, and synchronization mechanism.

### 14.1 Recommended Model: Monorepo with Tenant Config Overlays

The simplest and most maintainable model is a **monorepo containing the master platform plus all tenant overlays**. Each client deployment is a branch or a separate Cloudflare project that builds from the same repository using a different `tenant.config.json` and `tenant-assets/{slug}/` directory.

**Why this model:**
- A single codebase reduces drift and duplicate bug fixes.
- Tenant-specific data is isolated in configuration files, not scattered in source code.
- Platform improvements can be merged once and deployed to all tenants after validation.
- Cloudflare supports multiple projects from one repository with different build configurations.
- Git branches or tags can represent production snapshots per tenant.

**Repository structure:**
```
ALIEN-PLATFORM/                          # Master repo (this repository)
├── src/                               # Core platform code (tenant-agnostic)
├── plugins/                           # Optional plugin packages
├── packages/
│   ├── plugin-sdk/                    # Types and hooks for plugin authors
│   ├── platform-config/               # TenantConfig types, Zod schemas, validation
│   └── create-clinic/                 # CLI package to generate client repos
├── templates/
│   ├── default/                       # Minimal clinic template
│   ├── medical/                       # Medical clinic template (ALIEN default)
│   └── service/                       # Generic service-business template
├── tenant-assets/
│   └── alien/                           # ALIEN-specific assets (logos, photos, fonts)
├── tenant.config.json                 # Default ALIEN tenant config (for local dev)
├── .env.example                       # Platform-wide env placeholders
├── cloudflare.json
├── docs/
│   ├── MASTER_SYNC.md                 # How to propagate updates to client repos
│   ├── TENANT_ONBOARDING_RUNBOOK.md
│   └── API_VERSIONING.md
└── scripts/
    ├── seed-tenant.ts
    ├── migrate-alien-to-tenant.ts
    ├── clone-tenant.ts
    ├── deploy-tenant.ts
    └── sync-tenant-assets.ts
```

### 14.2 Client Repository Generation Workflow

A client repository is derived from the master via a CLI generator. The generator copies the master template, applies the tenant config, replaces tenant assets, and produces a ready-to-deploy client project.

```bash
# Generate a new clinic client repository
npx create-clinic \
  --template medical \
  --config ./clients/berlin-aesthetics/tenant.config.json \
  --output ./clients/berlin-aesthetics \
  --deploy cloudflare
```

**What the CLI does:**
1. Clones or copies the `templates/{template}/` directory.
2. Symlinks or copies the `src/` and `plugins/` directories from the master (or uses npm package dependencies).
3. Writes `tenant.config.json` and `tenant-assets/{slug}/` to the client directory.
4. Generates `next.config.ts` rewrites from `tenantConfig.i18n.routeSlugs`.
5. Generates `.env` from tenant config and a master env template.
6. Runs `npm install`, `npm run typecheck`, `npm run lint`, `npm run build`.
7. Optionally creates a Cloudflare project and deploys.

### 14.3 Two Deployment Patterns

**Pattern A: Same Repository, Multiple Cloudflare Projects (recommended for 10-50 tenants)**
- The master repo contains all code and all tenant configs.
- Each tenant has a Cloudflare project linked to the same repo but with a different `TENANT_SLUG` env variable.
- The build reads `tenant.config.json` and `tenant-assets/{TENANT_SLUG}/`.
- Pros: Single source of truth, easy propagation of fixes.
- Cons: Requires careful CI/CD to avoid deploying all tenants at once.

**Pattern B: Separate Client Repositories via Subtree or Packages (recommended for 50+ tenants or franchise models)**
- The master platform is published as a private npm package or Git subtree.
- Each client repo contains only:
  - `tenant.config.json`
  - `tenant-assets/`
  - A `package.json` that depends on `@alien-platform/core`
  - A small `src/` directory for overrides only
- Platform updates are consumed by upgrading the package version.
- Pros: Independent release cadence per client, lower risk.
- Cons: More complex package management, version synchronization.

### 14.4 Synchronization Strategy: Propagating Master Updates Without Merge Conflicts

The biggest risk in a master/client model is that client-specific overrides conflict with platform updates. The following rules minimize this:

1. **Tenant-specific values live only in `tenant.config.json` and `tenant-assets/`**. Never commit client-specific strings, images, or slugs to core source files.
2. **Use hook-based overrides, not source edits.** If a client needs custom logic, expose a plugin hook or config callback rather than forking a component.
3. **Keep core source files generic.** Remove all clinic names, addresses, doctor names, and procedure lists from `src/`.
4. **Version the platform core independently.** Publish `@alien-platform/core` with semver. Document breaking changes and migration guides.
5. **Automate update propagation.**
   - For Pattern A: merge platform updates into a `release` branch; CI deploys to staging tenants first, then production tenants in a staggered rollout.
   - For Pattern B: publish a new package version; client repos get a Dependabot/ Renovate PR with the changelog and migration steps.
6. **Use branch protection and tenant isolation in CI.** Each tenant deployment runs in its own CI job with its own `TENANT_SLUG` so tests validate against that tenant's config.
7. **Provide a sync command.**
```bash
npm run sync:client -- --client=berlin-aesthetics --version=2.3.0
```
This pulls the latest platform code, applies the tenant config, runs tests, and prepares a PR.

### 14.5 Handling Client-Specific Custom Code

When a client truly needs custom code that cannot be expressed in config or plugins:
- Create a plugin in the master repo's `plugins/` directory and enable it for that tenant.
- If the plugin is truly proprietary, store it in the client repo under `plugins/{client}-{feature}/` and load it from the local plugin registry.
- Never modify core files in the client repo; always extend via the plugin API.

### 14.6 Example Tenant Config for a New Clinic

```json
{
  "tenantId": "clinic-berlin-001",
  "slug": "berlin-aesthetics",
  "displayName": "Berlin Aesthetics Center",
  "legalName": "Berlin Aesthetics Center GmbH",
  "subscription": {
    "plan": "professional",
    "status": "active",
    "maxAdmins": 5,
    "maxStorageGb": 50,
    "features": ["chatbot", "seoCommandCenter", "reviewAutomation"]
  },
  "branding": {
    "logoUrl": "/tenant-assets/berlin-aesthetics/logo.svg",
    "themePresetId": "luxury",
    "customColors": {
      "primary": "#1a3c5e",
      "accent": "#c9a227"
    },
    "fonts": {
      "heading": "Inter",
      "body": "Inter"
    }
  },
  "contact": {
    "email": "hello@berlinaesthetics.de",
    "phone": "+4930123456789",
    "phoneFormatted": "+49 30 123 456 789",
    "address": {
      "streetAddress": "Kurfürstendamm 123",
      "addressLocality": "Berlin",
      "addressRegion": "Berlin",
      "postalCode": "10719",
      "addressCountry": "DE"
    },
    "geo": {
      "latitude": 52.5016,
      "longitude": 13.3425
    },
    "openingHours": [
      { "dayOfWeek": "Monday", "opens": "09:00", "closes": "18:00" },
      { "dayOfWeek": "Tuesday", "opens": "09:00", "closes": "18:00" }
    ],
    "socialLinks": [
      { "platform": "Instagram", "url": "https://instagram.com/berlinaesthetics" }
    ]
  },
  "i18n": {
    "defaultLocale": "de",
    "supportedLocales": ["de", "en"],
    "routeSlugs": {
      "procedures": { "de": "behandlungen", "en": "procedures" },
      "staff": { "de": "team", "en": "team" },
      "pricing": { "de": "preise", "en": "pricing" },
      "contact": { "de": "kontakt", "en": "contact" }
    }
  },
  "seo": {
    "siteUrl": "https://berlinaesthetics.de",
    "siteName": "Berlin Aesthetics Center",
    "defaultTitle": "Berlin Aesthetics Center — Premium Medical Aesthetics",
    "defaultDescription": "Board-certified aesthetic medicine in Berlin."
  },
  "features": {
    "chatbot": true,
    "medicalTravel": false,
    "seoCommandCenter": true,
    "threeDBackground": false,
    "currencyConversion": true,
    "aiFormFill": true,
    "reviewAutomation": true,
    "gbpSync": false,
    "countryMarkets": false
  },
  "business": {
    "medicalSpecialties": ["Aesthetic Medicine", "Dermatology"],
    "paymentMethods": ["Cash", "Credit Card", "Bank Transfer"],
    "currenciesAccepted": ["EUR"],
    "defaultCurrency": "EUR",
    "foundingDate": "2024",
    "priceRange": "$$$"
  },
  "security": {
    "wafAllowedCountries": ["DE", "AT", "CH", "PL", "GB"]
  },
  "deployment": {
    "r2Bucket": "berlin-aesthetics-uploads",
    "r2PublicUrl": "https://pub-xxxxxxxx.berlin-aesthetics.r2.dev"
  },
  "assets": {
    "publicDir": "tenant-assets/berlin-aesthetics"
  }
}
```

### 14.7 Migration from Current ALIEN Repo to Master/Client Model

The existing ALIEN repo becomes the master platform. The first client is the current ALIEN clinic (`alien`). The migration steps are:

1. **Phase 1** of the roadmap extracts all ALIEN-specific values into `tenant.config.json` and `tenant-assets/alien/`.
2. **Phase 2** adds `tenant_id` and assigns all existing data to the `alien` tenant.
3. The ALIEN production deployment continues to run from the master repo with `TENANT_SLUG=alien`.
4. When ready, a new client (e.g., a Berlin clinic) is generated using the CLI and deployed as a separate Cloudflare project.
5. Over time, the master repo accumulates more templates and plugins, and the ALIEN deployment becomes one of many clients.

### 14.8 Key Files and Commands for the Master/Client Strategy

| File/Command | Purpose |
|--------------|---------|
| `packages/create-clinic/` | CLI package for generating client repositories |
| `templates/medical/` | Default medical clinic template |
| `tenant-assets/{slug}/` | Tenant-specific public assets |
| `tenant.config.json` | Default tenant config for local development |
| `scripts/deploy-tenant.ts` | Deploy a specific tenant to Cloudflare |
| `scripts/sync-tenant-assets.ts` | Upload tenant assets to R2 and update URLs |
| `scripts/clone-tenant.ts` | Clone one tenant's config and data to a new tenant |
| `npm run create-clinic -- --config ...` | Generate a new client repository |
| `npm run deploy:tenant -- --slug alien` | Deploy the ALIEN tenant |
| `npm run sync:master -- --client=...` | Pull master updates into a client repo |

### 14.9 Long-Term Evolution: From Medical Clinics to Universal Service Businesses

The master platform should be designed so that, after the medical-clinic transformation is complete, it can be generalized further:
- **Year 1:** Medical clinic SaaS (ALIEN + additional clinics).
- **Year 2:** Abstract common service-business primitives (appointments, staff, services, pricing, reviews, local SEO) into a generic `service-business` template.
- **Year 3:** Support verticals such as dental clinics, spas, legal consultancies, and salons via industry-specific templates and plugins.
- **Year 3+:** Marketplace for third-party plugins and templates.

The key to this evolution is keeping the core platform generic and moving all vertical-specific logic into tenant config, templates, and plugins.

---

## 15. Summary and Next Steps

This analysis provides a comprehensive plan for transforming the ALIEN codebase from a single-clinic implementation into a reusable SaaS platform. The work is organized into seven phases spanning approximately 80 engineering days. The most critical first steps are:

1. **Extract ALIEN-specific values** into `tenant.config.json` and tenant assets (Phase 1).
2. **Add tenant isolation** to the database and all repositories (Phase 2).
3. **Make middleware and configuration tenant-aware** (Phase 3).
4. **Build the master/client repository model** (Phase 6) so new clinics can be generated rapidly.
5. **Harden the platform** with multi-tenant tests, isolation audits, and GDPR compliance (Phase 7).

The architecture aligns with the ALIEN 31-System Mesh by adding tenant context to every subsystem while preserving the mesh's existing security, performance, and compliance guarantees. The recommended approach is to keep the current repo as the master platform and generate client deployments via tenant configuration overlays, minimizing source-code duplication and enabling clean propagation of platform improvements.

**Immediate action items:**
- Create the `src/config/tenant.ts` + `tenant.schema.ts` + `defaults.ts` triad.
- Author the first `tenant.config.json` for ALIEN.
- Begin refactoring `src/features/seo/services/seoConfig.ts` to remove hardcoded constants.
- Schedule the `tenants` table migration and `tenant_id` backfill for the next database maintenance window.

---

*End of document.*
