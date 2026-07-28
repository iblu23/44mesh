# Architecture

# ALIEN Medical SaaS Architecture

**Goal:** Clinical-grade, $100k+ feel, SEO-dominant.

## The 7-Phase Pipeline

1. Analyze -> 2. Prune -> 3. Upgrade -> 4. Optimize -> 5. Validate -> 6. Polish -> 7. Growth

## System Highlights

- **System 8/17**: Security (PII) and Accessibility (WCAG AAA) are non-negotiable.
- **System 11/16**: Visual Rhythm & Brand Consistency (4px/8px grid).
- **System 9/14**: SEO Intelligence & Schema (E-E-A-T).

## Stack

| Layer | Technology |
|-------|-----------|
| Framework | Next.js 16.2.1 App Router + React 19.2.4 |
| Language | TypeScript 5.9.3 (strict) |
| Styling | TailwindCSS 3.4.19 |
| State | @tanstack/react-query 5.90.20, zustand 5.0.11 |
| 3D | three 0.183.2 + @react-three/fiber 9.5.0 + @react-three/drei |
| Animation | Framer Motion 12.x, GSAP 3.x |
| Data | PostgreSQL (Neon) + Drizzle ORM 0.45.1 + pg 8.18.0 |
| i18n | next-intl 4.8.3 (pl, en, de) |
| Validation | Zod 4.3.6 |
| Auth | @node-rs/argon2, jsonwebtoken, @simplewebauthn |
| Storage | @aws-sdk/client-s3 (Cloudflare R2) |
| Payments | stripe 22.x |
| Observability | @sentry/nextjs 10.x, OpenTelemetry |

❌ NEVER: Prisma, second ORM, Pages Router, legacy Vite expansion

## Layout

1. **Routes**: `src/app/[locale]/(marketing|admin)`, `src/app/(country-markets)` (international SEO satellite pages), `src/app/admin/` (admin dashboard).
2. **Business**: `src/features/**` (admin, agent-platform, auth, background, booking, chatbot, content, core, currency, footer, header, layout, medical-travel, medieval-travel, metadata, navigation, news, plugins, price-management, pricing, procedures, seo, staff, three-d).
3. **Components**: `src/components/**` (UI, 3D, effects, international, medical-travel, booking, admin, pricing, shared).
4. **Server**: `src/server/**` (controllers/services/repositories/validators/security/integrations/utils/context/ai/compliance/observability/orchestrator/events/openapi/rollout/cache/dto), `src/app/api/**` (366 route handlers).
5. **Utils**: `src/lib/**` (185 items), `src/utils/**` (37 items), `src/db/**` (Drizzle schema + connection).
6. **State**: `src/hooks/**` (59), `src/contexts/**` (5), `src/stores/**` (zustand, 8).
7. **Middleware**: `src/middleware/**` (15 files — modular: authentication, csp, locale, orchestrator, performance, rateLimit, redirects, tenant, waf).
8. **Client services**: `src/services/**` (97 files — adminApi, galleryApi, and more).
9. **AI**: `src/ai/**` — AI utilities and integrations (Cloudflare, HuggingFace).
10. **Design System**: `src/design-system/**` (154 files — a11y, components, motion, primitives, theme, tokens, utils).
11. **Modules**: `src/modules/**` (85 files — booking, branding, contact, gbp, medical-travel, theme).
12. **Theme Engine**: `src/engine/**` (43 files — theme generation and factory).
13. **DTO Layer**: `src/dto/**` (44 files — typed DTOs for admin, auth, booking, news, patient, pricing, procedure, seo, service, settings, staff).
14. **Plugin System**: `src/plugins/**` (7 files — config, loader, manager, registry).
15. **Core**: `src/core/**` (8 files — api, contexts, hooks, states, ui, utils).
16. **Domains**: `src/domains/**` (31 files — seo domain module).
17. **Tenant Config**: `src/config/**` (22 files — tenant.schema, defaults, features, branding, navigation, performanceBudgets, securityDomains, seoBridge, frontend-modules).
18. **Other**: `src/motion/**`, `src/styles/**`, `src/i18n/**`, `src/constants/**`, `src/data/**`, `src/fonts/**`, `src/workers/**`, `src/types/**`, `src/test/**`.

## Flow

`src/middleware/orchestrator.ts` composes modular middleware units in sequence:

```
Request → tenant.ts (resolve tenant) → waf.ts (security) → csp.ts (headers) → authentication.ts (JWT/RBAC) → locale.ts (i18n) → rateLimit.ts (throttle) → redirects.ts → performance.ts → src/app (SSR/Layouts) → src/app/api (Route Handlers) → src/server (controllers → services → repositories) → src/db (SQL via Drizzle ORM)
```

Each middleware unit is independently composable and tenant-aware. The orchestrator chains them in order and short-circuits on security failures.

## Multi-Agent Operations

The platform includes a server-side multi-agent runtime for task orchestration, automation dispatch, and reusable memory.

1. `src/app/api/ai/agents/route.ts` receives a task payload and validates it.
2. `Planner Agent` decomposes work into a workflow graph.
3. `RAG / Knowledge Agent` retrieves matching runtime memory and prepares vector-sync targets.
4. `Researcher Agent` validates source quality and recommends authoritative references.
5. `Coder / Executor Agent` dispatches allow-listed connector actions through env-driven endpoints.
6. `Reviewer Agent` approves or rejects the run before completion.
7. `Memory Agent` stores runtime summaries and mirrors payloads to configured vector ingestion endpoints.
8. `Monitor Agent` records latency, approval rate, and anomalies through the shared logging layer.

## Analytics Platform Governance

The analytics platform now follows a deterministic three-layer model:

1. **Schema lifecycle**: `src/db/schema.ts` defines typed tables, `drizzle/` contains executable migrations, and `db/migrations/rollbacks/` stores rollback SQL for the latest release candidate.
2. **Ingestion/write path**: `/api/visits` is insert-only and must never execute DDL at runtime.
3. **Reporting/read path**: `/api/dashboard/analytics` performs read-only aggregation against pre-provisioned analytics tables.

### Release Gates

- `npm run db:lint` blocks runtime DDL in application code and requires a rollback file for the latest migration.
- `npm run db:migrate:dry-run` applies migrations against an ephemeral database and validates Drizzle access.
- `npm run test:analytics-platform` covers analytics and audit-log regression paths.
- `npm run db:rollback:rehearse` executes the latest rollback, verifies annotated table assertions, then reapplies migrations.

### Freeze Policy

- No ad-hoc DDL in route handlers, repositories, or services.
- Schema changes must land via `src/db/schema.ts`, `drizzle/`, and a matching rollback file.
- Application rollout happens only after migrations complete successfully.

## Location-Based SEO Infrastructure

### Overview

The platform now supports dynamic location-procedure intersection pages for enhanced local SEO targeting. This creates unique landing pages for every combination of medical service and geographic location.

### Key Components

1. **Database Layer** (`src/db/schema.ts`)
    - `locations` table - Geographic entities with SEO metadata
    - `content_locations` junction - Links content to locations
    - `location_faqs` - Location-specific FAQ content
    - `location_testimonials` - Regional patient testimonials
    - `ai_content_queue` - AI generation job queue
    - `indexation_status` - Google index monitoring
    - `duplicate_content_groups` - Duplicate detection
    - `price_catalog_entries` - Dedicated default pricing records for the admin/editor and public price list, including `is_price_list_only` support for entries hidden from the procedures manager but visible in the price list
    - `price_catalog_doctor_overrides` - Doctor-specific pricing overrides for the dedicated price catalog
    - `doctor_procedure_prices` - Legacy mirrored override table kept in sync for backward compatibility

2. **API Layer** (`src/app/api/`)
    - `/api/locations/*` - Location CRUD operations
    - `/api/content-locations` - Content-location mappings
    - `/api/ai/generate-location-content` - AI content generation

3. **Page Layer** (`src/app/[locale]/(marketing)/`)
    - `/zabiegi/[slug]/[location]/page.tsx` - Procedure-location intersection pages
    - Full Schema.org markup with speakable properties
    - Voice search optimization

4. **Schema.org Markup** (`src/lib/medicalSchema.ts`)
    - Location-aware MedicalProcedure schema
    - ServiceArea with GeoCircle (500km radius)
    - Speakable markup for voice search
    - LocalBusiness with location context
    - FAQPage with speakable Q&A

5. **QA System** (`src/lib/seoQuality.ts`, `src/lib/seoSentinel.ts`)
    - Duplicate content detection (SimHash)
    - Canonical tag management
    - Indexation monitoring
    - Content quality scoring

### URL Structure

```
/zabiegi/{procedure-slug}/{location-slug}
/zespol/{staff-slug}/{location-slug}
/aktualnosci/{news-slug}/{location-slug}
```

### Service Area

Primary service area is defined as a 500km GeoCircle around Szczecin, covering:

- Poland (domestic)
- Germany (primary international)
- Additional target cities via `locations` table

## Country Markets (International SEO)

### Route Group: `src/app/(country-markets)/`

Standalone international SEO satellite pages targeting procedure-specific and country-specific search intent. These live outside the locale route to serve English-language content at root-level URLs.

**Structure:**

```
src/app/(country-markets)/
├── _shared/                            # Shared layout/components
├── breast-augmentation/                # Procedure-specific landing
├── facelift/
├── liposuction/
├── rhinoplasty/
├── tummy-tuck/
├── germany/                            # Country hub pages
├── uk/
├── usa/
├── international/
├── poland/
├── germany-vs-poland-plastic-surgery-cost/  # Comparison pages
├── uk-vs-poland-breast-augmentation/
├── usa-vs-europe-facelift-cost/
└── is-plastic-surgery-in-poland-safe/       # Trust/safety content
```

### Medical Travel Domain (`src/features/medical-travel/`)

Full domain module for medical tourism workflow:

- `types/` — Travel dossier, wizard, concierge types
- `validation/` — Travel form and dossier validation
- `services/` — API clients and travel logic

### Medical Travel Components (`src/components/medical-travel/`)

Wizard-based concierge experience for international patients:

- `WizardShell` / `WizardPhaseIndicator` — Multi-phase wizard
- `ConciergeChat` — AI-powered travel concierge
- `CostComparisonWidget` — Price comparison across countries
- `TravelDossier` — Personalized travel document generation
- `MedicalTravelWidget` — Embeddable travel CTA

## Security Architecture

### Core Security Components

| Component         | Location                                            | Purpose                                     |
| ----------------- | --------------------------------------------------- | ------------------------------------------- |
| WAF               | `src/server/security/waf.ts`                        | SQLi/XSS/LFI protection, anomaly scoring    |
| Password Policy   | `src/server/security/passwordPolicy.ts`             | NIST SP 800-63B compliance, HIBP checking   |
| Audit Sanitizer   | `src/server/security/auditSanitizer.ts`             | PII redaction in audit logs                 |
| Authentication    | `middleware.ts`, `src/server/services/auth/core/`   | JWT-based auth, RBAC                        |
| 2FA/TOTP          | `src/server/security/totp.ts`                       | Two-factor authentication                   |
| Password Security | `src/server/security/passwordHasher.ts`             | Argon2/Bcrypt hashing                       |
| Encryption        | `src/server/security/encryption.ts`                 | Data encryption                             |
| Email Validation  | `src/server/security/emailValidation.ts`            | Email format/domain validation              |
| Captcha           | `src/server/security/captcha.ts`                    | hCaptcha server verification                |
| JWT Secret        | `src/server/security/jwtSecret.ts`                  | Secure JWT secret management                |
| Auth Env          | `src/server/security/authEnv.ts`                    | Auth environment validation                 |
| Startup Config    | `src/server/security/startupConfigValidation.ts`    | Production config safety checks             |
| Event Aggregator  | `src/server/security/securityEventAggregator.ts`    | Security event aggregation and reporting    |
| Rate Limiting     | `src/middleware/rateLimiting.ts`                    | Sliding-window middleware-level rate limits |
| CSP Reporting     | `src/app/api/security/csp-report/`                  | Content Security Policy violation reports   |
| HTML Sanitization | `src/lib/security/html.ts`                          | Server-side HTML sanitization               |
| PII Redaction     | `lib/logger.ts`, `src/lib/sanitizeSensitiveData.ts` | Log sanitization                            |
| Safe Error Log    | `src/lib/safeErrorLog.ts`                           | Allowlisted error details for logging       |

### Modular Auth Core (`src/server/services/auth/core/`)

| Module                 | Purpose                                    |
| ---------------------- | ------------------------------------------ |
| `tokens.ts`            | JWT signing, verification, request parsing |
| `session.ts`           | Login, logout, session management          |
| `passwords.ts`         | Registration, password change, validation  |
| `webauthn.ts`          | 2FA/WebAuthn registration/authentication   |
| `emailVerification.ts` | Email verification flows                   |
| `adapters.ts`          | Auth provider adapters                     |
| `legacy.ts`            | Backward compatibility wrapper             |

## Design System (Glassmorphism)

### Structure (`src/design-system/` — 154 files)

| Directory | Purpose |
|-----------|---------|
| `a11y/` | Accessibility utilities and WCAG AAA helpers |
| `components/` | Reusable glassmorphism components (58 files) |
| `motion/` | Animation primitives and transitions |
| `primitives/` | Base UI primitives (buttons, inputs, etc.) |
| `theme/` | Theme templates and factory (28 files) |
| `tokens/` | Design tokens (brand, animation, layout, typography) — 46 files |
| `utils/` | Design system utilities |
| `index.ts` | Barrel export |

### Color Palette

| Token                  | Hex     | Usage                                    |
| ---------------------- | ------- | ---------------------------------------- |
| `--beige-richest-hex`  | #cea378 | Champagne gold accent, highlights        |
| `--beige-cashmere-hex` | #e4dde2 | Light backgrounds (soft warm white)      |
| `--beige-iris-hex`     | #eae4ec | Secondary backgrounds (light lavender)   |
| `--dark-plum`          | #2e192b | Base text, dark backgrounds (soft plum)  |
| `--glass-violet`       | #8b5cf6 | Purple glass border accent (20% opacity) |

### Transparent Header Design

The platform uses a transparent header approach that adapts based on scroll state:

- **Scrolled state**: `bg-transparent backdrop-blur-none shadow-none border border-transparent`
- **Default state**: `bg-transparent backdrop-blur-none border border-transparent`
- Navigation items use: `rounded-full bg-transparent px-6 py-3 text-sm font-medium tracking-widest uppercase`
- Buttons use: `rounded-full bg-transparent px-8 py-4 border border-primary/20`

Components: `LandingHeader` (transparent, scroll-aware), `MedicalHeader` (silk layer effects)

### GlassPanel Multi-Layer Glassmorphism

GlassPanel component uses multi-layer glassmorphism:

- **Layer 0**: Ambient glow behind card (`blur-2xl`)
- **Layer 1**: Purple/gold glow effect
- **Layer 2**: Gradient border frame using `linear-gradient(135deg, rgba(255,255,255,0.5) 0%, rgba(255,255,255,0.15) 50%, rgba(206, 162, 119, 0.35) 100%)`
- **Layer 3**: Main glass panel with backdrop blur
- **Layer 4**: Inner glass with `bg-gradient-to-br from-white/45 via-white/30 to-white/40`
- **Layer 5**: Radial highlights (`ellipse at 30% 0%` and `ellipse at 70% 100%`)
- Optional texture overlay with SVG noise filter

### Animations

- **Scroll-triggered animations**: Components animate into view with refined timing using Framer Motion
- **Wave pattern animation**: Staggered entrance animation based on row/column position
- **Reduced motion support**: Use CSS `prefers-reduced-motion` and Framer Motion's `useReducedMotion`

### Components Following Glassmorphism

| Component        | File                                   | Key Features                                           |
| ---------------- | -------------------------------------- | ------------------------------------------------------ |
| StaffCarousel    | `src/components/StaffCarousel.tsx`     | Premium glass cards, wave animations, hover effects    |
| GlassPanel       | `src/components/shared/GlassPanel.tsx` | Gradient borders, radial highlights, scroll animations |
| HeroSection      | `src/components/Hero.tsx`              | Premium logo section, animated gradient                |
| Partners         | `src/components/Partners.tsx`          | Glassmorphism section design                           |
| Testimonials     | `src/components/Testimonials.tsx`      | Navigation, enhanced card styling                      |
| News             | `src/components/News.tsx`              | Premium glassmorphism design                           |
| FeaturedGallery  | `src/components/FeaturedGallery.tsx`   | Glassmorphism visual effects                           |
| Services         | `src/components/Services.tsx`          | Glassmorphism with scroll animations                   |
| ConsultationPage | `src/components/ConsultationPage.tsx`  | Premium glassmorphism effects                          |

## Performance Optimizations

### Image Optimization

- **Sharp-based optimization** (`src/app/api/optimize-image/route.ts`): On-the-fly image resizing and format conversion.
- **WebP/AVIF support**: Automatic modern format serving with JPEG fallback.
- **Responsive images**: `src/components/images/ResponsiveImage.tsx` and `ProgressiveImage.tsx` with lazy loading.
- **CDN integration**: Cloudflare R2 for media storage with edge caching.

### Caching Strategy

| Cache Type       | Policy                                                                   | Use Case           |
| ---------------- | ------------------------------------------------------------------------ | ------------------ |
| Immutable Assets | `public, max-age=31536000, immutable`                                    | Versioned JS/CSS   |
| Public SWR Long  | `public, max-age=86400, s-maxage=604800, stale-while-revalidate=2592000` | Static content     |
| Semi-Dynamic SWR | `public, max-age=300, s-maxage=3600, stale-while-revalidate=86400`       | API responses      |
| Private Short    | `private, max-age=30, stale-while-revalidate=120`                        | User-specific data |

Cache policies defined in `src/lib/cache/policies.ts`.

### Code Splitting & Lazy Loading

- **Deferred sections** (`src/components/DeferredHomeSections.tsx`): Below-fold content lazy loaded.
- **Heavy component dynamic imports**: 3D backgrounds, effect modules loaded on demand.
- **Web Workers**: Photo grid calculations offloaded to `src/workers/photoGridRows.worker.ts`.

### Performance Monitoring

- **Performance Orchestrator** (`src/lib/performance/PerformanceOrchestrator.ts`): Central coordination of all performance subsystems.
- **Long Task Observer** (`src/lib/performance/longTaskObserver.ts`): Monitors main thread blocking.
- **Interaction Monitor** (`src/lib/performance/interactionMonitor.ts`): Tracks INP and interaction latency.
- **Memory Intelligence** (`src/lib/performance/memoryIntelligence.ts`): Device memory-based quality adaptation.
- **Session Model** (`src/lib/performance/sessionModel.ts`): Per-session quality tracking.
- **Telemetry** (`src/lib/performance/telemetry.ts`): Performance metric collection and reporting.
- **SSR Adaptation** (`src/lib/performance/ssrAdaptation.ts`): Server-side rendering optimization.
- **Hydration Strategy** (`src/lib/performance/hydrationStrategy.tsx`): Progressive hydration control.
- **Adaptive Asset Loader** (`src/lib/performance/adaptiveAssetLoader.ts`): Quality-aware asset loading.
- **Idle Load** (`src/lib/performance/idleLoad.ts`): requestIdleCallback-based deferred loading.
- **Core Web Vitals**: Integrated with `@cloudflare/speed-insights`.
- **Analytics deferral**: Non-critical analytics scripts loaded after hydration.
- **26 performance modules** in `src/lib/performance/` totaling ~6,500 LOC.
- **4-tier caching**: HTTP, Distributed (Redis/Upstash), Session, Client Memory.
- **Quality modes**: Premium (55fps), Balanced (45fps), Efficient (30fps), Survival.
- **Server-side data fetching**: Optimized hooks for price list without TanStack Query runtime, deferred rendering, database-integrated caching.

## SEO Architecture

### Slug Management

- **Polish transliteration** (`src/lib/procedureSeo.ts`, `src/lib/staffSeo.ts`): Automatic character mapping (ą→a, ć→c, etc.).
- **Cross-entity uniqueness**: `src/app/api/admin/check-slug/route.ts` validates slugs across procedures, staff, services, news.
- **Locale-aware URLs**: Language-prefixed routes (`/pl/`, `/en/`, `/de/`) with German TLD support.

### Dynamic Sitemaps

- **Sitemap index** (`src/app/sitemap.xml/`): Dynamic sitemap index.
- **Locale sitemaps**: `src/app/sitemap-pl.xml/`, `sitemap-en.xml/`, `sitemap-de.xml/` per language.
- **International sitemap**: `src/app/sitemap-international.xml/` for country-market pages.
- **Shared sitemap logic**: `src/app/sitemap-shared.ts` shared generation utilities.
- **API sitemaps** (`src/app/api/sitemap/`): Entity sitemaps for procedures, staff, news, patient content.
- **Robots**: `src/app/robots.ts` dynamic robots.txt generation.

### Metadata Generation

- **OpenGraph support** (`src/lib/generatePageMetadata.ts`): Dynamic OG images, titles, descriptions.
- **JSON-LD structured data**: Schema.org Physician markup for staff profiles.
- **Canonical URLs**: Locale-aware canonical link generation.

## SEO Management System

### Overview

Comprehensive SEO management with real-time scoring, validation, and quality assurance.

### Procedure SEO (`src/lib/procedureSeo.ts`)

**Features:**

- Real-time SEO scoring with 9 weighted metrics (title, description, slug, keywords, imageAlt, ogTags, canonical, readability, keywordDensity)
- Polish character transliteration (ą→a, ć→c, ę→e, ł→l, ń→n, ó→o, ś→s, ź→z, ż→z)
- AI-powered auto-generation of SEO fields from procedure content
- Visual score meters with color coding (red/yellow/green)
- Character limits: title (30-60), description (120-160), slug (max 75)

**SEO Score Thresholds:**

```typescript
SEO_LIMITS = {
    title: { min: 30, optimal: 50, max: 60 },
    description: { min: 120, optimal: 150, max: 160 },
    slug: { max: 75 },
    keywords: { min: 3, max: 10 },
};
```

### Staff SEO (`src/lib/staffSeo.ts`)

- Mirrored functionality for staff/doctor profiles
- Schema.org Physician structured data generation
- Real-time slug availability checking
- Bio content analysis for keyword density

### SEO Sentinel (`src/lib/seoSentinel.ts`)

Profile-based validation engine with publish gating.

**Profiles:**

| Profile           | Use Case           | Key Metrics                               |
| ----------------- | ------------------ | ----------------------------------------- |
| `procedure`       | Medical procedures | Title, description, keywords, readability |
| `staff`           | Doctor profiles    | Bio, specialties, certifications          |
| `news`            | News articles      | Headline, excerpt, content quality        |
| `local-seo`       | Location pages     | Geo-targeting, local keywords             |
| `patient-content` | Patient guides     | Educational value, accessibility          |

### SEO Quality Assurance (`src/lib/seoQuality.ts`)

- **Duplicate Detection**: SimHash-based fingerprinting (64-bit hashes)
- **Content Fingerprinting**: N-gram analysis for similarity detection
- **Indexation Monitoring**: Google index status tracking
- **Canonical Management**: Automatic canonical URL generation

## Patient Content Management System

### Overview

Structured content management for patient-facing educational materials, guides, and resources.

### Content Types

| Type          | Description                            | Example                   |
| ------------- | -------------------------------------- | ------------------------- |
| `guide`       | Medical guides and educational content | Post-operative care guide |
| `preparation` | Pre-visit preparation instructions     | Before surgery checklist  |
| `faq`         | Frequently asked questions             | Recovery timeline FAQ     |
| `resource`    | Downloadable resources and documents   | Consent forms, brochures  |

### Content Categories

- `before-visit` - Pre-appointment preparation
- `post-op` - Post-operative care instructions
- `stay` - Clinic stay information
- `finance` - Payment and financing information
- `general` - General information

### Architecture

```
Database Layer:
├── patient_content table (main content entity)
├── content_translations table (multi-language support)
└── file attachments with download tracking

API Layer:
├── GET /api/patient-content (list with filters)
├── POST /api/patient-content (create - admin only)
├── GET /api/patient-content/[id] (single item)
├── PUT /api/patient-content/[id] (update - admin only)
└── DELETE /api/patient-content/[id] (delete - admin only)

UI Layer:
├── PatientContentManager (admin interface)
│   ├── List view with search/filter
│   ├── Drag-and-drop reordering
│   ├── TranslationTabs integration
│   └── AIFormFillButton support
└── Patient content display components (marketing pages)
```

### Features

- Multi-language support via `content_translations` table
- Icon selection using Lucide icons
- File attachments with download count tracking
- SEO metadata per content item
- Publish/draft workflow with scheduling
- Order index for manual sorting
- Admin-only write operations with RBAC

## Constraints

- App Router only (no `/pages`).
- Luxury aesthetic + stable animations.
- Mandatory security headers + request tracking.
- GDPR/CCPA compliant cookie consent.
- No Prisma, no second ORM, no legacy Vite expansion.
- All API routes use `{ success, data?, error? }` envelope via `withErrorHandling()`.
- `x-request-id` propagation through all layers.

---

## Server Architecture Extensions

### Tenant Context Layer (`src/server/context/` — 11 files)

AsyncLocalStorage-based tenant context propagation:

| File | Purpose |
|------|---------|
| `tenantContext.ts` | ALS tenant context (DB + file + cache resolution) |
| `tenantResolver.ts` | Subdomain/domain/header/JWT tenant resolution |
| `getCurrentTenant.ts` | Get current tenant from context |
| `tenantDiContainer.ts` | Tenant-scoped dependency injection |
| `tenantScope.ts` | Tenant scoping utilities for queries |
| `withTenantRequest.ts` | Wrapper for tenant-aware request handling |
| `index.ts` | Barrel export |
| `__tests__/` | 4 test files |

### AI Governance (`src/server/ai/governance/`)

AI content generation tracking with approval workflows, medical review routing, and audit logging. API endpoints at `/api/ai-governance/history` and `/api/ai-governance/approvals`.

### Compliance (`src/server/compliance/`)

GDPR retention policy enforcement (`gdpr-retention-policy.ts`) with configurable retention periods per compliance class (standard 90d, gdpr 30d, hipaa 2190d, pl_medical_records 7300d).

### Observability (`src/server/observability/`)

Server-side latency profiling and price list observability. Tracks SLA compliance and request-level performance metrics.

### Orchestrator (`src/server/orchestrator/`)

Resilience patterns for service calls:

| File | Purpose |
|------|---------|
| `adaptive-retry.ts` | Adaptive retry with exponential backoff |
| `adaptive-sla.ts` | SLA-aware request handling |
| `circuit-breaker.ts` | Circuit breaker pattern for external calls |

### Event Bus (`src/server/events/`)

Typed event bus (`eventBus.ts`) for plugin hooks, audit trails, and cross-module communication.

### OpenAPI (`src/server/openapi/`)

OpenAPI/Swagger spec generation (`generateSpec.ts`) from route handlers. CLI: `npm run openapi:generate`.

### Rollout (`src/server/rollout/`)

Canary rollout orchestration for price list and other features (`cennikOrchestratorRollout.ts`).

### Server Cache (`src/server/cache/`)

Task result caching (`task-result-cache.ts`) for expensive server-side computations.

### Server Services (`src/server/services/` — 154 files)

Organized by domain with subdirectories:

| Subdirectory | Purpose |
|--------------|---------|
| `auth/` | Authentication core (14 files) |
| `agent-platform/` | Multi-agent runtime services |
| `billing/` | Stripe-ready billing services |
| `chatbot/` | AI chatbot services (12 files) |
| `compliance/` | Compliance services |
| `frontend/` | Frontend module loading |
| `infrastructure/` | Infrastructure services |
| `integration/` | External integrations |
| `platform/` | Platform-level services |
| `tenant/` | Tenant-scoped services |
| `__tests__/` | 29 test files |

Plus 40+ standalone service files for procedures, pricing, SEO, staff, news, locations, exchange rates, and more.

### Server Repositories (`src/server/repositories/` — 61 files)

Data access layer with tenant-scoped queries. All repositories enforce `tenant_id` isolation.

### Server Validators (`src/server/validators/` — 20 files)

Zod-based input validation for all API endpoints.

### Server Controllers (`src/server/controllers/` — 15 files)

Thin controller layer delegating to services. All controllers use `withErrorHandling()` wrapper.

---

## Modular Middleware (`src/middleware/` — 15 files)

Phase 3 SaaS middleware split into composable units:

| File | Purpose |
|------|---------|
| `orchestrator.ts` | Chains all middleware units in sequence |
| `tenant.ts` | Tenant resolution from subdomain/domain/header/JWT |
| `waf.ts` | SQLi/XSS/LFI protection, anomaly scoring |
| `csp.ts` | Content Security Policy headers (per-tenant) |
| `authentication.ts` | JWT-based auth, RBAC enforcement |
| `locale.ts` | i18n locale detection and routing |
| `rateLimit.ts` | Sliding-window rate limiting (per-tenant) |
| `redirects.ts` | URL redirect rules |
| `performance.ts` | Performance monitoring middleware |
| `index.ts` | Barrel export + composition helper |
| `types.ts` | Shared middleware types |
| `utils.ts` | Shared middleware utilities |
| `__tests__/` | 3 test files |

---

## Plugin System (`src/plugins/` — 7 files)

Plugin infrastructure for optional tenant features:

| File | Purpose |
|------|---------|
| `config.ts` | Plugin configuration schema |
| `loader.ts` | Plugin discovery and loading |
| `manager.ts` | Plugin lifecycle management |
| `registry.ts` | Plugin registry and lookup |
| `index.ts` | Barrel export |
| `components/` | Plugin UI components (3 files) |
| `__tests__/` | 3 test files |

**Plugin candidates:** AI chatbot, SEO Command Center, medical travel wizard, 3D background, AI form fill.

**Platform packages:**
- `packages/platform-config/` — Canonical `TenantConfig` Zod schema
- `packages/plugin-sdk/` — Plugin manifest types, hooks, and SDK

---

## Module System (`src/modules/` — 85 files)

Feature modules with self-contained logic, services, and components:

| Module | Files | Purpose |
|--------|-------|---------|
| `booking/` | 18 | Booking engine and workflow |
| `branding/` | 13 | Tenant branding and asset management |
| `contact/` | 17 | Contact form and message handling |
| `gbp/` | 14 | Google Business Profile integration |
| `medical-travel/` | 24 | Medical tourism workflow |
| `theme/` | 32 | Theme generation and customization |

---

## Theme Engine (`src/engine/` — 43 files)

Theme generation and factory system for tenant-specific visual customization. Generates CSS variables, Tailwind config, and design tokens from tenant branding configuration.

---

## DTO Layer (`src/dto/` — 44 files)

Typed Data Transfer Objects for API request/response contracts:

| Directory | Purpose |
|-----------|---------|
| `admin/` | Admin DTOs |
| `auth/` | Authentication DTOs |
| `booking/` | Booking DTOs |
| `news/` | News DTOs |
| `patient/` | Patient content DTOs |
| `pricing/` | Pricing DTOs |
| `procedure/` | Procedure DTOs |
| `seo/` | SEO DTOs |
| `service/` | Service DTOs |
| `settings/` | Settings DTOs |
| `shared/` | Shared/common DTOs (9 files) |
| `staff/` | Staff DTOs |

---

## Tenant Configuration (`src/config/` — 22 files)

SaaS tenant configuration layer:

| File | Purpose |
|------|---------|
| `tenant.schema.ts` | Zod validation for TenantConfig |
| `tenant.build.ts` | Tenant config builder |
| `defaults.ts` | Default values and plan feature limits |
| `features.ts` | `isFeatureEnabled()` / `getEnabledFeatures()` |
| `tenantBranding.ts` | Tenant branding config |
| `TenantBrandingProvider.tsx` | React provider for tenant branding |
| `brandingLoader.ts` | Branding config loader |
| `brandingCache.ts` | Branding cache layer |
| `brandingSchema.ts` | Branding Zod schema |
| `navigation.ts` | Dynamic navigation builder |
| `navigationConfig.ts` | Navigation configuration |
| `performanceBudgets.ts` | Per-tenant route performance budgets |
| `securityDomains.ts` | Per-tenant CSP/WAF domains |
| `seoBridge.ts` | SEO config bridge (config → DB) |
| `seoSentinelProfiles.ts` | SEO Sentinel profile configuration |
| `frontend-modules.defaults.ts` | Frontend module defaults |
| `frontend-modules.schema.ts` | Frontend module Zod schema |
| `apiVersions.ts` | API versioning config |
| `themeCache.ts` | Theme cache layer |
| `procedureSearchBar.ts` | Procedure search bar config |

---

## Server vs Client Component Architecture

### Server Components (Default)

Server Components render exclusively on the server and are the default in Next.js App Router:

```tsx
// Server Component Example - No 'use client' directive
import type { Metadata } from 'next';
import dynamic from 'next/dynamic';

// Server Components can be async
export async function generateMetadata(): Promise<Metadata> {
    return { title: 'Page Title' };
}

export default async function Page() {
    // Can access server-only resources directly
    const data = await db.query.procedures.findMany();
    return <div>{/* Render data */}</div>;
}
```

**Characteristics:**

- No `'use client'` directive at top of file
- Can be async functions
- Can access database, file system, and other server-only APIs
- Cannot use React hooks (useState, useEffect, etc.)
- Cannot use browser-only APIs (window, document, localStorage)
- Smaller client bundle size (no JS shipped for pure Server Components)
- Better SEO as content is in initial HTML

### Client Components

Client Components run in the browser and must be explicitly marked:

```tsx
// Client Component Example
'use client';

import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';

export default function InteractiveComponent() {
    const [isOpen, setIsOpen] = useState(false);

    useEffect(() => {
        // Browser-only code
        localStorage.setItem('key', 'value');
    }, []);

    return <motion.div animate={{ opacity: 1 }} />;
}
```

**Characteristics:**

- Must include `'use client'` directive at the very top
- Can use all React hooks
- Can use browser APIs
- Cannot access server-only resources directly
- Included in client JavaScript bundle
- Rendered on server for initial HTML (hydrated on client)

### When to Use Each

| Use Case               | Component Type | Example                    |
| ---------------------- | -------------- | -------------------------- |
| Static content, SEO    | Server         | Page layout, metadata      |
| Database queries       | Server         | Data fetching in page.tsx  |
| Form handling (server) | Server         | Server Actions             |
| Animations             | Client         | Framer Motion components   |
| Interactive UI         | Client         | Buttons, modals, carousels |
| Browser storage        | Client         | localStorage usage         |
| Custom hooks           | Client         | useFocusTrap, useDebounce  |
| Third-party React libs | Client         | Most npm React components  |

---

## Dynamic Import Patterns

### Basic Dynamic Import

```tsx
import dynamic from 'next/dynamic';

// Default: SSR enabled (component pre-rendered on server)
const Component = dynamic(() => import('@/components/Component'));
```

### Client-Only Dynamic Import

```tsx
// SSR disabled - only renders on client
const HeavyComponent = dynamic(() => import('@/components/HeavyComponent'), {
    ssr: false,
});
```

### With Loading State

```tsx
const ComponentWithSkeleton = dynamic(() => import('@/components/Component'), {
    loading: () => <Skeleton />,
});
```

### Marketing Page Pattern (March 2026)

The marketing page uses a tiered loading strategy:

```tsx
// src/app/[locale]/(marketing)/page.tsx
import dynamic from 'next/dynamic';
import Hero from '@/components/Hero'; // Static import - critical

// Dynamic imports for code splitting
const AboutSection = dynamic(() => import('@/components/AboutSection'));
const FeaturedGallery = dynamic(() => import('@/components/FeaturedGallery'));
const Partners = dynamic(() => import('@/components/Partners'));

// Deferred sections (client-only)
const DeferredHomeSections = dynamic(() => import('@/components/DeferredHomeSections'), {
    ssr: false,
});

export default function HomePage() {
    return (
        <>
            <Hero /> {/* Immediate - critical */}
            <FeaturedGallery /> {/* Dynamic with SSR */}
            <AboutSection /> {/* Dynamic with SSR */}
            <DeferredHomeSections /> {/* Client-only deferred */}
            <Partners /> {/* Dynamic with SSR for SEO */}
        </>
    );
}
```

### Deferred Loading Strategy

```tsx
// src/components/DeferredHomeSections.tsx
'use client';

import dynamic from 'next/dynamic';
import { useEffect, useState } from 'react';

const FeaturedProcedures = dynamic(() => import('@/components/FeaturedProcedures'), {
    ssr: false,
    loading: () => null,
});

const News = dynamic(() => import('@/components/News'), {
    ssr: false,
    loading: () => null,
});

export default function DeferredHomeSections() {
    const [show, setShow] = useState(false);

    useEffect(() => {
        // Use requestIdleCallback for non-critical content
        if ('requestIdleCallback' in window) {
            window.requestIdleCallback(() => setShow(true), { timeout: 2000 });
        } else {
            setTimeout(() => setShow(true), 900);
        }
    }, []);

    return show ? (
        <>
            <FeaturedProcedures />
            <News />
        </>
    ) : null;
}
```

### SSR Configuration Matrix

| Configuration              | Server Render | Client Hydrate | Use Case             |
| -------------------------- | ------------- | -------------- | -------------------- |
| `ssr: undefined` (default) | Yes           | Yes            | SEO-critical content |
| `ssr: true`                | Yes           | Yes            | Same as default      |
| `ssr: false`               | No            | Yes            | Browser-only code    |
| `loading: Component`       | -             | -              | Loading placeholder  |

---

## Pricing & Currency System

### Overview

The platform supports multi-currency pricing with doctor-specific overrides and real-time exchange rate management.

### Database Layer

**Tables:**

- `price_catalog_entries` - Default procedure pricing in PLN
- `price_catalog_doctor_overrides` - Doctor-specific pricing overrides
- `doctor_procedure_prices` - Legacy mirrored table for backward compatibility
- `exchange_rates` - Currency exchange rates (PLN base)
- `exchange_rate_settings` - Commercial margin and rounding configuration

### API Layer

| Endpoint                         | Method  | Description                              |
| -------------------------------- | ------- | ---------------------------------------- |
| `/api/procedures/price-list`     | GET     | Public pricing list with currency format |
| `/api/exchange-rates`            | GET     | Public exchange rates (PLN base)         |
| `/api/exchange-rates/settings`   | GET/PUT | Admin margin/rounding settings           |
| `/api/user/preferences/currency` | GET/PUT | User currency preference                 |

### Currency Features

1. **Multi-Currency Display**: PLN, EUR, USD, GBP
2. **Real-Time Conversion**: Base PLN rates with configurable margins
3. **User Preferences**: LocalStorage persistence per visitor
4. **Admin Controls**: Margin adjustment, rounding rules
5. **Doctor Overrides**: Individual pricing per doctor/procedure combination

---

## Component Boundary Decisions

### Marketing Page Component Tree

```
HomePage (Server)
├── script (JSON-LD - Server)
├── ScrollNarrativeSection (Client)
│   └── Hero (Client)
│       ├── SafePremiumBackground (Client - 3D)
│       └── LandingHeader (Client)
├── FeaturedGallery (Dynamic - SSR)
├── AboutSection (Dynamic - SSR)
├── DeferredHomeSections (Client wrapper)
│   ├── FeaturedProcedures (Dynamic - No SSR)
│   ├── News (Dynamic - No SSR)
│   └── Testimonials (Dynamic - No SSR)
└── Partners (Dynamic - SSR for SEO)
```

### Decision Rationale

1. **Hero**: Static import (critical above-fold content)
2. **FeaturedGallery/AboutSection**: Dynamic with SSR (important but not blocking)
3. **DeferredHomeSections**: Client-only wrapper (below-fold optimization)
4. **Partners**: Dynamic with SSR (SEO visibility for partner logos)

---

## Route Group Architecture

```
src/app/[locale]/
├── layout.tsx                  # Locale provider wrapper
├── (marketing)/               # Public marketing routes
│   ├── layout.tsx             # Transparent header + footer
│   ├── page.tsx               # Home with dynamic imports
│   ├── zabiegi/               # Procedures
│   ├── zespol/                # Team
│   └── ...
└── (admin)/                   # Protected admin routes
    ├── layout.tsx             # Admin shell
    ├── login/page.tsx         # Auth entry
    └── dashboard/             # Admin dashboard
```

**Route Groups Benefits:**

- Different layouts for marketing vs admin
- Parallel routes for modals (@modal slot)
- Shared loading/error boundaries per group
- Organized without affecting URL structure

---

## SaaS Multi-Tenant Architecture (Phases 1-7)

**Status:** Phase 1-2 shipped, Phase 3+ in progress | **Reference:** `SAAS_ARCHITECTURE_ANALYSIS.md`

The platform is evolving from a single-clinic implementation (Art Medical Center, Szczecin) into a reusable **ALIEN Platform** — a master codebase that generates deployments for multiple medical clinics via tenant configuration overlays.

### Tenancy Model

- **Shared database, row-level isolation** — all business tables carry `tenant_id`; PostgreSQL RLS as defense-in-depth.
- **Tenant resolution** via subdomain, custom domain, header, or JWT claim.
- **Configuration hierarchy:** DB tenant override → env vars → `tenant.config.json` → mesh runtime config → schema defaults.

### Target Architecture

```
EDGE LAYER (Cloudflare Edge / Middleware)
  Tenant Resolve | WAF | CSP | Auth (JWT) | Rate Limiting (per-tenant)
APP LAYER (Next.js App Router)
  Marketing Pages (configurable slugs/sections) | Admin Dashboard (plugin-aware) | API Routes (tenant-scoped, versioned)
SERVICE LAYER
  Tenant Config | Booking | Patient | Content/SEO | Plugin System (event bus, hooks, slots)
DATA LAYER
  Drizzle ORM (tenant scoping) | R2 Storage (scoped) | Cache (tenant-scoped) | Event Bus (audit, hooks)
  PostgreSQL (Neon) — shared DB, tenant_id row isolation
```

### Module Classification

| Category | Description |
|----------|-------------|
| **Core Platform** | Auth/RBAC, middleware, DB layer, API envelope, logging, i18n, admin shell, booking engine — shared by every deployment |
| **Configurable Modules** | SEO config, theme presets, navigation, route slugs, performance budgets — driven by `tenant.config.json` |
| **Client-Specific Extensions** | Clinic NAP, doctor profiles, procedure catalog, brand assets, redirects, country markets — live in `tenant-assets/` |
| **Plugin Candidates** | AI chatbot, SEO Command Center, medical travel wizard, 3D background, AI form fill — optional per tenant |

### 7-Phase SaaS Migration Roadmap

| Phase | Name | Effort | Key Deliverables |
|-------|------|--------|------------------|
| **1** | Configuration Extraction | ~8d | `tenant.config.json`, config loader + Zod schema, `seoConfig.ts` refactored to read from config/DB, route labels → i18n, `isFeatureEnabled` helper |
| **2** | Database Multi-Tenancy | ~14d | `tenants`/`tenant_domains`/`tenant_subscriptions`/`tenant_usage` tables, `tenant_id` on all P0 tables, composite unique indexes, tenant-scoped repositories, JWT carries `tenantId`, R2/cache/log tenant scoping |
| **3** | Middleware & Config Runtime | ~11d | Monolithic middleware split into composable units (`tenant.ts`, `waf.ts`, `csp.ts`, `auth.ts`, `locale.ts`, `cache.ts`, `rateLimit.ts`), tenant resolution, dynamic CSP/WAF, theme factory, navigation builder, API v1 versioning |
| **4** | Multi-Tenancy UI & Billing | ~13d | Tenant-aware admin dashboard, `tenant_id` on P1/P2 tables, subscription/billing tables (Stripe-ready), per-tenant rate limits, superadmin RBAC, tenant onboarding wizard |
| **5** | Plugin Architecture | ~15d | Plugin manifest + registry + `plugin_registry` table, typed event bus, extract chatbot/SEO CC/medical travel/3D background as plugins, plugin admin UI |
| **6** | Master Codebase Template Generation | ~10d | CLI generator (`create-clinic`), template repo structure, Cloudflare deployment automation, asset sync, master→client sync strategy |
| **7** | Production Hardening | ~9d | E2E multi-tenant tests, data isolation audit, multi-tenant load testing, GDPR per-tenant review, monitoring dashboards, onboarding/offboarding runbook |

**Total estimated effort:** ~80 engineering days (~16 weeks / 1 engineer, ~8 weeks / 2 engineers)

### File Structure (Shipped — Phase 1-2)

```
src/
  config/
    tenant.schema.ts           # Zod validation ✅
    tenant.build.ts            # Tenant config builder ✅
    defaults.ts                # Default values + plan limits ✅
    features.ts                # isFeatureEnabled() ✅
    tenantBranding.ts          # Tenant branding config ✅
    brandingLoader.ts          # Branding loader ✅
    brandingCache.ts           # Branding cache ✅
    navigation.ts              # Dynamic nav builder ✅
    navigationConfig.ts        # Navigation config ✅
    securityDomains.ts         # Per-tenant CSP/WAF ✅
    performanceBudgets.ts      # Per-tenant budgets ✅
    seoBridge.ts               # SEO config bridge ✅
    frontend-modules.*.ts      # Frontend module config ✅
  server/
    context/
      tenantContext.ts         # ALS tenant context ✅
      tenantResolver.ts        # Tenant resolution ✅
      getCurrentTenant.ts      # Get current tenant ✅
      tenantDiContainer.ts     # Tenant DI container ✅
      tenantScope.ts           # Query scoping ✅
      withTenantRequest.ts     # Request wrapper ✅
    events/
      eventBus.ts              # Event bus for plugins ✅
  plugins/                     # Plugin infrastructure ✅
  engine/                      # Theme engine ✅
  modules/                     # Feature modules ✅
  dto/                         # DTO layer ✅
  design-system/               # 154 files ✅
packages/
  plugin-sdk/                  # Plugin manifest types ✅
  platform-config/             # TenantConfig types, Zod schemas ✅
tenant-assets/
  alien/                         # ALIEN-specific assets ✅
tenant.config.json             # Default ALIEN tenant config ✅
```

### 31-System Mesh Alignment

| Mesh Cluster | SaaS Alignment | Key Impact |
|--------------|----------------|------------|
| **Cognitive (1,2,3,6,7)** | 40% | Tenant context propagation through skills, agents, memory |
| **Infrastructure (4,5,8,10,18,19)** | 60% | Tenant-scoped logging, RBAC boundaries, analytics isolation |
| **Growth (9,12,13,14,15,20)** | 20% — **Critical** | All SEO/CRO/schema systems must move from hardcoded constants to DB/config |
| **Polish (11,16,17)** | 70% | Brand tokens need tenant parameterization; a11y unchanged |
| **Orchestrator (21)** | 50% | Completion certification needs tenant context |

**Overall mesh readiness for SaaS: ~45%** — Growth cluster is the biggest gap.

### Mesh-First Execution Order

1. **S8 (Security)** — Tenant RBAC in auth + middleware
2. **S9 + S14 (SEO + Schema)** — Extract hardcoded data to DB/config
3. **S4 (Logging)** — `tenant_id` in all log events
4. **S16 (Brand)** — Parameterize design tokens
5. **S2 (Skill Registry)** — Feature-gate skills per tenant
6. **S3 + S7 (Agents + Memory)** — Tenant-scoped orchestration
7. **S21 (Orchestrator)** — Tenant-aware completion certification

### Configuration Hierarchy (Mesh + SaaS Merged)

```
Tenant-specific override (DB: tenants.config JSONB)    ← Highest
Environment Variables (ALIEN_* / NEXT_PUBLIC_*)
Local Config File (tenant.config.json)
Mesh Runtime Config (config/runtime.json)
Schema-Defined Defaults (src/config/defaults.ts)       ← Lowest
```

### Multi-Tenant Validation Gates

```
tenant_isolation_test       # No cross-tenant data access
tenant_config_completeness  # All required config fields populated
tenant_branding_consistency # Theme tokens validate against DESIGN.md
tenant_schema_migration     # tenant_id columns exist and are NOT NULL
tenant_subscription_valid   # Tenant subscription active
```

### Deployment Patterns

- **Pattern A (recommended for 10-50 tenants):** Same repo, multiple Cloudflare projects, each with `TENANT_SLUG` env var.
- **Pattern B (recommended for 50+ tenants):** Separate client repos via npm packages or git subtree; platform updates consumed as semver packages.

### SaaS Phase 8-9 Implementation Plans (2026-06-26 → 2026-06-27)

Detailed technical implementation plans for SaaS transformation:

**Phase 8 — Configuration & Content Migration:**

| Phase | Document | Scope |
|-------|----------|-------|
| 8A | `PHASE-8A-ORGANIZATION-BRANDING-CONFIG.md` | TenantConfig extraction, branding decoupling, NAP/identity migration |
| 8B | `PHASE-8B-MEDICAL-CONTENT-BUSINESS-DATA-MIGRATION.md` | Medical content, procedures, staff, pricing data migration to tenant-scoped |
| 8C | `PHASE-8C-NAVIGATION-ROUTING-SEO-CONFIGURATION.md` | Route slug config, nav builder, SEO bridge per tenant |
| 8D | `PHASE-8D-CONFIGURATION-CONSOLIDATION-CLEANUP.md` | Config consolidation, dead code removal, final cleanup |

**Phase 9 — API Architecture & Standards:**

| Phase | Document | Scope |
|-------|----------|-------|
| 9A | `PHASE-9A-API-ARCHITECTURE-STANDARDS.md` | API versioning (`/api/v1`), response envelope, error mapping, base utilities |
| 9B | `PHASE-9B-DTO-VALIDATION-LAYER.md` | DTO patterns, Zod validation, request/response typing |
| 9C | `PHASE-9C-PAGINATION-FILTERING-API-DOCS.md` | Pagination, filtering, OpenAPI/Swagger docs generation |

**Existing infrastructure ready for Phase 8-9:**
- `packages/platform-config/` — Canonical `TenantConfig` Zod schema
- `src/config/tenant.schema.ts`, `src/config/defaults.ts`, `src/config/seoBridge.ts`
- `src/server/context/tenantContext.ts` — Tenant context loader (ALS + DB + file + cache)
- 366 route handlers using `{ success, data?, error? }` envelope
- `withErrorHandling()` wrapper, `ServiceError` hierarchy, `x-request-id` propagation

### Phase 4 Autonomous Learning Architecture (2026-06-27)

The Python runtime layer (`runtime/`) includes a full autonomous learning pipeline and 31-system mesh orchestration:

```
Pattern Ingestion → Blueprint Building → Validation → Compilation → Skill Registration
                                                          ↓
Workflow Templates → Playbook Generation → DAG Building → Execution with Retry
                                                          ↓
Learning Pipeline: Consolidate → Synthesize → Generate → Register → Track
```

| Package | Purpose |
|---------|---------|
| `runtime/synthesis/` (8 files) | ToolBlueprint → SynthesizedTool pipeline |
| `runtime/playbooks/` (9 files) | WorkflowTemplate → Playbook → ExecutionDAG |
| `runtime/registration/` (5 files) | SynthesizedTool → SkillRegistration |
| `runtime/learning/` (5 files) | LearningPipeline + triggers + feedback hooks |
| `runtime/phase4/` (4 files) | Phase4Config + Phase4Runtime + bootstrap |
| `runtime/agents/` (22 files) | Agent registry, base classes, core/specialist/subagent dirs |
| `runtime/cognition/` (7 files) | Dependency graph, engine, repo cognition |
| `runtime/collaboration/` (5 files) | Blackboard, conflict bridge |
| `runtime/cache/` (3 files) | Cache manager and strategies |
| `runtime/memory/` (19 files) | Persistent memory and embeddings |
| `runtime/orchestration/` (10 files) | Orchestration engine and coordination |
| `runtime/event_mesh/` (8 files) | Event mesh for subsystem communication |
| `runtime/execution/` (12 files) | Execution engine and tool dispatch |
| `runtime/validation/` (7 files) | Validation framework |
| `runtime/workflow/` (9 files) | Workflow engine |
| `runtime/knowledge/` (8 files) | Knowledge graph and repository |
| `runtime/deployment/` (5 files) | Deployment orchestration |
| `runtime/evolution/` (5 files) | Self-evolution pipeline |
| `runtime/self_evolution/` (7 files) | Self-evolution subsystem |
| `runtime/consolidation/` (6 files) | Memory consolidation |
| `runtime/delegation/` (5 files) | Agent delegation framework |
| `runtime/model_router/` (8 files) | Model routing and selection |
| `runtime/monitoring/` (4 files) | Runtime monitoring |
| `runtime/performance/` (5 files) | Performance subsystem |
| `runtime/health/` (3 files) | Health checks |
| `runtime/seo/` (5 files) | SEO subsystem |
| `runtime/structured_data/` (4 files) | Structured data generation |
| `runtime/ux/` (5 files) | UX subsystem |
| `runtime/cro/` (5 files) | CRO subsystem |
| `runtime/config/` (2 files) | Runtime configuration |
| `runtime/kernel/` (6 files) | Runtime kernel |
| `runtime/repository/` (8 files) | Repository pattern |
| `runtime/phase3/` (4 files) | Phase 3 runtime |

**Tests:** 59 unit + 6 integration (all passing). Phase 3: 65/65 (no regressions).

### 31-System Mesh Expansion (2026-07-04)

- Skills registry: 625 skills (`skills/skills.json`, 256D embeddings)
- Sub-agents: 149 unique registered in `ALIEN.py`
- Max concurrent per agent: 8 (total capacity: 1192 slots)
- Skill-to-system map: 626 mappings (100% coverage, 0 orphans)
- Master launcher: `ALIEN.py` (renamed from `ALIEN_LangChain.py`)
- Mesh probe: `python3 ALIEN.py /home/iblu/ALIEN --task "<prompt>"`
- Probe optimizations: parallelized (ThreadPoolExecutor max_workers=8), file-based cache (60s TTL), lazy heavy imports, task-type classification
- Probe time: ~40s → <1s cold, <0.2s warm cache
- Smoke test: `npm run orchestrator:smoke`
- IDE adapters: `.windsurfrules`, `.cursor/rules/`, `.devin/rules/`, `.kilocode/rules/`, `.opencode/`, `.continue/rules/`, `.github/copilot-instructions.md` — all synced via `npm run ai-config:sync` (33+ adapter targets)
