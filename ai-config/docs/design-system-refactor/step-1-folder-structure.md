# Step 1 — Folder Structure & Naming Conventions

**Input:** Step 0 `ProjectMetadata`  
**Authority:** `DESIGN.md` (token source-of-truth), `ai-docs/architecture.md` (31-System Mesh), `ai-docs/file-map.md`  
**Acceptance criteria:**

- All import paths resolve in production build (`npm run typecheck && npm run build`).
- Every public surface is tree-shakeable via named exports.
- No naming collisions across features, shared components, or design tokens.
- All new artefacts are co-located with their siblings (types, validation, tests, stories).

---

## 1. FolderTree

```text
/home/iblu/ALIEN                         ← workspace root (single-app)
│
├── src/
│   │
│   ├── app/                            ← Next.js App Router (SSR / ISR / API)
│   │   ├── [locale]/
│   │   │   ├── (marketing)/            ← public locale-scoped marketing pages
│   │   │   │   ├── layout.tsx
│   │   │   │   ├── page.tsx
│   │   │   │   ├── zabiegi/
│   │   │   │   │   ├── [slug]/
│   │   │   │   │   │   ├── page.tsx
│   │   │   │   │   │   └── [location]/
│   │   │   │   │   │       └── page.tsx
│   │   │   │   ├── zespol/
│   │   │   │   └── ...
│   │   │   └── (admin)/                ← protected admin pages
│   │   │       ├── layout.tsx
│   │   │       └── dashboard/
│   │   ├── (country-markets)/          ← international SEO satellite pages
│   │   │   ├── _shared/
│   │   │   ├── breast-augmentation/
│   │   │   └── ...
│   │   ├── api/                        ← 186 route handlers; NEVER import UI here
│   │   │   ├── auth/
│   │   │   ├── bookings/
│   │   │   ├── health/
│   │   │   └── ...
│   │   ├── i18n/                       ← next-intl configuration
│   │   │   ├── request.ts
│   │   │   └── routing.ts
│   │   ├── providers/                  ← React provider tree
│   │   │   └── index.tsx
│   │   ├── global-error.tsx
│   │   ├── layout.tsx                  ← root layout
│   │   └── robots.ts
│   │
│   ├── design-system/  ◀──────────────── NEW canonical design-system boundary
│   │   │                                 Imported as `@/design-system`
│   │   ├── tokens/                     ← design token layer (single source after DESIGN.md)
│   │   │   ├── brand.tokens.json       ← ALIEN brand colour palette
│   │   │   ├── spacing.tokens.json     ← 4px/8px grid
│   │   │   ├── typography.tokens.json  ← font families, sizes, weights
│   │   │   ├── animation.tokens.json   ← easing, duration, keyframes
│   │   │   ├── layout.tokens.json      ← radius, padding, blur, shadow
│   │   │   ├── index.ts                ← typed re-export of all tokens
│   │   │   └── types.ts                ← TokenKey, SemanticTokenKey TypeScript helpers
│   │   │
│   │   ├── primitives/                 ← headless interaction layer (zero visual opinion)
│   │   │   ├── Button/
│   │   │   │   ├── Button.tsx
│   │   │   │   ├── Button.test.tsx
│   │   │   │   ├── Button.stories.tsx
│   │   │   │   └── index.ts
│   │   │   ├── Input/
│   │   │   ├── Select/
│   │   │   ├── Dialog/
│   │   │   ├── Disclosure/
│   │   │   └── index.ts
│   │   │
│   │   ├── components/                 ← ALIEN-branded atoms & molecules
│   │   │   ├── GlassPanel/             ← migrated from src/components/shared/GlassPanel
│   │   │   │   ├── GlassPanel.tsx
│   │   │   │   ├── GlassPanel.variants.ts   ← cva() variant map
│   │   │   │   ├── GlassPanel.test.tsx
│   │   │   │   ├── GlassPanel.stories.tsx
│   │   │   │   └── index.ts
│   │   │   ├── DecorativeLine/
│   │   │   ├── LuxuryDivider/
│   │   │   ├── SectionHeader/
│   │   │   ├── HeroSection/
│   │   │   ├── Modal/
│   │   │   └── index.ts
│   │   │
│   │   ├── patterns/                   ← organism-level reusable patterns
│   │   │   ├── ConsultationCTA/
│   │   │   ├── TrustBadgeRow/
│   │   │   ├── SurgeonCard/
│   │   │   ├── ProcedureCard/
│   │   │   ├── TestimonialCard/
│   │   │   └── index.ts
│   │   │
│   │   ├── motion/                     ← shared motion primitives (migrated from src/motion)
│   │   │   ├── variants.ts             ← shared Framer Motion variant presets
│   │   │   ├── ScrollReveal.tsx
│   │   │   └── index.ts
│   │   │
│   │   ├── icons/                      ← icon layer (migrated from src/icons + src/components/icons)
│   │   │   ├── HelixIcon.tsx
│   │   │   ├── LiquidClinicalIcon.tsx
│   │   │   └── index.ts
│   │   │
│   │   ├── a11y/                       ← accessibility scaffolding
│   │   │   ├── SkipToContent.tsx
│   │   │   ├── VisuallyHidden.tsx
│   │   │   ├── FocusTrap.tsx
│   │   │   ├── LiveRegion.tsx          ← aria-live for dynamic announcements
│   │   │   └── index.ts
│   │   │
│   │   └── index.ts                    ← public barrel for the entire design system
│   │
│   ├── features/                       ← domain feature modules (EXISTING, stabilised)
│   │   │                                 Imported as `@/features/{name}` or `@domains/{name}`
│   │   ├── auth/
│   │   │   ├── api/
│   │   │   ├── components/
│   │   │   ├── services/
│   │   │   ├── types/
│   │   │   ├── validation/
│   │   │   ├── __tests__/              ← unit + integration tests
│   │   │   ├── __stories__/            ← Storybook stories (co-located)
│   │   │   └── index.ts
│   │   ├── booking/          (same shape as above)
│   │   ├── procedures/       (same shape)
│   │   ├── price-management/ (same shape)
│   │   ├── seo/              (same shape)
│   │   ├── content/          (same shape)
│   │   ├── news/             (same shape)
│   │   ├── medical-travel/   (same shape)
│   │   ├── agent-platform/   (same shape)
│   │   └── index.ts
│   │
│   ├── domains/                        ← DDD domain modules (EXISTING: seo, content)
│   │   ├── seo/
│   │   ├── content/
│   │   ├── medical-travel/
│   │   └── price-management/
│   │
│   ├── server/                         ← backend layer (EXISTING, no SSR component imports)
│   │   ├── controllers/
│   │   ├── services/
│   │   ├── repositories/
│   │   ├── validators/
│   │   ├── security/
│   │   ├── integrations/
│   │   └── utils/
│   │
│   ├── lib/                            ← cross-cutting utilities (non-component, non-UI)
│   │   ├── cache/
│   │   ├── performance/
│   │   ├── pricing/
│   │   ├── security/
│   │   ├── analytics/
│   │   ├── cookies/
│   │   └── ...
│   │
│   ├── hooks/                          ← shared React hooks (not feature-specific)
│   ├── contexts/                       ← shared React contexts
│   ├── stores/                         ← Zustand stores
│   ├── i18n/
│   │   └── locales/
│   │       ├── pl.json
│   │       ├── en.json
│   │       └── de.json
│   ├── styles/                         ← global CSS (animations, utilities, responsive)
│   ├── types/                          ← global TypeScript declarations
│   ├── constants/
│   ├── utils/
│   └── workers/
│
├── tests/                              ← Playwright E2E tests (separate from unit)
├── .storybook/                         ← Storybook configuration
│   ├── main.ts
│   ├── preview.ts
│   └── theme.ts                        ← ALIEN Storybook theme (uses design tokens)
├── scripts/
│   ├── ci/
│   ├── security/
│   └── tokens/                         ← NEW: token generation / validation scripts
│       ├── validate-tokens.ts
│       └── generate-css-vars.ts
├── ai-docs/
│   └── design-system-refactor/        ← this refactor's artefacts
├── DESIGN.md                           ← canonical token authority (DO NOT REMOVE)
└── ...config files
```

### Module Boundaries

| Boundary          | Import Alias         | May Import From                                           | Must NOT Import From                                                              |
| ----------------- | -------------------- | --------------------------------------------------------- | --------------------------------------------------------------------------------- |
| `design-system`   | `@/design-system`    | `src/lib`, `src/types`, external npm                      | `src/features`, `src/server`, `src/app/api`                                       |
| `features/{name}` | `@/features/{name}`  | `@/design-system`, `@/lib`, `@/hooks`, `@/contexts`       | Other features (use shared hooks/contexts/events instead), `src/server` internals |
| `server`          | (server-import only) | `src/db`, `src/lib`, `src/features/*/types`               | Any React component, `src/design-system`                                          |
| `app` (pages)     | N/A (file-system)    | `@/design-system`, `@/features`, `@/server` (server-only) | `src/server` in client components                                                 |
| `lib`             | `@/lib`              | External npm only                                         | `@/design-system`, `@/features`                                                   |

---

## 2. Naming Schema

See `step-1-naming-schema.json` for the machine-readable version. Human-friendly summary below.

### Files

| Category           | Pattern                  | Example                  | Rationale                             |
| ------------------ | ------------------------ | ------------------------ | ------------------------------------- |
| React component    | `PascalCase.tsx`         | `GlassPanel.tsx`         | Universal React convention            |
| Component variants | `PascalCase.variants.ts` | `GlassPanel.variants.ts` | Keeps cva/CVA logic separate from JSX |
| Component test     | `PascalCase.test.tsx`    | `GlassPanel.test.tsx`    | Vitest auto-discovery, co-located     |
| Component story    | `PascalCase.stories.tsx` | `GlassPanel.stories.tsx` | Storybook autodocs, co-located        |
| Utility / helper   | `camelCase.ts`           | `formatPrice.ts`         | No JSX, no default export             |
| Hook               | `useCamelCase.ts`        | `useGlassPanel.ts`       | `use` prefix required                 |
| Context            | `PascalCaseContext.tsx`  | `ThemeContext.tsx`       | Context suffix                        |
| Store (Zustand)    | `camelCaseStore.ts`      | `financialStore.ts`      | Store suffix                          |
| Type-only module   | `camelCase.types.ts`     | `booking.types.ts`       | Pure TypeScript interfaces/enums      |
| Validation schema  | `camelCase.schema.ts`    | `booking.schema.ts`      | Zod schemas                           |
| API route handler  | `route.ts`               | `route.ts`               | Next.js App Router convention         |
| Token file         | `kebab-case.tokens.json` | `brand.tokens.json`      | Design-token standard                 |

### Components

| Category                | Pattern                                  | Example                          |
| ----------------------- | ---------------------------------------- | -------------------------------- |
| Atom (single-purpose)   | `PascalCase`                             | `Button`, `Input`, `Badge`       |
| Molecule (compound)     | `PascalCaseGroup`                        | `InputGroup`, `ButtonGroup`      |
| Organism (page section) | `PascalCaseSection` or `PascalCaseCard`  | `HeroSection`, `SurgeonCard`     |
| Layout wrapper          | `PascalCaseLayout`                       | `AdminLayout`, `PublicLayout`    |
| Page component          | `PascalCasePage` (file: `page.tsx`)      | Not exported by name             |
| 3D / WebGL              | `PascalCase3D` or `PascalCaseBackground` | `PremiumBackground`, `Gallery3D` |
| Error boundary          | `PascalCaseBoundary`                     | `WebGLErrorBoundary`             |

### Design Tokens

| Category            | Pattern                | Example                                        |
| ------------------- | ---------------------- | ---------------------------------------------- |
| Colour raw          | `brand-{name}-{shade}` | `brand-plum-deep`, `brand-champagne`           |
| Colour semantic     | `{role}-{modifier}`    | `text-primary`, `border-glass`                 |
| CSS variable        | `--{category}-{name}`  | `--brand-plum-deep`, `--panel-backdrop-filter` |
| Tailwind extension  | `{category}.{name}`    | `colors.beige.richest`, `borderRadius.4xl`     |
| Token constant (TS) | `UPPER_SNAKE_CASE`     | `BRAND_COLOURS`, `ANIMATION_TOKENS`            |

### Variants & Slots

| Category                  | Pattern              | Example                          | Notes                    |
| ------------------------- | -------------------- | -------------------------------- | ------------------------ |
| Component variant key     | `camelCase`          | `size`, `intent`, `elevation`    | cva variant name         |
| Variant value             | `kebab-case`         | `primary`, `ghost`, `glass-soft` | cva variant value        |
| Slot (compound component) | `{Component}.{Slot}` | `Modal.Title`, `Modal.Body`      | Named exports from index |
| Data attribute            | `data-{slot}`        | `data-slot="trigger"`            | Used for CSS scoping     |

---

## 3. Cross-cutting Conventions

### Test Scaffolding

```
src/design-system/components/GlassPanel/
├── GlassPanel.tsx
├── GlassPanel.test.tsx    ← Vitest + @testing-library/react
└── GlassPanel.stories.tsx ← Storybook CSF3

src/features/booking/
└── __tests__/
    ├── BookingWidget.test.tsx
    └── bookingService.test.ts

tests/                      ← Playwright E2E only
└── booking-flow.spec.ts
```

**Rules:**

- Unit/component tests: co-located `*.test.tsx` (Vitest + jsdom, @testing-library).
- Integration tests: co-located `__tests__/` folder inside the feature module.
- E2E tests: top-level `tests/` folder (Playwright, never in `src/`).
- Stories: co-located `*.stories.tsx` inside component folder.

### Storybook Placement

```
.storybook/
├── main.ts          ← glob: `src/design-system/**/*.stories.tsx`
│                             `src/features/**/__stories__/*.stories.tsx`
├── preview.ts       ← import design tokens, i18n provider, ThemeConfigContext
└── theme.ts         ← ALIEN branded Storybook UI

src/design-system/components/GlassPanel/GlassPanel.stories.tsx
src/features/booking/__stories__/BookingWidget.stories.tsx
```

### i18n Scaffolding

- All user-facing string literals live in locale JSON files: `src/i18n/locales/{locale}.json`.
- Components receive translated strings via `useTranslations('namespace')` — never inline strings.
- Namespace mirrors the feature module name: `auth.*`, `booking.*`, `procedures.*`.
- Shared UI strings (error messages, ARIA labels) go in `src/i18n/locales/{locale}.json` under `ui.*`.

```ts
// Pattern: always pass t('key') rather than hardcoded strings
const t = useTranslations('booking');
<button aria-label={t('a11y.closeModal')}>
```

### Accessibility Scaffolding

- All interactive components must include `aria-*` attributes (see template in Step 2).
- Focus ring: use `focus-visible:ring-2 focus-visible:ring-[var(--brand-champagne)] focus-visible:ring-offset-2`.
- All form fields: `<label htmlFor>` or `aria-label`, never rely only on placeholder.
- Modals: `FocusTrap` from `@/design-system/a11y` (wraps all dialog content).
- Live content updates: `LiveRegion` from `@/design-system/a11y`.
- Reduced-motion: pair every Framer Motion animation with `@media (prefers-reduced-motion: reduce)` fallback.
- Touch targets: minimum `44 × 44 px` (WCAG 2.5.5), enforced by utility class `min-touch-target` in `src/styles/utilities.css`.

### Lint / Type Rules

- `@typescript-eslint/no-explicit-any` → error.
- `@typescript-eslint/consistent-type-imports` → error (enforces `import type`).
- `import/no-cycle` → warn (prevents circular deps between features).
- `jsx-a11y` rule set → error (all rules on).
- `react-hooks/exhaustive-deps` → warn.
- Token usage enforcement: custom ESLint rule `no-hardcoded-design-tokens` (see `scripts/tokens/`).

---

## 4. Migration Guidance

### Phase 1 — Shadow Imports (non-breaking, immediate)

For every component currently in `src/components/shared/` re-export it from the new `src/design-system/components/` path. The original file stays untouched.

```ts
// src/design-system/components/GlassPanel/index.ts  (new)
export { GlassPanel } from '@/components/shared/GlassPanel';
export type { GlassPanelProps } from '@/components/shared/GlassPanel';
```

### Phase 2 — Progressive Migration

Migrate one component at a time to the canonical location. Update imports in feature modules using scripted codemods. Delete the old file once all consumers are updated.

```bash
# Run after each component migration to verify no broken imports
npm run typecheck
```

### Phase 3 — Token Consolidation

1. Extract the `ALIEN_TOKEN_REGISTRY` JSON block from `DESIGN.md` into `src/design-system/tokens/brand.tokens.json`.
2. Run `scripts/tokens/generate-css-vars.ts` to emit `src/styles/tokens.generated.css`.
3. Import generated CSS in `src/app/layout.tsx` — replace manual CSS variable declarations.
4. Run `scripts/tokens/validate-tokens.ts` in CI to reject commits that add undocumented tokens.

### Deprecation Inventory

| Old Path                              | New Path                                         | Transition                       |
| ------------------------------------- | ------------------------------------------------ | -------------------------------- |
| `src/components/shared/GlassPanel`    | `@/design-system/components/GlassPanel`          | Shadow re-export → migrate       |
| `src/components/shared/Modal`         | `@/design-system/components/Modal`               | Shadow re-export → migrate       |
| `src/components/shared/SectionHeader` | `@/design-system/components/SectionHeader`       | Shadow re-export → migrate       |
| `src/components/icons/`               | `@/design-system/icons/`                         | Shadow re-export → migrate       |
| `src/motion/`                         | `@/design-system/motion/`                        | Shadow re-export → migrate       |
| `src/components/loading/`             | `@/design-system/components/` (skeleton/spinner) | Evaluate and migrate             |
| `src/data/themePresets.ts`            | `@/design-system/tokens/`                        | Extract tokens → validated JSON  |
| `FuturisticHeroHeader` (alias)        | `FuturisticHeroPanel`                            | Remove alias, use canonical name |
| `IntroPagePanel` (alias)              | `IntroGlassPanel`                                | Remove alias, use canonical name |

---

## 5. Workspace Tooling Recommendations

See `step-1-workspace-config.json` for the machine-readable version.

**Summary:**

- **Package manager:** Keep `npm` (enforced in CI). `pnpm-lock.yaml` exists but conflicts with `npm install --legacy-peer-deps` in Cloudflare. Do not switch package manager mid-project without Cloudflare environment coordination.
- **Monorepo tooling:** Not yet warranted. Single-app architecture with internal module boundaries via `tsconfig.paths` is the correct scope boundary now. If/when the admin dashboard or design system is extracted into a separate deployable, consider `pnpm workspaces` + `Turborepo`.
- **Versioning:** Private app uses `calver` (`2026.03.22`). Design system tokens when published internally should use `semver` with a `@alien/` scope prefix.
- **Storybook:** v10.2.3 (already installed). Activate `@chromatic-com/storybook` for visual regression CI gate.

---

## Acceptance Criteria Checklist

- [ ] `npm run typecheck` — passes with zero errors.
- [ ] `npm run lint` — passes with zero errors (including `jsx-a11y` rules).
- [ ] `npm run build` — produces no tree-shaking warnings for design-system exports.
- [ ] All import paths resolve to exactly one file (no ambiguous barrel re-exports).
- [ ] No cross-feature direct imports (only through `@/design-system` or shared hooks/contexts).
- [ ] `scripts/tokens/validate-tokens.ts` passes in CI.
- [ ] Storybook builds with `npm run build:storybook`.
