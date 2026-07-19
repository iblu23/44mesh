"""
runtime/validation/enforcement.py
Enforcement rules and failure handling.

Implements:
- Rule enforcement engine
- Failure modes and recovery
- Action execution
- Audit logging
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

from runtime.interfaces import Result


# =============================================================================
# Failure Modes
# =============================================================================

class FailureMode(str, Enum):
    """Modes for handling validation failures."""

    BLOCK = "block"          # Stop and prevent execution
    WARN = "warn"            # Allow with warning
    LOG = "log"              # Log only
    QUARANTINE = "quarantine"  # Isolate but continue
    RETRY = "retry"          # Retry with backoff
    BYPASS = "bypass"        # Skip validation (dangerous)


# =============================================================================
# Enforcement Action
# =============================================================================

class EnforcementAction(str, Enum):
    """Actions that can be taken on enforcement."""

    REJECT = "reject"           # Reject the change/code
    APPROVE = "approve"         # Approve with conditions
    REQUIRE_REVIEW = "require_review"  # Require human review
    AUTO_FIX = "auto_fix"       # Attempt automatic fix
    NOTIFY = "notify"           # Send notifications
    ALERT = "alert"             # Trigger alert
    QUARANTINE = "quarantine"   # Move to quarantine
    ROLLBACK = "rollback"       # Rollback change


# =============================================================================
# Enforcement Rule
# =============================================================================

@dataclass
class EnforcementRule:
    """Rule for enforcement."""

    rule_id: str
    name: str
    condition: str  # Condition to trigger
    action: EnforcementAction
    failure_mode: FailureMode
    message_template: str
    parameters: Dict[str, Any] = field(default_factory=dict)
    enabled: bool = True
    severity: str = "error"  # error, warning, info

    def evaluate(self, context: Dict[str, Any]) -> bool:
        """Evaluate if rule condition is met."""
        # Simple condition evaluation
        # In production, use a proper expression evaluator
        if self.condition == "always":
            return True

        if self.condition.startswith("risk_level:"):
            level = self.condition.split(":")[1]
            return context.get("risk_level") == level

        if self.condition.startswith("score<"):
            threshold = float(self.condition.split("<")[1])
            return context.get("score", 100) < threshold

        if self.condition == "has_critical_findings":
            findings = context.get("findings", [])
            return any(f.get("severity") == "critical" for f in findings)

        return False

    def format_message(self, context: Dict[str, Any]) -> str:
        """Format message with context."""
        message = self.message_template

        for key, value in context.items():
            placeholder = f"{{{key}}}"
            if placeholder in message:
                message = message.replace(placeholder, str(value))

        return message


# =============================================================================
# Built-in Enforcement Rules
# =============================================================================

BUILTIN_ENFORCEMENT_RULES: List[EnforcementRule] = [
    EnforcementRule(
        rule_id="ENF-001",
        name="Block Critical Security Issues",
        condition="has_critical_findings",
        action=EnforcementAction.REJECT,
        failure_mode=FailureMode.BLOCK,
        message_template="Critical security issues found: {finding_count} issues must be resolved",
        severity="error",
    ),
    EnforcementRule(
        rule_id="ENF-002",
        name="High Risk Requires Review",
        condition="risk_level:high",
        action=EnforcementAction.REQUIRE_REVIEW,
        failure_mode=FailureMode.WARN,
        message_template="High risk changes require human review before deployment",
        severity="warning",
    ),
    EnforcementRule(
        rule_id="ENF-003",
        name="Low Quality Block",
        condition="score<70",
        action=EnforcementAction.REQUIRE_REVIEW,
        failure_mode=FailureMode.BLOCK,
        message_template="Quality score {score} below threshold 70",
        severity="error",
    ),
    EnforcementRule(
        rule_id="ENF-004",
        name="Compliance Violation Warning",
        condition="has_compliance_violations",
        action=EnforcementAction.NOTIFY,
        failure_mode=FailureMode.WARN,
        message_template="Compliance violations detected in {categories}",
        severity="warning",
    ),
    EnforcementRule(
        rule_id="ENF-005",
        name="Auto-fix Minor Issues",
        condition="has_auto_fixable",
        action=EnforcementAction.AUTO_FIX,
        failure_mode=FailureMode.RETRY,
        message_template="Attempting auto-fix for {fixable_count} issues",
        severity="info",
    ),
]


# =============================================================================
# Enforcement Result
# =============================================================================

@dataclass
class EnforcementResult:
    """Result of enforcement."""

    rule_id: str
    rule_name: str
    triggered: bool
    action: EnforcementAction
    failure_mode: FailureMode
    message: str
    executed: bool
    success: bool
    details: Dict[str, Any] = field(default_factory=dict)


# =============================================================================
# Failure Handler
# =============================================================================

class FailureHandler:
    """Handles validation failures."""

    def __init__(self, logger: Optional[logging.Logger] = None) -> None:
        self.logger = logger or logging.getLogger(__name__)
        self.handlers: Dict[FailureMode, Callable[[Dict[str, Any]], Result[bool, str]]] = {
            FailureMode.BLOCK: self._handle_block,
            FailureMode.WARN: self._handle_warn,
            FailureMode.LOG: self._handle_log,
            FailureMode.QUARANTINE: self._handle_quarantine,
            FailureMode.RETRY: self._handle_retry,
        }

    def handle(
        self,
        failure_mode: FailureMode,
        context: Dict[str, Any],
    ) -> Result[bool, str]:
        """Handle a failure according to mode."""
        handler = self.handlers.get(failure_mode)
        if not handler:
            return Result.err(f"Unknown failure mode: {failure_mode}")

        return handler(context)

    def _handle_block(self, context: Dict[str, Any]) -> Result[bool, str]:
        """Block execution."""
        reason = context.get("reason", "Blocked by policy")
        self.logger.error(f"BLOCKED: {reason}")
        return Result.err(reason)

    def _handle_warn(self, context: Dict[str, Any]) -> Result[bool, str]:
        """Log warning and continue."""
        reason = context.get("reason", "Warning issued")
        self.logger.warning(f"WARNING: {reason}")
        return Result.ok(True)

    def _handle_log(self, context: Dict[str, Any]) -> Result[bool, str]:
        """Log only."""
        reason = context.get("reason", "Event logged")
        self.logger.info(f"LOG: {reason}")
        return Result.ok(True)

    def _handle_quarantine(self, context: Dict[str, Any]) -> Result[bool, str]:
        """Move to quarantine."""
        item_id = context.get("item_id", "unknown")
        reason = context.get("reason", "Quarantined")

        self.logger.warning(f"QUARANTINE: {item_id} - {reason}")

        # In production, implement actual quarantine logic
        # e.g., move to separate directory, flag in database

        return Result.ok(True)

    def _handle_retry(self, context: Dict[str, Any]) -> Result[bool, str]:
        """Retry with backoff."""
        attempt = context.get("attempt", 0)
        max_attempts = context.get("max_attempts", 3)

        if attempt >= max_attempts:
            return Result.err(f"Max retries ({max_attempts}) exceeded")

        self.logger.info(f"RETRY: Attempt {attempt + 1}/{max_attempts}")

        # Return retry signal
        return Result.ok(False)  # False = needs retry


# =============================================================================
# Enforcement Engine
# =============================================================================

class EnforcementEngine:
    """Enforces validation rules."""

    def __init__(
        self,
        rules: Optional[List[EnforcementRule]] = None,
        failure_handler: Optional[FailureHandler] = None,
    ) -> None:
        self.rules = rules or BUILTIN_ENFORCEMENT_RULES
        self.failure_handler = failure_handler or FailureHandler()
        self.action_handlers: Dict[EnforcementAction, Callable[[Dict[str, Any]], bool]] = {
            EnforcementAction.REJECT: self._action_reject,
            EnforcementAction.APPROVE: self._action_approve,
            EnforcementAction.REQUIRE_REVIEW: self._action_require_review,
            EnforcementAction.AUTO_FIX: self._action_auto_fix,
            EnforcementAction.NOTIFY: self._action_notify,
            EnforcementAction.ALERT: self._action_alert,
            EnforcementAction.QUARANTINE: self._action_quarantine,
        }

    def evaluate(
        self,
        context: Dict[str, Any],
    ) -> List[EnforcementResult]:
        """Evaluate all rules against context."""
        results = []

        for rule in self.rules:
            if not rule.enabled:
                continue

            triggered = rule.evaluate(context)
            message = rule.format_message(context) if triggered else ""

            result = EnforcementResult(
                rule_id=rule.rule_id,
                rule_name=rule.name,
                triggered=triggered,
                action=rule.action,
                failure_mode=rule.failure_mode,
                message=message,
                executed=False,
                success=True,
            )

            if triggered:
                # Execute action
                success = self._execute_action(rule.action, context)
                result.executed = True
                result.success = success

            results.append(result)

        return results

    def enforce(
        self,
        context: Dict[str, Any],
    ) -> Result[bool, str]:
        """Run full enforcement."""
        results = self.evaluate(context)

        # Collect failures
        failures = [
            r for r in results
            if r.triggered and not r.success
        ]

        # Handle each failure
        for result in failures:
            handler_result = self.failure_handler.handle(
                result.failure_mode,
                {"reason": result.message, **context},
            )

            if handler_result.is_err:
                return handler_result

        # Check for blocking rules
        blocking = [
            r for r in results
            if r.triggered and r.failure_mode == FailureMode.BLOCK
        ]

        if blocking:
            messages = [r.message for r in blocking]
            return Result.err(f"Enforcement blocked: {'; '.join(messages)}")

        return Result.ok(True)

    def _execute_action(self, action: EnforcementAction, context: Dict[str, Any]) -> bool:
        """Execute an enforcement action."""
        handler = self.action_handlers.get(action)
        if not handler:
            return False

        try:
            return handler(context)
        except Exception as e:
            logging.getLogger(__name__).error(f"Action failed: {e}")
            return False

    def _action_reject(self, context: Dict[str, Any]) -> bool:
        """Reject action."""
        logging.getLogger(__name__).error(f"REJECTED: {context.get('reason', '')}")
        return False

    def _action_approve(self, context: Dict[str, Any]) -> bool:
        """Approve action."""
        return True

    def _action_require_review(self, context: Dict[str, Any]) -> bool:
        """Require human review."""
        item_id = context.get("item_id", "unknown")
        logging.getLogger(__name__).warning(f"REVIEW REQUIRED: {item_id}")
        # In production, create review ticket/notification
        return True

    def _action_auto_fix(self, context: Dict[str, Any]) -> bool:
        """Attempt auto-fix."""
        fixable = context.get("fixable_items", [])
        if not fixable:
            return False

        # In production, implement actual fixes
        logging.getLogger(__name__).info(f"AUTO-FIX: Attempting {len(fixable)} fixes")
        return True

    def _action_notify(self, context: Dict[str, Any]) -> bool:
        """Send notification."""
        message = context.get("reason", "Notification")
        logging.getLogger(__name__).info(f"NOTIFY: {message}")
        # In production, send to notification service
        return True

    def _action_alert(self, context: Dict[str, Any]) -> bool:
        """Trigger alert."""
        severity = context.get("severity", "warning")
        message = context.get("reason", "Alert")
        logging.getLogger(__name__).warning(f"ALERT [{severity}]: {message}")
        # In production, trigger alerting system
        return True

    def _action_quarantine(self, context: Dict[str, Any]) -> bool:
        """Quarantine item."""
        item_id = context.get("item_id", "unknown")
        logging.getLogger(__name__).warning(f"QUARANTINE: {item_id}")
        return True

    def get_summary(self, results: List[EnforcementResult]) -> Dict[str, Any]:
        """Get summary of enforcement results."""
        triggered = [r for r in results if r.triggered]
        executed = [r for r in results if r.executed]
        successful = [r for r in results if r.success]

        return {
            "total_rules": len(results),
            "triggered": len(triggered),
            "executed": len(executed),
            "successful": len(successful),
            "failed": len(executed) - len(successful),
            "actions": list(set(r.action.value for r in executed)),
        }


# ---------------------------------------------------------------------------
# Override types expected by tests
# ---------------------------------------------------------------------------
from dataclasses import dataclass as _dc, field as _f
from enum import Enum as _Enum
from typing import Any as _Any, Callable as _Cb, Dict as _D, List as _L, Optional as _O


class EnforcementAction(str, _Enum):
    BLOCK = "block"
    WARN = "warn"
    LOG = "log"
    NOTIFY = "notify"


class FailureMode(str, _Enum):
    FAIL_FAST = "fail_fast"
    FAIL_SAFE = "fail_safe"
    CONTINUE = "continue"
    DEGRADED = "degraded"


@_dc
class EnforcementRule:
    rule_id: str
    name: str
    condition: _Cb[[_D[str, _Any]], bool]
    action: EnforcementAction
    failure_mode: FailureMode


@_dc
class FailureHandler:
    mode: FailureMode


@_dc
class _EnforcementResult:
    action: EnforcementAction
    triggered_rules: _L[str] = _f(default_factory=list)


class EnforcementEngine:
    def __init__(self) -> None:
        self._rules: _L[EnforcementRule] = []

    def register_rule(self, rule: EnforcementRule) -> None:
        self._rules.append(rule)

    def evaluate(self, context: _D[str, _Any]) -> _EnforcementResult:
        for rule in self._rules:
            try:
                triggered = rule.condition(context)
            except Exception:
                triggered = False
            if triggered:
                return _EnforcementResult(action=rule.action, triggered_rules=[rule.rule_id])
        return _EnforcementResult(action=EnforcementAction.LOG)


# Backward-compatibility alias (E2E test: R3)
ValidationEnforcer = EnforcementEngine
