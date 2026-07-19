# ALIEN Component Map — Figma Reference

> Auto-generated from codebase analysis. Source: `src/components/`
> Last updated: 2026-03-26

---

## Table of Contents

1. [Component Inventory](#component-inventory)
    - [Primitives](#1-primitives)
    - [Composites](#2-composites)
    - [Layout / Page-Level](#3-layout--page-level)
2. [State Management Components](#state-management-components)
    - [React Query Components](#react-query-components)
    - [Zustand Components](#zustand-components)
3. [UI State Matrix](#ui-state-matrix)
4. [Reuse Frequency](#reuse-frequency-top-20)
5. [State Coverage Gaps](#state-coverage-gaps)
6. [Route Map](#route-map)

---

## Component Inventory

### 1. Primitives

Atomic, reusable building blocks — buttons, inputs, dividers, icons, images, skeletons.

| Component                 | Path                                         | Imports | Notes                                                                                                                                              |
| ------------------------- | -------------------------------------------- | ------: | -------------------------------------------------------------------------------------------------------------------------------------------------- |
| `TransitionLink`          | `src/components/TransitionLink.tsx`          |   **8** | Client-side route transitions                                                                                                                      |
| `SkeletonLoader`          | `src/components/SkeletonLoader.tsx`          |       3 | Generic loading placeholder                                                                                                                        |
| `MagneticButton`          | `src/components/MagneticButton.tsx`          |       1 | Hover-magnetic interaction                                                                                                                         |
| `OptimizedImage`          | `src/components/OptimizedImage.tsx`          |       1 | Next/Image wrapper with optimization                                                                                                               |
| `LuxuryImage`             | `src/components/LuxuryImage.tsx`             |       1 | Photo-filtered image (uses `visualStylesStore`)                                                                                                    |
| `ProgressiveImage`        | `src/components/images/ProgressiveImage.tsx` |       — | LQIP progressive loading                                                                                                                           |
| `ResponsiveImage`         | `src/components/images/ResponsiveImage.tsx`  |       — | Srcset-based responsive                                                                                                                            |
| `HeartbeatSeparator`      | `src/components/HeartbeatSeparator.tsx`      |       1 | Decorative SVG divider                                                                                                                             |
| `LuxuryDivider`           | `src/components/shared/LuxuryDivider.tsx`    |       2 | Gradient decorative line                                                                                                                           |
| `DecorativeLine`          | `src/components/shared/DecorativeLine.tsx`   |       — | Thin accent line                                                                                                                                   |
| `CurrencySelector`        | `src/components/CurrencySelector.tsx`        |       2 | Dropdown with exchange rates (React Query)                                                                                                         |
| `BreadcrumbNav`           | `src/components/BreadcrumbNav.tsx`           |       — | Breadcrumb navigation                                                                                                                              |
| `HelixIcon`               | `src/components/HelixIcon.tsx`               |       — | Brand icon                                                                                                                                         |
| `LiquidClinicalIcon`      | `src/components/LiquidClinicalIcon.tsx`      |       — | Animated clinical icon                                                                                                                             |
| `VirtualizedList`         | `src/components/ui/VirtualizedList.tsx`      |       — | Windowed list rendering                                                                                                                            |
| **Loading Skeletons (5)** | `src/components/loading/`                    |     6+3 | `LuxuryRouteLoading`, `PremiumLoadingOverlay`, `ContentSkeleton`, `ImageSkeleton`, `WebGLSkeleton`                                                 |
| **Specialty Icons (7)**   | `src/components/icons/`                      |       4 | `PlasticSurgeryIcon`, `AestheticMedicineIcon`, `GeneralSurgeryIcon`, `LaryngologyIcon`, `OrthopedicsIcon`, `AestheticGynecologyIcon`, `BrandIcons` |

### 2. Composites

Multi-element, feature-rich components — panels, modals, cards, forms, carousels.

| Component                | Path                                                         | Imports | Notes                                               |
| ------------------------ | ------------------------------------------------------------ | ------: | --------------------------------------------------- |
| `GlassPanel`             | `src/components/shared/GlassPanel.tsx`                       |       2 | 6-layer glassmorphism card                          |
| `Modal`                  | `src/components/shared/Modal.tsx`                            |       — | Base modal shell                                    |
| `SectionHeader`          | `src/components/shared/SectionHeader.tsx`                    |       — | Section title + subtitle                            |
| `HeroSection`            | `src/components/shared/HeroSection.tsx`                      |       — | Reusable hero block                                 |
| `BackgroundDecoration`   | `src/components/shared/BackgroundDecoration.tsx`             |       1 | Ambient decorations                                 |
| `IntroGlassPanel`        | `src/components/IntroGlassPanel.tsx`                         |   **9** | Page intro glass overlay                            |
| `PageIntroBackground`    | `src/components/PageIntroBackground.tsx`                     |  **10** | Full-width page intro backdrop                      |
| `SectionIntroBackground` | `src/components/SectionIntroBackground.tsx`                  |       5 | Section-level backdrop                              |
| `StructuredData`         | `src/components/StructuredData.tsx`                          |   **9** | Schema.org JSON-LD injection                        |
| `ErrorBoundary`          | `src/components/ErrorBoundary.tsx`                           |       4 | React error boundary                                |
| `WebGLErrorBoundary`     | `src/components/WebGLErrorBoundary.tsx`                      |       2 | 3D/WebGL fallback boundary                          |
| `PhotoGridCarousel`      | `src/components/PhotoGridCarousel.tsx`                       |       2 | Grid + carousel hybrid gallery                      |
| `ScrollRevealContainer`  | `src/components/ScrollRevealContainer.tsx`                   |       — | Scroll-triggered reveal (uses `visualStylesStore`)  |
| `AnimatedSection`        | `src/components/AnimatedSection.tsx`                         |       — | Framer Motion section wrapper                       |
| `StaffModal`             | `src/components/StaffModal.tsx`                              |       3 | Doctor/staff detail modal                           |
| `ProcedureModal`         | `src/components/ProcedureModal.tsx`                          |       — | Procedure detail modal                              |
| `NewsModal`              | `src/components/NewsModal.tsx`                               |       1 | News article modal                                  |
| `GalleryModal`           | `src/components/GalleryModal.tsx`                            |       — | Lightbox gallery modal                              |
| `CertificationsModal`    | `src/components/CertificationsModal.tsx`                     |       — | Certifications display                              |
| `ProcedureCard`          | `src/components/ProcedureCard.tsx`                           |       — | Procedure listing card                              |
| `ServiceCard`            | `src/components/Services/ServiceCard.tsx`                    |       — | Service offering card                               |
| `ChatWidget`             | `src/components/ChatWidget.tsx`                              |       — | Chat bubble widget                                  |
| `ContactForm`            | `src/components/ContactForm.tsx`                             |       2 | Contact form with validation                        |
| `ContactInfo`            | `src/components/ContactInfo.tsx`                             |       2 | Contact details block                               |
| `GlassFormElements`      | `src/components/medical-travel/shared/GlassFormElements.tsx` |       6 | Glassmorphism form inputs (select, input, textarea) |
| `UnifiedPriceList`       | `src/components/UnifiedPriceList.tsx`                        |       1 | Full pricing table (React Query)                    |
| `FeaturedGallery`        | `src/components/FeaturedGallery.tsx`                         |       — | Homepage gallery section                            |
| `FeaturedProcedures`     | `src/components/FeaturedProcedures.tsx`                      |       2 | Homepage procedures highlight                       |
| `DetailedProcedures`     | `src/components/DetailedProcedures.tsx`                      |       3 | Expanded procedure listings                         |
| `StaffCarousel`          | `src/components/StaffCarousel.tsx`                           |       1 | Doctor carousel slider                              |
| `Testimonials`           | `src/components/Testimonials.tsx`                            |       — | Patient testimonials section                        |
| `News`                   | `src/components/News.tsx`                                    |       — | News listing section                                |
| `Partners`               | `src/components/Partners.tsx`                                |       — | Partner logos section                               |
| `ProcedureFilters`       | `src/components/ProcedureFilters.tsx`                        |       — | Procedure category filters                          |
| `ProcedureSearchBar`     | `src/components/ProcedureSearchBar.tsx`                      |       2 | Search input for procedures                         |
| `NewsContentRenderer`    | `src/components/NewsContentRenderer.tsx`                     |       2 | Rich content renderer                               |

#### Effects Library (8 components)

All in `src/components/effects/`, ~3 imports each. Used for premium hover/scroll interactions.

| Component        | Effect Type                         |
| ---------------- | ----------------------------------- |
| `GlassElevation` | Depth elevation on hover            |
| `LiquidMorph`    | Fluid shape morphing                |
| `MagneticTilt3D` | 3D tilt on cursor proximity         |
| `OrchidBloom`    | Bloom/glow reveal                   |
| `ParallaxDepth`  | Parallax scroll depth layers        |
| `PrismHover`     | Prismatic light refraction on hover |
| `SilkReveal`     | Silk-curtain reveal animation       |
| `VelvetFrame`    | Velvet-textured frame border        |

#### Cookie Components (4)

All in `src/components/cookies/`, ~2 imports each.

| Component               | Purpose                           |
| ----------------------- | --------------------------------- |
| `CookieBanner`          | GDPR consent banner               |
| `CookiePolicyContent`   | Full cookie policy text           |
| `CookieSettingsModal`   | Granular cookie preferences       |
| `CookieSettingsTrigger` | Footer trigger for settings modal |

### 3. Layout / Page-Level

Structural, navigation, and page shell components.

| Component              | Path                                      | Imports | Notes                           |
| ---------------------- | ----------------------------------------- | ------: | ------------------------------- |
| `AdminLayout`          | `src/components/AdminLayout.tsx`          |       2 | Admin panel shell               |
| `PublicLayout`         | `src/components/PublicLayout.tsx`         |       — | Public site shell               |
| `LandingHeader`        | `src/components/LandingHeader.tsx`        |       1 | Transparent landing page header |
| `MedicalHeader`        | `src/components/MedicalHeader.tsx`        |       — | Medical subpage header          |
| `Footer`               | `src/components/Footer.tsx`               |       — | Site footer                     |
| `ProtectedRoute`       | `src/components/ProtectedRoute.tsx`       |       1 | Auth guard wrapper              |
| `Hero`                 | `src/components/Hero.tsx`                 |       — | Homepage hero                   |
| `DeferredHomeSections` | `src/components/DeferredHomeSections.tsx` |       — | Lazy-loaded homepage below-fold |
| `ConsultationPage`     | `src/components/ConsultationPage.tsx`     |       1 | Consultation booking page       |
| `FacialSilhouette`     | `src/components/FacialSilhouette.tsx`     |       — | Decorative facial SVG           |

#### Medical Travel Wizard (11 components)

All in `src/components/medical-travel/`. Route: `/[locale]/medical-travel`

| Component                   | Imports | Role                       |
| --------------------------- | ------: | -------------------------- |
| `MedicalTravelWidget`       |       2 | Entry point / root widget  |
| `WizardShell`               |       2 | Phase container + progress |
| `WizardPhaseIndicator`      |       1 | Step indicator bar         |
| `PhaseLayout`               |       5 | Phase content + nav layout |
| `GlassFormElements`         |       6 | Shared form primitives     |
| `MedicalAssessmentPhase`    |       — | Phase 1: Medical needs     |
| `DestinationSelectionPhase` |       — | Phase 2: Clinic selection  |
| `TemporalPlanningPhase`     |       — | Phase 3: Date planning     |
| `MobilityMappingPhase`      |       — | Phase 4: Travel logistics  |
| `RecoveryTimelinePhase`     |       — | Phase 5: Recovery plan     |
| `TravelDossier`             |       — | Final summary + email      |
| `CostComparisonWidget`      |       2 | Financial comparison panel |
| `ConciergeChat`             |       2 | In-wizard chat assistant   |

#### International Patient Pages (9 components)

All in `src/components/international/`.

| Component                          | Imports |
| ---------------------------------- | ------: |
| `InternationalHero`                |       2 |
| `WhyPolandSection`                 |       2 |
| `PatientJourneySection`            |       2 |
| `PricingComparison`                |       — |
| `InternationalFAQSection`          |       2 |
| `InternationalGalleryGridCarousel` |       2 |
| `AccommodationRecoverySection`     |       2 |
| `PillarPageClient`                 |       1 |
| `SatellitePageClient`              |       3 |

#### OurCenter Section (5 components)

All in `src/components/OurCenter/`.

| Component            | Purpose                |
| -------------------- | ---------------------- |
| `CenterGallery`      | Facility photo gallery |
| `FacilityStats`      | Key numbers/metrics    |
| `FounderSection`     | Founder bio section    |
| `SafetyPillars`      | Safety & trust pillars |
| `TechnologyFeatures` | Equipment showcase     |

#### Admin Panel (~40+ components)

All in `src/components/admin/`. Route: `/[locale]/admin/*`, `/[locale]/dashboard`

**Most reused admin components:**

| Component                      | Imports | Purpose                  |
| ------------------------------ | ------: | ------------------------ |
| `AdminStatusPanel`             |   **8** | Status indicators        |
| `SaveStatusBar`                |   **7** | Save state feedback bar  |
| `AdminOperationProgressPanel`  |       6 | Batch operation progress |
| `TranslationTabs`              |       5 | i18n tab switcher        |
| `SeoSentinel`                  |       5 | SEO score watcher        |
| `AIFormFillButton`             |       4 | AI-assisted form fill    |
| `ProcedurePricingConfigEditor` |       4 | Pricing config form      |
| `BatchUploadProgressPanel`     |       3 | Upload progress tracker  |
| `AdminSessionManager`          |       2 | Session timeout handler  |

#### 3D / WebGL (13 components)

All in `src/components/3d/`. Lazy-loaded.

| Component                   | Imports | Notes                     |
| --------------------------- | ------: | ------------------------- |
| `PremiumBackground`         |       1 | WebGL animated background |
| `PremiumBackgroundFallback` |       3 | CSS fallback for no-WebGL |
| `AdaptiveQualityContext`    |       — | Quality mode provider     |
| `Hero3D`                    |       — | 3D hero scene             |
| `AnimatedLogo3D`            |       — | Animated 3D logo          |
| `Scene3D`                   |       — | Base Three.js scene       |
| `ParticleField`             |       — | Particle effect           |
| `MedicalModel`              |       — | 3D medical model          |
| `SpecialtyIcon3D`           |       — | 3D specialty icons        |
| `AestheticMedicineIcon3D`   |       — | 3D specialty icon         |
| `SlideTransition`           |       — | 3D slide transitions      |

#### Performance Infrastructure (6)

All in `src/components/performance/`.

| Component                | Purpose                       |
| ------------------------ | ----------------------------- |
| `CriticalSection`        | Above-fold priority rendering |
| `DeferredStyles`         | Below-fold CSS deferral       |
| `DeferredStylesBundle`   | Bundled deferred styles       |
| `LandingPreloadHints`    | Resource preload hints        |
| `WebVitalsMonitor`       | Core Web Vitals tracking      |
| `WebVitalsMonitorLoader` | Lazy monitor loader           |

#### Motion Infrastructure (3)

All in `src/components/motion/`.

| Component                    | Imports | Purpose                           |
| ---------------------------- | ------: | --------------------------------- |
| `SharedElement`              |  **12** | FLIP shared-element transitions   |
| `ScrollNarrativeSection`     |       2 | Scroll-driven storytelling        |
| `PageTransitionOrchestrator` |       — | Page-level transition coordinator |

---

## State Management Components

### React Query Components

Components that fetch remote data via `@tanstack/react-query`.

#### `UnifiedPriceList`

- **File**: `src/components/UnifiedPriceList.tsx` (1,103 lines)
- **Hooks**: `usePriceList()` → `useQuery`, `usePricingDoctors()` → `useQuery`
- **Route**: `/[locale]/cennik`
- **Children**: `CurrencySelector`

| State    | UI Treatment                                           |   Line |
| -------- | ------------------------------------------------------ | -----: |
| Loading  | Dual-ring spinner overlay                              | ~L1013 |
| Error    | Red inline error message                               | ~L1030 |
| Empty    | `t('pricing.emptyState')` when `totalProcedures === 0` | ~L1039 |
| Success  | Category grid with doctor pricing columns              | ~L1048 |
| Fallback | Warning banner when exchange rates use fallback        |  ~L907 |

#### `CurrencySelector`

- **File**: `src/components/CurrencySelector.tsx` (531 lines)
- **Hooks**: `useExchangeRates()` → `useQuery`
- **Route**: Embedded in `UnifiedPriceList` → `/[locale]/cennik`

| State    | UI Treatment                                                    |  Line |
| -------- | --------------------------------------------------------------- | ----: |
| Loading  | Spinner icon + disabled dropdown                                | ~L312 |
| Error    | Red border + error message                                      | ~L322 |
| Empty    | "No matching currencies" when `filteredCurrencies.length === 0` | ~L400 |
| Success  | Currency dropdown with live rates                               |     — |
| Fallback | "Using fallback rates" warning banner                           | ~L341 |

#### `NewsArticleEditor`

- **File**: `src/components/admin/news-editor/NewsArticleEditor.tsx` (1,517 lines)
- **Hooks**: `useQuery` (article fetch), `useMutation` (save)
- **Route**: `/[locale]/admin/news/create` (and edit)

| State          | UI Treatment                                          |       Line |
| -------------- | ----------------------------------------------------- | ---------: |
| Loading        | Full loading skeleton                                 |      ~L711 |
| Error (load)   | Error display from `loadError`                        |      ~L213 |
| Error (save)   | Inline toast `saveMessage.type === 'error'`           |      ~L525 |
| Success (save) | Green toast `saveMessage.type === 'success'`          |      ~L522 |
| Validation     | Per-field errors: `title`, `slug`, `content`, `seo.*` | ~L938–1178 |

#### `ApiDemo`

- **File**: `src/components/ApiDemo.tsx` (228 lines)
- **Hooks**: `useDataItems()`, `useContactForm()` (both from `useApi.ts`)
- **Route**: Not mounted (development/demo only)

| State   | UI Treatment        |  Line |
| ------- | ------------------- | ----: |
| Loading | `"Loading..."` text | ~L132 |
| Error   | Red error text      | ~L133 |
| Empty   | **Not handled**     |     — |
| Success | Item list           |     — |

### Zustand Components

#### `CostComparisonWidget` — `useFinancialStore`

- **File**: `src/components/medical-travel/CostComparisonWidget.tsx` (584 lines)
- **Store**: `useFinancialStore` (Zustand) — async `calculate()` with `loadingState: 'idle' | 'loading' | 'success' | 'error'`
- **Route**: `/[locale]/medical-travel`

| State   | UI Treatment                              |  Line |
| ------- | ----------------------------------------- | ----: |
| Idle    | `<IdlePrompt>` — prompt to select country | ~L233 |
| Loading | `<LoadingState>` — animated loader        | ~L221 |
| Error   | `<ErrorState>` — message + retry button   | ~L222 |
| Success | Full financial comparison with snapshot   | ~L225 |

#### `WizardShell` — `useMedicalTravelWizard`

- **File**: `src/components/medical-travel/WizardShell.tsx` (89 lines)
- **Store**: `useMedicalTravelWizard` (Zustand)
- **Route**: `/[locale]/medical-travel`

| State      | UI Treatment                             | Line |
| ---------- | ---------------------------------------- | ---: |
| Submitting | Overlay spinner                          | ~L58 |
| Success    | Phase content rendered                   |    — |
| Error      | **Not handled** (relies on phase errors) |    — |

#### `TravelDossier` — `useMedicalTravelWizard`

- **File**: `src/components/medical-travel/TravelDossier.tsx` (601 lines)
- **Store**: `useMedicalTravelWizard` (Zustand)
- **Route**: `/[locale]/medical-travel` (final step)

| State   | UI Treatment                              |  Line |
| ------- | ----------------------------------------- | ----: |
| Idle    | Email form at rest                        |  ~L72 |
| Success | Green success text                        | ~L225 |
| Error   | Red error text                            | ~L228 |
| Empty   | Sections with `items.length === 0` hidden | ~L434 |

#### Wizard Phase Components (5) — `useMedicalTravelWizard`

All consume the wizard store for form data + validation errors.
Route: `/[locale]/medical-travel` (inside `WizardShell`)

| Phase | Component                   | Validation Errors                        | Empty State                    | Special             |
| ----- | --------------------------- | ---------------------------------------- | ------------------------------ | ------------------- |
| 1     | `MedicalAssessmentPhase`    | `errors['primaryProcedure.name']`        | **None**                       | —                   |
| 2     | `DestinationSelectionPhase` | —                                        | `filteredClinics.length === 0` | —                   |
| 3     | `TemporalPlanningPhase`     | `errors['preferredDateRange.start/end']` | **None**                       | —                   |
| 4     | `MobilityMappingPhase`      | —                                        | —                              | Route loading state |
| 5     | `RecoveryTimelinePhase`     | `errors['emergencyProtocol.*']`          | —                              | `isSubmitting`      |

#### `PhaseLayout` — shared wizard layout

- **File**: `src/components/medical-travel/shared/PhaseLayout.tsx`
- **States**: `isSubmitting` → disabled buttons + spinner, `isValid` → enabled/disabled next

#### `visualStylesStore` Consumers (synchronous — no async states)

| Component               | Store Usage                    | UI States          |
| ----------------------- | ------------------------------ | ------------------ |
| `LuxuryImage`           | Photo filter config            | None — pure render |
| `MedicalCursor`         | Cursor enabled/color/size      | None — pure render |
| `ScrollRevealContainer` | Scroll reveal animation config | None — pure render |

---

## UI State Matrix

Complete cross-reference of all stateful components:

| Component                   | Loading | Error | Empty | Success | Idle | Submitting | Validation | Fallback |
| --------------------------- | :-----: | :---: | :---: | :-----: | :--: | :--------: | :--------: | :------: |
| `UnifiedPriceList`          |   ✅    |  ✅   |  ✅   |   ✅    |  —   |     —      |     —      |    ✅    |
| `CurrencySelector`          |   ✅    |  ✅   |  ✅   |   ✅    |  —   |     —      |     —      |    ✅    |
| `NewsArticleEditor`         |   ✅    |  ✅   |   —   |   ✅    |  —   |     —      |     ✅     |    —     |
| `ApiDemo`                   |   ✅    |  ✅   |  ❌   |   ✅    |  —   |     —      |     —      |    —     |
| `CostComparisonWidget`      |   ✅    |  ✅   |   —   |   ✅    |  ✅  |     —      |     —      |    —     |
| `WizardShell`               |    —    |  ❌   |   —   |   ✅    |  —   |     ✅     |     —      |    —     |
| `TravelDossier`             |    —    |  ✅   |  ✅   |   ✅    |  ✅  |     —      |     —      |    —     |
| `MedicalAssessmentPhase`    |    —    |   —   |  ❌   |   ✅    |  —   |     —      |     ✅     |    —     |
| `DestinationSelectionPhase` |    —    |   —   |  ✅   |   ✅    |  —   |     —      |     —      |    —     |
| `TemporalPlanningPhase`     |    —    |   —   |  ❌   |   ✅    |  —   |     —      |     ✅     |    —     |
| `MobilityMappingPhase`      |   ✅    |  ❌   |   —   |   ✅    |  —   |     —      |     —      |    —     |
| `RecoveryTimelinePhase`     |    —    |   —   |   —   |   ✅    |  —   |     ✅     |     ✅     |    —     |
| `PhaseLayout`               |    —    |   —   |   —   |   ✅    |  —   |     ✅     |     —      |    —     |
| `LuxuryImage`               |    —    |   —   |   —   |   ✅    |  —   |     —      |     —      |    —     |
| `MedicalCursor`             |    —    |   —   |   —   |   ✅    |  —   |     —      |     —      |    —     |
| `ScrollRevealContainer`     |    —    |   —   |   —   |   ✅    |  —   |     —      |     —      |    —     |

> ✅ = handled, ❌ = missing/gap, — = not applicable

---

## Reuse Frequency (Top 20)

Ranked by cross-file import count:

| Rank | Component                      | Imports | Category             |
| ---: | ------------------------------ | ------: | -------------------- |
|    1 | `SharedElement`                |      12 | motion / primitive   |
|    2 | `PageIntroBackground`          |      10 | composite / backdrop |
|    3 | `StructuredData`               |       9 | composite / SEO      |
|    4 | `IntroGlassPanel`              |       9 | composite / glass    |
|    5 | `CityAuthorityPage`            |       9 | layout / SEO page    |
|    6 | `TransitionLink`               |       8 | primitive / nav      |
|    7 | `CountryMarketPage`            |       8 | layout / SEO page    |
|    8 | `AdminStatusPanel`             |       8 | admin / composite    |
|    9 | `SaveStatusBar`                |       7 | admin / composite    |
|   10 | `LuxuryRouteLoading`           |       6 | primitive / loading  |
|   11 | `GlassFormElements`            |       6 | composite / form     |
|   12 | `CookieConsentContext`         |       6 | context / consent    |
|   13 | `AdminOperationProgressPanel`  |       6 | admin / composite    |
|   14 | `TranslationTabs`              |       5 | admin / composite    |
|   15 | `SeoSentinel`                  |       5 | admin / composite    |
|   16 | `SectionIntroBackground`       |       5 | composite / backdrop |
|   17 | `ProcedureAuthorityPage`       |       5 | layout / SEO page    |
|   18 | `PhaseLayout`                  |       5 | layout / wizard      |
|   19 | `PerformanceOrchestrator`      |       5 | infra / performance  |
|   20 | `ProcedurePricingConfigEditor` |       4 | admin / composite    |

---

## State Coverage Gaps

Components missing expected UI states:

| Component                | Missing State                      | Severity | Recommendation                               |
| ------------------------ | ---------------------------------- | -------- | -------------------------------------------- |
| `ApiDemo`                | Empty state                        | Low      | Demo-only, not user-facing                   |
| `WizardShell`            | Error state                        | Medium   | Add top-level error boundary or error banner |
| `MedicalAssessmentPhase` | Empty state                        | Low      | Form-based, no list to be empty              |
| `TemporalPlanningPhase`  | Empty state                        | Low      | Form-based, no list to be empty              |
| `MobilityMappingPhase`   | Error UI for route loading failure | Medium   | Show inline error if route API fails         |

---

## Route Map

Where stateful components render in the app:

| Route                                      | Components                                                                                                 | State Mgmt                                                            |
| ------------------------------------------ | ---------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------- |
| `/[locale]/cennik`                         | `UnifiedPriceList` → `CurrencySelector`                                                                    | React Query (`usePriceList`, `usePricingDoctors`, `useExchangeRates`) |
| `/[locale]/medical-travel`                 | `MedicalTravelWidget` → `WizardShell` → 5 phases + `CostComparisonWidget` + `TravelDossier`                | Zustand (`useMedicalTravelWizard`, `useFinancialStore`)               |
| `/[locale]/admin/news/create`              | `NewsArticleEditor`                                                                                        | React Query (`useQuery`, `useMutation`)                               |
| `/[locale]/admin/*`, `/[locale]/dashboard` | `AdminStatusPanel`, `SaveStatusBar`, `AdminOperationProgressPanel`, `TranslationTabs`, `SeoSentinel`, etc. | Local state, React Query (indirect)                                   |
| Global (layout)                            | `LuxuryImage`, `MedicalCursor`, `ScrollRevealContainer`                                                    | Zustand (`visualStylesStore`) — sync only                             |
| Not mounted                                | `ApiDemo`                                                                                                  | React Query (demo)                                                    |

---

## Stores Summary

| Store                    | File                                     | State Shape                                                             | Async | Consumers |
| ------------------------ | ---------------------------------------- | ----------------------------------------------------------------------- | :---: | --------: |
| `useFinancialStore`      | `src/stores/financialStore.ts`           | `snapshot`, `loadingState`, `error`, `contingencyRate`                  |  ✅   |         1 |
| `useMedicalTravelWizard` | `src/stores/medicalTravelWizardStore.ts` | `currentPhase`, `completedPhases`, `errors`, `isSubmitting`, phase data |  ❌   |        10 |
| `visualStylesStore`      | `src/stores/visualStylesStore.ts`        | Typography, animations, photo filters, layout, cursor config            |  ❌   |         3 |

## React Query Hooks Summary

| Hook                        | File                            | Query Key                                 | Consumers |
| --------------------------- | ------------------------------- | ----------------------------------------- | --------: |
| `usePriceList`              | `src/hooks/useApi.ts`           | `['price-list', lang, currency, staffId]` |         2 |
| `usePricingDoctors`         | `src/hooks/useDoctorPricing.ts` | `['pricing-doctors']`                     |         1 |
| `useProcedureDoctorOptions` | `src/hooks/useDoctorPricing.ts` | `['price-list', ...]` (shared key)        |         1 |
| `useExchangeRates`          | `src/hooks/useExchangeRates.ts` | Internal + localStorage cache             |         1 |
| `useContactForm`            | `src/hooks/useApi.ts`           | N/A (manual state)                        |         1 |
| `useDataItems`              | `src/hooks/useApi.ts`           | N/A (manual state)                        |         1 |
