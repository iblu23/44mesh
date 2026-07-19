# Bookings Management - Admin Documentation

> **Status**: Roadmap - Content to be added
> **Priority**: P1 - Core business functionality

## Quick Facts

- **Component**: `src/components/admin/BookingManager.tsx` (~40KB)
- **API Endpoints**: `/api/bookings`, `/api/bookings/[id]`, `/api/bookings/[id]/confirm`, `/api/bookings/[id]/cancel`
- **Database Tables**: `bookings`, `patientBookings`, `staffCalendar`, `staffBlockedTimes`
- **Permissions Required**: `bookings:read`, `bookings:write`

## What This Page Manages

Booking Management handles appointment lifecycle:

- View all bookings (patients and regular)
- Filter by status, date, staff, service
- Confirm pending bookings
- Cancel bookings with reason
- View booking details and history
- Manage patient communications

## Data Model

### Core Fields (bookings table)

| Field               | Type         | Description                                       |
| ------------------- | ------------ | ------------------------------------------------- |
| `id`                | serial       | Primary key                                       |
| `booking_reference` | varchar(20)  | Unique reference (e.g., "BK-2026-001")            |
| `customer_name`     | varchar(255) | Customer/patient name                             |
| `customer_email`    | varchar(255) | Contact email                                     |
| `customer_phone`    | varchar(50)  | Contact phone                                     |
| `booking_date`      | date         | Appointment date                                  |
| `booking_time`      | time         | Appointment time                                  |
| `duration_minutes`  | integer      | Duration                                          |
| `status`            | enum         | pending, confirmed, completed, cancelled, no-show |
| `service_id`        | integer      | FK to services                                    |
| `staff_id`          | integer      | FK to staff                                       |
| `amount`            | decimal      | Booking amount                                    |
| `notes`             | text         | Internal notes                                    |
| `source`            | varchar(50)  | Booking source (website, phone, etc.)             |

### Patient Booking Link

| Field        | Type    | Description                         |
| ------------ | ------- | ----------------------------------- |
| `patient_id` | integer | FK to patients (if patient booking) |
| `booking_id` | integer | FK to bookings                      |

## Component Structure

```
BookingManager.tsx
├── BookingFilters
│   ├── DateRangePicker
│   ├── StatusFilter
│   ├── StaffFilter
│   ├── ServiceFilter
│   └── SearchInput
├── BookingTable
│   ├── BookingRow
│   ├── StatusBadge
│   └── ActionsMenu
├── BookingDetailPanel (modal/drawer)
│   ├── CustomerInfo
│   ├── AppointmentDetails
│   ├── StatusTimeline
│   └── CommunicationHistory
├── BookingForm (for manual creation)
└── CalendarView (optional)
```

## User Interactions

### Booking Lifecycle

1. **New**: Created via website form or manually
2. **Pending**: Awaiting confirmation
3. **Confirmed**: Admin confirms → notification sent
4. **Completed**: After appointment occurs
5. **Cancelled**: Cancelled by admin or customer
6. **No-show**: Customer didn't arrive

### Common Actions

- **View**: See full booking details
- **Confirm**: Approve pending booking
- **Reschedule**: Change date/time
- **Cancel**: Cancel with reason
- **Add Note**: Internal comment
- **Export**: Download booking data

## API Patterns

### List Bookings

```
GET /api/bookings?page=1&limit=50&status=pending&start_date=2026-03-01&end_date=2026-03-31
```

### Get Booking

```
GET /api/bookings/[id]?include=patient,staff,service
```

### Create Booking

```
POST /api/bookings
{
  customer_name, customer_email, customer_phone,
  booking_date, booking_time, service_id, staff_id,
  notes
}
```

### Update Status

```
PATCH /api/bookings/[id]
{ status: "confirmed" }
```

## Key Files to Read

| File                                         | Purpose           |
| -------------------------------------------- | ----------------- |
| `src/components/admin/BookingManager.tsx`    | Main component    |
| `src/app/api/bookings/route.ts`              | CRUD API          |
| `src/app/api/bookings/[id]/route.ts`         | Single item API   |
| `src/db/schema.ts` - `bookings` table        | Schema definition |
| `src/db/schema.ts` - `patientBookings` table | Patient link      |

## Common Patterns

- **Reference Format**: BK-YYYY-NNN (auto-increment)
- **Status Transitions**: Pending → Confirmed → Completed
- **Cancellation**: Requires reason, triggers notification
- **Calendar Integration**: Syncs with staff availability

---

_Related: [`ai-docs/admin-dashboard-roadmap.md`](admin-dashboard-roadmap.md)_
