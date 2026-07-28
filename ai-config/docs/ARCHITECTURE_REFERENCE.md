# ALIEN Platform - Comprehensive Architecture Reference

**Version**: 2026.07.04  
**Framework**: Next.js 16.2.1 + React 19.2.4  
**Architecture**: App Router with Server Components, SaaS Multi-Tenant  
**Last Updated**: 2026-07-04

---

## Table of Contents

1. [Technology Stack Overview](#technology-stack-overview)
2. [App Router Architecture](#app-router-architecture)
3. [Server vs Client Component Boundaries](#server-vs-client-component-boundaries)
4. [Dynamic Import Strategies & SSR](#dynamic-import-strategies--ssr)
5. [Internationalization (i18n)](#internationalization-i18n)
6. [File Organization Standards](#file-organization-standards)
7. [SaaS Multi-Tenancy Architecture](#saas-multi-tenancy-architecture)
8. [Admin Dashboard Architecture](#admin-dashboard-architecture)
9. [Database & ORM Configuration](#database--orm-configuration)
10. [API Routing Conventions](#api-routing-conventions)
11. [Component Hierarchy](#component-hierarchy)
12. [Build & Development Tooling](#build--development-tooling)
13. [Environment Configuration](#environment-configuration)
14. [Security & Middleware](#security--middleware)
15. [Performance Optimizations](#performance-optimizations)
16. [Observability & Monitoring](#observability--monitoring)
17. [Platform Packages & Runtime](#platform-packages--runtime)

---

## Technology Stack Overview

### Core Runtime

| Package      | Version  | Purpose                                      |
| ------------ | -------- | -------------------------------------------- |
| `next`       | 16.2.1   | React framework with App Router (webpack)    |
| `react`      | 19.2.4   | UI library                                   |
| `react-dom`  | 19.2.4   | DOM renderer                                 |
| `typescript` | 5.9.3    | Type system (strict mode)                    |
| `tailwindcss`| 3.4.19   | Utility-first CSS                            |

### State Management & Data Fetching

| Package                   | Version | Purpose                          |
| ------------------------- | ------- | -------------------------------- |
| `@tanstack/react-query`   | 5.90.20 | Server state synchronization     |
| `@tanstack/react-virtual` | 3.13.22 | Virtualized list rendering        |
| `zustand`                 | 5.0.11  | Client state management          |
| `react-hook-form`         | 7.71.2  | Form state management            |
| `@hookform/resolvers`     | 5.2.2   | Zod resolver for react-hook-form |

### Internationalization

| Package         | Version | Purpose                       |
| --------------- | ------- | ----------------------------- |
| `next-intl`     | 4.8.3   | Locale routing & translations |
| `i18next`       | 25.8.0  | Core i18n library             |
| `react-i18next` | 16.5.4  | React i18n integration        |

### 3D & Effects

| Package              | Version | Purpose                       |
| -------------------- | ------- | ----------------------------- |
| `three`              | 0.183.2 | 3D library                    |
| `@react-three/fiber` | 9.5.0   | React Three.js renderer       |
| `@react-three/drei`  | 10.7.7  | Three.js helpers              |
| `framer-motion`      | 12.29.2 | Animations & transitions      |
| `gsap`               | 3.14.2  | Advanced animation engine     |
| `lucide-react`       | 1.7.0   | Icon library (tree-shaken)    |

### Database & Backend

| Package                    | Version | Purpose                          |
| -------------------------- | ------- | -------------------------------- |
| `drizzle-orm`              | 0.45.1  | Type-safe SQL query builder      |
| `drizzle-kit`              | 0.31.9  | Database migrations              |
| `pg`                       | 8.18.0  | PostgreSQL client                |
| `@neondatabase/serverless` | 1.0.2   | Neon serverless driver           |
| `express`                  | 5.2.1   | Express server for raw SQL APIs  |
| `zod`                      | 4.3.6   | Schema validation (env, API, DB) |

### Authentication & Security

| Package                | Version | Purpose                              |
| ---------------------- | ------- | ------------------------------------ |
| `jsonwebtoken`         | 9.0.2   | JWT handling                         |
| `@node-rs/argon2`      | 2.0.2   | Argon2 password hashing (primary)    |
| `bcryptjs`             | 3.0.3   | Password hashing (legacy compat)     |
| `@simplewebauthn/server` | 13.2.3 | WebAuthn / passkey authentication    |
| `@simplewebauthn/browser` | 13.2.2 | WebAuthn client-side                 |
| `dompurify`            | 3.3.2   | XSS prevention                       |
| `@upstash/ratelimit`   | 2.0.8   | Sliding-window rate limiting         |
| `@upstash/redis`       | 1.37.0  | Redis client for rate limiting       |

### Payments & Media

| Package              | Version  | Purpose                          |
| -------------------- | -------- | -------------------------------- |
| `stripe`             | 22.3.0   | Payment processing               |
| `@aws-sdk/client-s3` | 3.992.0  | Cloudflare R2 / S3 media storage |
| `@aws-sdk/lib-storage` | 3.992.0 | Multipart upload to R2/S3       |
| `sharp`              | 0.34.5   | Server-side image processing     |
| `pdf-lib`            | 1.17.1   | PDF generation (travel dossiers) |
| `qrcode`             | 1.5.4    | QR code generation (2FA)         |

### Testing & Quality

| Package                  | Version | Purpose                          |
| ------------------------ | ------- | -------------------------------- |
| `vitest`                 | 4.0.18  | Unit testing                     |
| `@playwright/test`       | 1.58.2  | E2E testing                      |
| `@testing-library/react` | 16.3.2  | React testing utilities          |
| `@axe-core/playwright`   | 4.12.1  | Accessibility E2E testing        |
| `lighthouse`             | 12.8.2  | Performance auditing             |
| `puppeteer`              | 24.42.0 | Headless browser automation      |
| `storybook`              | 10.2.3  | Component documentation          |

### Observability & Infrastructure

| Package                      | Version | Purpose                          |
| ---------------------------- | ------- | -------------------------------- |
| `@sentry/nextjs`             | 10.46.0 | Error tracking & performance     |
| `@opentelemetry/sdk-trace-base` | 2.7.0 | Distributed tracing           |
| `@cloudflare/analytics`          | 2.0.1   | Cloudflare Web Analytics             |
| `@cloudflare/speed-insights`     | 2.0.0   | Cloudflare Speed Insights            |
| `web-vitals`                 | 5.2.0   | Core Web Vitals measurement      |
| `nodemailer`                 | 8.0.1   | Email sending (SMTP)             |
| `ws`                         | 8.19.0  | WebSocket server (SSE live updates) |
| `recharts`                   | 3.8.1   | Analytics dashboard charts       |

### Development Tools

| Package                 | Version | Purpose                         |
| ----------------------- | ------- | ------------------------------- |
| `eslint`                | 9.39.2  | Linting (11 custom rules)       |
| `prettier`              | 3.4.2   | Code formatting                 |
| `@next/bundle-analyzer` | 16.1.6  | Bundle analysis                 |
| `husky`                 | 9.1.7   | Git hooks                       |
| `lint-staged`           | 16.2.7  | Staged file linting             |
| `tsx`                   | 4.21.0  | TypeScript script execution     |
| `drizzle-kit`           | 0.31.9  | Database migrations             |

---

## App Router Architecture

### Route Structure

```
src/app/
├── layout.tsx                    # Root layout (Server Component)
├── page.tsx                      # Root page (redirects to /pl)
├── global-error.tsx              # Global error boundary
├── i18n/
│   ├── routing.ts               # Locale routing configuration
│   └── request.ts               # Message loading
├── providers/
│   └── index.tsx                # Client providers wrapper
├── components/                  # App-level components
│   ├── CookieConsentWrapper.tsx # Analytics consent
│   ├── CloudflareInsights.tsx       # Cloudflare analytics
│   └── CloudflareSegmentedPerf.tsx  # Segmented performance
├── (country-markets)/           # International SEO satellite pages
│   ├── _shared/                 # Shared layout/components
│   ├── breast-augmentation/     # Procedure-specific landing
│   ├── facelift/
│   ├── liposuction/
│   ├── rhinoplasty/
│   ├── tummy-tuck/
│   ├── germany/                 # Country hub pages
│   ├── uk/
│   ├── usa/
│   ├── international/
│   ├── poland/
│   ├── germany-vs-poland-plastic-surgery-cost/  # Comparison pages
│   ├── uk-vs-poland-breast-augmentation/
│   ├── usa-vs-europe-facelift-cost/
│   └── is-plastic-surgery-in-poland-safe/       # Trust/safety content
├── api/                         # API route handlers (367 routes)
└── [locale]/                    # Locale-specific routes
    ├── layout.tsx               # Locale layout with i18n provider
    ├── (marketing)/             # Marketing route group
    │   ├── layout.tsx           # Marketing shell layout
    │   ├── page.tsx             # Home page with dynamic imports
    │   ├── @modal/              # Parallel route slot for modals
    │   ├── zabiegi/             # Procedures (+ [slug]/[location] intersection)
    │   ├── zespol/              # Team
    │   ├── aktualnosci/         # News
    │   ├── dla-pacjentow/       # Patient info
    │   ├── cennik/              # Pricing (Unified Price List)
    │   ├── galeria/             # Gallery
    │   ├── kontakt/             # Contact
    │   ├── konsultacja/         # Consultation
    │   ├── konsultacje/         # Consultations
    │   ├── locations/           # Location-based SEO pages
    │   ├── services/            # Services
    │   ├── nasze-centrum/       # Our center
    │   ├── patients/            # Patient resources
    │   ├── plastic-surgery-germany-patients/  # International patient pages
    │   ├── plastic-surgery-uk-patients/
    │   ├── plastic-surgery-usa-patients/
    │   ├── international-plastic-surgery-poland/
    │   ├── polityka-cookies/    # Cookie policy
    │   ├── polityka-prywatnosci/ # Privacy policy
    │   └── regulamin/           # Terms
    └── (admin)/                 # Admin route group
        ├── layout.tsx           # Admin layout with SEO schema
        ├── login/page.tsx       # Admin login
        └── admin/               # Admin dashboard
            ├── dashboard/       # Main dashboard
            ├── analytics/       # Analytics
            ├── news/            # News management (create, edit, list)
            ├── observability/   # Observability dashboard
            │   ├── overview/    # Performance overview
            │   ├── assets/      # Asset monitoring
            │   ├── budgets/     # Bundle budgets
            │   ├── gpu/         # GPU monitoring
            │   ├── react/       # React performance
            │   ├── traces/      # Distributed traces
            │   └── vitals/      # Core Web Vitals
            └── no-access/      # Permission denied page
```

### Route Group Pattern

The application uses Next.js Route Groups to organize related pages:

- **`(marketing)`** - Public-facing marketing pages with transparent header and glassmorphism design
- **`(admin)`** - Protected administrative interface with different layout
- **`(country-markets)`** - Standalone international SEO satellite pages outside locale routing, serving English-language content at root-level URLs for procedure-specific and country-specific search intent

### Parallel Routes

The marketing layout supports parallel routes for modals:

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
        <div className="min-h-screen">
            <LandingHeader />
            <main>{children}</main>
            {modal} {/* Renders @modal slot */}
            <Footer />
        </div>
    );
}
```

---

## Server vs Client Component Boundaries

### Server Components (Default)

Server Components are used by default and run exclusively on the server:

```tsx
// Server Component Example - src/app/[locale]/(marketing)/page.tsx
import type { Metadata } from 'next';
import dynamic from 'next/dynamic';
import Hero from '@/components/Hero'; // Server Component

export async function generateMetadata({
    params,
}: {
    params: Promise<{ locale: string }>;
}): Promise<Metadata> {
    const { locale } = await params;
    return generatePageMetadata({
        /* ... */
    });
}

export default function HomePage() {
    return (
        <div>
            <Hero /> {/* Server Component */}
        </div>
    );
}
```

**Characteristics:**

- No `'use client'` directive
- Can access server-only APIs (database, file system)
- Can be async
- Cannot use React hooks or browser APIs
- Smaller bundle size (no client JS)

### Client Components

Client Components are explicitly marked and run in the browser:

```tsx
// Client Component Example - src/components/Partners.tsx
'use client';

import { useRef } from 'react';
import { motion, useInView } from 'framer-motion';
import { useTranslation } from 'react-i18next';

export default function Partners() {
    const { t } = useTranslation();
    const sectionRef = useRef<HTMLElement>(null);
    const isInView = useInView(sectionRef, { once: true, amount: 0.2 });

    return <section ref={sectionRef}>{/* Interactive content */}</section>;
}
```

**Characteristics:**

- Must include `'use client'` directive
- Can use React hooks and browser APIs
- Cannot access server-only resources directly
- Included in client bundle

### When to Use Each

| Use Case                               | Component Type | Reason                               |
| -------------------------------------- | -------------- | ------------------------------------ |
| Static content, SEO metadata           | Server         | Better performance, SEO              |
| Database queries                       | Server         | Secure, no API layer needed          |
| Form validation (server-side)          | Server         | Secure processing                    |
| Interactive UI (animations, clicks)    | Client         | Needs browser APIs                   |
| Browser-only APIs (localStorage, etc.) | Client         | Not available on server              |
| Custom hooks                           | Client         | Hooks only work in client components |
| Third-party React components           | Client         | Usually require client context       |

---

## Dynamic Import Strategies & SSR

### Basic Dynamic Import Pattern

```tsx
// src/app/[locale]/(marketing)/page.tsx
import dynamic from 'next/dynamic';

// Dynamic import with SSR disabled (client-only)
const Partners = dynamic(() => import('@/components/Partners'));

// Dynamic import with SSR enabled (server + client)
const AboutSection = dynamic(() => import('@/components/AboutSection'), {
    ssr: true,
});

// Dynamic import with loading placeholder
const FeaturedGallery = dynamic(() => import('@/components/FeaturedGallery'), {
    loading: () => <GallerySkeleton />,
});
```

### Deferred Loading Pattern

The `DeferredHomeSections` component demonstrates advanced deferred loading:

```tsx
// src/components/DeferredHomeSections.tsx
'use client';

import dynamic from 'next/dynamic';

const FeaturedProcedures = dynamic(() => import('@/components/FeaturedProcedures'), {
    ssr: false,
    loading: () => null,
});

const News = dynamic(() => import('@/components/News'), {
    ssr: false,
    loading: () => null,
});

const Testimonials = dynamic(() => import('@/components/Testimonials'), {
    ssr: false,
    loading: () => null,
});

export default function DeferredHomeSections() {
    const [showProcedures, setShowProcedures] = useState(false);
    const [showNews, setShowNews] = useState(false);
    const [showTestimonials, setShowTestimonials] = useState(false);

    useEffect(() => {
        // Use requestIdleCallback for non-critical content
        if ('requestIdleCallback' in window) {
            const idleId = window.requestIdleCallback(
                () => {
                    setShowProcedures(true);
                    setTimeout(() => setShowNews(true), 250);
                    setTimeout(() => setShowTestimonials(true), 500);
                },
                { timeout: 2000 }
            );

            return () => window.cancelIdleCallback(idleId);
        }
    }, []);

    return (
        <>
            {showProcedures && <FeaturedProcedures />}
            {showNews && <News />}
            {showTestimonials && <Testimonials />}
        </>
    );
}
```

### SSR Configuration Options

| Option                | Value     | Behavior                                             |
| --------------------- | --------- | ---------------------------------------------------- |
| `ssr: true` (default) | undefined | Component pre-rendered on server, hydrated on client |
| `ssr: false`          | boolean   | Component only rendered on client, no server HTML    |
| `loading`             | Component | Placeholder shown while loading                      |

### Best Practices

1. **Use `ssr: false`** for:
    - Components using browser-only APIs
    - Heavy 3D/Canvas components
    - Components with heavy client-side dependencies
    - Below-the-fold content

2. **Use default (ssr: true)** for:
    - SEO-critical content
    - Above-the-fold content
    - Components that benefit from server rendering

3. **Use loading placeholders** for:
    - Better perceived performance
    - Preventing layout shift
    - Maintaining scroll position

---

## Internationalization (i18n)

### Locale Configuration

```typescript
// src/app/i18n/routing.ts
import { defineRouting } from 'next-intl/routing';

export const routing = defineRouting({
    locales: ['pl', 'en', 'de'],
    defaultLocale: 'pl',
    localePrefix: 'always', // Always show /pl, /en, /de
    pathnames: {
        '/aktualnosci': '/news',
        '/aktualnosci/[slug]': '/news/[slug]',
        '/zabiegi': '/procedures',
        '/zabiegi/[slug]': '/procedures/[slug]',
        '/dla-pacjentow': '/patients',
        '/zespol': '/team',
    },
});
```

### Message Loading

```typescript
// src/app/i18n/request.ts
import { getRequestConfig } from 'next-intl/server';
import { routing } from './routing';

export default getRequestConfig(async ({ requestLocale }) => {
    const requested = await requestLocale;
    const locale =
        requested && routing.locales.includes(requested as 'pl' | 'en' | 'de')
            ? requested
            : routing.defaultLocale;

    return {
        locale,
        messages: (await import(`../../i18n/locales/${locale}.json`)).default,
    };
});
```

### Middleware Integration

The platform uses a modular middleware system orchestrated by `src/middleware/index.ts`. The locale module (`src/middleware/locale.ts`) wraps `next-intl/middleware` and runs alongside authentication, WAF, rate limiting, tenant resolution, CSP, and performance modules in a single pipeline.

See [Security & Middleware](#security--middleware) for the full module list.

### Usage Patterns

**Server Components:**

```tsx
import { getTranslations } from 'next-intl/server';

export default async function Page() {
    const t = await getTranslations('HomePage');
    return <h1>{t('title')}</h1>;
}
```

**Client Components:**

```tsx
'use client';

import { useTranslations } from 'next-intl';

export default function Component() {
    const t = useTranslations('HomePage');
    return <h1>{t('title')}</h1>;
}
```

---

## File Organization Standards

### Directory Structure

```
src/
├── ai/                          # AI utilities and integrations
├── app/                          # Next.js App Router
│   ├── [locale]/                # Locale-specific routes
│   │   ├── (marketing)/         # Marketing route group
│   │   │   ├── page.tsx         # Home page
│   │   │   ├── layout.tsx       # Marketing layout
│   │   │   ├── @modal/          # Parallel route slot for modals
│   │   │   └── [routes]/        # 20+ marketing routes
│   │   └── (admin)/             # Admin route group
│   │       ├── login/
│   │       └── admin/           # Dashboard, analytics, news, observability
│   ├── (country-markets)/       # International SEO satellite pages
│   ├── api/                     # API route handlers (367 routes)
│   ├── i18n/                    # i18n configuration
│   ├── providers/               # React providers
│   └── components/              # App-level components
├── config/                      # Tenant configuration (SaaS)
│   ├── tenant.schema.ts         # Zod tenant config validation
│   ├── tenantBranding.ts        # Tenant branding provider
│   ├── brandingLoader.ts        # Branding loader + cache
│   ├── features.ts              # Feature flag system
│   ├── defaults.ts              # Plan feature limits
│   ├── navigationConfig.ts     # Navigation config
│   ├── performanceBudgets.ts   # Per-route LCP/INP/CLS budgets
│   ├── securityDomains.ts      # Security domain config
│   └── seoSentinelProfiles.ts  # SEO Sentinel tuning profiles
├── constants/                   # App constants
├── contexts/                    # React contexts (5)
├── data/                        # Static data + theme presets
├── db/                          # Database
│   ├── schema.ts               # Drizzle schema (5800+ lines, 177 tables/enums)
│   ├── drizzle.ts              # Database connection
│   ├── connectionConfig.ts     # Pool configuration
│   ├── helpers.ts              # Query helpers
│   └── queryMonitor.ts         # Query performance monitoring
├── design-system/              # Design system (130 files)
│   ├── a11y/                   # Accessibility utilities
│   ├── components/             # Design system components
│   ├── motion/                 # Motion primitives
│   ├── primitives/             # Visual primitives
│   ├── theme/                  # Theme system
│   ├── tokens/                 # Design tokens
│   └── utils/                  # Design utilities
├── domains/                    # Domain modules
│   ├── seo/                    # SEO domain
│   └── content/                # Content domain
├── features/                   # Feature modules (25 modules)
│   ├── admin/                  # Admin features
│   ├── agent-platform/         # Multi-agent runtime
│   ├── auth/                   # Authentication
│   ├── background/             # Background processing
│   ├── chatbot/                # Chatbot
│   ├── content/                # Content management
│   ├── core/                   # Core features
│   ├── currency/               # Currency conversion
│   ├── footer/                 # Footer
│   ├── header/                 # Header
│   ├── layout/                 # Layout
│   ├── medical-travel/         # Medical travel wizard
│   ├── metadata/               # Metadata management
│   ├── navigation/             # Navigation
│   ├── news/                   # News
│   ├── plugins/                # Plugin system
│   ├── price-management/       # Price management
│   ├── pricing/                # Pricing features
│   ├── procedures/             # Procedures
│   ├── seo/                    # SEO features
│   ├── staff/                  # Staff
│   └── three-d/                # 3D features
├── fonts/                      # Font assets
├── hooks/                      # Custom React hooks (35+)
├── i18n/                       # Translation files
│   └── locales/                # pl.json, en.json, de.json
├── lib/                        # Core utilities
│   ├── cache/                  # Caching utilities
│   ├── cookies/                # Cookie handling
│   ├── performance/            # Performance monitoring
│   ├── security/               # Security utilities (HTML sanitization)
│   ├── analytics/              # Analytics utilities
│   └── *.ts                    # Feature utilities
├── middleware/                 # Modular middleware (12 modules)
│   ├── index.ts                # Middleware orchestrator
│   ├── authentication.ts       # JWT auth
│   ├── rateLimit.ts            # Rate limiting
│   ├── tenant.ts               # Tenant resolution
│   ├── waf.ts                  # WAF
│   ├── csp.ts                  # CSP headers
│   ├── locale.ts               # Locale routing
│   ├── performance.ts          # Performance headers
│   └── redirects.ts            # Redirect rules
├── modules/                    # Shared modules
├── motion/                     # Animation utilities
├── plugins/                    # Plugin system
├── server/                     # Server-side logic
│   ├── ai/                     # Server AI utilities
│   ├── cache/                  # Server cache
│   ├── compliance/             # GDPR/HIPAA compliance
│   ├── config/                 # Server config + env validation
│   ├── context/                # Tenant context (ALS + DB + cache)
│   ├── controllers/            # API controllers
│   ├── dto/                    # Data transfer objects
│   ├── events/                 # Event system
│   ├── integrations/           # External integrations
│   ├── observability/          # Server observability
│   ├── openapi/                # OpenAPI spec
│   ├── orchestrator/           # Server orchestrator
│   ├── repositories/           # Data access
│   ├── rollout/                # Feature rollout
│   ├── security/               # Security (15 modules)
│   ├── services/               # Business services
│   ├── utils/                  # Server utilities
│   └── validators/             # Input validators
├── services/                   # Client services (adminApi, galleryApi)
├── stores/                     # Zustand stores (3)
├── styles/                     # Global styles
├── test/                       # Test utilities
├── tests/                      # Test files
├── types/                      # TypeScript types
├── utils/                      # Shared utilities
└── workers/                    # Web Workers
```

### Naming Conventions

| Type             | Convention                  | Example                                |
| ---------------- | --------------------------- | -------------------------------------- |
| Components       | PascalCase                  | `Partners.tsx`, `HeroSection.tsx`      |
| Hooks            | camelCase with `use` prefix | `useFocusTrap.ts`, `useDebounce.ts`    |
| Utilities        | camelCase                   | `generateMetadata.ts`, `formatDate.ts` |
| Constants        | UPPER_SNAKE_CASE            | `CACHE_TTL`, `MAX_UPLOAD_SIZE`         |
| Types/Interfaces | PascalCase                  | `BookingStatus`, `ProcedureData`       |
| API Routes       | lowercase                   | `route.ts` in folder like `bookings/`  |
| CSS Modules      | kebab-case                  | `globals.css`, `glassmorphism.css`     |

### File Organization Rules

1. **Co-location**: Keep related files close

    ```
    components/
    └── booking/
        ├── ServiceStep.tsx
        ├── DateTimeStep.tsx
        ├── PaymentStep.tsx
        └── types.ts
    ```

2. **Index exports**: Use barrel exports for clean imports

    ```typescript
    // components/shared/index.ts
    export { GlassPanel } from './GlassPanel';
    export { Modal } from './Modal';
    export { Divider } from './Divider';
    ```

3. **Route grouping**: Use parentheses for organization
    ```
    app/[locale]/(marketing)/   # Public pages
    app/[locale]/(admin)/       # Admin pages
    app/(country-markets)/      # International SEO satellite pages
    ```

4. **Feature modules**: Self-contained feature directories
    ```
    features/
    └── procedures/
        ├── components/         # Feature-specific components
        ├── services/           # Feature-specific services
        ├── validation/         # Feature-specific validation
        └── types.ts            # Feature-specific types
    ```

5. **Design system**: Token-driven, layered architecture
    ```
    design-system/
    ├── tokens/                 # Design tokens (brand, layout, typography, animation)
    ├── primitives/             # Visual primitives (GlassPanel, Divider, etc.)
    ├── components/             # Composed components
    ├── motion/                 # Motion primitives
    ├── theme/                  # Theme system
    ├── a11y/                   # Accessibility utilities
    └── utils/                  # Design utilities
    ```

---

## SaaS Multi-Tenancy Architecture

The platform has been transformed into a SaaS multi-tenant system. Each tenant (clinic/medical practice) has isolated configuration, branding, and data.

### Tenant Configuration Layer

| Component | Location | Purpose |
|-----------|----------|---------|
| Tenant Config Schema | `src/config/tenant.schema.ts` | Zod validation for tenant config |
| Tenant Config File | `tenant.config.json` | ALIEN tenant with full NAP, branding, subscription, features |
| Feature Flags | `src/config/features.ts` | `isFeatureEnabled()`, `getEnabledFeatures()` |
| Plan Defaults | `src/config/defaults.ts` | Plan feature limits (free, pro, enterprise) |
| Tenant Branding | `src/config/tenantBranding.ts` + `TenantBrandingProvider.tsx` | Branding provider with React context |
| Branding Loader | `src/config/brandingLoader.ts` + `brandingCache.ts` + `brandingSchema.ts` | Branding loader with caching |
| Navigation Config | `src/config/navigationConfig.ts` + `navigation.ts` | Tenant-specific navigation |
| Frontend Modules | `src/config/frontend-modules.defaults.ts` + `frontend-modules.schema.ts` | Frontend module configs |
| Performance Budgets | `src/config/performanceBudgets.ts` | Per-route LCP/INP/CLS budgets |
| Security Domains | `src/config/securityDomains.ts` | Security domain configuration |

### Tenant Context (Server-Side)

| Component | Location | Purpose |
|-----------|----------|---------|
| Tenant Context | `src/server/context/tenantContext.ts` | ALS + DB + file + cache context |
| Tenant Resolver | `src/server/context/tenantResolver.ts` | Domain-based tenant resolution |
| Current Tenant | `src/server/context/getCurrentTenant.ts` | Get current tenant from request |
| DI Container | `src/server/context/tenantDiContainer.ts` | Tenant-scoped dependency injection |
| Tenant Scope | `src/server/context/tenantScope.ts` | Tenant data scoping |
| Request Wrapper | `src/server/context/withTenantRequest.ts` | Wrap requests with tenant context |

### Tenant Assets

```
tenant-assets/
├── alien/                        # ALIEN tenant assets
│   ├── branding.json           # Branding config (logo, colors, fonts)
│   ├── theme-presets.json      # Theme presets
│   ├── tokens/                 # Design tokens
│   │   ├── animation.json
│   │   ├── brand.json
│   │   ├── layout.json
│   │   └── typography.json
│   └── public/                 # Public assets
└── README.md
```

### Platform Packages

| Package | Location | Purpose |
|---------|----------|---------|
| `@alien-platform/platform-config` | `packages/platform-config/` | Canonical `TenantConfig` Zod schema, app-layer re-export |
| `@alien-platform/plugin-sdk` | `packages/plugin-sdk/` | Plugin SDK for tenant extensions |

### Multi-Tenancy Database Migrations

| Migration | Purpose |
|-----------|---------|
| `drizzle/0065_multitenant_foundation.sql` | tenants, tenant_domains, tenant_subscriptions, tenant_usage, tenant_configs, plugin_registry, plugin_versions, tenant_plugins, tenant_audit_log |
| `drizzle/0066_add_tenant_id_columns.sql` | tenant_id columns on all business tables |
| `drizzle/0067_backfill_tenant_id.sql` | Backfill tenant_id for existing data |
| `drizzle/0068_tenant_id_indexes_and_constraints.sql` | tenant_id indexes + constraints |
| `drizzle/0069_tenant_composite_unique_indexes.sql` | Tenant composite unique indexes |
| `drizzle/0070_phase_8b_medical_content_business_data.sql` | Medical content + business data migration |
| `drizzle/0071_gbp_business_updates.sql` | GBP business updates |
| `drizzle/0072_frontend_module_configs.sql` | Frontend module configs |
| `db/migrations/20260704_01_tenant_theme_overrides.sql` | Tenant theme overrides table |

---

## Admin Dashboard Architecture

### Route Structure

```
src/app/[locale]/(admin)/
├── layout.tsx                  # Admin layout with SEO schema
├── login/
│   └── page.tsx               # Admin login page
└── admin/
    ├── dashboard/             # Main dashboard
    ├── analytics/             # Analytics dashboard
    ├── news/                  # News management
    │   ├── create/            # Create news article
    │   └── [id]/              # Edit news article
    ├── observability/         # Observability dashboard
    │   ├── overview/          # Performance overview
    │   ├── assets/            # Asset monitoring
    │   ├── budgets/           # Bundle budgets
    │   ├── gpu/               # GPU monitoring
    │   ├── react/             # React performance
    │   ├── traces/            # Distributed traces
    │   └── vitals/            # Core Web Vitals
    └── no-access/             # Permission denied page
```

### Admin Layout

```tsx
// src/app/[locale]/(admin)/layout.tsx
import { buildAdminSeoSchema } from '@/lib/adminSeoSchema';

export default async function AdminLayout({
    children,
    params,
}: {
    children: React.ReactNode;
    params: Promise<{ locale: string }>;
}) {
    const { locale } = await params;
    const schema = buildAdminSeoSchema({
        locale,
        pagePath: '/admin',
        pageName: 'ALIEN Admin Workspace',
        includeSeoSettings: true,
    });

    return (
        <div className="min-h-screen bg-gray-100">
            <script
                type="application/ld+json"
                dangerouslySetInnerHTML={{ __html: JSON.stringify(schema) }}
            />
            {children}
        </div>
    );
}
```

### Authentication Flow

1. **Middleware protection** (`src/middleware/authentication.ts`):
    - JWT validation for admin routes
    - Redirect to login if unauthorized
    - Path pattern: `/admin(/*)?`
    - RBAC via `src/server/security/rbac.ts` + `rbac.middleware.ts`

2. **Login process**:
    - Credentials submitted to `/api/auth/login`
    - Argon2 password hashing (`@node-rs/argon2`)
    - JWT token returned on success
    - Token stored in HTTP-only cookie
    - Optional WebAuthn/passkey registration (`@simplewebauthn`)
    - Optional TOTP 2FA (`src/server/security/totp.ts`)

3. **Session validation**:
    - Middleware validates JWT on each request
    - Token includes user role and permissions
    - Admin role required for dashboard access
    - Superadmin role for SEO Command Center and audit logging

### Key Admin Components

| Component              | File                                              | Purpose              |
| ---------------------- | ------------------------------------------------- | -------------------- |
| AdminDashboard         | `src/components/admin/AdminDashboard.tsx`         | Main dashboard shell |
| Dashboard              | `src/components/admin/Dashboard.tsx`              | Dashboard content    |
| BookingManager         | `src/components/admin/BookingManager.tsx`         | Booking management   |
| StaffManager           | `src/components/admin/StaffManager.tsx`           | Staff CRUD           |
| ProceduresManager      | `src/components/admin/ProceduresManager.tsx`      | Procedure CRUD       |
| ProcedureEditor        | `src/components/admin/ProcedureEditor.tsx`        | Procedure editing    |
| NewsManager            | `src/components/admin/NewsManager.tsx`            | News management      |
| GallerySectionsManager | `src/components/admin/GallerySectionsManager.tsx` | Gallery management   |
| PatientContentManager  | `src/components/admin/PatientContentManager.tsx`  | Patient content      |
| ChatbotManager         | `src/components/admin/ChatbotManager.tsx`         | Chatbot config       |
| ProcedureSeoFields     | `src/components/admin/ProcedureSeoFields.tsx`     | SEO configuration    |
| StaffSeoFields         | `src/components/admin/StaffSeoFields.tsx`         | Staff SEO            |
| TranslationTabs        | `src/components/admin/TranslationTabs.tsx`        | i18n management      |

---

## Database & ORM Configuration

### Drizzle Schema Structure

The schema file (`src/db/schema.ts`) is 5,800+ lines with 177 table and enum definitions. It uses Drizzle ORM with PostgreSQL via Neon serverless driver.

```typescript
// src/db/schema.ts — Key patterns
import {
    pgTable, serial, text, integer, timestamp, decimal, json,
    index, uniqueIndex, varchar, pgEnum, boolean, uuid,
} from 'drizzle-orm/pg-core';
import { relations } from 'drizzle-orm';

// Enums (20+)
export const bookingStatusEnum = pgEnum('booking_status', [
    'pending', 'confirmed', 'completed', 'cancelled', 'no-show',
]);
export const paymentStatusEnum = pgEnum('payment_status', ['unpaid', 'paid', 'refunded', 'failed']);
export const locationTypeEnum = pgEnum('location_type', [
    'city', 'region', 'country', 'metro_area', 'district',
]);

// Business tables with tenant_id (multi-tenancy)
export const staff = pgTable('staff', {
    id: serial('id').primaryKey(),
    tenantId: integer('tenant_id').references(() => tenants.id),
    name: text('name').notNull(),
    slug: text('slug'),
    seoTitle: text('seo_title'),
    seoDescription: text('seo_description'),
    // ... more fields
}, (table) => ({
    slugIdx: uniqueIndex('staff_slug_idx').on(table.slug),
    activeIdx: index('staff_active_idx').on(table.isActive),
    tenantIdx: index('staff_tenant_idx').on(table.tenantId),
}));

// Multi-tenancy tables (drizzle/0065)
export const tenants = pgTable('tenants', { /* ... */ });
export const tenantDomains = pgTable('tenant_domains', { /* ... */ });
export const tenantSubscriptions = pgTable('tenant_subscriptions', { /* ... */ });
export const tenantUsage = pgTable('tenant_usage', { /* ... */ });
export const tenantConfigs = pgTable('tenant_configs', { /* ... */ });
export const tenantAuditLog = pgTable('tenant_audit_log', { /* ... */ });
export const pluginRegistry = pgTable('plugin_registry', { /* ... */ });
export const tenantPlugins = pgTable('tenant_plugins', { /* ... */ });

// Pricing tables
export const priceCatalogEntries = pgTable('price_catalog_entries', { /* ... */ });
export const priceCatalogDoctorOverrides = pgTable('price_catalog_doctor_overrides', { /* ... */ });
export const doctorProcedurePrices = pgTable('doctor_procedure_prices', { /* ... */ });

// SEO tables
export const pageSeoOverrides = pgTable('page_seo_overrides', { /* ... */ });
export const locations = pgTable('locations', { /* ... */ });
export const contentLocations = pgTable('content_locations', { /* ... */ });
export const locationFaqs = pgTable('location_faqs', { /* ... */ });
export const indexationStatus = pgTable('indexation_status', { /* ... */ });
```

### Database Connection

```typescript
// src/db/drizzle.ts
import { drizzle } from 'drizzle-orm/node-postgres';
import { Pool } from 'pg';
import * as schema from './schema';

const pool = new Pool({
    connectionString: process.env.DATABASE_URL,
    ssl: process.env.NODE_ENV === 'production' ? { rejectUnauthorized: false } : false,
});

export const db = drizzle(pool, { schema });
```

Additional database files:
- `src/db/connectionConfig.ts` — Pool configuration with connection pooling
- `src/db/queryMonitor.ts` — Query performance monitoring
- `src/db/helpers.ts` — Query helper utilities
- `src/db/query.ts` — Query builder utilities
- `src/db/schemaValidation.ts` — Schema validation utilities

### Drizzle Configuration

```typescript
// drizzle.config.ts
import { defineConfig } from 'drizzle-kit';

export default defineConfig({
    schema: './src/db/schema.ts',
    out: './drizzle',
    dialect: 'postgresql',
    dbCredentials: {
        url: process.env.DATABASE_URL!,
    },
});
```

### Key Tables

| Table                       | Purpose                        | Key Fields                                     |
| --------------------------- | ------------------------------ | ---------------------------------------------- |
| `tenants`                   | SaaS tenant entities           | id, name, slug, plan, status                   |
| `tenant_domains`            | Tenant domain mapping          | id, tenantId, domain, isPrimary                |
| `tenant_subscriptions`      | Tenant subscription plans      | id, tenantId, plan, status, billingCycle       |
| `tenant_usage`              | Tenant usage tracking          | id, tenantId, metric, value, period            |
| `tenant_configs`            | Tenant configuration           | id, tenantId, key, value                       |
| `tenant_audit_log`          | Tenant audit trail             | id, tenantId, action, actor, timestamp         |
| `plugin_registry`           | Available plugins              | id, name, version, description                 |
| `tenant_plugins`            | Tenant-installed plugins       | id, tenantId, pluginId, config                 |
| `staff`                     | Medical staff                  | id, tenantId, name, slug, bio, seo fields      |
| `procedures`                | Medical procedures             | id, tenantId, name, slug, description, seo     |
| `services`                  | Bookable services              | id, tenantId, name, duration, price            |
| `bookings`                  | Patient bookings               | id, tenantId, reference, date, status          |
| `patients`                  | Patient records                | id, tenantId, name, contact info               |
| `news`                      | News articles                  | id, tenantId, title, slug, content, published  |
| `locations`                 | Geographic locations           | id, name, slug, type, seo data                 |
| `content_locations`         | Content-location mapping       | id, entityId, locationId                       |
| `price_catalog_entries`     | Price catalog default prices   | id, procedureId, price, isPriceListOnly        |
| `price_catalog_doctor_overrides` | Doctor-specific pricing   | id, entryId, doctorId, price                   |
| `doctor_procedure_prices`   | Legacy mirrored pricing        | id, procedureId, doctorId, price               |
| `page_seo_overrides`        | Per-page SEO overrides         | id, pagePath, title, description, ogImage      |
| `location_faqs`             | Location-specific FAQs         | id, locationId, question, answer               |
| `indexation_status`         | Google index monitoring        | id, url, status, lastChecked                   |
| `cookie_consent_log`        | Cookie consent records         | id, consentId, preferences, timestamp          |

### Migration Governance

- **72+ migrations** in `drizzle/` (0000–0072)
- **Rollback SQL** stored in `db/migrations/rollbacks/`
- `npm run db:lint` blocks runtime DDL in application code
- `npm run db:migrate:dry-run` applies migrations against ephemeral DB
- `npm run db:rollback:rehearse` executes rollback, verifies, reapplies
- **Freeze policy**: No ad-hoc DDL in route handlers, repositories, or services

---

## API Routing Conventions

### Route Handler Structure

```typescript
// src/app/api/procedures/route.ts
import { NextRequest, NextResponse } from 'next/server';
import { db } from '@/db/drizzle';
import { procedures } from '@/db/schema';
import { withErrorHandling } from '@/lib/withErrorHandling';

export const GET = withErrorHandling(async (request: NextRequest) => {
    const data = await db.query.procedures.findMany({
        where: eq(procedures.isActive, 1),
    });

    return NextResponse.json({ success: true, data });
});

export const POST = withErrorHandling(async (request: NextRequest) => {
    const body = await request.json();
    // Validation and creation logic
    return NextResponse.json({ success: true, data: newProcedure });
});
```

### Error Handling Pattern

```typescript
// lib/withErrorHandling.ts
import { NextResponse } from 'next/server';
import { log } from './logger';

export function withErrorHandler(handler: Function) {
    return async (request: Request, ...args: any[]) => {
        const requestId = request.headers.get('x-request-id') || crypto.randomUUID();

        try {
            return await handler(request, ...args);
        } catch (error) {
            log.error('API Error', { requestId, error });

            return NextResponse.json(
                { success: false, error: 'Internal server error' },
                { status: 500 }
            );
        }
    };
}
```

### Response Format

All API responses follow a consistent envelope:

```typescript
// Success response
{
    success: true,
    data: T
}

// Error response
{
    success: false,
    error: string,
    code?: string
}

// Paginated response
{
    success: true,
    data: T[],
    pagination: {
        page: number,
        limit: number,
        total: number,
        totalPages: number
    }
}
```

### API Directory Structure

The platform has **367 API route handlers** across 70+ directories:

```
src/app/api/
├── route.ts                        # Root health probe
├── auth/                           # Authentication (login, register, me, password)
├── bookings/                       # Booking CRUD + status, slots, consultation, bulk-delete
├── procedures/                     # Procedure CRUD + categories, featured
├── staff/                          # Staff CRUD + calendar, availability, blocked times, certifications, reorder
├── patients/                       # Patient management
├── news/                           # News CRUD + slug
├── locations/                      # Location CRUD + seed, staff, content
├── content-locations/              # Content-location mappings + bulk, generate-all, revisions
├── price-management/               # Price CRUD + export, duplicate, audit, bulk-update, delete
├── price-catalog/                  # Price catalog + detail
├── prices/                         # Prices + multi-currency, revisions stream
├── images/                         # Image upload (single + multiple) + categories, bulk-delete
├── gallery-sections/               # Gallery CRUD + photos, reorder
├── translations/                   # Translation management + batch, auto-translate, config
├── url-translations/               # URL translation management
├── founder-photos/                 # Founder photos + reorder
├── section-backgrounds/            # Section background management
├── exchange-rates/                 # Exchange rate settings
├── fx/                             # FX daily snapshot
├── cron/                           # Cron jobs (exchange-rates, publish-scheduled-content)
├── ai/                             # AI endpoints (generate-location-content, analytics-report)
├── ai-governance/                  # AI governance
├── dashboard/                      # Dashboard (seo-qa, analytics)
├── seo/                            # SEO management
├── seo-combinations/               # SEO combination pages
├── local-seo/                      # Local SEO
├── link-graph/                     # Internal link graph
├── schema/                         # Schema.org markup
├── sitemap/                        # Sitemap generation
├── billing/                        # Billing
├── branding/                       # Tenant branding
├── theme/                          # Tenant theme
├── tenant/                         # Tenant admin
├── frontend-modules/               # Frontend module configs
├── consent/                        # Cookie consent
├── contact/                        # Contact form
├── contact-info/                   # Contact info management
├── privacy/                        # Privacy requests (GDPR)
├── data/                           # Data export
├── unsubscribe/                    # Email unsubscribe
├── user/                           # User preferences (currency)
├── security/                       # CSP report endpoint
├── health/                         # Health checks (ready, status)
├── telemetry/                      # Telemetry ingestion
├── performance-metrics/            # Performance metrics
├── visits/                         # Analytics visit tracking
├── documents/                      # Document streaming
├── partners/                       # Partner management
├── specialties/                    | Medical specialties
├── procedure-categories/           # Procedure categories
├── patient-content/                # Patient content management
├── profiles-media/                 # Profile media management
├── doctor-procedure-landing-pages/ # Doctor-procedure landing pages
├── medieval-travel/                # Medieval travel content
├── optimize-image/                 # Image optimization
├── og/                             # Open Graph image generation
├── internal/                       # Internal endpoints (cennik-cache-stats)
├── v1/                             # API v1 versioned endpoints
├── testimonials/                   # Testimonials
├── services/                       # Services
├── availability/                   # Availability checking
├── chatbot/                        # Chatbot configuration
└── __tests__/                      # API route tests
```

---

## Component Hierarchy

### Marketing Page Component Tree

```
HomePage (Server)
├── script (JSON-LD schemas)
├── ScrollNarrativeSection (Client)
│   └── Hero (Client)
│       ├── LandingHeader (Client)
│       ├── SafePremiumBackground (Client - 3D)
│       └── Hero content
├── ScrollNarrativeSection (Client)
│   ├── FeaturedGallery (Dynamic - SSR)
│   └── AboutSection (Dynamic - SSR)
├── DeferredHomeSections (Client)
│   ├── FeaturedProcedures (Dynamic - No SSR)
│   ├── News (Dynamic - No SSR)
│   └── Testimonials (Dynamic - No SSR)
└── Partners (Dynamic - SSR)

MarketingLayout (Server)
├── SafePremiumBackground (Client)
├── LandingHeader (Client)
├── PageTransitionOrchestrator (Client)
│   └── SharedElement (Client)
│       └── children (page content)
├── modal (parallel route slot)
└── MarketingShell (Client)
    └── Footer
```

### Component Categories

| Category   | Location                         | Examples                                           |
| ---------- | -------------------------------- | -------------------------------------------------- |
| Marketing  | `src/components/`                | Hero, Partners, Testimonials, News                 |
| Admin      | `src/components/admin/`          | AdminDashboard, BookingManager                     |
| Booking    | `src/components/booking/`        | ServiceStep, DateTimeStep                          |
| 3D/Effects | `src/components/3d/`, `effects/` | PremiumBackground, GlassElevation                  |
| Shared     | `src/components/shared/`         | GlassPanel, Modal                                  |
| Motion     | `src/components/motion/`         | ScrollNarrativeSection, PageTransitionOrchestrator |

### Component Loading Priority

```
1. Critical (Immediate)
   - LandingHeader
   - Hero
   - SafePremiumBackground

2. Important (Deferred 0ms)
   - FeaturedGallery
   - AboutSection
   - Partners

3. Below-fold (Deferred 250-500ms)
   - FeaturedProcedures
   - News
   - Testimonials
```

---

## Build & Development Tooling

### NPM Scripts

The project has 130+ npm scripts. Key categories:

```bash
# Development
npm run dev                    # Next dev server
npm run dev:turbo              # Turbopack dev
npm run dev:stable             # Webpack dev (stable)
npm run recover:dev            # Kill dev, clean cache, restart

# Build
npm run build                  # Webpack build (6GB heap)
npm run build:analyze          # Bundle analyzer
npm run analyze:deep           # Deep bundle + source map analysis

# Quality gates
npm run lint                   # ESLint
npm run typecheck              # TypeScript check
npm run test                   # Vitest unit tests
npm run test:coverage          # Vitest with coverage
npm run test:watch             # Vitest watch mode
npm run integration-test       # Integration suite
npm run ci:validate            # lint + spinner guard + typecheck + build

# Database
npm run db:generate            # Drizzle generate
npm run db:migrate             # Drizzle migrate
npm run db:studio              # Drizzle Studio
npm run db:validate            # Migration validation
npm run db:lint                # Migration governance
npm run db:rollback:rehearse   # Rollback rehearsal

# Performance
npm run perf:check             # Performance check
npm run perf:report            # Performance report
npm run perf:audit             # Lighthouse audit
npm run cennik:e2e             # Price list E2E
npm run cennik:lighthouse      # Price list Lighthouse
npm run cennik:perf:gate       # Price list perf gate

# AI config sync
npm run ai-config:sync         # Sync AI config adapters
npm run ai-config:check        # Check AI config sync
npm run rules:sync             # Sync rules
npm run rules:check            # Check rules

# Assets
npm run assets:optimize        # Optimize assets
npm run assets:audit           # Audit assets

# Deployment
npm run deploy                 # Cloudflare deploy
```

### TypeScript Configuration

```json
{
    "compilerOptions": {
        "target": "ES2022",
        "lib": ["dom", "dom.iterable", "es2023"],
        "allowJs": true,
        "skipLibCheck": true,
        "strict": true,
        "noEmit": true,
        "esModuleInterop": true,
        "module": "esnext",
        "moduleResolution": "bundler",
        "resolveJsonModule": true,
        "isolatedModules": true,
        "jsx": "preserve",
        "incremental": true,
        "plugins": [{ "name": "next" }],
        "paths": {
            "@/*": ["./src/*"],
            "react-i18next": ["./src/lib/i18n-compat.ts"]
        }
    },
    "include": ["**/*.ts", "**/*.tsx", "next-env.d.ts", ".next/types/**/*.ts"],
    "exclude": ["node_modules", ".next", "server", "api", "scripts", "legacy"]
}
```

### ESLint Configuration

The project uses ESLint 9 with 11 custom rules in `eslint-rules/`:

| Custom Rule | Purpose |
|-------------|---------|
| `no-alien-literals` | Prevent hardcoded ALIEN literals |
| `no-cross-tenant-query` | Prevent cross-tenant data access |
| `no-deprecated-theme-api` | Block deprecated theme API usage |
| `no-direct-db-in-routes` | Prevent direct DB access in route handlers |
| `no-direct-env-access` | Prevent direct `process.env` access (use Zod-validated env) |
| `no-feature-cross-imports` | Prevent cross-feature imports |
| `no-raw-theme-values` | Block raw theme values |
| `no-raw-token-values` | Block raw design token values |
| `no-service-db-import` | Prevent service-to-DB direct imports |
| `no-service-http-import` | Prevent service-to-HTTP direct imports |
| `no-unvalidated-body` | Require body validation on API routes |

### CI/CD Workflows

| Workflow | Purpose |
|----------|---------|
| `ci.yml` | Main CI with AI config sync check |
| `security.yml` | Bandit + safety + dependency checks (daily 2AM UTC) |
| `lint.yml` | Black, ruff, mypy (Python) |
| `test.yml` | Unit tests |
| `integration-test.yml` | Integration suite |
| `lighthouse.yml` | Lighthouse performance |
| `performance-regression.yml` | Performance regression |
| `performance-native-parity.yml` | Native parity checks |
| `pr-checks.yml` | PR validation |
| `theme-quality.yml` | Theme quality gates |

### Pre-commit Hook

Git hooks via `husky` + `lint-staged`:
- `scripts/git-hooks/pre-commit` — runs lint + format on staged files

---

## Environment Configuration

### Environment Validation

All environment variables are validated via Zod schemas in `src/server/config/env.ts`:

```typescript
// src/server/config/env.ts
import { z } from 'zod';

const serverEnvSchema = z.object({
    NODE_ENV: z.enum(['development', 'production', 'test']).default('development'),
    DATABASE_URL: optionalString,
    JWT_SECRET: optionalString, // min 32 chars in production
    AUTH_ENCRYPTION_KEY: optionalString,
    AUTH_PASSWORD_MIN_LENGTH: positiveIntString,
    // ... 50+ validated env vars
});
```

### Required Environment Variables

```bash
# Database
DATABASE_URL=postgresql://user:pass@host:5432/db

# Authentication
JWT_SECRET=your-secret-key (min 32 chars in production)
AUTH_ENCRYPTION_KEY=...
SUPERADMIN_EMAIL=admin@artmedicalcenter.com
SUPERADMIN_PASSWORD=...
NEXT_PUBLIC_SUPERADMIN_EMAIL_HINT=...

# Media Storage (Cloudflare R2 / S3)
AWS_ACCESS_KEY_ID=...
AWS_SECRET_ACCESS_KEY=...
AWS_REGION=auto
S3_BUCKET_NAME=alien-media
R2_ACCOUNT_ID=...

# Stripe (Payments)
STRIPE_SECRET_KEY=sk_...
STRIPE_WEBHOOK_SECRET=whsec_...
NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY=pk_...

# Rate Limiting (Upstash)
UPSTASH_REDIS_REST_URL=...
UPSTASH_REDIS_REST_TOKEN=...

# Observability
SENTRY_DSN=...
NEXT_PUBLIC_SENTRY_DSN=...

# Analytics
NEXT_PUBLIC_GA_MEASUREMENT_ID=G-...
NEXT_PUBLIC_POSTHOG_KEY=...

# hCaptcha
HCAPTCHA_SECRET=...
NEXT_PUBLIC_HCAPTCHA_SITEKEY=...

# Email
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=...
SMTP_PASS=...

# GDPR
GDPR_DPO_EMAIL=admin@artmedicalcenter.com
```

### Environment Files

```
.env.local          # Local development (gitignored)
.env.production     # Production defaults
.env.test           # Test environment
```

---

## Security & Middleware

### Modular Middleware Architecture

The platform uses a modular middleware system with 12 specialized modules orchestrated by `src/middleware/index.ts`:

| Module | File | Purpose |
|--------|------|---------|
| Orchestrator | `src/middleware/orchestrator.ts` | Middleware pipeline orchestration |
| Authentication | `src/middleware/authentication.ts` | JWT validation, admin route protection |
| Rate Limiting | `src/middleware/rateLimit.ts` | Sliding-window rate limits via Upstash |
| Tenant | `src/middleware/tenant.ts` | Tenant resolution from domain |
| WAF | `src/middleware/waf.ts` | SQLi/XSS/LFI protection, anomaly scoring |
| CSP | `src/middleware/csp.ts` | Content Security Policy headers |
| Locale | `src/middleware/locale.ts` | next-intl locale routing |
| Performance | `src/middleware/performance.ts` | Performance headers |
| Redirects | `src/middleware/redirects.ts` | Redirect rules |
| Utils | `src/middleware/utils.ts` | Shared middleware utilities |
| Types | `src/middleware/types.ts` | Middleware type definitions |

### Security Components

The platform has 15 dedicated security modules in `src/server/security/`:

| Component | File | Purpose |
|-----------|------|---------|
| WAF | `waf.ts` | SQLi/XSS/LFI protection, anomaly scoring |
| Password Policy | `passwordPolicy.ts` | NIST SP 800-63B compliance, HIBP checking |
| Password Hashing | `passwordHasher.ts` | Argon2 (primary) + Bcrypt (legacy compat) |
| Audit Sanitizer | `auditSanitizer.ts` | PII redaction in audit logs |
| Authentication | `src/server/services/auth/core/` | JWT, sessions, passwords, WebAuthn |
| 2FA/TOTP | `totp.ts` | Two-factor authentication |
| RBAC | `rbac.ts` + `rbac.middleware.ts` | Role-based access control |
| Encryption | `encryption.ts` | Data encryption at rest |
| Email Validation | `emailValidation.ts` | Email format/domain validation |
| Captcha | `captcha.ts` | hCaptcha server verification |
| JWT Secret | `jwtSecret.ts` | Secure JWT secret management |
| Auth Env | `authEnv.ts` | Auth environment validation |
| Startup Config | `startupConfigValidation.ts` | Production config safety checks |
| Event Aggregator | `securityEventAggregator.ts` | Security event aggregation and reporting |
| Leak Scanner | `leakScanner.ts` | Secret/credential leak scanning |
| Rate Limiting | `src/middleware/rateLimit.ts` | Sliding-window middleware-level rate limits |
| CSP Reporting | `src/app/api/security/csp-report/` | CSP violation report endpoint |
| HTML Sanitization | `src/lib/security/html.ts` | DOMPurify-based HTML sanitization |

### PII Redaction

PII fields scrubbed from logs via `lib/logger.ts`:
`patient_name`, `date_of_birth`, `PESEL`, `diagnosis`, `prescription`, `insurance_id`, `email` (unencrypted), `phone`, `address`

### Compliance Classes

| Class | Retention |
|-------|-----------|
| standard | 90 days |
| gdpr | 30 days |
| hipaa | 2190 days |
| pl_medical_records | 7300 days |

### Security Headers (next.config.ts)

Security headers are configured in `next.config.ts`:
- `X-Content-Type-Options: nosniff`
- `X-Frame-Options: DENY`
- `Referrer-Policy: strict-origin-when-cross-origin`
- `Content-Security-Policy` (strict)
- `Strict-Transport-Security: max-age=63072000; includeSubDomains; preload`

---

## Performance Optimizations

### Image Optimization

```typescript
// next.config.ts
const nextConfig = {
    images: {
        formats: ['image/avif', 'image/webp'],
        remotePatterns: [
            { protocol: 'https', hostname: '*.r2.cloudflarestorage.com' },
            { protocol: 'https', hostname: 'cdn.artmedicalcenter.com' },
        ],
        deviceSizes: [360, 640, 750, 828, 1080, 1200, 1440, 1920, 2048, 2560],
        imageSizes: [16, 32, 48, 64, 96, 128, 256, 384],
    },
};
```

### Code Splitting

```typescript
// Lazy load heavy components
const HeavyComponent = dynamic(() => import('@/components/HeavyComponent'), {
    ssr: false,
    loading: () => <Skeleton />,
});

// Lazy load 3D components
const PremiumBackground = dynamic(() => import('@/components/3d/PremiumBackground'), {
    ssr: false,
});
```

### Caching Strategy

```typescript
// src/lib/cache/policies.ts
export const CACHE_CONTROL = {
    // Immutable assets (versioned)
    immutable: 'public, max-age=31536000, immutable',

    // Static content
    static: 'public, max-age=86400, s-maxage=604800, stale-while-revalidate=2592000',

    // Semi-dynamic content
    semiDynamic: 'public, max-age=300, s-maxage=3600, stale-while-revalidate=86400',

    // Private data
    private: 'private, max-age=30, stale-while-revalidate=120',
};
```

### Performance Targets

| Metric                   | Target  | Current |
| ------------------------ | ------- | ------- |
| Lighthouse Score         | ≥ 90    | 95      |
| LCP                      | < 1.8s  | ~1.2s   |
| CLS                      | < 0.1   | 0.05    |
| INP                      | < 200ms | ~150ms  |
| TTFB                     | < 800ms | ~500ms  |

### 3D Quality Modes

| Mode | FPS Target | Use Case |
|------|-----------|----------|
| Premium | 55fps | High-end devices |
| Balanced | 45fps | Mid-range devices |
| Efficient | 30fps | Low-end devices |
| Survival | Degraded | Fallback / no WebGL |

### Caching Strategy

| Cache Level | TTL | Use Case |
|-------------|-----|----------|
| Immutable | 1 year | Versioned assets |
| Public SWR | 7 days | Static content |
| Semi-Dynamic | 1 hour | Semi-dynamic content |
| Private Short | 30s + SWR | Private data |

### Per-Route Performance Budgets

Route-specific LCP/INP/CLS budgets are defined in `next.config.ts` via `ROUTE_PERFORMANCE_BUDGETS` and `src/config/performanceBudgets.ts`:

```typescript
export const ROUTE_PERFORMANCE_BUDGETS = {
    '/services': { lcpMs: 1800, inpMs: 150, cls: 0.05 },
    '/konsultacje': { lcpMs: 1800, inpMs: 100, cls: 0.05 },
    '/admin/observability/overview': { lcpMs: 2200, inpMs: 200, cls: 0.08 },
    // ... tenant-specific budgets from config
};
```

---

## Observability & Monitoring

### Error Tracking

- **Sentry** (`@sentry/nextjs` 10.46.0) — Error tracking, performance monitoring, release health
- **OpenTelemetry** — Distributed tracing via `@opentelemetry/sdk-trace-base`
- **Cloudflare Analytics** — Web Analytics + Speed Insights

### Admin Observability Dashboard

The admin observability dashboard (`src/app/[locale]/(admin)/admin/observability/`) provides:

- **Overview** — Performance overview
- **Assets** — Asset monitoring and optimization
- **Budgets** — Bundle budget tracking
- **GPU** — GPU monitoring for 3D rendering
- **React** — React component performance
- **Traces** — Distributed trace inspection
- **Vitals** — Core Web Vitals monitoring

### Real User Monitoring (RUM)

- `src/components/RealUserMonitoring.tsx` — Client-side RUM
- `web-vitals` library for LCP, CLS, INP measurement
- `src/lib/analytics/` — Analytics utilities
- Telemetry ingestion via `/api/telemetry/ingest`

---

## Platform Packages & Runtime

### Platform Packages

| Package | Location | Purpose |
|---------|----------|---------|
| `@alien-platform/platform-config` | `packages/platform-config/` | Canonical TenantConfig Zod schema |
| `@alien-platform/plugin-sdk` | `packages/plugin-sdk/` | Plugin SDK for tenant extensions |

### Multi-Agent Runtime

The platform includes a server-side multi-agent runtime for task orchestration:

1. `src/app/api/ai/agents/route.ts` receives a task payload
2. **Planner Agent** decomposes work into a workflow graph
3. **RAG/Knowledge Agent** retrieves matching runtime memory
4. **Researcher Agent** validates source quality
5. **Coder/Executor Agent** dispatches allow-listed connector actions
6. **Reviewer Agent** approves or rejects the run
7. **Memory Agent** stores runtime summaries
8. **Monitor Agent** records latency, approval rate, anomalies

Agent core packages in `alien-agents/core/`:
- `EngineeringAgent/`
- `ParallelExecutionEngine/`
- `PerformanceAgent/`
- `PlannerAgent/`
- `RAGKnowledgeAgent/`
- `ReviewerAgent/`

### Python Orchestrator Runtime

The `runtime/` directory contains the Python orchestrator with:
- `agents/` — Agent registry and base classes
- `cognition/` — Dependency graph and engine
- `collaboration/` — Blackboard and conflict bridge
- `cache/` — Cache manager and strategies
- `synthesis/` — Tool blueprint → synthesized tool pipeline
- `playbooks/` — Workflow template → playbook → execution DAG
- `registration/` — Tool → skill registration pipeline
- `learning/` — Learning pipeline with feedback hooks
- `phase4/` — Phase 4 autonomous learning runtime

### Infrastructure Packages

| Package | Location | Purpose |
|---------|----------|---------|
| `alien-agents/` | Root | Agent contracts, core agents, parallel execution |
| `alien-infrastructure/` | Root | Integration tests, mitigations, validation |
| `alien-memory/` | Root | Persistent memory, embeddings, indexes |
| `alien-systems/` | Root | 31-system mesh, system loaders, validators |

---

## Summary

This architecture reference documents the complete technology ecosystem of the ALIEN luxury medical SaaS platform. Key architectural decisions include:

1. **Next.js 16 App Router** with Server Components as default
2. **SaaS multi-tenancy** with tenant config, branding, context, and data isolation
3. **Dynamic imports** for code splitting with strategic SSR configuration
4. **Locale-based routing** with `next-intl` for i18n (pl, en, de)
5. **Drizzle ORM** with PostgreSQL (Neon) — 177 tables/enums, 72+ migrations
6. **367 API route handlers** across 70+ directories
7. **Glassmorphism design system** with 130-file token-driven architecture
8. **Modular middleware** (12 modules) with WAF, rate limiting, tenant resolution
9. **15 security modules** — Argon2, WebAuthn, TOTP, RBAC, WAF, PII redaction
10. **Deferred loading** for optimal Core Web Vitals (LCP < 1.8s, INP < 200ms)
11. **Strict TypeScript** with 11 custom ESLint rules
12. **Multi-agent runtime** with Python orchestrator (31-system mesh, 149 sub-agents)
13. **Observability** via Sentry, OpenTelemetry, Cloudflare Analytics, RUM
14. **Security-first approach** with Zod env validation, CSP, GDPR/HIPAA compliance

All documentation is kept in sync with the actual implementation through the `ai-config:sync` and `ai-config:check` npm scripts.
