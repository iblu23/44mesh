# Staff Management - Admin Documentation

> **Status**: Roadmap - Content to be added
> **Priority**: P1 - Core business functionality

## Quick Facts

- **Component**: `src/components/admin/StaffManager.tsx` (~60KB)
- **Sub-components**: `StaffCalendarModal.tsx`, `StaffCertificationsManager.tsx`, `StaffSeoFields.tsx`
- **API Endpoints**: `/api/staff`, `/api/staff/[id]`, `/api/staff/[id]/calendar`
- **Database Tables**: `staff`, `specialties`, `staffProcedures`, `staffCalendar`, `staffLocations`, `staffBlockedTimes`, `profilesMedia`
- **Permissions Required**: `staff:read`, `staff:write`

## What This Page Manages

Staff Management enables administrators to manage medical staff profiles including:

- Personal information (name, title, bio, photo)
- Specializations and procedure associations
- Working schedule and availability
- SEO configuration per staff member
- Certifications and credentials
- Location assignments

## Data Model

### Core Fields (staff table)

| Field           | Type         | Description             |
| --------------- | ------------ | ----------------------- |
| `id`            | serial       | Primary key             |
| `name`          | varchar(255) | Full name               |
| `title`         | varchar(255) | Professional title      |
| `slug`          | varchar(255) | URL-friendly identifier |
| `email`         | varchar(255) | Contact email           |
| `phone`         | varchar(50)  | Contact phone           |
| `bio`           | text         | Biography               |
| `photo_url`     | varchar(500) | Profile photo URL       |
| `specialty_id`  | integer      | FK to specialties       |
| `seo_enabled`   | boolean      | SEO indexing enabled    |
| `seo_name`      | varchar(255) | SEO-specific name       |
| `canonical_url` | varchar(500) | Canonical URL override  |
| `display_order` | integer      | Sort order              |

### Related Tables

- `staffProcedures` - Many-to-many with procedures
- `staffCalendar` - Availability schedule
- `staffLocations` - Location assignments
- `staffBlockedTimes` - Blocked time slots
- `profilesMedia` - Additional media assets
- `staffCertifications` - Credentials (via separate table)

## Component Structure

```
StaffManager.tsx
├── StaffForm (inline)
│   ├── PhotoUploader (profilesMedia integration)
│   ├── SpecialtySelector
│   ├── StaffSeoFields
│   │   ├── SeoNameInput
│   │   ├── CanonicalUrlInput
│   │   └── SeoEnabledToggle
│   └── CalendarIntegration
│       └── StaffCalendarModal
├── StaffList (table view)
│   ├── StaffRow
│   ├── BulkActions
│   └── FilterBar
└── CertificationsPanel
    └── StaffCertificationsManager
```

## User Interactions

### CRUD Operations

- **Create**: Add new staff member with profile
- **Read**: List all staff with search/filter
- **Update**: Edit staff details, schedule, SEO
- **Delete**: Soft delete with reassignment prompt

### Schedule Management

- Set weekly availability patterns
- Block specific dates/times
- View calendar conflicts
- Manage vacation/time-off

### SEO Configuration

- Enable/disable per staff member
- Override SEO name for localized content
- Set canonical URLs

## API Patterns

### List Staff

```
GET /api/staff?page=1&limit=20&specialty_id=X&search=Y
```

### Get Staff Member

```
GET /api/staff/[id]?include=procedures,calendar,locations
```

### Create Staff

```
POST /api/staff
{
  name, title, slug, email, phone, bio, photo_url,
  specialty_id, seo_enabled, seo_name, canonical_url
}
```

### Update Schedule

```
PUT /api/staff/[id]/calendar
{
  availability: [...],
  blocked_times: [...]
}
```

## Key Files to Read

| File                                                  | Purpose           |
| ----------------------------------------------------- | ----------------- |
| `src/components/admin/StaffManager.tsx`               | Main component    |
| `src/components/admin/StaffCalendarModal.tsx`         | Calendar UI       |
| `src/components/admin/StaffSeoFields.tsx`             | SEO fields        |
| `src/components/admin/StaffCertificationsManager.tsx` | Certifications    |
| `src/app/api/staff/route.ts`                          | CRUD API          |
| `src/app/api/staff/[id]/route.ts`                     | Single item API   |
| `src/db/schema.ts` - `staff` table                    | Schema definition |

## Common Patterns

- **Slug Generation**: Auto-generate from name, editable
- **Photo Upload**: Via profilesMedia table
- **Soft Delete**: `deleted_at` timestamp
- **Optimistic Updates**: React Query mutation

---

_Related: [`ai-docs/admin-dashboard-roadmap.md`](admin-dashboard-roadmap.md)_
