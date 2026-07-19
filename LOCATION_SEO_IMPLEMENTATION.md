# Location-Based SEO Infrastructure Implementation

**Date:** 2026-03-04  
**Scope:** Comprehensive location-procedure intersection system for enhanced local SEO

## Overview

This implementation adds a complete location-based SEO infrastructure to the ALIEN medical website, enabling:

- Dynamic landing pages for every procedure × location combination
- AI-generated location-specific content
- Comprehensive Schema.org markup with speakable properties
- Voice search optimization
- Automated quality assurance

---

## New Database Tables

### 1. `locations`

Geographic entities for location-based landing pages.

| Column                     | Type               | Description                                 |
| -------------------------- | ------------------ | ------------------------------------------- |
| `id`                       | serial             | Primary key                                 |
| `name`                     | text               | Location name (e.g., "Berlin")              |
| `slug`                     | text               | URL slug (e.g., "berlin")                   |
| `type`                     | location_type_enum | city, region, country, metro_area, district |
| `country`                  | text               | Full country name                           |
| `country_code`             | text               | ISO 3166-1 alpha-2 (e.g., "DE")             |
| `region`                   | text               | State/Voivodeship                           |
| `latitude`                 | decimal            | GPS latitude                                |
| `longitude`                | decimal            | GPS longitude                               |
| `distance_from_clinic_km`  | integer            | Pre-calculated distance from Szczecin       |
| `is_primary`               | integer            | Primary target location flag                |
| `parking_info`             | text               | Parking information for visitors            |
| `public_transport_info`    | text               | Public transport directions                 |
| `accommodation_info`       | text               | Nearby accommodation options                |
| `local_insurance_partners` | json               | Array of insurance partners                 |
| `nearby_landmarks`         | json               | Array of nearby landmarks                   |

### 2. `content_locations`

Junction table linking content to geographic locations.

| Column                 | Type                     | Description                                                         |
| ---------------------- | ------------------------ | ------------------------------------------------------------------- |
| `entity_type`          | content_entity_type_enum | procedure, staff, news, patient_content, service                    |
| `entity_id`            | integer                  | ID of the linked entity                                             |
| `location_id`          | integer                  | FK to locations table                                               |
| `title_variant`        | text                     | Location-specific title                                             |
| `description_variant`  | text                     | Location-specific description                                       |
| `ai_generated_content` | text                     | AI-generated location content                                       |
| `ai_content_status`    | ai_content_status_enum   | pending, generating, review_required, approved, published, rejected |
| `canonical_url`        | text                     | Canonical URL for this combination                                  |
| `is_canonical`         | integer                  | Whether this is the canonical version                               |
| `hreflang_overrides`   | json                     | Per-language URL overrides                                          |

### 3. `location_faqs`

Location-specific FAQ content with speakable markup.

| Column                      | Type                     | Description                                      |
| --------------------------- | ------------------------ | ------------------------------------------------ |
| `location_id`               | integer                  | FK to locations                                  |
| `entity_type`               | content_entity_type_enum | Related entity type                              |
| `entity_id`                 | integer                  | Related entity ID                                |
| `question` / `answer`       | text                     | FAQ content                                      |
| `question_en` / `answer_en` | text                     | English translation                              |
| `question_de` / `answer_de` | text                     | German translation                               |
| `category`                  | text                     | parking, transport, insurance, recovery, general |
| `speakable_question`        | text                     | Voice-optimized question                         |
| `speakable_answer`          | text                     | Voice-optimized answer                           |

### 4. `location_testimonials`

Region-specific patient testimonials.

| Column               | Type    | Description                 |
| -------------------- | ------- | --------------------------- |
| `location_id`        | integer | FK to locations             |
| `procedure_id`       | integer | FK to procedures            |
| `patient_name`       | text    | Patient name                |
| `patient_location`   | text    | Patient's home location     |
| `content`            | text    | Testimonial text            |
| `travel_distance_km` | integer | Distance traveled to clinic |
| `accommodation_used` | text    | Hotel/accommodation used    |
| `is_verified`        | integer | Verification status         |
| `schema_markup`      | json    | Pre-built Review schema     |

### 5. `ai_content_queue`

AI generation job queue.

| Column               | Type    | Description                                   |
| -------------------- | ------- | --------------------------------------------- |
| `task_type`          | text    | procedure_location_page, faq_generation, etc. |
| `status`             | text    | pending, processing, completed, failed        |
| `priority`           | integer | 1-10 priority level                           |
| `generated_content`  | text    | AI output                                     |
| `generated_metadata` | json    | Word count, reading level, keywords           |
| `review_status`      | text    | pending_review, approved, rejected            |

### 6. `indexation_status`

Google indexation monitoring.

| Column            | Type    | Description                       |
| ----------------- | ------- | --------------------------------- |
| `url`             | text    | Page URL                          |
| `is_indexed`      | integer | NULL = unknown, 0 = no, 1 = yes   |
| `gsc_impressions` | integer | Google Search Console impressions |
| `gsc_clicks`      | integer | GSC clicks                        |
| `gsc_position`    | decimal | Average ranking position          |
| `issues`          | json    | Array of detected issues          |

### 7. `duplicate_content_groups`

Duplicate detection storage.

| Column             | Type    | Description                               |
| ------------------ | ------- | ----------------------------------------- |
| `group_hash`       | text    | SimHash of duplicate group                |
| `similarity_score` | decimal | Similarity percentage                     |
| `canonical_url`    | text    | Canonical URL for this group              |
| `duplicate_urls`   | json    | Array of duplicate URLs                   |
| `resolution`       | text    | canonicalized, merged, deleted, no_action |

---

## New API Routes

### `/api/locations`

- **GET** - List locations with filtering
- **POST** - Create new location

### `/api/locations/[slug]`

- **GET** - Get location details
- **PUT** - Update location
- **DELETE** - Delete location

### `/api/content-locations`

- **GET** - List content-location mappings
- **POST** - Create new mapping

### `/api/ai/generate-location-content`

- **POST** - Generate AI content for location-procedure combinations
    - Request: `{ entityType, entityId, locationId, contentType, customInstructions?, generateQueue? }`
    - Content Types: `full_page`, `summary`, `faq`, `meta`, `testimonial_prompt`
    - Features E-E-A-T compliance and medical disclaimer injection

---

## New Page Routes

### `/zabiegi/[slug]/[location]`

Dynamic procedure-location intersection pages.

**Features:**

- Full Schema.org markup (MedicalProcedure, LocalBusiness, FAQPage, BreadcrumbList)
- Speakable markup for voice search
- AI-generated location-specific content
- Location-specific FAQs
- Distance badge from location to clinic
- Medical disclaimer
- Contact CTAs

**URL Pattern:**

```
/pl/zabiegi/rhinoplastyka/berlin
/en/procedures/rhinoplasty/berlin
/de/zabiegi/rhinoplastik/berlin
```

---

## Enhanced Schema.org Markup

### New Functions in `src/lib/medicalSchema.ts`

1. **`buildLocationAwareProcedureSchema()`**
    - MedicalProcedure with location context
    - availableAt (MedicalClinic)
    - areaServed (City with GeoCoordinates)
    - Speakable markup

2. **`buildServiceAreaSchema()`**
    - GeoCircle with 500km radius around Szczecin
    - Individual city definitions

3. **`buildLocationFAQSchema()`**
    - FAQPage with speakable Q&A pairs
    - Voice-optimized text
    - Category tagging

4. **`buildLocationLocalBusinessSchema()`**
    - LocalBusiness with location context
    - Distance from clinic property
    - Speakable sections

5. **`buildLocationReviewSchema()`**
    - Review with travel distance
    - Location context
    - Speakable markup

6. **`buildLocationBreadcrumbSchema()`**
    - BreadcrumbList with location awareness
    - About properties for rich snippets

---

## QA System (`src/lib/seoQuality.ts`)

### Features

1. **Duplicate Content Detection**
    - SimHash algorithm implementation
    - Near-duplicate detection (85%+ similarity)
    - Automatic grouping and canonical assignment

2. **Canonical Tag Management**
    - Automatic canonical URL generation
    - Cross-entity canonical relationships
    - Conflict resolution

3. **Indexation Monitoring**
    - Google Search Console integration ready
    - Crawl status tracking
    - Issue detection

4. **Content Quality Scoring**
    - Readability analysis (Flesch-Kincaid inspired)
    - Content length scoring
    - Heading structure validation

---

## Sitemap Updates

### `src/app/api/sitemap/procedures/route.ts`

Now generates:

- Base procedure URLs (`/zabiegi/{slug}`)
- Location-based URLs (`/zabiegi/{slug}/{location}`)
- Hreflang alternates for all locales (pl, en, de)
- Dynamic priority based on `seo_score`

---

## AI Content Generation

### E-E-A-T Compliance

All AI-generated content follows E-E-A-T principles:

- **Experience**: Real patient outcomes, procedural details
- **Expertise**: Medical professional review workflow
- **Authoritativeness**: Professional credentials and literature references
- **Trustworthiness**: Transparent risks and realistic expectations

### Medical Disclaimer

Automatic medical disclaimer appended to all generated content:

```
**Medical Disclaimer:** The information provided on this page is for educational
purposes only and does not constitute medical advice. Individual results may vary.
Please consult with a qualified healthcare provider...
```

---

## Voice Search Optimization

### Speakable Markup

All location pages include `speakable` Schema.org properties:

```json
{
    "@type": "SpeakableSpecification",
    "cssSelector": [".procedure-summary", ".faq-question", ".faq-answer"]
}
```

### Optimized Content

- FAQ questions phrased naturally for voice queries
- Concise answers (30-50 words for featured snippets)
- Local intent targeting ("near me", "in {city}")

---

## Migration Steps

### 1. Database Migration

```sql
-- Run drizzle migrations to create new tables
npm run db:migrate
```

### 2. Populate Locations

```bash
# Use API or SQL to add target locations
curl -X POST /api/locations \
  -d '{"name":"Berlin","slug":"berlin","country":"Germany","countryCode":"DE","distanceFromClinicKm":150}'
```

### 3. Generate Content

```bash
# Generate AI content for priority combinations
curl -X POST /api/ai/generate-location-content \
  -d '{"entityType":"procedure","entityId":1,"locationId":1,"contentType":"full_page"}'
```

### 4. Verify Sitemap

```bash
# Check sitemap includes location URLs
curl /api/sitemap/procedures
```

---

## Performance Considerations

- **ISR**: Pages use 5-minute revalidation
- **Caching**: Sitemap cached for 1 hour
- **Database**: Indexed columns for fast location lookups
- **AI Queue**: Async processing prevents timeouts

---

## Future Enhancements

1. Staff-location pages (`/zespol/[slug]/[location]`)
2. News-location pages (`/aktualnosci/[slug]/[location]`)
3. Automatic location detection via IP geolocation
4. Integration with Google Search Console API
5. Automated content refresh based on performance metrics

---

## Files Created/Modified

### New Files

- `src/app/api/locations/route.ts`
- `src/app/api/locations/[slug]/route.ts`
- `src/app/api/content-locations/route.ts`
- `src/app/api/ai/generate-location-content/route.ts`
- `src/app/[locale]/(marketing)/zabiegi/[slug]/[location]/page.tsx`
- `src/lib/seoQuality.ts`

### Modified Files

- `src/db/schema.ts` - Added 7 new tables + 3 enums
- `src/lib/medicalSchema.ts` - Added location-aware schemas
- `src/app/api/sitemap/procedures/route.ts` - Added location URLs
- `ai-docs/architecture.md` - Added location infrastructure section
- `ai-docs/api-map.md` - Added new API endpoints
- `ai-docs/file-map.md` - Added new files and routes

---

**Implementation Status:** Core infrastructure complete. Ready for location data population and content generation.
