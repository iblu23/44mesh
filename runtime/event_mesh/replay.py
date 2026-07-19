"""
runtime/event_mesh/replay.py
System 23 — Event Intelligence Mesh: Event Replay.

Replay reads events from the EventStore and re-dispatches them through
the SubscriptionRegistry. Use cases:
  - Rebuilding state after a crash
  - Populating a new subscription from historical events
  - Debugging / post-mortem analysis
  - Integration tests with deterministic event sequences

Replay is controlled by a cursor (start position + filters) and emits
progress events to the EventBus after each batch.
"""

from __future__ import annotations

import asyncio
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from runtime.interfaces import DomainEvent, EventBus, EventPriority, Result, SystemId
from runtime.event_mesh.store import EventCursor, EventStore
from runtime.event_mesh.subscription import SubscriptionRegistry


# =============================================================================
# Replay Config
# =============================================================================

@dataclass(frozen=True)
class ReplayConfig:
    batch_size: int = 100
    replay_delay_ms: int = 0
    emit_progress_events: bool = True
    stop_at_position: Optional[int] = None
    event_type_filter: Optional[str] = None
    correlation_id_filter: Optional[str] = None
    from_timestamp: Optional[datetime] = None
    to_timestamp: Optional[datetime] = None


# =============================================================================
# Replay Cursor (stateful, tracks progress)
# =============================================================================

@dataclass
class ReplayCursor:
    replay_id: str
    start_position: int
    current_position: int = 0
    events_replayed: int = 0
    errors: int = 0
    started_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    completed_at: Optional[datetime] = None
    running: bool = False


# =============================================================================
# Replay Result
# =============================================================================

@dataclass(frozen=True)
class ReplayResult:
    replay_id: str
    success: bool
    events_replayed: int
    errors: int
    duration_ms: int
    final_position: int
    error_message: Optional[str] = None


# =============================================================================
# Event Replayer
# =============================================================================

class EventReplayer:
    """
    Reads events from an EventStore and re-dispatches them through
    the SubscriptionRegistry.

    Each replay session gets a unique replay_id. Active replays can be
    monitored via get_cursor().
    """

    def __init__(
        self,
        store: EventStore,
        registry: SubscriptionRegistry,
        event_bus: Optional[EventBus] = None,
    ) -> None:
        self._store = store
        self._registry = registry
        self._event_bus = event_bus
        self._cursors: Dict[str, ReplayCursor] = {}

    async def start_replay(
        self,
        start_position: int = 0,
        config: Optional[ReplayConfig] = None,
    ) -> ReplayResult:
        """
        Run a synchronous replay session. Returns after completion.
        For async (non-blocking) replay, wrap in asyncio.create_task().
        """
        cfg = config or ReplayConfig()
        replay_id = str(uuid.uuid4())
        cursor = ReplayCursor(
            replay_id=replay_id,
            start_position=start_position,
            current_position=start_position,
            running=True,
        )
        self._cursors[replay_id] = cursor
        import time
        start_ns = time.monotonic_ns()

        try:
            cursor.current_position = start_position
            while True:
                read_cursor = EventCursor(
                    position=cursor.current_position,
                    limit=cfg.batch_size,
                    event_type_filter=cfg.event_type_filter,
                    correlation_id_filter=cfg.correlation_id_filter,
                    from_timestamp=cfg.from_timestamp,
                    to_timestamp=cfg.to_timestamp,
                )
                batch_result = await self._store.read_from(read_cursor)
                if batch_result.error:
                    cursor.errors += 1
                    break

                batch = batch_result.value or []
                if not batch:
                    break

                for stored in batch:
                    if cfg.stop_at_position and stored.position >= cfg.stop_at_position:
                        break
                    event = stored.to_domain_event()
                    try:
                        await self._registry.dispatch(event)
                        cursor.events_replayed += 1
                    except Exception:
                        cursor.errors += 1
                    cursor.current_position = stored.position + 1

                if cfg.replay_delay_ms > 0:
                    await asyncio.sleep(cfg.replay_delay_ms / 1000)

                if len(batch) < cfg.batch_size:
                    break

            cursor.running = False
            cursor.completed_at = datetime.now(timezone.utc)

            duration_ms = (time.monotonic_ns() - start_ns) // 1_000_000
            result = ReplayResult(
                replay_id=replay_id,
                success=cursor.errors == 0,
                events_replayed=cursor.events_replayed,
                errors=cursor.errors,
                duration_ms=duration_ms,
                final_position=cursor.current_position,
            )

            if cfg.emit_progress_events and self._event_bus:
                await self._emit_completed(result)

            return result

        except Exception as exc:
            cursor.running = False
            duration_ms = (time.monotonic_ns() - start_ns) // 1_000_000
            return ReplayResult(
                replay_id=replay_id,
                success=False,
                events_replayed=cursor.events_replayed,
                errors=cursor.errors + 1,
                duration_ms=duration_ms,
                final_position=cursor.current_position,
                error_message=str(exc),
            )

    def get_cursor(self, replay_id: str) -> Optional[ReplayCursor]:
        return self._cursors.get(replay_id)

    async def _emit_completed(self, result: ReplayResult) -> None:
        if not self._event_bus:
            return
        event = DomainEvent.create(
            event_type="mesh.replay.completed",
            source_system=SystemId.FINAL_POLISH_ORCHESTRATOR,
            correlation_id=result.replay_id,
            payload={
                "replay_id": result.replay_id,
                "events_replayed": result.events_replayed,
                "errors": result.errors,
                "duration_ms": result.duration_ms,
            },
            priority=EventPriority.LOW,
        )
        await self._event_bus.publish(event)
