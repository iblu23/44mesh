"""
runtime/playbooks/playbook_validator.py
PlaybookValidator — validates a playbook before activation.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional

from runtime.playbooks.types import Playbook
from runtime.synthesis.registry import ToolRegistry


@dataclass
class PlaybookValidationResult:
    passed: bool
    errors: List[str] = field(default_factory=list)


class PlaybookValidator:
    """Validates a playbook for structural integrity and budget compliance."""

    def __init__(
        self,
        tool_registry: Optional[ToolRegistry] = None,
        max_total_tokens: int = 50_000,
        max_total_duration_ms: int = 120_000,
        max_retries: int = 5,
    ) -> None:
        self._tool_registry = tool_registry
        self._max_total_tokens = max_total_tokens
        self._max_total_duration_ms = max_total_duration_ms
        self._max_retries = max_retries

    def validate(self, playbook: Playbook) -> PlaybookValidationResult:
        errors: List[str] = []

        if not playbook.steps:
            errors.append("Playbook has no steps")
            return PlaybookValidationResult(passed=False, errors=errors)

        active_tool_ids = set()
        if self._tool_registry:
            active_tool_ids = {t.tool_id for t in self._tool_registry.list_active()}

        for step in playbook.steps:
            all_tools = step.preferred_tools + step.fallback_tools
            if self._tool_registry is not None:
                if not all_tools:
                    errors.append(f"Step {step.step_id} has no tools (preferred or fallback)")
                elif not any(tid in active_tool_ids for tid in all_tools):
                    errors.append(f"Step {step.step_id} references no active tools")

            if step.retry_policy.max_retries > self._max_retries:
                errors.append(
                    f"Step {step.step_id} max_retries={step.retry_policy.max_retries} "
                    f"exceeds limit {self._max_retries}"
                )

        if not self._is_acyclic(playbook):
            errors.append("Playbook dependency graph has cycles")

        if playbook.total_estimated_tokens > self._max_total_tokens:
            errors.append(
                f"Total tokens {playbook.total_estimated_tokens} "
                f"exceeds budget {self._max_total_tokens}"
            )

        if playbook.total_estimated_duration_ms > self._max_total_duration_ms:
            errors.append(
                f"Total duration {playbook.total_estimated_duration_ms}ms "
                f"exceeds budget {self._max_total_duration_ms}ms"
            )

        return PlaybookValidationResult(passed=len(errors) == 0, errors=errors)

    def _is_acyclic(self, playbook: Playbook) -> bool:
        step_indices = {s.step_index for s in playbook.steps}
        visited: set[int] = set()
        rec_stack: set[int] = set()

        def dfs(idx: int) -> bool:
            if idx in rec_stack:
                return False
            if idx in visited:
                return True
            visited.add(idx)
            rec_stack.add(idx)
            step = next((s for s in playbook.steps if s.step_index == idx), None)
            if step:
                for dep in step.dependencies:
                    if dep in step_indices and not dfs(dep):
                        return False
            rec_stack.discard(idx)
            return True

        return all(dfs(idx) for idx in step_indices)
