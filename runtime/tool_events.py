"""
runtime/tool_events.py
Sync→async bridge for emitting canonical tool.action.* events from
synchronous tool handlers (safe_file_edit, safe_terminal, safe_delegate).

Design constraints
------------------
- Tool handlers are *synchronous* — they must never await or block.
- The event bus is *async* — it requires an event loop.
- Bridge strategy: fire-and-forget via asyncio.run_coroutine_threadsafe
  when a running loop is reachable; silently no-op otherwise so tool
  handlers never break in contexts without a loop (CLI, tests, CI).

Usage (from sync code)
----------------------
    from runtime.tool_events import emit_tool_started, emit_tool_completed, emit_tool_failed

    emit_tool_started("FileEdit", cid, input_summary="src/api.py")
    ...
    emit_tool_completed("FileEdit", cid, duration_ms=42.3)
    # or on failure:
    emit_tool_failed("FileEdit", cid, error_message="File too large")
"""

from __future__ import annotations

import asyncio
import logging
import threading
from typing import Any, Optional

_log = logging.getLogger("runtime.tool_events")

# ---------------------------------------------------------------------------
# Event bus registry — populated by bootstrap_mesh()
# ---------------------------------------------------------------------------

_bus_lock = threading.Lock()
_event_bus: Optional[Any] = None   # ClusterIsolatedEventBus | AsyncEventBus
_event_loop: Optional[asyncio.AbstractEventLoop] = None


def register_event_bus(
    bus: Any,
    loop: asyncio.AbstractEventLoop,
) -> None:
    """Register the live event bus and its owning event loop.

    Called once by bootstrap_mesh() after the bus is started.
    Thread-safe; idempotent.
    """
    global _event_bus, _event_loop
    with _bus_lock:
        _event_bus = bus
        _event_loop = loop
    _log.debug("tool_events: event bus registered (%s)", type(bus).__name__)


def deregister_event_bus() -> None:
    """Deregister the bus on shutdown."""
    global _event_bus, _event_loop
    with _bus_lock:
        _event_bus = None
        _event_loop = None


# ---------------------------------------------------------------------------
# Internal publish helper
# ---------------------------------------------------------------------------

def _publish_sync(event: Any) -> None:
    """Submit *event* to the bus from sync code without blocking."""
    with _bus_lock:
        bus = _event_bus
        loop = _event_loop

    if bus is None or loop is None or loop.is_closed():
        return

    try:
        asyncio.run_coroutine_threadsafe(bus.publish(event), loop)
    except Exception as exc:
        _log.debug("tool_events: publish fire-and-forget failed: %s", exc)


# ---------------------------------------------------------------------------
# Public emit helpers
# ---------------------------------------------------------------------------

def emit_tool_started(
    tool_name: str,
    correlation_id: str,
    *,
    input_summary: str = "",
    agent_id: str = "",
) -> None:
    """Emit tool.action.started — call at the top of each tool handler."""
    try:
        from runtime.events import SystemEventTypes, create_tool_event
        event = create_tool_event(
            SystemEventTypes.TOOL_ACTION_STARTED,
            tool_name=tool_name,
            correlation_id=correlation_id,
            input_summary=input_summary,
            agent_id=agent_id,
        )
        _publish_sync(event)
    except Exception as exc:
        _log.debug("emit_tool_started: %s", exc)


def emit_tool_completed(
    tool_name: str,
    correlation_id: str,
    *,
    duration_ms: float,
    output_summary: str = "",
    agent_id: str = "",
) -> None:
    """Emit tool.action.completed — call at the successful exit of each tool handler."""
    try:
        from runtime.events import SystemEventTypes, create_tool_event
        event = create_tool_event(
            SystemEventTypes.TOOL_ACTION_COMPLETED,
            tool_name=tool_name,
            correlation_id=correlation_id,
            duration_ms=round(duration_ms, 3),
            output_summary=output_summary,
            agent_id=agent_id,
        )
        _publish_sync(event)
    except Exception as exc:
        _log.debug("emit_tool_completed: %s", exc)


def emit_tool_failed(
    tool_name: str,
    correlation_id: str,
    *,
    error_message: str,
    duration_ms: float = 0.0,
    agent_id: str = "",
) -> None:
    """Emit tool.action.failed — call at every error exit of each tool handler."""
    try:
        from runtime.events import SystemEventTypes, create_tool_event
        event = create_tool_event(
            SystemEventTypes.TOOL_ACTION_FAILED,
            tool_name=tool_name,
            correlation_id=correlation_id,
            error_message=error_message,
            duration_ms=round(duration_ms, 3),
            agent_id=agent_id,
        )
        _publish_sync(event)
    except Exception as exc:
        _log.debug("emit_tool_failed: %s", exc)
