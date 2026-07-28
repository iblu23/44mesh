# ALIEN-VISION Development Guide

Comprehensive development documentation for the ALIEN luxury medical platform.

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Development Setup](#development-setup)
3. [Project Structure](#project-structure)
4. [Coding Standards](#coding-standards)
5. [API Development](#api-development)
6. [Database & Migrations](#database--migrations)
7. [Testing](#testing)
8. [Internationalization](#internationalization)
9. [Performance Guidelines](#performance-guidelines)
10. [Security Guidelines](#security-guidelines)
11. [Deployment](#deployment)
12. [Troubleshooting](#troubleshooting)

---

## Architecture Overview

### High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         Client Browser                           │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                      middleware.ts                               │
│  • Locale detection & redirection                               │
│  • Request ID generation (x-request-id)                         │
│  • Security headers                                              │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                    Next.js App Router                            │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │   Marketing     │  │     Admin       │  │      API        │ │
│  │   (SSR/RSC)     │  │   (CSR/SSR)     │  │   Route Handlers│ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                      Server Layer                                │
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────┐ │
│  │  Controllers    │──│    Services     │──│  Repositories   │ │
│  │  (Request/Resp) │  │ (Business Logic)│  │   (Data Access) │ │
│  └─────────────────┘  └─────────────────┘  └─────────────────┘ │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                    PostgreSQL (Neon)                             │
│                    Drizzle ORM                                   │
└─────────────────────────────────────────────────────────────────┘
```

### Technology Stack

| Layer     | Technology    | Version | Purpose                     |
| --------- | ------------- | ------- | --------------------------- |
| Framework | Next.js       | 15.5.4  | App Router, SSR, API routes |
| Runtime   | React         | 19.2.4  | UI components               |
| Language  | TypeScript    | 5.9.3   | Type safety (strict mode)   |
| Styling   | TailwindCSS   | 3.4.19  | Utility-first CSS           |
| State     | React Query   | 5.90.20 | Server state management     |
| State     | Zustand       | 5.0.11  | Client state management     |
| Database  | PostgreSQL    | -       | Primary data store (Neon)   |
| ORM       | Drizzle       | 0.45.1  | Type-safe queries           |
| i18n      | next-intl     | 4.8.3   | Internationalization        |
| 3D        | Three.js/R3F  | 0.170.0 | WebGL visuals               |
| Animation | Framer Motion | 12.29.2 | UI animations               |
| Testing   | Vitest        | 4.0.18  | Unit tests                  |
| E2E       | Playwright    | 1.58.2  | End-to-end tests            |

### Key Architectural Patterns

#### 1. Server Components by Default

All components are Server Components unless they require:

- Browser APIs (`window`, `localStorage`, etc.)
- React hooks (`useState`, `useEffect`, etc.)
- Event handlers (`onClick`, `onChange`, etc.)

```tsx
// ✅ Server Component (default)
export async function ProcedureList() {
    const procedures = await getProcedures();
    return (
        <ul>
            {procedures.map((p) => (
                <li key={p.id}>{p.name}</li>
            ))}
        </ul>
    );
}

// ✅ Client Component (when needed)
('use client');
export function ProcedureFilter({ onFilter }) {
    const [filter, setFilter] = useState('');
    return <input onChange={(e) => setFilter(e.target.value)} />;
}
```

#### 2. Domain-Driven Structure

Each domain under `src/domains/` contains:

- `types/` - TypeScript interfaces
- `validation/` - Zod schemas
- `services/` - Client-side service functions
- `api/handlers.ts` - API handler functions
- `components/` - Domain-specific components

#### 3. Server Layer Pattern

Under `src/server/`:

- `controllers/` - Request/response handling
- `services/` - Business logic
- `repositories/` - Database access
- `validators/` - Input validation

---

## Development Setup

### Prerequisites

- Node.js 20.x (use `.nvmrc`)
- npm 10.x
- PostgreSQL database (Neon recommended)
- Cloudflare R2 account (for media storage)

### Initial Setup

1. **Clone and install dependencies:**

    ```bash
    git clone <repository-url>
    cd ALIEN
    npm install
    ```

2. **Create environment file:**

    ```bash
    cp .env.example .env.local
    ```

3. **Configure required environment variables:**

    ```env
    # Database
    DATABASE_URL="postgresql://..."

    # Site
    NEXT_PUBLIC_SITE_URL="http://localhost:3000"

    # Authentication
    JWT_SECRET="your-secret-key"
    SUPERADMIN_EMAIL="admin@artmedicalcenter.com"
    SUPERADMIN_PASSWORD="your-superadmin-bootstrap-password"
    NEXT_PUBLIC_SUPERADMIN_EMAIL_HINT="admin@artmedicalcenter.com"

    # Captcha
    HCAPTCHA_SECRET_KEY="..."
    NEXT_PUBLIC_HCAPTCHA_SITE_KEY="..."

    # Storage (Cloudflare R2)
    R2_ACCOUNT_ID="..."
    R2_ACCESS_KEY_ID="..."
    R2_SECRET_ACCESS_KEY="..."
    R2_BUCKET_NAME="..."

    # Payments (Stripe)
    STRIPE_SECRET_KEY="..."
    STRIPE_WEBHOOK_SECRET="..."
    NEXT_PUBLIC_STRIPE_PUBLISHABLE_KEY="..."

    # Email
    SMTP_HOST="..."
    SMTP_USER="..."
    SMTP_PASS="..."
    ```

4. **Initialize database:**

    ```bash
    npm run db:push
    ```

5. **Start development server:**

    ```bash
    npm run dev
    ```

6. **Open in browser:**
    ```
    http://localhost:3000
    ```

### Available Scripts

| Script                  | Description                 |
| ----------------------- | --------------------------- |
| `npm run dev`           | Start development server    |
| `npm run build`         | Production build            |
| `npm run start`         | Start production server     |
| `npm run typecheck`     | TypeScript type checking    |
| `npm run lint`          | ESLint checking             |
| `npm run test`          | Run Vitest unit tests       |
| `npm run test:coverage` | Run tests with coverage     |
| `npm run test:e2e`      | Run Playwright E2E tests    |
| `npm run db:generate`   | Generate Drizzle migrations |
| `npm run db:push`       | Push schema to database     |
| `npm run db:migrate`    | Run migrations              |
| `npm run rules:sync`    | Sync AI rules across files  |
| `npm run rules:check`   | Check AI rules consistency  |

---

## Project Structure

### Directory Overview

```
src/
├── app/                      # Next.js App Router
│   ├── [locale]/             # Locale-prefixed routes
│   │   ├── (marketing)/      # Public marketing pages
│   │   ├── (admin)/          # Admin dashboard pages
│   │   └── booking/          # Booking flow pages
│   ├── api/                  # API route handlers (94 endpoints)
│   ├── providers/            # React context providers
│   └── i18n/                 # i18n configuration
├── components/               # React components
│   ├── admin/                # Admin dashboard components
│   ├── booking/              # Booking flow components
│   ├── 3d/                   # Three.js/R3F components
│   ├── effects/              # Visual effects components
│   ├── shared/               # Shared UI components
│   └── *.tsx                 # Marketing components
├── domains/                  # Domain modules
│   ├── auth/                 # Authentication domain
│   ├── booking/              # Booking domain
│   ├── payments/             # Payments domain
│   └── procedures/           # Procedures domain
├── server/                   # Server-side logic
│   ├── controllers/          # Request handlers
│   ├── services/             # Business logic
│   ├── repositories/         # Data access
│   └── validators/           # Input validation
├── db/                       # Database
│   ├── schema.ts             # Drizzle schema definitions
│   └── drizzle.ts            # Database client
├── lib/                      # Utility libraries
├── hooks/                    # Custom React hooks
├── contexts/                 # React contexts
├── stores/                   # Zustand stores
├── data/                     # Static data & configurations
├── config/                   # App configurations
├── types/                    # Global TypeScript types
└── utils/                    # Utility functions
```

### Marketing Pages (`src/app/[locale]/(marketing)/`)

| Route            | Page         | Description                                    |
| ---------------- | ------------ | ---------------------------------------------- |
| `/`              | Home         | Landing page with hero, features, testimonials |
| `/aktualnosci`   | News         | News articles list                             |
| `/blog`          | Blog         | Blog posts                                     |
| `/cennik`        | Pricing      | Price list                                     |
| `/kontakt`       | Contact      | Contact form                                   |
| `/galeria`       | Gallery      | Photo gallery                                  |
| `/zabiegi`       | Procedures   | Procedures list                                |
| `/zespol`        | Team         | Team members                                   |
| `/nasze-centrum` | Our Center   | Center information                             |
| `/dla-pacjentow` | For Patients | Patient information                            |
| `/rezerwacja`    | Booking      | Booking flow                                   |
| `/konsultacja`   | Consultation | Consultation booking                           |

### Admin Pages (`src/app/[locale]/(admin)/`)

| Route                | Page        | Description                |
| -------------------- | ----------- | -------------------------- |
| `/dashboard`         | Dashboard   | Admin dashboard with stats |
| `/admin/login`       | Login       | Admin authentication       |
| `/admin/news/create` | News Editor | Create/edit news articles  |

### SEO Sentinel (Admin Quality Gate)

- **Profile config source**: `src/config/seoSentinelProfiles.ts`
- **Validator consumer**: `src/lib/seoSentinel.ts`
- **Editor → profile mapping**:
    - Procedures editor → `procedures`
    - Staff editor → `staff`
    - News editor → `news`
    - Local SEO manager → `local-seo`
    - Patient Content manager → `patient-content`
- **Tuning knobs**:
    - `weights.*` changes each check contribution to final score
    - `thresholds.green` / `thresholds.yellow` control traffic-light state
    - `thresholds.publish` controls strict publish gate
    - `thresholds.publishDraft` controls draft-mode tolerance

**Recommended baseline thresholds (QA start point)**

| Profile           | Green ≥ | Yellow ≥ | Publish ≥ | Publish Draft ≥ |
| ----------------- | ------- | -------- | --------- | --------------- |
| `procedures`      | 82      | 55       | 74        | 64              |
| `staff`           | 82      | 55       | 74        | 64              |
| `news`            | 80      | 52       | 75        | 62              |
| `local-seo`       | 82      | 55       | 80        | 65              |
| `patient-content` | 78      | 50       | 68        | 58              |
| `default`         | 80      | 50       | 70        | 60              |

### API Endpoints (`src/app/api/`)

94 endpoints across 20+ domains. See [API Reference](#api-development) for details.

---

## Coding Standards

### TypeScript

- **Strict mode enabled** - All code must pass strict type checking
- **No `any` types** - Use explicit types or generics
- **Prefer interfaces for objects** - Use `interface` over `type` for object shapes
- **Use Zod for runtime validation** - All API inputs must be validated

```tsx
// ✅ Good
interface Procedure {
  id: string;
  name: string;
  price: number;
}

// ❌ Bad
const procedure: any = { ... };
```

### Component Naming

- **PascalCase** for components: `ProcedureCard.tsx`
- **camelCase** for utilities: `formatPrice.ts`
- **use prefix** for hooks: `useBooking.ts`

### File Organization

```tsx
// Component file structure
import { useState } from 'react';
import { z } from 'zod';

// 1. Types
interface Props {
    id: string;
}

// 2. Validation
const schema = z.object({
    name: z.string(),
});

// 3. Component
export function MyComponent({ id }: Props) {
    // Hooks at the top
    const [state, setState] = useState(null);

    // Early returns
    if (!id) return null;

    // Render
    return <div>...</div>;
}
```

### Error Handling

```tsx
// ✅ Good - Proper error handling
try {
    const result = await api.createBooking(data);
    return { success: true, data: result };
} catch (error) {
    logger.error('Booking failed', { error, requestId });
    return { success: false, error: 'Booking failed' };
}

// ❌ Bad - Silent failure
try {
    await api.createBooking(data);
} catch (error) {
    // Silent
}
```

### No Console Logs

```tsx
// ❌ Never in production code
console.log('debug', data);

// ✅ Use logger
import { logger } from '@/lib/logger';
logger.info('Operation completed', { data });
```

---

## API Development

### API Response Envelope

All API responses follow the standard envelope format:

```typescript
interface ApiResponse<T> {
    success: boolean;
    data?: T;
    error?: string;
}
```

### Creating a New API Endpoint

1. **Create the route file:**

    ```
    src/app/api/my-resource/route.ts
    ```

2. **Implement handlers:**

    ```typescript
    import { withErrorHandling } from '@/lib/withErrorHandling';
    import { logger } from '@/lib/logger';

    export const GET = withErrorHandling(async (request: Request) => {
        const requestId = request.headers.get('x-request-id');
        logger.info('Fetching resources', { requestId });

        const data = await myService.getAll();

        return Response.json({ success: true, data });
    });

    export const POST = withErrorHandling(async (request: Request) => {
        const body = await request.json();
        const validated = myValidator.parse(body);

        const result = await myService.create(validated);

        return Response.json({ success: true, data: result }, { status: 201 });
    });
    ```

3. **Add validation:**

    ```typescript
    // src/server/validators/my-resource.ts
    import { z } from 'zod';

    export const createSchema = z.object({
        name: z.string().min(1).max(100),
        price: z.number().positive(),
    });
    ```

4. **Add authentication (if needed):**

    ```typescript
    // src/app/api/my-resource/auth.ts
    import { verifyAuth } from '@/domains/auth/api/handlers';

    export async function authenticateRequest(request: Request) {
        const user = await verifyAuth(request);
        if (!user) {
            throw new Error('Unauthorized');
        }
        return user;
    }
    ```

### API Domains

| Domain                        | Endpoints | Description                                    |
| ----------------------------- | --------- | ---------------------------------------------- |
| `/api/auth/*`                 | 4         | Authentication (login, register, me, password) |
| `/api/bookings/*`             | 6         | Booking CRUD, slots, bulk operations           |
| `/api/staff/*`                | 10        | Staff management, calendar, availability       |
| `/api/procedures/*`           | 12        | Procedures CRUD, steps, pricing                |
| `/api/patients/*`             | 6         | Patient management, communications             |
| `/api/payments/*`             | 4         | Payment intents, confirmation, refunds         |
| `/api/gallery-sections/*`     | 5         | Gallery management                             |
| `/api/testimonials/*`         | 5         | Testimonials CRUD, translations                |
| `/api/news/*`                 | 2         | News CRUD                                      |
| `/api/translations/*`         | 4         | Translation management                         |
| `/api/chatbot/*`              | 4         | Chatbot status, messages                       |
| `/api/ai/*`                   | 3         | AI form filling                                |
| `/api/dashboard/*`            | 2         | Dashboard stats, revenue                       |
| `/api/settings/*`             | 2         | Font settings                                  |
| `/api/specialties/*`          | 3         | Specialties management                         |
| `/api/services/*`             | 3         | Services management                            |
| `/api/images/*`               | 4         | Image upload, categories                       |
| `/api/section-backgrounds/*`  | 2         | Section backgrounds                            |
| `/api/procedure-categories/*` | 3         | Procedure categories                           |
| `/api/availability/*`         | 1         | Global availability                            |
| `/api/contact/*`              | 1         | Contact form                                   |
| `/api/optimize-image/*`       | 1         | Image optimization                             |

---

## Database & Migrations

### Schema Definition

All database tables are defined in `src/db/schema.ts`:

```typescript
import { pgTable, uuid, text, timestamp, numeric } from 'drizzle-orm/pg-core';

export const procedures = pgTable('procedures', {
    id: uuid('id').primaryKey().defaultRandom(),
    name: text('name').notNull(),
    slug: text('slug').notNull().unique(),
    price: numeric('price', { precision: 10, scale: 2 }),
    createdAt: timestamp('created_at').defaultNow(),
    updatedAt: timestamp('updated_at').defaultNow(),
});
```

### Migration Workflow

1. **Modify schema:**

    ```typescript
    // src/db/schema.ts
    export const procedures = pgTable('procedures', {
        // ... existing columns
        description: text('description'), // New column
    });
    ```

2. **Generate migration:**

    ```bash
    npm run db:generate
    ```

3. **Review generated SQL:**

    ```sql
    -- drizzle/0001_add_description.sql
    ALTER TABLE "procedures" ADD COLUMN "description" text;
    ```

4. **Apply migration:**
    ```bash
    npm run db:push    # Development
    npm run db:migrate # Production
    ```

### Migration Rules

- **Always idempotent** - Migrations should be safe to run multiple times
- **Guarded ALTERs** - Check if columns/tables exist before modifying
- **Backward compatible** - New columns should be nullable or have defaults
- **Never delete data** - Deprecate columns, don't drop them immediately

```sql
-- ✅ Good - Guarded, backward compatible
DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM information_schema.columns
                 WHERE table_name = 'procedures' AND column_name = 'description') THEN
    ALTER TABLE "procedures" ADD COLUMN "description" text;
  END IF;
END $$;

-- ❌ Bad - Unguarded, breaks if run twice
ALTER TABLE "procedures" ADD COLUMN "description" text;
```

### Query Patterns

```typescript
// Using Drizzle ORM
import { db } from '@/db/drizzle';
import { procedures } from '@/db/schema';
import { eq } from 'drizzle-orm';

// Select
const allProcedures = await db.select().from(procedures);

// Select with filter
const procedure = await db.select().from(procedures).where(eq(procedures.slug, 'botox')).limit(1);

// Insert
const [newProcedure] = await db
    .insert(procedures)
    .values({ name: 'Botox', slug: 'botox', price: '500.00' })
    .returning();

// Update
await db.update(procedures).set({ price: '550.00' }).where(eq(procedures.id, id));

// Delete
await db.delete(procedures).where(eq(procedures.id, id));
```

---

## Testing

### Unit Tests (Vitest)

```typescript
// src/components/__tests__/ProcedureCard.test.tsx
import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { ProcedureCard } from '../ProcedureCard';

describe('ProcedureCard', () => {
  it('renders procedure name', () => {
    render(<ProcedureCard name="Botox" price={500} />);
    expect(screen.getByText('Botox')).toBeInTheDocument();
  });
});
```

Run tests:

```bash
npm run test              # Run all tests
npm run test:coverage     # Run with coverage
npm run test:watch        # Watch mode
```

### E2E Tests (Playwright)

```typescript
// tests/booking.spec.ts
import { test, expect } from '@playwright/test';

test('user can book a procedure', async ({ page }) => {
    await page.goto('/pl/rezerwacja');
    await page.click('[data-testid="procedure-botox"]');
    await page.fill('[name="email"]', 'test@example.com');
    await page.click('[data-testid="submit-booking"]');
    await expect(page.locator('.confirmation')).toBeVisible();
});
```

Run E2E tests:

```bash
npm run test:e2e          # Run all E2E tests
npx playwright test --ui  # Interactive UI mode
```

### Test Coverage Requirements

- **New features**: Must include unit tests
- **Bug fixes**: Must include regression tests
- **API endpoints**: Must include integration tests
- **Critical flows**: Must include E2E tests

---

## Internationalization

### Supported Locales

- `pl` - Polish (default)
- `en` - English
- `de` - German

### Translation Structure

```
src/i18n/
├── messages/
│   ├── pl.json
│   ├── en.json
│   └── de.json
```

### Usage in Components

```tsx
import { useTranslations } from 'next-intl';

export function MyComponent() {
    const t = useTranslations('common');
    return <h1>{t('welcome')}</h1>;
}
```

### Usage in Server Components

```tsx
import { getTranslations } from 'next-intl/server';

export async function Page() {
    const t = await getTranslations('common');
    return <h1>{t('welcome')}</h1>;
}
```

### Adding Translations

1. Add key to all locale files:

    ```json
    // src/i18n/messages/pl.json
    { "newKey": "Nowa wartość" }

    // src/i18n/messages/en.json
    { "newKey": "New value" }

    // src/i18n/messages/de.json
    { "newKey": "Neuer Wert" }
    ```

2. Use in component:
    ```tsx
    const t = useTranslations();
    <span>{t('newKey')}</span>;
    ```

---

## Performance Guidelines

### Lighthouse Targets

- **Performance**: ≥ 90
- **Accessibility**: ≥ 90
- **Best Practices**: ≥ 90
- **SEO**: ≥ 90
- **Load Time**: < 2s

### Optimization Strategies

#### 1. Server Components

```tsx
// ✅ Good - Server Component (no JS sent to client)
export async function ProcedureList() {
    const procedures = await getProcedures();
    return (
        <ul>
            {procedures.map((p) => (
                <li key={p.id}>{p.name}</li>
            ))}
        </ul>
    );
}

// ❌ Bad - Unnecessary client component
('use client');
export function ProcedureList({ procedures }) {
    return (
        <ul>
            {procedures.map((p) => (
                <li key={p.id}>{p.name}</li>
            ))}
        </ul>
    );
}
```

#### 2. Lazy Loading

```tsx
import dynamic from 'next/dynamic';

// Lazy load heavy components
const Heavy3DComponent = dynamic(() => import('./Heavy3DComponent'), {
    loading: () => <Skeleton />,
    ssr: false, // Disable SSR for client-only components
});
```

#### 3. Image Optimization

```tsx
import Image from 'next/image';

// ✅ Good - Optimized image
<Image
  src="/images/procedure.jpg"
  alt="Procedure"
  width={800}
  height={600}
  priority // For above-fold images
/>

// ❌ Bad - Unoptimized
<img src="/images/procedure.jpg" alt="Procedure" />
```

#### 4. Bundle Analysis

```bash
npm run build:analyze
```

---

## Security Guidelines

### Input Validation

```typescript
// Always validate API inputs
import { z } from 'zod';

const createBookingSchema = z.object({
    procedureId: z.string().uuid(),
    date: z.string().datetime(),
    email: z.string().email(),
    name: z.string().min(2).max(100),
});

export const POST = withErrorHandling(async (request: Request) => {
    const body = await request.json();
    const validated = createBookingSchema.parse(body); // Throws on invalid
    // ...
});
```

### Output Sanitization

```typescript
import DOMPurify from 'dompurify';

// Sanitize user-generated content
const safeHtml = DOMPurify.sanitize(userContent);
```

### PII Protection

```typescript
// Never log PII
logger.info('User logged in', {
    userId: user.id,
    // ❌ email: user.email
});

// Redact in responses
const publicUser = {
    id: user.id,
    name: user.name,
    // ❌ password: user.password
};
```

### Security Headers

Configured in `middleware.ts` and `next.config.ts`:

- Content-Security-Policy
- X-Frame-Options
- X-Content-Type-Options
- Referrer-Policy
- Permissions-Policy

---

## Deployment

### Cloudflare Deployment

1. **Connect repository to Cloudflare**
2. **Configure environment variables**
3. **Deploy automatically on push to main**

### Pre-deployment Checklist

- [ ] All tests pass
- [ ] TypeScript compiles
- [ ] Lint passes
- [ ] Build succeeds
- [ ] Environment variables configured
- [ ] Database migrations applied

### Production Commands

```bash
npm run build        # Build for production
npm run start        # Start production server
npm run db:migrate   # Run database migrations
```

---

## Troubleshooting

### Common Issues

#### Build Errors

```bash
# Clear Next.js cache
rm -rf .next
npm run build
```

#### Linux Watcher Limit Errors (ENOSPC / "OS file watch limit reached")

If development fails with module resolution errors that also mention watch limits, use the polling fallback:

```bash
# Default command in this repository (watcher-safe)
npm run dev

# Most compatible local fallback (explicit)
npm run dev:stable

# Turbopack with polling (faster when it works on your machine)
npm run dev:poll

# Turbopack explicit modes
npm run dev:turbo
npm run dev:turbo:poll
```

If a stale development process is still running, stop it first and retry:

```bash
pkill -f "next dev" || true
npm run clean:next
npm run dev:stable
```

#### Database Connection Issues

```bash
# Check database URL
echo $DATABASE_URL

# Test connection
npm run db:check
```

#### Type Errors

```bash
# Regenerate types
npm run typecheck
```

### Debug Mode

```bash
# Enable debug logging
DEBUG=* npm run dev
```

### Getting Help

1. Check `ai-docs/` for architecture context
2. Review existing code patterns
3. Check GitHub issues
4. Contact the development team

---

## Contributing

### Pull Request Process

1. **Create feature branch** from `main`
2. **Make changes** following coding standards
3. **Add tests** for new functionality
4. **Run verification**:
    ```bash
    npm run typecheck
    npm run lint
    npm run test
    npm run build
    ```
5. **Submit PR** with description of changes

### Code Review Criteria

- [ ] Follows coding standards
- [ ] Includes tests
- [ ] No TypeScript errors
- [ ] No lint errors
- [ ] Build succeeds
- [ ] No security regressions
- [ ] Performance not degraded

---

_Last updated: 2026-02-25_
