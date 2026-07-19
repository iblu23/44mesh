"""
runtime/collaboration/steering.py
Steering queue for mid-run sub-agent result injection.

Derived from OpenClaw's agent-steering-queue.ts.
Adapted to AMC31's collaboration module and Result type.

Integrates with System 3 (Sub-Agent Orchestration) as an enhancement
that enables non-blocking sub-agent result delivery with leased steering,
stale-lease recovery, and deterministic ordering for prompt cache friendliness.

Key concepts:
- Leased delivery to avoid duplicate parent-turn prompts
- Stale-lease recovery (5-minute TTL)
- Deterministic ordering for prompt cache friendliness
- Result text sanitization and truncation
- Per-item char limits with merged batch cap
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from runtime.configuration import sanitize_for_prompt_literal


STALE_STEERING_LEASE_MS = 5 * 60 * 1000
MAX_MERGED_STEERING_CHARS = 24_000
MAX_RESULT_CHARS_PER_ITEM = 6_000
MAX_METADATA_CHARS = 500


@dataclass
class SteeringQueueItem:
    run_id: str
    agent_name: str
    result_text: str
    outcome_status: str = "completed"
    created_at: float = field(default_factory=time.time)
    ended_at: Optional[float] = None
    delivery_status: str = "pending"
    steering_leased_at: Optional[float] = None


def is_stale_lease(item: SteeringQueueItem, now_ms: Optional[float] = None) -> bool:
    now = now_ms or time.time()
    if item.delivery_status != "in_progress":
        return False
    if item.steering_leased_at is None:
        return False
    return (now - item.steering_leased_at) * 1000 > STALE_STEERING_LEASE_MS


def is_terminal(status: str) -> bool:
    return status in ("delivered", "failed", "discarded")


def sort_steering_items(a: SteeringQueueItem, b: SteeringQueueItem) -> int:
    a_ended = a.ended_at or float("inf")
    b_ended = b.ended_at or float("inf")
    if a_ended != b_ended:
        return -1 if a_ended < b_ended else 1
    if a.created_at != b.created_at:
        return -1 if a.created_at < b.created_at else 1
    return -1 if a.run_id < b.run_id else (1 if a.run_id > b.run_id else 0)


class SteeringQueue:
    """
    Leased steering queue for sub-agent result delivery (System 3 extension).

    Manages pending sub-agent completions and delivers them as steering
    messages into the requester session. Items are leased before injection
    to avoid duplicate parent-turn prompts.
    """

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._items: Dict[str, SteeringQueueItem] = {}

    def enqueue(
        self,
        run_id: str,
        agent_name: str,
        result_text: str,
        outcome_status: str = "completed",
    ) -> None:
        with self._lock:
            self._items[run_id] = SteeringQueueItem(
                run_id=run_id,
                agent_name=agent_name,
                result_text=result_text,
                outcome_status=outcome_status,
                ended_at=time.time(),
            )

    def list_pending(self, now: Optional[float] = None) -> List[SteeringQueueItem]:
        now = now or time.time()
        with self._lock:
            pending = [
                item for item in self._items.values()
                if not is_terminal(item.delivery_status) or is_stale_lease(item, now)
            ]
        pending.sort(key=lambda x: (x.ended_at or float("inf"), x.created_at, x.run_id))
        return pending

    def lease_batch(self, now: Optional[float] = None) -> List[SteeringQueueItem]:
        now = now or time.time()
        pending = self.list_pending(now)
        batch: List[SteeringQueueItem] = []
        total_chars = 0
        for item in pending:
            if total_chars >= MAX_MERGED_STEERING_CHARS:
                break
            with self._lock:
                item.delivery_status = "in_progress"
                item.steering_leased_at = now
            batch.append(item)
            total_chars += min(len(item.result_text), MAX_RESULT_CHARS_PER_ITEM)
        return batch

    def build_steering_prompt(self, batch: List[SteeringQueueItem]) -> str:
        if not batch:
            return ""
        parts: List[str] = []
        for item in batch:
            result = sanitize_for_prompt_literal(
                item.result_text,
                max_chars=MAX_RESULT_CHARS_PER_ITEM,
            )
            agent = sanitize_for_prompt_literal(
                item.agent_name,
                max_chars=MAX_METADATA_CHARS,
            )
            outcome = sanitize_for_prompt_literal(
                item.outcome_status,
                max_chars=MAX_METADATA_CHARS,
            )
            parts.append(
                f"<subagent-result run_id=\"{item.run_id}\" agent=\"{agent}\" outcome=\"{outcome}\">\n{result}\n</subagent-result>"
            )
        return "\n\n".join(parts)

    def mark_delivered(self, run_ids: List[str]) -> None:
        with self._lock:
            for run_id in run_ids:
                if run_id in self._items:
                    self._items[run_id].delivery_status = "delivered"

    def mark_failed(self, run_id: str) -> None:
        with self._lock:
            if run_id in self._items:
                self._items[run_id].delivery_status = "failed"

    def discard(self, run_id: str) -> None:
        with self._lock:
            if run_id in self._items:
                self._items[run_id].delivery_status = "discarded"

    def cleanup_terminal(self) -> int:
        with self._lock:
            terminal = [
                run_id for run_id, item in self._items.items()
                if is_terminal(item.delivery_status)
            ]
            for run_id in terminal:
                del self._items[run_id]
            return len(terminal)

    @property
    def pending_count(self) -> int:
        with self._lock:
            return sum(
                1 for item in self._items.values()
                if not is_terminal(item.delivery_status)
            )
