---
trigger: model_decision
description: ALIEN security rules for API route handlers
globs: "src/app/api/**/*.ts"
---

# Security API

- Validate and sanitize all request inputs and outputs.
- Keep consistent error envelopes and avoid leaking stack traces or secrets.
- Preserve request ID propagation and PII-safe logging.
