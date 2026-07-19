"""
runtime/validation/pipeline.py
System 5 — Validation Pipeline: Gate execution with event emission.

Executes validation gates and emits events for Evolution Engine consumption.
"""

from __future__ import annotations

import asyncio
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional

from runtime.interfaces import DomainEvent, EventBus, Result, SystemId
from runtime.events import SystemEventTypes


@dataclass
class ValidationResult:
    gate_id: str
    passed: bool
    violations: List[str] = field(default_factory=list)
    correlation_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    duration_ms: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)


class ValidationGate:
    def __init__(
        self,
        gate_id: str,
        validator: Callable[[Any], Any],
        event_bus: EventBus,
    ) -> None:
        self.gate_id = gate_id
        self._validator = validator
        self._event_bus = event_bus

    async def execute(self, artifact: Any) -> ValidationResult:
        start = datetime.now(timezone.utc)
        correlation_id = str(uuid.uuid4())
        try:
            result = await self._validator(artifact)
            passed = bool(result)
            violations = [] if passed else ([str(result)] if isinstance(result, str) else ["Validation failed"])
        except Exception as e:
            passed = False
            violations = [str(e)]

        duration_ms = (datetime.now(timezone.utc) - start).total_seconds() * 1000

        validation_result = ValidationResult(
            gate_id=self.gate_id,
            passed=passed,
            violations=violations,
            correlation_id=correlation_id,
            duration_ms=duration_ms,
        )

        event_type = SystemEventTypes.VALIDATION_GATE_PASSED if passed else SystemEventTypes.VALIDATION_GATE_FAILED
        await self._event_bus.publish(DomainEvent.create(
            event_type=event_type,
            source_system=SystemId.VALIDATION_PIPELINE,
            correlation_id=correlation_id,
            payload={"gate_id": self.gate_id, "violations": violations, "duration_ms": duration_ms},
        ))

        return validation_result


class ValidationPipeline:
    def __init__(self, event_bus: EventBus) -> None:
        self._gates: Dict[str, ValidationGate] = {}
        self._event_bus = event_bus

    def register_gate(self, gate_id: str, validator: Callable[[Any], Any]) -> None:
        self._gates[gate_id] = ValidationGate(gate_id, validator, self._event_bus)

    async def run_gate(self, gate_id: str, artifact: Any) -> ValidationResult:
        gate = self._gates.get(gate_id)
        if not gate:
            return ValidationResult(
                gate_id=gate_id,
                passed=False,
                violations=[f"Gate {gate_id} not found"],
            )
        return await gate.execute(artifact)

    async def run_all(self, artifact: Any) -> List[ValidationResult]:
        return await asyncio.gather(*[gate.execute(artifact) for gate in self._gates.values()])

    def get_gate_ids(self) -> List[str]:
        return list(self._gates.keys())