# Admin Dashboard AI Documentation Roadmap

> Context reduction roadmap for ALIEN admin dashboard - enabling AI agents to work efficiently with specific admin pages without full codebase scanning.

---

## Overview

The ALIEN admin dashboard is a comprehensive management interface with **20 distinct tabs/sections** and **40+ React components**. This roadmap establishes a documentation strategy to enable AI agents to understand and modify specific admin areas with minimal context overhead.

### Documentation Philosophy

- **Context Reduction**: Each admin page doc should enable an AI agent to understand that page's purpose, data, and patterns in <5 minutes
- **Component-First**: Document React components, not just API endpoints
- **Database Clarity**: Explicitly state which tables each admin section manages
- **Pattern Recognition**: Document recurring patterns once, reference repeatedly

---

## Current State

### Existing Documentation

| File                                               | Focus                 | Lines |
| -------------------------------------------------- | --------------------- | ----- |
| [`ai-docs/admin-dashboard.md`](admin-dashboard.md) | Backend API endpoints | 870   |

**Gap**: Frontend components, client-side patterns, and page-specific contexts are not documented.

---

## Admin Dashboard Architecture

### Page Structure

```
AdminDashboard (src/components/admin/AdminDashboard.tsx)
├── Dashboard                    # Overview stats
├── WebAnalyticsDashboard        # Analytics
├── StaffManager                 # Staff management
├── NewsManager                  # News management
├── ImageManager                 # Image management
├── BookingManager               # Booking management
├── ClientMessagesManager        # Contact messages
├── ServiceManager               # Services
├── PriceManagerUnified          # Pricing (unified)
├── ProceduresManager            # Medical procedures
├── PatientsManager              # Patient records
├── PatientContentManager        # Patient content pages
├── LocalSeoManager              # Local SEO (complex)
├── MedievalTravelAdminClient    # Medieval travel
├── GallerySectionsManager       # Gallery sections
├── AdminUsersManager            # Admin users
├── ChatbotManager               # Chatbot config
├── TestimonialsManager          # Testimonials
└── AccountSettings              # User settings
```

### Component Directory Structure

```
src/components/admin/
├── AdminDashboard.tsx           # Main shell (lazy loading)
├── Dashboard.tsx               # Stats overview
├── WebAnalyticsDashboard.tsx   # Analytics UI
├── StaffManager.tsx            # Staff CRUD
├── NewsManager.tsx             # News CRUD
├── NewsEditor/                 # News editing subfolder
│   ├── NewsArticleEditor.tsx
│   ├── BlockEditor.tsx
│   ├── HeadingPlanner.tsx
│   └── ...
├── ImageManager.tsx            # Media management
├── BookingManager.tsx          # Appointment management
├── ClientMessagesManager.tsx   # Contact form submissions
├── ServiceManager.tsx          # Services CRUD
├── PriceManagerUnified.tsx     # Pricing (entry point)
├── PriceManager/               # Pricing subfolder
│   ├── PriceManager.tsx
│   ├── PriceEntryForm.tsx
│   ├── PriceEntryList.tsx
│   └── PriceFilters.tsx
├── ProceduresManager.tsx       # Procedures CRUD
├── ProcedureEditor.tsx         # Procedure editing
├── ProcedurePricingConfigEditor.tsx
├── PatientsManager.tsx         # Patient records
├── PatientContentManager.tsx   # Patient page content
├── LocalSeoManager.tsx          # Local SEO container
├── LocalSeo/                   # Local SEO subfolder
│   ├── LocalSeoManagerContainer.tsx
│   ├── LocationGrid.tsx
│   ├── ContentQualityPanel.tsx
│   ├── GenerationQueuePanel.tsx
│   └── hooks/
├── MedievalTravelAdminClient.tsx
├── GallerySectionsManager.tsx  # Gallery sections
├── AdminUsersManager.tsx       # Admin user management
├── ChatbotManager.tsx          # Chatbot config
├── TestimonialsManager.tsx     # Testimonials
├── AccountSettings.tsx         # User settings
├── AdminLayout.tsx             # Layout shell
└── ... (other shared components)
```

---

## Roadmap: AI Documentation Files

### Phase 1: Foundation (Priority Order)

| #   | Doc File                                                           | Priority | Admin Tab  | Purpose                                 |
| --- | ------------------------------------------------------------------ | -------- | ---------- | --------------------------------------- |
| 1   | [`admin-dashboard-overview.md`](admin-dashboard-overview.md)       | P0       | All        | Master index with data storage mapping  |
| 2   | [`admin-dashboard-components.md`](admin-dashboard-components.md)   | P0       | All        | Component patterns and shared utilities |
| 3   | [`admin-staff-management.md`](admin-staff-management.md)           | P1       | Staff      | Staff CRUD, calendar, certifications    |
| 4   | [`admin-news-management.md`](admin-news-management.md)             | P1       | News       | News CRUD, block editor, SEO            |
| 5   | [`admin-bookings-management.md`](admin-bookings-management.md)     | P1       | Bookings   | Appointments, scheduling                |
| 6   | [`admin-pricing-management.md`](admin-pricing-management.md)       | P1       | Prices     | Price catalog, doctor overrides         |
| 7   | [`admin-procedures-management.md`](admin-procedures-management.md) | P1       | Procedures | Medical procedures, SEO, steps          |
| 8   | [`admin-patients-management.md`](admin-patients-management.md)     | P1       | Patients   | Patient records, communications         |

### Phase 2: Content & SEO

| #   | Doc File                                                     | Priority | Admin Tab       | Purpose                            |
| --- | ------------------------------------------------------------ | -------- | --------------- | ---------------------------------- |
| 9   | [`admin-local-seo.md`](admin-local-seo.md)                   | P2       | Local SEO       | Locations, content quality, schema |
| 10  | [`admin-patient-content.md`](admin-patient-content.md)       | P2       | Patient Content | Patient page content management    |
| 11  | [`admin-image-management.md`](admin-image-management.md)     | P2       | Images          | Media uploads, optimization        |
| 12  | [`admin-gallery-management.md`](admin-gallery-management.md) | P2       | Gallery         | Gallery sections, photos           |

### Phase 3: Secondary Features

| #   | Doc File                                                       | Priority | Admin Tab       | Purpose                  |
| --- | -------------------------------------------------------------- | -------- | --------------- | ------------------------ |
| 13  | [`admin-services-management.md`](admin-services-management.md) | P3       | Services        | Service definitions      |
| 14  | [`admin-chatbot-management.md`](admin-chatbot-management.md)   | P3       | Chatbot         | AI chatbot configuration |
| 15  | [`admin-testimonials.md`](admin-testimonials.md)               | P3       | Testimonials    | Patient testimonials     |
| 16  | [`admin-client-messages.md`](admin-client-messages.md)         | P3       | Messages        | Contact form submissions |
| 17  | [`admin-admin-users.md`](admin-admin-users.md)                 | P3       | Admin Users     | User management, 2FA     |
| 18  | [`admin-analytics.md`](admin-analytics.md)                     | P3       | Analytics       | Web analytics dashboard  |
| 19  | [`admin-medieval-travel.md`](admin-medieval-travel.md)         | P3       | Medieval Travel | Historical travel module |

### Phase 4: Settings & Account

| #   | Doc File                                                 | Priority | Admin Tab | Purpose                      |
| --- | -------------------------------------------------------- | -------- | --------- | ---------------------------- |
| 20  | [`admin-account-settings.md`](admin-account-settings.md) | P4       | Settings  | User profile, security       |
| 22  | [`admin-dashboard-stats.md`](admin-dashboard-stats.md)   | P4       | Dashboard | Stats API, revenue reporting |

---

## Data Storage Mapping

### Core Tables → Admin Pages

| Table                   | Admin Tab(s)      | Key Fields                                                     |
| ----------------------- | ----------------- | -------------------------------------------------------------- |
| `staff`                 | Staff             | name, email, specialty, photo, seo_enabled                     |
| `news`                  | News              | title, slug, content, published_at, locale                     |
| `services`              | Services          | name, description, icon, order                                 |
| `procedures`            | Procedures        | name, slug, category, seo_metadata                             |
| `procedureCategories`   | Procedures        | name, slug, parent_id                                          |
| `procedureSteps`        | Procedures        | procedure_id, step_number, content                             |
| `bookings`              | Bookings          | booking_reference, customer_name, booking_date, status, amount |
| `patients`              | Patients          | name, email, phone, bookings, communications                   |
| `patientBookings`       | Bookings/Patients | patient_id, booking_id, status                                 |
| `contactMessages`       | Client Messages   | name, email, message, status, created_at                       |
| `testimonials`          | Testimonials      | patient_name, content, rating, approved                        |
| `images`                | Images            | url, alt, width, height, uploaded_at                           |
| `gallerySections`       | Gallery           | title, order, photos                                           |
| `profilesMedia`         | Staff             | staff_id, media_url, type                                      |
| `specialties`           | Staff             | name, slug                                                     |
| `priceCatalogEntries`   | Prices            | procedure_id, base_price, currency                             |
| `doctorProcedurePrices` | Prices            | doctor_id, procedure_id, custom_price                          |
| `contentTranslations`   | Multiple          | entity_type, entity_id, locale, field, value                   |
| `locations`             | Local SEO         | name, slug, country, region, coordinates                       |
| `contentLocations`      | Local SEO         | entity_type, entity_id, location_id                            |
| `locationFaqs`          | Local SEO         | location_id, question, answer                                  |
| `patientContent`        | Patient Content   | slug, title, content, locale                                   |
| `chatbotConversations`  | Chatbot           | session_id, messages, created_at                               |
| `siteVisits`            | Analytics         | visitor_id, session_data, events                               |
| `adminUsers`            | Admin Users       | email, role, mfa_enabled                                       |
| `authSessions`          | Admin Users       | user_id, token, expires_at                                     |

### API Endpoints → Admin Pages

| Endpoint                   | Admin Tab        |
| -------------------------- | ---------------- |
| `/api/dashboard/stats`     | Dashboard        |
| `/api/dashboard/analytics` | Analytics        |
| `/api/dashboard/revenue`   | Dashboard        |
| `/api/staff`               | Staff            |
| `/api/news`                | News             |
| `/api/services`            | Services         |
| `/api/procedures`          | Procedures       |
| `/api/bookings`            | Bookings         |
| `/api/patients`            | Patients         |
| `/api/contact`             | Client Messages  |
| `/api/testimonials`        | Testimonials     |
| `/api/images`              | Images           |
| `/api/gallery-sections`    | Gallery          |
| `/api/price-catalog`       | Prices           |
| `/api/price-management`    | Prices           |
| `/api/locations`           | Local SEO        |
| `/api/content-locations`   | Local SEO        |
| `/api/patient-content`     | Patient Content  |
| `/api/chatbot`             | Chatbot          |
| `/api/admin`               | Admin Users      |
| `/api/auth/*`              | Account Settings |

---

## Documentation Template

Each admin page document should follow this structure:

```markdown
# [Page Name] - Admin Documentation

## Quick Facts

- **Component**: `src/components/admin/[ComponentName].tsx`
- **API Endpoints**: `/api/[resource]`
- **Database Tables**: `[table1]`, `[table2]`
- **Permissions Required**: `[role/permission]`

## What This Page Manages

[Brief description of the admin page's purpose]

## Data Model

### Key Fields

| Field | Type | Description |
| ----- | ---- | ----------- |
| ...   | ...  | ...         |

## Component Structure

[Overview of key sub-components and their responsibilities]

## User Interactions

[List of key user actions and their outcomes]

## API Patterns

[Common API patterns used on this page]

## Related Files

- [Component]: `src/components/admin/[Component].tsx`
- [API]: `src/app/api/[resource]/route.ts`
- [Schema]: `src/db/schema.ts` - `[Table]`
```

---

## Context Reduction Targets

| Metric                                    | Current | Target |
| ----------------------------------------- | ------- | ------ |
| Files to read for a single admin page fix | 40+     | <5     |
| Time to understand a new admin page       | 30+ min | <5 min |
| Documentation coverage                    | 5%      | 100%   |

---

## Next Steps

1. **Create `admin-dashboard-overview.md`** - Master index with data mapping
2. **Create `admin-dashboard-components.md`** - Shared patterns and utilities
3. **Create Phase 1 docs** (8 files) - Core business functionality
4. **Create Phase 2-4 docs** - Remaining admin pages

---

_Last updated: 2026-03-17_
_Related: [`ai-docs/admin-dashboard.md`](admin-dashboard.md) - Backend API reference_
