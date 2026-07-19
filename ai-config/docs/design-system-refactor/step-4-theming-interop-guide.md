# Step 4: Theming Interop Guide

This guide explains how to combine CSS variables, CSS-in-JS, and utility-first classes while preserving token governance.

## Interop Principles

1. Tokens are source of truth.

- Theme bundles define canonical values.
- Runtime maps them to CSS vars.

1. Primitives own default presentation.

- Features compose primitives instead of redefining style primitives.

1. Utilities are for composition, not token redefinition.

- Utility classes should reference tokenized vars.

## CSS Variables Strategy

Use semantic category prefixes:

- `--color-*`
- `--space-*`
- `--type-*`
- `--shadow-*`
- `--z-*`
- `--motion-*`

Fallback approach:

```css
color: var(--color-text-primary, var(--text-primary));
```

## Tailwind Interop

Map semantic vars in config and consume them in utilities.

```ts
extend: {
  colors: {
    surface: 'var(--color-bg-surface)',
    foreground: 'var(--color-text-primary)',
  },
  boxShadow: {
    panel: 'var(--shadow-elevation-2)',
  },
  transitionDuration: {
    base: 'var(--motion-duration-base)',
  }
}
```

Usage:

```tsx
<div className="bg-[var(--color-bg-surface)] text-[var(--color-text-primary)] shadow-[var(--shadow-elevation-1)] p-[var(--space-space-4)]" />
```

## CSS-in-JS Interop

Use token vars in style objects and avoid hardcoded values.

```ts
const cardStyles = {
    background: 'var(--color-bg-surface)',
    color: 'var(--color-text-primary)',
    padding: 'var(--space-space-4)',
    boxShadow: 'var(--shadow-elevation-1)',
    transition: 'all var(--motion-duration-base) var(--motion-ease-standard)',
};
```

## Plain CSS Interop

Reference token vars directly in component stylesheets.

```css
.card {
    background: var(--color-bg-surface);
    color: var(--color-text-primary);
    border: 1px solid var(--color-border-default);
    box-shadow: var(--shadow-elevation-1);
}
```

## Mixed Workflow Example

- Primitive (`Button`) defines baseline tokenized styles.
- Feature wrapper uses utility classes for layout only.
- Page uses CSS-in-JS for local composition without introducing new raw values.

## Accessibility Interop

High contrast:

- Swap to `highContrastTheme` for users preferring higher contrast.
- Use opaque surfaces and explicit borders.

Reduced motion:

- Motion tokens collapse to near-zero in high-contrast/reduced-motion contexts.
- Decorative animations should be disabled by preference checks.

Focus visibility:

- Always map focus indicators to `--color-focus-ring`.
- Never suppress keyboard focus outlines without replacement.

## Anti-Drift Notes

- If a style needs a value not covered by current semantic tokens, add token first.
- Do not introduce direct brand hex literals in feature/page code.
- If multiple features need the same visual pattern, promote it to a design-system primitive or component.
