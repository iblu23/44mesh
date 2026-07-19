# Price Manager Subcategories E2E

## Data Model

- New table: `price_manager_subcategory_options`
  - Fields: `id`, `name`, `slug`, `description`, `order_index`, `is_visible`, `is_deleted`, timestamps
  - Uniqueness:
    - case-insensitive name uniqueness for active rows (`LOWER(name)` where not deleted)
    - unique `slug`
- Updated table: `price_catalog_entries`
  - New FK: `subcategory_id -> price_manager_subcategory_options.id` (`ON DELETE SET NULL`)
  - Legacy `subcategory` text remains for compatibility and UI display fallback

## API Surface

`/api/price-management` now supports:

- `GET ?action=dropdown-options`
  - returns `subcategories` alongside existing dropdown payloads
- `GET ?action=manage-subcategories`
  - list subcategories
- `POST { action: "create-subcategory", name, description?, is_visible? }`
- `POST { action: "update-subcategory", id, name, description?, is_visible? }`
- `POST { action: "delete-subcategory", id, replacement_subcategory_id? }`
  - if in-use and replacement not provided, request is rejected

## UI Behaviour

- Price create/edit form now uses a subcategory dropdown (not free text input)
- Inline management from form:
  - create subcategory
  - edit subcategory
  - delete subcategory
- Selected subcategory writes both:
  - `subcategory_id` (source of truth)
  - `subcategory` (backward-compatible label text)

## Migration and Rollback Guidance

1. Apply migration: `drizzle/0013_price_manager_subcategories.sql`
2. Validate:
   - subcategory rows seeded from legacy `price_catalog_entries.subcategory`
   - `subcategory_id` populated for legacy rows
3. Rollback (manual safe sequence):
   - set `subcategory_id = NULL` on `price_catalog_entries`
   - drop FK and index on `subcategory_id`
   - optionally drop `price_manager_subcategory_options`

## Deletion Policy

- Hard-delete is not used for subcategories.
- Delete operation marks subcategory as soft-deleted (`is_deleted=1`, hidden).
- If subcategory is referenced by price entries, API requires `replacement_subcategory_id`.
- Reassignment updates both `subcategory_id` and legacy `subcategory` label.

## Sample Payloads

Create:

```json
{
  "action": "create-subcategory",
  "name": "Konsultacje premium",
  "description": "Opcjonalne konsultacje rozszerzone",
  "is_visible": true
}
```

Update:

```json
{
  "action": "update-subcategory",
  "id": 12,
  "name": "Konsultacje VIP",
  "description": "Nowa nazwa operacyjna",
  "is_visible": true
}
```

Delete with reallocation:

```json
{
  "action": "delete-subcategory",
  "id": 12,
  "replacement_subcategory_id": 3
}
```
