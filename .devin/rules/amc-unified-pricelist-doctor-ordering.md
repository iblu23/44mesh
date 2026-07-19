---
trigger: model_decision
description: Unified price list (card + list) — founder doctor display order vs price
globs: "{src/components/UnifiedPriceList.tsx,src/components/pricing/ListView.tsx,src/components/pricing/doctorDisplayOrdering.ts}"
---

# Unified price list — Dr Artur Śliwiński display order

## Product rule

For **UnifiedPriceList** in both **card** and **list** views, whenever Dr **Artur Śliwiński** (clinic founder) appears among named physicians for a procedure, he must be shown as the **first doctor in display order**. That ordering is **not** driven by price rank among doctors.

- **Doctor order** (avatars, expanded lists, any ordered enumeration of `doctorPrices`): use the shared helper only — do not substitute raw API order or `pricePln` sort for UI lists.
- **“From” / headline price** for the procedure row may continue to reflect the **lowest** physician offer (or existing `displayPrice` / backend rules). Founder-first ordering applies to **who is listed first**, not to which price is chosen for the aggregate “from” amount.

## Implementation (single source of truth)

- Canonical sort: `sortDoctorsForDisplay` in `src/components/pricing/doctorDisplayOrdering.ts`.
- Detection: normalized name contains `artur sliwinski` (diacritic-insensitive). Extend that helper if the matching strategy changes — do not scatter string checks across views.

## Where it must stay wired

- **Card view**: `ProcedureRow` in `src/components/UnifiedPriceList.tsx` — `namedDoctors` must come from `sortDoctorsForDisplay(...)` after filtering to named doctors.
- **List view**: `src/components/pricing/ListView.tsx` — any visible ordered list of doctors (including expanded breakdown) must use the same `sortDoctorsForDisplay` output.

## When editing

- If you add a new surface that lists multiple doctors per procedure, reuse `sortDoctorsForDisplay`; do not re-sort by `pricePln` for display.
- If you change list/card props or refactor rows into new components, preserve the split: **display order** = `sortDoctorsForDisplay`; **marketing minimum price** = existing row-level / reducer logic (unchanged unless product asks).
