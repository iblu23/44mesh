# Performance Orchestrator — `/cennik` Rollout Plan (Phase 6)

**Scope**: production rollout of the Performance Orchestrator for the
`/cennik` route. Uses a sticky, deterministic percentage flag
(`ORCHESTRATOR_ROLLOUT_PERCENT`) so each visitor is bucketed once and
stays on the chosen code path for as long as the cohort is stable.

**Prerequisite phases**: 1 Architecture, 2 Database Integration,
3 Header Wiring, 4 E2E + Lighthouse, 5 Observability — all complete.

---

## 1. Flag Surface

| Env var | Type | Default | Purpose |
| --- | --- | --- | --- |
| `ORCHESTRATOR_ROLLOUT_PERCENT` | integer 0..100 | `100` | Percentage of visitors routed through the orchestrator path. Unset = full rollout. |
| `ORCHESTRATOR_ROLLOUT_OVERRIDE` | `on` \| `off` \| unset | unset | Unconditional global override. `off` is the emergency rollback handle. |
| `ORCHESTRATOR_ROLLOUT_SALT` | string | unset | Rotates the sha256 bucket; changing it re-shuffles the canary cohort. |
| `INTERNAL_METRICS_TOKEN` | string | unset | Gates `?orchestrator=on/off` query override + `/api/internal/cennik-cache-stats` in production. |

Sticky bucketing input is (in order of preference):
`x-forwarded-for` → `x-real-ip` → `x-session-id` → `x-request-id`.
With no stable key the helper degrades to a per-percent dice roll.

---

## 2. Stages

Each stage is driven via the CLI at
`scripts/rollout/cennik-orchestrator-rollout.mjs` (npm: `npm run cennik:rollout …`).

### 2.1 Stage 0 — Dark deploy (pre-canary)

```bash
npm run cennik:rollout stage 0
cloudflare --prod --yes
```

- Code is live, every visitor still routed through the legacy path.
- Gate to proceed:
  - Staging E2E `npm run cennik:e2e` green
  - Staging Lighthouse `npm run cennik:lighthouse:staging` passes all budgets
  - `curl -sS -H "x-internal-token: $INTERNAL_METRICS_TOKEN" \
      https://artmedicalcenter.com/api/internal/cennik-cache-stats` returns 200
    with `rollout.orchestratorCount = 0`, `rolloutConfig.percent = 0`

### 2.2 Stage 5 — Canary (2h soak)

```bash
npm run cennik:rollout stage 5
cloudflare --prod --yes
```

- 5% of visitors routed through the orchestrator path.
- Watch:
  - `metric:"cennik.orchestration" | rollup sum(allTiersOk)::float / count()` ≥ **0.95** over 10-min windows
  - `metric:"cennik.tier" status:(timeout OR error)` — **<10** per 5-min window per tier
  - `eventType:"cennik.web-vitals" | percentile(measurements.lcp, 75)` — **≤ 2000 ms** for the orchestrator cohort
  - `rollout.orchestratorRatio` from the stats endpoint should settle around **0.05**
- **Proceed** after 2h with all four metrics within budget.
- **Rollback** triggers: see §4.

### 2.3 Stage 25 — Expanded canary (4h soak)

```bash
npm run cennik:rollout stage 25
cloudflare --prod --yes
```

- Same gate set as Stage 5 plus:
  - Cache hit-ratio per tier matches Phase 5 targets within 10%:
    - `procedure-categories` ≥ 89%
    - `pricing-doctors` ≥ 85%
    - `section-backgrounds` ≥ 85%
- **Proceed** after 4h.

### 2.4 Stage 50 — Half (8h soak)

```bash
npm run cennik:rollout stage 50
cloudflare --prod --yes
```

- Gate: all above metrics stable for 8h.
- Extra check: manual QA walkthrough of `/pl/cennik`, `/en/cennik`,
  `/de/cennik` with and without `?orchestrator=off` query override.

### 2.5 Stage 100 — Full rollout (24h soak)

```bash
npm run cennik:rollout stage 100
cloudflare --prod --yes
```

- Gate: 24h of steady-state metrics.
- At the end of this soak: close the rollout ticket and schedule the
  cleanup PR to delete `priceListLegacyFetcher.ts` and the rollout
  helper in the **next** release (never in the rollout release itself).

---

## 3. Observability Gates (exact queries)

Use the queries from
`PERFORMANCE_ORCHESTRATOR_OBSERVABILITY_GUIDE.md §3`, scoped by the
`codePath` field emitted on `metric=cennik.rollout` so the orchestrator
cohort is measured in isolation.

```
# Per-path p75 LCP
eventType:"cennik.web-vitals"
| join metric:"cennik.rollout" on trace.requestId
| percentile(measurements.lcp, 75) by codePath
```

```
# Per-path tier error rate
metric:"cennik.tier" status:(timeout OR error)
| join metric:"cennik.rollout" on trace.requestId
| count() by tier, status, codePath
```

```
# Rollout ratio drift check — should match ORCHESTRATOR_ROLLOUT_PERCENT ± 1%
metric:"cennik.rollout"
| rollup sum(codePath:"orchestrator") / count()
```

---

## 4. Rollback Triggers & Recipes

### 4.1 Triggers (automatic paging)

| Condition | Severity | Action |
| --- | --- | --- |
| `fullySuccessfulRatio < 0.90` for 10 min | P1 | Force-off immediately |
| Per-tier `error+timeout` > 25 in 5 min | P1 | Force-off; open incident |
| p75 LCP regression > 25% vs legacy cohort | P2 | Force-off after human review |
| Cache hit ratio drops > 25% below target for 30 min | P2 | Investigate before forcing off |

### 4.2 Emergency rollback

```bash
# Fastest: force every replica back to the legacy path
npm run cennik:rollback                     # wraps: force-off
cloudflare --prod --yes                         # redeploy to apply
# Verify:
curl -sS -H "x-internal-token: $INTERNAL_METRICS_TOKEN" \
  https://artmedicalcenter.com/api/internal/cennik-cache-stats \
  | jq '.data.rolloutConfig'
```

The force-off override supersedes `ORCHESTRATOR_ROLLOUT_PERCENT`, so
the rollback is a single env var flip without waiting for log analysis.

### 4.3 Re-enable after incident

```bash
npm run cennik:rollout clear-override
npm run cennik:rollout stage 5              # restart from canary
cloudflare --prod --yes
```

### 4.4 Rotate the canary cohort

```bash
# Reshuffle the 5% bucket without changing the percentage.
# Useful when the current cohort is skewed to a specific user segment.
npm run cennik:rollout rotate-salt
cloudflare --prod --yes
```

---

## 5. Decision Log Template

Copy into the rollout ticket at each stage transition:

```
### Stage <5|25|50|100> — <timestamp>
- fullySuccessfulRatio: <value>
- per-tier p95 durationMs (procedure-categories / pricing-doctors /
  section-backgrounds / price-list): <…>
- cache hit ratio: <per tier>
- LCP / INP / CLS / TTFB p75 (orchestrator cohort): <…>
- LCP / INP / CLS / TTFB p75 (legacy cohort): <…>
- Rollout ratio drift: <measured> vs <target>
- Decision: PROCEED | HOLD | ROLLBACK
- Approvers: <names>
```

---

## 6. Post-Launch Cleanup (next release after Stage 100)

- [ ] Delete `src/server/services/priceListLegacyFetcher.ts`
- [ ] Delete `src/server/services/__tests__/priceListLegacyFetcher.test.ts`
- [ ] Delete `src/server/rollout/cennikOrchestratorRollout.ts`
       and its test file; inline the happy-path decision into the page
- [ ] Remove `ORCHESTRATOR_ROLLOUT_*` env vars from Cloudflare
- [ ] Retire `npm run cennik:rollout*` scripts
- [ ] Close `PERFORMANCE_ORCHESTRATOR_ROLLOUT_PLAN.md` by marking it
      historical and link to the final incident-review doc (if any)

---

## 7. Emergency Contacts

- On-call: ALIEN Platform rotation (PagerDuty service `alien-platform`)
- Rollout captain: platform lead assigned to the ticket
- Data owner (pricing accuracy): Clinic operations lead
- Last-resort hard rollback: CTO approval required for a full deploy revert
