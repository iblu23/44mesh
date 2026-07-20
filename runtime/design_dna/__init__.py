"""Systems 43-44: Design DNA Extraction & Visual Effects Rendering.

Ports the `zanwei/design-dna` agent skill into the 43mesh runtime as two
new subsystems, closing the visual-design capability gap:

    43 — DESIGN_DNA_EXTRACTION: Three-dimension reference analysis
         (design_system / design_style / visual_effects) producing a
         complete, schema-governed Design DNA JSON profile from
         screenshots, images, or URLs.
    44 — VISUAL_EFFECTS_RENDERING: Applies a Design DNA JSON to content,
         emitting a faithful implementation (default: self-contained
         HTML/CSS/JS) with technology selection by performance tier,
         fallback strategies, and prefers-reduced-motion discipline.

The DNA JSON is a portable, reusable design specification that can be
committed to version control, shared across teams, and consumed by any
agent — turning subjective "make it look like that site" into a precise,
reproducible spec.

Reference: https://github.com/zanwei/design-dna (MIT, by zanwei)
"""

from runtime.design_dna.schema import (
    DESIGN_DNA_SCHEMA,
    DESIGN_DNA_DIMENSIONS,
    get_schema_summary,
)
from runtime.design_dna.extraction import (
    DesignDNAExtractor,
    extract_dna_from_reference,
)
from runtime.design_dna.generation import (
    DesignDNAGenerator,
    generate_from_dna,
    get_generation_guide,
)

__all__ = [
    "DesignDNAExtractor",
    "DesignDNAGenerator",
    "DESIGN_DNA_SCHEMA",
    "DESIGN_DNA_DIMENSIONS",
    "extract_dna_from_reference",
    "generate_from_dna",
    "get_generation_guide",
    "get_schema_summary",
]
