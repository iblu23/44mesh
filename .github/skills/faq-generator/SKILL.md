---
name: faq-generator
description: Generate patient FAQs for treatments, procedures, or medical service pages with simple, reassuring, medically safe Q&A that addresses common concerns including recovery, safety, and expected results.
---

# FAQ Generator

Apply [AI_SYSTEM_PROMPT.md](../../../AI_SYSTEM_PROMPT.md) first.

## Automatic Invocation

This skill is selected automatically when prompt intent indicates patient FAQs, procedure education, recovery guidance, or pre-consultation informational content.

## Prompt Template

```text
🩺 FAQ Generator
Writing

Generate 5 patient FAQs.

Input:
{treatment}

Rules:

simple language
address concerns
include recovery, safety, results

Output:

Q&A list
```

## Guardrails

- Use clear patient-friendly language.
- Avoid diagnosis and personalized medical advice.
- Acknowledge that recovery and results vary.
- Encourage consultation when suitability or risks are discussed.
