"""
runtime/registration/adapter.py
ToolAdapter — converts a SynthesizedTool into a SkillRegistration.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from typing import List

from core.utils import stable_text_embedding
from runtime.registration.types import SkillRegistration
from runtime.synthesis.types import SynthesizedTool

_HIGH_RISK_CAPS = {"file_edit", "terminal", "network", "database_write"}
_MEDIUM_RISK_CAPS = {"code_analysis", "file_read", "api_call"}


class ToolAdapter:
    """Converts a SynthesizedTool into a SkillRegistration."""

    def __init__(self, embedding_dimensions: int = 256) -> None:
        self._embedding_dim = embedding_dimensions

    def adapt(self, tool: SynthesizedTool) -> SkillRegistration:
        risk_level = self._assess_risk(tool.blueprint.required_capabilities)
        keywords = self._extract_keywords(tool)
        embedding = stable_text_embedding(
            f"{tool.blueprint.name} {tool.blueprint.description} {' '.join(keywords)}",
            self._embedding_dim,
        )

        return SkillRegistration(
            skill_id=f"synth-{tool.tool_id}",
            name=tool.blueprint.name,
            description=tool.blueprint.description,
            keywords=keywords,
            risk_level=risk_level,
            dependencies=tool.blueprint.required_capabilities,
            embedding_vector=embedding,
            input_schema=tool.blueprint.input_schema,
            output_schema=tool.blueprint.output_schema,
            tags=set(tool.blueprint.tags),
            version=tool.blueprint.version,
            source_tool_id=tool.tool_id,
            registered_at=datetime.now(timezone.utc),
        )

    def _assess_risk(self, capabilities: List[str]) -> str:
        cap_set = set(capabilities)
        if cap_set & _HIGH_RISK_CAPS:
            return "high"
        if cap_set & _MEDIUM_RISK_CAPS:
            return "medium"
        return "low"

    def _extract_keywords(self, tool: SynthesizedTool) -> List[str]:
        text = f"{tool.blueprint.name} {tool.blueprint.description}"
        words = re.findall(r"[a-z0-9]+", text.lower())
        unique = list(dict.fromkeys(words))
        return unique[:10]
