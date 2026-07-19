# Pricing System

## Overview

The ALIEN pricing system provides a unified, transparent price list for all procedures across the platform. It supports:

- Doctor-specific pricing overrides
- Multi-currency display (PLN, EUR, USD, GBP)
- NBP exchange rate integration
- Real-time SSE updates
- URL-synced filtering
- Category-based navigation with metadata

---

## Page Structure

### /cennik Route

| File                                                                          | Purpose                                                              |
| ----------------------------------------------------------------------------- | -------------------------------------------------------------------- |
| `src/app/[locale]/(marketing)/cennik/page.tsx`                                | Main price list page (374 lines) - SSR with Performance Orchestrator |
| `src/app/[locale]/(marketing)/cennik/actions.ts`                              | Server actions for currency preference                               |
| `src/app/[locale]/(marketing)/cennik/PriceListWebVitalsDebugPortalClient.tsx` | Debug portal for Web Vitals                                          |

**Key Exports:**

- `generateMetadata()` - SEO metadata per locale
- `orchestratePriceListDataFetch()` - Tiered caching orchestration

---

## Unified Price List Components

### Main Container

| File                                               | Lines         | Purpose           |
| -------------------------------------------------- | ------------- | ----------------- |
| `src/components/UnifiedPriceList.tsx`              | 1144          | Main orchestrator |
| `src/components/UnifiedPriceListServerWrapper.tsx` | SSR wrapper   |
| `src/components/UnifiedPriceListClientIsland.tsx`  | Client island |

### Central Export

`src/components/pricing/index.ts` - 104 exports including:

- `PricingHeaderPanel` - Header with doctor selection
- `DoctorSelectionCards` - Doctor avatar strip
- `CategoryList`, `CategoryCardHeader` - Category navigation
- `PremiumSelect`, `ViewToggle` - UI controls
- `ListView`, `PriceOverview` - Price display modes
- `PriceTag`, `ScopeBadge` - Price badges
- `InfoTooltip`, `FilterSummary` - Info components

---

## Pricing Components (`src/components/pricing/`)

### Category & Grouping

| File                    | Exports                                            | Purpose                                 |
| ----------------------- | -------------------------------------------------- | --------------------------------------- |
| `categoryGrouping.ts`   | `groupProceduresBySubcategory()`                   | Groups procedures by subcategory        |
| `categoryMetadata.ts`   | `CATEGORY_METADATA`, `getCategoryMetadataEntry()`  | Category metadata (subtitles, keywords) |
| `priceListViewModel.ts` | `flattenCategoriesToRows()`, `sortPriceListRows()` | View model operations                   |

### Doctor Display

| File                       | Exports                                                | Purpose                            |
| -------------------------- | ------------------------------------------------------ | ---------------------------------- |
| `doctorDisplayOrdering.ts` | `sortDoctorsForDisplay()`, `dedupeDoctorsForDisplay()` | Doctor ordering                    |
| `priceScopeHeuristics.ts`  | `deriveScopeBadge()`, `buildScopeBadgeMap()`           | Scope badges (popular, full scope) |

### Filters & Controls

| File                     | Exports                                                      | Purpose              |
| ------------------------ | ------------------------------------------------------------ | -------------------- |
| `priceListFilters.tsx`   | `usePriceListFilterUrlSync()`, `buildPriceListFilterChips()` | URL-synced filtering |
| `CurrencySelector.tsx`   | Currency selection UI                                        |
| `ProcedureSearchBar.tsx` | Search functionality                                         |
| `FilterSummary.tsx`      | Active filter display                                        |

### Views & Display

| File                      | Exports           | Purpose |
| ------------------------- | ----------------- | ------- |
| `ListView.tsx`            | Table view        |
| `PriceOverview.tsx`       | Card view         |
| `PhysicianComparison.tsx` | Doctor comparison |
| `PriceTag.tsx`            | Price rendering   |
| `ScopeBadge.tsx`          | Scope badges      |
| `InfoTooltip.tsx`         | Tooltip component |

### Typography & Design

| File                 | Exports                                       | Purpose          |
| -------------------- | --------------------------------------------- | ---------------- |
| `tokens.ts`          | `pricingTokens`                               | Design tokens    |
| `priceTypography.ts` | `priceLockupToken()`, `priceLockupFontSize()` | Typography scale |

### Interactive Components

| File                            | Purpose                   |
| ------------------------------- | ------------------------- |
| `PriceListInteractivePanel.tsx` | Search, filters, currency |
| `PriceListIntroSection.tsx`     | Intro section             |
| `DecisionHelper.tsx`            | Decision helper           |

### Utilities

| File                      | Exports                                              | Purpose                |
| ------------------------- | ---------------------------------------------------- | ---------------------- |
| `decisionHelperConfig.ts` | `NOSE_DECISION_PROBLEMS`, `resolveDecisionProblem()` | Decision helper config |

---

## Hooks

| File                                     | Exports                       | Purpose                                                 |
| ---------------------------------------- | ----------------------------- | ------------------------------------------------------- |
| `src/hooks/usePriceListSSE.ts`           | `usePriceListSSE()`           | SSE live updates (`/api/procedures/price-list/updates`) |
| `src/hooks/usePersistedExpandedKeys.ts`  | `usePersistedExpandedKeys()`  | Session storage persistence                             |
| `src/hooks/usePriceListServerData.ts`    | `usePriceListServerData()`    | Server data hydration                                   |
| `src/hooks/usePersistedPriceListView.ts` | `usePersistedPriceListView()` | View preference                                         |
| `src/hooks/usePricelistAnimations.ts`    | `usePricelistAnimations()`    | Animation config                                        |

---

## Server Services

| File                                                  | Exports                                    | Purpose                     |
| ----------------------------------------------------- | ------------------------------------------ | --------------------------- |
| `src/server/services/priceManagementService.ts`       | `listPriceEntries()`, `updatePriceEntry()` | Admin CRUD                  |
| `src/server/services/proceduresService.ts`            | `listProcedures()`, `getProcedureBySlug()` | Procedure management        |
| `src/server/services/procedureDoctorPricesService.ts` | `listPricingDoctorsInService()`            | Doctor pricing              |
| `src/server/services/priceListOrchestratorService.ts` | `createPriceListOrchestratorService()`     | Tiered caching (TIER 1/2/3) |
| `src/server/services/priceListLegacyFetcher.ts`       | `fetchCennikDataLegacy()`                  | Legacy API                  |
| `src/server/services/priceAuditService.ts`            | `recordPriceAuditEntry()`                  | Audit logging               |

---

## State Management (Zustand)

| File                                       | Store                        | Purpose          |
| ------------------------------------------ | ---------------------------- | ---------------- |
| `src/stores/cennikFiltersStore.ts`         | `cennikFiltersStore`         | Filter state     |
| `src/stores/cennikViewPreferencesStore.ts` | `cennikViewPreferencesStore` | View preferences |
| `src/stores/cennikLiveStore.ts`            | `cennikLiveStore`            | Live SSE state   |
| `src/stores/cennikUiStore.ts`              | `cennikUiStore`              | UI state         |

---

## API Routes

### Public Routes

| Endpoint                             | Purpose              |
| ------------------------------------ | -------------------- |
| `/api/procedures/price-list`         | Price list data      |
| `/api/procedures/doctors`            | Pricing doctors      |
| `/api/procedures/price-list/updates` | SSE for live updates |

### Admin Routes

| Endpoint                          | Purpose         |
| --------------------------------- | --------------- |
| `/api/price-management`           | Admin CRUD      |
| `/api/price-management/[id]`      | Single entry    |
| `/api/price-management/duplicate` | Duplicate entry |
| `/api/price-management/archive`   | Archive/restore |

### Exchange Rates

| Endpoint                       | Purpose             |
| ------------------------------ | ------------------- |
| `/api/exchange-rates/`         | Current rates (NBP) |
| `/api/exchange-rates/settings` | Margin/rounding     |

---

## Database Schema

### Core Tables

| Table                            | Purpose                                 |
| -------------------------------- | --------------------------------------- |
| `priceCatalogEntries`            | Main price catalog (exact/range prices) |
| `priceCatalogAdditionalFields`   | Additional fields (`priceIncludes`)     |
| `priceCatalogAdditionalCosts`    | Additional costs                        |
| `priceCatalogDoctorOverrides`    | Doctor-specific overrides               |
| `priceHistory`                   | Historical prices                       |
| `priceAuditLog`                  | Audit trail                             |
| `priceManagerCategoryOptions`    | Admin category options                  |
| `priceManagerSubcategoryOptions` | Admin subcategory options               |
| `doctor_procedure_prices`        | Legacy override table                   |

---

## Type Definitions

From `src/services/api.ts`:

```typescript
interface PriceCategory {
    category: string;
    categoryCanonical?: string;
    items: PriceItem[];
}

interface PriceListMeta {
    baseCurrency: 'PLN';
    requestedCurrency: DisplayCurrency;
    effectiveCurrency: DisplayCurrency;
    rateSource: string | null;
    ratesFetchedAt: string | null;
    ratesStale: boolean;
    fallbackApplied: boolean;
    marginBps: number;
}

interface PricingDoctor {
    id: number;
    name: string;
    title?: string | null;
    specialization?: string | null;
    image_url?: string | null;
    override_count?: number;
    procedure_count?: number;
}
```

---

## Design System

### Typography Scale

| Role        | Size                              | Weight  |
| ----------- | --------------------------------- | ------- |
| Title       | `clamp(1.5rem, 3vw, 2.25rem)`     | 700     |
| Subtitle    | `clamp(0.875rem, 1.5vw, 0.94rem)` | 400     |
| Eyebrow     | `0.625rem` (10px)                 | 700, UC |
| Card value  | `clamp(1rem, 1.5vw, 1.2rem)`      | 900     |
| Doctor name | `0.8125rem` (13px)                | 600     |

### Colour Palette

**Plum:**

- `plumDeep`: `#775262` (primary accent)
- `plumDark`: `#5B3B4A` (headings)
- `plumDarker`: `#3F212E` (darkest text)

**Warm:**

- `surfaceWarm1`: `#FFFDFA`
- `surfaceWarm2`: `#FCF8F2`
- `surfaceWarm3`: `#FAF5EE`

**Champagne:**

- `champagne`: `#CEA378`
- `champagneDark`: `#B8845A`

---

## Module Documentation

| File                                                           | Purpose                |
| -------------------------------------------------------------- | ---------------------- |
| `src/components/pricing/CATEGORY_UX_LOGIC.md`                  | Category navigation UX |
| `src/components/pricing/DESIGN_SYSTEM.md`                      | Design tokens          |
| `src/components/pricing/PRICE_DISPLAY_GUIDE.md`                | Price display rules    |
| `src/components/pricing/UNIFIED_PRICELIST_FRONTEND_CONTENT.md` | Content contract       |
| `src/components/pricing/TEST_PLAN.md`                          | Test plan              |

---

## Performance Features

- **Performance Orchestrator**: TIER 1/2/3 caching
- **SSE**: Real-time updates (revision-based)
- **ISR**: 30 min for procedure categories, pricing doctors
- **Skeleton shells**: During hydration
- **Deferred components**: Dynamic imports for non-critical parts

---

## Currency Support

- **Base**: PLN (via NBP exchange rates)
- **Display**: EUR, USD, GBP
- **Margins**: Configurable per currency
- **Rounding**: Configurable display rounding

---

## Key Integrations

- **NBP Exchange Rates**: Live rate fetching
- **Price Audit**: Full audit trail
- **SEO**: Locale-specific metadata
- **Schema.org**: MedicalClinic, MedicalProcedure

---

## Files Reference

### Main Components

- `/home/iblu/ALIEN/src/components/UnifiedPriceList.tsx`
- `/home/iblu/ALIEN/src/components/UnifiedPriceListServerWrapper.tsx`
- `/home/iblu/ALIEN/src/components/UnifiedPriceListClientIsland.tsx`
- `/home/iblu/ALIEN/src/components/pricing/index.ts` (104 exports)

### Page

- `/home/iblu/ALIEN/src/app/[locale]/(marketing)/cennik/page.tsx`
- `/home/iblu/ALIEN/src/app/[locale]/(marketing)/cennik/actions.ts`

### Hooks

- `/home/iblu/ALIEN/src/hooks/usePriceListSSE.ts`
- `/home/iblu/ALIEN/src/hooks/usePersistedExpandedKeys.ts`

### Server

- `/home/iblu/ALIEN/src/server/services/priceManagementService.ts`
- `/home/iblu/ALIEN/src/server/services/proceduresService.ts`
- `/home/iblu/ALIEN/src/server/services/priceListOrchestratorService.ts`

### Stores

- `/home/iblu/ALIEN/src/stores/cennikFiltersStore.ts`
- `/home/iblu/ALIEN/src/stores/cennikViewPreferencesStore.ts`
- `/home/iblu/ALIEN/src/stores/cennikLiveStore.ts`
- `/home/iblu/ALIEN/src/stores/cennikUiStore.ts`
