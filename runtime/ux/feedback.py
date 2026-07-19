"""
runtime/ux/feedback.py
User feedback system.

System 11: UX Polish Engine
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from runtime.interfaces import Result


@dataclass
class FeedbackItem:
    """Individual feedback item."""

    type: str  # success, error, warning, info
    message: str
    duration_ms: int = 5000
    dismissible: bool = True
    actions: List[Dict[str, str]] = field(default_factory=list)


class FeedbackSystem:
    """
    User feedback and notification system.

    Manages:
    - Toast notifications
    - Alert messages
    - Inline validation feedback
    - Progress indicators
    """

    DURATIONS = {
        "short": 3000,
        "normal": 5000,
        "long": 8000,
        "persistent": 0,  # Must dismiss
    }

    def __init__(self) -> None:
        self._active_feedbacks: List[FeedbackItem] = []

    def create_feedback(
        self,
        feedback_type: str,
        message: str,
        duration: str = "normal",
        actions: Optional[List[Dict[str, str]]] = None,
    ) -> Result[FeedbackItem, Exception]:
        """Create a feedback item."""
        try:
            duration_ms = self.DURATIONS.get(duration, 5000)

            feedback = FeedbackItem(
                type=feedback_type,
                message=message,
                duration_ms=duration_ms,
                dismissible=duration_ms > 0,
                actions=actions or [],
            )

            self._active_feedbacks.append(feedback)

            return Result.ok(feedback)

        except Exception as e:
            return Result.err(e)

    def success(
        self,
        message: str,
        duration: str = "normal",
    ) -> Result[FeedbackItem, Exception]:
        """Create success feedback."""
        return self.create_feedback("success", message, duration)

    def error(
        self,
        message: str,
        duration: str = "long",
        action: Optional[str] = None,
    ) -> Result[FeedbackItem, Exception]:
        """Create error feedback with optional retry action."""
        actions = []
        if action:
            actions.append({"label": action, "action": "retry"})

        return self.create_feedback("error", message, duration, actions)

    def warning(
        self,
        message: str,
        duration: str = "normal",
    ) -> Result[FeedbackItem, Exception]:
        """Create warning feedback."""
        return self.create_feedback("warning", message, duration)

    def info(
        self,
        message: str,
        duration: str = "short",
    ) -> Result[FeedbackItem, Exception]:
        """Create info feedback."""
        return self.create_feedback("info", message, duration)

    def get_aria_live(self, feedback_type: str) -> str:
        """Get ARIA live region type for feedback."""
        return "assertive" if feedback_type in ["error", "warning"] else "polite"

    def get_icon(self, feedback_type: str) -> str:
        """Get appropriate icon for feedback type."""
        icons = {
            "success": "check-circle",
            "error": "x-circle",
            "warning": "alert-triangle",
            "info": "info",
        }
        return icons.get(feedback_type, "info")
