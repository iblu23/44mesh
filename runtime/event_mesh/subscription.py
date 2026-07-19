"""
runtime/event_mesh/subscription.py
System 23 — Event Intelligence Mesh: Subscriptions.

Supports pattern-based, filtered subscriptions.
Subscriptions are registered in a SubscriptionRegistry and matched per-event
in O(n) where n is the number of active subscriptions for a given event type.
"""

from __future__ import annotations

import asyncio
import re
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Coroutine, Dict, List, Optional, Set

from runtime.interfaces import DomainEvent, EventPriority, Result


# =============================================================================
# Subscription Filter
# =============================================================================

@dataclass
class SubscriptionFilter:
    """Predicate-based filter applied to events before handler dispatch."""

    event_type_pattern: str = "*"
    source_system_ids: Optional[Set[int]] = None
    source_clusters: Optional[Set[str]] = None
    min_priority: EventPriority = EventPriority.BACKGROUND
    payload_predicate: Optional[Callable[[Dict[str, Any]], bool]] = None

    def matches(self, event: DomainEvent) -> bool:
        if self.event_type_pattern != "*":
            if not re.fullmatch(
                self.event_type_pattern.replace(".", r"\.").replace("*", ".*"),
                event.event_type,
            ):
                return False
        if self.source_system_ids and event.source_system.value not in self.source_system_ids:
            return False
        if self.source_clusters and event.source_cluster.value not in self.source_clusters:
            return False
        if event.priority.value > self.min_priority.value:
            return False
        if self.payload_predicate and not self.payload_predicate(event.payload):
            return False
        return True


# =============================================================================
# Subscription Handle
# =============================================================================

AsyncHandler = Callable[[DomainEvent], Coroutine[Any, Any, Result[None, Exception]]]


@dataclass
class SubscriptionHandle:
    """Opaque handle returned on subscription. Used to cancel."""
    subscription_id: str
    event_type_pattern: str
    _registry: "SubscriptionRegistry"

    def cancel(self) -> None:
        self._registry.cancel(self.subscription_id)


# =============================================================================
# Event Subscription
# =============================================================================

@dataclass
class EventSubscription:
    subscription_id: str
    filter: SubscriptionFilter
    handler: AsyncHandler
    subscriber_name: str = ""
    active: bool = True
    invocation_count: int = 0
    error_count: int = 0
    subscriber_id: str = field(default_factory=lambda: str(uuid.uuid4()))


# =============================================================================
# Subscription Registry
# =============================================================================

class SubscriptionRegistry:
    """
    Stores and matches event subscriptions.
    Thread-safe via asyncio.Lock.
    """

    def __init__(self) -> None:
        self._subscriptions: Dict[str, EventSubscription] = {}
        self._lock = asyncio.Lock()

    async def subscribe(
        self,
        handler: AsyncHandler,
        event_type_pattern: str = "*",
        source_system_ids: Optional[Set[int]] = None,
        source_clusters: Optional[Set[str]] = None,
        min_priority: EventPriority = EventPriority.BACKGROUND,
        payload_predicate: Optional[Callable[[Dict[str, Any]], bool]] = None,
        subscriber_name: str = "",
    ) -> SubscriptionHandle:
        sub_id = str(uuid.uuid4())
        sub = EventSubscription(
            subscription_id=sub_id,
            filter=SubscriptionFilter(
                event_type_pattern=event_type_pattern,
                source_system_ids=source_system_ids,
                source_clusters=source_clusters,
                min_priority=min_priority,
                payload_predicate=payload_predicate,
            ),
            handler=handler,
            subscriber_name=subscriber_name,
        )
        async with self._lock:
            self._subscriptions[sub_id] = sub
        return SubscriptionHandle(
            subscription_id=sub_id,
            event_type_pattern=event_type_pattern,
            _registry=self,
        )

    def cancel(self, subscription_id: str) -> None:
        sub = self._subscriptions.get(subscription_id)
        if sub:
            sub.active = False

    async def dispatch(self, event: DomainEvent) -> List[Result[None, Exception]]:
        """Dispatch an event to all matching, active subscriptions."""
        async with self._lock:
            candidates = [s for s in self._subscriptions.values() if s.active]

        matching = [s for s in candidates if s.filter.matches(event)]
        if not matching:
            return []

        results = await asyncio.gather(
            *[self._safe_invoke(sub, event) for sub in matching],
            return_exceptions=False,
        )
        return list(results)

    async def _safe_invoke(
        self, sub: EventSubscription, event: DomainEvent
    ) -> Result[None, Exception]:
        try:
            result = await sub.handler(event)
            sub.invocation_count += 1
            return result
        except Exception as exc:
            sub.error_count += 1
            return Result.err(exc)

    def get_active_count(self) -> int:
        return sum(1 for s in self._subscriptions.values() if s.active)

    def get_all(self) -> List[EventSubscription]:
        return list(self._subscriptions.values())

    def get_subscriptions_for_event(self, event: DomainEvent) -> List[EventSubscription]:
        """Get all active subscriptions matching the given event."""
        candidates = [s for s in self._subscriptions.values() if s.active]
        matching = [s for s in candidates if s.filter.matches(event)]
        return matching

    def get_subscriptions_for_event(self, event: DomainEvent) -> List[EventSubscription]:
        """Get all active subscriptions that match the given event (synchronous)."""
        candidates = [s for s in self._subscriptions.values() if s.active]
        return [s for s in candidates if s.filter.matches(event)]
