"""
runtime/agents/specialists/writer.py
Content writer agent for documentation and copy.

Capabilities:
- Documentation writing
- Technical writing
- Content generation
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

from runtime.agents.base import AgentConfig, BaseAgent
from runtime.interfaces import AgentCapability, AgentResult, Result
from runtime.orchestration.contracts import AgentCapability as ManifestCapability
from runtime.execution.sandbox import ExecutionContext
from runtime.orchestration.contracts import AgentManifest


class ContentWriterAgent(BaseAgent):
    """Agent for content and documentation writing."""

    @property
    def agent_id(self) -> str:
        return "content_writer"

    @property
    def capabilities(self) -> List[AgentCapability]:
        return [AgentCapability.DOCUMENTATION]

    @property
    def manifest(self) -> AgentManifest:
        return AgentManifest(
            agent_id=self.agent_id,
            name="Content Writer Agent",
            version="1.0.0",
            description="Writes documentation, READMEs, and technical content",
            capabilities=[
                ManifestCapability(
                    name="documentation",
                    description="Generate technical documentation",
                    input_schema="writer_input.json",
                    output_schema="writer_output.json",
                    estimated_tokens_in=300,
                    estimated_tokens_out=1000,
                    average_duration_ms=4000,
                ),
            ],
            supported_execution_modes={"sequential"},
            max_concurrent_tasks=3,
            tags={"writing", "documentation", "content"},
        )

    async def execute(
        self,
        context: ExecutionContext,
        input_data: Dict[str, Any],
    ) -> Result[AgentResult, Exception]:
        """Execute writing task."""
        start_time = time.monotonic()

        try:
            content_type = input_data.get("content_type", "documentation")
            topic = input_data.get("topic", "")
            audience = input_data.get("audience", "developers")

            # Generate content
            content = self._generate_content(content_type, topic, audience)

            duration_ms = int((time.monotonic() - start_time) * 1000)

            result = self._create_result(
                success=True,
                output={
                    "content": content,
                    "content_type": content_type,
                    "topic": topic,
                    "audience": audience,
                    "word_count": len(content.split()),
                },
                tokens_used=len(content.split()) * 2,
                duration_ms=duration_ms,
            )

            self._record_execution(True, duration_ms, result.tokens_used)
            return Result.ok(result)

        except Exception as e:
            duration_ms = int((time.monotonic() - start_time) * 1000)
            self._record_execution(False, duration_ms, 0)
            return Result.err(e)

    def _generate_content(
        self, content_type: str, topic: str, audience: str
    ) -> str:
        """Generate content based on parameters."""
        templates = {
            "documentation": f"# {topic}\n\nDocumentation for {audience}.\n\n## Overview\n\n...",
            "readme": f"# {topic}\n\n[![Build Status](...)](...)\n\n## Installation\n\n```bash\npip install {topic.lower()}\n```\n\n## Usage\n\n...",
            "api_doc": f"# {topic} API\n\n## Endpoints\n\n...",
        }
        return templates.get(content_type, f"# {topic}\n\nContent for {audience}.")
