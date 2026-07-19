# Gallery Upload Mapping (Admin → Frontend)

This document maps every upload surface in admin gallery management to the exact backend endpoints, database tables, and frontend consumers.

## 1) Admin Tab: **Gallery Sections** (`#gallery-sections`)

### Upload target

- UI: `GallerySectionsManager` / `SectionEditor`
- API write: `POST /api/gallery-sections/{sectionKey}/photos`
- API read: `GET /api/gallery-sections/{sectionKey}/photos`
- API reorder: `PATCH /api/gallery-sections/{sectionKey}/photos/reorder`
- API delete: `DELETE /api/gallery-sections/{sectionKey}/photos/{photoId}`
- DB table: `gallery_section_photos`
- DB relation: `gallery_section_photos.section_key -> gallery_sections.section_key`

### Frontend consumers by `section_key`

| section_key                        | Frontend consumer                  | File                                                                            | Effect on UI                                         |
| ---------------------------------- | ---------------------------------- | ------------------------------------------------------------------------------- | ---------------------------------------------------- |
| `home_team`                        | Team carousel on homepage hero     | `src/components/Hero.tsx` (`useSectionPhotos('home_team')`)                     | Updates rotating team photos on homepage             |
| `home_featured`                    | Featured gallery block on homepage | `src/components/FeaturedGallery.tsx` (`useSectionPhotos('home_featured')`)      | Updates interactive featured gallery                 |
| `our_center`                       | Our Center photo block             | `src/components/OurCenter/CenterGallery.tsx` (`useSectionPhotos('our_center')`) | Updates "Nasze Centrum" gallery visuals              |
| any active section (`is_active=1`) | Public gallery page section blocks | `src/components/Gallery.tsx` + `src/hooks/useGallerySections.ts`                | Adds/updates sections and photos shown on `/galeria` |

### Cross-page ambient usage

- API: `GET /api/gallery-sections/photos/all`
- Consumer: `src/components/PhotoGridCarousel.tsx`
- Used by:
    - `src/components/Hero.tsx`
    - `src/components/PageIntroBackground.tsx`
- Effect: all active gallery section photos can appear in atmospheric background mosaics.

---

## 2) Admin Tab: **Gallery Images** (`#images`)

### Upload target

- UI: `ImageManager`
- API writes:
    - `POST /api/images/upload`
    - `POST /api/images/upload-multiple`
- API reads:
    - `GET /api/images`
    - `GET /api/images/categories`
- API delete: `DELETE /api/images/{id}`
- DB table: `images`

### Frontend effect

- Current public gallery components (`Hero`, `FeaturedGallery`, `CenterGallery`, `Gallery`, `PhotoGridCarousel`) do **not** read from `images` directly.
- `images` is a reusable admin media library dataset and is not the source-of-truth for section-driven frontend galleries.

---

## 3) Admin Tab: **Section Backgrounds** (inside Gallery Sections)

### Upload target

- UI: `SectionBackgroundsManager`
- API writes: `POST /api/section-backgrounds/{pageKey}`
- API reads: `GET /api/section-backgrounds`, `GET /api/section-backgrounds/{pageKey}`
- API delete: `DELETE /api/section-backgrounds/{pageKey}`
- DB table: `section_backgrounds`

### Frontend effect

- Consumer hook/component:
    - `src/hooks/useSectionBackground.ts`
    - `src/components/SectionIntroBackground.tsx`
- Applied on intro headers for pages including:
    - gallery (`pageKey='gallery'`)
    - contact, booking, consultation, for-patients, news, our-center, price-list, procedures, staff

---

## 4) Admin Tab: **Gallery Metadata** (`#gallery-metadata`)

### Upload target

- UI: `GalleryMetadataManager`
- API writes:
    - `POST /api/gallery-metadata/{sectionKey}`
    - `PATCH /api/gallery-metadata/{sectionKey}`
- API reads:
    - `GET /api/gallery-metadata/{sectionKey}`
    - `GET /api/gallery-metadata`
- API delete: `DELETE /api/gallery-metadata/{sectionKey}`
- DB table: `gallery_metadata`

### Frontend effect

- Metadata is used to enhance gallery sections with additional information such as descriptions, tags, and SEO attributes.
- Consumer components/hooks:
    - `src/hooks/useGalleryMetadata.ts`
    - `src/components/GalleryMetadataDisplay.tsx`
- Applied on gallery section headers and detailed views.

---

## Operational Notes

1. **For frontend galleries, upload into Gallery Sections, not Images.**
2. Section visibility on `/galeria` depends on `gallery_sections.is_active`.
3. Reordering in admin writes explicit sequence to `gallery_section_photos.order_index` and immediately changes frontend render order.
4. Upload pipeline stores optimized image variants (jpeg/webp/avif) and URLs are persisted in gallery tables.
