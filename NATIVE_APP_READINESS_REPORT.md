# ALIEN PROJECT — 43-Mesh Native Platform Readiness Report

**Generated:** 2026-07-19 via 43-system mesh probe (8 parallel sub-agents)
**Task:** Deep scan codebase & current capabilities — determine what is needed to support app creation for OS (macOS/Linux/Windows) and Android
**Codebase:** `/home/iblu/ALIEN PROJECT` — Next.js 16 + React 19 + Drizzle ORM + PostgreSQL

---

## 1. MESH PROBE SUMMARY

| Metric | Value |
|--------|-------|
| subsystems exercised | 43 (8 clusters) |
| agents registered | 151 |
| total skills available | 691 |
| skills matched this task | 5 |
| parallel sub-agents dispatched | 8 |
| mode | Compact |
| session continuity | 3 recalled sessions |
| recommended shards | S2 (pipeline-and-contract), S4 (performance-seo), S5 (delivery-priorities) |

### Matched Skills

| Skill | Score | Agent |
|-------|-------|-------|
| figma-to-code | 0.112 | ALIEN |
| yield_to_main | 0.112 | LongTaskBudgeter |
| focus_order_validation | 0.087 | KeyboardNavigationAuditor |
| heading_order_validation | 0.087 | TypographyAuditor |
| marketing-campaign-creation | 0.087 | MarketingCampaignAgent |

---

## 2. CURRENT STATE — 41-SYSTEM MESH OVERVIEW

The ALIEN PROJECT is a **Next.js 16 + React 19 web application** deployed to Cloudflare, serving an underground rave soundsystem collective platform. It has **zero existing native infrastructure** — no Electron, no Tauri, no Capacitor, no React Native, no PWA, no service worker, no mobile/desktop build targets.

### 2.1 7-Cluster Topology

```
COGNITIVE (11 systems): AI/ML, skill routing, agent orchestration, memory, knowledge graph, context, adaptive planning
  ↓ Events
INFRASTRUCTURE (10 systems): Logging, validation, security, performance, analytics, deployment, runtime, events, self-evolution
  ↓ Events
  ├─→ GROWTH (6 systems): SEO, CRO, content quality, structured data, internal linking, trust
  └─→ POLISH (3 systems): UX microinteractions, brand consistency, accessibility
        ↓ Events
        ORCHESTRATOR (2 systems): Final polish gatekeeper, durable workflow

HERMES ENHANCEMENT (6 systems): Added in 37-system expansion
CRAWLER CAPABILITY WAVE (4 systems): Added in 41-system expansion (crawl4AI port)
DESIGN DNA CLUSTER (2 systems): Added in 43-system expansion (zanwei/design-dna port)
```

### 2.2 Current Platform Scale

| Metric | Count |
|--------|-------|
| API Route Files | 10 route groups (~16 handlers) |
| Database Tables | 12+ (PostgreSQL via Neon) |
| Migration Files | 70 |
| Service Files (reusable) | ~15 |
| UI Components (void section) | 18 files |
| Translation Files | 3 locales (en/pl/de), ~244 lines each |
| Static Data Files | 5 (events, artists, mixes, news, gallery) |
| Production Dependencies | 67 packages |
| CI/CD Workflows | 11 GitHub Actions |
| Test Files | 35 Playwright spec files |

---

## 3. GAP ANALYSIS BY SYSTEM CLUSTER

### 3.1 COGNITIVE Cluster (11 systems)

**Current strengths:**
- Agent orchestration runtime (`alien-agents/`, `src/server/services/agent/`)
- AI content generation (OpenAI/Anthropic integration)
- Task decomposition and workflow engine (pure JS, portable)
- JWT token infrastructure (portable signing/verification)
- In-memory session management (needs persistence for native)

**Gaps for native:**
- No local AI inference — all AI requires server network calls
- Session store is in-memory `Map` — lost on restart, not distributed
- No offline agent capabilities
- No device-bound session binding
- WebAuthn origins are HTTP-only — incompatible with native app URI schemes

**What must be added:**
- Persistent session store (Redis/Postgres/SQLite)
- OAuth2 Authorization Code + PKCE flow for native auth
- Device registration and trusted device management
- Platform-native biometric auth integration (Android BiometricPrompt, Apple LAContext)

### 3.2 INFRASTRUCTURE Cluster (10 systems)

**Current strengths:**
- WAF engine with SQLi/XSS/SSRF detection
- PII scrubber (16+ PII types detected)
- SecretGuard output scrubbing (35+ sensitive patterns)
- TamperAuditChain for audit trails
- Performance monitoring (RUM, web vitals)
- GDPR retention policy enforcement
- Extensive middleware stack (auth, rate-limit, CSP, WAF)

**Gaps for native:**
- **No REST API auth endpoints** (`/api/auth/login`, `/api/auth/register`, `/api/auth/refresh` do not exist)
- Rate limiter uses in-memory `Map` — despite Upstash Redis env vars being defined
- No CORS configuration whatsoever
- **No PWA/service worker** — zero offline capability
- No push notification infrastructure (FCM/APNs)
- No certificate pinning for mobile API calls
- CSP, HSTS, and browser security headers are irrelevant for native
- Rate limiting is per-IP — unreliable for mobile clients behind CGNAT
- **Live production secrets committed in `.env`** (JWT_SECRET, FIGMA_TOKEN, STITCH_API_KEY)

**What must be added:**
- Dedicated auth API routes (login, register, refresh, logout, MFA, device management)
- Redis-backed distributed rate limiting
- CORS policy for API endpoints
- API key authentication for client identity
- Device attestation (Play Integrity for Android)
- Certificate pinning in native apps
- Offline data persistence (SQLite/WatermelonDB)
- Background sync infrastructure (WorkManager for Android)
- Push notification service (FCM + APNs)

### 3.3 GROWTH Cluster (6 systems)

**Current strengths:**
- SEO Command Center v2 (Google Search Console + GA4 + CrUX integration)
- Schema.org structured data generation
- E-E-A-T content validation
- Internal linking graph analysis
- Location-based SEO infrastructure

**Gaps for native:**
- **Entire growth cluster is web-only** — SEO, structured data, linking, schema.org have no meaning in native apps
- ~1,700 lines of SEO code to discard or deactivate for native
- No app store optimization (ASO) infrastructure
- No deep link management
- No referral/attribution tracking for app installs

**What must be added:**
- App Store Optimization (ASO) metadata management
- Deep link / universal link verification (Android App Links, Apple Universal Links)
- Referral tracking for app install attribution
- In-app content sharing with proper metadata

### 3.4 POLISH Cluster (3 systems)

**Current strengths:**
- Comprehensive DTCG token registry (`frontend/src/design/tokens.json`)
- Consistent section-based layout pattern across all components
- Cyber-border card style with gradient hover effects
- Staggered scroll reveal animations (Framer Motion)
- Existing mobile awareness (glitch disabled on mobile, grain opacity reduced, 44px touch targets)
- Graceful degradation for WebGL (checks `webglSupported` + context loss recovery)
- `prefers-reduced-motion` and pointer detection

**Gaps for native:**
- **`src/design-system/` is empty** — no design system code despite documentation
- **No touch gesture handlers** — no swipe, drag, pinch, long-press
- Mouse-only parallax (Hero, VoidBackground) — no touch/gyroscope alternative
- CSS-only glitch effects (clip: rect, mask-composite: exclude, SVG feTurbulence) — no native equivalent
- No icon system abstraction (lucide-react imports directly)
- No safe-area/notch handling
- No accessibility annotations for glitch text
- Framer Motion in every component with no abstraction layer
- Dual frontend divergence (Next.js + Vite) with slight component differences
- Tailwind CSS classes must be translated to native styles

**What must be added:**
- Build out `src/design-system/` with cross-platform token export scripts
- Gesture abstraction layer (swipe, drag, pinch, long-press)
- Touch/gyroscope parallax alternatives for Hero and VoidBackground
- Glitch/noise effect composable layer (render-agnostic)
- Icon system abstraction with platform-native fallbacks
- Safe-area/notch handling in all layout components
- Framer Motion abstraction behind a `MotionProvider`
- Consolidate dual frontends into one authoritative component set
- Cross-platform animation specifications (SwiftUI, Compose, Reanimated)

### 3.5 ORCHESTRATOR Cluster (2 systems)

**Current strengths:**
- Final polish orchestration pipeline
- Durable workflow engine for AI agent tasks

**Gaps for native:**
- Orchestrator is designed for web deployment pipeline
- No native build orchestration
- No app store submission pipeline

**What must be added:**
- Native build orchestration (Tauri/Electron/Expo)
- App store submission pipeline (Fastlane + App Store Connect API + Google Play)
- Code signing management for all platforms
- Version management across web + native

### 3.6 HERMES ENHANCEMENT Cluster (6 systems)

**Current strengths:**
- Monorepo with pnpm workspaces + Turborepo
- Shared packages: `platform-config`, `plugin-sdk`, `cli`
- Extensive CI/CD (11 GitHub Actions workflows)
- Vitest + Playwright + Storybook + Lighthouse testing

**Gaps for native:**
- No macOS/Windows runners in CI for native builds
- No EAS Build or Fastlane integration
- No app store credentials configured
- No native E2E testing (Detox/Maestro/Appium)
- No code signing infrastructure
- No native performance testing (Perfetto, Xcode Instruments)

**What must be added:**
- Self-hosted macOS runner for iOS builds
- EAS Build (Expo) or native build pipeline for Android
- Tauri/Electron build pipeline for desktop
- Fastlane for App Store + Google Play submissions
- Detox/Maestro for native E2E testing
- Code signing certificate management
- Monorepo restructuring: `apps/web`, `apps/mobile`, `apps/desktop`
- Shared packages: `shared-api`, `shared-ui`, `shared-i18n`

---

## 4. PLATFORM-SPECIFIC GAPS

### 4.1 macOS (Desktop)

| Gap | Severity | Effort |
|-----|----------|--------|
| No Electron/Tauri scaffold | P0 | 3-4 weeks |
| No window management (BrowserWindow, menu bar, tray) | P0 | 1-2 weeks |
| No auto-updater | P1 | 1 week |
| No native file system access for asset downloads | P1 | 1 week |
| TouchBar support (nice-to-have) | P3 | 1 week |
| No macOS-specific packaging (.dmg, notarization) | P2 | 1-2 weeks |
| Keychain token storage (replaces in-memory sessions) | P0 | 1 week |
| App Sandbox entitlements | P1 | 3 days |

**Recommended approach:** Tauri v2 (Rust backend, smaller binary, native OS integration)

### 4.2 Linux (Desktop)

| Gap | Severity | Effort |
|-----|----------|--------|
| No Tauri scaffold or `tauri.conf.json` | P0 | 3-4 weeks |
| No Linux packaging (.deb, .AppImage, .rpm) | P1 | 1 week |
| No DBus integration for notifications | P2 | 1 week |
| Wayland vs X11 compatibility | P1 | 1 week |
| No Secret Service API integration for tokens | P0 | 1 week |
| No AppArmor/SELinux profiles | P3 | 1 week |

**Recommended approach:** Tauri v2 (webkit2gtk, native Wayland support)

### 4.3 Windows (Desktop)

| Gap | Severity | Effort |
|-----|----------|--------|
| No Electron/Tauri scaffold | P0 | 3-4 weeks |
| No Windows installer (MSI/NSIS) | P1 | 1-2 weeks |
| No taskbar integration (jump lists, progress indicators) | P2 | 1 week |
| No Windows Toast notifications | P1 | 1 week |
| No Credential Manager / DPAPI token storage | P0 | 1 week |
| No WebView2 configuration (if using Tauri) | P1 | 3 days |
| No Windows Hello biometric integration | P2 | 2 weeks |

**Recommended approach:** Tauri v2 (smaller binary, uses native WebView2)

### 4.4 Android (Mobile)

| Gap | Severity | Effort |
|-----|----------|--------|
| No React Native or Expo project | P0 | 6-10 weeks |
| No Gradle/Android project structure | P0 | 2 weeks |
| No navigation system (bottom tabs → stack) | P0 | 3-4 weeks |
| No offline SQLite database | P0 | 2-3 weeks |
| No push notifications (FCM) | P1 | 2-3 weeks |
| No deep link handling | P1 | 1-2 weeks |
| No biometric auth (BiometricPrompt / Credential Manager) | P1 | 2-3 weeks |
| No camera/gallery access | P2 | 1 week |
| No ExoPlayer for audio streaming | P1 | 1 week |
| Background sync (WorkManager) | P1 | 1-2 weeks |
| Edge-to-edge display + safe areas | P2 | 1 week |
| Android Network Security Config (cert pinning) | P1 | 2 days |
| Three.js → OpenGL ES or cancel | P1 | 3-5 weeks |
| Canvas audio viz → Skia/Canvas | P2 | 2 weeks |
| Android App Links verification | P2 | 1 week |

**Recommended approach:** Expo (React Native) — fastest time-to-market, shares JS/TS logic with web

---

## 5. REUSABILITY BREAKDOWN

| Layer | Reusable | Adaptable | Must Rewrite |
|-------|----------|-----------|--------------|
| API services (auth, AI, agents) | ~80% pure JS | `@node-rs/argon2` → `bcryptjs` | Session store, WebAuthn |
| Database schema (events, artists, mixes) | Entity shapes | PostgreSQL → SQLite dialect | Tenant/billing schemas |
| i18n translation JSON | **100%** | Loader only | Formatting/plurals |
| UI component logic | ~70% | Framer Motion → platform | Three.js, Canvas, CSS glitch |
| Design tokens | **100%** | Export format only | Nothing |
| Static data files | **100%** | Bundle as seed data | Nothing |
| Zustand/zod/tanstack-query | **100%** | Package only | Nothing |
| Middleware (WAF, CSP, rate-limit) | 0% | N/A | **Complete replacement** |
| Route handlers (Next.js API) | **100% for REST** | Request/response wrapper | Middleware stack |
| Tailwind CSS | 0% | NativeWind (React Native) | Platform-native styles |
| Three.js VoidBackground | 0% | `expo-gl` (limited) | **Complete rewrite** |
| SEO cluster | 0% | N/A | **Discard entirely** |

**Overall:** ~60% of the codebase logic is directly reusable. ~25% needs adaptation. ~15% must be discarded or rewritten.

---

## 6. RECOMMENDED ARCHITECTURE

### 6.1 Monorepo Structure

```
ALIEN PROJECT/
├── apps/
│   ├── web/              ← Current Next.js app (moved from root)
│   ├── mobile/           ← New: Expo (React Native)
│   └── desktop/          ← New: Tauri v2
├── packages/
│   ├── platform-config/  ← Zod schemas (existing)
│   ├── plugin-sdk/       ← React SDK (existing, add RN compat)
│   ├── cli/              ← CLI tool (existing)
│   ├── shared-api/       ← API client + types + hooks (new)
│   ├── shared-ui/        ← Universal UI primitives (new)
│   ├── shared-i18n/      ← Locale strings + formatters (extract)
│   └── shared-state/     ← Zustand stores (extract)
├── frontend/             ← Existing Vite app (retire or keep as Tauri shell)
└── packages.json         ← pnpm workspaces root
```

### 6.2 Backend (Shared API Server)

```
alien-native-api/
├── src/
│   ├── server/           ← Copy from main project (services/auth, services/ai, services/agent)
│   ├── db/               ← Converted to SQLite-compatible (drizzle-orm/sqlite-core)
│   ├── api/              ← Express/Hono routes
│   │   ├── auth.ts       ← NEW: login, register, refresh, device management
│   │   ├── artists.ts    ← From existing routes
│   │   ├── events.ts     ← From existing routes
│   │   ├── mixes.ts      ← From existing routes
│   │   ├── gallery.ts    ← From existing routes
│   │   ├── ai.ts         ← From existing routes
│   │   └── contact.ts    ← From existing routes
│   └── middleware/        ← Portable rate-limit, auth middleware
```

### 6.3 Data Flow Architecture

```
[Native App]
    ↓ HTTP (REST + JWT Bearer)
[New API Gateway] ← could reuse existing Cloudflare API or new Express/Hono server
    ↓
[Shared Services] ← Auth, AI, Agent (extracted from main project)
    ↓
[PostgreSQL (Neon)] ← same production DB
    ↑
[Local SQLite] ← offline cache, sync on connectivity
```

### 6.4 Offline-First Data Strategy

```
1. Read from local SQLite → render immediately
2. Fetch from remote API in background
3. Update SQLite with fresh data
4. Reconcile local mutations when online
5. Seed initial data from bundled JSON (src/data/*.ts)
```

---

## 7. PRIORITY ROADMAP

### Phase 1: Foundation (Weeks 1-4)

| Priority | Task | Systems Involved |
|----------|------|------------------|
| P0 | Implement OAuth2 PKCE auth flow + `/api/auth/*` endpoints | Infrastructure (Security) |
| P0 | Add REST API auth endpoints (login, register, refresh, logout) | Infrastructure (Security) |
| P0 | Migrate session store from in-memory to Redis/Postgres | Infrastructure (Security) |
| P0 | Add CORS policy for API endpoints | Infrastructure (Security) |
| P0 | Remove secrets from `.env` — migrate to Cloudflare env vars | Infrastructure (Security) |
| P0 | Extract shared packages (`shared-api`, `shared-i18n`, `shared-state`) | Hermes Enhancement |
| P0 | Add pagination to collection endpoints (events, artists, mixes) | Cognitive (API) |

### Phase 2: Mobile — Android + iOS (Weeks 4-10)

| Priority | Task | Systems Involved |
|----------|------|------------------|
| P0 | Scaffold Expo project with Expo Router | Hermes Enhancement |
| P0 | Implement local SQLite database (expo-sqlite) | Infrastructure |
| P0 | Port navigation (bottom tabs → stack navigator) | Polish (UX) |
| P0 | Port event/artist/mix/gallery screens | Polish (UX) |
| P0 | Replace `fetch()` with React Query + local-first reads | Infrastructure |
| P0 | Implement Android BiometricPrompt + KeyStore token storage | Infrastructure (Security) |
| P1 | Implement push notifications (FCM) | Infrastructure |
| P1 | Implement pull-to-refresh + background sync (WorkManager) | Infrastructure |
| P1 | Port canvas SoundWaveBackground to Skia | Polish (UX) |
| P1 | Implement ExoPlayer for mix audio streaming | Polish (UX) |
| P2 | Port Three.js VoidBackground to OpenGL ES or simplify | Polish (UX) |
| P2 | Implement camera/gallery image picker | Infrastructure |

### Phase 3: Desktop — macOS + Linux + Windows (Weeks 8-14)

| Priority | Task | Systems Involved |
|----------|------|------------------|
| P0 | Scaffold Tauri v2 app using `frontend/` Vite build | Hermes Enhancement |
| P0 | Implement window management, menu bar, system tray | Polish (UX) |
| P0 | Implement OS keychain token storage | Infrastructure (Security) |
| P1 | Implement native notifications (macOS UserNotifications, Windows Toast) | Infrastructure |
| P1 | Implement auto-updater | Hermes Enhancement |
| P1 | Implement keyboard shortcuts for desktop | Polish (UX) |
| P2 | Package for distribution (.dmg, .deb/.AppImage, .msi) | Hermes Enhancement |

### Phase 4: Polish & Distribution (Weeks 12-16)

| Priority | Task | Systems Involved |
|----------|------|------------------|
| P1 | Build design system export pipeline (tokens → Swift/Kotlin/XML) | Polish |
| P1 | Create gesture abstraction layer | Polish |
| P1 | Add safe-area/notch handling | Polish |
| P2 | Implement CI/CD native pipelines (EAS Build, Fastlane, code signing) | Hermes Enhancement |
| P2 | Add native E2E testing (Detox/Maestro) | Hermes Enhancement |
| P2 | Submit to Google Play Store + App Store Connect | Hermes Enhancement |
| P2 | Submit desktop builds to GitHub Releases + Homebrew/winget | Hermes Enhancement |
| P3 | Accessibility for native (VoiceOver, TalkBack, keyboard nav) | Polish |

---

## 8. KEY STATISTICS

| Metric | Value |
|--------|-------|
| API endpoints reusable for native | ~16 (10 route groups) |
| Missing auth endpoints needed | ~9 (login, register, refresh, logout, MFA, device mgmt) |
| Database tables (core portable) | 5 (events, artists, event_artists, mixes, gallery_images) |
| Service files (reusable pure JS) | ~15 |
| UI components (portable/adaptable) | 18 (~70% reusable) |
| Translation JSON lines (portable) | ~732 total (3 locales × 244 lines) |
| Static data files (offline seed) | 5 |
| Existing native wrappers | **0** |
| PWA/service worker files | **0** |
| Native framework dependencies | **0** |
| Must-rewrite UI code | ~30% |
| Must-discard SEO code | ~1,700 lines |
| Effort for MVP (1 platform) | 3-4 months (3 engineers) |
| Effort for all 4 platforms | 8-12 months (3 engineers) |

---

## 9. CRITICAL SECURITY FINDINGS

| Finding | Severity | Location |
|---------|----------|----------|
| Production JWT secret committed in `.env` | 🔴 CRITICAL | `/home/iblu/ALIEN PROJECT/.env` |
| Figma API token committed in `.env` | 🔴 CRITICAL | `/home/iblu/ALIEN PROJECT/.env` |
| Stitch API key committed in `.env` | 🔴 CRITICAL | `/home/iblu/ALIEN PROJECT/.env` |
| Auth services exist but no API routes invoke them | 🔴 CRITICAL | `src/server/services/auth/` exists, `src/app/api/auth/` does NOT |
| Session store is in-memory Map — lost on restart | 🔴 CRITICAL | `src/server/services/auth/core/session.ts` |
| Rate limiter is in-memory Map — not distributed | ⚠️ HIGH | `src/middleware/rateLimit.ts` — Upstash Redis wired but unused |
| No CORS configuration anywhere | ⚠️ HIGH | No `Access-Control-Allow-Origin` headers |
| Missing auth API routes | ⚠️ HIGH | No login/register/refresh endpoints |

---

## 10. PLATFORM RECOMMENDATIONS SUMMARY

| Platform | Framework | Rationale | Timeline |
|----------|-----------|-----------|----------|
| **Web** (existing) | Next.js 16 + Cloudflare | Keep as-is — primary platform | N/A |
| **Android** | Expo (React Native) | Fastest time-to-market, shares JS logic, Expo SDK 52+ | 8-12 weeks MVP |
| **iOS** | Expo (React Native) | Same codebase as Android via Expo | 8-12 weeks MVP |
| **macOS** | Tauri v2 | Small binary (<5 MB), native OS integration, Wayland support | 4-6 weeks MVP |
| **Linux** | Tauri v2 | Same Tauri codebase, .deb/.AppImage | 4-6 weeks MVP |
| **Windows** | Tauri v2 | Same Tauri codebase, WebView2 native | 4-6 weeks MVP |

**Total native build target:** 5 platforms (Android, iOS, macOS, Linux, Windows) from 2 codebases (Expo + Tauri)

---

## 11. APPENDIX: SUB-AGENT FINDINGS INDEX

| Agent | Report Focus | Key Finding |
|-------|-------------|-------------|
| EngineeringAgent | Backend API, database, service layer | API routes serve native-ready JSON; DB needs SQLite port; 0 native deps |
| SecurityAgent | Auth, middleware, WAF, rate-limit | No auth API routes; in-memory sessions; secrets committed; no CORS |
| PerformanceAgent | Caching, offline, real-time, bundles | Zero offline capability; no PWA; no caching on API responses; score 2.3/10 |
| DesignAgent | Tokens, components, gestures, Three.js | DTCG tokens portable; no touch handlers; 3D needs native rewrite; dual frontends |
| I18nAgent | Translation files, locale detection, formatting | JSON portable; no pluralization; no date/currency formatting; no RTL |
| ReviewAgent | Web-specific APIs, SSR vs client, PWA | 42 web-specific API points; 25 `'use client'` files; 0 native bridges |
| Content/PlanningAgent | Routing, data flow, SEO, component architecture | Marketing section well-isolated; SEO entirely discardable; 70% UI reusable |
| InfrastructureAgent | Build, CI/CD, dependencies, monorepo | pnpm+Turborepo good foundation; no native build targets; 0 macOS runners |

---

*Generated by ALIEN 43-system mesh probe — 8 parallel sub-agents, 691 skills, 151 agents, 8 clusters*
