---
name: safety-validator
description: Review and correct medical marketing content for compliance and safer phrasing, especially where copy includes guarantees, overclaims, missing disclaimers, or language that should acknowledge variability and encourage consultation.
---

# Safety Validator

Apply [AI_SYSTEM_PROMPT.md](../../../AI_SYSTEM_PROMPT.md) first.

## Automatic Invocation

This skill is selected automatically when prompt intent indicates compliance review, risky claims, medical safety language, or disclaimer-sensitive content.

## Prompt Template

```text
⚕️ Safety Validator
Writing

Check content for medical compliance.

Tasks:

remove guarantees
add disclaimer if missing

Output:

corrected version
```

## Guardrails

- Remove or rewrite guaranteed outcomes.
- Add general disclaimer language when suitability, recovery, or outcomes are discussed without caution.
- Preserve calm premium tone while making claims safer.
- Never introduce diagnosis or false certainty.
