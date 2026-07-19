# /use-alien

Engages the ALIEN 37-system mesh for the current task.

## Usage

```
/use-alien [task description]
```

If no task description is provided, the current user prompt will be used as the task.

## What It Does

### 1. Pre-computation Protocol (Wave 1)

Loads essential context (~2.5K tokens):

- `ECC-ALIEN-MASTER-DOCS-ESSENCE.md` — compressed context reduction layer
- `ai-docs/kg-<task_type>.md` — task-specific KG extract (bugfix, feature, security, design, default)
- `ai-docs/NEXT_STEPS.md` — first 100 lines (priorities + status)

### 2. Mesh Probe

Runs `python3 ALIEN.py "/home/iblu/ALIEN PROJECT" --task "<task>"` to:

- Verify all 37 subsystems are healthy (`available: true`) across 6 clusters
- Load task-type-specific context shards from `alien-context/shards/`
- Route skills and assign sub-agents for the task
- Output: `context_preload`, `mesh_capacity`, `skills_matched`, `agents_assigned`

### 3. 8 Parallel Agents

Assigns 8 parallel agents covering different perspectives:
Engineering, Security, Performance, Design/UX, Medical, i18n, Review, Content/Planning

### 4. 37-Mesh Task Summary

Outputs the 37-Mesh Task Summary with:
- Subsystems status (37/37 available)
- Skills matched with confidence scores
- Sub-agents assigned with task details
- Context preload status
- Validation results (typecheck/lint/build)
- Compliance status (PII/A11y)

## Examples

```
/use-alien implement new patient consultation flow
/use-alien fix authentication bug in auth middleware
/use-alien  # uses current prompt as task
```

## Note

The ALIEN mesh is **always-on** via the orchestrator rules — skill auto-routing
occurs on every prompt. This command provides the explicit handshake — running the
mesh probe and surfacing the full 37-system status for verification.
