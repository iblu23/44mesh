# Step 4: UI Primitives & Styling Guardrails

## Objective

Prevent design drift while scaling primitives from Step 3 token bundles.

## GuardrailRules

### 1) Lint Rules

Use ESLint restrictions to enforce stable imports and token-safe styling.

- Enforce barrel-only consumption from `@/design-system` in feature/page code.
- Block deep imports such as `@/design-system/components/*` and `@/design-system/primitives/*` outside the design-system boundary.
- Flag direct hex colors in feature and page layers (review-level check if strict lint is too noisy).

### 2) Code Review Checklist

For every UI PR:

1. Primitives:

- Does it reuse an existing primitive before creating a new component?
- Are semantic variants used instead of bespoke class clusters?

1. Tokens:

- Are spacing, color, shadow, and motion values tokenized?
- Are there any raw hex values or hardcoded timing constants?

1. Accessibility:

- Focus-visible states are present and tokenized.
- Reduced-motion behavior is respected.
- High-contrast readability remains intact.

1. Composition:

- Import path uses `@/design-system` barrel.
- No feature-level primitive forks are introduced.

### 3) Drift Detection Criteria

A change is considered drift if any of these occur:

- New raw color literals in feature/page styling where semantic token exists.
- New primitive-like component appears outside `src/design-system/`.
- Feature code deep-imports design-system internals.
- New token added to one theme bundle but missing in the other bundles.

### 4) Governance Hooks

Use these checks in local and CI workflow:

- `npm run tokens:validate` -> validates canonical token files.
- `npm run primitives:validate` -> validates primitive catalog integrity against repo paths.
- `npm run lint` -> catches import/boundary violations.

Recommended CI order:

1. `npm run tokens:validate`
1. `npm run primitives:validate`
1. `npm run lint`
1. `npm run typecheck`

## Composition Model

Use this layering contract:

1. Tokens (`src/design-system/tokens/**`)
1. Primitives (`src/design-system/primitives/**`, `src/design-system/a11y/**`, `src/design-system/motion/**`)
1. Components (`src/design-system/components/**`)
1. Features (`src/features/**`)
1. Routes (`src/app/**`)

Never invert this dependency flow.
