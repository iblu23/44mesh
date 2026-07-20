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
| `FIELD_GUIDANCE` | const | 31 accepted-vocabulary enumerations |
| `get_schema_summary()` | fn | Dimensions, field counts, flat paths |

## Provenance

Ported from [`zanwei/design-dna`](https://github.com/zanwei/design-dna)
(MIT license) — specifically `references/schema.md` and Phase 2 of
`SKILL.md`. Adapted to 43mesh runtime conventions; the DNA JSON is
wire-compatible with the upstream agent skill.
