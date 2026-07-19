"""
runtime/delegation/context.py
DelegationContext — passed through the delegation chain to enforce bounds.

Implements:
- Depth-limited recursion guard
- Cycle prevention via visited-set tracking
- Token budget propagation
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from typing import Tuple

from runtime.delegation.exceptions import (
    DelegationCycleError,
    DelegationDepthExceededError,
)


@dataclass(frozen=True)
class DelegationContext:
    """
    Passed through the delegation chain to enforce bounds.

    Immutable — each child delegation creates a new context via .child().
    """

    root_task_id: str
    current_depth: int
    max_depth: int
    visited_task_ids: frozenset
    parent_chain: Tuple[str, ...]
    correlation_id: str
    total_token_budget: int
    remaining_token_budget: int

    @staticmethod
    def create(
        root_task_id: str,
        correlation_id: str,
        max_depth: int = 3,
        token_budget: int = 100_000,
    ) -> "DelegationContext":
        return DelegationContext(
            root_task_id=root_task_id,
            current_depth=0,
            max_depth=max_depth,
            visited_task_ids=frozenset({root_task_id}),
            parent_chain=(root_task_id,),
            correlation_id=correlation_id,
            total_token_budget=token_budget,
            remaining_token_budget=token_budget,
        )

    def child(self, task_id: str, token_cost: int = 0) -> "DelegationContext":
        """Create context for a child delegation."""
        if task_id in self.visited_task_ids:
            raise DelegationCycleError(task_id, self.parent_chain)
        if self.current_depth >= self.max_depth:
            raise DelegationDepthExceededError(self.max_depth, task_id)

        return DelegationContext(
            root_task_id=self.root_task_id,
            current_depth=self.current_depth + 1,
            max_depth=self.max_depth,
            visited_task_ids=self.visited_task_ids | {task_id},
            parent_chain=self.parent_chain + (task_id,),
            correlation_id=self.correlation_id,
            total_token_budget=self.total_token_budget,
            remaining_token_budget=max(0, self.remaining_token_budget - token_cost),
        )

    @property
    def is_at_max_depth(self) -> bool:
        return self.current_depth >= self.max_depth

    @property
    def is_budget_exhausted(self) -> bool:
        return self.remaining_token_budget <= 0

    @property
    def depth_remaining(self) -> int:
        return max(0, self.max_depth - self.current_depth)

    def can_delegate(self, task_id: str, token_cost: int = 0) -> bool:
        """Check if a child delegation is allowed without raising."""
        if task_id in self.visited_task_ids:
            return False
        if self.current_depth >= self.max_depth:
            return False
        if self.remaining_token_budget - token_cost < 0:
            return False
        return True
