"""
runtime/agents/core/rag.py
RAG Knowledge agent for retrieval-augmented generation.

Capabilities:
- Context retrieval
- Knowledge synthesis
- Source attribution
"""

from __future__ import annotations

import time
from typing import Any, Dict, List, Optional

from runtime.agents.base import AgentConfig, BaseAgent
from runtime.interfaces import AgentCapability, AgentResult, Result
from runtime.orchestration.contracts import AgentCapability as ManifestCapability
from runtime.execution.sandbox import ExecutionContext
from runtime.orchestration.contracts import AgentManifest


class RAGKnowledgeAgent(BaseAgent):
    """RAG agent for knowledge retrieval and synthesis."""

    @property
    def agent_id(self) -> str:
        return "rag_knowledge"

    @property
    def capabilities(self) -> List[AgentCapability]:
        return [AgentCapability.MEMORY_MANAGEMENT, AgentCapability.ANALYSIS]

    @property
    def manifest(self) -> AgentManifest:
        return AgentManifest(
            agent_id=self.agent_id,
            name="RAG Knowledge Agent",
            version="1.0.0",
            description="Retrieves and synthesizes knowledge from memory",
            capabilities=[
                ManifestCapability(
                    name="knowledge_retrieval",
                    description="Retrieve relevant knowledge for queries",
                    input_schema="rag_input.json",
                    output_schema="rag_output.json",
                    estimated_tokens_in=200,
                    estimated_tokens_out=1000,
                    average_duration_ms=2000,
                ),
            ],
            supported_execution_modes={"sequential"},
            max_concurrent_tasks=4,
            tags={"rag", "knowledge", "retrieval"},
        )

    async def execute(
        self,
        context: ExecutionContext,
        input_data: Dict[str, Any],
    ) -> Result[AgentResult, Exception]:
        """Execute RAG query."""
        start_time = time.monotonic()

        try:
            query = input_data.get("query", "")
            k = input_data.get("k", 5)

            # Retrieve from memory
            context_data = await self._get_context_from_memory(query, k)

            # Synthesize response
            synthesized = self._synthesize(query, context_data)

            duration_ms = int((time.monotonic() - start_time) * 1000)

            result = self._create_result(
                success=True,
                output={
                    "query": query,
                    "retrieved_contexts": len(context_data),
                    "synthesized_response": synthesized,
                    "sources": [ctx.get("record_id", "unknown") for ctx in context_data],
                },
                tokens_used=len(query.split()) * 3,
                duration_ms=duration_ms,
            )

            self._record_execution(True, duration_ms, result.tokens_used)
            return Result.ok(result)

        except Exception as e:
            duration_ms = int((time.monotonic() - start_time) * 1000)
            self._record_execution(False, duration_ms, 0)
            return Result.err(e)

    def _synthesize(self, query: str, contexts: List[Dict[str, Any]]) -> str:
        """Synthesize response from contexts."""
        if not contexts:
            return f"No relevant context found for: {query}"

        # Simple synthesis - concatenate relevant parts
        parts = [f"Query: {query}", "\nRelevant information:"]
        for i, ctx in enumerate(contexts[:3], 1):
            content = ctx.get("content", {})
            if isinstance(content, dict):
                text = content.get("text", str(content)[:200])
            else:
                text = str(content)[:200]
            parts.append(f"\n[{i}] {text}")

        return "\n".join(parts)
