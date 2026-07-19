# Security Remediation Guide

**Date:** 2026-03-05 (original audit) → 2026-07-04 (comprehensive update)
**Classification:** Reference — All original vulnerabilities remediated
**Status:** ✅ All 12 original findings resolved. Security infrastructure significantly expanded.

---

## Overview

This guide documents the remediation of the 7 Critical and 5 High severity vulnerabilities identified in the [Security Audit Report](../SECURITY_AUDIT_REPORT_2026-03-05.md). All original findings have been resolved and verified. The platform's security architecture has since expanded to include WAF, RBAC, multi-tenant isolation, CI security pipelines, and comprehensive PII redaction.

---

## Original Vulnerability Remediation Status

### Critical Fixes — All ✅ Resolved

| # | Vulnerability | Status | Implementation |
|---|--------------|--------|----------------|
| 1 | News API Authentication | ✅ Fixed | `src/app/api/news/auth.ts` — `requireNewsManage()` delegates to `requirePermission(request, 'news:write')` via shared `adminAuth.ts` |
| 2 | Services API Authentication | ✅ Fixed | `src/app/api/services/auth.ts` — `requireServicesManage()` delegates to `requirePermission(request, 'services:write')` |
| 3 | Procedure Update Authentication | ✅ Fixed | `src/app/api/procedures/auth.ts` — `requireProceduresManage()` checks `procedures:write` with `services:write` backward compat |
| 4 | JWT Secret Production Check | ✅ Fixed | `src/server/security/jwtSecret.ts` — `resolveJwtSecret()` with production fail-fast, dev fallback, min-length check (32 chars), `warnOnce` logging. `src/server/security/startupConfigValidation.ts` validates at boot |
| 5 | Testimonials Rate Limiting | ✅ Fixed | `src/app/api/testimonials/route.ts` — `checkRateLimit({ key: 'testimonials:${clientIp}', limit: 100, windowMs: 60_000 })` on GET handler |

### High Severity Fixes — All ✅ Resolved

| # | Vulnerability | Status | Implementation |
|---|--------------|--------|----------------|
| H1 | Error Stack Trace Exposure | ✅ Fixed | `src/lib/withErrorHandling.ts` — stack traces logged internally via `getSafeErrorLogDetails()`, client receives only `'Internal error'` + `requestId`. `ServiceError` class for typed errors |
| H2 | Privacy Endpoint Config Exposure | ✅ Fixed | `src/app/api/privacy/requests/route.ts` — GET requires `requireAdminRole()`, returns only public data (dataSubjectRights, SLA days, DPO status, Polish healthcare compliance). POST uses Zod validation + `createSafeLogContext()` |
| H3 | Dashboard Authentication | ✅ Fixed | `src/app/api/dashboard/analytics/route.ts` — uses `requireAdminRole` from `@/app/api/_lib/adminAuth`. All dashboard routes follow same pattern |
| H4 | Content-Locations Parameter Injection | ✅ Fixed | `src/app/api/content-locations/route.ts` — Zod schema validation (`createContentLocationSchema` with `.strict()`), `requireAdmin` auth guard, parameterized SQL queries with `query()` |

---

## Current Security Architecture

### Authentication & Authorization

| Component | Location | Description |
|-----------|----------|-------------|
| Admin Auth Library | `src/app/api/_lib/adminAuth.ts` (473 lines) | Bearer + cookie auth, DB user validation, role tampering detection, audit logging, permission checks |
| RBAC Engine | `src/server/security/rbac.ts` (414 lines) | Deny-by-default, role hierarchy (user < admin < superadmin), permission constants, superadmin-only hard-deny set |
| RBAC Middleware | `src/server/security/rbac.middleware.ts` (167 lines) | `withAdminGuard()`, `withSuperAdminGuard()`, `withPermissionGuard()` — composable guard factories |
| JWT Secret Management | `src/server/security/jwtSecret.ts` (127 lines) | `resolveJwtSecret()` / `getJwtSecret()` — production fail-fast, dev fallback, min-length validation, `warnOnce` |
| Password Hashing | `src/server/security/passwordHasher.ts` (67 lines) | Argon2id (configurable memory/time/parallelism), bcrypt backward compat with auto-rehash on verify |
| TOTP / 2FA | `src/server/security/totp.ts` (133 lines) | TOTP generation/verification (RFC 6238), QR code data URLs, backup recovery codes, device fingerprinting |
| Startup Validation | `src/server/security/startupConfigValidation.ts` (56 lines) | Boot-time validation of JWT secret, rate limiting config, cron secret |

**Auth guard pattern (all API routes):**

```typescript
import { requirePermission } from '@/app/api/_lib/adminAuth';

export async function POST(request: NextRequest) {
    const auth = await requirePermission(request, 'resource:write');
    if (!auth.allowed) return auth.response;
    // ... handler logic
}
```

**Per-domain auth wrappers:**

- `src/app/api/news/auth.ts` → `requireNewsManage` (news:write)
- `src/app/api/services/auth.ts` → `requireServicesManage` (services:write)
- `src/app/api/procedures/auth.ts` → `requireProceduresManage` (procedures:write + services:write fallback)
- `src/app/api/patient-content/auth.ts` → `requireAdmin` (admin role)
- `src/app/api/testimonials/auth.ts` → `requireAdmin` (admin role)

### Web Application Firewall (WAF)

**File:** `src/server/security/waf.ts` (1,106 lines)

| Rule Category | Rules | Description |
|---------------|-------|-------------|
| OWASP SQLi | `owasp-sqli-001`, `cf-sqli-001/002` | Union select, drop table, insert into, OR 1=1, comment injection |
| OWASP XSS | `owasp-xss-001`, `cf-xss-001` | Script tags, javascript: protocol, event handlers, document/window access |
| OWASP LFI/RFI | `owasp-lfi-rfi-001` | Path traversal, file:// PHP wrappers, /etc/passwd, /proc/self |
| OWASP CSRF | `owasp-csrf-001` | Origin/referer mismatch, sec-fetch-site cross-site, missing proof |
| PHI Protection | `phi-mrn-001`, `phi-icd10-001` | Medical record numbers, ICD-10 codes |
| HL7/FHIR Abuse | `fhir-abuse-001` | `$everything`, wildcard includes, excessive `_count` |
| Bot Management | `bot-mgmt-001` | Bot UA detection, missing browser signals, JS challenge bypass |
| Session Hijack | `session-hijack-001` | Token fingerprint drift (UA + IP change mid-session) |
| Geo-Blocking | `geo-block-001`, `cf-high-risk-country-001` | Allowed country list (PL, DE, GB, US, IE, NL, SE, NO, DK, FR, CH, AT, CZ, SK, LT, LV, EE), high-risk blocking (CN, RU, KP) |
| DDoS Rate Limit | `ddos-http-flood-001`, `ddos-slowloris-001` | Burst/sustained flood detection, slowloris header drip, tool signature matching |
| Virtual Patching | `virtual-patch-*` | Runtime regex patches via `WAF_VIRTUAL_PATCH_REGEX` env var |

**Modes:** `off` | `monitor` (default) | `enforce` — controlled by `WAF_MODE` env var. Enforce mode downgrades to monitor in development.

**Trusted admin CMS writes:** `isTrustedAdminCmsWrite()` relaxes OWASP/PHI heuristics for authenticated admin operations on procedures, translations, news, SEO command center, and AI content generators to reduce false positives.

### Rate Limiting

**File:** `src/server/utils/rateLimit.ts` (384 lines)

| Algorithm | Function | Use Case |
|-----------|----------|----------|
| Token Bucket | `checkTokenBucketRateLimit()` / `checkRateLimit()` | Default — smooth traffic with burst allowance |
| Sliding Window | `checkSlidingWindowRateLimit()` | WAF flood detection, precise time-window enforcement |
| Fixed Window | `checkFixedWindowRateLimit()` | Simple per-minute counters |
| IP Lockout | (internal) | Login brute-force protection |

All stores use `globalThis` for HMR persistence, auto-prune at 5,000 entries, and support configurable limits/windows via env vars.

### PII Redaction & Audit Sanitization

| Component | Location | Coverage |
|-----------|----------|----------|
| Sensitive Data Sanitizer | `src/lib/sanitizeSensitiveData.ts` (105 lines) | Bearer tokens, JWTs, connection strings, query secrets, Stripe keys, emails, phones, IPv4/IPv6, SSN, PESEL, passports, IBAN, credit cards, env assignments |
| Audit Detail Sanitizer | `src/server/security/auditSanitizer.ts` (97 lines) | GDPR Art. 25/32 + HIPAA §164.312(b) compliant — recursive key redaction, Bearer/JWT scrubbing, circular reference guard, max depth 8 |
| Safe Error Logging | `src/lib/safeErrorLog.ts` (45 lines) | Extracts `errorName`, `errorMessage`, `errorCode`, `statusCode` — never exposes stack traces to clients |
| Safe Log Context | `src/lib/safeLogContext.ts` | Allowlist-based log context builder for GDPR-sensitive endpoints |

### HTML Sanitization

**File:** `src/lib/security/html.ts` (158 lines)

- Allowlist-based tag filtering (`p`, `br`, `ul`, `ol`, `li`, `strong`, `em`, `b`, `i`, `h2`, `h3`, `h4`, `blockquote`, `a`)
- Dangerous block stripping (`script`, `style`, `iframe`, `object`, `embed`, `form`, `svg`, `math`, `meta`, `link`, `base`)
- URL sanitization (`javascript:`, `data:`, `vbscript:` blocked; only `http:`, `https:`, `mailto:`, `tel:`, root-relative, fragment allowed)
- Control character removal, HTML entity escaping, `rel="noopener noreferrer nofollow"` on external links

### Multi-Tenant Security

| Component | Location | Description |
|-----------|----------|-------------|
| Tenant Context | `src/server/context/tenantContext.ts` (353 lines) | ALS-based per-request tenant config, DB → file → env → defaults resolution, Zod validation, 60s cache |
| Tenant Resolver | `src/server/context/tenantResolver.ts` (199 lines) | 6-signal resolution: header-slug → header-id → JWT claim → subdomain → env → default. Edge-safe, no DB calls |
| Tenant Scope | `src/server/context/tenantScope.ts` (59 lines) | `TenantScope` primitive for repository-layer `WHERE tenant_id = ?` filtering |
| Tenant Request Wrapper | `src/server/context/withTenantRequest.ts` (104 lines) | Route handler wrapper: resolves tenant, loads config, binds ALS, creates DI container |
| Leak Scanner | `src/server/security/leakScanner.ts` (56 lines) | Runtime cross-tenant leak detection — scans query results for wrong-tenant rows |
| Audit Trail Service | `src/server/services/compliance/auditTrailService.ts` (99 lines) | Tamper-evident audit log with SHA-256 chain integrity verification |
| Tenant-Scoped Repos | `src/server/repositories/createTenantScopedRepository.ts` | Factory for automatic tenant_id filtering on all queries |

### ESLint Security Rules

**Config:** `eslint.config.js` — 8 custom rules under `eslint-rules/`

| Rule | Severity | Purpose |
|------|----------|---------|
| `no-direct-db-in-routes` | `error` | Prevents direct `db` import in API routes — enforces repository layer |
| `no-service-db-import` | `error` | Prevents service layer from importing DB directly |
| `no-service-http-import` | `error` | Prevents service layer from importing Next.js HTTP types |
| `no-cross-tenant-query` | (available) | Flags queries on tenant-scoped tables missing `tenant_id` in `.where()` |
| `no-alien-literals` | `warn` | Prevents hardcoded clinic-specific literals (NAP, phone, domain) |
| `no-direct-env-access` | `warn` | Prevents raw `process.env` access outside config layer |
| `no-unvalidated-body` | `warn` | Flags `request.json()` without Zod validation |
| `no-feature-cross-imports` | `warn` | Prevents cross-feature module imports |
| `no-deprecated-theme-api` | `warn` | Flags deprecated legacy theme API usage (Phase 12.11) |

### CI/CD Security Pipeline

**File:** `.github/workflows/security.yml` (285 lines) — runs daily at 2 AM UTC + on PRs

| Job | Tool | Scope |
|-----|------|-------|
| Bandit Security Scan | `bandit` | Python source: `core/`, `growth/`, `infrastructure/`, `runtime/` — JSON + SARIF output, GitHub Security tab upload |
| Dependency Vulnerability Scan | `safety` | `requirements.txt` / `pyproject.toml` — known CVE checking |
| Secret Detection | `detect-secrets` | All files — baseline diffing for new secret detection |
| CodeQL Analysis | GitHub CodeQL | Python — `security-extended` + `security-and-quality` query packs |
| Security Summary | — | Aggregates all job results, fails on critical Bandit/CodeQL issues |

**Pre-commit hook:** `scripts/git-hooks/pre-commit` — verifies IDE config adapter sync via `npm run rules:check`

**CI pipeline:** `.github/workflows/ci.yml` — security scan stage runs after unit/integration tests pass

---

## Verification Tests

### Authentication Tests

```bash
# Test without auth (should fail)
curl -X POST http://localhost:3000/api/news \
  -H "Content-Type: application/json" \
  -d '{"title":"Test"}'
# Expected: {"success":false,"error":"Unauthorized","code":"AUTH_UNAUTHORIZED"}

# Test with invalid auth (should fail)
curl -X POST http://localhost:3000/api/news \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer invalid_token" \
  -d '{"title":"Test"}'
# Expected: {"success":false,"error":"Unauthorized","code":"AUTH_UNAUTHORIZED"}

# Test with valid auth (should succeed)
curl -X POST http://localhost:3000/api/news \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer VALID_TOKEN" \
  -d '{"title":"Test"}'
# Expected: {"success":true,"data":{...}}
```

### Rate Limiting Tests

```bash
# Send 101 requests rapidly
for i in {1..101}; do
  curl http://localhost:3000/api/testimonials?limit=10
done

# Expected: Last request returns 429 Too Many Requests
```

### JWT Secret Tests

```bash
# Start server without JWT_SECRET in production mode
JWT_SECRET= npm run start:production

# Expected: Server fails to start with clear error message
```

### Cross-Tenant Leak Tests

```bash
npm run test -- --grep "Cross-Tenant Leak"
# Expected: All leak scanner + ESLint rule tests pass
```

### WAF Tests

```bash
npm run test -- --grep "WAF"
# Expected: All OWASP rule matching, rate limiting, and mode switching tests pass
```

---

## Verification Checklist

- [x] All 7 Critical vulnerabilities fixed
- [x] All 5 High severity issues fixed
- [x] Authentication tests pass
- [x] Rate limiting tests pass
- [x] JWT secret validation works
- [x] WAF operational (monitor mode by default)
- [x] RBAC deny-by-default enforced
- [x] PII redaction active in logs
- [x] Multi-tenant isolation enforced
- [x] CI security pipeline operational
- [x] ESLint security rules enforced
- [x] Build succeeds (`npm run build`)
- [x] TypeScript check passes (`npm run typecheck`)
- [x] Lint passes (`npm run lint`)

---

## Remaining Security Work

Based on `ai-docs/NEXT_STEPS.md` priorities:

| Priority | Area | Status | Notes |
|----------|------|--------|-------|
| P1 | Security monitoring | ~55% | CI workflows + ESLint rules + pre-commit shipped. Runtime intrusion detection and security dashboard pending |
| P5 | Accessibility & compliance | ~20% | WCAG AAA audit, GDPR documentation portal, HIPAA compliance documentation pending |

### Recommended Next Steps

1. **Runtime intrusion detection** — Real-time alerting on WAF anomaly scores, repeated auth failures, and session hijack signals
2. **Security dashboard** — Admin UI for viewing WAF events, auth failures, audit trail, and tenant security posture
3. **WAF enforce mode rollout** — Transition from `monitor` to `enforce` in production after sufficient baseline data
4. **Penetration testing** — External audit to validate the expanded security surface
5. **GDPR documentation portal** — Public-facing privacy policy, data subject rights documentation, DPO contact information
6. **HIPAA compliance documentation** — BAA templates, PHI handling procedures, risk assessment documentation
7. **Rate limiting distributed store** — Migrate from in-memory to Redis for multi-instance deployments (warning emitted in production with `RATE_LIMIT_STORE=memory`)

---

## Security Architecture Diagram

```
Request → middleware.ts
              ↓
         WAF (waf.ts)
         ├── OWASP rules (SQLi, XSS, LFI/RFI)
         ├── CSRF bypass detection
         ├── Bot management
         ├── Session hijack detection
         ├── Geo-blocking
         ├── DDoS rate limiting
         └── Virtual patches
              ↓
         Rate Limiting (rateLimit.ts)
         ├── Token bucket
         ├── Sliding window
         └── IP lockout
              ↓
         Tenant Resolution (tenantResolver.ts)
         ├── Header → JWT → Subdomain → Env → Default
         └── ALS context binding (tenantContext.ts)
              ↓
         Auth Guard (adminAuth.ts / rbac.middleware.ts)
         ├── Token verification (JWT)
         ├── DB user validation
         ├── Role check (deny-by-default)
         └── Permission check (DB-aware)
              ↓
         Route Handler (withErrorHandling.ts)
         ├── Zod input validation
         ├── Repository layer (tenant-scoped)
         ├── PII-safe logging (sanitizeSensitiveData.ts)
         └── Safe error responses (safeErrorLog.ts)
              ↓
         Audit Trail (auditTrailService.ts)
         └── Tamper-evident SHA-256 chain
```

---

## Emergency Contacts

If you encounter security issues:

- **Security Architecture:** This document + `src/server/security/`
- **Architecture Reference:** [Architecture Reference](ARCHITECTURE_REFERENCE.md)
- **API Patterns:** Refer to `src/app/api/_lib/adminAuth.ts`
- **WAF Configuration:** `WAF_MODE`, `WAF_ANOMALY_THRESHOLD`, `WAF_BLOCKED_IPS` env vars
- **RBAC Permissions:** `src/server/security/rbac.ts` — `PERMISSIONS` constant

---

**Status:** All original findings remediated. Security infrastructure expanded.
**Last Updated:** 2026-07-04
**Next Audit:** Recommended Q3 2026
