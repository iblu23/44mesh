# ALIEN Platform - Knowledge Graph Summary

**Generated:** 2026-05-02 | **Updated:** All graphify results consolidated

---

# 🚀 LLM ROAD MAP (Quick Reference)

## HIGH-LEVEL ARCHITECTURE
```
Next.js 16 (App Router) + React 19 + TypeScript + Drizzle ORM + PostgreSQL
├── /app         → Pages (461 files, 144K words)
├── /api         → Routes (305 endpoints)  
├── /components  → UI (409 files)
├── /server      → Backend (175 files, 129K words)
├── /features    → Feature modules (123 files)
└── /design-system → Tokens (60 files)
```

## KEY DIRECTORIES

| Directory | Files | Purpose |
|-----------|-------|---------|
| `/src/app/api` | 305 | All API routes |
| `/src/components` | 409+ | React components |
| `/src/server` | 175 | Backend services/repos/controllers |
| `/src/features/procedures` | 52 | Procedure management |

## CORE MODULES

### 1. Procedures Module - **238 nodes, 359 edges**
- **God Node:** TreatmentProcedureModal (degree 17)
- **Pipeline:** Editor → FAQ → SEO → Integration → Publish
- **Bridge:** validateProcedureSeo() (betweenness 0.028)
- **Key Functions:** normalizeProcedureFaqItems() (11 calls), buildFallbackItems()

### 2. Components (Frontend) - **1,254 nodes, 1,118 edges, 353 communities**
- **God Nodes:** parseHtmlToBlocks() (18), t() (18), round() (14)
- **Top Communities:** Observability (66), Admin Auth (47), Procedure Editor (38)

### 3. Backend Server - **1,371 nodes, 3,097 edges, 107 communities**
- **God Nodes:** now() (63), assertSchemaReady() (34), handleError() (31)
- **Services:** AdminApiService (162), priceManagementService (50), proceduresService (42)

### 4. Home Page - **55 nodes, 48 edges**
- **Orchestrator:** DeferredHomeSections (degree 7)
- **Components:** Hero, Header, SEO, Deferred Loading

### 5. Price Manager - **33 nodes, 27 edges**
- **God Nodes:** prettyJson() (2), stringifyAiJsonPayload() (2)

## API ENDPOINTS (305 TOTAL)

| Category | Key Routes |
|----------|------------|
| **Core** | procedures, bookings, staff, patients |
| **Security** | auth, admin/security |
| **Content** | news, services, testimonials |
| **SEO** | sitemap, admin/seo-command-center |
| **AI** | ai/agents, ai/procedure-content-generator |
| **Finance** | exchange-rates, price-management |

## KEY PIPELINES

### 1. Procedure Publishing Pipeline
```
TreatmentProcedureModal → mapTreatmentToModalState()
  → normalizeProcedureEditorFormData() 
    → normalizeProcedureFaqItems() [11 calls]
      → validateProcedureSeo() [GATEKEEPER]
        → evaluateProcedureIntegration()
          → runOrchestrationPipeline()
```

### 2. Home Page Load
```
page.tsx → DeferredHomeSections (orchestrator)
  → getInitialNews() → NewsSection()
  → getInitialTestimonials() → TestimonialsSection()
  → Hero (dynamic)
  → SEO: pageSeoOverrides + jsonLd
```

### 3. Backend Data Flow
```
Controller → Service → Repository → Database
  ↓            ↓           ↓
  Cache ←──────┘           ↓
```

## KEY BRIDGE NODES (HIGH BETWEENNESS)

| Node | Betweenness | Connects |
|------|-------------|----------|
| validateProcedureSeo() | 0.028 | SEO ↔ FAQ ↔ Integration |
| validateProcedureFaqModule() | 0.026 | FAQ ↔ SEO |
| now() | (backend) | All time operations |
| assertSchemaReady() | (backend) | DB schema checks |

## ARCHITECTURE GAPS

1. **Isolated Barrel Files:** 18 index.ts files (degree 0)
2. **Low Cohesion:** TreatmentProcedureModal (0.12) - needs refactor
3. **Disconnected Components:** Home page sections isolated
4. **Pricing → SEO:** No connection between pricing and SEO

## DEV COMMANDS

```bash
npm run lint && npm run typecheck && npm run build
npm run db:migrate && npm run db:generate && npm run db:studio
npm run test && npm run integration-test
```

## KEY FILES

| File | Purpose |
|------|---------|
| `src/app/[locale]/(marketing)/page.tsx` | Home page |
| `src/features/procedures/faqModule.ts` | FAQ normalization (most called) |
| `src/features/procedures/validation/seoValidation.ts` | SEO gatekeeper |
| `src/server/services/proceduresService.ts` | Backend procedure logic |
| `DESIGN.md` | Visual tokens |

---

# 📊 DETAILED GRAPH ANALYSIS

## Consolidated Graph Statistics

| Source | Nodes | Edges | Communities | Key Insight |
|--------|-------|-------|-------------|-------------|
| **ROOT GRAPH (full codebase)** | 7,587 | 16,857 | - | GETHandler() is hub (303°) |
| **Components (Frontend)** | 1,254 | 1,118 | 353 | parseHtmlToBlocks() is hub |
| **Server (Backend)** | 1,371 | 3,097 | 107 | now() bridges entire backend |
| **Procedures** | 238 | 359 | 24 | validateProcedureSeo() is bridge |
| **Home** | 55 | 48 | 18 | DeferredHomeSections orchestrator |
| **Price Manager** | 33 | 27 | 7 | Minimal utility module |
| **API Routes** | 563 | 953 | 83 | GETHandler() hub (191°) |
| **Admin Components** | 695 | 731 | 137 | parseHtmlToBlocks() hub |
| **SEO Command Center** | 76 | 56 | 26 | generatePageSeoWithAi() |
| **Local SEO** | 20 | 13 | 8 | useLocalSeoData() |
| **TOTAL (focused graphs)** | **10,892** | **23,345** | **764** | |

---

## Frontend Components Analysis (`/src/components`)

### Graph Statistics
- **Nodes:** 1,254
- **Edges:** 1,118
- **Communities:** 353 (many single-node)

### Top 20 God Nodes (by degree)

| Degree | Node | Component |
|--------|------|-----------|
| 18 | parseHtmlToBlocks() | Block editor |
| 18 | t() | i18n translation |
| 14 | round() | Observability |
| 12 | execInlineCommand() | Rich text |
| 12 | generateBlockId() | Block ID |
| 8 | refreshSecurityState() | Account settings |
| 6 | createDefaultPricingConfig() | Pricing |
| 6 | generateSlug() | Content |
| 6 | createDoctorPriceFormState() | Doctor pricing |
| 6 | IntersectionObserverMock | Testing |
| 5 | createLocalizedText() | i18n |
| 5 | handleEdit() | Staff management |
| 5 | loadStaff() | Staff loading |
| 4 | extractStaffSchemaMarkup() | SEO |
| 4 | mapProcedureToTreatment() | Procedures |

### Top 10 Communities

| Community | Nodes | Focus Area |
|-----------|-------|------------|
| 0 | 66 | Observability Dashboard |
| 1 | 47 | Admin Auth |
| 2 | 38 | Procedure Editor |
| 3 | 27 | Pricing Manager |
| 4 | 22 | News Rich Text |
| 5 | 20 | Drag/Measure |
| 6 | 19 | Selection & Formatting |
| 7 | 18 | Patient Content |
| 8 | 17 | Staff Management |
| 9 | 15 | Account Security |

### Component Categories (409 files)

| Category | Files | Key Components |
|----------|-------|----------------|
| admin | 67 | ProceduresManager, PriceManager, BlockEditor |
| pricing | 48 | UnifiedPriceList, CategoryList, DoctorFilter |
| 3d/effects | 25 | Scene3D, SilkReveal, MagneticTilt3D |
| performance | 11 | WebVitalsMonitor, CriticalSection |
| observability | 11 | GPU, React, Vitals dashboards |
| medical-travel | 9 | WizardShell, ConciergeChat |

### Key Patterns

1. **Block Editor Hub**: parseHtmlToBlocks() (18) - central to news/content editing
2. **i18n Hub**: t() (18) - used across all components
3. **Observability**: round() (14) - metrics aggregation
4. **Security**: refreshSecurityState() (8) - 2FA refresh in account settings

---

## Backend Server Analysis (`/src/server`)

### Graph Statistics
- **Nodes:** 1,371
- **Edges:** 3,097
- **Communities:** 107

### Top 20 God Nodes (by degree)

| Degree | Node | Function |
|--------|------|----------|
| 63 | now() | Time utility - **TOP BRIDGE** |
| 34 | assertSchemaReady() | DB schema validation |
| 31 | handleError() | Error handling |
| 27 | getJwtSecret() | JWT secrets |
| 26 | handleControllerError() | Controller errors |
| 25 | toIsoString() | Date formatting |
| 25 | getAuthToken() | Auth retrieval |
| 25 | loginInService() | Login flow |
| 23 | verifyAuthToken() | Token verification |
| 21 | updateProcedureInService() | Procedure CRUD |
| 20 | getPermissionsForRole() | RBAC |
| 18 | getService() | Service lookup |
| 17 | createStaff() | Staff creation |
| 16 | recordPriceAuditEntry() | Price audit |
| 15 | verifyTwoFactorSetupInService() | 2FA |
| 15 | finishWebauthnAuthenticationInService() | WebAuthn |
| 15 | now() | Time ops (duplicate) |

### Backend Architecture

```
Services (574 nodes) ← Business Logic
    ↓
Controllers (196 nodes) ← HTTP Handlers
    ↓
Repositories (315 nodes) ← DB Operations
    ↓
Database (Drizzle ORM)
```

### Key Service Analysis

| Service | Degree | Purpose |
|---------|--------|---------|
| AdminApiService | 162 | Admin API client |
| priceManagementService | 50 | Price catalog logic |
| proceduresService | 42 | Procedure CRUD |
| legacy.ts (auth) | 77 | Core auth (highest complexity) |

### Top 10 Communities

| Community | Nodes | Focus |
|-----------|-------|-------|
| 0 | 155 | Auth Security |
| 1 | 150 | Procedure Pricing |
| 2 | 119 | Price Catalog |
| 3 | 108 | Audit Sanitization |
| 4 | 100 | Staff Procedures |
| 5 | 88 | Startup Integration |
| 6 | 73 | Image Upload |
| 7 | 58 | Patient Booking |
| 8 | 43 | Doctor Prices |
| 9 | 41 | WebAuthn/Password |

### Surprising Cross-Community Connections

| Source | Target | Significance |
|--------|--------|--------------|
| getCurrentUserInService | getPermissionsForRole | User context → RBAC |
| isFreshSource | now() | Agent platform → WAF |
| login() | clearFailedAttemptsByIp() | Auth → Rate limiting |
| createBookingInService | findActiveServiceById() | Booking validates availability |
| createBookingInService | hasBookingConflict() | Conflict detection |

### Data Flow Patterns

1. **Auth Flow**: login() → verifyAuthToken() → getAuthToken()
2. **Procedure Flow**: createProcedureInService → updateProcedureInService
3. **Price Flow**: assertSchemaReady → priceManagementService → recordPriceAuditEntry

### Cross-Community Edge Analysis

| Communities | Edges | Significance |
|-------------|-------|--------------|
| Auth Security ↔ WebAuthn Password | 28 | Password/2FA flows |
| Auth Security ↔ Price Catalog | 22 | Admin auth for prices |
| Procedure Pricing ↔ Price Catalog | 22 | Pricing workflow |
| Procedure Pricing ↔ Staff Procedures | 19 | Staff pricing |
| Price Catalog ↔ Staff Procedures | 18 | Price list access |
| Staff Procedures ↔ Doctor Prices | 17 | Doctor-specific |

**Key Insight:** Auth Security (community 0) is the most connected - bridges to 9 other communities.

---

## Procedures Module Analysis (`/src/features/procedures`)

### Graph Statistics
- **Nodes:** 238
- **Edges:** 359
- **Communities:** 24
- **Extracted:** 98%
- **Inferred:** 2%

### Edge Types

| Type | Count | Purpose |
|------|-------|---------|
| contains | 244 | File/module containment (68%) |
| calls | 100 | Function invocations (28%) |
| imports_from | 4 | Import relationships |
| implements | 4 | Implementation |
| other | 7 | Various |

### Most Called Functions

| Calls | Function | Role |
|-------|----------|------|
| 11 | normalizeProcedureFaqItems() | FAQ normalization engine |
| 10 | validateProcedureSeo() | SEO gatekeeper |
| 9 | normalizeProcedureInternalLinkingPlan() | Internal link planner |
| 6 | buildFallbackItems() | FAQ fallback builder |
| 4 | normalizeProcedureEditorFormData() | Form state |

### Community Labels

| Community | Focus | Cohesion |
|-----------|-------|----------|
| 0 | FAQ Module | 0.33 |
| 1 | TreatmentProcedureModal | 0.12 |
| 2 | Pricing Service | 0.27 |
| 3 | Internal Linking | 0.39 |
| 4 | Modal FAQ Integration | 0.26 |
| 5 | SEO Validation | 0.47 |
| 6 | Form State Management | 0.56 |
| 7 | Procedure Manager Modal | 0.39 |
| 8 | AI Orchestration Pipeline | 0.52 |

### Cross-Community Edges

| From | To | Edges | Functions |
|------|-----|-------|-----------|
| FAQ Module | AI Orchestration | 2 | normalizeProcedureFaqItems→runOrchestrationPipeline |
| FAQ Module | Modal FAQ | 1 | buildProcedureFaqJsonLd→buildProcedureFaqHtml |
| FAQ Module | SEO Validation | 1 | validateProcedureFaqModule→validateProcedureSeo |
| Procedure Integration | SEO Validation | 1 | evaluateProcedureIntegration→validateProcedureSeo |

### Key Insights

1. **Central Hub**: TreatmentProcedureModal (17 connections) - patient-facing modal
2. **Low Cohesion**: Community 1 at 0.12 - needs refactoring
3. **Bridge Node**: validateProcedureSeo() connects 3 communities

---

## Home Page Analysis (`/src/components/home`)

### Graph Statistics
- **Nodes:** 55
- **Edges:** 48
- **Communities:** 18
- **Max Degree:** 11
- **Avg Degree:** 1.75

### Edge Types

| Type | Count | Purpose |
|------|-------|---------|
| contains | 37 | File containment (77%) |
| calls | 11 | Function invocations (23%) |

### God Nodes (by degree)

| Degree | Node | Function |
|--------|------|----------|
| 11 | pageSeoOverrides.ts | SEO override file |
| 7 | DeferredHomeSections.tsx | Main orchestrator |
| 5 | LandingHeaderClient.tsx | Header client |
| 5 | normalizePageSeoOverride() | SEO normalization |
| 3 | resolveBaseUrl() | Base URL resolver |
| 3 | getInitialNews() | News fetch |
| 3 | getInitialTestimonials() | Testimonials fetch |

### Call Graph

```
resolveBaseUrl() → getInitialNews() → NewsSection()
resolveBaseUrl() → getInitialTestimonials() → TestimonialsSection()
serializeJsonLd() → buildJsonLdScriptTag()
normalizePageSeoOverride() ← coerceString/Boolean/RawJsonString
```

### Home Page Architecture

```
page.tsx
  ├── DeferredHomeSections (orchestrator)
  │     ├── DeferredFeaturedProcedures
  │     ├── DeferredNewsClient  
  │     └── DeferredTestimonialsClient
  ├── Hero → FuturisticHeroPanel
  ├── LandingHeader (Server + Client)
  ├── CriticalSection
  ├── LandingPreloadHints
  └── SEO Layer (isolated)
```

### Isolated Components

- Hero.tsx
- FuturisticHeroPanel.tsx
- CriticalSection.tsx
- LandingPreloadHints.tsx
- Medical Schema
- SEO Config

### Key Insight

Low cross-component connectivity - each major section is isolated. DeferredHomeSections is main orchestrator.

---

## Price Manager Analysis (`/src/components/admin/price-manager`)

### Graph Statistics
- **Nodes:** 33
- **Edges:** 27
- **Communities:** 7

### God Nodes

| Degree | Function |
|--------|----------|
| 2 | prettyJson() |
| 2 | stringifyAiJsonPayload() |

### Key Components
- PriceManager (main)
- PriceFilters
- SubcategoryPanel
- PriceEntryList
- PriceEntryForm

---

## Consolidated Architecture Gaps

| Gap | Count | Severity | Action |
|-----|-------|----------|--------|
| Isolated index.ts files | 18 | 🔴 High | Add barrel exports |
| Low cohesion TreatmentProcedureModal | 1 | 🔴 High | Refactor |
| Disconnected home components | 5+ | 🟡 Medium | Connect sections |
| No Pricing → SEO connection | - | 🟡 Medium | Add pipeline |
| Single-node communities | 300+ | 🟢 Low | Expected |

---

## Security & Compliance

- **Auth:** JWT + Argon2 + TOTP 2FA
- **RBAC:** Role-based via getPermissionsForRole()
- **PII:** Encryption via encryptSensitiveValue()
- **GDPR:** Audit events, consent cookies
- **WAF:** Cloudflare-backed

---

## I18n & Localization

- **Locales:** pl, en, de via next-intl
- **URLs:** /[locale]/... + country markets /uk/, /usa/, /germany/
- **Hreflang:** Automatic

---

## API Routes Analysis (`/src/app/api`) [NEW]

### Graph Statistics
- **Nodes:** 563
- **Edges:** 953
- **Communities:** 83
- **Files:** 307 route files

### Top God Nodes

| Degree | Node | Function |
|--------|------|----------|
| 191 | GETHandler() | GET routes hub |
| 161 | POSTHandler() | POST routes hub |
| 73 | PUTHandler() | PUT routes hub |
| 58 | DELETEHandler() | DELETE routes |
| 45 | PATCHHandler() | PATCH routes |

### Key API Groups

| Group | Endpoints | Key Handler |
|-------|-----------|-------------|
| procedures | CRUD, doctor-prices, pricing | GETHandler (main) |
| bookings | appointments, available-slots | GET/POST |
| staff | list, calendar, availability | GETHandler |
| auth | login, logout, register, 2FA | POSTHandler |
| news | articles, translations | GETHandler |
| ai | agents, content-generator | POSTHandler |

---

## Admin Components Analysis (`/src/components/admin`) [NEW]

### Graph Statistics
- **Nodes:** 695
- **Edges:** 731
- **Communities:** 137

### Top God Nodes

| Degree | Node | Function |
|--------|------|----------|
| 18 | parseHtmlToBlocks() | Block editor |
| 12 | execInlineCommand() | Rich text commands |
| 12 | generateBlockId() | Block ID generation |
| 8 | refreshSecurityState() | 2FA refresh |
| 6 | createDefaultPricingConfig() | Pricing config |

### Key Admin Modules
- ProceduresManager (procedure editor)
- PriceManager (price list)
- BlockEditor (news content)
- AccountSettings (security)
- StaffManager (staff CRUD)

---

## SEO Command Center Analysis (`/src/components/admin/seo-command-center`) [NEW]

### Graph Statistics
- **Nodes:** 76
- **Edges:** 56
- **Communities:** 26

### Top God Nodes

| Degree | Node | Function |
|--------|------|----------|
| 4 | generatePageSeoWithAi() | AI SEO generation |
| 3 | rowKey() | Content key |
| 2 | toAiLang() | AI language conversion |
| 2 | computeCanonicalFallback() | Canonical URLs |
| 2 | stringifyAiJsonPayload() | JSON payload |

### Components
- SeoCommandCenter.tsx (main)
- PageSeoAiAssistant.tsx
- 12+ Panel components (Indexing, Content, Links, etc.)

---

## Local SEO Analysis (`/src/components/admin/local-seo`) [NEW]

### Graph Statistics
- **Nodes:** 20
- **Edges:** 13
- **Communities:** 8

### Top God Nodes

| Degree | Node | Function |
|--------|------|----------|
| 3 | useLocalSeoData() | SEO data hook |
| 2 | getSchemaTypesForEntity() | Schema types |
| 2 | buildLocalSeoHreflangSnippet() | Hreflang |
| 2 | useLocalSeoDerivedMetrics() | Metrics |
| 2 | useLocalSeoFiltersState() | Filter state |

### Components
- LocalSeoManagerContainer.tsx (main)
- LocationGrid.tsx
- ContentQualityPanel.tsx
- GenerationQueuePanel.tsx

---

## Root Graph Analysis (`/home/iblu/ALIEN/graphify-out`)

### Graph Statistics
- **Nodes:** 7,587
- **Edges:** 16,857
- **Note:** Full codebase graph - primary reference

### Top 30 God Nodes (by degree)

| Degree | Node | Function |
|--------|------|----------|
| 303 | GETHandler() | GET API routes |
| 302 | .filter() | Array filtering |
| 259 | .get() | Cache/object get |
| 252 | POSTHandler() | POST API routes |
| 214 | .set() | Cache/object set |
| 188 | String() | Type coercion |
| 175 | now() | Time utility |
| 169 | error() | Error handling |
| 162 | AdminApiService | Admin API client |
| 144 | .request() | HTTP requests |
| 132 | PUTHandler() | PUT API routes |
| 128 | round() | Number rounding |
| 122 | OperationLog | AI logging |
| 122 | toIsoString() | Date formatting |
| 118 | .has() | Cache check |
| 114 | SubAgentEntry | AI sub-agents |
| 113 | MultiProviderLLM | LLM provider |
| 113 | WorkItem | Task work items |
| 113 | SkillRegistry | AI skills |
| 111 | HotConfig | Dynamic config |
| 109 | TaskHistory | Task tracking |
| 108 | SubAgentRegistry | Agent registry |
| 107 | PromptTemplate | AI prompts |
| 105 | LLMRequestQueue | Queue management |
| 104 | TaskHistoryEntry | Task history |
| 103 | LLMCircuitBreaker | Circuit breaker |
| 102 | Orchestrator | AI orchestrator |
| 101 | CircuitBreaker | Breaker pattern |
| 101 | ComplianceGuard | Compliance |
| 101 | HealthAggregator | Health metrics |

### Key Insights from Root Graph

1. **API Handlers dominate**: GETHandler (303°) and POSTHandler (252°) are the most connected
2. **Cache operations**: .get() (259°), .set() (214°), .has() (118°) - cache is central
3. **AI System**: MultiProviderLLM, SubAgentEntry, OperationLog - significant AI layer
4. **Time utility**: now() (175°) - used everywhere for timestamps

### Architecture Clusters Visible

- **API Layer**: GETHandler, POSTHandler, PUTHandler, DELETEHandler
- **Cache Layer**: .get(), .set(), .has(), error()
- **AI Layer**: MultiProviderLLM, SubAgentEntry, Orchestrator
- **Time Layer**: now(), toIsoString()

---

## All Graphify Directories Found (UPDATED)

| Directory | Status | Nodes | Edges | Communities |
|-----------|--------|-------|-------|-------------|
| `/graphify-out` (root) | ✅ Complete | 7,587 | 16,857 | - |
| `/src/components` | ✅ Complete | 1,254 | 1,118 | 353 |
| `/src/server` | ✅ Complete | 1,371 | 3,097 | 107 |
| `/src/features/procedures` | ✅ Complete | 238 | 359 | 24 |
| `/src/components/home` | ✅ Complete | 55 | 48 | 18 |
| `/src/components/admin/price-manager` | ✅ Complete | 33 | 27 | 7 |
| `/src/app/api` | ✅ NEW | 563 | 953 | 83 |
| `/src/components/admin` | ✅ Complete | 695 | 731 | 137 |
| `/src/components/admin/seo-command-center` | ✅ NEW | 76 | 56 | 26 |
| `/src/components/admin/local-seo` | ✅ NEW | 20 | 13 | 8 |
| `/src/app` | ⚠️ Empty | - | - | - |
| `/src` | ⚠️ Empty | - | - | - |

**Total Graphed: 10,892 nodes across 10 complete graphs**

---

*Last Updated: 2026-05-02 | All graphify results consolidated*