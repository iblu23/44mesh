"""
runtime/logging/structured.py
Structured JSON logging.

System 4.5: Production Readiness - Logging
"""

from __future__ import annotations

import json
import sys
import time
import uuid
from enum import Enum
from typing import Any, Dict, Optional


class LogLevel(str, Enum):
    """Log levels."""

    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


class StructuredLogger:
    """
    Structured JSON logger.

    Outputs JSON-formatted logs for easy parsing and aggregation.
    Includes correlation IDs for distributed tracing.
    """

    LEVELS = {
        LogLevel.DEBUG: 10,
        LogLevel.INFO: 20,
        LogLevel.WARNING: 30,
        LogLevel.ERROR: 40,
        LogLevel.CRITICAL: 50,
    }

    def __init__(
        self,
        service_name: str,
        min_level: LogLevel = LogLevel.INFO,
        output_file: Optional[str] = None,
    ) -> None:
        self._service = service_name
        self._min_level = min_level
        self._output = open(output_file, "a") if output_file else sys.stdout
        self._correlation_id: Optional[str] = None

    def set_correlation_id(self, correlation_id: str) -> None:
        """Set correlation ID for all subsequent logs."""
        self._correlation_id = correlation_id

    def clear_correlation_id(self) -> None:
        """Clear correlation ID."""
        self._correlation_id = None

    def _should_log(self, level: LogLevel) -> bool:
        """Check if level should be logged."""
        return self.LEVELS.get(level, 0) >= self.LEVELS.get(self._min_level, 20)

    def _log(
        self,
        level: LogLevel,
        message: str,
        extra: Optional[Dict[str, Any]] = None,
        error: Optional[Exception] = None,
    ) -> None:
        """Internal log method."""
        if not self._should_log(level):
            return

        log_entry = {
            "timestamp": time.time(),
            "level": level.value,
            "service": self._service,
            "message": message,
        }

        # Add correlation ID
        if self._correlation_id:
            log_entry["correlation_id"] = self._correlation_id

        # Add extra fields
        if extra:
            log_entry["extra"] = extra

        # Add error info
        if error:
            log_entry["error"] = {
                "type": type(error).__name__,
                "message": str(error),
            }

        # Output as JSON
        try:
            self._output.write(json.dumps(log_entry, default=str) + "\n")
            self._output.flush()
        except Exception:
            pass  # Don't fail on logging errors

    def debug(self, message: str, extra: Optional[Dict[str, Any]] = None) -> None:
        """Log debug message."""
        self._log(LogLevel.DEBUG, message, extra)

    def info(self, message: str, extra: Optional[Dict[str, Any]] = None) -> None:
        """Log info message."""
        self._log(LogLevel.INFO, message, extra)

    def warning(self, message: str, extra: Optional[Dict[str, Any]] = None) -> None:
        """Log warning message."""
        self._log(LogLevel.WARNING, message, extra)

    def error(
        self,
        message: str,
        error: Optional[Exception] = None,
        extra: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Log error message."""
        self._log(LogLevel.ERROR, message, extra, error)

    def critical(
        self,
        message: str,
        error: Optional[Exception] = None,
        extra: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Log critical message."""
        self._log(LogLevel.CRITICAL, message, extra, error)

    def log_execution(
        self,
        operation: str,
        duration_ms: float,
        success: bool,
        extra: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Log operation execution."""
        log_extra = {
            "operation": operation,
            "duration_ms": duration_ms,
            "success": success,
            **(extra or {}),
        }

        if success:
            self.info(f"{operation} completed", log_extra)
        else:
            self.error(f"{operation} failed", extra=log_extra)

    def with_context(self, **context) -> "StructuredLogger":
        """Create logger with additional context."""
        new_logger = StructuredLogger(self._service, self._min_level)
        new_logger._correlation_id = self._correlation_id
        return new_logger

    def close(self) -> None:
        """Close logger output."""
        if self._output != sys.stdout:
            self._output.close()


def get_logger(service_name: str) -> StructuredLogger:
    """Get or create a structured logger."""
    return StructuredLogger(service_name)


def generate_correlation_id() -> str:
    """Generate a unique correlation ID."""
    return f"{int(time.time())}-{uuid.uuid4().hex[:8]}"
