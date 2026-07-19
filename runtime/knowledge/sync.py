"""
runtime/knowledge/sync.py
System 24 — Knowledge Graph Intelligence: Event Bridge.

Listens to repository and memory events, converts them to graph
entities, and feeds them through the enrichment pipeline.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from runtime.interfaces import DomainEvent, Result, SystemId
from runtime.knowledge.schema import (
    EntityType,
    GraphEntity,
    GraphSchema,
    Provenance,
)


class GraphSyncBridge:
    """
    Converts incoming events (repo.symbol.indexed, memory.record.stored)
    into graph entity proposals for System 24 to validate and commit.
    """

    def __init__(self, schema: GraphSchema) -> None:
        self._schema = schema

    def event_to_entity(self, event: DomainEvent) -> Optional[GraphEntity]:
        payload = event.payload
        event_type = event.event_type

        if event_type == "repo.symbol.indexed":
            return self._repo_symbol_to_entity(payload, event)
        elif event_type == "memory.record.stored":
            return self._memory_record_to_entity(payload, event)
        return None

    def _repo_symbol_to_entity(self, payload: Dict[str, Any], event: DomainEvent) -> Optional[GraphEntity]:
        symbol_type = payload.get("symbol_type", "function")
        try:
            entity_type = EntityType(symbol_type)
        except ValueError:
            entity_type = EntityType.FUNCTION

        canonical_name = payload.get("canonical_name", f"{symbol_type}:{payload.get('name', 'unknown')}")

        return GraphEntity(
            entity_id=str(uuid.uuid4()),
            canonical_name=canonical_name,
            entity_type=entity_type,
            display_name=payload.get("display_name", payload.get("name", "unknown")),
            source_file=payload.get("source_file"),
            source_lines=(
                (payload.get("start_line", 0), payload.get("end_line", 0))
                if payload.get("start_line") else None
            ),
            language=payload.get("language"),
            attributes={
                k: v for k, v in payload.items()
                if k not in {"symbol_type", "canonical_name", "display_name", "name",
                             "source_file", "start_line", "end_line", "language"}
            },
            tags=set(payload.get("tags", [])),
            confidence=payload.get("confidence", 0.85),
            provenance=Provenance(
                source_system=event.source_system.value,
                source_type="event",
                correlation_id=event.correlation_id,
                assertion_confidence=payload.get("confidence", 0.85),
            ),
        )

    def _memory_record_to_entity(self, payload: Dict[str, Any], event: DomainEvent) -> Optional[GraphEntity]:
        return GraphEntity(
            entity_id=str(uuid.uuid4()),
            canonical_name=f"memory:{payload.get('record_id', str(uuid.uuid4()))}",
            entity_type=EntityType.CONCEPT,
            display_name=payload.get("summary", payload.get("title", "Memory Record")),
            attributes={
                "record_type": payload.get("record_type", "episodic"),
                "tags": payload.get("tags", []),
            },
            tags=set(payload.get("tags", [])),
            confidence=payload.get("confidence", 0.7),
            provenance=Provenance(
                source_system=event.source_system.value,
                source_type="event",
                correlation_id=event.correlation_id,
                assertion_confidence=payload.get("confidence", 0.7),
            ),
        )
