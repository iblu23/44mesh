# Step 5: Component System (Core Components)

This step defines production-ready specifications for the core component layer using Step 4 primitives and Step 3 token bundles.

## Deliverables

- Core specs (machine-readable): `ai-docs/design-system-refactor/step-5-core-component-specs.json`
- Component skeletons (TSX + CSS module): `src/design-system/components/core/**`

## Component Catalog

| Component         | Purpose                        | Key API (props/slots)                             | Variants                   | States                                            | Skeleton                                                                    |
| ----------------- | ------------------------------ | ------------------------------------------------- | -------------------------- | ------------------------------------------------- | --------------------------------------------------------------------------- |
| GlassPanel        | Premium surface wrapper        | elevation, padding, animate, children             | flat/soft/raised/floating  | default/hover/focus/active/disabled/loading/error | `src/design-system/components/core/GlassPanel/GlassPanel.tsx`               |
| SectionHeader     | Section title/subtitle         | title, subtitle, align, actions slot              | left/center                | default/hover/focus/active/disabled/loading/error | `src/design-system/components/core/SectionHeader/SectionHeader.tsx`         |
| FormField         | Label/hint/error wrapper       | id, label, hint, error, children                  | default/compact            | default/hover/focus/active/disabled/loading/error | `src/design-system/components/core/FormField/FormField.tsx`                 |
| TextInput         | Short text input               | value, onChange, placeholder, invalid, icon slots | default/filled/quiet       | default/hover/focus/active/disabled/loading/error | `src/design-system/components/core/TextInput/TextInput.tsx`                 |
| TextAreaField     | Multiline field                | value, onChange, rows, maxLength, invalid         | default/compact            | default/hover/focus/active/disabled/loading/error | `src/design-system/components/core/TextAreaField/TextAreaField.tsx`         |
| SelectField       | Select/dropdown field          | value, onChange, options, invalid                 | default/quiet              | default/hover/focus/active/disabled/loading/error | `src/design-system/components/core/SelectField/SelectField.tsx`             |
| CheckboxField     | Boolean field                  | checked, onCheckedChange, label, indeterminate    | default                    | default/hover/focus/active/disabled/loading/error | `src/design-system/components/core/CheckboxField/CheckboxField.tsx`         |
| RadioGroupField   | Single-choice group            | value, onValueChange, options, orientation        | horizontal/vertical        | default/hover/focus/active/disabled/loading/error | `src/design-system/components/core/RadioGroupField/RadioGroupField.tsx`     |
| SwitchField       | Binary toggle                  | checked, onCheckedChange, label                   | default/compact            | default/hover/focus/active/disabled/loading/error | `src/design-system/components/core/SwitchField/SwitchField.tsx`             |
| AlertBanner       | Inline messaging               | variant, title, description, dismissible          | info/success/warning/error | default/hover/focus/active/disabled/loading/error | `src/design-system/components/core/AlertBanner/AlertBanner.tsx`             |
| ValidationMessage | Inline validation status       | variant, message, id                              | info/success/warning/error | default/hover/focus/active/disabled/loading/error | `src/design-system/components/core/ValidationMessage/ValidationMessage.tsx` |
| DisclosurePanel   | Expand/collapse details        | title, open, onOpenChange, content slot           | default/minimal            | default/hover/focus/active/disabled/loading/error | `src/design-system/components/core/DisclosurePanel/DisclosurePanel.tsx`     |
| ModalDialog       | Focused overlay dialog         | open, onOpenChange, title, footer slot            | sm/md/lg/xl                | default/hover/focus/active/disabled/loading/error | `src/design-system/components/core/ModalDialog/ModalDialog.tsx`             |
| Toast             | Non-blocking notifications     | open, variant, title, duration, action slot       | info/success/warning/error | default/hover/focus/active/disabled/loading/error | `src/design-system/components/core/Toast/Toast.tsx`                         |
| Tabs              | Segmented content navigation   | value, onValueChange, items, orientation          | underline/pill             | default/hover/focus/active/disabled/loading/error | `src/design-system/components/core/Tabs/Tabs.tsx`                           |
| Pagination        | Paged list navigation          | page, totalPages, onPageChange                    | default/compact            | default/hover/focus/active/disabled/loading/error | `src/design-system/components/core/Pagination/Pagination.tsx`               |
| DataTable         | Tabular data with sort/loading | columns, rows, loading, onSort                    | default/compact/striped    | default/hover/focus/active/disabled/loading/error | `src/design-system/components/core/DataTable/DataTable.tsx`                 |

## State Diagram (Canonical)

```mermaid
stateDiagram-v2
  [*] --> Default
  Default --> Hover: pointer enters
  Hover --> Default: pointer leaves
  Default --> Focus: keyboard Tab
  Focus --> Active: Enter/Space/click
  Active --> Default: action completed
  Default --> Disabled: disabled=true
  Disabled --> Default: disabled=false
  Default --> Loading: loading=true
  Loading --> Default: loading=false
  Default --> Error: error set
  Error --> Default: error cleared
```

## Accessibility Matrix

| Component Group                                                                               | ARIA roles                                             | Keyboard behavior                                  | Focus management                                      |
| --------------------------------------------------------------------------------------------- | ------------------------------------------------------ | -------------------------------------------------- | ----------------------------------------------------- |
| Form controls (TextInput/TextAreaField/SelectField/CheckboxField/RadioGroupField/SwitchField) | textbox, combobox, checkbox, radiogroup, radio, switch | Native typing + arrow/space/enter where applicable | focus-visible ring + aria-invalid/aria-checked wiring |
| Messaging (AlertBanner/ValidationMessage/Toast)                                               | status, alert                                          | Tab to actionable controls only                    | No forced focus except critical alerts                |
| Disclosure & navigation (DisclosurePanel/Tabs/Pagination)                                     | button, region, tablist, tab, tabpanel, navigation     | Enter/Space and Arrow/Home/End patterns            | Roving tabindex for tab/radio-like controls           |
| Overlay (ModalDialog)                                                                         | dialog, alertdialog                                    | Escape + Tab loop                                  | Initial focus set, focus trap, return focus on close  |
| Layout (GlassPanel/SectionHeader/DataTable)                                                   | region/article/heading/table                           | Mostly passive unless interactive children         | Visible tokenized focus for interactive descendants   |

## Component Accessibility Checklist

1. Expose semantic role or rely on correct native element.
1. Provide keyboard-equivalent behavior for every pointer action.
1. Keep visible focus indicators (no outline removal without replacement).
1. Link validation/help text via aria-describedby where relevant.
1. Respect reduced-motion preference and avoid decorative motion overload.

## i18n and RTL Rules

1. All visible strings must be externalized in locale namespaces.
1. No hardcoded left/right in logic; use logical properties and mirrored icons where required.
1. Date, number, and currency formatting must be locale-aware for table and message components.

## Performance Notes

1. Memoize expensive derivations (table rows, option maps, pagination ranges).
1. Virtualize large collections (SelectField/DataTable) when item count crosses practical thresholds.
1. Defer heavy panel/dialog content until visible.
1. Keep state local to component boundary unless cross-component orchestration is required.

## Recommended Test Coverage

1. Unit: render paths, prop-driven variants, state toggles.
1. Integration: keyboard interaction flows, focus movement, validation wiring.
1. Accessibility: role/aria assertions, focus-visible checks, reduced-motion compatibility.
1. RTL: layout direction and key navigation parity for tabs/radios/pagination.

## Notes

- Full per-component API/state/a11y/performance/i18n/test detail lives in `step-5-core-component-specs.json`.
- Skeleton files are intentionally lightweight and token-ready; implement variant details incrementally per feature rollout.
