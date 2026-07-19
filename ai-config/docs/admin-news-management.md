# News Management - Admin Documentation

> **Status**: Roadmap - Content to be added
> **Priority**: P1 - Core business functionality

## Quick Facts

- **Component**: `src/components/admin/NewsManager.tsx` (~22KB)
- **Sub-components**: `NewsArticleEditor.tsx`, `BlockEditor.tsx`, `HeadingPlanner.tsx`, `NewsTranslationPanel.tsx`
- **API Endpoints**: `/api/news`, `/api/news/[id]`, `/api/news/[id]/publish`
- **Database Tables**: `news`, `contentTranslations`
- **Permissions Required**: `news:read`, `news:write`

## What This Page Manages

News Management enables editors to create and publish editorial content:

- Article creation with rich text editor
- Block-based content structure
- Multi-language translations
- SEO metadata configuration
- Publishing workflow (draft, scheduled, published)
- Social media previews

## Data Model

### Core Fields (news table)

| Field             | Type         | Description                |
| ----------------- | ------------ | -------------------------- |
| `id`              | serial       | Primary key                |
| `title`           | varchar(500) | Article title              |
| `slug`            | varchar(500) | URL-friendly identifier    |
| `excerpt`         | text         | Short description          |
| `content`         | text         | Main content (legacy)      |
| `featured_image`  | varchar(500) | Featured image URL         |
| `locale`          | varchar(10)  | Language code (pl, en, de) |
| `status`          | enum         | draft, published, archived |
| `published_at`    | timestamp    | Publication date           |
| `author_id`       | integer      | FK to adminUsers           |
| `seo_title`       | varchar(70)  | SEO title                  |
| `seo_description` | varchar(160) | Meta description           |
| `seo_keywords`    | varchar(500) | Meta keywords              |

### Related Tables

- `contentTranslations` - Multi-language content
- `newsCategories` - (if exists) Article categories

## Component Structure

```
NewsManager.tsx
├── NewsList
│   ├── FilterBar (status, date, locale)
│   ├── NewsTable
│   └── BulkActions (publish, archive, delete)
├── NewsEditor
│   ├── NewsArticleEditor (~70KB)
│   │   ├── TitleInput
│   │   ├── SlugInput (auto-generate)
│   │   ├── ExcerptEditor
│   │   ├── FeaturedImageUploader
│   │   ├── BlockEditor
│   │   │   ├── BlockRenderer
│   │   │   ├── BlockWrapper
│   │   │   ├── EditableContent
│   │   │   ├── InlineToolbar
│   │   │   └── BlockFactory
│   │   ├── HeadingPlanner
│   │   ├── SeoScorePanel
│   │   ├── SerpPreview
│   │   └── SocialPreview
│   ├── NewsTranslationPanel
│   └── PublishControls
└── NewsPreview
```

## User Interactions

### Article Lifecycle

- **Create**: New article with title → auto-slug
- **Edit**: Rich text editing with blocks
- **Preview**: See how article appears
- **Translate**: Add translations via panel
- **SEO**: Configure meta tags with preview
- **Publish**: Immediate or scheduled

### Block Editor Features

- Paragraphs, headings (H1-H4)
- Lists (ordered, unordered)
- Images with captions
- Quotes
- Code blocks
- Tables

## API Patterns

### List News

```
GET /api/news?page=1&limit=20&status=draft&locale=pl
```

### Get Article

```
GET /api/news/[id]?include=translations,author
```

### Create Article

```
POST /api/news
{
  title, slug, excerpt, content, featured_image,
  locale, status, seo_title, seo_description
}
```

### Publish Article

```
POST /api/news/[id]/publish
{ published_at?: "2026-03-20T10:00:00Z" }
```

## Key Files to Read

| File                                                     | Purpose           |
| -------------------------------------------------------- | ----------------- |
| `src/components/admin/NewsManager.tsx`                   | Main component    |
| `src/components/admin/news-editor/NewsArticleEditor.tsx` | Editor (~70KB)    |
| `src/components/admin/news-editor/BlockEditor.tsx`       | Block system      |
| `src/components/admin/news-editor/BlockRenderer.tsx`     | Block display     |
| `src/app/api/news/route.ts`                              | CRUD API          |
| `src/app/api/news/[id]/route.ts`                         | Single item API   |
| `src/db/schema.ts` - `news` table                        | Schema definition |

## Common Patterns

- **Slug Generation**: From title, locale-aware
- **Block Content**: JSON-based block structure
- **Translation Links**: Via contentTranslations table
- **SEO Scoring**: Real-time analysis in editor

---

_Related: [`ai-docs/admin-dashboard-roadmap.md`](admin-dashboard-roadmap.md)_
