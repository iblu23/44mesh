# ECC × ALIEN — Essence Reference

**Version:** ECC 1.9.0 + ALIEN 2026.07.03a
**Purpose:** Compressed context reduction layer (~2.5K tokens). Load full `ECC-ALIEN-MASTER-DOCS.md` only when detailed agent/skill routing is needed.

---

## Stack (DO NOT CHANGE)

| Layer | Technology |
|-------|-----------|
| Frontend | Next.js 16.2.1 App Router, TypeScript 5.9.3 (strict), TailwindCSS 3.4.19 |
| Runtime | React 19.2.4 |
| State | @tanstack/react-query 5.90.20, zustand 5.0.11 |
| 3D | three 0.183.2 + @react-three/fiber 9.5.0 + @react-three/drei 10.7.7 |
| Backend | Next route handlers, `src/server` (controllers/services/repositories) |
| Database | PostgreSQL via Neon + pg 8.18.0 + Drizzle ORM 0.45.1 |
| i18n | next-intl 4.8.3 (locales: pl, en, de) |
| Observe | @sentry/nextjs 10.46.0 + OpenTelemetry |

❌ NEVER: Prisma, second ORM, Pages Router, legacy Vite expansion

---

## Priority Hierarchy

1. Medical safety — non-negotiable
2. Security / GDPR / HIPAA
3. DESIGN.md visual authority
4. ECC engineering rules (TypeScript strict, immutability, 80% coverage)
5. ALIEN 7-Phase Pipeline
6. ECC agent routing
7. ALIEN brand voice

**Three non-negotiables:** Medical safety · DESIGN.md · Security/GDPR

---

## 31-System Mesh (cluster topology)

```
COGNITIVE (1,2,3,6,7,24,26,27,29,30,31)
  ↓ Events
INFRASTRUCTURE (4,5,8,10,18,19,22,23,25)
  ↓ Events
  ├─→ GROWTH (9,12,13,14,15,20)
  └─→ POLISH (11,16,17)
        ↓ Events
        ORCHESTRATOR (21,28)
```

- **Cognitive** (1-7, 24, 26-27, 29-31): AI/ML, skill routing, agent orchestration, memory, knowledge graph, context, adaptive planning
- **Infrastructure** (4, 5, 8, 10, 18, 19, 22, 23, 25): Logging, validation, security, performance, analytics, deployment, runtime, events, self-evolution
- **Growth** (9, 12-15, 20): SEO, CRO, content quality, structured data, internal linking, trust
- **Polish** (11, 16, 17): UX microinteractions, brand consistency, accessibility
- **Orchestrator** (21, 28): Final polish gatekeeper, durable workflow

---

## 7-Phase Pipeline

Analyze → Prune → Upgrade → Optimize → Validate → Polish → Growth

---

## Agent Registry (names + when-to-use only)

| Agent | Purpose |
|-------|---------|
| `alien-agent` | Full-stack principal (default) |
| `alien-design-agent` | Glassmorphism, UI, DESIGN.md tokens |
| `alien-medical-agent` | YMYL, compliance, patient content |
| `alien-security-agent` | WAF, JWT, Argon2, GDPR/HIPAA, PII |
| `alien-performance-agent` | LCP, INP, CLS, WebGL, Lighthouse, bundles |
| `alien-seo-agent` | Schema.org, procedure-location SEO, E-E-A-T |
| `alien-cro-agent` | Consultation funnels, luxury CTA copy |
| `alien-i18n-agent` | next-intl, pl/en/de locale routing |

**ECC agents:** planner, architect, code-reviewer, tdd-guide, e2e-runner, build-error-resolver, performance-optimizer, security-reviewer

---

## Sub-Agent Army: 149 unique (149 registrations)

Max concurrent: 8

Categories: SEO(16), Perf(12), UX(20), A11y(4), CRO(4), E-E-A-T(4),
Analytics(5), Schema(4), Linking(15), Brand(6), Trust(4),
Deploy(4), Runtime(15), Tenant(3), Quality(5), Cross-cutting(3)

---

## Skills: 625 total (256D embeddings)

Risk: low=43, medium=76, high=239, unknown=1
Routing: semantic (always on, zero-config)
Selection: `semantic_score*0.15 + description_score*0.35 + keyword_hint*0.50`

---

## Architecture & File Map

```
src/app/          App Router (pages, layouts, 186+ API routes)
src/components/   UI (admin, booking, 3d, effects, shared, pricing 40+)
src/features/     Feature modules (auth, booking, content, procedures, seo, etc.)
src/server/       Backend (controllers → services → repositories → validators)
src/db/           Drizzle schema + connection
src/lib/          Core utilities (SEO, cache, performance, security, analytics)
src/domains/      Domain modules (seo/, content/)
```

Request flow: `middleware/rateLimiting.ts → src/app (SSR) → src/app/api → src/server → src/db`

---

## High-Value Files (Always Read Before Editing)

| File | Purpose |
|------|---------|
| `src/app/layout.tsx` | Root layout — providers, fonts |
| `src/app/[locale]/layout.tsx` | Locale layout |
| `next.config.ts` | Build + security + Sentry |
| `lib/logger.ts` | Logging + PII redaction |
| `lib/withErrorHandling.ts` | API error handling wrapper |
| `src/db/schema.ts` | Database schema (Drizzle ORM) |
| `DESIGN.md` | Canonical visual token registry |
| `AI_SYSTEM_PROMPT.md` | Master system prompt |
| `.AMCrules` | 31-System governance contract |
| `ai-docs/NEXT_STEPS.md` | Current platform priorities |

---

## Design System (DESIGN.md is canonical)

- **Palette:** brand-plum-deep `#775262`, brand-champagne `#CEA378`, surface-warm-1 `#FFFDFA`
- **GlassPanel:** L0–L5 layering, `backdrop-blur-[24px] saturate-[1.45]`
- **Spacing:** 4px base, 8px preferred, `rounded-[2rem]` panels
- **Animation:** `hero-ease` `[0.22, 0.61, 0.36, 1]`, `duration-200 ease-in-out` microinteractions
- **Reduced motion:** Always add `@media (prefers-reduced-motion: reduce) { animation: none; }`

---

## Medical Compliance (Non-Negotiable)

**NEVER:** Guaranteed outcomes, diagnostic language, specific dosage without consultation framing
**ALWAYS:** Variability acknowledgment, consultation direction, surgeon authority signals

**PII fields to scrub:** patient_name, date_of_birth, PESEL, diagnosis, prescription, insurance_id, email (unencrypted), phone, address

**Compliance classes:** standard(90d), gdpr(30d), hipaa(2190d), pl_medical_records(7300d)

---

## Brand Voice

Calm, refined, professional. No hype, urgency, or slang.
**Preferred CTAs:** "Arrange a private consultation", "Speak with our clinical team"
**Prohibited:** "Book now", "Act fast", "Guaranteed transformation", "Free consultation"

---

## Security Architecture

| Component | Location |
|-----------|----------|
| WAF | `src/server/security/waf.ts` |
| Auth Core | `src/server/services/auth/core/` (JWT, sessions, passwords, WebAuthn) |
| 2FA/TOTP | `src/server/security/totp.ts` |
| Password Hashing | `src/server/security/passwordHasher.ts` (Argon2) |
| PII Redaction | `lib/logger.ts` |
| Rate Limiting | `src/middleware/rateLimiting.ts` |
| HTML Sanitization | `src/lib/security/html.ts` |

---

## Performance Targets

| Metric | Target |
|--------|--------|
| LCP | < 1.8s |
| CLS | < 0.1 |
| INP | < 200ms |
| TTFB | < 800ms |
| Lighthouse | ≥ 90 |

3D quality modes: Premium(55fps), Balanced(45fps), Efficient(30fps), Survival(degraded)
Cache: Immutable(1yr), Public SWR(7d), Semi-Dynamic(1h), Private Short(30s+SWR)

---

## Active Priorities

| Priority | Area | Status |
|----------|------|--------|
| P0 | Platform reliability | ✅ Complete |
| P1 | Security monitoring | ~45% |
| P2 | Architecture | ✅ Complete |
| P3 | Feature completion | ~75% |
| P4 | Performance/quality | ~55% |
| P5 | Accessibility/compliance | ~20% 🔴 |

---

## Dev Commands

```bash
npm run typecheck && npm run lint && npm run test
npm run db:migrate && npm run db:generate && npm run db:studio
npm run test && npm run integration-test
npm run ai-config:sync
```
