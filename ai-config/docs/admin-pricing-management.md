# Pricing Management - Admin Documentation

> **Status**: Roadmap - Content to be added
> **Priority**: P1 - Core business functionality

## Quick Facts

- **Component**: `src/components/admin/PriceManagerUnified.tsx` (entry point, ~400B)
- **Sub-components**: `PriceManager.tsx`, `PriceEntryForm.tsx`, `PriceEntryList.tsx`, `PriceFilters.tsx`, `DoctorPriceOverridesManager.tsx`
- **API Endpoints**: `/api/price-catalog`, `/api/price-management`, `/api/price-catalog/[id]/override`
- **Database Tables**: `priceCatalogEntries`, `priceCatalogDoctorOverrides`, `doctorProcedurePrices`, `priceHistory`, `priceAuditLog`, `priceManagerCategoryOptions`, `priceManagerProcedureNameOptions`
- **Permissions Required**: `prices:read`, `prices:write`

## What This Page Manages

Pricing Management handles the clinic's pricing catalog:

- Base prices for medical procedures
- Doctor-specific price overrides
- Price history tracking
- Audit logging of all changes
- Currency display preferences

## Data Model

### Price Catalog (priceCatalogEntries)

| Field          | Type         | Description                    |
| -------------- | ------------ | ------------------------------ |
| `id`           | serial       | Primary key                    |
| `procedure_id` | integer      | FK to procedures               |
| `category`     | varchar(100) | Price category                 |
| `name`         | varchar(255) | Price entry name               |
| `base_price`   | decimal      | Base price amount              |
| `currency`     | varchar(3)   | Currency code (PLN, EUR, etc.) |
| `valid_from`   | date         | Price effective date           |
| `valid_to`     | date         | Price expiration date          |
| `is_active`    | boolean      | Currently active               |

### Doctor Override (doctorProcedurePrices)

| Field          | Type       | Description      |
| -------------- | ---------- | ---------------- |
| `id`           | serial     | Primary key      |
| `doctor_id`    | integer    | FK to staff      |
| `procedure_id` | integer    | FK to procedures |
| `custom_price` | decimal    | Override price   |
| `currency`     | varchar(3) | Currency         |
| `notes`        | text       | Override reason  |

### Price History

| Field        | Type      | Description               |
| ------------ | --------- | ------------------------- |
| `id`         | serial    | Primary key               |
| `entry_id`   | integer   | FK to priceCatalogEntries |
| `old_price`  | decimal   | Previous price            |
| `new_price`  | decimal   | New price                 |
| `changed_by` | integer   | FK to adminUsers          |
| `changed_at` | timestamp | Change timestamp          |
| `reason`     | text      | Change reason             |

## Component Structure

```
PriceManagerUnified.tsx
├── PriceManager (container)
│   ├── PriceFilters
│   │   ├── CategoryFilter
│   │   ├── ProcedureSearch
│   │   └── CurrencyFilter
│   ├── PriceEntryList
│   │   ├── PriceRow
│   │   ├── PriceActions
│   │   └── BulkEdit
│   ├── PriceEntryForm (modal)
│   │   ├── BasePriceInput
│   │   ├── CurrencySelector
│   │   ├── DateRangePicker
│   │   └── AuditReason
│   └── DoctorOverridesSection
│       └── DoctorPriceOverridesManager
│           ├── DoctorSelect
│           ├── ProcedureSelect
│           ├── OverridePriceInput
│           └── OverrideList
└── PriceHistoryPanel
```

## User Interactions

### Price Management

- **Add Entry**: Create new price for procedure
- **Edit Price**: Update base price (creates history record)
- **Set Date Range**: Define when price is valid
- **Archive**: Deactivate old prices

### Doctor Overrides

- **Add Override**: Set custom price for specific doctor
- **Edit Override**: Modify existing override
- **Remove Override**: Delete doctor-specific price

### Audit

- **View History**: See all price changes
- **Filter by Date**: Review changes in period
- **View Who Changed**: Track admin actions

## API Patterns

### List Prices

```
GET /api/price-catalog?category=consultation&currency=PLN&include_overrides=true
```

### Update Price

```
PATCH /api/price-catalog/[id]
{ base_price: 500, reason: "Annual adjustment" }
```

### Add Override

```
POST /api/price-catalog/[id]/override
{ doctor_id: 5, custom_price: 600 }
```

## Key Files to Read

| File                                                    | Purpose          |
| ------------------------------------------------------- | ---------------- |
| `src/components/admin/PriceManagerUnified.tsx`          | Entry point      |
| `src/components/admin/PriceManager.tsx`                 | Main container   |
| `src/components/admin/price-manager/PriceEntryForm.tsx` | Price form       |
| `src/components/admin/DoctorPriceOverridesManager.tsx`  | Doctor overrides |
| `src/app/api/price-catalog/route.ts`                    | Price API        |
| `src/app/api/price-management/route.ts`                 | Management API   |
| `src/db/schema.ts` - `priceCatalogEntries`              | Base schema      |
| `src/db/schema.ts` - `doctorProcedurePrices`            | Override schema  |

## Common Patterns

- **Price Calculation**: Base + Doctor Override = Final Price
- **Audit Trail**: All changes logged with reason
- **Currency Support**: Multi-currency with exchange rates
- **Date Validation**: Prices have validity periods

---

_Related: [`ai-docs/admin-dashboard-roadmap.md`](admin-dashboard-roadmap.md)_
