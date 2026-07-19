# Premium Admin Analytics Redesign

## Prototype Surface

- Interactive prototype route: `/[locale]/admin/analytics`
- Embedded admin tab surface: `admin -> analytics`
- Primary implementation entry: `src/components/admin/WebAnalyticsDashboard.tsx`

## Concept Direction

**Working title:** Quiet Clarity Console

The analytics experience is redesigned for executives and non-technical operators who need fast understanding, not tooling complexity.
The interface prioritizes:

- Calm visual hierarchy
- Card-based scanning
- Plain-language summaries
- Progressive disclosure for advanced controls
- Strong accessibility and localization readiness
- Premium ALIEN visual language with warm surfaces, plum grounding, and restrained champagne accents

## Information Architecture

### Level 1 Navigation

1. Overview
2. Trend story
3. Acquisition
4. Audience
5. Geography
6. Retention
7. Health
8. Templates

### Dashboard Structure

1. Hero summary
    - Executive lens title
    - Time range
    - Search
    - Segment / region / role filters
    - High contrast and type scaling
2. KPI strip
    - People reached
    - Pages explored
    - Time per visit
    - Quick exits
3. Trend story
    - Visitors vs page views
    - Forecast vs actuals summary
4. Acquisition
    - Traffic sources
    - Landing pages
    - Organic sessions vs conversions
5. Audience
    - Devices
    - Browsers
6. Geography
    - Heatmap intensity grid
    - Top countries summary
7. Retention
    - Weekly cohorts
8. Health
    - Tracking quality
    - Realtime attention
    - Quick exits status
    - Weekly churn status
9. Drill-down panel
    - Accessible table for every section
10. Help rail

- Guided setup
- Glossary
- FAQ
- Keyboard shortcuts

11. Template gallery

- Revenue by product
- Engagement by segment
- Operational health
- Forecast vs actuals

## Navigation Taxonomy

### Non-Technical Labels

- `People reached` instead of `unique visitors`
- `Pages explored` instead of `page views`
- `Quick exits` instead of `bounce rate`
- `Tracking quality` instead of `data completeness`
- `Realtime attention` instead of `active users`
- `Trend story` instead of `time-series`

### Progressive Disclosure

- Core metrics are visible immediately
- Advanced options are collapsed behind a single `Advanced` control
- Export and layout customization live inside the advanced area
- Drill-downs appear in a dedicated contextual panel rather than modal stacks

## Responsive Dashboard System

### Desktop

- 12-column fluid grid
- Primary content and right-side insight rail
- KPI strip in 4 columns
- Cards use 2rem radius and atmospheric shadowing

### Tablet

- 8-column grid
- Insight rail drops below primary trend story
- KPI strip becomes 2x2
- Tables remain horizontally scrollable with sticky context labels

### Mobile

- Single-column narrative stack
- Filters compress into select controls and pill chips
- Charts stay readable with reduced legend density
- Drill-down table remains accessible via horizontal scroll region

## Visual Language

### Color System

Base tokens follow `DESIGN.md`:

- Surface: `#FFFDFA`, `#FCF8F2`, `#FAF5EE`
- Primary text: `#2E192B`
- Premium accent: `#CEA378`
- Brand plum: `#775262`
- Status good: emerald
- Status watch: amber
- Status critical: rose

### Typography

- Headings: compact editorial hierarchy, negative tracking, strong contrast
- Body: medium-weight readable sans with generous line-height
- Eyebrows: uppercase micro-labels for orientation
- Scalable typography toggle built into the UI

### Motion and Microinteraction

- `duration-200 ease-in-out`
- Slight lift on KPI cards
- Clear focus rings
- No decorative motion that competes with data
- Reduced-motion safe by default

## Chart System

1. Sparklines for KPI momentum
2. Dual line/area chart for trend story
3. Horizontal bars for sources and landing pages
4. Donut charts for device and browser distribution
5. Heatmap grid for geography intensity
6. Cohort tiles for retention
7. Accessible data tables for every section

## Filters

### Supported Controls

- Time range quick presets: 7 / 30 / 90 days
- Date range pickers
- Segment lens: all / acquisition / engagement / retention / operations
- Region filter: all regions + country options
- User role lens: executive / marketing / operations / product
- Search across channels, geographies, and glossary terms

## Guided Onboarding

### Guided Setup Sequence

1. Choose the reporting window
2. Select a role lens
3. Apply a region only when local context is needed
4. Use advanced options for exports or layout changes
5. Open drill-downs only when a card needs explanation

### Keyboard Shortcuts

- `/` focus search
- `R` refresh data
- `?` toggle help
- `F` focus the filters block

## Accessibility

### WCAG 2.1 AA Goals

- Keyboard-operable controls
- Visible focus treatment
- Readable contrast on all text and status states
- Semantic tables and form labels
- Progressive help content built on native `details`/`summary`
- High contrast mode
- Scalable typography
- Screen-reader friendly button names and status labels

### Localization Readiness

- All UI copy kept concise and label-driven
- Layout avoids fixed-width text assumptions
- Tables and cards allow longer translated strings
- Direct route designed to support `pl`, `en`, and `de`

## Customization Model

Admins can customize dashboards without breaking the system by:

- Toggling section visibility only
- Resetting to the default layout instantly
- Exporting snapshots safely
- Keeping tokens, spacing, and card geometry locked to the system

## Annotated User Flows

### Executive Review Flow

1. Open analytics
2. Read hero summary and KPI strip
3. Confirm trend direction
4. Review health indicators
5. Export PDF summary

### Marketing Review Flow

1. Switch role lens to marketing
2. Filter by segment or region
3. Read acquisition cards
4. Open landing-page drill-down
5. Generate AI brief for stakeholder recap

### Operations Review Flow

1. Switch role lens to operations
2. Review tracking quality and realtime attention
3. Open geography drill-down when anomalies appear
4. Reset layout if sections were hidden during review

## Developer Handoff Package

### UI Specifications

- Card radius: `2rem`
- Section padding: `24-28px`
- Surface border: champagne-tinted low-opacity border
- Hero/section shadow: low-contrast atmospheric elevation
- Grid rhythm: 4px/8px spacing scale

### Data Bindings

Current live bindings use `WebAnalyticsData`:

- `overview`
- `trends`
- `trafficSources`
- `browserDevice`
- `geography`
- `retention`
- `dataQuality`
- `realtime`
- `advanced.*`
- `organicTraffic`
- `bounceRateTrend`
- `sessionDurationTrend`

### API Contracts

- Read endpoint: `/api/dashboard/analytics`
- AI summary endpoint: `adminApi.generateAnalyticsReport(...)`
- Direct prototype route: `/[locale]/admin/analytics`

### State Diagram

```text
idle
  -> loading
  -> loaded
      -> refreshing
      -> filtered
      -> help-open
      -> advanced-open
      -> drilldown-open
      -> ai-loading
          -> ai-ready
          -> ai-error
  -> error
```

## Annotated Wireframe

```text
+--------------------------------------------------------------------------------------+
| Hero summary | search | segment | region | role | range | advanced                   |
+--------------------------------------------------------------------------------------+
| KPI 1 | KPI 2 | KPI 3 | KPI 4                                                   |
+----------------------------------------------+---------------------------------------+
| Trend story (line / area)                    | Insight rail / forecast / status      |
+----------------------------------------------+---------------------------------------+
| Acquisition bars + organic trend             | Audience donuts                        |
+----------------------------------------------+---------------------------------------+
| Geography heatmap                            | Retention cohorts                      |
+----------------------------------------------+---------------------------------------+
| Drill-down table                                                                     |
+--------------------------------------------------------------------------------------+
| Guided setup | glossary | FAQ | shortcuts                                            |
+--------------------------------------------------------------------------------------+
| Template gallery                                                                    |
+--------------------------------------------------------------------------------------+
```

## High-Fidelity Design Notes

The implemented route acts as the high-fidelity prototype inside the app shell. It uses the canonical ALIEN token language and premium admin surface treatment rather than a separate one-off mockup layer.

## Success Criteria

1. Task completion rate improves for executive review and marketing review tasks
2. Time-to-insight is reduced by putting the KPI strip and trend story first
3. Error rate drops through plain-language labels and clearer drill-downs
4. Training time is reduced with onboarding, glossary, FAQ, and shortcuts
5. User satisfaction improves through a calmer, premium visual system
6. Business impact is measurable through faster reporting cycles and more consistent weekly reviews

## Phased Delivery Plan

### Phase 1 Discovery

- Validate personas: executive, marketing, operations, product
- Confirm the minimum live data model and future business metrics roadmap

### Phase 2 Wireframes

- Low-fidelity hierarchy
- Test label clarity with non-technical stakeholders

### Phase 3 High Fidelity

- Apply ALIEN design tokens
- Define chart styles, card treatments, and responsive behavior

### Phase 4 Validation

- Accessibility review
- Localization review
- Usability checks with guided tasks

### Phase 5 Handoff

- Final route implementation
- Annotated docs
- Component library integration notes
- API bindings and state diagrams

## Deliverables

- Comprehensive design brief: this document
- Annotated wireframe: included above
- High-fidelity design: implemented at `/[locale]/admin/analytics`
- Interactive prototype link: the in-app route above
- Design system integration package: `src/components/admin/analytics/*`
