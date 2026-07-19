---
trigger: model_decision
description: ALIEN security rules for server domain and auth internals
globs: "src/server/**/*.ts"
---

# Security Server

- Reuse existing security modules for auth, WAF, encryption, and password policy.
- Enforce least privilege, RBAC boundaries, and audit-safe handling.
- Avoid introducing ad hoc security primitives or bypass paths.
