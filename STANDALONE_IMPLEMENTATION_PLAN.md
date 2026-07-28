# 31 Mesh — Standalone System Implementation Plan

**Status:** IN PROGRESS | **Last Updated:** 2026-07-11
**Goal:** Make 31 Mesh a completely self-contained, standalone system that can run independently from the ALIEN monorepo

---

## ✅ COMPLETED: Core Infrastructure

### 1. Package.json & Workspace Setup
- [x] Created root `package.json` with all dependencies from tenant-lifecycle-ui
- [x] Created `pnpm-workspace.yaml` for monorepo management
- [x] Created `@31mesh/platform-config` package (copied from tenant-lifecycle-ui)
- [x] Created `@31mesh/plugin-sdk` package (copied from tenant-lifecycle-ui)
- [x] All workspace dependencies configured with `workspace:*` protocol

### 2. Evolution Engine (System 25) — Full Mesh Integration
- [x] **Event Subscriptions** — `SelfEvolutionEngine.initialize()` now subscribes to:
  - `analytics.*` (System 18)
  - `agent.completed` / `agent.failed` (System 3 via Event Mesh 23)
  - `validation.gate.*` (System 5)
  - `skill.metrics.recorded` (System 2 via SkillEvolutionTracker)
  - `kernel.execution.*` (System 22)
- [x] **Event Handlers** — `_on_analytics_signal`, `_on_agent_completed`, `_on_agent_failed`, `_on_validation_gate`, `_on_skill_metrics`, `_on_kernel_execution`
- [x] **Validation Pipeline** — Created `runtime/validation/pipeline.py` with event emission
- [x] **Analytics Intel** — Created `runtime/analytics/intel.py` with 6 event types
- [x] **Model Router Bridge** — System 26 subscribes to `evolution.routing.weights.*` and updates `ScoringWeights` dynamically
- [x] **Routing Weight Emission** — Evolution Engine emits `evolution.routing.weights.updated` after optimization cycles
- [x] **Skill Tracker Bridge** — `SkillEvolutionTracker` now emits `skill.metrics.recorded` events to Evolution Engine

### 3. Database Schema — Evolution Persistence
- [x] Created `src/db/schema.ts` with Drizzle tables:
  - `learning_signals` — Full-fidelity signal store with TTL indexing
  - `evolution_actions` — Action queue with approval workflow
  - `agent_profiles` — Persistent agent capability profiles
  - `learned_ranker_weights` — XGBoost model persistence
- [x] Multi-tenant isolation via `tenantId` on all tables
- [x] Proper indexes for query performance

### 4. Bootstrap Integration
- [x] `runtime/bootstrap.py` wires Evolution Engine with EventBus
- [x] `runtime/phase4/bootstrap.py` passes EventBus to `SkillEvolutionTracker`
- [x] `MeshContext` includes `self_evolution` instance

---

## 🔄 IN PROGRESS: Remaining Standalone Components

### 5. Next.js Application Layer
| Component | Status | Notes |
|-----------|--------|-------|
| `src/app/` (App Router) | ✅ Exists | Full Next.js 16.2.1 app with i18n (pl/en/de) |
| `src/components/` | ✅ Exists | 40+ pricing components, admin UI, 3D, effects |
| `src/features/` | ✅ Exists | 10+ feature modules (auth, booking, procedures, etc.) |
| `src/server/` | ✅ Exists | 366+ API routes, controllers, services, repositories |
| `src/lib/` | ✅ Exists | 185+ utilities (SEO, cache, performance, security) |
| `src/design-system/` | ✅ Exists | Storybook, tokens, primitives, motion, a11y |
| `src/engine/` | ✅ Exists | Theme engine (43 files) |
| `src/modules/` | ✅ Exists | 8 feature modules |
| `src/dto/` | ✅ Exists | 44 typed DTOs |

### 6. Configuration Files
| File | Status | Location |
|------|--------|----------|
| `next.config.ts` | ✅ | Root |
| `tailwind.config.js` | ✅ | Root |
| `tsconfig.json` | ✅ | Root |
| `drizzle.config.ts` | ✅ | Root |
| `drizzle/` migrations | ✅ | 20+ migrations |
| `.env.example` | ✅ | Root |
| `cloudflare.json` | ✅ | Root |
| `playwright.config.ts` | ✅ | Root |
| `vitest.config.js` | ✅ | Root |
| `eslint.config.js` | ✅ | Root |
| `prettier.config.js` | ✅ | Root |

### 7. Runtime Mesh Systems (31 Systems)
| Cluster | Systems | Status |
|---------|---------|--------|
| **Cognitive** | 1, 2, 3, 6, 7, 24, 26, 27, 29, 30, 31 | ✅ Implemented in `runtime/` |
| **Infrastructure** | 4, 5, 8, 10, 18, 19, 22, 23, 25 | ✅ Implemented in `runtime/` |
| **Growth** | 9, 12, 13, 14, 15, 20 | ✅ Implemented in `runtime/` |
| **Polish** | 11, 16, 17 | ✅ Implemented in `runtime/` |
| **Orchestrator** | 21, 28 | ✅ Implemented in `runtime/` |

### 8. Agent Platform
| Component | Status | Location |
|-----------|--------|----------|
| `alien-agents/` | ✅ | 5 core + 6 specialists + 4 subagents + ParallelEngine |
| `alien-infrastructure/` | ✅ | Validation, DB, observability, integration-test |
| `alien-memory/` | ✅ | Encrypted memory with PII redaction + embeddings |
| Skills registry | ✅ | `skills/skills.json` (625 skills, 256D embeddings) |

---

## ⏳ PENDING: Standalone Deployment Readiness

### A. Install & Build Verification
- [ ] `pnpm install` — Verify all dependencies resolve
- [ ] `pnpm run typecheck` — Zero TypeScript errors
- [ ] `pnpm run lint` — Zero ESLint errors
- [ ] `pnpm run db:generate` — Generate migrations from new schema
- [ ] `pnpm run db:migrate` — Apply migrations
- [ ] `pnpm run build` — Successful production build
- [ ] `pnpm run test` — Unit tests pass
- [ ] `pnpm run integration-test` — Integration tests pass

### B. Environment & Configuration
- [ ] `.env.local` — Local development environment
- [ ] `.env.production` — Production environment template
- [ ] `tenant.config.json` — Default tenant configuration (ALIEN Szczecin)
- [ ] Feature flags in `src/config/features.ts`

### C. Runtime Validation
- [ ] `pnpm run mesh:bootstrap` — Python mesh bootstrap test
- [ ] `pnpm run evolution:test` — Evolution Engine initialization test
- [ ] `pnpm run evolution:probe` — ALIEN.py probe with Evolution Engine
- [ ] `pnpm run skills:embed` — Skill embedding update

### D. Deployment Artifacts
- [ ] `Dockerfile` — Container image
- [ ] `docker-compose.yml` — Local stack (PostgreSQL, Redis, App)
- [ ] `.github/workflows/` — CI/CD pipelines
- [ ] `cloudflare.json` — Cloudflare deployment config

---

## 🎯 EXECUTION ORDER (Next Steps)

```bash
# 1. Install dependencies
cd /home/iblu/31\ Mesh
pnpm install

# 2. Validate TypeScript
pnpm run typecheck

# 3. Validate ESLint
pnpm run lint

# 4. Generate database migrations
pnpm run db:generate

# 5. Run migrations (requires DATABASE_URL)
pnpm run db:migrate

# 5. Build
pnpm run build

# 6. Test mesh bootstrap
pnpm run mesh:bootstrap

# 7. Test evolution engine
pnpm run evolution:test

# 8. Run full test suite
pnpm run test
pnpm run integration-test
```

---

## 📋 GAP ANALYSIS SUMMARY

| Area | Complete | Remaining | Effort |
|------|----------|-----------|--------|
| **Package/Workspace** | 100% | 0% | Done |
| **Evolution Engine Wiring** | 100% | 0% | Done |
| **Database Schema** | 100% | 0% | Done |
| **Next.js App** | 100% | 0% | Exists |
| **Runtime Mesh (31 systems)** | 100% | 0% | Exists |
| **Agent Platform** | 100% | 0% | Exists |
| **Build Validation** | 0% | 100% | **In Progress** |
| **Environment Config** | 50% | 50% | Partial |
| **Deployment Config** | 20% | 80% | Minimal |
| **CI/CD** | 0% | 100% | Not Started |

**Estimated Time to Full Standalone:** ~2-4 hours (mostly install + validation)

---

## 🚀 LAUNCH CHECKLIST

- [ ] `pnpm install` completes without errors
- [ ] `pnpm run typecheck` exits 0
- [ ] `pnpm run lint` exits 0
- [ ] `pnpm run db:generate` creates evolution migrations
- [ ] `pnpm run db:migrate` applies cleanly
- [ ] `pnpm run build` succeeds with `NODE_OPTIONS='--max-old-space-size=6144'`
- [ ] `pnpm run test` passes
- [ ] `pnpm run mesh:bootstrap` initializes all 31 systems
- [ ] `pnpm run evolution:probe` reports Evolution Engine available
- [ ] `git status` clean (only new files added)
- [ ] Push to remote with tags

---

## 📝 NOTES

1. **Python Runtime** — Evolution Engine uses Python (`runtime/self_evolution/`). Ensure Python 3.10+ with `xgboost`, `numpy` available.
2. **Node Version** — Requires Node 20+ (per `.nvmrc`)
3. **Package Manager** — pnpm 10.28.2 (per `packageManager` field)
4. **Database** — PostgreSQL via Neon (DATABASE_URL required)
5. **Redis** — Upstash Redis for rate limiting (UPSTASH_REDIS_REST_URL + TOKEN)
6. **S3** — Cloudflare R2 for media storage (AWS credentials)
7. **Secrets** — All secrets in `.env.local` (gitignored)

---

*This document tracks the complete transformation of 31 Mesh into a standalone, deployable system.*