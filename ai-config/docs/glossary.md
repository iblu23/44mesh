# Glossary

## Core Architecture

- **App Router**: Next.js file-system routing under `src/app`.
- **Route Handler**: API endpoint implemented as `route.ts` in App Router.
- **RSC**: React Server Components (default in App Router).
- **Client Component**: Component with `'use client'` for browser interactivity.
- **Locale Prefix (`always`)**: All locales are URL-prefixed (`/pl`, `/en`, `/de`).
- **Request ID**: `x-request-id` header for trace/log correlation.
- **Envelope Response**: JSON shape `{ success, data?, error? }`.
- **Feature Module**: Encapsulated module under `src/features/` containing types, validation, services, API handlers, and components.
- **Server Layer**: Backend logic under `src/server/` with controllers, services, repositories, and validators.
- **Drizzle ORM**: TypeScript ORM used for database access (`src/db/schema.ts`, `src/db/drizzle.ts`).
- **OpenTelemetry**: Observability framework for tracing and metrics (`@opentelemetry/sdk-trace-base`, `@opentelemetry/winston-transport`, `src/instrumentation.node.ts`).
- **React Query**: Data fetching and caching library (`@tanstack/react-query`).
- **Zustand**: State management library for client-side state.
- **next-intl**: Internationalization library for Next.js App Router (locales: `pl`, `en`, `de`).
- **Theme Presets**: Theme configuration stored in `src/data/themePresets.ts` with tenant-specific overrides via `src/config/tenantBranding.ts` and `src/modules/theme/`.
- **Workspace Package**: Internal monorepo package under `packages/` — `@alien-platform/platform-config` (tenant config Zod schemas) and `@alien-platform/plugin-sdk` (plugin manifest types).
- **Express (legacy)**: Express server used only for raw SQL API routes; prefer Next.js route handlers for new APIs.
- **Stripe**: Payment processing library (`stripe` v22.3.0) used for billing, invoices, and booking payments (`src/server/services/billing/`).

---

## Design System Terminology (Glassmorphism)

- **LandingHeader**: Primary navigation header component with transparent styling, scroll-based state, and multi-language support.
- **MedicalHeader**: Medical-themed header component with silk layer effects for premium visual presentation.
- **GlassPanel**: Multi-layered glassmorphism component with gradient borders, radial highlights, and ambient glows. Variants managed via `class-variance-authority` (CVA) in `src/design-system/components/GlassPanel/GlassPanel.variants.ts`.
- **HeroSection**: Reusable hero component with customizable title, subtitle, logo, and CTA buttons.
- **Transparent Header Design**: Pattern using `bg-transparent backdrop-blur-none border border-transparent` for seamless page integration.
- **Glassmorphism**: Premium UI design pattern with multi-layer glass effects, gradient borders, ambient glows, and backdrop blur.
- **StaffCarousel**: Staff member carousel with premium glass card design, wave pattern animations, and hover effects.
- **Wave Pattern Animation**: Staggered entrance animation based on row/column position for visual interest.
- **Scroll-Triggered Animation**: Animation that activates when component enters viewport using Framer Motion's `useInView`.
- **Reduced Motion**: Accessibility feature using CSS `prefers-reduced-motion` and Framer Motion's `useReducedMotion`.
- **Design System**: Canonical token registry and component library under `src/design-system/` with directories: `a11y/`, `components/`, `motion/`, `primitives/`, `theme/`, `tokens/`, `utils/`. Storybook integration via `@chromatic-com/storybook`.
- **CVA (class-variance-authority)**: Variant utility library used for type-safe component variants (GlassPanel, Button). `src/design-system/primitives/Button/Button.variants.ts`.
- **Critters**: Build-time critical CSS inlining via Next.js `optimizeCss` setting. Package: `critters` v0.0.23.
- **ThinkingOverlay**: Loading overlay component replacing deprecated `LoadingOverlay` and `PremiumLoadingOverlay`.

---

## Color Palette

- **Brand Plum Deep**: Primary brand color `#775262` — canonical per `DESIGN.md`.
- **Brand Champagne**: Accent brand color `#CEA378` — canonical per `DESIGN.md`.
- **Surface Warm 1**: Base surface color `#FFFDFA` — canonical per `DESIGN.md`.
- **Dark Plum**: Base color (`#2e192b`) used throughout the luxury medical platform.
- **Glass Violet**: Purple glass border accent (`#8b5cf6` at 20% opacity) for premium panel distinction.
- **Radial Highlight**: Visual effect using radial gradients for depth and premium appearance.
- **Ambient Glow**: Background blur effect behind glassmorphism cards for soft light effect.
- **Gradient Border Frame**: GlassPanel border using purple glass-like edge with inner gradient overlay.
- **Silk Layer Effect**: MedicalHeader visual effect using silk-like gradients and subtle animations.
- **OKLCH Colors**: Modern color space used for theme palette in `src/data/themePresets.ts`.
- **Safari-safe Colors**: RGBA format `rgba(var(--token-rgb), alpha)` for cross-browser compatibility.
- **THEME_STORAGE_VERSION**: Schema version token bumped when theme preset structure changes.

---

## Performance & Caching Terms

| Term                             | Definition                                                    |
| -------------------------------- | ------------------------------------------------------------- |
| **SWR (Stale-While-Revalidate)** | Caching strategy serving stale content while fetching updates |
| **Long Task Observer**           | Performance API monitoring main thread blocking tasks         |
| **Deferred Loading**             | Lazy loading below-fold content after initial paint           |
| **Sharp**                        | High-performance Node.js image processing library             |
| **Cache Invalidation**           | Strategy for removing/refreshing cached data on changes       |
| **Immutable Asset**              | Versioned file with infinite cache lifetime                   |
| **Core Web Vitals (CWV)**        | Google's user experience metrics: LCP, CLS, INP, TTFB         |
| **LCP**                          | Largest Contentful Paint — target < 1.8s                      |
| **CLS**                          | Cumulative Layout Shift — target < 0.1                        |
| **INP**                          | Interaction to Next Paint — target < 200ms                    |
| **TTFB**                         | Time to First Byte — target < 800ms                           |
| **Web Vitals Tracker**           | Client-side CWV monitoring component (`src/features/core/components/WebVitalsTracker.tsx`) |
| **Route Performance Budgets**    | Per-route LCP/INP/CLS targets defined in `next.config.ts`     |
| **3D Quality Modes**             | Premium (55fps), Balanced (45fps), Efficient (30fps), Survival (degraded) |
| **Cache Hierarchy**              | Immutable (1yr), Public SWR (7d), Semi-Dynamic (1h), Private Short (30s+SWR) |

---

## SEO Terms

| Term                | Definition                                                   |
| ------------------- | ------------------------------------------------------------ |
| **Transliteration** | Converting Polish characters (ą,ć,ę) to ASCII for URLs       |
| **Sitemap Index**   | XML file listing all sitemaps for search engines             |
| **OpenGraph**       | Protocol for rich social media sharing previews              |
| **JSON-LD**         | JavaScript Object Notation for Linked Data (structured data) |
| **Canonical URL**   | Preferred URL for duplicate/similar content                  |
| **Schema.org**      | Collaborative vocabulary for structured data markup          |
| **SEO Command Center** | Superadmin SEO management hub (`src/components/admin/seo-command-center/*`) with 11 panels, REST API under `/api/admin/seo-command-center/*`, `page_seo_overrides` table, dynamic `robots.txt` |
| **SEO Command Center v3** | AI-powered schema generator using Gemini API (`/api/admin/seo-command-center-v3/schemas/generate`) |
| **Schema Markup Validation** | Zod-based validation of JSON-LD against medical entity types (`src/features/seo/validation/schemaMarkupVocabulary.ts`) |
| **Medical Schema Entity Types** | `procedure`, `therapy`, `physician`, `location_clinic`, `location_business`, `patient_content` — mapped to Schema.org `@type` values |
| **E-E-A-T**         | Google's quality signals: Experience, Expertise, Authoritativeness, Trustworthiness — enforced in content and schema |
| **YMYL**            | Your Money Your Life — Google content category for medical/financial pages requiring highest trust standards |
| **MedicalWebPage Schema** | Schema.org type for patient-facing content; requires `lastReviewed` and `reviewedBy` (Physician or Person) fields |
| **SEO Sentinel**    | Content quality scoring system with profiles (`procedures`, `staff`, `news`, `local-seo`, `patient-content`). Config: `src/config/seoSentinelProfiles.ts` |
| **Local SEO**       | Location-based SEO with `LocationData` interface, `Place` schema, and location pages for geographic targeting |

---

## Multi-Layer Glassmorphism Structure

- **Layer 0 (Ambient Glow)**: Background blur effect behind card (`blur-2xl`)
- **Layer 1 (Glow Effect)**: Purple/gold gradient glow behind the main panel
- **Layer 2 (Gradient Border)**: Frame using linear-gradient with gold/beige tones
- **Layer 3 (Main Glass Panel)**: Primary glass surface with backdrop blur
- **Layer 4 (Inner Glass)**: Inner gradient with `bg-gradient-to-br from-white/45 via-white/30 to-white/40`
- **Layer 5 (Radial Highlights)**: Subtle highlights at `ellipse at 30% 0%` and `ellipse at 70% 100%`

---

## Multi-Tenancy & SaaS

- **Tenant**: An isolated platform customer (clinic) with its own branding, config, subscription, and data. DB tables: `tenants`, `tenant_domains`, `tenant_subscriptions`, `tenant_configs`, `tenant_usage`, `tenant_audit_log`.
- **Tenant Slug**: URL-friendly identifier for a tenant (e.g., `alien`, `default`). Used in subdomain routing and header-based resolution.
- **Tenant Resolver**: Multi-signal tenant identity resolution (`src/server/context/tenantResolver.ts`). Priority: `x-tenant-slug` header → `x-tenant-id` header → JWT `tid` claim → host subdomain → `TENANT_SLUG` env → platform default.
- **Tenant Context**: Per-request tenant configuration loaded via `AsyncLocalStorage` (`src/server/context/tenantContext.ts`). Loading hierarchy: DB override → `tenant.config.json` file → env vars → platform defaults.
- **Tenant Config**: Validated configuration object (`TenantConfig`) defined by Zod schema in `src/config/tenant.schema.ts`. Includes branding, contact, social, theme, business, subscription, and i18n sections.
- **Tenant Branding**: Branding derived from tenant config (`src/config/tenantBranding.ts`) — clinic name, logo, favicon, colors, fonts, social links, emergency contact.
- **Tenant Theme Override**: Per-tenant theme customization stored in DB (`tenant_theme_overrides` table). Managed via `src/server/services/theme-override-service.ts` with draft/publish workflow.
- **Platform Defaults**: Canonical default config in `src/config/defaults.ts` — `DEFAULT_TENANT_SLUG`, `DEFAULT_TENANT_PLAN`, `PLATFORM_MESH_CONFIG`, WAF allowed countries, budget fields.
- **Feature Flags**: Tenant plan-based feature gating via `src/config/features.ts` (`isFeatureEnabled()`, `getEnabledFeatures()`).
- **Plugin Registry**: Per-tenant plugin management — `plugin_registry`, `plugin_versions`, `tenant_plugins` DB tables. SDK: `@alien-platform/plugin-sdk`.
- **Tenant Audit Log**: Per-tenant compliance audit trail (`tenant_audit_log` table).

---

## 31-System Mesh

- **31-System Mesh**: Always-on orchestration framework with 43 subsystems across 8 clusters. Engages automatically on every prompt via semantic intent routing. (Name retained for legacy compatibility; the live mesh has grown from 31 → 37 → 41 → 43 systems.)
- **Cluster**: Top-level mesh grouping — Cognitive (1,2,3,6,7,24,26,27,29,30,31), Infrastructure (4,5,8,10,18,19,22,23,25), Growth (9,12,13,14,15,20), Polish (11,16,17), Orchestrator (21,28), Hermes Enhancement (32-37), Crawler Capability Wave (38-41), Design DNA (43-44).
- **Subsystem**: Individual system within the mesh (e.g., System 1 = Secure Tool Action Wrapping, System 9 = SEO Intelligence). Each has health check, rules, and validators.
- **Skill**: Capability definition in `skills/skills.json` with 256D embedding vector, keywords, risk level, and dependencies. 625 total skills.
- **Skill Registry**: `SkillRegistry` class (`runtime/orchestration/skill_registry.py`) — semantic skill selection via cosine similarity + keyword + description scoring.
- **Sub-Agent**: Specialized agent registered in `SubAgentRegistry` (`ALIEN.py`). 149 unique sub-agents, max 12 concurrent per agent (override via `ALIEN_MAX_AGENT_CONCURRENCY`).
- **Wave Dispatch**: Orchestrator (`ALIEN.py`) processes admitted tasks in waves of `ALIEN_WAVE_SIZE` (default = `ALIEN_MAX_GLOBAL_WORKERS` = 12) rather than all at once, bounding peak concurrency. Set `ALIEN_WAVE_SIZE=0` for legacy all-at-once behaviour.
- **Mesh Probe**: Deterministic health check exercising all 31 subsystems. Run via `python3 ALIEN.py /path --task "prompt"`. No LLM API call, no network.
- **Semantic Routing**: Always-on intent detection → skill selection → sub-agent assignment. Zero-config, no keyword-only routing.
- **Pre-computation Protocol**: Progressive 2-wave context loading strategy. Wave 1: ECC essence + KG extract + NEXT_STEPS. Wave 2: architecture/file-map/roadmap (on demand).
- **Context Reduction**: Token optimization system replacing legacy 6-file monolith reading with progressive shard-based loading from `alien-context/shards/`.
- **7-Phase Pipeline**: Analyze → Prune → Upgrade → Optimize → Validate → Polish → Growth.
- **`.AMCrules`**: 424-line governance contract — canonical authority source for stack constraints, architecture rules, DB rules, API rules, security rules, and dev workflow.
- **IDE Adapter**: Synced rule files for Cursor (`.cursor/rules/`), Windsurf (`.windsurfrules`), Devin (`.devin/rules/`), Kilocode (`.kilocode/rules/`), Copilot (`.github/copilot-instructions.md`), OpenCode (`.opencode/`), Continue (`.continue/rules/`). 33+ targets synced via `npm run ai-config:sync`.
- **Graphify**: Knowledge graph generation tool. Output in `graphify-out/`. Run `/graphify . --update` after code changes to keep knowledge graph current.

---

## Security & Compliance

- **WAF**: Web Application Firewall at `src/server/security/waf.ts`. Default allowed countries: PL, DE, GB, US.
- **Argon2**: Password hashing algorithm (`@node-rs/argon2`) used in `src/server/security/passwordHasher.ts` alongside bcrypt.
- **TOTP**: Time-based One-Time Password for 2FA (`src/server/security/totp.ts`).
- **WebAuthn**: Passwordless authentication via `@simplewebauthn/browser` and `@simplewebauthn/server`.
- **RBAC**: Role-Based Access Control — admin roles enforced via `requireAdminRole()` in API route handlers.
- **PII Redaction**: Sensitive field scrubbing in logs via `lib/logger.ts`. Fields: patient_name, date_of_birth, PESEL, diagnosis, prescription, insurance_id, email (unencrypted), phone, address.
- **Compliance Classes**: Data retention policies — standard (90d), gdpr (30d), hipaa (2190d), pl_medical_records (7300d).
- **Rate Limiting**: Request throttling via `@upstash/ratelimit` + `@upstash/redis` (`src/middleware/rateLimiting.ts`).
- **HTML Sanitization**: XSS prevention via `dompurify` (`src/lib/security/html.ts`).
- **Bot Detection**: Automated traffic filtering via `botid` package.
- **hCaptcha**: Human verification for forms (`@hcaptcha/react-hcaptcha`).
- **ESLint Custom Rules**: Security-focused linting rules in `eslint-rules/` — `no-cross-tenant-query.mjs`, `no-direct-db-in-routes.mjs`, `no-alien-literals.mjs`, `no-deprecated-theme-api.mjs` + 7 more.

---

## Medical Compliance

- **YMYL (Your Money Your Life)**: Google content category for medical pages requiring highest trust standards. Enforced via `MedicalWebPage` schema with mandatory `lastReviewed` and `reviewedBy` fields.
- **E-E-A-T**: Experience, Expertise, Authoritativeness, Trustworthiness — Google quality signals embedded in schema markup and content structure.
- **Medical-Safe Copy**: Content rules — no guaranteed outcomes, no diagnostic language, variability acknowledgment, consultation direction, surgeon authority signals.
- **Brand Voice**: Calm, refined, professional. Preferred CTAs: "Arrange a private consultation", "Speak with our clinical team". Prohibited: "Book now", "Act fast", "Guaranteed transformation".
- **Schema Vocabulary**: Typed Schema.org validators for medical entities (`src/features/seo/validation/schemaMarkupVocabulary.ts`) — MedicalProcedure, MedicalTherapy, Physician, MedicalClinic, MedicalBusiness, MedicalWebPage.
- **Unified Price List**: Canonical pricing component (`src/components/UnifiedPriceList.tsx`, `src/components/pricing/*`) with URL-synced filters, doctor ordering, NBP exchange rates, SSE live updates.
- **Treatment Procedure Modal**: Procedure detail viewer (`src/features/procedures/components/TreatmentProcedureModal.tsx`) with schema markup, FAQ integration, and media upload.
