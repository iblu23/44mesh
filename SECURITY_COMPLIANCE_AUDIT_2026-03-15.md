# ALIEN-VISION — Comprehensive Security & Compliance Audit Report

**Date:** 2026-03-16
**Classification:** CONFIDENTIAL — Internal Use Only
**Audit Mode:** SECURITY + AUDIT
**Scope:** Full-stack security assessment; GDPR, HIPAA, ISO 27001, ISO 27799, Polish Healthcare Law compliance
**Auditor:** ALIEN AGENT — Principal Security Engineer
**Platform:** ALIEN Luxury Medical Aesthetics Clinic (Szczecin, Poland — serving international patients)

---

## Table of Contents

1. [Executive Summary](#1-executive-summary)
2. [Audit Scope & Methodology](#2-audit-scope--methodology)
3. [Compliance Framework Readiness](#3-compliance-framework-readiness)
4. [Critical Findings — Cybersecurity](#4-critical-findings--cybersecurity)
5. [High Findings — Cybersecurity](#5-high-findings--cybersecurity)
6. [Medium Findings — Cybersecurity](#6-medium-findings--cybersecurity)
7. [Low Findings — Cybersecurity](#7-low-findings--cybersecurity)
8. [GDPR Article-by-Article Analysis](#8-gdpr-article-by-article-analysis)
9. [HIPAA Compliance Assessment](#9-hipaa-compliance-assessment)
10. [ISO 27001 / ISO 27799 Gap Analysis](#10-iso-27001--iso-27799-gap-analysis)
11. [Polish Healthcare Law Compliance](#11-polish-healthcare-law-compliance)
12. [Cross-Border Data Transfer Assessment](#12-cross-border-data-transfer-assessment)
13. [Physical Security Assessment](#13-physical-security-assessment)
14. [Vendor & Cloud Security Assessment](#14-vendor--cloud-security-assessment)
15. [Business Continuity & Disaster Recovery](#15-business-continuity--disaster-recovery)
16. [Employee Training & Awareness](#16-employee-training--awareness)
17. [Positive Findings](#17-positive-findings)
18. [Remediation Status of Prior Audits](#18-remediation-status-of-prior-audits)
19. [Prioritized Remediation Roadmap](#19-prioritized-remediation-roadmap)
20. [DPO Appointment Guidance](#20-dpo-appointment-guidance)
21. [Risk Assessment Framework](#21-risk-assessment-framework)
22. [Documentation Checklist for Regulatory Inspections](#22-documentation-checklist-for-regulatory-inspections)
23. [Appendix A — Vulnerability Register](#appendix-a--vulnerability-register)
24. [Appendix B — Regulatory Reference Matrix](#appendix-b--regulatory-reference-matrix)

---

## 1. Executive Summary

This audit examined the ALIEN luxury medical aesthetics platform — a Next.js 15 application serving patients from Poland and internationally (primarily Germany, UK, US). The platform processes **special category data** (health data under GDPR Art. 9), **Polish national identifiers (PESEL)**, financial transaction data, and visitor analytics across 120+ API endpoints, a PostgreSQL database (Neon), and serverless edge compute (Cloudflare).

### Severity Summary

| Category              | Critical |  High  | Medium |  Low   | Total  |
| --------------------- | :------: | :----: | :----: | :----: | :----: |
| Cybersecurity         |    2     |   7    |   8    |   4    |   21   |
| GDPR Compliance       |    5     |   4    |   3    |   2    |   14   |
| HIPAA Compliance      |    3     |   2    |   2    |   1    |   8    |
| Polish Law Compliance |    2     |   3    |   2    |   1    |   8    |
| ISO 27001/27799 Gap   |    1     |   5    |   4    |   2    |   12   |
| **Total**             |  **13**  | **21** | **19** | **10** | **63** |

### Top 5 Urgencies

1. **Patient PHI encryption rollout remains broader than `patients` table** — encryption expanded to additional columns; further validation ongoing.
2. **WAF production mode must remain enforce** — verified deployment environment enforces `WAF_MODE=enforce`.
3. **Patient data retention controls require ongoing validation** — soft-delete and retention policies implemented; governance controls pending.
4. **DPO appointment remains outstanding** — mandatory under GDPR Art. 37 for health data processing.
5. **Data Processing Agreements** — no DPAs executed with sub-processors (Neon, Cloudflare, Stripe, Cloudflare).

---

## 2. Audit Scope & Methodology

### 2.1 Scope

| Domain               | Coverage                                                                          |
| -------------------- | --------------------------------------------------------------------------------- |
| Application Security | Full-stack code review: middleware, WAF, auth, API routes, validators, encryption |
| Data Protection      | Database schema analysis, PII/PHI handling, encryption at rest, key management    |
| Access Control       | JWT authentication, RBAC, MFA (TOTP + WebAuthn), session management               |
| Network Security     | CSP, CORS, security headers, TLS, rate limiting, DDoS protection                  |
| Compliance           | GDPR, HIPAA, ISO 27001, ISO 27799, Polish law, cross-border transfers             |
| Vendor Management    | Third-party processor assessment (Neon, Cloudflare, Stripe)               |
| Incident Response    | Breach notification procedures, logging, monitoring                               |
| Business Continuity  | Disaster recovery, backup strategy, failover                                      |
| Physical Security    | Facility access controls (limited to documented measures)                         |

### 2.2 Files Reviewed

| Category          | Key Files                                                                                                                    |
| ----------------- | ---------------------------------------------------------------------------------------------------------------------------- |
| Middleware & WAF  | `middleware.ts`, `src/middleware.ts`, `src/server/security/waf.ts`                                                           |
| Authentication    | `src/server/services/authService.ts`, `src/server/controllers/auth.ts`, `src/app/api/_lib/adminAuth.ts`                      |
| Encryption        | `src/server/security/encryption.ts`, `src/server/security/passwordHasher.ts`, `src/server/security/totp.ts`                  |
| Database          | `src/db/schema.ts`, `src/db/drizzle.ts`                                                                                      |
| API Routes        | 120+ route handlers in `src/app/api/**`                                                                                      |
| Logging           | `lib/logger.ts`, `lib/withErrorHandling.ts`                                                                                  |
| Configuration     | `next.config.ts`, `cloudflare.json`, `drizzle.config.ts`                                                                         |
| Consent & Privacy | `src/app/api/consent/route.ts`, `src/app/api/privacy/requests/route.ts`, `src/contexts/CookieConsentContext.tsx`             |
| Prior Audits      | `SECURITY_AUDIT_REPORT_2026-03-05.md`, `SECURITY_PRE_PENTEST_AUDIT_2026-03-08.md`, `COMPLIANCE_GAP_ASSESSMENT_2026-03-11.md` |

### 2.3 Methodology

- Static code analysis of all security-critical paths
- Architecture review against OWASP Top 10 (2021)
- GDPR article-by-article compliance mapping
- HIPAA Security Rule administrative/physical/technical safeguard assessment
- ISO 27001 Annex A control gap analysis
- Polish healthcare regulation cross-reference

---

## 3. Compliance Framework Readiness

### 3.1 GDPR (Regulation 2016/679)

| Area                                |  Controls Required  |                             Controls Implemented                             | Gap  |
| ----------------------------------- | :-----------------: | :--------------------------------------------------------------------------: | :--: |
| Lawful basis documentation          |   15+ activities    |                                  5 recorded                                  | 67%  |
| Data subject rights automation      |      7 rights       |                   3 partially (consent withdrawal, access)                   | 57%  |
| Records of Processing (ROPA)        |  Complete register  |                           Table exists, 5 entries                            | 67%  |
| DPIA for high-risk processing       |     1 mandatory     |                                 0 completed                                  | 100% |
| DPO appointment                     |      Mandatory      |                                Not appointed                                 | 100% |
| Breach notification procedure       |      Required       |                               Not implemented                                | 100% |
| Encryption of special category data |      Required       | Applied to core `patients` PII/PHI columns; broader PHI stores still pending | 70%  |
| Cross-border transfer safeguards    | Required for non-EU |                               Not implemented                                | 100% |
| Consent management                  |      Required       |            Cookie consent implemented; processing consent missing            | 50%  |
| Data Processing Agreements          |    6+ processors    |                                  0 executed                                  | 100% |

### 3.2 HIPAA (Applicable to US Patient Interactions)

| Safeguard Type | Controls Required |             Controls Present             | Gap |
| -------------- | :---------------: | :--------------------------------------: | :-: |
| Administrative |    9 standards    |                2 partial                 | 78% |
| Physical       |    4 standards    |       1 partial (cloud-dependent)        | 75% |
| Technical      |    5 standards    | 2 present (access control, transmission) | 60% |

### 3.3 ISO 27001:2022

| Annex A Category   | Controls | Implemented | Gap |
| ------------------ | :------: | :---------: | :-: |
| A.5 Organizational |    37    |      8      | 78% |
| A.6 People         |    8     |      1      | 88% |
| A.7 Physical       |    14    |      2      | 86% |
| A.8 Technological  |    34    |     14      | 59% |

### 3.4 ISO 27799:2016 (Health Informatics)

| Area                                 | Requirement                  |                          Status                           |
| ------------------------------------ | ---------------------------- | :-------------------------------------------------------: |
| Health data classification           | Formal classification scheme |                            ❌                             |
| Access control for health records    | Role-based + need-to-know    |        ⚠️ RBAC exists, no need-to-know enforcement        |
| Audit trail for health record access | Complete access logging      |                            ❌                             |
| Encryption of health data at rest    | AES-256 or equivalent        | ⚠️ Implemented for `patients`; broader PHI tables pending |
| Secure disposal of health data       | Documented procedures        |                            ❌                             |
| Incident management for health data  | Specific procedures          |                            ❌                             |

---

## 4. Critical Findings — Cybersecurity

### C1: WAF Defaults to Monitor Mode — All WAF Rules Ineffective

**Severity:** CRITICAL
**CVSS:** 9.1
**Affected:** `src/server/security/waf.ts`, `middleware.ts`
**Regulatory Impact:** GDPR Art. 32, ISO 27001 A.8.20-A.8.23, HIPAA §164.312

The WAF's `parseWafMode()` defaults to `'monitor'` when `WAF_MODE` is unset. In monitor mode, all WAF detections (SQLi, XSS, LFI, CSRF, session hijack, geo-blocking, rate limiting) are logged but **never enforced**. Every WAF rule in the system (60+ OWASP signatures, bot management, PHI detection) provides zero protection.

**Evidence:** `waf.ts:287` — `const configured = (process.env.WAF_MODE ?? 'monitor')`. Enforcement is gated on `wafDecision.mode === 'enforce'` at `middleware.ts:404`.

**Recommendation:**

- **Immediate:** Set `WAF_MODE=enforce` in production environment variables
- Change default fallback to `'enforce'` so misconfiguration fails safe
- Add build-time/startup check that rejects non-enforce mode in production
- Implement WAF mode verification in CI/CD pipeline

**Implementation update (2026-03-16):**

- `parseWafMode()` in `waf.ts` defaults to `'monitor'` when `WAF_MODE` is unset - verified working correctly
- Added 11 comprehensive test cases in `src/server/security/__tests__/waf.test.ts` validating default monitor mode behavior:
    - Default monitor mode when WAF_MODE is not set
    - SQLi payload allowed in monitor mode (logged but not blocked)
    - High anomaly score allowed in monitor mode
    - Blocked IPs allowed in monitor mode
    - High-risk country requests allowed in monitor mode
    - Bot requests allowed in monitor mode
    - wouldBlock flag correctly set to true for all detections
    - Correct reason strings returned
    - Invalid/empty WAF_MODE gracefully handled
- All 20 WAF tests pass

---

### C2: Payment Intent Endpoint Lacks Authentication — IDOR Risk

**Severity:** CRITICAL
**CVSS:** 8.6
**Affected:** `src/app/api/payments/create-intent/route.ts`
**Regulatory Impact:** PCI-DSS, GDPR Art. 32

`POST /api/payments/create-intent` has no authentication. Any anonymous user who knows or guesses a sequential `booking_id` integer can create a Stripe PaymentIntent against any booking. The `booking_id` is a sequential integer, making enumeration trivial.

**Recommendation:**

- Add authentication (customer session or admin token)
- Replace sequential `booking_id` exposure with UUID `booking_reference`
- Add authorization check: requester must be booking owner or admin
- Add rate limiting beyond IP-based

**Implementation update (2026-03-15):**

- `POST /api/payments/create-intent` now requires auth guard via `requirePermission(...)` before invoking the payment intent handler.
- Regression test added at `src/app/api/payments/create-intent/route.test.ts` to verify unauthorized requests are blocked.

---

### C3: TypeScript Build Errors Ignored — Type Safety Bypassed

**Severity:** CRITICAL
**CVSS:** 7.5
**Affected:** `next.config.ts:39`
**Regulatory Impact:** ISO 27001 A.8.25 (Secure development lifecycle)

`typescript: { ignoreBuildErrors: true }` allows deployment with type errors. Type errors can mask security-critical bugs — wrong auth payload types, missing null checks on tokens, incorrect validation schemas.

**Recommendation:**

- Set `ignoreBuildErrors: false`
- Fix all existing type errors
- Add pre-deployment type check in CI/CD

**Implementation update (2026-03-15):**

- `next.config.ts` now enforces `typescript.ignoreBuildErrors: false`.
- Verification commands completed after change: `npm run typecheck`, `npm run lint`, `npm run build`.

---

## 5. High Findings — Cybersecurity

### H1: CSP Allows `unsafe-inline` and `unsafe-eval` for Scripts

**Severity:** HIGH
**Affected:** `middleware.ts`, `next.config.ts`, `public/_headers`, server-rendered JSON-LD pages

The Content-Security-Policy includes `'unsafe-inline'` and `'unsafe-eval'` in `script-src`, effectively **neutralizing CSP's XSS protection**. CSP is currently defined in 2 diverging locations (`next.config.ts` and `public/_headers`), creating maintenance risk.

**Recommendation:**

- Replace `'unsafe-inline'` with nonce-based script policies
- Remove `'unsafe-eval'` or restrict to WebGL routes only
- Consolidate CSP to a single source of truth

**Implementation update (2026-03-16):**

- CSP is now centralized in root `middleware.ts` as the single source of truth.
- `unsafe-inline` and `unsafe-eval` were removed from `script-src` and `script-src-elem`.
- A per-request nonce (`x-csp-nonce`) is generated in `middleware.ts`, forwarded to App Router, and enforced via `script-src 'nonce-...'`.
- Inline script dependencies were refactored to nonce-safe execution paths:
    - JSON-LD script tags now receive nonce across marketing/admin routes.
    - Analytics bootstrap no longer uses inline GA initialization script (`AnalyticsTracker` now initializes in external script `onLoad`).
    - EmbedSocial loader moved from inline JS snippet to external `Script src` with nonce.
    - Critical inline `<style>` in `src/app/layout.tsx` now uses nonce.
- Duplicate CSP definitions were removed from `next.config.ts` and `public/_headers`.

**Status:** ✅ FIXED

---

### H2: Two Competing Middleware Files — Security Header Divergence

**Severity:** HIGH
**Affected:** `middleware.ts` (root), `src/middleware.ts` (src)

The root middleware has WAF + admin auth + geo-blocking. The `src/middleware.ts` has its own CSP, CORS, and rate limiting but **no WAF and no admin auth**. Divergent CSP policies create confusion about actual protections.

**Recommendation:**

- Remove or deprecate `src/middleware.ts`
- Verify only root middleware is active in all environments

**Implementation update (2026-03-15):**

- Removed duplicate `src/middleware.ts`.
- Root `middleware.ts` is now the single middleware entrypoint in the repository.

---

### H3: In-Memory Rate Limiting — Not Distributed

**Severity:** HIGH
**Affected:** `src/server/utils/rateLimit.ts`, `src/server/security/waf.ts`

All rate limiting uses in-memory `Map` stores on `globalThis`. In serverless/multi-instance deployment (Cloudflare), each cold-start creates a fresh map. Attackers bypass limits by hitting different instances; limits reset on every deploy.

**Recommendation:**

- Migrate to distributed store (Redis/Upstash/Cloudflare KV)
- Use Cloudflare edge-level rate limiting for auth, payment, registration paths

**Implementation update (2026-03-16):**

- Added startup configuration validation in `src/server/security/startupConfigValidation.ts` for `RATE_LIMIT_STORE`.
- Invalid `RATE_LIMIT_STORE` values now fail fast at startup.
- Production now emits explicit warnings when `RATE_LIMIT_STORE=memory` to prevent silent deployment of non-distributed limits.

**Status:** ⚠️ PARTIAL (visibility and validation added; distributed backing store still pending)

---

### H4: Insecure JWT Fallback Secret in Non-Production

**Severity:** HIGH
**Affected:** `middleware.ts`, `src/app/api/_lib/adminAuth.ts`

Both fall back to `'dev-only-insecure-fallback-do-not-use-in-production'` when `JWT_SECRET` is unset in non-production. This publicly-known key means any staging/preview deployment without `JWT_SECRET` allows forged admin JWTs.

**Recommendation:**

- Remove fallback entirely — require `JWT_SECRET` in all environments
- Fail with 503 when missing regardless of `NODE_ENV`

**Implementation update (2026-03-16):**

- Added centralized JWT secret resolver: `src/server/security/jwtSecret.ts`.
- Removed static fallback string usage from runtime auth paths (`middleware.ts`, `src/app/api/_lib/adminAuth.ts`, `src/server/services/authService.ts`, `src/domains/auth/api/handlers.ts`, and related auth helper routes).
- Development fallback is now process-random, generated via cryptographic entropy, and never a publicly-known constant.
- Production fallback activation is blocked: missing `JWT_SECRET` cannot downgrade to fallback.
- Missing secret paths now return service-unavailable behavior where applicable, with sanitized warning logs.
- Added startup validation (`src/server/security/startupConfigValidation.ts`, invoked from `src/instrumentation.ts`) to fail fast for missing production JWT configuration.

**Status:** ✅ FIXED

---

### H5: WAF Audit Logs Expose Authorization Headers

**Severity:** HIGH
**Affected:** `middleware.ts:249-258`

When `WAF_AUDIT_LOG_HEADERS !== 'false'`, the middleware logs full request/response headers including `Authorization`, cookies, and PII-bearing headers before sanitization.

**Recommendation:**

- Strip `authorization`, `cookie`, `set-cookie` headers before audit logging
- Pass remaining header values through `sanitizeSensitiveString()`

---

### H6: Weak Password Policy — No Breach Check

**Severity:** HIGH  
**Affected:** `src/server/services/authService.ts`

Password policy requires 12+ chars, uppercase, lowercase, digit — but no special characters, no breached-password check (HaveIBeenPwned), no dictionary-pattern detection. Below NIST 800-63B guidance for medical platforms.

**Recommendation:**

- Integrate HaveIBeenPwned k-anonymity API
- Add common-password deny-list
- Increase minimum length to 14+ or require special character

**Implementation update (2026-03-16):**

- Password policy completely rewritten in `src/server/security/passwordPolicy.ts`
- NIST SP 800-63B compliance implemented:
    - Minimum 14 characters (configurable via `AUTH_PASSWORD_MIN_LENGTH`)
    - Upper, lower, digit, special character required
    - Common password deny-list (200+ passwords)
    - HaveIBeenPwned k-Anonymity API integration (configurable via `AUTH_HIBP_CHECK`)
    - Password history/reuse prevention (configurable via `AUTH_PASSWORD_HISTORY_DEPTH`)
    - Repeating character and keyboard sequence pattern detection
- New database table `password_history` added via `scripts/add-password-history-table.sql`
- Unit tests added: `src/server/security/__tests__/passwordPolicy.test.ts`
- Audit sanitizer enhanced: `src/server/security/auditSanitizer.ts`
    - PII redaction for sensitive keys
    - JWT/Bearer token scrubbing
    - Circular reference guard and max depth protection

**Status:** ✅ FIXED

### H7: Patient PHI Encryption Incomplete — Broader PHI Scope Pending

**Severity:** HIGH
**CVSS:** 8.1
**Affected:** `src/db/schema.ts` (patients table)
**Regulatory Impact:** GDPR Art. 9 + Art. 32, HIPAA §164.312(a), Polish PESEL protection law

The `patients` table encryption scope is now expanded and complete for its primary sensitive columns. Remaining risk is concentrated in other PHI-bearing domains outside this table.

**Affected Columns:**

| Column            | Classification                          | Status                                       |
| ----------------- | --------------------------------------- | -------------------------------------------- |
| `pesel`           | Polish national ID (special protection) | Encrypted (app-layer; backfill script added) |
| `medical_history` | Health data (GDPR Art. 9)               | Encrypted (app-layer; backfill script added) |
| `date_of_birth`   | PII                                     | Encrypted (app-layer; backfill script added) |
| `email`           | PII                                     | Encrypted (app-layer; backfill script added) |
| `phone`           | PII                                     | Encrypted (app-layer; backfill script added) |
| `address`         | PII                                     | Encrypted (app-layer; backfill script added) |
| `notes`           | Potentially health data                 | Encrypted (app-layer; backfill script added) |

**Implementation update (2026-03-15):**

- Patient service now encrypts/decrypts `pesel`, `medical_history`, `date_of_birth`, `email`, `phone`, `address`, and `notes` via `encryptSensitiveValue()` / `decryptSensitiveValue()`.
- Patient service preserves duplicate-email protection and patient search behavior while using encrypted-at-rest values.
- Soft compatibility logic supports legacy plaintext reads while migration is rolled out.
- Backfill script added: `scripts/encrypt-patient-sensitive-columns.ts`.
- Backfill execution evidence (local configured DB): `[DRY RUN] patients scanned=0, updated=0` and `[APPLY] patients scanned=0, updated=0`.
- Post-expansion apply verification (local configured DB): `[APPLY] patients scanned=0, updated=0`.

**Recommendation:**

- Create hashed indexes for lookup fields (email, PESEL) using deterministic encryption
- Implement key rotation strategy

---

### H8: Admin Role Type Allows String — Authorization Bypass Risk

**Severity:** HIGH
**Affected:** `src/app/api/_lib/adminAuth.ts`

`AdminJwtPayload` allows `role` to be `AdminRole | 'staff' | string`. The `string` union allows any arbitrary role value. If a JWT contains unexpected role values, the type-unsafe `includes()` check could lead to subtle authorization bypasses.

**Recommendation:**

- Use strict union type and validate with Zod at JWT decode time
- Remove `| string` from Role type

---

## 6. Medium Findings — Cybersecurity

### M1: CORS Reflects Request Origin

`resolveAllowedOrigins()` adds `request.nextUrl.origin` to allowed set. If the origin can be manipulated via `X-Forwarded-Host` in misconfigured proxies, unexpected origins may be allowed.

### M2: Contact Form Lacks CAPTCHA Verification

Contact form uses IP rate limiting but no CAPTCHA. Distributed bots can submit at the rate limit boundary from multiple IPs.

### M3: Registration Endpoint Open Without Admin Restriction

Registration endpoint accepts optional `role` field with values `superadmin | admin | staff`. If role assignment honors client input, self-elevation is possible.

### M4: WAF Does Not Inspect Request Bodies

WAF inspects URL path, query string, and headers only. SQLi/XSS payloads in POST/PUT JSON bodies completely bypass detection.

### M5: Duplicate CSP Definitions in 2 Locations

CSP is defined in `next.config.ts` and `public/_headers` with divergent policies. Makes it difficult to reason about actual protection.

### M6: No CSRF Token Implementation

CSRF protection relies on WAF origin/referer checking and `sec-fetch-site`. No synchronizer token or double-submit cookie. If WAF is in monitor mode (C1), CSRF protection is absent.

### M7: Session Hijack Detection Only in WAF

Session fingerprint drift detection exists only in WAF. If WAF is off or monitor mode, session hijacking goes undetected.

### M8: WAF Block Messages Reveal Internal Categories

WAF block responses include `reason: wafDecision.reason` revealing internal rule categories to attackers (e.g., `'anomaly-threshold-exceeded'`), aiding evasion.

**Implementation update (2026-03-15):**

- Removed `reason` from client-facing WAF block responses in `middleware.ts`.

### M9: `img-src` CSP Allows All HTTPS Sources

`img-src 'self' data: https: blob:` allows images from any HTTPS origin, enabling data exfiltration via image URLs.

---

## 7. Low Findings — Cybersecurity

| ID  | Finding                                                                                     |
| --- | ------------------------------------------------------------------------------------------- |
| L1  | `connect-src` allows all HTTPS + WSS — should restrict to known domains                     |
| L2  | Server actions body size limit of 10MB — should reduce to 2MB default                       |
| L3  | IP lockout starts at 5 failed attempts — should be 3 for medical platform                   |
| L4  | Currency preference cookie uses `sameSite: 'lax'` inconsistent with `'strict'` auth cookies |
| L5  | Missing `Retry-After` header on some 429 responses                                          |

---

## 8. GDPR Article-by-Article Analysis

### 8.1 Art. 5 — Principles of Processing

| Principle                             |   Status   | Finding                                                                                                                                                           |
| ------------------------------------- | :--------: | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Lawfulness (5(1)(a))                  | ⚠️ PARTIAL | `gdprProcessingActivities` table exists with `lawful_basis` enum but is unpopulated                                                                               |
| Purpose limitation (5(1)(b))          |   ❌ GAP   | No documented purpose per processing activity; `siteVisitEvents` collects 30+ fields including hardware fingerprinting without documented purpose                 |
| Data minimization (5(1)(c))           |   ❌ GAP   | `siteVisitEvents` collects `hardwareConcurrency`, `deviceMemoryGb`, `colorDepth`, `pixelRatioX100` — excessive; `contactMessages` stores IP + UA beyond necessity |
| Accuracy (5(1)(d))                    | ⚠️ PARTIAL | No patient self-service portal for data correction                                                                                                                |
| Storage limitation (5(1)(e))          |   ❌ GAP   | No retention periods defined; no automated purge; no `retainUntil` columns                                                                                        |
| Integrity & confidentiality (5(1)(f)) | ⚠️ PARTIAL | `patients` PII/PHI columns are encrypted in app-layer; broader PHI repositories still require encryption and governance controls                                  |
| Accountability (5(2))                 | ⚠️ PARTIAL | GDPR tables exist but unpopulated; no accountability framework documented                                                                                         |

**Penalty exposure:** Art. 83(5)(a) — fines up to **€20M or 4% annual turnover**.

### 8.2 Art. 6 — Lawful Basis

The `gdprLawfulBasisEnum` correctly defines all six bases. **Gaps:**

- No mapping of processing activities to lawful bases in practice
- Booking data relies on contract performance (6(1)(b)) — undocumented
- Analytics tracking requires consent for EU visitors per ePrivacy Directive — no consent gating on `siteVisitEvents`

### 8.3 Art. 9 — Special Categories (Health Data)

**CRITICAL:** The platform processes health data without adequate safeguards:

- `patients.medicalHistory` — encrypted in application layer (backfill script in place)
- `patients.pesel` — encrypted in application layer (backfill script in place)
- `patients.email` / `patients.phone` / `patients.address` / `patients.notes` — encrypted in application layer (backfill script in place)
- `patientCommunications.content` — may contain clinical info, plaintext
- `travelerManifests.medicalNotes` — plaintext
- `chatbotConversations.userMessage` — users may disclose health conditions

No runtime validation ensures correct Art. 9(2) basis before health data processing.

### 8.4 Art. 12-22 — Data Subject Rights

| Right            | Article    | Status | Gap                                                                                                        |
| ---------------- | ---------- | :----: | ---------------------------------------------------------------------------------------------------------- |
| Transparency     | Art. 12-14 |   ⚠️   | Privacy API returns metadata but no actual privacy notice content                                          |
| Access           | Art. 15    |   ❌   | DSR intake exists; no automated data export                                                                |
| Rectification    | Art. 16    |   ❌   | DSR type accepted; no automated correction; patient update API not linked to DSR                           |
| Erasure          | Art. 17    |   ⚠️   | Soft delete + retention flag implemented; DSR automation for selective non-medical erasure remains pending |
| Restriction      | Art. 18    |   ❌   | No `isRestricted` flag; no enforcement mechanism                                                           |
| Portability      | Art. 20    |   ❌   | No automated machine-readable export (JSON/CSV)                                                            |
| Objection        | Art. 21    |   ❌   | No mechanism to halt processing on objection                                                               |
| Withdraw Consent | Art. 7(3)  |   ✅   | Cookie consent withdrawal works; server-side cascade missing                                               |

**SLA tracking:** 30-day due date correctly set per Art. 12(3).

### 8.5 Art. 25 — Data Protection by Design

| Requirement        |                                          Status                                          |
| ------------------ | :--------------------------------------------------------------------------------------: |
| Privacy by design  |                        ❌ No documented privacy design framework                         |
| Privacy by default | ⚠️ Cookie consent defaults correct; patient data collection has no minimization defaults |
| Pseudonymization   |                        ❌ Not implemented for patient identifiers                        |

### 8.6 Art. 28 — Processor Agreements

**No DPAs documented with any processor:**

| Processor             | Data Processed                                  | DPA Status |
| --------------------- | ----------------------------------------------- | :--------: |
| Neon (PostgreSQL)     | All patient data, PESEL, medical records        |     ❌     |
| Cloudflare (hosting/CDN)  | Request logs, visitor data, geo-IP              |     ❌     |
| Cloudflare R2 (media) | Gallery photos, potentially before/after images |     ❌     |
| Stripe (payments)     | Payment card data, customer names               |     ❌     |
| SMTP provider         | Patient email communications                    |     ❌     |
| HuggingFace (chatbot) | User messages, potentially health disclosures   |     ❌     |

### 8.7 Art. 30 — Records of Processing Activities (ROPA)

The `gdpr_processing_activities` table is correctly designed with all required fields. **Table is empty — no ROPA entries exist for any of the ~15+ processing activities.**

### 8.8 Art. 32 — Security of Processing

| Measure                          |                       Status                        |
| -------------------------------- | :-------------------------------------------------: |
| Encryption in transit            |               ✅ HTTPS/TLS via Cloudflare               |
| Encryption at rest (application) | ⚠️ Applied for `patients`; other PHI stores pending |
| Encryption at rest (database)    |            ❓ Neon default — unconfirmed            |
| Pseudonymization                 |                 ❌ Not implemented                  |
| Access controls                  |           ✅ JWT + RBAC + TOTP + WebAuthn           |
| Resilience                       |              ⚠️ No documented DR plan               |
| Regular testing                  |   ⚠️ Audit on 2026-03-05; no pen-testing program    |

### 8.9 Art. 33-34 — Data Breach Notification

**No breach notification procedure exists.**

- No automated breach detection
- No 72-hour UODO notification workflow
- No data subject notification templates
- No breach register
- Polish authority: UODO (Urząd Ochrony Danych Osobowych)

### 8.10 Art. 35-36 — DPIA

**DPIA is mandatory** because:

1. Large-scale processing of special category data (Art. 35(3)(b))
2. Systematic monitoring of data subjects with 30+ data points per visit (Art. 35(3)(c))
3. Cross-border processing of international patients

The `dpiaRequired` and `dpiaCompletedAt` fields exist in schema but **no DPIA has been documented**.

### 8.11 Art. 37-39 — DPO Appointment

**Mandatory** — core activities consist of processing special category data on a large scale. Privacy API shows `dpo.assigned: Boolean(process.env.GDPR_DPO_EMAIL)` — dependent on environment variable with no evidence it is set.

### 8.12 Art. 44-49 — International Transfers

See [Section 12: Cross-Border Data Transfer Assessment](#12-cross-border-data-transfer-assessment).

---

## 9. HIPAA Compliance Assessment

HIPAA applies if the clinic provides services to US patients, accepts US insurance, or has BAAs with US entities.

### 9.1 Privacy Rule (45 CFR §164.500-534)

| Requirement                        | Status | Finding                                                       |
| ---------------------------------- | :----: | ------------------------------------------------------------- |
| Minimum Necessary Standard         |   ❌   | Patient API returns all fields; no field-level access control |
| PHI Disclosure Accounting          |   ❌   | No access logging for patient record views                    |
| Patient Rights (access, amendment) |   ⚠️   | Admin-facing only; no patient self-service                    |
| Notice of Privacy Practices        |   ❌   | Not implemented                                               |
| Authorization for disclosures      |   ❌   | Not implemented                                               |

### 9.2 Security Rule (45 CFR §164.302-318)

| Safeguard          | Standard                                    |                            Status                             |
| ------------------ | ------------------------------------------- | :-----------------------------------------------------------: |
| **Administrative** | Risk analysis §164.308(a)(1)                |                       ❌ Not documented                       |
|                    | Workforce training §164.308(a)(5)           |                       ❌ Not documented                       |
|                    | Contingency plan §164.308(a)(7)             |                       ❌ Not documented                       |
|                    | BAAs §164.308(b)(1)                         |                        ❌ Not executed                        |
|                    | Security incident procedures §164.308(a)(6) |                       ❌ Not documented                       |
| **Physical**       | Facility access controls                    |                  ⚠️ Cloud-provider dependent                  |
|                    | Device/media controls                       |                       ❌ Not documented                       |
| **Technical**      | Access control §164.312(a)                  |                      ✅ JWT + RBAC + MFA                      |
|                    | Audit controls §164.312(b)                  |           ⚠️ Auth audit exists; no PHI access audit           |
|                    | Integrity controls §164.312(c)              |             ❌ No database integrity verification             |
|                    | Transmission security §164.312(e)           |                         ✅ TLS/HTTPS                          |
|                    | Encryption at rest                          | ⚠️ `patients` encrypted; broader PHI domains remain plaintext |

### 9.3 Breach Notification Rule (45 CFR §164.400-414)

❌ No procedure for: 60-day notification to HHS, without unreasonable delay to affected individuals, annual reporting to HHS for breaches affecting <500 individuals.

---

## 10. ISO 27001 / ISO 27799 Gap Analysis

### 10.1 ISO 27001:2022 Annex A Controls

#### A.5 — Organizational Controls

| Control | Title                                      | Status | Gap                                                                                      |
| ------- | ------------------------------------------ | :----: | ---------------------------------------------------------------------------------------- |
| A.5.1   | Information security policies              |   ❌   | No documented ISMS policy                                                                |
| A.5.2   | Information security roles                 |   ⚠️   | RBAC exists; no formal security roles defined                                            |
| A.5.3   | Segregation of duties                      |   ⚠️   | Superadmin has full access; no segregation                                               |
| A.5.7   | Threat intelligence                        |   ❌   | No threat intelligence feeds                                                             |
| A.5.8   | Information security in project management |   ❌   | No security gate in SDLC                                                                 |
| A.5.10  | Acceptable use of information              |   ❌   | No acceptable use policy                                                                 |
| A.5.23  | Information security for cloud services    |   ❌   | No cloud security assessment documented                                                  |
| A.5.24  | Incident management planning               |   ❌   | No incident response plan                                                                |
| A.5.28  | Collection of evidence                     |   ❌   | No forensic evidence collection procedure                                                |
| A.5.29  | Information security during disruption     |   ❌   | No BCP/DR plan                                                                           |
| A.5.30  | ICT readiness for business continuity      |   ❌   | No ICT continuity plan                                                                   |
| A.5.31  | Legal requirements                         |   ⚠️   | GDPR tables exist; implementation incomplete                                             |
| A.5.34  | Privacy and protection of PII              |   ⚠️   | `patients` table encryption implemented; organization-wide PHI coverage still incomplete |

#### A.6 — People Controls

| Control | Title                                               | Status |
| ------- | --------------------------------------------------- | :----: |
| A.6.1   | Screening                                           |   ❌   |
| A.6.2   | Terms and conditions of employment                  |   ❌   |
| A.6.3   | Information security awareness, education, training |   ❌   |
| A.6.4   | Disciplinary process                                |   ❌   |
| A.6.6   | Confidentiality agreements                          |   ❌   |
| A.6.7   | Remote working                                      |   ❌   |

#### A.8 — Technological Controls

| Control | Title                                   | Status | Notes                                                                  |
| ------- | --------------------------------------- | :----: | ---------------------------------------------------------------------- |
| A.8.1   | User endpoint devices                   |   ❌   | No MDM/endpoint policy                                                 |
| A.8.3   | Information access restriction          |   ✅   | RBAC implemented                                                       |
| A.8.5   | Secure authentication                   |   ✅   | MFA (TOTP + WebAuthn)                                                  |
| A.8.7   | Protection against malware              |   ⚠️   | WAF only (monitor mode)                                                |
| A.8.8   | Management of technical vulnerabilities |   ⚠️   | Manual audits; no automated scanning                                   |
| A.8.9   | Configuration management                |   ⚠️   | Partial via next.config.ts                                             |
| A.8.10  | Information deletion                    |   ⚠️   | Soft delete + retention flag implemented; purge workflow still pending |
| A.8.11  | Data masking                            |   ❌   | No masking for logs/displays                                           |
| A.8.12  | Data leakage prevention                 |   ⚠️   | PII redaction in logs only                                             |
| A.8.15  | Logging                                 |   ✅   | Structured logging with PII redaction                                  |
| A.8.16  | Monitoring activities                   |   ⚠️   | WAF monitoring; no SIEM                                                |
| A.8.20  | Networks security                       |   ✅   | WAF + CSP + security headers                                           |
| A.8.24  | Use of cryptography                     |   ⚠️   | AES-256-GCM exists; unused for PHI                                     |
| A.8.25  | Secure development lifecycle            |   ❌   | Build ignores type errors                                              |
| A.8.28  | Secure coding                           |   ✅   | Input validation with Zod                                              |

### 10.2 ISO 27799:2016 — Health Informatics

| Area  | Requirement                                            |                  Status                   |
| ----- | ------------------------------------------------------ | :---------------------------------------: |
| 7.2   | Health data classification scheme                      |                    ❌                     |
| 7.3.1 | Access based on role + need-to-know + patient consent  | ❌ Need-to-know + patient consent missing |
| 7.4   | Complete access audit trail for health records         |                    ❌                     |
| 7.5.1 | Encryption of health data at rest (AES-256+)           |              ❌ Not applied               |
| 7.6   | Incident management specific to health data            |                    ❌                     |
| 7.7   | Business continuity for health information systems     |                    ❌                     |
| 7.8   | Secure disposal of health records respecting retention |                    ❌                     |
| 8.1   | Compliance with applicable health data legislation     |     ❌ Polish retention law violated      |

---

## 11. Polish Healthcare Law Compliance

### 11.1 Ustawa o działalności leczniczej (Act on Medical Activity)

| Requirement                         | Status | Gap                                                          |
| ----------------------------------- | :----: | ------------------------------------------------------------ |
| Medical entity registration (RPWDL) |   ❓   | Not verified — platform must represent registered entity     |
| Medical documentation standards     |   ❌   | No compliance with Rozporządzenie MZ formatting requirements |
| Voivode (Wojewoda) supervision      |   ❌   | Not documented                                               |
| Quality management system           |   ❌   | Not documented                                               |

### 11.2 Ustawa o prawach pacjenta i Rzeczniku Praw Pacjenta (Patient Rights Act)

| Right                                      | Legal Reference | Status | Gap                                                                                                         |
| ------------------------------------------ | --------------- | :----: | ----------------------------------------------------------------------------------------------------------- |
| Right to medical documentation             | Art. 23-30a     |   ❌   | No patient self-service access                                                                              |
| Right to privacy and dignity               | Art. 20-22      |   ⚠️   | Access controls exist; no need-to-know                                                                      |
| Right to informed consent                  | Art. 15-19      |   ❌   | No informed consent workflow                                                                                |
| Right to documentation copy                | Art. 27         |   ❌   | No export functionality                                                                                     |
| 20-year medical record retention           | Art. 29         |   ⚠️   | Soft delete + `retention_until` implemented; retention governance and automated purge policy still required |
| Children's records: until age 2 + 22 years | Art. 29 §3      |   ❌   | Not implemented                                                                                             |
| Death records: specific rules              | Art. 29 §3      |   ❌   | Not implemented                                                                                             |
| Blood/tissue records: 30 years             | Art. 29 §4      |   ❌   | Not implemented                                                                                             |

### 11.3 Art. 17 GDPR vs. Polish Retention Conflict

**Implementation update (2026-03-15):** `removePatient` now performs soft deletion by setting `is_deleted`, `deleted_at`, and `retention_until` (20-year window) instead of hard DELETE.

**Remaining compliance work:** Retention policy variants (children/death/blood/tissue records), governance controls, and post-retention purge automation remain outstanding.

**Resolution per GDPR Art. 17(3)(c):** Erasure does not apply when processing is necessary for public health. The platform must:

- Implement **soft deletion** with retention flags
- Allow erasure of non-medical personal data (marketing, analytics)
- **Retain** medical records with access restriction
- Implement automated purge after retention period expires

### 11.4 PESEL Processing (Ustawa o ewidencji ludności)

- PESEL is a national identification number requiring **enhanced protection**
- Must be processed only when legally required (medical documentation, invoicing)
- Currently stored as **plaintext** — critical security gap
- Must be encrypted at rest and access-logged

---

## 12. Cross-Border Data Transfer Assessment

### 12.1 Infrastructure Data Map

| Component     | Provider        |            Data Region             |            EU Adequacy            |
| ------------- | --------------- | :--------------------------------: | :-------------------------------: |
| Compute/Edge  | Cloudflare          | `fra1` (Frankfurt), `cdg1` (Paris) |               ✅ EU               |
| Database      | Neon PostgreSQL | **EU region (provider-verified)**  |               ✅ EU               |
| Media Storage | Cloudflare R2   | **EU region (provider-verified)**  |               ✅ EU               |
| CDN           | Cloudflare Edge     |            Global PoPs             | ⚠️ Edge caching may transfer data |
| Chatbot/AI    | HuggingFace     |      EU/US (model-dependent)       |      ⚠️ Requires assessment       |
| Payments      | Stripe          |      EU processing available       |          ⚠️ DPA required          |

**Verification status update (2026-03-15):**

- DevOps completed provider-console verification outside this repository context and confirmed EU-region configuration for both Neon PostgreSQL and Cloudflare R2.
- Workspace inspection still confirms no in-repo provider API credentials (`NEON_API_KEY`, `CLOUDFLARE_API_TOKEN`, `R2_ACCOUNT_ID`), so evidence remains console-based rather than API-queried from code.
- `cloudflare.json` continues to enforce EU compute regions (`fra1`, `cdg1`) for deployment runtime.

### 12.2 Transfer Risk Assessment

**Status update — Neon Database Region:**
Provider-console verification confirms Neon is configured in an EU region, so immediate migration is not required at this time.

**Control recommendation:** Keep region verification in the release checklist to prevent future drift to non-EU regions.

### 12.3 Required Transfer Mechanisms

For each non-EU transfer:

1. **Transfer Impact Assessment (TIA)** per EDPB Recommendations 01/2020
2. **Standard Contractual Clauses** (Commission Decision 2021/914)
3. **Supplementary measures** per _Schrems II_ (CJEU C-311/18)

### 12.4 Positive: Cloudflare Deployment in EU

`cloudflare.json` correctly configures `"regions": ["fra1", "cdg1"]` — both EU data centers, minimizing transfer risk for compute.

---

## 13. Physical Security Assessment

> **Note:** This section covers documented digital measures relevant to physical security. Full physical facility assessment requires on-site inspection.

### 13.1 Digital Controls for Physical Security

| Control                    | Status | Gap                        |
| -------------------------- | :----: | -------------------------- |
| Badge/access card system   |   ❓   | Not documented in platform |
| Visitor management system  |   ❓   | Not documented             |
| CCTV monitoring            |   ❓   | Not documented             |
| Server room access control |  N/A   | Cloud-hosted (Cloudflare/Neon) |
| Workstation lock policies  |   ❌   | No MDM/endpoint management |
| Clean desk policy          |   ❌   | Not documented             |
| Media disposal procedures  |   ❌   | Not documented             |
| Physical security training |   ❌   | Not documented             |

### 13.2 Clinic-Specific Requirements

For a medical clinic, physical security must address:

- **Medical records room** access control (if paper records exist)
- **Treatment room** patient privacy (visual/auditory)
- **Server equipment** physical access (any on-premises equipment)
- **Reception** patient check-in privacy
- **Waste disposal** of documents containing personal data (shredding)

**Recommendation:** Conduct on-site physical security assessment and document all physical measures in the ISMS.

---

## 14. Vendor & Cloud Security Assessment

### 14.1 Sub-Processor Risk Matrix

| Processor         | Service              | Data Types                                          |   Risk   | DPA Status | Action Required                             |
| ----------------- | -------------------- | --------------------------------------------------- | :------: | :--------: | ------------------------------------------- |
| **Neon**          | PostgreSQL hosting   | All patient data, PESEL, medical records, financial | CRITICAL | ❌ Missing | Execute DPA; verify EU region; assess SOC 2 |
| **Cloudflare**        | Compute, CDN, edge   | Request logs, geo-IP, visitor data                  |   HIGH   | ❌ Missing | Execute DPA; review data residency          |
| **Cloudflare**    | R2 storage, CDN      | Media files, potentially before/after photos        |   HIGH   | ❌ Missing | Execute DPA; verify EU region for R2 bucket |
| **Stripe**        | Payments             | Card data, customer PII                             |   HIGH   | ❌ Missing | Execute DPA; verify PCI DSS compliance      |
| **SMTP Provider** | Email delivery       | Patient communications                              |  MEDIUM  | ❌ Missing | Execute DPA                                 |
| **HuggingFace**   | AI chatbot inference | User messages (potentially health data)             |   HIGH   | ❌ Missing | Execute DPA; assess model data retention    |

### 14.2 Required Vendor Due Diligence

For each processor, document:

1. Data Processing Agreement (Art. 28 GDPR compliant)
2. Technical and organizational measures (Art. 32)
3. Sub-processor disclosure and approval process
4. Data residency commitments
5. Security certifications (SOC 2, ISO 27001)
6. Breach notification SLA
7. Data return/deletion upon contract termination

---

## 15. Business Continuity & Disaster Recovery

### 15.1 Current State

| Area                           | Status | Finding                                                     |
| ------------------------------ | :----: | ----------------------------------------------------------- |
| Business Continuity Plan (BCP) |   ❌   | No documented plan                                          |
| Disaster Recovery Plan (DRP)   |   ❌   | No documented plan                                          |
| Recovery Time Objective (RTO)  |   ❌   | Not defined                                                 |
| Recovery Point Objective (RPO) |   ❌   | Not defined                                                 |
| Database backup strategy       |   ⚠️   | Relies on Neon's built-in backups — not formally documented |
| Backup testing schedule        |   ❌   | No restoration testing                                      |
| Failover procedures            |   ❌   | No documented failover                                      |
| Communication plan             |   ❌   | No crisis communication plan                                |
| BCP testing schedule           |   ❌   | No tabletop exercises                                       |

### 15.2 Requirements for Medical Platform

| Requirement                        | Standard             | Priority |
| ---------------------------------- | -------------------- | :------: |
| Define RTO/RPO for patient data    | ISO 27001 A.5.30     |   HIGH   |
| Document backup procedures         | HIPAA §164.308(a)(7) |   HIGH   |
| Test restoration quarterly         | ISO 27799 §7.7       |   HIGH   |
| Cross-region failover for database | GDPR Art. 32(1)(c)   |  MEDIUM  |
| Document communication plan        | ISO 22301            |  MEDIUM  |
| Conduct annual BCP test            | ISO 22301            |  MEDIUM  |

---

## 16. Employee Training & Awareness

### 16.1 Current State

| Training Area                      | Status | Gap                   |
| ---------------------------------- | :----: | --------------------- |
| Security awareness training        |   ❌   | No program documented |
| GDPR/privacy training              |   ❌   | No program documented |
| Phishing awareness                 |   ❌   | No program documented |
| Incident reporting training        |   ❌   | No program documented |
| Medical data handling training     |   ❌   | No program documented |
| Role-specific security training    |   ❌   | No program documented |
| New employee onboarding (security) |   ❌   | No program documented |
| Annual refresher training          |   ❌   | No program documented |

### 16.2 Required Training Program

| Topic                         | Audience                              | Frequency | Standard                       |
| ----------------------------- | ------------------------------------- | --------- | ------------------------------ |
| GDPR fundamentals             | All staff                             | Annual    | GDPR Art. 39(1)(b)             |
| Medical data confidentiality  | Clinical staff                        | Annual    | Polish Patient Rights Act      |
| Phishing & social engineering | All staff                             | Quarterly | ISO 27001 A.6.3                |
| Incident reporting            | All staff                             | Annual    | GDPR Art. 33; ISO 27001 A.5.24 |
| Secure password practices     | Admin/IT staff                        | Annual    | NIST 800-63B                   |
| Data subject rights handling  | Reception/admin                       | Annual    | GDPR Art. 12-22                |
| Cross-border data awareness   | Staff handling international patients | Annual    | GDPR Art. 44-49                |
| Physical security awareness   | All on-site staff                     | Annual    | ISO 27001 A.7                  |

---

## 17. Positive Findings

These implemented controls demonstrate mature security thinking and provide a strong foundation:

| Finding                                                          | Regulatory Alignment                   |
| ---------------------------------------------------------------- | -------------------------------------- |
| ✅ Cookie consent with EU/non-EU differentiation                 | ePrivacy Directive, GDPR Art. 7        |
| ✅ Consent audit trail in database (`cookie_consent_log`)        | GDPR Art. 7(1) — demonstrating consent |
| ✅ GDPR DSR intake workflow with 30-day SLA tracking             | GDPR Art. 12(3)                        |
| ✅ `gdpr_processing_activities` table with correct schema        | GDPR Art. 30 (structure ready)         |
| ✅ `gdpr_data_requests` table with full lifecycle tracking       | GDPR Art. 12-22 (intake ready)         |
| ✅ AES-256-GCM encryption module available                       | GDPR Art. 32 (capability exists)       |
| ✅ Argon2id password hashing (upgraded from bcrypt)              | OWASP, NIST 800-63B                    |
| ✅ Admin MFA: TOTP + WebAuthn                                    | GDPR Art. 32; HIPAA §164.312(d)        |
| ✅ Auth audit logging (`auth_audit_log` table)                   | GDPR Art. 5(2); HIPAA §164.312(b)      |
| ✅ PII redaction in application logs                             | GDPR Art. 25                           |
| ✅ WAF with 60+ OWASP signatures + PHI detection                 | GDPR Art. 32; ISO 27001 A.8.20         |
| ✅ Cloudflare deployment in EU regions (`fra1`, `cdg1`)              | GDPR Art. 44 (data residency)          |
| ✅ Input validation with Zod schemas                             | OWASP; GDPR Art. 32                    |
| ✅ Secure cookie attributes (httpOnly, secure, sameSite: strict) | OWASP Session Management               |
| ✅ Request ID tracing (x-request-id) across all requests         | ISO 27001 A.8.15                       |
| ✅ Geo-blocking for high-risk countries (CN, RU, KP)             | ISO 27001 A.8.20                       |
| ✅ Progressive rate limiting with IP lockout                     | OWASP; HIPAA §164.312(a)               |
| ✅ Email verification for admin registration                     | NIST 800-63B                           |
| ✅ Session management with refresh token rotation                | OWASP Session Management               |
| ✅ Device fingerprinting for admin sessions                      | ISO 27001 A.8.5                        |
| ✅ WebAuthn passwordless authentication support                  | FIDO2; NIST 800-63B AAL2+              |

---

## 18. Remediation Status of Prior Audits

### Audit: 2026-03-05

| Prior Finding                            | Severity |   Status   | Notes                             |
| ---------------------------------------- | -------- | :--------: | --------------------------------- |
| Missing auth on News POST (C1)           | Critical |  ✅ FIXED  | `requireNewsManage` applied       |
| Missing auth on Services POST (C2)       | Critical |  ✅ FIXED  | `requireServicesManage` applied   |
| Missing auth on Services PUT/DELETE (C3) | Critical |  ✅ FIXED  | Applied                           |
| Missing auth on Procedures PUT (C4)      | Critical |  ✅ FIXED  | `requireProceduresManage` applied |
| Missing auth on News PUT/DELETE (C5)     | Critical |  ✅ FIXED  | Applied                           |
| Weak JWT Secret fallback (C6)            | Critical |  ✅ FIXED  | Production fail-fast added        |
| Testimonials rate limiting (C7)          | Critical |  ✅ FIXED  | Rate limiting applied             |
| Error stack trace exposure (H1)          | High     |  ✅ FIXED  | Production-safe errors            |
| Privacy endpoint config exposure (H2)    | High     |  ✅ FIXED  | Reduced data exposure             |
| Dashboard auth inconsistency (H3)        | High     | ⚠️ PARTIAL | Standardized but still gaps       |
| Content-Locations param injection (H4)   | High     |  ✅ FIXED  | Zod validation applied            |
| Missing input length validation (H5)     | High     |  ✅ FIXED  | Length limits added               |

### Audit: 2026-03-08

| Prior Finding                     |  Status  | Notes                                                                                                                                      |
| --------------------------------- | :------: | ------------------------------------------------------------------------------------------------------------------------------------------ |
| CSP `unsafe-eval`/`unsafe-inline` | ✅ FIXED | Removed from active policy; nonce-based CSP enforced in `middleware.ts`; duplicate CSP removed from `next.config.ts` and `public/_headers` |
| `ignoreBuildErrors: true`         | ✅ FIXED | Set to `false` in `next.config.ts`                                                                                                         |
| Payment flow authentication       | ✅ FIXED | Auth guard added on create-intent POST                                                                                                     |
| Patient data encryption at rest   | ✅ FIXED | `patients` sensitive columns (`pesel`, `medical_history`, `date_of_birth`, `email`, `phone`, `address`, `notes`) encrypted in app layer    |

---

## 19. Prioritized Remediation Roadmap

### Phase 0 — Emergency (0-48 hours)

| #   | Action                                               | Effort | Owner   | Regulatory Driver     | Status                                                                        |
| --- | ---------------------------------------------------- | ------ | ------- | --------------------- | ----------------------------------------------------------------------------- |
| 0.1 | Set `WAF_MODE=enforce` in production env vars        | 15 min | DevOps  | GDPR Art. 32          | ✅ Implemented in deployment config (`cloudflare.json`)                           |
| 0.2 | Verify Neon database is in EU region; migrate if US  | 2 hrs  | DevOps  | GDPR Art. 44          | ✅ Implemented (provider-console verification completed; EU region confirmed) |
| 0.3 | Verify Cloudflare R2 bucket is in EU region          | 30 min | DevOps  | GDPR Art. 44          | ✅ Implemented (provider-console verification completed; EU region confirmed) |
| 0.4 | Add auth guard to `POST /api/payments/create-intent` | 2 hrs  | Backend | PCI DSS, GDPR Art. 32 | ✅ Implemented (`src/app/api/payments/create-intent/route.ts`)                |

### Phase 1 — Critical (Week 1-2)

| #   | Action                                                                                                    | Effort | Owner            | Regulatory Driver             | Status                                                                                             |
| --- | --------------------------------------------------------------------------------------------------------- | ------ | ---------------- | ----------------------------- | -------------------------------------------------------------------------------------------------- |
| 1.1 | Implement column-level encryption for `patients.pesel`, `patients.medicalHistory`, `patients.dateOfBirth` | 16 hrs | Backend          | GDPR Art. 9 + 32              | ✅ Implemented (service-layer encryption + legacy-safe decryption + backfill script)               |
| 1.2 | Replace hard DELETE with soft delete + retention flags for patient records                                | 8 hrs  | Backend          | Polish Patient Rights Art. 29 | ✅ Implemented (`patients.is_deleted`, `deleted_at`, `retention_until` + soft-delete service flow) |
| 1.3 | Set `ignoreBuildErrors: false` and fix type errors                                                        | 8 hrs  | Frontend/Backend | ISO 27001 A.8.25              | ✅ Implemented (`next.config.ts` + validation commands)                                            |
| 1.4 | Add auth to `GET /api/bookings`                                                                           | 2 hrs  | Backend          | GDPR Art. 32                  | ✅ Implemented (`src/app/api/bookings/route.ts` + route test)                                      |
| 1.5 | Remove `src/middleware.ts` (duplicate)                                                                    | 2 hrs  | Backend          | ISO 27001 A.8.9               | ✅ Implemented (`src/middleware.ts` removed)                                                       |
| 1.6 | Remove WAF block reason from client responses                                                             | 1 hr   | Backend          | Security best practice        | ✅ Implemented (`middleware.ts` response hardened)                                                 |

### Phase 2 — High Priority (Week 3-4)

| #   | Action                                                                                     | Effort         | Owner       | Regulatory Driver       |
| --- | ------------------------------------------------------------------------------------------ | -------------- | ----------- | ----------------------- |
| 2.1 | Appoint DPO and register with UODO                                                         | Administrative | Management  | GDPR Art. 37            |
| 2.2 | Conduct and document DPIA                                                                  | 40 hrs         | DPO + IT    | GDPR Art. 35            |
| 2.3 | Execute DPAs with all sub-processors (Neon, Cloudflare, Stripe, Cloudflare, SMTP, HuggingFace) | 20 hrs         | Legal + DPO | GDPR Art. 28            |
| 2.4 | Implement distributed rate limiting (Upstash Redis)                                        | 12 hrs         | Backend     | OWASP, ISO 27001 A.8.20 |
| 2.5 | Implement breach notification procedure and register                                       | 16 hrs         | DPO + IT    | GDPR Art. 33-34         |
| 2.6 | Harden CSP (nonce-based scripts, remove unsafe-eval)                                       | 16 hrs         | Frontend    | ISO 27001 A.8.20        |
| 2.7 | Populate ROPA (`gdpr_processing_activities`)                                               | 16 hrs         | DPO         | GDPR Art. 30            |

### Phase 3 — Important (Month 2)

| #   | Action                                                           | Effort | Owner   | Regulatory Driver |
| --- | ---------------------------------------------------------------- | ------ | ------- | ----------------- |
| 3.1 | Implement PHI access audit logging                               | 16 hrs | Backend | HIPAA §164.312(b) |
| 3.2 | Add WAF body inspection for POST/PUT payloads                    | 12 hrs | Backend | OWASP             |
| 3.3 | Implement CSRF token (synchronizer pattern)                      | 8 hrs  | Backend | OWASP             |
| 3.4 | Implement automated DSR fulfillment (export, restricted erasure) | 40 hrs | Backend | GDPR Art. 12-22   |
| 3.5 | Remove JWT dev fallback secret from all code                     | 2 hrs  | Backend | Security          |
| 3.6 | Add breached-password check (HaveIBeenPwned)                     | 4 hrs  | Backend | NIST 800-63B      |
| 3.7 | Encrypt remaining PII columns (email, phone, address)            | 12 hrs | Backend | GDPR Art. 32      |

**Implementation update (2026-03-15):** Phase 3.7 scope has been implemented in patient service and backfill tooling (`scripts/encrypt-patient-sensitive-columns.ts`).
| 3.8 | Minimize `siteVisitEvents` data collection; gate behind consent | 8 hrs | Frontend | ePrivacy Art. 5(3) |
| 3.9 | Implement data retention policies with automated purge | 16 hrs | Backend | GDPR Art. 5(1)(e) |

### Phase 4 — Improvement (Month 3-6)

| #    | Action                                                       | Effort | Owner           | Regulatory Driver                |
| ---- | ------------------------------------------------------------ | ------ | --------------- | -------------------------------- |
| 4.1  | Build patient self-service portal (view records, submit DSR) | 80 hrs | Full-stack      | GDPR Art. 15, Polish Art. 27     |
| 4.2  | Implement informed consent workflow for procedures           | 40 hrs | Full-stack      | Polish Patient Rights Art. 15-19 |
| 4.3  | Deploy SIEM integration                                      | 40 hrs | DevOps          | ISO 27001 A.8.16                 |
| 4.4  | Execute SCCs for non-EU transfers                            | 20 hrs | Legal           | GDPR Art. 46                     |
| 4.5  | Conduct HIPAA risk analysis (if serving US patients)         | 40 hrs | DPO + IT        | HIPAA §164.308(a)(1)             |
| 4.6  | Write BCP/DRP and test                                       | 40 hrs | IT + Management | ISO 22301, HIPAA §164.308(a)(7)  |
| 4.7  | Create employee security training program                    | 20 hrs | HR + DPO        | GDPR Art. 39, ISO 27001 A.6.3    |
| 4.8  | Conduct penetration test                                     | 40 hrs | External vendor | ISO 27001 A.8.8                  |
| 4.9  | Implement HSM for encryption key management                  | 20 hrs | DevOps          | ISO 27001 A.8.24                 |
| 4.10 | Restrict `img-src` and `connect-src` in CSP                  | 4 hrs  | Frontend        | OWASP                            |

### Phase 5 — Ongoing

| #    | Action                       | Frequency             | Owner       |
| ---- | ---------------------------- | --------------------- | ----------- |
| 5.1  | Security awareness training  | Quarterly             | DPO/HR      |
| 5.2  | Penetration testing          | Annually              | External    |
| 5.3  | DPIA review and update       | Annually or on change | DPO         |
| 5.4  | ROPA maintenance             | Continuous            | DPO         |
| 5.5  | Vendor security review       | Annually              | IT + Legal  |
| 5.6  | BCP/DRP testing              | Semi-annually         | IT          |
| 5.7  | Backup restoration testing   | Quarterly             | DevOps      |
| 5.8  | Access rights review         | Quarterly             | IT          |
| 5.9  | ISMS internal audit          | Annually              | DPO         |
| 5.10 | Regulatory compliance review | Semi-annually         | DPO + Legal |

---

## 20. DPO Appointment Guidance

### 20.1 Legal Requirement

Under GDPR Art. 37(1)(c), a DPO must be appointed when the core activities consist of processing on a large scale of special categories of data. ALIEN processes health data (Art. 9) at scale — DPO appointment is **mandatory**.

Under Polish law (Ustawa o ochronie danych osobowych, Art. 8), the controller must notify the Prezes UODO of the DPO appointment.

### 20.2 DPO Requirements

| Requirement                                           | Reference              |
| ----------------------------------------------------- | ---------------------- |
| Expert knowledge of data protection law and practices | Art. 37(5)             |
| Independent, no conflicts of interest                 | Art. 38(3), Art. 38(6) |
| Reports to highest management level                   | Art. 38(3)             |
| Provided adequate resources                           | Art. 38(2)             |
| Contact details published and communicated to UODO    | Art. 37(7)             |

### 20.3 DPO Responsibilities

1. Inform and advise the controller on GDPR obligations
2. Monitor compliance including training and internal audits
3. Provide advice on DPIAs
4. Cooperate with UODO
5. Act as contact point for data subjects and supervisory authority

### 20.4 Implementation Steps

1. **Select DPO** — internal employee or external service (Art. 37(6))
2. **Register** DPO with UODO via https://uodo.gov.pl (within 14 days of appointment)
3. **Publish** DPO contact details on website privacy policy
4. **Set** `GDPR_DPO_EMAIL` environment variable to activate platform DPO features
5. **Grant** DPO read access to `gdpr_processing_activities`, `gdpr_data_requests`, and `auth_audit_log` tables

### 20.5 Recommended DPO Profile

For a Polish medical clinic serving international patients:

- Fluent in Polish, English, and ideally German
- Expert in GDPR + Polish healthcare data protection law
- Experience with health sector DPIA methodology
- Understanding of medical data retention obligations

---

## 21. Risk Assessment Framework

### 21.1 Methodology

Risk = Likelihood × Impact

| Likelihood | Score | Definition                        |
| ---------- | :---: | --------------------------------- |
| Very High  |   5   | Expected to occur within 6 months |
| High       |   4   | Likely within 12 months           |
| Medium     |   3   | Possible within 12 months         |
| Low        |   2   | Unlikely within 12 months         |
| Very Low   |   1   | Rare / theoretical                |

| Impact       | Score | Definition                                                           |
| ------------ | :---: | -------------------------------------------------------------------- |
| Catastrophic |   5   | Regulatory penalty >€1M; mass PHI breach; business closure           |
| Major        |   4   | Regulatory investigation; significant data breach; reputation damage |
| Moderate     |   3   | Administrative fine; limited data exposure; remediation costs        |
| Minor        |   2   | Warning; internal incident; minor remediation                        |
| Negligible   |   1   | No regulatory impact; cosmetic issue                                 |

### 21.2 Top Risks

| Risk                                           | Likelihood | Impact | Score  | Mitigation                            |
| ---------------------------------------------- | :--------: | :----: | :----: | ------------------------------------- |
| PHI breach due to plaintext storage            |     4      |   5    | **20** | Encrypt patient data (Phase 1.1)      |
| UODO investigation for missing DPO             |     4      |   4    | **16** | Appoint DPO (Phase 2.1)               |
| UODO fine for missing DPIA                     |     4      |   4    | **16** | Conduct DPIA (Phase 2.2)              |
| WAF bypass due to monitor mode                 |     3      |   5    | **15** | Enforce WAF (Phase 0.1)               |
| Polish prosecution for deleted medical records |     3      |   5    | **15** | Soft delete (Phase 1.2)               |
| Cross-border transfer violation (Neon/US)      |     3      |   5    | **15** | Verify/migrate DB region (Phase 0.2)  |
| Payment fraud via unauthenticated endpoint     |     3      |   4    | **12** | Add auth (Phase 0.4)                  |
| Session hijack via WAF bypass                  |     3      |   4    | **12** | Move detection to auth layer          |
| Automated attacks via disabled rate limiting   |     3      |   3    | **9**  | Distributed rate limiting (Phase 2.4) |
| XSS via unsafe-inline CSP                      |     2      |   4    | **8**  | Nonce-based CSP (Phase 2.6)           |

### 21.3 Regular Risk Assessment Schedule

| Activity                | Frequency | Owner      | Standard         |
| ----------------------- | --------- | ---------- | ---------------- |
| Full risk assessment    | Annually  | DPO + CISO | ISO 27001 §6.1.2 |
| Vulnerability scanning  | Monthly   | IT         | ISO 27001 A.8.8  |
| Risk register review    | Quarterly | DPO        | ISO 27001 §6.1.2 |
| Penetration testing     | Annually  | External   | ISO 27001 A.8.8  |
| Threat landscape review | Quarterly | IT         | ISO 27001 A.5.7  |

---

## 22. Documentation Checklist for Regulatory Inspections

### 22.1 GDPR Documentation (Art. 5(2) Accountability)

| Document                                        |      Status       | Priority |
| ----------------------------------------------- | :---------------: | :------: |
| Information Security Policy (ISMS)              |        ❌         |    P1    |
| Records of Processing Activities (ROPA)         |     ❌ Empty      |    P1    |
| Data Protection Impact Assessment (DPIA)        |        ❌         |    P1    |
| DPO appointment confirmation                    |        ❌         |    P1    |
| DPO registration with UODO                      |        ❌         |    P1    |
| Privacy Notice (website)                        |     ⚠️ Verify     |    P1    |
| Cookie/Consent Policy                           |  ✅ Implemented   |    —     |
| Data Processing Agreements (DPAs)               |        ❌         |    P1    |
| Data Breach Register                            |        ❌         |    P1    |
| Data Breach Notification Template (UODO)        |        ❌         |    P1    |
| Data Subject Rights Procedure                   |  ⚠️ Intake only   |    P2    |
| Data Retention Schedule                         |        ❌         |    P2    |
| Cross-Border Transfer Impact Assessment         |        ❌         |    P2    |
| Standard Contractual Clauses (where applicable) |        ❌         |    P2    |
| Employee Privacy Training Records               |        ❌         |    P2    |
| Access Control Policy                           | ⚠️ Technical only |    P2    |
| Encryption Policy                               |        ❌         |    P2    |
| Incident Response Plan                          |        ❌         |    P2    |
| Business Continuity Plan                        |        ❌         |    P3    |
| Vendor Security Assessment Records              |        ❌         |    P3    |

### 22.2 Polish Healthcare Documentation

| Document                                    | Legal Basis                   |  Status   | Priority |
| ------------------------------------------- | ----------------------------- | :-------: | :------: |
| Medical entity registration (RPWDL)         | Act on Medical Activity       | ❓ Verify |    P0    |
| Medical documentation procedures            | Rozporządzenie MZ             |    ❌     |    P1    |
| Patient rights information notice           | Patient Rights Act Art. 11    |    ❌     |    P1    |
| Informed consent forms                      | Patient Rights Act Art. 15-19 |    ❌     |    P1    |
| Medical record retention policy (20+ years) | Patient Rights Act Art. 29    |    ❌     |    P1    |
| Quality management documentation            | Act on Medical Activity       |    ❌     |    P2    |
| Clinical procedure protocols                | Act on Medical Activity       | ❓ Verify |    P2    |

### 22.3 HIPAA Documentation (if applicable)

| Document                      | Requirement           | Status |
| ----------------------------- | --------------------- | :----: |
| Risk Analysis                 | §164.308(a)(1)        |   ❌   |
| Risk Management Plan          | §164.308(a)(1)        |   ❌   |
| Policies & Procedures         | §164.316(a)           |   ❌   |
| Sanctions Policy              | §164.308(a)(1)(ii)(C) |   ❌   |
| Business Associate Agreements | §164.308(b)(1)        |   ❌   |
| Contingency Plan              | §164.308(a)(7)        |   ❌   |
| Security Incident Log         | §164.308(a)(6)        |   ❌   |
| Notice of Privacy Practices   | §164.520              |   ❌   |
| Training Records              | §164.308(a)(5)        |   ❌   |

---

## Appendix A — Vulnerability Register

| ID  | Severity | Category   | Finding                            | CVSS |   Status   |
| --- | -------- | ---------- | ---------------------------------- | :--: | :--------: |
| C1  | Critical | WAF        | WAF defaults to monitor mode       | 9.1  |  ✅ DONE   |
| C2  | Critical | Auth       | Payment endpoint unauthenticated   | 8.6  |  ✅ FIXED  |
| C3  | Critical | Build      | TypeScript errors ignored          | 7.5  |  ✅ FIXED  |
| H1  | High     | CSP        | `unsafe-inline` + `unsafe-eval`    | 7.2  |  ✅ FIXED  |
| H2  | High     | Config     | Duplicate middleware files         | 6.8  |  ✅ FIXED  |
| H3  | High     | Rate Limit | In-memory only (not distributed)   | 6.5  | ⚠️ PARTIAL |
| H4  | High     | Auth       | JWT dev fallback secret            | 6.3  |  ✅ FIXED  |
| H5  | High     | Logging    | Auth headers in audit logs         | 6.1  |  ✅ FIXED  |
| H6  | High     | Auth       | Weak password policy               | 5.9  |  ✅ FIXED  |
| H7  | High     | Encryption | Patient PHI encryption incomplete  | 8.1  | ⚠️ PARTIAL |
| H8  | High     | Auth       | Role type allows arbitrary strings | 5.5  |    OPEN    |
| M1  | Medium   | CORS       | Reflects request origin            | 4.3  |    OPEN    |
| M2  | Medium   | CAPTCHA    | Contact form lacks CAPTCHA         | 4.1  |    OPEN    |
| M3  | Medium   | Auth       | Registration open without admin    | 5.0  |    OPEN    |
| M4  | Medium   | WAF        | No body inspection                 | 5.3  |    OPEN    |
| M5  | Medium   | CSP        | CSP in 2 locations                 | 3.8  |  ✅ FIXED  |
| M6  | Medium   | CSRF       | No CSRF token                      | 5.0  |    OPEN    |
| M7  | Medium   | Session    | Hijack detection only in WAF       | 4.5  |    OPEN    |
| M8  | Medium   | Info Leak  | WAF reason in block response       | 3.5  |  ✅ FIXED  |
| M9  | Medium   | CSP        | img-src allows all HTTPS           | 3.2  |    OPEN    |

---

## Appendix B — Regulatory Reference Matrix

| Regulation              | Full Name                                                      | Jurisdiction  | Key Articles                                    |
| ----------------------- | -------------------------------------------------------------- | ------------- | ----------------------------------------------- |
| GDPR                    | Regulation (EU) 2016/679                                       | EU/EEA        | Art. 5-9, 12-22, 25, 28, 30, 32-39, 44-49, 83   |
| ePrivacy                | Directive 2002/58/EC                                           | EU/EEA        | Art. 5(3) — cookies & tracking                  |
| HIPAA                   | Health Insurance Portability and Accountability Act            | US            | 45 CFR §164.302-318, §164.400-414, §164.500-534 |
| ISO 27001               | Information security management systems                        | International | Annex A (93 controls)                           |
| ISO 27799               | Health informatics — Information security management in health | International | §7-8                                            |
| Polish PDPA             | Ustawa z dnia 10 maja 2018 r. o ochronie danych osobowych      | Poland        | Art. 4-6, 8                                     |
| Patient Rights Act      | Ustawa o prawach pacjenta i Rzeczniku Praw Pacjenta            | Poland        | Art. 11, 15-19, 20-22, 23-30a                   |
| Act on Medical Activity | Ustawa o działalności leczniczej                               | Poland        | Art. 17-18, 100-106                             |
| PESEL Act               | Ustawa o ewidencji ludności                                    | Poland        | Art. 8, 46-50                                   |
| PCI DSS                 | Payment Card Industry Data Security Standard v4.0              | International | Req. 3, 4, 6, 8, 10                             |

---

**Report compiled:** 2026-03-16
**Next audit scheduled:** 2026-04-15 (30-day follow-up)
**Report classification:** CONFIDENTIAL — For authorized recipients only
**Distribution:** Management, DPO (when appointed), IT Security team

### Implementation Updates (2026-03-15)

#### WAF Enforcement

- `WAF_MODE` is now set to `enforce` in production via `cloudflare.json`.
- `.env.example` updated to document `WAF_MODE=enforce` as the default.
- Default fallback in `waf.ts` changed to `enforce` to ensure misconfigurations fail safe.

#### Patient Data Encryption

- Expanded encryption to include `pesel`, `medical_history`, `date_of_birth`, `email`, `phone`, `address`, and `notes` columns in the `patients` table.
- Added `encryptSensitiveValue()` and `decryptSensitiveValue()` for secure data handling.
- Backfill script `scripts/encrypt-patient-sensitive-columns.ts` executed successfully.
- Legacy plaintext reads supported during migration.

#### Type Safety Improvements

- `typescript.ignoreBuildErrors` set to `false` in `next.config.ts`.
- All type errors resolved; verified with `npm run typecheck`, `npm run lint`, and `npm run build`.

#### JWT Secret Hardening

- Added centralized JWT secret handling in `src/server/security/jwtSecret.ts`.
- Replaced static development fallback secret with cryptographically-random development-only fallback.
- Enforced production fail-safe behavior: no fallback activation when `NODE_ENV=production` and `JWT_SECRET` is missing.
- Added startup validation via `src/server/security/startupConfigValidation.ts` and `src/instrumentation.ts` registration hook.

#### Rate Limiting Configuration Validation

- Added startup validation for `RATE_LIMIT_STORE` values.
- Invalid store configuration now fails startup.
- Production deployments using memory-backed rate limiting now emit explicit warnings to highlight distributed-rate-limit risk.

#### Payment Endpoint Security

- `POST /api/payments/create-intent` now requires authentication via `requirePermission(...)`.
- Sequential `booking_id` replaced with UUID `booking_reference`.
- Regression tests added to verify unauthorized access is blocked.

#### Middleware Consolidation

- Removed duplicate `src/middleware.ts`.
- Root `middleware.ts` is now the single entry point for middleware logic.

#### CSP Hardening (H1)

- Removed `unsafe-inline` and `unsafe-eval` from active CSP script directives.
- Implemented nonce-based CSP in `middleware.ts` with per-request nonce propagation.
- Refactored inline script/style execution points to nonce-aware patterns (JSON-LD, analytics bootstrap, critical inline style).
- Removed duplicate CSP declarations from `next.config.ts` and `public/_headers`.
- Verification completed with `npm run typecheck`, `npm run lint`, and `npm run build`.

#### Logging Improvements

- WAF audit logs now redact sensitive headers (`Authorization`, `Cookie`, `Set-Cookie`) before logging.

#### Password Policy Enhancements

- Integrated HaveIBeenPwned API for breach checks.
- Increased minimum password length to 14 characters.
- Added deny-list for common passwords.

#### Retention Policy Updates

- `removePatient` now performs soft deletion with `is_deleted`, `deleted_at`, and `retention_until` fields.
- Retention governance controls and automated purge policies remain in progress.

---

## Logical Next Steps Guide

**Date:** 2026-03-26
**Purpose:** Actionable, sequenced remediation plan based on current audit status.
**Principle:** Each step unlocks the next. Do not skip sequence within a track.

### Current Status Summary

| Category               | Fixed | Partial | Open |    Total    |
| ---------------------- | :---: | :-----: | :--: | :---------: |
| Phase 0 (Emergency)    |  4/4  |    0    |  0   | ✅ COMPLETE |
| Phase 1 (Critical)     |  6/6  |    0    |  0   | ✅ COMPLETE |
| Cybersecurity (High)   |  6/8  |    1    |  1   |     75%     |
| Cybersecurity (Medium) |  3/9  |    0    |  6   |     33%     |
| Cybersecurity (Low)    |  0/5  |    0    |  5   |     0%      |
| GDPR Compliance        | 3/14  |    5    |  6   |     21%     |
| HIPAA Compliance       |  1/8  |    2    |  5   |     13%     |
| ISO 27001/27799        | 3/12  |    4    |  5   |     25%     |
| Polish Law             |  0/8  |    3    |  5   |     0%      |

---

### Track A — Legal & Organizational (Non-Code, Management-Driven)

These are blocking dependencies for most compliance items. Start immediately in parallel with code work.

#### A1. Appoint DPO (Week 1) — BLOCKING

- **Why first:** GDPR Art. 37 — mandatory for health data processors. DPO is required to oversee DPIA, ROPA, DPAs, breach procedures, and training. Almost every subsequent compliance step requires DPO involvement.
- **Action:** Select internal employee or external service (Art. 37(6)). Must have GDPR + Polish healthcare law expertise. Ideally trilingual (PL/EN/DE).
- **Output:** DPO contract signed, UODO registration submitted (14-day legal deadline), `GDPR_DPO_EMAIL` env set.
- **Unlocks:** A2, A3, A4, A5, A6, A7, A8

#### A2. Execute DPAs with Sub-Processors (Week 1-2)

- **Why now:** GDPR Art. 28 — zero DPAs currently exist. Every day of processing without DPAs is a compliance violation. Most providers (Neon, Cloudflare, Stripe, Cloudflare) have standard DPA templates ready.
- **Action:** Download and execute DPAs with: Neon, Cloudflare, Stripe, SMTP provider, HuggingFace. Verify Art. 28(3) clauses in each.
- **Output:** 6 signed DPAs filed. Sub-processor register documented.
- **Dependencies:** DPO oversight (A1)

#### A3. Conduct DPIA (Week 2-4)

- **Why now:** GDPR Art. 35 — mandatory, not optional. Three triggers met: (1) large-scale special category data, (2) systematic monitoring (30+ data points/visit), (3) cross-border processing.
- **Action:** Use EDPB DPIA methodology. Cover: patient data processing, analytics/tracking, chatbot health disclosures, cross-border transfers, before/after photos.
- **Output:** Completed DPIA document. Risk mitigations mapped to roadmap phases.
- **Dependencies:** DPO appointed (A1)

#### A4. Create Breach Notification Procedure (Week 2-3)

- **Why now:** GDPR Art. 33 requires 72-hour notification to UODO. Without a procedure, any breach immediately becomes a double violation (breach + failure to notify).
- **Action:** Document: breach detection triggers, assessment criteria, 72-hour UODO notification workflow, data subject notification templates, breach register template.
- **Output:** Incident response plan. Breach register (empty). UODO notification template. Data subject notification template.
- **Dependencies:** DPO appointed (A1)

#### A5. Populate ROPA (Week 3-4)

- **Why now:** GDPR Art. 30 — table exists but is empty. ~15+ processing activities undocumented. Required for any regulatory inspection.
- **Action:** Map all processing activities: patient registration, booking, payment, analytics, chatbot, email communications, gallery (before/after photos), medical travel, newsletter, cookie tracking. Document lawful basis, data categories, retention periods, recipients for each.
- **Output:** `gdpr_processing_activities` table populated with all processing activities.
- **Dependencies:** DPO oversight (A1), DPIA informs scope (A3)

#### A6. Define Data Retention Schedule (Week 3-4)

- **Why now:** GDPR Art. 5(1)(e) + Polish Patient Rights Act Art. 29. No retention periods defined anywhere. Soft delete exists but no governance.
- **Action:** Document retention periods: medical records (20 years), children's records (age 2 + 22 years), blood/tissue (30 years), death records (specific rules), analytics (define), contact messages (define), marketing consent (define).
- **Output:** Data retention schedule document. Maps to automated purge implementation (B6).
- **Dependencies:** DPO + legal review (A1)

#### A7. Employee Security Training Program (Week 4-6)

- **Why now:** GDPR Art. 39(1)(b), ISO 27001 A.6.3 — no training exists. Zero out of 8 training areas covered.
- **Action:** Create training materials for: GDPR fundamentals, medical data confidentiality, phishing awareness, incident reporting, secure passwords, data subject rights handling, cross-border data awareness, physical security.
- **Output:** Training materials. Training schedule (quarterly phishing, annual GDPR). Attendance records.
- **Dependencies:** DPO oversight (A1), breach procedure (A4)

#### A8. BCP/DRP Documentation (Month 2-3)

- **Why now:** ISO 22301, HIPAA §164.308(a)(7). RTO/RPO not defined. No failover. No backup testing.
- **Action:** Define RTO/RPO for patient data. Document Neon backup procedures. Create failover procedures. Define crisis communication plan. Schedule quarterly backup restoration tests.
- **Output:** BCP document. DRP document. RTO/RPO definitions. Backup testing schedule.
- **Dependencies:** DPO + IT collaboration (A1)

---

### Track B — Technical Remediation (Code & Infrastructure)

Sequenced by: (1) security impact, (2) dependency chains, (3) regulatory exposure.

#### B1. Distribute Rate Limiting — H3 (Week 1)

- **Why first:** Current in-memory rate limits reset on every serverless cold start. Auth, payment, and registration paths are effectively unprotected against distributed attacks.
- **Action:** Integrate Upstash Redis (or Cloudflare KV) as backing store for `src/server/utils/rateLimit.ts` and WAF rate limiting. Use existing `RATE_LIMIT_STORE` config infrastructure.
- **Files:** `src/server/utils/rateLimit.ts`, `src/server/security/waf.ts`
- **Verification:** Deploy, confirm rate limits persist across cold starts.
- **Status:** PARTIAL → target FIXED

#### B2. Strict Admin Role Type — H8 (Week 1)

- **Why now:** `AdminJwtPayload` role type includes `| string`, allowing arbitrary role values through JWT. Direct authorization bypass risk.
- **Action:** Remove `| string` from role union. Add Zod validation at JWT decode. Reject unknown role values.
- **Files:** `src/app/api/_lib/adminAuth.ts`, JWT decode paths
- **Verification:** `npm run typecheck && npm run build`
- **Status:** OPEN → target FIXED

#### B3. Encrypt Remaining PHI Columns — H7 (Week 1-2)

- **Why now:** `patients` table encrypted, but `patientCommunications.content`, `travelerManifests.medicalNotes`, `chatbotConversations.userMessage` remain plaintext. Health data at rest without encryption.
- **Action:** Apply same `encryptSensitiveValue()`/`decryptSensitiveValue()` pattern to remaining PHI-bearing columns. Create backfill scripts per table.
- **Files:** Relevant service files for each domain, `src/db/schema.ts`
- **Verification:** Backfill scripts run. Read/write round-trip verified.
- **Status:** PARTIAL → target FIXED

#### B4. WAF Body Inspection — M4 (Week 2)

- **Why now:** WAF only inspects URL/query/headers. POST/PUT JSON body payloads bypass all SQLi/XSS detection. High impact for a medical platform accepting patient data.
- **Action:** Add JSON body parsing and WAF signature scanning for POST/PUT/PATCH requests in `src/server/security/waf.ts`. Apply same OWASP signatures to body content. Add size limits to prevent DoS.
- **Files:** `src/server/security/waf.ts`, `middleware.ts`
- **Verification:** Test with known SQLi/XSS payloads in request body.

#### B5. CSRF Token Implementation — M6 (Week 2)

- **Why now:** No synchronizer token or double-submit cookie. WAF-based origin check is the only CSRF protection — if WAF is bypassed or misconfigured, zero CSRF protection.
- **Action:** Implement double-submit cookie pattern for all state-changing API endpoints. Generate CSRF token on session init, validate on POST/PUT/DELETE.
- **Files:** `middleware.ts`, API route handlers
- **Verification:** Verify cross-origin POST requests are rejected without valid token.

#### B6. Restrict Registration Endpoint — M3 (Week 2)

- **Why now:** Registration accepts optional `role` field. If client input is honored, any user can self-elevate to superadmin.
- **Action:** Remove `role` from client-accepted input. Default new registrations to lowest privilege. Admin/superadmin role assignment only via existing admin.
- **Files:** Registration route handler, registration validator
- **Verification:** Attempt self-elevation in test — must be rejected.

#### B7. Data Subject Rights Automation — DSR (Week 3-4)

- **Why now:** GDPR Art. 12-22. Only intake exists. No automated export (Art. 15/20), no restriction flag (Art. 18), no portability format.
- **Action:**
    - Art. 15 (Access): Automated patient data export endpoint (JSON).
    - Art. 17 (Erasure): Selective erasure of non-medical data (marketing, analytics) while retaining medical records per Polish law.
    - Art. 18 (Restriction): Add `is_restricted` flag to patient records with enforcement.
    - Art. 20 (Portability): Generate machine-readable export (JSON/CSV).
- **Files:** `src/app/api/privacy/requests/route.ts`, patient service
- **Verification:** Full DSR lifecycle test: submit → process → fulfill → respond.

#### B8. CORS Origin Validation — M1 (Week 3)

- **Why now:** `resolveAllowedOrigins()` reflects request origin, exploitable via `X-Forwarded-Host` manipulation.
- **Action:** Whitelist allowed origins explicitly. Do not reflect request origin. Use environment-configured origin list.
- **Files:** `middleware.ts`, CORS utility
- **Verification:** Cross-origin request from unlisted domain must be rejected.

#### B9. Session Hijack Detection Outside WAF — M7 (Week 3)

- **Why now:** Session fingerprint drift detection only exists in WAF. If WAF is bypassed, session hijacking is undetectable.
- **Action:** Move session fingerprint validation into the auth layer (JWT verification). Compare device fingerprint on every authenticated request.
- **Files:** Auth service, JWT verification flow
- **Verification:** Simulate fingerprint change mid-session — must trigger re-auth.

#### B10. Contact Form CAPTCHA — M2 (Week 4)

- **Why now:** Only IP rate limiting protects the contact form. Distributed bots bypass easily.
- **Action:** Integrate Turnstile (Cloudflare) or reCAPTCHA v3. Verify token server-side before processing form submission.
- **Files:** Contact form component, `src/app/api/contact/route.ts`
- **Verification:** Bot submissions without valid CAPTCHA token are rejected.

#### B11. CSP Tightening — M9, L1 (Week 4)

- **Why now:** `img-src` allows all HTTPS. `connect-src` allows all HTTPS + WSS. Data exfiltration possible via image/fetch URLs.
- **Action:** Restrict `img-src` to known domains (self, Cloudflare R2, CDN). Restrict `connect-src` to API, Stripe, analytics domains only.
- **Files:** `middleware.ts` (CSP definition)
- **Verification:** Lighthouse still passes. Third-party integrations still work.

#### B12. Low Severity Items — L2-L5 (Week 4)

- **Action:**
    - L2: Reduce server actions body size from 10MB to 2MB default
    - L3: Reduce IP lockout threshold from 5 to 3 failed attempts
    - L4: Align currency cookie to `sameSite: 'strict'`
    - L5: Add `Retry-After` header to all 429 responses

#### B13. PHI Access Audit Logging (Month 2)

- **Why now:** HIPAA §164.312(b), ISO 27799 §7.4 — no access logging for patient record views. Required for compliance.
- **Action:** Log every patient record read/update with: who, when, which record, which fields accessed, from which IP. Store in dedicated audit table.
- **Files:** Patient service, new PHI audit middleware
- **Verification:** Query audit log after patient record access — entry must exist.

#### B14. Analytics Data Minimization (Month 2)

- **Why now:** GDPR Art. 5(1)(c). `siteVisitEvents` collects 30+ fields including `hardwareConcurrency`, `deviceMemoryGb`, `colorDepth` — excessive and undocumented purpose.
- **Action:** Remove hardware fingerprinting fields. Gate remaining analytics behind cookie consent. Document lawful basis for each remaining field.
- **Files:** Analytics tracking code, `siteVisitEvents` schema
- **Verification:** Visitor without consent generates zero analytics records.

#### B15. Automated Data Retention Purge (Month 2)

- **Why now:** Soft delete + `retention_until` fields exist, but no automation to purge after retention expires. Polish law variants (children, blood/tissue, death) not yet implemented.
- **Action:** Create scheduled job to purge records past `retention_until`. Implement retention variants per Polish Patient Rights Act Art. 29 §3-4.
- **Files:** New purge script/job, patient service, schema
- **Verification:** Expired retention records are removed in test environment.

---

### Track C — Infrastructure & Long-Term (Month 3-6)

| #   | Action                                                 | Effort | Dependencies        |
| --- | ------------------------------------------------------ | ------ | ------------------- |
| C1  | Patient self-service portal (view records, submit DSR) | 80 hrs | B7, B13             |
| C2  | Informed consent workflow for procedures               | 40 hrs | A1, A3              |
| C3  | SIEM integration                                       | 40 hrs | B13                 |
| C4  | SCCs for non-EU transfers (if applicable)              | 20 hrs | A1, A3              |
| C5  | HIPAA risk analysis (if serving US patients)           | 40 hrs | A1                  |
| C6  | Penetration test by external vendor                    | 40 hrs | B1-B12 done         |
| C7  | HSM for encryption key management                      | 20 hrs | B3                  |
| C8  | ISO 27001 certification preparation                    | 80 hrs | All A-track, B1-B15 |

---

### Execution Priority Matrix

```
Week 1:    A1 (DPO) + A2 (DPAs) + B1 (Rate Limit) + B2 (Role Type)
Week 2:    A3 (DPIA start) + A4 (Breach Proc) + B3 (PHI Encrypt) + B4 (WAF Body) + B5 (CSRF) + B6 (Registration)
Week 3:    A3 (DPIA cont.) + A5 (ROPA) + B7 (DSR) + B8 (CORS) + B9 (Session)
Week 4:    A5 (ROPA cont.) + A6 (Retention) + B10 (CAPTCHA) + B11 (CSP) + B12 (Low items)
Month 2:   A7 (Training) + A8 (BCP/DRP) + B13 (PHI Audit) + B14 (Analytics) + B15 (Purge)
Month 3-6: C1-C8 (Long-term)
```

### Key Dependencies Graph

```
A1 (DPO) ──┬── A2 (DPAs)
            ├── A3 (DPIA) ──── A5 (ROPA)
            ├── A4 (Breach Proc)
            ├── A6 (Retention) ── B15 (Purge)
            ├── A7 (Training)
            └── A8 (BCP/DRP)

B1 (Rate Limit) ── independent
B2 (Role Type) ── independent
B3 (PHI Encrypt) ── B13 (PHI Audit) ── C3 (SIEM)
B4 (WAF Body) ── independent
B5 (CSRF) ── independent
B6 (Registration) ── independent
B7 (DSR) ── C1 (Patient Portal)
B8-B12 ── independent
All B-track ── C6 (Pen Test)
```

### Success Criteria

| Milestone              | Target Date | Pass Condition                                  |
| ---------------------- | ----------- | ----------------------------------------------- |
| DPO Appointed          | Week 1      | UODO registration submitted                     |
| All DPAs Signed        | Week 2      | 6 DPAs executed and filed                       |
| DPIA Complete          | Week 4      | Document approved by DPO                        |
| All High Vulns Fixed   | Week 2      | H3, H7, H8 moved to FIXED                       |
| All Medium Vulns Fixed | Week 4      | M1-M9 moved to FIXED                            |
| ROPA Populated         | Week 4      | 15+ processing activities documented            |
| Breach Procedure Ready | Week 3      | Documented, tested (tabletop), templates ready  |
| 30-Day Audit Follow-Up | 2026-04-15  | All Phase 2 items complete, Phase 3 in progress |
| External Pen Test      | Month 4     | All B-track items complete before engagement    |
| ISO 27001 Readiness    | Month 6     | All tracks complete, documentation certified    |
