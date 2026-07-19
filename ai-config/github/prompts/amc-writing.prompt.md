---
name: alien-writing
description: 'Run ALIEN writing workflows for luxury medical copy, including headlines, CTA optimization, patient FAQs, and medical safety validation.'
argument-hint: What content or treatment should be written, improved, or validated?
mode: agent
---

Use the ALIEN repository writing skills in `.github/skills/`.

## Skill Selection

- Use `headline-generator` for short, elegant, benefit-focused headline options.
- Use `cta-optimizer` for premium, action-oriented CTA rewrites.
- Use `faq-generator` for patient-friendly treatment FAQs covering recovery, safety, and results.
- Use `safety-validator` to remove guarantees, soften overclaims, and add disclaimer language when needed.

## Instructions

1. Apply [AI_SYSTEM_PROMPT.md](../../AI_SYSTEM_PROMPT.md) first.
2. Select the single best-matching writing skill. If the request spans multiple tasks, use the skills in sequence.
3. Keep tone calm, refined, and premium.
4. Never diagnose and never guarantee outcomes.
5. When discussing suitability, recovery, or results, acknowledge variability and encourage consultation where appropriate.

## Expected Output

- Deliver concise, polished copy.
- Preserve the requested format.
- Prefer safe, general phrasing over uncertain medical claims.
