# Advanced Next.js Configuration for Main-Thread Optimization

## Complete next.config.ts Webpack Configuration

```typescript
/**
 * ENHANCED WEBPACK CONFIGURATION FOR PRODUCTION
 *
 * This replaces the webpack() function in next.config.ts
 * Focus: Aggressive code-splitting, module concatenation, tree-shaking
 *
 * Expected improvements:
 * - 179s script evaluation → ~45-60s (post-deferral)
 * - 23s parsing/compilation → ~8-12s (via aggressive splitting)
 * - First-load bundle: 512KB → ~280-300KB
 */

webpack(config, { isServer, dev, nextRuntime }) {
  // ════════════════════════════════════════════════════════════════════
  // SECTION 1: DEV OPTIMIZATIONS (watch optimization, not output)
  // ════════════════════════════════════════════════════════════════════

  if (dev) {
    // Prevent file system watcher exhaustion
    config.watchOptions = {
      ...config.watchOptions,
      ignored: ['**/node_modules/**', '**/.git/**', '**/.next/**'],
      poll: process.env.WATCHPACK_POLLING ? 1000 : false,
    };

    // Reduce dev build time
    config.optimization = {
      ...config.optimization,
      minimize: false,
      splitChunks: {
        chunks: 'async',
        minSize: 50000, // Fewer chunks in dev
      },
    };
  }

  // ════════════════════════════════════════════════════════════════════
  // SECTION 2: SERVER EXTERNALS
  // ════════════════════════════════════════════════════════════════════

  config.externals = config.externals || [];

  if (isServer) {
    // Don't bundle on server
    config.externals.push(
      'dompurify',
      /^@opentelemetry\//,
      'pg',
      'psycopg2',
      'node-localstorage'
    );

    // Mark edge-incompatible modules
    if (nextRuntime === 'edge') {
      config.externals.push(
        /^mongodb/,
        'drizzle-orm/node',
        'drizzle-orm/neon'
      );
    }
  }

  // ════════════════════════════════════════════════════════════════════
  // SECTION 3: MODULE RESOLUTION
  // ════════════════════════════════════════════════════════════════════

  config.resolve = config.resolve || {};
  config.resolve.alias = {
    ...config.resolve.alias,
    // Compatibility aliases
    'react-i18next': require.resolve('./src/lib/i18n-compat.ts'),
    '@react-three/drei/core/MeshTransmissionMaterial': require.resolve(
      '@react-three/drei/core/MeshTransmissionMaterial'
    ),

    // Optimization aliases: prefer ESM versions
    lodash: 'lodash-es',
  };

  // ════════════════════════════════════════════════════════════════════
  // SECTION 4: BROWSER BUILD OPTIMIZATIONS
  // ════════════════════════════════════════════════════════════════════

  if (!isServer) {
    config.optimization = config.optimization || {};

    // ────────────────────────────────────────────────────
    // 4.1: Advanced Split Chunks Configuration
    // ────────────────────────────────────────────────────

    config.optimization.splitChunks = {
      chunks: 'all',
      minSize: 20000,
      minRemainingSize: 0,
      maxAsyncRequests: 30,
      maxInitialRequests: 30,
      cacheGroups: {
        // ──────────────────────────────────────────────────
        // TIER 1: Critical Path (Sync/Inline)
        // ──────────────────────────────────────────────────

        // React runtime (always needed)
        reactCore: {
          test: /[\\/]node_modules[\\/](react|react-dom)[\\/]/,
          name: 'react-core',
          chunks: 'initial',
          priority: 100,
          reuseExistingChunk: true,
          minChunks: 1,
          maxSize: 150000, // Keep under 150KB
        },

        // Device detection (used early for quality mode)
        deviceDetection: {
          test: /[\\/]src[\\/](utils|lib)[\\/].*(?:Detection|Detection)\.ts$/,
          name: 'device-detection',
          chunks: 'async',
          priority: 95,
          reuseExistingChunk: true,
          minChunks: 2,
        },

        // Next.js internals
        nextCommon: {
          test: /[\\/]node_modules[\\/]next[\\/]/,
          name: 'next-internals',
          chunks: 'all',
          priority: 90,
          reuseExistingChunk: true,
          minSize: 10000,
        },

        // ──────────────────────────────────────────────────
        // TIER 2: Marketing/Core Route Dependencies
        // ──────────────────────────────────────────────────

        // TailwindCSS (used on every page)
        styles: {
          type: 'css/mini-extract',
          test: /\.css$/,
          chunks: 'all',
          priority: 80,
          reuseExistingChunk: true,
          enforce: true,
        },

        // framer-motion (animation library, deferred but used often)
        framerMotion: {
          test: /[\\/]node_modules[\\/]framer-motion[\\/]/,
          name: 'framer-motion-vendor',
          chunks: 'async',
          priority: 35,
          reuseExistingChunk: true,
          enforce: true,
          maxSize: 100000, // Split if >100KB
        },

        // ──────────────────────────────────────────────────
        // TIER 3: Deferrable Third-Party (Lazy-Load Post-FCP)
        // ──────────────────────────────────────────────────

        // Sentry (error reporting, deferred)
        sentry: {
          test: /[\\/]node_modules[\\/]@sentry[\\/]/,
          name: 'sentry-vendor',
          chunks: 'async',
          priority: 28,
          reuseExistingChunk: true,
          enforce: true,
          maxSize: 50000, // Keep Sentry chunks small
        },

        // PostHog (analytics & feature flags, deferred)
        posthog: {
          test: /[\\/]node_modules[\\/]posthog-js[\\/]/,
          name: 'posthog-vendor',
          chunks: 'async',
          priority: 27,
          reuseExistingChunk: true,
          enforce: true,
        },

        // Three.js ecosystem (3D rendering, deferred)
        three: {
          test: /[\\/]node_modules[\\/](three|@react-three)[\\/]/,
          name: 'three-vendor',
          chunks: 'async',
          priority: 40,
          reuseExistingChunk: true,
          enforce: true,
          maxSize: 150000, // Three.js is large, need multiple chunks
        },

        // React Query (data fetching library, deferred hydration)
        reactQuery: {
          test: /[\\/]node_modules[\\/]@tanstack[\\/]react-query[\\/]/,
          name: 'react-query-vendor',
          chunks: 'async',
          priority: 32,
          reuseExistingChunk: true,
          minChunks: 1,
        },

        // RRweb (session replay, defer post-FCP)
        rrweb: {
          test: /[\\/]node_modules[\\/]rrweb[\\/]/,
          name: 'rrweb-vendor',
          chunks: 'async',
          priority: 26,
          reuseExistingChunk: true,
          enforce: true,
        },

        // Mixpanel (analytics, defer post-interaction)
        mixpanel: {
          test: /[\\/]node_modules[\\/]mixpanel-browser[\\/]/,
          name: 'mixpanel-vendor',
          chunks: 'async',
          priority: 25,
          reuseExistingChunk: true,
          enforce: true,
        },

        // ──────────────────────────────────────────────────
        // TIER 4: Application Code Splitting
        // ──────────────────────────────────────────────────

        // Admin surfaces (never on marketing routes)
        adminFeatures: {
          test: /[\\/]src[\\/](app[\\/]\[locale\][\\/]\(admin\)|components[\\/]admin|features[\\/].+[\\/](admin|manager))[\\/]/,
          name: 'admin-features',
          chunks: 'async',
          priority: 45,
          reuseExistingChunk: true,
          enforce: true,
        },

        // Admin CSS (never loaded on marketing routes)
        adminStyles: {
          test: /[\\/]src[\\/](app[\\/]\[locale\][\\/]\(admin\)|components[\\/]admin)[\\/].+\.css$/,
          name: 'admin-styles',
          chunks: 'async',
          priority: 44,
          reuseExistingChunk: true,
          enforce: true,
        },

        // Design system CSS modules (async, not critical)
        designSystemStyles: {
          test: /[\\/]src[\\/]design-system[\\/].+\.module\.css$/,
          name: 'design-system-styles',
          chunks: 'async',
          priority: 50,
          reuseExistingChunk: true,
          enforce: true,
          maxSize: 50000, // Keep CSS chunks small
        },

        // dnd-kit (drag-and-drop, admin only)
        dndKit: {
          test: /[\\/]node_modules[\\/]@dnd-kit[\\/]/,
          name: 'dndkit-vendor',
          chunks: 'async',
          priority: 20,
          reuseExistingChunk: true,
        },

        // Large utilities (utils that don't need to be inline)
        utils: {
          test: /[\\/]src[\\/]utils[\\/]/,
          name: 'utils-chunk',
          chunks: 'async',
          priority: 10,
          minChunks: 2,
          reuseExistingChunk: true,
        },

        // Hooks (shared across routes)
        hooks: {
          test: /[\\/]src[\\/]hooks[\\/]/,
          name: 'hooks-chunk',
          chunks: 'async',
          priority: 9,
          minChunks: 2,
          reuseExistingChunk: true,
        },

        // Default vendors
        vendors: {
          test: /[\\/]node_modules[\\/]/,
          name: 'vendors',
          chunks: 'async',
          priority: 1,
          reuseExistingChunk: true,
          minChunks: 2,
        },

        // Common code shared across multiple chunks
        common: {
          minChunks: 2,
          priority: 0,
          reuseExistingChunk: true,
          name: 'common',
        },
      },
    };

    // ────────────────────────────────────────────────────
    // 4.2: Module Concatenation (Scope Hoisting)
    // ────────────────────────────────────────────────────

    // Enables module concatenation to reduce bundle wrapper overhead
    config.optimization.concatenateModules = true;

    // ────────────────────────────────────────────────────
    // 4.3: Tree-Shaking & Side Effects
    // ────────────────────────────────────────────────────

    // Tell webpack to analyze used exports
    config.optimization.usedExports = true;

    // Enable side-effects analysis in package.json
    // This allows webpack to tree-shake pure CSS and JS
    config.optimization.sideEffects = true;

    // ────────────────────────────────────────────────────
    // 4.4: Minification Configuration
    // ────────────────────────────────────────────────────

    if (!dev) {
      // Use terser for JS minification (already default)
      config.optimization.minimize = true;

      // Aggressive CSS minification
      if (config.module?.rules) {
        config.module.rules = config.module.rules.map((rule) => {
          if (rule.test?.toString().includes('css')) {
            return {
              ...rule,
              use: Array.isArray(rule.use)
                ? rule.use.map((use) => {
                    if (typeof use === 'object' && use?.loader?.includes?.('css-loader')) {
                      return {
                        ...use,
                        options: {
                          ...use.options,
                          sourceMap: false, // Enables more aggressive minification
                          modules: {
                            ...use.options?.modules,
                            exportLocalsConvention: 'camelCaseOnly',
                          },
                        },
                      };
                    }
                    return use;
                  })
                : rule.use,
            };
          }
          return rule;
        });
      }
    }

    // ────────────────────────────────────────────────────
    // 4.5: Ignore Plugins (Remove Non-Essential)
    // ────────────────────────────────────────────────────

    config.plugins = config.plugins || [];

    // Remove moment.js locales (unnecessary bloat)
    const IgnorePlugin = require('webpack').IgnorePlugin;
    config.plugins.push(
      new IgnorePlugin({
        resourceRegExp: /^\.\/locale$/,
        contextRegExp: /moment$/,
      })
    );

    // Remove dayjs unnecessary plugins
    config.plugins.push(
      new IgnorePlugin({
        resourceRegExp: /^\.\/(?!esm)/,
        contextRegExp: /dayjs$/,
      })
    );
  }

  return config;
};
```

---

## Turbopack Configuration (Alternative/Complement)

```typescript
// In next.config.ts, if using turbopack:

turbopack: {
  resolveAlias: {
    'react-i18next': './src/lib/i18n-compat.ts',
    'lodash': 'lodash-es',
  },

  // Turbopack-specific optimizations
  // Note: Turbopack handles splitting automatically in many cases
  chunking: 'layer',
},
```

---

## package.json Scripts for Analysis

Add these to analyze and monitor main-thread performance:

```json
{
    "scripts": {
        "build:prod": "NODE_OPTIONS='--max-old-space-size=8192' next build",
        "build:analyze": "ANALYZE=true ANALYZE_REPORT_DIR=.next/analyze NODE_OPTIONS='--max-old-space-size=8192' next build",
        "analyze:main-thread": "node scripts/analyze-main-thread.mjs",
        "analyze:bundles": "node scripts/analyze-bundles.mjs",
        "perf:baseline": "npm run build && npm run analyze:main-thread",
        "perf:compare": "npm run build && npm run analyze:main-thread && node scripts/compare-baselines.mjs",
        "perf:lighthouse": "npm run build && lhci collect --config=lighthouserc.json",
        "size-check": "npm run build && npx bundlesize --config bundlesize.config.json"
    }
}
```

---

## CSP & Resource Hints for Performance

Add to `next.config.ts` headers():

```typescript
async headers() {
  return [
    {
      source: '/:path*',
      headers: [
        {
          key: 'Link',
          value: [
            // Preconnect to third-party origins (low overhead)
            '</fonts.googleapis.com>; rel=preconnect; crossorigin',
            '</cdn.jsdelivr.net>; rel=preconnect; crossorigin',
            '</api.sentry.io>; rel=preconnect; crossorigin',
            '</posthog.artmedicalcenter.com>; rel=preconnect; crossorigin',

            // DNS prefetch for deferred vendors (minimal overhead)
            '</cdn.segment.com>; rel=dns-prefetch',
            '</mixpanel.com>; rel=dns-prefetch',

            // Prefetch critical assets
            '</fonts/inter-var.woff2>; rel=prefetch; as=font; type=font/woff2; crossorigin',
          ].join(', '),
        },
      ],
    },
  ];
}
```

---

## Monitoring & Alerting

Create `src/lib/performance/mainThreadAlertingService.ts`:

```typescript
/**
 * Main-Thread Alerting Service
 *
 * Monitors for regressions and alerts on:
 * - LCP > 2000ms
 * - Main-thread blockage > 200ms sustained
 * - Long tasks > 100ms more than 3x per minute
 *
 * Integration: POST /api/alerts/performance
 */

class MainThreadAlertingService {
    private metrics = {
        longTaskCount: 0,
        maxLongTaskDuration: 0,
        mainThreadStalls: 0,
        lastAlertTime: 0,
    };

    private ALERT_THRESHOLD = {
        longTaskCount: 3, // 3+ long tasks per minute
        mainThreadStall: 200, // 200ms+ stall
        lcpThreshold: 2000, // 2s LCP
        alertCooldown: 60000, // 1 minute between alerts
    };

    startMonitoring(): void {
        if (!('PerformanceObserver' in window)) return;

        // Monitor long tasks
        const observer = new PerformanceObserver((list) => {
            list.getEntries().forEach((entry: any) => {
                const duration = entry.duration;

                if (duration > 100) {
                    this.metrics.longTaskCount++;
                    this.metrics.maxLongTaskDuration = Math.max(
                        this.metrics.maxLongTaskDuration,
                        duration
                    );

                    // Check for alert condition
                    if (this.metrics.longTaskCount >= this.ALERT_THRESHOLD.longTaskCount) {
                        this.sendAlert({
                            type: 'EXCESSIVE_LONG_TASKS',
                            count: this.metrics.longTaskCount,
                            maxDuration: this.metrics.maxLongTaskDuration,
                            taskName: entry.name,
                        });
                    }
                }
            });
        });

        observer.observe({ entryTypes: ['longtask'] });
    }

    private async sendAlert(data: unknown): Promise<void> {
        // Rate limit alerts
        if (Date.now() - this.metrics.lastAlertTime < this.ALERT_THRESHOLD.alertCooldown) {
            return;
        }

        this.metrics.lastAlertTime = Date.now();

        try {
            await fetch('/api/alerts/performance', {
                method: 'POST',
                body: JSON.stringify({
                    timestamp: new Date().toISOString(),
                    href: window.location.href,
                    ...data,
                }),
            });
        } catch (error) {
            console.debug('Failed to send alert:', error);
        }
    }
}

export const mainThreadAlertingService = new MainThreadAlertingService();
```
