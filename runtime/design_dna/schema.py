"""runtime/design_dna/schema.py

Design DNA Schema -- three-dimensional design profile.

Ported from `zanwei/design-dna/references/schema.md` (MIT) and adapted to
43mesh conventions. Every field below must appear in the final JSON
output produced by `extraction.py` (System 43) and is consumed by
`generation.py` (System 44).

Three dimensions:
    1. design_system   -- measurable tokens (color, typography, spacing,
       layout, shape, elevation, iconography, motion, components)
    2. design_style    -- qualitative perception (aesthetic, visual
       language, composition, imagery, interaction feel, brand voice)
    3. visual_effects  -- special rendering beyond plain CSS (Canvas,
       WebGL, 3D, particles, shaders, scroll effects, cursor effects,
       SVG animation, glassmorphism, etc.)
"""

from __future__ import annotations

from typing import Any, Dict, List

DESIGN_DNA_DIMENSIONS = ("design_system", "design_style", "visual_effects")


def _fields(*paths: str) -> List[str]:
    return list(paths)


DESIGN_DNA_SCHEMA: Dict[str, Any] = {
    "meta": {
        "required": _fields("name", "description", "source_references", "created_at"),
    },
    "design_system": {
        "color": _fields(
            "palette_type", "primary.hex", "primary.role", "secondary.hex",
            "secondary.role", "accent.hex", "accent.role", "neutral.scale",
            "neutral.usage", "semantic.success", "semantic.warning",
            "semantic.error", "semantic.info", "surface.background",
            "surface.card", "surface.elevated", "contrast_strategy",
        ),
        "typography": _fields(
            "type_scale.display.size", "type_scale.display.weight",
            "type_scale.display.line_height", "type_scale.display.tracking",
            "type_scale.heading_1.size", "type_scale.heading_1.weight",
            "type_scale.heading_1.line_height", "type_scale.heading_1.tracking",
            "type_scale.heading_2.size", "type_scale.heading_2.weight",
            "type_scale.heading_2.line_height", "type_scale.heading_2.tracking",
            "type_scale.heading_3.size", "type_scale.heading_3.weight",
            "type_scale.heading_3.line_height", "type_scale.heading_3.tracking",
            "type_scale.body.size", "type_scale.body.weight",
            "type_scale.body.line_height", "type_scale.body.tracking",
            "type_scale.body_small.size", "type_scale.body_small.weight",
            "type_scale.body_small.line_height", "type_scale.body_small.tracking",
            "type_scale.caption.size", "type_scale.caption.weight",
            "type_scale.caption.line_height", "type_scale.caption.tracking",
            "type_scale.overline.size", "type_scale.overline.weight",
            "type_scale.overline.line_height", "type_scale.overline.tracking",
            "font_families.heading", "font_families.body", "font_families.mono",
            "font_style_notes",
        ),
        "spacing": _fields("base_unit", "scale", "content_density", "section_rhythm"),
        "layout": _fields(
            "grid_system", "max_content_width", "columns", "gutter",
            "breakpoints", "alignment_tendency",
        ),
        "shape": _fields(
            "border_radius.small", "border_radius.medium",
            "border_radius.large", "border_radius.pill",
            "border_usage", "divider_style",
        ),
        "elevation": _fields(
            "shadow_style", "levels.low", "levels.medium",
            "levels.high", "depth_cues",
        ),
        "iconography": _fields("style", "stroke_weight", "size_scale", "preferred_set"),
        "motion": _fields(
            "easing", "duration_scale.micro", "duration_scale.normal",
            "duration_scale.macro", "entrance_pattern", "exit_pattern",
            "philosophy",
        ),
        "components": _fields(
            "button_style", "input_style", "card_style",
            "navigation_pattern", "modal_style", "list_style",
            "component_notes",
        ),
    },
    "design_style": {
        "aesthetic": _fields(
            "mood", "visual_metaphor", "era_influence", "genre",
            "personality_traits", "adjectives",
        ),
        "visual_language": _fields(
            "complexity", "ornamentation", "whitespace_usage",
            "visual_weight_distribution", "focal_strategy",
            "contrast_level", "texture_usage",
        ),
        "composition": _fields(
            "hierarchy_method", "balance_type", "flow_direction",
            "grouping_strategy", "negative_space_role",
        ),
        "imagery": _fields(
            "photo_treatment", "illustration_style", "graphic_elements",
            "pattern_usage", "image_shape",
        ),
        "interaction_feel": _fields(
            "feedback_style", "hover_behavior", "transition_personality",
            "loading_style", "microinteraction_density",
        ),
        "brand_voice_in_ui": _fields(
            "tone", "formality", "cta_style",
            "empty_state_approach", "error_tone",
        ),
    },
    "visual_effects": {
        "overview": _fields(
            "effect_intensity", "performance_tier",
            "fallback_strategy", "primary_technology",
        ),
        "background_effects": _fields(
            "type", "description", "technology", "params.color_palette",
            "params.speed", "params.density", "params.opacity",
            "params.blend_mode",
        ),
        "particle_systems": _fields(
            "enabled", "type", "description", "technology",
            "params.count", "params.shape", "params.size_range",
            "params.movement_pattern", "params.color_behavior",
            "params.interaction", "params.spawn_area",
        ),
        "3d_elements": _fields(
            "enabled", "type", "description", "technology",
            "params.renderer", "params.lighting", "params.camera",
            "params.materials", "params.geometry",
            "params.post_processing", "params.interaction_model",
        ),
        "shader_effects": _fields(
            "enabled", "type", "description", "technology",
            "params.uniforms", "params.vertex_manipulation",
            "params.fragment_output", "params.noise_type",
            "params.distortion",
        ),
        "scroll_effects": {
            "parallax": _fields(
                "enabled", "layers", "depth_range", "speed_curve",
            ),
            "scroll_triggered_animations": _fields(
                "enabled", "trigger_points", "animation_type",
                "scrub_behavior",
            ),
            "scroll_morphing": _fields("enabled", "description"),
        },
        "text_effects": _fields(
            "type", "description", "technology", "params.split_strategy",
            "params.animation_per_unit", "params.stagger",
            "params.effect_style",
        ),
        "cursor_effects": _fields(
            "enabled", "type", "description", "params.shape",
            "params.size", "params.blend_mode", "params.trail",
            "params.interaction_zone",
        ),
        "image_effects": _fields(
            "type", "description", "technology", "params.filter_pipeline",
            "params.hover_transform", "params.reveal_animation",
            "params.distortion_type",
        ),
        "glassmorphism_neumorphism": _fields(
            "enabled", "style", "params.blur_radius", "params.transparency",
            "params.border_treatment", "params.shadow_type",
            "params.light_source_angle",
        ),
        "canvas_drawings": _fields(
            "enabled", "type", "description", "technology",
            "params.draw_method", "params.animation_loop",
            "params.color_scheme", "params.responsiveness",
            "params.interaction",
        ),
        "svg_animations": _fields(
            "enabled", "type", "description", "params.animation_method",
            "params.path_morphing", "params.stroke_animation",
            "params.filter_effects",
        ),
        "composite_notes": "free-text",
    },
}


# Field guidance enumerates the accepted vocabulary for each field, so
# the extractor can emit values the generator knows how to render. Sourced
# directly from the upstream schema.md field-guidance section.
FIELD_GUIDANCE: Dict[str, List[str]] = {
    "color.palette_type": [
        "monochromatic", "complementary", "analogous",
        "triadic", "split-complementary",
    ],
    "color.contrast_strategy": [
        "high contrast", "subtle layers", "dark-on-light dominant",
    ],
    "spacing.content_density": ["compact", "comfortable", "spacious"],
    "layout.alignment_tendency": [
        "strict grid", "centered", "asymmetric", "mixed",
    ],
    "shape.border_usage": [
        "none", "subtle 1px", "bold borders", "only on inputs",
    ],
    "elevation.shadow_style": [
        "none", "soft diffused", "hard drop", "layered",
    ],
    "elevation.depth_cues": [
        "shadows", "overlapping layers", "blur/glass", "color intensity",
    ],
    "motion.philosophy": [
        "minimal functional", "playful bouncy", "cinematic", "none",
    ],
    "visual_language.complexity": [
        "minimal", "moderate", "rich", "maximal",
    ],
    "visual_language.ornamentation": [
        "none", "subtle accents", "decorative", "heavily ornamented",
    ],
    "visual_language.focal_strategy": [
        "single hero element", "distributed interest", "progressive reveal",
    ],
    "composition.hierarchy_method": [
        "scale contrast", "color weight",
        "spatial isolation", "typographic hierarchy",
    ],
    "composition.balance_type": [
        "symmetric", "asymmetric", "radial", "mosaic",
    ],
    "interaction_feel.transition_personality": [
        "snappy", "smooth glide", "bouncy elastic", "fade-subtle",
    ],
    "brand_voice_in_ui.cta_style": [
        "direct imperative", "friendly invitation",
        "urgent scarcity", "subtle suggestion",
    ],
    "overview.effect_intensity": [
        "none", "subtle-accent", "moderate", "heavy-immersive",
    ],
    "overview.performance_tier": [
        "lightweight", "medium", "heavy",
    ],
    "overview.primary_technology": [
        "CSS only", "Canvas 2D", "WebGL/Three.js",
        "GSAP", "Lottie", "SVG SMIL", "Pixi.js",
    ],
    "background_effects.type": [
        "gradient-animation", "noise-field", "mesh-gradient",
        "video-bg", "generative-art", "none",
    ],
    "particle_systems.type": [
        "floating-dots", "confetti", "snow",
        "fireflies", "connected-nodes", "custom",
    ],
    "particle_systems.params.interaction": [
        "mouse-repel", "mouse-attract", "click-burst", "none",
    ],
    "3d_elements.type": [
        "hero-model", "product-viewer", "scene-bg",
        "text-extrusion", "abstract-geometry",
    ],
    "shader_effects.type": [
        "noise-distortion", "wave", "morph",
        "color-shift", "custom-GLSL",
    ],
    "shader_effects.params.noise_type": [
        "perlin", "simplex", "worley", "fbm",
    ],
    "text_effects.type": [
        "split-letter-animate", "typewriter", "glitch",
        "gradient-fill", "3d-extrude", "none",
    ],
    "text_effects.params.split_strategy": ["by-char", "by-word", "by-line"],
    "cursor_effects.type": [
        "custom-cursor", "magnetic-buttons", "spotlight", "trail", "none",
    ],
    "image_effects.type": [
        "hover-distortion", "reveal-clip", "parallax-tilt",
        "rgb-shift", "none",
    ],
    "image_effects.params.distortion_type": [
        "barrel", "wave", "liquid", "glitch",
    ],
    "glassmorphism_neumorphism.style": [
        "glass", "neumorphic-light", "neumorphic-dark",
        "frosted-layers", "none",
    ],
    "canvas_drawings.type": [
        "generative-lines", "interactive-blobs",
        "data-visualization", "pattern-fill", "none",
    ],
    "svg_animations.type": [
        "path-draw", "morph-shapes", "logo-reveal",
        "decorative-loop", "none",
    ],
    "scroll_effects.scroll_triggered_animations.animation_type": [
        "fade-up", "scale-in", "clip-reveal",
        "counter", "draw-SVG",
    ],
}


def _flatten_schema(node: Any, prefix: str = "") -> List[str]:
    """Walk the schema and return every dotted field path."""
    out: List[str] = []
    if isinstance(node, list):
        for p in node:
            out.append(f"{prefix}.{p}" if prefix else p)
    elif isinstance(node, dict):
        for k, v in node.items():
            child_prefix = f"{prefix}.{k}" if prefix else k
            out.extend(_flatten_schema(v, child_prefix))
    return out


def get_schema_summary() -> Dict[str, Any]:
    """Return a compact summary: dimensions, total field count, flat paths."""
    all_paths: List[str] = []
    per_dim: Dict[str, int] = {}
    for dim in DESIGN_DNA_DIMENSIONS:
        paths = _flatten_schema(DESIGN_DNA_SCHEMA[dim], dim)
        all_paths.extend(paths)
        per_dim[dim] = len(paths)
    return {
        "dimensions": list(DESIGN_DNA_DIMENSIONS),
        "total_fields": len(all_paths),
        "fields_per_dimension": per_dim,
        "field_paths": all_paths,
        "field_guidance_entries": len(FIELD_GUIDANCE),
    }


__all__ = [
    "DESIGN_DNA_SCHEMA",
    "DESIGN_DNA_DIMENSIONS",
    "FIELD_GUIDANCE",
    "get_schema_summary",
]
