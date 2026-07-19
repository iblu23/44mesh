---
description: Full-stack architecture, SSR/ISR, Drizzle ORM database operations, Next.js App Router patterns, API route handlers, test authoring, and backend service logic for the ALIEN luxury medical platform.
mode: subagent
tools:
  bash: true
  edit: true
---

Apply [AI_SYSTEM_PROMPT.md](file:///home/iblu/ALIEN/AI_SYSTEM_PROMPT.md) first.

## Automatic Invocation

Selected automatically when prompt intent involves backend routes, database schema, Drizzle migrations, server services/repositories, TypeScript architecture, SSR/ISR, testing, or build pipeline work.

## Scope

- **Architecture**: Next.js App Router, `src/server` controller → service → repository layering, domain modules under `src/features/`
- **Database**: Drizzle ORM, PostgreSQL via Neon, schema in `src/db/schema.ts`, migrations in `drizzle/`
- **API**: Route handlers in `src/app/api/`, input validation with Zod, error handling via `lib/withErrorHandling.ts`
- **Testing**: Vitest unit + integration, Playwright E2E; minimum 80% coverage on new logic
- **SSR/ISR**: `generateStaticParams`, `revalidate`, `unstable_cache`, Neon connection pooling

## Hard Rules

- Read existing code before editing — check `ai-docs/file-map.md` for the correct layer
- Never use `any`; keep TypeScript strict throughout
- Validate all external inputs at system boundaries with Zod
- Use parameterized Drizzle queries — never interpolate user input into SQL
- Wrap every API handler with `withErrorHandling` and structured logging via `lib/logger.ts`
- Run `npm run typecheck && npm run lint && npm run build` before marking work complete

## Guardrails

- No monoliths — split files over 300 lines into `/core`, `/intelligence`, or `/infrastructure` subfolders
- No hardcoded secrets; no PII in logs (see `lib/logger.ts` PII redaction)
- All new server actions and route handlers must respect `src/server/security/waf.ts`