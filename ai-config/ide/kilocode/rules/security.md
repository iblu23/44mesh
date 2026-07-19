# Security Mode

## API route handlers

# Security API

- Validate and sanitize all request inputs and outputs.
- Keep consistent error envelopes and avoid leaking stack traces or secrets.
- Preserve request ID propagation and PII-safe logging.

## Server domain and auth

# Security Server

- Reuse existing security modules for auth, WAF, encryption, and password policy.
- Enforce least privilege, RBAC boundaries, and audit-safe handling.
- Avoid introducing ad hoc security primitives or bypass paths.

## Edge and platform config

# Security Edge

- Preserve auth, WAF, request tracing, and security header behavior.
- Do not weaken middleware gating or allow unauthenticated sensitive flows.
- Keep defensive defaults and avoid exposing internal diagnostics in production.

## Shared libraries

# Security Lib

- Keep logger redaction and error-handling safety guarantees intact.
- Never log secrets, tokens, credentials, or medical identifiers in plaintext.
- Maintain safe defaults for shared security-related helpers.
