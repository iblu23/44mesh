# ALIEN Platform: Stability & Continuous Quality Improvement Guide

**Created:** 2026-03-26 | **Scope:** Production-grade stability for a high-traffic international premium medical clinic  
**Status:** Strategic guide — Phase 2 (Observability) substantially complete, Phase 1/3/4 in progress  
**Last updated:** 2026-03-26 — Steps 2D, 2E, 2F implemented

---

## Traffic Profile & Operating Context

ALIEN is an above-medium premium medical aesthetics clinic serving patients from **Poland, the EU, the UK, and the USA**. The platform must be engineered for:

| Metric                    | Planning Target                  | Peak Scenario                                                 |
| ------------------------- | -------------------------------- | ------------------------------------------------------------- |
| **Daily unique visitors** | 500–2,000                        | 3,000+ during campaigns, press coverage, or seasonal demand   |
| **Concurrent sessions**   | 30–80                            | 120+ during peak hours or after social media/influencer posts |
| **API requests/min**      | 300–1,200                        | 3,000+ burst during homepage viral events                     |
| **Admin concurrent**      | 3–8 staff                        | 12+ during content push days                                  |
| **Geographic spread**     | PL, DE, UK, US, rest-EU          | 3 major timezone bands: CET, GMT, EST/PST                     |
| **Peak traffic windows**  | 10:00–14:00 CET, 18:00–22:00 CET | Extended to 02:00 CET when US West Coast is active            |

### Why This Matters

1. **No quiet hours.** With patients in Warsaw, London, Berlin, New York, and Los Angeles, the platform serves meaningful traffic across ~18 hours/day. Maintenance windows must be planned carefully.
2. **High-value sessions.** Each visitor considering a medical procedure represents thousands of PLN/EUR/USD in potential revenue. A 500 error or 3-second load time on a procedure page can lose a patient permanently.
3. **Trust is the product.** Medical patients are risk-averse. Stale pricing, broken pages, or slow responses signal unreliability and directly undermine the premium brand.
4. **Multi-currency, multi-language.** Every page render involves locale detection, exchange rate lookup, and content translation — more moving parts per request than a typical SaaS.
5. **SEO crawl pressure.** 500+ location-procedure pages, 3 locales, structured data, sitemaps — search engine crawlers add significant background traffic.
6. **Regulatory exposure.** GDPR (EU/UK), potential HIPAA considerations (US patients), and medical advertising regulations across jurisdictions.

---

## Table of Contents

1. [Current State Assessment](#1-current-state-assessment)
2. [Critical Infrastructure Gaps](#2-critical-infrastructure-gaps)
3. [Phase 1: Concurrency Resilience](#3-phase-1-concurrency-resilience)
4. [Phase 2: Observability & Early Warning](#4-phase-2-observability--early-warning)
5. [Phase 3: Automated Quality Gates](#5-phase-3-automated-quality-gates)
6. [Phase 4: Progressive Hardening](#6-phase-4-progressive-hardening)
7. [Critical Flows to Protect](#7-critical-flows-to-protect)
8. [Operational Procedures](#8-operational-procedures)
9. [Success Metrics & KPIs](#9-success-metrics--kpis)
10. [Risk Matrix](#10-risk-matrix)

---

## 1. Current State Assessment

### What's Working Well

| Area                    | Status           | Details                                                                                                                   |
| ----------------------- | ---------------- | ------------------------------------------------------------------------------------------------------------------------- |
| **4-Tier Caching**      | ✅ Solid         | HTTP headers (immutable for static), ISR (30min procedure/5min content), Upstash Redis L2, React Query client cache       |
| **Error Handling**      | ✅ Comprehensive | ErrorBoundary (auto-reset, PII sanitization), withErrorHandling wrapper on all 186 routes, x-request-id propagation       |
| **Bundle Splitting**    | ✅ Extensive     | 56+ dynamic imports, vendor chunking (three, framer-motion, analytics, dndkit, Stripe), Terser + Brotli compression       |
| **Performance Modules** | ✅ Advanced      | 22 modules (5,700 LOC) — PerformanceOrchestrator with 4 quality modes, session scoring, FPS tracking, long task detection |
| **Security Posture**    | ✅ Hardened      | WAF (SQLi/XSS/LFI), NIST password policy, MFA/WebAuthn, Argon2 hashing, PII redaction, CSP, HSTS                          |
| **API Standardization** | ✅ Complete      | 186/186 routes use withErrorHandling + logger + x-request-id, all controllers use validators                              |
| **ISR Coverage**        | ✅ Good          | Country-markets (30min), blog/staff/content (5min), static assets (1-year immutable)                                      |
| **CDN Cache Headers**   | ✅ Well-tuned    | Versioned assets immutable, sitemaps 5min+1hr SWR, media 1day+7day SWR, procedure pages 10min+1day SWR                    |
| **Multi-Region Edge**   | ✅ Configured    | Cloudflare fra1 + cdg1 regions — low latency for EU patients, acceptable for UK/US via CDN edge                               |

### What Needs Attention

| Area                      | Risk Level  | Details                                                                                                                                                                                                     |
| ------------------------- | ----------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **DB Connection Pooling** | 🔴 Critical | Cloudflare max 3 connections/Lambda; with 50+ concurrent users this pool exhausts in seconds — total outage risk                                                                                                |
| **Rate Limiting Scope**   | 🔴 Critical | Per-Lambda in-memory only; each cold start resets quotas — at 1,000+ daily users, bot/scraper traffic can bypass limits trivially                                                                           |
| **Content Staleness**     | 🟡 High     | 30-min ISR delay after admin publish; patients in different timezones see inconsistent pricing/availability for up to 30 minutes                                                                            |
| **Cold Start Latency**    | 🟡 High     | With 3 timezone bands, traffic never fully drops — but Lambda cold starts can spike to 3-5s during low-traffic troughs                                                                                      |
| **CI Gate Coverage**      | 🟡 Medium   | No test coverage thresholds, no E2E in CI, no accessibility audits, no SAST/dependency scanning                                                                                                             |
| **Observability**         | ✅ Improved | Sentry at 25% sample rate (was 10%), 2% session replay, geo-segmented Web Vitals RUM on all pages, per-endpoint latency tracking, DB query monitoring, error deduplication, Sentry Crons for scheduled jobs |
| **Lighthouse Scope**      | 🟡 Medium   | Only 1 URL tested; high-traffic procedure pages and international landing pages have zero performance assertions                                                                                            |
| **Redis Configuration**   | 🟡 Medium   | All caching/Redis env vars are optional; no documented fallback — Redis outage under peak load = cascading failures                                                                                         |
| **US Latency**            | 🟡 Medium   | Origin in EU (fra1/cdg1); US patients experience 100-150ms additional RTT — API responses feel noticeably slower                                                                                            |

### Platform Scale Context

- **186 API route files** across 25+ server services — each a potential bottleneck under concurrent load
- **59 runtime dependencies, 64 dev dependencies** — supply chain attack surface
- **10 domain modules, 17+ repositories, 11 security modules** — extensive surface area
- **94 test files** (77 unit, 10 component, 7 E2E) — ~30% API coverage, ~15% component coverage (insufficient for production confidence)
- **2 CI workflows** (ci.yml: lint/typecheck/test/build; lighthouse.yml: 4 pages × 2 devices)
- **Deployed to Cloudflare** (fra1, cdg1 regions) with Neon PostgreSQL
- **3 locales** (pl, en, de) — tripling effective page count for ISR/SSG
- **500+ SEO pages** (procedure-location combinations) — significant crawl and ISR regeneration volume
- **4 currency display** (PLN, EUR, USD, GBP) — exchange rate lookups on every pricing render

---

## 2. Critical Infrastructure Gaps

### Gap 1: Database Connection Pool Exhaustion (Blast Radius: TOTAL OUTAGE)

**Current state:** Cloudflare pool max is 3 connections per Lambda instance. Connection timeout is 20s. Idle timeout is 10s.

**Production impact at scale:** During peak hours (10:00–14:00 CET + 18:00–22:00 CET overlay), 50–80 concurrent users trigger dozens of Lambda instances. Each instance competing for 3 DB connections. With procedure pages, booking checks, pricing lookups, and exchange rate queries all hitting the DB simultaneously, pool exhaustion is not a theoretical risk — it's a near-certainty during any traffic spike. When all connections are occupied, new requests queue for 20s before failing with 500 errors. The health endpoint `/api/health/ready` also performs a DB query, so monitoring itself fails during the outage.

**Real-world scenario:** A Szczecin newspaper features ALIEN → 200 visitors in 10 minutes → 30+ concurrent API calls → pool exhaustion → all procedure pages return 500 → Google Search Console flags crawl errors → SEO ranking drops within days.

**Root cause:** Direct connection to Neon without using Neon's connection pooler endpoint (PgBouncer). The `-pooler` hostname supports hundreds of concurrent sessions transparently.

**Resolution path:** Switch `DATABASE_URL` to Neon's pooler hostname, raise pool max to 10–15 for Cloudflare, add a circuit breaker that fast-fails with 503 after repeated connection errors. Consider read replicas for public read-heavy endpoints if traffic exceeds 2,000 daily users.

---

### Gap 2: Non-Distributed Rate Limiting (Blast Radius: SECURITY + AVAILABILITY)

**Current state:** Token bucket algorithm stores state in-memory per Lambda. When Cloudflare scales to multiple Lambda instances under load, each instance has an independent rate-limit store. Every cold start resets quotas.

**Production impact at scale:** At 1,000+ daily users, the platform generates enough traffic to trigger Cloudflare's auto-scaling to 5–15+ concurrent Lambda instances. An attacker (or aggressive scraper) can hit the same endpoint and receive the full rate-limit quota on every new Lambda. Bots scraping procedure pages for competitor intelligence, pricing scrapers targeting the pricing API, or credential-stuffing attacks against `/api/auth/login` are all effectively unthrottled.

**Real-world scenario:** A competitor runs a pricing scraper at 100 req/s → each Lambda sees only 5–10 requests → no rate limit triggers → DB is hammered with 100 queries/s → pool exhaustion → site goes down for real patients.

**Root cause:** `src/server/utils/rateLimit.ts` uses a global in-memory store. No distributed backend coordinates across instances.

**Resolution path:** Replace with Upstash Redis-backed sliding window (already using Upstash for distributed cache). L1 in-memory fast-path + L2 Redis for coordination. Gracefully degrade to memory-only if Redis is unavailable. Add IP reputation scoring for repeat offenders.

---

### Gap 3: Content Staleness After Admin Mutations (Blast Radius: PATIENT TRUST + REVENUE)

**Current state:** Procedure pages use `revalidate = 1800` (30 min). After admin publishes a price change, content update, or staff change, concurrent users see stale content until ISR regeneration triggers.

**Production impact at scale:** Across 3 timezones, stale content affects a wide audience. A pricing update at 14:00 CET means UK patients browsing at 13:00 GMT and US patients browsing at 08:00 EST all see wrong prices until 14:30 CET. For a premium clinic charging €5,000–€15,000 per procedure, showing stale pricing is a direct credibility issue. Worse, if a procedure is temporarily unavailable, patients can still book it.

**Real-world scenario:** Admin updates Rhinoplasty pricing from €4,500 to €5,200 at 10:00 CET → A UK patient sees €4,500 on the website at 10:15 → books a consultation expecting the old price → dispute arises → brand damage.

**Resolution path:** Call Next.js `revalidatePath()` / `revalidateTag()` from admin mutation routes immediately after database writes. Create a shared revalidation utility. Target <10s staleness for all admin-published content.

---

### Gap 4: Missing Observability (Blast Radius: BLIND TO DEGRADATION) — ✅ LARGELY RESOLVED

**Previous state:** Sentry was configured with 10% trace sample rate. No DB query performance logging. No per-endpoint latency tracking. No rate-limit event telemetry. No pool utilization metrics.

**Current state (post-implementation):** Observability gap substantially closed:

- Sentry traces at 25% + 2% session replay (`src/instrumentation-client.ts`, `sentry.server.config.ts`, `sentry.edge.config.ts`)
- DB query performance monitoring via `src/db/queryMonitor.ts` (slow query logging, pool utilization metrics)
- Per-endpoint API latency tracking via `lib/withErrorHandling.ts` + `lib/endpointTiers.ts` (tiered budgets, structured logs)
- Client-side error deduplication via `src/lib/errorDeduplication.ts` (~80% noise reduction)
- Geo-segmented Web Vitals RUM on all pages via `WebVitalsMonitor` in locale layout
- Custom Sentry tags: locale, userTier, geoRegion, deviceTier, endpointTier, currency
- Sentry Crons monitoring scheduled jobs (health ping, exchange rate refresh)

**Remaining:** Sentry alerting rules need manual configuration in the dashboard UI. WAF/rate-limit event aggregation dashboard (Step 2C) not yet wired.

---

### Gap 5: Insufficient CI Quality Gates (Blast Radius: REGRESSION ACCUMULATION)

**Current state:**

- No test coverage thresholds (coverage runs but nothing enforced)
- No E2E tests in CI (Playwright configured but only runs locally)
- No accessibility audits (Lighthouse only checks 1 URL out of hundreds)
- No security scanning (no SAST, no `npm audit` gate, no secrets scanning)
- No byte-size budgets for bundles

**Production impact at scale:** With hundreds of location-procedure SEO pages, 3 locales, and 4 currency displays, the surface area for regressions is enormous. A broken CSS class in a shared component affects 500+ pages. A bundle size regression adds 100ms to load times for 1,000+ daily users. An accessibility violation across procedure pages exposes the clinic to legal risk across 3 jurisdictions (EU Accessibility Act, UK Equality Act, US ADA).

**Resolution path:** Incrementally add gates, starting with highest-signal, lowest-friction: coverage thresholds → npm audit → bundle budgets → Lighthouse per-route → E2E → accessibility → SAST.

---

## 3. Phase 1: Concurrency Resilience

**Priority:** Immediate — blocking production readiness | **Effort:** Medium | **Dependencies:** None

### Step 1A: Neon Connection Pooler

**Objective:** Eliminate the 3-connection bottleneck that causes total outage under concurrent load.

**Why at this scale:** With 30–80 concurrent users and 5–15 Lambda instances, the platform needs ~50–100 effective DB connections. The current direct-connect limit of 3 per Lambda caps the entire platform at ~15–45 connections across all instances — well below demand during peak CET+GMT overlap hours.

**Action items:**

1. Obtain the pooler connection string from Neon dashboard (hostname ends in `-pooler`)
2. Update Cloudflare environment variable `DATABASE_URL` to use the pooler hostname
3. Modify `src/db/drizzle.ts` pool configuration: raise `max` to 15 for Cloudflare (the pooler handles real connection multiplexing to Neon's compute)
4. Keep existing timeouts: `connectionTimeoutMillis: 20000`, `idleTimeoutMillis: 10000`
5. Validate with `/api/health/ready` endpoint (performs DB query)

**Validation:**

- Load test: 100 concurrent requests to `/api/procedures` for 60 seconds — expect zero connection timeout errors
- Load test: 50 concurrent requests split across `/api/procedures`, `/api/staff`, `/api/news`, `/api/services` — expect p95 <500ms
- Verify pool metrics: total connections should stay under 80% of Neon's compute limit

**Risk:** Zero downtime. The pooler hostname is a transparent proxy. If it fails, revert `DATABASE_URL` to the direct hostname.

**Capacity planning:** Neon Free tier allows 100 concurrent connections. If traffic exceeds 2,000 daily users, evaluate Neon Pro (1,000 connections) or add read replicas for public GET endpoints.

---

### Step 1B: Database Circuit Breaker

**Objective:** Fast-fail instead of hanging when pool pressure spikes — protect 80+ concurrent users from cascading timeouts.

**Why at this scale:** Without a circuit breaker, a DB issue causes all Lambda instances to hold connections for 20s each, creating a queue of hundreds of waiting requests. Users see the page "loading" for 20 seconds before getting a 500. With a circuit breaker, they get a clean 503 "temporarily unavailable" within 100ms and can retry.

**Action items:**

1. Add a connection error counter to the pool event handler in `src/db/drizzle.ts`
2. If 5+ connection errors occur within a 10-second window, activate circuit breaker: immediately reject new queries with 503 for 5 seconds
3. Log circuit breaker activations via `lib/logger.ts` at `error` level with pool stats (total, idle, waiting, pending)
4. After the 5-second cool-down, enter half-open state: allow 1 request through. If it succeeds, close the breaker. If it fails, extend isolation.
5. Add circuit breaker state to `/api/health/ready` response so load balancers can route around unhealthy instances

**Validation:** Simulate pool exhaustion (temporarily set `max: 1` and send 20 concurrent requests) — verify 503 responses arrive within 100ms, not after 20s timeout. Verify the breaker resets after isolation period.

---

### Step 1C: Distributed Rate Limiting

**Objective:** Make rate limiting effective across all Lambda instances — protect the platform from bots, scrapers, and attackers at real traffic volumes.

**Why at this scale:** At 1,000+ daily users, the platform runs 5–15+ concurrent Lambda instances during peak hours. In-memory rate limiting gives each instance an independent quota. A scraper hitting at 50 req/s distributes across Lambdas and evades every single one. The pricing API, authentication endpoints, and booking system are all exposed.

**Threat model for this clinic:**

| Threat                                        | Likelihood | Impact                                    |
| --------------------------------------------- | ---------- | ----------------------------------------- |
| Competitor scraping procedure pricing         | High       | Revenue intelligence leak                 |
| Bot scraping patient testimonials/photos      | Medium     | Brand/GDPR issues                         |
| Credential stuffing against `/api/auth/login` | Medium     | Account takeover                          |
| Contact form spam                             | High       | Staff time wasted, DB bloat               |
| SEO scraper overloading ISR regeneration      | Medium     | Performance degradation for real patients |

**Action items:**

1. Add `@upstash/ratelimit` dependency (already using Upstash Redis for distributed cache)
2. Modify `src/server/utils/rateLimit.ts` to use Redis sliding window as the authoritative store
3. Keep in-memory check as a fast-path L1 (if L1 says "deny", skip Redis call; if L1 says "allow", verify with Redis)
4. Maintain all existing endpoint-specific configurations from `src/middleware/rateLimiting.ts`
5. Add tiered rate limits:
    - **Public read APIs** (procedures, news, staff): 60 req/min per IP
    - **Contact/booking forms**: 5 req/min per IP
    - **Authentication**: 10 req/min per IP (existing), lockout after 5 failures
    - **Admin APIs**: 120 req/min per authenticated user
    - **Health/status**: 30 req/min per IP
6. Add graceful degradation: if Redis is unreachable, fall back to in-memory-only (current behavior)
7. Emit structured telemetry on 429 responses (feeds into Phase 2 observability)
8. Add `Retry-After` header to 429 responses for well-behaved clients

**Validation:** Deploy to staging with 2+ Lambda instances. Send rate-limit-exceeding traffic from a single IP — verify 429 kicks in consistently regardless of which Lambda handles the request. Test Redis outage fallback.

---

### Step 1D: On-Demand ISR Revalidation

**Objective:** Content updates reflect within seconds for all patients, across all timezones.

**Why at this scale:** With patients browsing from PL, DE, UK, and US simultaneously, a 30-minute stale window means hundreds of patients across 3 timezone bands see wrong information. For a premium clinic, showing a price that differs from reality by even €200 is unacceptable to patients paying €5,000–€15,000.

**Action items:**

1. Create a shared utility `src/server/utils/revalidation.ts` that maps entity types to their page paths (including all 3 locale variants)
2. Add `revalidatePath()` calls in admin mutation API routes for: procedures, news, staff, pricing, patient content, testimonials, gallery, services
3. Place revalidation calls after successful database writes, alongside existing `cacheInvalidateByPrefix()` calls
4. For procedure updates, revalidate all locale variants: `/pl/zabiegi/{slug}`, `/en/procedures/{slug}`, `/de/verfahren/{slug}` plus all location-procedure combinations
5. For pricing updates, also revalidate the public price list page and any procedure pages showing that price
6. Log revalidation triggers for audit purposes (entity type, entity ID, affected paths, timestamp)
7. Add a manual revalidation endpoint for admin use: `POST /api/admin/revalidate` with path or tag parameter

**Affected routes:**

- `src/app/api/procedures/*/route.ts` (POST, PUT, DELETE)
- `src/app/api/news/*/route.ts` (POST, PUT, DELETE)
- `src/app/api/staff/*/route.ts` (POST, PUT, DELETE)
- `src/app/api/price-management/*/route.ts` (POST, PUT, DELETE)
- `src/app/api/patient-content/*/route.ts` (POST, PUT, DELETE)
- `src/app/api/testimonials/*/route.ts` (POST, PUT, DELETE)
- `src/app/api/services/*/route.ts` (POST, PUT, DELETE)
- `src/app/api/gallery/*/route.ts` (POST, PUT, DELETE)

**Validation:** Publish a procedure update in admin panel → verify all 3 locale variants of the public page show the update within 10 seconds.

---

### Step 1E: Cold Start Mitigation

**Objective:** Prevent Lambda cold starts from causing 3-5s spikes for the first users in low-traffic windows.

**Why at this scale:** With 3 timezone bands, traffic has natural troughs (02:00–06:00 CET when US West Coast goes offline). During these troughs, Lambda instances idle-timeout and spin down. The first EU early-morning visitor or US late-night visitor hits a cold start. For a premium clinic, a 4-second initial page load signals a broken site.

**Action items:**

1. Configure Cloudflare cron job or external uptime monitor to ping `/api/health/ready` every 5 minutes — keeps at least 1 Lambda warm
2. Ensure critical page routes have ISR caching so cold starts only affect the Lambda, not the full page render
3. Add `Connection: keep-alive` handling in the pool to maintain warm connections across invocations
4. Monitor cold start frequency via Cloudflare analytics — target <5% of requests hitting cold Lambdas

---

## 4. Phase 2: Observability & Early Warning — 5/6 Steps Implemented

**Priority:** High — must detect degradation before patients notice | **Effort:** Medium | **Dependencies:** Phase 1C (for rate-limit telemetry)

**Progress:** Steps 2A ✅, 2B ✅, 2C ⬜ (not yet), 2D ✅, 2E ✅, 2F ✅

At 500–2,000 daily visitors across 3 timezone bands, the platform cannot rely on user complaints to detect issues. By the time a patient contacts the clinic about a broken page, dozens of others have silently bounced. Observability must detect degradation within minutes, not days.

### Step 2A: Database Query Performance Monitoring — ✅ IMPLEMENTED

**Objective:** Detect slow queries and pool starvation before they cascade into user-visible failures.

**Why at this scale:** With 300–1,200 API requests/min during peak hours, even a single slow query on a hot path (e.g., procedure list with pricing join) can consume a connection for 2s instead of 50ms — reducing effective pool capacity by ~10% per stuck query. Multiply by 10 similar requests and the pool is exhausted.

**Action items:**

1. ✅ Query timing wrapper via `src/db/queryMonitor.ts` — `instrumentPool()` hooks into pool events
2. ✅ Slow query logging at 200ms threshold via `lib/logger.ts`
3. ✅ Error-level logging for queries exceeding 1000ms
4. ✅ Pool utilization metrics via `getPoolUtilization()`
5. ✅ Pool utilization included in `/api/health/ready` response payload
6. ✅ `getQueryPerformanceMetrics()` available for tracking top slow queries

**Implementation files:**

- `src/db/queryMonitor.ts` — Pool instrumentation, query timing, pool utilization metrics
- `src/db/drizzle.ts` — Imports and applies `instrumentPool()`
- `src/app/api/health/ready/route.ts` — Exposes pool metrics in readiness probe

**Key thresholds:**

| Metric              | Target | Warning | Critical |
| ------------------- | ------ | ------- | -------- |
| p50 query latency   | <50ms  | >100ms  | >200ms   |
| p95 query latency   | <200ms | >500ms  | >1000ms  |
| Pool utilization    | <60%   | >75%    | >90%     |
| Waiting connections | 0      | >2      | >5       |

**Alert:** If p95 exceeds 500ms for 3 consecutive minutes, page on-call. At this traffic volume, that means ~100+ patients are experiencing degraded service.

---

### Step 2B: Per-Endpoint API Latency Tracking — ✅ IMPLEMENTED

**Objective:** Identify which endpoints degrade under concurrent load before users notice.

**Why at this scale:** The 186 API routes serve different traffic patterns. Public procedure reads see 60% of traffic. Pricing endpoints spike during campaign days. Booking APIs have write contention. Without per-endpoint tracking, a degraded booking flow hides behind healthy procedure reads in aggregate metrics.

**Action items:**

1. ✅ Timing instrumentation in `lib/withErrorHandling.ts` — `performance.now()` at handler entry, duration computed at response
2. ✅ Structured log emitted via `emitLatencyLog()`: `{ endpoint, method, statusCode, durationMs, requestId, locale, isAuthenticated, tier }`
3. ✅ `x-request-id` propagation leveraged for end-to-end tracing
4. ✅ Endpoints classified by tier via `lib/endpointTiers.ts`: `critical`, `high`, `standard`, `internal`
5. ✅ Different latency budgets per tier with automatic warning/error log levels

**Implementation files:**

- `lib/withErrorHandling.ts` — Latency tracking, structured logging, Sentry tag enrichment
- `lib/endpointTiers.ts` — Tier classification (`classifyEndpoint()`) and budget thresholds (`getLatencyBudget()`)

**Latency targets by endpoint tier:**

| Tier     | p50    | p95    | p99     | Examples                    |
| -------- | ------ | ------ | ------- | --------------------------- |
| Critical | <100ms | <500ms | <1500ms | Auth, booking, payment      |
| High     | <80ms  | <300ms | <800ms  | Procedures, pricing, staff  |
| Standard | <50ms  | <200ms | <500ms  | News, gallery, testimonials |
| Internal | <30ms  | <100ms | <300ms  | Health, admin dashboard     |

**Aggregation:** Cloudflare Log Drains → external dashboard (Grafana/Datadog), or enable Sentry performance monitoring for automatic endpoint dashboards. At this traffic volume, structured logs generate ~500K–2M log lines/day — ensure log drain is configured with appropriate retention.

---

### Step 2C: WAF & Rate-Limit Event Aggregation

**Objective:** Visibility into blocked requests, attack patterns, and scraper activity.

**Why at this scale:** A premium medical clinic with international reach is a target for pricing scrapers, content thieves, and generic bot traffic. At 1,000+ daily users, 10–30% of requests may be automated. Without visibility, the platform can't distinguish a legitimate traffic spike from an attack.

**Action items:**

1. Emit structured events from `src/middleware/rateLimiting.ts` on every 429: `{ ip (hashed), endpoint, remainingTokens, tier, timestamp, geoCountry }`
2. Emit WAF block events from `src/server/security/waf.ts`: `{ ip (hashed), anomalyScore, triggeredRules, endpoint, geoCountry }`
3. Aggregate via structured log queries or PostHog for dashboarding
4. Track top-10 rate-limited IPs per hour (hashed for GDPR compliance)
5. Track geographic distribution of blocked requests — unusual spikes from unexpected countries indicate coordinated attacks
6. Create weekly automated report: total blocks, top blocked endpoints, geographic distribution, trend vs. previous week

**Key metrics:**

| Metric                         | Normal | Warning        | Alert          |
| ------------------------------ | ------ | -------------- | -------------- |
| 429 rate (% of total requests) | <2%    | >5% over 15min | >10% over 5min |
| WAF blocks per hour            | <50    | >200           | >500           |
| Unique blocked IPs per hour    | <20    | >50            | >100           |

---

### Step 2D: Client-Side Error Deduplication — ✅ IMPLEMENTED

**Objective:** Prevent cascading error noise when concurrent users hit the same bug — maintain signal clarity at scale.

**Why at this scale:** When 50+ concurrent users hit the same broken endpoint, Sentry receives 50+ identical error reports within seconds. At 10% sampling, that's still 5 reports of the same error. This drowns out other, possibly more critical issues.

**Action items:**

1. ✅ Error deduplication via `src/lib/errorDeduplication.ts` — fingerprint-based grouping by error message hash
2. ✅ `shouldReportError()` reports each unique error type once per user session, drops duplicates
3. ✅ `getOccurrenceCount()` includes occurrence count in the single report for volume estimation
4. ✅ PII sanitization maintained — `beforeSend` strips `ip_address` from all Sentry events
5. ✅ Client session context added: `getClientSessionContext()` provides locale, deviceTier, connectionType, screenWidth, screenHeight

**Implementation files:**

- `src/lib/errorDeduplication.ts` — Core dedup logic (fingerprinting, shouldReport, occurrence counting, session context)
- `src/instrumentation-client.ts` — Wired into Sentry `beforeSend` hook with full dedup + enrichment

**Benefit:** Reduces error report volume by ~80% during incidents while preserving signal. At peak traffic, this could be the difference between Sentry's free tier being sufficient or not.

---

### Step 2E: Sentry Performance Monitoring Enhancement — ✅ IMPLEMENTED

**Objective:** Transform Sentry from an error reporter into a full APM for production traffic volumes.

**Action items:**

1. ✅ `tracesSampleRate` raised to 0.25 in production across all three configs (client, server, edge) — gives ~250+ traced sessions/day
2. ✅ Session replay enabled at 2% sample rate (`replaysSessionSampleRate: 0.02`) — captures 20+ user sessions/day; error replays remain at 100%
3. ✅ Custom context tags added:
    - **Client-side** (`src/instrumentation-client.ts`): `locale`, `userTier`, `geoRegion`, `currency` set on global Sentry scope; `deviceTier`, `connectionType` set per-event via `beforeSend`
    - **Server-side** (`lib/withErrorHandling.ts`): `locale`, `userTier`, `geoRegion`, `endpointTier`, `route` set per-request via `setSentryRequestTags()` using `x-geo-country` header from edge
4. ⚠️ Sentry alerting rules must be configured in the Sentry dashboard UI (cannot be automated via code). Recommended alerts:
    - Error spike: >200% increase over 5-min baseline
    - Latency degradation: p95 >2x baseline for any tier
    - New error type: first occurrence of an unseen error
    - Geographic anomaly: error rate spike in a specific region (filter by `geoRegion` tag)
5. ✅ Sentry Crons enabled for Cloudflare cron jobs in `wrangler.toml`. Cloudflare cron jobs are automatically monitored:
    - `/api/health/ready` — every 5 minutes (Lambda warm-keeping)
    - `/api/cron/exchange-rates` — every 4 hours (exchange rate refresh from NBP)

**Security fix applied:** `sendDefaultPii` changed from `true` to `false` in `sentry.server.config.ts` and `sentry.edge.config.ts` — PII is handled by `lib/logger.ts` redaction, not leaked to Sentry.

**Implementation files:**

- `src/instrumentation-client.ts` — Client Sentry init with 0.25 traces, 2% replays, global scope tags
- `sentry.server.config.ts` — Server Sentry init with 0.25 traces, sendDefaultPii disabled
- `sentry.edge.config.ts` — Edge Sentry init with 0.25 traces, sendDefaultPii disabled
- `lib/withErrorHandling.ts` — `setSentryRequestTags()` + `mapCountryToRegion()` for server-side geo tagging
- `src/app/api/cron/exchange-rates/route.ts` — New scheduled exchange rate refresh endpoint
- `cloudflare.json` — Added exchange-rates cron schedule
- `wrangler.toml` — Added exchange-rates cron schedule

**Cost consideration:** At 2,000 daily users with 25% trace rate, expect ~15K–25K transactions/month. Evaluate against Sentry's team plan pricing. The alternative is structured logging with manual dashboarding, which is cheaper but slower to diagnose.

---

### Step 2F: Real User Monitoring (RUM) for International Patients — ✅ IMPLEMENTED

**Objective:** Measure actual perceived performance across geographic regions, not just synthetic tests.

**Why at this scale:** Lighthouse tests run from a single location. A US patient in California has 150ms+ additional RTT to the EU origin. A patient on mobile 4G in rural Germany has different constraints than a desktop user in central London. Without RUM, the platform optimizes for a synthetic scenario that matches no real user.

**Action items:**

1. ✅ Both Cloudflare Speed Insights and Sentry Web Vitals are active:
    - Cloudflare Speed Insights + Analytics via `src/app/components/CloudflareInsights.tsx` (consent-gated)
    - Sentry custom measurements via `WebVitalsMonitor` with `Sentry.setMeasurement()` for each vital
2. ✅ Geo-segmented reporting: every Web Vital metric includes `geoRegion` (EU/UK/US), `deviceType` (mobile/tablet/desktop), `connectionSpeed` (4g/3g/etc.), and `locale` — sent to Sentry context
3. ✅ All 5 Core Web Vitals tracked: LCP, CLS, INP, FCP, TTFB (TTFB was missing, now added via `navigation` PerformanceObserver)
4. Geographic performance targets (unchanged):

| Region    | LCP Target | TTFB Target | Rationale              |
| --------- | ---------- | ----------- | ---------------------- |
| Poland/EU | <1.5s      | <200ms      | Origin region, low RTT |
| UK        | <1.8s      | <300ms      | Nearby CDN edge        |
| US East   | <2.2s      | <400ms      | Far CDN edge + RTT     |
| US West   | <2.5s      | <500ms      | Furthest from origin   |

5. ⚠️ Sentry alerts for p75 LCP per region must be configured in Sentry dashboard UI — filter by `geoRegion` tag + `web_vital.LCP` measurement threshold

**Key change:** `WebVitalsMonitor` moved from marketing homepage only → locale layout (`src/app/[locale]/layout.tsx`), so all pages collect RUM data.

**Implementation files:**

- `src/components/performance/WebVitalsMonitor.tsx` — Enhanced: added TTFB tracking, Sentry `setMeasurement()` for each vital, geo/device/connection context enrichment
- `src/components/performance/WebVitalsMonitorLoader.tsx` — New client wrapper for `ssr: false` dynamic import (required by Server Component layout)
- `src/app/[locale]/layout.tsx` — `WebVitalsMonitorLoader` added to locale layout (runs on all pages)
- `src/app/[locale]/(marketing)/page.tsx` — Removed duplicate `WebVitalsMonitor` (now inherited from layout)
- `src/app/components/CloudflareInsights.tsx` — Existing consent-gated Speed Insights + Analytics (unchanged)

---

## 5. Phase 3: Automated Quality Gates

**Priority:** Medium — prevents regression accumulation at scale | **Effort:** Large | **Dependencies:** None (parallel with Phases 1-2)

With 500+ SEO pages across 3 locales, 4 currency displays, and international patients expecting premium quality, manual QA cannot scale. A single regression in a shared component affects every patient across every timezone.

### Step 3A: Bundle Analyzer & Size Budgets

**Objective:** Prevent bundle size creep that degrades load times — especially impactful for US patients with higher RTT.

**Why at this scale:** Every 10KB of additional JavaScript adds ~20ms for EU patients but ~40-60ms for US patients (higher RTT + mobile networks). With 500+ daily US/UK visitors, bundle bloat directly impacts the highest-value patient segment (international medical tourists paying premium prices).

**Action items:**

1. Wire `@next/bundle-analyzer` (already installed) via `ANALYZE=true` environment flag in `next.config.ts`
2. Add `npm run analyze` script to `package.json`
3. Establish initial size budgets based on current baseline:
    - Main bundle: target <200KB gzipped
    - Three.js vendor chunk: target <150KB gzipped
    - Framer Motion vendor chunk: target <80KB gzipped
    - Total first-load JS: target <350KB gzipped (critical for US mobile patients)
    - Per-route JS: target <50KB gzipped for any individual page chunk
4. Add bundle size check to CI (fail if any chunk exceeds budget by >10%)

**Ongoing:** Review bundle report monthly. Ratchet budgets down by 5% per quarter. Prioritize reductions that benefit the international landing pages (`/plastic-surgery-*-patients`).

---

### Step 3B: Lighthouse CI Per-Route Budgets

**Objective:** Ensure high-traffic pages maintain performance targets across the pages that international patients actually visit.

**Action items:**

1. Expand `lighthouserc.json` tested URLs from 1 to 8+ critical pages:
    - Homepage (all 3 locales)
    - Procedure detail (representative example)
    - Contact / consultation booking
    - Team / staff page
    - Patient content list
    - International patient pages (`/plastic-surgery-usa-patients`, `/plastic-surgery-uk-patients`, `/plastic-surgery-germany-patients`)
    - Price list / pricing page
2. Add Core Web Vitals thresholds: LCP <1800ms, CLS <0.1, INP <200ms
3. Add byte-size assertions: total JS <400KB, total CSS <100KB, total image weight <500KB per page
4. Keep existing category minimums (all ≥90)
5. Run in CI on pull requests (already configured in `lighthouse.yml`)
6. Add mobile-specific assertions (3G throttling profile) for international landing pages — these are often discovered via mobile search

**Key consideration:** Mobile budgets should be 20% more lenient than desktop. International patient pages must be tested with simulated US latency (150ms RTT).

---

### Step 3C: Test Coverage Thresholds

**Objective:** Establish a coverage floor that prevents shipping broken flows to hundreds of daily patients.

**Why at this scale:** At ~30% API coverage, the platform ships with 70% of its API surface untested. A regression in the booking flow or pricing display goes undetected until a patient reports it — potentially losing €5,000+ in procedure revenue per incident.

**Action items:**

1. Add coverage thresholds to `vitest.config.js`:
    - Global: 50% lines (starting floor)
    - `src/app/api/` routes: 80% (these serve real patients)
    - `src/server/services/`: 70% (business logic)
    - `src/features/`: 70% (domain logic)
2. Enable coverage reporting in CI (`npm run test -- --coverage`)
3. Fail CI if coverage drops below thresholds
4. **Priority test targets** (ordered by patient impact):
    1. Booking/consultation API (revenue path)
    2. Procedure listing + detail API (highest traffic)
    3. Pricing API + currency conversion (trust path)
    4. Contact form submission (lead capture)
    5. Authentication flow (admin + patient accounts)
    6. Staff listing/profiles (trust path)
    7. News/content APIs (SEO path)
    8. Testimonials API (social proof)
    9. Gallery API (visual proof)
    10. Health endpoints (monitoring path)
5. Raise thresholds by 5% per quarter

**Current baseline:** ~30% API route coverage, ~15% component coverage, 94 test files total.

---

### Step 3D: E2E Testing in CI

**Objective:** Catch integration regressions that unit tests miss — validate the flows that patients actually use.

**Action items:**

1. Add Playwright to CI workflow (currently only runs locally)
2. Start with 5 critical patient flows:
    - Homepage load + navigation to procedure page (primary discovery flow)
    - Procedure detail page with pricing display + currency switcher
    - Contact/consultation form submission (lead capture — most valuable conversion)
    - International patient page load (`/en/plastic-surgery-usa-patients`)
    - Locale switching (pl → en → de) with content verification
3. Enable trace/video capture on failure for debugging
4. Run on Chromium only initially (add Firefox/WebKit later)
5. Set timeout at 30s per test, 2 retries on CI
6. Add mobile viewport tests for the 3 highest-traffic pages

**Key consideration:** Use Playwright `webServer` config to start the app in CI. Seed database with realistic multilingual test data including PLN/EUR/USD/GBP pricing.

---

### Step 3E: Automated Accessibility Gate

**Objective:** Prevent accessibility regressions — legal exposure across 3 jurisdictions (EU, UK, US).

**Why at this scale:** The EU Accessibility Act (effective June 2025) applies to service providers. The UK Equality Act covers digital services. US ADA lawsuits target medical provider websites. With patients from all 3 regions, ALIEN faces accessibility legal risk in multiple jurisdictions simultaneously. A single inaccessible procedure page could trigger complaints from any market.

**Action items:**

1. Add `@axe-core/playwright` to E2E test suite
2. Test 7 critical public pages across all locales:
    - Homepage
    - Procedure detail
    - Contact/booking
    - Team/staff
    - Patient content list
    - International patient pages
    - Price list
3. Block PR merges if new "serious" or "critical" violations are introduced
4. Exclude "minor" and "moderate" violations initially (avoid blocking velocity)
5. Test with multiple locales — Polish, English, and German content can have different accessibility issues (text length, direction, special characters)
6. Review and ratchet severity threshold every quarter

**Current baseline:** Zero accessibility testing. Expect initial audit to reveal 10-20 issues that need fixing before the gate can be enforced.

---

### Step 3F: Security Scanning in CI

**Objective:** Catch vulnerabilities before they reach production — especially critical with patient data from EU/UK/US jurisdictions.

**Why at this scale:** Medical patient data is among the most sensitive data categories. GDPR (EU/UK) imposes fines up to €20M or 4% of global turnover. With patients from 3 jurisdictions, a data breach has multiplicative regulatory exposure. Dependency vulnerabilities are the most common attack vector for web applications.

**Action items:**

1. Add `npm audit --audit-level=high` as a CI step (fail on high/critical vulnerabilities)
2. Configure GitHub Dependabot via `.github/dependabot.yml` (weekly schedule, grouped minor updates)
3. Add CodeQL or equivalent SAST workflow for JavaScript/TypeScript analysis
4. Add secrets scanning (e.g., `trufflehog` or GitHub's built-in secret scanning)
5. Add `.github/SECURITY.md` vulnerability disclosure policy
6. Add GDPR-specific checks: verify PII is not logged in new code, verify new API routes use the withErrorHandling wrapper

**Phasing:** Add npm audit first (1 day). Add Dependabot next (1 day). Phase in SAST/secrets scanning over following weeks.

---

## 6. Phase 4: Progressive Hardening

**Priority:** Low-Medium | **Effort:** Ongoing | **Dependencies:** Phases 1-3 complete

## Step 2F: Real User Monitoring (RUM) for International Patients

**Objective:** Measure actual perceived performance across geographic regions, not just synthetic tests.

**Why at this scale:** Lighthouse tests run from a single location. A US patient in California has 150ms+ additional RTT to the EU origin. A patient on mobile 4G in rural Germany has different constraints than a desktop user in central London. Without RUM, the platform optimizes for a synthetic scenario that matches no real user.

**Action items:**

1. Enable Cloudflare Speed Insights or Sentry Web Vitals for real-user Core Web Vitals collection
2. Segment by geography (PL, DE, UK, US, other-EU), device type (mobile/desktop), and connection speed
3. Track per-page: LCP, CLS, INP, TTFB, FCP
4. Set geographic performance targets:

| Region    | LCP Target | TTFB Target | Rationale              |
| --------- | ---------- | ----------- | ---------------------- |
| Poland/EU | <1.5s      | <200ms      | Origin region, low RTT |
| UK        | <1.8s      | <300ms      | Nearby CDN edge        |
| US East   | <2.2s      | <400ms      | Far CDN edge + RTT     |
| US West   | <2.5s      | <500ms      | Furthest from origin   |

5. Alert if any region's p75 LCP exceeds its target for 1 hour

Phase 4 is the long game — continuous improvements that compound over months. Each item shaves milliseconds, improves resilience, or enhances the experience for a specific patient segment.

### Step 4A: API Response Caching for Public Read Endpoints

**Objective:** Reduce server load and improve response times for concurrent users — critical during peak traffic windows.

**Why at this scale:** During peak hours (10:00–14:00 CET), 80%+ of API traffic is public reads — procedure lists, staff profiles, pricing. Without CDN-level caching, each of these hits a Lambda → DB query → JSON serialization. With 300+ read requests/min, this is wasteful. CDN caching serves the vast majority from edge, reducing origin load by 80%+ and improving response times for US/UK patients by eliminating the RTT to the EU origin.

**Action:**

Add `Cache-Control: s-maxage=60, stale-while-revalidate=300` headers to public read-only API routes. Cloudflare Edge caches responses for 60s and serves stale for up to 5 minutes while revalidating in background.

**Affected endpoints:** `/api/procedures` (GET), `/api/news` (GET), `/api/staff` (GET), `/api/services` (GET), `/api/testimonials` (GET), `/api/gallery` (GET), `/api/locations` (GET), `/api/exchange-rates` (GET)

**Excluded:** All authenticated endpoints, all mutation endpoints, `/api/auth/*`, `/api/dashboard/*`, `/api/bookings/*`

**Geographic benefit:** Cloudflare Edge PoPs in Frankfurt, London, New York, San Francisco serve cached responses locally — US patients get <50ms API response instead of 200ms+ origin fetch.

**Validation:** Curl the endpoint twice within 60 seconds — second response should have `x-cloudflare-cache: HIT` header. Test from US IP to confirm edge cache hit.

---

### Step 4B: Prefetch on Navigation Intent

**Objective:** Eliminate loading spinners when patients navigate between pages — zero perceived latency for the most common flows.

**Why at this scale:** With 30–80 concurrent sessions, the most common navigation pattern is: homepage → procedure list → procedure detail → contact. Each transition currently requires a new API call. Prefetching on hover/focus means the data is ready before the click. For international patients comparing multiple procedures, this makes the experience feel instant.

**Action:**

Use React Query's `prefetchQuery` on link hover/focus for detail pages. When a patient hovers over a procedure card, prefetch the full procedure data + pricing in their selected currency. By the time they click, data is cached.

**Target pages:** Procedure detail, staff profile, news article, international patient pages
**Existing support:** Custom stale-time presets already exist — `content: 10min`, `session: 30min`

**Prefetch priority (by traffic volume):**

1. Procedure cards → procedure detail
2. Staff grid → staff profile
3. Navigation menu → top-level pages
4. International landing page → consultation booking

---

### Step 4C: Connection-Aware Quality Adaptation

**Objective:** International patients on varying connection speeds get a fast experience instead of a broken one.

**Why at this scale:** US patients on airport WiFi, UK patients on mobile 4G, German patients on rural DSL — connection quality varies enormously across the international patient base. A patient researching a €10,000 procedure on their phone during a commute should not see a broken 3D background or a 5-second spinner.

**Action:**

Wire the existing PerformanceOrchestrator quality modes to `navigator.connection.effectiveType`:

| Connection | Quality Mode | 3D         | Animations | Image Quality |
| ---------- | ------------ | ---------- | ---------- | ------------- |
| 4G/WiFi    | Premium      | Full       | Full       | High          |
| 3G         | Balanced     | Simplified | Reduced    | Medium        |
| 2G/slow-3G | Efficient    | Disabled   | Minimal    | Low           |
| Save-data  | Survival     | Disabled   | None       | Low           |

Existing hooks `useLowPowerMode()` and `shouldDisable3D` already exist — connect them to network detection.

**Files:** `src/lib/performance/PerformanceOrchestrator.ts`, `src/lib/performance/edgeDetection.ts`

---

### Step 4D: WebGL Context Loss Recovery

**Objective:** Prevent blank 3D backgrounds when GPU resources are reclaimed — affects mobile patients and patients with older hardware.

**Action:**

Add `webglcontextlost` and `webglcontextrestored` event handlers to the Three.js canvas. On context loss, show the static fallback (`PremiumBackgroundFallback`). On restore, reinitialize the scene. Log context loss events with device info for trend analysis.

---

### Step 4E: Database Connection Health Dashboard

**Objective:** Long-term visibility into connection pool health trends as traffic grows.

**Action:**

Expose pool metrics through `/api/health/ready`: `{ pool: { total, idle, waiting, maxConnections, utilizationPercent } }`. Chart over time. Set alerts for utilization trending upward week-over-week — indicates the platform is approaching its connection capacity and may need to upgrade Neon plan or add read replicas.

---

### Step 4F: Geographic Edge Optimization for US Patients

**Objective:** Reduce perceived latency for the highest-value patient segment (US medical tourists).

**Why at this scale:** US patients represent the highest per-procedure revenue potential (medical tourism pricing premium). They also have the worst latency to the EU origin. Every 100ms of latency reduction improves conversion rates by ~1% (Google research).

**Action items:**

1. Evaluate adding US-East Cloudflare region (`iad1`) as a secondary function region for read-heavy endpoints
2. Ensure all static assets (images, fonts, CSS) are served from Cloudflare's global CDN with immutable headers — already configured but verify US PoP cache hit rates
3. Preload critical fonts and hero images for international landing pages
4. Consider `<link rel="dns-prefetch">` for external services (Stripe, Sentry, analytics) to reduce connection setup time for US visitors
5. Add `Link: <resource>; rel=preload` headers for above-the-fold resources on international patient pages

**Target:** US East patients should experience <2.0s LCP. US West patients should experience <2.5s LCP.

---

### Step 4G: Exchange Rate Caching Optimization

**Objective:** Prevent exchange rate lookups from becoming a bottleneck as multi-currency traffic grows.

**Why at this scale:** Every procedure page render for a non-PLN patient requires an exchange rate lookup. With 500+ international visitors/day across EUR, USD, and GBP, this is 500+ rate lookups/day. If the cache expires during peak hours and all requests hit the source simultaneously, it creates a thundering herd.

**Action items:**

1. Implement stale-while-revalidate pattern for exchange rates: serve stale rates (max 1 hour old) while refreshing in background
2. Add a scheduled job (Cloudflare Cron) to proactively refresh rates every 30 minutes — cache is always warm
3. For display purposes, rates that are <1 hour old are perfectly acceptable (medical procedures are not FX-sensitive at minute granularity)
4. Add fallback: if rate service is down, show "(approximate)" label with last-known rate rather than hiding pricing entirely

---

## 7. Critical Flows to Protect

These flows must remain stable under concurrent load from international patients. Any change touching these flows requires extra verification. Failure here loses real patients and real revenue.

| #   | Flow                                                              | Peak Concurrent | Revenue Impact                                | Key Risks                                                                         |
| --- | ----------------------------------------------------------------- | --------------- | --------------------------------------------- | --------------------------------------------------------------------------------- |
| 1   | **Procedure Discovery** (browse → detail → pricing)               | 40–80 sessions  | **Critical** — primary conversion funnel      | ISR cache miss under burst, DB pool on pricing joins, currency conversion latency |
| 2   | **Booking/Consultation Request**                                  | 5–15 sessions   | **Critical** — direct revenue capture         | Stripe API latency, DB write contention, email delivery, timezone handling        |
| 3   | **International Patient Landing** (`/plastic-surgery-*-patients`) | 20–50 sessions  | **Critical** — highest per-patient revenue    | US latency, currency display accuracy, locale-specific content loading            |
| 4   | **Contact Form Submission**                                       | 10–20 sessions  | **High** — lead capture                       | Spam bot volume, rate-limit effectiveness, email delivery                         |
| 5   | **Authentication** (admin login + session)                        | 3–8 sessions    | **High** — admin operations blocked if down   | Rate-limit bypass, JWT verification latency, MFA flow reliability                 |
| 6   | **Admin Content Publish** (edit → save → revalidate)              | 3–5 sessions    | **High** — stale content affects all patients | ISR revalidation speed, cache invalidation completeness across locales            |
| 7   | **Price List + Currency Conversion**                              | 30–60 sessions  | **High** — trust and compliance               | Exchange rate staleness, rounding consistency across EUR/USD/GBP                  |
| 8   | **SEO Page Render** (crawlers + patients)                         | 50–100+ req/min | **High** — organic traffic source             | Crawler burst triggering mass cold starts, structured data accuracy               |
| 9   | **Chatbot Interaction**                                           | 5–15 sessions   | **Medium** — patient engagement               | LLM API latency spikes, concurrent conversation isolation                         |
| 10  | **3D Background + Animations**                                    | All sessions    | **Medium** — brand impression                 | WebGL context loss, GPU contention on mobile, reduced-motion compliance           |
| 11  | **Gallery + Image Optimization**                                  | 20–40 sessions  | **Medium** — visual social proof              | Sharp CPU-bound processing, image CDN cache misses                                |
| 12  | **Sitemap + Schema.org**                                          | Background      | **Medium** — SEO health                       | Sitemap generation with 500+ URLs across 3 locales, structured data accuracy      |

### Patient Journey Heat Map

```
               EU Patient (CET)                    UK Patient (GMT)                     US Patient (EST)
               ─────────────────                   ─────────────────                    ─────────────────
Morning        Google → Landing → Browse            Google → Landing → Browse            (sleeping)
Midday         Browse → Detail → Pricing → Book     Browse → Detail → Pricing            Google → Landing → Browse
Afternoon      Detail → Contact → Consult           Detail → Contact → Book              Browse → Detail → Pricing
Evening        Gallery → Reviews → Share            Gallery → Reviews                    Detail → Contact → Book
Late Night     (low traffic)                        (low traffic)                        Gallery → Reviews → Compare
```

**Implication:** The booking flow must be rock-solid from 10:00 CET through 02:00 CET (16 hours/day). Procedure browsing and pricing must be fast 18+ hours/day.

### Protected File List

These files are stability-critical. Changes require extra review and verification:

- `middleware.ts` — The entire request pipeline (locale, WAF, auth, rate limiting, CSP, edge signals) — affects every one of the 1,000+ daily requests
- `src/db/drizzle.ts` — Database connection lifecycle — single point of failure for all data access
- `src/db/schema.ts` — Data contracts — migration errors cause 500s for all patients
- `next.config.ts` — Build, caching, vendor splitting, image optimization, security headers — affects every page load
- `lib/withErrorHandling.ts` — All 186 API routes depend on this — a bug here is a total API outage
- `lib/logger.ts` — PII redaction, structured logging — a regression here is a GDPR compliance risk
- `src/server/security/waf.ts` — WAF anomaly scoring — protects all 1,000+ daily patients
- `src/middleware/rateLimiting.ts` — Rate-limit configurations — under-limiting allows abuse, over-limiting blocks patients
- `src/lib/performance/PerformanceOrchestrator.ts` — Quality mode decisions — affects every patient's visual experience
- `src/lib/cache/distributed.ts` — Two-tier cache coordination — Redis failures cascade to DB pool exhaustion
- `src/features/medical-travel/` — International patient logic — affects the highest-value patient segment

---

## 8. Operational Procedures

### Pre-Deployment Checklist

Before every production deployment — remember, 500–2,000 patients rely on this daily:

1. `npm run typecheck` — Zero TypeScript errors
2. `npm run lint` — Zero ESLint errors
3. `npm run test` — All tests pass
4. `npm run build` — Clean build with no warnings
5. Verify `/api/health` and `/api/health/ready` responses on preview deployment
6. Check Sentry for error spike from preview deployment
7. Confirm no pending database migrations that could cause schema-drift 500s
8. **Check deployment timing:** Avoid deploying during peak hours (10:00–14:00 CET) unless critical. Prefer 06:00–08:00 CET (before EU peak, after US sleep)
9. **Verify critical flows post-deploy** (within 5 minutes):
    - Homepage loads in all 3 locales
    - A procedure detail page renders with correct pricing
    - International patient page loads with USD/GBP pricing
    - Contact form submission works
    - Admin login succeeds

### Load Testing Protocol

Before and after each Phase 1 change — sized for actual traffic profile:

1. Target: staging environment (not production)
2. Tool: `k6` or `autocannon`
3. Scenarios:

**Scenario 1: Typical peak hour (simulates 10:00–14:00 CET)**

- 80 concurrent users
- 70% reading procedures/staff/news (GET)
- 15% viewing pricing with currency conversion
- 10% submitting contact/booking forms (POST)
- 5% admin operations
- Duration: 5 minutes

**Scenario 2: Traffic spike (simulates press coverage or social media feature)**

- 200 concurrent users ramping up over 60 seconds
- 90% reads, 10% writes
- Duration: 3 minutes at peak
- Key assertion: error rate <1%, p95 <2s, zero DB connection timeouts

**Scenario 3: Bot/scraper pressure**

- 50 concurrent automated requests from 5 IPs
- Targeting `/api/procedures` and `/api/price-management`
- Duration: 2 minutes
- Key assertion: rate limiting triggers at expected thresholds, real patient traffic (separate IPs) unaffected

**Scenario 4: Multi-region simulation**

- 30 EU users (0ms added latency)
- 20 UK users (+20ms latency)
- 15 US East users (+100ms latency)
- 10 US West users (+150ms latency)
- Duration: 3 minutes
- Key assertion: all regions under their LCP target, no region-specific errors

4. Metrics to capture: p50/p95/p99 latency, error rate, connection timeout count, 429 count, pool utilization, CDN cache hit ratio
5. Acceptable thresholds:

| Metric                     | Pass   | Marginal | Fail   |
| -------------------------- | ------ | -------- | ------ |
| p95 latency (EU reads)     | <300ms | <500ms   | >500ms |
| p95 latency (US reads)     | <600ms | <800ms   | >800ms |
| Error rate                 | <0.5%  | <1%      | >1%    |
| Connection timeouts        | 0      | 1-2      | >2     |
| Rate-limit false positives | 0      | 0        | >0     |

### Incident Response for Production Traffic

**Severity tiers:**

| Severity | Definition                         | Response Time | Example                                 |
| -------- | ---------------------------------- | ------------- | --------------------------------------- |
| **P0**   | Total outage — patients see errors | <15 min       | DB pool exhaustion, middleware crash    |
| **P1**   | Partial outage — key flow broken   | <1 hour       | Booking form failing, pricing wrong     |
| **P2**   | Degraded — slow but functional     | <4 hours      | p95 latency >2s, stale content          |
| **P3**   | Minor — cosmetic or non-critical   | <24 hours     | Gallery image missing, animation glitch |

**P0/P1 Response Playbook:**

1. **Symptom: Slow responses (>2s for EU, >3s for US)**
   → Check DB pool utilization via `/api/health/ready`
   → If pool exhausted: verify pooler hostname is active, check for long-running queries
   → If pool healthy: check Cloudflare function logs for cold start spike, check if CDN cache expired simultaneously (thundering herd)

2. **Symptom: 500 errors on procedure/pricing pages**
   → Check Sentry for error pattern and stack trace
   → Check DB connection errors in structured logs
   → Verify circuit breaker state via health endpoint
   → If schema-related: check recent migration, rollback if needed (see repo memory: schema-drift-production-500s)

3. **Symptom: Inconsistent rate limiting / bot traffic spike**
   → Check if Redis is reachable (Upstash dashboard)
   → Verify rate-limit events in logs show distributed coordination
   → If Redis down: confirm graceful degradation, monitor DB pool pressure from increased unthrottled requests

4. **Symptom: Stale pricing/content across regions**
   → Check if revalidation triggered after last admin mutation (audit log)
   → Verify ISR cache status via `x-cloudflare-cache` header for affected page
   → Check all 3 locale variants — revalidation may have failed for one locale only
   → Manually trigger revalidation if needed via admin endpoint

5. **Symptom: US patients reporting significantly worse experience than EU**
   → Check RUM data segmented by region
   → Verify CDN cache hit rates for US PoPs
   → Check if a recent deployment invalidated edge caches
   → Verify API response caching headers are present on GET endpoints

### Maintenance Windows

**Preferred:** 06:00–08:00 CET (Tuesday or Wednesday)

- EU patients not yet active
- US West Coast finished overnight browsing
- UK early morning (low traffic)
- Avoids Monday (highest traffic day for medical inquiries) and Friday (staff availability concerns)

**Avoid:** 10:00–14:00 CET (EU peak), 18:00–22:00 CET (EU+UK evening overlap), Monday all day

**Emergency deployments:** Can happen anytime for P0/P1, but notify via admin dashboard banner if possible.

### Monthly Stability Review

1. Review p95 API latency trends by region — flag any endpoint with >20% increase month-over-month
2. Review rate-limit event volume — flag any new endpoint appearing in top-10 blocked
3. Review bundle size trends — flag any chunk exceeding budget
4. Review test coverage trends — confirm thresholds haven't been lowered
5. Review Lighthouse scores for all 8+ tested pages — confirm all maintain ≥90
6. Review Sentry error volume by region — flag any geographic pattern (e.g., errors only affecting US patients)
7. Review dependency audit results — confirm zero high/critical unfixed vulnerabilities
8. Review traffic growth — project when current infrastructure will need capacity upgrades
9. Review exchange rate accuracy — verify displayed prices match current rates within acceptable margin
10. Review international patient page performance — LCP by region

---

## 9. Success Metrics & KPIs

### Stability Metrics (Target: Within 4 Weeks)

| Metric                                            | Current               | Target              | Measurement                        |
| ------------------------------------------------- | --------------------- | ------------------- | ---------------------------------- |
| DB connection timeouts per hour                   | Unknown (not tracked) | 0                   | Health endpoint pool stats         |
| API p95 latency — EU public reads                 | Unknown               | <300ms              | Structured logs / Sentry           |
| API p95 latency — US public reads                 | Unknown               | <600ms              | Structured logs / Sentry           |
| API error rate under 80 concurrent users          | Unknown (not tested)  | <0.5%               | Load test results                  |
| API error rate under 200 concurrent users (burst) | Unknown               | <1%                 | Load test results                  |
| Rate-limit consistency across Lambdas             | ❌ Not consistent     | ✅ Consistent       | Cross-instance 429 testing         |
| Content staleness after admin publish             | ~30 minutes           | <10 seconds         | Manual verification across locales |
| Circuit breaker false activations per day         | N/A                   | 0 under normal load | Structured logs                    |
| Cold start rate (% of total requests)             | Unknown               | <5%                 | Cloudflare analytics                   |
| CDN cache hit ratio for public reads              | Unknown               | >80%                | Cloudflare cache headers               |

### Quality Metrics (Target: Within 8 Weeks)

| Metric                                      | Current | Target           | Measurement            |
| ------------------------------------------- | ------- | ---------------- | ---------------------- |
| Lighthouse Performance (homepage)           | ~90+    | ≥92 consistently | Lighthouse CI          |
| Lighthouse Performance (intl patient pages) | Unknown | ≥90              | Lighthouse CI          |
| Lighthouse Accessibility (all pages)        | Unknown | ≥90              | Lighthouse CI          |
| LCP — EU (homepage, mobile)                 | Unknown | <1.5s            | RUM / Lighthouse CI    |
| LCP — UK (homepage, mobile)                 | Unknown | <1.8s            | RUM                    |
| LCP — US East (homepage, mobile)            | Unknown | <2.2s            | RUM                    |
| LCP — US West (homepage, mobile)            | Unknown | <2.5s            | RUM                    |
| CLS (all pages)                             | Unknown | <0.1             | Lighthouse CI / RUM    |
| INP (all pages)                             | Unknown | <200ms           | RUM                    |
| Test coverage (global)                      | ~30%    | ≥50%             | Vitest coverage report |
| Test coverage (critical API routes)         | ~30%    | ≥80%             | Vitest coverage report |
| Accessibility violations (serious+)         | Unknown | 0                | axe-core audit         |
| npm audit high/critical                     | Unknown | 0                | CI gate                |
| Bundle size (first load JS)                 | Unknown | <350KB gzipped   | Bundle analyzer        |
| Exchange rate accuracy (max staleness)      | Unknown | <1 hour          | Cache TTL verification |
| International page load success rate        | Unknown | >99.5%           | RUM / Sentry           |

### Business-Aligned Metrics

These translate technical stability into patient-facing outcomes:

| Metric                                 | Target                            | Why It Matters                                         |
| -------------------------------------- | --------------------------------- | ------------------------------------------------------ |
| Procedure page bounce rate (EU)        | <35%                              | Patients finding what they need = consultations booked |
| Procedure page bounce rate (US/UK)     | <40%                              | Higher tolerance due to RTT, but still must convert    |
| Contact form completion rate           | >60% of starts                    | Patients who start the form should finish it           |
| Time to interactive (procedure detail) | <2.5s all regions                 | Patients can start reading/clicking immediately        |
| Currency display accuracy              | 100%                              | Wrong pricing = lost trust = no booking                |
| Uptime (public pages)                  | 99.9% (43 min downtime/month max) | Medical patients expect reliability                    |

### Continuous Improvement Cadence

| Interval      | Action                                                                                                                |
| ------------- | --------------------------------------------------------------------------------------------------------------------- |
| Weekly        | Review Sentry error trends by region, review CI gate failures, check exchange rate accuracy                           |
| Bi-weekly     | Review RUM metrics by geography, identify worst-performing pages per region                                           |
| Monthly       | Full stability review (see procedure above), adjust rate-limit thresholds, review traffic growth curve                |
| Quarterly     | Raise test coverage thresholds by 5%, tighten bundle budgets by 5%, review accessibility threshold, capacity planning |
| Semi-annually | Full security audit, full accessibility audit across all locales, review geographic expansion needs                   |
| Annually      | Full performance baseline reset, infrastructure capacity review, vendor relationship review (Neon, Cloudflare, Upstash)   |

---

## 10. Risk Matrix

| Risk                                           | Probability    | Impact                                                    | Blast Radius                      | Mitigation                               | Phase |
| ---------------------------------------------- | -------------- | --------------------------------------------------------- | --------------------------------- | ---------------------------------------- | ----- |
| DB pool exhaustion under traffic spike         | **High**       | **Critical** — total site outage for all regions          | ALL patients                      | Neon pooler + circuit breaker            | 1     |
| Rate-limit bypass via Lambda scaling           | **High**       | **High** — security + availability degradation            | ALL patients                      | Distributed Redis rate limiting          | 1     |
| Stale pricing visible to intl patients         | **Medium**     | **High** — trust erosion, booking disputes                | International patients            | On-demand ISR revalidation               | 1     |
| Cold start latency during timezone transitions | **Medium**     | **Medium** — 3-5s first load for early visitors           | First visitor per trough          | Lambda warming via cron                  | 1     |
| Competitor pricing scraper overloading DB      | **High**       | **Medium** — performance degradation for all              | ALL patients                      | Distributed rate limiting + CDN cache    | 1     |
| Performance regression merged to main          | **Medium**     | **Medium** — gradual quality decline across 500+ pages    | ALL patients                      | Lighthouse CI + bundle budgets           | 3     |
| Accessibility lawsuit (multi-jurisdiction)     | **Low-Medium** | **Very High** — legal/financial across EU + UK + US       | Business                          | Automated axe-core gates                 | 3     |
| Dependency vulnerability unpatched             | **Medium**     | **Very High** — patient data breach, GDPR fines           | ALL patients + business           | npm audit CI + Dependabot                | 3     |
| Redis unavailability during peak               | **Low**        | **High** — rate-limit + cache degradation simultaneously  | ALL patients                      | Graceful fallback + alerting             | 1     |
| Sentry sampling misses critical errors         | **Medium**     | **Medium** — delayed incident response                    | Investigation speed               | Raise sample rate to 25%                 | 2     |
| US patient experience significantly worse      | **Medium**     | **High** — lose highest-value patient segment             | US patients                       | Edge optimization, CDN caching           | 4     |
| WebGL context loss on mobile devices           | **Medium**     | **Low** — visual degradation only                         | Mobile patients                   | Context loss handler + fallback          | 4     |
| Bundle size creep from new features            | **High**       | **Medium** — LCP degradation, worst for US mobile         | ALL patients, worst for US mobile | Monthly budget ratcheting                | 3     |
| Exchange rate cache thundering herd            | **Medium**     | **Medium** — pricing page slowdown                        | International patients            | SWR pattern + proactive refresh          | 4     |
| SEO crawler burst triggering mass cold starts  | **Medium**     | **Medium** — real patient requests queued behind crawlers | ALL patients during burst         | Bot-aware rate limiting, ISR pre-warming | 1+4   |
| GDPR compliance gap in new feature             | **Medium**     | **Very High** — €20M fine potential                       | Business                          | PII logging checks in CI, audit trail    | 3     |

---

## Implementation Priority & Timeline

| Week | Phase   | Steps                                                                     | Blocked By       |
| ---- | ------- | ------------------------------------------------------------------------- | ---------------- |
| 1    | Phase 1 | 1A (Neon pooler), 1B (circuit breaker), 1E (cold start mitigation)        | Nothing          |
| 1-2  | Phase 1 | 1C (distributed rate limiting), 1D (ISR revalidation)                     | Nothing          |
| 2-3  | Phase 2 | 2A (DB monitoring), 2B (API latency), 2C (rate-limit telemetry)           | 1C for telemetry |
| 2-3  | Phase 3 | 3F (npm audit + Dependabot) — low effort, high value                      | Nothing          |
| 3-4  | Phase 2 | 2F (RUM for international patients)                                       | Nothing          |
| 3-4  | Phase 3 | 3A (bundle analyzer), 3B (Lighthouse per-route), 3C (coverage thresholds) | Nothing          |
| 4-5  | Phase 2 | 2D (error dedup), 2E (Sentry enhancement)                                 | Nothing          |
| 4-6  | Phase 3 | 3D (E2E in CI), 3E (accessibility gate)                                   | Nothing          |
| 6+   | Phase 4 | 4A-4G (ongoing hardening, geographic optimization)                        | Phases 1-3       |

**Key parallel tracks:**

- Phase 1 (concurrency) and Phase 3F (security scanning) can start simultaneously on day 1
- Phase 2 (observability) starts in week 2, runs parallel with Phase 3 quality gates
- RUM (Step 2F) should deploy as early as possible — data collection takes time, and regional baselines are needed for all Phase 4 decisions
- Phase 4 (hardening) is ongoing and never "complete" — it's the continuous improvement engine

**Capacity growth triggers:**

| Metric                 | Current Capacity    | Upgrade Trigger    | Action                                  |
| ---------------------- | ------------------- | ------------------ | --------------------------------------- |
| Daily unique visitors  | ~2,000 max          | >1,500 sustained   | Evaluate Neon Pro + read replicas       |
| Concurrent sessions    | ~80 max             | >60 sustained peak | Add US-East Cloudflare region               |
| Lambda cold start rate | varies              | >10%               | Add Lambda warming, evaluate Cloudflare Pro |
| Redis operations/day   | ~50K (Upstash Free) | >40K sustained     | Upgrade Upstash plan                    |
| Sentry events/month    | ~10K (Team plan)    | >8K                | Evaluate Sentry Business                |

---

## Appendix A: Key File Reference

| File                                             | Relevance to This Guide                          |
| ------------------------------------------------ | ------------------------------------------------ |
| `src/db/drizzle.ts`                              | Pool config, singleton, SSL — Phase 1A/1B        |
| `src/server/utils/rateLimit.ts`                  | Token bucket algorithm — Phase 1C                |
| `src/middleware/rateLimiting.ts`                 | Endpoint-specific rate configs — Phase 1C, 2C    |
| `src/lib/cache/distributed.ts`                   | L1+L2 cache architecture — Phase 1C reference    |
| `lib/withErrorHandling.ts`                       | API error wrapper for all 186 routes — Phase 2B  |
| `lib/logger.ts`                                  | Structured logging with PII redaction — Phase 2A |
| `src/components/ErrorBoundary.tsx`               | Client error boundary — Phase 2D                 |
| `next.config.ts`                                 | Cache headers, bundle config — Phase 3A          |
| `lighthouserc.json`                              | Lighthouse CI assertions — Phase 3B              |
| `vitest.config.js`                               | Test config, coverage settings — Phase 3C        |
| `playwright.config.ts`                           | E2E config — Phase 3D                            |
| `.github/workflows/ci.yml`                       | CI pipeline — Phases 3C-3F                       |
| `.github/workflows/lighthouse.yml`               | Lighthouse CI — Phase 3B                         |
| `src/lib/performance/PerformanceOrchestrator.ts` | Quality mode engine — Phase 4C                   |
| `src/lib/performance/edgeDetection.ts`           | Device/network detection — Phase 4C              |
| `src/features/medical-travel/`                    | International patient logic — Phase 4F           |
| `cloudflare.json`                                    | Deployment config, regions, function limits      |
| `.env.production.example`                        | Environment variable documentation               |
| `src/app/api/health/ready/route.ts`              | Readiness check — Phase 1A validation            |

---

## Appendix B: International Patient Compliance Summary

| Jurisdiction             | Key Regulation                                                   | Platform Obligation                                                     | Affected Areas                                                      |
| ------------------------ | ---------------------------------------------------------------- | ----------------------------------------------------------------------- | ------------------------------------------------------------------- |
| **EU (Poland, Germany)** | GDPR, EU Accessibility Act                                       | PII protection, cookie consent, accessible UI, data portability         | All patient data flows, contact forms, booking, analytics           |
| **UK**                   | UK GDPR, Equality Act                                            | Same as EU GDPR + UK-specific DPA, accessible digital services          | All UK-facing pages, booking, patient communication                 |
| **USA**                  | ADA, state privacy laws (CCPA if CA patients), FTC health claims | Accessible website, truthful medical claims, data protection            | International patient pages, pricing, testimonials, medical content |
| **Cross-border**         | Medical advertising, pricing transparency                        | Accurate pricing with currency, clear disclaimers, no misleading claims | Procedure pages with pricing, before/after galleries, testimonials  |

**Key compliance actions built into this guide:**

1. PII redaction in all logs (Phase 2A via `lib/logger.ts`)
2. GDPR-aware rate-limit telemetry with IP hashing (Phase 1C, 2C)
3. Accessibility testing across all locales (Phase 3E)
4. Security scanning for patient data protection (Phase 3F)
5. Accurate real-time pricing display across currencies (Phase 1D, 4G)
