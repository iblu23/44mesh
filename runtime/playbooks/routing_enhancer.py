"""
runtime/playbooks/routing_enhancer.py
RoutingEnhancer — enriches WorkflowTemplate steps with routing hints and tool preferences.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from runtime.memory.templates import TemplateStep
from runtime.playbooks.types import PlaybookRetryPolicy, PlaybookStep
from runtime.synthesis.registry import ToolRegistry


class RoutingEnhancer:
    """Enriches template steps with routing hints and tool preferences."""

    def __init__(
        self,
        tool_registry: Optional[ToolRegistry] = None,
    ) -> None:
        self._tool_registry = tool_registry

    def enhance_step(
        self,
        step: TemplateStep,
        step_id: str,
    ) -> PlaybookStep:
        preferred, fallback = self._find_matching_tools(step.required_capabilities)
        routing_hints = self._generate_routing_hints(step)
        retry_policy = self._infer_retry_policy(step)
        success_criteria = self._define_success_criteria(step)

        return PlaybookStep(
            step_id=step_id,
            step_index=step.step_index,
            description=step.description,
            required_capabilities=step.required_capabilities,
            preferred_tools=preferred,
            fallback_tools=fallback,
            routing_hints=routing_hints,
            estimated_tokens=step.estimated_tokens,
            estimated_duration_ms=step.estimated_duration_ms,
            dependencies=step.dependencies,
            execution_mode=step.execution_mode,
            retry_policy=retry_policy,
            success_criteria=success_criteria,
        )

    def enhance_steps(
        self,
        steps: List[TemplateStep],
    ) -> List[PlaybookStep]:
        return [
            self.enhance_step(s, f"step-{i}")
            for i, s in enumerate(steps)
        ]

    def _find_matching_tools(
        self,
        capabilities: List[str],
    ) -> Tuple[List[str], List[str]]:
        if self._tool_registry is None or not capabilities:
            return [], []

        candidates: List[Tuple[str, float, int]] = []
        for cap in capabilities:
            for tool in self._tool_registry.find_by_capability(cap):
                candidates.append((tool.tool_id, tool.success_rate, tool.execution_count))

        seen: Dict[str, Tuple[float, int]] = {}
        for tid, sr, ec in candidates:
            if tid not in seen or sr > seen[tid][0]:
                seen[tid] = (sr, ec)

        ranked = sorted(seen.items(), key=lambda x: (x[1][0], x[1][1]), reverse=True)
        if len(ranked) <= 2:
            return [t[0] for t in ranked], []
        return [t[0] for t in ranked[:2]], [t[0] for t in ranked[2:]]

    def _generate_routing_hints(self, step: TemplateStep) -> Dict[str, Any]:
        hints: Dict[str, Any] = {
            "execution_mode": step.execution_mode,
            "timeout_ms": max(step.estimated_duration_ms * 2, 10_000),
        }
        if step.required_capabilities:
            hints["preferred_capabilities"] = step.required_capabilities[:3]
        return hints

    def _infer_retry_policy(self, step: TemplateStep) -> PlaybookRetryPolicy:
        max_retries = 2
        if "file_edit" in step.required_capabilities or "terminal" in step.required_capabilities:
            max_retries = 1
        return PlaybookRetryPolicy(
            max_retries=max_retries,
            backoff_strategy="exponential",
            initial_delay_ms=500,
            max_delay_ms=5000,
        )

    def _define_success_criteria(self, step: TemplateStep) -> Dict[str, Any]:
        return {
            "min_quality_score": 50.0,
            "max_latency_ms": step.estimated_duration_ms * 2,
        }
