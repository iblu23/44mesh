# ALIEN Canonical Rules — Single Source of Truth

**Version:** 2026.07.04
**Purpose:** Single canonical rules file referenced by all IDE adapters.
Adapters (`.windsurfrules`, `.github/copilot-instructions.md`, `AGENTS.md`,
`.devin/rules/`) reference this file instead of embedding duplicate content.

---

## Stack (DO NOT CHANGE)

| Layer    | Technology |
|----------|-----------|
| Frontend | Next.js 16.2.1 App Router, TypeScript 5.9.3 (strict), TailwindCSS 3.4.19 |
| Runtime  | React 19.2.4 |
| State    | @tanstack/react-query 5.90.20, zustand 5.0.11, Context |
| 3D       | three 0.183.2 + @react-three/fiber 9.5.0 + @react-three/drei 10.7.7 |
| Backend  | Next route handlers (App Router), `src/server` (controllers/services/repositories) |
| Database | PostgreSQL via Neon + pg 8.18.0 + Drizzle ORM 0.45.1 |
| i18n     | next-intl 4.8.3 (locales: pl, en, de) |
| Observe  | @sentry/nextjs 10.46.0 + OpenTelemetry |

---

## Architecture Rules

- App Router only (`src/app`) — no Pages Router
- Server Components by default; Client Components only when necessary
- Small components, reusable hooks/services
- Follow existing patterns exactly
- Files > 300 lines: split into `/core`, `/intelligence`, `/infrastructure`

---

## Database Rules

- Source of truth: `src/db/schema.ts` + `drizzle.config.ts`
- Idempotent SQL, guarded ALTERs
- Backward compatible migrations only
- Never use Prisma or additional ORM layers

---

## API Rules

- Next APIs: `src/app/api/**/route.ts`
- Use `lib/withErrorHandling.ts`
- Use `lib/logger.ts`
- Propagate `x-request-id`
- Return `{ success, data?, error? }`

---

## Security (CRITICAL)

- Assume hostile input — validate all inputs, sanitize all outputs
- Redact PII in logs
- Preserve security headers in `middleware.ts`
- Enforce least privilege, protect cookies
- Follow GDPR/HIPAA rules
- Never log sensitive data or expose stack traces

---

## Performance

- Lighthouse ≥ 90, load < 2s
- LCP < 1.8s, CLS < 0.1, INP < 200ms, TTFB < 800ms
- Minimize client JS bundles
- Lazy load heavy components (3D, charts)
- Use SSR/ISR and caching

---

## i18n

- next-intl, locales: pl, en, de
- Follow `src/app/i18n/request.ts` and `src/app/i18n/routing.ts`
- Never hardcode user-facing strings

---

## Theme

- Source: `src/data/themePresets.ts`
- Safari-safe: `rgba(var(--token-rgb), alpha)`
- Bump `THEME_STORAGE_VERSION` on schema changes
- `DESIGN.md` is canonical for visual tokens

---

## 31-System Mesh

- Always-on, semantic routing (no trigger phrase required)
- 8–12 parallel agents mandatory on every prompt (max 12 concurrent, dispatched in waves via `ALIEN_WAVE_SIZE`; set `ALIEN_WAVE_SIZE=0` for legacy all-at-once)
- 7-Phase Pipeline: Analyze → Prune → Upgrade → Optimize → Validate → Polish → Growth
- Pre-computation: progressive 2-wave context reduction (ECC essence + KG extracts + shards + indexed) per `ai-config/docs/CONTEXT_REDUCTION_MASTER_PLAN.md`
- Probe: run `ALIEN.py --task` on every prompt
- Task summary: emit at end of every turn
- Cluster topology: Cognitive → Infrastructure → {Growth, Polish} → Orchestrator

---

## Code Standards

- TypeScript strict, never use `any`
- Descriptive naming, explicit types
- Proper error handling, no silent failures
- No console.logs in production
- No dead code, no TODOs, no partial work
- Components: PascalCase | Hooks: use* | API routes: `src/app/api/**/route.ts`

---

## Medical Compliance

- No guarantees, no diagnosis, acknowledge variability
- Consultation-led treatment guidance
- WCAG AAA on forms, consent, pricing, trust panels
- Contrast ≥ 7:1 on consultation surfaces
- Visible focus, keyboard reachability, reduced-motion parity

---

## Non-Negotiables

Medical safety · DESIGN.md · Security/GDPR

**NEVER:** Prisma, second ORM, Pages Router, legacy Vite expansion

---

## Development Workflow

Before finishing:
```bash
npm run typecheck && npm run lint && npm run build
```

After rule/policy edits:
```bash
npm run ai-config:sync
```
