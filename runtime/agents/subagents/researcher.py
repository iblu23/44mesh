"""
runtime/agents/subagents/researcher.py
Researcher agent for knowledge research.

Capabilities:
- Research queries
- Knowledge synthesis
- Documentation search
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

from runtime.agents.base import AgentConfig, BaseAgent
from runtime.interfaces import AgentCapability, AgentResult, Result
from runtime.orchestration.contracts import AgentCapability as ManifestCapability
from runtime.execution.sandbox import ExecutionContext
from runtime.orchestration.contracts import AgentManifest


class ResearcherAgent(BaseAgent):
    """Agent for research and knowledge synthesis."""

    @property
    def agent_id(self) -> str:
        return "researcher"

    @property
    def capabilities(self) -> List[AgentCapability]:
        return [AgentCapability.ANALYSIS, AgentCapability.DOCUMENTATION]

    @property
    def manifest(self) -> AgentManifest:
        return AgentManifest(
            agent_id=self.agent_id,
            name="Researcher Agent",
            version="1.0.0",
            description="Researches topics and synthesizes knowledge",
            capabilities=[
                ManifestCapability(
                    name="research",
                    description="Research and synthesize information",
                    input_schema="research_input.json",
                    output_schema="research_output.json",
                    estimated_tokens_in=300,
                    estimated_tokens_out=1000,
                    average_duration_ms=5000,
                ),
            ],
            supported_execution_modes={"sequential"},
            max_concurrent_tasks=2,
            tags={"research", "knowledge", "synthesis"},
        )

    async def execute(
        self,
        context: ExecutionContext,
        input_data: Dict[str, Any],
    ) -> Result[AgentResult, Exception]:
        """Execute research task."""
        start_time = time.monotonic()

        try:
            topic = input_data.get("topic", "")
            depth = input_data.get("depth", "standard")

            # Gather information
            findings = await self._research_topic(topic, depth)

            # Synthesize
            synthesis = self._synthesize(findings)

            duration_ms = int((time.monotonic() - start_time) * 1000)

            result = self._create_result(
                success=True,
                output={
                    "topic": topic,
                    "depth": depth,
                    "findings_count": len(findings),
                    "findings": findings[:10],
                    "synthesis": synthesis,
                },
                tokens_used=len(topic.split()) * 5,
                duration_ms=duration_ms,
            )

            self._record_execution(True, duration_ms, result.tokens_used)
            return Result.ok(result)

        except Exception as e:
            duration_ms = int((time.monotonic() - start_time) * 1000)
            self._record_execution(False, duration_ms, 0)
            return Result.err(e)

    async def _research_topic(
        self, topic: str, depth: str
    ) -> List[Dict[str, Any]]:
        """Research a topic."""
        # Query memory for relevant information
        memory_result = await self._get_context_from_memory(topic, limit=20)

        findings = []
        for record in memory_result:
            content = record.get("content", {})
            findings.append({
                "source": record.get("record_id", "unknown"),
                "type": record.get("record_type", "unknown"),
                "content": str(content)[:500],
                "relevance": "high",
            })

        # Adjust based on depth
        if depth == "deep":
            # Add more detailed analysis
            findings.append({
                "source": "analysis",
                "type": "synthesis",
                "content": f"Deep analysis of {topic}",
                "relevance": "high",
            })

        return findings

    def _synthesize(self, findings: List[Dict[str, Any]]) -> str:
        """Synthesize findings into summary."""
        if not findings:
            return "No findings available."

        summary_parts = [
            f"Research Summary ({len(findings)} sources)",
            "",
            "Key Points:",
        ]

        for i, finding in enumerate(findings[:5], 1):
            content = finding.get("content", "")[:100]
            summary_parts.append(f"{i}. {content}...")

        return "\n".join(summary_parts)
