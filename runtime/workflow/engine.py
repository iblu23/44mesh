"""
runtime/workflow/engine.py
System 28 — Durable Workflow Engine: Main Facade.

Fault-tolerant, checkpointed, human-gate-aware long-running workflow
orchestration. The top-level autonomous loop harness for the 31-System Mesh.
"""

from __future__ import annotations

import asyncio
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from runtime.interfaces import DomainEvent, EventBus, Result, SystemId
from runtime.workflow.checkpoint import Checkpoint, CheckpointManager
from runtime.workflow.close import ClosePhase, CloseReport
from runtime.workflow.executor import StepExecutor, SystemAdapter
from runtime.workflow.gate import ApprovalGate, GateStatus, HumanApprovalGate
from runtime.workflow.model import (
    BackoffStrategy,
    FailureAction,
    StepResult,
    StepType,
    WorkflowDefinition,
    WorkflowInstance,
    WorkflowInstanceState,
    WorkflowStep,
)
from runtime.workflow.recovery import RecoveryResult, WorkflowRecovery
from runtime.workflow.registry import WorkflowRegistry


@dataclass
class WorkflowStats:
    total_instances: int = 0
    running_instances: int = 0
    completed_instances: int = 0
    failed_instances: int = 0
    total_checkpoints: int = 0
    pending_gates: int = 0


class DurableWorkflowEngine:
    """
    System 28 — Durable Workflow Engine.

    Manages long-running, checkpointed workflows with human approval gates,
    automatic retry with backoff, and rollback support.
    """

    def __init__(self, event_bus: Optional[EventBus] = None) -> None:
        self._registry = WorkflowRegistry()
        self._executor = StepExecutor()
        self._checkpoints = CheckpointManager(event_bus)
        self._gates = HumanApprovalGate(event_bus)
        self._recovery = WorkflowRecovery(self._checkpoints)
        self._close = ClosePhase(event_bus)
        self._event_bus = event_bus
        self._instances: Dict[str, WorkflowInstance] = {}
        self._definitions: Dict[str, WorkflowDefinition] = {}
        self._lock = asyncio.Lock()
        self._initialized = False

    async def initialize(self) -> Result[None, Exception]:
        self._initialized = True
        return Result.ok(None)

    async def shutdown(self) -> Result[None, Exception]:
        self._initialized = False
        return Result.ok(None)

    def register_workflow(self, definition: WorkflowDefinition) -> str:
        self._registry.register(definition)
        self._definitions[definition.workflow_id] = definition
        return definition.workflow_id

    def register_adapter(self, step_type: StepType, adapter: SystemAdapter) -> None:
        self._executor.register(step_type, adapter)

    def set_default_adapter(self, adapter: SystemAdapter) -> None:
        self._executor.set_default(adapter)

    async def create_workflow(
        self,
        workflow_id: str,
        context: Optional[Dict[str, Any]] = None,
        correlation_id: str = "",
    ) -> Result[WorkflowInstance, Exception]:
        definition = self._registry.get(workflow_id) or self._definitions.get(workflow_id)
        if not definition:
            return Result.err(KeyError(f"Workflow not found: {workflow_id}"))

        instance = WorkflowInstance.create(workflow_id, correlation_id)
        instance.context = dict(context or {})
        self._instances[instance.instance_id] = instance

        if self._event_bus:
            event = DomainEvent.create(
                event_type="workflow.created",
                source_system=SystemId.DURABLE_WORKFLOW_ENGINE,
                correlation_id=correlation_id,
                payload={
                    "instance_id": instance.instance_id,
                    "workflow_id": workflow_id,
                    "step_count": len(definition.steps),
                },
            )
            await self._event_bus.publish(event)

        return Result.ok(instance)

    async def start_workflow(self, instance_id: str) -> Result[WorkflowInstance, Exception]:
        instance = self._instances.get(instance_id)
        if not instance:
            return Result.err(KeyError(f"Instance not found: {instance_id}"))
        if not instance.transition(WorkflowInstanceState.RUNNING):
            return Result.err(RuntimeError(
                f"Cannot start workflow in state: {instance.state.value}"
            ))

        definition = self._definitions.get(instance.workflow_id)
        if not definition:
            return Result.err(KeyError(f"Definition not found: {instance.workflow_id}"))

        asyncio.create_task(self._run_workflow(instance, definition))
        return Result.ok(instance)

    async def _run_workflow(
        self,
        instance: WorkflowInstance,
        definition: WorkflowDefinition,
    ) -> None:
        for i, step in enumerate(definition.steps):
            if instance.is_terminal:
                break

            instance.current_step_index = i

            if step.requires_approval:
                gate_result = await self._gates.request_approval(
                    instance_id=instance.instance_id,
                    step_id=step.step_id,
                    reason=f"Approval required for step: {step.name}",
                    timeout_hours=step.approval_timeout_hours,
                    correlation_id=instance.correlation_id,
                )
                if gate_result.is_ok:
                    instance.transition(WorkflowInstanceState.SUSPENDED)
                    await self._checkpoints.save_checkpoint(instance)
                    return

            result = await self._execute_with_retry(step, instance)

            instance.step_results[step.step_id] = result

            if not result.success:
                if step.on_failure == FailureAction.ABORT:
                    instance.transition(WorkflowInstanceState.FAILED)
                    if self._event_bus:
                        await self._publish_event("workflow.failed", {
                            "instance_id": instance.instance_id,
                            "failed_step": step.step_id,
                            "error": result.error,
                        })
                    return
                elif step.on_failure == FailureAction.ROLLBACK_TO and step.rollback_to_step:
                    instance.transition(WorkflowInstanceState.ROLLING_BACK)
                    rollback_idx = next(
                        (j for j, s in enumerate(definition.steps) if s.step_id == step.rollback_to_step),
                        None,
                    )
                    if rollback_idx is not None:
                        instance.current_step_index = rollback_idx
                        instance.transition(WorkflowInstanceState.ROLLED_BACK)
                        instance.transition(WorkflowInstanceState.RUNNING)
                        continue

            if i > 0 and i % definition.checkpoint_every_n_steps == 0:
                await self._checkpoints.save_checkpoint(instance)

            if self._event_bus:
                await self._publish_event("workflow.step.completed", {
                    "instance_id": instance.instance_id,
                    "step_id": step.step_id,
                    "success": result.success,
                    "duration_ms": result.duration_ms,
                })

        if not instance.is_terminal:
            close_result = await self._close.close(instance)
            if close_result.is_err and self._event_bus:
                await self._publish_event("workflow.failed", {
                    "instance_id": instance.instance_id,
                    "error": str(close_result.error),
                })

    async def _execute_with_retry(
        self,
        step: WorkflowStep,
        instance: WorkflowInstance,
    ) -> StepResult:
        for attempt in range(step.max_retries + 1):
            result = await self._executor.execute_step(step, instance.context)
            if result.is_err:
                return StepResult(
                    step_id=step.step_id,
                    success=False,
                    error=str(result.error),
                    retry_count=attempt,
                )
            step_result = result.value
            if step_result.success:
                step_result.retry_count = attempt
                return step_result

            if attempt < step.max_retries:
                backoff = self._compute_backoff(step.retry_backoff, attempt)
                await asyncio.sleep(min(backoff, 30.0))
            else:
                step_result.retry_count = attempt
                return step_result

        return StepResult(step_id=step.step_id, success=False, error="Max retries exceeded")

    def _compute_backoff(self, strategy: BackoffStrategy, attempt: int) -> float:
        if strategy == BackoffStrategy.FIXED:
            return 1.0
        elif strategy == BackoffStrategy.LINEAR:
            return float(attempt + 1)
        else:
            return float(2 ** attempt)

    async def approve_gate(self, gate_id: str, approved_by: str) -> Result[ApprovalGate, Exception]:
        result = await self._gates.grant_approval(gate_id, approved_by)
        if result.is_err:
            return result

        gate = result.value
        instance = self._instances.get(gate.instance_id)
        if instance and instance.state == WorkflowInstanceState.SUSPENDED:
            instance.transition(WorkflowInstanceState.RUNNING)
            definition = self._definitions.get(instance.workflow_id)
            if definition:
                asyncio.create_task(self._run_workflow(instance, definition))

        return result

    async def reject_gate(self, gate_id: str, rejected_by: str) -> Result[ApprovalGate, Exception]:
        result = await self._gates.reject_approval(gate_id, rejected_by)
        if result.is_err:
            return result

        gate = result.value
        instance = self._instances.get(gate.instance_id)
        if instance:
            instance.transition(WorkflowInstanceState.FAILED)

        return result

    async def cancel_workflow(self, instance_id: str) -> Result[WorkflowInstance, Exception]:
        instance = self._instances.get(instance_id)
        if not instance:
            return Result.err(KeyError(f"Instance not found: {instance_id}"))
        instance.transition(WorkflowInstanceState.CANCELLED)
        if self._event_bus:
            await self._publish_event("workflow.cancelled", {
                "instance_id": instance_id,
            })
        return Result.ok(instance)

    def get_instance(self, instance_id: str) -> Optional[WorkflowInstance]:
        return self._instances.get(instance_id)

    def get_all_instances(self) -> List[WorkflowInstance]:
        return list(self._instances.values())

    def get_pending_gates(self) -> List[ApprovalGate]:
        return self._gates.get_pending_gates()

    def get_stats(self) -> WorkflowStats:
        running = sum(1 for i in self._instances.values() if i.state == WorkflowInstanceState.RUNNING)
        completed = sum(1 for i in self._instances.values() if i.state == WorkflowInstanceState.COMPLETED)
        failed = sum(1 for i in self._instances.values() if i.state == WorkflowInstanceState.FAILED)
        return WorkflowStats(
            total_instances=len(self._instances),
            running_instances=running,
            completed_instances=completed,
            failed_instances=failed,
            total_checkpoints=sum(len(self._checkpoints.get_all_checkpoints(iid)) for iid in self._instances),
            pending_gates=len(self._gates.get_pending_gates()),
        )

    async def _publish_event(self, event_type: str, payload: Dict[str, Any]) -> None:
        if not self._event_bus:
            return
        event = DomainEvent.create(
            event_type=event_type,
            source_system=SystemId.DURABLE_WORKFLOW_ENGINE,
            correlation_id=str(uuid.uuid4()),
            payload=payload,
        )
        await self._event_bus.publish(event)
