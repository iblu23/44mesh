# Configuration Migration Guide (Phase 8D)

## Overview

Phase 8D consolidated all configuration sources into a single-source-of-truth architecture. This document describes the before/after state and how to add new configuration values.

## Before/After Summary

| Area | Before | After |
| --- | --- | --- |
| Tenant config | `tenant.config.json` + `config/runtime.json` + `defaults.ts` | `tenant.config.json` (single source) + `defaults.ts` (platform fallbacks) |
| Env vars | `.env.example` + `.env.production.example` + `VITE_*` prefixed vars | `.env.example` (single reference) + `env.ts` Zod schema |
| Env validation | `env.ts` Zod + `startupConfigValidation.ts` manual checks | `env.ts` Zod schema (authoritative) + `startupConfigValidation.ts` production assertions only |
| Build-time config | `tenant.build.ts` raw JSON cast | `tenant.build.ts` Zod `buildTimeSchema.safeParse()` |
| Performance budgets | `defaults.ts` + `performanceBudgets.ts` + `tenant.build.ts` FALLBACK_BUDGETS | `defaults.ts` `DEFAULT_PERFORMANCE.routeBudgets` (single source) |
| SEO config | `src/lib/seoConfig.ts` re-export + `src/features/seo/services/seoConfig.ts` | `src/features/seo/services/seoConfig.ts` (canonical) |
| Feature flags | `src/config/featureFlags.ts` + `tenantFeatureFlagsSchema` | `tenantFeatureFlagsSchema` in tenant config (inline constants for disabled flags) |
| Runtime env | `src/lib/runtimeEnv.ts` (Vite env access) | `src/lib/apiUrl.ts` (Next.js env only) |
| Site URL | `process.env.NEXT_PUBLIC_SITE_URL \|\| process.env.VITE_SITE_URL` | `process.env.NEXT_PUBLIC_SITE_URL` only |

## Deleted Files

- `config/runtime.json` — merged into `src/config/defaults.ts`
- `src/lib/seoConfig.ts` — deprecated re-export, imports migrated to `@/domains/seo/services/seoConfig`
- `src/lib/runtimeEnv.ts` — legacy Vite env access, replaced by `src/lib/apiUrl.ts`
- `src/config/featureFlags.ts` — unused feature flag system, inlined
- `vite.config.ts` — legacy Vite config (App Router only)
- `.env.production.example` — merged into `.env.example`
- `.env.local.save`, `.env.cloudflare.production`, `.env.production.check` — secret-containing files purged

## How to Add a New Configuration Value

### Tenant-specific config (e.g., a new feature flag)

1. Add the field to the Zod schema in `packages/platform-config/src/index.ts`
2. Add it to `tenant.config.json` with the default value
3. Use it via `getTenantConfig()` in server code or serialized props in client code

### Platform-level default (e.g., a new performance budget route)

1. Add the value to `src/config/defaults.ts` in the appropriate constant
2. Reference it from consuming modules via import

### New environment variable

1. Add the variable to the Zod schema in `src/server/config/env.ts`
2. Add it to `.env.example` with documentation and `[REQUIRED]`/`[OPTIONAL]`/`[SECRET]`/`[PUBLIC]` annotation
3. Access it via `getEnv()` from `@/server/config/env` — never use `process.env` directly (enforced by ESLint rule `no-direct-env-access`)

### New tenant feature flag

1. Add the flag to `tenantFeatureFlagsSchema` in `packages/platform-config/src/index.ts`
2. Add it to `tenant.config.json` under `features`
3. Add it to `PLAN_FEATURE_LIMITS` in `src/config/defaults.ts` if plan-gated
4. Use it via `isFeatureEnabled()` from the tenant config

## Configuration Architecture

```
tenant.config.json
    │
    ├── getBuildTimeTenantConfig()  →  buildTimeSchema.safeParse()  →  next.config.ts
    │
    ├── getTenantConfig()           →  tenantConfigSchema.safeParse() →  server runtime
    │
    └── Client runtime              →  serialized props from Server Components

src/server/config/env.ts (Zod schema)
    │
    ├── validateEnv()  →  called once at startup (instrumentation.ts)
    ├── getEnv()       →  accessed by server code
    └── startupConfigValidation.ts  →  production assertions only

src/config/defaults.ts (platform fallbacks)
    │
    ├── DEFAULT_PERFORMANCE  →  route budgets, image sizes, cache policy
    ├── PLAN_FEATURE_LIMITS  →  per-plan feature gates
    └── PLATFORM_DEFAULTS    →  mesh, locales, currency, security
```

## ESLint Enforcement

- `no-direct-env-access` — disallows `process.env.*` outside `env.ts`, `instrumentation.ts`, `next.config.ts` (currently `warn`, will be `error` after all violations are migrated)
- `no-alien-literals` — disallows hardcoded clinic-specific values
- `no-direct-db-in-routes` — disallows direct DB access in API routes
- `no-service-db-import` — enforces service layer boundaries
- `no-service-http-import` — prevents HTTP imports in service layer

## Config Integrity Test

`src/config/__tests__/config-integrity.test.ts` validates:
1. `tenant.config.json` passes `tenantConfigSchema.parse()`
2. No deprecated fields remain (`branding.themePresetId`, `branding.customColors`, `branding.fonts`, `contact.socialLinks`)
3. No unknown keys in `tenant.config.json`
4. `getBuildTimeTenantConfig()` returns valid partial config
5. No `VITE_` prefixed env vars referenced in `src/`
