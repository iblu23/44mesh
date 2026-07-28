"""runtime/event_mesh/obsidian_bridge.py
System 23 — Event Intelligence Mesh: Obsidian Second-Brain Bridge.

Subscribes to mesh events and maps them to obsidian-second-brain vault
commands, wiring the event-driven backbone into the 44-command vault for
capture / think / research / meta flows.

Phase 10 (P10) — Obsidian integration depth.

Architecture:

    Mesh Event ──► SubscriptionRegistry ──► ObsidianBridge.handle(event)
                                                  │
                                    EventToCommandMapper.map(event)
                                                  │
                                    ┌─────────────┴─────────────┐
                                    ▼                           ▼
                              VaultCommand               CaptureNote (inline)
                              (one of 44 commands)       (direct frontmatter)
                                    │                           │
                                    ▼                           ▼
                              vault/commands/              vault/Ideas/
                              <command>.md                  <note>.md

Event → Vault Flow mapping:

    EXECUTION events    → capture  (dev logs, work sessions)
    LIFECYCLE events    → meta     (system health, vault hygiene)
    VALIDATION events   → think    (decisions, reviews)
    SECURITY events     → meta     (compliance checks)
    PERFORMANCE events  → research (metrics analysis)
    CONTENT events      → research (SEO analysis, content optimization)
    DESIGN events       → think    (brand checks, UX polish, accessibility)
    ORCHESTRATION events → capture (orchestration sessions)
    TELEMETRY events    → meta     (metrics logging)
    AUDIT events        → meta     (audit trail)
    KERNEL events       → capture  (kernel execution logs)
    MESH events         → meta     (mesh health, subscriptions, DLQ)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

from runtime.event_mesh.taxonomy import EventCategory, TAXONOMY
from runtime.event_mesh.subscription import (
    EventSubscription,
    SubscriptionFilter,
    SubscriptionHandle,
    SubscriptionRegistry,
)


# =============================================================================
# Vault flow categories (maps to the 44-command vault's 4 flows)
# =============================================================================

class VaultFlow(str, Enum):
    """The 4 flows in the obsidian-second-brain vault."""
    CAPTURE = "capture"
    THINK = "think"
    RESEARCH = "research"
    META = "meta"


# =============================================================================
# Event category → vault flow mapping
# =============================================================================

CATEGORY_TO_FLOW: Dict[EventCategory, VaultFlow] = {
    EventCategory.EXECUTION: VaultFlow.CAPTURE,
    EventCategory.LIFECYCLE: VaultFlow.META,
    EventCategory.VALIDATION: VaultFlow.THINK,
    EventCategory.SECURITY: VaultFlow.META,
    EventCategory.PERFORMANCE: VaultFlow.RESEARCH,
    EventCategory.CONTENT: VaultFlow.RESEARCH,
    EventCategory.DESIGN: VaultFlow.THINK,
    EventCategory.ORCHESTRATION: VaultFlow.CAPTURE,
    EventCategory.TELEMETRY: VaultFlow.META,
    EventCategory.AUDIT: VaultFlow.META,
    EventCategory.KERNEL: VaultFlow.CAPTURE,
    EventCategory.MESH: VaultFlow.META,
    EventCategory.UNKNOWN: VaultFlow.META,
}


# =============================================================================
# Event type → vault command mapping (specific commands from the 44)
# =============================================================================

EVENT_TO_COMMAND: Dict[str, str] = {
    # Kernel execution → obsidian-log (dev session logging)
    "kernel.execution.requested": "obsidian-log",
    "kernel.execution.started": "obsidian-log",
    "kernel.execution.completed": "obsidian-log",
    "kernel.execution.failed": "obsidian-log",
    "kernel.execution.timed_out": "obsidian-log",
    "kernel.quota.violated": "obsidian-health",
    "kernel.policy.denied": "obsidian-health",
    "kernel.supervisor.abort": "obsidian-health",
    # Mesh events → obsidian-health (vault/mesh health)
    "mesh.subscription.created": "obsidian-health",
    "mesh.subscription.cancelled": "obsidian-health",
    "mesh.dlq.event_added": "obsidian-health",
    "mesh.replay.started": "obsidian-health",
    "mesh.replay.completed": "obsidian-health",
    # Tool/agent execution → obsidian-log
    "tool.action.started": "obsidian-log",
    "tool.action.completed": "obsidian-log",
    "tool.action.failed": "obsidian-log",
    "skill.registered": "obsidian-init",
    "skill.selected": "obsidian-capture",
    "agent.assigned": "obsidian-capture",
    "agent.completed": "obsidian-log",
    "agent.failed": "obsidian-log",
    # Validation → obsidian-decide / obsidian-review
    "validation.gate.passed": "obsidian-review",
    "validation.gate.failed": "obsidian-decide",
    # Security → obsidian-health
    "security.violation.detected": "obsidian-health",
    "compliance.check.completed": "obsidian-health",
    # Content/SEO → obsidian-synthesize / obsidian-review
    "seo.analysis.completed": "obsidian-synthesize",
    "content.optimized": "obsidian-review",
    # Design → obsidian-decide / obsidian-review
    "ux.polish.applied": "obsidian-review",
    "brand.check.completed": "obsidian-decide",
    "accessibility.audit.completed": "obsidian-review",
    # Orchestration → obsidian-log
    "orchestration.started": "obsidian-log",
    "orchestration.completed": "obsidian-log",
    "orchestration.failed": "obsidian-log",
    "completion.certified": "obsidian-review",
}


# =============================================================================
# Vault command result
# =============================================================================

@dataclass
class VaultCommand:
    """A vault command derived from a mesh event."""
    command: str          # e.g. "obsidian-log", "obsidian-capture"
    flow: VaultFlow       # capture / think / research / meta
    event_type: str       # source event type
    source_system: int    # source system ID
    correlation_id: str   # event correlation ID
    payload: Dict[str, Any] = field(default_factory=dict)
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


# =============================================================================
# Event → Command Mapper
# =============================================================================

class EventToCommandMapper:
    """Maps mesh events to obsidian-second-brain vault commands."""

    def __init__(
        self,
        category_to_flow: Optional[Dict[EventCategory, VaultFlow]] = None,
        event_to_command: Optional[Dict[str, str]] = None,
    ) -> None:
        self._category_to_flow = category_to_flow or CATEGORY_TO_FLOW
        self._event_to_command = event_to_command or EVENT_TO_COMMAND

    def map(
        self,
        event_type: str,
        source_system: int,
        correlation_id: str,
        payload: Dict[str, Any],
    ) -> Optional[VaultCommand]:
        """Map a mesh event to a vault command. Returns None if no mapping."""
        command = self._event_to_command.get(event_type)
        if not command:
            # Fall back to category-based flow (no specific command)
            entry = TAXONOMY.get(event_type)
            category = entry.category if entry else EventCategory.UNKNOWN
            flow = self._category_to_flow.get(category, VaultFlow.META)
            return VaultCommand(
                command=f"obsidian-{flow.value}",
                flow=flow,
                event_type=event_type,
                source_system=source_system,
                correlation_id=correlation_id,
                payload=payload,
            )
        entry = TAXONOMY.get(event_type)
        category = entry.category if entry else EventCategory.UNKNOWN
        flow = self._category_to_flow.get(category, VaultFlow.META)
        return VaultCommand(
            command=command,
            flow=flow,
            event_type=event_type,
            source_system=source_system,
            correlation_id=correlation_id,
            payload=payload,
        )

    def get_mapped_event_types(self) -> List[str]:
        """Return all event types that have a specific command mapping."""
        return list(self._event_to_command.keys())

    def get_mapped_commands(self) -> List[str]:
        """Return all unique vault commands in the mapping."""
        return sorted(set(self._event_to_command.values()))


# =============================================================================
# Obsidian Bridge — subscribes to mesh events and emits vault commands
# =============================================================================

class ObsidianBridge:
    """Wires mesh events into the obsidian-second-brain vault.

    Subscribes to the SubscriptionRegistry for all mesh events. When an
    event fires, the bridge maps it to a vault command and invokes the
    configured handler (which writes to the vault).

    The handler is a callable that receives a VaultCommand and returns
    None. In a real deployment, the handler reads the vault's
    ``_CLAUDE.md``, resolves the folder map, and writes the note. In
    test/probe mode, the handler just records the command.
    """

    def __init__(
        self,
        subscription_registry: SubscriptionRegistry,
        handler: Optional[Callable[[VaultCommand], None]] = None,
        mapper: Optional[EventToCommandMapper] = None,
    ) -> None:
        self._registry = subscription_registry
        self._handler = handler or self._default_handler
        self._mapper = mapper or EventToCommandMapper()
        self._handle: Optional[SubscriptionHandle] = None
        self._dispatched: List[VaultCommand] = []
        self._active = False

    async def start(self) -> SubscriptionHandle:
        """Subscribe to all mesh events (* pattern)."""
        if self._active:
            return self._handle  # already started
        self._active = True
        self._handle = await self._registry.subscribe(
            handler=self._on_event,
            event_type_pattern="*",
            subscriber_name="obsidian-bridge",
        )
        return self._handle

    def stop(self) -> None:
        """Unsubscribe from the mesh."""
        if self._handle:
            self._handle.cancel()
            self._handle = None
        self._active = False

    async def _on_event(self, event: Any) -> Any:
        """Handle a mesh event: map to vault command and dispatch."""
        command = self._mapper.map(
            event_type=event.event_type,
            source_system=event.source_system.value,
            correlation_id=event.correlation_id,
            payload=event.payload,
        )
        if command:
            self._dispatched.append(command)
            self._handler(command)
        from runtime.interfaces import Result
        return Result.ok(None)

    def _default_handler(self, command: VaultCommand) -> None:
        """Default handler: records the command (no vault writes)."""
        pass  # probe/test mode — commands are in self._dispatched

    def get_dispatched(self) -> List[VaultCommand]:
        """Return all vault commands dispatched so far (for inspection)."""
        return list(self._dispatched)

    def get_stats(self) -> Dict[str, Any]:
        """Return bridge statistics."""
        flow_counts: Dict[str, int] = {}
        command_counts: Dict[str, int] = {}
        for cmd in self._dispatched:
            flow_counts[cmd.flow.value] = flow_counts.get(cmd.flow.value, 0) + 1
            command_counts[cmd.command] = command_counts.get(cmd.command, 0) + 1
        return {
            "active": self._active,
            "total_dispatched": len(self._dispatched),
            "flow_distribution": flow_counts,
            "command_distribution": command_counts,
            "mapped_event_types": len(self._mapper.get_mapped_event_types()),
            "mapped_commands": len(self._mapper.get_mapped_commands()),
        }


# =============================================================================
# Standalone test helper (used by the probe)
# =============================================================================

def create_test_bridge() -> ObsidianBridge:
    """Create an ObsidianBridge with a no-op handler for probe testing.

    The probe uses this to verify the bridge subscribes, maps events
    correctly, and records dispatched commands — without writing to
    a real vault.
    """
    registry = SubscriptionRegistry()
    bridge = ObsidianBridge(registry)
    return bridge


__all__ = [
    "VaultFlow",
    "VaultCommand",
    "EventToCommandMapper",
    "ObsidianBridge",
    "CATEGORY_TO_FLOW",
    "EVENT_TO_COMMAND",
    "create_test_bridge",
]
