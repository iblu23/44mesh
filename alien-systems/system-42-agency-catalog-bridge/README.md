# System 42 — Agency Catalog Bridge

**Status:** Active bridge system (Python implementation in `runtime/bridge/`).
**Implemented:** 2026-07-20.
**Source catalog:** https://github.com/msitarzewski/agency-agents (The Agency, by msitarzewski).

## Responsibility

`system-42-agency-catalog-bridge` is the **import/sync layer** between the
external *The Agency* agent catalog (264 markdown agent-prompt files across
17 divisions) and the 43mesh runtime. It owns:

- Parsing of agency-agents YAML frontmatter + markdown body
- Application of the curated import policy (`runtime/bridge/import_policy.yaml`)
- 256D embedding of each agent via `core.utils.stable_text_embedding`
  (same embedder as the existing 691 skills — cosine comparability preserved)
- Atomic, idempotent writes to:
  - `skills/skills.json` (SkillEntry records)
  - `skills/skill-to-system-map.json` (skill_id → [system_id])
  - `runtime/bridge/skill_agent_map.json` (skill_id → DivisionAgent, loaded by `ALIEN.py`)
  - `runtime/bridge/sync_state.json` (content-hash dedup state)
- Emission of `SkillVersion` records to `runtime/evolution/skills.py` (system-32)
- Registration of 13 division-level sub-agents in `SubAgentRegistry` (system-03)

## Why a new system?

Without a dedicated bridge, the import logic would scatter across one-off
scripts and inline edits to `ALIEN.py` (10K+ lines), `skills/skills.json`
(2.4 MB), and `skills/skill-to-system-map.json`. system-38..41 are already
claimed by the Crawler Capability Wave, so this becomes **system-42**.

A dedicated bridge makes the import:
- **Idempotent** — re-running with unchanged source is a no-op
- **Re-runnable** — upstream agency-agents updates flow in via content-hash diff
- **Policy-driven** — `import_policy.yaml` controls scope without code changes
- **Safe** — atomic temp-file+rename writes; automatic `.bak.<ts>` backups

## Implementation

| File | Purpose |
|------|---------|
| `runtime/bridge/__init__.py` | Public API exports |
| `runtime/bridge/import_policy.yaml` | Curated import/skip policy |
| `runtime/bridge/frontmatter_parser.py` | YAML + body parser, `AgencyAgentRecord` dataclass |
| `runtime/bridge/embedder_client.py` | `core.utils.stable_text_embedding` wrapper |
| `runtime/bridge/division_filter.py` | `ImportPolicy` + `DivisionFilter` |
| `runtime/bridge/agency_catalog.py` | `AgencyCatalogReader` — walks the cloned repo |
| `runtime/bridge/sync_runner.py` | `SyncRunner` CLI + `sync_if_stale()` programmatic |
| `runtime/bridge/skill_agent_map.py` | JSON-backed `_EXTRA_SKILL_AGENT_MAP` loader |
| `runtime/bridge/skill_agent_map.json` | Legacy 46 + agency-agents ~140 entries |

## CLI

```bash
# Dry-run (writes nothing)
python3 -m runtime.bridge.sync_runner \
    --source /tmp/opencode/agency-agents-clone \
    --workspace /home/iblu/43mesh --dry-run

# Full sync
python3 -m runtime.bridge.sync_runner \
    --source /tmp/opencode/agency-agents-clone \
    --workspace /home/iblu/43mesh \
    --emit-evolution-events

# Sync one division only
python3 -m runtime.bridge.sync_runner \
    --source /tmp/opencode/agency-agents-clone \
    --filter-division engineering
```

## Import scope (curated, ~196 agents)

**Import fully (14 divisions, ~150 files):**
academic, design, engineering, finance, gis, paid-media, product,
project-management, sales, security, spatial-computing, support, testing.

**Import subset (3 divisions, ~46 files):**
- `marketing` — universal agents only (skip 16 China-platform-specific)
- `specialized` — curated ~20 (skip 34 industry-specific: legal, real-estate, hospitality, recruitment, healthcare-*, CFO, etc.)
- `game-development` — cross-engine 5 only (skip 5 engine subdirs: unity, unreal, godot, blender, roblox-studio)
- `healthcare` — 2 of 3 only (innovation-strategist + clinical-evidence-agent; sovereign-health-systems-agent blocked — government policy out of scope for an apparel platform)

**Skip (1 slug, 1 file):**
- `healthcare-sovereign-health-systems-agent` — government health-systems policy, conflicts with `AGENTS.md` "Removed/Superseded: Medical/clinical components from legacy platforms". The other two healthcare agents (innovation strategist for founder narrative, clinical evidence for E-E-A-T standards) are imported.

**2026-07-20 expansion:** Previously skipped `finance`, `gis`, `healthcare`, `sales` (4 divisions, 30 files). Rationale for the re-import: STREETWEAR MATRIX UNBOUND is a high-end apparel *business* — financial analysis / FP&A / bookkeeping / tax strategy / investment research support operations; `gis` covers local SEO, retail locations, shipping geospatial, drone mapping for product photography; `healthcare` (subset) contributes founder-narrative + E-E-A-T evidence standards; `sales` covers B2B custom apparel (bulk orders, account strategy, deal strategy, sales engineering, proposal strategy).

## Division agents (registered in SubAgentRegistry)

One division agent per imported division (17 total), each carrying its
division's skill_ids as capabilities. Keeps `SubAgentRegistry` well under
the OpenCode 119-agent hard limit.

| Division agent name | Capability prefix | Primary system |
|---------------------|-------------------|----------------|
| `AcademicDivisionAgent` | `aca-*` | system-24 |
| `DesignDivisionAgent` | `dsg-*` | system-16 |
| `EngineeringDivisionAgent` | `eng-*` | system-03 |
| `FinanceDivisionAgent` | `fin-*` | system-18 |
| `GameDevelopmentDivisionAgent` | `gmd-*` | system-29 |
| `GisDivisionAgent` | `gis-*` | system-09 |
| `HealthcareDivisionAgent` | `hlt-*` | system-08 |
| `MarketingDivisionAgent` | `mkt-*` | system-09 |
| `PaidMediaDivisionAgent` | `pmd-*` | system-18 |
| `ProductDivisionAgent` | `prd-*` | system-31 |
| `ProjectManagementDivisionAgent` | `pjm-*` | system-31 |
| `SalesDivisionAgent` | `sls-*` | system-12 |
| `SecurityDivisionAgent` | `sec-*` | system-08 |
| `SpatialComputingDivisionAgent` | `xrc-*` | system-29 |
| `SpecializedDivisionAgent` | `spe-*` | system-03 |
| `SupportDivisionAgent` | `sup-*` | system-18 |
| `TestingDivisionAgent` | `tst-*` | system-05 |

## Validation

```bash
# 1. Bridge imports
python3 -c "from runtime.bridge import SyncRunner, sync_if_stale, load_skill_agent_map; print('ok')"

# 2. Dry-run
python3 -m runtime.bridge.sync_runner --source /tmp/opencode/agency-agents-clone --dry-run

# 3. Full sync
python3 -m runtime.bridge.sync_runner --source /tmp/opencode/agency-agents-clone --emit-evolution-events

# 4. Mesh probe
python3 ALIEN.py . --task "route a frontend task via EngineeringDivisionAgent"

# 5. Skill count
python3 -c "import json; d=json.load(open('skills/skills.json')); print(f'skills={len(d)}')"

# 6. Agent count under 119
python3 -c "from ALIEN import _register_default_subagents, SubAgentRegistry; r=SubAgentRegistry(); _register_default_subagents(r); h=r.health(); print(f'agents={h[\"total\"]}'); assert h['total'] <= 119"
```

## Re-sync on upstream agency-agents update

```bash
cd /tmp/opencode/agency-agents-clone && git pull
python3 -m runtime.bridge.sync_runner --source /tmp/opencode/agency-agents-clone \
    --emit-evolution-events
python3 ALIEN.py . --task "probe agency-agents re-sync"
```
