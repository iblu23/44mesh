# BLUSHOP × 44 Mesh

> Two programs, one build. **BLUSHOP** is the premium storefront. **44 Mesh** is the autonomous AI orchestration platform that built it — and is still building it. They run in tandem: the mesh engineers the shop, the shop proves the mesh.

This repository ships a working e-commerce brand **and** a 43-subsystem multi-agent AI platform in the same tree. The README you are reading is the integrated product narrative. If you only want the storefront, jump to [BLUSHOP](#blushop--the-storefront). If you only want the AI platform, jump to [44 Mesh](#44-mesh--the-platform). If you want to understand why they live together, keep reading.

---

## Why two programs in one repo

Most shops are written by humans, then handed to a maintenance team. BLUSHOP is written by humans **and** by the 44 Mesh — a continuous, autonomous engineering partner that plans, builds, audits, optimises, and evolves the storefront alongside us.

The two programs are **in tandem** by design:

- **44 Mesh** supplies the engineering intelligence: skill routing, sub-agent orchestration, knowledge graphs, security gates, performance audits, accessibility enforcement, design-DNA extraction, web crawling, and self-evolution.
- **BLUSHOP** supplies the proving ground: a real product, real copy, real customers, real Core Web Vitals, real Lighthouse targets, real WCAG AAA surfaces. Every claim the mesh makes about itself is tested against the shop.

The result is a feedback loop that a standalone storefront or a standalone agent platform cannot produce alone. The shop gets better because the mesh is relentless. The mesh gets better because the shop is unforgiving.

---

## BLUSHOP — the storefront

### What BLUSHOP is

A premium, sustainable, humour-driven e-commerce experience. BLUSHOP sells three things and sells them exceptionally well:

- **T-shirts** — organic cotton, printed on demand, zero landfill fashion.
- **Hoodies** — heavyweight, recycled-blend fleece. Engineered for naps, approved for meetings.
- **Cups** — ceramic vessels of personality. Dishwasher safe, emotionally supportive.

No dropshipping clones. No fake scarcity. No manipulative countdown timers. Honest products in a futuristic design universe, sold with a wink — one joke per viewport, never at the customer's expense.

### What BLUSHOP is being built to

1. **Phase 1** ✅ — a dependency-free static storefront (`index.html` + hand-rolled CSS + vanilla JS). Loads instantly, runs anywhere, ships as three flat files.
2. **Phase 2** — Shopify theme export via the token system (`scripts/settings_schema.json`, `shopify-export.mjs`). The same brand surfaces on Shopify and Etsy without rebuilding the design.
3. **Phase 3** — real checkout in `app-next` (Stripe links / Shopify Buy Button), PostgreSQL-backed catalog, WebAuthn + Argon2 + TOTP auth, next-intl in `pl / en / de`.
4. **Phase 4** — product customizer with the IKEA-effect module: customers co-author their tee, value it more, return more often.

The design token system is the portable bridge. `css/tokens.css` (Phase 1) and `app-next/src/design-system/` (Phase 2+) are the same tokens expressed for two runtimes — and they export cleanly to Shopify `settings_schema.json`. The brand is the source of truth; platforms are downstream.

### Tech stack

| Layer | Phase 1 (`/`) | Phase 2+ (`/app-next`) |
|---|---|---|
| Markup | Semantic `index.html` (skip-link, landmarks) | Next.js 16.2.1 App Router, React 19.2.4 |
| Styling | Hand-rolled CSS (`tokens` → `base` → `components` → `sections`) | TailwindCSS 3.4.19 + design tokens |
| Language | Vanilla JS (no build step) | TypeScript 5.9.3 (strict, no `any`) |
| 3D | Three.js zigzag-neon shader (`js/hero-background.js`, lazy + reduced-motion guarded) | `three` 0.183.2 + `@react-three/fiber` 9.5 + `@react-three/drei` 10.7 + Rapier physics |
| State | `main.js` cart store (localStorage) | `@tanstack/react-query` 5.90, `zustand` 5.0 |
| Data | `js/products.js` (truthful catalog data) | PostgreSQL (Neon) + `drizzle-orm` 0.45 + `pg` 8.18 |
| Payments | — | Stripe (`@stripe/react-stripe-js`, `stripe` 22.3) |
| Auth | — | WebAuthn (`@simplewebauthn`), JWT, Argon2 (`@node-rs/argon2`), TOTP (`otpauth`) |
| i18n | — | `next-intl` 4.8 (`pl`, `en`, `de`) |
| Observability | — | `@sentry/nextjs` 10.46 + Vercel Analytics |
| Motion | CSS reveals, `200ms ease-in-out` | Framer Motion / Motion 12, GSAP 3.15, Lenis, Theatre.js |
| Rate limiting | — | `@upstash/redis` + `@upstash/ratelimit` |
| Storage | — | AWS S3 (`@aws-sdk/client-s3`) |
| Tests | `node --check` syntax gate | Playwright + `@axe-core/playwright` a11y audit |

### Repository layout (root)

```
index.html              # Phase 1 homepage — semantic sections, landmarks, skip-link
css/                    # tokens · base · components · sections
js/                     # products.js · hero-background.js · main.js
scripts/                # settings_schema.json + shopify-export.mjs (token → Shopify export)
app-next/               # Phase 2+ Next.js build (own README)
runtime/                # Runtime memory (JSON)
db/                     # Mesh session state/history (JSON)
44mesh/                 # 43-subsystem AI orchestration platform (read-only intelligence pack)
agency-agents/          # Reference intelligence packs (read-only)
identity.md · SOUL.md · DESIGN.md · GEMINI.md · AGENTS.md   # Brand + behavior canon
SPEC-2045.md            # 2045 design-system blueprint
```

### Hard rules (the brand is non-negotiable)

1. **Tokens, not hex.** Colours live in `css/tokens.css` only. Missing a colour? Add the token, update `DESIGN.md` in the same commit.
2. **Honest persuasion.** Never fabricate reviews, stock, discounts, or timers. Scarcity badges come from real `stock` values in `js/products.js`.
3. **WCAG AAA body text.** Contrast pairs only from the DESIGN.md matrix. Charcoal on Soft White is the default.
4. **Motion discipline.** Microinteractions: `200ms ease-in-out`. Continuous animation must honour `prefers-reduced-motion` and pause off-screen.
5. **Files < ~300 lines.** Split into focused modules rather than growing monoliths.
6. **No dependencies without a reason.** Phase 1 is vanilla. Any added library is justified in the commit message and lazy where possible.
7. **Copy voice.** Premium + funny + warm. One joke per viewport. Banned: "revolutionary", "game-changer", fake familiarity.
8. **44mesh/ and agency-agents/ are reference-only.** They are never imported, linked, or shipped to production.

### Design tokens (canonical)

Source of truth: [`DESIGN.md`](DESIGN.md).

| Token | Hex | Role |
|---|---|---|
| Soft White | `#F8F7F4` | Background |
| Charcoal | `#1F1F1F` | Text / dark surfaces |
| Warm Gray | `#D9D5CF` | Cards, sections |
| Sage Green | `#8FA68E` | Accent (sustainability, success) |
| Terracotta | `#C86B4A` | Buttons, highlights (CTAs) |

### Run BLUSHOP locally

```bash
# Static site (Phase 1) — no build step
python3 -m http.server 8080
# open http://localhost:8080

# Next.js app (Phase 2+)
npm install --prefix app-next
npm run dev                 # app-next dev server
npm run build               # NODE_OPTIONS='--max-old-space-size=6144'

# Database (Phase 2+)
npm run db:generate         # generate migrations from schema
npm run db:migrate          # apply
npm run db:studio            # visual editor
npm run db:seed             # seed catalog
```

### Quality gates

```bash
node --check js/main.js && node --check js/products.js     # Phase 1 JS syntax
npm run lint && npm run type-check && npm run build       # Phase 2+ before commit
```

- No console errors; keyboard reachable with visible focus; `prefers-reduced-motion` honoured (hero static, reveals off).
- Cart persists across reload; `aria-live` announces add/remove.
- Lighthouse ≥ 90; LCP < 1.8s; CLS < 0.1 on key pages.

---

## 44 Mesh — the platform

### What 44 Mesh is

A production-grade multi-agent AI orchestration platform spanning **43 interconnected subsystems** across **8 clusters**, coordinating **903 skills** and **168 agents** with **2,016 concurrent execution slots**. The mesh is a complete runtime for autonomous AI agent operation: semantic skill routing, event-driven orchestration, persistent memory, knowledge-graph intelligence, multi-provider model routing, self-evolution, security compliance, web crawling, content extraction, design-DNA extraction, and visual-effects rendering.

The canonical engine lives at `44mesh/ALIEN.py` (11,322+ lines). It runs locally, deterministic by default — no external LLM API key required. To enable LLM-enhanced routing, append `--model "<provider/model>"`.

### The mesh topology

```
COGNITIVE (11 systems) ──→ INFRASTRUCTURE (10 systems)
                                    │
                            ┌───────┴────────┐
                            ▼                ▼
                      GROWTH (6)       POLISH (3)
                            │                │
                            └────────┬───────┘
                                     ▼
                             ORCHESTRATOR (1)
                                     │
                                     ▼
                          HERMES ENHANCEMENTS (6)
                                     │
                                     ▼
                       CRAWLER CAPABILITY WAVE (4)
                                     │
                                     ▼
                          DESIGN DNA CLUSTER (2)
```

| Cluster | Systems | Purpose |
|---------|---------|---------|
| **Cognitive** | 1–3, 6–7, 24, 26–27, 29–31 | AI/ML pipeline: tool security, skill routing (903 skills, 256D embeddings), sub-agent orchestration (168 agents), prompt templating, memory, knowledge graph, model router (16 providers), repository cognition, execution/context intelligence, adaptive planning |
| **Infrastructure** | 4–5, 8, 10, 18–19, 22–23, 25 | Structured logging, validation pipeline, security & compliance (PII redaction, secret filtering), Core Web Vitals optimizer, analytics, deployment intelligence, runtime kernel (lifecycle FSM, quotas, policy gates), event mesh (pub/sub), self-evolution engine |
| **Growth** | 9, 12–15, 20 | SEO intelligence, conversion rate optimization, content quality & E-E-A-T, structured data (JSON-LD, Schema.org), internal linking graph, reputation & trust signals |
| **Polish** | 11, 16–17 | UX microinteractions, visual/brand consistency (8px grid enforcement), WCAG AAA accessibility |
| **Orchestrator** | 21, 28 | Final Polish Orchestrator — meta-layer gatekeeper validating completion through Growth + Polish clusters + task-specific rules. Durable workflow engine with checkpointed execution, human gates, retry/rollback |
| **Hermes Enhancement** | 32–37 | Skill evolution, persistent memory v2 (FTS5), plugin system (sandboxed lifecycle), MCP integration (OAuth 2.1+PKCE, mTLS), cron scheduler, messaging gateway (20+ adapters) |
| **Crawler Capability Wave** | 38–41 | Web crawl engine (browser pool, cache, dispatcher), deep crawl traversal (BFS/DFS, filter/scorer), content extraction intelligence (Markdown, Schema.org), crawl source intelligence (registry, policy enforcement) |
| **Design DNA** | 43–44 | Design DNA extraction (3-dimension reference analysis: design_system / design_style / visual_effects; 223-field schema-governed profile) and visual-effects rendering engine (DNA JSON + content → faithful HTML/CSS/JS with tier-aware library selection, 9 effect templates, fallback guard, prefers-reduced-motion discipline) |

### The 7-Phase Pipeline

Every prompt the mesh runs flows through the same disciplined sequence:

```
Analyze → Prune → Upgrade → Optimize → Validate → Polish → Growth
```

- **Analyze** — context loading, knowledge-graph lookup, dependency resolution
- **Prune** — remove dead code, redundant tokens, conflicting rules
- **Upgrade** — apply new patterns, libraries, architecture
- **Optimize** — Core Web Vitals, bundle, render, motion
- **Validate** — typecheck, lint, build, tests, a11y, security, compliance
- **Polish** — microinteractions, brand consistency, copy voice
- **Growth** — SEO, structured data, internal linking, trust signals

### What 44 Mesh can do today

The mesh is not a roadmap. Each capability below runs in production.

- **Semantic skill routing** — 903 skills indexed with 256D embeddings; the router matches skills to task context with confidence scores in <1s cold, <0.2s warm.
- **Sub-agent orchestration** — 168 registered agents across 8 clusters, with 2,016 concurrent execution slots and a 12-agent-per-turn minimum on the 7-Phase Pipeline.
- **Multi-provider model routing** — 16 providers with capability scoring, cost optimization, sticky sessions, and a fusion engine for multi-model tasks.
- **Persistent memory** — session state, context compression, embeddings, recall of previous sessions by correlation ID. The mesh remembers what it did yesterday.
- **Knowledge graph intelligence** — schema, enrichment, retrieval, reasoning. Combine with `/graphify` to map any codebase into clustered communities.
- **Security & compliance** — credential vault, secret management, PII redaction (patient_name, DOB, PESEL, email, phone, address), rate limiting, WAF, TOTP, Argon2, WebAuthn, GDPR/HIPAA retention classes.
- **Core Web Vitals optimizer** — LCP < 1.8s, CLS < 0.1, INP tuning, bundle analysis, Lighthouse ≥ 90 enforcement on key surfaces.
- **SEO intelligence** — location-procedure intersection pages, country satellite pages, Schema.org MedicalProcedure / FAQPage / LocalBusiness / speakable, SEO Sentinel profiles, internal linking graph with PageRank and cannibalization detection.
- **Durable workflows** — checkpointed execution, human gates, retry/rollback, cron scheduler, messaging gateway (Telegram, Discord, Slack, Webhook — 20+ adapters).
- **Web crawling** — browser pool, BFS/DFS traversal, filter/scorer, content extraction to Markdown + Schema.org, crawl source registry with policy enforcement (ported from crawl4AI).
- **Design DNA extraction & rendering** — 3-dimension reference analysis (design_system / design_style / visual_effects) into a 223-field schema-governed profile, then DNA JSON + content into faithful HTML/CSS/JS via 9 effect templates with tier-aware library selection and `prefers-reduced-motion` discipline.
- **Self-evolution** — learning signals, agent ranking, continuous optimization, skill CRUD via the Skill Evolution engine (System 32).
- **Plugin system** — discovery, lifecycle hooks, sandboxed execution, MCP integration with OAuth 2.1+PKCE and mTLS.
- **Pre-computation context engine** — progressive 2-wave strategy reduces token cost by ~67% by loading only relevant sections (STACK, MESH, ARCH, FILEMAP, ROADMAP, NEXT, SECURITY, SEO, DESIGN).
- **8-IDE support** — Cursor, GitHub Copilot, Kilocode, Windsurf, Zed, OpenCode, Continue, Devin — all generated from canonical `ai-config/`.

### What 44 Mesh can build

The mesh has already built, and is continuing to build:

- The BLUSHOP storefront you are reading about — Phase 1 static site, Phase 2+ Next.js app, design tokens, copy system, cart, drawer, hero shader, accessibility surfaces, Shopify export pipeline.
- A streetwear-matrix unbound apparel platform with full SSR/ISR, Drizzle ORM, 186+ API routes, SEO Sentinel, GlassPanel design system, and dual design DNA (`Underground Wave Glitch` rave + `Luminous Clinical Luxury` medical).
- A 44-command Obsidian second-brain research toolkit with Ai-first vault rules and feeds from Grok, Perplexity, NotebookLM, YouTube, podcasts.
- Its own documentation: 88+ files in `ai-config/docs/`, full architecture references, health reports, audit reports, security compliance roadmaps.

What it **can** build, given a prompt:

- A full Shopify/Etsy exportable storefront from a brand identity doc.
- A WCAG-AAA audited medical consultation platform with HIPAA-grade retention, WAF, TOTP, and Argon2.
- A local-SEO satellite-page empire with location×procedure intersection pages, Schema.org, internal-link PageRank optimization, and cannibalization detection.
- A crawler-driven competitive intelligence pipeline that ingests competitors' pages, extracts structured content, and writes differentiated positioning copy.
- A design-DNA-driven site generator: feed it a reference URL, get back a 223-field DNA profile and a faithful HTML/CSS/JS render with motion discipline built in.

### Possibilities and the evolution trajectory

The mesh has a known evolution surface, not a known end. The self-evolution engine (System 25) is explicit about this — it optimises the mesh **while the mesh runs**, ranking agents by outcome, writing new skills through the Skill Evolution engine (System 32), and feeding learning signals back into the router.

The roadmap, in plain language:

- **Near term (now)** — finish P1 security monitoring (WAF tuning, rate-limit hardening, audit-log review), P3 feature completion (remaining booking and admin flows in `app-next`), P4 performance (Lighthouse ≥ 90 across all key pages), P5 accessibility (WCAG AAA audit on consultation/pricing surfaces).
- **Mid term** — the mesh graduates from engineering partner to engineering **team lead**: durable workflows with human gates become the default mode of operation, multi-model fusion handles architecture decisions, the crawler wave feeds the SEO growth cluster in a closed loop, and the design-DNA cluster renders entire brand systems from a single reference URL.
- **Long term** — the mesh becomes a general-purpose autonomous engineering platform: hand it a brand brief and a domain, receive a deployed storefront, a Shopify export, a SEO satellite network, a competitive intelligence feed, a design-DNA profile, and a 7-phase maintenance plan — all validated against WCAG AAA, Core Web Vitals, GDPR/HIPAA, and the brand canon.

**There is no known end.** The mesh is built to evolve: skills are versioned with semver, agents are ranked and reassigned, models are router-swappable, plugins are sandboxed but unlimited, and the self-evolution engine is itself a subsystem of the mesh it evolves. The terminal condition is not a version number — it is the absence of remaining work, which the 7-Phase Pipeline structurally refuses to reach.

### Run the mesh

```bash
# From this repo, on the current workspace
python3 44mesh/ALIEN.py . --task "your task description"

# From the root package.json ( convenience )
npm run mesh                          # probe on the repo
npm run mesh:task -- "<task>"         # explicit task

# With LLM-enhanced routing (optional)
python3 44mesh/ALIEN.py . --task "your task" --model "anthropic/claude-3.5-sonnet"
```

The probe exercises all 43 subsystems in <1s cold, <0.2s warm, with a 60s TTL cache in `/tmp/alien_probe_cache/`. It is idempotent and safe to re-run.

Trigger the mesh from any IDE with the global command:

| Command | IDE | Source |
|---|---|---|
| `/usemesh` | opencode, Claude Code, any `~/.agents` IDE | `~/.config/opencode/skills/usemesh` |
| `/use-alien` | same surface, ALIEN canonical entry | `~/.config/opencode/skills/use-alien` |
| `/graphify` | any input → knowledge graph → HTML + JSON + audit | `~/.config/opencode/skills/graphify` |

### 44 Mesh tech stack

| Layer | Technology |
|---|---|
| AI runtime | Python 3.11+ |
| Core runtime | TypeScript 5.9 (strict), Node.js |
| Database | PostgreSQL (Neon) + Drizzle ORM / pgvector |
| Agent protocol | A2A (Agent-to-Agent), MCP (Model Context Protocol) |
| Embeddings | Deterministic 256D hash embeddings, OpenAI text-embedding-3-small |
| Model router | 16 providers, capability scoring, cost optimization, sticky sessions |
| Schema validation | AJV (JSON Schema — Python), TypeScript types (TS) |
| Serialization | JSON, YAML, MsgPack, Protobuf |
| Testing | Vitest (TS), pytest (Python) |
| CI/CD | GitHub Actions — 11 workflows (lint, test, security, perf, lighthouse, theme) |
| IDE support | Cursor, Copilot, Kilocode, Windsurf, Zed, OpenCode, Continue, Devin |

---

## How they integrate (the tandem in motion)

The integration is mechanical, not metaphorical. A single user prompt — say, *"add a sage-green limited-edition cup to the catalog and write the product copy"* — triggers the mesh, which:

1. Loads pre-computation context from `44mesh/ai-config/` (Wave 1: ~2.5K tokens).
2. Routes the task through 8 parallel sub-agents (Engineering, Security, Performance, Design/UX, Medical/Compliance, i18n/Content, Review, Crawler/Research).
3. Applies the 7-Phase Pipeline: analyzes the catalog, prunes stale tokens, upgrades `js/products.js`, optimizes the hero shader, validates `node --check`, polishes copy voice, and grows the SEO surface.
4. Writes code into the BLUSHOP files, runs `node --check`, verifies WCAG AAA contrast for sage green, and seeds the structured-data entry.
5. Persists session state in `runtime/` and `db/` so the next prompt remembers this one.
6. Emits a 43-Mesh Task Summary: phase, engaged systems, mesh capacity, skills matched with confidence scores, agents assigned, validation status.

The brand canon (`identity.md`, `SOUL.md`, `DESIGN.md`, `AGENTS.md`) is the contract the mesh honours. The mesh is the workforce that enforces it. BLUSHOP is the artefact both produce.

---

## Documentation map

| File | Purpose |
|---|---|
| [`identity.md`](identity.md) | Canonical BLUSHOP identity — all other docs inherit |
| [`SOUL.md`](SOUL.md) | Brand behavior, psychology code, copy voice |
| [`DESIGN.md`](DESIGN.md) | Design token registry, contrast matrix |
| [`GEMINI.md`](GEMINI.md) | Gemini-mirrored conventions |
| [`AGENTS.md`](AGENTS.md) | Agent + human working guide for this repo |
| [`SPEC-2045.md`](SPEC-2045.md) | 2045 design-system blueprint |
| [`44mesh/README.md`](44mesh/README.md) | Full 43-system mesh documentation |
| [`44mesh/ARCHITECTURE.md`](44mesh/ARCHITECTURE.md) | Full 43-system architecture (1,750+ lines) |
| [`44mesh/MESH_INDEX.md`](44mesh/MESH_INDEX.md) | Complete system catalogue (1,082 lines) |
| [`44mesh/MESH_EVOLUTION.md`](44mesh/MESH_EVOLUTION.md) | Continuous improvement framework (634 lines) |

---

## Roadmap

### BLUSHOP
- **Phase 1** ✅ — static storefront (dependency-free, Three.js hero, cart drawer, reveals).
- **Phase 2** — Shopify theme export (tokens → `scripts/settings_schema.json`).
- **Phase 3** — real checkout (Stripe links / Shopify Buy Button) in `app-next`.
- **Phase 4** — product customizer (IKEA-effect module).

### 44 Mesh
- **P0** ✅ — platform reliability.
- **P1** ~45% — security monitoring (WAF tuning, rate-limit hardening, audit log review).
- **P2** ✅ — architecture.
- **P3** ~75% — feature completion (remaining booking + admin flows).
- **P4** ~55% — performance/quality (Lighthouse ≥ 90 on all key pages, bundle optimization).
- **P5** ~20% 🔴 — accessibility/compliance (WCAG AAA audit on consultation/pricing surfaces).

Dependency chain: P0 → P1 → P2 → P3 → P4. P5 runs in parallel.

---

## License

- BLUSHOP storefront code: see repository license.
- `44mesh/` and `agency-agents/`: proprietary — all rights reserved. Read-only intelligence packs, never imported or shipped.

---

> "Premium fabric. Premium jokes. Free shipping over €50 — our courier pigeons need the exercise." — *BLUSHOP*
>
> "The mesh is built to evolve. The terminal condition is not a version number — it is the absence of remaining work, which the 7-Phase Pipeline structurally refuses to reach." — *44 Mesh*
