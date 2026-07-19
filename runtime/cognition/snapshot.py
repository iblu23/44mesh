"""
runtime/cognition/snapshot.py
System 27 — Repository Cognition Engine: Cognitive Snapshots.

Immutable, versioned repository knowledge state. Mutations produce
new snapshots; old snapshots are retained for diff.
"""

from __future__ import annotations

import hashlib
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, List, Optional


@dataclass
class ArchitectureHealthScore:
    overall: float = 0.0
    coupling: float = 0.0
    cohesion: float = 0.0
    complexity: float = 0.0
    testability: float = 0.0


@dataclass(frozen=True)
class CognitiveSnapshot:
    snapshot_id: str
    repository_root: str
    snapshot_version: int
    created_at: datetime
    triggered_by: str

    symbol_count: int = 0
    file_count: int = 0
    relation_count: int = 0
    cycle_count: int = 0

    architecture_health: ArchitectureHealthScore = field(default_factory=ArchitectureHealthScore)
    dependency_graph_hash: str = ""
    symbol_registry_hash: str = ""

    prior_snapshot_id: Optional[str] = None
    symbols_added: int = 0
    symbols_removed: int = 0
    symbols_modified: int = 0
    relations_added: int = 0
    relations_removed: int = 0

    @staticmethod
    def create(
        repository_root: str,
        triggered_by: str,
        version: int = 1,
        symbol_count: int = 0,
        file_count: int = 0,
        relation_count: int = 0,
        cycle_count: int = 0,
        architecture_health: Optional[ArchitectureHealthScore] = None,
        dependency_graph_data: str = "",
        symbol_registry_data: str = "",
        prior_snapshot_id: Optional[str] = None,
    ) -> "CognitiveSnapshot":
        dep_hash = hashlib.sha256(dependency_graph_data.encode()).hexdigest()[:16] if dependency_graph_data else ""
        sym_hash = hashlib.sha256(symbol_registry_data.encode()).hexdigest()[:16] if symbol_registry_data else ""
        return CognitiveSnapshot(
            snapshot_id=str(uuid.uuid4()),
            repository_root=repository_root,
            snapshot_version=version,
            created_at=datetime.now(timezone.utc),
            triggered_by=triggered_by,
            symbol_count=symbol_count,
            file_count=file_count,
            relation_count=relation_count,
            cycle_count=cycle_count,
            architecture_health=architecture_health or ArchitectureHealthScore(),
            dependency_graph_hash=dep_hash,
            symbol_registry_hash=sym_hash,
            prior_snapshot_id=prior_snapshot_id,
        )


class SnapshotStore:
    """Manages cognitive snapshots with lifecycle policy."""

    MAX_SNAPSHOTS = 100

    def __init__(self) -> None:
        self._snapshots: Dict[str, CognitiveSnapshot] = {}
        self._by_version: Dict[int, str] = {}
        self._latest_version = 0

    def store(self, snapshot: CognitiveSnapshot) -> None:
        self._snapshots[snapshot.snapshot_id] = snapshot
        self._by_version[snapshot.snapshot_version] = snapshot.snapshot_id
        self._latest_version = max(self._latest_version, snapshot.snapshot_version)
        if len(self._snapshots) > self.MAX_SNAPSHOTS:
            oldest = min(self._snapshots.values(), key=lambda s: s.created_at)
            self._snapshots.pop(oldest.snapshot_id, None)
            self._by_version.pop(oldest.snapshot_version, None)

    def get(self, snapshot_id: str) -> Optional[CognitiveSnapshot]:
        return self._snapshots.get(snapshot_id)

    def get_latest(self) -> Optional[CognitiveSnapshot]:
        if self._latest_version == 0:
            return None
        sid = self._by_version.get(self._latest_version)
        return self._snapshots.get(sid) if sid else None

    def get_all(self) -> List[CognitiveSnapshot]:
        return sorted(self._snapshots.values(), key=lambda s: s.snapshot_version)

    def diff(self, older_id: str, newer_id: str) -> Optional[CognitiveSnapshot]:
        older = self._snapshots.get(older_id)
        newer = self._snapshots.get(newer_id)
        if not older or not newer:
            return None
        return CognitiveSnapshot(
            snapshot_id=str(uuid.uuid4()),
            repository_root=newer.repository_root,
            snapshot_version=newer.snapshot_version,
            created_at=newer.created_at,
            triggered_by=f"diff:{older_id}:{newer_id}",
            symbol_count=newer.symbol_count,
            file_count=newer.file_count,
            relation_count=newer.relation_count,
            cycle_count=newer.cycle_count,
            architecture_health=newer.architecture_health,
            dependency_graph_hash=newer.dependency_graph_hash,
            symbol_registry_hash=newer.symbol_registry_hash,
            prior_snapshot_id=older_id,
            symbols_added=max(0, newer.symbol_count - older.symbol_count),
            symbols_removed=max(0, older.symbol_count - newer.symbol_count),
            relations_added=max(0, newer.relation_count - older.relation_count),
            relations_removed=max(0, older.relation_count - newer.relation_count),
        )
