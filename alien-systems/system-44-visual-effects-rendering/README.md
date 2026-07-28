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

## Runtime API (`runtime/design_dna/generation.py`, 410 LOC)

### `DesignDNAGenerator` — stateful generator

```python
from runtime.design_dna import DesignDNAGenerator

gen = DesignDNAGenerator(
    dna=dna,                       # DNA JSON from System 43
    content={"body": "<h1>Hi</h1>", "head": "<meta ...>"},
    output_format="html",          # "html" (default) | "css-tokens" | "tailwind"
)
```

| Method | Signature | Returns | Purpose |
| ------ | --------- | ------- | ------- |
| `build_css_custom_properties` | `()` | `str` | Map all design_system tokens to a `:root {}` block |
| `generate` | `()` | `str` | Produce the final implementation (self-contained HTML) |
| `quality_check` | `()` | `Dict[str, Any]` | Run the 13-point generation-guide checklist |

**`generate()` output** (when `output_format="html"`): a complete
`<!doctype html>` document — `:root` CSS custom properties, effect
CSS/JS snippets, tier-selected CDN library tags, the fallback guard,
and the content body.

**`generate()` output** (when `output_format="css-tokens"`): just the
`:root {}` block — useful for piping into a Tailwind config or design
token pipeline.

### `:root` custom properties emitted

The generator maps these DNA tokens to CSS custom properties (only
those present in the DNA are emitted):

| DNA path | CSS var |
| -------- | ------- |
| `design_system.color.primary.hex` | `--color-primary` |
| `design_system.color.secondary.hex` | `--color-secondary` |
| `design_system.color.accent.hex` | `--color-accent` |
| `design_system.color.surface.background` | `--surface-background` |
| `design_system.color.surface.card` | `--surface-card` |
| `design_system.typography.font_families.heading` | `--font-heading` |
| `design_system.typography.font_families.body` | `--font-body` |
| `design_system.shape.border_radius.{small,medium,large}` | `--radius-{sm,md,lg}` |
| `design_system.elevation.levels.{low,medium,high}` | `--shadow-{low,med,high}` |
| `design_system.motion.easing` | `--ease` |
| `design_system.motion.duration_scale.{micro,normal,macro}` | `--duration-{micro,normal,macro}` |

### Quality checklist (13 points — `quality_check()`)

Each check returns `{check, passed, detail}`:

1. Palette traces to DNA (`color.primary.hex` present)
2. Font families specified (`typography.font_families.body` present)
3. Spacing scale present
4. Border-radius tokens present
5. Mood matches `design_style.aesthetic.mood`
6. Component patterns described (`components.button_style`)
7. WCAG AA contrast strategy declared
8. Visual-effects specification present (`overview`)
9. Fallback strategy implemented (`overview.fallback_strategy`)
10. `prefers-reduced-motion` respected (always true — emitted by guard)
11. Disabled effects do not render (`enabled: false` → no CSS/JS emitted)
12. Canvas/WebGL resize handled (all tiers)
13. Animation loops use `requestAnimationFrame` (no `setInterval`)

Return structure:
```python
{"total": 13, "passed": int, "failed": int, "checks": [...], "overall_pass": bool}
```

### Fallback guard (always emitted before effect JS)

```javascript
const prefersReduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const isLowEnd = navigator.hardwareConcurrency <= 2;
// fallback_strategy: <from DNA overview.fallback_strategy>
if (prefersReduced || isLowEnd) { /* apply fallback: static CSS, disable canvas/WebGL */ }
```

This guard runs before any effect JS, ensuring accessibility and
low-end-device support are unconditional.

### One-shot helper + generation guide

```python
from runtime.design_dna import generate_from_dna, get_generation_guide

html = generate_from_dna(dna=dna, content={"body": "<h1>Hi</h1>"}, output_format="html")

guide = get_generation_guide()
# {"priority_order": [...], "technology_selection": {...}, "library_cdn_tags": {...},
#  "effect_implementations": [...], "fallback_guard": "...", "quality_checklist": [...]}
```

The generation guide is the codified version of the upstream
`references/generation-guide.md` — host agents consume it to understand
priority order, technology selection, and the quality checklist before
expanding template snippets.

### Usage example

```python
from runtime.design_dna import DesignDNAGenerator

gen = DesignDNAGenerator(
    dna=dna,
    content={"body": "<main class='dna-glass'>Welcome</main>"},
    output_format="html",
)
html = gen.generate()
qc = gen.quality_check()
print(f"Quality: {qc['passed']}/{qc['total']} checks passed")
# → "Quality: 13/13 checks passed"
```

See the package-level [runtime README](../../runtime/design_dna/README.md)
for the full `:root` mapping table, effect-template details, and the
end-to-end extraction → validation → generation pipeline.

## Provenance

Ported from [`zanwei/design-dna`](https://github.com/zanwei/design-dna)
(MIT license) — specifically `references/generation-guide.md` and Phase 3
of `SKILL.md`. Adapted to 43mesh runtime conventions.
