# Unified Performance Observability

## Purpose

This document defines a production-safe, repo-native implementation plan for unified performance observability across:

- Web Vitals and navigation timing
- React render behavior and commit cost
- GPU and Three.js frame health
- Backend traces and query latency

The canonical data contract is [observability/schemas/unified-telemetry-event.schema.json](../../observability/schemas/unified-telemetry-event.schema.json). The correlation backbone is `trace_id` carried from the browser to backend spans and echoed on all derived metric events.

## Existing Reuse Points

Keep and extend these files instead of replacing them:

- [src/components/performance/WebVitalsMonitor.tsx](../../src/components/performance/WebVitalsMonitor.tsx): current lightweight vitals capture
- [src/instrumentation-client.ts](../../src/instrumentation-client.ts): current client Sentry bootstrap and enrichment hook
- [src/instrumentation.ts](../../src/instrumentation.ts): runtime bootstrap for server and edge instrumentation
- [src/instrumentation.node.ts](../../src/instrumentation.node.ts): current Node OpenTelemetry entry point that needs production exporter wiring
- [src/app/api/visits/route.ts](../../src/app/api/visits/route.ts): existing ingestion/auth/rate-limit pattern
- [src/lib/performance/telemetry.ts](../../src/lib/performance/telemetry.ts): current session and dropped-frame model
- [src/lib/performance/luxuryRum.ts](../../src/lib/performance/luxuryRum.ts): current FPS and luxury score stream
- [src/app/components/AnalyticsTracker.tsx](../../src/app/components/AnalyticsTracker.tsx): current beacon-based client delivery path
- [src/server/observability/latency-profiler.ts](../../src/server/observability/latency-profiler.ts): existing backend latency helper for phased timing

## Section 1: Objectives And Success Criteria

### Single Source Of Truth

Use a normalized event contract named `unified_telemetry_event` version `1.0.0` for all client metrics, GPU snapshots, React profiler records, backend spans, and baseline snapshots.

### Deterministic Correlation

Use these keys everywhere:

- `trace_id`: primary correlation key across all layers
- `span_id`: event or span-local correlation key
- `parent_span_id`: relationship to navigation, API, render, or GPU aggregation parent
- `session_id`: stable client session grouping
- `navigation_id`: one identifier per page load or soft navigation
- `baseline_run_id`: identifier for before and after test runs

### Reproducible Before And After Comparisons

The baseline workflow must emit stable JSON artifacts using:

- fixed route list or flow file
- fixed device emulation
- seeded or fixture-backed data
- disabled random experiments and feature flags
- fixed network mode and browser channel

The provided CLI is [scripts/perf/capture-baseline.mjs](../../scripts/perf/capture-baseline.mjs). Comparison is [scripts/perf/compare-baseline.mjs](../../scripts/perf/compare-baseline.mjs).

### Production Safety

Default budgets:

- client CPU overhead: less than 2 percent on median page load
- client memory overhead: less than 5 MB on median page load
- added network telemetry volume: less than 25 KB per sampled navigation
- React profiler and GPU fine-grained instrumentation: disabled in production by default

### Dashboard Outcome

The unified dashboard must answer these questions within one drill-down:

1. Did the user experience degrade on a route?
2. Was the regression caused by main-thread blocking, React commit cost, GPU load, or backend latency?
3. Which trace, span, component, or scene explains the change?

## Section 2: Metrics, Data Model, And Measurement Rules

### 2.1 Web Vitals And Frontend Metrics

Capture:

- `LCP`, `INP`, `CLS`, `TTFB`, `FCP`
- route path and route name
- `device_type`: `mobile`, `tablet`, `desktop`
- `connection_type`: `slow-2g`, `2g`, `3g`, `4g`, `5g`, `wifi`, `ethernet`, `unknown`
- `navigation_type`: `hard`, `soft`, `back_forward`, `prerender`
- `timestamp_unix_ms`
- `performance_time_origin_ms`
- `metric_value_ms` or `metric_value_score`

Rules:

- Use field data from `PerformanceObserver` in production.
- Use synthetic data from baseline CLI and Lighthouse for release gating.
- Emit one event per metric plus one navigation summary event.
- Record both hard load and client-side navigation when available.

### 2.2 React Performance Instrumentation

Development only:

- `why-did-you-render` for avoidable re-renders
- React `Profiler` around high-risk shells and 3D surfaces

Production safe:

- sample only commit summaries for selected components when `NEXT_PUBLIC_OBS_REACT_PROFILER=1`
- do not ship prop-diff payloads in production

Capture fields:

- `component_name`
- `phase`: `mount` or `update`
- `actual_duration_ms`
- `base_duration_ms`
- `start_time_ms`
- `commit_time_ms`
- `render_count`
- `cause_tags`: `state`, `props`, `context`, `parent`

### 2.3 GPU And Three.js Metrics

Only enable for routes or components that mount WebGL.

Capture:

- `fps_avg`
- `fps_p05`
- `frame_time_p95_ms`
- `draw_calls_avg`
- `triangles_avg`
- `texture_count_avg`
- `gpu_memory_mb` when available
- `scene_id`
- `camera_mode`
- `quality_mode` from [src/lib/performance/PerformanceOrchestrator.ts](../../src/lib/performance/PerformanceOrchestrator.ts)

Rules:

- collect rolling-window aggregates every 5 seconds, not every frame
- keep raw per-frame data in dev only
- do not double-count CPU render cost; CPU commit spans and GPU window metrics must be distinct event types

Recommended implementation:

- use `@react-three/perf` in dev and controlled beta cohorts
- fall back to current FPS feed from [src/lib/performance/luxuryRum.ts](../../src/lib/performance/luxuryRum.ts)

### 2.4 Distributed Tracing

Use standard W3C trace context:

- `traceparent`
- `baggage`

Frontend:

- create a navigation span per page load and soft route transition
- add child spans for data fetch, React commit summaries, and GPU aggregation windows

Backend:

- propagate incoming trace context through route handlers, service calls, repository calls, and outbound HTTP
- name spans consistently:
    - `web.navigation <route_name>`
    - `react.commit <component_name>`
    - `gpu.window <scene_id>`
    - `http.server <method> <route_pattern>`
    - `service <service_name>.<method>`
    - `db.query <operation> <entity>`

Sampling defaults:

- development: traces 0.1, React profiler on, GPU detail on for local only
- production: traces 0.2 on priority routes, 0.05 elsewhere, adaptive boost during incidents
- error or budget breach: force trace sample to 1.0 for impacted sessions for 30 minutes

### 2.5 Baseline Capture System

The baseline workflow is intentionally external to runtime instrumentation.

Inputs:

- `baseUrl`
- route list or flow file
- device preset
- iteration count
- optional commit SHA and release tag

Outputs:

- baseline JSON report
- per-route metric medians
- raw iteration snapshots
- regression comparison JSON when paired with a previous baseline

### 2.6 Correlation Layer

Correlation rules:

1. Web Vitals events inherit the active navigation `trace_id`.
2. React commit events use the same `trace_id` and `navigation_id`; parent span is the navigation or data-fetch span.
3. Backend spans continue the request `traceparent` and emit `route_name`, `endpoint_name`, `query_type`, and `db.entity`.
4. GPU window metrics use the same `trace_id` and attach `scene_id`, `quality_mode`, and `frame_window_id`.
5. Dashboard links pivot on `trace_id` first, then `navigation_id`, then `session_id`.

## Section 3: Architecture, Integrations, And Data Flow

## 3.1 Client-Side Instrumentation

Recommended path:

1. Extend [src/instrumentation-client.ts](../../src/instrumentation-client.ts) to create a client trace context helper.
2. Refactor [src/components/performance/WebVitalsMonitor.tsx](../../src/components/performance/WebVitalsMonitor.tsx) to emit to a unified reporter instead of directly to ad hoc endpoints.
3. Continue using `navigator.sendBeacon` for unload-safe delivery.
4. Use the device and network context already available in [src/app/components/AnalyticsTracker.tsx](../../src/app/components/AnalyticsTracker.tsx) and [src/lib/performance/PerformanceContext.tsx](../../src/lib/performance/PerformanceContext.tsx).

Recommended client module layout:

```text
src/lib/observability/
  client-context.ts
  reporter.ts
  web-vitals.ts
  react-profiler.tsx
  gpu-metrics.ts
  trace-context.ts
```

Representative client reporter:

```ts
type UnifiedEvent = {
    schemaVersion: '1.0.0';
    eventType: string;
    trace: { traceId: string; spanId?: string; parentSpanId?: string };
    context: {
        routeName: string;
        routePath: string;
        deviceType: 'mobile' | 'tablet' | 'desktop';
        connectionType: string;
        navigationId: string;
        sessionId: string;
        environment: 'development' | 'staging' | 'production';
    };
    measurements: Record<string, number | string | boolean | null>;
    timestampUnixMs: number;
};

export function reportUnifiedEvent(event: UnifiedEvent, endpoint = '/api/telemetry/ingest') {
    const payload = JSON.stringify(event);

    if (typeof navigator !== 'undefined' && typeof navigator.sendBeacon === 'function') {
        const blob = new Blob([payload], { type: 'application/json' });
        navigator.sendBeacon(endpoint, blob);
        return;
    }

    void fetch(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: payload,
        keepalive: true,
    });
}
```

Route tagging guidance:

- use route pattern, not raw full URL
- strip locale from grouping key but keep locale as a separate attribute
- suppress query strings on sensitive flows

### 3.2 Backend Tracing And Metrics

Refactor [src/instrumentation.node.ts](../../src/instrumentation.node.ts) away from console export and debug-only behavior. The current file is useful as a scratchpad but not production-safe.

Recommended backend defaults:

- OTLP HTTP exporter to Tempo, Honeycomb, or Sentry relay
- resource attributes:
    - `service.name=alien-web`
    - `service.namespace=frontend-backend`
    - `deployment.environment`
    - `service.version`
- span processors:
    - batch processor in production
    - simple processor only in local debug

Representative Node bootstrap:

```ts
import { NodeSDK } from '@opentelemetry/sdk-node';
import { OTLPTraceExporter } from '@opentelemetry/exporter-trace-otlp-http';
import { getNodeAutoInstrumentations } from '@opentelemetry/auto-instrumentations-node';
import { resourceFromAttributes } from '@opentelemetry/resources';

const sdk = new NodeSDK({
    resource: resourceFromAttributes({
        'service.name': process.env.OTEL_SERVICE_NAME ?? 'alien-web',
        'service.version': process.env.NEXT_PUBLIC_APP_VERSION ?? 'dev',
        'deployment.environment': process.env.NODE_ENV ?? 'development',
    }),
    traceExporter: new OTLPTraceExporter({
        url: process.env.OTEL_EXPORTER_OTLP_TRACES_ENDPOINT,
        headers: process.env.OTEL_EXPORTER_OTLP_HEADERS,
    }),
    instrumentations: [getNodeAutoInstrumentations()],
});
```

Repository-layer spans should be named by operation and entity. Example:

```ts
const span = tracer.startSpan('db.query select procedure');
span.setAttributes({
    'db.system': 'postgresql',
    'db.operation': 'select',
    'db.entity': 'procedures',
    'app.query.type': 'read',
});
```

### 3.3 GPU And Rendering Layer Integration

Use the existing `luxuryRum` rolling-window model for production-safe FPS. Add optional detailed GPU metrics for scenes that justify it.

Production-safe GPU pipeline:

1. scene mounts create `gpu.window <scene_id>` aggregation span
2. FPS, draw calls, and scene complexity aggregate into 5-second windows
3. window summary posts as one `gpu_frame` event
4. navigation summary links to the most recent GPU window via `parent_span_id`

Example hook shape:

```ts
type GpuWindowSummary = {
    sceneId: string;
    fpsAvg: number;
    frameTimeP95Ms: number;
    drawCallsAvg: number;
    trianglesAvg: number;
    qualityMode: string;
};
```

### 3.4 Data Schema And Storage

Canonical schema: [observability/schemas/unified-telemetry-event.schema.json](../../observability/schemas/unified-telemetry-event.schema.json)

Recommended storage split:

- traces: Grafana Tempo or Sentry Performance
- high-volume events: ClickHouse
- rollups and alert metrics: Prometheus or Grafana Mimir

Retention defaults:

- raw client events: 14 days
- aggregated per-route hourly rollups: 90 days
- baseline artifacts: 180 days or one release cycle minimum
- traces: 14 to 30 days depending on cost envelope

### 3.5 Deployment And Safety Constraints

Environment variables:

```bash
NEXT_PUBLIC_OBS_ENABLED=1
NEXT_PUBLIC_OBS_SAMPLE_RATE=0.2
NEXT_PUBLIC_OBS_REACT_PROFILER=0
NEXT_PUBLIC_OBS_GPU_DETAIL=0
NEXT_PUBLIC_OBS_SENSITIVE_ROUTE_MASK=1
OTEL_SERVICE_NAME=alien-web
OTEL_EXPORTER_OTLP_TRACES_ENDPOINT=https://tempo.example.com/v1/traces
OTEL_EXPORTER_OTLP_HEADERS=Authorization=Bearer <token>
OBS_INGEST_RATE_LIMIT_PER_MINUTE=120
OBS_INCIDENT_TRACE_BOOST_MINUTES=30
```

Safety rules:

- route allowlist for detailed tracing
- feature flag to disable per-route telemetry immediately
- mask admin, auth, consultation, and medical detail query strings
- keep payload size under 8 KB for beacon events when possible

## Section 4: Deliverables And Artifacts

### 4.1 Frontend And Backend Config

Use the current entry points:

- client: [src/instrumentation-client.ts](../../src/instrumentation-client.ts)
- server: [src/instrumentation.ts](../../src/instrumentation.ts)
- node otel: [src/instrumentation.node.ts](../../src/instrumentation.node.ts)

Implementation plan:

1. replace console-only exporter in Node instrumentation with OTLP
2. add trace context helper to client bootstrap
3. consolidate Web Vitals, long-task summary, session score, and GPU windows through a single ingestion endpoint
4. mirror key high-value traces into Sentry for incident triage

### 4.2 Instrumentation Snippets

#### Web Vitals Hook

```ts
import { usePathname } from 'next/navigation';

export function useUnifiedWebVitalsReporter() {
    const pathname = usePathname();

    return (metric: { name: string; value: number; rating: string }) => {
        const trace = getActiveTraceContext();
        reportUnifiedEvent({
            schemaVersion: '1.0.0',
            eventType: 'web_vital',
            trace,
            context: buildClientContext(pathname),
            measurements: {
                metric_name: metric.name,
                metric_value: metric.value,
                rating: metric.rating,
            },
            timestampUnixMs: Date.now(),
        });
    };
}
```

#### Dev-Only Why Did You Render

```ts
if (process.env.NODE_ENV === 'development' && process.env.NEXT_PUBLIC_OBS_REACT_PROFILER === '1') {
    const wdyr = await import('@welldone-software/why-did-you-render');
    wdyr.default(React, {
        trackAllPureComponents: false,
        include: [/Hero/, /PremiumBackground/, /Consultation/],
        logOnDifferentValues: true,
    });
}
```

#### React Profiler Wrapper

```tsx
import { Profiler, type ReactNode } from 'react';

export function ObservedProfiler({ id, children }: { id: string; children: ReactNode }) {
    if (process.env.NEXT_PUBLIC_OBS_REACT_PROFILER !== '1') return children;

    return (
        <Profiler
            id={id}
            onRender={(
                componentName,
                phase,
                actualDuration,
                baseDuration,
                startTime,
                commitTime
            ) => {
                reportUnifiedEvent({
                    schemaVersion: '1.0.0',
                    eventType: 'react_commit',
                    trace: getActiveTraceContext(),
                    context: buildClientContext(window.location.pathname),
                    measurements: {
                        component_name: componentName,
                        phase,
                        actual_duration_ms: actualDuration,
                        base_duration_ms: baseDuration,
                        start_time_ms: startTime,
                        commit_time_ms: commitTime,
                    },
                    timestampUnixMs: Date.now(),
                });
            }}
        >
            {children}
        </Profiler>
    );
}
```

#### GPU Window Aggregation

```ts
export function flushGpuWindow(summary: GpuWindowSummary) {
    reportUnifiedEvent({
        schemaVersion: '1.0.0',
        eventType: 'gpu_frame',
        trace: getActiveTraceContext(),
        context: buildClientContext(window.location.pathname),
        measurements: {
            scene_id: summary.sceneId,
            fps_avg: summary.fpsAvg,
            frame_time_p95_ms: summary.frameTimeP95Ms,
            draw_calls_avg: summary.drawCallsAvg,
            triangles_avg: summary.trianglesAvg,
            quality_mode: summary.qualityMode,
        },
        timestampUnixMs: Date.now(),
    });
}
```

### 4.3 Baseline Capture Script

Use [scripts/perf/capture-baseline.mjs](../../scripts/perf/capture-baseline.mjs).

Run examples:

```bash
npm run perf:capture-baseline -- --base-url http://127.0.0.1:3000 --routes /,/services,/contact --iterations 3
npm run perf:capture-baseline -- --base-url http://127.0.0.1:3000 --flow-file ./observability/example-flow.json --device mobile
npm run perf:compare-baseline -- --baseline .baseline-snapshots/before.json --current .baseline-snapshots/after.json
```

Output format:

```json
{
    "schemaVersion": "1.0.0",
    "baselineRunId": "baseline-2026-04-07T12-00-00-000Z",
    "baseUrl": "http://127.0.0.1:3000",
    "devicePreset": "desktop",
    "routes": [
        {
            "route": "/",
            "aggregate": {
                "LCP": { "median": 1420.2, "p75": 1510.4 },
                "INP": { "median": 86.1, "p75": 91.7 }
            }
        }
    ]
}
```

### 4.4 Metric Schema Definition

Machine-readable schema: [observability/schemas/unified-telemetry-event.schema.json](../../observability/schemas/unified-telemetry-event.schema.json)

Versioning rules:

- additive field changes: patch version
- semantic meaning change: minor version
- incompatible contract change: major version and dual-write for one release

### 4.5 Dashboard Recommendations

Grafana dashboard template: [observability/dashboards/grafana-unified-performance-overview.json](../../observability/dashboards/grafana-unified-performance-overview.json)

Recommended layout:

1. route health row: `LCP p75`, `INP p75`, `CLS p75`, `TTFB p75`
2. React row: `commit duration p95`, `re-render hot components`, `slow update count`
3. GPU row: `FPS median`, `frame time p95`, `draw calls avg`, `quality mode transitions`
4. backend row: `server latency p95`, `db query latency p95`, `error rate`, `sample traces`
5. baseline row: `before vs after delta`, `regression count`, `budget pass rate`

### 4.6 Validation And QA Checklist

Automated validation:

- schema validation for ingested events
- unit tests for route masking and device tagging
- smoke tests that a client beacon includes `trace_id`
- OpenTelemetry exporter health check at startup
- baseline compare gate fails when key route medians regress more than threshold

Manual QA:

1. load a target route and confirm a navigation trace exists
2. confirm the matching `trace_id` appears on Web Vitals events
3. trigger a backend request and confirm child spans continue the same trace
4. mount a Three.js scene and confirm a `gpu_frame` window event references the same trace
5. compare two baseline JSON files and confirm deltas match dashboard view

Acceptance thresholds:

- trace continuity rate: at least 95 percent on sampled sessions
- ingestion error rate: less than 0.5 percent
- client overhead within stated CPU and memory budgets
- baseline variance across three identical runs: less than 10 percent on median LCP and INP

Rollback plan:

1. disable `NEXT_PUBLIC_OBS_ENABLED`
2. disable OTLP exporter envs
3. fall back to current Sentry-only tracing
4. keep dashboard intact but mark data source degraded

## Section 5: Implementation Details And Best Practices

### 5.1 Naming Conventions

- `route_name`: locale-neutral route pattern, example `services` or `consultation`
- `route_path`: actual path, masked on sensitive routes
- `component_name`: PascalCase React component name
- `scene_id`: stable scene key, example `premium-background`
- `endpoint_name`: route handler pattern, example `POST /api/visits`

### 5.2 Sampling Strategy

Recommended defaults:

| Environment        | Navigation Traces                         | Web Vitals | React Profiler | GPU Detail | Notes                       |
| ------------------ | ----------------------------------------- | ---------- | -------------- | ---------- | --------------------------- |
| Local development  | 10%                                       | 100%       | opt-in         | opt-in     | verbose troubleshooting     |
| Staging            | 25%                                       | 100%       | 10%            | 10%        | validate release candidates |
| Production default | 5% low-priority, 20% high-priority routes | 100%       | off            | off        | low overhead                |
| Incident mode      | 100% targeted cohort                      | 100%       | 25%            | 25%        | temporary boost only        |

### 5.3 Privacy And Data Minimization

- never send full query strings on auth, admin, consultation, patient-content, or checkout-like flows
- hash or omit visitor identifiers when not required
- do not log free-form user input
- keep `sendDefaultPii=false` on server Sentry
- apply the same redaction strategy as [src/lib/sanitizeSensitiveData.ts](../../src/lib/sanitizeSensitiveData.ts)

### 5.4 Performance Overhead Budget

Budgets:

- client main-thread overhead: less than 20 ms per sampled navigation
- beacon payload size: less than 8 KB target, 25 KB hard ceiling
- React profiler memory: less than 2 MB additional memory when enabled
- GPU metric collection: less than 1 ms per frame in dev, aggregated windows only in production

Verification steps:

1. compare route medians with observability off and on
2. compare JS heap after hydration
3. inspect bundle delta for new instrumentation modules
4. confirm no additional CLS is introduced by telemetry code

### 5.5 Reproducibility And Versioning

- version baseline files by commit SHA and release tag
- store schema version in every event and baseline artifact
- keep a short `observability/CHANGELOG.md` once the system is live
- dual-write old and new schema for one release during breaking changes

## Section 6: Acceptance Criteria And Deliverable Review

The implementation is accepted when:

1. dashboard drill-down from `LCP` to trace to backend query works on sampled sessions
2. baseline CLI yields deterministic JSON under fixed conditions
3. production sampling stays within the defined CPU, memory, and network overhead budgets
4. filters exist for route, device type, connection type, and environment
5. rollback toggles are documented and tested

## Section 7: Scope Clarifications And Assumptions

- target stack is Next.js and React, with optional Three.js
- full end-to-end trace continuity is required for high-priority routes
- not all production-safe deployments need GPU fine detail; it remains optional and cohort-gated
- Sentry remains valuable for incident triage, but normalized telemetry schema and OTLP traces are the long-term source of truth

## Section 8: Recommended Repository Layout

```text
ai-docs/observability/
  unified-performance-observability.md
observability/
  dashboards/
    grafana-unified-performance-overview.json
  schemas/
    unified-telemetry-event.schema.json
scripts/perf/
  capture-baseline.mjs
  compare-baseline.mjs
src/lib/observability/
  client-context.ts
  gpu-metrics.ts
  react-profiler.tsx
  reporter.ts
  trace-context.ts
  web-vitals.ts
src/app/api/telemetry/ingest/
  route.ts
```

## Recommended Rollout Order

1. wire backend OTLP exporter
2. add unified ingestion endpoint using [src/app/api/visits/route.ts](../../src/app/api/visits/route.ts) patterns
3. migrate Web Vitals beaconing to the unified reporter
4. add baseline capture to CI
5. enable React and GPU detail on selected staging routes
6. publish Grafana dashboard and on-call runbook

**Phase Status:** 4 Optimize / 5 Validate-ready
**Optimizations Made:** Reused existing Web Vitals, Sentry, performance context, and luxury RUM layers instead of adding a second runtime; chose aggregation windows for GPU data; defined low-overhead sampling defaults.
**Compliance Check:** PII masking required on sensitive routes and query strings; accessibility impact is N/A for documentation and tooling.
**Agents Used:** Explore
