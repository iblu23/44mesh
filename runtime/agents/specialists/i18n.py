"""
runtime/agents/specialists/i18n.py
Internationalization agent.

Capabilities:
- Translation management
- Locale handling
- i18n code generation
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

from runtime.agents.base import AgentConfig, BaseAgent
from runtime.interfaces import AgentCapability, AgentResult, Result
from runtime.orchestration.contracts import AgentCapability as ManifestCapability
from runtime.execution.sandbox import ExecutionContext
from runtime.orchestration.contracts import AgentManifest


class I18nAgent(BaseAgent):
    """Agent for internationalization tasks."""

    @property
    def agent_id(self) -> str:
        return "i18n"

    @property
    def capabilities(self) -> List[AgentCapability]:
        return [AgentCapability.DOCUMENTATION]

    @property
    def manifest(self) -> AgentManifest:
        return AgentManifest(
            agent_id=self.agent_id,
            name="i18n Agent",
            version="1.0.0",
            description="Manages internationalization and localization",
            capabilities=[
                ManifestCapability(
                    name="i18n_management",
                    description="Handle translations and locales",
                    input_schema="i18n_input.json",
                    output_schema="i18n_output.json",
                    estimated_tokens_in=200,
                    estimated_tokens_out=400,
                    average_duration_ms=1500,
                ),
            ],
            supported_execution_modes={"sequential"},
            max_concurrent_tasks=3,
            tags={"i18n", "localization", "translation"},
        )

    async def execute(
        self,
        context: ExecutionContext,
        input_data: Dict[str, Any],
    ) -> Result[AgentResult, Exception]:
        """Execute i18n task."""
        start_time = time.monotonic()

        try:
            task = input_data.get("task", "extract_strings")
            content = input_data.get("content", "")
            target_locale = input_data.get("target_locale", "en")

            if task == "extract_strings":
                output = self._extract_strings(content)
            elif task == "generate_keys":
                output = self._generate_keys(content)
            else:
                output = {"message": f"i18n task: {task}"}

            duration_ms = int((time.monotonic() - start_time) * 1000)

            result = self._create_result(
                success=True,
                output={
                    "task": task,
                    "target_locale": target_locale,
                    **output,
                },
                tokens_used=len(content.split()) if content else 50,
                duration_ms=duration_ms,
            )

            self._record_execution(True, duration_ms, result.tokens_used)
            return Result.ok(result)

        except Exception as e:
            duration_ms = int((time.monotonic() - start_time) * 1000)
            self._record_execution(False, duration_ms, 0)
            return Result.err(e)

    def _extract_strings(self, content: str) -> Dict[str, Any]:
        """Extract translatable strings from content."""
        # Simple extraction - find quoted strings
        import re
        strings = re.findall(r'["\']([^"\']{3,})["\']', content)
        return {
            "extracted_count": len(strings),
            "strings": strings[:20],  # Limit
            "suggested_keys": [f"key_{i}" for i in range(min(len(strings), 20))],
        }

    def _generate_keys(self, content: str) -> Dict[str, Any]:
        """Generate i18n keys for content."""
        base = content.lower().replace(" ", "_")[:30]
        return {
            "base_key": base,
            "variants": [f"{base}_title", f"{base}_description"],
        }
