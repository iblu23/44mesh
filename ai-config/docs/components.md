# Components

> **Updated:** 2026-07-04 — Reflects full reorganization from `src/components/*` to feature-module architecture (`src/features/*`, `src/design-system/*`, `src/modules/*`).

## Architecture Overview

The ALIEN platform uses a **feature-module architecture** with three primary component locations:

| Location | Purpose | Import Path |
|----------|---------|-------------|
| `src/design-system/` | Reusable primitives, tokens, theme, a11y, motion | `@/design-system` |
| `src/features/` | Feature-scoped modules (admin, pricing, procedures, SEO, etc.) | `@/features/*` |
| `src/modules/` | Cross-cutting domain modules (booking, contact, medical-travel, theme, branding, GBP) | `@/modules/*` |

**Legacy `src/components/` no longer exists.** All components have been migrated to the feature-module structure.

### Feature Module Pattern

Each feature module follows a consistent internal structure:

```
src/features/<feature>/
├── components/    UI components
├── hooks/         React hooks
├── services/      Business logic / API calls
├── types/         TypeScript types
├── config/        Configuration
├── validation/    Zod schemas
└── index.ts       Public barrel export
```

## Server vs Client Component Boundaries

### Understanding Component Types

Next.js 16 App Router uses Server Components by default. React 19.2.4 is the runtime.

#### Server Components (Default)

Server Components execute exclusively on the server:

```tsx
import { db } from '@/db/drizzle';
import { procedures } from '@/db/schema';

export default async function ProcedureList() {
    const data = await db.query.procedures.findMany();
    return (
        <ul>
            {data.map((proc) => (
                <li key={proc.id}>{proc.name}</li>
            ))}
        </ul>
    );
}
```

**Key characteristics:**

- No `'use client'` directive
- Can be async
- Access server-only resources (database, file system)
- Zero client JavaScript for pure Server Components
- Rendered to HTML on server
- Cannot use React hooks or browser APIs

#### Client Components

Client Components run in the browser with server-side pre-rendering:

```tsx
'use client';

import { useState } from 'react';
import { motion } from 'framer-motion';

export default function AnimatedCard({ children }: { children: React.ReactNode }) {
    const [isHovered, setIsHovered] = useState(false);
    return (
        <motion.div
            animate={{ scale: isHovered ? 1.02 : 1 }}
            onHoverStart={() => setIsHovered(true)}
            onHoverEnd={() => setIsHovered(false)}
        >
            {children}
        </motion.div>
    );
}
```

### Component Type Decision Matrix

| Requirement                      | Server             | Client             |
| -------------------------------- | ------------------ | ------------------ |
| Database queries                 | ✅ Direct access   | ❌ Requires API    |
| SEO-critical content             | ✅ In initial HTML | ✅ In initial HTML |
| React hooks (useState/useEffect) | ❌ Not available   | ✅ Available       |
| Browser APIs                     | ❌ Not available   | ✅ Available       |
| Third-party React components     | ❌ Usually not     | ✅ Yes             |
| Bundle size optimization         | ✅ Zero JS         | ⚠️ Adds JS         |

### Component Type by Category

| Component              | Type   | Location                          | Reason                               |
| ---------------------- | ------ | --------------------------------- | ------------------------------------ |
| `Hero`                 | Client | `src/features/layout/components/` | Animations, interactive elements     |
| `LandingHeaderClient`  | Client | `src/features/header/components/` | Scroll detection, mobile menu state  |
| `PartnersClient`       | Client | `src/features/core/components/`   | Framer Motion animations             |
| `GlassPanel`           | Client | `src/design-system/components/`   | Motion animations, hover effects     |
| `FeaturedGallery`      | Client | `src/features/core/components/`   | Image interactions, lightbox         |
| `DeferredHomeSections` | Client | `src/features/layout/components/` | Dynamic imports, client-side loading |
| `AdminDashboard`       | Client | `src/features/admin/components/`  | State management, forms              |
| `BookingWizard`        | Client | `src/modules/booking/components/`  | Real-time updates, form handling     |

## Design System (`src/design-system/`)

The canonical design system with tokens, primitives, components, motion, a11y, and theme infrastructure. Import via `@/design-system`.

### Tokens

| Area | Path | Contents |
|------|------|----------|
| Brand | `tokens/brand.tokens.json` | Color palette, semantic mappings |
| Brand palette | `tokens/brand-palette/` | OKLCH conversion, scale generator, semantic mapper, theme bridge |
| Animation | `tokens/animation.tokens.json` | Easing curves, durations |
| Layout | `tokens/layout.tokens.json` | Spacing, breakpoints |
| Typography | `tokens/typography.tokens.json` | Font families, sizes, weights |
| Themes | `tokens/themes/` | `lightTheme.tokens.json`, `darkTheme.tokens.json`, `highContrastTheme.tokens.json` |
| Resolver | `tokens/resolver/` | Alias resolver, CSS variable emitter, duplicate detector, fallback handler, graph builder, missing token detector |
| Component contracts | `tokens/component-contracts/` | `glass-panel.contract.ts`, `hero-panel.contract.ts`, `intro-glass-panel.contract.ts` |
| Tenant tokens | `tokens/tenant-token-loader.ts` | Multi-tenant token override loading |
| Theme factory | `tokens/themeFactory.ts` | Runtime theme generation |

### Primitives

| Component | Path |
|-----------|------|
| `Button` | `primitives/Button/` |
| `Container` | `primitives/Container/` |
| `ResponsiveGrid` | `primitives/ResponsiveGrid/` |
| `Section` | `primitives/Section/` |

### Components

| Component | Path | Description |
|-----------|------|-------------|
| `GlassPanel` | `components/GlassPanel/` | Multi-layer glassmorphism panel with variants and stories |
| `AlertBanner` | `components/core/AlertBanner/` | Dismissible alert messages |
| `CheckboxField` | `components/core/CheckboxField/` | Styled checkbox input |
| `DataTable` | `components/core/DataTable/` | Data table with sorting/pagination |
| `DisclosurePanel` | `components/core/DisclosurePanel/` | Expandable disclosure |
| `FormField` | `components/core/FormField/` | Form field wrapper with label/validation |
| `ModalDialog` | `components/core/ModalDialog/` | Accessible modal dialog |
| `Pagination` | `components/core/Pagination/` | Page navigation |
| `RadioGroupField` | `components/core/RadioGroupField/` | Radio group input |
| `SectionHeader` | `components/core/SectionHeader/` | Section title with optional subtitle |
| `SelectField` | `components/core/SelectField/` | Styled select dropdown |
| `SwitchField` | `components/core/SwitchField/` | Toggle switch |
| `Tabs` | `components/core/Tabs/` | Tabbed interface |
| `TextAreaField` | `components/core/TextAreaField/` | Multi-line text input |
| `TextInput` | `components/core/TextInput/` | Text input field |
| `Toast` | `components/core/Toast/` | Toast notification |
| `ValidationMessage` | `components/core/ValidationMessage/` | Form validation error display |

### Accessibility (`a11y/`)

| Component | Description |
|-----------|-------------|
| `FocusTrap` | Focus management for modals/dialogs |
| `LiveRegion` | ARIA live region for dynamic announcements |
| `SkipToContent` | Skip-to-content link for keyboard users |
| `VisuallyHidden` | Screen-reader-only content wrapper |

### Motion (`motion/`)

| Component | Description |
|-----------|-------------|
| `ScrollReveal` | Scroll-triggered reveal wrapper |
| `variants` | Shared Framer Motion animation variants |

### Theme (`theme/`)

| Area | Path | Description |
|------|------|-------------|
| Presets | `theme/presets.ts` | 28K canonical theme preset definitions |
| Templates | `theme/templates/` | `dark`, `light`, `glass`, `luxury`, `medical`, `editorial`, `minimal` |
| Template composer | `theme/template-composer.ts` | Runtime theme composition |
| Template CSS | `theme/template-css.ts` | CSS generation from templates |
| Factory | `theme/factory/` | Theme factory with strategies, semantic resolver, structural validator, token merger |

## Feature Modules (`src/features/`)

### Admin (`src/features/admin/`)

Admin dashboard, managers, and shell system.

#### Shell System (`shell/`)

Phase 11.10 admin shell with container/presenter pattern:

| Component | Path | Description |
|-----------|------|-------------|
| `AdminShellContainer` | `shell/containers/` | Root container with state orchestration |
| `AdminShellLayout` | `shell/layout/` | Layout wrapper |
| `AdminSidebar` | `shell/presenters/` | Sidebar navigation |
| `AdminMobileHeader` | `shell/presenters/` | Mobile header bar |
| `AdminTabContent` | `shell/presenters/` | Tab content renderer |
| `AdminUserPanel` | `shell/presenters/` | User info panel |
| `AdminLoadingScreen` | `shell/presenters/` | Loading state |

**Shell hooks:** `useAdminUser`, `useDashboardData`, `useAdminShell`, `useAdminNavigation`

**Shell config:** `navItems.tsx`, `tabConfig.ts`

#### Core Admin Components (`components/`)

| Component | File | Purpose |
|-----------|------|---------|
| `AdminDashboard` | `AdminDashboard.tsx` | Main dashboard with stats |
| `AdminLogin` | `AdminLogin.tsx` | Authentication login form |
| `AdminLayout` | `AdminLayout.tsx` | Admin layout wrapper |
| `AdminApp` | `AdminApp.tsx` | Root admin app entry |
| `Dashboard` | `Dashboard.tsx` | Dashboard overview |
| `ProtectedRoute` | `ProtectedRoute.tsx` | Auth-required route wrapper |
| `AdminSessionManager` | `AdminSessionManager.tsx` | Session management |
| `AdminUsersManager` | `AdminUsersManager.tsx` | User management (RBAC) |
| `AccountSettings` | `AccountSettings.tsx` | Account configuration |
| `SaveStatusBar` | `SaveStatusBar.tsx` | Save status indicator |

#### Content Managers

| Component | File | Purpose |
|-----------|------|---------|
| `ProceduresManager` | `ProceduresManager.tsx` | Procedure CRUD (144K LOC) |
| `ProcedureEditor` | `ProcedureEditor.tsx` | Full procedure editor (161K LOC) |
| `StaffManager` | `StaffManager.tsx` | Staff CRUD (58K LOC) |
| `NewsManager` | `NewsManager.tsx` | News article management |
| `PriceManager` | `PriceManager.tsx` | Legacy price management |
| `PriceManagerUnified` | `PriceManagerUnified.tsx` | Unified price management wrapper |
| `TestimonialsManager` | `TestimonialsManager.tsx` | Testimonials CRUD |
| `GallerySectionsManager` | `GallerySectionsManager.tsx` | Gallery section management |
| `PartnersManager` | `PartnersManager.tsx` | Partners CRUD |
| `PatientContentManager` | `PatientContentManager.tsx` | Patient content (71K LOC) |
| `ChatbotManager` | `ChatbotManager.tsx` | Chatbot configuration |
| `ClientMessagesManager` | `ClientMessagesManager.tsx` | Client message management |
| `MedicalContentManager` | `MedicalContentManager.tsx` | Medical content management |
| `FounderPhotosManager` | `FounderPhotosManager.tsx` | Founder photo management |
| `DoctorPriceOverridesManager` | `DoctorPriceOverridesManager.tsx` | Doctor-specific price overrides |

#### Procedure Editor Sub-components

| Component | File | Purpose |
|-----------|------|---------|
| `ProcedureSeoFields` | `ProcedureSeoFields.tsx` | SEO configuration panel |
| `ProcedureStructuredSectionsEditor` | `ProcedureStructuredSectionsEditor.tsx` | Structured sections editor |
| `ProcedureFaqModuleEditor` | `ProcedureFaqModuleEditor.tsx` | FAQ module editor |
| `ProcedureMediaManager` | `ProcedureMediaManager.tsx` | Media upload/management |
| `ProcedureDesignerModal` | `ProcedureDesignerModal.tsx` | Procedure designer modal |
| `ProcedureAiOrchestrationPanel` | `ProcedureAiOrchestrationPanel.tsx` | AI orchestration panel |
| `ProcedureImagePicker` | `ProcedureImagePicker.tsx` | Image picker dialog |
| `ProcedureCategorySelect` | `ProcedureCategorySelect.tsx` | Category selector |
| `ProcedurePricingConfigEditor` | `ProcedurePricingConfigEditor.tsx` | Pricing config editor |
| `ProcedureFieldSuggestions` | `ProcedureFieldSuggestions.tsx` | AI field suggestions |
| `ProcedureIntegrationStrip` | `ProcedureIntegrationStrip.tsx` | Integration status strip |
| `AIFormFillButton` | `AIFormFillButton.tsx` | AI-powered form fill |
| `CategoryEditor` | `CategoryEditor.tsx` | Category CRUD |
| `ManagedSubcategoryField` | `ManagedSubcategoryField.tsx` | Subcategory field |

#### Staff Sub-components

| Component | File | Purpose |
|-----------|------|---------|
| `StaffCalendarModal` | `StaffCalendarModal.tsx` | Calendar/schedule modal |
| `StaffCertificationsManager` | `StaffCertificationsManager.tsx` | Certifications CRUD |
| `ProfilesMediaUploader` | `ProfilesMediaUploader.tsx` | Profile media upload |
| `StaffSeoFields` | `StaffSeoFields.tsx` | Staff SEO configuration |

#### SEO & Analytics

| Component | File | Purpose |
|-----------|------|---------|
| `SeoSentinel` | `SeoSentinel.tsx` | SEO validation display |
| `SeoQualityScoringDashboard` | `SeoQualityScoringDashboard.tsx` | SEO scoring dashboard |
| `SeoAiActionButtons` | `SeoAiActionButtons.tsx` | AI SEO action buttons |
| `VirtualSeoExplorer` | `VirtualSeoExplorer.tsx` | Virtual SEO explorer |
| `WebAnalyticsDashboard` | `WebAnalyticsDashboard.tsx` | Web analytics dashboard |
| `AiGovernanceDashboard` | `AiGovernanceDashboard.tsx` | AI governance dashboard |
| `AgentPlatformManager` | `AgentPlatformManager.tsx` | Agent platform management |

#### Admin Bundles

Code-split admin bundles for lazy loading:

| Bundle | File |
|--------|------|
| `AdminCoreBundle` | `bundles/AdminCoreBundle.tsx` |
| `AdminBusinessBundle` | `bundles/AdminBusinessBundle.tsx` |
| `AdminContentBundle` | `bundles/AdminContentBundle.tsx` |
| `AdminAdvancedBundle` | `bundles/AdminAdvancedBundle.tsx` |

#### Block List

Reusable block list pattern: `BlockListCard`, `useBlockList` hook.

#### Admin Analytics

| Component | File | Purpose |
|-----------|------|---------|
| `AnalyticsDashboardView` | `analytics/AnalyticsDashboardView.tsx` | Full analytics view (72K LOC) |
| `AnalyticsPrimitives` | `analytics/AnalyticsPrimitives.tsx` | Chart/visualization primitives |
| `analyticsModel` | `analytics/analyticsModel.ts` | Data transformation layer |

#### Price Manager Sub-module (`price-manager/`)

| Component | File | Purpose |
|-----------|------|---------|
| `PriceManager` | `PriceManager.tsx` | Full price management (64K LOC) |
| `PriceEntryForm` | `PriceEntryForm.tsx` | Price entry form (101K LOC) |
| `PriceEntryList` | `PriceEntryList.tsx` | Price entry list |
| `PriceFilters` | `PriceFilters.tsx` | Filter controls |
| `PriceBulkSelectionMenu` | `PriceBulkSelectionMenu.tsx` | Bulk selection |
| `SubcategoryPanel` | `SubcategoryPanel.tsx` | Subcategory management |
| `PriceListSeoConfig` | `PriceListSeoConfig.tsx` | SEO config for price list |

#### SEO Command Center (`seo-command-center/`)

11-panel superadmin SEO hub with REST API under `/api/admin/seo-command-center/*`.

| Component | File | Purpose |
|-----------|------|---------|
| `SeoCommandCenter` | `SeoCommandCenter.tsx` | Main shell component |
| `PageSeoAiAssistant` | `PageSeoAiAssistant.tsx` | AI assistant for page SEO |
| `PageSeoEditor` | `editors/PageSeoEditor.tsx` | Page SEO editor |

**Panels:** `OverviewPanel`, `BasicOnPagePanel`, `TechnicalSeoPanel`, `MobileUxPanel`, `ContentSeoPanel`, `IndexingPanel`, `OffPagePanel`, `AdvancedPanel`, `SitemapPanel`, `GlobalsPanel`, `BulkActionsPanel`, `LinkHealthPanel`

**Components:** `CanonicalPresetsEditor`, `HreflangMatrixViewer`, `HttpStatusAuditPanel`, `PageSpeedLivePanel`, `RedirectAuditPanel`, `RobotsValidator`, `SslAuditPanel`, `StructuredDataValidatorPanel`

#### SEO Command Center V3 (`seo-command-center-v3/`)

Next-generation SEO management:

| Component | File | Purpose |
|-----------|------|---------|
| `SeoCommandCenterV3` | `SeoCommandCenterV3.tsx` | V3 main shell |
| `UnifiedMetadataEditor` | `UnifiedMetadataEditor.tsx` | Unified metadata editing |
| `PagesMetadataEditor` | `PagesMetadataEditor.tsx` | Pages metadata (53K LOC) |
| `PageSelectionEngine` | `PageSelectionEngine.tsx` | Page selection |
| `HreflangPanel` | `HreflangPanel.tsx` | Hreflang management |
| `SchemaRegistryPanel` | `SchemaRegistryPanel.tsx` | Schema registry |

**Schema registry:** `SchemaForm`, `SchemaList`, `SchemaPreviewDrawer`

#### Local SEO (`local-seo/`)

| Component | File | Purpose |
|-----------|------|---------|
| `LocalSeoManagerContainer` | `LocalSeoManagerContainer.tsx` | Main container (118K LOC) |
| `CitationManager` | `CitationManager.tsx` | Citation management |
| `ClinicNapManager` | `ClinicNapManager.tsx` | NAP management |
| `LocationGrid` | `LocationGrid.tsx` | Location grid display |
| `KeywordClusterManager` | `KeywordClusterManager.tsx` | Keyword clustering |
| `ManualSelectionPanel` | `ManualSelectionPanel.tsx` | Manual selection |
| `ReviewAutomationPanel` | `ReviewAutomationPanel.tsx` | Review automation |
| `GbpIntegrationPanel` | `GbpIntegrationPanel.tsx` | Google Business Profile |
| `GeoSchedulingPanel` | `GeoSchedulingPanel.tsx` | Geo scheduling |
| `GenerationQueuePanel` | `GenerationQueuePanel.tsx` | Generation queue |
| `ContentQualityPanel` | `ContentQualityPanel.tsx` | Content quality scoring |

**Wizard:** `LocalSeoWizardContainer` with steps: `DoctorStep`, `LocationStep`, `ProcedureStep`, `SchemaMarkupStep`

#### Observability (`observability/`)

| Component | File | Purpose |
|-----------|------|---------|
| `ObservabilityVitalsDashboard` | `ObservabilityVitalsDashboard.tsx` | Core Web Vitals dashboard |
| `ObservabilityReactDashboard` | `ObservabilityReactDashboard.tsx` | React performance dashboard |
| `ObservabilityBudgetsDashboard` | `ObservabilityBudgetsDashboard.tsx` | Performance budgets |
| `ObservabilityGpuDashboard` | `ObservabilityGpuDashboard.tsx` | GPU/WebGL metrics |
| `ObservabilityAssetsDashboard` | `ObservabilityAssetsDashboard.tsx` | Asset loading metrics |
| `ObservabilityTracesDashboard` | `ObservabilityTracesDashboard.tsx` | Trace viewer |
| `TraceViewer` | `TraceViewer.tsx` | Individual trace inspector |
| `SpanTimelineRenderer` | `SpanTimelineRenderer.tsx` | Span timeline visualization |
| `BudgetTrendCharts` | `BudgetTrendCharts.tsx` | Budget trend charts |
| `GpuRealtimeGraph` | `GpuRealtimeGraph.tsx` | Realtime GPU graph |

#### News Editor (`news-editor/`)

| Component | File | Purpose |
|-----------|------|---------|
| `NewsArticleEditor` | `NewsArticleEditor.tsx` | Full article editor (80K LOC) |
| `RichTextEditor` | `RichTextEditor.tsx` | Rich text editing |
| `NewsTranslationPanel` | `NewsTranslationPanel.tsx` | Translation management |
| `HeadingPlanner` | `HeadingPlanner.tsx` | Heading structure planner |
| `ImageOptimizer` | `ImageOptimizer.tsx` | Image optimization |
| `SeoScorePanel` | `SeoScorePanel.tsx` | SEO score display |
| `SerpPreview` | `SerpPreview.tsx` | SERP preview |
| `SocialPreview` | `SocialPreview.tsx` | Social media preview |

#### Block Editor (`news-editor/block-editor/`)

Block-based content editor with drag-and-drop support.

| Component | File | Purpose |
|-----------|------|---------|
| `BlockEditor` | `BlockEditor.tsx` | Main container (27K LOC) |
| `BlockRenderer` | `BlockRenderer.tsx` | Type-based block router (30K LOC) |
| `BlockWrapper` | `BlockWrapper.tsx` | Sortable wrapper with drag handle |
| `InlineToolbar` | `InlineToolbar.tsx` | Floating formatting toolbar |
| `EditableContent` | `EditableContent.tsx` | Content-editable with cursor preservation |

**Block types:** `paragraph`, `heading`, `image`, `quote`, `list`, `orderedList`, `table`, `divider`, `callout`, `code`, `html`, `poll`

**Utilities:** `block-factory.ts`, `html-parser.ts`, `html-serializer.ts`, `selection.ts`

**Hook:** `useBlockEditor` — state management with undo/redo history (50 steps)

### Core (`src/features/core/`)

Shared/homepage components that don't belong to a specific feature domain.

#### Home & Marketing Sections

| Component | File | Purpose |
|-----------|------|---------|
| `HeroSection` | `HeroSection.tsx` | Homepage hero section |
| `FeaturedGallery` | `FeaturedGallery.tsx` | Gallery showcase |
| `FeaturedProceduresCarousel` | `FeaturedProceduresCarousel.tsx` | Procedures carousel (39K LOC) |
| `NewsClient` | `NewsClient.tsx` | News section client (49K LOC) |
| `TestimonialsClient` | `TestimonialsClient.tsx` | Testimonials section (46K LOC) |
| `PartnersClient` | `PartnersClient.tsx` | Partners section |
| `About` | `About.tsx` | About section |
| `AboutSection` | `AboutSection.tsx` | About section variant |
| `Services` | `Services.tsx` | Services section |
| `ServiceCard` | `ServiceCard.tsx` | Individual service card |
| `FivePillarsSection` | `FivePillarsSection.tsx` | 3D walkthrough pillars |
| `FounderSection` | `FounderSection.tsx` | Founder showcase |
| `HomeMarketingBelowHero` | `HomeMarketingBelowHero.tsx` | Below-hero marketing content |
| `HomeRecommendedIntro` | `HomeRecommendedIntro.tsx` | Recommended intro |
| `ScrollNarrativeSection` | `ScrollNarrativeSection.tsx` | Scroll narrative wrapper |

#### Gallery

| Component | File | Purpose |
|-----------|------|---------|
| `Gallery` | `Gallery.tsx` | Main gallery (25K LOC) |
| `Gallery3D` | `Gallery3D.tsx` | 3D gallery variant |
| `GalleryAboutSection` | `GalleryAboutSection.tsx` | Gallery about section |
| `GalleryAboutLazy` | `GalleryAboutLazy.tsx` | Lazy-loaded gallery about |
| `GalleryModal` | `GalleryModal.tsx` | Gallery modal wrapper |
| `DesktopGalleryModal` | `DesktopGalleryModal.tsx` | Desktop gallery modal (43K LOC) |
| `OptimizedGalleryImage` | `OptimizedGalleryImage.tsx` | Optimized gallery image |
| `CenterGallery` | `CenterGallery.tsx` | Center gallery |
| `TeamPhotosCarousel` | `src/features/staff/components/` | Team photos (28K LOC) |

#### Our Center

| Component | File | Purpose |
|-----------|------|---------|
| `OurCenterContent` | `OurCenterContent.tsx` | Center content wrapper |
| `FacilityStats` | `FacilityStats.tsx` | Facility statistics |
| `SafetyPillars` | `SafetyPillars.tsx` | Safety pillars |
| `TechnologyFeatures` | `TechnologyFeatures.tsx` | Technology features |

#### Icons

| Component | File |
|-----------|------|
| `AestheticMedicineIcon` | `AestheticMedicineIcon.tsx` |
| `AestheticGynecologyIcon` | `AestheticGynecologyIcon.tsx` |
| `GeneralSurgeryIcon` | `GeneralSurgeryIcon.tsx` |
| `LaryngologyIcon` | `LaryngologyIcon.tsx` |
| `OrthopedicsIcon` | `OrthopedicsIcon.tsx` |
| `PlasticSurgeryIcon` | `PlasticSurgeryIcon.tsx` |
| `BrandIcons` | `BrandIcons.tsx` |

#### Visual Effects

| Component | File | Purpose |
|-----------|------|---------|
| `GlassElevation` | `GlassElevation.tsx` | Glass elevation effect |
| `LiquidMorph` | `LiquidMorph.tsx` | Liquid morph animation |
| `MagneticTilt3D` | `MagneticTilt3D.tsx` | 3D magnetic tilt |
| `OrchidBloom` | `OrchidBloom.tsx` | Orchid bloom animation |
| `ParallaxDepth` | `ParallaxDepth.tsx` | Parallax depth effect |
| `PrismHover` | `PrismHover.tsx` | Prism hover effect |
| `SilkReveal` | `SilkReveal.tsx` | Silk reveal animation |
| `VelvetFrame` | `VelvetFrame.tsx` | Velvet frame effect |
| `MagneticButton` | `MagneticButton.tsx` | Magnetic button interaction |
| `LuxuryDivider` | `LuxuryDivider.tsx` | Luxury section divider |
| `DecorativeLine` | `DecorativeLine.tsx` | Decorative line element |

#### Loading & Skeletons

| Component | File | Purpose |
|-----------|------|---------|
| `ThinkingOverlay` | `ThinkingOverlay.tsx` | Premium thinking overlay (38K LOC) |
| `ContentSkeleton` | `ContentSkeleton.tsx` | Content skeleton |
| `ImageSkeleton` | `ImageSkeleton.tsx` | Image skeleton |
| `WebGLSkeleton` | `WebGLSkeleton.tsx` | WebGL skeleton |
| `SkeletonLoader` | `SkeletonLoader.tsx` | Generic skeleton loader |
| `LoadingBar` | `LoadingBar.tsx` | Loading progress bar |
| `LuxuryRouteLoading` | `LuxuryRouteLoading.tsx` | Route loading state |

#### Image Components

| Component | File | Purpose |
|-----------|------|---------|
| `SmartImage` | `SmartImage.tsx` | Smart image with optimization |
| `OptimizedImage` | `OptimizedImage.tsx` | Optimized image component |
| `ProgressiveImage` | `ProgressiveImage.tsx` | Progressive blur-up loading |
| `ResponsiveImage` | `ResponsiveImage.tsx` | Responsive with srcset |
| `VideoPlayer` | `VideoPlayer.tsx` | Video player (21K LOC) |
| `PDFViewer` | `PDFViewer.tsx` | PDF viewer |

#### Performance & Monitoring

| Component | File | Purpose |
|-----------|------|---------|
| `GlobalPerformanceRuntime` | `GlobalPerformanceRuntime.tsx` | Performance runtime |
| `PerformanceDashboard` | `PerformanceDashboard.tsx` | Performance dashboard |
| `PerformanceBudgetEnforcer` | `PerformanceBudgetEnforcer.tsx` | Budget enforcement |
| `WebVitalsMonitor` | `WebVitalsMonitor.tsx` | Web Vitals monitor |
| `WebVitalsTracker` | `WebVitalsTracker.tsx` | Web Vitals tracker |
| `TBTMonitor` | `TBTMonitor.tsx` | TBT monitor |
| `PriceListWebVitals` | `PriceListWebVitals.tsx` | Price list vitals |
| `LCPImagePreloader` | `LCPImagePreloader.tsx` | LCP image preloader |
| `LCPOptimizer` | `LCPOptimizer.tsx` | LCP optimizer |
| `FontOptimizer` | `FontOptimizer.tsx` | Font optimizer |
| `IntentPrefetchManager` | `IntentPrefetchManager.tsx` | Intent-based prefetch |
| `LandingPreloadHints` | `LandingPreloadHints.tsx` | Preload hints |
| `ServiceWorkerManager` | `ServiceWorkerManager.tsx` | Service worker manager |
| `JavaScriptOrchestrator` | `JavaScriptOrchestrator.tsx` | JS orchestration |
| `LayoutThrottlingGuard` | `LayoutThrottlingGuard.tsx` | Layout throttling |
| `BrowserEngineGlassManager` | `BrowserEngineGlassManager.tsx` | Browser engine glass manager |

#### Content Rendering

| Component | File | Purpose |
|-----------|------|---------|
| `NewsContentRenderer` | `NewsContentRenderer.tsx` | Sanitized HTML with poll widgets |
| `NewsModal` | `NewsModal.tsx` | News article modal (21K LOC) |
| `ProcedureFaqAccordion` | `ProcedureFaqAccordion.tsx` | FAQ accordion |

#### Cookie & Privacy

| Component | File | Purpose |
|-----------|------|---------|
| `CookieBanner` | `CookieBanner.tsx` | Cookie consent banner |
| `CookieSettingsModal` | `CookieSettingsModal.tsx` | Cookie settings dialog |
| `CookieSettingsTrigger` | `CookieSettingsTrigger.tsx` | Settings trigger button |
| `CookiePolicyContent` | `CookiePolicyContent.tsx` | Cookie policy content |
| `PrivacyPolicyContent` | `PrivacyPolicyContent.tsx` | Privacy policy content |
| `TermsOfUseContent` | `TermsOfUseContent.tsx` | Terms of use content |

#### Deferred Loading

| Component | File | Purpose |
|-----------|------|---------|
| `DeferredFeaturedProceduresClient` | `DeferredFeaturedProceduresClient.tsx` | Deferred procedures |
| `DeferredNewsClient` | `DeferredNewsClient.tsx` | Deferred news |
| `DeferredTestimonialsClient` | `DeferredTestimonialsClient.tsx` | Deferred testimonials |
| `DeferredStyles` | `DeferredStyles.tsx` | Deferred styles |
| `DeferredStylesBundle` | `DeferredStylesBundle.tsx` | Deferred styles bundle |
| `DeferredCSSImport` | `DeferredCSSImport.tsx` | Deferred CSS import |

#### Observability Bootstrap

| Component | File | Purpose |
|-----------|------|---------|
| `ObservabilityBootstrap` | `ObservabilityBootstrap.tsx` | Observability init |
| `ObservabilityOverviewDashboard` | `ObservabilityOverviewDashboard.tsx` | Overview dashboard |
| `ObservabilityExample` | `ObservabilityExample.tsx` | Example usage |
| `GoogleAnalyticsConsentLoader` | `GoogleAnalyticsConsentLoader.tsx` | GA consent loader |

#### Shared Primitives

| Component | File | Purpose |
|-----------|------|---------|
| `GlassPanel` | `GlassPanel.tsx` | Glass panel (legacy, prefer `@/design-system` version) |
| `Modal` | `Modal.tsx` | Modal dialog |
| `SectionHeader` | `SectionHeader.tsx` | Section header |
| `BackgroundDecoration` | `BackgroundDecoration.tsx` | Background decoration |
| `ErrorBoundary` | `ErrorBoundary.tsx` | React error boundary (18K LOC) |
| `VirtualizedList` | `VirtualizedList.tsx` | Virtualized list |
| `Timeline` | `Timeline.tsx` | Timeline component |
| `TimelineItem` | `TimelineItem.tsx` | Timeline item |
| `AiSummaryCard` | `AiSummaryCard.tsx` | AI summary card |
| `CiGateStatusCard` | `CiGateStatusCard.tsx` | CI gate status |
| `MetricsSummary` | `MetricsSummary.tsx` | Metrics summary |
| `OverviewHeader` | `OverviewHeader.tsx` | Overview header |
| `DrilldownPanel` | `DrilldownPanel.tsx` | Drilldown panel |
| `RootCausePanel` | `RootCausePanel.tsx` | Root cause panel |

#### Core Hooks (`core/`)

| Hook | File | Purpose |
|------|------|---------|
| `useDeviceCapabilities` | `useDeviceCapabilities.ts` | Device capability detection |
| `useGalleryState` | `useGalleryState.ts` | Gallery state management |
| `useImagePreload` | `useImagePreload.ts` | Image preloading |
| `useIsolatedModalState` | `useIsolatedModalState.ts` | Isolated modal state |
| `useMobileGestures` | `useMobileGestures.ts` | Mobile gesture handling |
| `usePortalMount` | `usePortalMount.ts` | Portal mount management |
| `useStableCallbacks` | `useStableCallbacks.ts` | Stable callback references |

### Pricing (`src/features/pricing/`)

> See `ai-docs/pricing-system.md` for comprehensive documentation.

#### Main Components

| Component | File | Purpose |
|-----------|------|---------|
| `UnifiedPriceList` | `components/UnifiedPriceList.tsx` | Main orchestrator (45K LOC) |
| `UnifiedPriceList.optimized` | `components/UnifiedPriceList.optimized.tsx` | Optimized variant |

#### Header & Controls

| Component | File |
|-----------|------|
| `PricingHeaderPanel` | `components/PricingHeaderPanel.tsx` |
| `PriceListInteractivePanel` | `components/PriceListInteractivePanel.tsx` |
| `ProcedureSearchBar` | `components/ProcedureSearchBar.tsx` |
| `ViewToggle` | `components/ViewToggle.tsx` |
| `PriceListIcons` | `components/PriceListIcons.tsx` |
| `RefreshIndicator` | `components/RefreshIndicator.tsx` |
| `SearchPromptTag` | `components/SearchPromptTag.tsx` |

#### Category Navigation

| Component | File |
|-----------|------|
| `CategoryList` | `components/CategoryList.tsx` |
| `CategoryCardHeader` | `components/CategoryCardHeader.tsx` |
| `categoryGrouping` | `components/categoryGrouping.ts` |
| `categoryMetadata` | `components/categoryMetadata.ts` |

#### Doctor Selection

| Component | File |
|-----------|------|
| `DoctorSelectionCards` | `components/DoctorSelectionCards.tsx` |
| `DoctorFilter` | `components/DoctorFilter.tsx` |
| `doctorDisplayOrdering` | `components/doctorDisplayOrdering.ts` |
| `priceScopeHeuristics` | `components/priceScopeHeuristics.ts` |

#### Filter & State

| Component | File |
|-----------|------|
| `priceListFilters` | `components/priceListFilters.tsx` |
| `FilterSummary` | `components/FilterSummary.tsx` |
| `ResultsCounter` | `components/ResultsCounter.tsx` |
| `priceListViewModel` | `components/priceListViewModel.ts` |

#### Views & Display

| Component | File |
|-----------|------|
| `ListView` | `components/ListView.tsx` (67K LOC) |
| `PriceOverview` | `components/PriceOverview.tsx` |
| `PhysicianComparison` | `components/PhysicianComparison.tsx` |
| `PriceTag` | `components/PriceTag.tsx` |
| `ScopeBadge` | `components/ScopeBadge.tsx` |
| `InfoTooltip` | `components/InfoTooltip.tsx` |
| `ProcedureAdditionalFields` | `components/ProcedureAdditionalFields.tsx` |

#### Interactive Helpers

| Component | File |
|-----------|------|
| `DecisionHelper` | `components/DecisionHelper.tsx` |
| `PriceListIntroSection` | `components/PriceListIntroSection.tsx` |
| `PriceListFootnotes` | `components/PriceListFootnotes.tsx` |
| `decisionHelperConfig` | `components/decisionHelperConfig.ts` |
| `decisionHelperSearch` | `components/decisionHelperSearch.ts` |
| `supplementaryLocalization` | `components/supplementaryLocalization.ts` |

#### Skeletons & Loading

| Component | File |
|-----------|------|
| `PriceListHydrationSkeleton` | `components/PriceListHydrationSkeleton.tsx` |
| `PriceListSkeletonShell` | `components/PriceListSkeletonShell.tsx` |

#### Typography & Design Tokens

| Module | File |
|--------|------|
| `priceTypography` | `components/priceTypography.ts` |
| `tokens` | `components/tokens.ts` |
| `tokens.css` | `components/tokens.css` |
| `tokens.json` | `components/tokens.json` |

#### Central Export

- `components/index.ts` — barrel export for all pricing components

#### Supporting Modules

- `config/` — pricing configuration
- `hooks/` — pricing hooks (SSE, persisted state)
- `services/` — pricing services
- `stores/` — pricing state stores
- `types/` — pricing type definitions
- `utils/` — pricing utilities
- `validation/` — pricing validation schemas

### Procedures (`src/features/procedures/`)

#### Components

| Component | File | Purpose |
|-----------|------|---------|
| `TreatmentProcedureModal` | `components/TreatmentProcedureModal.tsx` | Treatment modal (75K LOC) |
| `DetailedProcedures` | `components/DetailedProcedures.tsx` | Detailed procedure listing (55K LOC) |
| `ProcedureCard` | `components/ProcedureCard.tsx` | Procedure display card |
| `ProcedureModal` | `components/ProcedureModal.tsx` | Procedure detail modal |
| `ProcedureModalBridge` | `components/ProcedureModalBridge.tsx` | Modal bridge |
| `ProcedureFilters` | `components/ProcedureFilters.tsx` | Filter controls |
| `ProcedureSearchBar` | `components/ProcedureSearchBar.tsx` | Search bar |
| `ProcedureNameGlassWrapper` | `components/ProcedureNameGlassWrapper.tsx` | Glass wrapper for name |
| `TreatmentMediaSection` | `components/TreatmentMediaSection.tsx` | Media section |
| `TreatmentStructuredSectionsPanel` | `components/TreatmentStructuredSectionsPanel.tsx` | Structured sections |
| `StructuredSectionImageCarousel` | `components/StructuredSectionImageCarousel.tsx` | Image carousel |

#### Sub-component Directories

| Directory | Contents |
|-----------|----------|
| `components/cards/` | `ProcedureCardBase` |
| `components/filters/` | `CategoryIcon`, `CategorySection`, `SubcategorySection` |
| `components/listing/` | `ProcedureListing` |
| `components/gallery/` | `ProcedureGallery` |
| `components/faq/` | `ProcedureFaqSection` |

#### AI Orchestration (`aiOrchestration/`)

| Module | File | Purpose |
|--------|------|---------|
| `orchestrationPipeline` | `orchestrationPipeline.ts` | AI pipeline (15K LOC) |
| `contextFingerprint` | `contextFingerprint.ts` | Context fingerprinting |
| `dependencyGraph` | `dependencyGraph.ts` | Dependency graph |
| `suggestions` | `suggestions.ts` | AI suggestions |
| `audit` | `audit.ts` | Audit logging |

#### Integration (`integration/`)

| Module | File | Purpose |
|--------|------|---------|
| `procedureIntegrationPipeline` | `procedureIntegrationPipeline.ts` | Integration pipeline |
| `payloadSchemas` | `payloadSchemas.ts` | Payload schemas |
| `observability` | `observability.ts` | Observability hooks |
| `correlation` | `correlation.ts` | Correlation tracking |

#### Supporting Modules

- `faqModule.ts` — FAQ module (18K LOC)
- `faqSnippets.ts` — FAQ snippets
- `internalLinkingPhase.ts` — Internal linking (31K LOC)
- `procedureEditorFormState.ts` — Editor form state
- `procedureFaqAiSystemPrompt.ts` — FAQ AI prompt
- `buildProcedureFaqClinicContext.ts` — FAQ clinic context
- `config/` — procedure module config
- `services/` — procedure services
- `types/` — procedure types
- `validation/` — validation schemas
- `hooks/` — procedure hooks

### SEO (`src/features/seo/`)

#### Components (`components/`)

| Component | File | Purpose |
|-----------|------|---------|
| `LocalSeoHero` | `LocalSeoHero.tsx` | Local SEO hero section |
| `LocalSeoPageShell` | `LocalSeoPageShell.tsx` | Page shell wrapper |
| `LocalSeoBreadcrumbs` | `LocalSeoBreadcrumbs.tsx` | Breadcrumbs |
| `LocalSeoConsultationCta` | `LocalSeoConsultationCta.tsx` | Consultation CTA |
| `LocalSeoContentSection` | `LocalSeoContentSection.tsx` | Content section |
| `LocalSeoFaqSection` | `LocalSeoFaqSection.tsx` | FAQ section |
| `LocalSeoLocationGrid` | `LocalSeoLocationGrid.tsx` | Location grid |
| `LocalSeoMedicalDisclaimer` | `LocalSeoMedicalDisclaimer.tsx` | Medical disclaimer |
| `LocalSeoTestimonialsSection` | `LocalSeoTestimonialsSection.tsx` | Testimonials |
| `LocalSeoGlassSurface` | `LocalSeoGlassSurface.tsx` | Glass surface wrapper |
| `LocalSeoParagraphText` | `LocalSeoParagraphText.tsx` | Paragraph text |

#### Services (`services/`)

| Service | File | Purpose |
|---------|------|---------|
| `medicalSchema` | `medicalSchema.ts` | Schema.org builders (48K LOC) |
| `schemaRegistry` | `schemaRegistry.ts` | Schema registry (53K LOC) |
| `seoConfig` | `seoConfig.ts` | Centralized SEO config (30K LOC) |
| `seoQuality` | `seoQuality.ts` | Duplicate detection, canonicals (19K LOC) |
| `seoSentinel` | `seoSentinel.ts` | Real-time validation (21K LOC) |
| `procedureSeo` | `procedureSeo.ts` | Procedure SEO (18K LOC) |
| `staffSeo` | `staffSeo.ts` | Staff SEO (28K LOC) |
| `seoAnalytics` | `seoAnalytics.ts` | SEO analytics (22K LOC) |
| `hreflangRegistry` | `hreflangRegistry.ts` | Hreflang management (21K LOC) |
| `schemaVocabularyHelpers` | `schemaVocabularyHelpers.ts` | Schema vocabulary helpers |

### Header (`src/features/header/`)

| Component | File | Purpose |
|-----------|------|---------|
| `LandingHeaderServer` | `components/LandingHeaderServer.tsx` | Server component header |
| `LandingHeaderClient` | `components/LandingHeaderClient.tsx` | Client header with scroll detection (36K LOC) |
| `MobileMenu` | `components/MobileMenu.tsx` | Mobile navigation menu |
| `AnnouncementBar` | `components/AnnouncementBar.tsx` | Announcement bar |

**Services:** `buildHeaderLabels` — header label construction

### Footer (`src/features/footer/`)

| Component | File | Purpose |
|-----------|------|---------|
| `Footer` | `components/Footer.tsx` | Main footer (26K LOC) |
| `FooterServer` | `components/FooterServer.tsx` | Server-side footer |

### Layout (`src/features/layout/`)

| Component | File | Purpose |
|-----------|------|---------|
| `Hero` | `components/Hero.tsx` | Hero wrapper |
| `IntroGlassPanel` | `components/IntroGlassPanel.tsx` | Intro glass panel |
| `SectionIntroPanel` | `components/SectionIntroPanel.tsx` | Section intro panel (14K LOC) |
| `DeferredHomeSections` | `components/DeferredHomeSections.tsx` | Deferred home sections (15K LOC) |
| `PageTemplate` | `components/PageTemplate.tsx` | Page template |
| `PageSection` | `components/PageSection.tsx` | Page section |
| `SectionWrapper` | `components/SectionWrapper.tsx` | Section wrapper |

### Navigation (`src/features/navigation/`)

| Component | File | Purpose |
|-----------|------|---------|
| `Breadcrumbs` | `components/Breadcrumbs.tsx` | Breadcrumb navigation |
| `HeartbeatSeparator` | `components/HeartbeatSeparator.tsx` | EKG heartbeat separator (27K LOC) |
| `InternalLinkingEngine` | `components/InternalLinkingEngine.tsx` | Internal linking |
| `MobileNav` | `components/MobileNav.tsx` | Mobile navigation |
| `NavigationMenu` | `components/NavigationMenu.tsx` | Navigation menu |
| `SidebarNav` | `components/SidebarNav.tsx` | Sidebar navigation |
| `TransitionLink` | `components/TransitionLink.tsx` | View transition link |

### Staff (`src/features/staff/`)

#### Components (`components/`)

| Component | File | Purpose |
|-----------|------|---------|
| `Staff` | `Staff.tsx` | Staff listing (13K LOC) |
| `StaffModal` | `StaffModal.tsx` | Staff detail modal (101K LOC) |
| `StaffCarousel` | `StaffCarousel.tsx` | Staff carousel |
| `CertificationsModal` | `CertificationsModal.tsx` | Certifications modal |
| `RotatingImages` | `RotatingImages.tsx` | Auto-rotating images |
| `TeamPhotosCarousel` | `TeamPhotosCarousel.tsx` | Team photos (28K LOC) |

#### Presentation (`presentation/`)

| Component | File | Purpose |
|-----------|------|---------|
| `StaffCard` | `StaffCard.tsx` | Staff card |
| `StaffFilter` | `StaffFilter.tsx` | Staff filter |
| `StaffListing` | `StaffListing.tsx` | Staff listing |
| `StaffSchedule` | `StaffSchedule.tsx` | Staff schedule |

**Hooks:** `useStaffData`, `useStaffFilter`

### Background (`src/features/background/`)

| Component | File | Purpose |
|-----------|------|---------|
| `SafePremiumBackground` | `components/SafePremiumBackground.tsx` | 3D/WebGL background with fallback (11K LOC) |
| `FuturisticHeroPanel` | `components/FuturisticHeroPanel.tsx` | Futuristic hero panel (25K LOC) |
| `PageIntroBackground` | `components/PageIntroBackground.tsx` | Page intro background |
| `SectionIntroBackground` | `components/SectionIntroBackground.tsx` | Section intro background |
| `WebGLErrorBoundary` | `components/WebGLErrorBoundary.tsx` | WebGL error boundary |

### 3D / Three.js (`src/features/three-d/`)

Three.js + R3F + Drei components, lazy-loaded and never in critical path.

| Component | File | Purpose |
|-----------|------|---------|
| `PremiumBackground` | `components/PremiumBackground.tsx` | 3D premium background |
| `PremiumBackgroundFallback` | `components/PremiumBackgroundFallback.tsx` | CSS fallback (8K LOC) |
| `Scene3D` | `components/Scene3D.tsx` | 3D scene container |
| `ParticleField` | `components/ParticleField.tsx` | Particle field |
| `MedicalModel` | `components/MedicalModel.tsx` | 3D medical model |
| `CennikIntroScene` | `components/CennikIntroScene.tsx` | Price list intro scene |

**Infrastructure:** `AdaptiveQualityContext`, `adaptiveQuality.ts` (quality modes: Premium/Balanced/Efficient/Survival), `config.ts`, `shaders/`

### Currency (`src/features/currency/`)

| Component | File | Purpose |
|-----------|------|---------|
| `CurrencySelector` | `components/CurrencySelector.tsx` | Currency selector with NBP rates (33K LOC) |
| `CurrencySelectorPhase5` | `components/CurrencySelectorPhase5.tsx` | Phase 5 variant (38K LOC) |

**Services:** currency services, exchange rate utilities

### Chatbot (`src/features/chatbot/`)

| Component | File | Purpose |
|-----------|------|---------|
| `ChatWidget` | `components/ChatWidget.tsx` | Global LLM chatbot widget (32K LOC) |

### Auth (`src/features/auth/`)

| Component | File | Purpose |
|-----------|------|---------|
| `AdminAccessContext` | `components/AdminAccessContext.tsx` | Admin access provider |
| `PermissionGate` | `components/PermissionGate.tsx` | Permission gate wrapper |

### Metadata (`src/features/metadata/`)

| Component | File | Purpose |
|-----------|------|---------|
| `StructuredData` | `components/StructuredData.tsx` | Schema.org structured data injection |

### Content (`src/features/content/`)

Content domain services and validation (no UI components — services only).

### News (`src/features/news/`)

News domain utilities: `seo-utils.ts`, `types.ts`, `validation.ts` (no UI components — UI is in `features/core/components/` and `features/admin/components/news-editor/`).

### Price Management (`src/features/price-management/`)

Price management types and validation (no UI components — UI is in `features/admin/components/price-manager/`).

## Cross-Cutting Modules (`src/modules/`)

### Booking (`src/modules/booking/`)

| Component | File | Purpose |
|-----------|------|---------|
| `BookingWizard` | `components/BookingWizard.tsx` | Multi-step booking wizard |
| `BookingForm` | `components/BookingForm.tsx` | Booking form |
| `BookingCalendar` | `components/BookingCalendar.tsx` | Calendar picker |
| `BookingConfirmation` | `components/BookingConfirmation.tsx` | Confirmation screen |

**Services:** booking services, workflow, API, config, validation

### Contact (`src/modules/contact/`)

| Component | File | Purpose |
|-----------|------|---------|
| `Contact` | `components/Contact.tsx` | Contact section wrapper |
| `ContactForm` | `components/ContactForm.tsx` | Contact form (9K LOC) |
| `ContactInfo` | `components/ContactInfo.tsx` | Contact info display |
| `ContactInfoPanel` | `components/ContactInfoPanel.tsx` | Contact info panel |
| `ContactDetails` | `components/ContactDetails.tsx` | Contact details |
| `EmergencyContactBlock` | `components/EmergencyContactBlock.tsx` | Emergency contact |
| `MapEmbed` | `components/MapEmbed.tsx` | Map embed |
| `OpeningHoursTable` | `components/OpeningHoursTable.tsx` | Opening hours |

### Medical Travel (`src/modules/medical-travel/`)

Medical tourism components for international patients.

| Component | File | Purpose |
|-----------|------|---------|
| `SatellitePageClient` | `components/SatellitePageClient.tsx` | Country-specific landing wrapper |
| `InternationalHero` | `components/InternationalHero.tsx` | International hero (15K LOC) |
| `WhyPolandSection` | `components/WhyPolandSection.tsx` | Value proposition section |
| `PricingComparison` | `components/PricingComparison.tsx` | Price comparison table |
| `PatientJourneySection` | `components/PatientJourneySection.tsx` | 5-step journey visualization |
| `AccommodationRecoverySection` | `components/AccommodationRecoverySection.tsx` | Stay/recovery info (19K LOC) |
| `InternationalFAQSection` | `components/InternationalFAQSection.tsx` | Country-specific FAQ |
| `ConsultationPage` | `components/ConsultationPage.tsx` | Consultation page (41K LOC) |
| `ForPatients` | `components/ForPatients.tsx` | For patients page (48K LOC) |
| `PillarPageClient` | `components/PillarPageClient.tsx` | Pillar page wrapper |
| `InternationalGalleryGridCarousel` | `components/InternationalGalleryGridCarousel.tsx` | Gallery carousel (19K LOC) |
| `MedicalTravelGate` | `MedicalTravelGate.tsx` | Feature gate |

### Branding (`src/modules/branding/`)

| Component | File | Purpose |
|-----------|------|---------|
| `PhotoGridCarousel` | `components/PhotoGridCarousel.tsx` | Photo grid carousel (18K LOC) |
| `EatByline` | `components/EatByline.tsx` | E-A-T byline |
| `FacialSilhouette` | `components/FacialSilhouette.tsx` | Facial silhouette |
| `FacialSilhouetteSvg` | `components/FacialSilhouetteSvg.tsx` | SVG variant |
| `PhotoEffects` | `components/PhotoEffects.tsx` | Photo effects |

**Modules:** `identity.ts`, `content.ts`, `colors.ts`, `assets.ts`, `resolver.ts`

### Theme (`src/modules/theme/`)

Multi-tenant theme system with runtime resolution.

| Module | File | Purpose |
|--------|------|---------|
| `resolver` | `resolver.ts` | Theme resolver |
| `runtime-resolver` | `runtime-resolver.ts` | Runtime theme resolution (5K LOC) |
| `validator` | `validator.ts` | Theme validation (7K LOC) |
| `override-schema` | `override-schema.ts` | Override schema (10K LOC) |
| `merge` | `merge.ts` | Theme merging |
| `compat` | `compat.ts` | Backward compatibility |
| `legacy-adapter` | `legacy-adapter.ts` | Legacy adapter |
| `css-flattener` | `css-flattener.ts` | CSS flattening |
| `preset-diff` | `preset-diff.ts` | Preset diffing |
| `tenant-presets` | `tenant-presets.ts` | Tenant presets |
| `animations` | `animations.ts` | Animation tokens |
| `spacing` | `spacing.ts` | Spacing tokens |
| `typography` | `typography.ts` | Typography tokens |
| `palettes` | `palettes.ts` | Color palettes |

### Google Business Profile (`src/modules/gbp/`)

GBP integration with services, hooks, and config.

## SEO Domain (`src/domains/seo/`)

Consolidated SEO domain module with engine, profiles, validators, and monitoring.

| Area | Path | Contents |
|------|------|----------|
| Engine | `engine/` | SEO scoring engine |
| Profiles | `profiles/` | Profile configurations |
| Validators | `validators/` | Validation rules |
| Monitoring | `monitoring/` | SEO monitoring |
| Services | `services/` | SEO services |
| Cache | `cache/` | SEO caching |
| Decision | `decision/` | Decision engine |
| Utils | `utils/` | Utilities |
| Compat | `compat/` | Compatibility layer |

## App-Level Components (`src/app/components/`)

| Component | File | Purpose |
|-----------|------|---------|
| `CookieConsentWrapper` | `CookieConsentWrapper.tsx` | Cookie consent wrapper |
| `CloudflareInsights` | `CloudflareInsights.tsx` | Cloudflare Speed Insights |
| `CloudflareSegmentedPerf` | `CloudflareSegmentedPerf.tsx` | Segmented performance |

## Shared Hooks (`src/hooks/`)

60+ hooks covering performance, gallery, pricing, navigation, observability, and more. Key hooks:

| Hook | Purpose |
|------|---------|
| `useOptimizedScroll` | Throttled scroll detection |
| `useReducedMotion` | Motion preference detection |
| `useExchangeRates` | NBP exchange rates |
| `usePriceListSSE` | SSE live price updates |
| `usePersistedExpandedKeys` | Persisted expanded state |
| `useFocusTrap` | Focus trap for modals |
| `useGalleryNavigation` | Gallery keyboard/touch navigation |
| `useHardwareCapabilities` | Hardware capability detection |
| `useAdaptivePerformance` | Adaptive performance tuning |
| `useViewTransitions` | View Transitions API |
| `usePageLoad` | Page load metrics (18K LOC) |

---

## Component Hierarchy & Dynamic Import Strategy

### Marketing Page Component Tree

```
HomePage (Server Component)
├── JSON-LD Schema Scripts (Server)
├── ScrollNarrativeSection (Client)
│   └── Hero (Client - 'use client')
│       ├── SafePremiumBackground (Client - 3D/WebGL)
│       ├── LandingHeaderServer → LandingHeaderClient (Client - scroll detection)
│       └── Hero content
├── ScrollNarrativeSection (Client)
│   ├── FeaturedGallery (Dynamic - SSR enabled)
│   │   └── ProgressiveImage / SmartImage (Client)
│   └── AboutSection (Dynamic - SSR enabled)
├── DeferredHomeSections (Client wrapper)
│   ├── DeferredFeaturedProceduresClient (Dynamic - ssr: false)
│   ├── DeferredNewsClient (Dynamic - ssr: false)
│   └── DeferredTestimonialsClient (Dynamic - ssr: false)
└── PartnersClient (Dynamic - SSR enabled)
```

### Dynamic Import Patterns

#### Pattern 1: Critical Content (Static Import)

```tsx
import Hero from '@/features/layout/components/Hero';
```

#### Pattern 2: SEO-Important Content (Dynamic with SSR)

```tsx
const PartnersClient = dynamic(() => import('@/features/core/components/PartnersClient'));
const AboutSection = dynamic(() => import('@/features/core/components/AboutSection'));
```

#### Pattern 3: Below-Fold Content (Client-Only)

```tsx
'use client';
const FeaturedProcedures = dynamic(
    () => import('@/features/core/components/DeferredFeaturedProceduresClient'),
    { ssr: false, loading: () => null }
);
```

#### Pattern 4: Heavy 3D Components (Lazy + No SSR)

```tsx
const PremiumBackground = dynamic(
    () => import('@/features/three-d/components/PremiumBackground'),
    { ssr: false, loading: () => <div className="bg-gradient-to-b from-gray-900 to-gray-800" /> }
);
```

### SSR Configuration Reference

| Pattern           | `ssr` Option        | Loading      | Use Case          |
| ----------------- | ------------------- | ------------ | ----------------- |
| Critical          | N/A (static)        | N/A          | Hero, header      |
| SEO-Important     | `true` or undefined | Optional     | Partners, About   |
| Below-fold        | `false`             | `() => null` | Deferred sections |
| Browser-only      | `false`             | Fallback     | 3D backgrounds    |
| Heavy interactive | `false`             | Skeleton     | Charts, maps      |

### Component Loading Priority

```
Priority 1: Critical Path (Immediate)
├── Hero
├── LandingHeaderServer → LandingHeaderClient
└── SafePremiumBackground (with fallback)

Priority 2: Important (After critical)
├── FeaturedGallery
├── AboutSection
└── PartnersClient

Priority 3: Deferred (requestIdleCallback)
├── DeferredFeaturedProceduresClient
├── DeferredNewsClient
└── DeferredTestimonialsClient

Priority 4: Interaction-triggered
├── Modals (NewsModal, StaffModal, GalleryModal, TreatmentProcedureModal)
├── Lightboxes
└── ChatWidget
```

### Performance Optimization Rules

1. **Use Server Components by default** — Only add `'use client'` when necessary
2. **Static import critical content** — Hero, navigation, above-fold
3. **Dynamic import with SSR for SEO** — Content that should be indexed
4. **ssr: false for below-fold** — Defer loading until after initial paint
5. **Provide loading fallbacks** — Prevent layout shift with skeletons
6. **Use requestIdleCallback** — Load non-critical content during idle time
7. **Prefer `@/design-system` imports** — Use canonical design system over legacy copies

---

## SEO Management Components

### ProcedureSeoFields (`src/features/admin/components/ProcedureSeoFields.tsx`)

Comprehensive SEO configuration panel for medical procedures with real-time scoring.

**Features:**

- Real-time SEO score analysis (0-100%)
- Visual score meters with color coding (red/yellow/green)
- Auto-generation of SEO fields via AI
- Polish transliteration for URL slugs (ą→a, ć→c, ę→e, ł→l, ń→n, ó→o, ś→s, ź→z, ż→z)
- Field validation with character counters
- Open Graph preview

**SEO Metrics Analyzed:**

1. Title length (30-60 characters optimal)
2. Meta description (120-160 characters optimal)
3. Slug validity (URL-safe, max 75 chars)
4. Keywords (3-10 keywords optimal)
5. Image alt text
6. Open Graph tags completeness
7. Canonical URL format
8. Readability score
9. Keyword density

### StaffSeoFields (`src/features/admin/components/StaffSeoFields.tsx`)

SEO configuration panel for staff/doctor profiles.

**Features:**

- Mirrors ProcedureSeoFields functionality
- Schema.org Physician structured data support
- Slug availability checking with real-time validation
- Staff-specific SEO recommendations
- Bio content analysis for keyword density

### SEO Quality Utilities (`src/features/seo/services/seoQuality.ts`)

SEO quality assurance library with duplicate detection.

**Features:**

- SimHash-based duplicate content detection (64-bit hashes)
- Content fingerprinting with n-gram analysis
- Canonical URL management
- Google indexation status tracking
- Content quality scoring (readability, keyword density)

### SEO Sentinel (`src/features/admin/components/SeoSentinel.tsx`, `src/features/seo/services/seoSentinel.ts`)

Centralized SEO validation system with configurable profiles.

**Files:**

- `src/features/admin/components/SeoSentinel.tsx` — UI component
- `src/features/seo/services/seoSentinel.ts` — Core validation engine
- `src/config/seoSentinelProfiles.ts` — Profile configuration

**Profiles:** `default`, `procedures`, `staff`, `news`, `local-seo`, `patient-content`

**Recommended Thresholds:**

| Profile           | Green ≥ | Yellow ≥ | Publish ≥ | Publish Draft ≥ |
| ----------------- | ------- | -------- | --------- | --------------- |
| `procedures`      | 82      | 55       | 74        | 64              |
| `staff`           | 82      | 55       | 74        | 64              |
| `news`            | 80      | 52       | 75        | 62              |
| `local-seo`       | 82      | 55       | 80        | 65              |
| `patient-content` | 78      | 50       | 68        | 58              |
| `default`         | 80      | 50       | 70        | 60              |

---

## International Patient Components (Medical Tourism)

Components for targeting international patients seeking plastic surgery in Poland. Located in `src/modules/medical-travel/components/`.

### SatellitePageClient

Main client-side wrapper for country-specific landing pages.

**Props:**

```typescript
interface SatellitePageClientProps {
    country: 'us' | 'uk' | 'de';
    title: string;
    subtitle: string;
    description: string;
}
```

### InternationalHero

Hero section optimized for international patient conversion with country flag emoji, multi-language badges, trust indicators, and glassmorphism styling.

### WhyPolandSection

Value proposition section: cost savings (50-75% vs home country), EU medical standards, geographic proximity, English-speaking team.

### PricingComparison

Interactive price comparison table by procedure and currency (PLN, EUR, GBP, USD).

### PatientJourneySection

5-step journey: Inquiry → Consultation → Travel → Procedure → Recovery. Airport transfer info (SZZ and BER).

### AccommodationRecoverySection

Stay duration by procedure, recovery timeline phases, accommodation recommendations, post-operative care.

### InternationalFAQSection

Country-specific FAQ accordion (USA_FAQS, UK_FAQS, GERMANY_FAQS).

---

## Patient Content Management

### PatientContentManager (`src/features/admin/components/PatientContentManager.tsx`)

Admin interface for managing "Dla Pacjentów" (For Patients) dynamic content (71K LOC).

**Features:**

- Content type selection (guide, preparation, faq, resource)
- Category assignment (before-visit, post-op, stay, finance, general)
- Icon picker (Lucide icons)
- File upload for downloadable resources
- Translation management via TranslationTabs
- AI-assisted content generation
- Publish/unpublish workflow with scheduling
- Drag-and-drop reordering

**Content Types:**

| Type          | Icon          | Purpose                                |
| ------------- | ------------- | -------------------------------------- |
| `guide`       | BookOpen      | Medical guides and educational content |
| `preparation` | ClipboardList | Pre-visit preparation instructions     |
| `faq`         | HelpCircle    | Frequently asked questions             |
| `resource`    | Download      | Downloadable documents                 |

---

## Location-Based SEO Components

### Location Management

Components for managing geographic targeting and location-procedure intersections.

**Location Types:** `city`, `region`, `country`, `metro_area`, `district`

**Entity Types:** `procedure`, `staff`, `news`, `patient_content`, `service`

### AI Content Generation

- `ai/generate-location-content/` — Generates E-E-A-T compliant content
- Content types: `full_page`, `summary`, `faq`, `meta`, `testimonial_prompt`
- Includes medical disclaimers and evidence-based guidelines

---

## News System Components

### NewsManager (`src/features/admin/components/NewsManager.tsx`)

Admin interface for managing news articles.

**Core Functionality:**

- List all news articles with pagination (50 items per page)
- Search articles by title, slug, excerpt, or author
- Filter by status: All, Published, Drafts
- Toggle publish status inline
- Delete articles with confirmation
- Navigate to article editor

**Auto-Refresh:** Refreshes on window focus, pageshow, and visibility change.

### NewsModal (`src/features/core/components/NewsModal.tsx`)

Premium glassmorphism modal for displaying news article content (21K LOC).

**Features:**

- Full-screen overlay with radial gradient backdrop
- Glassmorphism panel with multi-layer effects
- Hero image with gradient overlays
- Rich content rendering with `NewsContentRenderer`
- Author and date badges
- Smooth animations with Framer Motion

**Accessibility:**

- ARIA attributes: `role="dialog"`, `aria-modal="true"`, `aria-labelledby`
- Focus trap using `useFocusTrap` hook
- Escape key handler, body scroll lock, focus restoration
- Reduced motion support via `useReducedMotion`

### NewsContentRenderer (`src/features/core/components/NewsContentRenderer.tsx`)

Client component for rendering sanitized HTML news content with interactive poll widgets.

---

## Glassmorphism Components

The following components feature glassmorphism design:

| Component        | Location                                         | Key Features                                           |
| ---------------- | ------------------------------------------------ | ------------------------------------------------------ |
| GlassPanel       | `src/design-system/components/GlassPanel/`       | Gradient borders, radial highlights, variants, stories |
| StaffCarousel    | `src/features/staff/components/StaffCarousel.tsx` | Premium glass cards, wave animations                   |
| HeroSection      | `src/features/core/components/HeroSection.tsx`   | Premium logo section, animated gradient                |
| PartnersClient   | `src/features/core/components/PartnersClient.tsx` | Glassmorphism section design                           |
| TestimonialsClient | `src/features/core/components/TestimonialsClient.tsx` | Navigation, enhanced card styling                |
| NewsClient       | `src/features/core/components/NewsClient.tsx`    | Premium glassmorphism design                           |
| FeaturedGallery  | `src/features/core/components/FeaturedGallery.tsx` | Glassmorphism visual effects                         |
| Services         | `src/features/core/components/Services.tsx`      | Glassmorphism with scroll animations                   |
| ConsultationPage | `src/modules/medical-travel/components/ConsultationPage.tsx` | Premium glassmorphism effects                |

### GlassPanel Design (Canonical)

The canonical GlassPanel lives in `src/design-system/components/GlassPanel/` with:

- `GlassPanel.tsx` — Main component (8K LOC)
- `GlassPanel.variants.ts` — Variant definitions
- `GlassPanel.stories.tsx` — Storybook stories
- `GlassPanel.test.tsx` — Component tests

Multi-layer glassmorphism:

- **Layer 0**: Ambient glow behind card (`blur-2xl`)
- **Layer 1**: Purple/gold glow effect
- **Layer 2**: Gradient border frame
- **Layer 3**: Main glass panel with backdrop blur
- **Layer 4**: Inner glass with gradient
- **Layer 5**: Radial highlights

### Component Contracts

Token-level contracts defined in `src/design-system/tokens/component-contracts/`:

- `glass-panel.contract.ts`
- `hero-panel.contract.ts`
- `intro-glass-panel.contract.ts`

---

## Deprecated / Removed Components

The following components have been removed or superseded and should not be reintroduced:

| Component | Status | Replacement |
|-----------|--------|-------------|
| `LoadingOverlay` | Removed | `ThinkingOverlay` (`src/features/core/components/`) |
| `PremiumLoadingOverlay` | Removed | `ThinkingOverlay` |
| `ServiceManager` | Removed | N/A (legacy pattern) |
| `ProcedureIntentFilterSet` | Removed | N/A (legacy pattern) |
| `MedicalHeader` | Removed | `LandingHeaderServer` / `LandingHeaderClient` |
| `src/components/*` | Removed | Migrated to `src/features/*`, `src/design-system/*`, `src/modules/*` |
