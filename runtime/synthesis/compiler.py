"""
runtime/synthesis/compiler.py
ToolCompiler — compiles validated ToolBlueprints into executable SynthesizedTools.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Callable, Optional

from runtime.synthesis.sandbox import safe_compile_function
from runtime.synthesis.types import SynthesizedTool, ToolBlueprint


class ToolCompiler:
    """Compiles a validated blueprint into an executable SynthesizedTool."""

    def compile(
        self,
        blueprint: ToolBlueprint,
    ) -> SynthesizedTool:
        callable_ref: Optional[Callable[..., Any]] = None

        if blueprint.implementation_type == "python_function":
            callable_ref = self._compile_python(blueprint)

        return SynthesizedTool(
            tool_id=f"tool-{uuid.uuid4().hex[:12]}",
            blueprint=blueprint,
            callable_ref=callable_ref,
            status="verified",
            registered_at=datetime.now(timezone.utc),
        )

    def _compile_python(
        self,
        blueprint: ToolBlueprint,
    ) -> Optional[Callable[..., Any]]:
        return safe_compile_function(blueprint.implementation_spec)
