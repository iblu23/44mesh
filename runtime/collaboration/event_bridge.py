"""
runtime/collaboration/event_bridge.py
Bi-directional bridge between Blackboard slot changes and EventMesh events.

Blackboard write → DomainEvent published to EventMesh
EventMesh event → Blackboard slot update (for subscribed event types)
"""

from __future__ import annotations

from typing import Any, Optional

from runtime.collaboration.blackboard import Blackboard, SlotChange
from runtime.interfaces import DomainEvent, EventPriority, Result, SystemId


class EventBridge:
    """
    Bridges Blackboard slot changes to EventMesh events and vice versa.

    Blackboard write → DomainEvent published to EventMesh
    EventMesh event → Blackboard slot update (for subscribed event types)
    """

    def __init__(
        self,
        blackboard: Blackboard,
        event_router: Any,
        publisher: Any,
    ) -> None:
        self._blackboard = blackboard
        self._router = event_router
        self._publisher = publisher
        self._connected = False

    async def on_slot_change(self, change: SlotChange) -> None:
        """Convert slot change to DomainEvent and publish."""
        event = DomainEvent.create(
            event_type=f"blackboard.{change.slot_id}.changed",
            source_system=SystemId.SUB_AGENT_ORCHESTRATION_ENGINE,
            correlation_id=change.changed_by,
            payload={
                "slot_id": change.slot_id,
                "key": change.key,
                "old_value": change.old_value,
                "new_value": change.new_value,
                "version": change.version,
                "agent_id": change.changed_by,
            },
            priority=EventPriority.NORMAL,
        )
        if hasattr(self._publisher, "publish"):
            await self._publisher.publish(event)
        elif hasattr(self._publisher, "_publisher"):
            await self._publisher._publisher.publish(event)

    async def on_event(self, event: DomainEvent) -> Result[None, Exception]:
        """Convert incoming EventMesh event to Blackboard slot update."""
        if event.event_type.startswith("blackboard."):
            parts = event.event_type.split(".")
            if len(parts) >= 3:
                slot_id = parts[1]
                payload = event.payload
                self._blackboard.write(
                    slot_id=slot_id,
                    key=payload.get("key", ""),
                    value=payload.get("new_value"),
                    agent_id=payload.get("agent_id", "event_bridge"),
                )
        return Result.ok(None)

    def connect(self) -> None:
        """Register the bridge as a watcher on all canonical slots."""
        if self._connected:
            return

        for slot_id in self._blackboard.CANONICAL_SLOTS:
            self._blackboard.watch(
                slot_id=slot_id,
                key_pattern="*",
                agent_id="event_bridge",
                callback=self._change_handler,
            )

        self._connected = True

    def disconnect(self) -> None:
        """Unregister the bridge from all slots."""
        self._connected = False

    def _change_handler(self, change: SlotChange) -> None:
        """Synchronous handler that queues async publish."""
        import asyncio

        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                asyncio.ensure_future(self.on_slot_change(change))
            else:
                loop.run_until_complete(self.on_slot_change(change))
        except RuntimeError:
            asyncio.run(self.on_slot_change(change))
