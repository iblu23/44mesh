"""
runtime/event_mesh/publisher.py
System 23 — Event Intelligence Mesh: Event Publisher.

Provides typed publisher per system. Each system gets a TypedPublisher
bound to its SystemId; published events are stamped with source_system
and validated against the taxonomy before routing.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, Optional

from runtime.interfaces import (
    Cluster,
    DomainEvent,
    EventBus,
    EventPriority,
    Result,
    SystemId,
)
from runtime.event_mesh.taxonomy import TAXONOMY


# =============================================================================
# Publisher Config
# =============================================================================

@dataclass(frozen=True)
class PublisherConfig:
    validate_against_taxonomy: bool = True
    reject_unknown_types: bool = False
    default_priority: EventPriority = EventPriority.NORMAL


# =============================================================================
# Event Publisher (base)
# =============================================================================

class EventPublisher:
    """
    Base event publisher.
    Validates event type against taxonomy, then forwards to the EventBus.
    """

    def __init__(
        self,
        event_bus: EventBus,
        config: Optional[PublisherConfig] = None,
    ) -> None:
        self._bus = event_bus
        self._config = config or PublisherConfig()

    async def publish(self, event: DomainEvent) -> Result[None, Exception]:
        if self._config.validate_against_taxonomy:
            entry = TAXONOMY.get(event.event_type)
            if entry is None and self._config.reject_unknown_types:
                return Result.err(
                    ValueError(
                        f"Unknown event type '{event.event_type}' not in taxonomy. "
                        "Register it via TAXONOMY.register() first."
                    )
                )
        return await self._bus.publish(event)

    async def publish_raw(
        self,
        event_type: str,
        source_system: SystemId,
        correlation_id: str,
        payload: Dict[str, Any],
        priority: Optional[EventPriority] = None,
    ) -> Result[None, Exception]:
        event = DomainEvent.create(
            event_type=event_type,
            source_system=source_system,
            correlation_id=correlation_id,
            payload=payload,
            priority=priority or self._config.default_priority,
        )
        return await self.publish(event)


# =============================================================================
# Typed Publisher — bound to a specific SystemId
# =============================================================================

class TypedPublisher:
    """
    System-scoped publisher. Automatically stamps events with the correct
    source_system and validates that the event type is declared for this system
    in the taxonomy.
    """

    def __init__(
        self,
        system_id: SystemId,
        event_bus: EventBus,
        config: Optional[PublisherConfig] = None,
    ) -> None:
        self._system_id = system_id
        self._publisher = EventPublisher(event_bus, config)
        self._config = config or PublisherConfig()

    async def emit(
        self,
        event_type: str,
        correlation_id: str,
        payload: Dict[str, Any],
        priority: Optional[EventPriority] = None,
    ) -> Result[None, Exception]:
        """Emit an event from this system."""
        if self._config.validate_against_taxonomy:
            entry = TAXONOMY.get(event_type)
            if entry and self._system_id.value not in entry.source_system_ids:
                return Result.err(
                    PermissionError(
                        f"System {self._system_id.value} is not an authorized source "
                        f"for event type '{event_type}'. "
                        f"Authorized sources: {entry.source_system_ids}"
                    )
                )
            if entry:
                missing = [
                    f for f in entry.required_payload_fields if f not in payload
                ]
                if missing:
                    return Result.err(
                        ValueError(
                            f"Event '{event_type}' missing required payload fields: {missing}"
                        )
                    )

        return await self._publisher.publish_raw(
            event_type=event_type,
            source_system=self._system_id,
            correlation_id=correlation_id,
            payload=payload,
            priority=priority,
        )

    @property
    def system_id(self) -> SystemId:
        return self._system_id
