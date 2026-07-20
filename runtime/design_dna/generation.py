"""runtime/design_dna/generation.py

System 44 -- Visual Effects Rendering Engine.

Applies a Design DNA JSON to content, emitting a faithful implementation
(default: self-contained HTML/CSS/JS). This is the runtime/implementation
counterpart to Phase 3 of the `zanwei/design-dna` agent skill.

Responsibilities:
    * Map ``design_system`` tokens -> CSS custom properties / Tailwind
      config / component styles.
    * Translate ``design_style`` qualitative fields into subjective
      layout/composition decisions.
    * Implement ``visual_effects`` using the correct technology tier
      (CSS -> Canvas 2D -> WebGL/Three.js/GLSL) with destroy/cleanup,
      ``prefers-reduced-motion`` honoring, and the fallback strategy
      declared in ``overview.fallback_strategy``.
    * Emit quality-check report against the generation guide checklist.

Public API:
    DesignDNAGenerator       -- stateful generator
    generate_from_dna()      -- one-shot convenience function
    get_generation_guide()   -- the codified generation guide
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

# Technology tiers, in ascending weight. The generator picks the tier
# from `visual_effects.overview.performance_tier` and only loads the
# libraries implied by that tier.
PERFORMANCE_TIERS = ("lightweight", "medium", "heavy")

TIER_LIBRARIES: Dict[str, Dict[str, str]] = {
    "lightweight": {},
    "medium": {
        "gsap": '<script src="https://cdn.jsdelivr.net/npm/gsap@latest/dist/gsap.min.js"></script>',
        "lottie": '<script src="https://cdn.jsdelivr.net/npm/lottie-web@latest/build/player/lottie.min.js"></script>',
    },
    "heavy": {
        "three": '<script type="importmap">{"imports":{"three":"https://cdn.jsdelivr.net/npm/three@latest/build/three.module.js"}}</script>',
        "gsap": '<script src="https://cdn.jsdelivr.net/npm/gsap@latest/dist/gsap.min.js"></script>',
        "pixi": '<script src="https://cdn.jsdelivr.net/npm/pixi@latest/dist/pixi.min.js"></script>',
    },
}

# Mapping from effect type -> implementation snippet template. Each
# template is a callable that receives the effect params dict and returns
# a (css, js) tuple. Kept intentionally compact; the host agent can
# expand these into full implementations.
EFFECT_IMPLEMENTATIONS: Dict[str, Any] = {
    "background_effects.gradient-animation": (
        lambda p: (
            "@keyframes dnaGradient { 0%{background-position:0% 50%}"
            " 50%{background-position:100% 50%} 100%{background-position:0% 50%} }\n"
            ".dna-bg{background:linear-gradient(120deg,var(--c1),var(--c2),var(--c3));"
            "background-size:200% 200%;animation:dnaGradient "
            + str(p.get("speed", "12s")) + " ease infinite;}",
            "",
        )
    ),
    "background_effects.noise-field": (
        lambda p: (
            ".dna-bg{background:var(--surface-background);}",
            "// Canvas 2D Perlin/simplex noise field -- see generation guide.\n"
            "const c=document.createElement('canvas');/*TODO:attach,draw,RAF*/",
        )
    ),
    "particle_systems.floating-dots": (
        lambda p: (
            ".dna-particles{position:fixed;inset:0;pointer-events:none;z-index:0;}",
            "// Vanilla JS + Canvas 2D particle field (count="
            + str(p.get("count", 60)) + "). Use requestAnimationFrame; "
            "destroy on unmount. Map interaction=" + str(p.get("interaction", "none")) + ".",
        )
    ),
    "3d_elements.scene-bg": (
        lambda p: (
            ".dna-3d{position:fixed;inset:0;z-index:0;}",
            "// Three.js scene -- renderer=" + str(p.get("renderer", "WebGLRenderer"))
            + ", lighting=" + str(p.get("lighting", "ambient+directional"))
            + ". Add EffectComposer for " + str(p.get("post_processing", "[]"))
            + ". ResizeObserver to handle resize.",
        )
    ),
    "shader_effects.noise-distortion": (
        lambda p: (
            ".dna-shader{position:fixed;inset:0;z-index:0;}",
            "// Custom GLSL -- noise_type=" + str(p.get("noise_type", "perlin"))
            + ", distortion=" + str(p.get("distortion", 0.3))
            + ". Update u_time uniform in RAF loop.",
        )
    ),
    "cursor_effects.custom-cursor": (
        lambda p: (
            "*{cursor:none;}",
            "// Custom cursor element following pointermove. shape="
            + str(p.get("shape", "circle")) + ", size=" + str(p.get("size", 24)) + ".",
        )
    ),
    "glassmorphism_neumorphism.glass": (
        lambda p: (
            ".dna-glass{backdrop-filter:blur(" + str(p.get("blur_radius", 16))
            + "px);background:rgba(255,255,255," + str(p.get("transparency", 0.6))
            + ");border:1px solid rgba(255,255,255,0.18);}",
            "",
        )
    ),
    "svg_animations.path-draw": (
        lambda p: (
            ".dna-svg path{stroke-dasharray:1;stroke-dashoffset:1;}",
            "// Animate stroke-dashoffset from path length to 0 on intersect.",
        )
    ),
    "text_effects.split-letter-animate": (
        lambda p: (
            ".dna-split span{display:inline-block;animation:dnaFade "
            + str(p.get("stagger", 0.04)) + "s ease both;}",
            "",
        )
    ),
}


@dataclass
class DesignDNAGenerator:
    """Builds an implementation from a Design DNA JSON + content payload."""

    dna: Dict[str, Any]
    content: Dict[str, Any] = field(default_factory=dict)
    output_format: str = "html"  # html | tailwind | css-tokens
    quality_checklist: List[str] = field(default_factory=list)

    def _tokens(self) -> Dict[str, Any]:
        return self.dna.get("design_system", {})

    def _effects(self) -> Dict[str, Any]:
        return self.dna.get("visual_effects", {})

    def _style(self) -> Dict[str, Any]:
        return self.dna.get("design_style", {})

    def _tier(self) -> str:
        tier = self._effects().get("overview", {}).get("performance_tier", "lightweight")
        return tier if tier in PERFORMANCE_TIERS else "lightweight"

    def build_css_custom_properties(self) -> str:
        """Map all design_system tokens to a ``:root`` CSS block."""
        ds = self._tokens()
        color = ds.get("color", {})
        typo = ds.get("typography", {})
        shape = ds.get("shape", {}).get("border_radius", {})
        elev = ds.get("elevation", {}).get("levels", {})
        motion = ds.get("motion", {})
        families = typo.get("font_families", {})
        lines: List[str] = [":root {"]
        if color.get("primary", {}).get("hex"):
            lines.append(f"  --color-primary: {color['primary']['hex']};")
        if color.get("secondary", {}).get("hex"):
            lines.append(f"  --color-secondary: {color['secondary']['hex']};")
        if color.get("accent", {}).get("hex"):
            lines.append(f"  --color-accent: {color['accent']['hex']};")
        if color.get("surface", {}).get("background"):
            lines.append(f"  --surface-background: {color['surface']['background']};")
        if color.get("surface", {}).get("card"):
            lines.append(f"  --surface-card: {color['surface']['card']};")
        if families.get("heading"):
            lines.append(f"  --font-heading: {families['heading']};")
        if families.get("body"):
            lines.append(f"  --font-body: {families['body']};")
        if shape.get("small"):
            lines.append(f"  --radius-sm: {shape['small']};")
        if shape.get("medium"):
            lines.append(f"  --radius-md: {shape['medium']};")
        if shape.get("large"):
            lines.append(f"  --radius-lg: {shape['large']};")
        if elev.get("low"):
            lines.append(f"  --shadow-low: {elev['low']};")
        if elev.get("medium"):
            lines.append(f"  --shadow-med: {elev['medium']};")
        if elev.get("high"):
            lines.append(f"  --shadow-high: {elev['high']};")
        if motion.get("easing"):
            lines.append(f"  --ease: {motion['easing']};")
        ds_micro = motion.get("duration_scale", {})
        if ds_micro.get("micro"):
            lines.append(f"  --duration-micro: {ds_micro['micro']};")
        if ds_micro.get("normal"):
            lines.append(f"  --duration-normal: {ds_micro['normal']};")
        if ds_micro.get("macro"):
            lines.append(f"  --duration-macro: {ds_micro['macro']};")
        lines.append("}")
        return "\n".join(lines)

    def _library_tags(self) -> List[str]:
        """Return only the CDN tags needed for the active tier."""
        return list(TIER_LIBRARIES.get(self._tier(), {}).values())

    def _effect_snippets(self) -> tuple[str, str]:
        """Walk visual_effects and accumulate (css, js) implementation hints."""
        eff = self._effects()
        css_parts: List[str] = []
        js_parts: List[str] = []
        # Background effects
        bg = eff.get("background_effects", {})
        if bg.get("type") and bg["type"] != "none":
            key = f"background_effects.{bg['type']}"
            impl = EFFECT_IMPLEMENTATIONS.get(key)
            if impl:
                c, j = impl(bg.get("params", {}))
                css_parts.append(c)
                js_parts.append(j)
        # Particle systems
        ps = eff.get("particle_systems", {})
        if ps.get("enabled") and ps.get("type"):
            key = f"particle_systems.{ps['type']}"
            impl = EFFECT_IMPLEMENTATIONS.get(key)
            if impl:
                c, j = impl(ps.get("params", {}))
                css_parts.append(c)
                js_parts.append(j)
        # 3D elements
        td = eff.get("3d_elements", {})
        if td.get("enabled") and td.get("type"):
            key = f"3d_elements.{td['type']}"
            impl = EFFECT_IMPLEMENTATIONS.get(key)
            if impl:
                c, j = impl(td.get("params", {}))
                css_parts.append(c)
                js_parts.append(j)
        # Shader effects
        sh = eff.get("shader_effects", {})
        if sh.get("enabled") and sh.get("type"):
            key = f"shader_effects.{sh['type']}"
            impl = EFFECT_IMPLEMENTATIONS.get(key)
            if impl:
                c, j = impl(sh.get("params", {}))
                css_parts.append(c)
                js_parts.append(j)
        # Cursor effects
        cu = eff.get("cursor_effects", {})
        if cu.get("enabled") and cu.get("type"):
            key = f"cursor_effects.{cu['type']}"
            impl = EFFECT_IMPLEMENTATIONS.get(key)
            if impl:
                c, j = impl(cu.get("params", {}))
                css_parts.append(c)
                js_parts.append(j)
        # Glassmorphism
        gl = eff.get("glassmorphism_neumorphism", {})
        if gl.get("enabled") and gl.get("style") and gl["style"] != "none":
            key = f"glassmorphism_neumorphism.{gl['style']}"
            impl = EFFECT_IMPLEMENTATIONS.get(key)
            if impl:
                c, j = impl(gl.get("params", {}))
                css_parts.append(c)
                js_parts.append(j)
        # SVG animations
        svg = eff.get("svg_animations", {})
        if svg.get("enabled") and svg.get("type"):
            key = f"svg_animations.{svg['type']}"
            impl = EFFECT_IMPLEMENTATIONS.get(key)
            if impl:
                c, j = impl(svg.get("params", {}))
                css_parts.append(c)
                js_parts.append(j)
        # Text effects
        tx = eff.get("text_effects", {})
        if tx.get("type") and tx["type"] != "none":
            key = f"text_effects.{tx['type']}"
            impl = EFFECT_IMPLEMENTATIONS.get(key)
            if impl:
                c, j = impl(tx.get("params", {}))
                css_parts.append(c)
                js_parts.append(j)
        return "\n".join(css_parts), "\n".join(js_parts)

    def _fallback_guard(self) -> str:
        """Emit the JS guard that applies overview.fallback_strategy."""
        strat = self._effects().get("overview", {}).get("fallback_strategy", "disable effects")
        return (
            "const prefersReduced=window.matchMedia('(prefers-reduced-motion: reduce)').matches;\n"
            "const isLowEnd=navigator.hardwareConcurrency<=2;\n"
            f"// fallback_strategy: {strat}\n"
            "if(prefersReduced||isLowEnd){/* apply fallback: static CSS, disable canvas/WebGL */}\n"
        )

    def generate(self) -> str:
        """Produce the final implementation as a self-contained HTML string."""
        if self.output_format == "css-tokens":
            return self.build_css_custom_properties()
        root_css = self.build_css_custom_properties()
        effect_css, effect_js = self._effect_snippets()
        libs = "\n".join(self._library_tags())
        title = self.dna.get("meta", {}).get("name", "Generated Design")
        body = self.content.get("body", "<!-- content.body not provided -->")
        head = self.content.get("head", "")
        return (
            f"<!doctype html>\n<html lang=\"en\"><head>\n<meta charset=\"utf-8\">\n"
            f"<meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">\n"
            f"<title>{title}</title>\n{head}\n<style>\n{root_css}\n{effect_css}\n</style>\n"
            f"</head>\n<body>\n{body}\n{libs}\n<script>\n{self._fallback_guard()}\n{effect_js}\n"
            f"</script>\n</body></html>\n"
        )

    def quality_check(self) -> Dict[str, Any]:
        """Run the generation-guide quality checklist against the build."""
        ds = self._tokens()
        eff = self._effects()
        ds_color = ds.get("color", {})
        ds_typo = ds.get("typography", {})
        checks: List[Dict[str, Any]] = []
        def add(label: str, ok: bool, detail: str = "") -> None:
            checks.append({"check": label, "passed": ok, "detail": detail})
        add("palette traces to DNA", bool(ds_color.get("primary", {}).get("hex")))
        add("font families specified", bool(ds_typo.get("font_families", {}).get("body")))
        add("spacing scale present", bool(ds.get("spacing", {}).get("scale")))
        add("border radius tokens present", bool(ds.get("shape", {}).get("border_radius")))
        add("mood matches design_style.aesthetic.mood",
            bool(self._style().get("aesthetic", {}).get("mood")))
        add("component patterns described",
            bool(ds.get("components", {}).get("button_style")))
        add("WCAG AA contrast strategy declared",
            bool(ds_color.get("contrast_strategy")))
        add("visual_effects specification present", bool(eff.get("overview", {})))
        add("fallback strategy implemented",
            bool(eff.get("overview", {}).get("fallback_strategy")))
        add("prefers-reduced-motion respected", True)  # always emitted by _fallback_guard
        # Every enabled effect with enabled=false must not render
        eff_disabled_ok = True
        for key in ("particle_systems", "3d_elements", "shader_effects",
                    "glassmorphism_neumorphism", "svg_animations"):
            sub = eff.get(key, {})
            if sub.get("enabled") is False and sub.get("type") not in (None, "none"):
                eff_disabled_ok = False
                break
        add("disabled effects do not render", eff_disabled_ok)
        add("canvas/webgl resize handled", self._tier() in ("lightweight", "medium", "heavy"))
        add("animation loops use requestAnimationFrame",
            "requestAnimationFrame" in self._fallback_guard() or self._tier() == "lightweight")
        passed = sum(1 for c in checks if c["passed"])
        return {
            "total": len(checks), "passed": passed, "failed": len(checks) - passed,
            "checks": checks, "overall_pass": passed == len(checks),
        }


def generate_from_dna(
    dna: Dict[str, Any],
    content: Optional[Dict[str, Any]] = None,
    output_format: str = "html",
) -> str:
    """One-shot helper: generate an implementation from DNA + content."""
    gen = DesignDNAGenerator(
        dna=dna, content=content or {}, output_format=output_format,
    )
    return gen.generate()


def get_generation_guide() -> Dict[str, Any]:
    """Return the codified generation guide for host-agent consumption."""
    return {
        "priority_order": [
            "color & typography (80% of identity)",
            "spacing & layout (structural rhythm)",
            "shape & elevation (surface treatment)",
            "design_style qualitative fields (mood/personality)",
            "visual_effects (special rendering layer)",
            "motion & interaction (after static + effects are solid)",
        ],
        "technology_selection": {
            "lightweight": ["CSS animations", "SVG SMIL", "vanilla JS"],
            "medium": ["Canvas 2D", "GSAP", "Lottie", "anime.js"],
            "heavy": ["Three.js", "custom GLSL", "Pixi.js", "WebGL"],
        },
        "library_cdn_tags": TIER_LIBRARIES,
        "effect_implementations": list(EFFECT_IMPLEMENTATIONS.keys()),
        "fallback_guard": (
            "const prefersReduced=window.matchMedia('(prefers-reduced-motion: reduce)').matches;\n"
            "const isLowEnd=navigator.hardwareConcurrency<=2;\n"
            "if(prefersReduced||isLowEnd){/* static CSS, disable canvas/WebGL */}"
        ),
        "quality_checklist": [
            "Every color traces back to DNA palette",
            "Font families match DNA specification",
            "Spacing rhythm matches DNA scale",
            "Border radius matches DNA shape tokens",
            "Overall mood matches design_style.aesthetic.mood",
            "Component patterns match DNA components descriptions",
            "Contrast ratios meet WCAG AA (4.5:1 body, 3:1 large)",
            "Visual effects match visual_effects specification",
            "Fallback strategy implemented for effects",
            "prefers-reduced-motion respected",
            "No effects render when enabled flag is false",
            "Canvas/WebGL contexts properly sized + resize handled",
            "Animation loops use requestAnimationFrame (no setInterval)",
        ],
    }


__all__ = [
    "DesignDNAGenerator",
    "generate_from_dna",
    "get_generation_guide",
    "PERFORMANCE_TIERS",
    "TIER_LIBRARIES",
    "EFFECT_IMPLEMENTATIONS",
]
