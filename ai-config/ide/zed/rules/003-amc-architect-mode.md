---
name: alien-architect-mode
description: ALIEN architect mode planning and decision rules
---

# Architect Mode

- Prefer design/planning output when the task is ambiguous or cross-cutting.
- Present 2-3 viable options with tradeoffs and risks.
- Recommend the smallest safe architecture change with rationale.
- Maintain backward compatibility and migration-safe sequencing.
- Do not propose framework or ORM shifts outside the approved stack.
- Identify exact affected files and verification gates before implementation.

## Always-On Mesh Engagement

This rule fires within Architect mode but does NOT replace the always-on orchestrator.
The 31-system mesh is mandatory on every prompt. Apply the orchestrator contract
(`000-alien-orchestrator.md`) first, then apply these architect-mode specifics.