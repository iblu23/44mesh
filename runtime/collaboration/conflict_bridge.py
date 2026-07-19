"""
runtime/collaboration/conflict_bridge.py
Blackboard-aware conflict resolution.

Integrates the existing ConflictResolver with the Blackboard's shared_facts slot
to mediate conflicts that arise during multi-agent collaboration.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from runtime.collaboration.blackboard import Blackboard
from runtime.orchestration.conflict import (
    ConflictDetector,
    ConflictResolutionStrategy,
    ConflictResolver,
    TaskConflict,
)
from runtime.orchestration.scheduler import ExecutionResult


class ConflictBridge:
    """
    Blackboard-aware conflict resolution.

    When agents write conflicting results to the blackboard, this bridge
    detects the conflict, applies resolution strategies, and writes the
    resolved value back to the shared_facts slot.
    """

    def __init__(
        self,
        blackboard: Blackboard,
        resolver: Optional[ConflictResolver] = None,
    ) -> None:
        self._blackboard = blackboard
        self._resolver = resolver or ConflictResolver()
        self._detector = ConflictDetector()

    def detect_and_resolve(
        self,
        results: List[ExecutionResult],
        task_id: str,
    ) -> Optional[ExecutionResult]:
        """Detect conflicts in results and resolve them."""
        if len(results) <= 1:
            return results[0] if results else None

        conflicts = self._detector.detect(results, task_id)
        if not conflicts:
            return results[0] if results else None

        resolved_conflicts, detected, resolved = self._resolver.resolve(conflicts, results)

        for conflict in resolved_conflicts:
            if conflict.resolution is not None:
                self._blackboard.write(
                    slot_id="decisions",
                    key=f"conflict:{conflict.conflict_id}",
                    value={
                        "conflict_type": conflict.conflict_type.value,
                        "resolution": conflict.resolution,
                        "strategy": conflict.resolution_strategy,
                    },
                    agent_id="conflict_bridge",
                )

        best = max(results, key=lambda r: len(r.output))
        return best

    def write_shared_fact(
        self,
        key: str,
        value: Any,
        agent_id: str,
    ) -> bool:
        """Write a shared fact to the blackboard."""
        result = self._blackboard.write(
            slot_id="shared_facts",
            key=key,
            value=value,
            agent_id=agent_id,
        )
        return result.is_ok

    def read_shared_fact(self, key: str) -> Optional[Any]:
        """Read a shared fact from the blackboard."""
        return self._blackboard.read("shared_facts", key)

    def get_all_shared_facts(self) -> Dict[str, Any]:
        """Get all shared facts."""
        return self._blackboard.read_pattern("shared_facts", "*")
