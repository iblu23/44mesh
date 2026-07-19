---
name: alien-security
description: Security guidelines for the ALIEN luxury medical platform
---

# Security Guidelines

## Mandatory Security Checks

Before ANY commit:
- [ ] No hardcoded secrets (API keys, passwords, tokens)
- [ ] All user inputs validated with Zod schemas
- [ ] SQL injection prevention (parameterized queries via Drizzle)
- [ ] XSS prevention (sanitized HTML output)
- [ ] CSRF protection enabled on all mutation endpoints
- [ ] Authentication/authorization verified (JWT, RBAC, TOTP)
- [ ] Rate limiting on all API endpoints
- [ ] Error messages don't leak sensitive data or stack traces
- [ ] PII redacted in logs (no DOB, insurance IDs, medical free-text)
- [ ] GDPR/HIPAA compliance maintained

## Secret Management

```typescript
// NEVER: Hardcoded secrets
const apiKey = "sk-proj-xxxxx"

// ALWAYS: Environment variables with validation
const apiKey = process.env.OPENAI_API_KEY
if (!apiKey) {
  throw new Error('OPENAI_API_KEY not configured')
}
```

## Security Response Protocol

If security issue found:
1. STOP immediately
2. Fix CRITICAL issues before continuing
3. Rotate any exposed secrets
4. Review entire codebase for similar issues
5. Document the incident and remediation

## ALIEN-Specific Security Files

These files must remain intact and unmodified unless explicitly approved:
- `middleware.ts` — security headers, rate limiting
- `next.config.js` — CSP, security headers
- `lib/logger.ts` — PII redaction, structured logging
- `lib/withErrorHandling.ts` — error wrapping for API routes

## Always-On Mesh Engagement

This rule fires within Security mode but does NOT replace the always-on orchestrator.
The 31-system mesh is mandatory on every prompt. Apply the orchestrator contract
(`000-alien-orchestrator.md`) first, then apply these security guidelines.