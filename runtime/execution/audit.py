"""
runtime/execution/audit.py
Comprehensive audit logging with tamper resistance.

Implements:
- Structured audit logging with correlation IDs
- Tamper-evident log chains (cryptographic chaining)
- Configurable audit levels and retention
- Export and verification capabilities

Design for Rust/WASM migration:
- Log entries are immutable and serializable
- Cryptographic operations use standard primitives
- Chain verification is stateless and pure
"""

from __future__ import annotations

import hashlib
import json
import threading
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Protocol

from runtime.interfaces import Result


# =============================================================================
# Audit Levels
# =============================================================================

class AuditLevel(str, Enum):
    """Audit log levels in order of severity."""

    DEBUG = "debug"  # Detailed tracing
    INFO = "info"  # Normal operations
    NOTICE = "notice"  # Significant but not errors
    WARNING = "warning"  # Potential issues
    ERROR = "error"  # Errors that don't stop execution
    CRITICAL = "critical"  # Serious errors
    ALERT = "alert"  # Immediate action required
    EMERGENCY = "emergency"  # System unusable


# =============================================================================
# Audit Entry
# =============================================================================

@dataclass(frozen=True)
class AuditEntry:
    """A single audit log entry.

    Immutable by design - once created, cannot be modified.
    This ensures tamper resistance at the entry level.
    """

    # Identity
    entry_id: str
    timestamp: datetime
    correlation_id: str

    # Classification
    level: AuditLevel
    category: str  # tool, auth, file, network, system
    action: str  # read, write, execute, delete, etc.

    # Actor
    agent_id: str
    user_id: Optional[str] = None
    session_id: Optional[str] = None
    role: Optional[str] = None

    # Resource
    resource_type: Optional[str] = None  # file, command, host
    resource_id: Optional[str] = None  # path, command string, hostname

    # Result
    success: bool = True
    error_code: Optional[str] = None
    error_message: Optional[str] = None

    # Details
    details: Dict[str, Any] = field(default_factory=dict)

    # Cryptographic chain (for tamper evidence)
    previous_hash: str = "0" * 64
    entry_hash: str = field(default="")

    def __post_init__(self):
        # Calculate hash if not provided
        if not self.entry_hash:
            object.__setattr__(
                self,
                "entry_hash",
                self._calculate_hash()
            )

    def _calculate_hash(self) -> str:
        """Calculate SHA-256 hash of entry contents."""
        # Create deterministic representation
        data = {
            "entry_id": self.entry_id,
            "timestamp": self.timestamp.isoformat(),
            "correlation_id": self.correlation_id,
            "level": self.level.value,
            "category": self.category,
            "action": self.action,
            "agent_id": self.agent_id,
            "user_id": self.user_id,
            "session_id": self.session_id,
            "role": self.role,
            "resource_type": self.resource_type,
            "resource_id": self.resource_id,
            "success": self.success,
            "error_code": self.error_code,
            "error_message": self.error_message,
            "details": self._normalize_details(),
            "previous_hash": self.previous_hash,
        }

        canonical = json.dumps(data, sort_keys=True, separators=(",", ":"))
        return hashlib.sha256(canonical.encode("utf-8")).hexdigest()

    def _normalize_details(self) -> Dict[str, Any]:
        """Normalize details for consistent hashing."""
        # Sort nested dicts, convert sets to sorted lists
        def normalize(obj):
            if isinstance(obj, dict):
                return {k: normalize(v) for k, v in sorted(obj.items())}
            if isinstance(obj, (list, tuple, set)):
                return sorted(normalize(x) for x in obj)
            if isinstance(obj, (str, int, float, bool, type(None))):
                return obj
            return str(obj)

        return normalize(self.details)

    def verify(self) -> bool:
        """Verify entry integrity."""
        return self.entry_hash == self._calculate_hash()

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            "entry_id": self.entry_id,
            "timestamp": self.timestamp.isoformat(),
            "correlation_id": self.correlation_id,
            "level": self.level.value,
            "category": self.category,
            "action": self.action,
            "agent_id": self.agent_id,
            "user_id": self.user_id,
            "session_id": self.session_id,
            "role": self.role,
            "resource_type": self.resource_type,
            "resource_id": self.resource_id,
            "success": self.success,
            "error_code": self.error_code,
            "error_message": self.error_message,
            "details": self.details,
            "previous_hash": self.previous_hash,
            "entry_hash": self.entry_hash,
        }

    @staticmethod
    def from_dict(data: Dict[str, Any]) -> "AuditEntry":
        """Create entry from dictionary."""
        return AuditEntry(
            entry_id=data["entry_id"],
            timestamp=datetime.fromisoformat(data["timestamp"]),
            correlation_id=data["correlation_id"],
            level=AuditLevel(data["level"]),
            category=data["category"],
            action=data["action"],
            agent_id=data["agent_id"],
            user_id=data.get("user_id"),
            session_id=data.get("session_id"),
            role=data.get("role"),
            resource_type=data.get("resource_type"),
            resource_id=data.get("resource_id"),
            success=data["success"],
            error_code=data.get("error_code"),
            error_message=data.get("error_message"),
            details=data.get("details", {}),
            previous_hash=data.get("previous_hash", "0" * 64),
            entry_hash=data.get("entry_hash", ""),
        )


# =============================================================================
# Audit Logger
# =============================================================================

class AuditLogger:
    """High-performance audit logger with buffering."""

    def __init__(
        self,
        agent_id: str,
        correlation_id: str,
        min_level: AuditLevel = AuditLevel.INFO,
        buffer_size: int = 100,
    ) -> None:
        self.agent_id = agent_id
        self.correlation_id = correlation_id
        self.min_level = min_level
        self.buffer_size = buffer_size
        self._entries: List[AuditEntry] = []
        self._handlers: List["AuditHandler"] = []
        self._lock = threading.Lock()
        self._entry_counter = 0

    def add_handler(self, handler: "AuditHandler") -> "AuditLogger":
        """Add an audit log handler."""
        self._handlers.append(handler)
        return self

    def log(
        self,
        level: AuditLevel,
        category: str,
        action: str,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        success: bool = True,
        error_code: Optional[str] = None,
        error_message: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        user_id: Optional[str] = None,
        session_id: Optional[str] = None,
        role: Optional[str] = None,
    ) -> AuditEntry:
        """Log an audit entry."""
        # Filter by level
        level_priority = list(AuditLevel).index(level)
        min_priority = list(AuditLevel).index(self.min_level)

        if level_priority < min_priority:
            # Create a dummy entry for return (but don't store or forward)
            return AuditEntry(
                entry_id="filtered",
                timestamp=datetime.now(timezone.utc),
                correlation_id=self.correlation_id,
                level=level,
                category=category,
                action=action,
                agent_id=self.agent_id,
            )

        with self._lock:
            self._entry_counter += 1
            entry_id = f"{self.correlation_id}-{self._entry_counter:06d}"

            # Get previous hash for chain
            previous_hash = "0" * 64
            if self._entries:
                previous_hash = self._entries[-1].entry_hash

            entry = AuditEntry(
                entry_id=entry_id,
                timestamp=datetime.now(timezone.utc),
                correlation_id=self.correlation_id,
                level=level,
                category=category,
                action=action,
                agent_id=self.agent_id,
                user_id=user_id,
                session_id=session_id,
                role=role,
                resource_type=resource_type,
                resource_id=resource_id,
                success=success,
                error_code=error_code,
                error_message=error_message,
                details=details or {},
                previous_hash=previous_hash,
            )

            self._entries.append(entry)

            # Flush if buffer full
            if len(self._entries) >= self.buffer_size:
                self._flush()

        # Notify handlers
        for handler in self._handlers:
            handler.handle(entry)

        return entry

    # Convenience methods
    def debug(self, category: str, action: str, **kwargs) -> AuditEntry:
        return self.log(AuditLevel.DEBUG, category, action, **kwargs)

    def info(self, category: str, action: str, **kwargs) -> AuditEntry:
        return self.log(AuditLevel.INFO, category, action, **kwargs)

    def warning(self, category: str, action: str, **kwargs) -> AuditEntry:
        return self.log(AuditLevel.WARNING, category, action, **kwargs)

    def error(self, category: str, action: str, **kwargs) -> AuditEntry:
        return self.log(AuditLevel.ERROR, category, action, **kwargs)

    def critical(self, category: str, action: str, **kwargs) -> AuditEntry:
        return self.log(AuditLevel.CRITICAL, category, action, **kwargs)

    def _flush(self) -> None:
        """Flush buffered entries to persistent storage."""
        if not self._entries:
            return

        entries_to_flush = self._entries.copy()
        self._entries.clear()

        for handler in self._handlers:
            try:
                handler.flush(entries_to_flush)
            except Exception:
                # Don't let handler errors break logging
                pass

    def close(self) -> None:
        """Flush remaining entries and close handlers."""
        self._flush()
        for handler in self._handlers:
            try:
                handler.close()
            except Exception:
                pass


# =============================================================================
# Audit Handlers
# =============================================================================

class AuditHandler(Protocol):
    """Protocol for audit log handlers."""

    def handle(self, entry: AuditEntry) -> None:
        """Handle a single audit entry."""
        ...

    def flush(self, entries: List[AuditEntry]) -> None:
        """Flush multiple entries."""
        ...

    def close(self) -> None:
        """Close the handler."""
        ...


class FileAuditHandler:
    """File-based audit log handler."""

    def __init__(
        self,
        log_path: Path,
        max_file_size_mb: int = 100,
        max_files: int = 10,
    ) -> None:
        self.log_path = log_path
        self.max_file_size = max_file_size_mb * 1024 * 1024
        self.max_files = max_files
        self._buffer: List[AuditEntry] = []
        self._lock = threading.Lock()

        # Ensure directory exists
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

    def handle(self, entry: AuditEntry) -> None:
        """Buffer entry for later flush."""
        with self._lock:
            self._buffer.append(entry)

    def flush(self, entries: List[AuditEntry]) -> None:
        """Flush entries to file."""
        with self._lock:
            all_entries = self._buffer + entries
            self._buffer.clear()

        if not all_entries:
            return

        # Rotate if needed
        self._rotate_if_needed()

        # Append to file
        with open(self.log_path, "a") as f:
            for entry in all_entries:
                f.write(json.dumps(entry.to_dict()) + "\n")

    def _rotate_if_needed(self) -> None:
        """Rotate log file if it exceeds max size."""
        if not self.log_path.exists():
            return

        if self.log_path.stat().st_size < self.max_file_size:
            return

        # Rotate files
        for i in range(self.max_files - 1, 0, -1):
            src = self.log_path.with_suffix(f".log.{i}")
            dst = self.log_path.with_suffix(f".log.{i+1}")
            if src.exists():
                src.rename(dst)

        # Rotate current file
        self.log_path.rename(self.log_path.with_suffix(".log.1"))

    def close(self) -> None:
        """Close handler and flush remaining entries."""
        self.flush([])


class StructuredLogHandler:
    """Handler for structured logging systems (e.g., syslog, fluentd)."""

    def __init__(
        self,
        formatter: Optional[Callable[[AuditEntry], Dict[str, Any]]] = None,
    ) -> None:
        self.formatter = formatter or (lambda e: e.to_dict())
        self._entries: List[AuditEntry] = []
        self._lock = threading.Lock()

    def handle(self, entry: AuditEntry) -> None:
        """Process entry immediately."""
        formatted = self.formatter(entry)
        # In real implementation, send to structured logging system
        # For now, just store
        with self._lock:
            self._entries.append(entry)

    def flush(self, entries: List[AuditEntry]) -> None:
        """Batch send entries."""
        for entry in entries:
            self.handle(entry)

    def close(self) -> None:
        """Cleanup."""
        pass


# =============================================================================
# Tamper-Evident Log
# =============================================================================

class TamperEvidentLog:
    """Tamper-evident audit log using cryptographic chaining.

    Each entry contains the hash of the previous entry, creating a chain.
    Any modification to an entry will invalidate subsequent entries.
    """

    def __init__(self, log_path: Path) -> None:
        self.log_path = log_path
        self._entries: List[AuditEntry] = []
        self._loaded = False
        self._lock = threading.Lock()

    def load(self) -> Result[List[AuditEntry], str]:
        """Load and verify log entries."""
        with self._lock:
            if self._loaded:
                return Result.ok(self._entries)

            if not self.log_path.exists():
                self._loaded = True
                return Result.ok([])

            entries = []
            previous_hash = "0" * 64

            try:
                with open(self.log_path, "r") as f:
                    for line_num, line in enumerate(f, 1):
                        line = line.strip()
                        if not line:
                            continue

                        try:
                            data = json.loads(line)
                            entry = AuditEntry.from_dict(data)

                            # Verify chain
                            if entry.previous_hash != previous_hash:
                                return Result.err(
                                    f"Chain broken at line {line_num}: "
                                    f"expected {previous_hash[:16]}..., "
                                    f"got {entry.previous_hash[:16]}..."
                                )

                            # Verify entry integrity
                            if not entry.verify():
                                return Result.err(
                                    f"Entry hash mismatch at line {line_num}"
                                )

                            entries.append(entry)
                            previous_hash = entry.entry_hash

                        except json.JSONDecodeError as e:
                            return Result.err(f"Invalid JSON at line {line_num}: {e}")
                        except Exception as e:
                            return Result.err(f"Invalid entry at line {line_num}: {e}")

                self._entries = entries
                self._loaded = True
                return Result.ok(entries)

            except Exception as e:
                return Result.err(f"Failed to load log: {e}")

    def verify(self) -> Result[bool, str]:
        """Verify the entire log chain."""
        result = self.load()
        if result.error:
            return Result.err(result.error)
        return Result.ok(True)

    def append(self, entry: AuditEntry) -> Result[None, str]:
        """Append a new entry to the log."""
        with self._lock:
            # Ensure loaded
            if not self._loaded:
                self.load()

            # Set previous hash
            previous_hash = "0" * 64
            if self._entries:
                previous_hash = self._entries[-1].entry_hash

            # Create new entry with correct chain
            new_entry = AuditEntry(
                entry_id=entry.entry_id,
                timestamp=entry.timestamp,
                correlation_id=entry.correlation_id,
                level=entry.level,
                category=entry.category,
                action=entry.action,
                agent_id=entry.agent_id,
                user_id=entry.user_id,
                session_id=entry.session_id,
                role=entry.role,
                resource_type=entry.resource_type,
                resource_id=entry.resource_id,
                success=entry.success,
                error_code=entry.error_code,
                error_message=entry.error_message,
                details=entry.details,
                previous_hash=previous_hash,
            )

            # Verify integrity
            if not new_entry.verify():
                return Result.err("New entry failed integrity check")

            # Append to file
            try:
                with open(self.log_path, "a") as f:
                    f.write(json.dumps(new_entry.to_dict()) + "\n")

                self._entries.append(new_entry)
                return Result.ok(None)

            except Exception as e:
                return Result.err(f"Failed to append entry: {e}")

    def get_chain_hash(self) -> str:
        """Get the hash of the entire chain (Merkle-like root)."""
        with self._lock:
            if not self._entries:
                return "0" * 64

            # Use the last entry's hash as chain proof
            return self._entries[-1].entry_hash


# =============================================================================
# Audit Trail
# =============================================================================

class AuditTrail:
    """Aggregated audit trail for a correlation ID."""

    def __init__(self, correlation_id: str, entries: List[AuditEntry]) -> None:
        self.correlation_id = correlation_id
        self.entries = sorted(entries, key=lambda e: e.timestamp)

    def get_summary(self) -> Dict[str, Any]:
        """Get summary statistics for the trail."""
        if not self.entries:
            return {
                "correlation_id": self.correlation_id,
                "entry_count": 0,
            }

        levels = {}
        categories = {}
        success_count = 0
        failure_count = 0

        for entry in self.entries:
            levels[entry.level.value] = levels.get(entry.level.value, 0) + 1
            categories[entry.category] = categories.get(entry.category, 0) + 1

            if entry.success:
                success_count += 1
            else:
                failure_count += 1

        return {
            "correlation_id": self.correlation_id,
            "entry_count": len(self.entries),
            "start_time": self.entries[0].timestamp.isoformat(),
            "end_time": self.entries[-1].timestamp.isoformat(),
            "levels": levels,
            "categories": categories,
            "success_count": success_count,
            "failure_count": failure_count,
        }

    def find_violations(self) -> List[AuditEntry]:
        """Find entries indicating security violations."""
        violations = []

        for entry in self.entries:
            # Failed auth attempts
            if entry.category == "auth" and not entry.success:
                violations.append(entry)

            # Permission denials at high levels
            if entry.action == "permission_denied" and entry.level in (
                AuditLevel.WARNING,
                AuditLevel.ERROR,
                AuditLevel.CRITICAL,
            ):
                violations.append(entry)

            # Resource limit violations
            if entry.category == "resource" and not entry.success:
                violations.append(entry)

        return violations


# =============================================================================
# Audit Log Manager
# =============================================================================

class AuditLog:
    """Central audit log manager."""

    _instance: Optional["AuditLog"] = None
    _lock = threading.Lock()

    def __new__(cls) -> "AuditLog":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def __init__(self) -> None:
        if self._initialized:
            return

        self._loggers: Dict[str, AuditLogger] = {}
        self._tamper_logs: Dict[str, TamperEvidentLog] = {}
        self._handlers: List[AuditHandler] = []
        self._default_min_level = AuditLevel.INFO
        self._initialized = True

    def configure(
        self,
        log_dir: Path,
        min_level: AuditLevel = AuditLevel.INFO,
    ) -> "AuditLog":
        """Configure the audit log system."""
        self.log_dir = log_dir
        self._default_min_level = min_level
        log_dir.mkdir(parents=True, exist_ok=True)

        # Add default file handler
        self._handlers.append(
            FileAuditHandler(log_dir / "audit.log")
        )

        return self

    def get_logger(
        self,
        agent_id: str,
        correlation_id: str,
    ) -> AuditLogger:
        """Get or create an audit logger for a correlation ID."""
        key = f"{agent_id}:{correlation_id}"

        if key not in self._loggers:
            logger = AuditLogger(
                agent_id=agent_id,
                correlation_id=correlation_id,
                min_level=self._default_min_level,
            )

            # Add global handlers
            for handler in self._handlers:
                logger.add_handler(handler)

            self._loggers[key] = logger

        return self._loggers[key]

    def get_tamper_log(self, name: str) -> TamperEvidentLog:
        """Get or create a tamper-evident log."""
        if name not in self._tamper_logs:
            log_path = self.log_dir / f"{name}.chain.log"
            self._tamper_logs[name] = TamperEvidentLog(log_path)

        return self._tamper_logs[name]

    def close_all(self) -> None:
        """Close all loggers and handlers."""
        for logger in self._loggers.values():
            logger.close()
        self._loggers.clear()

        for handler in self._handlers:
            handler.close()

    def flush_all(self) -> None:
        """Force flush all loggers."""
        for logger in self._loggers.values():
            logger._flush()
