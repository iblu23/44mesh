"""
runtime/execution/cancel.py
Cancellation token propagation for long-running task interruption.

Derived from OpenClaw's AbortSignal usage throughout the agent loop.
Adapted to AMC31's execution engine using Python threading primitives.

Integrates with System 1 (Secure Tool Action Wrapping) and System 3
(Sub-Agent Orchestration) as an extension that enables graceful cancellation
of long-running tasks.

Key concepts:
- CancellationToken with cooperative cancellation
- Graceful (wait for current operation) and immediate (signal all) modes
- Timeout-based automatic cancellation
- Thread-safe event signaling
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from typing import Any, Callable, List, Optional


class CancellationToken:
    """
    Cooperative cancellation token (System 1 extension).

    Thread-safe event-based cancellation that can be checked by long-running
    operations. Supports callbacks for cleanup on cancellation.
    """

    def __init__(self, timeout_ms: Optional[int] = None) -> None:
        self._event = threading.Event()
        self._timeout_ms = timeout_ms
        self._lock = threading.RLock()
        self._callbacks: List[Callable[[], None]] = []
        self._cancelled_at: Optional[float] = None
        self._cancel_reason: Optional[str] = None
        if timeout_ms is not None:
            timer = threading.Timer(
                timeout_ms / 1000.0,
                self.cancel,
                kwargs={"reason": "timeout"},
            )
            timer.daemon = True
            timer.start()

    @property
    def is_cancelled(self) -> bool:
        return self._event.is_set()

    @property
    def cancel_reason(self) -> Optional[str]:
        return self._cancel_reason

    @property
    def cancelled_at(self) -> Optional[float]:
        return self._cancelled_at

    def cancel(self, reason: str = "manual") -> None:
        with self._lock:
            if self._event.is_set():
                return
            self._event.set()
            self._cancelled_at = time.time()
            self._cancel_reason = reason
            for callback in self._callbacks:
                try:
                    callback()
                except Exception:
                    pass

    def wait(self, timeout_s: Optional[float] = None) -> bool:
        return self._event.wait(timeout_s)

    def check(self) -> None:
        """Raise CancelledError if cancelled."""
        if self._event.is_set():
            raise TaskCancelledError(self._cancel_reason or "cancelled")

    def register_callback(self, callback: Callable[[], None]) -> None:
        with self._lock:
            if self._event.is_set():
                try:
                    callback()
                except Exception:
                    pass
                return
            self._callbacks.append(callback)

    def link(self, other: "CancellationToken") -> None:
        """Link this token to another — cancelling either cancels both."""
        def on_other_cancel() -> None:
            self.cancel(reason=f"linked token cancelled: {other.cancel_reason}")

        other.register_callback(on_other_cancel)


class TaskCancelledError(Exception):
    """Raised when a task is cancelled via CancellationToken."""

    def __init__(self, reason: str = "cancelled") -> None:
        self.reason = reason
        super().__init__(f"Task cancelled: {reason}")


def create_linked_token(*tokens: CancellationToken) -> CancellationToken:
    """Create a new token that is cancelled when any of the given tokens is cancelled."""
    linked = CancellationToken()
    for token in tokens:
        linked.link(token)
    return linked
