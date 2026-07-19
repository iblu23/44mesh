"""
runtime/playbooks/assembler.py
PlaybookAssembler — assembles enhanced steps into a Playbook.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import List, Set

from runtime.memory.templates import WorkflowTemplate
from runtime.playbooks.types import Playbook, PlaybookStep
from runtime.playbooks.routing_enhancer import RoutingEnhancer


class PlaybookAssembler:
    """Assembles enhanced steps into a Playbook object."""

    def __init__(self, routing_enhancer: RoutingEnhancer) -> None:
        self._enhancer = routing_enhancer

    def assemble(
        self,
        template: WorkflowTemplate,
    ) -> Playbook:
        steps = self._enhancer.enhance_steps(template.decomposition_steps)
        total_tokens = sum(s.estimated_tokens for s in steps)
        total_duration = sum(s.estimated_duration_ms for s in steps)
        now = datetime.now(timezone.utc)

        return Playbook(
            playbook_id=f"pb-{uuid.uuid4().hex[:12]}",
            name=template.name,
            description=template.description,
            task_pattern=template.task_pattern,
            steps=steps,
            total_estimated_tokens=total_tokens,
            total_estimated_duration_ms=total_duration,
            success_rate=template.success_rate,
            usage_count=template.usage_count,
            source_template_id=template.template_id,
            source_episodes=list(template.source_episodes),
            created_at=now,
            last_used=template.last_used,
            version="1.0.0",
            tags=set(template.tags),
            status="draft",
        )
