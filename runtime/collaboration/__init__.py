"""
runtime/collaboration/
Shared Blackboard System for multi-agent collaboration.

Provides:
- Blackboard: structured shared-state slots with optimistic concurrency
- EventBridge: bi-directional Blackboard ↔ EventMesh sync
- ConflictBridge: blackboard-aware conflict resolution
"""

from runtime.collaboration.blackboard import (
    Blackboard,
    BlackboardOp,
    BlackboardSlot,
    SlotChange,
    SlotWatcher,
)
from runtime.collaboration.event_bridge import EventBridge
from runtime.collaboration.conflict_bridge import ConflictBridge

__all__ = [
    "Blackboard",
    "BlackboardSlot",
    "BlackboardOp",
    "SlotWatcher",
    "SlotChange",
    "EventBridge",
    "ConflictBridge",
]

__version__ = "3.0.0"
