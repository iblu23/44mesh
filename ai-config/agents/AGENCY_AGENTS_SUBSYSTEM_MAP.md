# AGENCY-AGENTS × 41MESH SUBSYSTEM MAP

**Source catalog:** https://github.com/msitarzewski/agency-agents (The Agency, by msitarzewski)
**Integrated:** 2026-07-20
**Bridge system:** `system-42-agency-catalog-bridge` (`runtime/bridge/`)
**Import scope:** Curated — 174 agents across 13 divisions (skipped: finance, gis, healthcare, sales, China-marketing, industry-specific specialized, engine-specific game-dev)

## 1. Division → 43mesh system mapping

| Agency division | Skill prefix | Agent | Primary system | Secondary system | Imported | Skipped |
|---|---|---|---|---|---:|---:|
| academic | `aca-` | `AcademicDivisionAgent` | system-24 (Knowledge Graph) | system-02 (Skill Registry) | 6 | 0 |
| design | `dsg-` | `DesignDivisionAgent` | system-16 (Visual Brand) | system-11 (UX Polish) | 9 | 0 |
| engineering | `eng-` | `EngineeringDivisionAgent` | system-03 (Sub-Agent Orch) | system-29 (Execution Intel) | 54 | 0 |
| game-development | `gmd-` | `GameDevelopmentDivisionAgent` | system-29 (Execution Intel) | system-02 (Skill Registry) | 5 | 7 (engine-specific) |
| marketing | `mkt-` | `MarketingDivisionAgent` | system-09 (SEO Intel) | system-13 (E-E-A-T) | 20 | 16 (China-platform) |
| paid-media | `pmd-` | `PaidMediaDivisionAgent` | system-18 (Analytics) | system-12 (CRO) | 7 | 0 |
| product | `prd-` | `ProductDivisionAgent` | system-31 (Adaptive Plan) | system-02 (Skill Registry) | 5 | 0 |
| project-management | `pjm-` | `ProjectManagementDivisionAgent` | system-31 (Adaptive Plan) | system-28 (Durable Workflow) | 7 | 0 |
| security | `sec-` | `SecurityDivisionAgent` | system-08 (Security) | system-02 (Skill Registry) | 12 | 0 |
| spatial-computing | `xrc-` | `SpatialComputingDivisionAgent` | system-29 (Execution Intel) | system-02 (Skill Registry) | 6 | 0 |
| specialized | `spe-` | `SpecializedDivisionAgent` | system-03 (Sub-Agent Orch) | system-02 (Skill Registry) | 28 | 28 (industry-specific) |
| support | `sup-` | `SupportDivisionAgent` | system-18 (Analytics) | system-20 (Reputation) | 6 | 0 |
| testing | `tst-` | `TestingDivisionAgent` | system-05 (Validation) | system-17 (Accessibility) | 9 | 0 |
| **finance** | — | — | — | — | 0 | 5 (out of scope) |
| **gis** | — | — | — | — | 0 | 13 (out of scope) |
| **healthcare** | — | — | — | — | 0 | 3 (AGENTS.md removed/superseded) |
| **sales** | — | — | — | — | 0 | 9 (community-first, not B2B) |
| **TOTAL** | | 13 division agents | | | **174** | **90** |

## 2. Risk-level distribution

| Risk | Count | Examples |
|---|---:|---|
| high | 17 | `sec-penetration-tester`, `sec-secrets-credential-engineer`, `sec-incident-responder`, `sec-threat-intelligence-analyst`, `spe-agentic-identity-trust`, `spe-data-privacy-officer`, `spe-identity-graph-operator` |
| medium | 4 | `eng-payments-engineer`, `sup-finance-tracker`, `sup-legal-compliance-checker`, `pmd-tracking-engineer` |
| low | 153 | everything else |

## 3. Artifacts written by the bridge

| Artifact | Path | Count |
|---|---|---:|
| Skill entries | `skills/skills.json` | +174 (total 866) |
| Skill→system map | `skills/skill-to-system-map.json` | +174 (total 865) |
| Skill→agent map | `runtime/bridge/skill_agent_map.json` | 45 legacy + 174 agency = 219 |
| Sync state | `runtime/bridge/sync_state.json` | 174 content-hashes |
| SkillVersion records | `runtime/evolution/skills.py` (in-memory) | 174 emitted |
| Sub-agent entries | `ALIEN.py:_register_default_subagents()` | +13 (total 168) |
| Playbooks | `runtime/playbooks/agency-phase-{0..6}-*.md` | 7 |
| Runbooks | `runtime/workflow/scenarios/agency-scenario-*.md` | 4 |
| Runbook roster | `runtime/workflow/scenarios/agency-runbooks.json` | 1 |
| Activation prompts | `ai-config/prompts/agency-activation-prompts.md` | 1 (401 lines) |
| Handoff templates | `ai-config/prompts/agency-handoff-templates.md` | 1 (357 lines) |
| Strategy docs | `ai-config/agents/AGENCY_*.md` | 3 |

## 4. Runtime files

| File | Purpose |
|---|---|
| `runtime/bridge/__init__.py` | Public API exports |
| `runtime/bridge/import_policy.yaml` | Curated import/skip policy (edit to change scope) |
| `runtime/bridge/frontmatter_parser.py` | YAML + body parser, `AgencyAgentRecord` dataclass, tolerant fallback |
| `runtime/bridge/embedder_client.py` | `core.utils.stable_text_embedding` wrapper (256D) |
| `runtime/bridge/division_filter.py` | `ImportPolicy` + `DivisionFilter` |
| `runtime/bridge/agency_catalog.py` | `AgencyCatalogReader` — walks the cloned repo |
| `runtime/bridge/sync_runner.py` | `SyncRunner` CLI + `sync_if_stale()` programmatic |
| `runtime/bridge/skill_agent_map.py` | JSON-backed `_EXTRA_SKILL_AGENT_MAP` loader |
| `runtime/bridge/skill_agent_map.json` | 219 entries (45 legacy + 174 agency) |
| `alien-systems/system-42-agency-catalog-bridge/README.md` | System 42 placeholder doc |

## 5. ALIEN.py integration points

| Anchor | Change |
|---|---|
| L1434 (after `from core.utils import stable_text_embedding`) | Added `from runtime.bridge.skill_agent_map import load_skill_agent_map` with try/except fallback |
| L10354 (`_EXTRA_SKILL_AGENT_MAP` dict) | Preserved verbatim; JSON map overlaid via `.update()` after dict literal |
| L10349 (before `_auto_map_orphaned_skills(registry)`) | Added 13 `SubAgentEntry` registrations for division agents (caps=[] populated by auto-map) |

## 6. Validation

```bash
# Bridge imports
python3 -c "from runtime.bridge import SyncRunner, sync_if_stale, load_skill_agent_map; print('ok')"

# Dry-run
python3 -m runtime.bridge.sync_runner --source /tmp/opencode/agency-agents-clone --dry-run

# Full sync
python3 -m runtime.bridge.sync_runner --source /tmp/opencode/agency-agents-clone --emit-evolution-events

# Mesh probe (validates routing end-to-end)
python3 ALIEN.py . --task "build a React frontend component"

# Agent count (must be ≤ 119 for .opencode/agents/ install; SubAgentRegistry has no hard limit)
python3 ALIEN.py . --task "probe" 2>&1 | grep total_agents_registered

# Skill count
python3 -c "import json; d=json.load(open('skills/skills.json')); print(f'skills={len(d)}')"
```

## 7. Re-sync on upstream agency-agents update

```bash
cd /tmp/opencode/agency-agents-clone && git pull
python3 -m runtime.bridge.sync_runner --source /tmp/opencode/agency-agents-clone \
    --emit-evolution-events
python3 ALIEN.py . --task "probe agency-agents re-sync"
```

The sync is idempotent: content-hash dedup skips unchanged agents, purges dropped agents, and emits `SkillVersion` bumps (via system-32) only for changed skills.

## 8. OpenCode installer (13 division agents, not 264)

```bash
python3 -m runtime.bridge.opencode_installer --source /tmp/opencode/agency-agents-clone \
    --dest .opencode/agents
```

Installs only the 13 division agent files (not 264 individual agent files) to stay well under OpenCode's 119-agent hard limit. Each division-agent file lists its skill_ids in the body.
