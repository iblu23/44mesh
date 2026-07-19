# Patients Management - Admin Documentation

> **Status**: Roadmap - Content to be added
> **Priority**: P1 - Core business functionality

## Quick Facts

- **Component**: `src/components/admin/PatientsManager.tsx` (~68KB)
- **API Endpoints**: `/api/patients`, `/api/patients/[id]`, `/api/patients/[id]/bookings`, `/api/patients/[id]/communications`
- **Database Tables**: `patients`, `patientBookings`, `patientCommunications`
- **Permissions Required**: `patients:read`, `patients:write`
- **Security Note**: This component loads with `ssr: false` - client-side only

## What This Page Manages

Patients Management handles patient records:

- Patient personal information
- Booking history
- Communication history
- Notes and documents

⚠️ **GDPR Sensitive**: This section handles PII - all actions are audited.

## Data Model

### Patients Table

| Field               | Type         | Description                        |
| ------------------- | ------------ | ---------------------------------- |
| `id`                | serial       | Primary key                        |
| `first_name`        | varchar(100) | First name                         |
| `last_name`         | varchar(100) | Last name                          |
| `email`             | varchar(255) | Email (unique)                     |
| `phone`             | varchar(50)  | Phone number                       |
| `date_of_birth`     | date         | DOB                                |
| `gender`            | varchar(20)  | Gender                             |
| `address`           | text         | Full address                       |
| `postal_code`       | varchar(20)  | Postal code                        |
| `city`              | varchar(100) | City                               |
| `country`           | varchar(100) | Country                            |
| `pesel`             | varchar(11)  | Polish national ID (if applicable) |
| `insurance_number`  | varchar(50)  | Insurance ID                       |
| `emergency_contact` | text         | Emergency contact info             |
| `medical_notes`     | text         | Confidential medical notes         |
| `created_at`        | timestamp    | Record created                     |
| `updated_at`        | timestamp    | Last update                        |
| `deleted_at`        | timestamp    | Soft delete                        |

### Patient Bookings

| Field        | Type    | Description                              |
| ------------ | ------- | ---------------------------------------- |
| `id`         | serial  | Primary key                              |
| `patient_id` | integer | FK to patients                           |
| `booking_id` | integer | FK to bookings                           |
| `status`     | enum    | pending, confirmed, completed, cancelled |

### Patient Communications

| Field        | Type         | Description             |
| ------------ | ------------ | ----------------------- |
| `id`         | serial       | Primary key             |
| `patient_id` | integer      | FK to patients          |
| `type`       | enum         | email, sms, phone, note |
| `direction`  | enum         | inbound, outbound       |
| `subject`    | varchar(255) | Subject line            |
| `content`    | text         | Message content         |
| `sent_at`    | timestamp    | When sent/received      |
| `created_by` | integer      | FK to adminUsers        |

## Component Structure

```
PatientsManager.tsx
├── PatientFilters
│   ├── SearchInput (name, email, phone)
│   ├── DateRangeFilter
│   └── ExportButton
├── PatientTable
│   ├── PatientRow
│   ├── StatusBadge
│   └── QuickActions
├── PatientDetailPanel (drawer/modal)
│   ├── PatientInfo
│   │   ├── PersonalDetails
│   │   ├── ContactInfo
│   │   └── MedicalInfo
│   ├── BookingHistory
│   │   ├── BookingList
│   │   └── BookingTimeline
│   ├── CommunicationHistory
│   │   ├── CommList
│   │   └── AddNoteForm
│   └── Documents
│       └── FileList
├── PatientForm (create/edit)
│   ├── BasicInfoSection
│   ├── ContactSection
│   └── MedicalSection
└── GDPRExport
```

## User Interactions

### Patient Records

- **Create**: Add new patient manually
- **Search**: Find by name, email, phone
- **View**: See full patient profile
- **Edit**: Update patient information
- **Soft Delete**: Archive (GDPR-compliant)

### History Tracking

- **View Bookings**: All appointments
- **View Communications**: Email, SMS, notes
- **Add Note**: Internal communication log
- **Audit Trail**: Who changed what

### GDPR Compliance

- **Data Export**: Patient can request their data
- **Delete**: Right to be forgotten (with constraints)
- **Access**: View all data stored

## API Patterns

### List Patients

```
GET /api/patients?search=john&page=1&limit=20
```

### Get Patient

```
GET /api/patients/[id]?include=bookings,communications
```

### Create Patient

```
POST /api/patients
{
  first_name, last_name, email, phone,
  date_of_birth, address
}
```

### Add Communication

```
POST /api/patients/[id]/communications
{
  type: "note", subject: "Follow-up",
  content: "Patient called regarding..."
}
```

## Key Files to Read

| File                                                | Purpose                |
| --------------------------------------------------- | ---------------------- |
| `src/components/admin/PatientsManager.tsx`          | Main component (~68KB) |
| `src/app/api/patients/route.ts`                     | CRUD API               |
| `src/app/api/patients/[id]/route.ts`                | Single patient API     |
| `src/app/api/patients/[id]/communications/route.ts` | Communications         |
| `src/db/schema.ts` - `patients`                     | Schema definition      |
| `src/db/schema.ts` - `patientCommunications`        | Communications         |

## Security Considerations

- **Audit Logging**: All access logged to `auth_audit_log`
- **PII Redaction**: Logs sanitize sensitive fields
- **Access Control**: Role-based permissions required
- **Data Minimization**: Only collect necessary data

---

_Related: [`ai-docs/admin-dashboard-roadmap.md`](admin-dashboard-roadmap.md)_
