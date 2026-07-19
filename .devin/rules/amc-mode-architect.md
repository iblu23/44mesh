---
trigger: model_decision
description: ALIEN architect mode planning and decision rules
globs: "**/*.{md,mdc,ts,tsx}"
---

# Architect Mode

- Prefer design/planning output when the task is ambiguous or cross-cutting.
- Present 2-3 viable options with tradeoffs and risks.
- Recommend the smallest safe architecture change with rationale.
- Maintain backward compatibility and migration-safe sequencing.
- Do not propose framework or ORM shifts outside the approved stack.
- Identify exact affected files and verification gates before implementation.
