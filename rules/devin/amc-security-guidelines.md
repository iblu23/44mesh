---
trigger: model_decision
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
2. Use `/security-review` workflow
3. Fix CRITICAL issues before continuing
4. Rotate any exposed secrets
5. Review entire codebase for similar issues
6. Document the incident and remediation

## ALIEN-Specific Security Files

These files must remain intact and unmodified unless explicitly approved:
- `middleware.ts` — security headers, rate limiting
- `next.config.js` — CSP, security headers
- `lib/logger.ts` — PII redaction, structured logging
- `lib/withErrorHandling.ts` — error wrapping for API routes
