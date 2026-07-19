# Analytics Route-Decoupling Validation Framework

## Scope

This framework validates Phase 3 and Phase 4 analytics changes:

- Route-scoped analytics bootstrap (marketing + booking only)
- /cennik advanced-vendor lazy loading after verified interaction
- Optional Partytown worker experiment behind feature flags

## Feature Flags

- `NEXT_PUBLIC_ENABLE_ANALYTICS_PARTYTOWN_EXPERIMENT`:
    - `false` (default): main-thread analytics only
    - `true`: enables A/B assignment for worker experiment
- `NEXT_PUBLIC_ANALYTICS_PARTYTOWN_TRAFFIC_SPLIT`:
    - integer 0-100, defaults to `0`
    - percent of users assigned to `worker` variant

## Route Coverage Matrix

- `marketing` group:
    - expected analytics bootstrap: enabled
    - expected QA event routeGroup: `marketing`
- `booking` route:
    - expected analytics bootstrap: enabled
    - expected QA event routeGroup: `booking`
- non-business locale routes:
    - analytics bootstrap should not mount

## QA Checkpoints Emitted

All checkpoints are sent as:

- observability event: `analytics_qa_checkpoint`
- visits eventType: `analytics_qa_checkpoint`

Tracked stages:

- `experiment_assignment` (provider=`partytown`)
- `slim_init_complete` (provider=`posthog`)
- `awaiting_verified_interaction` (provider=`posthog`, cennik only)
- `verified_interaction` (provider=`posthog`, cennik only)
- `advanced_init_cennik_interaction` (provider=`posthog`, cennik only)
- `advanced_init_explicit` (provider=`posthog`, explicit event path)
- `vendor_init` (provider=`hotjar` | `mixpanel` | `contentsquare`)

## Acceptance Criteria

### Phase 3

1. Analytics bootstrap is not initialized from locale-global layout.
2. Marketing and booking routes initialize analytics only after consent gates pass.
3. On `/cennik`, advanced/full vendor loading does not occur before a trusted user interaction.
4. Initial PostHog bootstrap uses slim path and remains non-blocking.

### Phase 4 (Experimental)

1. Worker experiment is disabled by default.
2. Enabling the experiment requires explicit feature flags.
3. Variant assignment is sticky per user session storage key.
4. Event fidelity check:
    - Compare `page_view`, `consultation_request`, and `analytics_qa_checkpoint` counts
    - Worker variant drift must stay within ±3% of control for key events

## Operational Queries

Use the analytics pipeline to compare:

- Main-thread vs worker-experiment event volume
- Cennik interaction-to-advanced-init conversion rate
- Vendor init timing and long-task correlation by routeGroup

## Rollback Rules

Immediate rollback (set `NEXT_PUBLIC_ENABLE_ANALYTICS_PARTYTOWN_EXPERIMENT=false`) if any of these occur:

- Key event loss > 3% vs control for 2 consecutive hourly windows
- Session continuity drops (missing visitor/session IDs) in worker variant
- Conversion event mismatch for booking or cennik consultation flows

## QA Execution Checklist

1. `npm run typecheck`
2. `npm run lint`
3. `npm run build`
4. Manual validation:
    - `/pl/cennik`: verify advanced init after trusted click/keydown only
    - `/pl/booking`: verify routeGroup is `booking`
    - non-business locale route: ensure no analytics bootstrap checkpoint emitted
    - enable experiment flags in staging and compare control vs worker telemetry
