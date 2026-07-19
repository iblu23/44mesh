# Currency Exchange Abuse Analysis And Remediation Plan

Date: 2026-04-22
Owner: ALIEN engineering / security review
Scope: public exchange-rate reads, cron refresh, admin exchange-rate management, currency preference persistence, and price-conversion consumers

## Executive Summary

The currency exchange feature is functionally sound for ordinary pricing use, but it exposes several abuse paths that can be used to force upstream refreshes, weaken scheduled-refresh authentication, create unnecessary database growth, and manipulate displayed commercial prices if an administrator account is compromised or misused.

The two highest-risk findings are:

1. Public callers can trigger forced external exchange-rate refreshes through `GET /api/exchange-rates?refresh=true`.
2. The cron refresh route compares the `Authorization` header directly against `Bearer ${process.env.CRON_SECRET}` and does not fail closed when `CRON_SECRET` is missing.

Both issues can be exploited without deep platform knowledge and should be remediated first.

## Reviewed Surfaces

- [ai-docs/currency-exchange-integration.md](./currency-exchange-integration.md)
- [src/app/api/exchange-rates/route.ts](../src/app/api/exchange-rates/route.ts)
- [src/app/api/exchange-rates/settings/route.ts](../src/app/api/exchange-rates/settings/route.ts)
- [src/app/api/cron/exchange-rates/route.ts](../src/app/api/cron/exchange-rates/route.ts)
- [src/app/api/user/preferences/currency/route.ts](../src/app/api/user/preferences/currency/route.ts)
- [src/server/controllers/exchangeRates.ts](../src/server/controllers/exchangeRates.ts)
- [src/server/controllers/exchangeRateSettings.ts](../src/server/controllers/exchangeRateSettings.ts)
- [src/server/controllers/currencyPreference.ts](../src/server/controllers/currencyPreference.ts)
- [src/server/services/exchangeRatesService.ts](../src/server/services/exchangeRatesService.ts)
- [src/server/services/exchangeRateSettingsService.ts](../src/server/services/exchangeRateSettingsService.ts)
- [src/server/services/currencyPreferencesService.ts](../src/server/services/currencyPreferencesService.ts)
- [src/server/services/requestCurrencyResolver.ts](../src/server/services/requestCurrencyResolver.ts)
- [src/server/repositories/exchangeRates.repository.ts](../src/server/repositories/exchangeRates.repository.ts)
- [src/server/repositories/exchangeRateSettings.repository.ts](../src/server/repositories/exchangeRateSettings.repository.ts)
- [src/server/repositories/currencyPreferences.repository.ts](../src/server/repositories/currencyPreferences.repository.ts)
- [src/server/validators/exchangeRates.ts](../src/server/validators/exchangeRates.ts)
- [src/server/validators/exchangeRateSettings.ts](../src/server/validators/exchangeRateSettings.ts)
- [src/server/validators/currencyPreference.ts](../src/server/validators/currencyPreference.ts)
- [src/middleware/rateLimiting.ts](../src/middleware/rateLimiting.ts)
- [src/db/schema.ts](../src/db/schema.ts)

## Feature Model

### Current flow

1. NBP Table A is the authoritative upstream source.
2. [src/server/services/exchangeRatesService.ts](../src/server/services/exchangeRatesService.ts) fetches upstream rates, inverts them into PLN multipliers, and persists them into `exchange_rates`.
3. Effective customer-facing rates are derived by applying per-currency margin and rounding settings from `exchange_rate_settings`.
4. Public pricing surfaces and procedure pricing APIs consume the snapshot and convert PLN amounts at request time.
5. Anonymous and authenticated visitors can persist a preferred display currency via `currency_display_preferences`.

### Important operational details

- Memory cache TTL: 2 minutes.
- External refresh cooldown: 15 minutes.
- Public route rate limit bucket: generic public default, 60 reads/minute and 12 writes/minute.
- Public exchange-rate settings read is unauthenticated.
- Currency preference PUT is unauthenticated.
- Admins can manually update EUR/USD rates, margins, and rounding behavior.

## Abuse Inventory

### P0: Public forced-refresh abuse

Severity: Critical

Abuse path:

- Any caller can hit `GET /api/exchange-rates?refresh=true`.
- The controller forwards this to `getCurrentExchangeRates({ forceExternalRefresh: true, allowExternalRefresh: true })`.
- `forceExternalRefresh` clears the in-memory cache and calls `refreshExchangeRatesFromExternal({ bypassCooldown: true })`.
- This bypasses the 15-minute cooldown entirely.

Why it matters:

- A public caller can repeatedly force external NBP fetches.
- This creates a low-cost external dependency amplification path.
- It increases the chance of self-induced rate-limit pressure, upstream instability, and noisy logs.
- On multi-instance deployments, each instance can perform its own refresh work.

Current controls:

- Generic public rate limit only.
- Process-local `refreshInFlight` promise only.

Assessment:

- This is the clearest abuse path in the feature.
- The refresh capability should not be public.

### P0: Cron refresh authentication can fail open when misconfigured

Severity: Critical

Abuse path:

- `GET /api/cron/exchange-rates` authorizes with direct string comparison against `Bearer ${process.env.CRON_SECRET}`.
- If `CRON_SECRET` is undefined, the expected string becomes `Bearer undefined`.
- A caller who guesses or tests that value can satisfy the check.

Why it matters:

- Misconfiguration turns a scheduler endpoint into a public refresh trigger.
- The route always uses `bypassCooldown: true`.
- This multiplies the external-refresh abuse path and weakens operational trust.

Current controls:

- Header equality check only.
- No startup assertion that `CRON_SECRET` exists and is strong.

Assessment:

- The route should fail closed before evaluating the request when the secret is absent.

### P1: Multi-instance refresh stampede

Severity: High

Abuse path:

- `refreshInFlight` is only an in-process promise.
- On horizontally scaled or serverless instances, concurrent requests can trigger refreshes on separate instances.
- An attacker can create bursts around cache expiration or use the public `refresh=true` path.

Why it matters:

- Parallel refreshes waste upstream calls and database writes.
- They raise tail latency for a non-critical public endpoint.
- They complicate operational diagnosis during upstream instability.

Current controls:

- Process-local deduplication.
- No distributed lock.

Assessment:

- This is a realistic abuse amplifier in production environments with multiple workers.

### P1: Public stale-state refresh via downstream consumers

Severity: High

Abuse path:

- Several public pricing consumers call `getCurrentExchangeRates({ allowExternalRefresh: true })`.
- If the snapshot is stale or missing required currencies, normal user traffic can trigger a background refresh.
- An attacker can intentionally hammer price-list or procedure pricing endpoints when the system is stale.

Why it matters:

- Even without the explicit `refresh=true` flag, stale-state traffic can still provoke upstream work.
- A cron outage or database drift increases exploitability.

Current controls:

- Staleness checks are limited to required currencies and business-day freshness.
- No separate stale-refresh budget or queue.

Assessment:

- This is less severe than the explicit forced-refresh path, but it still expands the public attack surface.

### P1: Unauthenticated preference-write table growth

Severity: High

Abuse path:

- `PUT /api/user/preferences/currency` is public.
- If a request has no preference cookie, the server generates a new UUID visitor token.
- The handler upserts by visitor token, which means each new token can create a new row in `currency_display_preferences`.
- An attacker can submit repeated no-cookie writes and force unbounded row growth.

Why it matters:

- This creates unnecessary database churn and index growth.
- It is a cheap storage-abuse path because the endpoint is unauthenticated.
- It can also distort analytics or any downstream use of preference counts.

Current controls:

- Generic public write limit only.
- No anonymous write quota tied to a stronger identity.
- No retention policy specific to abandoned visitor preference rows.

Assessment:

- This is not catastrophic, but it is a clean abuse path for DB bloat.

### P1: Commercial price manipulation by privileged actor

Severity: High

Abuse path:

- Authenticated admins can:
    - manually override EUR and USD rates,
    - set margin up to 5000 basis points,
    - set rounding increment up to 100,
    - choose rounding direction `UP`, `DOWN`, or `HALF_UP`.
- There is audit logging, but there is no second-person approval, anomaly detection, or guardrail against sudden large deltas.

Why it matters:

- A compromised admin account can materially distort customer-facing prices.
- A malicious insider can use the pricing layer to overstate or understate international prices while remaining within validator constraints.
- Large rounding increments can create customer-visible distortion on smaller procedures.

Current controls:

- Admin auth.
- Zod bounds.
- Audit log insertion.

Assessment:

- This is an insider-risk and account-compromise risk rather than a public exploit.
- It still matters because this feature directly touches commercial trust.

### P2: Rounding abuse and misleading display behavior

Severity: Medium

Abuse path:

- `roundingIncrement` allows values up to 100.
- Combined with `UP` or `DOWN`, the converted amount can be aggressively rounded.
- This can produce price displays that are technically valid under the validator but commercially misleading.

Why it matters:

- It can create hidden margin inflation or deflation.
- It weakens price transparency for international visitors.

Current controls:

- Positive numeric validation only.
- No policy constraint based on percentage deviation from the raw converted amount.

Assessment:

- This is better treated as pricing-governance abuse than code-execution risk.

### P2: Upstream payload poisoning or malformed-data risk

Severity: Medium

Abuse path:

- Upstream JSON is checked structurally in code, but not validated with a strict schema.
- If upstream data is malformed, partial, or unexpectedly shaped, the system may accept an incomplete rate set or log generic failures.
- If upstream or network trust is compromised, a poisoned rate set could propagate into public pricing.

Why it matters:

- The exchange-rate source is part of price formation.
- Weak validation increases the blast radius of upstream anomalies.

Current controls:

- HTTPS.
- Basic array and numeric checks.
- Retry logic.
- Required-currency stale detection for EUR/USD.

Assessment:

- This is primarily a resilience and integrity hardening gap.

### P2: Audit blind spot despite audit log persistence

Severity: Medium

Abuse path:

- The system writes audit entries for manual rate and settings changes.
- There is no dedicated review surface, alerting threshold, or rapid investigation workflow tied to those records.
- Abuse can therefore persist longer before detection.

Why it matters:

- Security controls are weaker when they are not observable.
- This is especially relevant for margin and rounding abuse.

Current controls:

- Database audit rows only.

Assessment:

- This does not create abuse on its own, but it materially increases time-to-detection.

### P2: Long-lived visitor token can become a tracking surface

Severity: Medium

Abuse path:

- The currency preference token is a long-lived visitor identifier.
- It is stored in an HTTP-only cookie for one year.
- The same token is also returned in the API response body.

Why it matters:

- It can become a pseudonymous tracking handle beyond the narrow feature need.
- If reused across analytics or future joins, it expands privacy risk.

Current controls:

- Random UUID generation.
- HTTP-only cookie.
- SameSite `lax`.

Assessment:

- This is a privacy-abuse concern rather than a pricing exploit.

## Risk Ranking

| ID  | Abuse path                                      | Severity | Likelihood | Impact |
| --- | ----------------------------------------------- | -------- | ---------- | ------ |
| A1  | Public `refresh=true` forced external refresh   | Critical | High       | High   |
| A2  | Cron auth fail-open when `CRON_SECRET` missing  | Critical | Medium     | High   |
| A3  | Multi-instance refresh stampede                 | High     | Medium     | High   |
| A4  | Stale-state refresh via public consumers        | High     | Medium     | Medium |
| A5  | Anonymous preference-write DB growth            | High     | High       | Medium |
| A6  | Admin-driven price manipulation                 | High     | Medium     | High   |
| A7  | Rounding-based price distortion                 | Medium   | Medium     | Medium |
| A8  | Upstream payload poisoning / malformed data     | Medium   | Low        | High   |
| A9  | Audit visibility gap                            | Medium   | High       | Medium |
| A10 | Long-lived preference token as tracking surface | Medium   | Medium     | Medium |

## Remediation Plan

### Phase 0: Immediate containment

Target: same day

1. Remove public forced refresh from `GET /api/exchange-rates`.
2. Fail closed in the cron route when `CRON_SECRET` is absent or empty.
3. Add a dedicated, low-threshold rate-limit rule for exchange-rate refresh actions.
4. Add alerting for any external-refresh burst above expected cadence.

Recommended implementation detail:

- Move forced refresh to an authenticated admin-only route such as `/api/admin/exchange-rates/refresh`.
- Keep public `GET /api/exchange-rates` read-only.
- Reject startup or route execution when `CRON_SECRET` is not configured.

### Phase 1: Abuse resistance and isolation

Target: 1 to 3 days

1. Add a distributed refresh lock using Redis or equivalent shared coordination.
2. Introduce a refresh budget keyed by route purpose, not just a generic endpoint limit.
3. Ensure stale public reads never bypass refresh cadence directly.
4. Queue external refresh work instead of performing it inline on public requests.

Recommended implementation detail:

- Public requests should return the last known snapshot and a `stale` marker.
- Only internal jobs or authenticated admin actions should perform live upstream refresh.

### Phase 2: Preference endpoint hardening

Target: 1 week

1. Add a dedicated rate-limit bucket for `PUT /api/user/preferences/currency`.
2. Prevent row explosion by reusing a server-issued anonymous identity or by introducing stricter churn controls.
3. Add retention and cleanup for inactive visitor preference rows.
4. Re-evaluate whether the visitor token needs to be returned in the response body.

Recommended implementation detail:

- Use short-lived anonymous preference tokens with rotation.
- Add a cleanup job for unused visitor preference records older than a fixed retention window.

### Phase 3: Commercial integrity controls

Target: 1 to 2 weeks

1. Require dual approval or privileged confirmation for manual exchange-rate and settings changes.
2. Limit allowed delta per change for margin, rounding increment, and manual rates.
3. Add alerting for large price-affecting configuration changes.
4. Expose audit history in admin UI.

Recommended implementation detail:

- Hard cap margin deltas per edit.
- Reduce the maximum permitted rounding increment to a much narrower operational range.
- Require a non-empty reason for manual pricing-affecting changes.

### Phase 4: Data integrity and observability

Target: 1 to 2 weeks

1. Add strict schema validation for NBP responses.
2. Track expected currency coverage and alert on major deviations.
3. Emit structured telemetry for refresh cause, caller class, stale state, and lock contention.
4. Add a dashboard for exchange-rate freshness, refresh attempts, admin overrides, and preference-write volume.

## Recommended Order Of Work

1. Remove public forced refresh.
2. Fix cron secret fail-closed behavior.
3. Add refresh-specific rate limiting and distributed locking.
4. Harden anonymous preference writes and add cleanup.
5. Add commercial-integrity controls around manual overrides.
6. Add observability and audit-review tooling.

## Final Assessment

The feature does not show evidence of classic injection flaws or direct data exfiltration in the reviewed paths. The main weaknesses are operational-abuse and integrity-abuse issues:

- public refresh capability,
- fail-open scheduler authentication under misconfiguration,
- anonymous persistence that can be used for storage pressure,
- weak governance around manual pricing-affecting changes.

If the Phase 0 and Phase 1 items are implemented, the highest-leverage public abuse paths will be materially reduced.
