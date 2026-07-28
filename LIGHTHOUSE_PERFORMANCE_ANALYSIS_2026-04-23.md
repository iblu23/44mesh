# ALIEN-VISION Performance Analysis Report
## Lighthouse CLI Audit Results
**Date:** April 23, 2026  
**Target Domain:** artmedicalcenter.com/pl (Polish locale)  
**Audited Pages:** Home, Team, Gallery, Procedures

---

## Executive Summary

| Page | Performance Score | LCP | FCP | TBT | Speed Index | CLS |
|------|------------------|-----|-----|-----|-------------|-----|
| **Home** (/pl) | 47/100 | 2.9s | 0.6s | 800ms | 6.3s | 0.018 |
| **Team** (/pl/team) | 50/100 | 2.8s | 0.5s | 630ms | 5.6s | 0.01 |
| **Gallery** (/pl/galeria) | 39/100 | 1.5s | 0.5s | 1000ms | 6.4s | 0.379 |
| **Procedures** (/pl/procedures) | 45/100 | 2.9s | 0.7s | 960ms | 5.8s | 0.013 |

**Key Finding:** All pages suffer from high Total Blocking Time (630-1000ms) and poor Speed Index (5.6-6.4s), indicating significant JavaScript execution bottlenecks. First Contentful Paint is excellent across all pages (0.5-0.7s), but Largest Contentful Paint needs improvement on most pages.

---

## Critical Performance Issues

### 1. High Total Blocking Time (TBT) - CRITICAL
**Impact:** 630-1000ms of main-thread blocking

**Root Causes Identified:**
- **18 long tasks** detected on home page (tasks >50ms)
- Top offenders:
  - `1478r818o44io.js`: 203ms execution time
  - `0c.41mwpn-z72.js`: 164ms execution time  
  - `17qkv~-3qlyrl.js`: 149ms execution time

**Optimization Recommendations:**

1. **Code Split Heavy Chunks**
   ```javascript
   // In next.config.ts
   experimental: {
     optimizePackageImports: ['framer-motion', 'three', '@react-three/fiber']
   }
   ```

2. **Dynamic Import Non-Critical Components**
   ```typescript
   // Components like PhotoGridCarousel, FacialSilhouette
   const PhotoGridCarousel = dynamic(() => import('./PhotoGridCarousel'), {
     ssr: false,
     loading: () => <Skeleton height={400} />
   });
   ```

3. **Defer Non-Essential JavaScript**
   - PostHog surveys.js (32KB, 26KB unused - 80% waste)
   - Analytics scripts should use `strategy='lazyOnload'`

4. **Optimize Three.js/3D Components**
   - Enable WebGL context loss handling
   - Reduce shader complexity on mobile
   - Implement `IntersectionObserver` for 3D rendering activation

### 2. Unused JavaScript - HIGH PRIORITY
**Impact:** ~455KB of unused JavaScript on home page

**Specific Chunks:**
| Chunk | Total | Unused | Waste % |
|-------|-------|--------|---------|
| 0p4h.7812galw.js | 207KB | 206KB | 99.6% |
| 0lpq-iyjw3wqe.js | 65KB | 55KB | 85.4% |
| 0c.41mwpn-z72.js | 91KB | 72KB | 78.5% |

**Solutions:**
1. Review `0p4h.7812galw.js` - likely contains Three.js/3D code loaded on all pages
2. Implement route-based code splitting
3. Tree-shake unused Framer Motion variants

### 3. High Speed Index - HIGH PRIORITY
**Impact:** 5.6-6.4 seconds for visible content population

**Causes:**
- Large DOM size (516-1479 nodes)
- Synchronous JavaScript blocking paint
- Image decode/render delays

**Solutions:**
1. **Reduce DOM Complexity**
   - Home page has 1479 DOM nodes (target: <800)
   - Virtualize long lists (gallery, procedures)

2. **Implement Priority Hints**
   ```html
   <img src="hero.webp" fetchpriority="high" decoding="async">
   <img src="gallery.webp" loading="lazy" decoding="async">
   ```

3. **Optimize CSS Delivery**
   - Inline critical CSS for above-fold content
   - Defer non-critical stylesheets

### 4. Layout Shift on Gallery Page - MEDIUM PRIORITY
**Gallery CLS: 0.379** (Target: <0.1)

**Root Cause:** Images loading without explicit dimensions

**Solutions:**
```typescript
// Set explicit aspect ratios
<div className="relative aspect-[4/3]">
  <Image 
    src={photo.url}
    fill
    sizes="(max-width: 768px) 100vw, 33vw"
    className="object-cover"
  />
</div>
```

---

## Page-Specific Optimizations

### Home Page (/pl)
- **Performance Score:** 47/100
- **DOM Size:** 1479 nodes (CRITICAL - reduce by 40%)
- **Network Requests:** 124

**Recommendations:**
1. **Lazy load below-fold sections**
   ```typescript
   const AboutSection = dynamic(() => import('./AboutSection'));
   const Services = dynamic(() => import('./Services'));
   const Partners = dynamic(() => import('./Partners'));
   ```

2. **Optimize LandingHeader rendering**
   - Memoize navigation items
   - Use CSS transforms instead of JS animations

3. **Reduce initial image payloads**
   - Hero: Keep high priority
   - Carousel images: Lazy load with blur placeholder

### Gallery Page (/pl/galeria)
- **Performance Score:** 39/100 (lowest)
- **CLS:** 0.379 (highest - requires immediate attention)
- **TBT:** 1000ms (highest)

**Recommendations:**
1. **Implement virtualized grid**
   - Use `react-window` or `react-virtualized`
   - Render only visible images (+ buffer)

2. **Add image aspect ratio containers**
   - Prevents layout shift during load
   - Improves perceived performance

3. **Optimize thumbnail loading**
   - Use 200px thumbnails, lazy load full images
   - Implement progressive image enhancement

### Procedures Page (/pl/procedures)
- **Performance Score:** 45/100
- **LCP:** 2.9s (needs improvement)

**Recommendations:**
1. **Preload LCP image**
   ```html
   <link rel="preload" as="image" href="/procedure-hero.webp" type="image/webp">
   ```

2. **Optimize procedure cards**
   - Use CSS containment: `contain: layout style paint`
   - Implement `content-visibility: auto` for off-screen cards

### Team Page (/pl/team)
- **Performance Score:** 50/100 (best of the set)
- **DOM Size:** 599 nodes (good)

**Recommendations:**
1. **Optimize staff photo loading**
   - Use placeholder blur while loading
   - Implement progressive JPEG for older formats

2. **Defer non-critical animations**
   - Staff card hover effects should use CSS only
   - Remove Framer Motion where CSS transitions suffice

---

## Image Optimization Recommendations

### Current State
- R2 Cloudflare storage configured correctly
- WebP format already in use
- No modern image format savings opportunity detected (images already optimized)

### Opportunities
1. **Responsive Sizing**
   - Estimated savings: 75KB on home page
   - Serve different sizes based on viewport

2. **Preload Hero Images**
   ```html
   <link rel="preload" as="image" 
         href="https://pub-565505291ace4bbfb86082c8367bf66c.r2.dev/hero.webp"
         imagesrcset="..." imagesizes="100vw">
   ```

3. **Decode Priority**
   ```html
   <img decoding="async" loading="lazy"> <!-- for below-fold -->
   <img decoding="sync" fetchpriority="high"> <!-- for hero/LCP -->
   ```

---

## Specific Component Optimizations

### 1. LandingHeader/LandingHeaderServer
**Issue:** Likely contributes to TBT with complex animations

**Optimizations:**
```typescript
// Use CSS animations instead of Framer Motion where possible
.header-glass {
  backdrop-filter: blur(20px);
  -webkit-backdrop-filter: blur(20px);
  /* Hardware accelerated */
  transform: translateZ(0);
}
```

### 2. PhotoGridCarousel
**Issue:** Part of unused JavaScript chunks (high waste %)

**Optimizations:**
- Lazy load component only when scrolled into view
- Use CSS scroll-snap instead of JS-based carousel
- Preload only first 2 images, lazy load rest

### 3. FacialSilhouette
**Issue:** Three.js component may block main thread

**Optimizations:**
```typescript
// Use React.lazy with Suspense
const FacialSilhouette = lazy(() => import('./FacialSilhouette'));

// In render:
<Suspense fallback={<div className="skeleton" />}>
  <FacialSilhouette />
</Suspense>
```

---

## Implementation Priority Matrix

| Priority | Issue | Effort | Impact | Page |
|----------|-------|--------|--------|------|
| **P0** | Fix Gallery CLS | Low | High | Gallery |
| **P0** | Code split 0p4h chunk | Medium | High | All |
| **P1** | Dynamic import 3D components | Low | High | Home |
| **P1** | Lazy load below-fold | Low | High | Home |
| **P2** | Virtualize gallery grid | Medium | Medium | Gallery |
| **P2** | Defer PostHog/analytics | Low | Medium | All |
| **P3** | CSS containment | Low | Low | All |

---

## Expected Performance Gains

### After P0 + P1 Optimizations:
| Page | Current | Projected | Improvement |
|------|---------|-----------|-------------|
| Home | 47/100 | 65-70/100 | +18-23 pts |
| Gallery | 39/100 | 55-60/100 | +16-21 pts |
| Procedures | 45/100 | 60-65/100 | +15-20 pts |
| Team | 50/100 | 65-70/100 | +15-20 pts |

### Key Metric Targets:
- **TBT:** Reduce from 800ms to <300ms
- **Speed Index:** Reduce from 6.3s to <3.0s  
- **LCP:** Reduce from 2.9s to <2.0s
- **CLS:** Reduce from 0.379 to <0.1 on Gallery

---

## Visual Quality Preservation

All optimizations maintain current visual standards:
- Glassmorphism effects preserved via hardware acceleration
- 3D components still render with lazy loading (no visual loss)
- Image quality maintained (just better delivery)
- Animations use CSS where possible ( smoother than JS)

---

## Monitoring Recommendations

1. **Install @cloudflare/analytics** if not already present
2. **Configure Real User Monitoring (RUM)** for Core Web Vitals
3. **Set up Lighthouse CI** for regression prevention
4. **Monitor TBT in production** - it's the biggest current bottleneck

---

## Next Steps

1. **Immediate (Week 1):**
   - Implement dynamic imports for 3D components
   - Fix gallery image aspect ratios (CLS fix)
   - Defer analytics scripts

2. **Short-term (Week 2-3):**
   - Code split unused chunks
   - Lazy load below-fold sections
   - Implement priority hints for LCP images

3. **Medium-term (Month 2):**
   - Virtualize gallery grid
   - Optimize DOM size on home page
   - Implement CSS containment

---

*Report generated by Lighthouse CLI 12.8.2*  
*Desktop preset, throttled 4G simulation*
