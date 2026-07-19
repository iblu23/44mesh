"""
runtime/workflow/gate.py
System 28 — Durable Workflow Engine: Human Approval Gate.

First-class workflow step type. Serializes state to checkpoint,
emits workflow.approval.requested, and suspends. Resumes on
workflow.approval.granted.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Any, Dict, Optional

from runtime.interfaces import DomainEvent, EventBus, Result, SystemId


class GateStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    EXPIRED = "expired"


@dataclass
class ApprovalGate:
    gate_id: str
    instance_id: str
    step_id: str
    reason: str
    status: GateStatus = GateStatus.PENDING
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    resolved_by: Optional[str] = None
    correlation_id: str = ""

    @staticmethod
    def create(
        instance_id: str,
        step_id: str,
        reason: str,
        timeout_hours: int = 48,
        correlation_id: str = "",
    ) -> "ApprovalGate":
        return ApprovalGate(
            gate_id=str(uuid.uuid4()),
            instance_id=instance_id,
            step_id=step_id,
            reason=reason,
            expires_at=datetime.now(timezone.utc) + timedelta(hours=timeout_hours),
            correlation_id=correlation_id,
        )

    @property
    def is_expired(self) -> bool:
        if self.expires_at is None:
            return False
        return datetime.now(timezone.utc) > self.expires_at

    @property
    def is_resolved(self) -> bool:
        return self.status in {GateStatus.APPROVED, GateStatus.REJECTED, GateStatus.EXPIRED}


class HumanApprovalGate:
    """Manages human approval gates for workflow steps."""

    def __init__(self, event_bus: Optional[EventBus] = None) -> None:
        self._event_bus = event_bus
        self._gates: Dict[str, ApprovalGate] = {}

    async def request_approval(
        self,
        instance_id: str,
        step_id: str,
        reason: str,
        timeout_hours: int = 48,
        correlation_id: str = "",
    ) -> Result[ApprovalGate, Exception]:
        gate = ApprovalGate.create(
            instance_id=instance_id,
            step_id=step_id,
            reason=reason,
            timeout_hours=timeout_hours,
            correlation_id=correlation_id,
        )
        self._gates[gate.gate_id] = gate

        if self._event_bus:
            event = DomainEvent.create(
                event_type="workflow.approval.requested",
                source_system=SystemId.DURABLE_WORKFLOW_ENGINE,
                correlation_id=correlation_id,
                payload={
                    "gate_id": gate.gate_id,
                    "instance_id": instance_id,
                    "step_id": step_id,
                    "reason": reason,
                    "expires_at": gate.expires_at.isoformat() if gate.expires_at else None,
                },
            )
            await self._event_bus.publish(event)

        return Result.ok(gate)

    async def grant_approval(self, gate_id: str, approved_by: str) -> Result[ApprovalGate, Exception]:
        gate = self._gates.get(gate_id)
        if not gate:
            return Result.err(KeyError(f"Gate not found: {gate_id}"))
        if gate.is_expired:
            gate.status = GateStatus.EXPIRED
            return Result.err(RuntimeError("Gate has expired"))

        gate.status = GateStatus.APPROVED
        gate.resolved_at = datetime.now(timezone.utc)
        gate.resolved_by = approved_by

        if self._event_bus:
            event = DomainEvent.create(
                event_type="workflow.approval.granted",
                source_system=SystemId.DURABLE_WORKFLOW_ENGINE,
                correlation_id=gate.correlation_id,
                payload={"gate_id": gate_id, "approved_by": approved_by},
            )
            await self._event_bus.publish(event)

        return Result.ok(gate)

    async def reject_approval(self, gate_id: str, rejected_by: str) -> Result[ApprovalGate, Exception]:
        gate = self._gates.get(gate_id)
        if not gate:
            return Result.err(KeyError(f"Gate not found: {gate_id}"))

        gate.status = GateStatus.REJECTED
        gate.resolved_at = datetime.now(timezone.utc)
        gate.resolved_by = rejected_by

        if self._event_bus:
            event = DomainEvent.create(
                event_type="workflow.approval.rejected",
                source_system=SystemId.DURABLE_WORKFLOW_ENGINE,
                correlation_id=gate.correlation_id,
                payload={"gate_id": gate_id, "rejected_by": rejected_by},
            )
            await self._event_bus.publish(event)

        return Result.ok(gate)

    def check_expired(self) -> List[ApprovalGate]:
        expired: List[ApprovalGate] = []
        for gate in self._gates.values():
            if gate.status == GateStatus.PENDING and gate.is_expired:
                gate.status = GateStatus.EXPIRED
                expired.append(gate)
        return expired

    def get_gate(self, gate_id: str) -> Optional[ApprovalGate]:
        return self._gates.get(gate_id)

    def get_pending_gates(self, instance_id: Optional[str] = None) -> list[ApprovalGate]:
        gates = [g for g in self._gates.values() if g.status == GateStatus.PENDING]
        if instance_id:
            gates = [g for g in gates if g.instance_id == instance_id]
        return gates
