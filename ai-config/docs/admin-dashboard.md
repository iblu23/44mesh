# Admin Dashboard Backend - Technical Reference

> Comprehensive documentation of the ALIEN luxury medical platform admin dashboard API infrastructure.

---

## Table of Contents

1. [Overview](#overview)
2. [Authentication & Authorization](#authentication--authorization)
3. [Dashboard Core APIs](#dashboard-core-apis)
4. [Content Management APIs](#content-management-apis)
5. [Patient & Booking APIs](#patient--booking-apis)
6. [Staff Management APIs](#staff-management-apis)
7. [SEO & Analytics APIs](#seo--analytics-apis)
8. [Permissions Matrix](#permissions-matrix)
9. [Database Schema](#database-schema)
10. [Error Handling](#error-handling)

---

## Overview

The ALIEN admin dashboard is built on Next.js App Router with a comprehensive REST API layer. All admin endpoints require JWT-based authentication with role-based access control (RBAC).

**Key characteristics:**

- **Runtime**: Node.js (server-side rendering)
- **Database**: PostgreSQL via Drizzle ORM
- **Authentication**: JWT tokens with Bearer/Cookie authentication
- **Response Format**: `{ success: boolean; data?: unknown; error?: string }`
- **Error Handling**: Centralized via `lib/withErrorHandling.ts`

---

## Authentication & Authorization

### Authentication Methods

All admin APIs support two authentication methods:

1. **Bearer Token** (recommended for API clients)

    ```
    Authorization: Bearer <jwt_token>
    ```

2. **Cookie Token** (used by web frontend)
    ```
    Cookie: admin_token=<jwt_token>
    ```

### JWT Structure

```typescript
type AdminJwtPayload = {
    id: number; // User ID
    email: string; // User email
    role: Role; // Role identifier
    exp?: number; // Expiration timestamp
    iat?: number; // Issued at timestamp
};
```

### Roles

| Role         | Description             |
| ------------ | ----------------------- |
| `superadmin` | Full system access      |
| `admin`      | Administrative access   |
| `staff`      | Limited frontend access |

### Authorization Levels

The system uses multiple authorization levels:

| Auth Function           | File Location                   | Purpose                                          |
| ----------------------- | ------------------------------- | ------------------------------------------------ |
| `requireAdminRole`      | `src/app/api/_lib/adminAuth.ts` | Dashboard core (stats, analytics, revenue, SEO)  |
| `requireAdmin`          | `src/app/api/*/auth.ts`         | Content management (news, services, procedures)  |
| `requirePermission`     | `src/app/api/*/auth.ts`         | Granular permissions (bookings, staff, patients) |
| `requireNewsManage`     | `src/app/api/news/auth.ts`      | News management                                  |
| `requireServicesManage` | `src/app/api/services/auth.ts`  | Services management                              |

---

## Dashboard Core APIs

### Stats API

**Endpoint**: `GET /api/dashboard/stats`

Retrieves key performance metrics including:

- Booking statistics (total, pending, confirmed, completed, today)
- Revenue metrics (total, last 7 days, last 30 days)
- Entity counts (staff, news, services, procedures, patients)
- Recent bookings list
- Upcoming appointments for today
- Bookings by category breakdown
- Website visits

**Query Parameters:**
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `fields` | string | all | Comma-separated fields to fetch |
| `recent_limit` | number | 5 | Max recent bookings (max 25) |
| `upcoming_limit` | number | 20 | Max upcoming appointments (max 100) |
| `categories_limit` | number | 10 | Max categories (max 30) |

**Response:**

```typescript
{
  success: true,
  data: {
    bookings: { total: number; pending: number; confirmed: number; completed: number; today: number },
    revenue: { total: number; last30Days: number; last7Days: number },
    counts: { staff: number; news: number; services: number; procedures: number; patients: number },
    patientBookings: { total: number; pending: number; confirmed: number },
    recentBookings: Array<{ id: number; booking_reference: string; ... }>,
    upcomingToday: Array<{ id: number; booking_reference: string; ... }>,
    bookingsByCategory: Array<{ category: string; count: number; revenue: number }>,
    websiteVisits: { total: number; today: number }
  }
}
```

**File**: `src/app/api/dashboard/stats/route.ts`

---

### Analytics API

**Endpoint**: `GET /api/dashboard/analytics`

Provides comprehensive web analytics including:

- Overview (visitors, page views, session duration, bounce rate)
- Traffic trends over time
- Browser/device breakdown
- Traffic source attribution
- Real-time active users
- Geographic distribution (countries, cities)
- UTM parameter analysis
- Audience characteristics (languages, timezones)
- Retention/cohort analysis
- Data quality metrics

**Query Parameters:**
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `startDate` | string | -29 days | Start date (YYYY-MM-DD) |
| `endDate` | string | today | End date (YYYY-MM-DD) |

**Response:**

```typescript
{
  success: true,
  data: {
    dateRange: { startDate: string; endDate: string },
    overview: { totalVisitors: number; pageViews: number; averageSessionDurationSeconds: number; bounceRate: number },
    trends: Array<{ date: string; visitors: number; pageViews: number }>,
    browserDevice: { browsers: Array<...>; operatingSystems: Array<...>; devices: Array<...>; screenResolutions: Array<...> },
    trafficSources: Array<{ source: string; sessions: number; conversions: number; conversionRate: number }>,
    realtime: { activeUsers: number; activePages: Array<{ path: string; users: number }> },
    geography: { countries: Array<...>; cities: Array<...>; heatMap: Array<...> },
    retention: { daily: { rows: Array<...>; averageChurnRate: number }; weekly: {...}; monthly: {...} },
    dataQuality: { totalEvents: number; completenessScore: number; fields: Array<...> }
  }
}
```

**File**: `src/app/api/dashboard/analytics/route.ts`

---

### Revenue API

**Endpoint**: `GET /api/dashboard/revenue`

Financial reporting with:

- Daily revenue trends
- Revenue by service category
- Revenue by staff member

**Query Parameters:**
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `period` | string | 30days | Time period: 7days, 30days, 90days, year |
| `fields` | string | all | Comma-separated fields |
| `daily_limit` | number | 120 | Max daily records (max 366) |
| `category_limit` | number | 10 | Max categories (max 50) |
| `category_page` | number | 1 | Pagination for categories |
| `staff_limit` | number | 10 | Max staff (max 50) |
| `staff_page` | number | 1 | Pagination for staff |

**Response:**

```typescript
{
  success: true,
  data: {
    dailyRevenue: Array<{ date: string; bookings: number; revenue: number }>,
    categoryRevenue: Array<{ category: string; bookings: number; revenue: number }>,
    staffRevenue: Array<{ staff_name: string; bookings: number; revenue: number }>
  }
}
```

**File**: `src/app/api/dashboard/revenue/route.ts`

---

### Client Messages API

**Endpoints**:

- `GET /api/dashboard/client-messages` - List messages
- `GET /api/dashboard/client-messages/[id]` - Get message
- `PUT /api/dashboard/client-messages/[id]` - Update status
- `DELETE /api/dashboard/client-messages/[id]` - Delete message
- `GET /api/dashboard/client-messages/unread-count` - Unread count
- `POST /api/dashboard/client-messages/export` - Export messages

**Query Parameters:**
| Parameter | Type | Description |
|-----------|------|-------------|
| `page` | number | Page number |
| `limit` | number | Items per page |
| `search` | string | Search in name/email/subject |
| `status` | string | Filter by status |
| `from` | string | Date from |
| `to` | string | Date to |
| `sortBy` | string | Sort field |
| `sortOrder` | string | asc or desc |

**Response:**

```typescript
{
  success: true,
  data: {
    items: Array<{
      id: number;
      name: string;
      email: string;
      subject: string;
      message: string;
      status: string;
      createdAt: string;
      updatedAt: string;
      readAt: string | null;
      archivedAt: string | null;
    }>,
    unreadCount: number,
    page: number,
    limit: number,
    total: number,
    totalPages: number
  }
}
```

**Service**: `src/server/services/contactMessagesService.ts`

---

### SEO QA API

**Endpoints**:

- `GET /api/dashboard/seo-qa` - Get SEO quality data
- `POST /api/dashboard/seo-qa` - Trigger SEO analysis

Provides comprehensive SEO analysis for location landing pages:

- Content location variants
- Indexation status (Google Search Console integration)
- Duplicate content detection
- SSR metadata validation (Schema.org, OpenGraph, hreflang, canonical)
- Performance metrics (sessions, views, conversions)
- AI-powered insights and recommendations

**Query Parameters:**
| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `limit` | number | 50 | Max items (max 200) |
| `includeSsrChecks` | boolean | false | Include SSR validation |

**Response:**

```typescript
{
  success: true,
  data: {
    items: Array<{
      entityType: string;
      entityId: number;
      locationId: number;
      locationSlug: string;
      locationName: string;
      procedureSlug: string;
      procedureName: string;
      canonicalUrl: string;
      seoQuality: { duplicateRisk: boolean; contentVariantPresent: boolean };
      metadataValidation: { schemaMedicalClinic: boolean | null; openGraph: boolean | null; hreflang: boolean | null };
      indexation: { isIndexed: boolean | null; crawlStatus: string | null; httpStatus: number | null };
      rankings: { averagePosition: number; impressions: number; clicks: number; ctr: number };
      performance: { sessions24h: number; views24h: number; conversions24h: number; engagementRate: number };
      issues: string[];
    }>,
    summary: { findings: string[]; recommendations: string[]; riskLevel: 'low' | 'medium' | 'high' }
  }
}
```

**File**: `src/app/api/dashboard/seo-qa/route.ts`

---

## Content Management APIs

### News API

**Endpoints**:

- `GET /api/news` - List news articles
- `POST /api/news` - Create news article
- `GET /api/news/[slug]` - Get article
- `PUT /api/news/[slug]` - Update article
- `DELETE /api/news/[slug]` - Delete article

**Authorization**: `requireNewsManage` (admin role required)

**File**: `src/app/api/news/route.ts`, `src/app/api/news/[slug]/route.ts`

---

### Services API

**Endpoints**:

- `GET /api/services` - List services
- `POST /api/services` - Create service
- `GET /api/services/[slug]` - Get service
- `PUT /api/services/[slug]` - Update service
- `DELETE /api/services/[slug]` - Delete service
- `GET /api/services/categories` - List categories

**Authorization**: `requireServicesManage` (admin role required)

**File**: `src/app/api/services/route.ts`, `src/app/api/services/[slug]/route.ts`

---

### Procedures API

**Endpoints**:

- `GET /api/procedures` - List procedures
- `POST /api/procedures` - Create procedure
- `GET /api/procedures/[slugOrId]` - Get procedure
- `PUT /api/procedures/[slugOrId]` - Update procedure
- `DELETE /api/procedures/[slugOrId]` - Delete procedure
- `GET /api/procedures/featured` - List featured
- `GET /api/procedures/price-list` - Price list
- `POST /api/procedures/bulk` - Bulk delete
- `PATCH /api/procedures/bulk-price-update` - Bulk price update
- `GET /api/procedures/[slugOrId]/steps` - Procedure steps
- `POST /api/procedures/[slugOrId]/steps` - Add step
- `PUT /api/procedures/[slugOrId]/steps/bulk` - Bulk update steps
- `PATCH /api/procedures/[slugOrId]/steps/reorder` - Reorder steps

**Authorization**: `requireAdmin` (admin role required)

**File**: `src/app/api/procedures/route.ts`, `src/app/api/procedures/[slugOrId]/route.ts`

---

### Procedure Categories API

**Endpoints**:

- `GET /api/procedure-categories` - List categories
- `POST /api/procedure-categories` - Create category
- `GET /api/procedure-categories/[id]` - Get category
- `PUT /api/procedure-categories/[id]` - Update category
- `DELETE /api/procedure-categories/[id]` - Delete category
- `POST /api/procedure-categories/[id]/icon` - Upload icon
- `POST /api/procedure-categories/[id]/background` - Upload background
- `PUT /api/specialties/reorder` - Reorder specialties

**Authorization**: `requireAdmin` (admin role required)

**File**: `src/app/api/procedure-categories/route.ts`, `src/app/api/procedure-categories/[id]/route.ts`

---

### Testimonials API

**Endpoints**:

- `GET /api/testimonials` - List testimonials
- `POST /api/testimonials/sync` - Sync testimonials
- `GET /api/testimonials/[id]` - Get testimonial
- `PUT /api/testimonials/[id]` - Update testimonial
- `DELETE /api/testimonials/[id]` - Delete testimonial
- `PATCH /api/testimonials/[id]/visibility` - Toggle visibility
- `POST /api/testimonials/[id]/translate` - AI translate

**Authorization**: `requireAdmin` (admin role required)

**File**: `src/app/api/testimonials/route.ts`, `src/app/api/testimonials/[id]/route.ts`

---

### Staff API

**Endpoints**:

- `GET /api/staff` - List staff members
- `POST /api/staff` - Create staff member
- `GET /api/staff/[id]` - Get staff member
- `PUT /api/staff/[id]` - Update staff member
- `DELETE /api/staff/[id]` - Delete staff member
- `PATCH /api/staff/reorder` - Reorder staff
- `GET /api/staff/available` - List available staff
- `GET /api/staff/[id]/calendar` - Staff calendar
- `GET /api/staff/[id]/available-dates` - Available dates
- `PATCH /api/staff/[id]/consultation-status` - Consultation toggle
- `POST /api/staff/[id]/blocked-times` - Add blocked time
- `DELETE /api/staff/[id]/blocked-times/[blockedTimeId]` - Remove blocked time
- `PATCH /api/staff/[id]/calendar-availability` - Update availability
- `GET /api/staff/[id]/certifications/photos` - Certifications
- `POST /api/staff/[id]/certifications/photos` - Add certification

**Authorization**: `requirePermission` with `PERMISSIONS.STAFF_MANAGE`

**Permissions Required:**

```typescript
PERMISSIONS = {
    STAFF_MANAGE: 'staff:manage',
};
```

**File**: `src/app/api/staff/route.ts`, `src/app/api/staff/[id]/route.ts`

---

## Patient & Booking APIs

### Patients API

**Endpoints**:

- `GET /api/patients` - List patients
- `POST /api/patients` - Create patient
- `GET /api/patients/[patientId]` - Get patient
- `PUT /api/patients/[patientId]` - Update patient
- `DELETE /api/patients/[patientId]` - Delete patient
- `GET /api/patients/[patientId]/bookings` - Patient bookings
- `POST /api/patients/[patientId]/bookings` - Add booking
- `PATCH /api/patients/[patientId]/bookings/[bookingId]` - Update booking
- `GET /api/patients/[patientId]/communications` - Communications
- `POST /api/patients/[patientId]/communications` - Add communication
- `POST /api/patients/[patientId]/send-sms` - Send SMS
- `POST /api/patients/[patientId]/send-email` - Send email

**Authorization**: `requirePermission` with `PERMISSIONS.BOOKINGS_MANAGE`

**File**: `src/app/api/patients/route.ts`, `src/app/api/patients/[patientId]/route.ts`

---

### Bookings API

**Endpoints**:

- `GET /api/bookings` - List bookings
- `POST /api/bookings` - Create booking
- `GET /api/bookings/[id]` - Get booking
- `DELETE /api/bookings/[id]` - Delete booking
- `PUT /api/bookings/[id]/status` - Update status
- `POST /api/bookings/bulk-delete` - Bulk delete
- `GET /api/bookings/available-slots` - Available slots
- `POST /api/bookings/consultation` - Book consultation

**Authorization**: `requirePermission` with granular permissions

**Permissions:**

```typescript
PERMISSIONS = {
    BOOKINGS_VIEW: 'bookings:view',
    BOOKINGS_EDIT: 'bookings:edit',
    BOOKINGS_MANAGE: 'bookings:manage',
};
```

**File**: `src/app/api/bookings/route.ts`, `src/app/api/bookings/[id]/route.ts`

---

### Payments API

**Endpoints**:

- `GET /api/payments/[booking_id]` - Get payment
- `POST /api/payments/create-intent` - Create payment intent
- `POST /api/payments/confirm` - Confirm payment
- `POST /api/payments/refund` - Process refund

**Authorization**: `requirePermission` with `PERMISSIONS.PAYMENTS_REFUND`

**File**: `src/app/api/payments/route.ts`

---

### Patient Content API

**Endpoints**:

- `GET /api/patient-content` - List content
- `POST /api/patient-content` - Create content
- `GET /api/patient-content/[id]` - Get content
- `PUT /api/patient-content/[id]` - Update content
- `DELETE /api/patient-content/[id]` - Delete content

**Authorization**: `requireAdmin` (admin role required)

**File**: `src/app/api/patient-content/route.ts`, `src/app/api/patient-content/[id]/route.ts`

---

## SEO & Analytics APIs

### Content Locations API

**Endpoints**:

- `GET /api/content-locations` - List locations
- `POST /api/content-locations/bulk` - Bulk create
- `GET /api/content-locations/[id]` - Get location
- `PUT /api/content-locations/[id]` - Update location
- `DELETE /api/content-locations/[id]` - Delete location
- `GET /api/content-locations/[id]/revisions` - Revision history
- `POST /api/content-locations/[id]/revisions` - Rollback
- `POST /api/content-locations/generate-all` - Generate SEO pages

**Authorization**: `requireAdmin` (admin role required)

**File**: `src/app/api/content-locations/route.ts`, `src/app/api/content-locations/[id]/route.ts`

---

### Gallery Sections API

**Endpoints**:

- `GET /api/gallery-sections` - List galleries
- `POST /api/gallery-sections` - Create gallery
- `GET /api/gallery-sections/[sectionKey]` - Get gallery
- `PUT /api/gallery-sections/[sectionKey]` - Update gallery
- `GET /api/gallery-sections/photos/all` - All photos
- `GET /api/gallery-sections/[sectionKey]/photos` - Gallery photos
- `POST /api/gallery-sections/[sectionKey]/photos` - Add photo
- `PATCH /api/gallery-sections/[sectionKey]/photos/reorder` - Reorder
- `PUT /api/gallery-sections/[sectionKey]/photos/[photoId]` - Update photo
- `DELETE /api/gallery-sections/[sectionKey]/photos/[photoId]` - Delete photo

**Authorization**: `requireImagesManage` (admin role required)

**File**: `src/app/api/gallery-sections/route.ts`, `src/app/api/gallery-sections/[sectionKey]/route.ts`

---

### Images API

**Endpoints**:

- `GET /api/images` - List images
- `POST /api/images/upload` - Upload image
- `POST /api/images/upload-multiple` - Multiple upload
- `PUT /api/images/[id]` - Update image
- `DELETE /api/images/[id]` - Delete image
- `GET /api/images/categories` - Image categories

**Authorization**: `requireImagesManage` (admin role required)

**File**: `src/app/api/images/route.ts`, `src/app/api/images/[id]/route.ts`

---

### Translations API

**Endpoints**:

- `GET /api/translations/[entityType]/[entityId]` - Get translations
- `PUT /api/translations/[entityType]/[entityId]` - Update translation
- `DELETE /api/translations/[entityType]/[entityId]` - Delete translation
- `POST /api/translations/auto-translate` - AI auto-translate
- `POST /api/translations/batch` - Batch translate

**Authorization**: `requireAdmin` (admin role required)

**File**: `src/app/api/translations/[entityType]/[entityId]/route.ts`

---

### Locations API

**Endpoints**:

- `GET /api/locations` - List locations
- `POST /api/locations` - Create location
- `GET /api/locations/[slug]` - Get location
- `PUT /api/locations/[slug]` - Update location
- `DELETE /api/locations/[slug]` - Delete location

**Authorization**: `requireAdmin` (admin role required)

**File**: `src/app/api/locations/route.ts`, `src/app/api/locations/[slug]/route.ts`

---

## Permissions Matrix

### Role Permissions

| Feature               | superadmin | admin | staff |
| --------------------- | ---------- | ----- | ----- |
| Dashboard Stats       | ✓          | ✓     | ✗     |
| Dashboard Analytics   | ✓          | ✓     | ✗     |
| Dashboard Revenue     | ✓          | ✓     | ✗     |
| Dashboard SEO QA      | ✓          | ✓     | ✗     |
| Client Messages       | ✓          | ✓     | ✗     |
| News Management       | ✓          | ✓     | ✗     |
| Services Management   | ✓          | ✓     | ✗     |
| Procedures Management | ✓          | ✓     | ✗     |
| Staff Management      | ✓          | ✓     | ✗     |
| Patient Management    | ✓          | ✓     | ✗     |
| Booking Management    | ✓          | ✓     | ✗     |
| View Bookings         | ✓          | ✓     | ✓     |
| Content Locations     | ✓          | ✓     | ✗     |
| Gallery Management    | ✓          | ✓     | ✗     |
| Image Management      | ✓          | ✓     | ✗     |
| Translations          | ✓          | ✓     | ✗     |
| Locations             | ✓          | ✓     | ✗     |
| Testimonials          | ✓          | ✓     | ✗     |
| Procedure Categories  | ✓          | ✓     | ✗     |
| Patient Content       | ✓          | ✓     | ✗     |

### Permission Constants

```typescript
// Bookings
const PERMISSIONS = {
    BOOKINGS_VIEW: 'bookings:view',
    BOOKINGS_EDIT: 'bookings:edit',
    BOOKINGS_MANAGE: 'bookings:manage',
};

// Staff
const PERMISSIONS = {
    STAFF_MANAGE: 'staff:manage',
};

// Patients
const PERMISSIONS = {
    BOOKINGS_MANAGE: 'bookings:manage',
};

// Payments
const PERMISSIONS = {
    PAYMENTS_REFUND: 'payments:refund',
};
```

---

## Database Schema

### Core Tables

| Table                      | Description                |
| -------------------------- | -------------------------- |
| `bookings`                 | Appointment bookings       |
| `patients`                 | Patient records            |
| `staff`                    | Staff members              |
| `services`                 | Medical services           |
| `procedures`               | Medical procedures         |
| `news`                     | News articles              |
| `testimonials`             | Patient testimonials       |
| `locations`                | Clinic locations           |
| `content_locations`        | SEO content variants       |
| `site_visits`              | Website traffic data       |
| `site_visit_events`        | Visit event tracking       |
| `contact_messages`         | Client messages            |
| `indexation_status`        | SEO indexation data        |
| `duplicate_content_groups` | Duplicate content tracking |

### Key Queries

**Booking Stats:**

```sql
SELECT
  COUNT(*) as total_bookings,
  SUM(CASE WHEN status = 'pending' THEN 1 ELSE 0 END) as pending_bookings,
  SUM(CASE WHEN status = 'confirmed' THEN 1 ELSE 0 END) as confirmed_bookings,
  SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) as completed_bookings,
  SUM(CASE WHEN booking_date = $1 THEN 1 ELSE 0 END) as bookings_today
FROM bookings
```

**Revenue Stats:**

```sql
SELECT
  COALESCE(SUM(CASE WHEN payment_status = 'paid' THEN amount ELSE 0 END), 0) as total_revenue,
  COALESCE(SUM(CASE WHEN payment_status = 'paid' AND booking_date >= CURRENT_DATE - INTERVAL '30 days' THEN amount ELSE 0 END), 0) as revenue_30_days,
  COALESCE(SUM(CASE WHEN payment_status = 'paid' AND booking_date >= CURRENT_DATE - INTERVAL '7 days' THEN amount ELSE 0 END), 0) as revenue_7_days
FROM bookings
```

---

## Error Handling

### Response Format

All API responses follow this structure:

```typescript
// Success
{ success: true; data: unknown }

// Error
{ success: false; error: string; code?: string }
```

### HTTP Status Codes

| Code | Meaning               |
| ---- | --------------------- |
| 200  | Success               |
| 201  | Created               |
| 400  | Bad Request           |
| 401  | Unauthorized          |
| 403  | Forbidden             |
| 404  | Not Found             |
| 409  | Conflict              |
| 500  | Internal Server Error |

### Error Handling Pattern

```typescript
// Using withErrorHandling wrapper
import { withErrorHandling } from '@/lib/withErrorHandling';

export const GET = withErrorHandling(
  async (request: NextRequest) => {
    // Route logic
    return NextResponse.json({ success: true, data: ... });
  },
  { route: '/api/endpoint' }
);
```

### Logging

All errors are logged via `lib/logger.ts` with:

- Request ID propagation
- Structured JSON format
- PII redaction

---

## Security Considerations

### Authentication Security

1. **JWT Secret**:
    - Required in production (`JWT_SECRET` env var)
    - Fallback only allowed in development
    - Throws error in production if missing

2. **Token Validation**:
    - Expiration checking
    - Role verification
    - Permission checking

3. **Security Headers**:
    - `x-request-id` for tracing
    - `Cache-Control` for sensitive data
    - Proper CORS configuration

### Input Validation

- Query parameters parsed and validated
- Zod schemas for request bodies
- SQL injection prevention via parameterized queries

### PII Protection

- Sensitive data redacted in logs
- Patient information access restricted
- Audit logging for data access

---

## API Patterns

### Field Selection

Many dashboard APIs support field selection:

```typescript
// Request
GET /api/dashboard/stats?fields=bookings,revenue

// Response only includes requested fields
{
  success: true,
  data: {
    bookings: { ... },
    revenue: { ... }
  }
}
```

### Pagination

```typescript
// Request
GET /api/dashboard/revenue?category_page=2&category_limit=10

// Response
{
  success: true,
  data: {
    categoryRevenue: [...],
    // Client calculates offset manually or use cursor-based pagination
  }
}
```

### Date Filtering

```typescript
// Date range for analytics
GET /api/dashboard/analytics?startDate=2024-01-01&endDate=2024-01-31

// Relative periods for revenue
GET /api/dashboard/revenue?period=7days  // or 30days, 90days, year
```

---

## Related Documentation

- [API Map](./api-map.md) - Full API endpoint listing
- [Architecture Reference](./ARCHITECTURE_REFERENCE.md) - System architecture
- [Security Audit Report](../SECURITY_AUDIT_REPORT_2026-03-05.md) - Security findings
- [Database Schema](../src/db/schema.ts) - Database definitions
