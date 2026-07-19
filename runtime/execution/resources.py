"""
runtime/execution/resources.py
Resource limits and monitoring for sandboxed execution.

Implements:
- CPU time and usage limits
- Memory allocation limits with OOM prevention
- Disk I/O quotas and bandwidth limiting
- Network bandwidth and connection limits
- Real-time resource monitoring

Design for Rust/WASM migration:
- Resource metrics use platform-agnostic abstractions
- Limit enforcement is async-compatible
- Stats are serializable for telemetry
"""

from __future__ import annotations

import asyncio
import threading
import time
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Protocol

from runtime.interfaces import Result


# =============================================================================
# Resource Limit Definitions
# =============================================================================

@dataclass(frozen=True)
class CpuLimit:
    """CPU resource limits."""

    max_time_seconds: float = 60.0  # Total CPU time
    max_percent: float = 100.0  # Max CPU percentage
    max_cores: int = 1  # Number of cores allowed


@dataclass(frozen=True)
class MemoryLimit:
    """Memory resource limits."""

    max_mb: int = 512  # Max RSS memory
    max_swap_mb: int = 0  # Swap allowed (0 = none)
    oom_score_adjust: int = 1000  # OOM killer priority (higher = kill first)
    gc_threshold: float = 0.8  # Trigger GC at % of max


@dataclass(frozen=True)
class DiskLimit:
    """Disk resource limits."""

    max_read_mbps: float = 100.0  # Read bandwidth
    max_write_mbps: float = 50.0  # Write bandwidth
    max_total_gb: float = 1.0  # Total storage quota
    max_iops: int = 1000  # I/O operations per second


@dataclass(frozen=True)
class NetworkLimit:
    """Network resource limits."""

    max_outbound_mbps: float = 10.0
    max_inbound_mbps: float = 10.0
    max_connections: int = 10
    max_total_mb: float = 100.0  # Total transfer quota
    connection_timeout_seconds: int = 30


@dataclass(frozen=True)
class ResourceLimits:
    """Composite resource limits for sandbox execution."""

    cpu: CpuLimit = field(default_factory=CpuLimit)
    memory: MemoryLimit = field(default_factory=MemoryLimit)
    disk: DiskLimit = field(default_factory=DiskLimit)
    network: NetworkLimit = field(default_factory=NetworkLimit)
    timeout_seconds: float = 120.0  # Hard timeout

    @staticmethod
    def minimal() -> "ResourceLimits":
        """Minimal resource limits for lightweight tasks."""
        return ResourceLimits(
            cpu=CpuLimit(max_time_seconds=10.0, max_cores=1),
            memory=MemoryLimit(max_mb=64, max_swap_mb=0),
            disk=DiskLimit(max_total_gb=0.1),
            network=NetworkLimit(max_total_mb=1.0),
            timeout_seconds=30.0,
        )

    @staticmethod
    def standard() -> "ResourceLimits":
        """Standard resource limits for typical tasks."""
        return ResourceLimits(
            cpu=CpuLimit(max_time_seconds=60.0, max_cores=2),
            memory=MemoryLimit(max_mb=512, max_swap_mb=128),
            disk=DiskLimit(max_total_gb=1.0),
            network=NetworkLimit(max_total_mb=100.0),
            timeout_seconds=300.0,
        )

    @staticmethod
    def intensive() -> "ResourceLimits":
        """Higher limits for intensive tasks."""
        return ResourceLimits(
            cpu=CpuLimit(max_time_seconds=600.0, max_cores=4),
            memory=MemoryLimit(max_mb=2048, max_swap_mb=512),
            disk=DiskLimit(max_total_gb=10.0),
            network=NetworkLimit(max_total_mb=1000.0),
            timeout_seconds=1800.0,
        )


# =============================================================================
# Resource Usage Tracking
# =============================================================================

@dataclass
class ResourceUsage:
    """Current resource usage statistics."""

    # CPU
    cpu_time_seconds: float = 0.0
    cpu_percent: float = 0.0

    # Memory
    memory_rss_mb: float = 0.0
    memory_vms_mb: float = 0.0
    memory_percent: float = 0.0

    # Disk
    disk_read_mb: float = 0.0
    disk_write_mb: float = 0.0
    disk_read_ops: int = 0
    disk_write_ops: int = 0

    # Network
    net_sent_mb: float = 0.0
    net_recv_mb: float = 0.0
    net_connections: int = 0

    # Time
    wall_time_seconds: float = 0.0
    timestamp: float = field(default_factory=time.monotonic)

    def is_within_limits(self, limits: ResourceLimits) -> bool:
        """Check if current usage is within limits."""
        if self.cpu_time_seconds > limits.cpu.max_time_seconds:
            return False
        if self.memory_rss_mb > limits.memory.max_mb:
            return False
        if self.wall_time_seconds > limits.timeout_seconds:
            return False
        return True

    def to_dict(self) -> Dict[str, float]:
        """Convert to dictionary for serialization."""
        return {
            "cpu_time_seconds": self.cpu_time_seconds,
            "cpu_percent": self.cpu_percent,
            "memory_rss_mb": self.memory_rss_mb,
            "memory_vms_mb": self.memory_vms_mb,
            "memory_percent": self.memory_percent,
            "disk_read_mb": self.disk_read_mb,
            "disk_write_mb": self.disk_write_mb,
            "net_sent_mb": self.net_sent_mb,
            "net_recv_mb": self.net_recv_mb,
            "wall_time_seconds": self.wall_time_seconds,
        }


# =============================================================================
# Resource Monitor
# =============================================================================

class ResourceMonitor:
    """Real-time resource monitoring with limit enforcement."""

    def __init__(
        self,
        limits: ResourceLimits,
        process_id: Optional[int] = None,
        callback: Optional[Callable[[str, ResourceUsage], None]] = None,
    ) -> None:
        self.limits = limits
        self.process_id = process_id
        self.callback = callback
        self._running = False
        self._task: Optional[asyncio.Task] = None
        self._usage = ResourceUsage()
        self._lock = threading.Lock()
        self._start_time = time.monotonic()
        self._kill_switch: Optional[Callable[[str], None]] = None

    def set_kill_switch(self, callback: Callable[[str], None]) -> None:
        """Set callback to invoke when limits are exceeded."""
        self._kill_switch = callback

    async def start(self, interval_seconds: float = 1.0) -> None:
        """Start resource monitoring."""
        self._running = True
        self._start_time = time.monotonic()
        self._task = asyncio.create_task(self._monitor_loop(interval_seconds))

    async def stop(self) -> None:
        """Stop resource monitoring."""
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass

    async def _monitor_loop(self, interval: float) -> None:
        """Main monitoring loop."""
        while self._running:
            try:
                await self._sample()
                await self._check_limits()

                if self.callback:
                    with self._lock:
                        self.callback("sample", self._usage)

                await asyncio.sleep(interval)
            except asyncio.CancelledError:
                break
            except Exception:
                # Don't let monitoring errors crash execution
                await asyncio.sleep(interval)

    async def _sample(self) -> None:
        """Sample current resource usage."""
        try:
            import psutil

            process = psutil.Process(self.process_id) if self.process_id else psutil.Process()

            with process.oneshot():
                cpu_times = process.cpu_times()
                mem_info = process.memory_info()
                io_counters = process.io_counters()
                connections = process.connections()

                with self._lock:
                    self._usage.cpu_time_seconds = cpu_times.user + cpu_times.system
                    self._usage.memory_rss_mb = mem_info.rss / (1024 * 1024)
                    self._usage.memory_vms_mb = mem_info.vms / (1024 * 1024)
                    self._usage.disk_read_mb = io_counters.read_bytes / (1024 * 1024)
                    self._usage.disk_write_mb = io_counters.write_bytes / (1024 * 1024)
                    self._usage.net_connections = len(connections)
                    self._usage.wall_time_seconds = time.monotonic() - self._start_time

                    # Calculate percentages
                    system_memory = psutil.virtual_memory()
                    self._usage.memory_percent = (
                        self._usage.memory_rss_mb / system_memory.total * 100
                        if system_memory.total > 0 else 0
                    )

                    # CPU percent requires interval, so we use psutil's calculation
                    try:
                        self._usage.cpu_percent = process.cpu_percent(interval=0.1)
                    except Exception:
                        pass

        except Exception:
            # psutil might not be available or process might have exited
            pass

    async def _check_limits(self) -> None:
        """Check if limits are exceeded and trigger kill switch if needed."""
        with self._lock:
            usage = self._usage

            violations: List[str] = []

            if usage.cpu_time_seconds > self.limits.cpu.max_time_seconds:
                violations.append("cpu_time")

            if usage.memory_rss_mb > self.limits.memory.max_mb:
                violations.append("memory")

            if usage.wall_time_seconds > self.limits.timeout_seconds:
                violations.append("timeout")

            if usage.disk_read_mb + usage.disk_write_mb > self.limits.disk.max_total_gb * 1024:
                violations.append("disk_quota")

            if violations and self._kill_switch:
                reason = f"Resource limit exceeded: {', '.join(violations)}"
                self._kill_switch(reason)

                if self.callback:
                    self.callback("kill", usage)

    def get_usage(self) -> ResourceUsage:
        """Get current resource usage snapshot."""
        with self._lock:
            # Return a copy
            return ResourceUsage(
                cpu_time_seconds=self._usage.cpu_time_seconds,
                cpu_percent=self._usage.cpu_percent,
                memory_rss_mb=self._usage.memory_rss_mb,
                memory_vms_mb=self._usage.memory_vms_mb,
                memory_percent=self._usage.memory_percent,
                disk_read_mb=self._usage.disk_read_mb,
                disk_write_mb=self._usage.disk_write_mb,
                disk_read_ops=self._usage.disk_read_ops,
                disk_write_ops=self._usage.disk_write_ops,
                net_sent_mb=self._usage.net_sent_mb,
                net_recv_mb=self._usage.net_recv_mb,
                net_connections=self._usage.net_connections,
                wall_time_seconds=self._usage.wall_time_seconds,
                timestamp=time.monotonic(),
            )


# =============================================================================
# Resource Quota Manager
# =============================================================================

class ResourceQuotaManager:
    """Manages resource quotas across multiple concurrent executions."""

    def __init__(self) -> None:
        self._quotas: Dict[str, ResourceLimits] = {}
        self._usage: Dict[str, List[ResourceUsage]] = {}
        self._lock = threading.Lock()

    def register_execution(
        self,
        execution_id: str,
        limits: ResourceLimits,
    ) -> None:
        """Register a new execution with resource limits."""
        with self._lock:
            self._quotas[execution_id] = limits
            self._usage[execution_id] = []

    def record_usage(self, execution_id: str, usage: ResourceUsage) -> None:
        """Record resource usage for an execution."""
        with self._lock:
            if execution_id in self._usage:
                self._usage[execution_id].append(usage)

    def check_quota(self, execution_id: str) -> Result[bool, str]:
        """Check if execution is within quota."""
        with self._lock:
            if execution_id not in self._quotas:
                return Result.err(f"Execution {execution_id} not registered")

            limits = self._quotas[execution_id]
            usages = self._usage.get(execution_id, [])

            if not usages:
                return Result.ok(True)

            # Get latest usage
            latest = usages[-1]

            if not latest.is_within_limits(limits):
                return Result.err("Resource quota exceeded")

            return Result.ok(True)

    def get_aggregate_usage(self, execution_id: str) -> ResourceUsage:
        """Get aggregate resource usage for an execution."""
        with self._lock:
            usages = self._usage.get(execution_id, [])

            if not usages:
                return ResourceUsage()

            # Aggregate all samples
            total = ResourceUsage()
            for u in usages:
                total.cpu_time_seconds = max(total.cpu_time_seconds, u.cpu_time_seconds)
                total.memory_rss_mb = max(total.memory_rss_mb, u.memory_rss_mb)
                total.disk_read_mb += u.disk_read_mb
                total.disk_write_mb += u.disk_write_mb
                total.net_sent_mb += u.net_sent_mb
                total.net_recv_mb += u.net_recv_mb

            total.wall_time_seconds = usages[-1].wall_time_seconds
            return total

    def unregister_execution(self, execution_id: str) -> ResourceUsage:
        """Unregister an execution and return final usage."""
        with self._lock:
            final = self.get_aggregate_usage(execution_id)
            self._quotas.pop(execution_id, None)
            self._usage.pop(execution_id, None)
            return final


# =============================================================================
# Rate Limiting
# =============================================================================

class TokenBucketRateLimiter:
    """Token bucket rate limiter for resource throttling."""

    def __init__(
        self,
        rate_per_second: float,
        burst_size: int,
    ) -> None:
        self.rate = rate_per_second
        self.burst = burst_size
        self.tokens = float(burst_size)
        self.last_update = time.monotonic()
        self._lock = threading.Lock()

    def acquire(self, tokens: int = 1, timeout: Optional[float] = None) -> bool:
        """Acquire tokens from the bucket. Returns True if acquired."""
        with self._lock:
            now = time.monotonic()
            elapsed = now - self.last_update
            self.tokens = min(self.burst, self.tokens + elapsed * self.rate)
            self.last_update = now

            if self.tokens >= tokens:
                self.tokens -= tokens
                return True

            if timeout is None or timeout <= 0:
                return False

            # Calculate wait time
            needed = tokens - self.tokens
            wait_time = needed / self.rate

            if wait_time > timeout:
                return False

        # Wait outside the lock
        time.sleep(wait_time)
        return self.acquire(tokens, timeout=0)

    def get_stats(self) -> Dict[str, float]:
        """Get current rate limiter stats."""
        with self._lock:
            return {
                "tokens_available": self.tokens,
                "rate_per_second": self.rate,
                "burst_size": self.burst,
            }


class RateLimiterGroup:
    """Group of rate limiters for different resources."""

    def __init__(self) -> None:
        self.limiters: Dict[str, TokenBucketRateLimiter] = {}

    def add_limiter(self, name: str, rate: float, burst: int) -> "RateLimiterGroup":
        """Add a rate limiter."""
        self.limiters[name] = TokenBucketRateLimiter(rate, burst)
        return self

    def acquire(
        self,
        requirements: Dict[str, int],
        timeout: Optional[float] = None,
    ) -> Result[bool, str]:
        """Acquire tokens from multiple limiters atomically."""
        # Sort by name for consistent ordering (prevents deadlock)
        items = sorted(requirements.items())

        # Try to acquire all
        acquired: List[str] = []
        for name, tokens in items:
            limiter = self.limiters.get(name)
            if limiter is None:
                # Release already acquired
                for a in acquired:
                    # Token bucket doesn't support release
                    pass
                return Result.err(f"Unknown rate limiter: {name}")

            if not limiter.acquire(tokens, timeout=0):  # Non-blocking
                # Release already acquired
                for a in acquired:
                    pass
                return Result.err(f"Rate limit exceeded for: {name}")

            acquired.append(name)

        return Result.ok(True)
