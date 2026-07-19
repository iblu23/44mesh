"""
runtime/observability/chaos.py
Chaos engineering integration for resilience testing.

Provides:
- Chaos experiment framework
- Fault injection (latency, errors, resource exhaustion)
- Safety controls (blast radius, rollback)
- Integration with observability
"""

from __future__ import annotations

import asyncio
import random
import threading
import time
from abc import ABC, abstractmethod
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from functools import wraps
from typing import Any, Callable, Dict, List, Optional, Set, Type
import weakref


class ChaosExperimentType(str, Enum):
    """Types of chaos experiments."""

    LATENCY_INJECTION = "latency_injection"
    ERROR_INJECTION = "error_injection"
    RESOURCE_EXHAUSTION = "resource_exhaustion"
    NETWORK_PARTITION = "network_partition"
    DEPENDENCY_FAILURE = "dependency_failure"
    CLOCK_SKEW = "clock_skew"
    DATA_CORRUPTION = "data_corruption"


class ChaosTargetType(str, Enum):
    """Target types for chaos experiments."""

    HTTP_CLIENT = "http_client"
    DATABASE = "database"
    CACHE = "cache"
    MESSAGE_QUEUE = "message_queue"
    EXTERNAL_API = "external_api"
    INTERNAL_SERVICE = "internal_service"
    FILE_SYSTEM = "file_system"
    MEMORY = "memory"
    CPU = "cpu"


class ExperimentStatus(str, Enum):
    """Status of a chaos experiment."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    ABORTED = "aborted"
    ROLLED_BACK = "rolled_back"


@dataclass
class ChaosExperimentConfig:
    """Configuration for a chaos experiment."""

    experiment_id: str
    name: str
    experiment_type: ChaosExperimentType
    target_type: ChaosTargetType
    target_name: str

    # Experiment parameters
    probability: float = 0.1  # 0.0 to 1.0
    duration_seconds: int = 60
    ramp_up_seconds: int = 5
    ramp_down_seconds: int = 5

    # Safety controls
    max_blast_radius: float = 0.1  # Max fraction of requests affected
    abort_on_error_rate: float = 0.05  # Abort if error rate exceeds this
    abort_on_latency_p99_ms: int = 5000  # Abort if P99 latency exceeds this

    # Specific parameters per experiment type
    latency_ms: int = 100  # For latency injection
    latency_jitter_ms: int = 50
    error_type: str = "timeout"  # timeout, connection_error, http_5xx
    error_message: str = "Chaos experiment induced error"
    cpu_percent: int = 50  # For CPU exhaustion
    memory_mb: int = 100  # For memory exhaustion

    # Metadata
    tags: Dict[str, str] = field(default_factory=dict)
    description: str = ""


@dataclass
class ChaosExperimentResult:
    """Result of a chaos experiment."""

    experiment_id: str
    name: str
    status: ExperimentStatus
    start_time: datetime
    end_time: Optional[datetime] = None
    duration_seconds: float = 0.0

    # Metrics collected during experiment
    total_requests: int = 0
    affected_requests: int = 0
    error_count: int = 0
    latency_p50_ms: float = 0.0
    latency_p95_ms: float = 0.0
    latency_p99_ms: float = 0.0

    # Outcome
    success: bool = False
    abort_reason: Optional[str] = None
    rollback_performed: bool = False

    # Details
    details: Dict[str, Any] = field(default_factory=dict)


class ChaosInjector(ABC):
    """Base class for chaos fault injectors."""

    def __init__(self, config: ChaosExperimentConfig) -> None:
        self.config = config
        self._active = False
        self._lock = threading.Lock()
        self._call_count = 0
        self._affected_count = 0
        self._error_count = 0
        self._latencies: List[float] = []

    @abstractmethod
    def inject(self) -> Any:
        """Inject fault. Return value depends on injector type."""
        pass

    @abstractmethod
    def should_inject(self) -> bool:
        """Check if fault should be injected for this call."""
        pass

    def activate(self) -> None:
        """Activate the injector."""
        with self._lock:
            self._active = True
            self._call_count = 0
            self._affected_count = 0
            self._error_count = 0
            self._latencies = []

    def deactivate(self) -> None:
        """Deactivate the injector."""
        with self._lock:
            self._active = False

    def record_call(self, latency_ms: float, error: bool = False) -> None:
        """Record a call for metrics."""
        with self._lock:
            self._call_count += 1
            self._latencies.append(latency_ms)
            if error:
                self._error_count += 1

    def record_affected(self) -> None:
        """Record an affected call."""
        with self._lock:
            self._affected_count += 1

    def get_metrics(self) -> Dict[str, Any]:
        """Get current metrics."""
        with self._lock:
            latencies = sorted(self._latencies)
            p50 = latencies[len(latencies) // 2] if latencies else 0
            p95 = latencies[int(len(latencies) * 0.95)] if latencies else 0
            p99 = latencies[int(len(latencies) * 0.99)] if latencies else 0

            return {
                "total_calls": self._call_count,
                "affected_calls": self._affected_count,
                "error_count": self._error_count,
                "error_rate": self._error_count / max(self._call_count, 1),
                "affected_rate": self._affected_count / max(self._call_count, 1),
                "latency_p50_ms": p50,
                "latency_p95_ms": p95,
                "latency_p99_ms": p99,
            }


class LatencyInjector(ChaosInjector):
    """Injects latency into calls."""

    def __init__(self, config: ChaosExperimentConfig) -> None:
        super().__init__(config)
        self._base_latency_ms = config.latency_ms
        self._jitter_ms = config.latency_jitter_ms

    def should_inject(self) -> bool:
        if not self._active:
            return False
        return random.random() < self.config.probability

    def inject(self) -> float:
        """Returns the latency to inject in milliseconds."""
        if not self.should_inject():
            return 0.0

        self.record_affected()
        # Add jitter
        jitter = random.uniform(-self._jitter_ms, self._jitter_ms)
        return max(0, self._base_latency_ms + jitter)


class ErrorInjector(ChaosInjector):
    """Injects errors into calls."""

    def __init__(self, config: ChaosExperimentConfig) -> None:
        super().__init__(config)
        self._error_type = config.error_type
        self._error_message = config.error_message

    def should_inject(self) -> bool:
        if not self._active:
            return False
        return random.random() < self.config.probability

    def inject(self) -> Optional[Exception]:
        """Returns an exception to raise, or None."""
        if not self.should_inject():
            return None

        self.record_affected()

        if self._error_type == "timeout":
            return TimeoutError(self._error_message)
        elif self._error_type == "connection_error":
            return ConnectionError(self._error_message)
        elif self._error_type == "http_5xx":
            return RuntimeError(f"HTTP 500: {self._error_message}")
        elif self._error_type == "custom":
            return Exception(self._error_message)
        else:
            return Exception(self._error_message)


class ResourceExhaustionInjector(ChaosInjector):
    """Simulates resource exhaustion."""

    def __init__(self, config: ChaosExperimentConfig) -> None:
        super().__init__(config)
        self._cpu_percent = config.cpu_percent
        self._memory_mb = config.memory_mb
        self._memory_hold: Optional[bytearray] = None

    def should_inject(self) -> bool:
        if not self._active:
            return False
        return random.random() < self.config.probability

    def inject(self) -> None:
        """Simulate resource exhaustion."""
        if not self.should_inject():
            return

        self.record_affected()

        # Simulate CPU load
        if self._cpu_percent > 0:
            end_time = time.time() + 0.1  # 100ms of CPU burn
            while time.time() < end_time:
                _ = sum(i * i for i in range(1000))

        # Simulate memory pressure
        if self._memory_mb > 0 and self._memory_hold is None:
            self._memory_hold = bytearray(self._memory_mb * 1024 * 1024)

    def deactivate(self) -> None:
        super().deactivate()
        self._memory_hold = None


class ChaosMesh:
    """Manages chaos experiments and injectors."""

    def __init__(self) -> None:
        self._experiments: Dict[str, ChaosExperimentConfig] = {}
        self._injectors: Dict[str, ChaosInjector] = {}
        self._running_experiments: Dict[str, ChaosExperimentResult] = {}
        self._experiment_history: List[ChaosExperimentResult] = []
        self._lock = threading.RLock()
        self._monitor_task: Optional[asyncio.Task] = None
        self._running = False

    def register_experiment(self, config: ChaosExperimentConfig) -> bool:
        """Register a chaos experiment."""
        with self._lock:
            if config.experiment_id in self._experiments:
                return False
            self._experiments[config.experiment_id] = config
            return True

    def unregister_experiment(self, experiment_id: str) -> bool:
        """Unregister an experiment."""
        with self._lock:
            if experiment_id in self._experiments:
                del self._experiments[experiment_id]
                return True
            return False

    def get_experiment(self, experiment_id: str) -> Optional[ChaosExperimentConfig]:
        """Get experiment configuration."""
        return self._experiments.get(experiment_id)

    def list_experiments(self) -> List[ChaosExperimentConfig]:
        """List all registered experiments."""
        return list(self._experiments.values())

    def start_experiment(self, experiment_id: str) -> Optional[ChaosExperimentResult]:
        """Start a chaos experiment."""
        with self._lock:
            config = self._experiments.get(experiment_id)
            if not config:
                return None

            if experiment_id in self._running_experiments:
                return None  # Already running

            # Create injector based on experiment type
            injector = self._create_injector(config)
            if not injector:
                return None

            self._injectors[experiment_id] = injector
            injector.activate()

            result = ChaosExperimentResult(
                experiment_id=experiment_id,
                name=config.name,
                status=ExperimentStatus.RUNNING,
                start_time=datetime.now(timezone.utc),
            )
            self._running_experiments[experiment_id] = result

            # Start monitoring
            if not self._running:
                self._start_monitoring()

            return result

    def stop_experiment(self, experiment_id: str, rollback: bool = True) -> Optional[ChaosExperimentResult]:
        """Stop a chaos experiment."""
        with self._lock:
            result = self._running_experiments.get(experiment_id)
            if not result:
                return None

            injector = self._injectors.get(experiment_id)
            if injector:
                injector.deactivate()
                del self._injectors[experiment_id]

            if rollback:
                result.status = ExperimentStatus.ROLLED_BACK
                result.rollback_performed = True
            else:
                result.status = ExperimentStatus.COMPLETED

            result.end_time = datetime.now(timezone.utc)
            result.duration_seconds = (result.end_time - result.start_time).total_seconds()

            # Collect final metrics
            if injector:
                metrics = injector.get_metrics()
                result.total_requests = metrics["total_calls"]
                result.affected_requests = metrics["affected_calls"]
                result.error_count = metrics["error_count"]
                result.latency_p50_ms = metrics["latency_p50_ms"]
                result.latency_p95_ms = metrics["latency_p95_ms"]
                result.latency_p99_ms = metrics["latency_p99_ms"]
                result.success = metrics["error_rate"] < 0.05

            # Move to history
            del self._running_experiments[experiment_id]
            self._experiment_history.append(result)

            # Stop monitoring if no more experiments
            if not self._running_experiments:
                self._stop_monitoring()

            return result

    def abort_experiment(self, experiment_id: str, reason: str) -> Optional[ChaosExperimentResult]:
        """Abort a chaos experiment due to safety threshold breach."""
        with self._lock:
            result = self._running_experiments.get(experiment_id)
            if not result:
                return None

            result.status = ExperimentStatus.ABORTED
            result.abort_reason = reason
            return self.stop_experiment(experiment_id, rollback=True)

    def get_experiment_result(self, experiment_id: str) -> Optional[ChaosExperimentResult]:
        """Get result of a running or completed experiment."""
        if experiment_id in self._running_experiments:
            return self._running_experiments[experiment_id]
        for r in self._experiment_history:
            if r.experiment_id == experiment_id:
                return r
        return None

    def get_running_experiments(self) -> List[ChaosExperimentResult]:
        """Get all currently running experiments."""
        return list(self._running_experiments.values())

    def get_history(self, limit: int = 100) -> List[ChaosExperimentResult]:
        """Get experiment history."""
        return self._experiment_history[-limit:]

    def _create_injector(self, config: ChaosExperimentConfig) -> Optional[ChaosInjector]:
        """Create appropriate injector for experiment type."""
        if config.experiment_type == ChaosExperimentType.LATENCY_INJECTION:
            return LatencyInjector(config)
        elif config.experiment_type == ChaosExperimentType.ERROR_INJECTION:
            return ErrorInjector(config)
        elif config.experiment_type == ChaosExperimentType.RESOURCE_EXHAUSTION:
            return ResourceExhaustionInjector(config)
        # TODO: Add more injector types
        return None

    def _start_monitoring(self) -> None:
        """Start safety monitoring."""
        self._running = True
        # In real implementation, would start async monitoring task
        # For now, monitoring is synchronous

    def _stop_monitoring(self) -> None:
        """Stop safety monitoring."""
        self._running = False

    def check_safety(self) -> List[str]:
        """Check safety thresholds for all running experiments."""
        violations = []
        with self._lock:
            for exp_id, result in self._running_experiments.items():
                config = self._experiments.get(exp_id)
                injector = self._injectors.get(exp_id)
                if not config or not injector:
                    continue

                metrics = injector.get_metrics()

                # Check error rate
                if metrics["error_rate"] > config.abort_on_error_rate:
                    violations.append(
                        f"{exp_id}: Error rate {metrics['error_rate']:.2%} exceeds threshold {config.abort_on_error_rate:.2%}"
                    )

                # Check latency
                if metrics["latency_p99_ms"] > config.abort_on_latency_p99_ms:
                    violations.append(
                        f"{exp_id}: P99 latency {metrics['latency_p99_ms']:.0f}ms exceeds threshold {config.abort_on_latency_p99_ms}ms"
                    )

                # Check blast radius
                if metrics["affected_rate"] > config.max_blast_radius:
                    violations.append(
                        f"{exp_id}: Blast radius {metrics['affected_rate']:.2%} exceeds max {config.max_blast_radius:.2%}"
                    )

        return violations

    def get_injector(self, target_name: str) -> Optional[ChaosInjector]:
        """Get injector for a target (for integration with actual code)."""
        for exp_id, injector in self._injectors.items():
            config = self._experiments.get(exp_id)
            if config and config.target_name == target_name:
                return injector
        return None


# Global chaos mesh
_chaos_mesh: Optional[ChaosMesh] = None
_mesh_lock = threading.Lock()


def get_chaos_mesh() -> ChaosMesh:
    """Get the global chaos mesh."""
    global _chaos_mesh
    with _mesh_lock:
        if _chaos_mesh is None:
            _chaos_mesh = ChaosMesh()
        return _chaos_mesh


def initialize_chaos_engineering() -> ChaosMesh:
    """Initialize chaos engineering."""
    return get_chaos_mesh()


@contextmanager
def chaos_context(
    experiment_id: str,
    name: str,
    experiment_type: ChaosExperimentType,
    target_type: ChaosTargetType,
    target_name: str,
    **kwargs,
) -> Generator[ChaosExperimentResult, None, None]:
    """Context manager for running a chaos experiment."""
    mesh = get_chaos_mesh()

    config = ChaosExperimentConfig(
        experiment_id=experiment_id,
        name=name,
        experiment_type=experiment_type,
        target_type=target_type,
        target_name=target_name,
        **kwargs,
    )

    mesh.register_experiment(config)
    result = mesh.start_experiment(experiment_id)

    try:
        yield result
    finally:
        mesh.stop_experiment(experiment_id, rollback=True)
        mesh.unregister_experiment(experiment_id)


def with_chaos(
    experiment_type: ChaosExperimentType,
    target_type: ChaosTargetType,
    target_name: str,
    probability: float = 0.1,
    **kwargs,
):
    """Decorator to run function under chaos experiment."""
    def decorator(func: Callable) -> Callable:
        experiment_id = f"chaos_{func.__module__}_{func.__name__}_{random.randint(1000, 9999)}"

        @wraps(func)
        def wrapper(*args, **kw):
            with chaos_context(
                experiment_id=experiment_id,
                name=f"Chaos: {func.__name__}",
                experiment_type=experiment_type,
                target_type=target_type,
                target_name=target_name,
                probability=probability,
                **kwargs,
            ):
                return func(*args, **kw)

        return wrapper
    return decorator


# Integration helpers for common libraries
class HTTPClientChaosWrapper:
    """Wrapper to inject chaos into HTTP clients."""

    def __init__(self, client: Any, target_name: str) -> None:
        self._client = client
        self._target_name = target_name
        self._mesh = get_chaos_mesh()

    def request(self, method: str, url: str, **kwargs) -> Any:
        injector = self._mesh.get_injector(self._target_name)
        if injector and isinstance(injector, LatencyInjector):
            latency = injector.inject()
            if latency > 0:
                time.sleep(latency / 1000.0)

        if injector and isinstance(injector, ErrorInjector):
            error = injector.inject()
            if error:
                raise error

        start = time.time()
        try:
            response = self._client.request(method, url, **kwargs)
            injector.record_call((time.time() - start) * 1000)
            return response
        except Exception as e:
            injector.record_call((time.time() - start) * 1000, error=True)
            raise


class DatabaseChaosWrapper:
    """Wrapper to inject chaos into database connections."""

    def __init__(self, connection: Any, target_name: str) -> None:
        self._connection = connection
        self._target_name = target_name
        self._mesh = get_chaos_mesh()

    def execute(self, query: str, *args, **kwargs) -> Any:
        injector = self._mesh.get_injector(self._target_name)
        if injector:
            latency = injector.inject() if isinstance(injector, LatencyInjector) else 0
            if latency > 0:
                time.sleep(latency / 1000.0)

            error = injector.inject() if isinstance(injector, ErrorInjector) else None
            if error:
                raise error

        start = time.time()
        try:
            result = self._connection.execute(query, *args, **kwargs)
            if injector:
                injector.record_call((time.time() - start) * 1000)
            return result
        except Exception as e:
            if injector:
                injector.record_call((time.time() - start) * 1000, error=True)
            raise


def create_standard_experiments(mesh: Optional[ChaosMesh] = None) -> List[ChaosExperimentConfig]:
    """Create standard chaos experiments for common scenarios."""
    if mesh is None:
        mesh = get_chaos_mesh()

    experiments = [
        ChaosExperimentConfig(
            experiment_id="latency_db_100ms",
            name="Database Latency 100ms",
            experiment_type=ChaosExperimentType.LATENCY_INJECTION,
            target_type=ChaosTargetType.DATABASE,
            target_name="postgresql",
            probability=0.1,
            duration_seconds=60,
            latency_ms=100,
            latency_jitter_ms=20,
        ),
        ChaosExperimentConfig(
            experiment_id="latency_http_200ms",
            name="HTTP Client Latency 200ms",
            experiment_type=ChaosExperimentType.LATENCY_INJECTION,
            target_type=ChaosTargetType.HTTP_CLIENT,
            target_name="httpx",
            probability=0.05,
            duration_seconds=60,
            latency_ms=200,
            latency_jitter_ms=50,
        ),
        ChaosExperimentConfig(
            experiment_id="error_db_timeout",
            name="Database Timeout Errors",
            experiment_type=ChaosExperimentType.ERROR_INJECTION,
            target_type=ChaosTargetType.DATABASE,
            target_name="postgresql",
            probability=0.02,
            duration_seconds=60,
            error_type="timeout",
            error_message="Database connection timeout (chaos)",
        ),
        ChaosExperimentConfig(
            experiment_id="error_http_5xx",
            name="HTTP 5xx Errors",
            experiment_type=ChaosExperimentType.ERROR_INJECTION,
            target_type=ChaosTargetType.EXTERNAL_API,
            target_name="external_api",
            probability=0.01,
            duration_seconds=60,
            error_type="http_5xx",
            error_message="External API error (chaos)",
        ),
        ChaosExperimentConfig(
            experiment_id="cpu_exhaustion_50",
            name="CPU Exhaustion 50%",
            experiment_type=ChaosExperimentType.RESOURCE_EXHAUSTION,
            target_type=ChaosTargetType.CPU,
            target_name="application",
            probability=0.05,
            duration_seconds=30,
            cpu_percent=50,
        ),
        ChaosExperimentConfig(
            experiment_id="memory_pressure_100mb",
            name="Memory Pressure 100MB",
            experiment_type=ChaosExperimentType.RESOURCE_EXHAUSTION,
            target_type=ChaosTargetType.MEMORY,
            target_name="application",
            probability=0.05,
            duration_seconds=30,
            memory_mb=100,
        ),
    ]

    for exp in experiments:
        mesh.register_experiment(exp)

    return experiments


__all__ = [
    "ChaosExperimentType",
    "ChaosTargetType",
    "ExperimentStatus",
    "ChaosExperimentConfig",
    "ChaosExperimentResult",
    "ChaosInjector",
    "LatencyInjector",
    "ErrorInjector",
    "ResourceExhaustionInjector",
    "ChaosMesh",
    "get_chaos_mesh",
    "initialize_chaos_engineering",
    "with_chaos",
    "chaos_context",
    "HTTPClientChaosWrapper",
    "DatabaseChaosWrapper",
    "create_standard_experiments",
]