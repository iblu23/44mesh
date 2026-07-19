# Cross-Device Luxury Performance Enhancement Plan

Date: 2026-03-29  
Owner: ALIEN Engineering + Performance + Design  
Status: Implemented (Wave 1-3 delivered, monitoring in progress)

## Implementation Snapshot (2026-03-29)

This document has been updated from proposal mode to implementation record mode.

Delivered in production codebase:

1. Wave 1: route budgets, CI assertions, critical-path hero and glass constraints.
2. Wave 2: unified motion tokens, device-class media policy, premium session behavior, thermal downshift.
3. Wave 3: network-aware predictive prefetch, luxury RUM scoring, segmented analytics events, matrix regression automation.

Latest validation pass completed successfully:

- TypeScript typecheck: pass
- ESLint: pass
- Production build: pass

## 1. Objective

Deliver a premium "luminous clinical luxury" experience across desktop browsers, tablets, iPhones, and Android devices with two non-negotiables:

1. Fast loading and fast interaction startup
2. Smooth, elegant motion that feels expensive and intentional

This plan assumes many users have good hardware, so we optimize for high-fidelity by default while preserving adaptive safeguards.

## 2. Success Metrics (Luxury-Focused)

### Core Performance Targets

- LCP: less than 1.8s global, less than 1.4s on premium desktop and flagship mobile
- INP: less than 150ms p75 on all key landing and booking routes
- CLS: less than 0.05
- Visual smoothness: 60fps target, minimum 55fps for premium mode

### Experience Quality Targets

- Hero animation starts within 150ms after first paint
- No visible jank during first 5 seconds of interaction
- No layout jumps when media and fonts load
- Glassmorphism remains visually consistent across Blink, WebKit, and Gecko

## 3. Current Strengths To Build On

- Existing adaptive performance stack and orchestration in `src/lib/performance/`
- Browser and feature detection utilities in `src/utils/browserDetection.ts`
- Optimized image formats and responsive sizes in `next.config.ts`
- Manifest and install metadata in `public/manifest.json`
- Security and cache headers already defined in `next.config.ts` and `public/_headers`

## 4. Priority Strategy (Execution Record)

## Priority 0 (Completed)

1. Hero critical-path optimization by browser engine
2. Animation budget hard-limits for initial load window
3. Better asset warmup for high-probability interactions
4. Route-level performance budgets in CI

## Priority 1 (Completed)

1. Engine-specific glass rendering refinements
2. Motion token unification with strict duration and easing ranges
3. Device-class specific image and video policy tuning
4. GPU and memory health safeguards for long sessions

## Priority 2 (Completed)

1. Premium mode personalization by session history
2. Predictive prefetch for conversion-critical flows
3. Browser- and device-segmented visual quality analytics dashboards

## 5. Platform-Specific Enhancement Recommendations

## A. Desktop Browsers (Chrome, Edge, Firefox, Safari)

### Goals

- Keep 60fps during hero and section transitions
- Preserve glass depth without overloading GPU
- Maximize perceived instant response on navigation and hover

### Enhancements

1. Split hero motion timeline into two phases:

- Phase 1 (0-1200ms): opacity and transform only
- Phase 2: optional effects (parallax bloom, fine grain, layered glow)

2. Enforce compositing-safe animation properties:

- Animate only transform and opacity in first interaction window
- Delay expensive filter/blur transitions until idle or post-interaction

3. Add desktop preconnect and early hints for high-value assets:

- Hero background media
- Primary navigation destinations
- Booking entry route modules

4. Firefox-specific polish pass:

- Reduce nested blur layers in heavy sections
- Prefer simplified gradient overlays where filter cost spikes

5. Safari desktop tuning:

- Use pseudo-layer fallback earlier for deep glass stacks
- Limit concurrent backdrop-filter surfaces in viewport

## B. Tablets (iPad + Android tablets)

### Goals

- Keep premium visual depth with stable 55-60fps
- Avoid touch latency and scroll hitching

### Enhancements

1. Tablet-specific animation density profile:

- Reduce simultaneous animated elements by about 20 percent vs desktop
- Keep hero signature motion but stagger secondary reveals

2. Input and scroll smoothness policy:

- Ensure passive listeners for gesture-heavy surfaces
- Defer non-essential observers until first idle window

3. Adaptive media quality:

- Keep visual quality high on retina tablets
- Cap decode pressure by preferring appropriately sized responsive variants

4. Orientation-aware layout stabilization:

- Precompute critical spacing for both portrait and landscape
- Prevent reflow-heavy recalculation during orientation changes

## C. iPhone (iOS Safari + Chromium wrappers)

### Goals

- Preserve luxury feel with WebKit constraints
- Keep thermal load controlled during long interactions

### Enhancements

1. WebKit-first glass pipeline:

- Favor lightweight pseudo-layer glass in dense sections
- Restrict full backdrop blur to top-priority components

2. Interaction-first scheduling:

- Prioritize tap and scroll response above decorative motion
- Push non-critical animation orchestration to idle slots

3. iPhone media policy:

- AVIF/WebP where supported with JPEG fallback
- Aggressive srcset correctness to avoid oversized downloads

4. Font and text rendering stabilization:

- Ensure premium typography loads without flash-induced jump
- Keep fallback metrics aligned to minimize CLS

5. Battery and thermals:

- Downshift micro-motion intensity after sustained high interaction time
- Keep hero quality visually premium while reducing continuous GPU churn

## D. Android Phones (Chrome, Samsung Internet, Edge, Firefox)

### Goals

- Keep premium visuals on flagship hardware
- Avoid long-tail fragmentation regressions

### Enhancements

1. Device-tier aware defaults:

- Flagship Android: premium mode enabled quickly
- Mid Android: balanced mode with nearly identical visual output

2. GPU safety rails:

- Cap concurrent blur-heavy layers when FPS trend drops
- Reduce shader-like effects before reducing core design quality

3. Network-aware luxury loading:

- On strong 5G/Wi-Fi, keep richer hero assets
- On weaker links, prioritize structural paint then upscale secondary assets

4. Samsung Internet compatibility pass:

- Validate backdrop and blend behavior against target devices
- Provide deterministic fallback tokens for edge CSS features

## 6. Unified Animation Guidance (Luxury Motion System)

### Motion Principles

- Elegant and restrained, never busy
- One focal animation at a time per viewport region
- Fast enough to feel premium, slow enough to feel deliberate

### Recommended Timing Tokens

- Micro interactions: 140-220ms
- Section reveals: 260-420ms
- Hero layered reveals: 400-900ms total sequence

### Recommended Easing Tokens

- Standard: cubic-bezier(0.22, 0.61, 0.36, 1)
- Entrance emphasis: cubic-bezier(0.16, 1, 0.3, 1)
- Exit quick: cubic-bezier(0.4, 0, 1, 1)

### Performance Guardrails

- Initial 2 seconds: transform and opacity first
- Keep high-cost filters below hard concurrency thresholds
- Drop decorative layers before touching core content animation

## 7. Loading Strategy For Luxury Perception

1. Above-the-fold first paint discipline:

- Inline only critical style subset for hero shell and header
- Defer non-critical style bundles and below-fold scripts

2. Predictive navigation performance:

- Prefetch top conversion routes based on intent signals
- Warm booking route code/data on strong interaction confidence

3. Visual continuity placeholders:

- Geometry-matched skeletons for all media-heavy components
- Never reveal empty containers

4. Third-party script governance:

- Delay analytics and optional integrations until user-ready state
- Keep hard budget for third-party main-thread time

## 8. Implementation Status (Delivered)

## Wave 1 (Delivered)

1. Route-level Lighthouse budgets implemented and asserted in CI

- Budgets defined for LCP/INP/CLS and enforced in automated scripts and workflows.
- Route coverage includes home, services, contact, and booking pages.

2. First-load animation policy implemented for hero-critical rendering window

- Early motion is transform/opacity-first.
- Expensive effects are deferred until idle/post-interaction phases.

3. Browser-engine-aware glass caps implemented

- Engine detection and caps for blur/layer usage shipped.
- Gecko/WebKit fallback behavior is enforced to prevent unstable heavy blur stacks.

4. Media selection policy improved for route and device context

- Optimized image source sizing and quality strategy updated for better decode and transfer balance.

## Wave 2 (Delivered)

1. Motion token system rolled out across landing and booking flows

- Timing and easing tokens added and consumed in interactive surfaces.
- Touch-safe/fine-pointer-safe hover behaviors applied to reduce accidental heavy transitions on mobile.

2. Session-based premium-mode acceleration delivered

- Cookie-backed premium hinting is now available for repeat users on high-end profiles.

3. Segmented analytics foundation delivered

- Browser engine, browser family, route segment, and device segment event dimensions are emitted.

4. Thermal-aware downshift delivered

- RAF-based thermal governor now reduces motion budget under sustained high interaction + FPS pressure.

## Wave 3 (Delivered)

1. Conversion-aware predictive prefetch model delivered

- Network-aware profile logic added at proxy/middleware response level.
- Intent-based client prefetch warms booking-critical routes on pointer/focus/touch intent.

2. Continuous luxury smoothness scoring delivered

- Custom luxury RUM monitor tracks FPS, scroll FPS, thermal state, interaction pressure, and luxury score.
- RUM samples are emitted as segmented analytics events.

3. Automated cross-browser/device regression suite delivered

- Playwright matrix expanded across desktop/tablet/mobile classes.
- Performance regression spec added for LCP/CLS/INP/FPS and booking interaction budget.
- New CI workflow runs matrix tests and Lighthouse budget assertions.

## 9. Validation Matrix

### Desktop

- Chrome latest (Windows/macOS)
- Edge latest (Windows)
- Firefox latest (Windows/macOS)
- Safari latest (macOS)

### Tablets

- iPad Safari (latest iPadOS)
- Android tablet Chrome (latest)

### Mobile

- iPhone Safari (latest iOS + one previous)
- Android Chrome (latest + one previous)
- Samsung Internet (latest)
- Firefox Android (latest)

### Test Types

- Lighthouse CI per route class
- Real-device fps and thermal profiling for hero and long scroll
- INP stress testing on booking and admin critical interactions
- Visual consistency checks for glass layers and typography

### Current Automation Coverage (Implemented)

- Playwright projects for desktop/tablet/mobile classes including Chrome/Edge emulation, Firefox, Safari/WebKit, iPhone, and Android profiles.
- Lighthouse route budget assertions in CI for route-device pairs.
- Artifact retention enabled for Playwright and Lighthouse outputs for regression triage.

### Dedicated Native Parity Lanes (Added)

- Native Edge lane: real Microsoft Edge binary (`channel: msedge`) on Windows CI runner.
- Samsung lane: dedicated self-hosted Samsung device lane via remote Playwright endpoint (no Chromium UA emulation).
- Both lanes are feature-flagged to avoid accidental blocking when dedicated infrastructure secrets/variables are not configured.

## 10. Risks And Mitigations

1. Risk: Premium effects degrade fps on specific engines

- Mitigation: engine-specific quality caps with consistent visual language

2. Risk: Over-aggressive optimization hurts luxury feel

- Mitigation: degrade computation before degrading visual hierarchy

3. Risk: Mobile thermals during long sessions

- Mitigation: gradual micro-motion downshift while preserving brand polish

4. Risk: Third-party script drift inflates INP

- Mitigation: strict budget and deferred loading governance

5. Risk: Browser emulation may differ from native engine behavior

- Mitigation: treat matrix emulation as baseline protection; augment with periodic native-device verification for critical funnels.

## 11. Definition Of Done

The enhancement program is complete when:

1. All target routes meet LCP, INP, CLS thresholds per platform segment
2. Premium mode maintains stable 55-60fps on high-end desktop and flagship mobile
3. Cross-browser visual parity is verified for core glass and typography surfaces
4. CI budgets prevent regression automatically
5. RUM dashboard confirms sustained gains over 30 days

Status against DoD as of 2026-03-29:

1. Route budgets and CI guards: complete
2. Premium adaptive motion and thermal controls: complete
3. Cross-browser/device matrix automation: complete (with emulation caveat)
4. Deferred analytics and non-empty loading placeholders: complete
5. 30-day sustained RUM confirmation window: in progress

## 12. Executive Recommendation

Maintain current implementation and shift focus to operational hardening:

1. Track the next 30 days of segmented RUM and enforce regression alerts on luxury score and INP.
2. Add periodic native-device spot checks (especially Safari iPhone and Samsung Internet) to complement CI emulation.
3. Continue threshold tuning only when supported by production telemetry trends, not one-off CI variance.
