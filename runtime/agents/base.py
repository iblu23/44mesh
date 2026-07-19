"""
runtime/agents/base.py
Base agent class for all 31-System Mesh agents.

Provides:
- Abstract base class with required interface
- Lifecycle management (initialize, execute, shutdown)
- Capability registration
- Health check support
- Metrics collection
"""

from __future__ import annotations

import time
import uuid
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from runtime.interfaces import (
    AgentCapability,
    AgentResult,
    HealthStatus,
    MemoryStore,
    Result,
)
from runtime.execution.sandbox import ExecutionContext
from runtime.orchestration.contracts import AgentManifest


# =============================================================================
# Agent Configuration
# =============================================================================

@dataclass
class AgentConfig:
    """Configuration for an agent instance."""

    max_concurrent_tasks: int = 4
    timeout_seconds: int = 120
    max_retries: int = 3
    enable_metrics: bool = True
    enable_caching: bool = True
    cache_ttl_seconds: int = 300
    custom_settings: Dict[str, Any] = field(default_factory=dict)


# =============================================================================
# Base Agent
# =============================================================================

class BaseAgent(ABC):
    """
    Abstract base class for all mesh agents.

    All agents must implement:
    - agent_id: Unique identifier
    - capabilities: List of AgentCapability
    - manifest: AgentManifest with full metadata
    - execute(): Main execution method
    - can_handle(): Capability check

    Lifecycle:
    1. __init__() - Set defaults, create config
    2. initialize() - Load models, connect to services
    3. execute() - Process tasks (can be called multiple times)
    4. shutdown() - Cleanup resources
    """

    def __init__(
        self,
        config: Optional[AgentConfig] = None,
        memory_store: Optional[MemoryStore] = None,
    ):
        """Initialize agent with configuration."""
        self._config = config or AgentConfig()
        self._memory = memory_store
        self._initialized = False
        self._instance_id = str(uuid.uuid4())[:8]
        self._execution_count = 0
        self._error_count = 0
        self._total_execution_time_ms = 0

    @property
    @abstractmethod
    def agent_id(self) -> str:
        """Return unique agent identifier (e.g., 'engineering', 'medical')."""
        raise NotImplementedError

    @property
    @abstractmethod
    def capabilities(self) -> List[AgentCapability]:
        """Return list of capabilities this agent provides."""
        raise NotImplementedError

    @property
    @abstractmethod
    def manifest(self) -> AgentManifest:
        """Return full agent manifest with metadata."""
        raise NotImplementedError

    @property
    def instance_id(self) -> str:
        """Return unique instance ID for this agent process."""
        return self._instance_id

    @property
    def is_initialized(self) -> bool:
        """Check if agent has been initialized."""
        return self._initialized

    @property
    def config(self) -> AgentConfig:
        """Return agent configuration."""
        return self._config

    def get_stats(self) -> Dict[str, Any]:
        """Return agent execution statistics."""
        avg_time = 0
        if self._execution_count > 0:
            avg_time = self._total_execution_time_ms / self._execution_count

        return {
            "agent_id": self.agent_id,
            "instance_id": self._instance_id,
            "initialized": self._initialized,
            "execution_count": self._execution_count,
            "error_count": self._error_count,
            "total_execution_time_ms": self._total_execution_time_ms,
            "average_execution_time_ms": avg_time,
            "error_rate": (
                self._error_count / self._execution_count
                if self._execution_count > 0
                else 0
            ),
        }

    async def initialize(self) -> Result[None, Exception]:
        """
        Initialize the agent.

        Override to load models, connect to services, warm up caches.
        Must call super().initialize() or set _initialized = True.
        """
        self._initialized = True
        return Result.ok(None)

    @abstractmethod
    async def execute(
        self,
        context: ExecutionContext,
        input_data: Dict[str, Any],
    ) -> Result[AgentResult, Exception]:
        """
        Execute the agent's primary function.

        Args:
            context: Execution context with correlation IDs, tracing info
            input_data: Task-specific input parameters

        Returns:
            Result containing AgentResult on success, Exception on failure
        """
        raise NotImplementedError

    async def can_handle(self, task_type: str) -> bool:
        """
        Check if this agent can handle a given task type.

        Default implementation checks if task_type matches any capability name.
        Override for more sophisticated matching.
        """
        task_lower = task_type.lower().replace("_", " ")
        for cap in self.capabilities:
            if task_lower in cap.value.lower().replace("_", " "):
                return True
        return False

    async def health_check(self) -> HealthStatus:
        """
        Perform health check on this agent.

        Returns Healthy if initialized, Degraded if not.
        Override for custom health checks.
        """
        status = "healthy" if self._initialized else "degraded"
        message = (
            f"Agent {self.agent_id} ready"
            if self._initialized
            else f"Agent {self.agent_id} not initialized"
        )

        return HealthStatus(
            status=status,
            component=self.agent_id,
            message=message,
            checks={"initialized": str(self._initialized)},
        )

    async def shutdown(self) -> Result[None, Exception]:
        """
        Gracefully shutdown the agent.

        Override to release resources, close connections, save state.
        """
        self._initialized = False
        return Result.ok(None)

    def _record_execution(
        self,
        success: bool,
        duration_ms: int,
        tokens_used: int = 0,
    ) -> None:
        """Record execution metrics."""
        self._execution_count += 1
        self._total_execution_time_ms += duration_ms
        if not success:
            self._error_count += 1

    def _create_result(
        self,
        success: bool,
        output: Dict[str, Any],
        error_message: Optional[str] = None,
        tokens_used: int = 0,
        duration_ms: int = 0,
    ) -> AgentResult:
        """Create a standardized agent result."""
        return AgentResult(
            success=success,
            output=output,
            error_message=error_message,
            execution_time_ms=duration_ms,
            tokens_used=tokens_used,
            context_used=None,  # Could be populated from memory context
        )

    async def _get_context_from_memory(
        self,
        query: str,
        limit: int = 5,
    ) -> List[Dict[str, Any]]:
        """Query memory store for relevant context."""
        if not self._memory:
            return []

        search_result = await self._memory.search(query=query, limit=limit)
        if search_result.error or not search_result.value:
            return []

        return [
            {
                "record_id": r.record_id,
                "record_type": r.record_type,
                "content": r.content,
                "tags": r.tags,
            }
            for r in search_result.value
        ]
