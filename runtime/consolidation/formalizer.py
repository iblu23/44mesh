"""
runtime/consolidation/formalizer.py
TemplateFormalizer — converts PatternCandidates into validated WorkflowTemplates.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from runtime.consolidation.analyzer import PatternCandidate
from runtime.memory.semantic import SemanticIndex
from runtime.memory.templates import TemplateStep, WorkflowTemplate


class TemplateFormalizer:
    """
    Converts PatternCandidates into validated WorkflowTemplates
    and stores them in long-term memory.
    """

    def __init__(
        self,
        semantic_index: SemanticIndex,
        min_success_rate: float = 0.7,
        min_usage_count: int = 3,
    ) -> None:
        self._semantic = semantic_index
        self._min_success_rate = min_success_rate
        self._min_usage_count = min_usage_count

    def formalize(
        self, candidate: PatternCandidate
    ) -> Optional[WorkflowTemplate]:
        """Convert a pattern candidate into a stored workflow template."""
        if candidate.success_rate < self._min_success_rate:
            return None

        now = datetime.now(timezone.utc)

        steps = [
            TemplateStep(
                step_index=i,
                description=step_desc,
                required_capabilities=candidate.common_capabilities,
                estimated_tokens=500,
                estimated_duration_ms=candidate.avg_duration_ms // max(len(candidate.common_event_sequence), 1),
                dependencies=list(range(i)),
                execution_mode="sequential" if i == 0 else "parallel",
            )
            for i, step_desc in enumerate(candidate.common_decomposition)
        ]

        template = WorkflowTemplate(
            template_id=f"wf-{candidate.candidate_id}",
            name=self._generate_name(candidate),
            description=candidate.task_pattern,
            task_pattern=candidate.task_pattern,
            decomposition_steps=steps,
            success_rate=candidate.success_rate,
            avg_duration_ms=candidate.avg_duration_ms,
            avg_tokens=candidate.avg_tokens,
            usage_count=len(candidate.cluster_episodes),
            created_at=now,
            last_used=now,
            tags={"workflow", "template", "consolidated"},
            source_episodes=candidate.cluster_episodes,
        )

        self._semantic.store(
            content=f"{template.name}: {template.description}",
            content_type="workflow_template",
            metadata={
                "template_id": template.template_id,
                "success_rate": template.success_rate,
                "avg_duration_ms": template.avg_duration_ms,
            },
            tags=template.tags,
            importance=template.success_rate,
        )

        return template

    def update(
        self, existing: WorkflowTemplate, candidate: PatternCandidate
    ) -> WorkflowTemplate:
        """Update an existing template with new data from a candidate."""
        now = datetime.now(timezone.utc)
        total_count = existing.usage_count + len(candidate.cluster_episodes)
        new_success_rate = (
            (existing.success_rate * existing.usage_count)
            + (candidate.success_rate * len(candidate.cluster_episodes))
        ) / max(total_count, 1)
        new_avg_duration = (
            (existing.avg_duration_ms * existing.usage_count)
            + (candidate.avg_duration_ms * len(candidate.cluster_episodes))
        ) / max(total_count, 1)

        return WorkflowTemplate(
            template_id=existing.template_id,
            name=existing.name,
            description=existing.description,
            task_pattern=existing.task_pattern,
            decomposition_steps=existing.decomposition_steps,
            success_rate=new_success_rate,
            avg_duration_ms=int(new_avg_duration),
            avg_tokens=existing.avg_tokens,
            usage_count=total_count,
            created_at=existing.created_at,
            last_used=now,
            tags=existing.tags | {"updated"},
            source_episodes=list(set(existing.source_episodes + candidate.cluster_episodes)),
        )

    def _generate_name(self, candidate: PatternCandidate) -> str:
        words = candidate.task_pattern.split()[:5]
        return " ".join(words).title()
