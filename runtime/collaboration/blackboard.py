"""
runtime/collaboration/blackboard.py
Shared-state coordination layer for multi-agent collaboration.

Built on top of EventMesh for event propagation.
Provides structured slots with optimistic concurrency for agent collaboration.
"""

from __future__ import annotations

import fnmatch
import logging
import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional

from runtime.interfaces import Result


@dataclass
class BlackboardSlot:
    slot_id: str
    slot_type: str
    data: Dict[str, Any] = field(default_factory=dict)
    version: int = 0
    watchers: List["SlotWatcher"] = field(default_factory=list)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    last_modified: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    _lock: threading.RLock = field(default_factory=threading.RLock, repr=False, compare=False)

    def write(self, key: str, value: Any, agent_id: str, expected_version: Optional[int] = None) -> Result[int, str]:
        with self._lock:
            if expected_version is not None and self.version != expected_version:
                return Result.err(
                    f"Version mismatch: expected {expected_version}, got {self.version}"
                )

            old_value = self.data.get(key)
            self.data[key] = value
            self.version += 1
            self.last_modified = datetime.now(timezone.utc)

            change = SlotChange(
                slot_id=self.slot_id,
                key=key,
                old_value=old_value,
                new_value=value,
                version=self.version,
                changed_by=agent_id,
                timestamp=self.last_modified,
            )

            for watcher in self.watchers:
                if watcher.active and fnmatch.fnmatch(key, watcher.key_pattern):
                    try:
                        watcher.callback(change)
                    except Exception as exc:
                        logging.warning(
                            "Blackboard watcher callback failed for slot %s key %s: %s",
                            self.slot_id, key, exc
                        )

            return Result.ok(self.version)

    def read(self, key: str) -> Optional[Any]:
        with self._lock:
            return self.data.get(key)

    def read_pattern(self, key_pattern: str) -> Dict[str, Any]:
        with self._lock:
            return {
                k: v for k, v in self.data.items()
                if fnmatch.fnmatch(k, key_pattern)
            }

    def remove(self, key: str, agent_id: str) -> bool:
        with self._lock:
            if key not in self.data:
                return False
            del self.data[key]
            self.version += 1
            self.last_modified = datetime.now(timezone.utc)
            return True

    def get_version(self) -> int:
        with self._lock:
            return self.version

    def add_watcher(self, watcher: "SlotWatcher") -> None:
        with self._lock:
            self.watchers.append(watcher)

    def remove_watcher(self, watcher_id: str) -> bool:
        with self._lock:
            for i, w in enumerate(self.watchers):
                if w.watcher_id == watcher_id:
                    self.watchers.pop(i)
                    return True
            return False


@dataclass(frozen=True)
class SlotWatcher:
    watcher_id: str
    agent_id: str
    key_pattern: str
    callback: Callable[["SlotChange"], None]
    active: bool = True


@dataclass(frozen=True)
class SlotChange:
    slot_id: str
    key: str
    old_value: Any
    new_value: Any
    version: int
    changed_by: str
    timestamp: datetime


@dataclass(frozen=True)
class BlackboardOp:
    op_type: str
    slot_id: str
    key: str
    value: Any = None
    expected_version: Optional[int] = None


class Blackboard:
    """
    Shared-state coordination layer (System 3 extension).

    Built on top of EventMesh for event propagation.
    Provides structured slots for agent collaboration.
    """

    CANONICAL_SLOTS = [
        "task_state",
        "agent_registry",
        "results_buffer",
        "shared_facts",
        "decisions",
        "delegation_tree",
        # Phase 4 slots
        "skill_registry",
        "execution_feedback",
        "learning_events",
        "playbook_results",
    ]

    def __init__(self, event_router: Optional[Any] = None) -> None:
        self._slots: Dict[str, BlackboardSlot] = {}
        self._event_router = event_router
        self._lock = threading.RLock()
        self._watchers: Dict[str, SlotWatcher] = {}

        for slot_id in self.CANONICAL_SLOTS:
            self._slots[slot_id] = BlackboardSlot(slot_id=slot_id, slot_type="kv")

    def write(
        self,
        slot_id: str,
        key: str,
        value: Any,
        agent_id: str,
        expected_version: Optional[int] = None,
    ) -> Result[int, str]:
        slot = self._get_slot(slot_id)
        if slot is None:
            return Result.err(f"Unknown slot: {slot_id}")
        return slot.write(key, value, agent_id, expected_version)

    def read(self, slot_id: str, key: str) -> Optional[Any]:
        slot = self._get_slot(slot_id)
        if slot is None:
            return None
        return slot.read(key)

    def read_pattern(self, slot_id: str, key_pattern: str) -> Dict[str, Any]:
        slot = self._get_slot(slot_id)
        if slot is None:
            return {}
        return slot.read_pattern(key_pattern)

    def watch(
        self,
        slot_id: str,
        key_pattern: str,
        agent_id: str,
        callback: Callable[[SlotChange], None],
    ) -> str:
        slot = self._get_slot(slot_id)
        if slot is None:
            return ""

        watcher = SlotWatcher(
            watcher_id=f"watch-{uuid.uuid4().hex[:12]}",
            agent_id=agent_id,
            key_pattern=key_pattern,
            callback=callback,
        )
        slot.add_watcher(watcher)
        with self._lock:
            self._watchers[watcher.watcher_id] = watcher
        return watcher.watcher_id

    def unwatch(self, watcher_id: str) -> bool:
        with self._lock:
            watcher = self._watchers.pop(watcher_id, None)
            if not watcher:
                return False

        for slot in self._slots.values():
            if slot.remove_watcher(watcher_id):
                return True
        return False

    def cas(
        self,
        slot_id: str,
        key: str,
        expected: Any,
        new_value: Any,
        agent_id: str,
    ) -> Result[int, str]:
        slot = self._get_slot(slot_id)
        if slot is None:
            return Result.err(f"Unknown slot: {slot_id}")

        current = slot.read(key)
        if current != expected:
            return Result.err(
                f"CAS failed: expected {expected!r}, got {current!r}"
            )

        return slot.write(key, new_value, agent_id)

    def transaction(
        self,
        operations: List[BlackboardOp],
        agent_id: str,
    ) -> Result[List[int], str]:
        results: List[int] = []
        for op in operations:
            if op.op_type == "write":
                r = self.write(op.slot_id, op.key, op.value, agent_id, op.expected_version)
                if not r.is_ok:
                    return Result.err(f"Transaction failed at op {op.key}: {r.error}")
                results.append(r.value)
            elif op.op_type == "remove":
                slot = self._get_slot(op.slot_id)
                if slot and slot.remove(op.key, agent_id):
                    results.append(slot.get_version())
                else:
                    return Result.err(f"Transaction failed: cannot remove {op.key}")
        return Result.ok(results)

    def create_slot(self, slot_id: str, slot_type: str = "kv") -> bool:
        with self._lock:
            if slot_id in self._slots:
                return False
            self._slots[slot_id] = BlackboardSlot(slot_id=slot_id, slot_type=slot_type)
            return True

    def remove_slot(self, slot_id: str) -> bool:
        if slot_id in self.CANONICAL_SLOTS:
            return False
        with self._lock:
            return self._slots.pop(slot_id, None) is not None

    def get_slot_version(self, slot_id: str) -> int:
        slot = self._get_slot(slot_id)
        if slot is None:
            return 0
        return slot.get_version()

    def get_all_slots(self) -> List[str]:
        with self._lock:
            return list(self._slots.keys())

    def _get_slot(self, slot_id: str) -> Optional[BlackboardSlot]:
        with self._lock:
            return self._slots.get(slot_id)

    def get_stats(self) -> Dict[str, Any]:
        with self._lock:
            return {
                slot_id: {
                    "version": slot.get_version(),
                    "entries": len(slot.data),
                    "watchers": len(slot.watchers),
                }
                for slot_id, slot in self._slots.items()
            }
