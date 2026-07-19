# ALIEN Platform - Comprehensive Security Audit Report

**Date:** 2026-03-05  
**Auditor:** ALIEN AGENT (Security Mode)  
**Scope:** Full-stack security assessment focusing on authentication, authorization, input validation, error handling, and data exposure  
**Classification:** CONFIDENTIAL - Internal Use Only

---

## Executive Summary

This security audit identified **7 Critical**, **5 High**, **8 Medium**, and **4 Low** severity vulnerabilities across the ALIEN luxury medical platform. The most severe findings involve missing authentication controls on administrative endpoints that could allow unauthorized content manipulation, weak authorization patterns, and potential information disclosure through error messages.

**Immediate Action Required:**

- Fix missing authentication on `/api/news` POST endpoint
- Fix missing authentication on `/api/services` POST/PUT/DELETE endpoints
- Implement proper authorization checks in `updateProcedure` controller

---

## Vulnerability Summary by Severity

| Severity     | Count | Categories                                     |
| ------------ | ----- | ---------------------------------------------- |
| **Critical** | 7     | Authentication Bypass, Unauthorized Access     |
| **High**     | 5     | Authorization Weakness, Information Disclosure |
| **Medium**   | 8     | Input Validation, Error Handling, XSS          |
| **Low**      | 4     | Best Practices, Security Headers               |

---

## Critical Severity Findings

### C1: Missing Authentication on News Management Endpoints [CRITICAL]

**Affected Files:**

- [`src/app/api/news/route.ts`](src/app/api/news/route.ts:12)
- [`src/server/controllers/news.ts`](src/server/controllers/news.ts:172)

**Vulnerable Code:**

```typescript
// src/app/api/news/route.ts
export async function POST(request: NextRequest) {
    return createNews(request);  // NO AUTHENTICATION CHECK
}

// src/server/controllers/news.ts
export async function createNews(request: NextRequest) {
    try {
        const payload = await parseCreatePayload(request);
        const result = await createNewsInService(payload);  // NO AUTH CHECK
        // ...
    }
}
```

**Description:**
The `POST /api/news` endpoint allows anyone to create news articles without authentication. Similarly, `updateNews` and `removeNews` functions lack authentication checks.

**Impact:**

- Unauthorized content injection
- Potential defacement
- SEO manipulation
- Distribution of malicious content

**Remediation:**

```typescript
// src/app/api/news/route.ts
import { requireNewsManage } from './auth';

export async function POST(request: NextRequest) {
    const auth = await requireNewsManage(request);
    if (!auth.allowed) return auth.response;
    return createNews(request);
}

// src/server/controllers/news.ts
export async function createNews(request: NextRequest) {
    const auth = await requireNewsManage(request);
    if (!auth.allowed) return auth.response;
    // ... rest of function
}
```

---

### C2: Missing Authentication on Services Management Endpoints [CRITICAL]

**Affected Files:**

- [`src/app/api/services/route.ts`](src/app/api/services/route.ts:12)
- [`src/server/controllers/services.ts`](src/server/controllers/services.ts:121)

**Vulnerable Code:**

```typescript
// src/app/api/services/route.ts
export async function POST(request: NextRequest) {
    return createService(request);  // NO AUTHENTICATION CHECK
}

// src/server/controllers/services.ts
export async function createService(request: NextRequest) {
    try {
        const payload = await parseCreatePayload(request);
        const result = await createServiceInService(payload);  // NO AUTH CHECK
        // ...
    }
}
```

**Impact:**

- Unauthorized service creation/modification
- Pricing manipulation
- Service availability disruption

**Remediation:**

```typescript
// Add authentication check similar to other protected endpoints
import { requireServicesManage } from '@/app/api/services/auth';

export async function POST(request: NextRequest) {
    const auth = await requireServicesManage(request);
    if (!auth.allowed) return auth.response;
    return createService(request);
}
```

---

### C3: Missing Authentication on Services Update/Delete Endpoints [CRITICAL]

**Affected Files:**

- [`src/app/api/services/[slug]/route.ts`](src/app/api/services/[slug]/route.ts)
- [`src/server/controllers/services.ts`](src/server/controllers/services.ts:142)

**Vulnerable Code:**

```typescript
// src/server/controllers/services.ts
export async function updateService(request: NextRequest, slug: string) {
    try {
        const payload = await parseUpdatePayload(request);  // NO AUTH CHECK
        const result = await updateServiceInService(slug, payload);
        // ...
    }
}

export async function removeService(slug: string) {
    try {
        await deleteServiceInService(slug);  // NO AUTH CHECK
        // ...
    }
}
```

**Impact:**

- Complete service catalog manipulation
- Potential business disruption
- Malicious service injection

**Remediation:**

```typescript
export async function updateService(request: NextRequest, slug: string) {
    const auth = await requireServicesManage(request);
    if (!auth.allowed) return auth.response;
    // ... rest of function
}

export async function removeService(request: NextRequest, slug: string) {
    const auth = await requireServicesManage(request);
    if (!auth.allowed) return auth.response;
    // ... rest of function
}
```

---

### C4: Missing Authentication on Procedure Update Endpoint [CRITICAL]

**Affected Files:**

- [`src/app/api/procedures/[slugOrId]/route.ts`](src/app/api/procedures/[slugOrId]/route.ts:16)
- [`src/server/controllers/procedures.ts`](src/server/controllers/procedures.ts:350)

**Vulnerable Code:**

```typescript
// src/server/controllers/procedures.ts
export async function updateProcedure(request: NextRequest, slugOrId: string) {
    try {
        const user = verifyTokenFromRequest(request);  // Returns null if invalid, but doesn't block
        const payload = await parseUpdatePayload(request);
        const result = await updateProcedureInService(slugOrId, payload, user);
        // ... continues execution even if user is null
    }
}
```

**Description:**
The `verifyTokenFromRequest` function returns `null` for invalid tokens but the code continues execution. While the service layer might handle null users, this pattern is dangerous.

**Impact:**

- Potential unauthorized procedure modification
- Data integrity compromise

**Remediation:**

```typescript
export async function updateProcedure(request: NextRequest, slugOrId: string) {
    const auth = await requireServicesManage(request);
    if (!auth.allowed) return auth.response;

    try {
        const payload = await parseUpdatePayload(request);
        const result = await updateProcedureInService(slugOrId, payload, auth.user);
        // ...
    }
}
```

---

### C5: Missing Authentication on News Update/Delete Endpoints [CRITICAL]

**Affected Files:**

- [`src/app/api/news/[slug]/route.ts`](src/app/api/news/[slug]/route.ts)
- [`src/server/controllers/news.ts`](src/server/controllers/news.ts:197)

**Vulnerable Code:**

```typescript
// src/server/controllers/news.ts
export async function updateNews(request: NextRequest, slug: string) {
    try {
        const payload = await parseUpdatePayload(request);  // NO AUTH CHECK
        const result = await updateNewsInService(slug, payload);
        // ...
    }
}

export async function removeNews(slug: string) {
    try {
        await deleteNewsInService(slug);  // NO AUTH CHECK
        // ...
    }
}
```

**Remediation:**
Add `requireNewsManage` authentication checks to both functions.

---

### C6: Weak JWT Secret Fallback in Production [CRITICAL]

**Affected Files:**

- [`src/app/api/patient-content/auth.ts`](src/app/api/patient-content/auth.ts:9)
- [`src/app/api/procedure-categories/auth.ts`](src/app/api/procedure-categories/auth.ts:9)
- Multiple other auth.ts files

**Vulnerable Code:**

```typescript
const JWT_SECRET = process.env.JWT_SECRET;
const IS_PRODUCTION = process.env.NODE_ENV === 'production';
const EFFECTIVE_JWT_SECRET =
    JWT_SECRET || (IS_PRODUCTION ? null : 'dev-only-insecure-fallback-do-not-use-in-production');
```

**Risk:**
If `JWT_SECRET` is not set in production, authentication effectively becomes a no-op (returns null), but the application may not fail securely.

**Remediation:**
Add strict check at startup:

```typescript
if (IS_PRODUCTION && !JWT_SECRET) {
    throw new Error('JWT_SECRET environment variable is required in production');
}
```

---

### C7: Public Testimonials Endpoint Lacks Rate Limiting [CRITICAL]

**Affected Files:**

- [`src/app/api/testimonials/route.ts`](src/app/api/testimonials/route.ts:9)

**Vulnerable Code:**

```typescript
export async function GET(request: NextRequest) {
    try {
        const { searchParams } = request.nextUrl;
        const limit = parseInt(searchParams.get('limit') || '30');
        // No rate limiting on this public endpoint
        const { rows } = await query(
            `SELECT id, author, content, rating, procedure_name, review_date, source, created_at
             FROM testimonials
             WHERE is_visible = 1
             ORDER BY review_date DESC NULLS LAST, created_at DESC
             LIMIT $1`,
            [limit]
        );
        // ...
    }
}
```

**Impact:**

- Potential DoS via database query overload
- Data scraping at scale

**Remediation:**
Add rate limiting:

```typescript
import { checkRateLimit, getClientIp } from '@/server/utils/rateLimit';

export async function GET(request: NextRequest) {
    const clientIp = getClientIp(request);
    const rateLimit = checkRateLimit({
        key: `testimonials:${clientIp}`,
        limit: 100,
        windowMs: 60_000,
    });
    if (!rateLimit.allowed) {
        return error('Rate limit exceeded', 429);
    }
    // ... rest of function
}
```

---

## High Severity Findings

### H1: Error Messages May Leak Stack Traces [HIGH]

**Affected Files:**

- [`lib/withErrorHandling.ts`](lib/withErrorHandling.ts:54)

**Vulnerable Code:**

```typescript
log.error('API handler crash', {
    route: options.route,
    requestId,
    stack: error.stack, // Stack trace logged but may also be returned
    error,
    method: request.method,
});

return NextResponse.json(
    { message: 'Internal error', requestId }, // Safe response
    {
        status: 500,
        headers: {
            'x-request-id': requestId,
        },
    }
);
```

**Risk:**
While the response doesn't include the stack trace, some error handling paths may leak sensitive information. The logger properly redacts sensitive keys but stack traces could reveal internal file paths and implementation details.

**Remediation:**
Ensure all error responses in development vs production are properly differentiated:

```typescript
const message = process.env.NODE_ENV === 'production' ? 'Internal error' : error.message;
```

---

### H2: Privacy Requests Endpoint Exposes Internal Configuration [HIGH]

**Affected Files:**

- [`src/app/api/privacy/requests/route.ts`](src/app/api/privacy/requests/route.ts:43)

**Vulnerable Code:**

```typescript
export const GET = withErrorHandling(async (request: NextRequest) => {
    // Returns detailed internal configuration
    return NextResponse.json({
        success: true,
        data: {
            // ... extensive internal configuration details
            polishHealthcareCompliance: {
                medicalRecordRetentionYears: { minimum: 20, maximum: 30 },
                leastPrivilegeAccessControl: true,
                applicableStandardsAndCertifications: {
                    ISO_27001_STATUS: process.env.ISO_27001_STATUS ?? 'not_certified',
                    // ...
                },
            },
        },
    });
});
```

**Risk:**
Exposes internal compliance status, security measures, and configuration that could aid attackers in reconnaissance.

**Remediation:**

```typescript
// Only return necessary public information
export const GET = withErrorHandling(async (request: NextRequest) => {
    const auth = await requireAdmin(request); // Add auth check
    if (!auth.allowed) return auth.response;

    return NextResponse.json({
        success: true,
        data: {
            dataSubjectRights: ['access', 'rectification' /* ... */],
            requestSlaDays: 30,
            // Remove internal configuration details
        },
    });
});
```

---

### H3: Dashboard Endpoints Use Inconsistent Authentication [HIGH]

**Affected Files:**

- [`src/app/api/dashboard/analytics/route.ts`](src/app/api/dashboard/analytics/route.ts:119)
- [`src/app/api/dashboard/revenue/route.ts`](src/app/api/dashboard/revenue/route.ts:76)
- [`src/app/api/dashboard/stats/route.ts`](src/app/api/dashboard/stats/route.ts:117)

**Vulnerable Code:**

```typescript
// Each dashboard endpoint implements its own auth logic
function getBearerToken(request: NextRequest): string | null {
    const auth = request.headers.get('authorization');
    if (!auth) return null;
    const [scheme, token] = auth.split(' ');
    if (scheme !== 'Bearer' || !token) return null;
    // ...
}
```

**Risk:**

- Code duplication increases attack surface
- Inconsistent security implementations
- Potential for bypass in individual implementations

**Remediation:**
Create a unified dashboard authentication middleware:

```typescript
// src/app/api/dashboard/auth.ts
export async function requireDashboardAccess(request: NextRequest) {
    return requireAdmin(request); // Reuse centralized auth
}

// Use in all dashboard routes
export async function GET(request: NextRequest) {
    const auth = await requireDashboardAccess(request);
    if (!auth.allowed) return auth.response;
    // ...
}
```

---

### H4: Content-Locations Search Parameter Injection Risk [HIGH]

**Affected Files:**

- [`src/app/api/content-locations/route.ts`](src/app/api/content-locations/route.ts:140)

**Vulnerable Code:**

```typescript
if (search) {
    sql += ` AND (
        cl.title_variant ILIKE $${paramIndex} OR
        cl.description_variant ILIKE $${paramIndex} OR
        l.name ILIKE $${paramIndex} OR
        COALESCE(p.name, s.name, n.title, pc.title) ILIKE $${paramIndex}
    )`;
    params.push(`%${search}%`);
    paramIndex++;
}
```

**Risk:**
While parameterized queries are used (which prevents SQL injection), the search term is inserted with wildcards without sanitization, potentially allowing wildcard abuse that could impact performance or cause DoS.

**Remediation:**

```typescript
if (search) {
    // Sanitize search term
    const sanitizedSearch = search
        .replace(/[%_]/g, '\\$&') // Escape special LIKE characters
        .substring(0, 100); // Limit length

    sql += ` AND (
        cl.title_variant ILIKE $${paramIndex} OR
        cl.description_variant ILIKE $${paramIndex} OR
        l.name ILIKE $${paramIndex} OR
        COALESCE(p.name, s.name, n.title, pc.title) ILIKE $${paramIndex}
    )`;
    params.push(`%${sanitizedSearch}%`);
    paramIndex++;
}
```

---

### H5: Missing Input Length Validation on Multiple Endpoints [HIGH]

**Affected Files:**

- [`src/app/api/contact/route.ts`](src/app/api/contact/route.ts:34)
- [`src/app/api/testimonials/sync/route.ts`](src/app/api/testimonials/sync/route.ts:41)

**Vulnerable Code:**

```typescript
// src/app/api/contact/route.ts
const body = await request.json();
const { name, email, subject, message, captchaToken } = body;

if (!name || !email || !message) {
    return error('Name, email, and message are required', 400);
}
// No length validation before database insertion

await query(
    `INSERT INTO contact_messages (name, email, subject, message, captcha_token, created_at)
     VALUES ($1, $2, $3, $4, $5, NOW())`,
    [name, email, subject || null, message, captchaToken || null]
);
```

**Risk:**

- Database bloat from oversized inputs
- Potential DoS via extremely large payloads
- Storage exhaustion attacks

**Remediation:**

```typescript
const MAX_NAME_LENGTH = 100;
const MAX_EMAIL_LENGTH = 254;
const MAX_MESSAGE_LENGTH = 5000;

if (
    name.length > MAX_NAME_LENGTH ||
    email.length > MAX_EMAIL_LENGTH ||
    message.length > MAX_MESSAGE_LENGTH
) {
    return error('Input exceeds maximum allowed length', 400);
}
```

---

## Medium Severity Findings

### M1: Testimonials Sync Endpoint Lacks Comprehensive Validation [MEDIUM]

**Affected Files:**

- [`src/app/api/testimonials/sync/route.ts`](src/app/api/testimonials/sync/route.ts:10)

**Vulnerable Code:**

```typescript
export async function POST(request: NextRequest) {
    const auth = await requireAdmin(request);
    if (!auth.allowed) return auth.response;

    const body = await request.json();
    // No validation of body structure before processing
    const { source, reviews } = body;
```

**Remediation:**
Add Zod validation schema for the request body.

---

### M2: AI Endpoints Lack Input Sanitization for Prompt Injection [MEDIUM]

**Affected Files:**

- [`src/app/api/ai/local-seo-assist/route.ts`](src/app/api/ai/local-seo-assist/route.ts:241)
- [`src/app/api/ai/fill-form/route.ts`](src/app/api/ai/fill-form/route.ts:11)

**Risk:**
User input is passed directly to AI prompts without sanitization, potentially allowing prompt injection attacks.

**Remediation:**

```typescript
function sanitizePromptInput(input: string): string {
    // Remove potential prompt injection markers
    return input
        .replace(/\[\[|\]\]/g, '') // Remove brackets
        .replace(/\{\{|\}\}/g, '') // Remove template markers
        .substring(0, 10000); // Limit length
}
```

---

### M3: Multiple Auth.ts Files with Duplicate Code [MEDIUM]

**Affected Files:**

- [`src/app/api/news/auth.ts`](src/app/api/news/auth.ts)
- [`src/app/api/services/auth.ts`](src/app/api/services/auth.ts)
- [`src/app/api/patients/auth.ts`](src/app/api/patients/auth.ts)
- And 10+ other files

**Risk:**
Code duplication increases maintenance burden and likelihood of security inconsistencies.

**Remediation:**
Create a centralized authentication module:

```typescript
// src/lib/auth/authorization.ts
export { requirePermission, requireAdmin, verifyToken } from './authorization';
```

---

### M4: Booking Endpoints May Leak Sensitive Patient Information [MEDIUM]

**Affected Files:**

- [`src/app/api/bookings/route.ts`](src/app/api/bookings/route.ts:9)

**Risk:**
Need to verify that the bookings listing endpoint properly filters data based on user permissions.

**Remediation:**
Audit the `getBookingsHandler` implementation to ensure proper data isolation.

---

### M5: GDPR Data Request Logs May Contain PII [MEDIUM]

**Affected Files:**

- [`src/app/api/privacy/requests/route.ts`](src/app/api/privacy/requests/route.ts:178)

**Vulnerable Code:**

```typescript
log.info('GDPR data request submitted', {
    route: '/api/privacy/requests',
    requestId,
    requestReference,
    requestType: payload.data.requestType,
    // requester email/name not logged - GOOD
});
```

**Note:** Current implementation correctly avoids logging PII. Ensure this pattern is maintained.

---

### M6: Medical-Travel Dossier Email Logs SMTP Credentials Context [MEDIUM]

**Affected Files:**

- [`src/app/api/medical-travel/dossier/email/route.ts`](src/app/api/medical-travel/dossier/email/route.ts:113)

**Vulnerable Code:**

```typescript
catch (error) {
    log.warn('Failed to write admin audit log for dossier email', {
        route: '/api/medical-travel/dossier/email',
        // Ensure no SMTP credentials are logged
    });
}
```

**Verification:** Verify that `smtpUser` and `smtpPassword` are never logged.

---

### M7: Content-Translations Endpoints Lack RBAC Granularity [MEDIUM]

**Affected Files:**

- [`src/app/api/translations/[entityType]/[entityId]/route.ts`](src/app/api/translations/[entityType]/[entityId]/route.ts:65)

**Current Implementation:**
Uses generic `requireAdmin` check without verifying user has permission for specific entity types.

**Remediation:**
Add entity-type specific permission checks.

---

### M8: Chatbot Message Endpoint XSS Risk [MEDIUM]

**Affected Files:**

- [`src/app/api/chatbot/message/route.ts`](src/app/api/chatbot/message/route.ts:540)

**Risk:**
User messages are stored and potentially displayed without proper sanitization.

**Remediation:**
Ensure all user input is sanitized before storage and output encoding is applied when displaying.

---

## Low Severity Findings

### L1: Security Headers Could Be Strengthened [LOW]

**Affected Files:**

- [`next.config.ts`](next.config.ts:106)
- [`public/_headers`](public/_headers:2)

**Current CSP:**

```
script-src 'self' 'unsafe-inline' 'unsafe-eval' https://js.hcaptcha.com ...
```

**Recommendation:**
Consider reducing `'unsafe-inline'` and `'unsafe-eval'` usage where possible, though this may require significant refactoring.

---

### L2: Missing CORS Policy on API Routes [LOW]

**Observation:**
No explicit CORS configuration observed on API routes. While the application is same-origin, explicit CORS policies add defense in depth.

**Remediation:**

```typescript
// Add to API routes that should be publicly accessible
const corsHeaders = {
    'Access-Control-Allow-Origin': process.env.NEXT_PUBLIC_APP_URL || '*',
    'Access-Control-Allow-Methods': 'GET, POST, PUT, DELETE, OPTIONS',
    'Access-Control-Allow-Headers': 'Content-Type, Authorization',
};
```

---

### L3: JWT Tokens Lack Rotation on Permission Change [LOW]

**Observation:**
When user permissions are modified, existing JWT tokens remain valid until expiration.

**Remediation:**
Implement token versioning or short expiration times with refresh token rotation.

---

### L4: Inconsistent Error Response Formats [LOW]

**Observation:**
Some endpoints return `{ success: false, error: string }` while others use `{ message: string }` format.

**Remediation:**
Standardize error response format across all API endpoints.

---

## Secure Patterns Observed

The following security patterns are correctly implemented and should be maintained:

1. **Proper Parameterized Queries**: All database queries use parameterized statements, preventing SQL injection.
2. **PII Redaction in Logs**: The logger correctly redacts sensitive fields based on key patterns.
3. **Rate Limiting on Auth Endpoints**: Login and registration endpoints have proper rate limiting.
4. **Secure Headers**: Comprehensive security headers are configured in `next.config.ts` and `_headers`.
5. **WAF Implementation**: Web Application Firewall is implemented in middleware with audit logging.
6. **Request ID Propagation**: All requests include unique request IDs for tracing.
7. **Password Strength Validation**: Strong password requirements enforced during registration.
8. **2FA Support**: Two-factor authentication is properly implemented for admin accounts.

---

## Remediation Roadmap

### Phase 1: Critical Fixes (Immediate - 24 hours)

1. Add authentication to `/api/news` POST, PUT, DELETE endpoints
2. Add authentication to `/api/services` POST, PUT, DELETE endpoints
3. Fix `updateProcedure` to properly require authentication
4. Verify JWT_SECRET is set in production environment
5. Add rate limiting to `/api/testimonials` GET endpoint

### Phase 2: High Priority (1 week)

1. Implement centralized authentication module
2. Sanitize all search inputs with LIKE wildcard escaping
3. Add input length validation to all public endpoints
4. Restrict privacy endpoint to admin-only access
5. Standardize dashboard authentication

### Phase 3: Medium Priority (2-4 weeks)

1. Consolidate duplicate auth.ts files
2. Implement comprehensive request validation schemas
3. Add prompt injection protection to AI endpoints
4. Audit all endpoints for proper data filtering
5. Implement token versioning for permission changes

### Phase 4: Low Priority (Ongoing)

1. Strengthen CSP headers
2. Standardize error response formats
3. Add explicit CORS policies
4. Regular security scanning integration

---

## Testing Recommendations

1. **Penetration Testing**: Conduct authenticated and unauthenticated penetration testing
2. **Dependency Scanning**: Implement Snyk or similar for dependency vulnerability scanning
3. **SAST/DAST**: Integrate static and dynamic application security testing in CI/CD
4. **Fuzzing**: Apply fuzzing to all public API endpoints
5. **Regular Audits**: Schedule quarterly security audits

---

## Compliance Notes

- **GDPR**: Ensure all patient data endpoints implement proper access controls and audit logging
- **HIPAA (if applicable)**: Verify encryption at rest and in transit for all PHI
- **ISO 27001**: Address findings related to access control and secure development

---

**Report Generated By:** ALIEN AGENT Security Mode  
**Next Review Date:** 2026-06-05  
**Distribution:** CTO, Security Team, Development Leads
