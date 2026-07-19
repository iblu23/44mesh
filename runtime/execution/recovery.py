"""
runtime/execution/recovery.py
Failure recovery and rollback mechanisms.

Implements:
- Checkpoint creation for state snapshots
- Rollback strategies (full, incremental, selective)
- Recovery point management
- Transaction-like semantics for operations

Design for Rust/WASM migration:
- Checkpoint data is serializable
- Rollback operations are reversible actions
- Recovery manager is stateless with respect to business logic
"""

from __future__ import annotations

import hashlib
import json
import shutil
import threading
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Protocol, Union

from runtime.interfaces import Result


# =============================================================================
# Recovery Types
# =============================================================================

class RollbackStrategy(str, Enum):
    """Strategies for rollback execution."""

    FULL = "full"  # Complete rollback to checkpoint
    INCREMENTAL = "incremental"  # Reverse only failed changes
    SELECTIVE = "selective"  # Rollback specific operations
    COMPENSATING = "compensating"  # Run compensating actions


@dataclass(frozen=True)
class RecoveryPoint:
    """A point-in-time reference for recovery."""

    point_id: str
    correlation_id: str
    timestamp: datetime
    checkpoint_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class Checkpoint:
    """A state snapshot for rollback."""

    checkpoint_id: str
    correlation_id: str
    timestamp: datetime
    checkpoint_type: str  # file_state, db_state, memory_state

    # File snapshots
    file_snapshots: Dict[str, str] = field(default_factory=dict)
    # path -> backup_path mapping

    # Operation log
    operations: List["Operation"] = field(default_factory=list)

    # Hash for integrity
    checksum: str = ""

    def __post_init__(self):
        if not self.checksum:
            object.__setattr__(
                self,
                "checksum",
                self._calculate_checksum()
            )

    def _calculate_checksum(self) -> str:
        """Calculate checksum of checkpoint data."""
        data = {
            "checkpoint_id": self.checkpoint_id,
            "correlation_id": self.correlation_id,
            "timestamp": self.timestamp.isoformat(),
            "checkpoint_type": self.checkpoint_type,
            "file_snapshots": dict(sorted(self.file_snapshots.items())),
            "operations": [
                {
                    "op_id": op.operation_id,
                    "op_type": op.operation_type,
                    "resource": op.resource_id,
                }
                for op in self.operations
            ],
        }
        canonical = json.dumps(data, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    def verify(self) -> bool:
        """Verify checkpoint integrity."""
        return self.checksum == self._calculate_checksum()


@dataclass
class Operation:
    """A recorded operation that can be reversed."""

    operation_id: str
    operation_type: str  # file_write, file_delete, command_exec
    resource_id: str
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    # State before operation
    pre_state: Dict[str, Any] = field(default_factory=dict)

    # State after operation
    post_state: Dict[str, Any] = field(default_factory=dict)

    # Reverse operation
    reverse_operation: Optional["Operation"] = None

    # Status
    committed: bool = False
    rolled_back: bool = False


# =============================================================================
# Reversible Actions
# =============================================================================

class ReversibleAction(ABC):
    """Abstract base class for reversible actions."""

    @abstractmethod
    async def execute(self) -> Result[Any, Exception]:
        """Execute the action."""
        raise NotImplementedError

    @abstractmethod
    async def rollback(self) -> Result[None, Exception]:
        """Rollback the action."""
        raise NotImplementedError

    @abstractmethod
    def to_operation(self) -> Operation:
        """Convert to an operation record."""
        raise NotImplementedError


class FileWriteAction(ReversibleAction):
    """Reversible file write operation."""

    def __init__(
        self,
        path: Path,
        content: str,
        backup_dir: Path,
    ) -> None:
        self.path = path
        self.content = content
        self.backup_dir = backup_dir
        self.backup_path: Optional[Path] = None
        self.existed = False
        self.original_content: Optional[str] = None

    async def execute(self) -> Result[str, Exception]:
        """Execute file write with backup."""
        try:
            # Create backup
            if self.path.exists():
                self.existed = True
                self.original_content = self.path.read_text(encoding="utf-8")

                # Create backup
                self.backup_path = self._create_backup()
                shutil.copy2(self.path, self.backup_path)

            # Write new content
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(self.content, encoding="utf-8")

            return Result.ok(str(self.path))

        except Exception as e:
            return Result.err(e)

    async def rollback(self) -> Result[None, Exception]:
        """Rollback to original state."""
        try:
            if self.backup_path and self.backup_path.exists():
                # Restore from backup
                shutil.copy2(self.backup_path, self.path)
            elif not self.existed:
                # Delete if it didn't exist before
                if self.path.exists():
                    self.path.unlink()
            elif self.original_content is not None:
                # Restore original content
                self.path.write_text(self.original_content, encoding="utf-8")

            return Result.ok(None)

        except Exception as e:
            return Result.err(e)

    def _create_backup(self) -> Path:
        """Create backup path."""
        ts = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
        digest = hashlib.sha256(self.path.read_bytes()).hexdigest()[:8]
        backup_name = f"{self.path.stem}_{ts}_{digest}{self.path.suffix}"
        return self.backup_dir / backup_name

    def to_operation(self) -> Operation:
        """Convert to operation record."""
        return Operation(
            operation_id=f"file_write_{int(time.time()*1000)}",
            operation_type="file_write",
            resource_id=str(self.path),
            pre_state={"existed": self.existed, "had_backup": self.backup_path is not None},
            post_state={"path": str(self.path), "size": len(self.content)},
        )


class FileDeleteAction(ReversibleAction):
    """Reversible file delete operation."""

    def __init__(
        self,
        path: Path,
        backup_dir: Path,
    ) -> None:
        self.path = path
        self.backup_dir = backup_dir
        self.backup_path: Optional[Path] = None
        self.content: Optional[str] = None

    async def execute(self) -> Result[str, Exception]:
        """Execute file delete with backup."""
        try:
            if not self.path.exists():
                return Result.err(FileNotFoundError(f"File not found: {self.path}"))

            # Read content before delete
            self.content = self.path.read_text(encoding="utf-8")

            # Create backup
            self.backup_path = self._create_backup()
            shutil.copy2(self.path, self.backup_path)

            # Delete
            self.path.unlink()

            return Result.ok(str(self.path))

        except Exception as e:
            return Result.err(e)

    async def rollback(self) -> Result[None, Exception]:
        """Restore deleted file."""
        try:
            if self.backup_path and self.backup_path.exists():
                # Restore from backup
                self.path.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(self.backup_path, self.path)
            elif self.content is not None:
                # Recreate from stored content
                self.path.parent.mkdir(parents=True, exist_ok=True)
                self.path.write_text(self.content, encoding="utf-8")

            return Result.ok(None)

        except Exception as e:
            return Result.err(e)

    def _create_backup(self) -> Path:
        """Create backup path."""
        ts = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
        digest = hashlib.sha256(self.path.read_bytes()).hexdigest()[:8]
        backup_name = f"{self.path.stem}_{ts}_{digest}{self.path.suffix}"
        return self.backup_dir / backup_name

    def to_operation(self) -> Operation:
        """Convert to operation record."""
        return Operation(
            operation_id=f"file_delete_{int(time.time()*1000)}",
            operation_type="file_delete",
            resource_id=str(self.path),
            pre_state={"existed": True, "size": len(self.content) if self.content else 0},
            post_state={"deleted": True},
        )


class CommandAction(ReversibleAction):
    """Reversible command execution (compensating transaction pattern)."""

    def __init__(
        self,
        command: List[str],
        compensating_command: Optional[List[str]] = None,
    ) -> None:
        self.command = command
        self.compensating_command = compensating_command
        self.result: Optional[str] = None

    async def execute(self) -> Result[str, Exception]:
        """Execute command."""
        import subprocess

        try:
            result = subprocess.run(
                self.command,
                capture_output=True,
                text=True,
                timeout=60,
            )

            if result.returncode == 0:
                self.result = result.stdout
                return Result.ok(result.stdout)
            else:
                return Result.err(
                    RuntimeError(f"Command failed: {result.stderr}")
                )

        except Exception as e:
            return Result.err(e)

    async def rollback(self) -> Result[None, Exception]:
        """Execute compensating command if available."""
        if not self.compensating_command:
            return Result.ok(None)  # Nothing to rollback

        import subprocess

        try:
            result = subprocess.run(
                self.compensating_command,
                capture_output=True,
                text=True,
                timeout=60,
            )

            if result.returncode == 0:
                return Result.ok(None)
            else:
                return Result.err(
                    RuntimeError(f"Compensating command failed: {result.stderr}")
                )

        except Exception as e:
            return Result.err(e)

    def to_operation(self) -> Operation:
        """Convert to operation record."""
        return Operation(
            operation_id=f"cmd_{int(time.time()*1000)}",
            operation_type="command_exec",
            resource_id=" ".join(self.command),
            pre_state={},
            post_state={"result": self.result},
            reverse_operation=Operation(
                operation_id=f"cmd_comp_{int(time.time()*1000)}",
                operation_type="command_compensate",
                resource_id=" ".join(self.compensating_command) if self.compensating_command else "none",
            ) if self.compensating_command else None,
        )


# =============================================================================
# Recovery Manager
# =============================================================================

class RollbackError(Exception):
    """Error during rollback execution."""
    pass


class RecoveryManager:
    """Manages checkpoints, recovery points, and rollback operations."""

    def __init__(self, checkpoint_dir: Path) -> None:
        self.checkpoint_dir = checkpoint_dir
        self.checkpoint_dir.mkdir(parents=True, exist_ok=True)

        self._checkpoints: Dict[str, Checkpoint] = {}
        self._recovery_points: Dict[str, RecoveryPoint] = {}
        self._actions: Dict[str, List[ReversibleAction]] = {}
        self._lock = threading.Lock()

    def create_checkpoint(
        self,
        correlation_id: str,
        checkpoint_type: str = "file_state",
        file_paths: Optional[List[Path]] = None,
    ) -> Result[Checkpoint, Exception]:
        """Create a checkpoint for later recovery."""
        try:
            checkpoint_id = f"{correlation_id}_{int(time.time()*1000)}"
            timestamp = datetime.now(timezone.utc)

            # Create checkpoint directory
            cp_dir = self.checkpoint_dir / checkpoint_id
            cp_dir.mkdir(parents=True, exist_ok=True)

            # Snapshot files
            snapshots: Dict[str, str] = {}
            if file_paths:
                for path in file_paths:
                    if path.exists():
                        backup_path = self._snapshot_file(path, cp_dir)
                        snapshots[str(path)] = str(backup_path)

            checkpoint = Checkpoint(
                checkpoint_id=checkpoint_id,
                correlation_id=correlation_id,
                timestamp=timestamp,
                checkpoint_type=checkpoint_type,
                file_snapshots=snapshots,
            )

            with self._lock:
                self._checkpoints[checkpoint_id] = checkpoint

            return Result.ok(checkpoint)

        except Exception as e:
            return Result.err(e)

    def register_action(
        self,
        correlation_id: str,
        action: ReversibleAction,
    ) -> Result[None, Exception]:
        """Register a reversible action."""
        with self._lock:
            if correlation_id not in self._actions:
                self._actions[correlation_id] = []
            self._actions[correlation_id].append(action)

        return Result.ok(None)

    async def rollback(
        self,
        correlation_id: str,
        strategy: RollbackStrategy = RollbackStrategy.FULL,
        checkpoint_id: Optional[str] = None,
    ) -> Result[Dict[str, Any], RollbackError]:
        """Execute rollback for a correlation ID."""
        try:
            results = {
                "correlation_id": correlation_id,
                "strategy": strategy.value,
                "actions_rolled_back": 0,
                "failures": [],
            }

            if strategy == RollbackStrategy.FULL:
                # Rollback to checkpoint
                if checkpoint_id:
                    cp_result = await self._rollback_to_checkpoint(checkpoint_id)
                    if cp_result.error:
                        results["failures"].append(f"Checkpoint rollback failed: {cp_result.error}")
                    else:
                        results["checkpoint_restored"] = checkpoint_id

                # Rollback all actions in reverse order
                with self._lock:
                    actions = self._actions.get(correlation_id, []).copy()

                for action in reversed(actions):
                    rollback_result = await action.rollback()
                    if rollback_result.error:
                        results["failures"].append(str(rollback_result.error))
                    else:
                        results["actions_rolled_back"] += 1

            elif strategy == RollbackStrategy.INCREMENTAL:
                # Rollback only failed/uncommitted actions
                with self._lock:
                    actions = [
                        a for a in self._actions.get(correlation_id, [])
                        if not hasattr(a, 'committed') or not a.committed
                    ]

                for action in reversed(actions):
                    rollback_result = await action.rollback()
                    if rollback_result.error:
                        results["failures"].append(str(rollback_result.error))
                    else:
                        results["actions_rolled_back"] += 1

            elif strategy == RollbackStrategy.COMPENSATING:
                # Run compensating actions
                with self._lock:
                    actions = self._actions.get(correlation_id, []).copy()

                for action in reversed(actions):
                    if isinstance(action, CommandAction):
                        rollback_result = await action.rollback()
                        if rollback_result.error:
                            results["failures"].append(str(rollback_result.error))
                        else:
                            results["actions_rolled_back"] += 1

            # Record recovery point
            recovery_point = RecoveryPoint(
                point_id=f"recovery_{int(time.time()*1000)}",
                correlation_id=correlation_id,
                timestamp=datetime.now(timezone.utc),
                checkpoint_id=checkpoint_id,
                metadata=results,
            )

            with self._lock:
                self._recovery_points[recovery_point.point_id] = recovery_point

            if results["failures"]:
                return Result.err(
                    RollbackError(f"Rollback had failures: {results['failures']}")
                )

            return Result.ok(results)

        except Exception as e:
            return Result.err(RollbackError(f"Rollback failed: {e}"))

    async def _rollback_to_checkpoint(
        self,
        checkpoint_id: str,
    ) -> Result[Dict[str, Any], Exception]:
        """Rollback to a checkpoint state."""
        with self._lock:
            checkpoint = self._checkpoints.get(checkpoint_id)

        if not checkpoint:
            return Result.err(ValueError(f"Checkpoint {checkpoint_id} not found"))

        if not checkpoint.verify():
            return Result.err(ValueError(f"Checkpoint {checkpoint_id} integrity check failed"))

        restored = []
        failed = []

        for original_path, backup_path in checkpoint.file_snapshots.items():
            try:
                orig = Path(original_path)
                backup = Path(backup_path)

                if backup.exists():
                    orig.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(backup, orig)
                    restored.append(original_path)
                else:
                    failed.append(f"Backup not found: {backup_path}")

            except Exception as e:
                failed.append(f"{original_path}: {e}")

        return Result.ok({
            "checkpoint_id": checkpoint_id,
            "restored_files": restored,
            "failures": failed,
        })

    def _snapshot_file(self, path: Path, backup_dir: Path) -> Path:
        """Create a file snapshot."""
        ts = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()[:8]
        backup_name = f"{path.stem}_{ts}_{digest}{path.suffix}"
        backup_path = backup_dir / backup_name
        shutil.copy2(path, backup_path)
        return backup_path

    def get_recovery_point(self, point_id: str) -> Optional[RecoveryPoint]:
        """Get a recovery point by ID."""
        with self._lock:
            return self._recovery_points.get(point_id)

    def get_checkpoints(self, correlation_id: str) -> List[Checkpoint]:
        """Get all checkpoints for a correlation ID."""
        with self._lock:
            return [
                cp for cp in self._checkpoints.values()
                if cp.correlation_id == correlation_id
            ]

    def cleanup(self, correlation_id: str) -> int:
        """Clean up checkpoints and actions for a correlation ID."""
        with self._lock:
            # Remove checkpoints
            to_remove = [
                cp_id for cp_id, cp in self._checkpoints.items()
                if cp.correlation_id == correlation_id
            ]
            for cp_id in to_remove:
                del self._checkpoints[cp_id]

            # Remove actions
            action_count = len(self._actions.get(correlation_id, []))
            self._actions.pop(correlation_id, None)

            return len(to_remove) + action_count


# =============================================================================
# Transaction Context Manager
# =============================================================================

class Transaction:
    """Context manager for transactional operations."""

    def __init__(
        self,
        recovery_manager: RecoveryManager,
        correlation_id: str,
        auto_rollback: bool = True,
    ) -> None:
        self.rm = recovery_manager
        self.correlation_id = correlation_id
        self.auto_rollback = auto_rollback
        self.actions: List[ReversibleAction] = []
        self.checkpoint: Optional[Checkpoint] = None
        self.committed = False

    async def __aenter__(self) -> "Transaction":
        """Enter transaction context."""
        # Create checkpoint
        cp_result = self.rm.create_checkpoint(self.correlation_id)
        if cp_result.error:
            raise cp_result.error
        self.checkpoint = cp_result.value

        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        """Exit transaction context."""
        if exc_val and self.auto_rollback and self.checkpoint:
            # Exception occurred - rollback
            await self.rm.rollback(
                self.correlation_id,
                strategy=RollbackStrategy.FULL,
                checkpoint_id=self.checkpoint.checkpoint_id,
            )
        elif self.committed:
            # Success - cleanup
            self.rm.cleanup(self.correlation_id)

    async def execute(self, action: ReversibleAction) -> Result[Any, Exception]:
        """Execute an action within the transaction."""
        result = await action.execute()

        if result.is_ok:
            self.actions.append(action)
            self.rm.register_action(self.correlation_id, action)

        return result

    def commit(self) -> None:
        """Mark transaction as committed."""
        self.committed = True
