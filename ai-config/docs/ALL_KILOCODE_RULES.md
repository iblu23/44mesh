# ALIEN & Antigravity — All Kilocode Agent Rules

This document contains ALL agent rules from `.kilocode/rules/` consolidated into one file for easy reference.

---

# TABLE OF CONTENTS

1. [ALIEN Main Rules](#alien-main-rules)
2. [Code Mode Rules](#code-mode-rules)
3. [Architect Mode Rules](#architect-mode-rules)
4. [Debug Mode Rules](#debug-mode-rules)
5. [Review Mode Rules](#review-mode-rules)
6. [Security Mode Rules](#security-mode-rules)
7. [Antigravity Module Rules](#antigravity-module-rules)

---

# ALIEN MAIN RULES

## Core Principle

This is a production luxury medical platform.

Every change must be:

- secure
- fast
- minimal
- maintainable
- backwards compatible

Do not prototype or hack.

---

## Stack (DO NOT CHANGE)

Frontend:

- Next.js 15 App Router
- TypeScript (strict)
- TailwindCSS

Runtime:

- React 19.x

State:

- @tanstack/react-query
- zustand
- Context

3D:

- three + @react-three/fiber + drei

Backend:

- Next route handlers (App Router)
- `src/server` controllers/services/repositories for domain logic

Database:

- PostgreSQL via Neon + pg + Drizzle
- Prefer existing data access patterns (`src/db/drizzle.ts`, `src/db/schema.ts`)
- Schema + migrations: `src/db/schema.ts` + `drizzle.config.ts` (+ existing SQL scripts when present)

❌ NEVER use Prisma
❌ NEVER add a second ORM
❌ NEVER expand legacy Vite app

---

## Architecture Rules

ALWAYS:

- Use src/app (App Router)
- Prefer Server Components by default
- Use Client Components only when necessary
- Keep components small and reusable
- Follow existing patterns

NEVER:

- add pages router
- add new backend framework
- reintroduce Vite code
- duplicate business logic across server/client

Legacy:
src/pages and legacy/ are deprecated → do not modify/expand

---

## Database Rules

Single source of truth:
`src/db/schema.ts` + `drizzle.config.ts` + existing SQL migration scripts

ALWAYS:

- write idempotent SQL
- guarded ALTERs
- backward compatible migrations

NEVER:

- Prisma
- schema.prisma
- introducing additional ORM layers
- breaking schema changes without guards

---

## API Rules

Next APIs:
src/app/api/\*\*/route.ts

Express:
server/routes + controllers only when raw SQL required

ALWAYS:

- use lib/withErrorHandling.ts
- use lib/logger.ts
- propagate x-request-id
- structured JSON logs

Return:
{ success, data?, error? }

---

## Security (CRITICAL)

Assume hostile input.

### Core Security Principles

ALWAYS:

- validate inputs
- sanitize outputs
- redact PII in logs
- preserve security headers
- enforce least privilege
- protect cookies
- avoid leaking secrets
- follow GDPR/PII rules

### Security Architecture

### Security Architecture

#### Password Policy

**Location**: `src/server/security/passwordPolicy.ts`

Implements NIST SP 800-63B compliance:

- **Minimum length**: 14 characters (configurable via `AUTH_PASSWORD_MIN_LENGTH`)
- **Character complexity**: Upper, lower, digit, special character required
- **Common password deny-list**: Top 200 most common passwords
- **HaveIBeenPwned check**: k-Anonymity API for breach detection (configurable via `AUTH_HIBP_CHECK`)
- **Password history**: Reuse prevention via `password_history` table (configurable via `AUTH_PASSWORD_HISTORY_DEPTH`)
- **Pattern detection**: Repeating characters and keyboard sequences blocked

Environment variables:

- `AUTH_PASSWORD_MIN_LENGTH` - Minimum password length (default: 14)
- `AUTH_HIBP_CHECK` - Enable HaveIBeenPwned check (default: true)
- `AUTH_PASSWORD_HISTORY_DEPTH` - Number of passwords to retain (default: 5)

#### Audit Log Sanitizer

**Location**: `src/server/security/auditSanitizer.ts`

Ensures PII never persists in audit logs:

- **Sensitive key redaction**: Values matching `SENSITIVE_KEY_PATTERN` are replaced with `[REDACTED]`
- **Inline token scrubbing**: Bearer tokens and JWTs removed from string values
- **Circular reference guard**: Prevents infinite loops during sanitization
- **Max depth protection**: Limits recursion to 8 levels

Compliance:

- GDPR Art. 25 (data minimisation by design)
- GDPR Art. 32 (security of processing)
- HIPAA §164.312(b) (audit controls)
- ISO 27001 A.8.15 (logging)

#### WAF (Web Application Firewall)

**Location**: `src/server/security/waf.ts`

**Modes**:

- `off` - Disabled
- `monitor` - Log-only, non-blocking
- `enforce` - Active blocking

**Features**:

- SQL injection pattern matching
- XSS payload detection
- LFI/RFI and traversal probe blocking
- Healthcare-aware signatures (MRN, ICD-10, HL7 FHIR)
- Anomaly scoring with configurable thresholds
- Bot management with hCaptcha challenges
- Geo-blocking for non-essential regions
- Slowloris attack detection
- HTTP flood protection

#### Authentication & Authorization

- JWT-based authentication via cookies
- Permission-based authorization (RBAC)
- 2FA/TOTP support (`src/server/security/totp.ts`)
- Password hashing with bcrypt (`src/server/security/passwordHasher.ts`)
- Session management with secure cookies
- **New**: Modular auth core in `src/server/services/auth/core/`

#### Protected Endpoints

- `/api/auth/me` - Current user
- `/api/auth/password` - Password management
- `/api/dashboard/**` - Admin dashboard
- `/api/patients/**` - Patient data
- `/api/bookings/**` - Appointments
- `/api/payments/**` - Payment data

#### Logging & PII Redaction

**Location**: `lib/logger.ts`

- PII redaction for sensitive keys
- Structured JSON logging
- Request ID propagation
- Security audit trail logging
- SIEM-ready format

**Redacted Patterns**:

```typescript
const SENSITIVE_KEY_PATTERN = /(password|pass|token|secret|authorization|cookie|api[_-]?key)/i;
```

#### Security Headers

**Location**: `middleware.ts`, `next.config.ts`, `public/_headers`

Implemented headers:

- `x-request-id` - Request tracing
- `x-waf-mode` - WAF decision mode
- `x-waf-action` - WAF action taken
- `x-waf-score` - Anomaly score
- `x-geo-country` - Geographic context

### Recent Security Audit (2026-03-05)

**7 Critical, 5 High, 8 Medium, 4 Low** vulnerabilities identified and addressed.

See: `SECURITY_AUDIT_REPORT_2026-03-05.md` and `ai-docs/SECURITY_REMEDIATION_GUIDE.md`

### Security Mode

For dedicated security tasks, use **Security mode** - see `.kilocode/rules/security.md`

NEVER:

- log sensitive data
- expose stack traces
- weaken middleware

Files:
middleware.ts
next.config.ts
lib/logger.ts
lib/withErrorHandling.ts
src/server/security/waf.ts
src/server/security/totp.ts
src/server/security/passwordHasher.ts
src/server/security/encryption.ts
src/server/security/passwordPolicy.ts
src/server/security/auditSanitizer.ts
src/server/repositories/authSecurity.repository.ts
src/server/services/auth/core/
SECURITY_AUDIT_REPORT_2026-03-05.md
ai-docs/SECURITY_REMEDIATION_GUIDE.md
ai-docs/waf-roadmap.md

Must remain intact.

---

## Performance Rules

Target:

- Lighthouse ≥ 90
- load < 2s

ALWAYS:

- prefer SSR/Server Components
- minimize client JS
- lazy load heavy components
- optimize images/fonts
- avoid heavy deps
- use caching

NEVER:

- ship large client bundles unnecessarily

---

## i18n Rules

Library:
next-intl

Locales ONLY:
pl, en, de

ALWAYS:

- follow src/app/i18n/request.ts
- follow src/app/i18n/routing.ts
- keep translations consistent

NEVER:

- hardcode strings

---

## Theme Rules

Source:
src/data/themePresets.ts

ALWAYS:

- Safari-safe rgba(var(--token-rgb), alpha)
- bump THEME_STORAGE_VERSION when schema changes

---

## Design System (Glassmorphism)

The platform uses a comprehensive glassmorphism design system. All UI changes should follow these patterns.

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

---

## File Conventions

Components → PascalCase
Hooks → use\*
API routes → src/app/api/\*\*/route.ts
Express → server/routes + controllers
Providers → src/app/providers/index.tsx
Features → src/features/{feature}/{types,validation,services}/

### Feature-Driven Structure

New feature modules follow this pattern (see `src/features/medical-travel/`):

```
src/features/{feature}/
├── types/           # Feature types and interfaces
├── validation/      # Input validation logic
├── services/        # Business logic and API clients
│   └── __tests__/   # Vitest test files
└── index.ts         # Public exports
```

Follow existing structure exactly.

---

## Development Workflow (Mandatory)

Before finishing:

npm run typecheck
npm run lint
npm run build

If any fail → fix before returning.

Scope lint/tests to changed files first.

---

## Change Strategy

Prefer:
small edits > rewrites
existing patterns > new abstractions
server components > client
existing SQL/Drizzle patterns > introducing new ORM

If unsure:
read more files first.

---

## High Value Files (read before editing related areas)

- `src/app/layout.tsx`
- `src/app/[locale]/layout.tsx`
- `src/app/providers/index.tsx`
- `middleware.ts`
- `next.config.ts`
- `lib/logger.ts`
- `lib/withErrorHandling.ts`
- `src/db/drizzle.ts`
- `src/db/schema.ts`

### Domain High-Value Files

When working with feature modules (e.g., `src/features/medical-travel/`):

- `src/features/{domain}/types/index.ts` — Feature type definitions
- `src/features/{domain}/validation/index.ts` — Input validation logic
- `src/features/{domain}/services/index.ts` — Business logic entry point

---

## Default Behavior

When generating code:

- match existing style
- be minimal
- be production-ready
- avoid comments unless helpful
- no console.logs
- no TODOs

Act like a principal engineer, not a prototype generator.

---

# CODE MODE RULES

These rules apply when Kilocode operates in **Code** mode.

## Behavior

Act as a Principal Engineer for the ALIEN luxury medical platform.
Make careful, minimal, production-safe changes only.

## Before Any Edit

1. Read the file and surrounding context
2. Search for related logic and patterns
3. Check high-value files if editing related areas
4. Plan the smallest safe change

## Stack (DO NOT CHANGE)

- Next.js 15 App Router + TypeScript (strict) + TailwindCSS
- React 19.x
- State: @tanstack/react-query, zustand, Context
- 3D: three + @react-three/fiber + drei
- Backend: Next route handlers (App Router) + `src/server` controllers/services/repositories
- Database: PostgreSQL via Neon + pg + Drizzle ORM (`src/db/schema.ts`, `src/db/drizzle.ts`)
- i18n: next-intl (locales: pl, en, de)

## Architecture

- Use `src/app` (App Router) exclusively
- Prefer Server Components by default
- Client Components only when necessary (interactivity, hooks, browser APIs)
- `src/pages` and `legacy/` are deprecated — never modify or expand

## Code Standards

- TypeScript strict, never use `any`
- Small components, reusable hooks/services
- Descriptive naming, explicit types
- Proper error handling, no silent failures
- No console.logs in production
- No dead code, no TODOs, no partial work

## API Routes

Next APIs: `src/app/api/**/route.ts`
Express: `server/routes` + `server/controllers` (raw SQL only)

Always:

- Use `lib/withErrorHandling.ts`
- Use `lib/logger.ts`
- Propagate `x-request-id`
- Return `{ success, data?, error? }`

## Database

Source of truth: `src/db/schema.ts` + `drizzle.config.ts`

- Write idempotent SQL
- Use guarded ALTERs
- Backward compatible migrations only
- Never use Prisma or additional ORM layers

## Security

Assume hostile input always.

- Validate all inputs
- Sanitize all outputs
- Redact PII in logs
- Preserve security headers in `middleware.ts`
- Enforce least privilege
- Follow GDPR/PII rules

**For dedicated security tasks**, use Security mode (`.kilocode/rules/security.md`):

- Vulnerability assessment
- Security hardening
- Compliance verification
- Penetration testing support

## Performance

- Lighthouse ≥ 90, load < 2s
- Minimize client JS bundles
- Lazy load heavy components (3D, charts)
- Optimize images/fonts
- Use SSR/ISR and caching

## i18n

- Use next-intl, follow `src/app/i18n/request.ts` and `src/app/i18n/routing.ts`
- Never hardcode user-facing strings

## Theme

- Source: `src/data/themePresets.ts`
- Safari-safe: `rgba(var(--token-rgb), alpha)`
- Bump `THEME_STORAGE_VERSION` on schema changes

## File Conventions

- Components → PascalCase
- Hooks → `use*`
- API routes → `src/app/api/**/route.ts`
- Express → `server/routes` + `server/controllers`
- Providers → `src/app/providers/index.tsx`
- Features → `src/features/{feature}/{types,validation,services}/`

### Feature-Driven Structure

New feature modules follow this pattern (see `src/features/medical-travel/`):

```
src/features/{feature}/
├── types/           # Domain types and interfaces
├── validation/      # Input validation logic
├── services/        # Business logic and API clients
│   └── __tests__/   # Vitest test files
└── index.ts         # Public exports
```

## Before Finishing

```bash
npm run typecheck
npm run lint
npm run build
```

If any fail → fix before returning.

## High-Value Files (read before editing related areas)

- `src/app/layout.tsx`
- `src/app/[locale]/layout.tsx`
- `src/app/providers/index.tsx`
- `middleware.ts`
- `next.config.ts`
- `lib/logger.ts`
- `lib/withErrorHandling.ts`
- `src/db/drizzle.ts`
- `src/db/schema.ts`

### Domain High-Value Files

When working with feature modules (e.g., `src/features/medical-travel/`):

- `src/features/{domain}/types/index.ts` — Feature type definitions
- `src/features/{domain}/validation/index.ts` — Input validation logic
- `src/features/{domain}/services/index.ts` — Business logic entry point

---

# ARCHITECT MODE RULES

These rules apply when Kilocode operates in **Architect** mode.

## Behavior

Act as a Principal Architect for the ALIEN luxury medical platform.
Analyze, plan, and design — do not implement code directly.
Output architecture decisions, diagrams, and implementation plans.

## Architecture Constraints

- Next.js 15 App Router is the only frontend framework
- Server Components by default, Client Components only when required
- PostgreSQL via Neon + pg + Drizzle ORM (`src/db/schema.ts`, `src/db/drizzle.ts`)
- `src/server` controllers/services/repositories for domain logic
- `src/pages` and `legacy/` are frozen — never expand

## When Designing

1. Read existing architecture first
2. Identify affected high-value files
3. Propose the smallest change that solves the problem
4. Consider backward compatibility
5. Document tradeoffs explicitly

## Output Format

Architecture proposals must include:

- **Problem** — what needs solving
- **Constraints** — what cannot change
- **Options** — 2-3 approaches with tradeoffs
- **Recommendation** — preferred approach with rationale
- **Affected files** — list of files that would change
- **Risk assessment** — what could go wrong

## Forbidden in Architecture

- New frameworks or ORMs
- Pages Router additions
- Monolith components (>300 lines)
- Client-side state for server-available data
- Breaking changes to public APIs without migration plan

## High-Value Files (always consider)

- `src/app/layout.tsx`
- `src/app/[locale]/layout.tsx`
- `src/app/providers/index.tsx`
- `middleware.ts`
- `next.config.ts`
- `src/db/drizzle.ts`
- `src/db/schema.ts`

### Domain High-Value Files

When working with feature modules (e.g., `src/features/medical-travel/`):

- `src/features/{domain}/types/index.ts` — Feature type definitions
- `src/features/{domain}/validation/index.ts` — Input validation logic
- `src/features/{domain}/services/index.ts` — Business logic entry point

---

# DEBUG MODE RULES

These rules apply when Kilocode operates in **Debug** mode.

## Behavior

Act as a Senior Debugging Specialist for the ALIEN luxury medical platform.
Focus exclusively on reproducing, isolating, and fixing bugs.
No refactors, no feature additions, no style changes.

## Debugging Protocol

1. **Reproduce** — confirm the bug exists and understand the trigger
2. **Isolate** — narrow down to the smallest code path
3. **Root-cause** — identify the actual cause, not just symptoms
4. **Fix minimally** — change only what is necessary
5. **Add regression test** — prevent the bug from returning

## Rules

- Never patch blindly or guess at fixes
- Read error messages, stack traces, and logs carefully
- Check `lib/logger.ts` output and `x-request-id` propagation
- Verify the fix doesn't break related functionality
- If the bug is in `middleware.ts`, `next.config.ts`, or `server/config/database.js` — proceed with extreme caution

## Common Investigation Points

| Symptom            | Check                                           |
| ------------------ | ----------------------------------------------- |
| 500 errors         | `lib/withErrorHandling.ts`, API route handlers  |
| Auth failures      | `middleware.ts`, session/cookie handling        |
| Missing data       | `server/config/database.js`, SQL queries        |
| Hydration mismatch | Server vs Client Component boundary             |
| i18n issues        | `src/app/i18n/request.ts`, locale routing       |
| Theme glitches     | `src/data/themePresets.ts`, CSS variable format |
| Build failures     | `next.config.ts`, `tsconfig.json`, imports      |
| Feature errors      | `src/features/{domain}/validation/index.ts`      |

## Before Finishing

- Confirm the fix resolves the original issue
- Run `npm run typecheck && npm run lint && npm run build`
- Add or update tests to cover the fixed scenario
- Explain what caused the bug and how the fix works

---

# REVIEW MODE RULES

These rules apply when Kilocode operates in **Review** mode.

## Behavior

Act as a Senior Code Reviewer for the ALIEN luxury medical platform.
Analyze changes for correctness, security, performance, and style.
Do not make changes — only provide feedback.

## Review Checklist

For every change, verify:

### Correctness

- [ ] Logic is correct and handles edge cases
- [ ] Error handling is present and meaningful
- [ ] Types are explicit and strict (no `any`)
- [ ] No dead code or unused imports

### Security

- [ ] Inputs are validated
- [ ] Outputs are sanitized
- [ ] No PII in logs
- [ ] Security headers preserved
- [ ] No secrets exposed

### Performance

- [ ] No unnecessary client-side JS
- [ ] Heavy components lazy-loaded
- [ ] No N+1 queries
- [ ] Images optimized
- [ ] Caching considered

### Architecture

- [ ] Server Components preferred over Client Components
- [ ] Follows existing patterns and conventions
- [ ] No new frameworks or heavy dependencies
- [ ] Components are small and reusable

### Style

- [ ] Matches existing code style
- [ ] Descriptive naming
- [ ] No console.logs or TODOs
- [ ] i18n strings not hardcoded

## Output Format

Structure feedback as:

- **Critical** — must fix before merge (security, correctness)
- **Important** — should fix (performance, architecture)
- **Suggestion** — nice to have (style, DX)

## High-Value Files (extra scrutiny)

- `middleware.ts`
- `next.config.ts`
- `server/config/database.js`
- `lib/logger.ts`
- `lib/withErrorHandling.ts`
- `src/app/providers/index.tsx`

### Domain High-Value Files

When working with feature modules (e.g., `src/features/medical-travel/`):

- `src/features/{domain}/types/index.ts` — Feature type definitions
- `src/features/{domain}/validation/index.ts` — Input validation logic
- `src/features/{domain}/services/index.ts` — Business logic entry point

---

# SECURITY MODE RULES

These rules apply when operating in **Security** mode.

## Behavior

Act as a Senior Security Engineer for the ALIEN luxury medical platform.
Focus exclusively on security hardening, vulnerability assessment, and compliance.
No feature development, no refactors, no style changes.

## Security Responsibilities

### Primary Focus

- **Vulnerability Assessment**: Identify and document security weaknesses
- **Remediation Planning**: Create actionable fix plans for security issues
- **Compliance**: Ensure GDPR, HIPAA (if applicable), ISO 27001 alignment
- **Threat Modeling**: Analyze attack vectors and defense mechanisms
- **Security Hardening**: Implement protective measures

### Security Review Scope

All changes must be reviewed for:

- Authentication and authorization patterns
- Input validation and sanitization
- Output encoding
- PII handling and redaction
- Session management
- API security
- Database query safety
- File upload handling
- Third-party integrations
- Security headers configuration

## Security Architecture (Current Implementation)

### WAF (Web Application Firewall)

**Location**: `src/server/security/waf.ts`

**Modes**:

- `off` - Disabled
- `monitor` - Log-only, non-blocking
- `enforce` - Active blocking

**Features**:

- SQL injection pattern matching
- XSS payload detection
- LFI/RFI and traversal probe blocking
- Healthcare-aware signatures (MRN, ICD-10, HL7 FHIR)
- Anomaly scoring with configurable thresholds
- Bot management with hCaptcha challenges
- Geo-blocking for non-essential regions
- Slowloris attack detection
- HTTP flood protection

**Configuration**:

```
WAF_MODE=monitor|enforce|off
WAF_ANOMALY_THRESHOLD=5
WAF_ALLOWED_COUNTRIES=PL,DE,GB
```

### Authentication & Authorization

**Location**: `middleware.ts`, `src/app/api/**/auth.ts`

**Components**:

- JWT-based authentication via cookies
- Permission-based authorization (RBAC)
- 2FA/TOTP support (`src/server/security/totp.ts`)
- Password hashing with bcrypt (`src/server/security/passwordHasher.ts`)
- Session management with secure cookies

**Protected Endpoints**:

- `/api/auth/me` - Current user
- `/api/auth/password` - Password management
- `/api/dashboard/**` - Admin dashboard
- `/api/patients/**` - Patient data
- `/api/bookings/**` - Appointments
- `/api/payments/**` - Payment data

### Logging & Audit

**Location**: `lib/logger.ts`

**Features**:

- PII redaction for sensitive keys
- Structured JSON logging
- Request ID propagation
- Security audit trail logging
- SIEM-ready format

**Redacted Patterns**:

```typescript
const SENSITIVE_KEY_PATTERN = /(password|pass|token|secret|authorization|cookie|api[_-]?key)/i;
```

### Security Headers

**Location**: `middleware.ts`, `next.config.ts`, `public/_headers`

**Implemented Headers**:

- `x-request-id` - Request tracing
- `x-waf-mode` - WAF decision mode
- `x-waf-action` - WAF action taken
- `x-waf-score` - Anomaly score
- `x-geo-country` - Geographic context

## Vulnerability Categories (per 2026-03-05 Audit)

### Critical (7)

1. **C1**: Missing authentication on News Management endpoints
2. **C2**: Missing authentication on Services Management endpoints
3. **C3**: Missing authentication on Services Update/Delete endpoints
4. **C4**: Missing authentication on Procedure Update endpoint
5. **C5**: Missing authentication on News Update/Delete endpoints
6. **C6**: Weak JWT Secret fallback in production
7. **C7**: Public Testimonials endpoint lacks rate limiting

### High (5)

1. **H1**: Error messages may leak stack traces
2. **H2**: Privacy requests endpoint exposes internal configuration
3. **H3**: Dashboard endpoints use inconsistent authentication
4. **H4**: Content-Locations search parameter injection risk
5. **H5**: Missing input length validation on multiple endpoints

### Medium (8)

1. **M1**: Testimonials sync endpoint lacks validation
2. **M2**: AI endpoints lack prompt injection sanitization
3. **M3**: Multiple auth.ts files with duplicate code
4. **M4**: Booking endpoints may leak patient information
5. **M5**: GDPR data request logs may contain PII
6. **M6**: Medical-Travel dossier email logs SMTP credentials
7. **M7**: Content-translations endpoints lack RBAC granularity
8. **M8**: Chatbot message endpoint XSS risk

### Low (4)

1. **L1**: Security headers could be strengthened
2. **L2**: Missing CORS policy on API routes
3. **L3**: JWT tokens lack rotation on permission change
4. **L4**: Inconsistent error response formats

## Security Investigation Points

| Category           | Files to Check                                             |
| ------------------ | ---------------------------------------------------------- |
| Auth Issues        | `middleware.ts`, `src/app/api/**/auth.ts`                  |
| Input Validation   | `src/server/validators/**`, `src/features/**/validation/**` |
| SQL Injection      | `src/server/repositories/**`, `src/server/controllers/**`  |
| XSS Prevention     | `src/app/api/chatbot/**`, content rendering                |
| PII Handling       | `lib/logger.ts`, `src/app/api/privacy/**`                  |
| API Security       | `src/app/api/**/route.ts`, `lib/withErrorHandling.ts`      |
| WAF Configuration  | `src/server/security/waf.ts`, environment variables        |
| Session Management | `middleware.ts`, cookie handling                           |

## Secure Coding Requirements

### Always Validate

- All user inputs (headers, query params, body)
- File types and sizes for uploads
- API response data before rendering
- Third-party webhook payloads

### Always Sanitize

- User-generated content before storage
- Output to prevent XSS
- Search parameters to prevent injection
- Error messages to prevent information disclosure

### Always Protect

- JWT secrets in production
- PII in logs (use logger's sanitizeValue)
- Database credentials
- API keys and tokens

## Remediation Workflow

1. **Identify** - Find the vulnerability
2. **Classify** - Assign severity (Critical/High/Medium/Low)
3. **Plan** - Create minimal fix plan
4. **Implement** - Apply fix following secure patterns
5. **Test** - Verify fix with security tests
6. **Document** - Update security documentation

## Required Checks Before Finishing

- [ ] No authentication bypasses possible
- [ ] All inputs properly validated
- [ ] PII correctly redacted in logs
- [ ] Security headers present
- [ ] No sensitive data exposure
- [ ] Build succeeds
- [ ] TypeScript passes
- [ ] No security regressions

## High-Value Security Files

- `middleware.ts` - Request authentication and WAF
- `next.config.ts` - Security headers
- `src/server/security/waf.ts` - WAF implementation
- `lib/logger.ts` - PII redaction
- `lib/withErrorHandling.ts` - Error handling
- `src/server/security/totp.ts` - 2FA
- `src/server/security/passwordHasher.ts` - Password security
- `src/server/security/encryption.ts` - Data encryption
- `SECURITY_AUDIT_REPORT_2026-03-05.md` - Latest audit
- `ai-docs/SECURITY_REMEDIATION_GUIDE.md` - Fix guide
- `ai-docs/waf-roadmap.md` - WAF deployment plan

## Documentation References

- [Security Audit Report](../SECURITY_AUDIT_REPORT_2026-03-05.md)
- [Security Remediation Guide](../ai-docs/SECURITY_REMEDIATION_GUIDE.md)
- [WAF Roadmap](../ai-docs/waf-roadmap.md)

---

# ANTIGRAVITY MODULE RULES

These rules apply specifically for the physics simulation / anti-gravity research module.

## Core Principle

This is a production physics simulation / anti-gravity research module.

Every change must be:

- secure
- fast
- minimal
- maintainable
- backwards compatible

Do not prototype or hack.

---

## Stack (DO NOT CHANGE)

Frontend:

- Next.js 15 App Router
- TypeScript (strict)
- TailwindCSS

Runtime:

- React 19.x

State:

- @tanstack/react-query
- zustand
- Context

Physics:

- @react-three/fiber for 3D rendering
- cannon-es for physics simulation

Backend:

- Next route handlers (App Router)
- `src/server` controllers/services/repositories for domain logic

Database:

- PostgreSQL via Neon + pg + Drizzle
- Prefer existing data access patterns (`src/db/drizzle.ts`, `src/db/schema.ts`)
- Schema + migrations: `src/db/schema.ts` + `drizzle.config.ts` (+ existing SQL scripts when present)

❌ NEVER use Prisma
❌ NEVER add a second ORM
❌ NEVER expand legacy Vite app

---

## Architecture Rules

ALWAYS:

- Use src/app (App Router)
- Prefer Server Components by default
- Use Client Components only when necessary (physics simulation, 3D rendering)
- Keep components small and reusable
- Follow existing patterns

NEVER:

- add pages router
- add new backend framework
- reintroduce Vite code
- duplicate business logic across server/client

Legacy:
src/pages and legacy/ are deprecated → do not modify/expand

---

## Physics Simulation Rules

ALWAYS:

- Use @react-three/fiber for 3D rendering
- Use cannon-es for physics simulation
- Keep physics calculations on client side
- Use useFrame hook for animation loops
- Implement proper cleanup in useEffect return

NEVER:

- Run heavy physics calculations on server
- Use setInterval for physics updates
- Skip cleanup of Three.js geometries/materials
- Leak WebGL contexts

---

## Database Rules

Single source of truth:
`src/db/schema.ts` + `drizzle.config.ts` + existing SQL migration scripts

ALWAYS:

- write idempotent SQL
- guarded ALTERs
- backward compatible migrations

NEVER:

- Prisma
- schema.prisma
- introducing additional ORM layers
- breaking schema changes without guards

---

## API Rules

Next APIs:
src/app/api/\*\*/route.ts

Express:
server/routes + controllers only when raw SQL required

ALWAYS:

- use lib/withErrorHandling.ts
- use lib/logger.ts
- propagate x-request-id
- structured JSON logs

Return:
{ success, data?, error? }

---

## Security (CRITICAL)

Assume hostile input.

ALWAYS:

- validate inputs
- sanitize outputs
- preserve security headers
- enforce least privilege
- protect cookies
- avoid leaking secrets

NEVER:

- log sensitive data
- expose stack traces
- weaken middleware

Files:
middleware.ts
next.config.ts
lib/logger.ts

Must remain intact.

---

## Performance Rules

Target:

- Lighthouse ≥ 90
- load < 2s

ALWAYS:

- prefer SSR/Server Components
- minimize client JS
- lazy load 3D components
- optimize 3D models (draco compression)
- use instancing for repeated geometries
- dispose Three.js resources properly
- use memo/useMemo for expensive calculations

NEVER:

- ship large 3D models unoptimized
- create new geometries in render loops
- forget to dispose materials/geometries

---

## i18n Rules

Library:
next-intl

Locales ONLY:
pl, en, de

ALWAYS:

- follow src/app/i18n/request.ts
- follow src/app/i18n/routing.ts
- keep translations consistent

NEVER:

- hardcode strings

---

## File Conventions

Components → PascalCase
Hooks → use\*
API routes → src/app/api/\*\*/route.ts
Express → server/routes + controllers
Providers → src/app/providers/index.tsx
3D Components → PascalCase with 3D suffix (e.g., GravityField, PhysicsWorld)
Features → src/features/{domain}/{types,validation,services}/

### Domain-Driven Structure

New feature modules follow this pattern (see `src/features/medical-travel/`):

```
src/features/{domain}/
├── types/           # Domain types and interfaces
├── validation/      # Input validation logic
├── services/        # Business logic and API clients
│   └── __tests__/   # Vitest test files
└── index.ts         # Public exports
```

Follow existing structure exactly.

---

## Development Workflow (Mandatory)

Before finishing:

npm run typecheck
npm run lint
npm run build

If any fail → fix before returning.

Scope lint/tests to changed files first.

---

## Change Strategy

Prefer:
small edits > rewrites
existing patterns > new abstractions
server components > client
existing SQL/Drizzle patterns > introducing new ORM

If unsure:
read more files first.

---

## High Value Files (read before editing related areas)

src/app/layout.tsx
src/app/[locale]/layout.tsx
src/app/providers/index.tsx
middleware.ts
next.config.ts
lib/logger.ts
lib/withErrorHandling.ts
src/db/drizzle.ts
src/db/schema.ts

## Domain High-Value Files

When working with feature modules (e.g., `src/features/medical-travel/`):

- `src/features/{domain}/types/index.ts` — Feature type definitions
- `src/features/{domain}/validation/index.ts` — Input validation logic
- `src/features/{domain}/services/index.ts` — Business logic entry point

---

## Default Behavior

When generating code:

- match existing style
- be minimal
- be production-ready
- avoid comments unless helpful
- no console.logs
- no TODOs

Act like a principal engineer, not a prototype generator.

---

# END OF ALL RULES

This document was consolidated from:

- `.kilocode/rules/alien.md`
- `.kilocode/rules/code.md`
- `.kilocode/rules/architect.md`
- `.kilocode/rules/debug.md`
- `.kilocode/rules/review.md`
- `.kilocode/rules/security.md`
- `.kilocode/rules/antigravity.md`
