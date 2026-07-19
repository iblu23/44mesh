# Step 3: Design Tokens & Theming

This step extends the Step 2 token foundation with typed theme bundles and runtime guidance.

## Deliverables

### TokensJSON

- `src/design-system/tokens/themes/lightTheme.tokens.json`
- `src/design-system/tokens/themes/darkTheme.tokens.json`
- `src/design-system/tokens/themes/highContrastTheme.tokens.json`

Each bundle includes all required categories:

- spacing
- colors
- typography
- shadows
- zIndex
- motion

### TokensTS

Typed schema and runtime exports:

- `src/design-system/tokens/types.ts`
- `src/design-system/tokens/themes/index.ts`
- `src/design-system/tokens/index.ts`

## Token Schema

```ts
export type ThemeBundleName = 'light' | 'dark' | 'high-contrast';

export type ThemeTokenCategory =
    | 'spacing'
    | 'colors'
    | 'typography'
    | 'shadows'
    | 'zIndex'
    | 'motion';

export interface ThemeTokenEntry {
    value: string;
    comment?: string;
}

export type ThemeTokenMap = Record<string, ThemeTokenEntry>;

export interface ThemeBundle {
    name: ThemeBundleName;
    categories: Record<ThemeTokenCategory, ThemeTokenMap>;
}
```

## Reusability Constraints

- Token keys are semantic and category-local (`text-primary`, `elevation-2`, `duration-base`).
- Features must consume from `@/design-system` or `@/design-system/tokens`; no feature-local token forks.
- New tokens must be added to all three bundles (`light`, `dark`, `high-contrast`).
- Motion tokens must have reduced-motion-compatible equivalents.

## ThemeBundles

Export path:

- `src/design-system/tokens/themes/index.ts`

Available exports:

- `lightTheme`
- `darkTheme`
- `highContrastTheme`
- `themeBundles`
- `getThemeBundle(theme)`

## CSSVariableStrategies

| Category   | CSS var prefix        | Example var              | Fallback rule                                                 |
| ---------- | --------------------- | ------------------------ | ------------------------------------------------------------- |
| colors     | `--color-`            | `--color-text-primary`   | fallback to current `--text-primary` until migration finishes |
| spacing    | `--space-`            | `--space-space-4`        | fallback to Tailwind spacing scale (`theme.spacing[4]`)       |
| typography | `--font-` / `--type-` | `--type-font-size-base`  | fallback to existing `--font-body`, `--font-heading`          |
| shadows    | `--shadow-`           | `--shadow-elevation-2`   | fallback to hardcoded safe shadow for unsupported vars        |
| zIndex     | `--z-`                | `--z-z-modal`            | fallback to numeric constants in component layer              |
| motion     | `--motion-`           | `--motion-duration-base` | fallback to `250ms` and standard ease                         |

### Mapping strategy

1. JSON theme bundle is source of truth.
2. Build script generates CSS custom properties.
3. Runtime applies theme bundle by writing vars to `:root`.
4. Existing vars remain as compatibility aliases during migration.

## ConsumptionExamples

### Tailwind

```ts
// tailwind.config.js
extend: {
  colors: {
    primary: 'var(--color-brand-primary)',
    foreground: 'var(--color-text-primary)',
  },
  boxShadow: {
    panel: 'var(--shadow-elevation-2)',
  },
  zIndex: {
    modal: 'var(--z-z-modal)',
  },
  transitionDuration: {
    base: 'var(--motion-duration-base)',
  }
}
```

### CSS-in-JS

```ts
const card = {
    padding: 'var(--space-space-4)',
    color: 'var(--color-text-primary)',
    background: 'var(--color-bg-surface)',
    boxShadow: 'var(--shadow-elevation-1)',
    transition: 'transform var(--motion-duration-base) var(--motion-ease-standard)',
};
```

### Utility-first workflow

```tsx
<div className="bg-[var(--color-bg-surface)] text-[var(--color-text-primary)] shadow-[var(--shadow-elevation-1)] p-[var(--space-space-4)]" />
```

## Responsive/Adaptive Strategy

- Keep token values scalar and semantic; do not encode breakpoints into token names.
- Use breakpoint mapping in components/utilities:
    - `mobile`: `space-3`
    - `tablet`: `space-4`
    - `desktop`: `space-6`
- Typography scales should use `clamp()` where needed for hero/marketing headings.

## Examples

### Color ramp (plum/champagne direction)

- plum-900: `#3F212E`
- plum-700: `#5B3B4A`
- plum-600: `#775262`
- champagne-500: `#CEA378`
- champagne-300: `#E2C39D`

### Typography scale

- sm: `0.875rem`
- base: `1rem`
- lg: `1.125rem`
- line-height body: `1.6` to `1.7` (HC)

### Spacing rules

- Base grid: 4px
- Core ramp: 4, 8, 12, 16, 24, 32

### Elevation system

- elevation-1: subtle cards
- elevation-2: raised panels
- elevation-3: floating overlays

## AccessibilityGuidance

### High contrast

- Use `highContrastTheme` when user enables higher contrast preference.
- Replace low-alpha borders with solid borders.
- Prefer opaque surfaces over translucent glass.
- Keep focus ring token explicit (`focus-ring`) and always visible.

### Focus visibility

- Ensure keyboard-visible ring contrast >= 7:1 against surrounding surface.
- Never remove focus outlines without replacing with tokenized ring styles.

### Reduced motion

- If reduced-motion is requested, map durations to near-zero and easings to linear.
- Disable shimmer/parallax and long-duration decorative animation.

## Migration Notes

1. Introduce theme category vars alongside current vars (alias phase).
2. Update design-system primitives first (`Button`, `GlassPanel`, motion wrappers).
3. Migrate feature components incrementally.
4. Remove legacy aliases only after no references remain.
5. Keep `tokens:validate` in CI to prevent theme drift.
