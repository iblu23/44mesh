# Phase 8B — Medical Content & Business Data: Technical Migration Plan

**Created:** 2026-06-26 | **Status:** Planning | **Author:** 31-System Mesh (Senior Architect mode)

---

## Objective

Decouple all clinic-specific medical and business content from the application source code and transition it into the centralized PostgreSQL database. Enable zero-hardcoding, dynamic admin CRUD without code deployments, and multi-tenancy scalability.

**Phase 8A** decoupled branding/identity (clinic name, contact, social, theme). **Phase 8B** decouples the remaining medical and business content: staff profiles, procedure definitions, FAQs, testimonials, logistics, and international patient data.

---

## Table of Contents

1. [Current State Assessment](#1-current-state-assessment)
2. [Data Mapping & Schema Design](#2-data-mapping--schema-design)
3. [Migration Workflow](#3-migration-workflow)
4. [Implementation Roadmap](#4-implementation-roadmap)
5. [Validation & Acceptance Testing](#5-validation--acceptance-testing)
6. [Risk Mitigation](#6-risk-mitigation)
7. [Estimated Timeline](#7-estimated-timeline)
8. [21-Mesh Task Summary](#8-21-mesh-task-summary)

---

## 1. Current State Assessment

### 1.1 What Already Exists (DB Infrastructure Ready)

The platform has substantial database infrastructure already built for medical content:

| DB Table | Location in Schema | Status | Tenant-Scoped |
|---|---|---|---|
| `staff` | `src/db/schema.ts:143-189` | Complete | Yes (`tenantId`) |
| `procedures` | `src/db/schema.ts:250-316` | Complete | Yes (`tenantId`) |
| `procedureCategories` | `src/db/schema.ts:401-418` | Complete | No (shared) |
| `procedureSteps` | `src/db/schema.ts:421-465` | Complete | No (FK to procedures) |
| `staffProcedures` (junction) | `src/db/schema.ts:685-710` | Complete | No (FK) |
| `procedureSeoMetadata` | `src/db/schema.ts:319-346` | Complete | No (FK) |
| `procedureSlugRedirects` | `src/db/schema.ts:349-368` | Complete | No (FK) |
| `services` | `src/db/schema.ts:225-247` | Complete | Yes (`tenantId`) |
| `testimonials` | `src/db/schema.ts:1153-1179` | Complete | Yes (`tenantId`) |
| `locations` | `src/db/schema.ts:2040-2081` | Complete | No (shared) |
| `locationFaqs` | `src/db/schema.ts:2158-2194` | Complete | No (FK to locations) |
| `contentTranslations` | `src/db/schema.ts:1423+` | Complete | No (entity-scoped) |
| `contentLocations` (junction) | `src/db/schema.ts:2084-2119` | Complete | No (FK) |
| `locationTestimonials` | `src/db/schema.ts:2230+` | Complete | No (FK) |

**Repositories already exist:**
- `src/server/repositories/staff.repository.ts` — full CRUD with tenant scoping
- `src/server/repositories/procedures.repository.ts` — 1996 lines, full CRUD
- `src/server/repositories/testimonials.repository.ts` — tenant-scoped CRUD via `createTenantScopedRepository`

### 1.2 What's Hardcoded (The Gaps)

Three major hardcoded data sources persist alongside the DB infrastructure:

---

**Gap A — `DOCTORS` and `PROCEDURES` arrays in `seoConfig.ts`**

File: `src/features/seo/services/seoConfig.ts:214-684`

- `DOCTORS: DoctorProfile[]` — 11 hardcoded doctor profiles (lines 214-330)
  - Fields: id, name, title, slug, medicalSpecialty[], description, education, affiliations[], yearsOfExperience, medicalLicense, image, externalUrl, languages[]
  - **71 files** reference `DOCTORS` directly

- `PROCEDURES: ProcedureDefinition[]` — 20+ hardcoded procedure definitions (lines 334-684)
  - Fields: id, slug, name, nameEn, category, subcategory, description, bodyLocation, preparation, followUp, risks[], expectedResults, keywords[], image, faqs[]
  - FAQs are embedded inline (`{ question, answer }[]`)
  - **518 matches** across 74 files reference `PROCEDURES`

---

**Gap B — `staffData.ts` (Legacy/Demo Data)**

File: `src/data/staffData.ts:1-225`

- `staffData: StaffMember[]` — 6 hardcoded staff members with a different interface than the DB schema
  - Fields: id (string), name, title, specialty, specialties[], bio, image, qualifications[], certifications[], experience, languages[], availableDays[], email, phone
  - Includes helper functions: `getStaffMemberById`, `getStaffBySpecialty`, `getAvailableStaff`, `getStaffByLanguage`, `searchStaff`, `getSeniorStaff`, `sortStaffByExperience`
  - **No imports found** — appears to be dead code, but must be verified and removed

---

**Gap C — `internationalData.ts` (Medical Tourism Content)**

File: `src/components/international/internationalData.ts:1-515`

- `CLINIC_INFO` — hardcoded clinic metadata (lines 30-49)
  - Airport name, distance, transfer time, alternate airport, languages, founder, founder title, founder experience, certifications[]
- `PROCEDURES: ProcedureRecoveryInfo[]` — 6 procedures with (lines 51-244)
  - Multi-currency price ranges (PLN, EUR, GBP, USD), recovery days, stay recommended days, healing phases[]
- `TRAVEL_LOGISTICS` — hardcoded travel data (lines 246-324)
  - Distances from Berlin/Goleniow, visa info, currency, timezone
  - Flight routes with airlines, frequency, duration
  - Accommodation: recovery suites, partner hotels, companion accommodation
  - Best seasons for travel
- `PACKING_CHECKLIST` — static checklist (lines 326-355)
- `PILLAR_FAQS: FAQItem[]` — 10 general international FAQs (lines 357-398)
- `GERMANY_FAQS`, `UK_FAQS`, `USA_FAQS` — country-specific FAQs (lines 400-468)
- `COUNTRY_CONFIG` — country metadata with FAQ references (lines 472-514)
- **7 files** import from this module

---

**Gap D — Missing DB Tables**

No DB tables exist for:
- `procedure_faqs` — procedure-specific FAQs (currently embedded in `PROCEDURES` array)
- `airports` — airport data (currently in `TenantConfig.business.airports` and `CLINIC_INFO`)
- `travel_logistics` — flights, accommodation, seasons (currently in `TRAVEL_LOGISTICS`)
- `clinic_metadata` — founder info, certifications (currently in `CLINIC_INFO`)

---

## 2. Data Mapping & Schema Design

### 2.1 Entity Relationship Overview

```
┌─────────────┐     ┌──────────────────┐     ┌───────────────────┐
│   tenants   │────<│      staff       │────<│  staff_procedures │
│             │     │  (existing)      │     │  (existing)       │
│             │     └──────────────────┘     └───────┬───────────┘
│             │                                      │
│             │     ┌──────────────────┐             │
│             │────<│   procedures     │<────────────┘
│             │     │  (existing)      │
│             │     └──────┬───────────┘
│             │            │
│             │     ┌──────┴───────────┐     ┌───────────────────┐
│             │     │ procedure_faqs   │     │ procedure_seo_    │
│             │     │   (NEW)          │     │ metadata (exist)  │
│             │     └──────────────────┘     └───────────────────┘
│             │
│             │     ┌──────────────────┐     ┌───────────────────┐
│             │────<│  testimonials    │     │ procedure_        │
│             │     │  (existing)      │     │ categories (exist)│
│             │     └──────────────────┘     └───────────────────┘
│             │
│             │     ┌──────────────────┐     ┌───────────────────┐
│             │────<│  clinic_metadata │     │    airports       │
│             │     │   (NEW)          │     │    (NEW)          │
│             │     └──────────────────┘     └─────────┬─────────┘
│             │                                        │
│             │     ┌──────────────────┐               │
│             │────<│ travel_logistics │<──────────────┘
│             │     │   (NEW)          │
│             │     └──────────────────┘
│             │
│             │     ┌──────────────────┐
│             │────<│   faqs           │
│             │     │   (NEW)          │
└─────────────┘     └──────────────────┘
```

### 2.2 New Tables

#### 2.2.1 `procedure_faqs` — Procedure-Specific FAQs

```sql
CREATE TABLE IF NOT EXISTS procedure_faqs (
    id SERIAL PRIMARY KEY,
    procedure_id INTEGER NOT NULL REFERENCES procedures(id) ON DELETE CASCADE,
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE DEFAULT '550e8400-e29b-41d4-a716-446655440000',
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    question_en TEXT,
    answer_en TEXT,
    question_de TEXT,
    answer_de TEXT,
    category TEXT DEFAULT 'general',
    order_index INTEGER NOT NULL DEFAULT 0,
    is_published INTEGER NOT NULL DEFAULT 1,
    speakable_text TEXT,
    keywords JSON,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS procedure_faqs_procedure_idx ON procedure_faqs(procedure_id);
CREATE INDEX IF NOT EXISTS procedure_faqs_tenant_idx ON procedure_faqs(tenant_id);
CREATE INDEX IF NOT EXISTS procedure_faqs_published_idx ON procedure_faqs(is_published);
CREATE INDEX IF NOT EXISTS procedure_faqs_order_idx ON procedure_faqs(order_index);
```

#### 2.2.2 `faqs` — General / International FAQs

```sql
CREATE TABLE IF NOT EXISTS faqs (
    id SERIAL PRIMARY KEY,
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE DEFAULT '550e8400-e29b-41d4-a716-446655440000',
    scope TEXT NOT NULL DEFAULT 'general',
    -- 'general', 'international_pillar', 'country_de', 'country_gb', 'country_us', 'pricing', 'consultation'
    country_code TEXT,
    -- NULL for general; 'de', 'gb', 'us' for country-specific
    question TEXT NOT NULL,
    answer TEXT NOT NULL,
    question_en TEXT,
    answer_en TEXT,
    question_de TEXT,
    answer_de TEXT,
    question_pl TEXT,
    answer_pl TEXT,
    category TEXT DEFAULT 'general',
    order_index INTEGER NOT NULL DEFAULT 0,
    is_published INTEGER NOT NULL DEFAULT 1,
    speakable_text TEXT,
    keywords JSON,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS faqs_tenant_idx ON faqs(tenant_id);
CREATE INDEX IF NOT EXISTS faqs_scope_idx ON faqs(scope);
CREATE INDEX IF NOT EXISTS faqs_country_idx ON faqs(country_code);
CREATE INDEX IF NOT EXISTS faqs_published_idx ON faqs(is_published);
CREATE INDEX IF NOT EXISTS faqs_order_idx ON faqs(order_index);
```

#### 2.2.3 `airports` — Airport / Travel Hub Data

```sql
CREATE TABLE IF NOT EXISTS airports (
    id SERIAL PRIMARY KEY,
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE DEFAULT '550e8400-e29b-41d4-a716-446655440000',
    code TEXT NOT NULL,
    -- IATA code: 'SZZ', 'BER'
    name TEXT NOT NULL,
    city TEXT,
    country TEXT,
    country_code TEXT,
    distance_km INTEGER,
    transfer_minutes INTEGER,
    is_primary INTEGER NOT NULL DEFAULT 0,
    -- 1 = nearest/primary, 0 = alternate
    order_index INTEGER NOT NULL DEFAULT 0,
    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX IF NOT EXISTS airports_tenant_code_idx ON airports(tenant_id, code);
CREATE INDEX IF NOT EXISTS airports_tenant_idx ON airports(tenant_id);
CREATE INDEX IF NOT EXISTS airports_primary_idx ON airports(is_primary);
```

#### 2.2.4 `travel_logistics` — Flights, Accommodation, Seasons

```sql
CREATE TABLE IF NOT EXISTS travel_logistics (
    id SERIAL PRIMARY KEY,
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE DEFAULT '550e8400-e29b-41d4-a716-446655440000',
    airport_id INTEGER REFERENCES airports(id) ON DELETE SET NULL,

    -- Type of logistics entry
    entry_type TEXT NOT NULL,
    -- 'flight_route', 'accommodation', 'best_season', 'packing_checklist', 'ground_transport'

    -- Generic key-value content (flexible for different entry types)
    title TEXT,
    description TEXT,
    data JSON NOT NULL DEFAULT '{}',
    -- Flights: { route, airlines[], frequency, duration }
    -- Accommodation: { type, name, stars, distanceKm, pricePerNightEUR: [min, max], description }
    -- Seasons: { months, label, reason }
    -- Packing: { category, items[] }
    -- Ground transport: { from, to, distance, drive, train }

    currency TEXT,
    -- For price-bearing entries
    order_index INTEGER NOT NULL DEFAULT 0,
    is_active INTEGER NOT NULL DEFAULT 1,

    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS travel_logistics_tenant_idx ON travel_logistics(tenant_id);
CREATE INDEX IF NOT EXISTS travel_logistics_type_idx ON travel_logistics(entry_type);
CREATE INDEX IF NOT EXISTS travel_logistics_airport_idx ON travel_logistics(airport_id);
CREATE INDEX IF NOT EXISTS travel_logistics_active_idx ON travel_logistics(is_active);
```

#### 2.2.5 `clinic_metadata` — Founder, Certifications, Languages

```sql
CREATE TABLE IF NOT EXISTS clinic_metadata (
    id SERIAL PRIMARY KEY,
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE DEFAULT '550e8400-e29b-41d4-a716-446655440000',

    -- Key-value structure for flexible clinic metadata
    meta_key TEXT NOT NULL,
    -- 'founder_name', 'founder_title', 'founder_experience',
    -- 'certifications', 'languages_spoken', 'visa_free_eu',
    -- 'currency', 'timezone', 'packing_checklist'
    meta_value JSON NOT NULL DEFAULT '{}',
    -- String, array, or object depending on key

    -- Optional i18n overlays
    value_en JSON,
    value_de JSON,
    value_pl JSON,

    is_active INTEGER NOT NULL DEFAULT 1,
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX IF NOT EXISTS clinic_metadata_tenant_key_idx ON clinic_metadata(tenant_id, meta_key);
CREATE INDEX IF NOT EXISTS clinic_metadata_tenant_idx ON clinic_metadata(tenant_id);
```

### 2.3 Existing Tables — Field Gap Analysis

#### `staff` table — Already comprehensive

The existing `staff` table at `src/db/schema.ts:143-189` already has:
- `name`, `title`, `specialization`, `specialties`, `bio`, `imageUrl`, `email`, `phone`
- `topSkills`, `achievements`, `patientStyle`, `groupsClubs`, `bestProcedures`
- `totalSurgeries`, `happyPatientsPercent`
- `isActive`, `isDoctor`, `consultationStatus`, `consultationDurationMinutes`
- `orderIndex`, `slug`
- Full SEO fields: `seoTitle`, `seoDescription`, `seoKeywords`, `canonicalUrl`, `ogTitle`, `ogDescription`, `ogImageUrl`, `ogImageAlt`, `imageAlt`, `seoScore`, `seoData`

**Missing fields from hardcoded `DOCTORS` array:**
- `education` (text) — present in `DoctorProfile` but not in `staff` table
- `affiliations` (text[]) — present in `DoctorProfile` but not in `staff` table
- `yearsOfExperience` (integer) — present in `DoctorProfile` but not in `staff` table
- `medicalLicense` (text) — present in `DoctorProfile` but not in `staff` table
- `externalUrl` (text) — present in `DoctorProfile` but not in `staff` table
- `languages` (text[]) — present in `DoctorProfile` but not in `staff` table

**Migration ALTER (idempotent, guarded):**

```sql
ALTER TABLE staff ADD COLUMN IF NOT EXISTS education TEXT;
ALTER TABLE staff ADD COLUMN IF NOT EXISTS affiliations TEXT;
ALTER TABLE staff ADD COLUMN IF NOT EXISTS years_of_experience INTEGER;
ALTER TABLE staff ADD COLUMN IF NOT EXISTS medical_license TEXT;
ALTER TABLE staff ADD COLUMN IF NOT EXISTS external_url TEXT;
ALTER TABLE staff ADD COLUMN IF NOT EXISTS languages TEXT;
-- languages stored as comma-separated text; use text[] if preferred
```

#### `procedures` table — Already comprehensive

The existing `procedures` table at `src/db/schema.ts:250-316` has:
- `name`, `slug`, `description`, `detailedDescription`, `category`, `subcategory`, `categoryId`
- `requirements`, `preparations`, `contraindications`, `adverseEvents`
- `serviceId`, `duration`, `durationMinutes`, `recoveryTime`, `results`
- `price`, `priceRange`, `priceText`, `pricingConfig`
- `imageUrl`, `beforeAfterImages`, `isActive`, `isFeatured`, `orderIndex`
- `staffIds` (JSON), full SEO fields, `schemaMarkup`, `isArchived`
- `medicallyReviewedBy`, `medicallyReviewedAt`, `lastUpdatedAt`, `citations`

**Missing fields from hardcoded `PROCEDURES` array:**
- `nameEn` (text) — English name, present in `ProcedureDefinition` but not in table
- `bodyLocation` (text) — present in `ProcedureDefinition` but not in table
- `expectedResults` (text) — present as `results` in DB (already mapped)
- `keywords` (text[]) — present as `seoKeywords` in DB (already mapped, different format)

**Migration ALTER (idempotent, guarded):**

```sql
ALTER TABLE procedures ADD COLUMN IF NOT EXISTS name_en TEXT;
ALTER TABLE procedures ADD COLUMN IF NOT EXISTS body_location TEXT;
```

#### `testimonials` table — Already complete

The existing `testimonials` table at `src/db/schema.ts:1153-1179` has:
- `author`, `content`, `rating`, `procedureName`, `doctorName`, `reviewDate`
- `source`, `externalId`, `isVisible`, `orderIndex`

**Missing fields from hardcoded data:**
- `patientLocation` (text) — used in location pages
- `travelDistanceKm` (integer) — used in location testimonials
- `publishedAt` (timestamp) — used in schema markup

**Migration ALTER (idempotent, guarded):**

```sql
ALTER TABLE testimonials ADD COLUMN IF NOT EXISTS patient_location TEXT;
ALTER TABLE testimonials ADD COLUMN IF NOT EXISTS travel_distance_km INTEGER;
ALTER TABLE testimonials ADD COLUMN IF NOT EXISTS published_at TIMESTAMP;
```

### 2.4 Drizzle Schema Additions

Add to `src/db/schema.ts`:

```typescript
// Procedure FAQs Table
export const procedureFaqs = pgTable('procedure_faqs', {
    id: serial('id').primaryKey(),
    procedureId: integer('procedure_id').references(() => procedures.id, { onDelete: 'cascade' }).notNull(),
    tenantId: uuid('tenant_id').references(() => tenants.id, { onDelete: 'cascade' }).notNull().default('550e8400-e29b-41d4-a716-446655440000'),
    question: text('question').notNull(),
    answer: text('answer').notNull(),
    questionEn: text('question_en'),
    answerEn: text('answer_en'),
    questionDe: text('question_de'),
    answerDe: text('answer_de'),
    category: text('category').default('general'),
    orderIndex: integer('order_index').default(0).notNull(),
    isPublished: integer('is_published').default(1).notNull(),
    speakableText: text('speakable_text'),
    keywords: json('keywords'),
    createdAt: timestamp('created_at').defaultNow().notNull(),
    updatedAt: timestamp('updated_at').defaultNow().notNull(),
}, (table) => ({
    procedureIdx: index('procedure_faqs_procedure_idx').on(table.procedureId),
    tenantIdx: index('procedure_faqs_tenant_idx').on(table.tenantId),
    publishedIdx: index('procedure_faqs_published_idx').on(table.isPublished),
}));

// General FAQs Table
export const faqs = pgTable('faqs', {
    id: serial('id').primaryKey(),
    tenantId: uuid('tenant_id').references(() => tenants.id, { onDelete: 'cascade' }).notNull().default('550e8400-e29b-41d4-a716-446655440000'),
    scope: text('scope').notNull().default('general'),
    countryCode: text('country_code'),
    question: text('question').notNull(),
    answer: text('answer').notNull(),
    questionEn: text('question_en'),
    answerEn: text('answer_en'),
    questionDe: text('question_de'),
    answerDe: text('answer_de'),
    questionPl: text('question_pl'),
    answerPl: text('answer_pl'),
    category: text('category').default('general'),
    orderIndex: integer('order_index').default(0).notNull(),
    isPublished: integer('is_published').default(1).notNull(),
    speakableText: text('speakable_text'),
    keywords: json('keywords'),
    createdAt: timestamp('created_at').defaultNow().notNull(),
    updatedAt: timestamp('updated_at').defaultNow().notNull(),
}, (table) => ({
    tenantIdx: index('faqs_tenant_idx').on(table.tenantId),
    scopeIdx: index('faqs_scope_idx').on(table.scope),
    countryIdx: index('faqs_country_idx').on(table.countryCode),
    publishedIdx: index('faqs_published_idx').on(table.isPublished),
}));

// Airports Table
export const airports = pgTable('airports', {
    id: serial('id').primaryKey(),
    tenantId: uuid('tenant_id').references(() => tenants.id, { onDelete: 'cascade' }).notNull().default('550e8400-e29b-41d4-a716-446655440000'),
    code: text('code').notNull(),
    name: text('name').notNull(),
    city: text('city'),
    country: text('country'),
    countryCode: text('country_code'),
    distanceKm: integer('distance_km'),
    transferMinutes: integer('transfer_minutes'),
    isPrimary: integer('is_primary').default(0).notNull(),
    orderIndex: integer('order_index').default(0).notNull(),
    isActive: integer('is_active').default(1).notNull(),
    createdAt: timestamp('created_at').defaultNow().notNull(),
    updatedAt: timestamp('updated_at').defaultNow().notNull(),
}, (table) => ({
    tenantCodeIdx: uniqueIndex('airports_tenant_code_idx').on(table.tenantId, table.code),
    tenantIdx: index('airports_tenant_idx').on(table.tenantId),
    primaryIdx: index('airports_primary_idx').on(table.isPrimary),
}));

// Travel Logistics Table
export const travelLogistics = pgTable('travel_logistics', {
    id: serial('id').primaryKey(),
    tenantId: uuid('tenant_id').references(() => tenants.id, { onDelete: 'cascade' }).notNull().default('550e8400-e29b-41d4-a716-446655440000'),
    airportId: integer('airport_id').references(() => airports.id, { onDelete: 'set null' }),
    entryType: text('entry_type').notNull(),
    title: text('title'),
    description: text('description'),
    data: json('data').notNull().default({}),
    currency: text('currency'),
    orderIndex: integer('order_index').default(0).notNull(),
    isActive: integer('is_active').default(1).notNull(),
    createdAt: timestamp('created_at').defaultNow().notNull(),
    updatedAt: timestamp('updated_at').defaultNow().notNull(),
}, (table) => ({
    tenantIdx: index('travel_logistics_tenant_idx').on(table.tenantId),
    typeIdx: index('travel_logistics_type_idx').on(table.entryType),
    airportIdx: index('travel_logistics_airport_idx').on(table.airportId),
    activeIdx: index('travel_logistics_active_idx').on(table.isActive),
}));

// Clinic Metadata Table
export const clinicMetadata = pgTable('clinic_metadata', {
    id: serial('id').primaryKey(),
    tenantId: uuid('tenant_id').references(() => tenants.id, { onDelete: 'cascade' }).notNull().default('550e8400-e29b-41d4-a716-446655440000'),
    metaKey: text('meta_key').notNull(),
    metaValue: json('meta_value').notNull().default({}),
    valueEn: json('value_en'),
    valueDe: json('value_de'),
    valuePl: json('value_pl'),
    isActive: integer('is_active').default(1).notNull(),
    createdAt: timestamp('created_at').defaultNow().notNull(),
    updatedAt: timestamp('updated_at').defaultNow().notNull(),
}, (table) => ({
    tenantKeyIdx: uniqueIndex('clinic_metadata_tenant_key_idx').on(table.tenantId, table.metaKey),
    tenantIdx: index('clinic_metadata_tenant_idx').on(table.tenantId),
}));
```

### 2.5 Field Mapping — Hardcoded → DB

#### DOCTORS array → `staff` table

| Hardcoded Field (`DoctorProfile`) | DB Column (`staff`) | Transform |
|---|---|---|
| `id` (string, e.g. 'artur-sliwinski') | `id` (serial) | Auto-increment; map old string IDs via `slug` |
| `name` | `name` | Direct |
| `title` | `title` | Direct |
| `slug` | `slug` | Direct |
| `medicalSpecialty[]` | `specialties` (text) | Join with comma |
| `description` | `bio` | Direct |
| `education` | `education` (NEW) | Direct |
| `affiliations[]` | `affiliations` (NEW, text) | Join with comma |
| `yearsOfExperience` | `yearsOfExperience` (NEW) | Direct |
| `medicalLicense` | `medicalLicense` (NEW) | Direct |
| `image` | `imageUrl` | Direct |
| `externalUrl` | `externalUrl` (NEW) | Direct |
| `languages[]` | `languages` (NEW, text) | Join with comma |
| — | `isDoctor` | Set to 1 for all DOCTORS entries |
| — | `isActive` | Set to 1 |
| — | `tenantId` | Set to current tenant UUID |

#### PROCEDURES array → `procedures` + `procedure_faqs` tables

| Hardcoded Field (`ProcedureDefinition`) | DB Column | Transform |
|---|---|---|
| `id` (string) | `id` (serial) | Auto-increment; map via `slug` |
| `slug` | `slug` | Direct |
| `name` | `name` | Direct |
| `nameEn` | `nameEn` (NEW) | Direct |
| `category` | `category` | Direct |
| `subcategory` | `subcategory` | Direct |
| `description` | `description` | Direct |
| `bodyLocation` | `bodyLocation` (NEW) | Direct |
| `preparation` | `preparations` | Direct (note: plural in DB) |
| `followUp` | `recoveryTime` | Direct |
| `risks[]` | `contraindications` | Join with newline |
| `expectedResults` | `results` | Direct |
| `keywords[]` | `seoKeywords` | Join with comma |
| `image` | `imageUrl` | Direct |
| `faqs[]` | → `procedure_faqs` table | One row per FAQ item |
| — | `isActive` | Set to 1 |
| — | `tenantId` | Set to current tenant UUID |

#### `internationalData.ts` → New tables

| Hardcoded Export | Target Table | Transform |
|---|---|---|
| `CLINIC_INFO.airport` | `airports` | One row, `isPrimary=1` |
| `CLINIC_INFO.alternateAirport` | `airports` | One row, `isPrimary=0` |
| `CLINIC_INFO.founder` | `clinic_metadata` | `meta_key='founder_name'` |
| `CLINIC_INFO.founderTitle` | `clinic_metadata` | `meta_key='founder_title'` |
| `CLINIC_INFO.founderExperience` | `clinic_metadata` | `meta_key='founder_experience'` |
| `CLINIC_INFO.certifications[]` | `clinic_metadata` | `meta_key='certifications'`, JSON array |
| `CLINIC_INFO.languages[]` | `clinic_metadata` | `meta_key='languages_spoken'`, JSON array |
| `PROCEDURES[]` (recovery info) | `procedures` + `procedure_recovery_info` (see below) | Merge with existing procedures by slug |
| `TRAVEL_LOGISTICS.flights.*` | `travel_logistics` | `entry_type='flight_route'` |
| `TRAVEL_LOGISTICS.accommodation.*` | `travel_logistics` | `entry_type='accommodation'` |
| `TRAVEL_LOGISTICS.bestSeasons[]` | `travel_logistics` | `entry_type='best_season'` |
| `TRAVEL_LOGISTICS.szczecin.*` | `travel_logistics` | `entry_type='ground_transport'` |
| `PACKING_CHECKLIST.*` | `travel_logistics` | `entry_type='packing_checklist'` |
| `PILLAR_FAQS[]` | `faqs` | `scope='international_pillar'` |
| `GERMANY_FAQS[]` | `faqs` | `scope='country_de'`, `country_code='de'` |
| `UK_FAQS[]` | `faqs` | `scope='country_gb'`, `country_code='gb'` |
| `USA_FAQS[]` | `faqs` | `scope='country_us'`, `country_code='us'` |
| `COUNTRY_CONFIG` | `clinic_metadata` | `meta_key='country_config'`, JSON |

**Note on `ProcedureRecoveryInfo`:** The international data has recovery-specific fields (multi-currency price ranges, healing phases) that don't fit the existing `procedures` table. Two options:

1. **Preferred:** Add a `procedure_recovery_info` table with FK to `procedures`
2. **Minimal:** Store as JSON in `procedures.seoData` or a new `recoveryData` JSON column

```sql
-- Option 1: procedure_recovery_info table
CREATE TABLE IF NOT EXISTS procedure_recovery_info (
    id SERIAL PRIMARY KEY,
    procedure_id INTEGER NOT NULL REFERENCES procedures(id) ON DELETE CASCADE,
    tenant_id UUID NOT NULL REFERENCES tenants(id) ON DELETE CASCADE DEFAULT '550e8400-e29b-41d4-a716-446655440000',
    price_range_pln INTEGER[],
    price_range_eur INTEGER[],
    price_range_gbp INTEGER[],
    price_range_usd INTEGER[],
    recovery_days INTEGER,
    stay_recommended_days INTEGER,
    healing_phases JSON,
    -- [{ phase, duration, description }]
    created_at TIMESTAMP NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMP NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS procedure_recovery_info_procedure_idx ON procedure_recovery_info(procedure_id);
CREATE INDEX IF NOT EXISTS procedure_recovery_info_tenant_idx ON procedure_recovery_info(tenant_id);
```

---

## 3. Migration Workflow

### 3.1 Phase 1 — Schema Extension (DDL)

**Step 1:** Add new columns to existing tables (idempotent ALTERs)

```sql
-- Staff additions
ALTER TABLE staff ADD COLUMN IF NOT EXISTS education TEXT;
ALTER TABLE staff ADD COLUMN IF NOT EXISTS affiliations TEXT;
ALTER TABLE staff ADD COLUMN IF NOT EXISTS years_of_experience INTEGER;
ALTER TABLE staff ADD COLUMN IF NOT EXISTS medical_license TEXT;
ALTER TABLE staff ADD COLUMN IF NOT EXISTS external_url TEXT;
ALTER TABLE staff ADD COLUMN IF NOT EXISTS languages TEXT;

-- Procedure additions
ALTER TABLE procedures ADD COLUMN IF NOT EXISTS name_en TEXT;
ALTER TABLE procedures ADD COLUMN IF NOT EXISTS body_location TEXT;

-- Testimonial additions
ALTER TABLE testimonials ADD COLUMN IF NOT EXISTS patient_location TEXT;
ALTER TABLE testimonials ADD COLUMN IF NOT EXISTS travel_distance_km INTEGER;
ALTER TABLE testimonials ADD COLUMN IF NOT EXISTS published_at TIMESTAMP;
```

**Step 2:** Create new tables (`procedure_faqs`, `faqs`, `airports`, `travel_logistics`, `clinic_metadata`, `procedure_recovery_info`) — all with `IF NOT EXISTS` guards.

**Step 3:** Add Drizzle schema definitions to `src/db/schema.ts` and generate migration:

```bash
npm run db:generate
npm run db:migrate
```

### 3.2 Phase 2 — Data Extraction & Transformation

**Step 4:** Create extraction script `scripts/phase-8b-extract-hardcoded-data.ts`

This script reads the hardcoded arrays from source files and outputs structured JSON:

```
scripts/phase-8b-extract/
├── extract-doctors.ts       → output/doctors.json
├── extract-procedures.ts    → output/procedures.json
├── extract-procedure-faqs.ts → output/procedure-faqs.json
├── extract-international.ts → output/international.json
├── extract-travel.ts        → output/travel-logistics.json
├── extract-faqs.ts          → output/faqs.json
└── extract-staff-data.ts    → output/staff-data.json (for dead code verification)
```

**Extraction logic:**

1. Import the hardcoded arrays directly from source (`DOCTORS`, `PROCEDURES` from `seoConfig.ts`; `CLINIC_INFO`, `TRAVEL_LOGISTICS`, `PILLAR_FAQS`, etc. from `internationalData.ts`)
2. Transform each item to match the DB schema field names (snake_case, type conversions)
3. Generate slug-based ID mapping for foreign key resolution
4. Output as JSON files for review before import

**Step 5:** Manual review of extracted JSON

- Verify all 11 doctors are present
- Verify all 20+ procedures are present
- Verify all FAQs are extracted (procedure-level + international)
- Verify travel logistics data is complete
- Cross-check for data drift between `DOCTORS` and `staffData.ts` (different names — `DOCTORS` has real ALIEN staff, `staffData.ts` has demo data)

### 3.3 Phase 3 — Data Import

**Step 6:** Create import script `scripts/phase-8b-import-to-db.ts`

Import order (respecting FK constraints):

1. `airports` — no FK dependencies
2. `clinic_metadata` — no FK dependencies
3. `staff` — depends on `tenants` (already exists)
4. `procedures` — depends on `tenants`, `procedureCategories`
5. `procedure_faqs` — depends on `procedures`
6. `procedure_recovery_info` — depends on `procedures`
7. `faqs` — depends on `tenants`
8. `travel_logistics` — depends on `tenants`, `airports`
9. `testimonials` — depends on `tenants` (if any hardcoded testimonials exist)

**Import strategy:**
- Use `INSERT ... ON CONFLICT (tenant_id, slug) DO UPDATE` for idempotent imports
- Map hardcoded string IDs to DB serial IDs via slug lookup
- Log all inserts with counts for verification
- Run in a transaction with rollback on error

**Step 7:** Verify data integrity

```sql
-- Count verification
SELECT 'staff' as table, COUNT(*) FROM staff WHERE tenant_id = '550e8400-...';
SELECT 'procedures' as table, COUNT(*) FROM procedures WHERE tenant_id = '550e8400-...';
SELECT 'procedure_faqs' as table, COUNT(*) FROM procedure_faqs WHERE tenant_id = '550e8400-...';
SELECT 'faqs' as table, COUNT(*) FROM faqs WHERE tenant_id = '550e8400-...';
SELECT 'airports' as table, COUNT(*) FROM airports WHERE tenant_id = '550e8400-...';
SELECT 'travel_logistics' as table, COUNT(*) FROM travel_logistics WHERE tenant_id = '550e8400-...';
SELECT 'clinic_metadata' as table, COUNT(*) FROM clinic_metadata WHERE tenant_id = '550e8400-...';
```

### 3.4 Phase 4 — Code Migration (Replace Hardcoded References)

This is the largest phase, broken into sub-tasks by priority.

---

## 4. Implementation Roadmap

### Step 1 — Extend DB Schema (DDL + Drizzle)

**Files:** `src/db/schema.ts`, `drizzle/` migrations

- Add new columns to `staff`, `procedures`, `testimonials` (idempotent ALTERs)
- Add new tables: `procedureFaqs`, `faqs`, `airports`, `travelLogistics`, `clinicMetadata`, `procedureRecoveryInfo`
- Generate and run migration

**Effort:** 3-4 hours | **Risk:** Low — additive only, backward compatible

### Step 2 — Create Extraction & Import Scripts

**New files:** `scripts/phase-8b-extract-hardcoded-data.ts`, `scripts/phase-8b-import-to-db.ts`

- Extract hardcoded arrays from `seoConfig.ts` and `internationalData.ts`
- Transform to DB schema format
- Import into database with idempotent upserts
- Generate verification report

**Effort:** 4-5 hours | **Risk:** Low — scripts are one-time, output is reviewed before import

### Step 3 — Create Repositories for New Tables

**New files:**
- `src/server/repositories/procedureFaqs.repository.ts`
- `src/server/repositories/faqs.repository.ts`
- `src/server/repositories/airports.repository.ts`
- `src/server/repositories/travelLogistics.repository.ts`
- `src/server/repositories/clinicMetadata.repository.ts`
- `src/server/repositories/procedureRecoveryInfo.repository.ts`

Each follows the existing `createTenantScopedRepository` pattern used in `testimonials.repository.ts`.

**Effort:** 3-4 hours | **Risk:** Low — follows existing patterns

### Step 4 — Create Server-Side Data Accessors

**New files:**
- `src/server/services/medicalContentService.ts` — unified accessor for staff, procedures, FAQs
- `src/server/services/internationalContentService.ts` — accessor for travel logistics, airports, clinic metadata, international FAQs

These services replace direct imports of `DOCTORS`, `PROCEDURES`, `CLINIC_INFO`, etc. with async DB queries.

**Effort:** 4-5 hours | **Risk:** Low — wraps existing repositories

### Step 5 — Migrate `DOCTORS` References (71 files)

**Strategy:** Phase by priority, not all at once.

**5a — High-traffic pages (layout, homepage, team page):**
- `src/app/[locale]/(marketing)/page.tsx` — homepage
- `src/app/[locale]/(marketing)/zespol/page.tsx` — team page
- `src/app/[locale]/(marketing)/zespol/[slug]/page.tsx` — staff detail
- `src/app/[locale]/(marketing)/staff/[slug]/[location]/page.tsx` — staff location

Replace `DOCTORS.find(d => d.slug === slug)` with `await getStaffBySlug(slug, locale)` from `staff.repository.ts`.

**5b — SEO and schema generation:**
- `src/server/services/seoCombinationEngine.ts` (18 matches) — replace DOCTORS references with DB queries
- `src/features/seo/services/seoConfig.ts` — remove `DOCTORS` export, add deprecation comment

**5c — Pricing and admin:**
- `src/components/admin/DoctorPriceOverridesManager.tsx` (5 matches)
- `src/components/pricing/DoctorFilter.tsx` (2 matches)
- `src/components/pricing/DoctorSelectionCards.tsx` (2 matches)
- `src/hooks/useDoctorPricing.ts` (4 matches)
- `src/app/api/procedures/doctors/route.ts` (2 matches)

**5d — Remaining files:**
- All remaining files importing `DOCTORS` — replace with API calls or server-side DB queries

**Effort:** 8-12 hours | **Risk:** Medium — 71 files, but most are mechanical import replacements

### Step 6 — Migrate `PROCEDURES` References (74+ files)

**6a — High-traffic pages:**
- `src/app/[locale]/(marketing)/zabiegi/page.tsx` — procedures listing (uses `PROCEDURES.map` for schema)
- `src/app/[locale]/(marketing)/zabiegi/[slug]/page.tsx` — procedure detail
- `src/components/DetailedProcedures.tsx` — procedure directory component

Replace `PROCEDURES.find(p => p.slug === slug)` with `await getProcedureBySlug(slug, locale)` from `procedures.repository.ts`.

Replace `PROCEDURES.map(proc => buildMedicalProcedureSchema(proc))` with DB-fetched procedures.

**6b — SEO combination engine:**
- `src/server/services/seoCombinationEngine.ts` (94 matches) — largest consumer
- This service generates SEO landing pages by combining procedures + doctors + locations
- Must become async; all callers must be updated to await

**6c — Pricing:**
- `src/components/UnifiedPriceList.tsx` (6 matches)
- `src/server/services/priceListOrchestratorService.ts` (3 matches)
- `src/server/repositories/priceListRepository.ts` (2 matches)

**6d — Admin:**
- `src/components/admin/ProceduresManager.tsx` (15 matches)
- `src/components/admin/PriceManager.tsx` (8 matches)

**6e — Chatbot/AI:**
- `src/server/services/chatbot/contextProvider.ts` (34 matches) — provides procedure context to AI chatbot
- Must fetch from DB instead of static array

**6f — Remaining files:**
- All remaining imports of `PROCEDURES` from `seoConfig.ts`

**Effort:** 12-16 hours | **Risk:** High — 518 matches across 74 files, async migration needed

### Step 7 — Migrate Procedure FAQs

- Extract `faqs[]` from each `PROCEDURES` entry (already done in Step 2 import)
- Replace inline FAQ references with `await getProcedureFaqs(procedureId, locale)` from `procedureFaqs.repository.ts`
- Update `buildFAQSchema()` calls to use DB-fetched FAQs
- The `zabiegi/page.tsx` line 111 currently does: `PROCEDURES.filter((p) => p.faqs && p.faqs.length > 0).flatMap((p) => p.faqs!)` — replace with `await getAllPublishedProcedureFaqs(locale)`

**Effort:** 3-4 hours | **Risk:** Low

### Step 8 — Migrate `internationalData.ts` (7 files)

**8a — Create `InternationalContentProvider`:**

New file: `src/server/services/internationalContentService.ts`

```typescript
export async function getInternationalContent(locale: string) {
    const [airports, travelLogistics, clinicMetadata, pillarFaqs, procedures] = await Promise.all([
        getActiveAirports(),
        getActiveTravelLogistics(),
        getActiveClinicMetadata(),
        getFaqsByScope('international_pillar', locale),
        getProcedureRecoveryInfo(locale),
    ]);
    return { airports, travelLogistics, clinicMetadata, pillarFaqs, procedures };
}

export async function getCountryFaqs(countryCode: string, locale: string) {
    return getFaqsByScope(`country_${countryCode}`, locale);
}
```

**8b — Update consumer components:**

- `src/components/international/InternationalHero.tsx` — use `getInternationalContent()`
- `src/components/international/PatientJourneySection.tsx` — use DB-fetched travel logistics
- `src/components/international/PillarPageClient.tsx` — use DB-fetched pillar FAQs
- `src/components/international/PricingComparison.tsx` — use DB-fetched procedure recovery info
- `src/components/international/SatellitePageClient.tsx` — use DB-fetched country FAQs
- `src/components/international/WhyPolandSection.tsx` — use DB-fetched clinic metadata
- `src/server/services/internationalShowcasePricing.ts` — use DB-fetched procedure recovery info

**Effort:** 6-8 hours | **Risk:** Medium — 7 files, but data shape changes significantly

### Step 9 — Remove `staffData.ts` (Dead Code)

- Verify no imports exist (grep confirmed 0 imports)
- Delete `src/data/staffData.ts`
- Remove any references in barrel exports

**Effort:** 30 min | **Risk:** None — dead code

### Step 10 — Deprecate Hardcoded Exports

In `src/features/seo/services/seoConfig.ts`:

- Replace `DOCTORS` array with empty array + deprecation comment pointing to DB
- Replace `PROCEDURES` array with empty array + deprecation comment pointing to DB
- Keep types (`DoctorProfile`, `ProcedureDefinition`) for backward compat during transition
- Add `@deprecated` JSDoc tags

In `src/components/international/internationalData.ts`:

- Replace all hardcoded exports with empty arrays/objects + deprecation comments
- Keep types for backward compat

**Effort:** 1 hour | **Risk:** Low — after all consumers are migrated

### Step 11 — Create Admin CRUD APIs

**New API routes:**

- `src/app/api/admin/procedure-faqs/route.ts` — GET, POST, PUT, DELETE for procedure FAQs
- `src/app/api/admin/faqs/route.ts` — GET, POST, PUT, DELETE for general FAQs
- `src/app/api/admin/airports/route.ts` — GET, POST, PUT, DELETE for airports
- `src/app/api/admin/travel-logistics/route.ts` — GET, POST, PUT, DELETE for travel logistics
- `src/app/api/admin/clinic-metadata/route.ts` — GET, PUT for clinic metadata

All follow the existing pattern in `src/app/api/admin/clinic-nap/route.ts`:
- Admin-only via `requireAdmin`
- Zod input validation
- Return `{ success, data?, error? }`
- Cache invalidation on mutation

**Effort:** 6-8 hours | **Risk:** Low — follows existing patterns

### Step 12 — Extend Admin UI

**New admin pages/components:**

- `src/app/[locale]/admin/procedure-faqs/` — manage procedure FAQs
- `src/app/[locale]/admin/faqs/` — manage general/international FAQs
- `src/app/[locale]/admin/travel-logistics/` — manage airports, flights, accommodation, seasons
- `src/app/[locale]/admin/clinic-metadata/` — manage founder info, certifications, languages

These integrate into the existing admin layout at `src/app/[locale]/admin/`.

**Effort:** 8-10 hours | **Risk:** Low — follows existing admin page patterns

### Step 13 — Update SEO Bridge & Schema Generators

- `src/config/seoBridge.ts` — fetch staff/procedures from DB for schema generation
- `src/domains/seo/services/advancedSchemaEngine.ts` — use DB-fetched data for JSON-LD
- `buildMedicalProcedureSchema()` — accept DB-shaped procedure data instead of `ProcedureDefinition`
- `buildStaffJsonLd()` — accept DB-shaped staff data instead of `DoctorProfile`

**Effort:** 4-6 hours | **Risk:** Medium — schema output must remain valid

---

## 5. Validation & Acceptance Testing

### 5.1 Zero Hardcoded Medical/Staff Data

**Test:** Grep verification

```bash
# After migration, these should return 0 results (excluding tests, types, and deprecation comments):
grep -r "DOCTORS\." src/ --include="*.ts" --include="*.tsx" | grep -v "__tests__" | grep -v "\.test\." | grep -v "@deprecated"
grep -r "PROCEDURES\." src/ --include="*.ts" --include="*.tsx" | grep -v "__tests__" | grep -v "\.test\." | grep -v "@deprecated" | grep -v "schema.ts"
grep -r "CLINIC_INFO\." src/ --include="*.ts" --include="*.tsx" | grep -v "__tests__" | grep -v "internationalData.ts"
grep -r "TRAVEL_LOGISTICS\." src/ --include="*.ts" --include="*.tsx" | grep -v "__tests__" | grep -v "internationalData.ts"
grep -r "PILLAR_FAQS\|GERMANY_FAQS\|UK_FAQS\|USA_FAQS" src/ --include="*.ts" --include="*.tsx" | grep -v "__tests__" | grep -v "internationalData.ts"
grep -r "staffData" src/ --include="*.ts" --include="*.tsx" | grep -v "__tests__"
```

**Pass criteria:** 0 results in production code (excluding tests, type definitions, and deprecation stubs).

### 5.2 All Content Served from Database

**Integration tests:**

```typescript
// tests/integration/phase-8b-content-from-db.test.ts

describe('Phase 8B — Content served from database', () => {
    test('staff listing returns DB records, not hardcoded array', async () => {
        const response = await GET('/api/staff');
        const data = await response.json();
        expect(data.data).toBeDefined();
        expect(data.data.length).toBeGreaterThan(0);
        // Verify no hardcoded IDs like 'artur-sliwinski' (string ID)
        expect(data.data.every(s => typeof s.id === 'number')).toBe(true);
    });

    test('procedures listing returns DB records', async () => {
        const response = await GET('/api/procedures');
        const data = await response.json();
        expect(data.data).toBeDefined();
        expect(data.data.length).toBeGreaterThan(0);
        expect(data.data.every(p => typeof p.id === 'number')).toBe(true);
    });

    test('procedure FAQs are fetched from DB', async () => {
        const response = await GET('/api/procedures/abdominoplastyka/faqs');
        const data = await response.json();
        expect(data.data).toBeDefined();
        expect(data.data.length).toBeGreaterThan(0);
        expect(data.data[0].question).toBeDefined();
        expect(data.data[0].answer).toBeDefined();
    });

    test('international FAQs are fetched from DB', async () => {
        const response = await GET('/api/faqs?scope=international_pillar');
        const data = await response.json();
        expect(data.data).toBeDefined();
        expect(data.data.length).toBeGreaterThan(0);
    });

    test('airports are fetched from DB', async () => {
        const response = await GET('/api/airports');
        const data = await response.json();
        expect(data.data).toBeDefined();
        expect(data.data.some(a => a.code === 'SZZ')).toBe(true);
        expect(data.data.some(a => a.code === 'BER')).toBe(true);
    });
});
```

### 5.3 Admin CRUD Without Code Deployments

**E2E tests:**

```typescript
// tests/e2e/phase-8b-admin-crud.spec.ts

describe('Phase 8B — Admin CRUD operations', () => {
    beforeEach(async () => {
        await adminLogin(page);
    });

    test('admin can create a new procedure', async () => {
        await page.goto('/admin/procedures/new');
        await page.fill('[name="name"]', 'Test Procedure Phase 8B');
        await page.fill('[name="slug"]', 'test-procedure-8b');
        await page.fill('[name="description"]', 'Test description');
        await page.click('button[type="submit"]');
        await page.waitForURL('/admin/procedures');
        // Verify in DB
        const proc = await getProcedureBySlug('test-procedure-8b');
        expect(proc).toBeDefined();
    });

    test('admin can add FAQ to a procedure', async () => {
        await page.goto('/admin/procedures');
        await page.click('[data-testid="procedure-faqs-link"]');
        await page.click('[data-testid="add-faq-btn"]');
        await page.fill('[name="question"]', 'Test FAQ question?');
        await page.fill('[name="answer"]', 'Test FAQ answer.');
        await page.click('button[type="submit"]');
        // Verify
        const faqs = await getProcedureFaqs(procedureId);
        expect(faqs.some(f => f.question === 'Test FAQ question?')).toBe(true);
    });

    test('admin can edit staff profile', async () => {
        await page.goto('/admin/staff');
        await page.click('[data-testid="edit-staff-link"]');
        await page.fill('[name="bio"]', 'Updated bio text');
        await page.click('button[type="submit"]');
        // Verify cache invalidation
        const response = await page.reload();
        const content = await page.textContent('[data-testid="staff-bio"]');
        expect(content).toContain('Updated bio text');
    });

    test('admin can delete a procedure', async () => {
        await page.goto('/admin/procedures');
        await page.click('[data-testid="delete-procedure-btn"]');
        await page.click('[data-testid="confirm-delete"]');
        // Verify deletion
        const proc = await getProcedureBySlug('test-procedure-8b');
        expect(proc).toBeNull();
    });

    test('admin can manage travel logistics', async () => {
        await page.goto('/admin/travel-logistics');
        await page.click('[data-testid="add-logistics-btn"]');
        await page.selectOption('[name="entryType"]', 'flight_route');
        await page.fill('[name="title"]', 'New Flight Route');
        await page.click('button[type="submit"]');
        // Verify
        const logistics = await getTravelLogistics('flight_route');
        expect(logistics.some(l => l.title === 'New Flight Route')).toBe(true);
    });
});
```

### 5.4 Build & Type Validation

```bash
npm run typecheck
npm run lint
npm run build
npm run test
npm run integration-test
```

### 5.5 SEO Schema Validation

- Verify JSON-LD output remains valid after migration
- Run `src/features/seo/services/seoConfig.ts` schema tests
- Verify `buildMedicalProcedureSchema()` accepts DB-shaped data
- Verify `buildStaffJsonLd()` accepts DB-shaped data
- Run Google Rich Results Test on key pages

---

## 6. Risk Mitigation

### 6.1 Data Integrity Risks

| Risk | Severity | Mitigation |
|---|---|---|
| **Data drift between `DOCTORS` and `staffData.ts`** — different names, different schema | Low | `staffData.ts` appears to be dead code (0 imports). Verify with grep, then delete. Use `DOCTORS` as source of truth for import. |
| **Data drift between `PROCEDURES` in seoConfig vs internationalData** — different procedure sets, different fields | Medium | Import both sources. `seoConfig.PROCEDURES` → `procedures` table. `internationalData.PROCEDURES` → `procedure_recovery_info` table. Match by slug. |
| **FK constraint failures during import** — procedures referenced by FAQs that don't exist yet | Medium | Import in correct order: procedures first, then FAQs. Use transaction with rollback. |
| **Slug collisions** — hardcoded slugs may conflict with existing DB rows | Low | Use `INSERT ... ON CONFLICT (tenant_id, slug) DO UPDATE` for idempotent upserts. |
| **i18n data loss** — hardcoded data has implicit Polish/English content, DB needs explicit locale columns | Medium | Map `name` → Polish, `nameEn` → English. Use `contentTranslations` table for full i18n. Verify all three locales (pl, en, de) are populated. |

### 6.2 Application Downtime Risks

| Risk | Severity | Mitigation |
|---|---|---|
| **518 `PROCEDURES` references break simultaneously** | High | Phase the migration: keep `PROCEDURES` as a deprecated empty array during transition. Migrate consumers in batches (Steps 6a-6f). Deploy each batch independently. |
| **Async migration breaks synchronous callers** | High | `seoCombinationEngine.ts` (94 matches) and `chatbot/contextProvider.ts` (34 matches) are currently synchronous. Must become async. Identify all callers and update them to await. Use feature flag to switch between sync (hardcoded) and async (DB) modes during transition. |
| **SEO schema regression** — JSON-LD output changes shape | Medium | Keep `buildMedicalProcedureSchema()` and `buildStaffJsonLd()` function signatures stable. Create adapter functions that convert DB rows to the expected input shape. Run schema validation tests before and after. |
| **Cache invalidation gaps** — admin updates don't reflect on frontend | Medium | All admin mutation APIs must call `invalidateTenantCache(slug)` and any relevant query cache invalidation. Follow the pattern in `src/app/api/admin/clinic-nap/route.ts`. |
| **Broken internal links** — procedure slugs change or staff slugs change | Low | Use `procedure_slug_redirects` table (already exists) for any slug changes. Run `src/features/procedures/internalLinkingPhase.ts` to regenerate internal links after migration. |

### 6.3 Mitigation Strategy — Feature Flag Approach

```typescript
// src/config/featureFlags.ts
export const PHASE_8B_USE_DB_CONTENT = process.env.NEXT_PUBLIC_PHASE_8B_DB_CONTENT === 'true';

// In each migrated service:
export async function getProcedures(locale: string) {
    if (PHASE_8B_USE_DB_CONTENT) {
        return await getProceduresFromDb(locale);
    }
    // Fallback to hardcoded during transition
    return PROCEDURES;
}
```

This allows:
1. Deploy code changes with flag OFF (hardcoded still works)
2. Enable flag for testing on staging
3. Enable flag in production with instant rollback (set flag to OFF)
4. Remove hardcoded data and flag after stable for 1 week

---

## 7. Estimated Timeline

| Step | Description | Effort | Dependencies | Risk |
|---|---|---|---|---|
| 1 | Extend DB schema (DDL + Drizzle) | 3-4h | None | Low |
| 2 | Create extraction & import scripts | 4-5h | Step 1 | Low |
| 3 | Create repositories for new tables | 3-4h | Step 1 | Low |
| 4 | Create server-side data accessors | 4-5h | Steps 1-3 | Low |
| 5 | Migrate DOCTORS references (71 files) | 8-12h | Steps 3-4 | Medium |
| 6 | Migrate PROCEDURES references (74+ files) | 12-16h | Steps 3-4 | High |
| 7 | Migrate procedure FAQs | 3-4h | Steps 2, 3 | Low |
| 8 | Migrate internationalData.ts (7 files) | 6-8h | Steps 3-4 | Medium |
| 9 | Remove staffData.ts (dead code) | 0.5h | None | None |
| 10 | Deprecate hardcoded exports | 1h | Steps 5-8 | Low |
| 11 | Create admin CRUD APIs | 6-8h | Steps 1-3 | Low |
| 12 | Extend admin UI | 8-10h | Step 11 | Low |
| 13 | Update SEO bridge & schema generators | 4-6h | Steps 5-6 | Medium |
| 14 | Regression tests | 6-8h | All steps | None |
| **Total** | | **69-92h** | | |

**With 2 developers:** 5-6 working days
**With 1 developer:** 9-12 working days

---

## 8. 21-Mesh Task Summary

**Phase Status:** Analyze (Phase 1 of 7-Phase Pipeline)
**Systems Engaged:** 2, 3, 5, 7, 8, 9, 10, 11, 13, 14, 16, 17, 20
**Optimizations Made:** N/A (planning phase)
**Compliance Check:** System 8 (PII) — staff profiles contain personal data (names, emails, phone numbers); must not be logged in plaintext. Admin CRUD APIs must enforce RBAC and tenant isolation. System 17 (Accessibility) — admin UI must maintain WCAG AAA contrast and keyboard navigation.

**Skills Selected (Subsystem 2):**
- `safety_validator` (confidence: 0.5794)
- `healthcare-code-review` (confidence: 0.4290)
- `database_management` (confidence: 0.4117)
- `code_analysis` (confidence: 0.3617)
- `alien_medical` (confidence: 0.3604)
- `marketing-campaign-creation` (confidence: 0.3374)
- `task_management` (confidence: 0.3268)
- `tenant-data-migration` (confidence: 0.2856)

**Agents Assigned (Subsystem 3):**
- `ContentWriter` → `safety_validator_bea07cbc` — skills: [`safety_validator`]
- `HealthcareComplianceReviewer` → `healthcare-code-review_c6553cda` — skills: [`healthcare-code-review`]
- `ALIEN` → `database_management_aa38f85e` — skills: [`database_management`]
- `ALIEN` → `code_analysis_77de7140` — skills: [`code_analysis`]
- `ALIEN` → `alien_medical_7ead9851` — skills: [`alien_medical`]
- `MarketingCampaignAgent` → `marketing-campaign-creation_9bd414eb` — skills: [`marketing-campaign-creation`]
- `ContentWriter` → `task_management_3d8d649e` — skills: [`task_management`]
- `TenantArchitectAgent` → `tenant-data-migration_4afb24dc` — skills: [`tenant-data-migration`]

**Validation:** Not required — planning document, no code changes made.
**Delegation:** Inline — no delegation. All analysis performed via direct codebase exploration.
