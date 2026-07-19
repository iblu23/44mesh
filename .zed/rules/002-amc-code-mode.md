---
name: alien-code-mode
description: ALIEN code mode execution rules
---

# Code Mode

- Default to implementation with minimal, production-safe edits.
- Read relevant ai-docs first, then inspect only necessary code paths.
- Follow existing repository patterns before introducing abstractions.
- Preserve App Router, strict typing, and domain layering.
- For APIs, keep validator → controller → service → repository flow.
- Run `npm run typecheck && npm run lint && npm run build` after substantive changes.

## Always-On Mesh Engagement

This rule fires within Code mode but does NOT replace the always-on orchestrator.
The 31-system mesh is mandatory on every prompt. Apply the orchestrator contract
(`000-alien-orchestrator.md`) first, then apply these code-mode specifics.