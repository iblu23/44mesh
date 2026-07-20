# /use-alien Command Specification

## Overview

The `/use-alien` command invokes the ALIEN **43-system** mesh for the current task. It runs the mesh probe, loads pre-computation context, and engages the agent mesh for the request.

## Usage

```
/use-alien [task description]
```

If no task description is provided, the current user prompt will be used as the task.

## What It Does

### 1. Pre-computation Protocol (Wave 1)

Loads essential context (~2.5K tokens) from the current workspace:

- `ai-config/PRE_COMPUTATION_INDEXED.md` — indexed context reduction layer (read only task-relevant sections: STACK, MESH, ARCH, FILEMAP, NEXT, SECURITY, DESIGN)
- `ai-config/docs/kg-<task_type>.md` — task-specific KG extract (bugfix, feature, security, design, default) when present
- `ai-config/docs/NEXT_STEPS.md` — first 100 lines (priorities + status) when present

> **Fallback:** If a referenced file is missing, note it once and continue. The probe is functional without every optional pre-computation file.

### 2. Mesh Probe

Runs from the **project root** (BLUSHOP):

```bash
python3 44mesh/ALIEN.py . --task "<task>"
```

This exercises all **43 subsystems** with deterministic, local-only operations (no external LLM API call, no network):

- Verifies all 43 subsystems are healthy (`available: true`) across 8 clusters: Cognitive (11), Infrastructure (10), Growth (6), Polish (3), Orchestrator (2), Hermes Enhancement (6), Crawler Capability Wave (4), Design DNA (2)
- Routes skills and assigns sub-agents for the task
- Output: `context_preload`, `mesh_capacity`, `skills_matched`, `agents_assigned`

### 3. Graphify Check

Verifies `graphify-out/graph.json` exists and reads the knowledge graph summary. If absent, note it and proceed — the mesh is functional without it.

### 4. Reports Mesh Status

Outputs the 43-Mesh Task Summary with:

- Subsystems status (43/43 available)
- Skills matched with confidence scores
- Sub-agents assigned with task details
- Context preload status

## Examples

```
/use-alien add scarcity badge to product grid from real stock values
/use-alien fix cart drawer aria-live announcement
/use-alien  # uses current prompt as task
```

## Note

The ALIEN mesh is **always-on** via the agent rules (skills auto-route on every prompt). This command provides the explicit handshake — running the mesh probe and surfacing the full 43-system status for verification.
