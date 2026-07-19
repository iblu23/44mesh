# Changelog

All notable changes to the ALIEN luxury medical platform are documented here.

## [Unreleased]

### Orchestrator & Agent Runtime (2026-04-06)

- Removed the executable EEC Claude hook bridge from `.claude/settings.json`; ALIEN now relies on the in-repo 21-mesh Python orchestrator only.
- Added ALIEN runtime inventory helpers and startup logging for skill count, EEC-hook status, and orchestrator discovery without changing the skill registry.
- Extended orchestrator smoke coverage to assert skill-count stability, EEC hook removal, dynamic skill loading, and single-orchestrator topology.
- Marked `ALIEN_AGENT.md` as a legacy compatibility file; maintain new agent behavior only in `.github/agents/ALIEN.agent.md`, `.github/copilot-instructions.md`, and `AGENTS.md`.

### Pricing & Currency System (2026-03-12)

#### Price Catalog Database

**New Tables:**

- `price_catalog_entries` - Dedicated default pricing records for the price list
- `price_catalog_doctor_overrides` - Doctor-specific pricing overrides
- `doctor_procedure_prices` - Legacy mirrored table for backward compatibility

**Database Migration:**

- `scripts/add-price-catalog-tables.sql` - Creates dedicated price catalog tables and backfills from procedures

#### Exchange Rate System

**New Tables:**

- `exchange_rates` - Currency exchange rates with PLN as base
- `exchange_rate_settings` - Commercial margin and rounding configuration

**Features:**

- Real-time exchange rates for EUR, USD, GBP
- Configurable commercial margin per currency
- Rounding precision settings
- User currency preference persistence

#### Pricing API Endpoints

- `GET /api/procedures/price-list` - Public pricing list with currency formatting
- `GET /api/exchange-rates` - Public exchange rates
- `PUT /api/exchange-rates` - Admin exchange rate management
- `GET /api/exchange-rates/settings` - Get margin/rounding settings
- `PUT /api/exchange-rates/settings` - Admin margin configuration
- `GET /api/user/preferences/currency` - User currency preference
- `PUT /api/user/preferences/currency` - Set user currency preference

#### Pricing Components

- `PriceCatalogManager` - Admin interface for managing price catalog
- `DoctorPricingPanel` - Doctor-specific pricing overrides
- `CurrencySelector` - User currency selection component
- `PriceDisplay` - Currency-formatted price display

---

### International Markets Expansion (2026-03-11)

#### Satellite Landing Pages

**New Routes:**

- `/plastic-surgery-usa-patients` - American patients landing page
- `/plastic-surgery-uk-patients` - British patients landing page
- `/plastic-surgery-germany-patients` - German patients landing page
- `/international-plastic-surgery-poland` - General international page

**Features:**

- Country-specific hero sections
- Pricing comparison by country
- Patient journey timelines
- Accommodation and recovery information
- Country-specific FAQ sections

#### Sitemap Updates

- Dynamic sitemap entries for all international markets
- Locale-aware URL generation

---

### Middleware Enhancements (2026-03-10)

#### Third-Party Proxy Handling

- Google Tag Manager path rewrites
- Enhanced locale detection for international paths
- Improved rewrite rules for tracking scripts

---

### LandingHeader International Menu (2026-03-09)

#### New Features

- Dropdown menu with international market links
- Click-outside detection for menu dismissal
- Responsive design for mobile devices

#### Components

- `InternationalMenu` - Dropdown menu component
- `useClickOutside` - Custom hook for click detection

---

### SEO Management System (2026-03-04)

#### Procedure SEO (`src/lib/procedureSeo.ts`, `src/components/admin/ProcedureSeoFields.tsx`)

**New Features:**

- **Comprehensive SEO Analysis**: Real-time SEO scoring with 9 metrics (title, description, slug, keywords, imageAlt, ogTags, canonical, readability, keywordDensity)
- **Polish Transliteration**: Full Polish character mapping (ą, ć, ę, ł, ń, ó, ś, ź, ż) to ASCII for URL-friendly slugs
- **Auto-Generation**: AI-powered auto-generation of SEO fields based on procedure content
- **Visual Score Meter**: Color-coded progress indicators (red/yellow/green) for each SEO metric
- **Limits & Validation**: Enforced character limits (title: 30-60, description: 120-160, slug: max 75)
- **Keyword Density Analysis**: Automatic analysis of keyword usage in content
- **Readability Scoring**: Flesch Reading Ease adapted for Polish medical content

**Technical Implementation:**

```typescript
// SEO score thresholds
SEO_LIMITS = {
    title: { min: 30, optimal: 50, max: 60 },
    description: { min: 120, optimal: 150, max: 160 },
    slug: { max: 75 },
    keywords: { min: 3, max: 10 },
};
```

**Database Migration:**

- `scripts/add-procedure-seo-columns.sql` - Adds 11 SEO columns to procedures table

#### Staff SEO (`src/lib/staffSeo.ts`, `src/components/admin/StaffSeoFields.tsx`)

**New Features:**

- **Mirrored Procedure SEO**: Consistent SEO analysis for staff profiles
- **Schema.org Physician Support**: JSON-LD structured data generation for medical professionals
- **Staff-Specific Metrics**: Tailored analysis for doctor/specialist profiles
- **Slug Availability Check**: Real-time validation against existing staff slugs

**Database Migration:**

- `scripts/add-staff-seo-columns.sql` - Adds 12 SEO columns to staff table (includes slug)

#### Unified Slug Check API (`src/app/api/admin/check-slug/route.ts`)

**New Endpoint:**

- `GET /api/admin/check-slug?slug={slug}&type={procedure|staff|service|news}&exclude_id={id}`
- Validates slug uniqueness across entity types
- Supports exclusion of current entity (for edit operations)

---

### Patient Content Management System (2026-03-03)

#### Patient Content API (`src/app/api/patient-content/`)

**New Endpoints:**

- `GET /api/patient-content` - List content with filtering (type, category, published status)
- `POST /api/patient-content` - Create new content (admin only)
- `GET /api/patient-content/[id]` - Get single content item
- `PUT /api/patient-content/[id]` - Update content (admin only)
- `DELETE /api/patient-content/[id]` - Delete content (admin only)

**Content Types:**

- `guide` - Medical guides and educational content
- `preparation` - Pre-visit preparation instructions
- `faq` - Frequently asked questions
- `resource` - Downloadable resources and documents

**Categories:**

- `before-visit` - Pre-appointment preparation
- `post-op` - Post-operative care instructions
- `stay` - Clinic stay information
- `finance` - Payment and financing information
- `general` - General information

**Features:**

- Multi-language support via content_translations table
- Icon selection (Lucide icons)
- File attachments with download tracking
- SEO metadata per content item
- Publish/draft workflow with scheduling
- Ordering via order_index

#### Patient Content Manager (`src/components/admin/PatientContentManager.tsx`)

**Admin Interface:**

- List view with search and filter capabilities
- Content type badges and category grouping
- Drag-and-drop reordering
- Inline publish/unpublish toggle
- Translation management via TranslationTabs integration
- AI form filling support via AIFormFillButton

**Database Migration:**

- `scripts/add-patient-content-table.sql` - Creates patient_content table with indexes

---

### News Block Editor (2026-03-02)

#### Block-Based Editor (`src/components/admin/news-editor/block-editor/`)

**New Architecture:**

- **BlockEditor** - Main container with drag-and-drop support (@dnd-kit)
- **BlockWrapper** - Sortable wrapper for individual blocks
- **BlockRenderer** - Renders different block types
- **InlineToolbar** - Floating formatting toolbar for text selection
- **EditableContent** - Content-editable wrapper with cursor preservation

**Block Types:**

| Type          | Description                      |
| ------------- | -------------------------------- |
| `paragraph`   | Rich text paragraph              |
| `heading`     | H2, H3, H4 headings              |
| `image`       | Image with caption and alignment |
| `quote`       | Blockquote with attribution      |
| `list`        | Bulleted lists                   |
| `orderedList` | Numbered lists                   |
| `table`       | Data tables                      |
| `divider`     | Horizontal rule                  |
| `callout`     | Highlighted info boxes           |
| `code`        | Code blocks                      |
| `html`        | Raw HTML embed                   |
| `poll`        | Interactive poll widget          |

**Features:**

- **Drag & Drop**: Reorder blocks via @dnd-kit/sortable
- **Undo/Redo**: Full history stack with keyboard shortcuts (Ctrl+Z/Ctrl+Y)
- **Inline Formatting**: Bold, italic, link, text alignment toolbar
- **HTML Conversion**: Bidirectional conversion between blocks and HTML
- **Paste Handling**: Smart paste from Word/Google Docs
- **Accessibility**: Keyboard navigation, ARIA labels, focus management

**Utilities:**

- `block-factory.ts` - Block creation helpers
- `html-parser.ts` - HTML to blocks conversion
- `html-serializer.ts` - Blocks to HTML export
- `selection.ts` - Text selection and range utilities

---

### Chatbot Enhancements (2026-03-01)

#### Enhanced Prompts (`src/app/api/chatbot/message/route.ts`)

**Luxury Brand Voice:**

- Refined persona for "discerning local and international clientele"
- Emphasis on "refined luxury, absolute discretion, uncompromising medical integrity"
- Target demographic: high-income professionals aged 28-60
- Tone: warm yet professionally distant, reassuring without being familiar

**Safety Guardrails:**

- Explicit prohibition on diagnosis and treatment advice
- Mandatory in-person consultation disclaimer
- Emergency redirection to human staff
- Evidence-based medical standards (EU regulatory frameworks)

**Admin Language Rule:**

- Automatic language detection from admin dashboard context
- Persistent language selection across conversation
- Support for Polish, English, German

**See Also:**

- `ai-docs/chatbot-prompt-inventory.md` - Complete prompt documentation

---

### News System Enhancements (2026-02-28)

#### NewsManager (`src/components/admin/NewsManager.tsx`)

**New Features:**

- **Search & Filter**: Real-time search by title, slug, excerpt, or author
- **Status Filtering**: Toggle between All, Published, and Draft articles
- **Live Updates**: Auto-refresh on window focus, pageshow, and visibility change
- **SEO Indicators**: Visual badge showing SEO configuration status
- **Route Consolidation**: Editor now uses unified `create?edit=slug` pattern

**Technical Changes:**

- Added `useCallback` and `useMemo` for performance optimization
- Implemented event listeners for `focus`, `pageshow`, and `visibilitychange`
- Added `FilterMode` type: `'all' | 'published' | 'draft'`
- Enhanced with loading skeletons and keyboard navigation

**Commits:**

- `b2586b61` - Restore auto-refresh behavior with window event listeners
- `812b23bf` - Consolidate create/edit pages into single route
- `6e424f07` - Improve error handling and image upload

#### NewsModal (`src/components/NewsModal.tsx`)

**Major Refactor:**

- **Accessibility Overhaul**: Full ARIA support, focus trap, escape handling
- **Portal Rendering**: Now renders via `createPortal` for proper z-index management
- **i18n Support**: Date localization for Polish, English, and German
- **Premium Styling**: Gold accent lines, radial highlights, gradient borders

**New Features:**

- `useFocusTrap` hook integration for keyboard navigation
- `useReducedMotion` support for accessibility
- Body scroll lock when modal is open
- Returns focus to trigger element on close
- Shimmer entrance animation
- Author badge display

**Technical Changes:**

- Added `useMemo` for date formatting optimization
- Implemented `useCallback` for escape key handler
- Added `useRef` for modal, close button, and previous focus tracking
- Uses `createPortal` to render outside React tree

**Commits:**

- `2a532c5c` - Enhance with accessibility improvements and optimized rendering

#### NewsContentRenderer (`src/components/NewsContentRenderer.tsx`)

**New Component:**

- Client-side HTML sanitizer for news content
- Poll widget with voting functionality
- ARIA live regions for accessibility
- Keyboard navigation support (Arrow keys, Home, End, Enter/Space)

---

### UI/Theme Enhancements

#### Glassmorphism Design System

The platform has been updated with a comprehensive glassmorphism design system featuring:

- **Premium Visual Effects**: Multi-layer glass panels with gradient borders, radial highlights, and ambient glows
- **Scroll-Triggered Animations**: Components now animate into view with refined timing
- **Accessibility**: Reduced motion support for users who prefer less animation
- **Warm Beige Color Palette**: Transitioned from purple to warm beige tones (#cea277, #f0e8ef, #ede8f5)
- **Dark Plum Base**: Updated color palette to consistent dark plum (#2d202c)

#### Components Enhanced

| Component            | Changes                                                                                                             |
| -------------------- | ------------------------------------------------------------------------------------------------------------------- |
| `StaffCarousel`      | Premium glass card design with multi-layer glassmorphism, wave pattern animations, ambient glows, and hover effects |
| `GlassPanel`         | Enhanced with scroll-triggered animations, gradient borders, radial highlights                                      |
| `HeroSection`        | Premium glassmorphism effects with animated gradient elements                                                       |
| `Hero`               | Added premium logo section with animated gradient                                                                   |
| `Partners`           | Premium glassmorphism section design                                                                                |
| `Testimonials`       | Glassmorphism with navigation, enhanced card styling                                                                |
| `News`               | Premium glassmorphism design                                                                                        |
| `AboutSection`       | Glassmorphism enhancements                                                                                          |
| `FeaturedGallery`    | Glassmorphism visual effects                                                                                        |
| `CenterGallery`      | Scroll-triggered animations                                                                                         |
| `SafetyPillars`      | Scroll-triggered animations                                                                                         |
| `TechnologyFeatures` | Scroll-triggered animations                                                                                         |
| `Services`           | Glassmorphism with scroll animations                                                                                |
| `ConsultationPage`   | Premium glassmorphism effects                                                                                       |

#### Theme Updates

- **3D Background**: Improved wave visibility with increased lightness
- **3D Background**: Added subtle purple tones for better wave visibility
- **Logo**: Updated logo path and sizing across components

---

## [2026-02-XX] - Recent Changes Detail

### Commit History

| Commit     | Description                                                                               |
| ---------- | ----------------------------------------------------------------------------------------- |
| `52a23e00` | Style: enhance StaffCarousel with glassmorphism and refined animations                    |
| `637a802d` | Style: enhance glassmorphism with scroll-triggered animations                             |
| `74b896ac` | Style: enhance glassmorphism components with premium visual effects and scroll animations |
| `c51fd59d` | Style: enhance News component with premium glassmorphism design                           |
| `710be4be` | Style: enhance Partners section with premium glassmorphism                                |
| `ae8befd2` | Style: enhance testimonials component with premium glassmorphism and navigation           |
| `9c08c32e` | Style: add premium logo section to hero with animated gradient                            |
| `7a7ec25a` | Style: enhance consultation page intro with premium glassmorphism effects                 |
| `931901d7` | Style: enhance hero component with premium glassmorphism effects                          |
| `ae9ec264` | Style: redesign staff page intro with premium glass panel                                 |
| `0fb1a3ee` | Style: update logo path and sizing across components                                      |
| `494784c6` | Style: increase 3D background wave lightness for better visibility                        |
| `0d65e60f` | Style: enhance 3D background with subtle purple tones for better wave visibility          |
| `187d02f7` | Refactor: switch from purple to warm beige glass panel styling                            |
| `df535c8e` | Refactor: update color palette to consistent dark plum (#2d202c)                          |

### StaffCarousel Technical Details

The StaffCarousel component (`src/components/StaffCarousel.tsx`) was significantly enhanced with:

- **Multi-layer glassmorphism**:
    - Layer 0: Ambient glow behind card (blur-2xl)
    - Layer 1: Purple/gold glow effect
    - Layer 2: Gradient border frame
    - Layer 3: Main glass panel with backdrop blur
    - Layer 4: Radial highlights

- **Animations**:
    - Wave pattern entrance animation (staggered by row/column)
    - Hover effects with scale transforms
    - "Zobacz" (View) button with animated arrow
    - Reduced motion support

- **Design Elements**:
    - Portrait images with object-position: 50% 15%
    - Gradient overlays for text readability
    - Premium typography with script font for names
    - "Dyrektor" / "Specjalista" badge indicators

### GlassPanel Technical Details

The shared GlassPanel component (`src/components/shared/GlassPanel.tsx`) received:

- Scroll-triggered animations using framer-motion
- Gradient border frames
- Radial highlight effects
- Improved accessibility with prefers-reduced-motion

---

## Architecture Notes

### Stack Updates

- **Framework**: Next.js 15 App Router + React 19
- **Animation**: Framer Motion for complex animations
- **3D**: Three.js with R3F for PremiumBackground
- **Database**: PostgreSQL via Neon + Drizzle ORM

### Performance Considerations

- 3D components are lazily loaded
- Effect modules are performance-sensitive
- Reduced motion support for accessibility
- Lighthouse ≥ 90 target maintained

### Security

- Security headers preserved in middleware
- x-request-id propagation for traceability
- Input validation on all API endpoints

---

## Migration Notes

### For Developers

When working with the new glassmorphism components:

1. Use CSS custom properties for colors (e.g., `var(--beige-richest-hex, #cea277)`)
2. Always test with `prefers-reduced-motion: reduce`
3. Maintain accessibility contrast ratios
4. Use the gradient border technique for premium effects

### Theme Variables

The following CSS variables are now available:

```css
--beige-iris-hex: #ede8f5;
--beige-cashmere-hex: #f0e8ef;
--beige-richest-hex: #cea277;
--dark-plum: #2d202c;
```

---

## Previous Changes

For earlier changes, please refer to the git history:

```bash
git log --oneline
```

## Known Issues

- None at this time.

## Contributing

When making UI changes:

1. Follow the glassmorphism design patterns established in StaffCarousel
2. Test with reduced motion enabled
3. Maintain the warm beige color palette
4. Update this changelog with your changes
