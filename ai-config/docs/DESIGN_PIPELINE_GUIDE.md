# ALIEN Design Pipeline Guide — Full UI Extraction & Figma/Stitch Sync

**Date**: 2026-03-26 | **Branch**: main | **Status**: Pipeline tools built, first extraction complete

---

## Current State

### What's Built

All 10 pipeline tools are operational in `internal/design/tooling/`:

| #   | Tool                                                   | npm Script                                                                     | Status                                         |
| --- | ------------------------------------------------------ | ------------------------------------------------------------------------------ | ---------------------------------------------- |
| 1   | `extract_ui_from_code`                                 | `npm run design:extract`                                                       | ✅ Working — 346 files scanned, 254 components |
| 2   | `normalize_design_tokens`                              | `npm run design:normalize`                                                     | ✅ Working — 380 tokens resolved               |
| 3   | `detect_components`                                    | `npm run design:detect`                                                        | ✅ Working — 346 components classified         |
| 4   | `save_design_snapshot` (raw)                           | `npm run design:snapshot:raw`                                                  | ✅ Working — 577KB snapshot                    |
| 5   | `create_figma_file`                                    | `npm run design:figma:create`                                                  | ✅ Working — manifest created                  |
| 6   | `sync_figma_nodes`                                     | `npm run design:figma:nodes`                                                   | ✅ Working — 344 nodes, 5 pages                |
| 7   | `apply_auto_layout`                                    | `npm run design:figma:layout`                                                  | ✅ Working — 233 nodes enriched                |
| 8   | `enhance_visual_design`                                | `npm run design:figma:enhance`                                                 | ✅ Working — 344 nodes enhanced                |
| 9   | `save_design_snapshot` (enhanced)                      | `npm run design:snapshot:enhanced`                                             | ✅ Working — 752.5KB snapshot                  |
| 10  | `run_figma_sync_script` + `run_figma_transform_script` | `npm run design:figma:sync:script` / `npm run design:figma:transform:pipeline` | ✅ Working (dry-run verified)                  |

### What Exists in `internal/design/`

```
generated-ui/extraction-2026-03-26T13-11-38.json     ← 346 components extracted
tokens/normalized-2026-03-26T13-11-46.json            ← 380 tokens mapped
components/detected-2026-03-26T13-11-52.json          ← 346 components classified
figma-data/sync-manifest-2026-03-26T13-20-45.json     ← 344 Figma node specs
figma-data/layout-enriched-2026-03-26T13-20-51.json   ← Auto Layout enriched
figma-data/enhanced-2026-03-26T13-21-02.json          ← Glassmorphism enhanced
snapshots/raw-ui-2026-03-26T13-27-37.json             ← Pre-enhancement snapshot
snapshots/enhanced-ui-2026-03-26T13-27-44.json        ← Post-enhancement snapshot
```

### Component Inventory (from detection)

| Priority     | Count | Key Components                                                                                                                                                                   |
| ------------ | ----- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Critical** | 12    | GlassPanel, Consultation, UnifiedPriceList, IntroGlassPanel, ForPatients, SectionHeader, Gallery, NewsPageClient, OurCenterContent, DetailedProcedures, StaffPageClient, Contact |
| **High**     | 125   | HeroSection, LandingHeader, MedicalHeader, Footer, BookingCalendar, ProcedureCard, CookieBanner, ScrollNarrativeSection, BreadcrumbNav, etc.                                     |
| **Medium**   | 77    | Admin components, forms, modals                                                                                                                                                  |
| **Low**      | 130   | Utilities, pages, internal components                                                                                                                                            |
| **Skip**     | 2     | Non-visual utilities                                                                                                                                                             |

### Categories

| Category   | Count | Notes                                        |
| ---------- | ----- | -------------------------------------------- |
| GlassPanel | 12    | All 12 are critical — the design system core |
| Page       | 92    | Full page layouts (admin + marketing)        |
| Unknown    | 149   | Need manual classification refinement        |
| Section    | 20    | Hero, footer, content sections               |
| Media      | 22    | Image/video components                       |
| Modal      | 10    | Dialogs and overlays                         |
| Form       | 9     | Input forms and selectors                    |
| Layout     | 9     | Structural layouts                           |
| List       | 9     | List/table display                           |
| Card       | 5     | Procedure cards, profile cards               |
| Header     | 3     | LandingHeader, MedicalHeader, BreadcrumbNav  |
| Navigation | 2     | Nav menus                                    |
| Button     | 2     | CTA buttons                                  |
| Utility    | 2     | Non-visual helpers                           |

---

## Suggested Next Steps (Logical Order)

### Phase A — Stitch Project Setup & Design System Foundation

**Goal**: Create the ALIEN project in Stitch and establish the design system tokens so all generated screens inherit the correct visual language.

#### Step A1: Create Stitch Project

```
Tool: mcp_stitch_create_project
Params: { title: "ALIEN Vision — Luxury Medical Aesthetics" }
Result: Project ID (save this — used in all subsequent calls)
```

#### Step A2: Create ALIEN Design System

```
Tool: mcp_stitch_create_design_system
Params: {
  projectId: "<project-id-from-A1>",
  designSystem: {
    colorPalette: {
      primary: "#cea378",
      saturation: "MEDIUM"
    },
    typography: {
      fontFamily: "Inter",
      headingWeight: "SEMIBOLD",
      bodyWeight: "REGULAR"
    },
    shape: {
      cornerRoundness: "LARGE"
    },
    appearance: {
      lightModeBackground: "#e4dde2",
      darkModeBackground: "#2e192b"
    },
    designMd: "Ultra-premium luxury medical glassmorphism aesthetic. Lighter, luminous palette — champagne gold (#cea378) and soft plum (#2e192b). Multi-layer glass panels with ambient glow, purple glass-like borders (rgba(139,92,246,0.20)), and deep backdrop blur. Transparent headers with scroll-aware behavior. Maximize visual impact through elegant restraint — generous whitespace, editorial typography, spa-like serenity. WCAG 2.1 AA compliant."
  }
}
Result: Design System Asset ID (save this)
```

#### Step A3: Update Design System to Apply

```
Tool: mcp_stitch_update_design_system
Params: { name: "assets/<asset-id>", projectId: "<project-id>", designSystem: <same as above> }
```

#### Step A4: Verify

```
Tool: mcp_stitch_list_design_systems
Params: { projectId: "<project-id>" }
→ Confirm design system is active and tokens match
```

---

### Phase B — Critical Component Screens (GlassPanel Family)

**Goal**: Generate the 12 critical GlassPanel-based components as Stitch screens. These are the design system core and must be pixel-perfect before moving to high-priority components.

**Approach**: Use `mcp_stitch_generate_screen_from_text` with detailed descriptions built from the enhanced pipeline data. The SKILL.md contains ready-made templates.

#### Step B1: Generate GlassPanel Base Screen

```
Tool: mcp_stitch_generate_screen_from_text
Params: {
  projectId: "<project-id>",
  modelId: "GEMINI_3_1_PRO",
  deviceType: "DESKTOP",
  prompt: "A luxury glassmorphism card component with: ..."
  (use the GlassPanel Card template from SKILL.md)
}
```

#### Step B2: Generate Remaining Critical Screens

Generate one screen per critical component. Suggested order (dependency-aware):

| Order | Component              | Description Seed                                    |
| ----- | ---------------------- | --------------------------------------------------- |
| 1     | **GlassPanel**         | Base glass card with 6-layer system                 |
| 2     | **SectionHeader**      | Glass-styled section title with gold accent divider |
| 3     | **IntroGlassPanel**    | Hero intro panel with large heading + CTA           |
| 4     | **Consultation**       | Consultation booking glass card with form fields    |
| 5     | **ForPatients**        | Patient information panel with bullet points        |
| 6     | **Contact**            | Contact form inside glass panel with gold borders   |
| 7     | **Gallery**            | Image gallery grid inside glass container           |
| 8     | **UnifiedPriceList**   | Pricing table with currency selector, glass styling |
| 9     | **DetailedProcedures** | Procedure list with expandable details              |
| 10    | **StaffPageClient**    | Doctor cards grid with glassmorphism                |
| 11    | **NewsPageClient**     | News article grid inside glass panels               |
| 12    | **OurCenterContent**   | About/center info with image and text layout        |

For each, construct the prompt from:

- The component's `screenDescription` field in `detected-*.json`
- The token data from `normalized-*.json` (exact hex values)
- The enhanced node spec from `enhanced-*.json` (layer effects)

#### Step B3: Apply Design System to All Critical Screens

```
Tool: mcp_stitch_apply_design_system
Params: {
  projectId: "<project-id>",
  assetId: "<design-system-asset-id>",
  selectedScreenInstances: [
    { screenId: "<screen-1-id>" },
    { screenId: "<screen-2-id>" },
    ...all 12
  ]
}
→ Ensures all screens inherit ALIEN tokens
```

#### Step B4: Save Snapshot

```bash
npm run design:snapshot:raw  # Record state before any manual edits
```

---

### Phase C — High-Priority Component Screens (Marketing Shell)

**Goal**: Generate the key marketing-facing components that make up the public website experience.

#### Step C1: Marketing Shell Components (batch of 10)

| Component                  | Type       | Notes                                    |
| -------------------------- | ---------- | ---------------------------------------- |
| **LandingHeader**          | Header     | Transparent, scroll-aware, gold CTA pill |
| **MedicalHeader**          | Header     | Silk layer effects variant               |
| **HeroSection**            | Section    | Full-width gradient + animated overlay   |
| **Footer**                 | Section    | Dark plum background, gold accents       |
| **Hero**                   | Section    | Main landing hero with 3D background     |
| **CookieBanner**           | Section    | Bottom banner with glass effect          |
| **ProcedureCard**          | Card       | Individual procedure in glass card       |
| **BookingCalendar**        | Form       | Date/time selection with glass styling   |
| **ScrollNarrativeSection** | Section    | Scroll-triggered animated section        |
| **BreadcrumbNav**          | Navigation | Breadcrumb with transparent background   |

For each: `mcp_stitch_generate_screen_from_text` → apply design system → verify.

#### Step C2: International Patient Pages (batch of 4)

These are full-page compositions:

| Page                  | Route                                   | Key Sections                                                       |
| --------------------- | --------------------------------------- | ------------------------------------------------------------------ |
| USA Patients          | `/plastic-surgery-usa-patients`         | InternationalHero + WhyPolandSection + PatientJourneySection + FAQ |
| UK Patients           | `/plastic-surgery-uk-patients`          | Same structure, localized content                                  |
| Germany Patients      | `/plastic-surgery-germany-patients`     | Same structure, German focus                                       |
| General International | `/international-plastic-surgery-poland` | Overview variant                                                   |

#### Step C3: Apply Design System + Snapshot

```
Tool: mcp_stitch_apply_design_system → all new screens
Tool: save_design_snapshot → label: "[2026-03-XX] Phase C — Marketing Shell"
```

---

### Phase D — Admin Dashboard Screens

**Goal**: Generate admin panel screens. Lower visual priority but important for completeness.

#### Step D1: Core Admin Screens

| Screen               | Priority                |
| -------------------- | ----------------------- |
| Admin Dashboard      | High — main entry point |
| Booking Manager      | High — daily workflow   |
| Procedures Manager   | Medium                  |
| Staff Manager        | Medium                  |
| Patients Manager     | Medium                  |
| Gallery Manager      | Medium                  |
| News Manager         | Low                     |
| Pricing Manager      | Low                     |
| Testimonials Manager | Low                     |
| Account Settings     | Low                     |

#### Step D2: Generate Variants for Key Admin Screens

```
Tool: mcp_stitch_generate_variants
Params: {
  projectId: "<project-id>",
  selectedScreenIds: ["<dashboard-screen-id>"],
  prompt: "Generate a luxury admin dashboard variant with glassmorphism cards, gold accents, and dark plum sidebar",
  modelId: "GEMINI_3_1_PRO",
  variantOptions: {
    numberOfVariants: 3,
    creativeRange: "MEDIUM",
    aspectsToFocus: ["layout", "color_scheme", "information_density"]
  }
}
```

---

### Phase E — Component Refinement & Enhancement

**Goal**: Iterate on generated screens using edit prompts to achieve pixel-perfect ALIEN glassmorphism.

#### Step E1: GlassPanel Layer Verification

For each critical screen, verify all 6 layers are present:

```
Tool: mcp_stitch_get_screen
→ Inspect the generated output
→ If layers are missing:

Tool: mcp_stitch_edit_screens
Params: {
  projectId: "<project-id>",
  selectedScreenIds: ["<screen-id>"],
  modelId: "GEMINI_3_1_PRO",
  prompt: "Add the missing glassmorphism layers: Layer 0 (ambient glow with blur-3xl, beige gradient, 18% opacity), Layer 1 (purple/gold glow with blur-lg), Layer 2 (gradient border from white to gold at 135deg), Layer 3 (main glass with backdrop-blur-xl), Layer 4 (inner gradient from white/45 via white/30 to white/40), Layer 5 (two radial highlight ellipses). Preserve all existing content and layout."
}
```

#### Step E2: Typography & Spacing Audit

```
Edit prompt: "Ensure all headings use Inter semibold with responsive sizing (24px mobile, 30px tablet, 36px desktop). Body text at 16px regular weight. Navigation items at 14px medium weight with widest letter-spacing and uppercase. Card padding 24px, section padding 32px, card radius 16px, button radius pill (9999px)."
```

#### Step E3: Color Token Accuracy

```
Edit prompt: "Verify and correct all colors to match the ALIEN design system exactly: Champagne gold #cea378, light background #e4dde2 (cashmere), secondary background #eae4ec (iris), text/dark #2e192b (soft plum), glass border violet #8b5cf6 at 20% opacity. Glass fills should use white at 45%/30%/40% opacity. Panel borders should use purple glass edge (rgba(139, 92, 246, 0.20))."
```

#### Step E4: Save Enhanced Snapshot

```bash
npm run design:snapshot:enhanced
```

---

### Phase F — Responsive Variants

**Goal**: Generate mobile and tablet variants of key screens.

#### Step F1: Mobile Variants (Critical + Marketing)

```
Tool: mcp_stitch_generate_screen_from_text
Params: {
  deviceType: "MOBILE",
  prompt: "Mobile version of [component]: single column layout, reduced padding (16px), compact typography (heading 24px, body 14px), backdrop-blur-md instead of backdrop-blur-xl, touch-friendly tap targets (min 44px), stacked navigation menu with hamburger."
}
```

#### Step F2: Tablet Variants

```
Tool: mcp_stitch_generate_screen_from_text
Params: {
  deviceType: "TABLET",
  prompt: "Tablet version of [component]: 2-column grid where appropriate, medium padding (20px), heading at 30px, retain full backdrop-blur-xl, navigation visible but condensed."
}
```

---

### Phase G — Full Pipeline Sync & Validation

**Goal**: Round-trip validation — sync Figma data back, transform to tokens, verify no drift.

#### Step G1: Pull Latest from Figma

```bash
npm run design:figma:sync:script
```

This pulls the latest Figma file data via REST API into `internal/design/figma-data/`.

#### Step G2: Transform to Tokens & Components

```bash
npm run design:figma:transform:pipeline
```

Transforms raw Figma data into:

- `internal/design/tokens/figma-tokens-*.json` — extracted design tokens
- `internal/design/components/figma-components-*.json` — component definitions
- `internal/design/DESIGN_CONTEXT.md` — human/LLM-readable summary

#### Step G3: Drift Detection

Compare extracted Figma tokens against codebase tokens:

- Check that `#cea378`, `#e4dde2`, `#eae4ec`, `#2e192b`, `#8b5cf6` appear in Figma token output
- Verify GlassPanel 6-layer effects are preserved
- Flag any hardcoded values that don't map to named tokens

#### Step G4: Final Audit Snapshot

```bash
npm run design:snapshot:enhanced
```

Label: `[YYYY-MM-DD] Phase G — Final validated state`

---

### Phase H — Ongoing Maintenance

#### When Code UI Changes

```bash
npm run design:pipeline          # Re-extract → normalize → detect
npm run design:full-pipeline     # Full 10-step re-sync
```

#### When Figma Changes

```bash
npm run design:figma:sync:script           # Pull latest
npm run design:figma:transform:pipeline    # Transform
# Compare DESIGN_CONTEXT.md for drift
```

#### Audit Mode (Read-Only)

```
Tool: mcp_stitch_list_projects → list all projects
Tool: mcp_stitch_list_screens → list screens in project
Tool: mcp_stitch_list_design_systems → verify design system tokens
→ Compare against codebase extraction
→ Report drift without making changes
```

---

## Quick Reference: MCP Stitch Tool Cheat Sheet

| Tool                                   | When to Use                           |
| -------------------------------------- | ------------------------------------- |
| `mcp_stitch_create_project`            | Once — initial project setup          |
| `mcp_stitch_get_project`               | Check project details and screen list |
| `mcp_stitch_list_projects`             | Find existing projects                |
| `mcp_stitch_create_design_system`      | Once — establish ALIEN tokens           |
| `mcp_stitch_update_design_system`      | Update tokens after theme changes     |
| `mcp_stitch_apply_design_system`       | After generating new screens          |
| `mcp_stitch_list_design_systems`       | Verify design system is active        |
| `mcp_stitch_generate_screen_from_text` | Generate new component/page screen    |
| `mcp_stitch_edit_screens`              | Refine existing screens with prompts  |
| `mcp_stitch_get_screen`                | Inspect a specific screen's details   |
| `mcp_stitch_list_screens`              | List all screens in project           |
| `mcp_stitch_generate_variants`         | A/B design exploration                |

---

## Environment Requirements

| Variable          | Purpose               | Required For                      |
| ----------------- | --------------------- | --------------------------------- |
| `FIGMA_API_TOKEN` | Figma REST API access | Steps G1-G2 (sync/transform)      |
| Stitch MCP server | Google Stitch via MCP | Steps A-F (all Stitch operations) |

Stitch MCP must be configured in VS Code's MCP settings. Figma API token in `.env.local`.

---

## Estimated Scope

| Phase                     | Screens         | Effort                        |
| ------------------------- | --------------- | ----------------------------- |
| A — Project Setup         | 0               | Setup only                    |
| B — Critical (GlassPanel) | 12              | Core design system validation |
| C — Marketing Shell       | ~14             | Public-facing pages           |
| D — Admin Dashboard       | ~10             | Internal screens              |
| E — Refinement            | 0 new           | Edit iterations on existing   |
| F — Responsive            | ~26             | Mobile + tablet variants      |
| G — Validation            | 0 new           | Sync + audit                  |
| **Total**                 | **~62 screens** |                               |

---

## Failure Recovery

If any Stitch call fails:

1. Check the error message — common issues: invalid project ID, model deprecation, timeout
2. Use `GEMINI_3_1_PRO` or `GEMINI_3_FLASH` only (never `GEMINI_3_PRO` — it's deprecated)
3. Retry once with corrected parameters
4. If 2 retries fail, stop and report the blocker
5. Never proceed with incomplete screen data

---

_Next action: Start Phase A — create the Stitch project and design system. Then generate the 12 critical GlassPanel screens in Phase B._
