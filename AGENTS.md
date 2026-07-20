# STREETWEAR MATRIX UNBOUND Agent Configuration

**STREETWEAR MATRIX UNBOUND** — High-End Custom Apparel Platform.

Canonical AI/IDE configuration lives under `ai-config/`. Legacy paths such as `ai-docs/`, `.cursor/rules/`, `.agents/skills/`, and `.github/copilot-instructions.md` are generated adapters; run `npm run ai-config:sync` after editing canonical files.

## Pre-Computation Protocol (Context Reduction — load before thinking)

Before generating any code, load context using the **progressive 2-wave strategy**
per `ai-config/docs/CONTEXT_REDUCTION_MASTER_PLAN.md`:

**Wave 1 (always — ~2.5K tokens):**
1. `ECC-ALIEN-MASTER-DOCS-ESSENCE.md` — compressed context reduction layer (~200 lines)
2. `ai-docs/kg-<task_type>.md` — task-specific KG extract (bugfix, feature, security, design, default)
3. `ai-docs/NEXT_STEPS.md` — first 100 lines (priorities + status)

**Wave 2 (on demand — ~5-8K tokens, for code changes):**
4. `ai-docs/architecture.md` — first 200 lines (if editing architecture)
5. `ai-docs/file-map.md` — first 100 lines (if searching for files)
6. `ai-docs/roadmap.md` — first 100 lines (if planning or roadmap task)

**Dynamic shard loading:** Load targeted shards from `alien-context/shards/` based on
probe's `recommended_shards` output. See `use-alien.md` Step 0 for shard-to-task-type map.

**Indexed alternative:** `ai-config/PRE_COMPUTATION_INDEXED.md` merges all pre-computation
content into a single indexed file — read only sections relevant to the task type.

**Hash-based skip:** If probe's `content_hash` for a file matches the previous turn,
skip re-reading. Set `ALIEN_PRECOMPUTATION_FORCE_READ=1` to force full re-read.

**Full context** available on demand: `ECC-ALIEN-MASTER-DOCS.md` (full ~970 lines),
`ai-docs/KNOWLEDGE_GRAPH_SUMMARY.md` (full ~670 lines).

## Developer Commands

```bash
# Standard validation (run before commit)
npm run lint && npm run typecheck && npm run build

# Dev variants
npm run dev:turbo              # Turbopack
npm run clean:next              # Clean build cache
npm run recover:dev             # Kill dev, clean, restart stable

# Database
npm run db:migrate              # Run migrations
npm run db:generate             # Generate from schema
npm run db:studio               # Visual editor
npm run db:validate             # Validate migration integrity

# Testing
npm run test                    # Unit tests (vitest)
npm run test:watch              # Watch mode
npm run test:coverage           # With coverage
npm run integration-test        # Integration suite
npm run cennik:e2e              # Playwright E2E (price list)

# Build
npm run build                   # Requires NODE_OPTIONS='--max-old-space-size=6144'
npm run analyze                 # Bundle analysis (ANALYZE=true)
```

## Architecture

- **Next.js 16 + React 19** — App Router only (no Pages Router)
- **Server Components by default** — client only when needed
- **Strict TypeScript** — no `any`
- **Database**: PostgreSQL (Neon) + Drizzle ORM
- **i18n**: `pl`, `en`, `de` via next-intl
- **3D**: Three.js + R3F + Drei (lazy-loaded, never in critical path)

## Key Files

| File                          | Purpose                                   |
| ----------------------------- | ----------------------------------------- |
| `src/app/layout.tsx`          | Root layout                               |
| `src/app/[locale]/layout.tsx` | Locale layout                             |
| `next.config.ts`              | Build + security + Sentry + cache headers |
| `src/db/schema.ts`            | Database schema                           |
| `src/server/config/env.ts`    | Zod env validation                        |
| `DESIGN.md`                   | Canonical visual token registry           |
| `Obsidian Vault/`             | Knowledge graph vault (link: Obsidian — open as folder) |
| `Obsidian Vault/.opencode/`   | obsidian-second-brain (44 commands, AI-first vault, research toolkit) |

## Context Loading (Progressive)

The pre-computation protocol above (Wave 1 + Wave 2) replaces the legacy
6-file reading pattern. Task-specific KG extracts (`ai-docs/kg-<type>.md`)
and dynamic shards (`alien-context/shards/`) provide targeted context at ~67%
reduced token cost. Full files remain available on demand.

**In-editor orchestration** follows this mesh in **Cursor** (Cursor Agent + `.cursor/rules`), **GitHub Copilot**, **Kilocode** (synced rules), **Windsurf** (`.windsurfrules`), and **Zed** (`.zed/rules`); each product uses its own model settings. After the graph summary, run `python ALIEN.py /path/to/ALIEN` only when you need the optional Python launcher or mesh probe (`--task`); see `ALIEN.py` docstring.

## Task-Specific

| Task         | Read First                                                    |
| ------------ | ------------------------------------------------------------- |
| New feature  | `ai-docs/NEXT_STEPS.md` + `ai-docs/agent-rules.md`            |
| Bug fix      | `ai-docs/flows.md` + relevant section in `ai-docs/api-map.md` |
| Security     | `ai-docs/SECURITY_REMEDIATION_GUIDE.md`                       |
| Architecture | `ai-docs/ARCHITECTURE_REFERENCE.md`                           |
| UI/Design    | `DESIGN.md` + `ai-docs/components.md`                         |

## Code Rules

- **Files > 300 lines**: Split into `/core`, `/intelligence`, `/infrastructure`
- **Microinteractions**: Always include `duration-200 ease-in-out` transitions
- **WCAG AAA**: `aria-*` attributes, contrast > 7:1 on consultation/pricing surfaces
- **Streetwear-safe copy**: No corporate speak, authentic raw voice, hype-driven language

## Live Surfaces (minimal edits only)

Do not silently rewrite these. Read module docs first.

- Design system: `src/design-system/{tokens,primitives,components}`
- Observability/RUM: `src/components/RealUserMonitoring.tsx`, `src/lib/analytics/*`
- Agent platform: `alien-agents/`, `alien-infrastructure/`, `alien-memory/`
- ALIEN PROJECT marketing pages: `src/app/[locale]/(marketing)/*`
- ALIEN PROJECT components: `src/components/void/*`

## Removed/Superseded (do not reintroduce)

- `LoadingOverlay`, `PremiumLoadingOverlay` → `ThinkingOverlay`
- `ProcedureIntentFilterSet`, `ServiceManager`
- External exchange-rate feed (NBP only now)
- Medical/clinical components from legacy platforms

## Skills

Invoke with `@skill-name` (e.g. `@alien-engineering`):

| Skill                      | Focus                                     |
| -------------------------- | ----------------------------------------- |
| `alien-engineering`          | SSR/ISR, Drizzle ORM, API routes          |
| `alien-design`               | Glassmorphism, DESIGN.md tokens, Tailwind |
| `alien-security`             | WAF, JWT/Argon2/TOTP, RBAC, GDPR/HIPAA    |
| `alien-performance`          | LCP/INP/CLS, WebGL quality modes, bundle  |
| `alien-apparel`              | Streetwear tone, product descriptions, CRO |
| `alien-performance`          | Core Web Vitals, bundle analysis          |
| `antigravity-orchestrator` | Multi-step tasks, visual validation       |
| `ui-figma-pipeline`        | Figma sync, design token normalization    |
| `obsidian-second-brain`    | 44-command vault: capture, think, research, meta — wired to 43-system mesh |
| `use-alien` | ALIEN 43-system mesh probe (43 subsystems, 8 clusters). Trigger: `/use-alien` |

## Graphify

The graph summary is mandatory in **Mandatory Reading Order** above (before source code). After modifying code, run `/graphify . --update` so the summary stays current.

## SEO Sentinel

Tuning file: `src/config/seoSentinelProfiles.ts`. Profiles: `drops`, `collections`, `products`, `local-seo`, `brand-content`. Adjust `weights.*` and `thresholds.green/yellow/publish`.

## Admin First Login

Set `SUPERADMIN_EMAIL`, `SUPERADMIN_PASSWORD`, `NEXT_PUBLIC_SUPERADMIN_EMAIL_HINT`. Optionally `SUPERADMIN_LOGIN_ALIASES` for legacy emails.
