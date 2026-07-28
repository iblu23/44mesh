# ALIEN Platform Decoupling Strategy: White-Label Architecture Blueprint

**Version:** 1.0 | **Date:** 2026-07-10 | **Classification:** Technical Architecture Document

---

## Executive Summary

The ALIEN luxury medical platform has evolved from a single-tenant application into a sophisticated **multi-tenant SaaS architecture** with a comprehensive tenant configuration system (`@alien-platform/platform-config`). However, the **default tenant configuration** (`tenant.config.json`) remains hardcoded with ALIEN-specific values, preventing true white-label deployment.

This document provides a **complete technical audit** of remaining ALIEN dependencies and a **phased implementation roadmap** to transform the platform into a fully modular, white-label product.

---

## 1. Dependency Analysis: Hardcoded ALIEN References

### 1.1 Configuration Layer (tenant.config.json)

| Category | Hardcoded Values | Location |
|----------|------------------|----------|
| **Identity** | `tenantId: "a1b2c3d4-e5f6-7890-abcd-ef1234567890"`, `slug: "alien"`, `displayName: "Art Medical Center"` | Root |
| **Branding** | `faviconUrl: "https://artmedicalcenter.pl/favicon.ico"`, `toneOfVoice: "premium"` | `branding` |
| **Contact** | Email: `kontakt@artmedicalcenter.pl`, Phone: `+48913076600`, Address: `ul. Henryka Sienkiewicza 2, 70-231 Szczecin`, Geo: `53.4324, 14.5534` | `contact` |
| **Social** | Facebook, Instagram, YouTube URLs for `artmedicalcenter` | `social.links`, `social.sameAs` |
| **Theme** | Custom colors (brandPrimary: `hsl(270, 45%, 35%)`), fonts (Playfair Display, Inter, Cormorant Garamond) | `theme.customColors`, `theme.fonts` |
| **i18n** | `localeSiteUrls` pointing to `artmedicalcenter.pl` | `i18n.localeSiteUrls` |
| **SEO** | `siteUrl: "https://artmedicalcenter.pl"`, `siteName: "Art Medical Center"`, `defaultTitle/Description/Image`, `themeColor: "#5b2d8e"` | `seo` |
| **Business** | Specialties, VAT ID `PL1234567890`, Airports (SZZ, BER), Certifications (ISAPS, IPRAS, EACS, PTLO) | `business` |
| **Security** | `wafAllowedCountries` (21 EU countries), `allowedImageDomains` includes `artmedicalcenter.pl` | `security` |
| **Performance** | Route budgets for Polish paths: `/zabiegi`, `/cennik`, `/kontakt`, `/konsultacja`, `/galeria` | `performance.routeBudgets` |
| **Deployment** | `r2Bucket: "alien-uploads"`, `r2PublicUrl: "https://pub-565505291ace4bbfb86082c8367bf66c.r2.dev"`, `customDomain: "artmedicalcenter.pl"`, `cloudflareProjectId: "alien-vision"`, `region: "fra1"` | `deployment` |
| **Integrations** | Google Search Console `siteUrl: "https://artmedicalcenter.pl"` | `integrations.googleSearchConsole` |
| **Notifications** | `contactFormRecipient`, `bookingConfirmationSender` at `@artmedicalcenter.pl` | `notifications` |
| **Assets** | `tenantAssetsDir: "tenant-assets/alien"`, `ogImagePath: "/images/og/alien-og-default.jpg"` | `assets` |
| **International** | Founder: `dr n. med. Artur Śliwiński`, Markets: Poland/USA/Germany/UK with locale-specific content | `international` |

### 1.2 Source Code References (Static Analysis)

**Search Results:** Zero hardcoded ALIEN references found in `src/` TypeScript/TSX files (verified via `grep -r "artmedicalcenter\|Art Medical Center\|ALIEN\." src/`).

**Finding:** The platform codebase **already uses the tenant config abstraction** correctly. All tenant-specific values are accessed via:
```typescript
const config = getTenantConfig() // or await getTenantConfig(request)
// config.contact.email, config.seo.siteUrl, config.branding.faviconUrl, etc.
```

### 1.3 Database Schema Dependencies

| Table | ALIEN-Specific Defaults | Status |
|-------|----------------------|--------|
| `tenants` | Default tenant row with `slug='alien'` | ⚠️ Migration needed |
| `tenant_domains` | `domain: 'artmedicalcenter.pl'` | ⚠️ Migration needed |
| `tenant_subscriptions` | Plan: `enterprise`, maxAdmins: 20 | Config-driven (OK) |
| `tenant_configs` | JSON overlay with ALIEN values | File-driven (OK) |

### 1.4 Asset & Build Dependencies

| Asset | Path | Action |
|-------|------|--------|
| Favicon | `public/favicon.ico` → referenced in `tenant.config.json` | Move to tenant assets |
| OG Image | `public/images/og/alien-og-default.jpg` | Move to tenant assets |
| Tenant Assets | `tenant-assets/alien/` | Rename to generic pattern |

---

## 2. Decoupling Strategy: Architectural Changes

### 2.1 Core Principle: Configuration-Driven Architecture

**Current State:**
```
tenant.config.json (ALIEN hardcoded) → Platform Defaults → Runtime
```

**Target State:**
```
Tenant Config (DB/File/Env) → Platform Defaults → Runtime
                    ↑
            Generic Template System
```

### 2.2 Abstraction Layers

#### Layer 1: Platform Defaults (Already Exists)
**Location:** `packages/platform-config/src/defaults.ts` → `platformDefaults`

Generic, clinic-agnostic defaults:
- `DEFAULT_TENANT_SLUG = 'default'`
- `DEFAULT_TENANT_PLAN = 'essential'`
- Conservative CWV budgets
- Safe WAF defaults (PL, DE, GB, US)
- Placeholder R2 bucket/domain

#### Layer 2: Tenant Configuration Schema (Already Exists)
**Location:** `packages/platform-config/src/index.ts` → `tenantConfigSchema`

Complete Zod schema with:
- Identity, Branding, Contact, Social, Theme, i18n, SEO, Features, Business, Security, Performance, Deployment, Integrations, Notifications, Assets, Chatbot, International

#### Layer 3: Tenant Resolution (Already Exists)
**Location:** `src/server/context/tenantResolver.ts`, `src/server/context/tenantContext.ts`

Multi-signal resolution (Header → JWT → Subdomain → Env → Default)

#### Layer 4: Template System (NEW - Required)
**New Component:** `packages/platform-config/src/templates/`

```typescript
// packages/platform-config/src/templates/index.ts
export interface TenantTemplate {
  id: string;
  name: string;
  description: string;
  category: 'medical' | 'dental' | 'aesthetic' | 'wellness' | 'generic';
  config: Partial<TenantConfig>; // Pre-filled values
  requiredOverrides: string[]; // Fields tenant MUST provide
}

export const TEMPLATES: TenantTemplate[] = [
  {
    id: 'medical-clinic-premium',
    name: 'Premium Medical Clinic',
    description: 'Luxury aesthetic/plastic surgery clinic',
    category: 'medical',
    config: {
      features: { bookingWidget: true, priceList: true, ... },
      business: { paymentMethods: ['cash', 'card', 'transfer'], defaultCurrency: 'EUR' },
      security: { wafAllowedCountries: ['DE', 'AT', 'CH', 'PL', 'CZ', 'SK'] },
      // ... sensible defaults
    },
    requiredOverrides: ['tenantId', 'slug', 'displayName', 'contact.email', 'contact.address', 'seo.siteUrl', 'deployment.customDomain']
  },
  // ... more templates
];
```

#### Layer 5: CLI/Onboarding Automation (NEW - Required)
**New Component:** `packages/platform-config/src/onboarding/`

```bash
# Interactive tenant provisioning
npm run tenant:create -- --template medical-clinic-premium
# → Prompts for requiredOverrides
# → Generates tenant.config.json
# → Creates DB records
# → Validates via Zod
```

---

## 3. Modular Architecture Design

### 3.1 Repository Structure (Target)

```
/home/iblu/31 Mesh/
├── packages/
│   ├── platform-config/          # ✅ Canonical config (shared)
│   │   ├── src/
│   │   │   ├── index.ts          # ✅ Schemas
│   │   │   ├── defaults.ts       # ✅ Platform defaults
│   │   │   ├── templates/        # 🆕 NEW: Template system
│   │   │   ├── onboarding/       # 🆕 NEW: CLI provisioning
│   │   │   ├── validation.ts     # ✅
│   │   │   ├── migrations.ts     # ✅
│   │   │   └── rules.ts          # ✅
│   │   └── package.json
│   ├── plugin-sdk/               # ✅ Plugin architecture
│   └── shared-types/             # 🆕 NEW: Shared TypeScript types
│
├── apps/
│   ├── platform-core/            # 🆕 NEW: Core platform (this repo)
│   │   ├── src/
│   │   │   ├── app/              # Next.js App Router
│   │   │   ├── components/       # UI Components
│   │   │   ├── features/         # Feature modules
│   │   │   ├── server/           # Backend
│   │   │   ├── config/           # Config loaders
│   │   │   └── middleware/       # Composable middleware
│   │   ├── tenant.config.json    # 🔄 Generated per deployment
│   │   └── package.json
│   │
│   ├── tenant-alien/               # ALIEN-specific deployment
│   │   ├── tenant.config.json    # ALIEN values
│   │   ├── tenant-assets/        # ALIEN assets
│   │   └── cloudflare.json           # ALIEN deployment config
│   │
│   └── tenant-[client]/          # Other client deployments
│       ├── tenant.config.json
│       ├── tenant-assets/
│       └── cloudflare.json
```

### 3.2 Deployment Architecture

```
                    ┌─────────────────────────────────────┐
                    │        Platform Core (Docker)       │
                    │  Next.js 16 + Drizzle + Platform    │
                    │  Config SDK (@alien-platform/*)       │
                    └──────────────┬──────────────────────┘
                                   │
              ┌────────────────────┼────────────────────┐
              ▼                    ▼                    ▼
       ┌─────────────┐      ┌─────────────┐      ┌─────────────┐
       │ Tenant ALIEN  │      │ Tenant XYZ  │      │ Tenant ABC  │
       │ (Cloudflare)    │      │ (Cloudflare)    │      │ (Cloudflare)    │
       │             │      │             │      │             │
       │ tenant.config.json     tenant.config.json     tenant.config.json
       │ tenant-assets/         tenant-assets/         tenant-assets/
       └─────────────┘      └─────────────┘      └─────────────┘
              │                    │                    │
              └────────────────────┴────────────────────┘
                                   │
                    ┌──────────────▼──────────────────────┐
                    │         Shared PostgreSQL (Neon)    │
                    │  tenants, tenant_domains,           │
                    │  tenant_subscriptions, tenant_configs│
                    └─────────────────────────────────────┘
```

### 3.3 Configuration Loading Priority (Enhanced)

```typescript
// Enhanced resolution in tenantContext.ts
async function loadTenantConfig(slug: string): Promise<TenantConfig> {
  // Priority 1: Database overlay (tenant_configs table)
  const dbConfig = await loadFromDatabase(slug);
  
  // Priority 2: File-based (tenant.config.json) - for local dev / edge
  const fileConfig = await loadFromFile(slug);
  
  // Priority 3: Environment variables (TENANT_CONFIG_JSON)
  const envConfig = loadFromEnv();
  
  // Priority 4: Template + Overrides (for rapid provisioning)
  const templateConfig = loadFromTemplate(slug);
  
  // Priority 5: Platform defaults (generic)
  const platformDefaults = getPlatformDefaults();
  
  // Merge with deep merge: platform < template < env < file < db
  return deepMerge(platformDefaults, templateConfig, envConfig, fileConfig, dbConfig);
}
```

---

## 4. Implementation Roadmap

### Phase 0: Foundation (Week 1-2) — **Prerequisites**

| Task | Description | Owner | Validation |
|------|-------------|-------|------------|
| 0.1 | Extract `platform-config` to independent npm package | Eng | `npm publish @alien-platform/platform-config` |
| 0.2 | Create template system in `platform-config/src/templates/` | Eng | Unit tests for template validation |
| 0.3 | Build `tenant:create` CLI in `platform-config/src/onboarding/` | Eng | `npx @alien-platform/platform-config tenant:create` works |
| 0.4 | Document configuration schema in `CONFIG_SCHEMA.md` | Docs | Auto-generated from Zod schemas |

### Phase 1: Configuration Decoupling (Week 2-3) — **Core Changes**

| Task | Description | Files | Risk |
|------|-------------|-------|------|
| 1.1 | Create **generic tenant template** `medical-clinic-premium` | `packages/platform-config/src/templates/medical-clinic-premium.ts` | 🟢 Low |
| 1.2 | Create **minimal default template** `generic-clinic` | `packages/platform-config/src/templates/generic-clinic.ts` | 🟢 Low |
| 1.3 | Update `platformDefaults` to remove Polish-specific routes | `packages/platform-config/src/defaults.ts` | 🟡 Medium |
| 1.4 | Make route budgets locale-aware (`/zabiegi` → `/procedures`) | `src/config/tenant.build.ts`, `src/middleware/locale.ts` | 🟡 Medium |
| 1.5 | Extract ALIEN `tenant.config.json` → `apps/tenant-alien/tenant.config.json` | Root `tenant.config.json` → new location | 🟢 Low |
| 1.6 | Move ALIEN assets to `apps/tenant-alien/tenant-assets/` | `tenant-assets/alien/` → new location | 🟢 Low |
| 1.7 | Update `tenantContext.ts` to support template-based loading | `src/server/context/tenantContext.ts` | 🟡 Medium |

### Phase 2: Database & Multi-Tenant Infrastructure (Week 3-4)

| Task | Description | Files | Risk |
|------|-------------|-------|------|
| 2.1 | Create migration to remove ALIEN default tenant | `drizzle/00XX_remove_alien_defaults.sql` | 🔴 High |
| 2.2 | Add `template_id` column to `tenants` table | `drizzle/00XX_add_template_id.sql` | 🟡 Medium |
| 2.3 | Implement tenant provisioning API (`POST /api/admin/tenants`) | `src/app/api/admin/tenants/route.ts` | 🟡 Medium |
| 2.4 | Build superadmin tenant management UI | `src/components/admin/TenantManager.tsx` | 🟢 Low |
| 2.5 | Add cross-tenant isolation validation tests | `tests/tenant-isolation.test.ts` | 🟡 Medium |

### Phase 3: Deployment Automation (Week 4-5)

| Task | Description | Files | Risk |
|------|-------------|-------|------|
| 3.1 | Create `cloudflare.json` template with config-driven values | `packages/platform-config/templates/cloudflare.json.tmpl` | 🟢 Low |
| 3.2 | Build deployment script: `npm run deploy:tenant -- --slug=client-xyz` | `scripts/deploy-tenant.ts` | 🟡 Medium |
| 3.3 | Implement preview deployments for tenant config changes | `.github/workflows/tenant-preview.yml` | 🟡 Medium |
| 3.4 | Add tenant-specific environment variable injection | `src/config/tenant.build.ts` | 🟢 Low |

### Phase 4: Validation & Documentation (Week 5-6)

| Task | Description | Validation |
|------|-------------|------------|
| 4.1 | **Regression Testing**: Deploy ALIEN from template, verify parity | E2E test suite passes |
| 4.2 | **New Tenant Pilot**: Provision test tenant via CLI, deploy | Smoke test passes |
| 4.3 | **Security Audit**: Cross-tenant data isolation penetration test | Security agent sign-off |
| 4.4 | **Performance Baseline**: Lighthouse CI for 3 tenant configurations | ≥90 Lighthouse |
| 4.5 | **Documentation**: White-label onboarding guide | `WHITELABEL_ONBOARDING.md` |

---

## 5. Risk Mitigation

### 5.1 Breaking Changes Inventory

| Risk | Impact | Mitigation |
|------|--------|------------|
| **Route budget locale mismatch** | CWV budgets fail for non-PL routes | Phase 1.4: Make budgets locale-aware; fallback to generic |
| **R2 bucket per tenant** | Storage isolation | Use `tenantId` prefix in upload path; single bucket OK |
| **Custom domain SSL** | Deployment blocking | Automate via Cloudflare API; fallback to subdomain |
| **Database migration** | Data loss | Blue-green migration; rollback script in `drizzle/rollbacks/` |
| **Template validation gaps** | Invalid tenant configs | Zod `strict()` mode; CI validation on template changes |

### 5.2 Regression Prevention Strategy

```yaml
# .github/workflows/tenant-config-validation.yml
name: Tenant Config Validation
on:
  push:
    paths:
      - 'packages/platform-config/**'
      - 'apps/*/tenant.config.json'
jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: npx @alien-platform/platform-config validate --all-tenants
      - run: npx @alien-platform/platform-config test-templates
      - run: npm run test:tenant-isolation
```

### 5.3 Rollback Procedures

| Scenario | Rollback Action |
|----------|-----------------|
| Template validation fails in CI | Revert template PR; `platform-config` version pinned |
| Tenant deployment fails | `cloudflare rollback <deployment-url>`; config unchanged |
| Database migration breaks | `npm run db:rollback:rehearse` → `npm run db:rollback` |
| Cross-tenant leak detected | Immediate WAF rule; DB RLS policy audit |

---

## 6. Technical Specifications

### 6.1 Template Schema (platform-config/src/templates/index.ts)

```typescript
export interface TenantTemplate {
  id: string;
  name: string;
  description: string;
  category: 'medical' | 'dental' | 'aesthetic' | 'wellness' | 'generic';
  version: string;
  config: Partial<TenantConfig>;
  requiredOverrides: (keyof TenantConfig)[];
  optionalOverrides: (keyof TenantConfig)[];
  uiSchema?: {
    field: keyof TenantConfig;
    label: string;
    type: 'text' | 'email' | 'url' | 'color' | 'select' | 'multiselect' | 'json';
    options?: string[];
    validation?: string; // regex or zod schema ref
    helpText?: string;
  }[];
}

export const MEDICAL_CLINIC_PREMIUM: TenantTemplate = {
  id: 'medical-clinic-premium',
  name: 'Premium Medical Clinic',
  description: 'Luxury aesthetic/plastic surgery clinic with full feature set',
  category: 'medical',
  version: '1.0.0',
  config: {
    subscription: { plan: 'enterprise' },
    features: {
      bookingWidget: true,
      priceList: true,
      medicalTravel: true,
      countryMarkets: true,
      seoCommandCenter: true,
      threeDBackground: true,
      currencyConversion: true,
      // ...
    },
    business: {
      paymentMethods: ['cash', 'card', 'transfer', 'installments'],
      currenciesAccepted: ['EUR', 'USD', 'GBP', 'PLN'],
      defaultCurrency: 'EUR',
    },
    security: {
      wafAllowedCountries: ['DE', 'AT', 'CH', 'PL', 'CZ', 'SK', 'HU', 'FR', 'BE', 'NL'],
      requireEmailVerification: true,
      mfaRequired: true,
      gdprDataRetentionDays: 730,
    },
    performance: {
      threeDQualityMode: 'high',
      routeBudgets: [
        { route: '/', lcpMs: 1800, clsScore: 0.1, inpMs: 200, ttfbMs: 800 },
        { route: '/procedures', lcpMs: 2000, clsScore: 0.1, inpMs: 200, ttfbMs: 800 },
        { route: '/pricing', lcpMs: 2500, clsScore: 0.1, inpMs: 200, ttfbMs: 800 },
        { route: '/contact', lcpMs: 1800, clsScore: 0.1, inpMs: 200, ttfbMs: 800 },
        { route: '/consultation', lcpMs: 1800, clsScore: 0.1, inpMs: 200, ttfbMs: 800 },
        { route: '/gallery', lcpMs: 3000, clsScore: 0.1, inpMs: 200, ttfbMs: 800 },
      ],
    },
    deployment: {
      r2: { bucket: '${TENANT_SLUG}-uploads', publicUrl: 'https://${TENANT_SLUG}.r2.dev' },
      cdn: { provider: 'cloudflare', purgeOnDeploy: true },
    },
  },
  requiredOverrides: [
    'tenantId', 'slug', 'displayName', 'legalName',
    'branding.logoUrl', 'branding.faviconUrl',
    'contact.email', 'contact.phone', 'contact.address',
    'seo.siteUrl', 'seo.siteName', 'seo.defaultTitle', 'seo.defaultDescription', 'seo.defaultImage',
    'deployment.customDomain', 'deployment.r2Bucket', 'deployment.r2PublicUrl',
    'integrations.googleMaps.apiKey',
    'notifications.contactFormRecipient', 'notifications.bookingConfirmationSender',
  ],
  optionalOverrides: [
    'theme.customColors', 'theme.fonts', 'theme.presetId',
    'business.medicalSpecialties', 'business.vatId', 'business.airports', 'business.certifications',
    'international.founder', 'international.markets',
    'assets.tenantAssetsDir',
  ],
  uiSchema: [
    { field: 'contact.email', label: 'Contact Email', type: 'email', validation: 'email' },
    { field: 'seo.siteUrl', label: 'Site URL', type: 'url', validation: 'url' },
    { field: 'theme.customColors.brandPrimary', label: 'Primary Brand Color', type: 'color' },
    // ...
  ],
};
```

### 6.2 CLI Provisioning Interface

```bash
# Interactive mode
npx @alien-platform/platform-config tenant:create

# Non-interactive (CI/CD)
npx @alien-platform/platform-config tenant:create \
  --template medical-clinic-premium \
  --slug berlin-aesthetic \
  --displayName "Berlin Aesthetic Clinic" \
  --contactEmail clinic@berlin-aesthetic.de \
  --contactPhone "+493012345678" \
  --addressStreet "Friedrichstraße 123" \
  --addressCity "Berlin" \
  --addressPostalCode "10117" \
  --addressCountry "DE" \
  --siteUrl "https://berlin-aesthetic.de" \
  --siteName "Berlin Aesthetic Clinic" \
  --customDomain "berlin-aesthetic.de" \
  --primaryColor "#2d5a8e" \
  --output ./apps/tenant-berlin-aesthetic/tenant.config.json
```

### 6.3 Environment Variable Mapping

```bash
# apps/tenant-[slug]/.env.production
TENANT_SLUG=berlin-aesthetic
TENANT_CONFIG_PATH=./tenant.config.json
NEXT_PUBLIC_TENANT_SLUG=berlin-aesthetic

# Platform-level (Cloudflare Project Settings)
DATABASE_URL=postgresql://...
R2_ACCOUNT_ID=...
R2_ACCESS_KEY_ID=...
R2_SECRET_ACCESS_KEY=...
SENTRY_DSN=...
OPENAI_API_KEY=...
GOOGLE_MAPS_API_KEY=...
STRIPE_SECRET_KEY=...
```

---

## 7. Success Criteria & KPIs

| Metric | Target | Measurement |
|--------|--------|-------------|
| **Time to New Tenant** | < 30 minutes | CLI provisioning → deployed preview |
| **Config Validation** | 100% pass | Zod schema validation in CI |
| **Cross-Tenant Isolation** | Zero leaks | Security audit + automated tests |
| **Lighthouse Score** | ≥ 90 | CI pipeline for each tenant template |
| **Bundle Size** | ≤ 250KB JS gzipped | Bundle analyzer per tenant |
| **Deployment Success** | 99.9% | Cloudflare deployment webhooks |
| **Template Coverage** | 4+ templates | Medical, Dental, Aesthetic, Generic |

---

## 8. Appendix: File Migration Checklist

### Files to Create (New)
- [ ] `packages/platform-config/src/templates/index.ts`
- [ ] `packages/platform-config/src/templates/medical-clinic-premium.ts`
- [ ] `packages/platform-config/src/templates/generic-clinic.ts`
- [ ] `packages/platform-config/src/templates/dental-clinic.ts`
- [ ] `packages/platform-config/src/templates/aesthetic-clinic.ts`
- [ ] `packages/platform-config/src/onboarding/cli.ts`
- [ ] `packages/platform-config/src/onboarding/prompts.ts`
- [ ] `packages/platform-config/src/onboarding/generator.ts`
- [ ] `scripts/deploy-tenant.ts`
- [ ] `apps/tenant-alien/tenant.config.json` (moved from root)
- [ ] `apps/tenant-alien/tenant-assets/` (moved from tenant-assets/alien/)
- [ ] `.github/workflows/tenant-config-validation.yml`
- [ ] `WHITELABEL_ONBOARDING.md`

### Files to Modify
- [ ] `packages/platform-config/src/defaults.ts` — Remove Polish-specific route budgets
- [ ] `packages/platform-config/src/index.ts` — Export templates
- [ ] `src/server/context/tenantContext.ts` — Add template loading
- [ ] `src/config/tenant.build.ts` — Make route budgets locale-aware
- [ ] `drizzle/00XX_remove_alien_defaults.sql` — Migration
- [ ] `drizzle/00XX_add_template_id.sql` — Migration
- [ ] `tenant.config.json` (root) — Remove or convert to template example
- [ ] `next.config.ts` — Support dynamic image domains from tenant config

### Files to Delete (After Migration)
- [ ] Root `tenant.config.json` (replaced by apps/tenant-alien/)
- [ ] `tenant-assets/alien/` (replaced by apps/tenant-alien/tenant-assets/)

---

## 9. Agent Assignment Summary

| Agent | Phase | Responsibility |
|-------|-------|----------------|
| **ALIEN Engineering** | 0, 1, 2, 3 | Core implementation, migrations, CLI, deployment automation |
| **ALIEN Security** | 2, 4 | Cross-tenant isolation, WAF rules, penetration testing |
| **ALIEN Performance** | 1, 4 | Route budget locale-awareness, Lighthouse CI, bundle analysis |
| **ALIEN Design** | 1, 3 | Template UI schema, asset pipeline, branding token system |
| **ALIEN Medical** | 1, 4 | Medical compliance in templates, GDPR/HIPAA config validation |
| **Reviewer** | All | Code review, architecture sign-off, documentation audit |

---

**Document Status:** READY FOR IMPLEMENTATION  
**Next Action:** Phase 0.1 — Extract platform-config to npm package