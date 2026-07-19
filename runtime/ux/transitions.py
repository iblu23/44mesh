"""
runtime/ux/transitions.py
Page and component transition designer.

System 11: UX Polish Engine
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from runtime.interfaces import Result


@dataclass
class TransitionSpec:
    """Transition specification."""

    name: str
    enter_duration_ms: int
    leave_duration_ms: int
    easing: str
    enter_transform: str = ""
    leave_transform: str = ""
    enter_opacity: float = 1.0
    leave_opacity: float = 0.0


class TransitionDesigner:
    """
    Page and component transition designer.

    Provides transition specifications for:
    - Page transitions
    - Modal/dialog animations
    - List item animations
    - Route transitions
    """

    EASING = {
        "smooth": "cubic-bezier(0.4, 0, 0.2, 1)",
        "bounce": "cubic-bezier(0.68, -0.55, 0.265, 1.55)",
        "snap": "cubic-bezier(0.4, 0, 1, 1)",
    }

    def __init__(self) -> None:
        self._specs: Dict[str, TransitionSpec] = {}
        self._initialize_specs()

    def _initialize_specs(self) -> None:
        """Initialize standard transition specs."""
        self._specs = {
            "fade": TransitionSpec(
                name="Fade",
                enter_duration_ms=300,
                leave_duration_ms=200,
                easing=self.EASING["smooth"],
                enter_opacity=1.0,
                leave_opacity=0.0,
            ),
            "slide_up": TransitionSpec(
                name="Slide Up",
                enter_duration_ms=350,
                leave_duration_ms=250,
                easing=self.EASING["smooth"],
                enter_transform="translateY(0)",
                leave_transform="translateY(20px)",
            ),
            "slide_down": TransitionSpec(
                name="Slide Down",
                enter_duration_ms=350,
                leave_duration_ms=250,
                easing=self.EASING["smooth"],
                enter_transform="translateY(0)",
                leave_transform="translateY(-20px)",
            ),
            "scale": TransitionSpec(
                name="Scale",
                enter_duration_ms=300,
                leave_duration_ms=200,
                easing=self.EASING["bounce"],
                enter_transform="scale(1)",
                leave_transform="scale(0.95)",
            ),
            "modal": TransitionSpec(
                name="Modal",
                enter_duration_ms=250,
                leave_duration_ms=200,
                easing=self.EASING["smooth"],
                enter_transform="scale(1) translateY(0)",
                leave_transform="scale(0.95) translateY(10px)",
            ),
            "page": TransitionSpec(
                name="Page Transition",
                enter_duration_ms=400,
                leave_duration_ms=300,
                easing=self.EASING["smooth"],
                enter_opacity=1.0,
                leave_opacity=0.0,
                enter_transform="translateX(0)",
                leave_transform="translateX(-20px)",
            ),
        }

    def get_spec(self, transition_name: str) -> Optional[TransitionSpec]:
        """Get transition specification."""
        return self._specs.get(transition_name)

    def generate_css(self, transition_name: str) -> Result[str, Exception]:
        """Generate CSS for a transition."""
        try:
            spec = self._specs.get(transition_name)
            if not spec:
                return Result.err(ValueError(f"Unknown transition: {transition_name}"))

            css_lines = []

            # Enter animation
            css_lines.append(f".enter {{")
            css_lines.append(f"  animation: {transition_name}-enter {spec.enter_duration_ms}ms {spec.easing};")
            css_lines.append("}")

            # Leave animation
            css_lines.append(f".leave {{")
            css_lines.append(f"  animation: {transition_name}-leave {spec.leave_duration_ms}ms {spec.easing};")
            css_lines.append("}")

            return Result.ok("\n".join(css_lines))

        except Exception as e:
            return Result.err(e)

    def get_reduced_motion_fallback(
        self,
        transition_name: str,
    ) -> Result[TransitionSpec, Exception]:
        """Get reduced motion accessible version."""
        try:
            spec = self._specs.get(transition_name)
            if not spec:
                return Result.err(ValueError(f"Unknown transition: {transition_name}"))

            # Create instant version with just opacity
            reduced = TransitionSpec(
                name=f"{spec.name} (Reduced Motion)",
                enter_duration_ms=0,
                leave_duration_ms=0,
                easing="linear",
                enter_opacity=1.0,
                leave_opacity=0.0,
            )

            return Result.ok(reduced)

        except Exception as e:
            return Result.err(e)
