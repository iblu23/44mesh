"""
runtime/workflow/registry.py
System 28 — Durable Workflow Engine: Workflow Registry.

Stores and versions workflow definitions. Supports registration,
lookup, and deprecation of workflow templates.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, List, Optional

from runtime.workflow.model import WorkflowDefinition


@dataclass
class RegistryEntry:
    workflow_id: str
    name: str
    version: int
    definition: WorkflowDefinition
    registered_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    deprecated: bool = False


class WorkflowRegistry:
    """Versioned workflow definition registry."""

    def __init__(self) -> None:
        self._entries: Dict[str, RegistryEntry] = {}
        self._by_name: Dict[str, List[str]] = {}

    def register(self, definition: WorkflowDefinition) -> str:
        entry = RegistryEntry(
            workflow_id=definition.workflow_id,
            name=definition.name,
            version=definition.version,
            definition=definition,
        )
        self._entries[definition.workflow_id] = entry
        self._by_name.setdefault(definition.name, []).append(definition.workflow_id)
        return definition.workflow_id

    def get(self, workflow_id: str) -> Optional[WorkflowDefinition]:
        entry = self._entries.get(workflow_id)
        return entry.definition if entry else None

    def get_by_name(self, name: str) -> List[WorkflowDefinition]:
        ids = self._by_name.get(name, [])
        defs = []
        for wid in ids:
            entry = self._entries.get(wid)
            if entry and not entry.deprecated:
                defs.append(entry.definition)
        return defs

    def get_latest_by_name(self, name: str) -> Optional[WorkflowDefinition]:
        defs = self.get_by_name(name)
        if not defs:
            return None
        return max(defs, key=lambda d: d.version)

    def deprecate(self, workflow_id: str) -> None:
        entry = self._entries.get(workflow_id)
        if entry:
            entry.deprecated = True

    def get_all(self) -> List[WorkflowDefinition]:
        return [e.definition for e in self._entries.values() if not e.deprecated]

    @property
    def total_workflows(self) -> int:
        return len([e for e in self._entries.values() if not e.deprecated])
