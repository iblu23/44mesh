# Local SEO Management - Admin Documentation

> **Status**: Roadmap - Content to be added
> **Priority**: P2 - Content & SEO

## Quick Facts

- **Component**: `src/components/admin/LocalSeoManager.tsx` (~292B) - Container only
- **Full Implementation**: `src/components/admin/local-seo/LocalSeoManagerContainer.tsx` (~77KB)
- **Sub-components**: `LocationGrid.tsx`, `ContentQualityPanel.tsx`, `GenerationQueuePanel.tsx`
- **Hooks**: `useLocalSeoActions.ts`, `useLocalSeoData.ts`
- **API Endpoints**: `/api/locations`, `/api/content-locations`, `/api/location-faqs`
- **Database Tables**: `locations`, `contentLocations`, `locationFaqs`, `contentLocationRevisions`, `locationTestimonials`, `aiContentQueue`, `indexationStatus`, `duplicateContentGroups`
- **Permissions Required**: `locations:read`, `locations:write`

## What This Page Manages

Local SEO Management handles geographic content optimization:

- Location entities (cities, regions, countries)
- Content-location associations
- Location-specific SEO
- AI content generation queue
- Content quality monitoring
- Indexation tracking

## Data Model

### Locations Table

| Field             | Type         | Description                                 |
| ----------------- | ------------ | ------------------------------------------- |
| `id`              | serial       | Primary key                                 |
| `name`            | varchar(255) | Location name                               |
| `slug`            | varchar(255) | URL-friendly                                |
| `type`            | enum         | city, region, country, metro_area, district |
| `country`         | varchar(100) | Country code                                |
| `region`          | varchar(100) | State/province                              |
| `latitude`        | decimal      | Coordinates                                 |
| `longitude`       | decimal      | Coordinates                                 |
| `population`      | integer      | For ranking                                 |
| `featured`        | boolean      | Featured location                           |
| `seo_title`       | varchar(70)  | SEO title template                          |
| `seo_description` | varchar(160) | Meta description                            |
| `content`         | text         | Custom content                              |
| `display_order`   | integer      | Sort order                                  |

### Content Locations (Junction)

| Field         | Type    | Description                                      |
| ------------- | ------- | ------------------------------------------------ |
| `id`          | serial  | Primary key                                      |
| `entity_type` | enum    | procedure, staff, service, news, patient_content |
| `entity_id`   | integer | FK to entity                                     |
| `location_id` | integer | FK to locations                                  |

### Location FAQs

| Field           | Type         | Description     |
| --------------- | ------------ | --------------- |
| `id`            | serial       | Primary key     |
| `location_id`   | integer      | FK to locations |
| `question`      | varchar(500) | FAQ question    |
| `answer`        | text         | FAQ answer      |
| `display_order` | integer      | Sort order      |

### AI Content Queue

| Field         | Type        | Description                            |
| ------------- | ----------- | -------------------------------------- |
| `id`          | serial      | Primary key                            |
| `entity_type` | varchar(50) | Content type                           |
| `entity_id`   | integer     | Target entity                          |
| `prompt`      | text        | Generation prompt                      |
| `status`      | enum        | pending, generating, completed, failed |
| `result`      | json        | Generated content                      |
| `created_by`  | integer     | Admin user                             |
| `created_at`  | timestamp   | Queue time                             |

## Component Structure

```
LocalSeoManager.tsx (container)
└── LocalSeoManagerContainer (~77KB)
    ├── LocationGrid
    │   ├── LocationCard
    │   ├── LocationForm
    │   ├── LocationDetailPanel
    │   └── BulkActions
    ├── LocationDetailEditor
    │   ├── BasicInfoSection
    │   ├── CoordinatesSection
    │   ├── SEOFields
    │   │   ├── SeoTitleTemplate
    │   │   └── SeoDescriptionTemplate
    │   ├── FAQEditor
    │   │   ├── FAQList
    │   │   └── FAQForm
    │   ├── ContentAssociations
    │   │   ├── EntitySelector
    │   │   └── AssociationList
    │   └── Testimonials
    │       └── LocationTestimonialsPanel
    ├── ContentQualityPanel
    │   ├── QualityScore
    │   ├── IssuesList
    │   └── Recommendations
    ├── GenerationQueuePanel
    │   ├── QueueList
    │   ├── QueueFilters
    │   └── GenerationProgress
    ├── IndexationDashboard
    │   ├── IndexStatusGrid
    │   └── CrawlErrors
    └── DuplicateContentDetector
        └── DuplicateGroupsList
```

## User Interactions

### Location Management

- **Create**: Add new location (city, region, etc.)
- **Edit**: Update location details
- **Configure SEO**: Set title/description templates
- **Manage FAQs**: Add location-specific FAQs
- **Assign Content**: Link procedures, staff, services

### AI Content Generation

- **Queue Content**: Add to generation queue
- **Monitor Progress**: Track generation status
- **Review Results**: Approve/reject AI content
- **Publish**: Push approved content live

### Quality & Monitoring

- **View Scores**: Content quality per location
- **Identify Issues**: Missing content, SEO problems
- **Track Indexation**: Search engine indexing status
- **Detect Duplicates**: Find duplicate content groups

## API Patterns

### List Locations

```
GET /api/locations?type=city&country=PL&include=faqs,associations
```

### Create Location

```
POST /api/locations
{
  name, slug, type, country, region,
  latitude, longitude, seo_title, seo_description
}
```

### Manage Content Links

```
POST /api/content-locations
{ entity_type: "procedure", entity_id: 5, location_id: 10 }
```

### Queue AI Generation

```
POST /api/ai-content-queue
{
  entity_type: "location_faq",
  location_id: 10,
  prompt: "Generate FAQ about plastic surgery in {location}"
}
```

## Key Files to Read

| File                                                          | Purpose          |
| ------------------------------------------------------------- | ---------------- |
| `src/components/admin/local-seo/LocalSeoManagerContainer.tsx` | Main (~77KB)     |
| `src/components/admin/local-seo/LocationGrid.tsx`             | Location UI      |
| `src/components/admin/local-seo/ContentQualityPanel.tsx`      | Quality scoring  |
| `src/components/admin/local-seo/GenerationQueuePanel.tsx`     | AI queue         |
| `src/components/admin/local-seo/types.ts`                     | Type definitions |
| `src/components/admin/local-seo/hooks/useLocalSeoActions.ts`  | Actions hook     |
| `src/components/admin/local-seo/hooks/useLocalSeoData.ts`     | Data hook        |
| `src/app/api/locations/route.ts`                              | Location API     |
| `src/app/api/content-locations/route.ts`                      | Associations API |
| `src/db/schema.ts` - `locations`                              | Schema           |

---

_Related: [`ai-docs/admin-dashboard-roadmap.md`](admin-dashboard-roadmap.md)_
