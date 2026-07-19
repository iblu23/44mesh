"""
runtime/memory/session.py
Short-term memory tier — session-scoped with TTL.

Implements:
- AgentStateSnapshot: frozen snapshot of agent state at a point in time
- PendingDecision: a decision awaiting resolution
- ShortTermSession: session-scoped memory with episode buffer
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from runtime.memory.episodic import EpisodicBuffer


@dataclass(frozen=True)
class AgentStateSnapshot:
    agent_id: str
    status: str
    current_task_id: Optional[str]
    last_output: Optional[Dict[str, Any]]
    capabilities_used: List[str]
    timestamp: datetime

    @staticmethod
    def create(
        agent_id: str,
        status: str = "idle",
        current_task_id: Optional[str] = None,
        last_output: Optional[Dict[str, Any]] = None,
        capabilities_used: Optional[List[str]] = None,
    ) -> "AgentStateSnapshot":
        return AgentStateSnapshot(
            agent_id=agent_id,
            status=status,
            current_task_id=current_task_id,
            last_output=last_output,
            capabilities_used=capabilities_used or [],
            timestamp=datetime.now(timezone.utc),
        )


@dataclass(frozen=True)
class PendingDecision:
    decision_id: str
    task_id: str
    description: str
    options: List[str]
    deadline: datetime
    agent_id: str
    resolved: bool = False
    resolution: Optional[str] = None

    @staticmethod
    def create(
        task_id: str,
        description: str,
        options: List[str],
        agent_id: str,
        deadline_seconds: int = 300,
    ) -> "PendingDecision":
        return PendingDecision(
            decision_id=f"dec-{uuid.uuid4().hex[:12]}",
            task_id=task_id,
            description=description,
            options=options,
            agent_id=agent_id,
            deadline=datetime.now(timezone.utc).replace(
                microsecond=0
            ).fromtimestamp(
                datetime.now(timezone.utc).timestamp() + deadline_seconds,
                tz=timezone.utc,
            ),
        )

    @property
    def is_overdue(self) -> bool:
        return datetime.now(timezone.utc) >= self.deadline and not self.resolved


@dataclass
class ShortTermSession:
    session_id: str
    correlation_id: str
    created_at: datetime
    last_active: datetime
    agent_states: Dict[str, AgentStateSnapshot] = field(default_factory=dict)
    intermediate_results: Dict[str, Any] = field(default_factory=dict)
    pending_decisions: List[PendingDecision] = field(default_factory=list)
    episode_buffer: EpisodicBuffer = field(default_factory=EpisodicBuffer)
    token_budget: int = 100_000
    tokens_consumed: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)

    @staticmethod
    def create(
        correlation_id: str,
        token_budget: int = 100_000,
    ) -> "ShortTermSession":
        now = datetime.now(timezone.utc)
        return ShortTermSession(
            session_id=f"stm-{uuid.uuid4().hex[:12]}",
            correlation_id=correlation_id,
            created_at=now,
            last_active=now,
            token_budget=token_budget,
        )

    @property
    def tokens_remaining(self) -> int:
        return max(0, self.token_budget - self.tokens_consumed)

    @property
    def is_budget_exhausted(self) -> bool:
        return self.tokens_remaining <= 0

    def touch(self) -> None:
        self.last_active = datetime.now(timezone.utc)

    def snapshot_agent(self, snapshot: AgentStateSnapshot) -> None:
        self.agent_states[snapshot.agent_id] = snapshot
        self.touch()

    def store_intermediate(self, task_id: str, result: Any) -> None:
        self.intermediate_results[task_id] = result
        self.touch()

    def add_pending_decision(self, decision: PendingDecision) -> None:
        self.pending_decisions.append(decision)
        self.touch()

    def resolve_decision(self, decision_id: str, resolution: str) -> bool:
        for i, dec in enumerate(self.pending_decisions):
            if dec.decision_id == decision_id:
                self.pending_decisions[i] = PendingDecision(
                    decision_id=dec.decision_id,
                    task_id=dec.task_id,
                    description=dec.description,
                    options=dec.options,
                    deadline=dec.deadline,
                    agent_id=dec.agent_id,
                    resolved=True,
                    resolution=resolution,
                )
                self.touch()
                return True
        return False

    def get_unresolved_decisions(self) -> List[PendingDecision]:
        return [d for d in self.pending_decisions if not d.resolved]

    def consume_tokens(self, count: int) -> bool:
        if self.tokens_consumed + count > self.token_budget:
            return False
        self.tokens_consumed += count
        self.touch()
        return True

    @property
    def age_seconds(self) -> float:
        return (datetime.now(timezone.utc) - self.created_at).total_seconds()

    @property
    def idle_seconds(self) -> float:
        return (datetime.now(timezone.utc) - self.last_active).total_seconds()
