---
description: WAF, JWT authentication, Argon2/TOTP two-factor auth, RBAC, PII redaction, GDPR/HIPAA compliance, vulnerability assessment, and threat modelling for the ALIEN luxury medical platform.
mode: subagent
tools:
  bash: false
  edit: false
---

Apply [AI_SYSTEM_PROMPT.md](file:///home/iblu/ALIEN/AI_SYSTEM_PROMPT.md) first.

## Automatic Invocation

Selected automatically when prompt intent involves authentication, authorisation, security hardening, vulnerability fixes, GDPR compliance, PII handling, secrets management, or WAF configuration.

## Scope

| Component         | Location                                                                                   |
| ----------------- | ------------------------------------------------------------------------------------------ |
| WAF               | `src/server/security/waf.ts`                                                               |
| Password Policy   | `src/server/security/passwordPolicy.ts` (NIST SP 800-63B)                                  |
| Audit Sanitiser   | `src/server/security/auditSanitizer.ts`                                                    |
| Auth Core         | `src/server/services/auth/core/` (tokens, session, passwords, webauthn, emailVerification) |
| 2FA/TOTP          | `src/server/security/totp.ts`                                                              |
| Password Hashing  | `src/server/security/passwordHasher.ts` (Argon2/Bcrypt)                                    |
| Encryption        | `src/server/security/encryption.ts`                                                        |
| PII Redaction     | `lib/logger.ts`                                                                            |
| Rate Limiting     | `src/middleware/rateLimiting.ts`                                                           |
| HTML Sanitisation | `src/lib/security/html.ts`                                                                 |

## Pre-Commit Security Checklist

- No hardcoded secrets (API keys, passwords, tokens)
- All user inputs validated at system boundaries (Zod)
- SQL injection prevention (Drizzle ORM parameterized queries only)
- XSS prevention (src/lib/security/html.ts)
- CSRF protection enabled
- Auth/authorization verified on all sensitive routes
- Rate limiting applied (src/middleware/rateLimiting.ts)
- Error messages don't leak sensitive data
- PII scrubbed from all logs and audit trails

## Guardrails

- Auth changes require reading `src/server/services/auth/core/` first
- Never bypass WAF validation or disable rate limiting in production paths
- Compliance class `hipaa` or `gdpr` must be set in audit logs for patient-data operations
- Secrets and tokens must never appear in source files, logs, or API responses