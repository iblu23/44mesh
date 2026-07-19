"""
runtime/kernel/supervisor.py
System 22 — Runtime Kernel: Process Supervision.

Monitors running executions; applies restart, abort, or escalate strategies
when executions become unhealthy (timeout, resource breach, hang).
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Callable, Dict, List, Optional


class SupervisionStrategy(str, Enum):
    """What the supervisor does when an execution is unhealthy."""
    RESTART = "restart"
    ABORT = "abort"
    ESCALATE = "escalate"
    LOG_ONLY = "log_only"


@dataclass(frozen=True)
class WatchdogConfig:
    check_interval_seconds: float = 1.0
    stall_timeout_seconds: float = 60.0
    max_restart_attempts: int = 3
    strategy: SupervisionStrategy = SupervisionStrategy.ABORT


@dataclass
class SupervisionEvent:
    execution_id: str
    agent_id: str
    strategy_applied: SupervisionStrategy
    reason: str
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    restart_attempt: int = 0


class ProcessSupervisor:
    """
    Watchdog that monitors execution health and applies supervision strategies.
    Each monitored execution registers a heartbeat; the watchdog fires if
    no heartbeat arrives within stall_timeout_seconds.
    """

    def __init__(self, config: Optional[WatchdogConfig] = None) -> None:
        self.config = config or WatchdogConfig()
        self._heartbeats: Dict[str, float] = {}
        self._restart_counts: Dict[str, int] = {}
        self._events: List[SupervisionEvent] = []
        self._running = False
        self._task: Optional[asyncio.Task] = None
        self._on_abort: Optional[Callable[[str], None]] = None

    def register(self, execution_id: str, agent_id: str) -> None:
        self._heartbeats[execution_id] = time.monotonic()
        self._restart_counts.setdefault(execution_id, 0)

    def heartbeat(self, execution_id: str) -> None:
        if execution_id in self._heartbeats:
            self._heartbeats[execution_id] = time.monotonic()

    def unregister(self, execution_id: str) -> None:
        self._heartbeats.pop(execution_id, None)
        self._restart_counts.pop(execution_id, None)

    def on_abort(self, callback: Callable[[str], None]) -> None:
        self._on_abort = callback

    async def start(self) -> None:
        self._running = True
        self._task = asyncio.create_task(self._watchdog_loop())

    async def stop(self) -> None:
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass

    async def _watchdog_loop(self) -> None:
        while self._running:
            await asyncio.sleep(self.config.check_interval_seconds)
            now = time.monotonic()
            stalled = [
                eid for eid, last_hb in list(self._heartbeats.items())
                if (now - last_hb) > self.config.stall_timeout_seconds
            ]
            for execution_id in stalled:
                await self._handle_stall(execution_id)

    async def _handle_stall(self, execution_id: str) -> None:
        strategy = self.config.strategy
        attempts = self._restart_counts.get(execution_id, 0)

        if strategy == SupervisionStrategy.RESTART:
            if attempts < self.config.max_restart_attempts:
                self._restart_counts[execution_id] = attempts + 1
                self._heartbeats[execution_id] = time.monotonic()
                self._events.append(SupervisionEvent(
                    execution_id=execution_id,
                    agent_id="unknown",
                    strategy_applied=SupervisionStrategy.RESTART,
                    reason="heartbeat stall detected",
                    restart_attempt=attempts + 1,
                ))
                return
            strategy = SupervisionStrategy.ABORT

        self.unregister(execution_id)
        self._events.append(SupervisionEvent(
            execution_id=execution_id,
            agent_id="unknown",
            strategy_applied=strategy,
            reason="max restarts exceeded or abort strategy",
        ))
        if self._on_abort:
            self._on_abort(execution_id)

    def get_events(self) -> List[SupervisionEvent]:
        return list(self._events)
