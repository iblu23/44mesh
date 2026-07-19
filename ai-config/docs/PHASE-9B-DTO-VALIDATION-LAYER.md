# Phase 9B — DTOs & Validation Layer: Technical Implementation Plan

**Created:** 2026-06-27 | **Status:** Planning | **Author:** 31-System Mesh (Senior Architect mode)

---

## Objective

Establish a strongly typed API contract using Data Transfer Objects (DTOs) and a centralized validation layer that guarantees consistency, security, and maintainability across every ALIEN Platform endpoint. This plan builds on the Phase 9A API Architecture (CSR pattern, `withApiHandler`, `ApiResponseBuilder`) and closes the gap between ad-hoc inline Zod schemas and a unified, non-bypassable validation contract.

**Existing foundation (already in production):**
- `src/server/dto/common.ts` — pagination, id, slug, locale base schemas (from Phase 9A)
- `src/server/validators/` — 10 domain validator files with Zod schemas (booking, auth, procedures, news, staff, patient, contactMessages, services, exchangeRates, currencyPreference)
- `src/server/controllers/baseController.ts` — `parseQuery<T>()` and `parseBody<T>()` helpers
- `src/server/utils/validationResponses.ts` — `validationErrorResponse()` and `zodIssues()` utilities
- `src/server/validators/security.ts` — `sanitizePlainText`, `sanitizeMultilineText`, `isoDateSchema`, `time24HourSchema`, `assertNoPromptInjection`
- `withApiHandler` auto-maps `ZodError` → 400 `VALIDATION_ERROR` (Phase 9A)

**Gaps this plan closes:**
- No Response DTOs — services return raw DB rows, leaking internal fields (timestamps, tenant IDs, soft-delete flags)
- No transformation layer — domain entities returned directly without serialization or field whitelisting
- Validation is decentralized — each controller calls `.parse()` inline, no enforced middleware
- No shared validation primitives for cross-domain concerns (PII fields, medical content, localized strings)
- Existing validators use snake_case (`service_id`, `customer_name`) — DTOs must normalize to camelCase API contracts
- No ESLint enforcement preventing raw `request.json()` without DTO validation

---

## Table of Contents

1. [Architectural Design](#1-architectural-design)
2. [Scope of DTO Creation](#2-scope-of-dto-creation)
3. [Implementation Requirements](#3-implementation-requirements)
4. [Directory Structure](#4-directory-structure)
5. [Validation Middleware](#5-validation-middleware)
6. [Shared Utilities & Decorators](#6-shared-utilities--decorators)
7. [Migration Strategy](#7-migration-strategy)
8. [Acceptance Criteria Compliance](#8-acceptance-criteria-compliance)
9. [Risk Register](#9-risk-register)
10. [Estimated Timeline](#10-estimated-timeline)
11. [21-Mesh Task Summary](#11-21-mesh-task-summary)

---

## 1. Architectural Design

### 1.1 Design Principles

| Principle | Enforcement |
|-----------|-------------|
| **DTO-only I/O** | Controllers accept and return DTO types only — never raw DB rows or untyped objects |
| **Validation is non-bypassable** | `withValidation` middleware wraps every handler; no path to service layer without Zod parse |
| **Request/Response separation** | Each domain has distinct `*RequestDto` and `*ResponseDto` types |
| **Snake_case → camelCase normalization** | Legacy validators use snake_case; DTOs normalize via Zod `.transform()` |
| **PII never leaks in responses** | Response DTOs explicitly whitelist fields; internal fields (tenantId, deletedAt) are excluded |
| **End-to-end type safety** | `z.infer<>` produces TS types from schemas — no manual interface declarations |
| **Composable schemas** | Shared primitives (`emailSchema`, `phoneSchema`, `urlSchema`, `localizedStringSchema`) are reused across domains |

### 1.2 Data Flow

```
HTTP Request
    │
    ▼
┌──────────────────────────────────────────────────┐
│  withApiHandler (Phase 9A — error, tenant, log)  │
└──────────────────────┬───────────────────────────┘
                       │
                       ▼
┌──────────────────────────────────────────────────┐
│  withValidation (Phase 9B — DTO enforcement)     │
│  • Parse body → RequestDto                       │
│  • Parse query → QueryDto                        │
│  • Parse params → PathDto                        │
│  • Throws ZodError on failure (→ 400)            │
└──────────────────────┬───────────────────────────┘
                       │ typed RequestDto
                       ▼
┌──────────────────────────────────────────────────┐
│  Controller                                      │
│  • Receives typed DTOs                            │
│  • Calls service with DTO                        │
│  • Receives domain entity from service            │
│  • Maps entity → ResponseDto via mapper           │
│  • Returns via ApiResponseBuilder                │
└──────────────────────┬───────────────────────────┘
                       │ typed ResponseDto
                       ▼
┌──────────────────────────────────────────────────┐
│  ApiResponseBuilder.success(responseDto)         │
│  • Serializes to JSON (Zod .strip() removes      │
│    internal fields)                              │
└──────────────────────────────────────────────────┘
```

### 1.3 DTO Taxonomy

| DTO Type | Purpose | Direction | Contains |
|----------|---------|-----------|----------|
| `*RequestDto` | Input body for POST/PUT/PATCH | Client → Server | Validated, sanitized, camelCase |
| `*QueryDto` | Input query params for GET | Client → Server | Pagination, filters, locale |
| `*PathDto` | URL path parameters | Client → Server | id, slug, identifiers |
| `*ResponseDto` | Output for any method | Server → Client | Whitelisted fields, no internal data |
| `*ListResponseDto` | Paginated list output | Server → Client | Array of `*ResponseDto` + pagination |
| `*CreateResponseDto` | POST success output | Server → Client | Created entity + 201 status |

---

## 2. Scope of DTO Creation

### 2.1 Domain Coverage Matrix

| Domain | Request DTOs | Response DTOs | Query DTOs | Path DTOs | Priority |
|--------|-------------|---------------|------------|-----------|----------|
| **Booking** | `CreateBookingRequestDto`, `UpdateBookingStatusRequestDto`, `ConsultationBookingRequestDto`, `BookingBulkDeleteRequestDto` | `BookingResponseDto`, `BookingListItemDto`, `AvailableSlotsDto` | `BookingListQueryDto`, `AvailableSlotsQueryDto` | `BookingIdPathDto` | P0 — Critical path |
| **Patient** | `CreatePatientRequestDto`, `UpdatePatientRequestDto` | `PatientResponseDto`, `PatientListItemDto` | `PatientListQueryDto` | `PatientIdPathDto` | P0 — PII-sensitive |
| **Staff** | `CreateStaffRequestDto`, `UpdateStaffRequestDto` | `StaffResponseDto`, `StaffListItemDto` | `StaffListQueryDto` | `StaffSlugPathDto` | P1 |
| **Procedure** | `CreateProcedureRequestDto`, `UpdateProcedureRequestDto`, `BulkPriceUpdateRequestDto`, `BulkDeleteRequestDto`, `ReorderProceduresRequestDto` | `ProcedureResponseDto`, `ProcedureListItemDto`, `ProcedureCategoryDto` | `ProcedureListQueryDto`, `ProcedureLangQueryDto` | `ProcedureSlugPathDto` | P0 — High traffic |
| **Auth** | `LoginRequestDto`, `RegisterRequestDto`, `VerifyEmailRequestDto`, `ChangePasswordRequestDto`, `Verify2FARequestDto`, `WebauthnRegistrationRequestDto`, `WebauthnAuthRequestDto`, `RevokeWebauthnRequestDto`, `UpdateAdminEmailRequestDto`, `ResetAdminPasswordRequestDto`, `UpdateAdminRoleRequestDto` | `AuthResponseDto`, `TokenResponseDto`, `AuditLogResponseDto` | `AuditLogQueryDto` | — | P0 — Security-critical |
| **SEO** | `GenerateFaqRequestDto`, `UpdateSeoConfigRequestDto`, `UpdateGlobalSeoRequestDto` | `SeoConfigResponseDto`, `FaqResponseDto`, `SitemapEntryDto` | `SeoQueryDto` | — | P2 |
| **Notifications** | `SendNotificationRequestDto`, `UpdateNotificationSettingsRequestDto` | `NotificationResponseDto`, `NotificationSettingsDto` | `NotificationIdPathDto` | — | P2 |
| **Pricing** | `CreatePriceCatalogRequestDto`, `UpdatePriceCatalogRequestDto`, `BulkPriceUpdateRequestDto`, `ExchangeRateSettingsRequestDto`, `CurrencyPreferenceRequestDto` | `PriceCatalogResponseDto`, `PriceCatalogListItemDto`, `ExchangeRateResponseDto` | `PriceListQueryDto` | `PriceCatalogIdPathDto` | — | P1 |
| **Admin** | `CreateAdminRequestDto`, `UpdateAdminRequestDto`, `AdminFeatureFlagRequestDto` | `AdminResponseDto`, `AdminListItemDto`, `FeatureFlagResponseDto` | `AdminListQueryDto` | `AdminIdPathDto` | — | P1 |
| **Settings** | `UpdateSettingsRequestDto`, `UpdateTenantConfigRequestDto`, `UpdateBrandingRequestDto` | `SettingsResponseDto`, `TenantConfigResponseDto`, `BrandingResponseDto` | — | — | P2 |

### 2.2 DTO Specification — Detailed

#### 2.2.1 Booking Domain

```typescript
// src/dto/booking/booking.dto.ts

import { z } from 'zod';
import {
  paginationQuerySchema,
  localeQuerySchema,
} from '@/dto/shared/common';
import {
  emailSchema,
  phoneSchema,
  isoDateSchema,
  time24HourSchema,
  sanitizedTextSchema,
  sanitizedMultilineSchema,
} from '@/dto/shared/primitives';

const BOOKING_STATUSES = ['pending', 'confirmed', 'completed', 'cancelled', 'no-show'] as const;
const BOOKING_REFERENCE_REGEX = /^ALIEN-[A-Z0-9]+-[A-Z0-9]+$/;

function bookingDateRangeCheck(dateValue: string): boolean {
  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const date = new Date(`${dateValue}T00:00:00`);
  if (Number.isNaN(date.getTime())) return false;
  if (date < today) return false;
  const maxDate = new Date(today);
  maxDate.setFullYear(maxDate.getFullYear() + 2);
  return date <= maxDate;
}

// ── Request DTOs ──────────────────────────────────────────────

export const createBookingRequestSchema = z.object({
  serviceId: z.coerce.number().int().positive(),
  staffId: z.coerce.number().int().positive().optional().nullable(),
  customerName: sanitizedTextSchema(2, 120),
  customerEmail: emailSchema,
  customerPhone: phoneSchema,
  bookingDate: isoDateSchema.refine(
    bookingDateRangeCheck,
    'Booking date must be today or later and within 2 years'
  ),
  bookingTime: time24HourSchema,
  notes: sanitizedMultilineSchema(2000).optional(),
});

export const consultationBookingRequestSchema = z.object({
  customerName: sanitizedTextSchema(2, 120),
  customerEmail: emailSchema,
  customerPhone: phoneSchema,
  bookingDate: isoDateSchema.refine(
    bookingDateRangeCheck,
    'Booking date must be today or later and within 2 years'
  ),
  bookingTime: time24HourSchema,
  notes: sanitizedMultilineSchema(2000).optional(),
  staffId: z.coerce.number().int().positive().optional().nullable(),
});

export const updateBookingStatusRequestSchema = z.object({
  status: z.enum(BOOKING_STATUSES, { message: 'Invalid booking status' }),
});

export const bookingBulkDeleteRequestSchema = z.object({
  ids: z
    .array(z.coerce.number().int().positive())
    .min(1, 'At least one booking id is required')
    .max(200, 'Too many booking ids in one request'),
  password: z.string().min(8, 'Admin password is required').max(128),
});

// ── Query DTOs ────────────────────────────────────────────────

export const bookingListQuerySchema = paginationQuerySchema.extend({
  ...localeQuerySchema.shape,
  status: z.enum(BOOKING_STATUSES).optional(),
  dateFrom: isoDateSchema.optional(),
  dateTo: isoDateSchema.optional(),
  staffId: z.coerce.number().int().positive().optional(),
});

export const availableSlotsQuerySchema = z.object({
  date: isoDateSchema,
  serviceId: z.coerce.number().int().positive().optional(),
  staffId: z.coerce.number().int().positive().optional(),
});

// ── Path DTOs ─────────────────────────────────────────────────

export const bookingIdPathSchema = z.object({
  id: z
    .string()
    .trim()
    .min(1)
    .max(64)
    .refine(
      (value) => /^\d+$/.test(value) || BOOKING_REFERENCE_REGEX.test(value),
      'Booking identifier is invalid'
    ),
});

// ── Response DTOs ─────────────────────────────────────────────

export const bookingResponseSchema = z.object({
  id: z.number().int(),
  reference: z.string(),
  serviceId: z.number().int(),
  staffId: z.number().int().nullable(),
  customerName: z.string(),
  customerEmail: z.string(),
  customerPhone: z.string(),
  bookingDate: z.string(),
  bookingTime: z.string(),
  status: z.enum(BOOKING_STATUSES),
  notes: z.string().nullable(),
  createdAt: z.string(),
  updatedAt: z.string(),
});

export const availableSlotsResponseSchema = z.object({
  date: z.string(),
  slots: z.array(
    z.object({
      time: z.string(),
      available: z.boolean(),
      staffId: z.number().int().nullable(),
    })
  ),
});

// ── Inferred Types ────────────────────────────────────────────

export type CreateBookingRequestDto = z.infer<typeof createBookingRequestSchema>;
export type ConsultationBookingRequestDto = z.infer<typeof consultationBookingRequestSchema>;
export type UpdateBookingStatusRequestDto = z.infer<typeof updateBookingStatusRequestSchema>;
export type BookingBulkDeleteRequestDto = z.infer<typeof bookingBulkDeleteRequestSchema>;
export type BookingListQueryDto = z.infer<typeof bookingListQuerySchema>;
export type AvailableSlotsQueryDto = z.infer<typeof availableSlotsQuerySchema>;
export type BookingIdPathDto = z.infer<typeof bookingIdPathSchema>;
export type BookingResponseDto = z.infer<typeof bookingResponseSchema>;
export type AvailableSlotsResponseDto = z.infer<typeof availableSlotsResponseSchema>;
```

#### 2.2.2 Patient Domain (PII-Sensitive)

```typescript
// src/dto/patient/patient.dto.ts

import { z } from 'zod';
import { paginationQuerySchema } from '@/dto/shared/common';
import { emailSchema, phoneSchema, sanitizedTextSchema, sanitizedMultilineSchema } from '@/dto/shared/primitives';

// ── Request DTOs ──────────────────────────────────────────────

export const createPatientRequestSchema = z.object({
  firstName: sanitizedTextSchema(1, 100),
  lastName: sanitizedTextSchema(1, 100),
  email: emailSchema,
  phone: phoneSchema,
  dateOfBirth: z.string().regex(/^\d{4}-\d{2}-\d{2}$/).optional(),
  address: sanitizedTextSchema(1, 300).optional(),
  city: sanitizedTextSchema(1, 100).optional(),
  postalCode: sanitizedTextSchema(1, 20).optional(),
  country: z.string().length(2).optional(),
  notes: sanitizedMultilineSchema(2000).optional(),
  gdprConsent: z.boolean().refine(v => v === true, 'GDPR consent is required'),
  marketingConsent: z.boolean().default(false),
});

export const updatePatientRequestSchema = createPatientRequestSchema.partial().omit({ gdprConsent: true });

// ── Response DTOs (PII-safe — no internal IDs, no tenant data) ──

export const patientResponseSchema = z.object({
  id: z.number().int(),
  firstName: z.string(),
  lastName: z.string(),
  email: z.string(),
  phone: z.string(),
  dateOfBirth: z.string().nullable(),
  address: z.string().nullable(),
  city: z.string().nullable(),
  postalCode: z.string().nullable(),
  country: z.string().nullable(),
  notes: z.string().nullable(),
  marketingConsent: z.boolean(),
  createdAt: z.string(),
  updatedAt: z.string(),
});

export const patientListItemSchema = z.object({
  id: z.number().int(),
  firstName: z.string(),
  lastName: z.string(),
  email: z.string(),
  phone: z.string(),
  lastVisit: z.string().nullable(),
});

// ── Query DTOs ────────────────────────────────────────────────

export const patientListQuerySchema = paginationQuerySchema.extend({
  search: z.string().trim().min(1).max(200).optional(),
  hasConsent: z.boolean().optional(),
});

// ── Path DTOs ─────────────────────────────────────────────────

export const patientIdPathSchema = z.object({
  id: z.coerce.number().int().positive(),
});

// ── Inferred Types ────────────────────────────────────────────

export type CreatePatientRequestDto = z.infer<typeof createPatientRequestSchema>;
export type UpdatePatientRequestDto = z.infer<typeof updatePatientRequestSchema>;
export type PatientResponseDto = z.infer<typeof patientResponseSchema>;
export type PatientListItemDto = z.infer<typeof patientListItemSchema>;
export type PatientListQueryDto = z.infer<typeof patientListQuerySchema>;
export type PatientIdPathDto = z.infer<typeof patientIdPathSchema>;
```

#### 2.2.3 Auth Domain (Security-Critical)

```typescript
// src/dto/auth/auth.dto.ts

import { z } from 'zod';
import { emailSchema, sanitizedTextSchema } from '@/dto/shared/primitives';
import { paginationQuerySchema } from '@/dto/shared/common';

const ADMIN_ROLES = ['superadmin', 'admin', 'staff'] as const;

// ── Request DTOs ──────────────────────────────────────────────

export const loginRequestSchema = z.object({
  email: emailSchema,
  password: z.string().min(1),
  totpCode: z.string().trim().optional(),
  backupCode: z.string().trim().optional(),
  deviceFingerprint: z.string().trim().optional(),
});

export const registerRequestSchema = z.object({
  email: emailSchema,
  password: z.string().min(1),
  name: sanitizedTextSchema(1, 200),
  role: z.enum(ADMIN_ROLES).optional(),
});

export const verifyEmailRequestSchema = z.object({
  token: z.string().trim().min(20).max(512),
});

export const changePasswordRequestSchema = z
  .object({
    currentPassword: z.string().min(1),
    newPassword: z.string().min(1),
  });

export const verify2FARequestSchema = z.object({
  code: z.string().trim().min(6).max(12),
});

export const twoFactorActionRequestSchema = z.object({
  code: z.string().trim().min(6).max(12).optional(),
  backupCode: z.string().trim().min(5).max(32).optional(),
  privilegedMfaToken: z.string().trim().min(16).optional(),
});

export const webauthnRegistrationRequestSchema = z.object({
  nickname: z.string().trim().min(1).max(64).optional(),
});

export const webauthnAuthRequestSchema = z.object({
  operation: z.string().trim().min(3).max(64),
});

export const revokeWebauthnRequestSchema = z.object({
  credentialId: z.number().int().positive(),
  replacementCode: z.string().trim().min(6).max(12).optional(),
  replacementBackupCode: z.string().trim().min(5).max(32).optional(),
  privilegedMfaToken: z.string().trim().min(16),
});

export const updateAdminEmailRequestSchema = z.object({
  email: emailSchema,
});

export const resetAdminPasswordRequestSchema = z.object({
  newPassword: z.string().min(1),
});

export const updateAdminRoleRequestSchema = z.object({
  role: z.enum(ADMIN_ROLES),
});

// ── Response DTOs ─────────────────────────────────────────────

export const authResponseSchema = z.object({
  userId: z.number().int(),
  email: z.string(),
  role: z.enum(ADMIN_ROLES),
  token: z.string(),
  expiresAt: z.string(),
  requiresTwoFactor: z.boolean().optional(),
});

export const auditLogResponseSchema = z.object({
  id: z.number().int(),
  eventType: z.string(),
  userId: z.number().int().nullable(),
  status: z.enum(['success', 'failure', 'warning']),
  ipAddress: z.string().nullable(),
  createdAt: z.string(),
});

// ── Query DTOs ────────────────────────────────────────────────

export const auditLogQuerySchema = paginationQuerySchema.extend({
  eventType: z.string().trim().optional(),
  userId: z.coerce.number().int().positive().optional(),
  status: z.enum(['success', 'failure', 'warning']).optional(),
});

// ── Inferred Types ────────────────────────────────────────────

export type LoginRequestDto = z.infer<typeof loginRequestSchema>;
export type RegisterRequestDto = z.infer<typeof registerRequestSchema>;
export type VerifyEmailRequestDto = z.infer<typeof verifyEmailRequestSchema>;
export type ChangePasswordRequestDto = z.infer<typeof changePasswordRequestSchema>;
export type Verify2FARequestDto = z.infer<typeof verify2FARequestSchema>;
export type TwoFactorActionRequestDto = z.infer<typeof twoFactorActionRequestSchema>;
export type WebauthnRegistrationRequestDto = z.infer<typeof webauthnRegistrationRequestSchema>;
export type WebauthnAuthRequestDto = z.infer<typeof webauthnAuthRequestSchema>;
export type RevokeWebauthnRequestDto = z.infer<typeof revokeWebauthnRequestSchema>;
export type UpdateAdminEmailRequestDto = z.infer<typeof updateAdminEmailRequestSchema>;
export type ResetAdminPasswordRequestDto = z.infer<typeof resetAdminPasswordRequestSchema>;
export type UpdateAdminRoleRequestDto = z.infer<typeof updateAdminRoleRequestSchema>;
export type AuthResponseDto = z.infer<typeof authResponseSchema>;
export type AuditLogResponseDto = z.infer<typeof auditLogResponseSchema>;
export type AuditLogQueryDto = z.infer<typeof auditLogQuerySchema>;
```

#### 2.2.4 Procedure Domain

```typescript
// src/dto/procedure/procedure.dto.ts

import { z } from 'zod';
import { paginationQuerySchema, slugParamSchema, localeQuerySchema } from '@/dto/shared/common';
import { sanitizedTextSchema, sanitizedMultilineSchema, optionalUrlSchema } from '@/dto/shared/primitives';

const TREATMENT_STATUSES = ['draft', 'in_review', 'approved', 'scheduled', 'published', 'archived'] as const;

// ── Request DTOs ──────────────────────────────────────────────

export const createProcedureRequestSchema = z.object({
  name: sanitizedTextSchema(1, 300),
  slug: sanitizedTextSchema(1, 200).optional(),
  category: sanitizedTextSchema(1, 200),
  subcategory: sanitizedTextSchema(1, 200).optional(),
  description: sanitizedMultilineSchema(10000).optional(),
  requirements: sanitizedMultilineSchema(5000).optional(),
  preparations: sanitizedMultilineSchema(5000).optional(),
  contraindications: sanitizedMultilineSchema(5000).optional(),
  adverseEvents: sanitizedMultilineSchema(5000).optional(),
  price: z.number().min(0).optional(),
  currency: z.string().length(3).default('PLN'),
  durationMinutes: z.number().int().min(1).max(600).optional(),
  imageUrl: optionalUrlSchema,
  isActive: z.boolean().default(true),
  isFeatured: z.boolean().default(false),
  orderIndex: z.number().int().min(0).default(0),
  seoTitle: sanitizedTextSchema(1, 200).optional(),
  seoDescription: sanitizedTextSchema(1, 300).optional(),
});

export const updateProcedureRequestSchema = createProcedureRequestSchema.partial();

export const bulkPriceUpdateRequestSchema = z.object({
  updates: z.array(
    z.object({
      id: z.coerce.number().int().positive(),
      price: z.number().min(0),
    })
  ).min(1).max(500),
});

export const bulkDeleteRequestSchema = z.object({
  ids: z
    .array(z.coerce.number().int().positive())
    .min(1, 'At least one id is required')
    .max(200, 'Too many ids in one request'),
});

export const reorderProceduresRequestSchema = z.object({
  items: z.array(
    z.object({
      id: z.coerce.number().int().positive(),
      orderIndex: z.number().int().min(0),
    })
  ).min(1).max(500),
});

// ── Query DTOs ────────────────────────────────────────────────

export const procedureListQuerySchema = paginationQuerySchema.extend({
  ...localeQuerySchema.shape,
  category: z.string().optional(),
  subcategory: z.string().optional(),
  activeOnly: z.enum(['true', 'false']).optional(),
  featured: z.enum(['true', 'false']).optional(),
  search: z.string().trim().min(1).max(200).optional(),
});

// ── Path DTOs ─────────────────────────────────────────────────

export const procedureSlugPathSchema = slugParamSchema;

// ── Response DTOs ─────────────────────────────────────────────

export const procedureResponseSchema = z.object({
  id: z.number().int(),
  name: z.string(),
  slug: z.string(),
  category: z.string(),
  subcategory: z.string().nullable(),
  description: z.string().nullable(),
  price: z.number().nullable(),
  currency: z.string(),
  durationMinutes: z.number().nullable(),
  imageUrl: z.string().nullable(),
  isActive: z.boolean(),
  isFeatured: z.boolean(),
  orderIndex: z.number(),
  seoTitle: z.string().nullable(),
  seoDescription: z.string().nullable(),
  createdAt: z.string(),
  updatedAt: z.string(),
});

export const procedureListItemSchema = z.object({
  id: z.number().int(),
  name: z.string(),
  slug: z.string(),
  category: z.string(),
  price: z.number().nullable(),
  currency: z.string(),
  isActive: z.boolean(),
  isFeatured: z.boolean(),
  orderIndex: z.number(),
});

export const procedureCategorySchema = z.object({
  name: z.string(),
  subcategories: z.array(z.string()),
  procedureCount: z.number().int(),
});

// ── Inferred Types ────────────────────────────────────────────

export type CreateProcedureRequestDto = z.infer<typeof createProcedureRequestSchema>;
export type UpdateProcedureRequestDto = z.infer<typeof updateProcedureRequestSchema>;
export type BulkPriceUpdateRequestDto = z.infer<typeof bulkPriceUpdateRequestSchema>;
export type BulkDeleteRequestDto = z.infer<typeof bulkDeleteRequestSchema>;
export type ReorderProceduresRequestDto = z.infer<typeof reorderProceduresRequestSchema>;
export type ProcedureListQueryDto = z.infer<typeof procedureListQuerySchema>;
export type ProcedureSlugPathDto = z.infer<typeof procedureSlugPathSchema>;
export type ProcedureResponseDto = z.infer<typeof procedureResponseSchema>;
export type ProcedureListItemDto = z.infer<typeof procedureListItemSchema>;
export type ProcedureCategoryDto = z.infer<typeof procedureCategorySchema>;
```

#### 2.2.5 Staff Domain

```typescript
// src/dto/staff/staff.dto.ts

import { z } from 'zod';
import { paginationQuerySchema, slugParamSchema, localeQuerySchema } from '@/dto/shared/common';
import { sanitizedTextSchema, sanitizedMultilineSchema, optionalUrlSchema } from '@/dto/shared/primitives';

// ── Request DTOs ──────────────────────────────────────────────

export const createStaffRequestSchema = z.object({
  name: sanitizedTextSchema(1, 200),
  title: sanitizedTextSchema(1, 200),
  specialization: sanitizedTextSchema(1, 200).optional(),
  bio: sanitizedMultilineSchema(5000).optional(),
  imageUrl: optionalUrlSchema,
  orderIndex: z.number().int().optional(),
  isActive: z.boolean().default(true),
  slug: sanitizedTextSchema(1, 200).optional(),
});

export const updateStaffRequestSchema = createStaffRequestSchema.partial();

// ── Query DTOs ────────────────────────────────────────────────

export const staffListQuerySchema = paginationQuerySchema.extend({
  ...localeQuerySchema.shape,
  activeOnly: z.enum(['true', 'false']).optional(),
  specialty: z.string().optional(),
});

// ── Path DTOs ─────────────────────────────────────────────────

export const staffSlugPathSchema = slugParamSchema;

// ── Response DTOs ─────────────────────────────────────────────

export const staffResponseSchema = z.object({
  id: z.number().int(),
  name: z.string(),
  title: z.string(),
  specialization: z.string().nullable(),
  bio: z.string().nullable(),
  imageUrl: z.string().nullable(),
  orderIndex: z.number(),
  isActive: z.boolean(),
  slug: z.string(),
  createdAt: z.string(),
  updatedAt: z.string(),
});

export const staffListItemSchema = z.object({
  id: z.number().int(),
  name: z.string(),
  title: z.string(),
  specialization: z.string().nullable(),
  imageUrl: z.string().nullable(),
  orderIndex: z.number(),
  isActive: z.boolean(),
  slug: z.string(),
});

// ── Inferred Types ────────────────────────────────────────────

export type CreateStaffRequestDto = z.infer<typeof createStaffRequestSchema>;
export type UpdateStaffRequestDto = z.infer<typeof updateStaffRequestSchema>;
export type StaffListQueryDto = z.infer<typeof staffListQuerySchema>;
export type StaffSlugPathDto = z.infer<typeof staffSlugPathSchema>;
export type StaffResponseDto = z.infer<typeof staffResponseSchema>;
export type StaffListItemDto = z.infer<typeof staffListItemSchema>;
```

#### 2.2.6 SEO Domain

```typescript
// src/dto/seo/seo.dto.ts

import { z } from 'zod';
import { localeQuerySchema } from '@/dto/shared/common';
import { sanitizedTextSchema, sanitizedMultilineSchema } from '@/dto/shared/primitives';

// ── Request DTOs ──────────────────────────────────────────────

export const generateFaqRequestSchema = z.object({
  topic: sanitizedTextSchema(1, 300),
  locale: z.enum(['pl', 'en', 'de']).optional().nullable(),
  tone: sanitizedTextSchema(1, 160),
  seedKeywords: z.array(sanitizedTextSchema(1, 120)).max(20).optional().default([]),
  existingQuestions: z.array(sanitizedTextSchema(1, 260)).max(20).optional().default([]),
  targetPagePath: sanitizedTextSchema(1, 260),
  constraints: sanitizedMultilineSchema(2000).optional().nullable(),
});

export const updateGlobalSeoRequestSchema = z.object({
  defaultTitle: sanitizedTextSchema(1, 200).optional(),
  defaultDescription: sanitizedTextSchema(1, 300).optional(),
  ogImage: z.string().url().optional(),
  twitterCard: z.enum(['summary', 'summary_large_image', 'player', 'app']).optional(),
  robotsAllow: z.boolean().optional(),
  sitemapEnabled: z.boolean().optional(),
});

// ── Response DTOs ─────────────────────────────────────────────

export const seoConfigResponseSchema = z.object({
  siteUrl: z.string(),
  siteName: z.string(),
  defaultTitle: z.string(),
  defaultDescription: z.string(),
  ogImage: z.string().nullable(),
  twitterCard: z.string(),
  locales: z.array(z.string()),
  robotsAllow: z.boolean(),
  sitemapEnabled: z.boolean(),
});

export const faqResponseSchema = z.object({
  question: z.string(),
  answer: z.string(),
  locale: z.string(),
});

export const sitemapEntrySchema = z.object({
  url: z.string(),
  lastModified: z.string(),
  changeFrequency: z.enum(['always', 'hourly', 'daily', 'weekly', 'monthly', 'yearly', 'never']),
  priority: z.number().min(0).max(1),
});

// ── Query DTOs ────────────────────────────────────────────────

export const seoQuerySchema = localeQuerySchema;

// ── Inferred Types ────────────────────────────────────────────

export type GenerateFaqRequestDto = z.infer<typeof generateFaqRequestSchema>;
export type UpdateGlobalSeoRequestDto = z.infer<typeof updateGlobalSeoRequestSchema>;
export type SeoConfigResponseDto = z.infer<typeof seoConfigResponseSchema>;
export type FaqResponseDto = z.infer<typeof faqResponseSchema>;
export type SitemapEntryDto = z.infer<typeof sitemapEntrySchema>;
export type SeoQueryDto = z.infer<typeof seoQuerySchema>;
```

#### 2.2.7 Notifications Domain

```typescript
// src/dto/seo/notifications.dto.ts

import { z } from 'zod';
import { paginationQuerySchema } from '@/dto/shared/common';
import { sanitizedTextSchema, sanitizedMultilineSchema, emailSchema } from '@/dto/shared/primitives';

const NOTIFICATION_CHANNELS = ['email', 'sms', 'push', 'in_app'] as const;
const NOTIFICATION_TYPES = ['booking_confirmation', 'booking_reminder', 'appointment_cancelled', 'system', 'marketing'] as const;

// ── Request DTOs ──────────────────────────────────────────────

export const sendNotificationRequestSchema = z.object({
  recipientEmail: emailSchema.optional(),
  recipientUserId: z.coerce.number().int().positive().optional(),
  channel: z.enum(NOTIFICATION_CHANNELS),
  type: z.enum(NOTIFICATION_TYPES),
  subject: sanitizedTextSchema(1, 200),
  body: sanitizedMultilineSchema(10000),
  metadata: z.record(z.string(), z.unknown()).optional(),
}).refine(
  (data) => data.recipientEmail !== undefined || data.recipientUserId !== undefined,
  'Either recipientEmail or recipientUserId is required'
);

export const updateNotificationSettingsRequestSchema = z.object({
  emailEnabled: z.boolean().optional(),
  smsEnabled: z.boolean().optional(),
  pushEnabled: z.boolean().optional(),
  inAppEnabled: z.boolean().optional(),
  bookingReminders: z.boolean().optional(),
  marketingEmails: z.boolean().optional(),
});

// ── Response DTOs ─────────────────────────────────────────────

export const notificationResponseSchema = z.object({
  id: z.number().int(),
  channel: z.enum(NOTIFICATION_CHANNELS),
  type: z.enum(NOTIFICATION_TYPES),
  subject: z.string(),
  status: z.enum(['pending', 'sent', 'delivered', 'failed']),
  sentAt: z.string().nullable(),
  createdAt: z.string(),
});

export const notificationSettingsSchema = z.object({
  emailEnabled: z.boolean(),
  smsEnabled: z.boolean(),
  pushEnabled: z.boolean(),
  inAppEnabled: z.boolean(),
  bookingReminders: z.boolean(),
  marketingEmails: z.boolean(),
});

// ── Query DTOs ────────────────────────────────────────────────

export const notificationListQuerySchema = paginationQuerySchema.extend({
  channel: z.enum(NOTIFICATION_CHANNELS).optional(),
  type: z.enum(NOTIFICATION_TYPES).optional(),
  status: z.enum(['pending', 'sent', 'delivered', 'failed']).optional(),
});

// ── Path DTOs ─────────────────────────────────────────────────

export const notificationIdPathSchema = z.object({
  id: z.coerce.number().int().positive(),
});

// ── Inferred Types ────────────────────────────────────────────

export type SendNotificationRequestDto = z.infer<typeof sendNotificationRequestSchema>;
export type UpdateNotificationSettingsRequestDto = z.infer<typeof updateNotificationSettingsRequestSchema>;
export type NotificationResponseDto = z.infer<typeof notificationResponseSchema>;
export type NotificationSettingsDto = z.infer<typeof notificationSettingsSchema>;
export type NotificationListQueryDto = z.infer<typeof notificationListQuerySchema>;
export type NotificationIdPathDto = z.infer<typeof notificationIdPathSchema>;
```

#### 2.2.8 Pricing Domain

```typescript
// src/dto/seo/pricing.dto.ts

import { z } from 'zod';
import { paginationQuerySchema } from '@/dto/shared/common';
import { sanitizedTextSchema, sanitizedMultilineSchema } from '@/dto/shared/primitives';

const CURRENCIES = ['PLN', 'EUR', 'USD', 'GBP', 'CHF'] as const;

// ── Request DTOs ──────────────────────────────────────────────

export const createPriceCatalogRequestSchema = z.object({
  procedureId: z.coerce.number().int().positive(),
  price: z.number().min(0),
  currency: z.enum(CURRENCIES).default('PLN'),
  additionalCostsLabel: sanitizedTextSchema(1, 200).optional(),
  additionalCostsAmount: z.number().min(0).optional(),
  additionalCostsRangeMin: z.number().min(0).optional(),
  additionalCostsRangeMax: z.number().min(0).optional(),
  notes: sanitizedMultilineSchema(1000).optional(),
});

export const updatePriceCatalogRequestSchema = createPriceCatalogRequestSchema.partial();

export const exchangeRateSettingsRequestSchema = z.object({
  baseCurrency: z.enum(CURRENCIES).default('PLN'),
  displayCurrency: z.enum(CURRENCIES).default('PLN'),
  autoUpdate: z.boolean().default(false),
  updateIntervalHours: z.number().int().min(1).max(168).default(24),
});

export const currencyPreferenceRequestSchema = z.object({
  preferredCurrency: z.enum(CURRENCIES),
  locale: z.enum(['pl', 'en', 'de']).optional(),
});

// ── Response DTOs ─────────────────────────────────────────────

export const priceCatalogResponseSchema = z.object({
  id: z.number().int(),
  procedureId: z.number().int(),
  procedureName: z.string(),
  price: z.number(),
  currency: z.string(),
  additionalCostsLabel: z.string().nullable(),
  additionalCostsAmount: z.number().nullable(),
  additionalCostsRangeMin: z.number().nullable(),
  additionalCostsRangeMax: z.number().nullable(),
  notes: z.string().nullable(),
  createdAt: z.string(),
  updatedAt: z.string(),
});

export const priceCatalogListItemSchema = z.object({
  id: z.number().int(),
  procedureName: z.string(),
  price: z.number(),
  currency: z.string(),
});

export const exchangeRateResponseSchema = z.object({
  baseCurrency: z.string(),
  targetCurrency: z.string(),
  rate: z.number(),
  fetchedAt: z.string(),
  source: z.string(),
});

// ── Query DTOs ────────────────────────────────────────────────

export const priceListQuerySchema = paginationQuerySchema.extend({
  currency: z.enum(CURRENCIES).optional(),
  category: z.string().optional(),
  minPrice: z.coerce.number().min(0).optional(),
  maxPrice: z.coerce.number().min(0).optional(),
});

// ── Path DTOs ─────────────────────────────────────────────────

export const priceCatalogIdPathSchema = z.object({
  id: z.coerce.number().int().positive(),
});

// ── Inferred Types ────────────────────────────────────────────

export type CreatePriceCatalogRequestDto = z.infer<typeof createPriceCatalogRequestSchema>;
export type UpdatePriceCatalogRequestDto = z.infer<typeof updatePriceCatalogRequestSchema>;
export type ExchangeRateSettingsRequestDto = z.infer<typeof exchangeRateSettingsRequestSchema>;
export type CurrencyPreferenceRequestDto = z.infer<typeof currencyPreferenceRequestSchema>;
export type PriceCatalogResponseDto = z.infer<typeof priceCatalogResponseSchema>;
export type PriceCatalogListItemDto = z.infer<typeof priceCatalogListItemSchema>;
export type ExchangeRateResponseDto = z.infer<typeof exchangeRateResponseSchema>;
export type PriceListQueryDto = z.infer<typeof priceListQuerySchema>;
export type PriceCatalogIdPathDto = z.infer<typeof priceCatalogIdPathSchema>;
```

#### 2.2.9 Admin Domain

```typescript
// src/dto/seo/admin.dto.ts

import { z } from 'zod';
import { paginationQuerySchema } from '@/dto/shared/common';
import { emailSchema, sanitizedTextSchema } from '@/dto/shared/primitives';

const ADMIN_ROLES = ['superadmin', 'admin', 'staff'] as const;

// ── Request DTOs ──────────────────────────────────────────────

export const createAdminRequestSchema = z.object({
  email: emailSchema,
  name: sanitizedTextSchema(1, 200),
  role: z.enum(ADMIN_ROLES).default('staff'),
  sendInvite: z.boolean().default(true),
});

export const updateAdminRequestSchema = z.object({
  name: sanitizedTextSchema(1, 200).optional(),
  role: z.enum(ADMIN_ROLES).optional(),
  isActive: z.boolean().optional(),
});

export const adminFeatureFlagRequestSchema = z.object({
  flag: sanitizedTextSchema(1, 100),
  enabled: z.boolean(),
  scope: z.enum(['global', 'tenant']).default('tenant'),
});

// ── Response DTOs ─────────────────────────────────────────────

export const adminResponseSchema = z.object({
  id: z.number().int(),
  email: z.string(),
  name: z.string(),
  role: z.enum(ADMIN_ROLES),
  isActive: z.boolean(),
  lastLoginAt: z.string().nullable(),
  createdAt: z.string(),
  updatedAt: z.string(),
});

export const adminListItemSchema = z.object({
  id: z.number().int(),
  email: z.string(),
  name: z.string(),
  role: z.enum(ADMIN_ROLES),
  isActive: z.boolean(),
  lastLoginAt: z.string().nullable(),
});

export const featureFlagResponseSchema = z.object({
  flag: z.string(),
  enabled: z.boolean(),
  scope: z.enum(['global', 'tenant']),
  updatedAt: z.string(),
});

// ── Query DTOs ────────────────────────────────────────────────

export const adminListQuerySchema = paginationQuerySchema.extend({
  role: z.enum(ADMIN_ROLES).optional(),
  isActive: z.boolean().optional(),
  search: z.string().trim().min(1).max(200).optional(),
});

// ── Path DTOs ─────────────────────────────────────────────────

export const adminIdPathSchema = z.object({
  id: z.coerce.number().int().positive(),
});

// ── Inferred Types ────────────────────────────────────────────

export type CreateAdminRequestDto = z.infer<typeof createAdminRequestSchema>;
export type UpdateAdminRequestDto = z.infer<typeof updateAdminRequestSchema>;
export type AdminFeatureFlagRequestDto = z.infer<typeof adminFeatureFlagRequestSchema>;
export type AdminResponseDto = z.infer<typeof adminResponseSchema>;
export type AdminListItemDto = z.infer<typeof adminListItemSchema>;
export type FeatureFlagResponseDto = z.infer<typeof featureFlagResponseSchema>;
export type AdminListQueryDto = z.infer<typeof adminListQuerySchema>;
export type AdminIdPathDto = z.infer<typeof adminIdPathSchema>;
```

#### 2.2.10 Settings Domain

```typescript
// src/dto/seo/settings.dto.ts

import { z } from 'zod';
import { sanitizedTextSchema, sanitizedMultilineSchema, optionalUrlSchema } from '@/dto/shared/primitives';

// ── Request DTOs ──────────────────────────────────────────────

export const updateSettingsRequestSchema = z.object({
  siteName: sanitizedTextSchema(1, 200).optional(),
  siteUrl: z.string().url().optional(),
  contactEmail: z.string().email().optional(),
  contactPhone: sanitizedTextSchema(1, 25).optional(),
  address: sanitizedMultilineSchema(500).optional(),
  defaultLocale: z.enum(['pl', 'en', 'de']).optional(),
  defaultCurrency: z.string().length(3).optional(),
  timezone: sanitizedTextSchema(1, 50).optional(),
});

export const updateBrandingRequestSchema = z.object({
  logoUrl: optionalUrlSchema,
  faviconUrl: optionalUrlSchema,
  primaryColor: z.string().regex(/^#[0-9a-fA-F]{6}$/).optional(),
  secondaryColor: z.string().regex(/^#[0-9a-fA-F]{6}$/).optional(),
  fontHeading: sanitizedTextSchema(1, 100).optional(),
  fontBody: sanitizedTextSchema(1, 100).optional(),
});

export const updateTenantConfigRequestSchema = z.object({
  branding: updateBrandingRequestSchema.optional(),
  seo: z.object({
    defaultTitle: sanitizedTextSchema(1, 200).optional(),
    defaultDescription: sanitizedTextSchema(1, 300).optional(),
  }).optional(),
  features: z.record(z.string(), z.boolean()).optional(),
  performance: z.object({
    lcpBudget: z.number().optional(),
    clsBudget: z.number().optional(),
    inpBudget: z.number().optional(),
  }).optional(),
});

// ── Response DTOs ─────────────────────────────────────────────

export const settingsResponseSchema = z.object({
  siteName: z.string(),
  siteUrl: z.string(),
  contactEmail: z.string(),
  contactPhone: z.string(),
  address: z.string(),
  defaultLocale: z.string(),
  defaultCurrency: z.string(),
  timezone: z.string(),
  updatedAt: z.string(),
});

export const brandingResponseSchema = z.object({
  logoUrl: z.string().nullable(),
  faviconUrl: z.string().nullable(),
  primaryColor: z.string(),
  secondaryColor: z.string(),
  fontHeading: z.string(),
  fontBody: z.string(),
});

export const tenantConfigResponseSchema = z.object({
  branding: brandingResponseSchema,
  seo: z.object({
    defaultTitle: z.string(),
    defaultDescription: z.string(),
  }),
  features: z.record(z.string(), z.boolean()),
  performance: z.object({
    lcpBudget: z.number(),
    clsBudget: z.number(),
    inpBudget: z.number(),
  }),
});

// ── Inferred Types ────────────────────────────────────────────

export type UpdateSettingsRequestDto = z.infer<typeof updateSettingsRequestSchema>;
export type UpdateBrandingRequestDto = z.infer<typeof updateBrandingRequestSchema>;
export type UpdateTenantConfigRequestDto = z.infer<typeof updateTenantConfigRequestSchema>;
export type SettingsResponseDto = z.infer<typeof settingsResponseSchema>;
export type BrandingResponseDto = z.infer<typeof brandingResponseSchema>;
export type TenantConfigResponseDto = z.infer<typeof tenantConfigResponseSchema>;
```

---

## 3. Implementation Requirements

### 3.1 Input Validation Strategy

**Principle:** Every byte of incoming data passes through a Zod schema before reaching the service layer. No exceptions.

| Input Source | Validation Mechanism | Enforcement |
|-------------|---------------------|-------------|
| Request body (JSON) | `withValidation` middleware + `*RequestSchema.parse()` | `withValidation` throws `ZodError` if body doesn't match schema |
| Query parameters | `*QuerySchema.parse()` in controller via `BaseController.parseQuery()` | Query schemas use `z.coerce` for type conversion |
| Path parameters | `*PathSchema.parse()` in controller via `BaseController.parseParams()` | Path schemas validate id/slug format |
| Multipart form data | `BaseController.parseBody()` handles `multipart/form-data` | Form fields parsed through same Zod schema |
| Headers (auth tokens) | Auth guard functions (existing pattern) | Separate from DTO validation — handled by `require*Manage()` |

**Sanitization pipeline (applied within Zod schemas):**

```
Raw input
  → z.string().trim()           (whitespace normalization)
  → sanitizePlainText()         (HTML entity encoding, null byte removal)
  → sanitizeMultilineText()     (line break preservation, HTML strip)
  → .max(N)                     (length enforcement)
  → .refine() / .regex()        (domain-specific constraints)
  → .transform()                (snake_case → camelCase if needed)
```

**Key rules:**
- All string inputs are trimmed and length-bounded
- PII fields (email, phone) use shared primitives with consistent validation
- Medical content fields use `sanitizedMultilineSchema` to preserve line breaks while stripping HTML
- No `z.any()` or `z.unknown()` in request DTOs — every field is explicitly typed
- `z.record(z.string(), z.unknown())` is allowed only for optional metadata fields, never for primary data

### 3.2 Output Serialization Strategy

**Principle:** Response DTOs whitelist exactly which fields are exposed. Internal fields (tenantId, deletedAt, internal notes, password hashes) are never included.

**Mechanism:**

1. **Response schemas** are Zod objects that define the exact output shape
2. **Mapper functions** transform domain entities → response DTOs
3. **`ApiResponseBuilder.success()`** wraps the DTO in the standard envelope
4. **Zod `.strip()` behavior** (default) removes any keys not in the schema

```typescript
// Example: domain entity → response DTO mapping

interface BookingEntity {
  id: number;
  reference: string;
  serviceId: number;
  staffId: number | null;
  customerName: string;
  customerEmail: string;
  customerPhone: string;
  bookingDate: Date;
  bookingTime: string;
  status: string;
  notes: string | null;
  tenantId: string;       // ← internal, stripped
  deletedAt: Date | null; // ← internal, stripped
  createdAt: Date;
  updatedAt: Date;
}

function toBookingResponseDto(entity: BookingEntity): BookingResponseDto {
  return bookingResponseSchema.parse({
    id: entity.id,
    reference: entity.reference,
    serviceId: entity.serviceId,
    staffId: entity.staffId,
    customerName: entity.customerName,
    customerEmail: entity.customerEmail,
    customerPhone: entity.customerPhone,
    bookingDate: entity.bookingDate.toISOString().split('T')[0],
    bookingTime: entity.bookingTime,
    status: entity.status,
    notes: entity.notes,
    createdAt: entity.createdAt.toISOString(),
    updatedAt: entity.updatedAt.toISOString(),
  });
}
```

**Date serialization rule:** All `Date` objects are serialized to ISO 8601 strings (`toISOString()`) in mappers. Response DTOs declare these as `z.string()`.

### 3.3 Transformation Layer (Entity ↔ DTO Mappers)

**Pattern:** Each domain has a `mapper.ts` file with pure functions for entity → DTO conversion. Mappers are:

- **Pure functions** — no side effects, no I/O
- **One-directional** — entity → response DTO only (request DTOs go directly to service)
- **Composable** — list mappers call single-item mappers
- **Testable** — unit tests verify field mapping and omission of internal fields

```typescript
// src/dto/booking/booking.mapper.ts

import type { BookingEntity } from '@/server/services/bookingService';
import type { BookingResponseDto, AvailableSlotsResponseDto } from './booking.dto';
import { bookingResponseSchema } from './booking.dto';

export function toBookingResponse(entity: BookingEntity): BookingResponseDto {
  return bookingResponseSchema.parse({
    id: entity.id,
    reference: entity.reference,
    serviceId: entity.serviceId,
    staffId: entity.staffId,
    customerName: entity.customerName,
    customerEmail: entity.customerEmail,
    customerPhone: entity.customerPhone,
    bookingDate: entity.bookingDate.toISOString().split('T')[0],
    bookingTime: entity.bookingTime,
    status: entity.status,
    notes: entity.notes,
    createdAt: entity.createdAt.toISOString(),
    updatedAt: entity.updatedAt.toISOString(),
  });
}

export function toBookingListResponse(entities: BookingEntity[]): BookingResponseDto[] {
  return entities.map(toBookingResponse);
}

export function toAvailableSlotsResponse(
  date: string,
  slots: Array<{ time: string; available: boolean; staffId: number | null }>
): AvailableSlotsResponseDto {
  return {
    date,
    slots,
  };
}
```

**Mapper file convention:**

| Domain | Mapper File | Exported Functions |
|--------|------------|-------------------|
| Booking | `src/dto/booking/booking.mapper.ts` | `toBookingResponse`, `toBookingListResponse`, `toAvailableSlotsResponse` |
| Patient | `src/dto/patient/patient.mapper.ts` | `toPatientResponse`, `toPatientListResponse` |
| Staff | `src/dto/staff/staff.mapper.ts` | `toStaffResponse`, `toStaffListResponse` |
| Procedure | `src/dto/procedure/procedure.mapper.ts` | `toProcedureResponse`, `toProcedureListResponse`, `toCategoryResponse` |
| Auth | `src/dto/auth/auth.mapper.ts` | `toAuthResponse`, `toAuditLogResponse`, `toAuditLogListResponse` |
| SEO | `src/dto/seo/seo.mapper.ts` | `toSeoConfigResponse`, `toFaqResponse`, `toSitemapResponse` |
| Notifications | `src/dto/seo/notifications.mapper.ts` | `toNotificationResponse`, `toNotificationListResponse` |
| Pricing | `src/dto/seo/pricing.mapper.ts` | `toPriceCatalogResponse`, `toPriceListResponse`, `toExchangeRateResponse` |
| Admin | `src/dto/seo/admin.mapper.ts` | `toAdminResponse`, `toAdminListResponse`, `toFeatureFlagResponse` |
| Settings | `src/dto/seo/settings.mapper.ts` | `toSettingsResponse`, `toBrandingResponse`, `toTenantConfigResponse` |

### 3.4 Request DTO → Service Input

Request DTOs are passed directly to service methods. The service receives the typed DTO and uses it to construct repository calls. No separate "service input type" is needed — the DTO IS the contract.

```typescript
// Controller receives typed DTO, passes to service
export async function createBooking(request: NextRequest) {
  const body = await BaseController.parseBody(request, createBookingRequestSchema);
  const entity = await bookingService.create(body);
  return ApiResponseBuilder.success(toBookingResponse(entity), { status: 201 });
}
```

**Snake_case → camelCase migration:** Legacy validators use snake_case (`service_id`, `customer_name`). New DTOs use camelCase. During migration, Zod `.transform()` handles the normalization:

```typescript
// Temporary compatibility: accept both snake_case and camelCase
export const createBookingRequestSchema = z.object({
  serviceId: z.coerce.number().int().positive(),
  service_id: z.coerce.number().int().positive().optional(),
}).transform((data) => ({
  serviceId: data.serviceId ?? data.service_id!,
  // ... other fields
}));
```

This transform is removed once all clients send camelCase.

---

## 4. Directory Structure

### 4.1 Full DTO Directory Tree

```
src/dto/
├── shared/
│   ├── common.ts                    ← Pagination, id, slug, locale base schemas
│   ├── primitives.ts                ← emailSchema, phoneSchema, urlSchema, sanitizedText, etc.
│   ├── dateSchemas.ts               ← isoDateSchema, time24HourSchema, dateRangeSchema
│   ├── sanitizers.ts                ← sanitizePlainText, sanitizeMultilineText (from security.ts)
│   └── index.ts                     ← Barrel re-export of all shared schemas
│
├── booking/
│   ├── booking.dto.ts               ← Request, Response, Query, Path schemas + types
│   ├── booking.mapper.ts            ← Entity → DTO mapper functions
│   ├── booking.mapper.test.ts       ← Mapper unit tests
│   └── index.ts                     ← Barrel re-export
│
├── patient/
│   ├── patient.dto.ts
│   ├── patient.mapper.ts
│   ├── patient.mapper.test.ts
│   └── index.ts
│
├── procedure/
│   ├── procedure.dto.ts
│   ├── procedure.mapper.ts
│   ├── procedure.mapper.test.ts
│   └── index.ts
│
├── staff/
│   ├── staff.dto.ts
│   ├── staff.mapper.ts
│   ├── staff.mapper.test.ts
│   └── index.ts
│
├── auth/
│   ├── auth.dto.ts
│   ├── auth.mapper.ts
│   ├── auth.mapper.test.ts
│   └── index.ts
│
├── seo/
│   ├── seo.dto.ts
│   ├── seo.mapper.ts
│   ├── seo.mapper.test.ts
│   ├── notifications.dto.ts
│   ├── notifications.mapper.ts
│   ├── notifications.mapper.test.ts
│   └── index.ts
│
├── pricing/
│   ├── pricing.dto.ts
│   ├── pricing.mapper.ts
│   ├── pricing.mapper.test.ts
│   └── index.ts
│
├── admin/
│   ├── admin.dto.ts
│   ├── admin.mapper.ts
│   ├── admin.mapper.test.ts
│   └── index.ts
│
├── settings/
│   ├── settings.dto.ts
│   ├── settings.mapper.ts
│   ├── settings.mapper.test.ts
│   └── index.ts
│
└── index.ts                          ← Top-level barrel: re-export all domains
```

### 4.2 Relationship to Existing `src/server/dto/` and `src/server/validators/`

| Existing Location | New Location | Migration Action |
|-------------------|-------------|------------------|
| `src/server/dto/common.ts` | `src/dto/shared/common.ts` | Move + extend with new primitives |
| `src/server/validators/booking.ts` | `src/dto/booking/booking.dto.ts` | Extract schemas, normalize to camelCase, add response DTOs |
| `src/server/validators/auth.ts` | `src/dto/auth/auth.dto.ts` | Extract, normalize, add response DTOs |
| `src/server/validators/procedures.ts` | `src/dto/procedure/procedure.dto.ts` | Extract, normalize, add response DTOs |
| `src/server/validators/staff.ts` | `src/dto/staff/staff.dto.ts` | Extract, normalize, add response DTOs |
| `src/server/validators/patient.ts` | `src/dto/patient/patient.dto.ts` | Extract, normalize, add response DTOs |
| `src/server/validators/news.ts` | `src/dto/seo/news.dto.ts` | Extract, normalize, add response DTOs |
| `src/server/validators/contactMessages.ts` | `src/dto/seo/contactMessages.dto.ts` | Extract, normalize, add response DTOs |
| `src/server/validators/services.ts` | `src/dto/procedure/services.dto.ts` | Extract, normalize, add response DTOs |
| `src/server/validators/security.ts` | `src/dto/shared/sanitizers.ts` + `src/dto/shared/dateSchemas.ts` | Split into shared primitives |
| `src/server/validators/exchangeRateSettings.ts` | `src/dto/pricing/exchangeRateSettings.dto.ts` | Extract, normalize |
| `src/server/validators/currencyPreference.ts` | `src/dto/pricing/currencyPreference.dto.ts` | Extract, normalize |
| `src/server/validators/exchangeRates.ts` | `src/dto/pricing/exchangeRates.dto.ts` | Extract, normalize |
| `src/server/validators/procedureDoctorPrices.ts` | `src/dto/pricing/procedureDoctorPrices.dto.ts` | Extract, normalize |

**Migration rule:** `src/server/validators/` files remain as re-export shims during migration. Each file becomes:

```typescript
// src/server/validators/booking.ts (migration shim)
export * from '@/dto/booking/booking.dto';
```

After all consumers are migrated to `@/dto/booking`, the shim is deleted.

### 4.3 Import Convention

```typescript
// ✅ Correct — import from new DTO layer
import {
  createBookingRequestSchema,
  type CreateBookingRequestDto,
  type BookingResponseDto,
} from '@/dto/booking';

// ❌ Deprecated — import from old validators
import { createBookingInputSchema } from '@/server/validators/booking';

// ✅ Shared primitives
import { emailSchema, phoneSchema, sanitizedTextSchema } from '@/dto/shared';
```

---

## 5. Validation Middleware

### 5.1 `withValidation` — Non-Bypassable DTO Enforcement

The `withValidation` middleware wraps route handlers and enforces that every request is validated against a Zod schema before reaching the controller. It integrates with the Phase 9A `withApiHandler` wrapper.

```typescript
// src/dto/shared/withValidation.ts

import { NextRequest, NextResponse } from 'next/server';
import { z } from 'zod';
import { ZodError } from 'zod';

interface ValidationConfig {
  body?: z.ZodSchema;
  query?: z.ZodSchema;
  params?: z.ZodSchema;
}

type ValidatedHandler<TBody = unknown, TQuery = unknown, TParams = unknown> = (
  request: NextRequest,
  context: { params?: Record<string, string> },
  validated: { body: TBody; query: TQuery; params: TParams }
) => Promise<Response> | Response;

export function withValidation<TBody, TQuery, TParams>(
  config: ValidationConfig,
  handler: ValidatedHandler<TBody, TQuery, TParams>
): (request: NextRequest, context?: { params?: Record<string, string> }) => Promise<Response> {
  return async function validatedHandler(
    request: NextRequest,
    context?: { params?: Record<string, string> }
  ): Promise<Response> {
    const requestId = request.headers.get('x-request-id') ?? '';

    try {
      // ── Parse body ─────────────────────────────────────
      let body: TBody = undefined as TBody;
      if (config.body) {
        const contentType = request.headers.get('content-type') ?? '';
        let rawData: unknown;

        if (contentType.includes('multipart/form-data')) {
          const form = await request.formData();
          const data: Record<string, unknown> = {};
          for (const [key, value] of form.entries()) {
            data[key] = value instanceof File ? value : String(value);
          }
          rawData = data;
        } else {
          rawData = await request.json();
        }
        body = config.body.parse(rawData) as TBody;
      }

      // ── Parse query params ─────────────────────────────
      let query: TQuery = undefined as TQuery;
      if (config.query) {
        const url = new URL(request.url);
        const params = Object.fromEntries(url.searchParams.entries());
        query = config.query.parse(params) as TQuery;
      }

      // ── Parse path params ──────────────────────────────
      let params: TParams = undefined as TParams;
      if (config.params && context?.params) {
        params = config.params.parse(context.params) as TParams;
      }

      // ── Call handler with validated data ───────────────
      return await handler(request, context ?? {}, { body, query, params });

    } catch (error) {
      if (error instanceof ZodError) {
        return NextResponse.json(
          {
            success: false,
            error: 'Validation failed',
            code: 'VALIDATION_ERROR',
            details: error.flatten(),
            requestId,
          },
          { status: 400, headers: requestId ? { 'x-request-id': requestId } : undefined }
        );
      }
      throw error;
    }
  };
}
```

### 5.2 Usage in Route Handlers

```typescript
// src/app/api/v1/bookings/route.ts

import { NextRequest } from 'next/server';
import { withApiHandler } from '@/lib/withApiHandler';
import { withValidation } from '@/dto/shared/withValidation';
import { methodNotAllowed } from '../../_lib/methodNotAllowed';
import { requireBookingManage } from './auth';
import {
  createBookingRequestSchema,
  bookingListQuerySchema,
  type CreateBookingRequestDto,
  type BookingListQueryDto,
} from '@/dto/booking';
import { createBooking, listBookings } from '@/server/controllers/booking';

export const runtime = 'nodejs';
export const dynamic = 'force-dynamic';

// GET /api/v1/bookings — list with query validation
async function GETHandler(request: NextRequest) {
  return withValidation(
    { query: bookingListQuerySchema },
    (_req, _ctx, { query }) => listBookings(query as BookingListQueryDto)
  )(request);
}

export const GET = withApiHandler(GETHandler, { route: '/api/v1/bookings' });

// POST /api/v1/bookings — create with body validation
async function POSTHandler(request: NextRequest) {
  const auth = await requireBookingManage(request);
  if (!auth.allowed) return auth.response!;

  return withValidation(
    { body: createBookingRequestSchema },
    (_req, _ctx, { body }) => createBooking(body as CreateBookingRequestDto)
  )(request);
}

export const POST = withApiHandler(POSTHandler, { route: '/api/v1/bookings' });

export const PUT = methodNotAllowed('PUT');
export const DELETE = methodNotAllowed('DELETE');
```

### 5.3 Path Parameter Validation

```typescript
// src/app/api/v1/bookings/[id]/route.ts

async function GETHandler(
  request: NextRequest,
  { params }: { params: Promise<{ id: string }> }
) {
  const resolvedParams = await params;
  return withValidation(
    { params: bookingIdPathSchema },
    (_req, _ctx, { params: validatedParams }) => getBooking(validatedParams.id)
  )(request, { params: resolvedParams });
}

export const GET = withApiHandler(GETHandler, { route: '/api/v1/bookings/[id]' });
```

### 5.4 ESLint Enforcement

A custom ESLint rule prevents raw `request.json()` calls outside the validation middleware:

```javascript
// eslint-rules/no-unvalidated-body.mjs

module.exports = {
  meta: {
    type: 'error',
    docs: {
      description: 'Disallow request.json() outside withValidation or BaseController.parseBody',
    },
    messages: {
      unvalidated: 'Use withValidation() or BaseController.parseBody() to validate request bodies. Raw request.json() is not allowed.',
    },
  },
  create(context) {
    return {
      CallExpression(node) {
        if (
          node.callee.type === 'MemberExpression' &&
          node.callee.property.name === 'json' &&
          node.callee.object.name === 'request'
        ) {
          const filename = context.getFilename();
          const isAllowedFile =
            filename.includes('withValidation') ||
            filename.includes('baseController') ||
            filename.includes('withApiHandler');

          if (!isAllowedFile) {
            context.report({ node, messageId: 'unvalidated' });
          }
        }
      },
    };
  },
};
```

Register in `eslint.config.js` and add to CI pipeline.

---

## 6. Shared Utilities & Decorators

### 6.1 Shared Primitives (`src/dto/shared/primitives.ts`)

```typescript
// src/dto/shared/primitives.ts

import { z } from 'zod';
import { sanitizePlainText, sanitizeMultilineText } from './sanitizers';

// ── Email ──────────────────────────────────────────────────────

export const emailSchema = z
  .string()
  .trim()
  .toLowerCase()
  .email('Invalid email format')
  .max(254);

// ── Phone ──────────────────────────────────────────────────────

const PHONE_REGEX = /^[+0-9()\-\s]{7,25}$/;

export const phoneSchema = z
  .string()
  .trim()
  .min(7, 'Phone number is required')
  .max(25, 'Phone number is too long')
  .regex(PHONE_REGEX, 'Phone number format is invalid');

// ── URL (optional, allows site-relative paths) ─────────────────

function isHttpUrl(value: string): boolean {
  try {
    const parsed = new URL(value);
    return parsed.protocol === 'http:' || parsed.protocol === 'https:';
  } catch {
    return false;
  }
}

function isSiteRelativePath(value: string): boolean {
  return value.startsWith('/') && !value.startsWith('//') && !/\s/.test(value);
}

export const optionalUrlSchema = z.preprocess(
  (val: unknown) => {
    if (val === null || val === undefined) return null;
    if (typeof val === 'string' && val.trim() === '') return null;
    return val;
  },
  z
    .string()
    .trim()
    .refine(
      (value) => isHttpUrl(value) || isSiteRelativePath(value),
      'Expected an absolute URL or site-relative path'
    )
    .nullable()
    .optional()
);

// ── Sanitized Text ─────────────────────────────────────────────

export function sanitizedTextSchema(min: number, max: number) {
  return z
    .string()
    .trim()
    .min(min)
    .max(max)
    .transform((value) => sanitizePlainText(value, max));
}

export function sanitizedMultilineSchema(max: number) {
  return z
    .string()
    .max(max)
    .transform((value) => sanitizeMultilineText(value, max));
}

// ── Localized String ───────────────────────────────────────────

export const localizedStringSchema = z.object({
  pl: z.string().optional(),
  en: z.string().optional(),
  de: z.string().optional(),
}).refine(
  (data) => data.pl || data.en || data.de,
  'At least one locale is required'
);

// ── Boolean from query string ──────────────────────────────────

export const booleanQuerySchema = z
  .enum(['true', 'false'])
  .transform((value) => value === 'true');

// ── ID (numeric) ───────────────────────────────────────────────

export const numericIdSchema = z.coerce.number().int().positive();

// ── Slug ───────────────────────────────────────────────────────

export const slugSchema = z
  .string()
  .min(1)
  .max(200)
  .regex(/^[a-z0-9]+(?:-[a-z0-9]+)*$/, 'Slug must be kebab-case');
```

### 6.2 Shared Common Schemas (`src/dto/shared/common.ts`)

```typescript
// src/dto/shared/common.ts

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

export const localeEnumSchema = z.enum(['pl', 'en', 'de']);

export type PaginationQuery = z.infer<typeof paginationQuerySchema>;
export type IdParam = z.infer<typeof idParamSchema>;
export type SlugParam = z.infer<typeof slugParamSchema>;
export type LocaleQuery = z.infer<typeof localeQuerySchema>;
```

### 6.3 Date Schemas (`src/dto/shared/dateSchemas.ts`)

```typescript
// src/dto/shared/dateSchemas.ts

import { z } from 'zod';

export const isoDateSchema = z
  .string()
  .regex(/^\d{4}-\d{2}-\d{2}$/, 'Date must be in YYYY-MM-DD format')
  .refine((value) => {
    const date = new Date(`${value}T00:00:00`);
    return !Number.isNaN(date.getTime());
  }, 'Invalid date');

export const time24HourSchema = z
  .string()
  .regex(/^([01]\d|2[0-3]):([0-5]\d)$/, 'Time must be in HH:MM 24-hour format');

export const isoDateTimeSchema = z
  .string()
  .datetime({ message: 'Must be a valid ISO 8601 datetime' });

export function dateRangeSchema(
  minDate: Date,
  maxDate: Date,
  message: string
) {
  return isoDateSchema.refine((value) => {
    const date = new Date(`${value}T00:00:00`);
    return date >= minDate && date <= maxDate;
  }, message);
}
```

### 6.4 Barrel Exports (`src/dto/shared/index.ts`)

```typescript
// src/dto/shared/index.ts

export * from './common';
export * from './primitives';
export * from './dateSchemas';
export * from './sanitizers';
export { withValidation } from './withValidation';
```

### 6.5 Top-Level Barrel (`src/dto/index.ts`)

```typescript
// src/dto/index.ts

export * from './shared';
export * from './booking';
export * from './patient';
export * from './procedure';
export * from './staff';
export * from './auth';
export * from './seo';
export * from './pricing';
export * from './admin';
export * from './settings';
```

---

## 7. Migration Strategy

### 7.1 Migration Principles

1. **Zero downtime:** Existing validators remain functional via re-export shims
2. **Incremental:** Migrate one domain at a time (booking → auth → procedures → ...)
3. **Dual-mount:** Both `@/server/validators/booking` and `@/dto/booking` work simultaneously
4. **No schema changes during migration:** DTOs initially mirror existing validator schemas exactly (including snake_case), then normalize to camelCase in a follow-up pass
5. **ESLint phased:** `no-unvalidated-body` rule starts as `warn`, escalates to `error` after all routes migrated

### 7.2 Migration Phases

#### Phase 7.2.1 — Foundation (Week 1)

| Step | Action | Files |
|------|--------|-------|
| 1 | Create `src/dto/shared/` directory with primitives, common, dateSchemas, sanitizers | `src/dto/shared/*.ts` |
| 2 | Create `withValidation` middleware | `src/dto/shared/withValidation.ts` |
| 3 | Create `src/dto/index.ts` barrel | `src/dto/index.ts` |
| 4 | Create ESLint rule `no-unvalidated-body` (as `warn`) | `eslint-rules/no-unvalidated-body.mjs` |
| 5 | Run `npm run typecheck && npm run lint` | Verify no breakage |

#### Phase 7.2.2 — Pilot Domain: Booking (Week 1-2)

| Step | Action |
|------|--------|
| 1 | Create `src/dto/booking/booking.dto.ts` — extract from `src/server/validators/booking.ts` |
| 2 | Create `src/dto/booking/booking.mapper.ts` — entity → DTO mappers |
| 3 | Create `src/dto/booking/booking.mapper.test.ts` — verify field mapping, PII omission |
| 4 | Convert `src/server/validators/booking.ts` to re-export shim |
| 5 | Update `src/server/controllers/booking.ts` to import from `@/dto/booking` |
| 6 | Update v1 route handlers to use `withValidation` |
| 7 | Run `npm run typecheck && npm run lint && npm run test` |
| 8 | Verify both legacy and v1 booking endpoints work |

#### Phase 7.2.3 — Domain-by-Domain Migration (Week 2-4)

**Migration order (by criticality and PII sensitivity):**

| Batch | Domains | Files to Create | Notes |
|-------|---------|-----------------|-------|
| 1 | `auth` | `auth.dto.ts`, `auth.mapper.ts` | Security-critical — most schemas |
| 2 | `procedure` | `procedure.dto.ts`, `procedure.mapper.ts` | Largest validator file (456 lines) |
| 3 | `patient` | `patient.dto.ts`, `patient.mapper.ts` | PII-sensitive — GDPR compliance |
| 4 | `staff` | `staff.dto.ts`, `staff.mapper.ts` | Straightforward — already has Phase 9A example |
| 5 | `pricing` | `pricing.dto.ts`, `pricing.mapper.ts` | Includes exchange rates, currency prefs |
| 6 | `seo` | `seo.dto.ts`, `seo.mapper.ts`, `notifications.dto.ts`, `notifications.mapper.ts` | SEO config + notifications |
| 7 | `admin` | `admin.dto.ts`, `admin.mapper.ts` | Admin management |
| 8 | `settings` | `settings.dto.ts`, `settings.mapper.ts` | Tenant config, branding |

**Per-domain checklist:**
- [ ] Create DTO file with Zod schemas (request, response, query, path)
- [ ] Create mapper file with entity → DTO functions
- [ ] Create mapper unit tests (verify PII fields are stripped)
- [ ] Convert old validator file to re-export shim
- [ ] Update controller imports to `@/dto/[domain]`
- [ ] Update v1 route handlers to use `withValidation`
- [ ] Run `npm run typecheck && npm run lint && npm run test`

#### Phase 7.2.4 — Enforcement & Cleanup (Week 4-5)

| Step | Action |
|------|--------|
| 1 | Escalate ESLint `no-unvalidated-body` from `warn` to `error` |
| 2 | Fix all remaining violations |
| 3 | Delete `src/server/validators/` re-export shims |
| 4 | Delete `src/server/dto/common.ts` (replaced by `src/dto/shared/common.ts`) |
| 5 | Add CI gate: `no-unvalidated-body` rule must pass |
| 6 | Run full `npm run typecheck && npm run lint && npm run build` |

### 7.3 Backward Compatibility

| Guarantee | How Enforced |
|-----------|-------------|
| Existing validator imports work | Re-export shims in `src/server/validators/` |
| Existing response shapes preserved | Response DTOs match current output structure |
| Snake_case accepted during migration | Zod `.transform()` normalizes snake_case → camelCase |
| No service layer changes | Services receive typed DTOs (same shape as validated input) |

---

## 8. Acceptance Criteria Compliance

### AC-1: Every endpoint accepts only DTOs

- [ ] All v1 route handlers use `withValidation` with a Zod schema
- [ ] No v1 route handler calls `request.json()` directly
- [ ] ESLint rule `no-unvalidated-body` passes with zero violations (severity: `error`)
- [ ] `grep_search` for `request.json()` in `src/app/api/v1/` returns 0 results outside `withValidation` and `BaseController`

### AC-2: Validation is centralized and non-bypassable

- [ ] `withValidation` middleware is the single entry point for request body parsing
- [ ] All Zod schemas are defined in `src/dto/` — no inline schemas in controllers or route handlers
- [ ] `withApiHandler` catches `ZodError` and returns 400 `VALIDATION_ERROR` (Phase 9A — already implemented)
- [ ] No controller calls a service method without first validating through a DTO schema
- [ ] ESLint rule `no-unvalidated-body` is enforced in CI pipeline

### AC-3: No API accepts unvalidated input

- [ ] Every POST/PUT/PATCH handler has a `body` schema in its `withValidation` config
- [ ] Every GET handler with query params has a `query` schema in its `withValidation` config
- [ ] Every handler with path params has a `params` schema in its `withValidation` config
- [ ] Multipart form data routes use `BaseController.parseBody()` which validates through Zod
- [ ] Auth token validation remains in auth guards (separate from DTO validation, but still enforced)

### AC-4: End-to-end type safety is strictly enforced

- [ ] All DTO types are derived via `z.infer<typeof schema>` — no manual interface declarations
- [ ] Controllers receive typed `*RequestDto` parameters — TypeScript compiler enforces
- [ ] Mappers return typed `*ResponseDto` — `bookingResponseSchema.parse()` validates at runtime
- [ ] Services accept typed DTO parameters — no `any` or `Record<string, unknown>` in service signatures
- [ ] `npm run typecheck` passes with zero errors
- [ ] No `// @ts-ignore` or `// @ts-expect-error` in DTO or controller files

### AC-5: Response DTOs prevent data leakage

- [ ] No response DTO includes `tenantId`, `deletedAt`, `passwordHash`, or internal audit fields
- [ ] Mapper unit tests verify that internal fields are not present in output
- [ ] Date fields are serialized as ISO 8601 strings (not raw Date objects)
- [ ] PII fields in patient DTOs are explicitly whitelisted (no spread of full entity)

### AC-6: Build and test pass

- [ ] `npm run typecheck` passes with zero errors
- [ ] `npm run lint` passes with zero errors (including `no-unvalidated-body` rule)
- [ ] `npm run build` succeeds
- [ ] All mapper unit tests pass
- [ ] Integration tests for pilot domain (booking) pass

---

## 9. Risk Register

| ID | Risk | Severity | Likelihood | Mitigation |
|----|------|----------|-----------|------------|
| RISK-01 | Snake_case → camelCase migration breaks frontend clients | **High** | Medium | Zod `.transform()` accepts both formats during transition; frontend updated incrementally |
| RISK-02 | Response DTO changes remove fields that frontend depends on | **High** | Medium | Response DTOs initially match current output exactly; field removal is a separate review pass |
| RISK-03 | `withValidation` adds latency from double parsing | Low | Low | Zod parse is <1ms for typical payloads; negligible vs. DB query time |
| RISK-04 | Large procedure validator (456 lines) has complex nested schemas | Medium | Medium | Migrate in sub-batches: base procedure schema first, then treatment blocks, then SEO fields |
| RISK-05 | ESLint `no-unvalidated-body` has too many violations to fix in one pass | Medium | High | Phase as `warn` first; fix in batches; escalate to `error` only after zero violations |
| RISK-06 | Mapper functions diverge from actual DB row shapes | Medium | Medium | Mapper unit tests use realistic entity fixtures; integration tests verify end-to-end |
| RISK-07 | PII fields accidentally included in response DTOs | **Critical** | Low | Response schemas use explicit field lists (no `.passthrough()`); mapper tests assert field absence |
| RISK-08 | Webauthn credential field uses `z.unknown()` — not fully typed | Low | Medium | Acceptable — Webauthn credentials are opaque binary data validated by the Webauthn library, not Zod |

---

## 10. Estimated Timeline

| Phase | Duration | Domains | Deliverable |
|-------|----------|---------|-------------|
| Foundation | Week 1 | None (infrastructure) | `src/dto/shared/`, `withValidation`, ESLint rule, barrel exports |
| Pilot | Week 1-2 | `booking` | First domain migrated end-to-end, mapper tests, pattern validated |
| Batch 1 | Week 2 | `auth` | Security-critical domain with most schemas (15+ DTOs) |
| Batch 2 | Week 2-3 | `procedure` | Largest domain (456-line validator split into DTOs) |
| Batch 3 | Week 3 | `patient`, `staff` | PII-sensitive + straightforward |
| Batch 4 | Week 3-4 | `pricing`, `seo`, `notifications` | Pricing + SEO + notifications |
| Batch 5 | Week 4 | `admin`, `settings` | Admin management + tenant config |
| Enforcement | Week 4-5 | All domains | ESLint `error` escalation, shim deletion, CI gate |
| Cleanup | Week 5 | Legacy validators | Delete `src/server/validators/`, delete `src/server/dto/common.ts` |

**Total estimated effort:** 5 weeks (1 developer, part-time alongside other work)

---

## 11. 21-Mesh Task Summary

**Phase Status:** Analyze (planning complete — ready for implementation)
**Systems Engaged:** 2, 3, 5, 8, 11, 17
**Optimizations Made:** System 8 (PII field whitelisting in response DTOs, non-bypassable validation), System 17 (N/A — no UI changes)
**Compliance Check:** System 8 (PII redaction via response DTO whitelisting, GDPR consent fields in patient DTOs), System 17 (N/A — backend-only layer)

**Skills Selected (Subsystem 2):**
- `network-config-validation` (confidence: 0.285)
- `tenant-config-management` (confidence: 0.2486)
- `alien_engineering` (confidence: 0.1986)
- `code_analysis` (confidence: 0.1486)
- `featured_snippet_optimization` (confidence: 0.2361)
- `seo_optimization` (confidence: 0.1861)
- `uspto-database` (confidence: 0.2332)
- `quarkus-security` (confidence: 0.2309)

**Agents Assigned (Subsystem 3):**
- `ALIEN` → `network-config-validation_76ba3eb8` — skills: [`network-config-validation`]
- `TenantArchitectAgent` → `tenant-config-management_5653531d` — skills: [`tenant-config-management`]
- `ALIEN` → `alien_engineering_1689faa3` — skills: [`alien_engineering`]
- `ALIEN` → `code_analysis_59b52c66` — skills: [`code_analysis`]
- `AnswerEngineOptimizer` → `featured_snippet_optimization_f50de2cc` — skills: [`featured_snippet_optimization`]
- `ALIEN` → `seo_optimization_4a44db83` — skills: [`seo_optimization`]
- `ALIEN` → `uspto-database_3f4406ca` — skills: [`uspto-database`]
- `ALIEN` → `quarkus-security_fc1a7570` — skills: [`quarkus-security`]

**Validation:** Not required — this is a planning document, no code changes made. Implementation validation will run `npm run typecheck && npm run lint && npm run build` after each migration batch.
**Delegation:** Inline — no Task delegation needed for planning document creation.
