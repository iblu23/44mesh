# Content Domain Module — Implementation Plan

**Generated:** 2026-03-22  
**Version:** 1.0.0  
**Status:** Implementation Roadmap  
**Reference Patterns:** `src/features/medical-travel/`, `src/features/seo/`

---

## 1. Overview

### Purpose

The Content Domain Module (`src/features/content/`) consolidates all content-related functionality into a unified, domain-driven structure. This eliminates scattered service/controller logic across `src/server/services/` and provides a consistent API for content management.

### Relationship to Other Domain Modules

| Domain                          | Relationship                                              |
| ------------------------------- | --------------------------------------------------------- |
| `src/features/seo/`              | Provides SEO analysis and schema generation for content   |
| `src/features/procedures/`       | Procedures are referenced by content (FAQs, testimonials) |
| `src/features/price-management/` | Pricing content is related but managed separately         |
| `src/features/medical-travel/`   | Medical travel content references procedures and staff    |
| `src/features/news/`             | **To be merged** — existing news domain                   |

### Scope

**Included:**

- Patient Content (educational materials, FAQs)
- News Articles
- Testimonials
- Gallery Sections
- Staff Profiles (public-facing)
- "Our Center" (nasze-centrum) page content

**Excluded:**

- Authentication/Authorization (separate `auth/` domain)
- Bookings (separate `booking/` domain)
- Payments (separate `payments/` domain)
- Pricing Catalog (separate `price-management/` domain)

---

## 2. Target Structure

```
src/features/content/
├── types/
│   └── index.ts                    # All content types (NewsPost, PatientContent, etc.)
├── validation/
│   └── index.ts                    # Content validation functions
├── services/
│   ├── index.ts                    # Barrel export for all services
│   ├── patientContent.ts           # Patient educational content service
│   ├── news.ts                     # News article service
│   ├── testimonials.ts            # Testimonial service
│   ├── gallery.ts                  # Gallery sections service
│   ├── staff.ts                    # Public staff profile service
│   └── ourCenter.ts                # "Our Center" page content
├── __tests__/
│   ├── patientContent.test.ts
│   ├── news.test.ts
│   ├── testimonials.test.ts
│   └── gallery.test.ts
└── index.ts                        # Domain entry point
```

### File Mapping from Current Locations

| New Location                 | Current Location                               | Status   |
| ---------------------------- | ---------------------------------------------- | -------- |
| `types/index.ts`             | `src/features/news/types.ts`                    | Merge    |
| `services/patientContent.ts` | `src/server/services/patientContentService.ts` | Move     |
| `services/news.ts`           | `src/server/services/newsService.ts`           | Move     |
| `services/testimonials.ts`   | `src/server/controllers/testimonials.ts`       | Refactor |
| `services/gallery.ts`        | `src/app/api/gallery-sections/**`              | Extract  |
| `services/staff.ts`          | `src/server/services/staffPublicService.ts`    | Move     |
| `services/ourCenter.ts`      | New (location content)                         | Create   |

---

## 3. Phase Implementation Plan

### Phase 1: Foundation (Week 1)

**Goal:** Create the domain skeleton and establish patterns.

#### Tasks

| #   | Task                                                  | Effort | Dependencies |
| --- | ----------------------------------------------------- | ------ | ------------ |
| 1.1 | Create directory structure                            | S      | None         |
| 1.2 | Create `types/index.ts` with merged types             | M      | None         |
| 1.3 | Create `validation/index.ts` with validation patterns | S      | 1.2          |
| 1.4 | Create empty service modules with exports             | S      | 1.1          |
| 1.5 | Create `index.ts` barrel export                       | S      | 1.4          |

#### Deliverables

- `src/features/content/` directory exists
- Types from all content areas are consolidated
- Validation pattern follows `medical-travel/` domain

#### Verification

```bash
# TypeScript should resolve all imports
npm run typecheck
```

---

### Phase 2: Content Migration (Week 2-3)

**Goal:** Move existing services to the domain while maintaining backward compatibility.

#### 2.1 Patient Content (Week 2, Day 1-2)

| #     | Task                                                           | Effort | Dependencies |
| ----- | -------------------------------------------------------------- | ------ | ------------ |
| 2.1.1 | Move `patientContentService.ts` → `services/patientContent.ts` | M      | 1.1          |
| 2.1.2 | Update imports in `controllers/patientContent.ts`              | S      | 2.1.1        |
| 2.1.3 | Create alias export in old location                            | S      | 2.1.1        |
| 2.1.4 | Add unit tests                                                 | M      | 2.1.1        |

**Current Files:**

- `src/server/services/patientContentService.ts`
- `src/server/controllers/patientContent.ts`

#### 2.2 News (Week 2, Day 3-4)

| #     | Task                                                      | Effort | Dependencies |
| ----- | --------------------------------------------------------- | ------ | ------------ |
| 2.2.1 | Merge `src/features/news/` types with new `types/index.ts` | M      | 1.2          |
| 2.2.2 | Move `newsService.ts` → `services/news.ts`                | M      | 2.2.1        |
| 2.2.3 | Update imports in `controllers/news.ts`                   | S      | 2.2.2        |
| 2.2.4 | Create alias exports in old locations                     | S      | 2.2.2        |
| 2.2.5 | Move `news/seo-utils.ts` → `services/newsSeo.ts`          | S      | 2.2.2        |

**Current Files:**

- `src/server/services/newsService.ts`
- `src/server/controllers/news.ts`
- `src/features/news/types.ts`
- `src/features/news/seo-utils.ts`
- `src/features/news/validation.ts`

#### 2.3 Testimonials (Week 2, Day 5)

| #     | Task                                                                | Effort | Dependencies |
| ----- | ------------------------------------------------------------------- | ------ | ------------ |
| 2.3.1 | Refactor `controllers/testimonials.ts` → `services/testimonials.ts` | M      | 1.1          |
| 2.3.2 | Extract business logic from controller                              | M      | 2.3.1        |
| 2.3.3 | Update API route imports                                            | S      | 2.3.1        |
| 2.3.4 | Create alias exports in old location                                | S      | 2.3.1        |

**Current Files:**

- `src/server/controllers/testimonials.ts`
- `src/app/api/testimonials/**`

#### 2.4 Gallery Sections (Week 3, Day 1-2)

| #     | Task                                                    | Effort | Dependencies |
| ----- | ------------------------------------------------------- | ------ | ------------ |
| 2.4.1 | Extract service from API routes → `services/gallery.ts` | L      | 1.1          |
| 2.4.2 | Update `src/app/api/gallery-sections/**` imports        | M      | 2.4.1        |
| 2.4.3 | Add proper error handling and validation                | M      | 2.4.1        |
| 2.4.4 | Add unit tests                                          | M      | 2.4.1        |

**Current Files:**

- `src/app/api/gallery-sections/route.ts`
- `src/app/api/gallery-sections/[id]/route.ts`

#### 2.5 Staff Profiles (Week 3, Day 3-4)

| #     | Task                                                     | Effort | Dependencies |
| ----- | -------------------------------------------------------- | ------ | ------------ |
| 2.5.1 | Move `staffPublicService.ts` → `services/staff.ts`       | M      | 1.1          |
| 2.5.2 | Merge public staff logic with domain                     | S      | 2.5.1        |
| 2.5.3 | Update API route imports                                 | S      | 2.5.1        |
| 2.5.4 | Keep admin staff in `staffService.ts` (separate concern) | S      | 2.5.1        |

**Current Files:**

- `src/server/services/staffPublicService.ts`
- `src/server/services/staffService.ts` (admin - keep separate)

---

### Phase 3: Integration (Week 4)

**Goal:** Connect the domain with existing modules and add remaining content types.

#### 3.1 Integrate Existing Domains

| #     | Task                                           | Effort | Dependencies     |
| ----- | ---------------------------------------------- | ------ | ---------------- |
| 3.1.1 | Add re-exports for `procedures` domain         | S      | Phase 2 complete |
| 3.1.2 | Add re-exports for `price-management` domain   | S      | 3.1.1            |
| 3.1.3 | Reference SEO domain for content SEO utilities | S      | 3.1.2            |

#### 3.2 "Our Center" Content

| #     | Task                                            | Effort | Dependencies     |
| ----- | ----------------------------------------------- | ------ | ---------------- |
| 3.2.1 | Create `services/ourCenter.ts`                  | M      | Phase 2 complete |
| 3.2.2 | Add location content types                      | S      | 3.2.1            |
| 3.2.3 | Integrate with `locationIntersectionService.ts` | M      | 3.2.1            |

#### 3.3 API Route Updates

| #     | Task                                         | Effort | Dependencies     |
| ----- | -------------------------------------------- | ------ | ---------------- |
| 3.3.1 | Update all affected API route imports        | L      | Phase 2 complete |
| 3.3.2 | Verify all routes use `withErrorHandling.ts` | M      | 3.3.1            |
| 3.3.3 | Run integration tests                        | M      | 3.3.2            |

---

## 4. Backward Compatibility

### Alias Exports Strategy

For each moved file, create a re-export in the old location:

```typescript
// src/server/services/patientContentService.ts (OLD LOCATION - DEPRECATED)
// Content moved to: src/features/content/services/patientContent.ts
// This file is kept for backward compatibility. Use the new location.

export * from '@/domains/content/services/patientContent';
```

### Deprecation Warnings

Add deprecation notice to old location files:

```typescript
/**
 * @deprecated Use `src/features/content/services/patientContent` instead.
 * This module will be removed in version 2.0.0.
 */
```

### Import Update Guide

| Old Import                                | New Import                                  |
| ----------------------------------------- | ------------------------------------------- |
| `@/server/services/patientContentService` | `@/domains/content/services/patientContent` |
| `@/server/services/newsService`           | `@/domains/content/services/news`           |
| `@/server/controllers/testimonials`       | `@/domains/content/services/testimonials`   |
| `@/server/services/staffPublicService`    | `@/domains/content/services/staff`          |

---

## 5. API Routes Update

### Affected API Routes

Update imports in the following routes to use the new domain:

```typescript
// Before
import { getPatientContentList } from '@/server/services/patientContentService';

// After
import { getPatientContentList } from '@/domains/content/services/patientContent';
```

### Routes to Update

| Route File                             | Current Import             |
| -------------------------------------- | -------------------------- |
| `src/app/api/patient-content/route.ts` | `patientContentService.ts` |
| `src/app/api/news/route.ts`            | `newsService.ts`           |
| `src/app/api/testimonials/route.ts`    | `testimonials.ts`          |
| `src/app/api/gallery-sections/**`      | Inline logic               |
| `src/app/api/staff/route.ts`           | `staffPublicService.ts`    |

---

## 6. Testing Strategy

### Unit Tests

| Service         | Test File                                   | Coverage Target |
| --------------- | ------------------------------------------- | --------------- |
| Patient Content | `services/__tests__/patientContent.test.ts` | 80%             |
| News            | `services/__tests__/news.test.ts`           | 80%             |
| Testimonials    | `services/__tests__/testimonials.test.ts`   | 80%             |
| Gallery         | `services/__tests__/gallery.test.ts`        | 80%             |

### Integration Tests

Verify API routes work with new domain imports:

```bash
# Run existing tests
npm test

# Verify no regressions
npx playwright test
```

### Migration Tests

1. **Import Test:** Verify old imports still work (alias exports)
2. **Functionality Test:** Verify each moved function behaves identically
3. **Performance Test:** Ensure no degradation from refactor

---

## 7. Risks & Mitigations

| Risk                                          | Impact | Mitigation                                |
| --------------------------------------------- | ------ | ----------------------------------------- |
| R1: Breaking existing imports during refactor | High   | Create alias exports, run full test suite |
| R2: Large refactor causing regression         | High   | Feature flags, phased rollout             |
| R3: Team capacity for large effort            | Medium | Split into 2-week sprints                 |
| R4: Circular dependencies                     | Medium | Verify import graph before Phase 2        |

---

## 8. Completion Criteria

### Phase 1

- [ ] Directory structure created
- [ ] Types consolidated in `types/index.ts`
- [ ] Validation pattern established

### Phase 2

- [ ] Patient Content service moved
- [ ] News service moved
- [ ] Testimonials service refactored
- [ ] Gallery service extracted
- [ ] Staff service moved
- [ ] All old locations have alias exports
- [ ] Unit tests added for moved services

### Phase 3

- [ ] Domain re-exports working
- [ ] "Our Center" content service created
- [ ] All API routes updated
- [ ] Integration tests pass
- [ ] Full typecheck passes
- [ ] Full lint passes

### Final Verification

```bash
# All checks must pass
npm run typecheck && npm run lint && npm run build
npx playwright test
```

---

## 9. Key References

- **Domain Pattern:** `src/features/medical-travel/`
- **SEO Integration:** `src/features/seo/`
- **Validation Pattern:** `src/server/validators/`
- **API Pattern:** `src/app/api/price-management/`

---

## 10. File Inventory

### Files to Create

```
src/features/content/
├── types/index.ts
├── validation/index.ts
├── services/index.ts
├── services/patientContent.ts
├── services/news.ts
├── services/testimonials.ts
├── services/gallery.ts
├── services/staff.ts
├── services/ourCenter.ts
├── __tests__/patientContent.test.ts
├── __tests__/news.test.ts
├── __tests__/testimonials.test.ts
├── __tests__/gallery.test.ts
└── index.ts
```

### Files to Modify (Add Alias Exports)

```
src/server/services/patientContentService.ts
src/server/services/newsService.ts
src/server/controllers/testimonials.ts
src/server/services/staffPublicService.ts
src/features/news/types.ts
src/features/news/validation.ts
```

### Files to Update (Import Changes)

```
src/app/api/patient-content/route.ts
src/app/api/news/route.ts
src/app/api/testimonials/route.ts
src/app/api/gallery-sections/route.ts
src/app/api/gallery-sections/[id]/route.ts
src/app/api/staff/route.ts
src/server/controllers/patientContent.ts
src/server/controllers/news.ts
```

---

_End of Implementation Plan_
