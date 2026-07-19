# SEO Audit (Technical + Local SEO + Marketing Coverage)

Date: 2026-03-29
Repository: ALIEN
Scope: technical SEO, local SEO backend/configuration, metadata coverage across marketing routes, and implemented SEO category parameters.

## Executive Summary

The project has a strong SEO foundation: dynamic metadata generation, canonical + hreflang support, robots and sitemap endpoints, Schema.org builders, local SEO data model, duplicate/indexation QA, and admin tooling for SEO fields.

Current maturity:

- Technical SEO: strong
- Local SEO platform: strong infrastructure, partial operationalization
- Marketing page metadata coverage: very high
- E-E-A-T and authority signaling: partial (main gap)
- Engagement-informed SEO: weak (main gap)

Primary objective gap for Google authority perception is not metadata breadth; it is trust depth and editorial authority structure (author expertise, citations, transparent review chain, stronger internal topic graph).

## What Is Implemented Today

## 1) Technical SEO Foundations

Implemented:

- Global metadata setup in root layout including metadataBase and robots defaults.
- Reusable metadata builder with canonical, alternates.languages, OpenGraph, Twitter, geo metadata, and optional medical review metadata.
- Dynamic robots route with sitemap discovery and crawler rules.
- Dynamic sitemap index and locale/international sitemap routes.
- Hreflang links embedded in locale sitemap entries.

Key code:

- src/app/layout.tsx
- src/lib/generatePageMetadata.ts
- src/app/robots.ts
- src/app/sitemap.xml/route.ts
- src/app/sitemap-shared.ts
- src/app/sitemap-international.xml/route.ts
- src/app/sitemap-pl.xml/route.ts
- src/app/sitemap-en.xml/route.ts
- src/app/sitemap-de.xml/route.ts

## 2) Structured Data and Medical Schema Layer

Implemented:

- Dedicated schema builders for medical entities and pages.
- Use of JSON-LD serialization helpers.
- Homepage uses multiple schema types, including MedicalClinic and aggregate rating.
- Location and geo-aware schema logic present in SEO domain utilities.

Key code:

- src/domains/seo/services/medicalSchema.ts
- src/lib/medicalSchema.ts
- src/lib/jsonLd.ts
- src/app/[locale]/(marketing)/page.tsx

## 3) Local SEO Backend Infrastructure

Implemented:

- Local SEO core tables: locations, content_locations, location_faqs, location_testimonials, ai_content_queue, indexation_status, duplicate_content_groups.
- Canonical, hreflang override, schema markup, robots directives, and social overrides supported at content-location level.
- Bulk local SEO generation endpoint and service, with admin protection and sitemap revalidation trigger.
- SEO QA API supports duplicate/indexation/SSR quality checks.

Key code:

- src/db/schema.ts
- src/server/services/localSeoGenerationService.ts
- src/app/api/content-locations/generate-all/route.ts
- src/app/api/dashboard/seo-qa/route.ts
- src/services/adminApi/modules/seo.ts

## 4) SEO QA / Sentinel Controls

Implemented:

- Profile-based scoring with thresholds for publish and draft decisions.
- Profiles exist for: default, procedures, staff, news, local-seo, patient-content.
- Schema and hreflang validation hooks available in admin workflows.

Key code:

- src/config/seoSentinelProfiles.ts
- src/domains/seo/services/seoSentinel.ts
- src/components/admin/SeoSentinel.tsx
- src/components/admin/local-seo/seoScoringAdapter.ts

## 5) Marketing Page SEO Coverage

Coverage status:

- Locale marketing routes: very high metadata coverage (generateMetadata or static metadata on almost all pages).
- Country-market routes: strong coverage, all audited country/procedure/comparison pages define metadata.
- Redirect aliases are used for some paths (services/contact/blog aliases), so metadata lives on canonical destination pages.

Examples with metadata:

- src/app/[locale]/(marketing)/page.tsx
- src/app/[locale]/(marketing)/zabiegi/page.tsx
- src/app/[locale]/(marketing)/zabiegi/[slug]/page.tsx
- src/app/[locale]/(marketing)/zabiegi/[slug]/[location]/page.tsx
- src/app/[locale]/(marketing)/aktualnosci/page.tsx
- src/app/[locale]/(marketing)/aktualnosci/[slug]/page.tsx
- src/app/[locale]/(marketing)/zespol/page.tsx
- src/app/[locale]/(marketing)/zespol/[slug]/page.tsx
- src/app/[locale]/(marketing)/dla-pacjentow/page.tsx
- src/app/[locale]/(marketing)/dla-pacjentow/[slug]/page.tsx
- src/app/(country-markets)/\*\*/page.tsx (country and comparison families)

## 6) Implemented SEO Category Parameters (Admin/Data Model)

Across entities, implemented parameters include:

- Core:
    - seo_title / meta_title
    - seo_description / meta_description
    - seo_keywords / focus_keywords / focusKeyword
    - canonical_url
    - slug
    - h1_override
    - image_alt
- Social:
    - og_title
    - og_description
    - og_image_url
    - og_image_alt
    - twitter_title
    - twitter_description
    - twitter_image_url
- Directives and semantics:
    - robots_directives
    - schema_markup
    - hreflang_overrides
- Quality/state:
    - seo_score
    - last_seo_check style scoring workflows in editors
    - indexation monitoring fields in indexation_status

Key code:

- src/db/schema.ts
- src/services/adminApi/types.ts
- src/components/admin/ProcedureSeoFields.tsx
- src/components/admin/StaffSeoFields.tsx
- src/components/admin/local-seo/LocalSeoManagerContainer.tsx
- src/domains/news/validation.ts

## Deficiencies / Missing Components for Comprehensive Authority SEO

## P0 (High Impact)

1. E-E-A-T evidence layer is incomplete

- Missing consistent author and reviewer identity exposure on all editorial medical pages.
- Missing robust publishedAt/updatedAt/reviewedAt display discipline and schema consistency across content types.
- Missing citation framework to trusted clinical sources on informational pages.

2. No holistic internal authority graph

- Limited programmatic related-content linking between procedures, staff expertise, FAQs, news, and patient guides.
- Weak topical clustering reduces semantic depth signals and crawl path quality.

3. Indexing hygiene for non-marketing utility/test pages

- Marketing test page and Sentry example page are visible patterns that should be explicitly noindex to avoid low-quality index artifacts.
- Verified examples:
    - src/app/[locale]/(marketing)/antigravity-test/page.tsx
    - src/app/sentry-example-page/page.tsx

## P1 (Important)

4. Canonical conflict governance is partial

- Duplicate detection exists, but canonical conflict resolution workflow is not fully operationalized end-to-end in admin UX..

5. Hreflang governance lacks validation tooling

- Alternates are generated, but there is no continuous audit/report for hreflang integrity drift.

6. Breadcrumb and navigation semantics are not uniformly enforced

- Strong on some pages; inconsistent coverage on archive/listing surfaces weakens structured navigation signals.

7. Local trust signals underused in schema output

- location_testimonials and location FAQs infrastructure exists, but local proof elements are not fully surfaced as authoritative schema patterns across location pages.

## P2 (Optimization)

8. Engagement-to-SEO feedback loop is weak

- SEO scoring is mostly static-content based.
- Limited incorporation of dwell depth, CTR by query cluster, assisted conversion paths, and scroll completion into SEO prioritization.

9. Content quality governance can be more explicit

- Need stronger rule-set for thin-content prevention, citation quotas for medical claims, and freshness SLAs by content category.

## Risk to Goal (Authority vs Spam Perception)

Main risk is not missing meta tags.
Main risk is perceived thinness of trust signals and content graph coherence.

If pages have optimized metadata but weak authorship proof, weak citations, weak internal topical pathways, and inconsistent review freshness, Google may rank selectively and treat parts of the corpus as low-authority commercial content.

## Recommended Remediation Roadmap

## Phase 1 (0-2 weeks)

- Add explicit noindex to test/demo routes.
- Enforce author/reviewer/date metadata + schema on all medical editorial pages.
- Add citation blocks for evidence-bearing medical claims.
- Add automated weekly checks for canonical/hreflang drift.

## Phase 2 (2-6 weeks)

- Implement related-content engine:
    - procedure <-> staff expertise
    - procedure <-> patient guide
    - location page <-> relevant FAQ/news/staff
- Enforce breadcrumb schema across all listing/detail routes.
- Operationalize canonical conflict resolver in admin local SEO workflow.

## Phase 3 (6-10 weeks)

- Integrate engagement metrics into SEO QA scoring and generation priorities.
- Add content freshness SLAs and recertification queues (review cadence by topic risk).
- Expand local proof schema from testimonial and FAQ stores into page-level structured data output.

## Bottom Line

The platform already has a mature technical and local SEO infrastructure. To reach comprehensive coverage and strong authority perception, priority should move from metadata mechanics to trust architecture:

- stronger E-E-A-T evidence,
- stronger internal topical linking,
- stronger editorial governance,
- stronger engagement-informed optimization.

This is the path that most directly improves credibility, relevance, and positive user engagement signals in organic search.
