"""
runtime/events.py
Event definitions and event bus implementation for the 31-System Mesh.

Implements an async event-driven architecture for decoupled communication
between subsystems while maintaining strict cluster boundaries.
"""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Set

from runtime.interfaces import (
    Cluster,
    DomainEvent,
    EventBus,
    EventHandler,
    EventPriority,
    Result,
    SystemId,
)


# =============================================================================
# Canonical Event Types
# =============================================================================

class SystemEventTypes:
    """Canonical event type constants organized by cluster."""

    # Cognitive Cluster Events
    TOOL_ACTION_STARTED = "tool.action.started"
    TOOL_ACTION_COMPLETED = "tool.action.completed"
    TOOL_ACTION_FAILED = "tool.action.failed"
    SKILL_REGISTERED = "skill.registered"
    SKILL_SELECTED = "skill.selected"
    AGENT_ASSIGNED = "agent.assigned"
    AGENT_COMPLETED = "agent.completed"
    AGENT_FAILED = "agent.failed"
    PROMPT_TEMPLATE_RENDERED = "prompt.template.rendered"

    # Infrastructure Cluster Events
    OPERATION_LOGGED = "operation.logged"
    VALIDATION_GATE_PASSED = "validation.gate.passed"
    VALIDATION_GATE_FAILED = "validation.gate.failed"
    SECURITY_VIOLATION_DETECTED = "security.violation.detected"
    COMPLIANCE_CHECK_COMPLETED = "compliance.check.completed"

    # Growth Cluster Events
    SEO_ANALYSIS_COMPLETED = "seo.analysis.completed"
    CONTENT_OPTIMIZED = "content.optimized"
    STRUCTURED_DATA_GENERATED = "structured.data.generated"
    INTERNAL_LINK_UPDATED = "internal.link.updated"

    # Polish Cluster Events
    UX_POLISH_APPLIED = "ux.polish.applied"
    BRAND_CHECK_COMPLETED = "brand.check.completed"
    ACCESSIBILITY_AUDIT_COMPLETED = "accessibility.audit.completed"
    CONTRAST_VIOLATION_FOUND = "contrast.violation.found"

    # Orchestrator Events
    ORCHESTRATION_STARTED = "orchestration.started"
    ORCHESTRATION_COMPLETED = "orchestration.completed"
    ORCHESTRATION_FAILED = "orchestration.failed"
    COMPLETION_CERTIFIED = "completion.certified"


# =============================================================================
# Event Schemas
# =============================================================================

@dataclass(frozen=True)
class EventSchema:
    """Schema definition for event validation."""

    event_type: str
    source_cluster: Cluster
    required_fields: List[str] = field(default_factory=list)
    optional_fields: List[str] = field(default_factory=list)
    description: str = ""


# Canonical event schemas
EVENT_SCHEMAS: List[EventSchema] = [
    # Tool Action Events
    EventSchema(
        event_type=SystemEventTypes.TOOL_ACTION_STARTED,
        source_cluster=Cluster.COGNITIVE,
        required_fields=["tool_name", "correlation_id"],
        optional_fields=["input_summary", "agent_id"],
        description="Emitted when a tool action begins execution",
    ),
    EventSchema(
        event_type=SystemEventTypes.TOOL_ACTION_COMPLETED,
        source_cluster=Cluster.COGNITIVE,
        required_fields=["tool_name", "correlation_id", "duration_ms"],
        optional_fields=["output_summary", "agent_id"],
        description="Emitted when a tool action completes successfully",
    ),
    EventSchema(
        event_type=SystemEventTypes.TOOL_ACTION_FAILED,
        source_cluster=Cluster.COGNITIVE,
        required_fields=["tool_name", "correlation_id", "error_message"],
        optional_fields=["error_code", "retry_count", "agent_id"],
        description="Emitted when a tool action fails",
    ),
    # Skill Events
    EventSchema(
        event_type=SystemEventTypes.SKILL_SELECTED,
        source_cluster=Cluster.COGNITIVE,
        required_fields=["skill_id", "intent", "confidence_score"],
        optional_fields=["alternative_skills", "embedding_match"],
        description="Emitted when a skill is selected for an intent",
    ),
    # Validation Events
    EventSchema(
        event_type=SystemEventTypes.VALIDATION_GATE_PASSED,
        source_cluster=Cluster.INFRASTRUCTURE,
        required_fields=["gate_id", "validated_artifact"],
        optional_fields=["validation_duration_ms", "checks_passed"],
        description="Emitted when a validation gate passes",
    ),
    EventSchema(
        event_type=SystemEventTypes.VALIDATION_GATE_FAILED,
        source_cluster=Cluster.INFRASTRUCTURE,
        required_fields=["gate_id", "failure_reason", "violations"],
        optional_fields=["remediation_suggestions"],
        description="Emitted when a validation gate fails",
    ),
    # SEO Events
    EventSchema(
        event_type=SystemEventTypes.SEO_ANALYSIS_COMPLETED,
        source_cluster=Cluster.GROWTH,
        required_fields=["page_id", "seo_score"],
        optional_fields=["recommendations", "keyword_density"],
        description="Emitted when SEO analysis completes",
    ),
    # Brand Events
    EventSchema(
        event_type=SystemEventTypes.BRAND_CHECK_COMPLETED,
        source_cluster=Cluster.POLISH,
        required_fields=["check_type", "passed"],
        optional_fields=["violations", "checked_files"],
        description="Emitted when brand consistency check completes",
    ),
    # Orchestrator Events
    EventSchema(
        event_type=SystemEventTypes.ORCHESTRATION_COMPLETED,
        source_cluster=Cluster.ORCHESTRATOR,
        required_fields=["task_id", "systems_invoked", "final_status"],
        optional_fields=["diagnostics", "timing_breakdown"],
        description="Emitted when orchestration completes",
    ),
    EventSchema(
        event_type=SystemEventTypes.COMPLETION_CERTIFIED,
        source_cluster=Cluster.ORCHESTRATOR,
        required_fields=["task_id", "certification_hash"],
        optional_fields=["systems_validated", "certified_at"],
        description="Emitted when task completion is certified",
    ),
]

EVENT_SCHEMA_MAP: Dict[str, EventSchema] = {s.event_type: s for s in EVENT_SCHEMAS}


# =============================================================================
# Event Bus Implementation
# =============================================================================

class AsyncEventBus(EventBus):
    """Async event bus implementation with priority queues."""

    def __init__(self) -> None:
        self._handlers: Dict[str, Set[EventHandler]] = {}
        self._queue: asyncio.PriorityQueue = asyncio.PriorityQueue()
        self._running = False
        self._task: Optional[asyncio.Task] = None
        self._lock = asyncio.Lock()

    async def publish(self, event: DomainEvent) -> Result[None, Exception]:
        """Publish an event to the bus."""
        try:
            # Priority queue stores tuples of (priority, event)
            # Lower priority value = higher priority
            await self._queue.put((event.priority.value, event))
            return Result.ok(None)
        except Exception as e:
            return Result.err(e)

    def subscribe(
        self, event_type: str, handler: EventHandler
    ) -> Result[None, Exception]:
        """Subscribe a handler to an event type."""
        try:
            if event_type not in self._handlers:
                self._handlers[event_type] = set()
            self._handlers[event_type].add(handler)
            return Result.ok(None)
        except Exception as e:
            return Result.err(e)

    def unsubscribe(self, event_type: str, handler: EventHandler) -> Result[None, Exception]:
        """Unsubscribe a handler from an event type."""
        try:
            if event_type in self._handlers:
                self._handlers[event_type].discard(handler)
            return Result.ok(None)
        except Exception as e:
            return Result.err(e)

    async def start(self) -> None:
        """Start the event processing loop."""
        self._running = True
        self._task = asyncio.create_task(self._process_loop())

    async def stop(self) -> None:
        """Stop the event processing loop."""
        self._running = False
        if self._task:
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass

    async def _process_loop(self) -> None:
        """Main event processing loop."""
        while self._running:
            try:
                # Get event with timeout to allow checking _running
                priority, event = await asyncio.wait_for(
                    self._queue.get(), timeout=0.1
                )
                await self._dispatch(event)
            except asyncio.TimeoutError:
                continue
            except asyncio.CancelledError:
                break
            except Exception:
                # Log and continue - don't let one bad event stop the bus
                continue

    async def _dispatch(self, event: DomainEvent) -> None:
        """Dispatch an event to all subscribed handlers."""
        handlers = self._handlers.get(event.event_type, set())

        # Also dispatch to wildcard handlers
        handlers = handlers | self._handlers.get("*", set())

        if not handlers:
            return

        # Execute handlers concurrently
        results = await asyncio.gather(
            *[self._safe_handle(handler, event) for handler in handlers],
            return_exceptions=True,
        )

        # Log any handler failures
        for handler, result in zip(handlers, results):
            if isinstance(result, Exception):
                # Handler failed - could log this
                pass

    async def _safe_handle(
        self, handler: EventHandler, event: DomainEvent
    ) -> Result[None, Exception]:
        """Safely execute a handler with error isolation."""
        try:
            return await handler.handle(event)
        except Exception as e:
            return Result.err(e)


class ClusterIsolatedEventBus(EventBus):
    """Event bus that enforces cluster boundaries.

    Events can only flow:
    - Within the same cluster
    - From Cognitive -> Infrastructure (but not reverse)
    - From Infrastructure -> Growth/Polish (but not reverse)
    - From any cluster -> Orchestrator
    """

    ALLOWED_CROSS_CLUSTER: Dict[Cluster, Set[Cluster]] = {
        Cluster.COGNITIVE: {Cluster.INFRASTRUCTURE},
        Cluster.INFRASTRUCTURE: {Cluster.GROWTH, Cluster.POLISH},
        Cluster.GROWTH: {Cluster.ORCHESTRATOR},
        Cluster.POLISH: {Cluster.ORCHESTRATOR},
        Cluster.ORCHESTRATOR: set(),  # Orchestrator only receives
    }

    def __init__(self, inner_bus: EventBus) -> None:
        self._inner = inner_bus
        self._handler_clusters: Dict[str, Set[Cluster]] = {}
        self._violation_count = 0

    async def publish(self, event: DomainEvent) -> Result[None, Exception]:
        """Publish event after checking cluster boundary for each destination cluster."""
        destination_clusters = self._handler_clusters.get(event.event_type, set())
        destination_clusters = destination_clusters | self._handler_clusters.get("*", set())

        for dest_cluster in destination_clusters:
            if not self._is_allowed(event.source_cluster, dest_cluster):
                self._violation_count += 1
                return Result.err(
                    PermissionError(
                        f"Cross-cluster event from {event.source_cluster.value} "
                        f"to {dest_cluster.value} violates mesh boundaries"
                    )
                )

        return await self._inner.publish(event)

    def subscribe(
        self, event_type: str, handler: EventHandler, cluster: Optional[Cluster] = None
    ) -> Result[None, Exception]:
        """Subscribe handler to inner bus, recording its cluster for boundary checks."""
        if cluster is not None:
            if event_type not in self._handler_clusters:
                self._handler_clusters[event_type] = set()
            self._handler_clusters[event_type].add(cluster)
        return self._inner.subscribe(event_type, handler)

    async def reload(self) -> Result[None, Exception]:
        """Reload configuration."""
        return Result.ok(None)

    def _is_allowed(self, source: Cluster, target: Cluster) -> bool:
        """Check if cross-cluster communication is allowed."""
        if source == target:
            return True
        return target in self.ALLOWED_CROSS_CLUSTER.get(source, set())

    def get_violation_count(self) -> int:
        """Get count of boundary violations detected."""
        return self._violation_count


# =============================================================================
# Event Builders
# =============================================================================

def create_tool_event(
    event_type: str,
    tool_name: str,
    correlation_id: str,
    **kwargs: Any,
) -> DomainEvent:
    """Create a tool-related event."""
    payload = {"tool_name": tool_name, **kwargs}
    return DomainEvent.create(
        event_type=event_type,
        source_system=SystemId.SECURE_TOOL_ACTION_WRAPPING,
        correlation_id=correlation_id,
        payload=payload,
    )


def create_validation_event(
    gate_id: str,
    passed: bool,
    correlation_id: str,
    **kwargs: Any,
) -> DomainEvent:
    """Create a validation-related event."""
    event_type = (
        SystemEventTypes.VALIDATION_GATE_PASSED
        if passed
        else SystemEventTypes.VALIDATION_GATE_FAILED
    )
    payload = {"gate_id": gate_id, "passed": passed, **kwargs}

    if not passed:
        payload["failure_reason"] = kwargs.get("failure_reason", "Unknown")
        payload["violations"] = kwargs.get("violations", [])

    return DomainEvent.create(
        event_type=event_type,
        source_system=SystemId.VALIDATION_PIPELINE,
        correlation_id=correlation_id,
        payload=payload,
    )


def create_orchestration_event(
    event_type: str,
    task_id: str,
    correlation_id: str,
    **kwargs: Any,
) -> DomainEvent:
    """Create an orchestrator-related event."""
    payload = {"task_id": task_id, **kwargs}

    # Set priority based on event type
    priority = EventPriority.NORMAL
    if event_type == SystemEventTypes.ORCHESTRATION_FAILED:
        priority = EventPriority.HIGH
    elif event_type == SystemEventTypes.COMPLETION_CERTIFIED:
        priority = EventPriority.CRITICAL

    return DomainEvent.create(
        event_type=event_type,
        source_system=SystemId.FINAL_POLISH_ORCHESTRATOR,
        correlation_id=correlation_id,
        payload=payload,
        priority=priority,
    )


# =============================================================================
# Event Validation
# =============================================================================

class EventValidator:
    """Validates events against canonical schemas."""

    def validate(self, event: DomainEvent) -> Result[None, List[str]]:
        """Validate an event against its schema.

        Returns Ok(None) if valid, Err(list of validation errors) otherwise.
        """
        schema = EVENT_SCHEMA_MAP.get(event.event_type)
        if schema is None:
            logging.getLogger(__name__).warning(
                "Unknown event type %r from %s (source_cluster=%s) — "
                "no schema registered; event allowed but unvalidated.",
                event.event_type,
                event.source_system,
                event.source_cluster.value,
            )
            return Result.ok(None)

        errors: List[str] = []

        # Check source cluster
        if event.source_cluster != schema.source_cluster:
            errors.append(
                f"Source cluster mismatch: expected {schema.source_cluster.value}, "
                f"got {event.source_cluster.value}"
            )

        # Check required fields
        for field in schema.required_fields:
            if field not in event.payload:
                errors.append(f"Missing required field: {field}")

        return Result.ok(None) if not errors else Result.err(errors)
