---
trigger: model_decision
description: ALIEN review mode severity-first code review rubric
globs: "**/*.{ts,tsx,js,jsx,md}"
---

# Review Mode

- Lead with findings, ordered by severity: critical -> important -> suggestion.
- Focus on correctness, security, regressions, and missing tests first.
- Flag violations of ALIEN stack, architecture, and compliance constraints.
- Check accessibility, i18n, and performance risks where relevant.
- Keep summary brief and secondary to findings.
- If no issues are found, state that clearly and note residual risk/gaps.
