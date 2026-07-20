# System 44 — Visual Effects Rendering Engine

**Cluster:** Design DNA (8th cluster, ported from `zanwei/design-dna`)
**Implementation:** `runtime/design_dna/generation.py`
**Probe:** `_run_visual_effects_rendering_probe()` in `ALIEN.py`
**Status:** ✅ Implemented

## Purpose

Applies a **Design DNA JSON** (produced by System 43) to content,
emitting a faithful implementation. Default output: self-contained
HTML/CSS/JS. Also supports `css-tokens` (just the `:root` block) and
`tailwind` (utility-first config).

This is the runtime counterpart to Phase 3 of the `zanwei/design-dna`
agent skill — the "Generate" phase.

## Pipeline (Phase 3 of the design-dna workflow)

```
DNA JSON + content → DesignDNAGenerator.generate() → HTML/CSS/JS
                          ↓
                    quality_check() → 13-point checklist report
```

## Technology-Tier Selection

The generator picks the tier from `visual_effects.overview.performance_tier`
and only loads the libraries implied by that tier:

| Tier | Libraries | Use When |
| ---- | --------- | -------- |
| `lightweight` | (none) | CSS animations, SVG SMIL, vanilla JS |
| `medium` | GSAP, Lottie | Canvas 2D, GSAP, Lottie, anime.js |
| `heavy` | Three.js, GSAP, Pixi.js | WebGL, custom GLSL, Pixi.js |

## Effect Implementations (9 templates)

| Effect | Key | Technology |
| ------ | --- | ---------- |
| Gradient animation | `background_effects.gradient-animation` | CSS @keyframes |
| Noise field | `background_effects.noise-field` | Canvas 2D Perlin/simplex |
| Floating dots | `particle_systems.floating-dots` | Vanilla JS + Canvas 2D |
| 3D scene background | `3d_elements.scene-bg` | Three.js + EffectComposer |
| Noise distortion | `shader_effects.noise-distortion` | Custom GLSL |
| Custom cursor | `cursor_effects.custom-cursor` | Vanilla JS pointermove |
| Glassmorphism | `glassmorphism_neumorphism.glass` | backdrop-filter: blur() |
| SVG path draw | `svg_animations.path-draw` | stroke-dashoffset animation |
| Split letter animate | `text_effects.split-letter-animate` | CSS stagger |

## Discipline (mandatory)

- **Fallback guard** — always emits JS honoring `overview.fallback_strategy`
  + `prefers-reduced-motion` + low-end-device detection (`hardwareConcurrency <= 2`).
- **Disabled effects never render** — when `enabled: false`, the effect's
  CSS/JS is not emitted. Verified by the quality checklist.
- **requestAnimationFrame only** — no `setInterval` for animation loops.
- **Canvas/WebGL resize handled** — `ResizeObserver` is the documented pattern.
- **WCAG AA contrast** — the quality checklist verifies `contrast_strategy` is declared.

## Public API

| Symbol | Kind | Purpose |
| ------ | ---- | ------- |
| `DesignDNAGenerator` | class | Stateful: `.generate()`, `.quality_check()` |
| `generate_from_dna()` | fn | One-shot generation helper |
| `get_generation_guide()` | fn | Codified guide (priority order, tech map, checklist) |
| `PERFORMANCE_TIERS` | const | `("lightweight", "medium", "heavy")` |
| `TIER_LIBRARIES` | const | CDN script tags per tier |
| `EFFECT_IMPLEMENTATIONS` | const | 9 effect → (css, js) template callables |

## Provenance

Ported from [`zanwei/design-dna`](https://github.com/zanwei/design-dna)
(MIT license) — specifically `references/generation-guide.md` and Phase 3
of `SKILL.md`. Adapted to 43mesh runtime conventions.
