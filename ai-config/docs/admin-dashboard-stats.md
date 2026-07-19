# Dashboard Stats - Admin Documentation

> **Status**: Roadmap - Content to be added
> **Priority**: P4 - Settings & Account

## Quick Facts

- **Component**: `src/components/admin/Dashboard.tsx` (~30KB)
- **API Endpoints**: `/api/dashboard/stats`, `/api/dashboard/revenue`
- **Database Tables**: `bookings`, `patients`, `siteVisits`, etc.
- **Permissions Required**: `dashboard:read`

## What This Page Manages

Dashboard Stats provides overview metrics:

- Booking statistics (total, pending, confirmed, completed)
- Revenue metrics (total, 7 days, 30 days)
- Entity counts (staff, news, services, procedures, patients)
- Recent bookings list
- Today's upcoming appointments
- Bookings by category
- Website visits

---

_Related: [`ai-docs/admin-dashboard-roadmap.md`](admin-dashboard-roadmap.md)_
