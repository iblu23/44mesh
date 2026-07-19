# Shard S11 — Obsidian Vault (Second Brain)

**System:** `OBSIDIAN_SECOND_BRAIN`
**Cluster:** Cognitive + Cross-cutting
**Skill ID:** `obsidian-second-brain`
**Status:** Registered · Untracked (data excluded via .gitignore)

## 44 Commands

### Vault — daily writing, capture, find (15)
`obsidian-board-hygiene` · `obsidian-board` · `obsidian-capture` · `obsidian-catchup`
`obsidian-daily` · `obsidian-find` · `obsidian-log` · `obsidian-person`
`obsidian-project` · `obsidian-projects` · `obsidian-recap` · `obsidian-recurring`
`obsidian-save` · `obsidian-task` · `obsidian-world`

### Thinking — synthesis, decisions, learning (13)
`idea-discovery` · `obsidian-challenge` · `obsidian-connect` · `obsidian-decide`
`obsidian-distill` · `obsidian-emerge` · `obsidian-graduate` · `obsidian-learn`
`obsidian-panel` · `obsidian-reconcile` · `obsidian-review` · `obsidian-synthesize`
`vault-deep-synthesis`

### Research — external sources (9)
`notebooklm` · `obsidian-ingest` · `podcast` · `research-deep`
`research` · `x-pulse` · `x-read` · `youtube`

### Meta — vault setup, health, structure (7)
`create-command` · `obsidian-architect` · `obsidian-export` · `obsidian-health`
`obsidian-init` · `obsidian-retrieval-eval` · `obsidian-visualize`

## Bilingual Routing
- EN triggers in `.opencode/AGENTS.md` § English (`en`)
- ES triggers in `.opencode/AGENTS.md` § Español (`es`)

## References
`vault-schema.md` · `ai-first-rules.md` · `freshness-policy.md` · `folder-map.md`
`claude-md-template.md` · `claude-md-assistant-template.md` · `write-rules.md`
`DELTAS.template.md`

## Integration Points

### ALIEN Subsystem Wiring

| # | Subsystem | Obsidian Integration |
|---|-----------|---------------------|
| 1 | Secure Tool Action Wrapping | Command sandboxing: wrap all obsidian file ops with vault-path validation, deny writes outside `Obsidian Vault/` |
| 2 | Dynamic Skill Registry | Register `obsidian-second-brain` (632 skills → 633); embed = vault command intent; semantic routing for `/obsidian-*` triggers |
| 3 | Sub-Agent Orchestration | Map each cmd group (vault/thinking/research/meta) to sub-agent pool; parallel note writing per `/obsidian-save` pattern |
| 4 | Structured Operation Logging | Log each vault op with correlation ID; write operation record to vault log.md |
| 5 | Validation Pipeline | Add `validate-ai-first.sh` checks to pipeline; validate frontmatter/preamble/wikilinks on vault writes |
| 6 | Standardized Prompt Templating | Inject vault context at L0 (SOUL.md, CRITICAL_FACTS.md) before constructing prompts |
| 7 | Persistent Memory & Context | Cross-ref vault notes with session memory; vault == long-term, session == short-term |
| 8 | Security & Compliance | PII redaction on vault content; vault-path allowlist; block writes to `raw/` (immutable) |
| 9 | SEO Intelligence Engine | Extract entities from vault for knowledge-graph seeding; vault concepts → SEO topic clusters |
| 10 | Core Web Vitals Performance | `/obsidian-visualize` output size budget; lazy-load vault scans |
| 11 | UX Polish Microinteraction | Vault template consistency; command step clarity; progressive context loading (L0→L3) |
| 12 | CRO System | N/A (vault has no patient funnel); skip |
| 13 | Content Quality E-E-A-T | Vault AI-first rules == E-E-A-T for personal knowledge; recency markers = EEAT freshness |
| 14 | Structured Data / Schema | Vault frontmatter → structured metadata; ADR notes → schema.org decision records |
| 15 | Internal Linking | `[[wikilinks]]` enforcement = internal linking optimizer for the vault graph |
| 16 | Visual Brand Consistency | `.opencode/AGENTS.md` table formatting; frontmatter schema consistency |
| 17 | Accessibility | `ai-first.md` markdown readability; screen-reader-friendly structure |
| 18 | Analytics & Feedback | `/obsidian-find` query logging; retrieval-eval as feedback loop |
| 19 | Deployment / Release | `.opencode/` structure as immutable; vault schema versioning |
| 20 | Reputation & Trust | Source verbatim rule (rule 5) = trust signal provenance |
| 21 | Final Polish Orchestrator | Post-vault-write quality gate: validate frontmatter + wikilinks + recency markers |
| 22 | Runtime Kernel | Tool policy: deny `rm -rf` inside vault; quota: max 20 file ops per cmd |
| 23 | Event Intelligence Mesh | Fire `vault:note-created`, `vault:note-updated` events; ALIEN agents subscribe |
| 24 | Knowledge Graph Intelligence | Vault wikilink graph → PageRank analysis; feed into ALIEN KG (7,587→~7,600 nodes) |
| 25 | Self-Evolution Engine | `/obsidian-learn` output → ALIEN agent ranking signal; vault pattern detection |
| 26 | Model Intelligence Router | Route obsidian cmds to cheapest capable model (research→expensive, capture→cheap) |
| 27 | Repository Cognition Engine | `/obsidian-architect` integrates vault with codebase cognition |
| 28 | Durable Workflow Engine | Long-running `/research-deep` with checkpointing; `/obsidian-ingest` multi-step |
| 29 | Execution Intelligence | Pre-hook: validate vault path exists; post-hook: update index.md + log.md |
| 30 | Context Intelligence | Vault progressive load mirrors ALIEN progressive pre-computation (Wave 1→Wave 2→Shards) |
| 31 | Adaptive Planning | Cross-agent coordination: obsidian agent + engineering agent share context via vault |
