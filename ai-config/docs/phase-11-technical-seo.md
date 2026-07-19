# Phase 11 — Technical SEO layer (hreflang, canonical, schema, sitemaps)

## Summary

This phase centralizes **locale-aware public paths** so canonical tags, `alternates.languages` (hreflang), multilingual **sitemaps**, and **JSON-LD** URLs stay aligned with `next-intl` routing (`src/app/i18n/routing.ts`).

**Before:** Sitemaps and some snippets used paths such as `/zabiegi/...` without a `/{locale}` prefix, or used `/en/zabiegi/...` for English where the routed URL is `/en/procedures/...`. Metadata generation normalized paths to `/procedures` but did not map Polish vs English public segments per locale.

**After:** `src/lib/localePublicPaths.ts` defines:

- **Internal** paths (normalized): `/procedures/...`, `/news/...`, `/patients/...`, `/team/...`.
- **Public** paths per locale: Polish uses `/zabiegi`, `/aktualnosci`, …; `en`/`de` use `/procedures`, `/news`, … per `pathnames`.
- **Procedure + location** URLs (`/procedures/:slug/:location`): public path is `/[locale]/zabiegi/...` for **all** locales (only the two-segment procedure route is localized to `/procedures` for non-PL).

`x-default` hreflang continues to target the **primary** domain (`X_DEFAULT_SITE_URL`, typically `.com`) with the **English** localized path, while per-locale alternates use `getSiteUrlForLocale` (ccTLD / env overrides when set).

## Code touchpoints

| Area | File(s) |
|------|---------|
| Core helpers | `src/lib/localePublicPaths.ts` |
| Page metadata | `src/lib/generatePageMetadata.ts` |
| Procedure manager / SEO Sentinel hreflang JSON | `src/features/seo/services/seoSentinel.ts` |
| JSON-LD MedicalProcedure | `src/features/seo/services/medicalSchema.ts` |
| Procedure listing + location page | `src/app/[locale]/(marketing)/zabiegi/page.tsx`, `.../zabiegi/[slug]/[location]/page.tsx` |
| Procedure slug redirect | `src/app/[locale]/(marketing)/zabiegi/[slug]/page.tsx` |
| API sitemaps | `src/app/api/sitemap/procedures/route.ts`, `news/route.ts`, `staff/route.ts`, `patients/route.ts` |
| Tests | `src/lib/__tests__/localePublicPaths.test.ts` |

## Domain and locale mapping (configuration)

- **Primary URL:** `NEXT_PUBLIC_SITE_URL` / `VITE_SITE_URL` → `X_DEFAULT_SITE_URL`, `SEO_CONFIG.siteUrl` (default locale `pl`).
- **Per-locale origins:** `LOCALE_SITE_URLS` in `src/features/seo/services/seoConfig.ts` (`NEXT_PUBLIC_SITE_URL_PL`, `NEXT_PUBLIC_SITE_URL_DE`, `NEXT_PUBLIC_SITE_URL_EU`, …). When unset, all locales share one origin.

## Sample outputs

**Hreflang JSON (SEO Sentinel / procedure editor)** — structure matches live `alternates.languages` (keys `pl`, `en`, `de`, `x-default`).

**Sitemap `<loc>`** — Polish index URL example pattern: `https://{pl-origin}/pl/zabiegi` (not `/zabiegi` without locale).

**JSON-LD `url` on procedure directory** — built with `buildMedicalProcedureSchema(proc, { locale })` so `url` matches the current page’s locale and pathname rules.

## Validation runbook (ongoing)

1. **Crawl** (Screaming Frog or similar): list URLs per locale; confirm no mixed host/locale duplicates; check response codes (200 vs 301/404).
2. **Google Search Console:** International Targeting / hreflang reports; address errors (return links, unknown language).
3. **Rich Results Test / Schema.org:** paste live URLs for procedure hub, procedure detail, procedure–location; fix JSON-LD errors; warnings are acceptable if non-blocking.
4. **Compare** rendered HTML `<link rel="canonical">` and `<link rel="alternate" hreflang>` to sitemap `loc` and `xhtml:link` for the same internal path.
5. **Performance:** crawl time and HTML size should not regress materially (hreflang block is small).

Attach **before/after** screenshots and crawl exports to your release ticket when validating a deployment.

## Sign-off (template)

| Role | Owner | Action |
|------|--------|--------|
| Implementation | _TBD_ | Merge, deploy to staging |
| Validation | _TBD_ | Runbook steps + GSC |
| Release | _TBD_ | Production promote |

## References

- [Localized versions (hreflang)](https://developers.google.com/search/docs/specialty/international/localized-versions)
- [Consolidate duplicate URLs (canonical)](https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls)
- [Rich Results Test](https://search.google.com/test/rich-results)
- [Schema.org MedicalProcedure](https://schema.org/MedicalProcedure)
