# Production Crash Debugging

## 1) Capture the reference ID
When a client render crash occurs, users see:

`Something went wrong. Reference ID: <referenceId>`

Copy that `referenceId`.

## 2) Find logs by requestId/referenceId
All logs are JSON. Search production logs for either:

- `"referenceId":"<referenceId>"`
- `"requestId":"<requestId>"`

Every log entry contains:

- `timestamp`
- `level`
- `message`
- `environment`
- `route`
- `requestId`
- `stack`
- `appVersion`
- `gitCommit`

## 3) Classify failure origin quickly
Use `message` to classify crash type:

- `Client runtime crash` → browser runtime
- `Client unhandled rejection` → browser promise rejection
- `React render crash` → client React tree
- `SSR render crash` → server-side rendering
- `API handler crash` → App Router API route

## 4) Map to exact source line
Use stack frames with source maps enabled (`productionBrowserSourceMaps: true`) to resolve original file/line in production build.

## 5) Confirm affected build
Use `appVersion` + `gitCommit` from the same log event to identify the deployed build that introduced the crash.

## 6) Fix and verify fast
1. Reproduce using route + requestId context.
2. Patch the code at the stack line.
3. Redeploy.
4. Confirm new logs no longer emit the same `message`/stack for that route.
