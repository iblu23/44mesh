"""
runtime/agents/specialists/figma.py
UI/Figma agent for design-to-code workflows.

Capabilities:
- Figma design parsing
- Design-to-code conversion
- Component generation
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

from runtime.agents.base import AgentConfig, BaseAgent
from runtime.interfaces import AgentCapability, AgentResult, Result
from runtime.orchestration.contracts import AgentCapability as ManifestCapability
from runtime.execution.sandbox import ExecutionContext
from runtime.orchestration.contracts import AgentManifest


class UIFigmaAgent(BaseAgent):
    """Agent for Figma/UI design-to-code workflows."""

    @property
    def agent_id(self) -> str:
        return "ui_figma"

    @property
    def capabilities(self) -> List[AgentCapability]:
        return [AgentCapability.CODE_GENERATION, AgentCapability.DOCUMENTATION]

    @property
    def manifest(self) -> AgentManifest:
        return AgentManifest(
            agent_id=self.agent_id,
            name="UI/Figma Agent",
            version="1.0.0",
            description="Converts Figma designs to code",
            capabilities=[
                ManifestCapability(
                    name="design_to_code",
                    description="Convert designs to React/Tailwind code",
                    input_schema="figma_input.json",
                    output_schema="figma_output.json",
                    estimated_tokens_in=800,
                    estimated_tokens_out=1200,
                    average_duration_ms=6000,
                ),
            ],
            supported_execution_modes={"sequential"},
            max_concurrent_tasks=2,
            tags={"figma", "ui", "design-to-code", "react"},
        )

    async def execute(
        self,
        context: ExecutionContext,
        input_data: Dict[str, Any],
    ) -> Result[AgentResult, Exception]:
        """Execute Figma/UI task."""
        start_time = time.monotonic()

        try:
            task = input_data.get("task", "design_to_code")
            design_data = input_data.get("design_data", {})
            target_framework = input_data.get("target_framework", "react")

            if task == "design_to_code":
                output = self._convert_to_code(design_data, target_framework)
            elif task == "extract_tokens":
                output = self._extract_tokens(design_data)
            else:
                output = {"message": f"Figma task: {task}"}

            duration_ms = int((time.monotonic() - start_time) * 1000)

            result = self._create_result(
                success=True,
                output=output,
                tokens_used=200,
                duration_ms=duration_ms,
            )

            self._record_execution(True, duration_ms, result.tokens_used)
            return Result.ok(result)

        except Exception as e:
            duration_ms = int((time.monotonic() - start_time) * 1000)
            self._record_execution(False, duration_ms, 0)
            return Result.err(e)

    def _convert_to_code(
        self, design_data: Dict[str, Any], framework: str
    ) -> Dict[str, Any]:
        """Convert design to code."""
        component_name = design_data.get("name", "Component")

        if framework == "react":
            code = self._generate_react_component(component_name, design_data)
        elif framework == "vue":
            code = self._generate_vue_component(component_name, design_data)
        else:
            code = f"// {framework} component: {component_name}"

        return {
            "framework": framework,
            "component_name": component_name,
            "code": code,
            "file_extension": ".tsx" if framework == "react" else ".vue",
        }

    def _generate_react_component(
        self, name: str, design: Dict[str, Any]
    ) -> str:
        """Generate React component."""
        jsx_comment = "{/* Converted from Figma design */}"
        return (
            f"import React from 'react';\n\n"
            f"interface {name}Props {{\n"
            f"  children?: React.ReactNode;\n"
            f"}}\n\n"
            f"export const {name}: React.FC<{name}Props> = (props) => {{\n"
            f"  return (\n"
            f'    <div className="{name.lower()}">\n'
            f"      {jsx_comment}\n"
            f"      <p>{name} Component</p>\n"
            f"    </div>\n"
            f"  );\n"
            f"}};\n"
        )

    def _generate_vue_component(self, name: str, design: Dict[str, Any]) -> str:
        """Generate Vue component."""
        return f'''<template>
  <div class="{name.lower()}">
    <p>{name} Component</p>
  </div>
</template>

<script setup lang="ts">
// Converted from Figma design
</script>
'''

    def _extract_tokens(self, design_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract design tokens from Figma data."""
        return {
            "tokens": [
                {"name": "primary", "value": design_data.get("primaryColor", "#000")},
                {"name": "secondary", "value": design_data.get("secondaryColor", "#fff")},
                {"name": "font-base", "value": design_data.get("fontFamily", "system-ui")},
            ],
            "source": "figma",
        }
