---
trigger: model_decision
description: ALIEN security rules for edge and platform config
globs: "{middleware.ts,next.config.ts}"
---

# Security Edge

- Preserve auth, WAF, request tracing, and security header behavior.
- Do not weaken middleware gating or allow unauthenticated sensitive flows.
- Keep defensive defaults and avoid exposing internal diagnostics in production.
