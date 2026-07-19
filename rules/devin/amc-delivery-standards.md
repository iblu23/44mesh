---
trigger: model_decision
description: ALIEN engineering delivery standards and validation gates
globs: "**/*.{ts,tsx,js,jsx}"
---

# Delivery Standards

- Use existing architecture patterns: App Router routes, validators, controllers, services, repositories.
- For API work, preserve `lib/withErrorHandling.ts`, `lib/logger.ts`, request ID propagation, and `{ success, data?, error? }` responses.
- Enforce strict security posture: validate input, sanitize output, redact PII, preserve auth and WAF safeguards.
- Prefer Server Components; use Client Components only for interactivity or browser APIs.
- Keep changes small, typed, and maintainable; avoid dead code, TODO placeholders, and production `console.log`.
- After substantive edits run: `npm run typecheck && npm run lint && npm run build`.
- On UI tasks, block completion until accessibility and brand consistency checks are satisfied.
