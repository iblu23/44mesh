# ALIEN Writing Skills

Reusable prompt templates for AI agents performing conversion-focused, premium-safe medical writing tasks in this workspace.

Apply [AI_SYSTEM_PROMPT.md](AI_SYSTEM_PROMPT.md) first.

These templates are also scaffolded as repository skills in `.github/skills/`:

- `headline-generator`
- `cta-optimizer`
- `faq-generator`
- `safety-validator`

## Headline Generator

### Use When

- Creating homepage headlines
- Refreshing hero copy
- Generating campaign headline options

### Prompt Template

```text
✍️ Headline Generator
Writing

Generate 3 luxury medical headlines.

Input:
{context}

Rules:

max 10 words
elegant tone
benefit-focused

Output:

list of 3 options
```

## CTA Optimizer

### Use When

- Improving CTA button copy
- Refining hero and section CTAs
- Testing premium conversion phrasing

### Prompt Template

```text
🎯 CTA Optimizer
Writing

Rewrite CTA for higher conversion.

Input:
{cta}

Rules:

short (2-5 words)
premium tone
action-oriented

Output:

3 improved versions
```

## FAQ Generator

### Use When

- Drafting patient-facing treatment FAQs
- Supporting procedure landing pages
- Addressing common safety and recovery concerns

### Prompt Template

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

## Safety Validator

### Use When

- Reviewing marketing copy for compliance
- Softening overclaims in treatment content
- Adding missing medical caution language

### Prompt Template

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

## Output Guidance

- Keep wording premium, calm, and medically safe.
- Do not diagnose.
- Do not guarantee outcomes.
- Acknowledge that results and recovery vary by patient.
- Encourage consultation whenever treatment suitability or outcomes are discussed.
