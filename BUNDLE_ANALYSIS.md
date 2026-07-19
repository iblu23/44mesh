# Webpack Bundle Analysis Summary

**Build Date:** Sun Apr 26 2026  
**Next.js Version:** 16.2.1  
**Build Time:** 2.2min (compile) + 42s (TypeScript)

---

## Total Build Size

| Metric | Size |
|--------|------|
| `.next/` total | **1.2 GB** |
| Static assets | **11 MB** (171 chunks) |

> Note: Large build size is expected for dev/profiling builds. Production deployment uses `.next/` with minimal static assets.

---

## Client-Side Bundle Analysis (Top 30 Chunks)

| Rank | Chunk | Size | Notes |
|------|-------|------|-------|
| 1 | `three-vendor-0bc7ac53.js` | 372 KB | Three.js core (lazy) |
| 2 | `three-vendor-0e42d12b.js` | 348 KB | Three.js core (lazy) |
| 3 | `4bd1b696-7281820e82fc5615.js` | 196 KB | Main app bundle |
| 4 | `framework-36598b9c.js` | 172 KB | React/Next.js framework |
| 5 | `three-vendor-6cb1e383.js` | 144 KB | Three.js helpers (lazy) |
| 6 | `polyfills-42372ed130431b0a.js` | 112 KB | Core polyfills |
| 7 | `62628.7ca71e8a2ddbf52c.js` | 88 KB | Dynamic import |
| 8 | `52279.f31845ed21a1f1be.js` | 88 KB | Dynamic import |
| 9 | `29112.ef2e04d717a446d6.js` | 80 KB | Dynamic import |
| 10 | `admin-bundle-77d81517.js` | 76 KB | Admin chunk |
| 11-12 | Admin bundles | 72 KB each | Admin chunk |
| 13 | `29956.d40219050738acaa.js` | 72 KB | Dynamic import |
| 14-15 | Admin bundles | 68 KB each | Admin chunk |
| 16 | `99280-66c59a362ae4d01d.js` | 60 KB | Dynamic import |
| 17 | `54160.80ccd2755ade0dfc.js` | 60 KB | Dynamic import |
| 18-22 | Admin bundles | 56 KB each | Admin chunk |
| 23 | `40472-de07bf8c29e84e1b.js` | 56 KB | Dynamic import |
| 24-30 | Various | 48-52 KB | Dynamic imports |

### Key Observations

1. **Three.js dominates** - Three vendor chunks account for ~864 KB (372+348+144 KB)
   - Already lazy-loaded correctly via `adaptiveQuality.tsx`
   - Could consider separate WebGL quality modes to reduce further

2. **Admin bundle fragmentation** - Many small admin chunks (56-76 KB each)
   - Indicates dynamic imports working but chunk count high
   - Consider `splitChunks` optimization in Next.js config

3. **Core framework** - `framework-*.js` at 172 KB is acceptable for React 19

4. **Polyfills** - 112 KB includes all ES2020+ features

---

## Server Bundle Sizes

| Chunk | Size |
|-------|------|
| `chunks/4257.js` | 512 KB |
| `page_client-reference-manifest.js` | 412 KB |
| `chunks/6650.js` | 356 KB |
| `chunks/4245.js` | 312 KB |
| `chunks/4741.js` | 148 KB |
| `chunks/5617.js` | 120 KB |

---

## Route Count

- **170+ routes** generated (includes internationalization variants)
- Static/dynamic mix shows proper SSR/ISR configuration

---

## Bundle Report Files

Generated in `.next/analyze/`:

- `client.html` - Client-side bundle treemap (1.38 MB)
- `edge.html` - Edge function bundles (275 KB)
- `nodejs.html` - Server bundles (2.67 MB)

---

## Recommendations

1. **Three.js lazy loading** - Already implemented, verify on pages that need WebGL only
2. **Admin code splitting** - Consider coalescing admin chunks via `splitChunks`
3. **Bundle analyzer** - Open `.next/analyze/client.html` in browser for interactive treemap

---

## Build Configuration Used

```bash
ANALYZE=true 
ANALYZE_REPORT_DIR=.next/analyze 
NODE_OPTIONS='--max-old-space-size=6144' 
next build --webpack
```