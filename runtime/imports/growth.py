"""Growth subsystem lazy imports."""

from typing import Any


def load_growth_modules() -> dict[str, Any]:
    """Load growth subsystem modules. Returns dict of loaded symbols."""
    result: dict[str, Any] = {}

    # SEO Engine
    try:
        from runtime.seo.analyzer import SEOAnalyzer
        result["_SEOAnalyzer"] = SEOAnalyzer
        result["_SEO_ENGINE_AVAILABLE"] = True
    except Exception:
        result["_SEO_ENGINE_AVAILABLE"] = False

    # CRO System (E-E-A-T + Trust Signals)
    try:
        from runtime.growth.cro_system import (
            ConversionOptimizer,
            EEATOutputSchema,
            TrustSignalDescription,
            EEATSubAgents,
            TrustSubAgents,
        )
        result["_ConversionOptimizer"] = ConversionOptimizer
        result["_EeatSchema"] = EEATOutputSchema
        result["_TrustDesc"] = TrustSignalDescription
        result["_EeatSubAgents"] = EEATSubAgents
        result["_TrustSubAgents"] = TrustSubAgents
        result["_GROWTH_CRO_AVAILABLE"] = True
    except Exception:
        result["_GROWTH_CRO_AVAILABLE"] = False

    # SEO Engine (Internal Linking)
    try:
        from runtime.growth.seo_engine import (
            InternalLinkGraph,
            detect_page_schemas,
            build_faq_schema,
            validate_schema,
            SchemaType,
        )
        result["_InternalLinkGraph"] = InternalLinkGraph
        result["_detect_page_schemas"] = detect_page_schemas
        result["_build_faq_schema"] = build_faq_schema
        result["_validate_seo_schema"] = validate_schema
        result["_GrowthSchemaType"] = SchemaType
        result["_GROWTH_SEO_AVAILABLE"] = True
    except Exception:
        result["_GROWTH_SEO_AVAILABLE"] = False

    return result


__all__ = ["load_growth_modules"]
