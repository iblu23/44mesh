# RBAC Architecture — Super Admin Exclusivity System

**Status:** Implemented  
**Migration:** `drizzle/0021_rbac_role_enum_constraint.sql`  
**Core Engine:** `src/server/security/rbac.ts`  
**Middleware Factories:** `src/server/security/rbac.middleware.ts`  
**Route Guards:** `src/app/api/_lib/adminAuth.ts`

---

## 1. RBAC Schema Design

### Data Model

```text
adminUsers
─────────────────────────────────────────────────
id               serial PK
email            text UNIQUE NOT NULL
passwordHash     text NOT NULL
role             text NOT NULL DEFAULT 'admin'
                 CHECK (role IN ('superadmin','admin','user'))
permissions      json NOT NULL DEFAULT '[]'    ← additive DB-granted overrides
isActive         integer NOT NULL DEFAULT 1
totpEnabled      integer NOT NULL DEFAULT 0
...
```

The `role` column is the **authority source of truth**. The `permissions` column is an **additive overlay** for scoped, non-default grants — it cannot elevate a user beyond the permission ceiling of their role, and it can never grant superadmin-only permissions to a non-superadmin account.

### Role Enum

Defined in `src/db/schema.ts` and enforced via DB CHECK constraint:

```typescript
export const adminUserRoleEnum = pgEnum('admin_user_role', ['superadmin', 'admin', 'user']);
```

```sql
ALTER TABLE "admin_users"
  ADD CONSTRAINT "admin_users_role_valid_check"
  CHECK (role IN ('superadmin', 'admin', 'user'));
```

### Relationships

```text
adminUser ─┬─ role: 'superadmin' | 'admin' | 'user'
           └─ permissions: string[]  ← resource:action strings
                                        (cannot exceed role ceiling)
```

There are no separate `roles` or `permissions` join tables. The role determines the base permission set via the engine's `ROLE_PERMISSIONS` map. DB-stored permissions are scoped additive grants for the `user` role path only (the `admin` role resolves via its explicit allowlist; `superadmin` is always unlimited).

---

## 2. Role Hierarchy Definition

```text
superadmin  ──── rank 2  ──── Absolute authority, unrestricted
     │
  admin  ─────── rank 1  ──── Operational scope, scoped allowlist
     │
   user  ─────── rank 0  ──── Public-facing + own account only
```

### Superadmin

- Rank 2 — highest authority, cannot be revoked by another admin.
- Implicitly holds ALL permissions. No DB lookup required.
- Only a superadmin can assign or revoke the superadmin role.
- Created via `SUPERADMIN_EMAIL` + `SUPERADMIN_PASSWORD` environment variables (bootstrap) or by another superadmin through the admin panel.
- Email aliased via `SUPERADMIN_LOGIN_ALIASES` for resilience across email changes.

### Admin

- Rank 1 — operational platform management.
- Granted an explicit allowlist of 33 permissions (see Validation Matrix).
- Cannot access superadmin-exclusive operations (users:delete, users:role_assign, security:2fa_manage, system:config_write, system:exchange_rates_manage, gdpr:requests_manage, observability:write).
- DB-granted permissions have no effect for the admin role — its set is fixed by the engine allowlist.

### User (Optional)

- Rank 0 — restricted to public-facing features and own account.
- Holds only `bookings:read` by default.
- May be granted additional permissions via `permissions[]` DB column, subject to DB ceiling ceiling (cannot receive superadmin-only permissions).

---

## 3. Permission Reference

All permissions follow `resource:action` format. The complete set is:

| Permission Constant     | Permission String              | Superadmin-Only |
| ----------------------- | ------------------------------ | --------------- |
| `USERS_READ`            | `users:read`                   |                 |
| `USERS_WRITE`           | `users:write`                  |                 |
| `USERS_DELETE`          | `users:delete`                 | ✓               |
| `USERS_ROLE_ASSIGN`     | `users:role_assign`            | ✓               |
| `USERS_SESSIONS_MANAGE` | `users:sessions_manage`        |                 |
| `SECURITY_EVENTS_READ`  | `security:events_read`         |                 |
| `AUDIT_LOGS_READ`       | `security:audit_logs_read`     |                 |
| `TWO_FA_MANAGE`         | `security:2fa_manage`          | ✓               |
| `PROCEDURES_READ`       | `procedures:read`              |                 |
| `PROCEDURES_WRITE`      | `procedures:write`             |                 |
| `PROCEDURES_DELETE`     | `procedures:delete`            |                 |
| `PROCEDURES_PUBLISH`    | `procedures:publish`           |                 |
| `PRICING_READ`          | `pricing:read`                 |                 |
| `PRICING_WRITE`         | `pricing:write`                |                 |
| `PRICING_DELETE`        | `pricing:delete`               |                 |
| `STAFF_READ`            | `staff:read`                   |                 |
| `STAFF_WRITE`           | `staff:write`                  |                 |
| `STAFF_DELETE`          | `staff:delete`                 |                 |
| `BOOKINGS_READ`         | `bookings:read`                |                 |
| `BOOKINGS_WRITE`        | `bookings:write`               |                 |
| `BOOKINGS_DELETE`       | `bookings:delete`              |                 |
| `NEWS_READ`             | `news:read`                    |                 |
| `NEWS_WRITE`            | `news:write`                   |                 |
| `NEWS_DELETE`           | `news:delete`                  |                 |
| `NEWS_PUBLISH`          | `news:publish`                 |                 |
| `TESTIMONIALS_READ`     | `testimonials:read`            |                 |
| `TESTIMONIALS_WRITE`    | `testimonials:write`           |                 |
| `TESTIMONIALS_DELETE`   | `testimonials:delete`          |                 |
| `MEDIA_READ`            | `media:read`                   |                 |
| `MEDIA_UPLOAD`          | `media:upload`                 |                 |
| `MEDIA_DELETE`          | `media:delete`                 |                 |
| `TRANSLATIONS_READ`     | `translations:read`            |                 |
| `TRANSLATIONS_WRITE`    | `translations:write`           |                 |
| `SEO_READ`              | `seo:read`                     |                 |
| `SEO_WRITE`             | `seo:write`                    |                 |
| `AI_USE`                | `ai:use`                       |                 |
| `SYSTEM_CONFIG_READ`    | `system:config_read`           |                 |
| `SYSTEM_CONFIG_WRITE`   | `system:config_write`          | ✓               |
| `SYSTEM_EXCHANGE_RATES` | `system:exchange_rates_manage` | ✓               |
| `GDPR_REQUESTS_READ`    | `gdpr:requests_read`           |                 |
| `GDPR_REQUESTS_MANAGE`  | `gdpr:requests_manage`         | ✓               |
| `OBSERVABILITY_READ`    | `observability:read`           |                 |
| `OBSERVABILITY_WRITE`   | `observability:write`          | ✓               |

---

## 4. Access Control Logic — Deny-by-Default

### Security Posture

> "If you are not explicitly in the allow list, you are denied."

Every permission check begins with `false`. Access is only granted when one of the evaluated conditions resolves to `true`. Unknown role strings always deny.

### Evaluation Pipeline (in order)

```text
1. role is null / missing              → DENY  (401)
2. role === 'superadmin'               → ALLOW  (unconditional)
3. permission ∈ SUPERADMIN_ONLY_SET
   AND role !== 'superadmin'           → DENY  (403, hard-ceiling)
4. permission ∈ ROLE_PERMISSIONS[role] → ALLOW  (role-level set)
5. permission ∈ dbPermissions[]        → ALLOW  (DB additive grant)
6. (none matched)                      → DENY  (403)
```

This 6-step pipeline is implemented in `hasPermission()` in `src/server/security/rbac.ts`.

### Middleware Factories

Three composable guard functions are available:

```typescript
// Require admin or superadmin
const auth = await withAdminGuard(request);

// Require superadmin exclusively
const auth = await withSuperAdminGuard(request);

// Require a specific permission (deny-by-default, DB-aware)
const auth = await withPermissionGuard(request, PERMISSIONS.PRICING_WRITE);

if (!auth.allowed) return auth.response; // short-circuit
// auth.user → { id, email, role }
```

Source: `src/server/security/rbac.middleware.ts`

### Route Handler Guards (`adminAuth.ts`)

```typescript
// Standard operational routes
const auth = await requireAdminRole(request);

// Generic role gate for server-only authorization
const auth = await requireRole(request, ROLES.SUPER_ADMIN, {
    failureMessage: 'Superadmin access required',
    auditContext: { resource: 'dashboard-analytics', action: 'read' },
});

// Strict superadmin-only routes
const auth = await requireSuperAdminOnly(request);

// Specific permission with hard-deny awareness
const auth = await requireRbacPermission(request, PERMISSIONS.USERS_DELETE);

if (!auth.allowed) return auth.response;
```

Source: `src/app/api/_lib/adminAuth.ts`

### Production Middleware Pattern

For App Router route handlers, keep authorization entirely on the server and treat any client gating as cosmetic only.

```typescript
import { NextRequest, NextResponse } from 'next/server';
import { requireRole, ROLES } from '@/app/api/_lib/adminAuth';
import { withErrorHandling } from '@/lib/withErrorHandling';

async function GETHandler(request: NextRequest) {
    const auth = await requireRole(request, ROLES.SUPER_ADMIN, {
        failureMessage: 'Superadmin access required',
        auditContext: {
            resource: 'dashboard-analytics',
            action: 'read',
        },
    });

    if (!auth.allowed) {
        return auth.response;
    }

    return NextResponse.json({
        success: true,
        data: {
            viewerId: auth.user.id,
            role: auth.user.role,
        },
    });
}

export const GET = withErrorHandling(GETHandler, {
    route: '/api/dashboard/analytics',
});
```

This pattern guarantees that:

- JWT validation happens before any business logic.
- The current account is reloaded from the database and must still be active.
- The role in the token must match the current database role, blocking stale downgraded tokens.
- Denied requests are logged with sanitized metadata for audit review.
- The handler receives control only after server-side authorization succeeds.

Frontend hiding, route guards, or disabled buttons never count as authorization controls. They are UX only.

### Service-Layer Assertions

For operations that reach the service layer directly (e.g. from a controller that already verified auth):

```typescript
import {
    assertSuperAdmin,
    assertPermission,
    assertAtLeast,
    PERMISSIONS,
} from '@/server/security/rbac';

// Throws RbacError(403) if not superadmin
assertSuperAdmin(decoded.role);

// Throws RbacError(403) if permission is absent
assertPermission(user.role, user.dbPermissions, PERMISSIONS.GDPR_REQUESTS_MANAGE);

// Throws RbacError(403) if rank is below minimum
assertAtLeast(user.role, 'admin');
```

---

## 5. Security Implementation

### Privilege Escalation Prevention

| Attack Vector                               | Mitigation                                                                                                                          |
| ------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| JWT role tampering                          | HMAC-signed JWT (`jsonwebtoken`), secret from `JWT_SECRET` env var; signature verified on every request                             |
| DB permissions granting superadmin-only ops | `SUPERADMIN_ONLY_PERMISSIONS` is a hard-coded `Set<Permission>` evaluated BEFORE DB permission lookup. A DB row cannot override it. |
| Admin grants themselves superadmin role     | `users:role_assign` is superadmin-only; route + service both enforce `requireSuperadmin()`                                          |
| Stale JWT after role downgrade              | Access token TTL is 900s (15 min). After role change, `revokeAllSessionsForUser()` is called, invalidating active refresh tokens.   |
| Forged admin_token cookie                   | Same HMAC verification. `SameSite=Strict` + `HttpOnly` cookie attributes prevent XSS extraction.                                    |
| DB role column injection                    | CHECK constraint `admin_users_role_valid_check` rejects any string outside the allowlist at the DB level.                           |
| Unknown role string                         | Engine `ROLE_PERMISSIONS[role]` returns `undefined` for unknown values → deny-by-default returns `false`.                           |

### Session Validation Chain

```text
Request
  └─ Extract token (Bearer header OR admin_access_token/admin_token cookie)
      └─ JWT signature verification (HMAC-SHA256)
          └─ Token type check (must be 'access')
              └─ Reload current account from admin_users
                  └─ Verify account is active
                      └─ Verify DB role still matches token role
                          └─ Role / permission check (RBAC engine)
                              └─ Handler executes
```

### End-to-End Security Flow

1. The request reaches a protected route handler.
2. `requireRole()` or `requireRbacPermission()` extracts the access token from the `Authorization` header or the secure auth cookie.
3. The token signature and token type are validated on the server. Invalid, expired, or missing tokens return `401`.
4. The current account is loaded from `admin_users`. If the user is missing, disabled, or the DB role no longer matches the JWT claim, the request is rejected with `401`.
5. The RBAC layer evaluates the required role or permission. Missing privileges return `403`.
6. Every denied request is logged with sanitized metadata: route, method, actor ID if available, claimed role, required role/permission, and a reason category.
7. Only after these checks pass does the handler invoke controller or service logic.

That flow is intentionally server-centric. Client-side checks may improve UX, but they must never decide whether an operation is permitted.

### Dual-Layer Defense-in-Depth

Superadmin-exclusive operations enforce the check at **two independent layers**:

1. **Route layer** — `requireSuperAdminOnly()` returns 403 before entering controller logic.
2. **Service layer** — `requireSuperadmin()` in `legacy.ts` independently re-checks the decoded JWT. An attacker who bypasses the route layer still hits the service-level check.

---

## 7. Unauthorized Access Handling and Security Logging

### `401 Unauthorized`

Return `401` when the caller has not established a valid authenticated session.

- Missing token
- Expired or tampered JWT
- Wrong token type
- User account disabled or removed
- JWT role claim no longer matches the current DB role

Recommended response shape:

```json
{
    "success": false,
    "error": "Unauthorized",
    "code": "AUTH_UNAUTHORIZED"
}
```

### `403 Forbidden`

Return `403` when the caller is authenticated but lacks the required authorization.

- Authenticated admin calling a superadmin-only route
- Authenticated user missing a required RBAC permission
- Authenticated account attempting an action outside its allowed role boundary

Recommended response shape:

```json
{
    "success": false,
    "error": "Superadmin access required",
    "code": "AUTH_FORBIDDEN"
}
```

### Security Logging Best Practices

- Log denied attempts on the server, never in the browser.
- Record: route, method, actor ID, claimed role, required role/permission, request IP, and a reason category.
- Sanitize all audit metadata to strip tokens, cookies, credentials, and other sensitive material.
- Keep messages generic in API responses; reserve detailed reason codes for internal logs.
- Treat repeated `403` responses against privileged endpoints as intrusion telemetry and feed them into monitoring.

---

## 8. Server-Side Authorization Checklist

### Core Rules

- Enforce RBAC in route handlers, controllers, or services on the server only.
- Treat frontend route guards, hidden nav items, and disabled buttons as cosmetic only.
- Validate both authentication state and current account state for every privileged request.
- Re-read the authoritative role from the database before trusting sensitive JWT claims.
- Keep denial behavior fail-closed: unknown role, missing permission, or inconsistent account state must deny.

### Broken Function Level Authorization Prevention

- Protect every mutating or sensitive route individually. Never assume an adjacent page guard is sufficient.
- Do not rely on naming conventions such as `/admin/*`; each endpoint still needs explicit authorization.
- Apply the same RBAC check to background jobs, server actions, internal APIs, and cron-triggered handlers.
- Re-check authorization in the service layer for destructive operations.

### IDOR Prevention

- Never trust a path or body identifier by itself.
- After role validation, verify that the caller is allowed to access the specific resource instance.
- Scope queries by both resource ID and actor identity when ownership matters.
- Reject requests that guess other tenant, patient, booking, or admin resource identifiers.
- Avoid exposing sequential identifiers where an opaque identifier is practical.

### Audit and Response Hygiene

- Return `401` only for failed authentication; return `403` only for failed authorization.
- Never leak whether a privileged resource exists when the caller is not entitled to know.
- Sanitize logs and audit details before persistence.
- Include request correlation metadata in logs so repeated probes can be investigated.

---

## 6. Validation Matrix

### Module × Role Access Matrix

| Module / Endpoint Pattern                          | superadmin | admin |  user   | Guard Used                                      |
| -------------------------------------------------- | :--------: | :---: | :-----: | ----------------------------------------------- |
| **Auth / Session**                                 |            |       |         |                                                 |
| `POST /api/auth/login`                             |     ✓      |   ✓   |    ✓    | Public                                          |
| `POST /api/auth/logout`                            |     ✓      |   ✓   |    —    | Own session                                     |
| `POST /api/auth/refresh`                           |     ✓      |   ✓   |    —    | Own session                                     |
| `GET /api/auth/me`                                 |     ✓      |   ✓   |    —    | Any valid JWT                                   |
| **User Management**                                |            |       |         |                                                 |
| `GET /api/auth/users`                              |     ✓      |   ✓   |    ✗    | `requireAdminRole` → `users:read`               |
| `POST /api/auth/register`                          |     ✓      |   ✓   |    ✗    | `requireAdminRole` → `users:write`              |
| `DELETE /api/auth/users/[id]`                      |     ✓      |   ✗   |    ✗    | `requireSuperAdminOnly` + service layer         |
| `PUT /api/auth/users/[id]/role`                    |     ✓      |   ✗   |    ✗    | `requireSuperAdminOnly` + service layer         |
| `PATCH /api/auth/users/[id]/email`                 |     ✓      |   ✗   |    ✗    | Service: `requireSuperadmin()`                  |
| `PATCH /api/auth/users/[id]/password`              |     ✓      |   ✓   |    —    | Own or superadmin                               |
| `GET /api/auth/users/[id]/sessions`                |     ✓      |   ✓   |    —    | `users:sessions_manage`                         |
| **Security & Audit**                               |            |       |         |                                                 |
| `GET /api/admin/security/events`                   |     ✓      |   ✓   |    ✗    | `requireRbacPermission(security:events_read)`   |
| `GET /api/auth/audit-logs`                         |     ✓      |   ✓   |    ✗    | `requireAdminRole` → `security:audit_logs_read` |
| `POST /api/auth/2fa/disable` (own)                 |     ✓      |   ✓   |    —    | Own account                                     |
| 2FA disable for other users                        |     ✓      |   ✗   |    ✗    | `security:2fa_manage` (superadmin-only)         |
| **Procedures / Content**                           |            |       |         |                                                 |
| `GET /api/procedures`                              |     ✓      |   ✓   |    ✓    | Public read                                     |
| `POST /api/procedures`                             |     ✓      |   ✓   |    ✗    | `procedures:write`                              |
| `PATCH /api/procedures/[id]`                       |     ✓      |   ✓   |    ✗    | `procedures:write`                              |
| `DELETE /api/procedures/[id]`                      |     ✓      |   ✓   |    ✗    | `procedures:delete`                             |
| `POST /api/procedures/[id]/publish`                |     ✓      |   ✓   |    ✗    | `procedures:publish`                            |
| **Pricing**                                        |            |       |         |                                                 |
| `GET /api/procedures/price-list`                   |     ✓      |   ✓   |    ✓    | Public read                                     |
| `POST /api/procedures/[id]/pricing`                |     ✓      |   ✓   |    ✗    | `pricing:write`                                 |
| `DELETE /api/procedures/[id]/pricing`              |     ✓      |   ✓   |    ✗    | `pricing:delete`                                |
| `POST /api/procedures/bulk-price-update`           |     ✓      |   ✓   |    ✗    | `pricing:write`                                 |
| **Staff**                                          |            |       |         |                                                 |
| `GET /api/staff`                                   |     ✓      |   ✓   |    ✓    | Public read                                     |
| `POST /api/staff`                                  |     ✓      |   ✓   |    ✗    | `staff:write`                                   |
| `PATCH /api/staff/[id]`                            |     ✓      |   ✓   |    ✗    | `staff:write`                                   |
| `DELETE /api/staff/[id]`                           |     ✓      |   ✓   |    ✗    | `staff:delete`                                  |
| **Bookings**                                       |            |       |         |                                                 |
| `GET /api/bookings`                                |     ✓      |   ✓   | ✓ (own) | `bookings:read`                                 |
| `POST /api/bookings`                               |     ✓      |   ✓   |    ✓    | `bookings:write`                                |
| `PATCH /api/bookings/[id]`                         |     ✓      |   ✓   |    ✗    | `bookings:write`                                |
| `DELETE /api/bookings/[id]`                        |     ✓      |   ✓   |    ✗    | `bookings:delete`                               |
| **News**                                           |            |       |         |                                                 |
| `GET /api/news`                                    |     ✓      |   ✓   |    ✓    | Public read                                     |
| `POST /api/news`                                   |     ✓      |   ✓   |    ✗    | `news:write`                                    |
| `PATCH /api/news/[id]`                             |     ✓      |   ✓   |    ✗    | `news:write`                                    |
| `DELETE /api/news/[id]`                            |     ✓      |   ✓   |    ✗    | `news:delete`                                   |
| `POST /api/news/[id]/publish`                      |     ✓      |   ✓   |    ✗    | `news:publish`                                  |
| **Testimonials**                                   |            |       |         |                                                 |
| `GET /api/testimonials`                            |     ✓      |   ✓   |    ✓    | Public read                                     |
| `POST /api/testimonials`                           |     ✓      |   ✓   |    ✗    | `testimonials:write`                            |
| `PATCH /api/testimonials/[id]`                     |     ✓      |   ✓   |    ✗    | `testimonials:write`                            |
| `DELETE /api/testimonials/[id]`                    |     ✓      |   ✓   |    ✗    | `testimonials:delete`                           |
| **Media**                                          |            |       |         |                                                 |
| `GET /api/admin/media/quotas`                      |     ✓      |   ✓   |    ✗    | `media:read`                                    |
| `POST /api/procedures/[id]/media/uploads/initiate` |     ✓      |   ✓   |    ✗    | `media:upload`                                  |
| `DELETE /api/procedures/[id]/media/[mediaId]`      |     ✓      |   ✓   |    ✗    | `media:delete`                                  |
| **Translations**                                   |            |       |         |                                                 |
| `GET /api/translations/**`                         |     ✓      |   ✓   |    ✗    | `translations:read`                             |
| `POST /api/translations/**`                        |     ✓      |   ✓   |    ✗    | `translations:write`                            |
| **SEO**                                            |            |       |         |                                                 |
| `GET /api/sitemap/**`                              |     ✓      |   ✓   |    ✓    | Public                                          |
| `PATCH /api/procedures/[id]/internal-linking`      |     ✓      |   ✓   |    ✗    | `seo:write`                                     |
| **AI Features**                                    |            |       |         |                                                 |
| `POST /api/ai/**`                                  |     ✓      |   ✓   |    ✗    | `ai:use`                                        |
| **System Configuration**                           |            |       |         |                                                 |
| `GET /api/admin/check-slug`                        |     ✓      |   ✓   |    ✗    | `system:config_read`                            |
| `POST /api/admin/exchange-rates/refresh`           |     ✓      |   ✗   |    ✗    | `requireSuperAdminOnly`                         |
| **GDPR / Data Privacy**                            |            |       |         |                                                 |
| GDPR request list / view                           |     ✓      |   ✓   |    ✗    | `gdpr:requests_read`                            |
| GDPR request process / erase                       |     ✓      |   ✗   |    ✗    | `gdpr:requests_manage` (superadmin-only)        |
| **Observability / Telemetry**                      |            |       |         |                                                 |
| `POST /api/telemetry/ingest`                       |     ✓      |   ✓   |    ✓    | Public ingest (rate-limited)                    |
| `GET /api/ai/observability-summary`                |     ✓      |   ✓   |    ✗    | `observability:read`                            |
| Observability config writes                        |     ✓      |   ✗   |    ✗    | `observability:write` (superadmin-only)         |

**Legend:** ✓ = Allowed, ✗ = Denied, — = Not applicable / own-resource only

---

## 7. Implementation File Map

```text
src/server/security/
├── rbac.ts                     ← Core engine: roles, permissions, hasPermission(), assertions
├── rbac.middleware.ts           ← API route guard factories (withAdminGuard, withSuperAdminGuard, withPermissionGuard)
├── waf.ts                       ← WAF: SQL injection, XSS, LFI detection
├── passwordPolicy.ts            ← NIST SP 800-63B password enforcement
├── totp.ts                      ← 2FA / TOTP implementation
├── jwtSecret.ts                 ← JWT secret resolution
└── encryption.ts                ← Sensitive field encryption

src/app/api/_lib/
└── adminAuth.ts                 ← Route-level guards:
                                      requireAdminRole()       ← admin or superadmin
                                      requireSuperAdminOnly()  ← superadmin exclusively (NEW)
                                      requirePermission()      ← legacy permissive check
                                      requireRbacPermission()  ← strict deny-by-default check (NEW)

src/server/services/auth/core/
└── legacy.ts                    ← Service-layer: requireSuperadmin() (second defense layer)

drizzle/
└── 0021_rbac_role_enum_constraint.sql  ← DB CHECK constraint on admin_users.role

src/db/
└── schema.ts                    ← adminUserRoleEnum pgEnum declaration (NEW)
```

---

## 8. Usage Recipes

### Add a new superadmin-only API route

```typescript
// src/app/api/admin/some-privileged-op/route.ts
import { NextRequest, NextResponse } from 'next/server';
import { requireSuperAdminOnly } from '@/app/api/_lib/adminAuth';

async function POSTHandler(request: NextRequest) {
    const auth = await requireSuperAdminOnly(request);
    if (!auth.allowed) return auth.response;

    // auth.user.role === 'superadmin' is guaranteed here
    // ...business logic
}
```

### Add a new admin+ route with specific permission

```typescript
import { requireRbacPermission, PERMISSIONS } from '@/app/api/_lib/adminAuth';

async function DELETEHandler(request: NextRequest) {
    const auth = await requireRbacPermission(request, PERMISSIONS.PRICING_DELETE);
    if (!auth.allowed) return auth.response;
    // ...
}
```

### Service-layer assertion pattern

```typescript
import { assertSuperAdmin, PERMISSIONS } from '@/server/security/rbac';

export async function dangerousOperationInService(token: string, jwtSecret: string) {
    const decoded = verifyAuthToken(token, jwtSecret);
    assertSuperAdmin(decoded.role); // throws RbacError(403) if not superadmin
    // ...
}
```

### Check permissions in UI / React Server Components

```typescript
import { hasPermission, PERMISSIONS } from '@/server/security/rbac';

// Server component — auth from JWT payload
const canDeleteUser = hasPermission(
    currentUser.role,
    currentUser.permissions,
    PERMISSIONS.USERS_DELETE
);
```

---

## 9. Environment Variables

| Variable                   | Required         | Description                                       |
| -------------------------- | ---------------- | ------------------------------------------------- |
| `JWT_SECRET`               | Production       | HMAC secret for JWT signing. Minimum 32 bytes.    |
| `SUPERADMIN_EMAIL`         | Bootstrap        | Canonical email for the root superadmin account.  |
| `SUPERADMIN_PASSWORD`      | Bootstrap (once) | Initial password; cleared after first login.      |
| `SUPERADMIN_LOGIN_ALIASES` | Optional         | Comma-separated legacy emails for login aliasing. |
| `AUTH_ACCESS_TOKEN_TTL`    | Optional         | Access token TTL in seconds (default: 900).       |
| `AUTH_REFRESH_TOKEN_TTL`   | Optional         | Refresh token TTL in seconds (default: 604800).   |
