---
trigger: model_decision
description: ALIEN code mode execution rules
globs: "**/*.{ts,tsx,js,jsx}"
---

# Code Mode

- Default to implementation with minimal, production-safe edits.
- Read relevant ai-docs first, then inspect only necessary code paths.
- Follow existing repository patterns before introducing abstractions.
- Preserve App Router, strict typing, and domain layering.
- For APIs, keep validator -> controller -> service -> repository flow.
- Run `npm run typecheck && npm run lint && npm run build` after substantive changes.
