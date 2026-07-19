---
trigger: model_decision
description: ALIEN security rules for shared lib utilities
globs: "lib/**/*.ts"
---

# Security Lib

- Keep logger redaction and error-handling safety guarantees intact.
- Never log secrets, tokens, credentials, or medical identifiers in plaintext.
- Maintain safe defaults for shared security-related helpers.
