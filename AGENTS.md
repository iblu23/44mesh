# FREE TEKNO IS NOT A CRIME Agent Configuration

**FREE TEKNO IS NOT A CRIME** — Underground Rave Soundsystem Collective Platform.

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
| `Obsidian Vault/Knowledge Graph.md` | Auto-synced bridge note: vault ↔ graphify graph |
| `obsidian-second-brain/`      | Full 44-command vault skill source (symlinked into ~/.config/opencode/skills/ and ~/.claude/skills/) |
| `obsidian-min/`               | Lightweight 4-command vault wrapper (capture, log, save, task) - symlinked globally |
| `graphify-out/`               | Knowledge graph output (graph.json + GRAPH_REPORT.md) - auto-rebuilt by git hook |
| `scripts/update-knowledge-graph.sh` | Manual graph rebuild + vault bridge sync (incremental / --full / --check) |
| `.git/hooks/post-commit`      | graphify auto-rebuild hook (installed via `graphify hook install`) |
| `.git/hooks/post-checkout`    | graphify auto-rebuild hook (installed via `graphify hook install`) |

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
- **Rave-safe copy**: No corporate speak, authentic underground voice, community-first language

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
- Medical/clinical components from legacy ALIEN platform

## Skills

Invoke with `@skill-name` (e.g. `@alien-engineering`):

| Skill                      | Focus                                     |
| -------------------------- | ----------------------------------------- |
| `alien-engineering`          | SSR/ISR, Drizzle ORM, API routes          |
| `alien-design`               | Glassmorphism, DESIGN.md tokens, Tailwind |
| `alien-security`             | WAF, JWT/Argon2/TOTP, RBAC, GDPR/HIPAA    |
| `alien-performance`          | LCP/INP/CLS, WebGL quality modes, bundle  |
| `alien-medical`              | YMYL E-E-A-T, patient content, GDPR       |
| `alien-performance`          | Core Web Vitals, bundle analysis          |
| `antigravity-orchestrator` | Multi-step tasks, visual validation       |
| `ui-figma-pipeline`        | Figma sync, design token normalization    |
| `obsidian-second-brain`    | 44-command vault: capture, think, research, meta — wired to 37-system mesh |
| `obsidian-min`             | Lightweight 4-command vault wrapper (capture, log, save, task). Trigger: `/obsidian-min` |
| `graphify`                 | Knowledge graph builder: any input → clustered communities → HTML + JSON + audit. Trigger: `/graphify` |
| `use-alien` | ALIEN 37-system mesh probe. Trigger: `/use-alien` |
| `usemesh` | ALIEN 43-system mesh probe (canonical). Trigger: `/usemesh` |

## Knowledge Graph & Vault Wiring (4 connected components)

Four skills are wired together so repository work is faster and self-documenting:

```
  You code → git commit
              ↓
  .git/hooks/post-commit (graphify built-in)
              ↓
  graphify-out/graph.json rebuilt (AST, no LLM)
              ↓
  scripts/update-knowledge-graph.sh syncs Obsidian Vault/Knowledge Graph.md
              ↓
  Obsidian vault reflects new architecture (node/edge/community counts)
              ↓
  /obsidian-log (via obsidian-min) records what changed, references graph communities
              ↓
  /obsidian-save on a module adds graphify_node / graphify_communities frontmatter
              ↓
  Future Claude reads vault + graph together = full cross-referenced context
```

| Component | Role | Trigger / Path |
|-----------|------|----------------|
| `graphify` | Builds & updates `graphify-out/graph.json` (11.8K nodes, 58K edges, 162 communities) | `/graphify . --update` or auto via git hook |
| `Obsidian Vault/` | Living AI-first vault bootstrapped with `builder` preset | Open in Obsidian or read via file tools |
| `obsidian-second-brain` | Full 44-command vault operator | `@obsidian-second-brain` or `/obsidian-*` |
| `obsidian-min` | Lightweight 4-command wrapper for fast dev notes | `/obsidian-capture`, `/obsidian-log`, `/obsidian-save`, `/obsidian-task` |

**Auto-update (mandatory):** The graph rebuilds automatically after every `git commit`
and `git checkout` via the graphify git hooks. After **structural** code changes
(new files, renamed modules, deleted dirs), run `scripts/update-knowledge-graph.sh`
manually to sync the vault bridge note immediately. For doc/paper/image changes
(not covered by the AST-only hook), run `/graphify . --update` from your AI assistant.

**Cross-referencing:** Vault notes about code modules should include
`graphify_node: <node-label>` and `graphify_communities: [<ids>]` frontmatter
so future-Claude can jump between vault notes and graph nodes. The
`Obsidian Vault/Knowledge Graph.md` bridge note is the index — read it first
to understand the current graph shape without parsing 26MB of JSON.

**Gitignore:** `graphify-out/cache/` and `graphify-out/graph.json` are gitignored
(regenerated automatically). `graphify-out/GRAPH_REPORT.md` is committed as a
small human-readable audit trail. Run `scripts/update-knowledge-graph.sh --full`
after a clone to regenerate the full graph.

## Graphify

The graph summary is mandatory in **Mandatory Reading Order** above (before source code). After modifying code, run `/graphify . --update` so the summary stays current. The git post-commit hook handles this automatically for code files; for docs run it manually.

## SEO Sentinel

Tuning file: `src/config/seoSentinelProfiles.ts`. Profiles: `events`, `artists`, `mixes`, `local-seo`, `collective-content`. Adjust `weights.*` and `thresholds.green/yellow/publish`.

## Admin First Login

Set `SUPERADMIN_EMAIL`, `SUPERADMIN_PASSWORD`, `NEXT_PUBLIC_SUPERADMIN_EMAIL_HINT`. Optionally `SUPERADMIN_LOGIN_ALIASES` for legacy emails.
