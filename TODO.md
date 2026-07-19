# JS Bundle Optimization — ALIEN

## Status: ✅ COMPLETE

---

## Steps

- [x]   1. Create `src/lib/generatePageMetadata.ts` — shared Metadata builder (hreflang, OG, Twitter, geo, medical)
- [x]   2. Update `next.config.ts` — disable source maps in prod, expand serverExternalPackages, expand optimizePackageImports
- [x]   3. `src/app/[locale]/admin/page.tsx` — dynamic import AdminDashboard with `ssr: false`
- [x]   4. `src/app/[locale]/(marketing)/layout.tsx` — remove `'use client'`, async server component, `getTranslations('a11y')`
- [x]   5. `src/app/[locale]/(marketing)/page.tsx` — remove `'use client'`, add `generateMetadata()`, JSON-LD scripts
- [x]   6. `src/app/[locale]/(marketing)/zabiegi/page.tsx` — server component + `generateMetadata()`
- [x]   7. `src/app/[locale]/(marketing)/kontakt/page.tsx` — server component + `generateMetadata()`
- [x]   8. `src/app/[locale]/(marketing)/galeria/page.tsx` — server component + `generateMetadata()`, dynamic import Gallery3D
- [x]   9. `src/app/[locale]/(marketing)/cennik/page.tsx` — server component + `generateMetadata()`
- [x]   10. `src/app/[locale]/(marketing)/nasze-centrum/page.tsx` — server component + `generateMetadata()`
- [x]   11. `src/app/[locale]/(marketing)/dla-pacjentow/page.tsx` — server component + `generateMetadata()`
- [x]   12. `src/app/[locale]/(marketing)/rezerwacja/page.tsx` — server component + `generateMetadata()` (deprecated/removed)
- [x]   13. `src/app/[locale]/(marketing)/konsultacja/page.tsx` — remove unnecessary `'use client'`
- [x]   14. `src/app/[locale]/(marketing)/aktualnosci/_client.tsx` — extracted client component (full page logic)
- [x]   15. `src/app/[locale]/(marketing)/aktualnosci/page.tsx` — thin server wrapper + `generateMetadata()`
- [x]   16. `src/app/[locale]/(marketing)/zespol/_client.tsx` — extracted client component (full page logic)
- [x]   17. `src/app/[locale]/(marketing)/zespol/page.tsx` — thin server wrapper + `generateMetadata()` + JSON-LD
- [x]   18. `src/app/providers/index.tsx` — remove `HelmetProvider` + `react-helmet-async` import

---

## Summary of Changes

### Bundle Reduction

- `react-helmet-async` removed from client bundle (HelmetProvider eliminated)
- AdminDashboard now lazy-loaded with `ssr: false` — entire admin chunk excluded from initial load
- Gallery3D dynamically imported on galeria page
- Production source maps disabled (`productionBrowserSourceMaps: false`)

### Server Components

- Marketing layout converted to async server component
- 9 marketing pages converted from `'use client'` to server components
- 2 pages (aktualnosci, zespol) split into server wrapper + `_client.tsx`

### SEO

- All pages now use Next.js native `generateMetadata()` API
- Structured JSON-LD injected server-side via `<script>` tags
- Hreflang alternates, OG, Twitter, geo meta all handled server-side
- `react-helmet-async` no longer ships to the client

### Config

- `serverExternalPackages` expanded with server-only deps
- `optimizePackageImports` expanded for better tree-shaking
