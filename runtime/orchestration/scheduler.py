"""
runtime/orchestration/scheduler.py
Parallel task scheduler with dependency-aware execution.

Implements:
- Async parallel execution of independent tasks
- Dependency-aware scheduling
- Execution tracing and observability
- Retry and circuit breaker logic
- Result collection and aggregation
"""

from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Coroutine, Dict, List, Optional, Set, Tuple

from runtime.events import SystemEventTypes, create_orchestration_event
from runtime.interfaces import DomainEvent, EventBus, EventPriority, Result, SystemId
from runtime.orchestration.contracts import (
    AgentExecutionResult,
    OrchestrationResult,
    RoutingDecision,
    TaskContract,
)
from runtime.orchestration.planner import ExecutionDAG, ExecutionNode
from runtime.orchestration.router import AgentRegistry, RoutingEngine


# =============================================================================
# Execution Result
# =============================================================================

@dataclass(frozen=True)
class ExecutionResult:
    """Result from executing a single task."""

    task_id: str
    success: bool
    output: Dict[str, Any] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)
    duration_ms: int = 0
    tokens_consumed: int = 0
    agent_id: Optional[str] = None
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


# =============================================================================
# Execution Trace
# =============================================================================

@dataclass
class ExecutionTrace:
    """Trace of task execution for observability."""

    trace_id: str
    dag_id: str
    events: List[Dict[str, Any]] = field(default_factory=list)
    task_results: Dict[str, ExecutionResult] = field(default_factory=dict)
    start_time: float = field(default_factory=time.monotonic)
    end_time: Optional[float] = None

    def add_event(
        self,
        event_type: str,
        task_id: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Add an event to the trace."""
        self.events.append({
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "elapsed_ms": int((time.monotonic() - self.start_time) * 1000),
            "type": event_type,
            "task_id": task_id,
            "details": details or {},
        })

    def record_result(self, result: ExecutionResult) -> None:
        """Record a task result."""
        self.task_results[result.task_id] = result

    def finalize(self) -> None:
        """Finalize the trace."""
        self.end_time = time.monotonic()
        self.add_event("execution_complete", details={
            "total_duration_ms": int((self.end_time - self.start_time) * 1000),
            "tasks_completed": len(self.task_results),
        })

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "trace_id": self.trace_id,
            "dag_id": self.dag_id,
            "start_time": datetime.fromtimestamp(self.start_time).isoformat(),
            "end_time": datetime.fromtimestamp(self.end_time).isoformat() if self.end_time else None,
            "duration_ms": int((self.end_time - self.start_time) * 1000) if self.end_time else None,
            "events": self.events,
            "task_results": {
                k: {
                    "success": v.success,
                    "duration_ms": v.duration_ms,
                    "agent_id": v.agent_id,
                }
                for k, v in self.task_results.items()
            },
        }


# =============================================================================
# Task Executor
# =============================================================================

class TaskExecutor:
    """Executes individual tasks against agents."""

    def __init__(
        self,
        registry: AgentRegistry,
        router: RoutingEngine,
        kernel: Optional[Any] = None,
        agent_registry: Optional[Any] = None,
        security_review: Optional[Any] = None,
        event_bus: Optional[EventBus] = None,
    ) -> None:
        self.registry = registry
        self.router = router
        self._kernel = kernel
        self._agent_registry = agent_registry
        self._security_review = security_review
        self._event_bus = event_bus
        self._circuit_breakers: Dict[str, Dict[str, Any]] = {}

    async def execute(
        self,
        task: TaskContract,
        trace: ExecutionTrace,
    ) -> ExecutionResult:
        """Execute a single task."""
        start_time = time.monotonic()
        trace.add_event("task_start", task.task_id)

        # Route to agent
        route_result = self.router.route(task)
        if route_result.error:
            trace.add_event("routing_failed", task.task_id, {"error": route_result.error})
            return ExecutionResult(
                task_id=task.task_id,
                success=False,
                errors=[f"Routing failed: {route_result.error}"],
                duration_ms=int((time.monotonic() - start_time) * 1000),
            )

        decision = route_result.value
        trace.add_event("routed", task.task_id, {
            "agent_id": decision.selected_agent_id,
            "confidence": decision.confidence,
        })

        # Record task start
        self.registry.record_task_start(decision.selected_agent_id)

        # Publish agent.assigned event (Sys 03 → Sys 23)
        if self._event_bus:
            await self._event_bus.publish(DomainEvent.create(
                event_type=SystemEventTypes.AGENT_ASSIGNED,
                source_system=SystemId.SUB_AGENT_ORCHESTRATION_ENGINE,
                correlation_id=task.parent_task_id or task.task_id,
                payload={
                    "agent_id": decision.selected_agent_id,
                    "task_id": task.task_id,
                    "task_type": task.description,
                    "confidence": decision.confidence,
                },
                priority=EventPriority.NORMAL,
            ))

        try:
            # Execute with retry
            result = await self._execute_with_retry(task, decision, trace)

            # Record task end
            self.registry.record_task_end(
                decision.selected_agent_id,
                result.success,
            )

            trace.record_result(result)
            trace.add_event("task_complete", task.task_id, {
                "success": result.success,
                "duration_ms": result.duration_ms,
            })

            # Publish agent.completed / agent.failed (Sys 03 → Sys 23)
            if self._event_bus:
                evt_type = (
                    SystemEventTypes.AGENT_COMPLETED
                    if result.success
                    else SystemEventTypes.AGENT_FAILED
                )
                await self._event_bus.publish(DomainEvent.create(
                    event_type=evt_type,
                    source_system=SystemId.SUB_AGENT_ORCHESTRATION_ENGINE,
                    correlation_id=task.parent_task_id or task.task_id,
                    payload={
                        "agent_id": decision.selected_agent_id,
                        "task_id": task.task_id,
                        "success": result.success,
                        "duration_ms": result.duration_ms,
                        "errors": result.errors,
                    },
                    priority=EventPriority.HIGH if not result.success else EventPriority.NORMAL,
                ))

            return result

        except Exception as e:
            self.registry.record_task_end(decision.selected_agent_id, False)

            result = ExecutionResult(
                task_id=task.task_id,
                success=False,
                errors=[str(e)],
                duration_ms=int((time.monotonic() - start_time) * 1000),
                agent_id=decision.selected_agent_id,
            )

            trace.record_result(result)
            trace.add_event("task_exception", task.task_id, {"error": str(e)})

            # Publish agent.failed
            if self._event_bus:
                await self._event_bus.publish(DomainEvent.create(
                    event_type=SystemEventTypes.AGENT_FAILED,
                    source_system=SystemId.SUB_AGENT_ORCHESTRATION_ENGINE,
                    correlation_id=task.parent_task_id or task.task_id,
                    payload={
                        "agent_id": decision.selected_agent_id,
                        "task_id": task.task_id,
                        "success": False,
                        "error": str(e),
                    },
                    priority=EventPriority.HIGH,
                ))

            return result

    async def _execute_with_retry(
        self,
        task: TaskContract,
        decision: RoutingDecision,
        trace: ExecutionTrace,
    ) -> ExecutionResult:
        """Execute task with retry logic."""
        start_time = time.monotonic()
        max_retries = task.max_retries
        last_error: Optional[Exception] = None

        for attempt in range(max_retries + 1):
            try:
                # Check circuit breaker
                if self._is_circuit_open(decision.selected_agent_id):
                    raise RuntimeError("Circuit breaker open for agent")

                # Execute
                result = await self._execute_single(task, decision, trace)

                if result.success:
                    self._record_success(decision.selected_agent_id)
                    return result

                # Failed but retryable
                if attempt < max_retries:
                    trace.add_event("retry", task.task_id, {"attempt": attempt + 1})
                    await asyncio.sleep(2 ** attempt)  # Exponential backoff

                last_error = RuntimeError(result.errors[0] if result.errors else "Unknown error")

            except Exception as e:
                last_error = e
                self._record_failure(decision.selected_agent_id)

                if attempt < max_retries:
                    trace.add_event("retry", task.task_id, {"attempt": attempt + 1})
                    await asyncio.sleep(2 ** attempt)

        # All retries exhausted
        return ExecutionResult(
            task_id=task.task_id,
            success=False,
            errors=[f"Failed after {max_retries + 1} attempts: {last_error}"],
            duration_ms=int((time.monotonic() - start_time) * 1000),
            agent_id=decision.selected_agent_id,
        )

    async def _execute_single(
        self,
        task: TaskContract,
        decision: RoutingDecision,
        trace: ExecutionTrace,
    ) -> ExecutionResult:
        """Execute via RuntimeKernel (Sys 22) with security gate (Sys 08)."""
        start_time = time.monotonic()

        # --- Sys 08: security review of input before execution ---
        if self._security_review is not None:
            import json as _json
            try:
                input_str = _json.dumps(task.input_data or {}, default=str)
            except Exception:
                input_str = str(task.input_data or {})
            sec_findings = self._security_review.review_content(input_str, "task_input")
            critical = [f for f in sec_findings if getattr(f, "severity", "") in ("critical", "high")]
            if critical:
                return ExecutionResult(
                    task_id=task.task_id,
                    success=False,
                    errors=[f"Security gate blocked: {critical[0].vulnerability_type}"],
                    duration_ms=int((time.monotonic() - start_time) * 1000),
                    agent_id=decision.selected_agent_id,
                )

        # --- Sys 22: route through RuntimeKernel ---
        # Only if the underlying ExecutionEngine exposes execute_tool
        _kernel_capable = (
            self._kernel is not None
            and self._kernel._engine is not None
            and hasattr(self._kernel._engine, "execute_tool")
        )
        if _kernel_capable:
            from runtime.kernel.kernel import ExecutionRequest
            kernel_req = ExecutionRequest.create(
                tool_name=task.description or task.task_id,
                agent_id=decision.selected_agent_id,
                system_id=SystemId.SUB_AGENT_ORCHESTRATION_ENGINE,
                correlation_id=task.parent_task_id or task.task_id,
                input_data=task.input_data or {},
                timeout_seconds=task.timeout_seconds,
            )
            kernel_result = await asyncio.wait_for(
                self._kernel.execute(kernel_req),
                timeout=task.timeout_seconds,
            )
            duration_ms = int((time.monotonic() - start_time) * 1000)
            if kernel_result.error:
                return ExecutionResult(
                    task_id=task.task_id,
                    success=False,
                    errors=[str(kernel_result.error)],
                    duration_ms=duration_ms,
                    agent_id=decision.selected_agent_id,
                )
            resp = kernel_result.value
            return ExecutionResult(
                task_id=task.task_id,
                success=resp.success,
                output=resp.output,
                errors=[resp.error] if resp.error else [],
                duration_ms=resp.duration_ms or duration_ms,
                agent_id=decision.selected_agent_id,
            )

        # --- Fallback: dispatch directly to agent instance (no kernel) ---
        if self._agent_registry is not None:
            agent = self._agent_registry.get(decision.selected_agent_id)
            if agent is not None:
                from runtime.execution.sandbox import ExecutionContext
                ctx = ExecutionContext(
                    correlation_id=task.parent_task_id or task.task_id,
                    agent_id=decision.selected_agent_id,
                    task_id=task.task_id,
                )
                agent_result = await asyncio.wait_for(
                    agent.execute(ctx, task.input_data or {}),
                    timeout=task.timeout_seconds,
                )
                duration_ms = int((time.monotonic() - start_time) * 1000)
                if agent_result.error:
                    return ExecutionResult(
                        task_id=task.task_id,
                        success=False,
                        errors=[str(agent_result.error)],
                        duration_ms=duration_ms,
                        agent_id=decision.selected_agent_id,
                    )
                ar = agent_result.value
                return ExecutionResult(
                    task_id=task.task_id,
                    success=ar.success,
                    output=ar.output,
                    errors=[ar.error_message] if ar.error_message else [],
                    duration_ms=ar.execution_time_ms or duration_ms,
                    agent_id=decision.selected_agent_id,
                )

        # --- No kernel and no agent registry: return clear error ---
        return ExecutionResult(
            task_id=task.task_id,
            success=False,
            errors=["No kernel or agent registry configured in TaskExecutor"],
            duration_ms=int((time.monotonic() - start_time) * 1000),
            agent_id=decision.selected_agent_id,
        )

    def _is_circuit_open(self, agent_id: str) -> bool:
        """Check if circuit breaker is open for agent."""
        cb = self._circuit_breakers.get(agent_id)
        if not cb:
            return False

        if cb["failures"] >= 5:
            if time.monotonic() - cb["last_failure"] < 30:
                return True
            # Reset after cooldown
            cb["failures"] = 0

        return False

    def _record_success(self, agent_id: str) -> None:
        """Record successful execution."""
        if agent_id not in self._circuit_breakers:
            self._circuit_breakers[agent_id] = {"failures": 0, "last_failure": 0}
        self._circuit_breakers[agent_id]["failures"] = 0

    def _record_failure(self, agent_id: str) -> None:
        """Record failed execution."""
        if agent_id not in self._circuit_breakers:
            self._circuit_breakers[agent_id] = {"failures": 0, "last_failure": 0}
        self._circuit_breakers[agent_id]["failures"] += 1
        self._circuit_breakers[agent_id]["last_failure"] = time.monotonic()


# =============================================================================
# Scheduler Config
# =============================================================================

@dataclass(frozen=True)
class SchedulerConfig:
    """Configuration for the parallel scheduler."""

    max_concurrency: int = 4
    max_parallelism_per_dag: int = 8
    task_timeout_seconds: int = 120
    retry_attempts: int = 3
    enable_circuit_breaker: bool = True
    enable_progress_tracking: bool = True


# =============================================================================
# Parallel Scheduler
# =============================================================================

class ParallelScheduler:
    """Parallel scheduler for executing DAGs with dependency awareness."""

    def __init__(
        self,
        executor: TaskExecutor,
        config: Optional[SchedulerConfig] = None,
    ) -> None:
        self.executor = executor
        self.config = config or SchedulerConfig()
        self._semaphore = asyncio.Semaphore(self.config.max_concurrency)

    async def schedule(
        self,
        dag: ExecutionDAG,
        trace_id: Optional[str] = None,
    ) -> Tuple[List[ExecutionResult], ExecutionTrace]:
        """Schedule and execute a DAG."""
        trace = ExecutionTrace(
            trace_id=trace_id or f"trace-{int(time.time()*1000)}",
            dag_id=dag.dag_id,
        )

        trace.add_event("schedule_start", details={
            "dag_id": dag.dag_id,
            "total_nodes": len(dag.nodes),
            "max_parallelism": dag.max_parallelism,
        })

        completed: Set[str] = set()
        in_progress: Set[str] = set()
        active: Dict[asyncio.Task, str] = {}  # Task → node_id
        results: List[ExecutionResult] = []

        try:
            while len(completed) < len(dag.nodes):
                # Spawn ready nodes up to concurrency limit
                ready = self._get_ready_nodes(dag, completed, in_progress)
                slots = self.config.max_concurrency - len(in_progress)

                for node in ready[:slots]:
                    in_progress.add(node.node_id)
                    t = asyncio.create_task(
                        self._execute_node(node, dag, trace, completed, in_progress)
                    )
                    active[t] = node.node_id

                if not active:
                    # No tasks running and nothing ready — deadlock
                    trace.add_event("deadlock_detected")
                    break

                # Wait for at least one active task to finish
                done, _ = await asyncio.wait(
                    list(active.keys()),
                    return_when=asyncio.FIRST_COMPLETED,
                )

                for task in done:
                    node_id = active.pop(task)
                    try:
                        result = await task
                        results.append(result)
                        completed.add(result.task_id)
                    except Exception as e:
                        trace.add_event("execution_error", details={"error": str(e)})
                    finally:
                        in_progress.discard(node_id)

        except Exception as e:
            trace.add_event("scheduler_exception", details={"error": str(e)})

        trace.finalize()

        return results, trace

    def _get_ready_nodes(
        self,
        dag: ExecutionDAG,
        completed: Set[str],
        in_progress: Set[str],
    ) -> List[ExecutionNode]:
        """Get nodes ready for execution."""
        ready = []
        for node in dag.nodes.values():
            if node.node_id not in completed and node.node_id not in in_progress:
                if node.dependencies.issubset(completed):
                    ready.append(node)
        return ready

    async def _execute_node(
        self,
        node: ExecutionNode,
        dag: ExecutionDAG,
        trace: ExecutionTrace,
        completed: Set[str],
        in_progress: Set[str],
    ) -> ExecutionResult:
        """Execute a single node."""
        async with self._semaphore:
            result = await self.executor.execute(node.task, trace)

        return result

    async def schedule_batch(
        self,
        dags: List[ExecutionDAG],
    ) -> List[Tuple[List[ExecutionResult], ExecutionTrace]]:
        """Schedule multiple DAGs concurrently."""
        tasks = [self.schedule(dag) for dag in dags]
        return await asyncio.gather(*tasks)
