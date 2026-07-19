# Agent Rules: ALIEN Platform

**Single source of truth for all agent behavior on the ALIEN luxury medical platform.**

**Version:** 2026-03-30

---

## Quick Start (TL;DR)

For ANY task, follow this workflow:

1. **Read ai-docs first** (5-10 min) → reduces code scanning by ~80%
2. **Check mode-specific rules** if needed (`.kilocode/rules/{mode}.md`)
3. **Make minimal changes** following the standards below
4. **Verify** → `npm run typecheck && npm run lint && npm run build`

---

## Mandatory Reading Order

**ALWAYS read these files in order BEFORE exploring code:**

| Priority | File                      | Purpose                                         |
| -------- | ------------------------- | ----------------------------------------------- |
| 1        | `ai-docs/architecture.md` | System architecture overview                    |
| 2        | `ai-docs/file-map.md`     | File locations and purposes                     |
| 3        | `ai-docs/dependencies.md` | Key dependencies and why chosen                 |
| 4        | `ai-docs/api-map.md`      | API endpoints and data flow                     |
| 5        | `ai-docs/components.md`   | Component hierarchy                             |
| 6        | `ai-docs/flows.md`        | Critical workflows                              |
| 7        | `ai-docs/roadmap.md`      | Comprehensive context (READ THIS FOR NEW TASKS) |
| 8        | `ai-docs/NEXT_STEPS.md`   | Current priorities and action items             |

**Skip scanning code** unless:

- Information is missing from ai-docs
- ai-docs are outdated from recent changes
- You need specific implementation details

---

## Stack (DO NOT CHANGE)

| Layer    | Technology                                                                       |
| -------- | -------------------------------------------------------------------------------- |
| Frontend | Next.js 16.2.1 App Router, TypeScript 5.9.3 (strict), TailwindCSS 3.4.19         |
| Runtime  | React 19.2.4                                                                     |
| State    | @tanstack/react-query 5.90.20, zustand 5.0.11, Context                           |
| 3D       | three 0.183.2 + @react-three/fiber 9.5.0 + @react-three/drei 10.7.7              |
| Backend  | Next route handlers (App Router), `src/server` controllers/services/repositories |
| Database | PostgreSQL via Neon + pg 8.18.0 + Drizzle ORM 0.45.1                             |
| i18n     | next-intl 4.8.3 (locales: pl, en, de)                                            |
| Observe  | @sentry/nextjs 10.46.0 + OpenTelemetry                                           |

**NEVER**: Prisma, new ORMs, legacy Vite app, Pages Router

**Note**: Express is used only for legacy raw SQL routes - prefer Next.js route handlers for all new APIs.

---

## Architecture Rules

- **Use `src/app`** (App Router) exclusively
- **Prefer Server Components** by default
- **Client Components only** when necessary (interactivity, hooks, browser APIs)
- **`src/pages`** and **`legacy/`** are deprecated — never modify or expand
- **Keep components small** and reusable
- **Follow existing patterns**

---

## High-Value Files

Read these BEFORE editing related areas:

| File                          | Purpose                   |
| ----------------------------- | ------------------------- |
| `src/app/layout.tsx`          | Root layout               |
| `src/app/[locale]/layout.tsx` | Locale layout             |
| `src/app/providers/index.tsx` | Providers                 |
| `next.config.ts`              | Build + security + Sentry |
| `lib/logger.ts`               | Logging + PII redaction   |
| `lib/withErrorHandling.ts`    | Error handling            |
| `src/db/drizzle.ts`           | DB connection             |
| `src/db/schema.ts`            | DB schema                 |

### Domain High-Value Files

| File                                         | Purpose                    |
| -------------------------------------------- | -------------------------- |
| `src/features/{feature}/types/index.ts`      | Feature type definitions   |
| `src/features/{feature}/validation/index.ts` | Input validation logic     |
| `src/features/{feature}/services/index.ts`   | Business logic entry point |

### Security High-Value Files

| File                                    | Purpose                 |
| --------------------------------------- | ----------------------- |
| `src/server/security/waf.ts`            | WAF implementation      |
| `src/server/security/totp.ts`           | 2FA authentication      |
| `src/server/security/passwordHasher.ts` | Password security       |
| `src/server/security/encryption.ts`     | Data encryption         |
| `src/server/security/passwordPolicy.ts` | Password policy engine  |
| `src/server/security/auditSanitizer.ts` | Audit log PII redaction |

---

## Mode-Specific Rules

| Mode         | Rules File                       | When to Use                              |
| ------------ | -------------------------------- | ---------------------------------------- |
| Code         | `.kilocode/rules/code.md`        | Feature development, bug fixes           |
| Architect    | `.kilocode/rules/architect.md`   | Planning, design, architecture proposals |
| Debug        | `.kilocode/rules/debug.md`       | Bug investigation and fixing             |
| Review       | `.kilocode/rules/review.md`      | Code review, analysis                    |
| Security     | `.kilocode/rules/security.md`    | Security hardening, vulnerability fixes  |
| Design       | `.kilocode/rules/design.md`      | Glassmorphism, UI components, theme      |
| Performance  | `.kilocode/rules/performance.md` | LCP, INP, FPS, bundle size, caching      |
| Ask          | —                                | Explanations, questions                  |
| Orchestrator | —                                | Complex multi-step tasks                 |
| DevOps       | —                                | Build/deploy, CI/CD                      |

---

## Development Workflow (MANDATORY)

### Before Any Change

1. Read ai-docs files relevant to your task
2. Identify affected high-value files
3. Plan the smallest safe change
4. Make minimal, incremental edits

### Before Finishing

```bash
npm run typecheck && npm run lint && npm run build
```

**If any fail → fix before returning.**

### Verification Checklist

- [ ] Build succeeds
- [ ] Tests pass (if applicable)
- [ ] Types pass (`npm run typecheck`)
- [ ] Lint passes (`npm run lint`)
- [ ] No regressions introduced

---

## Code Standards

- **TypeScript strict** — never use `any`
- **Small components** — reusable, focused
- **Descriptive naming** — clear intent
- **Explicit types** — no implicit any
- **Proper error handling** — no silent failures
- **No console.logs** in production
- **No TODOs** or partial work

---

## API Standards

Next APIs: `src/app/api/**/route.ts`

**Always:**

- Use `lib/withErrorHandling.ts`
- Use `lib/logger.ts`
- Propagate `x-request-id`
- Return `{ success, data?, error? }`

**API Pattern:**

1. Request → `src/app/api/[domain]/route.ts`
2. Validation → `src/server/validators/[domain].ts`
3. Controller → `src/server/controllers/[domain]Controller.ts`
4. Service → `src/server/services/[domain]Service.ts`
5. Repository → `src/server/repositories/[domain]Repository.ts`

---

## Security (CRITICAL)

**See also:** [Security Remediation Guide](SECURITY_REMEDIATION_GUIDE.md) - Current vulnerabilities and fixes

Assume hostile input always.

### Core Requirements

- Validate all inputs
- Sanitize all outputs
- Redact PII in logs
- Preserve security headers in `middleware.ts`
- Enforce least privilege
- Follow GDPR/PII rules
- Never expose secrets

### Security Architecture

| Component         | Location                                         | Purpose                                   |
| ----------------- | ------------------------------------------------ | ----------------------------------------- |
| WAF               | `src/server/security/waf.ts`                     | SQLi/XSS/LFI protection, anomaly scoring  |
| Password Policy   | `src/server/security/passwordPolicy.ts`          | NIST SP 800-63B compliance, HIBP checking |
| Audit Sanitizer   | `src/server/security/auditSanitizer.ts`          | PII redaction in audit logs               |
| Authentication    | `src/server/services/auth/core/`                 | JWT-based auth, RBAC                      |
| 2FA/TOTP          | `src/server/security/totp.ts`                    | Two-factor authentication                 |
| Password Security | `src/server/security/passwordHasher.ts`          | Argon2/Bcrypt hashing                     |
| Encryption        | `src/server/security/encryption.ts`              | Data encryption                           |
| PII Redaction     | `lib/logger.ts`                                  | Log sanitization                          |
| Event Aggregator  | `src/server/security/securityEventAggregator.ts` | Security event aggregation                |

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

### Password Policy (NIST SP 800-63B)

- **Minimum length**: 14 characters (configurable via `AUTH_PASSWORD_MIN_LENGTH`)
- **Character complexity**: Upper, lower, digit, special character required
- **Common password deny-list**: Top 200 most common passwords
- **HaveIBeenPwned check**: k-Anonymity API (configurable via `AUTH_HIBP_CHECK`)
- **Password history**: Reuse prevention (configurable via `AUTH_PASSWORD_HISTORY_DEPTH`)
- **Pattern detection**: Repeating characters and keyboard sequences blocked

### Security Audit (2026-03-05)

- 7 Critical vulnerabilities fixed
- 5 High severity issues addressed
- Full remediation: `ai-docs/SECURITY_REMEDIATION_GUIDE.md`

---

## Performance Targets

- **Lighthouse** ≥ 90
- **LCP** <1.8s (target <1.2s perceived)
- **FPS**: Locked 60fps (floor 45fps)
- **Minimize client JS** bundles
- **Lazy load** heavy components (3D, charts)
- **Use SSR/ISR** and caching
- **4-tier caching**: HTTP, Distributed (Redis/Upstash), Session, Client Memory
- **Quality modes**: Premium (55fps), Balanced (45fps), Efficient (30fps), Survival

---

## Context Optimization

### What to READ (high value)

- ai-docs files (architecture, file-map, dependencies, roadmap)
- High-value files listed above
- Related component/API files

### What to SKIP (low context value)

- Unrelated components
- Large test files (unless debugging)
- Vendor/node_modules
- Legacy directories

### When to Re-scan Code

Only re-scan code when:

1. ai-docs are missing required information
2. Recent changes made docs outdated
3. User explicitly requests deep dive

---

## File Conventions

| Type       | Convention                        | Example                        |
| ---------- | --------------------------------- | ------------------------------ |
| Components | PascalCase                        | `ConsultationPage.tsx`         |
| Hooks      | `use*`                            | `useContactForm.tsx`           |
| API routes | `route.ts`                        | `src/app/api/contact/route.ts` |
| Server     | controllers/services/repositories | `src/server/controllers/*`     |
| Providers  | `index.tsx`                       | `src/app/providers/index.tsx`  |
| Domains    | `src/features/{feature}/**`       | `src/features/medical-travel/` |

### Domain-Driven Structure

New feature modules follow this pattern (see `src/features/medical-travel/`):

```
src/features/{feature}/
├── types/           # Feature types and interfaces
├── validation/      # Input validation logic
├── services/        # Business logic and API clients
│   └── __tests__/   # Vitest test files
├── api/             # API handler functions (optional)
├── components/      # Feature-specific components (optional)
└── index.ts         # Public exports
```

---

## Design System: Glassmorphism

### Color Palette

| Token                  | Hex     | Usage                                    |
| ---------------------- | ------- | ---------------------------------------- |
| `--beige-richest-hex`  | #cea378 | Champagne gold accent, highlights        |
| `--beige-cashmere-hex` | #e4dde2 | Light backgrounds (soft warm white)      |
| `--beige-iris-hex`     | #eae4ec | Secondary backgrounds (light lavender)   |
| `--dark-plum`          | #2e192b | Base text, dark backgrounds (soft plum)  |
| `--glass-violet`       | #8b5cf6 | Purple glass border accent (20% opacity) |

### Transparent Headers

- **Scrolled state**: `bg-transparent backdrop-blur-none shadow-none border border-transparent`
- **Default state**: `bg-transparent backdrop-blur-none border border-transparent`

### GlassPanel Layers (Never Flatten)

All 6 layers must be preserved:

- Layer 0: Ambient glow behind card (`blur-2xl`)
- Layer 1: Purple/gold glow effect
- Layer 2: Gradient border frame
- Layer 3: Main glass panel with backdrop blur
- Layer 4: Inner glass with gradient
- Layer 5: Radial highlights

### Animations

- Use Framer Motion 12.29.2 for scroll-triggered and hover animations
- Always support `prefers-reduced-motion` via `useReducedMotion`
- Never just slow down animations — remove motion entirely when preference is set

See `ai-docs/architecture.md` for full design system details.
**For implementation details**: Read `.agents/skills/alien-design/SKILL.md` before any UI/design work.

---

## Key Platform Features

### Location-Based SEO

- **Dynamic procedure-location pages**: `/zabiegi/{procedure-slug}/{location-slug}`
- **Schema.org markup** with speakable properties for voice search
- **Service area**: 500km GeoCircle around Szczecin (Poland + Germany)
- **Duplicate detection**: SimHash-based fingerprinting
- **AI content generation**: Queue-based job system

### International Patient Pages (Medical Tourism)

- `/plastic-surgery-usa-patients` - American patients
- `/plastic-surgery-uk-patients` - British patients
- `/plastic-surgery-germany-patients` - German patients
- `/international-plastic-surgery-poland` - General international

### Pricing System

- **Price catalog**: Dedicated pricing records for procedures
- **Doctor overrides**: Individual doctor pricing
- **Currency support**: PLN base with EUR, USD, GBP display
- **Exchange rates**: Commercial margins with configurable rounding

---

## Documentation Updates

**Keep ai-docs updated** after:

- Architecture changes
- New routes or APIs
- Dependency changes
- New domain modules

**Sync external rules:**

```bash
npm run rules:sync
npm run rules:check
```

---

## Useful Commands

```bash
# Type checking
npm run typecheck

# Linting
npm run lint

# Build
npm run build

# Run tests
npm test

# E2E tests
npx playwright test

# Rules sync
npm run rules:sync

# Database
npm run db:migrate
npm run db:push
npm run db:generate
```

---

_DEFAULT BEHAVIOR: Match existing style, be minimal, be production-ready, avoid comments unless helpful, no console.logs, no TODOs. Act like a principal engineer, not a prototype generator._
