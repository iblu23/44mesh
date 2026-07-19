# Phase 9A — API Architecture & Standards: Technical Implementation Plan

**Created:** 2026-06-27 | **Status:** Planning | **Author:** 31-System Mesh (Senior Architect mode)

---

## Objective

Establish a unified, versioned, and fully standardized API architecture for the ALIEN Platform. This plan translates the high-level objectives from `SAAS_ARCHITECTURE_ANALYSIS.md` §8 into a production-ready technical blueprint covering design patterns, versioning, response schemas, error handling, base utilities, folder structure, migration strategy, and boilerplate code.

**Existing foundation (already in production):**
- 200+ route handlers using `{ success, data?, error? }` envelope
- `withErrorHandling()` wrapper in `src/lib/withErrorHandling.ts`
- `ServiceError` hierarchy in `src/services/base/ServiceError.ts`
- Controller → Service → Repository pattern (partial — e.g., services module)
- `x-request-id` propagation and structured latency logging
- `tenantScope` for tenant-aware query filtering
- `endpointTiers` for per-endpoint latency budgets

**Gaps this plan closes:**
- API versioning (`/api/v1` prefix)
- Universal response envelope with pagination and metadata
- Centralized error-to-HTTP mapping middleware
- Base controller/utility classes for DRY across modules
- Consistent DTO/validation layer
- Migration path for 200+ legacy routes

---

## Table of Contents

1. [Architectural Design Pattern](#1-architectural-design-pattern)
2. [Implementation Details](#2-implementation-details)
3. [Folder Structure Implementation](#3-folder-structure-implementation)
4. [Migration & Compatibility Strategy](#4-migration--compatibility-strategy)
5. [Code Examples](#5-code-examples)
6. [Acceptance Criteria Checklist](#6-acceptance-criteria-checklist)
7. [Risk Register](#7-risk-register)
8. [Estimated Timeline](#8-estimated-timeline)
9. [21-Mesh Task Summary](#9-21-mesh-task-summary)

---

## 1. Architectural Design Pattern

### 1.1 Pattern: Layered Controller-Service-Repository (CSR)

The ALIEN Platform adopts a strict **Controller-Service-Repository (CSR)** layered architecture with tenant context propagation. This pattern is already partially implemented (e.g., `src/server/controllers/services.ts` → `src/server/services/servicesService.ts` → `src/server/repositories/services.repository.ts`) and will be enforced platform-wide.

```
┌─────────────────────────────────────────────────────────────┐
│                     Next.js App Router                       │
│              src/app/api/v1/[module]/route.ts                │
│                    (Thin Controller Layer)                   │
│  • HTTP method dispatch (GET/POST/PUT/DELETE)                │
│  • Auth guard invocation                                     │
│  • Request parsing → DTO validation                          │
│  • Delegates to controller function                          │
│  • Wraps with withApiHandler (error + tenant context)        │
└──────────────────────────┬──────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────┐
│                    Controller Layer                          │
│              src/server/controllers/[module].ts              │
│  • Orchestrates auth, validation, service calls              │
│  • Maps service results to HTTP responses                    │
│  • No direct DB access                                       │
│  • Uses ApiResponseBuilder for consistent envelopes           │
└──────────────────────────┬──────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────┐
│                     Service Layer                            │
│              src/server/services/[module]Service.ts          │
│  • Business logic, domain rules, cross-module orchestration  │
│  • Throws ServiceError subclasses on domain violations       │
│  • No HTTP/NextResponse imports                              │
│  • Reads tenant from AsyncLocalStorage context               │
└──────────────────────────┬──────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────┐
│                   Repository Layer                           │
│            src/server/repositories/[module].repository.ts    │
│  • Drizzle ORM queries only                                  │
│  • Tenant scope filtering via buildTenantFilter()            │
│  • Returns plain row objects (no HTTP concepts)              │
│  • No business logic, no validation                          │
└──────────────────────────┬──────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────┐
│                    Database (PostgreSQL/Neon)                │
│                   src/db/schema.ts + Drizzle                 │
└─────────────────────────────────────────────────────────────┘
```

### 1.2 Layer Responsibilities

| Layer | Can Import | Cannot Import | Returns |
|-------|-----------|---------------|---------|
| Route Handler (`route.ts`) | Controllers, `withApiHandler`, auth helpers, `methodNotAllowed` | Services, Repositories, DB | `NextResponse` via `withApiHandler` |
| Controller | Services, DTOs/validators, `ApiResponseBuilder`, `ServiceError` | Repositories, DB, Drizzle | `NextResponse` |
| Service | Repositories, other services, `ServiceError`, tenant context | Controllers, route handlers, `NextResponse` | Domain objects (plain TS types) |
| Repository | `db` (Drizzle), schema, `tenantScope` | Services, controllers, HTTP | Row objects or arrays |

### 1.3 Cross-Cutting Concerns

| Concern | Mechanism | File |
|---------|-----------|------|
| Error handling | `withApiHandler` wraps all routes; catches `ServiceError` → HTTP mapping | `src/lib/withApiHandler.ts` (new) |
| Tenant context | `AsyncLocalStorage<TenantContext>` set by `withApiHandler` | `src/server/context/tenantContext.ts` |
| Request ID | Propagated from `x-request-id` header or generated | `src/lib/withApiHandler.ts` |
| Latency tracking | Endpoint tier classification + budget logging | `src/lib/endpointTiers.ts` (existing) |
| Auth | Route-level auth guards called in controller or route handler | `src/app/api/v1/[module]/auth.ts` |
| Validation | Zod schemas in DTO layer, parsed in controller before service call | `src/server/dto/[module].dto.ts` |
| Logging | Structured JSON via `src/lib/logger.ts` with PII redaction | `src/lib/logger.ts` (existing) |

### 1.4 Why CSR Over Alternatives

| Alternative | Why Not |
|-------------|---------|
| **MVC** | No view layer — API-only; controllers in MVC conflate orchestration and response building |
| **Hexagonal** | Over-engineered for a Next.js App Router codebase; ports/adapters add indirection without value when there's one DB and one HTTP runtime |
| **CQRS** | Read/write separation adds complexity without benefit at current scale (10-100 clinics); most endpoints are simple CRUD + tenant filter |
| **Pure Service-Repository (no controller)** | Route handlers become fat; HTTP mapping logic duplicated across 200+ routes; controllers centralize response building |

CSR is chosen because:
1. It matches the existing codebase pattern (services module already follows it)
2. Controllers provide a natural boundary for HTTP-specific concerns (status codes, headers, response shape)
3. Services remain pure TypeScript — testable without mocking HTTP
4. Repositories remain thin Drizzle wrappers — swap-able, tenant-scoped

---

## 2. Implementation Details

### 2.1 Versioning Strategy

#### 2.1.1 URL-Based Versioning with Next.js App Router

The platform uses **URL-path versioning** (`/api/v1/`, `/api/v2/`) as the primary versioning mechanism. This is the most explicit, cache-friendly, and client-friendly approach for a medical platform where API consumers include admin dashboards, mobile clients, and third-party integrations.

```
Current routes (unversioned):
  /api/staff           → src/app/api/staff/route.ts
  /api/procedures      → src/app/api/procedures/route.ts
  /api/bookings        → src/app/api/bookings/route.ts

Target (versioned):
  /api/v1/staff        → src/app/api/v1/staff/route.ts        (canonical)
  /api/v1/procedures   → src/app/api/v1/procedures/route.ts   (canonical)
  /api/v1/bookings     → src/app/api/v1/bookings/route.ts     (canonical)

Legacy compatibility:
  /api/staff           → src/app/api/staff/route.ts           (thin re-export → v1)
```

#### 2.1.2 Next.js File System Implementation

Next.js App Router maps URL segments to filesystem directories. Versioning is achieved by inserting a `v1` directory level:

```
src/app/api/
├── v1/                          ← canonical versioned routes
│   ├── staff/
│   │   ├── route.ts             ← GET, POST (canonical handlers)
│   │   ├── [id]/route.ts        ← GET, PUT, DELETE (canonical handlers)
│   │   └── auth.ts              ← auth guard for this module
│   ├── procedures/
│   │   ├── route.ts
│   │   ├── [slug]/route.ts
│   │   └── auth.ts
│   └── ...
├── staff/                       ← legacy unversioned route
│   └── route.ts                 ← re-exports v1 handlers
├── procedures/
│   └── route.ts                 ← re-exports v1 handlers
└── _lib/                        ← shared API utilities (not routable)
```

#### 2.1.3 Future Versioning (v2) Strategy

When a breaking change is needed:

1. **Create `/api/v2/` directory** mirroring the v1 structure
2. **Copy and modify** only the routes that have breaking changes
3. **Unchanged routes** in v1 remain canonical — v2 re-exports them
4. **Deprecation header** added to v1 responses for routes that have v2 equivalents:

```typescript
// In withApiHandler — automatic deprecation header
if (apiVersion === 'v1' && hasV2Equivalent(route)) {
  response.headers.set('Deprecation', 'true');
  response.headers.set('Sunset', '2027-06-27');  // 1 year notice
  response.headers.set('Link', '</api/v2/staff>; rel="successor-version"');
}
```

5. **Version negotiation**: Clients can request a specific version via URL path only (no header negotiation — URL is simpler and cache-safe)

#### 2.1.4 Version Configuration

```typescript
// src/config/apiVersions.ts
export const API_VERSIONS = {
  v1: {
    status: 'active' as const,
    deprecatedAt: null,
    sunsetAt: null,
  },
  v2: {
    status: 'planned' as const,
    deprecatedAt: null,
    sunsetAt: null,
  },
} as const;

export const CURRENT_API_VERSION = 'v1' as const;
export const DEFAULT_SUNSET_WINDOW_DAYS = 365;
```

### 2.2 Standardized Response Schema

#### 2.2.1 Universal JSON Response Envelope

Every API response — success or error, list or single, v1 or v2 — uses the same envelope structure.

```typescript
// src/lib/apiResponse.ts

export interface ApiSuccessResponse<T = unknown> {
  success: true;
  data: T;
  pagination?: PaginationMeta;
  metadata?: ResponseMetadata;
  requestId: string;
}

export interface ApiErrorResponse {
  success: false;
  error: string;
  code: string;
  details?: Record<string, unknown>;
  requestId: string;
}

export interface PaginationMeta {
  page: number;
  pageSize: number;
  totalCount: number;
  totalPages: number;
  hasMore: boolean;
}

export interface ResponseMetadata {
  apiVersion: string;
  timestamp: string;
  durationMs?: number;
  deprecated?: boolean;
  sunsetAt?: string;
  successorVersion?: string;
}

export type ApiResponse<T = unknown> = ApiSuccessResponse<T> | ApiErrorResponse;
```

#### 2.2.2 Response Builder Utility

```typescript
// src/lib/apiResponse.ts

import { NextResponse } from 'next/server';
import { CURRENT_API_VERSION } from '@/config/apiVersions';

export class ApiResponseBuilder {
  static success<T>(
    data: T,
    options?: {
      status?: number;
      pagination?: PaginationMeta;
      requestId?: string;
    }
  ): NextResponse<ApiSuccessResponse<T>> {
    return NextResponse.json(
      {
        success: true,
        data,
        pagination: options?.pagination,
        metadata: {
          apiVersion: CURRENT_API_VERSION,
          timestamp: new Date().toISOString(),
        },
        requestId: options?.requestId ?? '',
      },
      {
        status: options?.status ?? 200,
        headers: options?.requestId
          ? { 'x-request-id': options.requestId }
          : undefined,
      }
    );
  }

  static error(
    error: string,
    code: string,
    options?: {
      status?: number;
      details?: Record<string, unknown>;
      requestId?: string;
    }
  ): NextResponse<ApiErrorResponse> {
    return NextResponse.json(
      {
        success: false,
        error,
        code,
        details: options?.details,
        requestId: options?.requestId ?? '',
      },
      {
        status: options?.status ?? 500,
        headers: options?.requestId
          ? { 'x-request-id': options.requestId }
          : undefined,
      }
    );
  }

  static paginated<T>(
    data: T[],
    pagination: PaginationMeta,
    requestId?: string
  ): NextResponse<ApiSuccessResponse<T[]>> {
    return this.success(data, { pagination, requestId });
  }
}
```

#### 2.2.3 Pagination Standard

All list endpoints MUST accept and return standardized pagination parameters:

**Query parameters (all optional):**
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `page` | integer | 1 | 1-indexed page number |
| `pageSize` | integer | 20 | Items per page (max: 100) |
| `sortBy` | string | entity-specific | Sort field |
| `sortOrder` | `asc` \| `desc` | `asc` | Sort direction |

**Response shape:**
```json
{
  "success": true,
  "data": [...],
  "pagination": {
    "page": 1,
    "pageSize": 20,
    "totalCount": 147,
    "totalPages": 8,
    "hasMore": true
  },
  "metadata": {
    "apiVersion": "v1",
    "timestamp": "2026-06-27T00:00:00.000Z"
  },
  "requestId": "f7f84b1d-ee6..."
}
```

### 2.3 Centralized Error Handling

#### 2.3.1 Error Hierarchy (Existing — Extended)

The existing `ServiceError` hierarchy in `src/services/base/ServiceError.ts` is the foundation. All service-layer errors extend `ServiceError` with a `code` and `statusCode`.

```
ServiceError (base)
├── ValidationError          → 400, code: VALIDATION_ERROR
├── NotFoundError            → 404, code: NOT_FOUND
├── ConflictError            → 409, code: CONFLICT
├── TenantBoundaryError      → 403, code: TENANT_BOUNDARY_VIOLATION
├── SubscriptionLimitError   → 402, code: SUBSCRIPTION_LIMIT
├── AuthenticationError      → 401, code: AUTHENTICATION_REQUIRED
├── AuthorizationError       → 403, code: AUTHORIZATION_DENIED
├── RateLimitError           → 429, code: RATE_LIMIT_EXCEEDED
└── InternalError            → 500, code: INTERNAL_ERROR
```

New error classes to add:

```typescript
// src/services/base/ServiceError.ts (additions)

export class AuthenticationError extends ServiceError {
  constructor(message: string = 'Authentication required') {
    super(message, 'AUTHENTICATION_REQUIRED', 401);
  }
}

export class AuthorizationError extends ServiceError {
  constructor(message: string = 'Insufficient permissions') {
    super(message, 'AUTHORIZATION_DENIED', 403);
  }
}

export class RateLimitError extends ServiceError {
  constructor(message: string = 'Rate limit exceeded', details?: Record<string, unknown>) {
    super(message, 'RATE_LIMIT_EXCEEDED', 429, details);
  }
}

export class InternalError extends ServiceError {
  constructor(message: string = 'Internal error') {
    super(message, 'INTERNAL_ERROR', 500);
  }
}
```

#### 2.3.2 Error-to-HTTP Mapping Table

| ServiceError Class | HTTP Status | `code` Field | When to Use |
|--------------------|-------------|-------------|-------------|
| `ValidationError` | 400 | `VALIDATION_ERROR` | Zod parse failure, invalid query params, malformed body |
| `AuthenticationError` | 401 | `AUTHENTICATION_REQUIRED` | Missing/invalid JWT, expired session |
| `AuthorizationError` | 403 | `AUTHORIZATION_DENIED` | Valid JWT but insufficient role/permission |
| `TenantBoundaryError` | 403 | `TENANT_BOUNDARY_VIOLATION` | Attempting to access another tenant's data |
| `NotFoundError` | 404 | `NOT_FOUND` | Entity not found by ID/slug |
| `ConflictError` | 409 | `CONFLICT` | Duplicate slug, booking time conflict |
| `SubscriptionLimitError` | 402 | `SUBSCRIPTION_LIMIT` | Plan limit reached (max admins, storage, etc.) |
| `RateLimitError` | 429 | `RATE_LIMIT_EXCEEDED` | Per-tenant rate limit hit |
| `InternalError` | 500 | `INTERNAL_ERROR` | Unexpected server error (safe message) |
| (ZodError) | 400 | `VALIDATION_ERROR` | Auto-mapped from Zod validation failures |
| (unknown Error) | 500 | `INTERNAL_ERROR` | Safe fallback — stack trace logged, not exposed |

#### 2.3.3 Global Error-Handling Middleware

The `withApiHandler` function is the single entry point for all v1+ API routes. It supersedes the existing `withErrorHandling` wrapper (which remains for legacy routes during migration).

```typescript
// src/lib/withApiHandler.ts

import { NextRequest, NextResponse } from 'next/server';
import { ZodError } from 'zod';
import { log } from './logger';
import { getSafeErrorLogDetails } from './safeErrorLog';
import { classifyEndpoint, getLatencyBudget, type EndpointTier } from './endpointTiers';
import { ServiceError, ValidationError } from '@/services/base/ServiceError';
import { resolveTenant, tenantContext, type TenantContext } from '@/server/context/tenantContext';
import { getTenantConfig } from '@/server/context/tenantContext';

type RouteHandler<TRequest extends Request = NextRequest, TContext = unknown> = (
  request: TRequest,
  context: TContext
) => Promise<Response> | Response;

interface ApiHandlerOptions {
  route: string;
  requireTenant?: boolean;
}

export function withApiHandler<TRequest extends Request = NextRequest, TContext = unknown>(
  handler: RouteHandler<TRequest, TContext>,
  options: ApiHandlerOptions
): (request: TRequest, context?: TContext) => Promise<Response> {
  const tier: EndpointTier = classifyEndpoint(options.route);
  const budget = getLatencyBudget(tier);

  return async function wrappedHandler(
    request: TRequest,
    context?: TContext
  ): Promise<Response> {
    const requestId = request.headers.get('x-request-id') ?? crypto.randomUUID();
    const startTime = performance.now();

    try {
      // --- Tenant context resolution ---
      if (options.requireTenant !== false) {
        const resolved = await resolveTenant(request);
        const config = await getTenantConfig(request);
        const ctx: TenantContext = {
          tenantId: resolved.tenantId,
          slug: resolved.slug,
          config,
          resolvedAt: new Date(),
        };

        const response = await tenantContext.run(ctx, () =>
          handler(request, context as TContext)
        );

        response.headers.set('x-request-id', requestId);
        emitLatencyLog(request, response.status, requestId, startTime, options.route, tier, budget);
        return response;
      }

      // --- No tenant required (e.g., health checks) ---
      const response = await handler(request, context as TContext);
      response.headers.set('x-request-id', requestId);
      emitLatencyLog(request, response.status, requestId, startTime, options.route, tier, budget);
      return response;

    } catch (caught) {
      const error = caught instanceof Error ? caught : new Error(String(caught));
      return handleError(error, requestId, startTime, options.route, tier, budget, request);
    }
  };
}

function handleError(
  error: Error,
  requestId: string,
  startTime: number,
  route: string,
  tier: EndpointTier,
  budget: { p95WarnMs: number; p99ErrorMs: number },
  request: Request
): NextResponse {
  // --- ZodError → ValidationError mapping ---
  if (error instanceof ZodError) {
    emitLatencyLog(request, 400, requestId, startTime, route, tier, budget);
    return NextResponse.json(
      {
        success: false,
        error: 'Validation failed',
        code: 'VALIDATION_ERROR',
        details: error.flatten(),
        requestId,
      },
      { status: 400, headers: { 'x-request-id': requestId } }
    );
  }

  // --- ServiceError → direct mapping ---
  if (error instanceof ServiceError) {
    log.warn('Service error', {
      route,
      requestId,
      code: error.code,
      statusCode: error.statusCode,
    });

    emitLatencyLog(request, error.statusCode, requestId, startTime, route, tier, budget);

    return NextResponse.json(
      {
        success: false,
        error: error.message,
        code: error.code,
        details: error.details,
        requestId,
      },
      { status: error.statusCode, headers: { 'x-request-id': requestId } }
    );
  }

  // --- Unknown error → safe 500 ---
  const safeError = getSafeErrorLogDetails(error);
  log.error('API handler crash', {
    route,
    requestId,
    stack: error.stack,
    ...safeError,
    method: request.method,
  });

  emitLatencyLog(request, 500, requestId, startTime, route, tier, budget);

  return NextResponse.json(
    {
      success: false,
      error: 'Internal error',
      code: 'INTERNAL_ERROR',
      requestId,
    },
    { status: 500, headers: { 'x-request-id': requestId } }
  );
}

function emitLatencyLog(
  request: Request,
  statusCode: number,
  requestId: string,
  startTime: number,
  route: string,
  tier: EndpointTier,
  budget: { p95WarnMs: number; p99ErrorMs: number }
): void {
  const durationMs = Math.round(performance.now() - startTime);
  const ctx = { route, requestId, endpoint: route, method: request.method, statusCode, durationMs, tier };

  if (durationMs >= budget.p99ErrorMs) {
    log.error('Endpoint latency exceeded p99 budget', ctx);
  } else if (durationMs >= budget.p95WarnMs) {
    log.warn('Endpoint latency exceeded p95 budget', ctx);
  } else {
    log.info('API request completed', ctx);
  }
}
```

#### 2.3.4 Relationship to Existing `withErrorHandling`

| Aspect | `withErrorHandling` (existing) | `withApiHandler` (new) |
|--------|-------------------------------|----------------------|
| Tenant context | None | Resolves and injects via `AsyncLocalStorage` |
| Error mapping | `ServiceError` → HTTP (same) | `ServiceError` → HTTP (same) + `ZodError` auto-mapping |
| Response shape | `{ success, error, code, requestId }` | `{ success, error, code, details, requestId }` + metadata |
| Pagination | None | Supported via `ApiResponseBuilder` |
| Latency logging | Yes (existing) | Yes (preserved) |
| Deprecation headers | No | Yes (for v1 routes with v2 successors) |
| Migration path | Legacy routes keep using it | New v1 routes use `withApiHandler` |

**During migration:** Both wrappers coexist. Legacy routes (`/api/staff`) keep `withErrorHandling`. New v1 routes (`/api/v1/staff`) use `withApiHandler`. After migration completes, `withErrorHandling` is deprecated.

### 2.4 Base Classes & Utilities

#### 2.4.1 Base Controller

```typescript
// src/server/controllers/baseController.ts

import { NextRequest } from 'next/server';
import { ZodSchema } from 'zod';
import { ApiResponseBuilder, type PaginationMeta } from '@/lib/apiResponse';

export abstract class BaseController {
  protected static parseQuery<T>(request: NextRequest, schema: ZodSchema<T>): T {
    const url = new URL(request.url);
    const params = Object.fromEntries(url.searchParams.entries());
    return schema.parse(params);
  }

  protected static async parseBody<T>(request: NextRequest, schema: ZodSchema<T>): Promise<T> {
    const contentType = request.headers.get('content-type') ?? '';

    if (contentType.includes('multipart/form-data')) {
      const form = await request.formData();
      const data: Record<string, unknown> = {};
      for (const [key, value] of form.entries()) {
        data[key] = value instanceof File ? value : String(value);
      }
      return schema.parse(data);
    }

    const body = await request.json();
    return schema.parse(body);
  }

  protected static ok<T>(data: T, requestId?: string) {
    return ApiResponseBuilder.success(data, { requestId });
  }

  protected static created<T>(data: T, requestId?: string) {
    return ApiResponseBuilder.success(data, { status: 201, requestId });
  }

  protected static paginated<T>(data: T[], pagination: PaginationMeta, requestId?: string) {
    return ApiResponseBuilder.paginated(data, pagination, requestId);
  }

  protected static noContent(requestId?: string) {
    const response = new NextResponse(null, { status: 204 });
    if (requestId) response.headers.set('x-request-id', requestId);
    return response;
  }
}
```

#### 2.4.2 Base Service

```typescript
// src/server/services/base/baseService.ts

import { getTenantContext } from '@/server/context/tenantContext';

export abstract class BaseService {
  protected get tenantId(): string {
    return getTenantContext().tenantId;
  }

  protected get tenantConfig() {
    return getTenantContext().config;
  }
}
```

#### 2.4.3 Base Repository (Tenant-Scoped)

```typescript
// src/server/repositories/baseRepository.ts

import { eq, type SQL } from 'drizzle-orm';
import type { AnyPgColumn } from 'drizzle-orm/pg-core';
import { db } from '@/db/drizzle';
import { getTenantScope, type TenantScope } from '@/server/context/tenantScope';

export abstract class BaseRepository<TTable extends Record<string, unknown>> {
  constructor(
    protected readonly table: TTable,
    protected readonly tenantColumn?: AnyPgColumn
  ) {}

  protected async getScope(): Promise<TenantScope> {
    return getTenantScope();
  }

  protected async tenantFilter(): Promise<SQL | undefined> {
    const scope = await this.getScope();
    if (!this.tenantColumn || scope.isSystem) return undefined;
    return eq(this.tenantColumn, scope.tenantId);
  }
}
```

#### 2.4.4 Pagination Utility

```typescript
// src/lib/paginate.ts

import type { PaginationMeta } from './apiResponse';

export interface PaginationParams {
  page: number;
  pageSize: number;
}

export const DEFAULT_PAGE_SIZE = 20;
export const MAX_PAGE_SIZE = 100;

export function parsePaginationParams(query: {
  page?: string;
  pageSize?: string;
}): PaginationParams {
  const page = Math.max(1, parseInt(query.page ?? '1', 10) || 1);
  const pageSize = Math.min(
    MAX_PAGE_SIZE,
    Math.max(1, parseInt(query.pageSize ?? String(DEFAULT_PAGE_SIZE), 10) || DEFAULT_PAGE_SIZE)
  );
  return { page, pageSize };
}

export function buildPaginationMeta(
  totalCount: number,
  params: PaginationParams
): PaginationMeta {
  const totalPages = Math.ceil(totalCount / params.pageSize);
  return {
    page: params.page,
    pageSize: params.pageSize,
    totalCount,
    totalPages,
    hasMore: params.page < totalPages,
  };
}

export function calculateOffset(params: PaginationParams): number {
  return (params.page - 1) * params.pageSize;
}
```

#### 2.4.5 DTO Base Schemas

```typescript
// src/server/dto/common.ts

import { z } from 'zod';

export const paginationQuerySchema = z.object({
  page: z.coerce.number().int().min(1).default(1),
  pageSize: z.coerce.number().int().min(1).max(100).default(20),
  sortBy: z.string().optional(),
  sortOrder: z.enum(['asc', 'desc']).default('asc'),
});

export const idParamSchema = z.object({
  id: z.coerce.number().int().positive(),
});

export const slugParamSchema = z.object({
  slug: z.string().min(1).max(200),
});

export const localeQuerySchema = z.object({
  lang: z.enum(['pl', 'en', 'de']).optional(),
});

export type PaginationQuery = z.infer<typeof paginationQuerySchema>;
export type IdParam = z.infer<typeof idParamSchema>;
export type SlugParam = z.infer<typeof slugParamSchema>;
export type LocaleQuery = z.infer<typeof localeQuerySchema>;
```

---

## 3. Folder Structure Implementation

### 3.1 Full Directory Tree

```
src/
├── app/
│   └── api/
│       ├── v1/                              ← Canonical versioned API routes
│       │   ├── staff/
│       │   │   ├── route.ts                 ← GET (list), POST (create)
│       │   │   ├── [id]/
│       │   │   │   └── route.ts             ← GET, PUT, DELETE (single)
│       │   │   └── auth.ts                  ← Module-specific auth guard
│       │   ├── procedures/
│       │   │   ├── route.ts
│       │   │   ├── [slug]/
│       │   │   │   └── route.ts
│       │   │   └── auth.ts
│       │   ├── bookings/
│       │   │   ├── route.ts
│       │   │   ├── [id]/
│       │   │   │   └── route.ts
│       │   │   ├── availability/
│       │   │   │   └── route.ts             ← Sub-resource
│       │   │   └── auth.ts
│       │   ├── patients/
│       │   │   ├── route.ts
│       │   │   ├── [id]/
│       │   │   │   └── route.ts
│       │   │   └── auth.ts
│       │   ├── services/
│       │   │   ├── route.ts
│       │   │   ├── [slug]/
│       │   │   │   └── route.ts
│       │   │   ├── categories/
│       │   │   │   └── route.ts
│       │   │   └── auth.ts
│       │   ├── news/
│       │   │   ├── route.ts
│       │   │   ├── [slug]/
│       │   │   │   └── route.ts
│       │   │   └── auth.ts
│       │   ├── locations/
│       │   │   ├── route.ts
│       │   │   └── auth.ts
│       │   ├── specialties/
│       │   │   ├── route.ts
│       │   │   └── auth.ts
│       │   ├── testimonials/
│       │   │   ├── route.ts
│       │   │   └── auth.ts
│       │   ├── gallery-sections/
│       │   │   ├── route.ts
│       │   │   └── auth.ts
│       │   ├── price-catalog/
│       │   │   ├── route.ts
│       │   │   └── auth.ts
│       │   ├── exchange-rates/
│       │   │   └── route.ts
│       │   ├── contact/
│       │   │   └── route.ts
│       │   ├── consent/
│       │   │   └── route.ts
│       │   ├── privacy/
│       │   │   └── route.ts
│       │   ├── health/
│       │   │   └── route.ts                 ← No tenant required
│       │   └── openapi/
│       │       └── route.ts                 ← OpenAPI 3.1 spec endpoint
│       │
│       ├── staff/                           ← Legacy unversioned (compat shim)
│       │   └── route.ts
│       ├── procedures/                      ← Legacy unversioned (compat shim)
│       │   └── route.ts
│       ├── bookings/                        ← Legacy unversioned (compat shim)
│       │   └── route.ts
│       ├── ... (all existing legacy routes) ← Remain during migration window
│       │
│       ├── _lib/                            ← Shared API utilities (NOT routable)
│       │   ├── methodNotAllowed.ts          ← Existing — kept
│       │   ├── adminAuth.ts                 ← Existing — kept
│       │   ├── authorize.ts                 ← Existing — kept
│       │   └── legacyCompat.ts              ← New — re-export helper for shims
│       │
│       └── __tests__/                       ← API integration tests
│           └── ...
│
├── lib/
│   ├── withApiHandler.ts                    ← NEW — v1+ route wrapper (error + tenant)
│   ├── withErrorHandling.ts                 ← EXISTING — legacy route wrapper (kept)
│   ├── apiResponse.ts                       ← NEW — ApiResponseBuilder + types
│   ├── paginate.ts                          ← NEW — pagination utilities
│   ├── endpointTiers.ts                     ← EXISTING — latency tier classification
│   ├── logger.ts                            ← EXISTING — structured logging
│   ├── safeErrorLog.ts                      ← EXISTING — PII-safe error details
│   └── withTenantContext.ts                 ← NEW — SSR handler tenant wrapper
│
├── config/
│   └── apiVersions.ts                       ← NEW — version metadata + deprecation config
│
├── server/
│   ├── controllers/                         ← HTTP orchestration layer
│   │   ├── baseController.ts                ← NEW — base class with parse/respond helpers
│   │   ├── staff.ts                         ← Refactored from current pattern
│   │   ├── procedures.ts
│   │   ├── bookings.ts
│   │   ├── patients.ts
│   │   ├── services.ts                      ← EXISTING — already follows pattern
│   │   ├── news.ts
│   │   └── ... (one per module)
│   │
│   ├── services/                            ← Business logic layer
│   │   ├── base/
│   │   │   ├── baseService.ts               ← NEW — base class with tenant access
│   │   │   └── ServiceError.ts              ← MOVED from src/services/base/
│   │   ├── staffService.ts
│   │   ├── procedureService.ts
│   │   ├── bookingService.ts
│   │   ├── patientService.ts
│   │   ├── servicesService.ts               ← EXISTING — already follows pattern
│   │   └── ... (one per module)
│   │
│   ├── repositories/                        ← Data access layer (Drizzle only)
│   │   ├── baseRepository.ts                ← NEW — base class with tenant scoping
│   │   ├── staff.repository.ts
│   │   ├── procedures.repository.ts
│   │   ├── booking.repository.ts
│   │   ├── patient.repository.ts
│   │   ├── services.repository.ts           ← EXISTING — already follows pattern
│   │   └── ... (one per module)
│   │
│   ├── dto/                                 ← Data Transfer Objects (Zod schemas)
│   │   ├── common.ts                        ← NEW — pagination, id, slug, locale schemas
│   │   ├── staff.dto.ts
│   │   ├── procedures.dto.ts
│   │   ├── bookings.dto.ts
│   │   ├── patients.dto.ts
│   │   ├── services.dto.ts
│   │   ├── news.dto.ts
│   │   └── ... (one per module)
│   │
│   ├── validators/                          ← Existing — merge into dto/ over time
│   │   └── ... (existing validators)
│   │
│   ├── context/                             ← Request-scoped context
│   │   ├── tenantContext.ts                 ← EXISTING — AsyncLocalStorage<TenantContext>
│   │   └── tenantScope.ts                   ← EXISTING — repository-level tenant filter
│   │
│   └── ... (existing: security, cache, events, etc.)
│
└── services/                                ← Legacy service path (migrate to server/services/)
    └── base/
        └── ServiceError.ts                  ← EXISTING — move to server/services/base/
```

### 3.2 Sub-Directory Responsibilities

| Directory | Responsibility | Rules |
|-----------|---------------|------|
| `src/app/api/v1/` | Canonical versioned route handlers | Thin handlers only — delegate to controllers. No business logic. |
| `src/app/api/v1/[module]/auth.ts` | Module-specific auth guards | Exports `require[Module]Manage()`, `require[Module]Read()`. Returns `{ allowed: boolean, response?: NextResponse }`. |
| `src/app/api/_lib/` | Shared API-level utilities | Not routable (underscore prefix). Contains `methodNotAllowed`, `adminAuth`, `legacyCompat`. |
| `src/lib/` | Framework-level utilities | `withApiHandler`, `apiResponse`, `paginate`, `logger`. No domain logic. |
| `src/config/` | Configuration constants | `apiVersions`, tenant config, feature flags. No runtime logic. |
| `src/server/controllers/` | HTTP orchestration | Parse request → validate DTO → call service → build response. No DB access. |
| `src/server/services/` | Business logic | Domain rules, cross-module orchestration. Throws `ServiceError`. No HTTP imports. |
| `src/server/repositories/` | Data access | Drizzle queries only. Tenant-scoped. Returns plain objects. |
| `src/server/dto/` | Input/output schemas | Zod schemas for request bodies, query params, path params. No logic. |
| `src/server/context/` | Request-scoped state | `AsyncLocalStorage` for tenant, request ID. No domain logic. |
| `src/server/validators/` | Legacy validators | Existing Zod validators — gradually merge into `dto/`. |

### 3.3 Middleware vs Utils Distinction

| `src/app/api/_lib/` (API middleware) | `src/lib/` (Platform utils) |
|--------------------------------------|---------------------------|
| Route-level concerns: auth guards, method-not-allowed, legacy compat shims | Platform-level concerns: error handling, response building, logging, pagination |
| Imported only by route files | Imported by controllers, services, route files |
| Tied to API layer | Framework-agnostic |
| Not exported to `src/server/` | Exported everywhere |

---

## 4. Migration & Compatibility Strategy

### 4.1 Migration Principles

1. **Zero downtime:** Legacy routes remain functional throughout migration
2. **Incremental:** Migrate one module at a time (staff → procedures → bookings → ...)
3. **Dual-mount:** Both `/api/staff` and `/api/v1/staff` work simultaneously
4. **Deprecation timeline:** 6-month overlap before legacy routes are removed
5. **Internal callers updated first:** Server-side fetch calls move to `/api/v1/` before legacy removal

### 4.2 Legacy Compatibility Shim Pattern

Each legacy route becomes a thin re-export of the v1 handler:

```typescript
// src/app/api/staff/route.ts (legacy — after migration)
import { GET, POST } from '../v1/staff/route';

export { GET, POST };
```

For routes that had different behavior or response shapes in legacy:

```typescript
// src/app/api/staff/route.ts (legacy — with response shape adaptation)
import { NextRequest } from 'next/server';
import { withErrorHandling } from '@/lib/withErrorHandling';
import { listStaff, createStaff } from '@/server/controllers/staff';

export const runtime = 'nodejs';
export const dynamic = 'force-dynamic';

async function GETHandler(request: NextRequest) {
  return listStaff(request);
}

export const GET = withErrorHandling(GETHandler, { route: '/api/staff' });

async function POSTHandler(request: NextRequest) {
  return createStaff(request);
}

export const POST = withErrorHandling(POSTHandler, { route: '/api/staff' });
```

The legacy handler continues using `withErrorHandling` (existing wrapper) which returns the old `{ success, error, code, requestId }` shape without `metadata`. The v1 handler uses `withApiHandler` which returns the new `{ success, data, pagination, metadata, requestId }` shape.

### 4.3 Migration Phases

#### Phase 4.3.1 — Foundation (Week 1-2)

**Goal:** Create infrastructure without touching existing routes.

| Step | Action | Files |
|------|--------|-------|
| 1 | Create `ApiResponseBuilder` and types | `src/lib/apiResponse.ts` |
| 2 | Create `withApiHandler` wrapper | `src/lib/withApiHandler.ts` |
| 3 | Create pagination utilities | `src/lib/paginate.ts` |
| 4 | Create version config | `src/config/apiVersions.ts` |
| 5 | Create base classes | `baseController.ts`, `baseService.ts`, `baseRepository.ts` |
| 6 | Create common DTO schemas | `src/server/dto/common.ts` |
| 7 | Move `ServiceError` to `src/server/services/base/` | Move + update imports |
| 8 | Add new error classes | `AuthenticationError`, `AuthorizationError`, `RateLimitError`, `InternalError` |
| 9 | Create `src/app/api/v1/` directory | Empty structure |
| 10 | Create legacy compat helper | `src/app/api/_lib/legacyCompat.ts` |

**Validation:** `npm run typecheck && npm run lint && npm run build` — no existing routes modified.

#### Phase 4.3.2 — Pilot Module: Services (Week 2-3)

**Goal:** Migrate one module end-to-end to validate the pattern.

The `services` module is chosen as the pilot because it already follows the Controller-Service-Repository pattern.

| Step | Action |
|------|--------|
| 1 | Create `src/server/dto/services.dto.ts` — extract Zod schemas from `src/server/validators/services.ts` |
| 2 | Create `src/app/api/v1/services/route.ts` — new handler using `withApiHandler` |
| 3 | Create `src/app/api/v1/services/[slug]/route.ts` |
| 4 | Create `src/app/api/v1/services/categories/route.ts` |
| 5 | Create `src/app/api/v1/services/auth.ts` — extract from existing `src/app/api/services/auth.ts` |
| 6 | Refactor `src/server/controllers/services.ts` to use `ApiResponseBuilder` |
| 7 | Convert legacy `src/app/api/services/route.ts` to compat shim |
| 8 | Write integration test: `src/app/api/__tests__/v1-services.test.ts` |
| 9 | Run `npm run typecheck && npm run lint && npm run build` |
| 10 | Verify both `/api/services` and `/api/v1/services` return correct responses |

#### Phase 4.3.3 — Module-by-Module Migration (Week 3-6)

**Goal:** Migrate all remaining modules following the pilot pattern.

**Migration order (by criticality and dependency):**

| Batch | Modules | Routes | Notes |
|-------|---------|--------|-------|
| 1 | `staff`, `procedures`, `procedure-categories` | ~20 routes | Core content — high traffic |
| 2 | `bookings`, `patients`, `availability` | ~15 routes | Critical path — booking flow |
| 3 | `news`, `testimonials`, `gallery-sections` | ~15 routes | Content management |
| 4 | `locations`, `specialties`, `contact` | ~10 routes | Reference data + forms |
| 5 | `price-catalog`, `exchange-rates`, `fx` | ~10 routes | Pricing |
| 6 | `auth`, `consent`, `privacy` | ~30 routes | Security-critical |
| 7 | `admin/*` (100+ routes) | ~100 routes | Admin dashboard APIs |
| 8 | `ai/*`, `chatbot/*`, `seo/*`, `telemetry/*` | ~30 routes | Feature-specific |

**Per-module checklist:**
- [ ] Create DTO file with Zod schemas
- [ ] Create `src/app/api/v1/[module]/route.ts` with `withApiHandler`
- [ ] Create `src/app/api/v1/[module]/auth.ts` (if auth needed)
- [ ] Refactor controller to use `ApiResponseBuilder`
- [ ] Convert legacy route to compat shim
- [ ] Update internal fetch callers to use `/api/v1/` path
- [ ] Write integration test
- [ ] Run `npm run typecheck && npm run lint && npm run build`

#### Phase 4.3.4 — Deprecation & Cleanup (Week 6-8)

| Step | Action |
|------|--------|
| 1 | Add `Deprecation: true` header to all legacy routes |
| 2 | Add `Sunset` header with 6-month date |
| 3 | Add `Link: </api/v1/[module]>; rel="successor-version"` header |
| 4 | Update all internal server-side fetch calls to use `/api/v1/` |
| 5 | Document deprecation schedule in `docs/api/DEPRECATION_SCHEDULE.md` |
| 6 | After sunset date: delete legacy route files |
| 7 | Remove `withErrorHandling.ts` (or keep as deprecated re-export of `withApiHandler`) |
| 8 | Remove `src/app/api/_lib/legacyCompat.ts` |

### 4.4 Redirect Strategy for Removed Legacy Routes

After the sunset period, if a legacy route is accessed:

```typescript
// next.config.ts — add catch-all rewrite for removed legacy API routes
{
  source: '/api/:path((?!v1|v2|_lib|__tests__).*)',
  destination: '/api/v1/:path',
  permanent: false,  // 307 — temporary redirect, not 301
  has: [
    { type: 'header', key: 'x-api-version', value: '' }  // only if no explicit version
  ]
}
```

This ensures any lingering clients hitting `/api/staff` after legacy removal get redirected to `/api/v1/staff` with a 307 (temporary) rather than a 404.

### 4.5 Backward Compatibility Guarantees

| Guarantee | How Enforced |
|-----------|-------------|
| Legacy response shape preserved | Legacy routes keep `withErrorHandling` — returns `{ success, error, code, requestId }` without `metadata` |
| Legacy URLs remain functional | Compat shims re-export v1 handlers |
| No breaking schema changes in v1 | v1 is frozen once published — breaking changes go to v2 |
| Tenant isolation works on both | Both wrappers resolve tenant context (v1 via `withApiHandler`, legacy via middleware) |

---

## 5. Code Examples

### 5.1 Complete v1 Route: Staff Module

This example demonstrates the full request/response cycle for the staff module, following all patterns defined above.

#### 5.1.1 DTO Layer

```typescript
// src/server/dto/staff.dto.ts

import { z } from 'zod';
import { paginationQuerySchema, localeQuerySchema } from './common';

export const staffListQuerySchema = paginationQuerySchema.extend({
  ...localeQuerySchema.shape,
  activeOnly: z.enum(['true', 'false']).optional(),
  specialty: z.string().optional(),
});

export const createStaffSchema = z.object({
  name: z.string().min(1).max(200),
  title: z.string().min(1).max(200),
  specialization: z.string().max(200).optional(),
  bio: z.string().max(5000).optional(),
  imageUrl: z.string().url().optional().nullable(),
  orderIndex: z.number().int().optional(),
  isActive: z.boolean().default(true),
  slug: z.string().min(1).max(200).optional(),
});

export const updateStaffSchema = createStaffSchema.partial();

export const staffSlugParamSchema = z.object({
  slug: z.string().min(1).max(200),
});

export type StaffListQuery = z.infer<typeof staffListQuerySchema>;
export type CreateStaffDto = z.infer<typeof createStaffSchema>;
export type UpdateStaffDto = z.infer<typeof updateStaffSchema>;
```

#### 5.1.2 Auth Guard

```typescript
// src/app/api/v1/staff/auth.ts

import { NextRequest, NextResponse } from 'next/server';
import { verifyAdminToken } from '@/server/security/verifyToken';
import { AuthorizationError } from '@/services/base/ServiceError';

export interface AuthResult {
  allowed: boolean;
  response?: NextResponse;
  userId?: number;
}

export async function requireStaffManage(request: NextRequest): Promise<AuthResult> {
  const token = request.headers.get('authorization')?.replace('Bearer ', '');
  if (!token) {
    return {
      allowed: false,
      response: NextResponse.json(
        { success: false, error: 'Authentication required', code: 'AUTHENTICATION_REQUIRED' },
        { status: 401 }
      ),
    };
  }

  const payload = await verifyAdminToken(token);
  if (!payload || (payload.role !== 'admin' && payload.role !== 'superadmin')) {
    return {
      allowed: false,
      response: NextResponse.json(
        { success: false, error: 'Insufficient permissions', code: 'AUTHORIZATION_DENIED' },
        { status: 403 }
      ),
    };
  }

  return { allowed: true, userId: payload.userId };
}
```

#### 5.1.3 Route Handler (List + Create)

```typescript
// src/app/api/v1/staff/route.ts

import { NextRequest } from 'next/server';
import { withApiHandler } from '@/lib/withApiHandler';
import { methodNotAllowed } from '../../_lib/methodNotAllowed';
import { requireStaffManage } from './auth';
import { listStaff, createStaff } from '@/server/controllers/staff';

export const runtime = 'nodejs';
export const dynamic = 'force-dynamic';

async function GETHandler(request: NextRequest) {
  return listStaff(request);
}

export const GET = withApiHandler(GETHandler, { route: '/api/v1/staff' });

async function POSTHandler(request: NextRequest) {
  const auth = await requireStaffManage(request);
  if (!auth.allowed) return auth.response!;
  return createStaff(request);
}

export const POST = withApiHandler(POSTHandler, { route: '/api/v1/staff' });

export const PUT = methodNotAllowed('PUT');
export const DELETE = methodNotAllowed('DELETE');
```

#### 5.1.4 Route Handler (Single: Get, Update, Delete)

```typescript
// src/app/api/v1/staff/[slug]/route.ts

import { NextRequest } from 'next/server';
import { withApiHandler } from '@/lib/withApiHandler';
import { methodNotAllowed } from '../../../_lib/methodNotAllowed';
import { requireStaffManage } from '../auth';
import { getStaff, updateStaff, deleteStaff } from '@/server/controllers/staff';

export const runtime = 'nodejs';
export const dynamic = 'force-dynamic';

async function GETHandler(
  request: NextRequest,
  { params }: { params: Promise<{ slug: string }> }
) {
  const { slug } = await params;
  return getStaff(request, slug);
}

export const GET = withApiHandler(GETHandler, { route: '/api/v1/staff/[slug]' });

async function PUTHandler(
  request: NextRequest,
  { params }: { params: Promise<{ slug: string }> }
) {
  const auth = await requireStaffManage(request);
  if (!auth.allowed) return auth.response!;
  const { slug } = await params;
  return updateStaff(request, slug);
}

export const PUT = withApiHandler(PUTHandler, { route: '/api/v1/staff/[slug]' });

async function DELETEHandler(
  request: NextRequest,
  { params }: { params: Promise<{ slug: string }> }
) {
  const auth = await requireStaffManage(request);
  if (!auth.allowed) return auth.response!;
  const { slug } = await params;
  return deleteStaff(slug);
}

export const DELETE = withApiHandler(DELETEHandler, { route: '/api/v1/staff/[slug]' });

export const POST = methodNotAllowed('POST');
```

#### 5.1.5 Controller

```typescript
// src/server/controllers/staff.ts

import { NextRequest } from 'next/server';
import { BaseController } from './baseController';
import { ApiResponseBuilder } from '@/lib/apiResponse';
import { parsePaginationParams, buildPaginationMeta, calculateOffset } from '@/lib/paginate';
import { NotFoundError } from '@/services/base/ServiceError';
import { staffService } from '@/server/services/staffService';
import {
  staffListQuerySchema,
  createStaffSchema,
  updateStaffSchema,
  type StaffListQuery,
} from '@/server/dto/staff.dto';

export async function listStaff(request: NextRequest) {
  const url = new URL(request.url);
  const query = staffListQuerySchema.parse({
    page: url.searchParams.get('page') ?? undefined,
    pageSize: url.searchParams.get('pageSize') ?? undefined,
    lang: url.searchParams.get('lang') ?? undefined,
    activeOnly: url.searchParams.get('activeOnly') ?? undefined,
    specialty: url.searchParams.get('specialty') ?? undefined,
    sortBy: url.searchParams.get('sortBy') ?? undefined,
    sortOrder: url.searchParams.get('sortOrder') ?? undefined,
  });

  const pagination = parsePaginationParams({
    page: String(query.page),
    pageSize: String(query.pageSize),
  });

  const { items, totalCount } = await staffService.listWithCount({
    ...query,
    offset: calculateOffset(pagination),
    limit: pagination.pageSize,
  });

  return ApiResponseBuilder.paginated(
    items,
    buildPaginationMeta(totalCount, pagination)
  );
}

export async function getStaff(request: NextRequest, slug: string) {
  const lang = new URL(request.url).searchParams.get('lang') ?? undefined;
  const staff = await staffService.getBySlug(slug, lang);

  if (!staff) {
    throw new NotFoundError('Staff', slug);
  }

  return ApiResponseBuilder.success(staff);
}

export async function createStaff(request: NextRequest) {
  const body = await request.json();
  const dto = createStaffSchema.parse(body);
  const created = await staffService.create(dto);
  return ApiResponseBuilder.success(created, { status: 201 });
}

export async function updateStaff(request: NextRequest, slug: string) {
  const body = await request.json();
  const dto = updateStaffSchema.parse(body);
  const updated = await staffService.update(slug, dto);

  if (!updated) {
    throw new NotFoundError('Staff', slug);
  }

  return ApiResponseBuilder.success(updated);
}

export async function deleteStaff(slug: string) {
  await staffService.delete(slug);
  return ApiResponseBuilder.success({ message: 'Staff member deleted successfully' });
}
```

#### 5.1.6 Service

```typescript
// src/server/services/staffService.ts

import { BaseService } from './base/baseService';
import { NotFoundError, ConflictError } from './base/ServiceError';
import { staffRepository } from '@/server/repositories/staff.repository';
import type { CreateStaffDto, UpdateStaffDto } from '@/server/dto/staff.dto';

class StaffService extends BaseService {
  async listWithCount(params: {
    activeOnly?: boolean;
    specialty?: string;
    lang?: string;
    offset: number;
    limit: number;
    sortBy?: string;
    sortOrder?: 'asc' | 'desc';
  }) {
    const [items, totalCount] = await Promise.all([
      staffRepository.list({
        activeOnly: params.activeOnly,
        specialty: params.specialty,
        lang: params.lang,
        offset: params.offset,
        limit: params.limit,
        sortBy: params.sortBy,
        sortOrder: params.sortOrder,
      }),
      staffRepository.count({
        activeOnly: params.activeOnly,
        specialty: params.specialty,
      }),
    ]);

    return { items, totalCount };
  }

  async getBySlug(slug: string, lang?: string) {
    return staffRepository.findBySlug(slug, lang);
  }

  async create(dto: CreateStaffDto) {
    const existing = await staffRepository.findBySlug(dto.slug ?? this.generateSlug(dto.name));
    if (existing) {
      throw new ConflictError(`Staff member with slug "${dto.slug}" already exists`);
    }

    return staffRepository.create({
      ...dto,
      slug: dto.slug ?? this.generateSlug(dto.name),
      tenantId: this.tenantId,
    });
  }

  async update(slug: string, dto: UpdateStaffDto) {
    const existing = await staffRepository.findBySlug(slug);
    if (!existing) return null;

    return staffRepository.update(existing.id, dto);
  }

  async delete(slug: string) {
    const existing = await staffRepository.findBySlug(slug);
    if (!existing) {
      throw new NotFoundError('Staff', slug);
    }

    await staffRepository.softDelete(existing.id);
  }

  private generateSlug(name: string): string {
    return name
      .toLowerCase()
      .replace(/[ąàáâãäå]/g, 'a')
      .replace(/[ęèéêë]/g, 'e')
      .replace(/[ìíîï]/g, 'i')
      .replace(/[ółòóôõö]/g, 'o')
      .replace(/[ùúûü]/g, 'u')
      .replace(/[ćç]/g, 'c')
      .replace(/[ńñ]/g, 'n')
      .replace(/[śš]/g, 's')
      .replace(/[źżž]/g, 'z')
      .replace(/[łľ]/g, 'l')
      .replace(/[^a-z0-9]+/g, '-')
      .replace(/^-+|-+$/g, '')
      .substring(0, 100);
  }
}

export const staffService = new StaffService();
```

#### 5.1.7 Repository

```typescript
// src/server/repositories/staff.repository.ts

import { db } from '@/db/drizzle';
import { staff } from '@/db/schema';
import { and, eq, sql, desc, asc, count } from 'drizzle-orm';
import { getTenantScope } from '@/server/context/tenantScope';

export const staffRepository = {
  async list(params: {
    activeOnly?: boolean;
    specialty?: string;
    lang?: string;
    offset: number;
    limit: number;
    sortBy?: string;
    sortOrder?: 'asc' | 'desc';
  }) {
    const scope = await getTenantScope();
    const conditions = [eq(staff.tenantId, scope.tenantId)];

    if (params.activeOnly === true) {
      conditions.push(eq(staff.isActive, true));
    }
    if (params.specialty) {
      conditions.push(eq(staff.specialization, params.specialty));
    }

    const orderColumn = params.sortBy === 'name' ? staff.name : staff.orderIndex;
    const orderFn = params.sortOrder === 'desc' ? desc : asc;

    const rows = await db
      .select()
      .from(staff)
      .where(and(...conditions))
      .orderBy(orderFn(orderColumn))
      .offset(params.offset)
      .limit(params.limit);

    return rows;
  },

  async count(params: { activeOnly?: boolean; specialty?: string }) {
    const scope = await getTenantScope();
    const conditions = [eq(staff.tenantId, scope.tenantId)];

    if (params.activeOnly === true) {
      conditions.push(eq(staff.isActive, true));
    }
    if (params.specialty) {
      conditions.push(eq(staff.specialization, params.specialty));
    }

    const [result] = await db
      .select({ total: count() })
      .from(staff)
      .where(and(...conditions));

    return result?.total ?? 0;
  },

  async findBySlug(slug: string, lang?: string) {
    const scope = await getTenantScope();
    const [row] = await db
      .select()
      .from(staff)
      .where(and(eq(staff.slug, slug), eq(staff.tenantId, scope.tenantId)))
      .limit(1);

    return row ?? null;
  },

  async create(data: {
    name: string;
    title: string;
    slug: string;
    specialization?: string;
    bio?: string;
    imageUrl?: string | null;
    orderIndex?: number;
    isActive: boolean;
    tenantId: string;
  }) {
    const [row] = await db
      .insert(staff)
      .values({
        name: data.name,
        title: data.title,
        slug: data.slug,
        specialization: data.specialization ?? null,
        bio: data.bio ?? null,
        imageUrl: data.imageUrl ?? null,
        orderIndex: data.orderIndex ?? 0,
        isActive: data.isActive,
        tenantId: data.tenantId,
      })
      .returning();

    return row;
  },

  async update(id: number, data: Partial<{
    name: string;
    title: string;
    specialization: string;
    bio: string;
    imageUrl: string | null;
    orderIndex: number;
    isActive: boolean;
  }>) {
    const [row] = await db
      .update(staff)
      .set({ ...data, updatedAt: new Date() })
      .where(eq(staff.id, id))
      .returning();

    return row;
  },

  async softDelete(id: number) {
    await db
      .update(staff)
      .set({ isActive: false, updatedAt: new Date() })
      .where(eq(staff.id, id));
  },
};
```

#### 5.1.8 Legacy Compatibility Shim

```typescript
// src/app/api/staff/route.ts (after migration — thin shim)

export { GET, POST } from '../v1/staff/route';
export { PUT, DELETE } from '../../_lib/methodNotAllowed';
```

### 5.2 Example API Responses

#### Success — Single Item

```json
{
  "success": true,
  "data": {
    "id": 1,
    "name": "dr n. med. Artur Śliwiński",
    "title": "Chirurg plastyczny",
    "slug": "dr-artur-sliwinski",
    "specialization": "Chirurgia plastyczna",
    "isActive": true
  },
  "metadata": {
    "apiVersion": "v1",
    "timestamp": "2026-06-27T00:00:00.000Z"
  },
  "requestId": "f7f84b1d-ee6a-4bce-9c2a-a1b2c3d4e5f6"
}
```

#### Success — Paginated List

```json
{
  "success": true,
  "data": [
    { "id": 1, "name": "dr n. med. Artur Śliwiński", "..." : "..." },
    { "id": 2, "name": "dr n. med. Maria Kowalska", "..." : "..." }
  ],
  "pagination": {
    "page": 1,
    "pageSize": 20,
    "totalCount": 11,
    "totalPages": 1,
    "hasMore": false
  },
  "metadata": {
    "apiVersion": "v1",
    "timestamp": "2026-06-27T00:00:00.000Z"
  },
  "requestId": "f7f84b1d-ee6a-4bce-9c2a-a1b2c3d4e5f6"
}
```

#### Error — Not Found

```json
{
  "success": false,
  "error": "Staff not found: non-existent-slug",
  "code": "NOT_FOUND",
  "requestId": "f7f84b1d-ee6a-4bce-9c2a-a1b2c3d4e5f6"
}
```

#### Error — Validation

```json
{
  "success": false,
  "error": "Validation failed",
  "code": "VALIDATION_ERROR",
  "details": {
    "formErrors": [],
    "fieldErrors": {
      "name": ["String must contain at least 1 character(s)"]
    }
  },
  "requestId": "f7f84b1d-ee6a-4bce-9c2a-a1b2c3d4e5f6"
}
```

#### Error — Internal

```json
{
  "success": false,
  "error": "Internal error",
  "code": "INTERNAL_ERROR",
  "requestId": "f7f84b1d-ee6a-4bce-9c2a-a1b2c3d4e5f6"
}
```

---

## 6. Acceptance Criteria Checklist

### AC-1: All v1 routes use `/api/v1` prefix

- [ ] `src/app/api/v1/` directory exists with all module sub-directories
- [ ] Every route in `v1/` uses `withApiHandler` wrapper
- [ ] No v1 route uses `withErrorHandling` directly
- [ ] `grep_search` for `withErrorHandling` in `src/app/api/v1/` returns 0 results
- [ ] All v1 route files export `runtime = 'nodejs'` and `dynamic = 'force-dynamic'`

### AC-2: Identical response structures across all endpoints

- [ ] Every success response includes `success: true`, `data`, `metadata`, `requestId`
- [ ] Every error response includes `success: false`, `error`, `code`, `requestId`
- [ ] Every paginated response includes `pagination` object with `page`, `pageSize`, `totalCount`, `totalPages`, `hasMore`
- [ ] `ApiResponseBuilder` is used in all controllers — no raw `NextResponse.json()` calls in v1 controllers
- [ ] `metadata.apiVersion` is set to `v1` on all v1 responses

### AC-3: Standardized error handling

- [ ] All `ServiceError` subclasses map to correct HTTP status codes (per §2.3.2)
- [ ] `ZodError` is auto-mapped to 400 with `VALIDATION_ERROR` code
- [ ] Unknown errors return 500 with `INTERNAL_ERROR` code and safe message
- [ ] Stack traces are never exposed in responses (only logged server-side)
- [ ] `x-request-id` header is set on every response (success and error)
- [ ] PII is redacted in all error logs via `getSafeErrorLogDetails`

### AC-4: Legacy routes remain functional

- [ ] All existing `/api/[module]` routes return valid responses during migration
- [ ] Legacy routes return the old response shape (`{ success, data?, error? }` without `metadata`)
- [ ] No 404s on any existing API URL during migration
- [ ] Legacy routes add `Deprecation: true` header after v1 migration is complete

### AC-5: Tenant isolation enforced

- [ ] All v1 route handlers resolve tenant context via `withApiHandler`
- [ ] All repository queries include `tenantId` filter via `getTenantScope()`
- [ ] `TenantBoundaryError` is thrown when cross-tenant access is attempted

### AC-6: Validation and build pass

- [ ] `npm run typecheck` passes with zero errors
- [ ] `npm run lint` passes with zero errors
- [ ] `npm run build` succeeds
- [ ] Integration tests exist for at least the pilot module (services)
- [ ] OpenAPI spec endpoint exists at `/api/v1/openapi`

---

## 7. Risk Register

| ID | Risk | Severity | Likelihood | Mitigation |
|----|------|----------|-----------|------------|
| RISK-01 | Breaking 200+ existing route imports during migration | **High** | Medium | Migrate one module at a time; typecheck after each; keep legacy shims |
| RISK-02 | Response shape change breaks frontend clients expecting old format | **High** | Medium | Legacy routes keep old shape; v1 routes are additive; frontend updated incrementally |
| RISK-03 | `withApiHandler` introduces latency from tenant resolution | Medium | Low | Tenant config is cached; `AsyncLocalStorage` has negligible overhead |
| RISK-04 | `ServiceError` move breaks existing imports | Medium | Medium | Re-export from old path (`src/services/base/ServiceError`) during transition |
| RISK-05 | Admin routes (100+) take longer than estimated to migrate | Medium | High | Batch admin routes; prioritize public-facing routes first |
| RISK-06 | OpenAPI spec generation adds build complexity | Low | Medium | Defer to post-migration; start with manual spec |
| RISK-07 | Tenant context not available in some edge cases (cron, webhooks) | Medium | Low | `withApiHandler` accepts `requireTenant: false` for system routes |

---

## 8. Estimated Timeline

| Phase | Duration | Modules | Deliverable |
|-------|----------|---------|-------------|
| Foundation | Week 1-2 | None (infrastructure) | All base classes, utilities, `withApiHandler`, `ApiResponseBuilder` |
| Pilot | Week 2-3 | `services` | First v1 route live, integration test, pattern validated |
| Batch 1 | Week 3-4 | `staff`, `procedures`, `procedure-categories` | 20 routes migrated |
| Batch 2 | Week 4 | `bookings`, `patients`, `availability` | 15 routes migrated |
| Batch 3 | Week 4-5 | `news`, `testimonials`, `gallery-sections` | 15 routes migrated |
| Batch 4 | Week 5 | `locations`, `specialties`, `contact`, `consent`, `privacy` | 15 routes migrated |
| Batch 5 | Week 5 | `price-catalog`, `exchange-rates`, `fx` | 10 routes migrated |
| Batch 6 | Week 5-6 | `auth` (29 routes) | Security-critical migration |
| Batch 7 | Week 6 | `admin/*` (100+ routes) | Admin dashboard APIs |
| Batch 8 | Week 6 | `ai/*`, `chatbot/*`, `seo/*`, `telemetry/*` | Feature-specific APIs |
| Deprecation | Week 7-8 | All legacy routes | Deprecation headers, sunset schedule, internal caller updates |
| Cleanup | Week 8 | Legacy route removal | Delete shims, remove `withErrorHandling`, final build |

**Total estimated effort:** 8 weeks (2 developers, part-time alongside other work)

---

## 9. 21-Mesh Task Summary

**Phase Status:** Analyze (planning complete — ready for implementation)
**Systems Engaged:** 2, 3, 5, 8, 11
**Optimizations Made:** System 10 (endpoint tier classification preserved), System 8 (tenant isolation enforced at API boundary)
**Compliance Check:** System 8 (PII redaction in error logs, tenant boundary enforcement), System 17 (N/A — no UI changes)

**Skills Selected (Subsystem 2):**
- `alien_engineering` (confidence: 0.2967)
- `laravel-patterns` (confidence: 0.2930)
- `database_management` (confidence: 0.2724)
- `documentation-generation` (confidence: 0.2566)
- `code_analysis` (confidence: 0.2467)
- `swift-protocol-di-testing` (confidence: 0.2530)
- `android-clean-architecture` (confidence: 0.2394)
- `dotnet-patterns` (confidence: 0.2387)

**Agents Assigned (Subsystem 3):**
- `ALIEN` → `alien_engineering_71f12578` — skills: [`alien_engineering`]
- `ALIEN` → `laravel-patterns_84729fc4` — skills: [`laravel-patterns`]
- `ALIEN` → `database_management_90c8a51e` — skills: [`database_management`]
- `DocumentationAgent` → `documentation-generation_9d606011` — skills: [`documentation-generation`]
- `ALIEN` → `code_analysis_5d85a6a0` — skills: [`code_analysis`]
- `ALIEN` → `swift-protocol-di-testing_1f9df989` — skills: [`swift-protocol-di-testing`]
- `ALIEN` → `android-clean-architecture_7b69ce04` — skills: [`android-clean-architecture`]
- `ALIEN` → `dotnet-patterns_f433177b` — skills: [`dotnet-patterns`]

**Validation:** Not required — this is a planning document, no code changes made. Implementation validation will run `npm run typecheck && npm run lint && npm run build` after each migration batch.
**Delegation:** Inline — no Task delegation needed for planning document creation.
