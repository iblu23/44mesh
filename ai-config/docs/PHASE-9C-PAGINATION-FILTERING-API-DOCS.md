# Phase 9C — Pagination, Filtering & API Documentation: Technical Implementation Plan

**Created:** 2026-06-27 | **Status:** Planning | **Author:** 31-System Mesh (Senior Architect mode)

---

## Objective

Standardize data retrieval patterns across all ALIEN Platform endpoints and automate the generation of high-quality API documentation. This plan builds on Phase 9A (`withApiHandler`, `ApiResponseBuilder`) and Phase 9B (DTO & Validation Layer) to close the remaining gaps in pagination consistency, filtering/search standardization, and API documentation automation.

**Existing foundation (already in production):**

- `src/lib/apiResponse.ts` — `ApiResponseBuilder` with `PaginationMeta` interface (`page`, `pageSize`, `totalCount`, `totalPages`, `hasMore`)
- `src/lib/withApiHandler.ts` — Phase 9A wrapper (error handling, tenant context, latency budgets, `x-request-id`)
- `src/dto/shared/common.ts` — `paginationQuerySchema` (`page`, `pageSize`, `sortBy`, `sortOrder`)
- `src/server/controllers/baseController.ts` — `BaseController.parseQuery()`, `BaseController.paginated()`
- `src/dto/` — 10 domain DTO files with `*ListQueryDto` schemas extending `paginationQuerySchema`
- `src/server/validators/` — Domain validators with filter schemas (e.g., `priceEntryFiltersSchema`, `listContactMessagesQuerySchema`)

**Gaps this plan closes:**

- **Inconsistent pagination shapes** — `price-management` returns duplicated pagination fields; `data/route.ts` uses `limit` instead of `pageSize`; `price-list/search` uses `offset`-based with `hasMore`; `client-messages` returns no pagination meta at all
- **No cursor-based pagination** — large datasets (audit logs, price entries) require cursor pagination for performance; only offset-based exists
- **No standardized filtering framework** — each endpoint implements filters ad-hoc; no shared `FilterOperator` or `FilterBuilder` abstraction
- **No unified search contract** — some endpoints use `q`, others use `search`; no relevance scoring standard
- **No OpenAPI/Swagger generation** — API documentation is manual and drifts from code
- **No automated endpoint discovery** — route handlers are not introspected for documentation
- **Dual pagination schemas** — `src/dto/shared/common.ts` and `src/server/dto/common.ts` both define `paginationQuerySchema` with identical shapes; must consolidate

---

## Table of Contents

1. [Architectural Design](#1-architectural-design)
2. [Standardized Response Schema](#2-standardized-response-schema)
3. [Pagination Implementation](#3-pagination-implementation)
4. [Sorting, Filtering & Searching](#4-sorting-filtering--searching)
5. [Middleware & Decorator Pattern](#5-middleware--decorator-pattern)
6. [API Documentation Automation](#6-api-documentation-automation)
7. [Project Structure & Deliverables](#7-project-structure--deliverables)
8. [Migration Strategy](#8-migration-strategy)
9. [Quality Assurance & Acceptance Criteria](#9-quality-assurance--acceptance-criteria)
10. [Risk Register](#10-risk-register)
11. [Estimated Timeline](#11-estimated-timeline)
12. [21-Mesh Task Summary](#12-21-mesh-task-summary)

---

## 1. Architectural Design

### 1.1 Design Principles

| Principle | Enforcement |
|-----------|-------------|
| **One pagination contract** | All list endpoints return the same `PaginatedResponse<T>` envelope — no exceptions |
| **Offset for UI, cursor for scale** | Offset-based pagination for admin UI tables; cursor-based for large datasets and API consumers |
| **Filters are declarative** | Each domain defines a `*FilterDto` that extends `BaseFilterDto`; no inline filter parsing in routes |
| **Search is parameterized** | `search` parameter with domain-defined searchable fields; no ad-hoc `q`/`query`/`keyword` variants |
| **Documentation is generated, not written** | OpenAPI spec is auto-generated from route metadata + Zod schemas; manual edits are prohibited |
| **Backward compatible** | Legacy `limit` parameter is accepted via alias and mapped to `pageSize` internally |

### 1.2 Data Flow (Extended from Phase 9B)

```
HTTP Request (GET /api/procedures?page=2&pageSize=20&search=laser&sortBy=name&sortOrder=asc)
    |
    v
+--------------------------------------------------+
|  withApiHandler (Phase 9A - error, tenant, log)  |
+--------------------------+-----------------------+
                           |
                           v
+--------------------------------------------------+
|  withValidation (Phase 9B - DTO enforcement)     |
|  - Parse query -> ListQueryDto                   |
|  - Extract pagination params                     |
|  - Extract filter params                         |
|  - Extract search param                          |
+--------------------------+-----------------------+
                           | typed ListQueryDto
                           v
+--------------------------------------------------+
|  withPagination (Phase 9C - new)                 |
|  - Detect offset vs cursor mode                  |
|  - Build PaginatedQuery from ListQueryDto        |
|  - Inject pagination context into request        |
+--------------------------+-----------------------+
                           | PaginatedQuery
                           v
+--------------------------------------------------+
|  Controller                                      |
|  - Calls service with PaginatedQuery + filters   |
|  - Receives PaginatedResult<T> from service      |
|  - Returns via ApiResponseBuilder.paginated()    |
+--------------------------+-----------------------+
                           | PaginatedResponse<T>
                           v
+--------------------------------------------------+
|  ApiResponseBuilder.paginated()                  |
|  - Serializes to standardized envelope:           |
|    { data: T[], meta: PaginationMeta }            |
+--------------------------------------------------+
```

### 1.3 Pagination Mode Selection Matrix

| Use Case | Mode | Rationale |
|----------|------|-----------|
| Admin data tables (bookings, patients, staff) | Offset | UI needs page numbers, jump-to-page |
| Procedure price list (public) | Offset | SEO-crawlable, cacheable by page number |
| Audit logs | Cursor | Large dataset, append-only, no random access needed |
| Notifications | Cursor | Real-time feed, newest-first, cursor stability |
| Search results | Offset | Relevance ranking, page-based navigation |
| Export / bulk fetch | Cursor | Iterative consumption, no count needed |

---

## 2. Standardized Response Schema

### 2.1 Universal Response Envelope

All list endpoints MUST return the following structure. Non-list endpoints continue using the Phase 9A `ApiResponseBuilder.success()` envelope.

```typescript
// src/lib/apiResponse.ts (extended)

interface PaginationMeta {
  page: number;
  pageSize: number;
  total: number;
  pages: number;
  hasMore: boolean;
}

interface CursorMeta {
  cursor: string | null;
  hasNext: boolean;
  pageSize: number;
}

interface PaginatedResponse<T> {
  success: true;
  data: T[];
  meta: PaginationMeta | CursorMeta;
  requestId: string;
}
```

**Offset-based response example:**
```json
{
  "success": true,
  "data": [
    { "id": 1, "name": "Laser Hair Removal", "price": 500 },
    { "id": 2, "name": "Botox Treatment", "price": 1200 }
  ],
  "meta": {
    "page": 1,
    "pageSize": 20,
    "total": 135,
    "pages": 7,
    "hasMore": true
  },
  "requestId": "550e8400-e29b-41d4-a716-446655440000"
}
```

**Cursor-based response example:**
```json
{
  "success": true,
  "data": [
    { "id": 101, "eventType": "login", "createdAt": "2026-06-27T10:00:00Z" },
    { "id": 102, "eventType": "logout", "createdAt": "2026-06-27T10:05:00Z" }
  ],
  "meta": {
    "cursor": "eyJpZCI6MTAyLCJjcmVhdGVkQXQiOiIyMDI2LTA2LTI3VDEwOjA1OjAwWiJ9",
    "hasNext": true,
    "pageSize": 50
  },
  "requestId": "550e8400-e29b-41d4-a716-446655440000"
}
```

### 2.2 Breaking Changes from Current State

| Current Pattern | Standardized Pattern | Migration |
|----------------|---------------------|-----------|
| `pagination: { page, limit, total, totalPages }` | `meta: { page, pageSize, total, pages, hasMore }` | Accept both `limit` and `pageSize` as query params; response uses `meta` only |
| `page, limit, total, totalPages` (top-level duplicates) | Removed — only `meta` contains pagination | Remove top-level duplicates from `price-management` route |
| `{ results, totalCount, query, pagination: { limit, offset, hasMore } }` | `{ success, data, meta: { page, pageSize, total, pages, hasMore } }` | Migrate `price-list/search` to standard envelope |
| No pagination meta (client-messages) | `meta: { page, pageSize, total, pages, hasMore }` | Add pagination to `listClientMessages` service |

### 2.3 Backward Compatibility Layer

To avoid breaking existing API consumers:

1. **Query parameter aliases:** `limit` is accepted as an alias for `pageSize` (deprecated, logs warning)
2. **Response field aliases:** During migration period (1 release cycle), both `pagination` and `meta` are included in responses. `pagination` is marked deprecated via `ResponseMetadata.deprecated = true`
3. **After deprecation period:** `pagination` field is removed; only `meta` remains

```typescript
// src/lib/apiResponse.ts — backward compat wrapper

static paginatedCompat<T>(
  data: T[],
  pagination: PaginationMeta,
  requestId?: string,
): NextResponse {
  const response = ApiResponseBuilder.paginated(data, pagination, requestId);
  // Inject legacy pagination field for backward compat
  const body = response.body as Record<string, unknown>;
  body.pagination = {
    page: pagination.page,
    limit: pagination.pageSize,
    total: pagination.total,
    totalPages: pagination.pages,
  };
  return response;
}
```

---

## 3. Pagination Implementation

### 3.1 Offset-Based Pagination

**Query parameters:**

| Parameter | Type | Default | Constraints | Description |
|-----------|------|---------|-------------|-------------|
| `page` | number | 1 | min: 1 | Current page number (1-indexed) |
| `pageSize` | number | 20 | min: 1, max: 100 | Items per page |
| `limit` | number | — | alias for `pageSize` | Deprecated — maps to `pageSize` |

**Standardized Zod schema (replaces both existing paginationQuerySchema definitions):**

```typescript
// src/dto/shared/pagination.ts

import { z } from 'zod';

export const offsetPaginationSchema = z.object({
  page: z.coerce.number().int().min(1).default(1),
  pageSize: z.coerce.number().int().min(1).max(100).default(20),
  sortBy: z.string().trim().min(1).max(100).optional(),
  sortOrder: z.enum(['asc', 'desc']).default('asc'),
}).transform((data) => {
  return {
    ...data,
    offset: (data.page - 1) * data.pageSize,
  };
});

export type OffsetPagination = z.infer<typeof offsetPaginationSchema>;
```

**Service-layer interface:**

```typescript
export interface OffsetPaginationParams {
  page: number;
  pageSize: number;
  offset: number;
  sortBy?: string;
  sortOrder: 'asc' | 'desc';
}

export interface PaginatedResult<T> {
  data: T[];
  total: number;
}

export function buildPaginationMeta(
  params: OffsetPaginationParams,
  total: number,
): PaginationMeta {
  return {
    page: params.page,
    pageSize: params.pageSize,
    total,
    pages: Math.ceil(total / params.pageSize) || 0,
    hasMore: params.page * params.pageSize < total,
  };
}
```

### 3.2 Cursor-Based Pagination

**Query parameters:**

| Parameter | Type | Default | Constraints | Description |
|-----------|------|---------|-------------|-------------|
| `cursor` | string | null | base64-encoded | Opaque cursor from previous response |
| `pageSize` | number | 50 | min: 1, max: 100 | Items per page |
| `direction` | enum | `next` | `next` or `prev` | Fetch direction |

**Standardized Zod schema:**

```typescript
export const cursorPaginationSchema = z.object({
  cursor: z.string().optional(),
  pageSize: z.coerce.number().int().min(1).max(100).default(50),
  direction: z.enum(['next', 'prev']).default('next'),
});

export type CursorPagination = z.infer<typeof cursorPaginationSchema>;
```

**Cursor encoding/decoding:**

```typescript
export interface CursorPayload {
  id: number;
  [key: string]: string | number;
}

export function encodeCursor(payload: CursorPayload): string {
  return Buffer.from(JSON.stringify(payload), 'utf-8').toString('base64url');
}

export function decodeCursor(cursor: string): CursorPayload {
  const decoded = Buffer.from(cursor, 'base64url').toString('utf-8');
  const parsed = JSON.parse(decoded);
  if (typeof parsed.id !== 'number') {
    throw new Error('Invalid cursor: missing id field');
  }
  return parsed as CursorPayload;
}
```

**Service-layer interface:**

```typescript
export interface CursorPaginationParams {
  pageSize: number;
  direction: 'next' | 'prev';
  cursor: CursorPayload | null;
}

export interface CursorResult<T> {
  data: T[];
  nextCursor: string | null;
  hasNext: boolean;
}

export function buildCursorMeta(
  result: CursorResult<unknown>,
  pageSize: number,
): CursorMeta {
  return {
    cursor: result.nextCursor,
    hasNext: result.hasNext,
    pageSize,
  };
}
```

### 3.3 Schema Consolidation

**Current state:** Two identical `paginationQuerySchema` definitions exist:
- `src/dto/shared/common.ts` (Phase 9B — canonical)
- `src/server/dto/common.ts` (Phase 9A — legacy)

**Action:** Deprecate `src/server/dto/common.ts` and re-export from `src/dto/shared/pagination.ts`:

```typescript
// src/server/dto/common.ts — deprecated, re-exports only
export {
  paginationQuerySchema,
  type PaginationQuery,
} from '@/dto/shared/pagination';
```

All new code imports from `@/dto/shared/pagination`. Existing imports from `@/server/dto/common` continue working via re-export.

---

## 4. Sorting, Filtering & Searching

### 4.1 Sorting

**Standardized query parameters:**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `sortBy` | string | domain-specific | Field name to sort by |
| `sortOrder` | enum | `asc` | `asc` or `desc` |

**Domain-specific allowed sort fields:** Each domain defines a `sortableFields` constant that whitelists allowed `sortBy` values. This prevents SQL injection via arbitrary column names.

```typescript
// src/dto/shared/pagination.ts

export function createSortSchema<T extends string>(
  allowedFields: readonly T[],
  defaultField: T,
) {
  return z.object({
    sortBy: z.enum(allowedFields as unknown as [T, ...T[]]).default(defaultField),
    sortOrder: z.enum(['asc', 'desc']).default('asc'),
  });
}
```

**Per-domain example:**

```typescript
// src/dto/procedure/procedure.dto.ts

const PROCEDURE_SORTABLE_FIELDS = ['name', 'price', 'createdAt', 'orderIndex'] as const;

export const procedureSortSchema = createSortSchema(
  PROCEDURE_SORTABLE_FIELDS,
  'orderIndex',
);
```

### 4.2 Filtering

**Design:** Each domain defines a `*FilterDto` that extends a base filter schema. Filters are declarative — the controller passes the typed filter object to the service, and the service translates it to Drizzle `where` conditions.

**Base filter schema:**

```typescript
// src/dto/shared/filter.ts

import { z } from 'zod';

export const baseFilterSchema = z.object({}).catchall(z.union([
  z.string(),
  z.number(),
  z.boolean(),
  z.array(z.union([z.string(), z.number()])),
]));

export type BaseFilter = z.infer<typeof baseFilterSchema>;
```

**Filter operators (for advanced filtering):**

For endpoints that need range or comparison filters, a structured filter syntax is supported:

| Operator | Query Format | SQL Equivalent | Example |
|----------|-------------|----------------|---------|
| Equals | `?field=value` | `WHERE field = value` | `?status=active` |
| Not equals | `?field[ne]=value` | `WHERE field != value` | `?status[ne]=archived` |
| Greater than | `?field[gt]=value` | `WHERE field > value` | `?price[gt]=500` |
| Less than | `?field[lt]=value` | `WHERE field < value` | `?price[lt]=2000` |
| Range | `?field[gte]=v1&field[lte]=v2` | `WHERE field BETWEEN v1 AND v2` | `?price[gte]=500&price[lte]=2000` |
| In array | `?field[in]=v1,v2,v3` | `WHERE field IN (v1,v2,v3)` | `?status[in]=active,pending` |
| Like | `?field[like]=pattern` | `WHERE field ILIKE pattern` | `?name[like]=%laser%` |

**Filter parser:**

```typescript
// src/dto/shared/filter.ts

const OPERATORS = ['eq', 'ne', 'gt', 'gte', 'lt', 'lte', 'in', 'like'] as const;
type Operator = (typeof OPERATORS)[number];

export interface FilterCondition {
  field: string;
  operator: Operator;
  value: string | number | boolean | (string | number)[];
}

export interface ParsedFilters {
  [field: string]: FilterCondition;
}

export function parseFilterParams(
  searchParams: URLSearchParams,
  allowedFields: ReadonlySet<string>,
): ParsedFilters {
  const filters: ParsedFilters = {};

  for (const [key, value] of searchParams.entries()) {
    const match = key.match(/^(\w+)\[(\w+)\]$/);
    if (match) {
      const [, field, operator] = match;
      if (!allowedFields.has(field) || !OPERATORS.includes(operator as Operator)) {
        continue;
      }
      const parsedValue = operator === 'in'
        ? value.split(',').map((v) => v.trim())
        : isNaN(Number(value)) ? value : Number(value);

      filters[field] = {
        field,
        operator: operator as Operator,
        value: parsedValue as string | number | (string | number)[],
      };
    } else if (allowedFields.has(key)) {
      filters[key] = {
        field: key,
        operator: 'eq',
        value: isNaN(Number(value)) ? value : Number(value),
      };
    }
  }

  return filters;
}
```

**Per-domain filter schema example:**

```typescript
// src/dto/procedure/procedure.dto.ts

export const procedureFilterSchema = z.object({
  category: z.string().optional(),
  subcategory: z.string().optional(),
  isActive: z.boolean().optional(),
  isFeatured: z.boolean().optional(),
  minPrice: z.coerce.number().min(0).optional(),
  maxPrice: z.coerce.number().min(0).optional(),
});

export type ProcedureFilter = z.infer<typeof procedureFilterSchema>;
```

### 4.3 Searching

**Standardized parameter:** `search` (not `q`, `query`, `keyword`, or `searchTerm`)

**Contract:**

- `search` is a free-text query string (1-200 chars)
- Each domain defines `searchableFields` — the columns searched
- Search uses `ILIKE` with OR conditions across searchable fields
- Search is case-insensitive
- Search can be combined with filters and pagination

```typescript
// src/dto/shared/search.ts

import { z } from 'zod';

export const searchSchema = z.string().trim().min(1).max(200).optional();

export type SearchParam = z.infer<typeof searchSchema>;

export interface SearchConfig {
  fields: readonly string[];
  minQueryLength?: number;
}
```

**Per-domain example:**

```typescript
// src/dto/procedure/procedure.dto.ts

export const PROCEDURE_SEARCHABLE_FIELDS = ['name', 'description', 'category'] as const;

export const procedureSearchConfig: SearchConfig = {
  fields: PROCEDURE_SEARCHABLE_FIELDS,
  minQueryLength: 2,
};
```

**Service-layer search builder:**

```typescript
// src/server/utils/queryBuilder.ts

import { sql } from 'drizzle-orm';
import type { SearchConfig } from '@/dto/shared/search';

export function buildSearchCondition(
  search: string | undefined,
  config: SearchConfig,
) {
  if (!search || search.length < (config.minQueryLength ?? 1)) {
    return undefined;
  }

  const conditions = config.fields.map(
    (field) => sql`${sql.identifier(field)} ILIKE ${'%' + search + '%'}`
  );

  return sql.join(conditions, sql` OR `);
}
```

---

## 5. Middleware & Decorator Pattern

### 5.1 withPagination Middleware

A composable wrapper that sits between `withApiHandler` and the route handler. It parses pagination parameters, validates them, and injects a typed `PaginationContext` into the request.

```typescript
// src/lib/withPagination.ts

import { NextRequest, NextResponse } from 'next/server';
import {
  offsetPaginationSchema,
  cursorPaginationSchema,
  type OffsetPagination,
  type CursorPagination,
} from '@/dto/shared/pagination';

export type PaginationMode = 'offset' | 'cursor';

export interface PaginationContext {
  mode: PaginationMode;
  offset?: OffsetPagination;
  cursor?: CursorPagination;
}

declare module 'next/server' {
  interface NextRequest {
    pagination?: PaginationContext;
  }
}

interface WithPaginationOptions {
  mode: PaginationMode;
  defaultPageSize?: number;
  maxPageSize?: number;
}

export function withPagination<TRequest extends NextRequest = NextRequest>(
  handler: (request: TRequest) => Promise<Response> | Response,
  options: WithPaginationOptions,
): (request: TRequest) => Promise<Response> {
  const schema = options.mode === 'cursor'
    ? cursorPaginationSchema
    : offsetPaginationSchema;

  return async function wrappedHandler(request: TRequest): Promise<Response> {
    const url = new URL(request.url);
    const params = Object.fromEntries(url.searchParams.entries());

    // Handle legacy limit -> pageSize alias
    if (params.limit && !params.pageSize) {
      params.pageSize = params.limit;
    }

    const parsed = schema.safeParse(params);

    if (!parsed.success) {
      return NextResponse.json(
        {
          success: false,
          error: 'Invalid pagination parameters',
          code: 'INVALID_PAGINATION',
          details: parsed.error.flatten(),
          requestId: request.headers.get('x-request-id') ?? '',
        },
        { status: 400 },
      );
    }

    request.pagination = {
      mode: options.mode,
      ...(options.mode === 'offset'
        ? { offset: parsed.data as OffsetPagination }
        : { cursor: parsed.data as CursorPagination }),
    };

    return handler(request);
  };
}
```

### 5.2 Usage Pattern (Composed with Phase 9A/9B)

```typescript
// src/app/api/procedures/route.ts

export const GET = withApiHandler(
  withPagination(
    withValidation(
      async (request: NextRequest) => {
        const pagination = request.pagination!.offset!;
        const filters = procedureFilterSchema.parse(
          extractFilterParams(request.url)
        );
        const search = request.nextUrl.searchParams.get('search') ?? undefined;

        const result = await procedureService.list({
          pagination,
          filters,
          search,
        });

        return ApiResponseBuilder.paginated(
          result.data.map(toProcedureResponseDto),
          buildPaginationMeta(pagination, result.total),
          request.headers.get('x-request-id') ?? '',
        );
      },
      { query: procedureListQuerySchema },
    ),
    { mode: 'offset', defaultPageSize: 20, maxPageSize: 100 },
  ),
  { route: '/api/procedures' },
);
```

### 5.3 Service-Layer Interface

All list services MUST implement a standardized interface:

```typescript
// src/server/services/types.ts

import type { OffsetPagination, CursorPagination } from '@/dto/shared/pagination';

export interface ListServiceParams<Filter> {
  pagination: OffsetPagination | CursorPagination;
  filters?: Filter;
  search?: string;
}

export interface OffsetListResult<T> {
  data: T[];
  total: number;
}

export interface CursorListResult<T> {
  data: T[];
  nextCursor: string | null;
  hasNext: boolean;
}

export type ListService<T, Filter> = (
  params: ListServiceParams<Filter>,
) => Promise<OffsetListResult<T> | CursorListResult<T>>;
```

### 5.4 Query Builder Utility

A shared utility that translates `OffsetPagination` + filters + search into Drizzle query options:

```typescript
// src/server/utils/queryBuilder.ts

import { type AnyColumn } from 'drizzle-orm';
import type { OffsetPagination } from '@/dto/shared/pagination';
import type { ParsedFilters } from '@/dto/shared/filter';
import type { SearchConfig } from '@/dto/shared/search';

export interface DrizzleQueryOptions {
  limit: number;
  offset: number;
  orderBy?: { column: AnyColumn; direction: 'asc' | 'desc' };
  where?: ReturnType<typeof import('drizzle-orm').sql.raw>;
}

export function buildQueryOptions(
  pagination: OffsetPagination,
  sortColumnMap: Record<string, AnyColumn>,
  filters?: ParsedFilters,
  searchConfig?: SearchConfig,
  search?: string,
): DrizzleQueryOptions {
  const orderByColumn = pagination.sortBy
    ? sortColumnMap[pagination.sortBy]
    : sortColumnMap.default;

  return {
    limit: pagination.pageSize,
    offset: pagination.offset,
    orderBy: {
      column: orderByColumn,
      direction: pagination.sortOrder,
    },
    where: buildWhereClause(filters, searchConfig, search),
  };
}
```

---

## 6. API Documentation Automation

### 6.1 Approach: Code-First OpenAPI Generation

The ALIEN Platform uses a **code-first** approach: OpenAPI specifications are generated from route metadata and Zod schemas, not written manually. This ensures documentation is always synchronized with code.

**Tool:** `@asteasolutions/zod-to-openapi` — converts Zod schemas to OpenAPI 3.1 components. This library is chosen because:

- It works with the existing Zod schemas from Phase 9B
- It produces standard OpenAPI 3.1 YAML/JSON
- It supports custom type mapping for ALIEN-specific types
- It has no runtime dependency — generation is a build-time step

### 6.2 Route Metadata Registry

Each API route file exports a static metadata object that the generator reads:

```typescript
// src/app/api/procedures/route.ts

export const routeMetadata = {
  tag: 'Procedures',
  summary: 'List procedures with pagination, filtering, and search',
  description: 'Returns a paginated list of medical procedures.',
  method: 'GET',
  path: '/api/procedures',
  pagination: 'offset',
  querySchema: procedureListQuerySchema,
  filterSchema: procedureFilterSchema,
  responseSchema: z.object({
    success: z.literal(true),
    data: z.array(procedureListItemSchema),
    meta: paginationMetaSchema,
    requestId: z.string(),
  }),
  examples: {
    request: '/api/procedures?page=1&pageSize=20&search=laser',
    response: {
      success: true,
      data: [{ id: 1, name: 'Laser Hair Removal' }],
      meta: { page: 1, pageSize: 20, total: 135, pages: 7, hasMore: true },
      requestId: '550e8400',
    },
  },
  security: [{ type: 'bearer', optional: true }],
} as const;
```

### 6.3 OpenAPI Generator Script

```typescript
// scripts/generate-openapi.ts

import { OpenAPIRegistry, OpenApiGeneratorV3_1 } from '@asteasolutions/zod-to-openapi';
import { writeFileSync, mkdirSync } from 'fs';
import { join } from 'path';
import { z } from 'zod';

const registry = new OpenAPIRegistry();

// Register security schemes
const bearerAuth = registry.registerComponent('securitySchemes', 'bearerAuth', {
  type: 'http',
  scheme: 'bearer',
  bearerFormat: 'JWT',
});

// Register common schemas
registry.register('PaginationMeta', paginationMetaSchema);
registry.register('CursorMeta', cursorMetaSchema);
registry.register('ApiError', apiErrorSchema);

// Auto-discover route metadata from src/app/api
const routeModules = await discoverRouteMetadata('src/app/api');

for (const mod of routeModules) {
  const meta = mod.routeMetadata;
  registry.registerPath({
    method: meta.method.toLowerCase(),
    path: meta.path,
    tags: [meta.tag],
    summary: meta.summary,
    description: meta.description,
    security: meta.security?.map(() => ({ [bearerAuth.name]: [] })),
    request: { query: meta.querySchema },
    responses: {
      '200': {
        description: 'Successful response',
        content: {
          'application/json': {
            schema: meta.responseSchema,
            examples: meta.examples?.response
              ? { default: { value: meta.examples.response } }
              : undefined,
          },
        },
      },
      '400': {
        description: 'Validation error',
        content: { 'application/json': { schema: apiErrorSchema } },
      },
    },
  });
}

const generator = new OpenApiGeneratorV3_1(registry.definitions);
const spec = generator.generateDocument({
  openapi: '3.1.0',
  info: {
    title: 'ALIEN Platform API',
    version: '1.0.0',
    description: 'Luxury medical platform API with standardized pagination, filtering, and search.',
  },
  servers: [
    { url: 'https://alien-platform.com/api', description: 'Production' },
    { url: 'http://localhost:3000/api', description: 'Development' },
  ],
});

// Write outputs
const outDir = 'docs/api';
mkdirSync(join(outDir, 'examples'), { recursive: true });
writeFileSync(join(outDir, 'openapi.yaml'), yamlString(spec));
writeFileSync(join(outDir, 'swagger.json'), JSON.stringify(spec, null, 2));
```

### 6.4 Endpoint Grouping & Tagging

Endpoints are grouped by domain tag. The generator reads the `tag` field from `routeMetadata` and organizes the OpenAPI spec accordingly.

| Tag | Endpoints | Description |
|-----|-----------|-------------|
| **Procedures** | `GET /api/procedures`, `GET /api/procedures/[slug]`, `POST /api/procedures` | Medical procedure catalog |
| **Booking** | `GET /api/bookings`, `POST /api/bookings`, `PATCH /api/bookings/[id]` | Appointment management |
| **Patient** | `GET /api/patients`, `POST /api/patients`, `PATCH /api/patients/[id]` | Patient records (PII-protected) |
| **Staff** | `GET /api/staff`, `GET /api/staff/[slug]` | Physician/staff profiles |
| **Auth** | `POST /api/auth/login`, `POST /api/auth/verify-2fa` | Authentication & 2FA |
| **Pricing** | `GET /api/price-management`, `GET /api/procedures/price-list` | Price catalog and exchange rates |
| **Admin** | `GET /api/admin/redirects`, `GET /api/admin/audit-logs` | Admin operations |
| **SEO** | `GET /api/seo/config`, `POST /api/seo/faq/generate` | SEO configuration |
| **Notifications** | `GET /api/notifications`, `PATCH /api/notifications/settings` | Notification management |
| **Settings** | `GET /api/settings`, `PATCH /api/settings` | Platform settings |
| **Health** | `GET /api/v1/health` | System health check |

### 6.5 API Versioning

**Current version:** `v1` (embedded in `ApiResponseBuilder` metadata as `apiVersion: 'v1'`)

**Versioning strategy:**

- **URL-based:** `/api/v1/...`, `/api/v2/...` — new versions get a new route folder `src/app/api/v2/`
- **Header-based (optional):** `Accept: application/vnd.alien.v1+json` — supported but not required
- **Deprecation:** Old versions set `ResponseMetadata.deprecated = true` and `sunsetAt` date
- **Overlap period:** At least 2 release cycles before removing a deprecated version

### 6.6 Example Files

Each endpoint ships with request/response examples stored as separate files:

```
docs/api/examples/
  procedures-list-request.json
  procedures-list-response.json
  procedures-detail-response.json
  booking-create-request.json
  booking-create-response.json
  patient-list-response.json
  auth-login-request.json
  auth-login-response.json
  ...
```

These examples are referenced by the OpenAPI spec via `$ref` and are also useful for integration tests.

### 6.7 CI/CD Integration

Documentation generation is integrated into the CI pipeline:

1. **Pre-commit hook:** `npm run openapi:generate` regenerates `docs/api/openapi.yaml` and `docs/api/swagger.json`
2. **Diff check:** If generated files differ from committed files, the build fails with: "API documentation is out of sync. Run `npm run openapi:generate` and commit the changes."
3. **Swagger UI:** A dev-only route at `/api-docs` serves Swagger UI from the generated `swagger.json`
4. **npm scripts:**

```json
{
  "scripts": {
    "openapi:generate": "tsx scripts/generate-openapi.ts",
    "openapi:validate": "tsx scripts/validate-openapi.ts",
    "openapi:serve": "next dev --port 3001 & openapi-ui-server"
  }
}
```

---

## 7. Project Structure & Deliverables

### 7.1 Directory Architecture

```
docs/api/
  openapi.yaml              # Generated OpenAPI 3.1 spec (YAML)
  swagger.json              # Generated OpenAPI 3.1 spec (JSON)
  examples/                 # Per-endpoint request/response examples
    procedures-list-request.json
    procedures-list-response.json
    booking-create-request.json
    booking-create-response.json
    patient-list-response.json
    auth-login-request.json
    auth-login-response.json
    ...
```

### 7.2 Source File Structure (New & Modified)

```
src/
  dto/
    shared/
      pagination.ts         # NEW — offset/cursor schemas, buildPaginationMeta
      filter.ts             # NEW — baseFilterSchema, parseFilterParams
      search.ts             # NEW — searchSchema, SearchConfig
      common.ts             # MODIFIED — re-export from pagination.ts
  lib/
    apiResponse.ts          # MODIFIED — add CursorMeta, PaginatedResponse
    withPagination.ts       # NEW — withPagination middleware
  server/
    dto/
      common.ts             # MODIFIED — re-export (deprecate)
    services/
      types.ts              # NEW — ListServiceParams, ListResult types
    utils/
      queryBuilder.ts       # NEW — buildQueryOptions, buildSearchCondition
    controllers/
      baseController.ts     # MODIFIED — add cursor pagination support
  app/
    api/
      procedures/route.ts   # MODIFIED — adopt withPagination, routeMetadata
      bookings/route.ts     # MODIFIED — adopt withPagination, routeMetadata
      patients/route.ts     # MODIFIED — adopt withPagination, routeMetadata
      price-management/route.ts  # MODIFIED — remove duplicate pagination
      procedures/price-list/search/route.ts  # MODIFIED — standardize
      dashboard/client-messages/route.ts      # MODIFIED — add pagination
      admin/redirects/route.ts               # MODIFIED — adopt withPagination

scripts/
  generate-openapi.ts       # NEW — OpenAPI generator
  validate-openapi.ts       # NEW — validates spec against route metadata

tests/
  unit/
    pagination.test.ts      # NEW
    filter.test.ts          # NEW
    queryBuilder.test.ts    # NEW
  integration/
    api-pagination.test.ts  # NEW
    api-filtering.test.ts   # NEW
```

### 7.3 Deliverables Checklist

| Deliverable | Type | Priority |
|-------------|------|----------|
| `src/dto/shared/pagination.ts` | New file | P0 |
| `src/dto/shared/filter.ts` | New file | P0 |
| `src/dto/shared/search.ts` | New file | P0 |
| `src/lib/withPagination.ts` | New file | P0 |
| `src/server/services/types.ts` | New file | P0 |
| `src/server/utils/queryBuilder.ts` | New file | P0 |
| `src/lib/apiResponse.ts` extended | Modified | P0 |
| `scripts/generate-openapi.ts` | New file | P1 |
| `docs/api/openapi.yaml` | Generated | P1 |
| `docs/api/swagger.json` | Generated | P1 |
| `docs/api/examples/*.json` | New files | P1 |
| 10 route files migrated | Modified | P1 |
| Unit + integration tests | New files | P1 |

---

## 8. Migration Strategy

### 8.1 Phase Approach

| Phase | Scope | Duration | Risk |
|-------|-------|----------|------|
| Foundation | Create shared schemas, middleware, query builder | 2 days | Low |
| API Response | Extend ApiResponseBuilder with CursorMeta | 1 day | Low |
| Pilot Migration | Migrate 2 endpoints, validate pattern | 2 days | Medium |
| Full Migration | Migrate remaining 8 endpoints | 3 days | Medium |
| OpenAPI Gen | Add route metadata, generator, CI | 2 days | Low |
| Compat Removal | Remove legacy aliases | 1 release later | Low |

### 8.2 Per-Endpoint Migration Checklist

1. Add routeMetadata export with tag, schemas, examples
2. Wrap handler with withPagination (offset or cursor)
3. Replace inline filter parsing with domain FilterSchema
4. Replace q param with search param
5. Replace ad-hoc pagination with ApiResponseBuilder.paginated()
6. Add unit test for pagination meta
7. Add integration test for list endpoint
8. Run typecheck and lint

---

## 9. Quality Assurance & Acceptance Criteria

### 9.1 Validation Protocols

| Protocol | Method | Tool |
|----------|--------|------|
| Every list endpoint supports standardized pagination | Integration test: hit each list endpoint, assert meta field present | Playwright + vitest |
| Filtering logic is consistent across models | Unit test: each domain FilterSchema produces same SQL structure | vitest |
| Documentation updates triggered on code change | CI check: openapi:generate produces no diff vs committed | GitHub Actions |
| Cursor pagination works on large datasets | Integration test: fetch 1000+ audit logs via cursor, assert no skips | vitest |
| Backward compat: limit alias works | Integration test: send limit=20, assert pageSize=20 in meta | Playwright |
| Search is case-insensitive | Unit test: buildSearchCondition with mixed case | vitest |
| Sort fields are whitelisted | Unit test: invalid sortBy returns 400 | vitest |

### 9.2 Acceptance Criteria

- [ ] All 10+ list endpoints return `{ success, data, meta, requestId }` envelope
- [ ] No endpoint returns top-level `pagination` field (after compat period)
- [ ] `pageSize` is the canonical parameter; `limit` is accepted as deprecated alias
- [ ] Cursor-based pagination implemented on audit logs and notifications
- [ ] `search` is the unified search parameter across all endpoints
- [ ] `sortBy` values are whitelisted per domain (no SQL injection)
- [ ] `docs/api/openapi.yaml` and `docs/api/swagger.json` are generated and committed
- [ ] CI fails if generated OpenAPI spec differs from committed version
- [ ] Swagger UI served at `/api-docs` in development mode
- [ ] `npm run typecheck && npm run lint && npm run build` pass
- [ ] Unit test coverage >= 90% for new files
- [ ] Integration tests pass for all migrated endpoints

---

## 10. Risk Register

| Risk | Likelihood | Impact | Mitigation |
|------|-----------|--------|------------|
| Breaking existing API consumers with new envelope | Medium | High | Backward compat layer: both pagination and meta fields for 1 release cycle |
| Cursor encoding breaks with schema changes | Low | Medium | Cursor payload includes version field; decode validates version |
| OpenAPI generator produces incorrect types | Low | Medium | validate-openapi.ts script cross-checks spec against route metadata |
| Performance regression from filter parsing | Low | Low | Filter parsing is O(n) where n = query params; benchmark in CI |
| Drizzle sql.identifier injection via sortBy | Low | High | sortBy is whitelisted via z.enum per domain; no raw column names |
| Large dataset count queries are slow | Medium | Medium | Cursor mode skips COUNT(*) for audit logs; offset mode caches count |

---

## 11. Estimated Timeline

| Week | Tasks |
|------|-------|
| Week 1, Days 1-2 | Foundation: pagination.ts, filter.ts, search.ts, queryBuilder.ts |
| Week 1, Day 3 | API Response: extend ApiResponseBuilder, add CursorMeta |
| Week 1, Days 4-5 | Pilot Migration: procedures + price-management endpoints |
| Week 2, Days 1-3 | Full Migration: remaining 8 endpoints |
| Week 2, Days 4-5 | OpenAPI: route metadata, generator script, CI integration, examples |
| Week 2, Day 5 | QA: run full test suite, typecheck, lint, build |

**Total estimated effort:** 10 working days (2 weeks)

---

## 12. 21-Mesh Task Summary

**Phase Status:** Analyze (planning document — no code changes yet)
**Systems Engaged:** 2, 3, 5, 6, 8
**Optimizations Made:** N/A (planning phase)
**Compliance Check:** System 8 (PII) — patient list endpoints maintain PII-safe response DTOs from Phase 9B; System 17 (Accessibility) — N/A for backend API changes

**Skills Selected (Subsystem 2):**
- documentation-generation (confidence: 0.5526)
- comment-quality-analysis (confidence: 0.4173)
- documentation-lookup (confidence: 0.4088)
- docs-lookup (confidence: 0.3274)
- springboot-patterns (confidence: 0.3093)
- backend-patterns (confidence: 0.3086)
- redis-patterns (confidence: 0.2923)
- nestjs-patterns (confidence: 0.2913)

**Agents Assigned (Subsystem 3):**
- DocumentationAgent -> documentation-generation_92e65f70
- CodeQualityReviewer -> comment-quality-analysis_89faa8c5
- ALIEN -> documentation-lookup_c1ba37bf
- DocumentationAgent -> docs-lookup_062636d1
- ALIEN -> springboot-patterns_75ad5263
- ALIEN -> backend-patterns_b410456f
- ALIEN -> redis-patterns_ac9ed835
- ALIEN -> nestjs-patterns_92a2fbf3

**Validation:** Not required — this is a planning document with no code changes
**Delegation:** Inline — no Task delegation required for document creation
