# WAF Defense-in-Depth Roadmap (Healthcare)

## Objective

Close the application-layer security gap by combining cloud-native managed WAF with in-app compensating controls for healthcare APIs, PHI handling, and auditability.

## Implemented In-App Controls (Current Repo)

- Middleware-integrated WAF engine (`src/server/security/waf.ts`) with three modes: `off`, `monitor`, `enforce`.
- Managed signature detection for OWASP Top 10 vectors:
    - SQL injection pattern matching
    - XSS payload matching
    - LFI/RFI and traversal probes
- Healthcare-aware custom signatures:
    - MRN leakage patterns
    - ICD-10 token detection
    - HL7 FHIR abuse indicators (`$everything`, wildcard include/revinclude, abusive `_count`)
- Anomaly scoring and thresholding (`WAF_ANOMALY_THRESHOLD`) with structured match reporting.
- Bot management hooks:
    - heuristic bot detection
    - JS/CAPTCHA challenge requirement for sensitive endpoints
    - optional challenge bypass headers/cookies for trusted integrations
- Sliding-window endpoint limits for EHR-adjacent APIs (`/api/patients`, `/api/bookings`, `/api/payments`, dossier routes).
- Geo-blocking for non-essential regions with explicit allow-list (`WAF_ALLOWED_COUNTRIES`).
- Virtual patching support via emergency regex injection (`WAF_VIRTUAL_PATCH_REGEX`).
- **Slowloris attack detection**: Identifies malicious clients by analyzing incomplete HTTP headers and connection delays.
- **HTTP flood protection**: Implements burst and sustained rate-limiting rules for API and path-level traffic.
- Security audit logging (request + response headers) tied to `x-request-id` for SIEM ingestion.
- Upload hardening against LFI/RFI filename abuse in `src/server/services/imageUploadProcessing.ts`.

## Cloud-Native WAF Target State

Deploy one provider as primary perimeter WAF in front of Cloudflare:

1. Cloudflare Enterprise + Bot Management (preferred)
2. AWS WAF + Shield Advanced + managed Bot Control
3. Akamai Prolexic/App & API Protector

Required provider configuration:

- OWASP managed rules enabled in block mode.
- SQLi/XSS sensitivity raised for `/api/**` and admin routes.
- Layer 7 DDoS automatic signatures + adaptive rate limiting.
- Country allow/block policy aligned with `WAF_ALLOWED_COUNTRIES`.
- JS challenge and CAPTCHA workflows mapped to healthcare provider traffic profiles.
- Emergency virtual patch runbook for zero-day protection.

## HIPAA-Oriented Logging & SIEM

- Use Cloudflare Log Drains (or provider-native WAF logs) into SIEM (Splunk/Elastic/Sentinel/Datadog).
- Parse `WAF evaluation result` and `Security audit trail` events.
- Alert on:
    - blocked SQLi/XSS/LFI attempts
    - repeated bot-challenge failures
    - anomalous PHI patterns in URLs/headers
    - cross-region geo-block spikes
    - burst traffic to EHR routes
- Keep logs immutable and retention-aligned to HIPAA/SOC2 policy.

## Phased Deployment

### Phase 0 — Preparation (1-2 days)

- Set environment variables from `.env.example` in preview + production.
- Validate request-id propagation and SIEM parsing.
- Identify legacy medical equipment IPs/UAs needing exceptions.

### Phase 1 — Monitor-Only Baseline (7-14 days)

- `WAF_MODE=monitor`.
- Keep all decisions non-blocking while collecting score distributions.
- Build allowlists for trusted integrations and legacy devices.
- Tune anomaly threshold and endpoint limits using real traffic.

### Phase 2 — Progressive Enforcement (7 days)

- Keep global mode monitor.
- Enable cloud-native WAF block mode for high-confidence managed rules (SQLi/XSS/LFI/RFI).
- Enable in-app enforce only for endpoint rate limiting on non-critical APIs.
- Roll out bot challenge to one sensitive route group at a time.

### Phase 3 — Full Enforcement (after signoff)

- `WAF_MODE=enforce`.
- Enforce anomaly threshold and critical categories (virtual patch/session hijack/LFI-RFI).
- Enforce geo-blocking for non-essential international traffic.
- Keep explicit exception rules for approved legacy medical equipment.

### Phase 4 — Continuous Hardening (ongoing)

- Weekly false-positive review and rule tuning.
- Monthly red-team replay against OWASP + FHIR abuse test payloads.
- Emergency patch workflow: update `WAF_VIRTUAL_PATCH_REGEX`, deploy, verify SIEM alerts.

## Legacy Medical Equipment Exception Strategy

- Maintain narrowly scoped allowlists by IP range + route + method.
- Time-box exceptions with owner, expiry, and risk acceptance ticket.
- Track all exception hits in SIEM dashboards.

## Operational Notes

- Middleware inspection is header/path/query-centric by design; deep body inspection for all routes should be added incrementally at high-risk API handlers to minimize latency and false positives.
- Keep `WAF_MODE=monitor` in new environments until baseline traffic and provider-specific managed rule telemetry stabilize.
