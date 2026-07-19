"""
runtime/ux/microinteractions.py
Microinteraction timing and specifications.

System 11: UX Polish Engine
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from runtime.interfaces import Result


@dataclass
class InteractionSpec:
    """Specification for a microinteraction."""

    name: str
    duration_ms: int
    easing: str
    delay_ms: int = 0
    properties: List[str] = None


class MicroInteractionEngine:
    """
    Microinteraction timing and specification engine.

    Provides standards for:
    - Button feedback
    - Hover states
    - Focus states
    - Loading indicators
    - Toggle animations
    """

    # Timing standards (based on Material Design + human perception)
    TIMING = {
        "instant": 0,
        "fast": 150,
        "normal": 300,
        "emphasis": 450,
        "complex": 600,
    }

    # Easing functions
    EASING = {
        "standard": "cubic-bezier(0.4, 0.0, 0.2, 1)",
        "decelerate": "cubic-bezier(0.0, 0.0, 0.2, 1)",
        "accelerate": "cubic-bezier(0.4, 0.0, 1, 1)",
        "sharp": "cubic-bezier(0.4, 0.0, 0.6, 1)",
        "bounce": "cubic-bezier(0.68, -0.55, 0.265, 1.55)",
    }

    def __init__(self) -> None:
        self._specs: Dict[str, InteractionSpec] = {}
        self._initialize_specs()

    def _initialize_specs(self) -> None:
        """Initialize standard microinteraction specs."""
        self._specs = {
            "button_hover": InteractionSpec(
                name="Button Hover",
                duration_ms=self.TIMING["fast"],
                easing=self.EASING["standard"],
                properties=["background-color", "transform", "box-shadow"],
            ),
            "button_press": InteractionSpec(
                name="Button Press",
                duration_ms=self.TIMING["instant"],
                easing=self.EASING["sharp"],
                properties=["transform"],
            ),
            "button_release": InteractionSpec(
                name="Button Release",
                duration_ms=self.TIMING["fast"],
                easing=self.EASING["decelerate"],
                properties=["transform", "box-shadow"],
            ),
            "focus_ring": InteractionSpec(
                name="Focus Ring",
                duration_ms=self.TIMING["fast"],
                easing=self.EASING["standard"],
                properties=["outline", "box-shadow"],
            ),
            "toggle_on": InteractionSpec(
                name="Toggle On",
                duration_ms=self.TIMING["normal"],
                easing=self.EASING["standard"],
                properties=["transform", "background-color"],
            ),
            "toggle_off": InteractionSpec(
                name="Toggle Off",
                duration_ms=self.TIMING["normal"],
                easing=self.EASING["standard"],
                properties=["transform", "background-color"],
            ),
            "card_hover": InteractionSpec(
                name="Card Hover",
                duration_ms=self.TIMING["normal"],
                easing=self.EASING["decelerate"],
                properties=["transform", "box-shadow"],
            ),
            "tooltip_show": InteractionSpec(
                name="Tooltip Show",
                duration_ms=self.TIMING["fast"],
                easing=self.EASING["decelerate"],
                delay_ms=200,  # Delay before showing
                properties=["opacity", "transform"],
            ),
            "tooltip_hide": InteractionSpec(
                name="Tooltip Hide",
                duration_ms=self.TIMING["fast"],
                easing=self.EASING["accelerate"],
                properties=["opacity"],
            ),
            "input_focus": InteractionSpec(
                name="Input Focus",
                duration_ms=self.TIMING["fast"],
                easing=self.EASING["standard"],
                properties=["border-color", "box-shadow"],
            ),
            "skeleton_pulse": InteractionSpec(
                name="Skeleton Pulse",
                duration_ms=1500,
                easing="linear",
                properties=["opacity"],
            ),
        }

    def get_spec(self, interaction_name: str) -> Optional[InteractionSpec]:
        """Get specification for an interaction."""
        return self._specs.get(interaction_name)

    def generate_css(
        self,
        interaction_name: str,
        custom_properties: Optional[Dict[str, Any]] = None,
    ) -> Result[str, Exception]:
        """Generate CSS for a microinteraction."""
        try:
            spec = self._specs.get(interaction_name)
            if not spec:
                return Result.err(ValueError(f"Unknown interaction: {interaction_name}"))

            # Build CSS
            css_parts = []

            # Base transition
            properties_str = ", ".join(spec.properties)
            css_parts.append(
                f"transition: {properties_str} {spec.duration_ms}ms {spec.easing};"
            )

            # Add delay if present
            if spec.delay_ms > 0:
                css_parts.append(f"transition-delay: {spec.delay_ms}ms;")

            return Result.ok("\n  ".join(css_parts))

        except Exception as e:
            return Result.err(e)

    def get_accessibility_note(
        self,
        interaction_name: str,
    ) -> Result[str, Exception]:
        """Get accessibility guidance for an interaction."""
        try:
            notes = {
                "button_hover": "Ensure sufficient color contrast (WCAG 4.5:1)",
                "button_press": "Provide haptic feedback on mobile when available",
                "focus_ring": "Focus ring must be visible and have 3:1 contrast",
                "toggle_on": "Include ARIA state changes (aria-checked)",
                "toggle_off": "Include ARIA state changes (aria-checked)",
                "tooltip_show": "Tooltip must be keyboard accessible (ESC to close)",
                "tooltip_hide": "Hide tooltip on blur, not just mouseleave",
                "input_focus": "Maintain focus indicator even with mouse click",
                "skeleton_pulse": "Respect prefers-reduced-motion",
            }

            note = notes.get(interaction_name, "No specific guidance")
            return Result.ok(note)

        except Exception as e:
            return Result.err(e)

    def customize_spec(
        self,
        base_spec_name: str,
        overrides: Dict[str, Any],
    ) -> Result[InteractionSpec, Exception]:
        """Create customized spec from base."""
        try:
            base = self._specs.get(base_spec_name)
            if not base:
                return Result.err(ValueError(f"Unknown base spec: {base_spec_name}"))

            custom = InteractionSpec(
                name=overrides.get("name", base.name),
                duration_ms=overrides.get("duration_ms", base.duration_ms),
                easing=overrides.get("easing", base.easing),
                delay_ms=overrides.get("delay_ms", base.delay_ms),
                properties=overrides.get("properties", base.properties),
            )

            return Result.ok(custom)

        except Exception as e:
            return Result.err(e)
