# System 43 — Design DNA Extraction

**Cluster:** Design DNA (8th cluster, ported from `zanwei/design-dna`)
**Implementation:** `runtime/design_dna/extraction.py` + `runtime/design_dna/schema.py`
**Probe:** `_run_design_dna_extraction_probe()` in `ALIEN.py`
**Status:** ✅ Implemented

## Purpose

Extracts a complete, schema-governed **Design DNA JSON** profile from
reference designs (screenshots, images, or URLs) across three dimensions:

1. **design_system** — 92 measurable tokens (color, typography, spacing,
   layout, shape, elevation, iconography, motion, components)
2. **design_style** — 33 qualitative fields (aesthetic, visual language,
   composition, imagery, interaction feel, brand voice in UI)
3. **visual_effects** — 98 special-rendering fields (overview, background
   effects, particle systems, 3D elements, shader effects, scroll effects,
   text/cursor/image effects, glassmorphism, canvas drawings, SVG
   animations, composite notes)

**Total: 223 required fields** + 31 field-guidance vocabulary entries.

## Pipeline (Phase 2 of the design-dna workflow)

```
reference(s) → observe() → extract() → DNA JSON (223 fields)
                              ↓
                        completeness() → per-dimension % specified
                        validate()     → schema compliance report
```

The host agent (which has vision) supplies dotted-path observations like
`design_system.color.primary.hex = "#2E192B"`. The extractor merges across
references, tags conflicts (dominant pattern + variants), normalizes
vocabulary against `FIELD_GUIDANCE`, and fills any unspecified required
field with a typed sentinel (`__unspecified__`, `False`, or `0`) so the
final JSON has **no empty strings** — per the schema contract.

## Public API

| Symbol | Kind | Purpose |
| ------ | ---- | ------- |
| `DesignDNAExtractor` | class | Stateful: `.observe()`, `.extract()`, `.completeness()` |
| `extract_dna_from_reference()` | fn | One-shot single-reference extraction |
| `validate_dna()` | fn | Schema compliance check |
| `DESIGN_DNA_SCHEMA` | const | Full 3-dimension schema (223 paths) |
| `FIELD_GUIDANCE` | const | 33 accepted-vocabulary enumerations |
| `get_schema_summary()` | fn | Dimensions, field counts, flat paths |

## Runtime API (`runtime/design_dna/extraction.py`, 216 LOC)

### `DesignDNAExtractor` — stateful extractor

```python
from runtime.design_dna import DesignDNAExtractor

ex = DesignDNAExtractor(
    name="Luminous Clinical Luxury",
    description="Three-dimensional design profile extracted from references.",
    # source_references=[], _observations=[], _conflicts=[] (internal)
)
```

| Method | Signature | Returns | Purpose |
| ------ | --------- | ------- | ------- |
| `observe` | `(reference: str, values: Dict[str, Any])` | `None` | Record one reference's dotted-path observations |
| `extract` | `()` | `Dict[str, Any]` | Build the complete DNA JSON (223 fields + meta + conflicts) |
| `completeness` | `(dna: Dict?)` | `Dict[str, Any]` | Per-dimension % specified vs schema |

**Merge strategy** (`_resolve_field`): when multiple references supply a
value for the same path, the first non-empty observation is dominant;
subsequent differing values are appended to `self._conflicts` with the
reference that supplied them. This makes multi-reference extraction
auditable — you can see exactly where references disagree.

**Normalization** (`_normalize`): if a field has a `FIELD_GUIDANCE`
vocabulary and the supplied value is not in it, the extractor appends
`" (custom)"`. The generator still receives the value; the tag signals
"off-vocabulary, not mistyped". Example: `palette_type="duotone"` (not
in vocabulary) → `"duotone (custom)"`.

**Typed sentinels** (`_empty_value`): unspecified required fields get a
typed sentinel — never `""`:
- `"__unspecified__"` (default)
- `False` (for any path ending in `.enabled`)
- `0` (for paths containing `.count`, `.layers`, or `.size`)

### `extract()` output structure

```python
{
  "meta": {"name", "description", "source_references", "created_at"},
  "design_system":   {color, typography, spacing, layout, shape, elevation, ...},
  "design_style":    {aesthetic, visual_language, composition, imagery, ...},
  "visual_effects":  {overview, background_effects, particle_systems, 3d_elements, ...},
  "conflicts": [{"path", "dominant", "variant", "reference"}, ...],
}
```

### `completeness()` report structure

```python
{
  "per_dimension": {
    "design_system":   {"specified": int, "total": 92,  "missing": [dotted paths]},
    "design_style":    {"specified": int, "total": 33,  "missing": [...]},
    "visual_effects":  {"specified": int, "total": 98,  "missing": [...]},
  },
  "total_specified": int, "total_fields": 223,
  "overall_pct": float,  # 0.0–100.0
}
```

### `extract_dna_from_reference()` — one-shot helper

```python
from runtime.design_dna import extract_dna_from_reference

dna = extract_dna_from_reference(
    reference="hero.png",
    values={"design_system.color.primary.hex": "#2E192B", ...},
    name="Brand X",
    description="...",
)
```

### `validate_dna()` — schema compliance

```python
from runtime.design_dna.extraction import validate_dna

report = validate_dna(dna)
# {"valid": bool,
#  "errors": ["missing required field: design_system.color.accent.hex", ...],
#  "dimensions_present": ["design_system", "design_style", "visual_effects"]}
```

Checks every dimension is present and every required field path resolves
to a non-`None` value (sentinels like `"__unspecified__"` pass
validation — they are present, just not yet observed).

### Usage example

```python
ex = DesignDNAExtractor(name="Brand X", description="3 refs merged")
ex.observe("ref-1.png", {
    "design_system.color.primary.hex": "#2E192B",
    "design_system.typography.font_families.heading": "Fraunces",
})
ex.observe("ref-2.png", {
    "design_system.color.primary.hex": "#3A2538",   # conflict → recorded
    "design_style.aesthetic.mood": "luminous",
})

dna = ex.extract()
report = ex.completeness(dna)
print(f"{report['overall_pct']}% specified, {len(dna['conflicts'])} conflicts")
# → "9.0% specified, 1 conflicts"
```

See the package-level [runtime README](../../runtime/design_dna/README.md)
for the end-to-end extraction → validation → generation pipeline.

## Provenance

Ported from [`zanwei/design-dna`](https://github.com/zanwei/design-dna)
(MIT license) — specifically `references/schema.md` and Phase 2 of
`SKILL.md`. Adapted to 43mesh runtime conventions; the DNA JSON is
wire-compatible with the upstream agent skill.
