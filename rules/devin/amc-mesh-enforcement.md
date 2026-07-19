---
trigger: always_on
description: MANDATORY 31-system mesh enforcement — fires on EVERY prompt regardless of length, complexity, or content. No exceptions.
---

# 31-System Mesh Enforcement (MANDATORY — EVERY PROMPT)

## CRITICAL: This rule fires on EVERY user prompt. No exceptions.

The 31-system mesh MUST engage on every prompt — regardless of length,
complexity, task type, or whether "use alien" appears in the prompt.

## Trigger Detection

Engage the mesh explicitly when ANY of these appear in the user's prompt:
- "use alien"
- "use 31 system mesh"
- "use the 31 system mesh"
- "engage 31 mesh"
- "run the mesh"
- "use 21 mesh" (legacy)
- "use the 21 system mesh" (legacy)
- Any similar phrase requesting mesh engagement

When any trigger phrase is detected, invoke the `/use-alien` workflow
IMMEDIATELY before doing anything else.

## Always-On Engagement (Even Without Trigger Phrases)

Even when NO trigger phrase is present, the mesh engages automatically:

1. **Detect intent** from the user's natural-language prompt
2. **Select skills** via semantic similarity (Subsystem 2)
3. **Assign sub-agents** via capability matching (Subsystem 3)
4. **Activate subsystems** across all 6 clusters
5. **Run the mesh probe** before starting work:
   ```bash
   python3 ALIEN.py /home/iblu/ALIEN --task "<user prompt>"
   ```
6. **Assign 6 parallel agents** covering different perspectives
7. **Emit 31-Mesh Task Summary** at the end of every response

## Anti-Skip Rules (NON-NEGOTIABLE)

1. NEVER skip the mesh probe because "the task is urgent"
2. NEVER skip reading pre-computation files because "the prompt is simple"
3. NEVER reduce parallel agents below 6 because "one agent is enough"
4. NEVER skip the 31-Mesh Task Summary because "the response is already long"
5. NEVER skip mesh engagement for short, trivial, or simple prompts
6. NEVER skip mesh engagement because "use alien" was not explicitly stated

## MANDATORY OUTPUT: 31-Mesh Task Summary (EVERY response — NO EXCEPTIONS)

**Every response MUST end with a 31-Mesh Task Summary block.** This is
non-negotiable. No response is complete without it. The summary MUST be
the LAST thing in every response — before yielding control to the user.

Use this compact format:

```
---
**31-Mesh Task Summary**

**Phase:** [Analyze|Prune|Upgrade|Optimize|Validate|Polish|Growth]
**Engaged:** [system IDs] **Skipped:** [system IDs] **Partial:** [system IDs]

**Mesh Capacity:** Agents=[N/149] Skills=[N/625] Capacity=[N/1192] Assigned=[N] Matched=[N]
**Skills Matched:** [skill_id (score), ...]
**Agents Assigned:** [agent:task_id, ...]

**Validation:** [typecheck ✓|✗ | lint ✓|✗ | build ✓|✗ | N/A]
**Compliance:** [PII ✓|✗ | A11y ✓|✗ | N/A]
**Remaining:** [pending work or "none — complete"]
```

On task stop/interruption, use ⏸ for partially engaged systems and list
all remaining work. The full 31-system engagement checklist is emitted
on explicit request, task stop/interruption, or when any system reports
`available: false`.

## Enforcement Checklist

Before starting ANY work on ANY prompt, verify:

- [ ] Mesh probe has been run (`python3 ALIEN.py --task`)
- [ ] Pre-computation files loaded (Wave 1: ECC essence + KG extract + NEXT_STEPS)
- [ ] 6 parallel agents assigned (engineering, security, performance, design/UX, medical, review)
- [ ] Skills selected and sub-agents matched

Before finishing ANY response, verify:

- [ ] 31-Mesh Task Summary emitted as the LAST thing in the response
- [ ] All engaged systems marked with ✓/—/⏸
- [ ] Validation results reported (typecheck/lint/build or N/A)
- [ ] Remaining work listed (or "none — complete")
- [ ] NO response ends without the summary — there are NO exceptions
