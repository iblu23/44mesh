# Procedures Management - Admin Documentation

> **Status**: Roadmap - Content to be added
> **Priority**: P1 - Core business functionality

## Quick Facts

- **Component**: `src/components/admin/ProceduresManager.tsx` (~88KB)
- **Sub-components**: `ProcedureEditor.tsx`, `ProcedurePricingConfigEditor.tsx`, `ProcedureSeoFields.tsx`, `CategoryEditor.tsx`
- **API Endpoints**: `/api/procedures`, `/api/procedures/[id]`, `/api/procedure-categories`
- **Database Tables**: `procedures`, `procedureCategories`, `procedureSteps`, `procedureSeoMetadata`, `procedureSlugRedirects`, `staffProcedures`
- **Permissions Required**: `procedures:read`, `procedures:write`

## What This Page Manages

Procedures Management handles medical procedure listings:

- Procedure catalog with categories
- SEO metadata per procedure
- Step-by-step procedure details
- Staff assignments
- Price configuration links
- Slug management and redirects

## Data Model

### Procedures Table

| Field              | Type         | Description               |
| ------------------ | ------------ | ------------------------- |
| `id`               | serial       | Primary key               |
| `name`             | varchar(255) | Procedure name            |
| `slug`             | varchar(255) | URL-friendly identifier   |
| `category_id`      | integer      | FK to procedureCategories |
| `description`      | text         | Short description         |
| `long_description` | text         | Full description          |
| `price_from`       | decimal      | Starting price            |
| `price_to`         | decimal      | Maximum price             |
| `duration_minutes` | integer      | Typical duration          |
| `recovery_time`    | varchar(100) | Recovery period text      |
| `seo_title`        | varchar(70)  | SEO title                 |
| `seo_description`  | varchar(160) | Meta description          |
| `seo_keywords`     | varchar(500) | Keywords                  |
| `featured`         | boolean      | Featured listing          |
| `display_order`    | integer      | Sort order                |

### Procedure Categories

| Field           | Type         | Description                             |
| --------------- | ------------ | --------------------------------------- |
| `id`            | serial       | Primary key                             |
| `name`          | varchar(255) | Category name                           |
| `slug`          | varchar(255) | URL slug                                |
| `parent_id`     | integer      | Self-referential FK (nested categories) |
| `description`   | text         | Category description                    |
| `display_order` | integer      | Sort order                              |

### Procedure Steps

| Field              | Type         | Description       |
| ------------------ | ------------ | ----------------- |
| `id`               | serial       | Primary key       |
| `procedure_id`     | integer      | FK to procedures  |
| `step_number`      | integer      | Order in sequence |
| `title`            | varchar(255) | Step title        |
| `description`      | text         | Step description  |
| `duration_minutes` | integer      | Step duration     |

## Component Structure

```
ProceduresManager.tsx
├── ProcedureList
│   ├── CategoryTree
│   ├── FilterBar
│   ├── ProcedureTable
│   └── BulkActions
├── ProcedureEditor (~45KB)
│   ├── BasicInfo
│   │   ├── NameInput
│   │   ├── SlugInput
│   │   └── CategorySelect (recursive)
│   ├── DescriptionEditor
│   │   ├── ShortDescription
│   │   └── LongDescription
│   ├── PricingConfig
│   │   └── ProcedurePricingConfigEditor
│   ├── ProcedureStepsEditor
│   │   ├── StepList
│   │   ├── StepEditor
│   │   └── ReorderControls
│   ├── StaffAssignments
│   │   └── StaffSelect (multi)
│   └── SEO
│       ├── ProcedureSeoFields
│       │   ├── TitleInput
│       │   ├── DescriptionInput
│       │   ├── KeywordsInput
│       │   └── SchemaPreview
│       └── SlugRedirects
├── CategoryEditor
│   ├── CategoryForm
│   └── CategoryTree (drag-drop reorder)
└── ImportExport
```

## User Interactions

### Procedure CRUD

- **Create**: Add new procedure with all details
- **Edit**: Modify procedure information
- **Reorder**: Change display order
- **Archive**: Soft delete procedure

### Category Management

- **Create**: Add category (with optional parent)
- **Nest**: Create sub-categories
- **Reorder**: Drag-drop ordering

### SEO Configuration

- **Meta Tags**: Title, description, keywords
- **Schema**: Structured data preview
- **Redirects**: Manage slug changes

## API Patterns

### List Procedures

```
GET /api/procedures?category_id=5&include=category,staff&featured=true
```

### Get Procedure

```
GET /api/procedures/[id]?include=steps,seo,pricing
```

### Create Procedure

```
POST /api/procedures
{
  name, slug, category_id, description,
  seo_title, seo_description, featured
}
```

## Key Files to Read

| File                                                    | Purpose         |
| ------------------------------------------------------- | --------------- |
| `src/components/admin/ProceduresManager.tsx`            | Main (~88KB)    |
| `src/components/admin/ProcedureEditor.tsx`              | Editor (~45KB)  |
| `src/components/admin/ProcedurePricingConfigEditor.tsx` | Pricing (~90KB) |
| `src/components/admin/ProcedureSeoFields.tsx`           | SEO fields      |
| `src/components/admin/CategoryEditor.tsx`               | Category editor |
| `src/app/api/procedures/route.ts`                       | CRUD API        |
| `src/app/api/procedure-categories/route.ts`             | Categories API  |
| `src/db/schema.ts` - `procedures`                       | Schema          |

---

_Related: [`ai-docs/admin-dashboard-roadmap.md`](admin-dashboard-roadmap.md)_
