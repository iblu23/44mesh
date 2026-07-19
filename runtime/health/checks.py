"""
runtime/health/checks.py
Built-in health checks.

System 4.1: Production Readiness - Health Checks
"""

from __future__ import annotations

import time
from typing import Any, Dict, Optional

from runtime.health.checker import CheckResult, HealthCheck


class MemoryHealthCheck(HealthCheck):
    """Check memory store connectivity."""

    def __init__(self, memory_store: Any) -> None:
        self._memory = memory_store

    @property
    def name(self) -> str:
        return "memory_store"

    async def run(self) -> CheckResult:
        """Check if memory store is accessible."""
        start = time.time()

        try:
            # Try to search memory
            result = await self._memory.search("health_check", limit=1)

            response_time = int((time.time() - start) * 1000)

            if result.error:
                return CheckResult(
                    check_name=self.name,
                    status="unhealthy",
                    message=f"Memory store query failed: {result.error}",
                    response_time_ms=response_time,
                )

            return CheckResult(
                check_name=self.name,
                status="healthy",
                message="Memory store responding",
                response_time_ms=response_time,
            )

        except Exception as e:
            return CheckResult(
                check_name=self.name,
                status="unhealthy",
                message=f"Memory store exception: {str(e)}",
                response_time_ms=int((time.time() - start) * 1000),
            )


class ExecutionEngineHealthCheck(HealthCheck):
    """Check execution engine responsiveness."""

    def __init__(self, execution_engine: Any) -> None:
        self._engine = execution_engine

    @property
    def name(self) -> str:
        return "execution_engine"

    async def run(self) -> CheckResult:
        """Check if execution engine is operational."""
        start = time.time()

        try:
            # Check if engine has required methods
            has_execute = hasattr(self._engine, "execute_tool")
            has_health = hasattr(self._engine, "health_check")

            response_time = int((time.time() - start) * 1000)

            if not has_execute:
                return CheckResult(
                    check_name=self.name,
                    status="unhealthy",
                    message="Execution engine missing execute method",
                    response_time_ms=response_time,
                )

            return CheckResult(
                check_name=self.name,
                status="healthy",
                message="Execution engine operational",
                response_time_ms=response_time,
            )

        except Exception as e:
            return CheckResult(
                check_name=self.name,
                status="unhealthy",
                message=f"Execution engine exception: {str(e)}",
                response_time_ms=int((time.time() - start) * 1000),
            )


class AgentHealthCheck(HealthCheck):
    """Check agent availability."""

    def __init__(self, agent_registry: Any) -> None:
        self._registry = agent_registry

    @property
    def name(self) -> str:
        return "agents"

    async def run(self) -> CheckResult:
        """Check if agents are available."""
        start = time.time()

        try:
            agent_count = getattr(self._registry, "agent_count", 0)
            agent_list = getattr(self._registry, "list_agents", lambda: [])()

            response_time = int((time.time() - start) * 1000)

            if agent_count == 0:
                return CheckResult(
                    check_name=self.name,
                    status="degraded",
                    message="No agents registered",
                    response_time_ms=response_time,
                )

            return CheckResult(
                check_name=self.name,
                status="healthy",
                message=f"{agent_count} agents available: {', '.join(agent_list[:5])}",
                details={"agent_count": agent_count, "agents": agent_list},
                response_time_ms=response_time,
            )

        except Exception as e:
            return CheckResult(
                check_name=self.name,
                status="unhealthy",
                message=f"Agent registry exception: {str(e)}",
                response_time_ms=int((time.time() - start) * 1000),
            )


class ValidationPipelineHealthCheck(HealthCheck):
    """Check validation pipeline health."""

    def __init__(self, pipeline: Any) -> None:
        self._pipeline = pipeline

    @property
    def name(self) -> str:
        return "validation_pipeline"

    async def run(self) -> CheckResult:
        """Check if validation pipeline is operational."""
        start = time.time()

        try:
            has_run = hasattr(self._pipeline, "run")
            has_validate = hasattr(self._pipeline, "validate_before_execution")

            response_time = int((time.time() - start) * 1000)

            if not has_run:
                return CheckResult(
                    check_name=self.name,
                    status="unhealthy",
                    message="Validation pipeline missing run method",
                    response_time_ms=response_time,
                )

            return CheckResult(
                check_name=self.name,
                status="healthy",
                message="Validation pipeline operational",
                details={"features": ["run", "validate_before_execution"] if has_validate else ["run"]},
                response_time_ms=response_time,
            )

        except Exception as e:
            return CheckResult(
                check_name=self.name,
                status="unhealthy",
                message=f"Validation pipeline exception: {str(e)}",
                response_time_ms=int((time.time() - start) * 1000),
            )


class RepositoryHealthCheck(HealthCheck):
    """Check repository indexer status."""

    def __init__(self, indexer: Any) -> None:
        self._indexer = indexer

    @property
    def name(self) -> str:
        return "repository_indexer"

    async def run(self) -> CheckResult:
        """Check if repository indexer is operational."""
        start = time.time()

        try:
            # Check basic methods
            has_search = hasattr(self._indexer, "search")
            has_find_by_file = hasattr(self._indexer, "find_by_file")

            response_time = int((time.time() - start) * 1000)

            if not has_search:
                return CheckResult(
                    check_name=self.name,
                    status="unhealthy",
                    message="Repository indexer missing search method",
                    response_time_ms=response_time,
                )

            return CheckResult(
                check_name=self.name,
                status="healthy",
                message="Repository indexer operational",
                response_time_ms=response_time,
            )

        except Exception as e:
            return CheckResult(
                check_name=self.name,
                status="unhealthy",
                message=f"Repository indexer exception: {str(e)}",
                response_time_ms=int((time.time() - start) * 1000),
            )


class DiskSpaceHealthCheck(HealthCheck):
    """Check disk space availability."""

    def __init__(self, min_free_percent: float = 10.0) -> None:
        self._min_free = min_free_percent

    @property
    def name(self) -> str:
        return "disk_space"

    async def run(self) -> CheckResult:
        """Check disk space."""
        import shutil

        start = time.time()

        try:
            stat = shutil.disk_usage("/")
            free_percent = (stat.free / stat.total) * 100

            response_time = int((time.time() - start) * 1000)

            if free_percent < self._min_free:
                return CheckResult(
                    check_name=self.name,
                    status="unhealthy",
                    message=f"Low disk space: {free_percent:.1f}% free",
                    details={
                        "free_percent": free_percent,
                        "free_gb": stat.free / (1024**3),
                        "total_gb": stat.total / (1024**3),
                    },
                    response_time_ms=response_time,
                )

            return CheckResult(
                check_name=self.name,
                status="healthy",
                message=f"Disk space OK: {free_percent:.1f}% free",
                details={
                    "free_percent": free_percent,
                    "free_gb": stat.free / (1024**3),
                },
                response_time_ms=response_time,
            )

        except Exception as e:
            return CheckResult(
                check_name=self.name,
                status="unhealthy",
                message=f"Disk check failed: {str(e)}",
                response_time_ms=int((time.time() - start) * 1000),
            )


class MemoryUsageHealthCheck(HealthCheck):
    """Check system memory usage."""

    def __init__(self, max_usage_percent: float = 85.0) -> None:
        self._max_usage = max_usage_percent

    @property
    def name(self) -> str:
        return "memory_usage"

    async def run(self) -> CheckResult:
        """Check memory usage."""
        import psutil

        start = time.time()

        try:
            mem = psutil.virtual_memory()
            usage_percent = mem.percent

            response_time = int((time.time() - start) * 1000)

            if usage_percent > self._max_usage:
                return CheckResult(
                    check_name=self.name,
                    status="degraded",
                    message=f"High memory usage: {usage_percent:.1f}%",
                    details={
                        "usage_percent": usage_percent,
                        "available_gb": mem.available / (1024**3),
                    },
                    response_time_ms=response_time,
                )

            return CheckResult(
                check_name=self.name,
                status="healthy",
                message=f"Memory usage OK: {usage_percent:.1f}%",
                response_time_ms=response_time,
            )

        except Exception as e:
            return CheckResult(
                check_name=self.name,
                status="unhealthy",
                message=f"Memory check failed: {str(e)}",
                response_time_ms=int((time.time() - start) * 1000),
            )
