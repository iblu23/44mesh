---
trigger: always_on
description: >-
globs:
---

# Context And Orchestrator (Supplement)

**Primary Cursor contract:** The full **31-System Mesh**, pre-computation order, Task delegation registry, subsystems **6–21**, **7-phase pipeline**, and delivery footer live in **`000-alien-cursor-orchestrator-contract.mdc`** (same substance as `.github/copilot-instructions.md`, adapted for Cursor). That file is prefixed with `000-` so it sorts **first** among `.cursor/rules/*.mdc` when Cursor merges `alwaysApply` rules.

**Parity:** Keep `.github/copilot-instructions.md` and `000-alien-cursor-orchestrator-contract.mdc` aligned when policy changes. Follow `.AMCrules` first, then those contracts, then `AGENTS.md` (`alien-governance.mdc`).

**Registry sync when editing orchestration:** `.github/copilot-instructions.md`, `000-alien-cursor-orchestrator-contract.mdc`, `AGENTS.md`, `.github/agents/ALIEN.agent.md`, `ALIEN.py`, `main.py`, `skills/skills.json`, `ai-docs/skill-routing.md` — then `npm run rules:materialize` / `npm run rules:check` as documented.

**Python vs chat:** `main.py` / `ALIEN.py` are the repo orchestrator runtime; the Cursor agent implements the same policy via rules, skills, Task, and tools unless the user explicitly runs Python orchestration.
