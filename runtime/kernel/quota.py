"""
runtime/kernel/quota.py
System 22 — Runtime Kernel: Resource Quota Management.

Enforces per-system and per-agent resource quotas.
Quotas are checked before execution; violations block the request.
Usage is accounted post-execution.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional


# =============================================================================
# Quota Spec
# =============================================================================

@dataclass
class QuotaSpec:
    """Resource quota specification."""

    max_concurrent_executions: int = 8
    max_executions_per_minute: int = 60
    max_cpu_time_seconds_per_hour: float = 3600.0
    max_memory_mb_peak: int = 2048
    max_disk_write_mb_per_hour: float = 512.0
    enabled: bool = True


@dataclass
class QuotaViolation(Exception):
    quota_key: str
    dimension: str
    current: float
    limit: float
    message: str = ""

    def __post_init__(self):
        self.message = (
            f"Quota violation [{self.quota_key}] on {self.dimension}: "
            f"{self.current} exceeds {self.limit}"
        )
        super().__init__(self.message)


# =============================================================================
# Per-scope Quota Trackers
# =============================================================================

@dataclass
class _WindowCounter:
    """Sliding-window execution counter."""
    window_seconds: int = 60
    _timestamps: list = field(default_factory=list)

    def record(self) -> None:
        now = datetime.now(timezone.utc)
        self._timestamps.append(now)
        cutoff = now - timedelta(seconds=self.window_seconds)
        self._timestamps = [t for t in self._timestamps if t >= cutoff]

    def count(self) -> int:
        now = datetime.now(timezone.utc)
        cutoff = now - timedelta(seconds=self.window_seconds)
        return sum(1 for t in self._timestamps if t >= cutoff)


@dataclass
class SystemQuota:
    """Quota tracker for a system (by SystemId value)."""
    system_id: int
    spec: QuotaSpec = field(default_factory=QuotaSpec)
    _concurrent: int = field(default=0, init=False)
    _window: _WindowCounter = field(default_factory=_WindowCounter, init=False)
    _lock: asyncio.Lock = field(default_factory=asyncio.Lock, init=False)

    async def check_and_acquire(self) -> None:
        async with self._lock:
            if not self.spec.enabled:
                return
            if self._concurrent >= self.spec.max_concurrent_executions:
                raise QuotaViolation(
                    quota_key=f"system:{self.system_id}",
                    dimension="concurrent_executions",
                    current=self._concurrent,
                    limit=self.spec.max_concurrent_executions,
                )
            rate = self._window.count()
            if rate >= self.spec.max_executions_per_minute:
                raise QuotaViolation(
                    quota_key=f"system:{self.system_id}",
                    dimension="executions_per_minute",
                    current=rate,
                    limit=self.spec.max_executions_per_minute,
                )
            self._concurrent += 1
            self._window.record()

    async def release(self) -> None:
        async with self._lock:
            self._concurrent = max(0, self._concurrent - 1)


@dataclass
class AgentQuota:
    """Quota tracker for an agent (by agent_id)."""
    agent_id: str
    spec: QuotaSpec = field(default_factory=lambda: QuotaSpec(
        max_concurrent_executions=4,
        max_executions_per_minute=20,
    ))
    _concurrent: int = field(default=0, init=False)
    _window: _WindowCounter = field(default_factory=_WindowCounter, init=False)
    _lock: asyncio.Lock = field(default_factory=asyncio.Lock, init=False)

    async def check_and_acquire(self) -> None:
        async with self._lock:
            if not self.spec.enabled:
                return
            if self._concurrent >= self.spec.max_concurrent_executions:
                raise QuotaViolation(
                    quota_key=f"agent:{self.agent_id}",
                    dimension="concurrent_executions",
                    current=self._concurrent,
                    limit=self.spec.max_concurrent_executions,
                )
            self._concurrent += 1
            self._window.record()

    async def release(self) -> None:
        async with self._lock:
            self._concurrent = max(0, self._concurrent - 1)


# =============================================================================
# Quota Registry
# =============================================================================

class QuotaRegistry:
    """
    Central registry of system and agent quotas.
    Thread-safe via per-scope asyncio.Lock objects.
    """

    def __init__(self) -> None:
        self._system_quotas: Dict[int, SystemQuota] = {}
        self._agent_quotas: Dict[str, AgentQuota] = {}

    def configure_system(self, system_id: int, spec: QuotaSpec) -> None:
        self._system_quotas[system_id] = SystemQuota(system_id=system_id, spec=spec)

    def configure_agent(self, agent_id: str, spec: QuotaSpec) -> None:
        self._agent_quotas[agent_id] = AgentQuota(agent_id=agent_id, spec=spec)

    async def acquire(self, system_id: int, agent_id: str) -> None:
        """Acquire quota slots for both system and agent. Raises QuotaViolation on breach."""
        sys_quota = self._system_quotas.setdefault(
            system_id, SystemQuota(system_id=system_id)
        )
        agent_quota = self._agent_quotas.setdefault(
            agent_id, AgentQuota(agent_id=agent_id)
        )
        await sys_quota.check_and_acquire()
        try:
            await agent_quota.check_and_acquire()
        except QuotaViolation:
            await sys_quota.release()
            raise

    async def release(self, system_id: int, agent_id: str) -> None:
        sys_quota = self._system_quotas.get(system_id)
        agent_quota = self._agent_quotas.get(agent_id)
        if sys_quota:
            await sys_quota.release()
        if agent_quota:
            await agent_quota.release()
