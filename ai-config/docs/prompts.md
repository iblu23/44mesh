# Prompts for Future AI Agents

## Safe Perf Pass

"Find 3 low-risk performance improvements in this codebase that do not change visuals or business behavior. Prioritize bundle size, render-path cost, and lazy-loading boundaries. Implement minimal diffs and run typecheck/lint/build."

## API Change Prompt

"Add a new endpoint in `src/app/api/<domain>/route.ts` following existing response envelope, auth helper usage, and request-id logging patterns. Use `src/server/validators/` for input validation and `src/server/repositories/` for data access. Keep SQL-safe and backward compatible."

## UI Refactor Prompt

"Refactor this component for readability with identical UI output and interactions. Keep Tailwind classes and animation semantics unchanged. Avoid new dependencies."

## Regression Validation Prompt

"Run targeted tests for changed files first, then run full `npm run typecheck`, `npm run lint`, `npm run build`. Report only introduced issues and exact file paths."

## Rules Sync Prompt

"Audit `.github/copilot-instructions.md`, `ai-docs/agent-rules.md`, and `.claude/agents/ALIEN AGENT.agent.md` for contradictions. Update minimally to one consistent policy set, then run `npm run rules:check` and report drift status."

## AI Docs Refresh Prompt

"Compare `src/app/api/**/route.ts` and key architecture folders against `ai-docs/*`. Update only stale entries (domains, flows, file map) without changing project policy intent. Keep wording concise and operational."

## Domain Module Creation Prompt

"Create a new domain module under `src/domains/<domain>/` with types, validation (Zod), services, API handlers, and components. Follow the existing pattern from `src/domains/booking/`. Register exports in `src/domains/index.ts`."

## Server Layer Addition Prompt

"Add new server-side logic under `src/server/` following the existing pattern: controller in `controllers/`, service in `services/`, repository in `repositories/`, validator in `validators/`. Use Drizzle ORM for database access via `src/db/drizzle.ts`."
