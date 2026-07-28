## Dependencies

### Core Runtime

| Package                       | Version      | Purpose                                      |
| ----------------------------- | ------------ | -------------------------------------------- |
| `next`                        | 16.2.1       | React framework with App Router              |
| `react`                       | 19.2.4       | UI library                                   |
| `react-dom`                   | 19.2.4       | DOM renderer                                 |
| `typescript`                  | 5.9.3        | Type system (strict mode)                    |
| `next-intl`                   | 4.8.3        | i18n and locale routing                      |
| `@tanstack/react-query`       | 5.90.20      | Server state synchronization                 |
| `zustand`                     | 5.0.11       | Client state management                      |
| `@alien-platform/platform-config` | workspace:* | Shared tenant config types & Zod schemas     |
| `@alien-platform/plugin-sdk`     | workspace:* | Plugin manifest types & lifecycle helpers    |

### Next.js Configuration

**App Router Architecture:**

- Route groups: `(marketing)`, `(admin)`
- Parallel routes: `@modal` slot for modals
- Dynamic imports with SSR control
- Server Components by default

**Key next.config.ts Settings:**

```typescript
{
    poweredByHeader: false,
    reactStrictMode: true,
    productionBrowserSourceMaps: false,
    typescript: { ignoreBuildErrors: true },
    compiler: {
        removeConsole: { exclude: ['error', 'warn'] }
    },
    modularizeImports: {
        'lucide-react': {
            transform: 'lucide-react/dist/esm/icons/{{kebabCase member}}'
        }
    }
}
```

### UI / Interaction

- `tailwindcss` v3.4.19 (dev), `framer-motion` v12.29.2, `lucide-react` v1.7.0
- 3D stack: `three` v0.183.2, `@react-three/fiber` v9.5.0
- Animation: `gsap` v3.14.2 + `@gsap/react` v2.1.2 (both devDependencies)
- Image tooling: `sharp` v0.34.5
- Drag and drop: `@dnd-kit/core` v6.3.1, `@dnd-kit/sortable` v10.0.0, `@dnd-kit/utilities` v3.2.2
- List virtualization: `@tanstack/react-virtual` v3.13.22 — windowed rendering for large lists/tables
- Charts: `recharts` v3.8.1 — used in SEO quality scoring dashboard
- Color utilities: `colord` v2.9.3, `oklch` v0.0.2
- Sanitization: `dompurify` v3.3.2
- Captcha: `@hcaptcha/react-hcaptcha` v2.0.2
- Variant utilities: `class-variance-authority` v0.7.1, `clsx` v2.1.1
- Critical CSS: `critters` v0.0.23 — used by Next.js `optimizeCss` for inline critical CSS

### Backend / Infra

- PostgreSQL: `pg` v8.18.0 + `@neondatabase/serverless` v1.0.2
- Data access/query builder: `drizzle-orm` v0.45.1 + `drizzle-kit` v0.31.9 (dev)
- Auth/validation: `jsonwebtoken` v9.0.2, `bcryptjs` v3.0.3, `@node-rs/argon2` v2.0.2, `zod` v4.3.6, `ajv` v8.18.0
- WebAuthn: `@simplewebauthn/browser` v13.2.2, `@simplewebauthn/server` v13.2.3
- Email: `nodemailer` v8.0.1
- Cloud & storage: `@aws-sdk/client-s3` v3.992.0, `@aws-sdk/lib-storage` v3.992.0
- Rate limiting: `@upstash/ratelimit` v2.0.8, `@upstash/redis` v1.37.0
- HTTP: `axios` v1.13.6
- PDF: `pdf-lib` v1.17.1
- QR codes: `qrcode` v1.5.4
- Bot detection: `botid` v1.5.11
- WebSocket: `ws` v8.19.0
- Environment: `dotenv` v17.3.1
- JSON repair: `jsonrepair` v3.14.0 — used in AI connector modules
- Payments: `stripe` v22.3.0 — billing service, invoice service, booking payments

### Observability / Telemetry

- `@cloudflare/analytics` v2.0.1, `@cloudflare/speed-insights` v2.0.0
- OpenTelemetry: `@opentelemetry/sdk-trace-base` v2.7.0, `@opentelemetry/winston-transport` v0.23.0
- `web-vitals` v5.2.0 — Core Web Vitals tracking (WebVitalsTracker, PerformanceDashboard, price list metrics)
- Custom observability: `src/lib/observability/`, `src/server/observability/` (in-house RUM + metrics)

### Dev & Tooling

- Testing: `vitest` v4.0.18, `@playwright/test` v1.58.2, `playwright` v1.58.2, `@testing-library/react` v16.3.2, `@testing-library/jest-dom` v6.9.1, `@testing-library/dom` v10.4.1, `@testing-library/user-event` v14.6.1, `jsdom` v29.0.1, `@axe-core/playwright` v4.12.1
- Coverage: `@vitest/coverage-v8` v4.0.18, `@vitest/ui` v4.0.18
- Storybook: `storybook` v10.2.3, `@chromatic-com/storybook` v5.0.0, `eslint-plugin-storybook` v10.3.3
- Lint/format: `eslint` v9.39.2, `@eslint/js` v9.39.2, `prettier` v3.4.2, `@typescript-eslint/*` v8.54.0, `eslint-plugin-react` v7.37.5, `eslint-plugin-react-hooks` v7.0.1, `eslint-plugin-react-refresh` v0.5.0, `@next/eslint-plugin-next` v16.1.6
- Build: `vite` v8.0.2, `terser` v5.46.0, `terser-webpack-plugin` v5.6.0, `lightningcss` v1.31.1, `autoprefixer` v10.4.18, `postcss` v8.4.35, `cssnano` v7.1.7
- Bundle analysis: `@next/bundle-analyzer` v16.1.6, `rollup-plugin-visualizer` v7.0.1, `size-limit` v11.2.0
- Lighthouse: `lighthouse` v12.8.2, `puppeteer` v24.42.0
- TypeScript: `typescript` v5.9.3, `tsx` v4.21.0, `ts-jest` v29.4.6
- Git hooks: `husky` v9.1.7, `lint-staged` v16.2.7, `patch-package` v8.0.1
- Misc: `concurrently` v9.2.1, `globals` v17.3.0, `yaml` v2.8.1, `@gltf-transform/cli` v4.2.1, `@cloudflare/node` v5.6.4, `@vitejs/plugin-react` v6.0.1, `vite-plugin-compression2` v2.4.0
- Type definitions: `@types/node` v25.3.1, `@types/react` v19.2.14, `@types/react-dom` v19.2.3, `@types/express` v5.0.6, `@types/nodemailer` v7.0.10, `@types/qrcode` v1.5.6, `@types/ssh2` v1.15.5, `@types/three` v0.183.1, `@types/ws` v8.18.1
- Babel (AST tooling): `@babel/generator` v7.29.0, `@babel/parser` v7.29.0, `@babel/traverse` v7.29.0, `@babel/types` v7.29.0
- React Query DevTools: `@tanstack/react-query-devtools` v5.91.3

### Additional Runtime Dependencies

- Form handling: `react-hook-form` v7.71.2 + `@hookform/resolvers` v5.2.2
- Internationalization (client-side): `i18next` v25.8.0 + `react-i18next` v16.5.4 + `i18next-browser-languagedetector` v8.2.0
- Terminal UI: `@xterm/xterm` v6.0.0 + `@xterm/addon-fit` v0.11.0 + `@xterm/addon-web-links` v0.12.0
- SSH operations: `node-ssh` v13.2.1 + `ssh2` v1.17.0
- Express (legacy routes): `express` v5.2.1

### Workspace Packages

| Package                       | Location                  | Dependencies |
| ----------------------------- | ------------------------- | ------------ |
| `@alien-platform/platform-config` | `packages/platform-config/` | `zod` v4.3.6 |
| `@alien-platform/plugin-sdk`     | `packages/plugin-sdk/`     | `zod` v4.3.6 |

### Notes / Watchlist

- Heavy runtime deps: 3D stack, OpenTelemetry, AWS SDK - keep lazy-loading and code-splitting in mind.
- Dev tooling includes Storybook, Playwright, Puppeteer, and Lighthouse which increase CI surface; scope jobs to changed files where possible.
- React 19 is the current runtime version; ensure all UI libraries are compatible.
- `@react-three/fiber` is at v9.5.0 (stable). `three` at v0.183.2. `@react-three/drei` and `@react-three/postprocessing` have been removed.
- Express is used only for legacy raw SQL routes - prefer Next.js route handlers for new APIs.
- Sharp v0.34.5 requires Node.js 18+ for AVIF/HEIF support.
- Stripe (`stripe` v22.3.0) is actively used for billing, invoices, and booking payments.
- Argon2 (`@node-rs/argon2`) used for password hashing alongside bcrypt.
- GSAP added for advanced animations alongside Framer Motion.
- `@sentry/nextjs`, `posthog-js`, and `mixpanel-browser` have been removed from dependencies. Observability is now handled via OpenTelemetry, Cloudflare Analytics, and in-house RUM.
- `class-variance-authority` (CVA) used in design system for GlassPanel and Button variants.
- `critters` v0.0.23 provides critical CSS inlining via Next.js `optimizeCss`.
- 64 runtime dependencies + 67 dev dependencies (131 total).
- 367 API route files in `src/app/api/`.
