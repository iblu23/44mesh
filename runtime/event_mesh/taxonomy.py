"""
runtime/event_mesh/taxonomy.py
System 23 — Event Intelligence Mesh: Event Taxonomy.

Defines the canonical event type registry for all 23 systems.
Every event type in the Mesh MUST have a TaxonomyEntry.
Unregistered event types are allowed but flagged as UNKNOWN.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional


# =============================================================================
# Event Categories
# =============================================================================

class EventCategory(str, Enum):
    """Top-level event category groupings."""

    EXECUTION = "execution"       # Tool/process execution lifecycle
    LIFECYCLE = "lifecycle"       # System/agent lifecycle events
    VALIDATION = "validation"     # Validation gate events
    SECURITY = "security"         # Security and compliance events
    PERFORMANCE = "performance"   # Performance and resource events
    CONTENT = "content"           # Content and SEO events
    DESIGN = "design"             # Brand, UX, accessibility events
    ORCHESTRATION = "orchestration"  # Cross-system coordination
    TELEMETRY = "telemetry"       # Metrics and observability
    AUDIT = "audit"               # Audit trail events
    KERNEL = "kernel"             # System 22 kernel events
    MESH = "mesh"                 # System 23 mesh events
    UNKNOWN = "unknown"           # Unregistered types


# =============================================================================
# Taxonomy Entry
# =============================================================================

@dataclass(frozen=True)
class TaxonomyEntry:
    """Canonical definition of an event type."""

    event_type: str
    category: EventCategory
    source_system_ids: List[int]
    description: str
    version: str = "1.0"
    deprecated: bool = False
    superseded_by: Optional[str] = None
    required_payload_fields: List[str] = field(default_factory=list)
    optional_payload_fields: List[str] = field(default_factory=list)


# =============================================================================
# Event Taxonomy Registry
# =============================================================================

class EventTaxonomy:
    """
    Canonical registry of all event types in the 23-System Mesh.
    Immutable after construction. Used by router, publisher, and observability.
    """

    def __init__(self) -> None:
        self._entries: Dict[str, TaxonomyEntry] = {}
        self._by_category: Dict[EventCategory, List[TaxonomyEntry]] = {}
        self._install_canonical_types()

    def register(self, entry: TaxonomyEntry) -> None:
        self._entries[entry.event_type] = entry
        self._by_category.setdefault(entry.category, []).append(entry)

    def get(self, event_type: str) -> Optional[TaxonomyEntry]:
        return self._entries.get(event_type)

    def get_by_category(self, category: EventCategory) -> List[TaxonomyEntry]:
        return list(self._by_category.get(category, []))

    def all_types(self) -> List[str]:
        return list(self._entries.keys())

    def is_known(self, event_type: str) -> bool:
        return event_type in self._entries

    def _install_canonical_types(self) -> None:
        canonical: List[TaxonomyEntry] = [
            # ── Kernel (System 22) ──────────────────────────────────────────
            TaxonomyEntry(
                event_type="kernel.execution.requested",
                category=EventCategory.KERNEL,
                source_system_ids=[22],
                description="Execution request submitted to Runtime Kernel",
                required_payload_fields=["execution_id", "tool_name", "agent_id", "system_id"],
            ),
            TaxonomyEntry(
                event_type="kernel.execution.started",
                category=EventCategory.KERNEL,
                source_system_ids=[22],
                description="Execution transitioned to RUNNING state",
                required_payload_fields=["execution_id", "tool_name"],
            ),
            TaxonomyEntry(
                event_type="kernel.execution.completed",
                category=EventCategory.KERNEL,
                source_system_ids=[22],
                description="Execution completed successfully",
                required_payload_fields=["execution_id", "tool_name", "duration_ms"],
            ),
            TaxonomyEntry(
                event_type="kernel.execution.failed",
                category=EventCategory.KERNEL,
                source_system_ids=[22],
                description="Execution failed",
                required_payload_fields=["execution_id", "tool_name", "error_code"],
            ),
            TaxonomyEntry(
                event_type="kernel.execution.timed_out",
                category=EventCategory.KERNEL,
                source_system_ids=[22],
                description="Execution exceeded timeout",
                required_payload_fields=["execution_id", "tool_name", "timeout_seconds"],
            ),
            TaxonomyEntry(
                event_type="kernel.quota.violated",
                category=EventCategory.KERNEL,
                source_system_ids=[22],
                description="Resource quota violation detected",
                required_payload_fields=["quota_key", "dimension", "current", "limit"],
            ),
            TaxonomyEntry(
                event_type="kernel.policy.denied",
                category=EventCategory.KERNEL,
                source_system_ids=[22],
                description="Tool execution denied by policy",
                required_payload_fields=["tool_name", "agent_id", "rule_id"],
            ),
            TaxonomyEntry(
                event_type="kernel.supervisor.abort",
                category=EventCategory.KERNEL,
                source_system_ids=[22],
                description="Supervisor aborted stalled execution",
                required_payload_fields=["execution_id", "reason"],
            ),
            # ── Event Mesh (System 23) ───────────────────────────────────────
            TaxonomyEntry(
                event_type="mesh.subscription.created",
                category=EventCategory.MESH,
                source_system_ids=[23],
                description="New event subscription registered",
                required_payload_fields=["subscription_id", "event_type_pattern"],
            ),
            TaxonomyEntry(
                event_type="mesh.subscription.cancelled",
                category=EventCategory.MESH,
                source_system_ids=[23],
                description="Event subscription cancelled",
                required_payload_fields=["subscription_id"],
            ),
            TaxonomyEntry(
                event_type="mesh.dlq.event_added",
                category=EventCategory.MESH,
                source_system_ids=[23],
                description="Event moved to dead-letter queue",
                required_payload_fields=["original_event_id", "reason"],
            ),
            TaxonomyEntry(
                event_type="mesh.replay.started",
                category=EventCategory.MESH,
                source_system_ids=[23],
                description="Event replay session started",
                required_payload_fields=["replay_id", "cursor_position"],
            ),
            TaxonomyEntry(
                event_type="mesh.replay.completed",
                category=EventCategory.MESH,
                source_system_ids=[23],
                description="Event replay session completed",
                required_payload_fields=["replay_id", "events_replayed"],
            ),
            # ── Tool Action (System 1) ───────────────────────────────────────
            TaxonomyEntry(
                event_type="tool.action.started",
                category=EventCategory.EXECUTION,
                source_system_ids=[1],
                description="Tool action begun",
                required_payload_fields=["tool_name", "correlation_id"],
            ),
            TaxonomyEntry(
                event_type="tool.action.completed",
                category=EventCategory.EXECUTION,
                source_system_ids=[1],
                description="Tool action completed",
                required_payload_fields=["tool_name", "correlation_id", "duration_ms"],
            ),
            TaxonomyEntry(
                event_type="tool.action.failed",
                category=EventCategory.EXECUTION,
                source_system_ids=[1],
                description="Tool action failed",
                required_payload_fields=["tool_name", "correlation_id", "error_message"],
            ),
            # ── Skill (System 2) ─────────────────────────────────────────────
            TaxonomyEntry(
                event_type="skill.registered",
                category=EventCategory.LIFECYCLE,
                source_system_ids=[2],
                description="Skill registered in registry",
                required_payload_fields=["skill_id"],
            ),
            TaxonomyEntry(
                event_type="skill.selected",
                category=EventCategory.EXECUTION,
                source_system_ids=[2],
                description="Skill selected for intent",
                required_payload_fields=["skill_id", "intent", "confidence_score"],
            ),
            # ── Agent (System 3) ─────────────────────────────────────────────
            TaxonomyEntry(
                event_type="agent.assigned",
                category=EventCategory.LIFECYCLE,
                source_system_ids=[3],
                description="Agent assigned to task",
                required_payload_fields=["agent_id", "task_id"],
            ),
            TaxonomyEntry(
                event_type="agent.completed",
                category=EventCategory.LIFECYCLE,
                source_system_ids=[3],
                description="Agent completed task",
                required_payload_fields=["agent_id", "task_id"],
            ),
            TaxonomyEntry(
                event_type="agent.failed",
                category=EventCategory.LIFECYCLE,
                source_system_ids=[3],
                description="Agent task failed",
                required_payload_fields=["agent_id", "task_id", "error_message"],
            ),
            # ── Validation (System 5) ────────────────────────────────────────
            TaxonomyEntry(
                event_type="validation.gate.passed",
                category=EventCategory.VALIDATION,
                source_system_ids=[5],
                description="Validation gate passed",
                required_payload_fields=["gate_id", "validated_artifact"],
            ),
            TaxonomyEntry(
                event_type="validation.gate.failed",
                category=EventCategory.VALIDATION,
                source_system_ids=[5],
                description="Validation gate failed",
                required_payload_fields=["gate_id", "failure_reason", "violations"],
            ),
            # ── Security (System 8) ──────────────────────────────────────────
            TaxonomyEntry(
                event_type="security.violation.detected",
                category=EventCategory.SECURITY,
                source_system_ids=[8],
                description="Security policy violation detected",
                required_payload_fields=["violation_type", "severity"],
            ),
            TaxonomyEntry(
                event_type="compliance.check.completed",
                category=EventCategory.SECURITY,
                source_system_ids=[8],
                description="Compliance check completed",
                required_payload_fields=["check_type", "passed"],
            ),
            # ── SEO (System 9) ───────────────────────────────────────────────
            TaxonomyEntry(
                event_type="seo.analysis.completed",
                category=EventCategory.CONTENT,
                source_system_ids=[9],
                description="SEO analysis completed",
                required_payload_fields=["page_id", "seo_score"],
            ),
            TaxonomyEntry(
                event_type="content.optimized",
                category=EventCategory.CONTENT,
                source_system_ids=[9, 13],
                description="Content optimized",
                required_payload_fields=["page_id"],
            ),
            # ── Brand / UX / Accessibility (Systems 11, 16, 17) ─────────────
            TaxonomyEntry(
                event_type="ux.polish.applied",
                category=EventCategory.DESIGN,
                source_system_ids=[11],
                description="UX polish applied",
                required_payload_fields=["component_id"],
            ),
            TaxonomyEntry(
                event_type="brand.check.completed",
                category=EventCategory.DESIGN,
                source_system_ids=[16],
                description="Brand check completed",
                required_payload_fields=["check_type", "passed"],
            ),
            TaxonomyEntry(
                event_type="accessibility.audit.completed",
                category=EventCategory.DESIGN,
                source_system_ids=[17],
                description="Accessibility audit completed",
                required_payload_fields=["audit_scope", "violations_count"],
            ),
            # ── Orchestrator (System 21) ─────────────────────────────────────
            TaxonomyEntry(
                event_type="orchestration.started",
                category=EventCategory.ORCHESTRATION,
                source_system_ids=[21],
                description="Orchestration session started",
                required_payload_fields=["task_id"],
            ),
            TaxonomyEntry(
                event_type="orchestration.completed",
                category=EventCategory.ORCHESTRATION,
                source_system_ids=[21],
                description="Orchestration session completed",
                required_payload_fields=["task_id", "systems_invoked", "final_status"],
            ),
            TaxonomyEntry(
                event_type="orchestration.failed",
                category=EventCategory.ORCHESTRATION,
                source_system_ids=[21],
                description="Orchestration session failed",
                required_payload_fields=["task_id", "failure_reason"],
            ),
            TaxonomyEntry(
                event_type="completion.certified",
                category=EventCategory.ORCHESTRATION,
                source_system_ids=[21],
                description="Task completion certified by orchestrator",
                required_payload_fields=["task_id", "certification_hash"],
            ),
        ]
        for entry in canonical:
            self.register(entry)


# Singleton instance for module-level access
TAXONOMY = EventTaxonomy()
