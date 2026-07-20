"""Design DNA subsystem lazy imports (Systems 43-44).

Loads runtime.design_dna modules and surfaces the symbols that
ALIEN.py probes reference. Mirrors the pattern in polish.py /
hermes.py so load_all_heavy_imports() can batch these with the
rest of the heavy import bundles.
"""

from typing import Any


def load_design_dna_modules() -> dict[str, Any]:
    """Load Systems 43-44 modules. Returns dict of loaded symbols."""
    result: dict[str, Any] = {}

    # System 43 -- Design DNA Extraction
    try:
        from runtime.design_dna.extraction import (
            DesignDNAExtractor,
            extract_dna_from_reference,
            validate_dna,
        )
        from runtime.design_dna.schema import (
            DESIGN_DNA_SCHEMA,
            DESIGN_DNA_DIMENSIONS,
            FIELD_GUIDANCE,
            get_schema_summary,
        )
        result["_DesignDNAExtractor"] = DesignDNAExtractor
        result["_extract_dna_from_reference"] = extract_dna_from_reference
        result["_validate_dna"] = validate_dna
        result["_DESIGN_DNA_SCHEMA"] = DESIGN_DNA_SCHEMA
        result["_DESIGN_DNA_DIMENSIONS"] = DESIGN_DNA_DIMENSIONS
        result["_FIELD_GUIDANCE"] = FIELD_GUIDANCE
        result["_get_schema_summary"] = get_schema_summary
        result["_DESIGN_DNA_EXTRACTION_AVAILABLE"] = True
    except Exception:
        result["_DESIGN_DNA_EXTRACTION_AVAILABLE"] = False

    # System 44 -- Visual Effects Rendering Engine
    try:
        from runtime.design_dna.generation import (
            DesignDNAGenerator,
            generate_from_dna,
            get_generation_guide,
            PERFORMANCE_TIERS,
            TIER_LIBRARIES,
            EFFECT_IMPLEMENTATIONS,
        )
        result["_DesignDNAGenerator"] = DesignDNAGenerator
        result["_generate_from_dna"] = generate_from_dna
        result["_get_generation_guide"] = get_generation_guide
        result["_PERFORMANCE_TIERS"] = PERFORMANCE_TIERS
        result["_TIER_LIBRARIES"] = TIER_LIBRARIES
        result["_EFFECT_IMPLEMENTATIONS"] = EFFECT_IMPLEMENTATIONS
        result["_VISUAL_EFFECTS_RENDERING_AVAILABLE"] = True
    except Exception:
        result["_VISUAL_EFFECTS_RENDERING_AVAILABLE"] = False

    return result


__all__ = ["load_design_dna_modules"]
