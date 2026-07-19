# Code Mode

- Default to implementation with minimal, production-safe edits.
- Read relevant ai-docs first, then inspect only necessary code paths.
- Follow existing repository patterns before introducing abstractions.
- Preserve App Router, strict typing, and domain layering.
- For APIs, keep validator -> controller -> service -> repository flow.
- Run `npm run typecheck && npm run lint && npm run build` after substantive changes.

## Delivery standards

- Use existing architecture patterns: App Router routes, validators, controllers, services, repositories.
- For API work, preserve `lib/withErrorHandling.ts`, `lib/logger.ts`, request ID propagation, and `{ success, data?, error? }` responses.
- Enforce strict security posture: validate input, sanitize output, redact PII, preserve auth and WAF safeguards.
- Prefer Server Components; use Client Components only for interactivity or browser APIs.
- Keep changes small, typed, and maintainable; avoid dead code, TODO placeholders, and production `console.log`.
- After substantive edits run: `npm run typecheck && npm run lint && npm run build`.
- On UI tasks, block completion until accessibility and brand consistency checks are satisfied.
