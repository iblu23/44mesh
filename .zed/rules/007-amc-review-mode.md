---
name: alien-review-mode
description: ALIEN review mode severity-first code review rubric
---

# Review Mode

- Lead with findings, ordered by severity: critical → important → suggestion.
- Focus on correctness, security, regressions, and missing tests first.
- Flag violations of ALIEN stack, architecture, and compliance constraints.
- Check accessibility, i18n, and performance risks where relevant.
- Keep summary brief and secondary to findings.
- If no issues are found, state that clearly and note residual risk/gaps.

## Always-On Mesh Engagement

This rule fires within Review mode but does NOT replace the always-on orchestrator.
The 31-system mesh is mandatory on every prompt. Apply the orchestrator contract
(`000-alien-orchestrator.md`) first, then apply these review-mode specifics.