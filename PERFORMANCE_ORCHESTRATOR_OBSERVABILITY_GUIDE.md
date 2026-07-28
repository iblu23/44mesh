# Performance Orchestrator Observability Guide (`/cennik`)

**Scope**: Phase 5 of the Performance Orchestrator rollout for `/cennik`.
This document is the single source of truth for how to observe, alert on,
and triage the four tiers that power the Polish / English / German price
list page.

---

## 1. Metric Catalogue

All server-side emissions share the same structured-log schema
(one JSON object per line, emitted via `log.info / log.warn / log.error`).
The `metric` field is the stable discriminator for downstream queries.

| `metric` | Emitted by | Granularity | Typical fields |
| --- | --- | --- | --- |
| `cennik.tier` | `PriceListOrchestratorService` | Per tier per orchestration | `tier`, `status`, `durationMs`, `cacheOutcome`, `locale`, `requestId`, `errorMessage` |
| `cennik.cache` | Orchestrator + 4 `/cennik` route handlers | Per tier per request | `tier`, `outcome`, `durationMs`, `xCache`, `locale`, `requestId` |
| `cennik.orchestration` | `PriceListOrchestratorService` | One per `/cennik` render | `totalDurationMs`, `allTiersOk`, `locale`, `tiers.{tier}.status/durationMs` |
| `cennik.web-vitals` | Client-side `PriceListWebVitals` via `reportEvent` | One per page unload | `lcp`, `cls`, `inp`, `ttfb`, `fcp`, `pageLoadTime` |

### Tier identifiers

Exactly these four values; dashboards should treat them as a closed set.

```
procedure-categories   — TIER 1  (static,      force-cache)
pricing-doctors        — TIER 2a (semi-static, ISR 30 min)
section-backgrounds    — TIER 2b (semi-static, ISR 30 min)
price-list             — TIER 3  (real-time,   no-store)
```

### Status values

| Value | Meaning | Action |
| --- | --- | --- |
| `ok` | Tier completed within its per-tier timeout budget | None |
| `degraded` | Tier returned a known-stale or fallback payload | Investigate within next business day |
| `timeout` | Tier exceeded its per-tier budget (1.5 – 3.5 s) | On-call page if sustained > 5 min |
| `error` | Upstream exception; fail-soft fallback returned | On-call page if sustained > 5 min |

### Cache outcomes

| Value | Meaning |
| --- | --- |
| `hit`     | L1/L2 distributed cache returned cached data (no origin read) |
| `miss`    | Origin (DB, controller, or upstream fetch) ran |
| `stale`   | Served stale-while-revalidate payload; background refresh kicked off |
| `bypass`  | Intentionally un-cached (TIER 3 real-time) |
| `error`   | Cache probe or write failed; treated as miss but surfaced for triage |

---

## 2. In-process Snapshot Endpoint

```
GET /api/internal/cennik-cache-stats
```

- Auth: `x-internal-token: $INTERNAL_METRICS_TOKEN` in production
  (fail-closed when the env var is unset). In dev/test the check is
  skipped so engineers can `curl` it locally.
- Response: `no-store` real-time tier with `x-cache-tag: cennik:internal-stats`.
- Payload:

```jsonc
{
  "success": true,
  "data": {
    "generatedAt": "2026-04-21T16:30:00.000Z",
    "uptimeMs": 86400123,
    "orchestration": {
      "invocations": 1024,
      "fullySuccessfulRatio": 0.998,
      "meanDurationMs": 312,
      "maxDurationMs": 2804
    },
    "tiers": {
      "procedure-categories": {
        "invocations": 1024,
        "ok": 1024, "degraded": 0, "timeout": 0, "error": 0,
        "cache": { "hit": 1020, "miss": 4, "stale": 0, "bypass": 0, "error": 0 },
        "meanDurationMs": 2, "maxDurationMs": 38
      },
      "pricing-doctors":      { "...": "..." },
      "section-backgrounds":  { "...": "..." },
      "price-list":           { "...": "..." }
    }
  }
}
```

### Synthetic probe

```bash
curl -sS \
  -H "x-internal-token: $INTERNAL_METRICS_TOKEN" \
  https://artmedicalcenter.com/api/internal/cennik-cache-stats \
  | jq '.data.orchestration, .data.tiers["price-list"]'
```

Scrape on a 30-second cadence from your uptime monitor; alert if
`orchestration.fullySuccessfulRatio < 0.95` over any 10-minute window.

---

## 3. Canonical Log Queries

These queries use Cloudflare Log Drain / Datadog syntax. Adapt field
references for Grafana Loki / CloudWatch Insights as needed.

### 3.1 Orchestration success rate (5-min window)

```
metric:"cennik.orchestration"
| rollup sum(allTiersOk)::float / count() by locale
```

Alert: page on-call when rate < **0.95** for 10 minutes.

### 3.2 Per-tier p95 duration

```
metric:"cennik.tier"
| percentile(durationMs, 95) by tier, status
```

Budget (ms): `procedure-categories ≤ 50`, `pricing-doctors ≤ 200`,
`section-backgrounds ≤ 100`, `price-list ≤ 800` at p95.

### 3.3 Per-tier cache hit ratio

```
metric:"cennik.cache"
| rollup (sum(outcome:hit) / count()) by tier
```

Target hit ratios (per the Performance Orchestrator contract):

| Tier | Target hit-ratio |
| --- | --- |
| `procedure-categories` | 99%+ |
| `pricing-doctors`      | 95%+ |
| `section-backgrounds`  | 95%+ |
| `price-list`           | n/a (always `bypass` / coalesced `hit`) |

Alert: warn at 10% below target for 30 min; page at 20% below for 15 min.

### 3.4 Timeout / error bursts

```
metric:"cennik.tier" status:(timeout OR error)
| count() by tier, status
```

Alert: page when a single tier sees > 10 events in any 5-minute window.

### 3.5 Core Web Vitals p75 (client-side RUM)

```
eventType:"cennik.web-vitals"
| percentile(measurements.lcp, 75) by context.routePath, context.deviceType
| percentile(measurements.inp, 75) by context.routePath, context.deviceType
| percentile(measurements.cls, 75) by context.routePath, context.deviceType
| percentile(measurements.ttfb, 75) by context.routePath, context.deviceType
```

Budgets (p75):

```
LCP  ≤ 2000 ms
INP  ≤ 150  ms
CLS  ≤ 0.05
TTFB ≤ 800  ms
```

---

## 4. Alerting Policy

| Alert | Trigger | Severity | Runbook |
| --- | --- | --- | --- |
| `cennik orchestration degraded` | `fullySuccessfulRatio < 0.95` for 10 min | P2 | §6.1 |
| `cennik tier timeout surge` | > 10 `timeout` events in 5 min for any tier | P1 | §6.2 |
| `cennik tier error surge` | > 10 `error` events in 5 min for any tier | P1 | §6.3 |
| `cennik cache hit ratio drop` | > 20% below target for 15 min on any TIER 1/2 tier | P2 | §6.4 |
| `cennik LCP regression` | p75 `lcp` > 2000 ms for 1 h, 2 consecutive windows | P2 | §6.5 |
| `cennik INP regression` | p75 `inp` > 150 ms for 1 h, 2 consecutive windows | P2 | §6.5 |
| `cennik CLS regression` | p75 `cls` > 0.05 for 1 h, 2 consecutive windows | P3 | §6.5 |

---

## 5. Sentry Breadcrumbs

Each `recordTierOutcome`, `recordCacheOutcome`, and
`recordOrchestrationOutcome` call also emits a Sentry breadcrumb under:

- `cennik.tier` — `{tier}:{status}` with full payload data
- `cennik.cache` — `{tier}:{outcome}`
- `cennik.orchestration` — `allOk={bool} {durationMs}ms`

Breadcrumbs are visible on every `Sentry.captureException(...)` call made
during a request that also touched the `/cennik` code path, so any downstream
error (DB outage, 3rd-party API failure) inherits the full tier context
without explicit correlation work.

---

## 6. Runbooks

### 6.1 Orchestration degraded

1. `GET /api/internal/cennik-cache-stats` — identify which tier has
   `ok/invocations < 0.95`.
2. Drill into `metric:"cennik.tier" tier:<failing_tier> status:(degraded OR error)`.
3. Correlate with Sentry issues filtered by the matching tier breadcrumb.
4. If the failing tier is **TIER 3 price-list**, check the coalescing
   map size via the `alien.cache.coalesced` span attribute in traces.

### 6.2 Tier timeout surge

Each tier has a dedicated budget (ms): `procedure-categories 2000`,
`pricing-doctors 2500`, `section-backgrounds 1500`, `price-list 3500`.
A surge almost always points at the underlying repository — run
`EXPLAIN (ANALYZE, BUFFERS)` on the failing tier's query and check
Postgres `pg_stat_activity` for long-running transactions.

### 6.3 Tier error surge

Drill: `metric:"cennik.tier" status:"error"` → group by `errorMessage`.
Top-3 error families:

- `tier timeout: <tier>` — see §6.2
- Database connection errors — check Neon / pooler health
- Upstream fetch failures (TIER 3) — check `/api/procedures/price-list`
  route handler's own error rate

### 6.4 Cache hit ratio drop

1. Confirm via `/api/internal/cennik-cache-stats` that the drop is real
   (not a single Cloudflare cold start with fresh counters).
2. Check recent admin activity in the mutation audit log — a legitimate
   invalidation burst looks like a hit-ratio drop.
3. Verify the `x-cache-tag` header is still present on the affected
   tier's responses (`npm run cennik:e2e:headers`).

### 6.5 Web Vitals regression

1. Compare p75 against the 24-hour baseline (Lighthouse CI on `main`).
2. Check recent deployments via `cloudflare deployments list | head`.
3. If the regression correlates with a deploy, revert or roll back via
   `npm run rollback:notify` and re-run `npm run cennik:lighthouse:staging`
   after the rollback completes.

---

## 7. Dashboard Checklist

A single Datadog / Grafana board titled **ALIEN — Performance Orchestrator
`/cennik`** should include the following widgets:

- [ ] Orchestration success ratio (line, 5-min window)
- [ ] Per-tier p50/p95/p99 duration (4 lines per tier)
- [ ] Per-tier cache hit/miss/stale/bypass stacked area (4 widgets)
- [ ] Per-tier status mix (stacked bar: ok/degraded/timeout/error)
- [ ] Client-side p75 LCP / INP / CLS / TTFB (per locale, per device)
- [ ] `/api/internal/cennik-cache-stats` probe health (uptime monitor)
- [ ] Deployment annotation overlay (Cloudflare webhooks)

Once the widgets are in place, link to them from this file's §1 table
and promote this doc out of "Phase 5" status into the steady-state
ops rotation.

---

## 8. Emergency Contacts

- On-call: ALIEN Platform rotation (PagerDuty service `alien-platform`)
- Escalation: CTO (for SLO breaches > 1 hour)
- Data owner: Clinic operations lead (for pricing accuracy disputes)
