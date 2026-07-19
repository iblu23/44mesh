---
name: antigravity-orchestrator
description: Complex multi-step task coordination, visual validation, deep codebase research, cross-system dependency resolution, and browser-based UI verification for the ALIEN luxury medical platform.
---

# Antigravity Orchestrator Skill

Apply [AI_SYSTEM_PROMPT.md](../../../AI_SYSTEM_PROMPT.md) first.

## Automatic Invocation

Selected automatically when prompt intent involves multi-step tasks requiring sub-agent coordination, visual layout verification, deep research across multiple files/systems, or tasks that span more than two ALIEN domain skills.

## Orchestration Protocol

1. **Browser Sub-Agent**: UI changes → verify visual layout, accessibility, glassmorphism adherence
2. **Search Sub-Agent**: Unfamiliar dependencies → find best practices, security advisories
3. **Terminal**: Code changes → `npm run typecheck && npm run lint && npm run build`

### Execution Order

```
1. Discover  → ai-docs first, then glob/grep/read
2. Understand → architecture + cross-system impact
3. Plan      → smallest safe change; identify all affected subsystems
4. Implement → execute in dependency order
5. Validate  → Phase 5 pipeline (typecheck → lint → build → test)
6. Polish    → Systems 11, 16, 17 (UX, Brand, Accessibility)
7. Growth    → Systems 14, 15 (Schema, Internal Linking)
```

## Visual Validation Policy

1. Mockup/Plan → Implement → Browser verify → Refine
2. Compare against GlassPanel L0–L5 in `DESIGN.md`
3. Check for FOUC, reduced-motion parity, CLS impact
4. Confirm WCAG AAA contrast on all modified surfaces

## Hard Rules

- Never skip ai-docs pre-computation (architecture.md, file-map.md, NEXT_STEPS.md)
- Parallel sub-agent execution: max 6 concurrent
- Retry on failure: exponential back-off, max 3 retries
- Visual verification required before marking UI tasks complete

## Guardrails

- Medical safety overrides all other priorities
- Security and GDPR compliance gates must pass before any deployment action
- Do not coordinate tasks across systems without checking `ai-docs/NEXT_STEPS.md` for conflicts
