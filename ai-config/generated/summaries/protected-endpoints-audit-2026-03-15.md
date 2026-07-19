# Protected Endpoints Authorization Audit

Generated: 2026-03-15T17:42:05.737Z

## Scope

- Source: src/app/api/**/route.ts
- Focus: sensitive prefixes and auth markers in route handlers
- Marker policy: direct route auth helper or delegated auth-controller pattern

## Summary

- Total API route files scanned: 180
- Sensitive routes scanned: 28
- Sensitive routes with potential missing authorization markers: 0

## Potential Gaps

- No sensitive route gaps detected by marker-based scan.

## Sensitive Route Coverage

- /api/content-locations/[id]/revisions (GET, POST) [direct-auth]
- /api/content-locations/[id] (GET, PUT, DELETE) [direct-auth]
- /api/content-locations/bulk (POST) [direct-auth]
- /api/content-locations/generate-all (POST, DELETE) [direct-auth]
- /api/dashboard/analytics (GET) [direct-auth]
- /api/dashboard/revenue (GET) [direct-auth]
- /api/dashboard/seo-qa (GET, POST) [direct-auth]
- /api/dashboard/stats (GET) [direct-auth]
- /api/data (GET, POST) [direct-auth]
- /api/patients/[patientId]/bookings/[bookingId] (PATCH) [direct-auth]
- /api/patients/[patientId]/bookings (GET, POST) [direct-auth]
- /api/patients/[patientId]/communications (GET, POST) [direct-auth]
- /api/patients/[patientId] (GET, PUT, DELETE) [direct-auth]
- /api/patients/[patientId]/send-email (POST) [direct-auth]
- /api/patients/[patientId]/send-sms (POST) [direct-auth]
- /api/patients (GET, POST) [direct-auth]
- /api/price-management/[id] (PATCH) [direct-auth]
- /api/price-management/archive (POST) [direct-auth]
- /api/price-management/audit (GET) [direct-auth]
- /api/price-management/bulk-update (PATCH) [direct-auth]
- /api/price-management/delete (POST) [direct-auth]
- /api/price-management/duplicate (POST) [direct-auth]
- /api/price-management/export (GET) [direct-auth]
- /api/price-management (GET, POST) [direct-auth]
- /api/translations/[entityType]/[entityId] (GET, PUT, DELETE, PATCH) [direct-auth]
- /api/translations/auto-translate (POST) [direct-auth]
- /api/translations/batch (POST) [direct-auth]
- /api/translations/config (GET) [direct-auth]
