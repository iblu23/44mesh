---
description: "Engage the 43-system ALIEN mesh — runs mesh probe, loads context, assigns 8 parallel agents, emits 43-system task summary"
agent: "build"
template: "python3 ALIEN.py \"/home/iblu/ALIEN PROJECT\" --task \"{{.Prompt}}\""
---

# Use ALIEN Mesh

Engage the 43-system ALIEN mesh for the current task. This runs the mesh probe, loads pre-computation context, assigns 8 parallel agents, and emits the 43-system task summary.

## Usage

```
/use-alien [optional task description]
```

If no task description is provided, the current prompt is used as the task.

## What This Does

1. **Runs the mesh probe** — Executes `python3 ALIEN.py "/home/iblu/ALIEN PROJECT" --task "<task>"` to exercise all 43 subsystems across 8 clusters (Cognitive, Infrastructure, Growth, Polish, Orchestrator, Hermes Enhancement, Crawler Capability Wave, Design DNA) with deterministic local operations (no external LLM call required). To enable LLM-enhanced routing, add `--model "<provider/model>"` manually.
2. **Loads pre-computation context** — Wave 1 (ECC essence + KG extract + NEXT_STEPS) and Wave 2 (architecture/file-map/roadmap if code changes)
3. **Assigns 8 parallel agents** — Engineering, Security, Performance, Design, Medical, i18n, Review, Content/Planning
4. **Emits 43-System Task Summary** — Full mesh capacity, skills matched, agents assigned, validation results across all 8 clusters

## Example

```
/use-alien "Fix the price list component rendering issue"
```

This engages the full mesh with "Fix the price list component rendering issue" as the task for the probe.
