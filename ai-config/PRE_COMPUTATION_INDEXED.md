# Pre-Computation Index

**Purpose:** Single indexed file with section anchors. Read only relevant
sections based on task type using `read_file` with `offset`/`limit`.

**Usage:** Use the task-type table below to determine which sections to read.

| Task Type | Sections to Read | Est. Lines |
|-----------|-----------------|------------|
| bugfix | STACK, MESH, ARCH, FILEMAP, NEXT | ~300 |
| feature | STACK, MESH, ARCH, ROADMAP, NEXT | ~300 |
| security | STACK, MESH, SECURITY, NEXT | ~200 |
| design | STACK, MESH, DESIGN, FILEMAP | ~250 |
| default | STACK, MESH, ARCH, NEXT | ~250 |

---

## [STACK] Stack Constraints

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

NEVER: Prisma, second ORM, Pages Router, legacy Vite expansion

---

## [MESH] 41-System Mesh

```
COGNITIVE (1,2,3,6,7,24,26,27,29,30,31)
  ↓ Events
INFRASTRUCTURE (4,5,8,10,18,19,22,23,25)
  ↓ Events
  ├─→ GROWTH (9,12,13,14,15,20)
  └─→ POLISH (11,16,17)
        ↓ Events
        ORCHESTRATOR (21,28)
              ↓ Events
              HERMES ENHANCEMENT (32,33,34,35,36,37)
                    ↓ Events
                    CRAWLER CAPABILITY WAVE (38,39,40,41)
```

- **Cognitive** (1-7, 24, 26-27, 29-31): AI/ML, skill routing, agent orchestration, memory, knowledge graph, context, adaptive planning
- **Infrastructure** (4, 5, 8, 10, 18, 19, 22, 23, 25): Logging, validation, security, performance, analytics, deployment, runtime, events, self-evolution
- **Growth** (9, 12-15, 20): SEO, CRO, content quality, structured data, internal linking, trust
- **Polish** (11, 16, 17): UX microinteractions, brand consistency, accessibility
- **Orchestrator** (21, 28): Final polish gatekeeper, durable workflow
- **Hermes Enhancement** (32-37): Skill evolution, persistent memory v2, plugin system, MCP integration, cron scheduler, messaging gateway
- **Crawler Capability Wave** (38-41): Web crawl engine, deep crawl traversal, content extraction intelligence, crawl source intelligence (ported from crawl4AI)

**7-Phase Pipeline:** Analyze → Prune → Upgrade → Optimize → Validate → Polish → Growth

**8–12 parallel agents mandatory** on every prompt (max 12 concurrent, dispatched in waves via `ALIEN_WAVE_SIZE`).

**Priority Hierarchy:** Medical safety > Security/GDPR > DESIGN.md > ECC engineering > 7-Phase Pipeline > agent routing > brand voice

---

## [ARCH] Architecture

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

API routes return `{ success, data?, error? }` and use `lib/withErrorHandling.ts`.

---

## [FILEMAP] File Map

| Directory | Purpose |
|-----------|---------|
| `src/app/` | App Router pages, layouts, API routes |
| `src/components/` | UI components (admin, booking, 3d, effects, shared, pricing) |
| `src/features/` | Feature modules (auth, booking, content, procedures, seo) |
| `src/server/` | Backend (controllers → services → repositories → validators) |
| `src/db/` | Drizzle schema + connection |
| `src/lib/` | Core utilities (SEO, cache, performance, security, analytics) |
| `src/config/` | Configuration (branding, API versions, SEO, tenant) |
| `src/design-system/` | Design tokens, primitives, components |
| `runtime/` | Python orchestrator runtime (agents, cache, cognition, memory) |
| `alien-context/` | Sharded context system (shards + summaries) |

**High-value files:** `src/app/layout.tsx`, `src/app/[locale]/layout.tsx`, `next.config.ts`, `lib/logger.ts`, `lib/withErrorHandling.ts`, `src/db/schema.ts`, `DESIGN.md`, `AI_SYSTEM_PROMPT.md`

---

## [ROADMAP] Roadmap

| Priority | Area | Status |
|----------|------|--------|
| P0 | Platform reliability | ✅ Complete |
| P1 | Security monitoring | ~45% |
| P2 | Architecture | ✅ Complete |
| P3 | Feature completion | ~75% |
| P4 | Performance/quality | ~55% |
| P5 | Accessibility/compliance | ~20% 🔴 |

Dependency chain: P0→P1→P2→P3→P4 | P5 runs in parallel

---

## [NEXT] Next Steps

- P1 Security monitoring: WAF tuning, rate limit hardening, audit log review
- P3 Feature completion: remaining booking flow, admin panel features
- P4 Performance: Lighthouse ≥ 90 on all key pages, bundle optimization
- P5 Accessibility: WCAG AAA audit on consultation/pricing surfaces

**Scope control:** Check `ai-docs/NEXT_STEPS.md` before starting any new work to prevent scope creep.

---

## [SECURITY] Security Architecture

| Component | Location |
|-----------|----------|
| WAF | `src/server/security/waf.ts` |
| Auth Core | `src/server/services/auth/core/` (JWT, sessions, passwords, WebAuthn) |
| 2FA/TOTP | `src/server/security/totp.ts` |
| Password Hashing | `src/server/security/passwordHasher.ts` (Argon2) |
| PII Redaction | `lib/logger.ts` |
| Rate Limiting | `src/middleware/rateLimiting.ts` |
| HTML Sanitization | `src/lib/security/html.ts` |

**PII fields to scrub:** patient_name, date_of_birth, PESEL, diagnosis, prescription, insurance_id, email (unencrypted), phone, address

**Compliance classes:** standard(90d), gdpr(30d), hipaa(2190d), pl_medical_records(7300d)

---

## [SEO] SEO Infrastructure

- Location-procedure intersection pages for local SEO
- Country market satellite pages (international SEO)
- Schema.org: MedicalProcedure, FAQPage, LocalBusiness, speakable
- SEO Sentinel: `src/config/seoSentinelProfiles.ts` (profiles: procedures, staff, news, local-seo, patient-content)
- Internal linking graph: directed weighted, PageRank, orphan adoption, cannibalization detection

---

## [DESIGN] Design System

**Source:** `DESIGN.md` is canonical.

- **Palette:** brand-plum-deep `#775262`, brand-champagne `#CEA378`, surface-warm-1 `#FFFDFA`
- **GlassPanel:** L0–L5 layering, `backdrop-blur-[24px] saturate-[1.45]`
- **Spacing:** 4px base, 8px preferred, `rounded-[2rem]` panels
- **Animation:** `hero-ease` `[0.22, 0.61, 0.36, 1]`, `duration-200 ease-in-out` microinteractions
- **Reduced motion:** Always add `@media (prefers-reduced-motion: reduce) { animation: none; }`
- **Accessibility:** WCAG AAA, contrast ≥ 7:1 on consultation surfaces, visible focus, keyboard reachability
