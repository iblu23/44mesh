# /use-alien Command Specification

## Overview

The `/use-alien` command invokes the ALIEN 31-system mesh for the current task. It runs the mesh probe, loads pre-computation context, and engages the agent mesh for the request.

## Usage

```
/use-alien [task description]
```

If no task description is provided, the current user prompt will be used as the task.

## What It Does

### 1. Pre-computation Protocol (Wave 1)

Loads essential context (~2.5K tokens):

- `ECC-ALIEN-MASTER-DOCS-ESSENCE.md` — compressed context reduction layer (~200 lines)
- `ai-docs/kg-<task_type>.md` — task-specific KG extract (bugfix, feature, security, design, default)
- `ai-docs/NEXT_STEPS.md` — first 100 lines (priorities + status)

### 2. Mesh Probe

Runs `python3 ALIEN.py /home/iblu/31\ Mesh --task "<task>"` to:

- Verify all 31 subsystems are healthy (`available: true`)
- Load task-type-specific context shards from `alien-context/shards/`
- Route skills and assign sub-agents for the task
- Output: `context_preload`, `mesh_capacity`, `skills_matched`, `agents_assigned`

### 3. Graphify Check

Verifies `graphify-out/graph.json` exists and reads the knowledge graph summary.

### 4. Reports Mesh Status

Outputs the 31-Mesh Task Summary with:

- Subsystems status (31/31 available)
- Skills matched with confidence scores
- Sub-agents assigned with task details
- Context preload status

## Examples

```
/use-alien implement new patient consultation flow
/use-alien fix authentication bug in auth middleware
/use-alien  # uses current prompt as task
```

## Note

The ALIEN mesh is **always-on** via the agent rules (skills auto-route on every prompt). This command provides the explicit handshake — running the mesh probe and surfacing the full 31-system status for verification.