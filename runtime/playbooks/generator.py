"""
runtime/playbooks/generator.py
PlaybookGenerator — orchestrates the playbook generation pipeline.
"""

from __future__ import annotations

import threading
from datetime import datetime, timezone
from typing import List, Optional

from runtime.memory.manager import MemoryManager
from runtime.memory.templates import WorkflowTemplate
from runtime.playbooks.assembler import PlaybookAssembler
from runtime.playbooks.playbook_validator import PlaybookValidator
from runtime.playbooks.routing_enhancer import RoutingEnhancer
from runtime.playbooks.types import Playbook
from runtime.synthesis.registry import ToolRegistry


class PlaybookGenerator:
    """
    Pipeline:
    1. Retrieve WorkflowTemplates from LTM
    2. For each template, enhance steps with routing + tool hints
    3. Assemble into Playbook
    4. Validate
    5. Store in LTM
    6. Prune deprecated playbooks
    """

    def __init__(
        self,
        memory: MemoryManager,
        tool_registry: Optional[ToolRegistry] = None,
        max_total_tokens: int = 50_000,
        max_total_duration_ms: int = 120_000,
    ) -> None:
        self._memory = memory
        self._enhancer = RoutingEnhancer(tool_registry=tool_registry)
        self._assembler = PlaybookAssembler(self._enhancer)
        self._validator = PlaybookValidator(
            tool_registry=tool_registry,
            max_total_tokens=max_total_tokens,
            max_total_duration_ms=max_total_duration_ms,
        )
        self._playbooks: dict[str, Playbook] = {}
        self._lock = threading.RLock()

    async def generate(
        self,
        templates: Optional[List[WorkflowTemplate]] = None,
    ) -> List[Playbook]:
        if templates is None:
            templates = await self._memory.ltm_find_templates(task_pattern="", top_k=100)

        generated: List[Playbook] = []
        for template in templates:
            playbook = self._assembler.assemble(template)
            validation = self._validator.validate(playbook)
            if validation.passed:
                playbook.status = "active"
                with self._lock:
                    self._playbooks[playbook.playbook_id] = playbook
                generated.append(playbook)
            else:
                playbook.status = "draft"
                with self._lock:
                    self._playbooks[playbook.playbook_id] = playbook

        self._prune_deprecated()
        return generated

    def get_playbook(self, playbook_id: str) -> Optional[Playbook]:
        with self._lock:
            return self._playbooks.get(playbook_id)

    def list_active(self) -> List[Playbook]:
        with self._lock:
            return [p for p in self._playbooks.values() if p.status == "active"]

    def update_usage(self, playbook_id: str, success: bool) -> None:
        with self._lock:
            pb = self._playbooks.get(playbook_id)
            if pb is None:
                return
            total = pb.usage_count
            old_rate = pb.success_rate * total
            pb.usage_count = total + 1
            pb.success_rate = (old_rate + (1.0 if success else 0.0)) / pb.usage_count
            pb.last_used = datetime.now(timezone.utc)

    def _prune_deprecated(
        self,
        min_success_rate: float = 0.5,
        min_usage_count: int = 3,
    ) -> List[str]:
        pruned: List[str] = []
        with self._lock:
            for pid, pb in list(self._playbooks.items()):
                if (
                    pb.status == "active"
                    and pb.usage_count >= min_usage_count
                    and pb.success_rate < min_success_rate
                ):
                    pb.status = "deprecated"
                    pruned.append(pid)
        return pruned
