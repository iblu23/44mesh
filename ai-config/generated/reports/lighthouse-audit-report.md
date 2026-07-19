# Lighthouse Performance Audit Report

**Date**: 2026-04-24  
**URL**: http://localhost:3000/pl  
**Device**: Desktop  
**Throttling**: Simulated 4x CPU slowdown

---

## Executive Summary

| Category | Score | Status |
|----------|-------|--------|
| Performance | 39/100 | 🔴 Critical |

### Core Web Vitals

| Metric | Value | Target | Status |
|--------|-------|--------|--------|
| LCP | 4.3s | ≤2.5s | 🔴 Fail |
| FCP | 0.9s | ≤1.5s | ✅ Pass |
| TBT | 1,140ms | ≤200ms | 🔴 Fail |
| CLS | 0.001 | ≤0.1 | ✅ Pass |
| TTI | 4.4s | ≤3.8s | 🔴 Fail |
| Speed Index | 4.2s | ≤2.0s | 🔴 Fail |
| Bootup Time | 2.9s | — | 🔴 High |

---

## Page Sections Analyzed

| Section | Component | Load Status | Performance Impact |
|---------|-----------|-------------|-------------------|
| Hero | `Hero.tsx` | Eager | 🔴 Critical - LCP source |
| Featured Gallery | `TeamPhotosCarousel` (Hero) | Eager | 🔴 Heavy image payload |
| Team Gallery | Same as featured gallery | Eager | 🔴 Image carousel |
| About ALIEN | `GalleryAboutSection.tsx` | Deferred | 🟡 Moderate |
| Testimonials | `Testimonials.tsx` | Deferred | 🟡 Moderate |
| Partners | `Partners.tsx` | Deferred | 🟢 Low |
| Featured Procedures | `FeaturedProcedures.tsx` | Deferred | 🟡 Moderate |
| News | `News.tsx` | Deferred | 🟡 Moderate |

---

## Root Cause Analysis

### 1. Largest Contentful Paint (LCP): 4.3s

**Cause**: Hero carousel image loaded eagerly but without proper preloading.

**LCP Element**: Team gallery carousel image in Hero component.

**Issues**:
- Hero image uses `fetchpriority="high"` but no `<link rel="preload">`
- Multiple image format fallbacks (AVIF, WebP, JPEG) create parsing overhead
- Blurred background layer adds processing (blur filter)

### 2. Total Blocking Time: 1,140ms

**Cause**: Main thread blocked by hydration and large JS bundle parse.

**Top contributors**:
| Bundle | Size | Impact |
|--------|------|--------|
| three.js | 304.6KB | 🔴 Parse + execute |
| Next.js dist | 213.3KB | 🔴 Framework overhead |
| Sentry | ~500KB combined | 🟡 Error tracking |
| googletagmanager | 156.7KB | 🔴 Third-party blocking |
| framer-motion | 99.1KB | 🟡 Animations |

### 3. Unused JavaScript

| Chunk | Wasted | Total |
|-------|--------|-------|
| three.js | ~179KB | 304.6KB |
| Next.js dist | ~138KB | 213.3KB |
| @sentry packages | ~273KB | ~500KB combined |

---

## Section-by-Section Analysis

### Hero Section (`Hero.tsx`)

**Current state**:
- Loads eagerly (SSR) - correct
- Uses `fetchpriority="high"` on LCP image - correct
- CSS animations via keyframes - correct

**Issues**:
1. **No `<link rel="preload">`** for LCP candidate - missing ~300-400ms savings
2. **Three.js not lazy-loaded** - 304KB blocking bundle loaded before interactivity
3. **Multiple image format srcset** - AVIF + WebP + JPEG creates request waterfall
4. **Blur filter on background** - causes paint delays

**Estimated impact**: ~1.5s LCP contribution

### Featured Gallery / Team Gallery

**Component**: `TeamPhotosCarousel` inside Hero

**Issues**:
1. Same LCP candidate issue as Hero
2. Background blur layer adds GPU load
3. Image optimization: using 35-82% quality which creates artifacts but still heavy

**Recommendation**: Preload first carousel image, defer blur layer

### About ALIEN (`GalleryAboutSection.tsx`)

**Current state**: Lazy-loaded via `dynamic()` - correct

**Issues**:
1. No `content-visibility` CSS applied
2. Placeholder uses animate-pulse (GPU)

**Status**: 🟢 Properly deferred

### Testimonials (`Testimonials.tsx`)

**Current state**: Lazy-loaded via `DeferredHomeSections` - correct

**Issues**:
1. Uses framer-motion for scroll animations
2. May load dynamic content from API

**Status**: 🟡 Acceptable but could defer motion

### Partners (`Partners.tsx`)

**Current state**: Lazy-loaded via `dynamic()` - correct

**Issues**: Minimal - just logo images

**Status**: 🟢 Good

### Featured Procedures (`FeaturedProcedures.tsx`)

**Current state**: Deferred via `ScrollNarrativeSection` - correct

**Issues**:
1. Uses framer-motion for carousel
2. Loads Procedure data from API
3. Contains OptimizedImage components

**Status**: 🟡 Acceptable but check API payload size

### News (`News.tsx`)

**Current state**: Lazy-loaded - correct

**Issues**:
1. Dynamic content loading
2. May have large image payloads

**Status**: 🟡 Acceptable

---

## Optimization Recommendations

### Phase 1: Critical (Immediate Impact)

| Optimization | Est. LCP Savings | Est. TBT Savings | Priority |
|-------------|---------------|----------------|---------------|----------|
| Add `<link rel="preload">` for LCP image | 300-500ms | — | P0 |
| Defer Three.js to after LCP | 200-400ms | 300ms | P0 |
| Remove/reduce blur on background | 100-200ms | — | P0 |
| Add `content-visibility: auto` | — | 50-100ms | P1 |

### Phase 2: High Priority

| Optimization | Est. TBT Savings | Priority |
|-------------|----------------|----------|
| Lazy-load Sentry chunks | 200-300ms | P1 |
| Defer googletagmanager | 150-200ms | P1 |
| Remove unused framer-motion | 50-100ms | P2 |

### Phase 3: Medium Priority

| Optimization | Est. Savings | Priority |
|-------------|--------------|----------|
| Optimize image quality to 75% | 50-100KB | P2 |
| Add performance budgets | N/A | P2 |
| Enable partial prerendering | 500ms+ TBT | P3 |

---

## Expected Results After Full Remediation

| Metric | Current | Target | Est. After Fix |
|--------|---------|--------|---------------|
| LCP | 4.3s | 2.5s | 2.2-2.8s |
| TBT | 1,140ms | 200ms | 300-500ms |
| TTI | 4.4s | 3.8s | 3.0-3.5s |
| Speed Index | 4.2s | 2.0s | 2.5-3.0s |
| Score | 39/100 | 90/100 | 60-75/100 |

---

## Action Items

1. **Add Hero LCP preload** in `page.tsx` or `Hero.tsx` with `<link rel="preload">`
2. **Check Three.js imports** - ensure not imported in Hero main flow
3. **Reduce blur layers** in Hero background
4. **Apply content-visibility** to deferred sections
5. **Review bundle analysis** - reduce three.js and sentry payloads

---

*Report generated: 2026-04-24*  
*Audit ID: lighthouse-homepage-20260424*