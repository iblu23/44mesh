# Agency Context Mode

Load when working with The Agency agent catalog (system-42 bridge).

## Pre-computation

- `ai-config/agents/AGENCY_AGENTS_SUBSYSTEM_MAP.md` — division→system mapping
- `runtime/bridge/import_policy.yaml` — import/skip policy
- `ai-config/prompts/agency-activation-prompts.md` — per-agent activation prompts
- `ai-config/prompts/agency-handoff-templates.md` — 7 handoff formats

## When to use

- Re-syncing the agency-agents catalog after upstream updates
- Adding/removing divisions from the import policy
- Debugging skill routing for an agency-agents skill_id
- Authoring new playbooks/runbooks under `runtime/playbooks/` or `runtime/workflow/scenarios/`

## Key commands

```bash
# Sync
python3 -m runtime.bridge.sync_runner --source /tmp/opencode/agency-agents-clone

# Probe a specific agency skill
python3 ALIEN.py . --task "use the eng-frontend-developer skill to build a React component"

# Probe a division
python3 ALIEN.py . --task "audit code for security vulnerabilities using the security division"
```

## Skill_id conventions

- `aca-*` academic → `AcademicDivisionAgent` → system-24
- `dsg-*` design → `DesignDivisionAgent` → system-16
- `eng-*` engineering → `EngineeringDivisionAgent` → system-03
- `gmd-*` game-development → `GameDevelopmentDivisionAgent` → system-29
- `mkt-*` marketing → `MarketingDivisionAgent` → system-09
- `pmd-*` paid-media → `PaidMediaDivisionAgent` → system-18
- `prd-*` product → `ProductDivisionAgent` → system-31
- `pjm-*` project-management → `ProjectManagementDivisionAgent` → system-31
- `sec-*` security → `SecurityDivisionAgent` → system-08
- `xrc-*` spatial-computing → `SpatialComputingDivisionAgent` → system-29
- `spe-*` specialized → `SpecializedDivisionAgent` → system-03
- `sup-*` support → `SupportDivisionAgent` → system-18
- `tst-*` testing → `TestingDivisionAgent` → system-05
