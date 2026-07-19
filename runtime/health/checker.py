"""
runtime/health/checker.py
Health check framework.

System 4.1: Production Readiness - Health Checks
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from runtime.interfaces import HealthStatus, Result


@dataclass
class CheckResult:
    """Result of a health check."""

    check_name: str
    status: str  # healthy, unhealthy, degraded
    message: str
    details: Dict[str, Any] = field(default_factory=dict)
    response_time_ms: int = 0


@dataclass
class SystemHealth:
    """Complete system health status."""

    status: str  # healthy, degraded, unhealthy
    checks: List[CheckResult]
    timestamp: float
    healthy_count: int = 0
    degraded_count: int = 0
    unhealthy_count: int = 0


class HealthCheck(ABC):
    """Abstract base class for health checks."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Check name."""
        raise NotImplementedError

    @abstractmethod
    async def run(self) -> CheckResult:
        """Execute the health check."""
        raise NotImplementedError


class HealthChecker:
    """
    Health check coordinator.

    Manages and runs multiple health checks,
    aggregating results into system health status.
    """

    def __init__(self) -> None:
        self._checks: List[HealthCheck] = []

    def register(self, check: HealthCheck) -> None:
        """Register a health check."""
        self._checks.append(check)

    def unregister(self, check_name: str) -> bool:
        """Unregister a health check by name."""
        for i, check in enumerate(self._checks):
            if check.name == check_name:
                self._checks.pop(i)
                return True
        return False

    async def check_all(self) -> SystemHealth:
        """
        Run all registered health checks.

        Returns aggregated system health status.
        """
        import time

        start_time = time.time()
        results = []

        for check in self._checks:
            try:
                result = await check.run()
                results.append(result)
            except Exception as e:
                results.append(
                    CheckResult(
                        check_name=check.name,
                        status="unhealthy",
                        message=f"Check failed with exception: {str(e)}",
                        response_time_ms=int((time.time() - start_time) * 1000),
                    )
                )

        # Aggregate status
        healthy = sum(1 for r in results if r.status == "healthy")
        degraded = sum(1 for r in results if r.status == "degraded")
        unhealthy = sum(1 for r in results if r.status == "unhealthy")

        # Determine overall status
        if unhealthy > 0:
            overall = "unhealthy"
        elif degraded > 0:
            overall = "degraded"
        else:
            overall = "healthy"

        return SystemHealth(
            status=overall,
            checks=results,
            timestamp=time.time(),
            healthy_count=healthy,
            degraded_count=degraded,
            unhealthy_count=unhealthy,
        )

    async def check_single(self, check_name: str) -> Optional[CheckResult]:
        """Run a single health check by name."""
        for check in self._checks:
            if check.name == check_name:
                return await check.run()
        return None

    def to_http_response(self, health: SystemHealth) -> Dict[str, Any]:
        """Convert health status to HTTP response format."""
        http_status = 200 if health.status == "healthy" else 503

        return {
            "status_code": http_status,
            "body": {
                "status": health.status,
                "timestamp": health.timestamp,
                "summary": {
                    "healthy": health.healthy_count,
                    "degraded": health.degraded_count,
                    "unhealthy": health.unhealthy_count,
                    "total": len(health.checks),
                },
                "checks": [
                    {
                        "name": c.check_name,
                        "status": c.status,
                        "message": c.message,
                        "response_time_ms": c.response_time_ms,
                    }
                    for c in health.checks
                ],
            },
        }

    def is_healthy(self, health: SystemHealth) -> bool:
        """Check if system is healthy (for Kubernetes probes)."""
        return health.status == "healthy"

    def is_ready(self, health: SystemHealth) -> bool:
        """Check if system is ready (for Kubernetes probes)."""
        # Ready if not unhealthy (degraded is acceptable for readiness)
        return health.status != "unhealthy"
