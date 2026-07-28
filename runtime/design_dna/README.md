# Design DNA Cluster — Runtime Modules (Systems 43 & 44)

**Cluster:** Design DNA (8th cluster, ported from [`zanwei/design-dna`](https://github.com/zanwei/design-dna), MIT)
**Systems:** 43 (Design DNA Extraction) + 44 (Visual Effects Rendering)
**Runtime path:** `runtime/design_dna/`
**Probe:** `_run_design_dna_extraction_probe()` + `_run_visual_effects_rendering_probe()` in `ALIEN.py`
**Status:** ✅ Implemented & documented

The Design DNA cluster turns subjective "make it look like that site" into
a precise, reproducible spec. System 43 extracts a schema-governed
**Design DNA JSON** from reference designs; System 44 applies that JSON to
content, emitting a faithful implementation with technology-tier
selection, fallback strategies, and `prefers-reduced-motion` discipline.

The DNA JSON is portable: it can be committed to version control, shared
across teams, and consumed by any agent. It is wire-compatible with the
upstream `zanwei/design-dna` agent skill.

---

## Package Layout

```
runtime/design_dna/
├── __init__.py     47 LOC   Package exports (8 public symbols)
├── schema.py      341 LOC   3-dimension schema + field guidance + summary
├── extraction.py  216 LOC   System 43 — DesignDNAExtractor + validate
└── generation.py  410 LOC   System 44 — DesignDNAGenerator + guide
```

Total: **1,014 lines** of runtime implementation across 4 files.

---

## Architecture (full pipeline)

```
                System 43 — EXTRACTION                          System 44 — RENDERING
                ─────────────────────                           ──────────────────────
  references ──► DesignDNAExtractor                             DesignDNAGenerator ◄── content
  (URLs,         │  .observe(ref, {dotted: value})               │  .dna = DNA JSON
   screenshots,  │  .observe(ref, {...})    (accumulate)          │  .content = {body, head}
   images)       │  .extract() ──► DNA JSON ─────────────────────►│  .generate() ──► HTML/CSS/JS
                 │  .completeness() ──► % specified                │  .quality_check() ──► 13-pt report
                 │  validate_dna() ──► schema compliance          │
                 ▼                                               ▼
                 DNA JSON (223 fields, 3 dimensions)              Self-contained HTML
                 • design_system   (92 fields)                   • :root CSS custom properties
                 • design_style    (33 fields)                   • Effect CSS/JS (tier-selected)
                 • visual_effects  (98 fields)                   • CDN library tags (tier-selected)
                 • meta + conflicts                              • Fallback guard (reduced-motion)
```

**Key invariant:** the extractor never emits empty strings. Every
unspecified required field gets a typed sentinel — `__unspecified__`,
`False` (for `.enabled`), or `0` (for `.count`/`.layers`/`.size`) — so
downstream consumers can distinguish "intentionally absent" from "missing".

---

## Shared Schema (`schema.py`)

The schema is the single source of truth for both systems. System 43
emits JSON that conforms to it; System 44 consumes JSON that conforms to
it. Three dimensions, **223 total field paths**, **33 field-guidance
vocabulary entries**.

| Dimension | Fields | Covers |
| --------- | -----: | ------ |
| `design_system` | 92 | color, typography, spacing, layout, shape, elevation, iconography, motion, components |
| `design_style` | 33 | aesthetic, visual_language, composition, imagery, interaction_feel, brand_voice_in_ui |
| `visual_effects` | 98 | overview, background_effects, particle_systems, 3d_elements, shader_effects, scroll_effects, text/cursor/image effects, glassmorphism, canvas_drawings, svg_animations |
| **Total** | **223** | + 33 `FIELD_GUIDANCE` vocabulary entries |

### Field-guidance vocabulary

`FIELD_GUIDANCE` enumerates the accepted vocabulary for 33 fields so the
extractor emits values the generator knows how to render. Off-vocabulary
values are tagged `" (custom)"` rather than rejected. Example entries:

```python
"color.palette_type":          ["monochromatic", "complementary", "analogous", "triadic", "split-complementary"]
"motion.philosophy":          ["minimal functional", "playful bouncy", "cinematic", "none"]
"overview.primary_technology": ["CSS only", "Canvas 2D", "WebGL/Three.js", "GSAP", "Lottie", "SVG SMIL", "Pixi.js"]
"particle_systems.type":       ["floating-dots", "confetti", "snow", "fireflies", "connected-nodes", "custom"]
"glassmorphism_neumorphism.style": ["glass", "neumorphic-light", "neumorphic-dark", "frosted-layers", "none"]
```

### Schema API

```python
from runtime.design_dna import DESIGN_DNA_SCHEMA, DESIGN_DNA_DIMENSIONS, FIELD_GUIDANCE, get_schema_summary

DESIGN_DNA_DIMENSIONS        # ("design_system", "design_style", "visual_effects")
DESIGN_DNA_SCHEMA            # nested dict: dimension → category → field paths
FIELD_GUIDANCE               # 33 dotted-path → [accepted vocabulary]

get_schema_summary()
# {"dimensions": [...], "total_fields": 223, "fields_per_dimension": {...},
#  "field_paths": [...], "field_guidance_entries": 33}
```

`_flatten_schema(node, prefix)` (private helper) walks any schema
subtree and returns every dotted field path — used by both extraction
and validation.

---

## System 43 — Design DNA Extraction (`extraction.py`)

Given references (screenshots, images, or URLs), produce a complete,
schema-governed Design DNA JSON. The host agent (which has vision)
supplies dotted-path observations; this module structures them into a
valid DNA profile.

### Class: `DesignDNAExtractor`

Stateful extractor that accumulates observations across references and
emits a merged, normalized, conflict-tagged DNA JSON.

```python
from runtime.design_dna import DesignDNAExtractor

ex = DesignDNAExtractor(
    name="Luminous Clinical Luxury",
    description="Three-dimensional design profile extracted from references.",
)
```

| Method | Signature | Returns | Purpose |
| ------ | --------- | ------- | ------- |
| `observe` | `(reference: str, values: Dict[str, Any])` | `None` | Record one reference's dotted-path observations |
| `extract` | `()` | `Dict[str, Any]` | Build the complete DNA JSON (223 fields + meta + conflicts) |
| `completeness` | `(dna?)` | `Dict[str, Any]` | Per-dimension % specified vs schema |

**Merge strategy** (`_resolve_field`): dominant = first non-empty
observation; variants are recorded in `self._conflicts` with the
reference that supplied them. This makes multi-reference extraction
auditable.

**Normalization** (`_normalize`): if a field has a `FIELD_GUIDANCE`
vocabulary and the supplied value is not in it, append `" (custom)"`.
The generator still receives the value; the tag signals "off-vocabulary,
not mistyped".

**Typed sentinels** (`_empty_value`): unspecified required fields get
`"__unspecified__"` (default), `False` (for `*.enabled`), or `0` (for
`*.count`, `*.layers`, `*.size`). Never `""`.

#### Usage

```python
ex = DesignDNAExtractor(name="Brand X", description="Extracted from 3 refs")
ex.observe("ref-1.png", {
    "design_system.color.primary.hex": "#2E192B",
    "design_system.color.primary.role": "primary brand",
    "design_system.typography.font_families.heading": "Fraunces",
    "design_style.aesthetic.mood": "luminous, clinical",
    "visual_effects.overview.primary_technology": "WebGL/Three.js",
    "visual_effects.particle_systems.enabled": True,
    "visual_effects.particle_systems.type": "fireflies",
})

dna = ex.extract()
# dna = {
#   "meta": {"name": ..., "description": ..., "source_references": ["ref-1.png"], "created_at": "..."},
#   "design_system": {color: {primary: {hex, role}}, typography: {font_families: {heading}}, ...},
#   "design_style": {aesthetic: {mood}, ...},
#   "visual_effects": {overview: {primary_technology}, particle_systems: {enabled, type}, ...},
#   "conflicts": [],  # populated when refs disagree
# }

report = ex.completeness(dna)
# {"per_dimension": {"design_system": {specified: N, total: 92, missing: [...]}, ...},
#  "total_specified": N, "total_fields": 223, "overall_pct": NN.N}
```

### One-shot helper

```python
from runtime.design_dna import extract_dna_from_reference

dna = extract_dna_from_reference(
    reference="hero.png",
    values={"design_system.color.primary.hex": "#2E192B", ...},
    name="Brand X",
)
```

### Validator

```python
from runtime.design_dna.extraction import validate_dna

report = validate_dna(dna)
# {"valid": bool, "errors": ["missing required field: design_system.color.accent.hex", ...],
#  "dimensions_present": ["design_system", "design_style", "visual_effects"]}
```

---

## System 44 — Visual Effects Rendering (`generation.py`)

Applies a Design DNA JSON to content, emitting a faithful implementation
(default: self-contained HTML/CSS/JS). Picks the technology tier from
`visual_effects.overview.performance_tier`, loads only the libraries
that tier implies, and always emits a fallback guard honoring
`prefers-reduced-motion` and low-end-device detection.

### Class: `DesignDNAGenerator`

```python
from runtime.design_dna import DesignDNAGenerator

gen = DesignDNAGenerator(
    dna=dna,                       # DNA JSON from System 43
    content={"body": "<h1>Hi</h1>", "head": "<meta ...>"},
    output_format="html",          # "html" | "css-tokens" | "tailwind"
)
```

| Method | Signature | Returns | Purpose |
| ------ | --------- | ------- | ------- |
| `build_css_custom_properties` | `()` | `str` | Map all design_system tokens to a `:root {}` block |
| `generate` | `()` | `str` | Produce the final implementation (self-contained HTML) |
| `quality_check` | `()` | `Dict[str, Any]` | Run the 13-point generation-guide checklist |

**`generate()` output** (when `output_format="html"`): a complete
`<!doctype html>` document with `:root` CSS custom properties, effect
CSS/JS snippets, tier-selected CDN library tags, the fallback guard,
and the content body.

**`generate()` output** (when `output_format="css-tokens"`): just the
`:root {}` block — useful for piping into a Tailwind config or design
token pipeline.

#### `:root` custom properties emitted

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

#### Usage

```python
html = gen.generate()
# <!doctype html><html lang="en"><head>...<style>:root {...}</style></head>
# <body>...<script>/* fallback guard + effect js */</script></body></html>

qc = gen.quality_check()
# {"total": 13, "passed": 12, "failed": 1, "checks": [...], "overall_pass": false}
```

### Quality checklist (13 points)

The `quality_check()` method validates the build against the generation
guide. Each check returns `{check, passed, detail}`:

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

### Technology tiers

| Tier | Libraries loaded | Use when |
| ---- | --------------- | -------- |
| `lightweight` | (none) | CSS animations, SVG SMIL, vanilla JS |
| `medium` | GSAP, Lottie | Canvas 2D, GSAP, Lottie, anime.js |
| `heavy` | Three.js, GSAP, Pixi.js | WebGL, custom GLSL, Pixi.js |

CDN tags are pulled from `TIER_LIBRARIES` and only the active tier's tags
are emitted. Invalid tiers fall back to `lightweight`.

### Effect implementations (9 templates)

Each template is a callable `(params: dict) -> (css: str, js: str)`.
The generator walks `visual_effects`, checks `enabled`/`type`, and
invokes the matching template. Disabled effects (`enabled: false` or
`type: "none"`) produce no output.

| Effect | Key | Technology |
| ------ | --- | ---------- |
| Gradient animation | `background_effects.gradient-animation` | CSS @keyframes |
| Noise field | `background_effects.noise-field` | Canvas 2D Perlin/simplex |
| Floating dots | `particle_systems.floating-dots` | Vanilla JS + Canvas 2D |
| 3D scene background | `3d_elements.scene-bg` | Three.js + EffectComposer |
| Noise distortion | `shader_effects.noise-distortion` | Custom GLSL |
| Custom cursor | `cursor_effects.custom-cursor` | Vanilla JS pointermove |
| Glassmorphism | `glassmorphism_neumorphism.glass` | `backdrop-filter: blur()` |
| SVG path draw | `svg_animations.path-draw` | stroke-dashoffset animation |
| Split letter animate | `text_effects.split-letter-animate` | CSS stagger |

Templates are intentionally compact (snippets + TODOs); the host agent
expands them into full implementations. The templates embed the effect
params (e.g. `count=60`, `blur_radius=16`, `shape="circle"`) so the
generated code is parametrized by the DNA, not hardcoded.

### Fallback guard (always emitted)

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

---

## End-to-end Example

```python
from runtime.design_dna import (
    DesignDNAExtractor, DesignDNAGenerator, get_schema_summary, validate_dna,
)

# 1. Extract
ex = DesignDNAExtractor(name="Luminous Clinical Luxury")
ex.observe("hero.png", {
    "design_system.color.primary.hex": "#2E192B",
    "design_system.color.surface.background": "#0A0612",
    "design_system.typography.font_families.heading": "Fraunces",
    "design_system.typography.font_families.body": "Inter",
    "design_system.shape.border_radius.medium": "12px",
    "design_system.motion.easing": "cubic-bezier(0.22, 1, 0.36, 1)",
    "design_style.aesthetic.mood": "luminous, clinical, confident",
    "visual_effects.overview.performance_tier": "heavy",
    "visual_effects.overview.fallback_strategy": "disable effects",
    "visual_effects.glassmorphism_neumorphism.enabled": True,
    "visual_effects.glassmorphism_neumorphism.style": "glass",
    "visual_effects.glassmorphism_neumorphism.params.blur_radius": 16,
    "visual_effects.particle_systems.enabled": True,
    "visual_effects.particle_systems.type": "fireflies",
    "visual_effects.particle_systems.params.count": 80,
})
dna = ex.extract()
print(ex.completeness(dna)["overall_pct"], "% specified")

# 2. Validate
report = validate_dna(dna)
assert report["valid"], report["errors"]

# 3. Generate
gen = DesignDNAGenerator(
    dna=dna,
    content={"body": "<main class='dna-glass'>Welcome</main>"},
    output_format="html",
)
html = gen.generate()
qc = gen.quality_check()
print(f"Quality: {qc['passed']}/{qc['total']} checks passed")

# 4. Inspect schema
summary = get_schema_summary()
print(f"Schema: {summary['total_fields']} fields, {summary['field_guidance_entries']} guidance entries")
```

---

## Package Exports (`__init__.py`)

```python
from runtime.design_dna import (
    # Extraction (System 43)
    DesignDNAExtractor,
    extract_dna_from_reference,
    # Generation (System 44)
    DesignDNAGenerator,
    generate_from_dna,
    get_generation_guide,
    # Schema (shared)
    DESIGN_DNA_SCHEMA,
    DESIGN_DNA_DIMENSIONS,
    get_schema_summary,
)
```

The package also re-exports `FIELD_GUIDANCE`, `PERFORMANCE_TIERS`,
`TIER_LIBRARIES`, `EFFECT_IMPLEMENTATIONS`, and `validate_dna` from
their respective submodules.

---

## Provenance

Ported from [`zanwei/design-dna`](https://github.com/zanwei/design-dna)
(MIT license, by zanwei):

- `references/schema.md` → `schema.py` (3-dimension schema + field guidance)
- Phase 2 of `SKILL.md` → `extraction.py` (extraction + validation)
- `references/generation-guide.md` + Phase 3 of `SKILL.md` → `generation.py` (rendering + quality checklist)

Adapted to 44-mesh runtime conventions. The DNA JSON is wire-compatible
with the upstream agent skill — a DNA profile extracted by the 44-mesh
runtime can be consumed by the upstream skill and vice versa.

---

## Related

- [System 43 — Design DNA Extraction](../../alien-systems/system-43-design-dna-extraction/README.md) (mesh-level system doc)
- [System 44 — Visual Effects Rendering](../../alien-systems/system-44-visual-effects-rendering/README.md) (mesh-level system doc)
- [LLM Routing Guide](../../ai-config/docs/LLM_ROUTING_GUIDE.md) (Phase 6)
- [Knowledge Graph Summary](../../ai-config/docs/KNOWLEDGE_GRAPH_SUMMARY.md) (Phase 5)
