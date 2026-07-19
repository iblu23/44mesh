"""
runtime/monitoring/alerts.py
Alert management system.

System 4.3: Production Readiness - Alerting
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

from runtime.interfaces import Result


class AlertSeverity(str, Enum):
    """Alert severity levels."""

    INFO = "info"
    WARNING = "warning"
    CRITICAL = "critical"


@dataclass
class Alert:
    """Alert instance."""

    alert_id: str
    rule_id: str
    severity: AlertSeverity
    message: str
    timestamp: float
    metric_name: str
    metric_value: float
    threshold: float
    acknowledged: bool = False


@dataclass
class AlertRule:
    """Alert rule definition."""

    rule_id: str
    name: str
    metric_name: str
    condition: str  # greater_than, less_than, equals
    threshold: float
    duration_seconds: int  # Must breach for this long
    severity: AlertSeverity
    message_template: str
    enabled: bool = True

    def evaluate(self, metric_value: float) -> bool:
        """Evaluate if metric breaches rule."""
        if not self.enabled:
            return False

        if self.condition == "greater_than":
            return metric_value > self.threshold
        elif self.condition == "less_than":
            return metric_value < self.threshold
        elif self.condition == "equals":
            return metric_value == self.threshold
        elif self.condition == "not_equals":
            return metric_value != self.threshold

        return False


@dataclass
class NotificationChannel:
    """Alert notification channel."""

    channel_id: str
    channel_type: str  # slack, email, pagerduty
    config: Dict[str, Any]
    enabled: bool = True


class AlertManager:
    """
    Alert management system.

    Manages:
    - Alert rule evaluation
    - Alert firing and deduplication
    - Notification dispatch
    - Escalation policies
    """

    def __init__(self) -> None:
        self._rules: Dict[str, AlertRule] = {}
        self._channels: Dict[str, NotificationChannel] = {}
        self._active_alerts: Dict[str, Alert] = {}
        self._alert_history: List[Alert] = []
        self._breach_start: Dict[str, float] = {}  # rule_id -> timestamp

    def add_rule(self, rule: AlertRule) -> None:
        """Add an alert rule."""
        self._rules[rule.rule_id] = rule

    def remove_rule(self, rule_id: str) -> bool:
        """Remove an alert rule."""
        if rule_id in self._rules:
            del self._rules[rule_id]
            return True
        return False

    def add_channel(self, channel: NotificationChannel) -> None:
        """Add a notification channel."""
        self._channels[channel.channel_id] = channel

    def evaluate_metrics(
        self,
        metrics: Dict[str, float],
    ) -> Result[List[Alert], Exception]:
        """
        Evaluate all rules against current metrics.

        Returns list of new alerts fired.
        """
        try:
            new_alerts = []
            current_time = time.time()

            for rule_id, rule in self._rules.items():
                metric_value = metrics.get(rule.metric_name)
                if metric_value is None:
                    continue

                is_breaching = rule.evaluate(metric_value)
                alert_key = f"{rule_id}:{rule.metric_name}"

                if is_breaching:
                    # Check if breach duration met
                    if alert_key not in self._breach_start:
                        self._breach_start[alert_key] = current_time

                    breach_duration = current_time - self._breach_start[alert_key]

                    if breach_duration >= rule.duration_seconds:
                        # Fire alert if not already active
                        if alert_key not in self._active_alerts:
                            alert = Alert(
                                alert_id=f"alert_{int(current_time)}_{rule_id}",
                                rule_id=rule_id,
                                severity=rule.severity,
                                message=rule.message_template.format(
                                    metric_value=metric_value,
                                    threshold=rule.threshold,
                                ),
                                timestamp=current_time,
                                metric_name=rule.metric_name,
                                metric_value=metric_value,
                                threshold=rule.threshold,
                            )
                            self._active_alerts[alert_key] = alert
                            self._alert_history.append(alert)
                            new_alerts.append(alert)

                            # Dispatch notifications
                            self._dispatch_alert(alert)
                else:
                    # Clear breach state
                    if alert_key in self._breach_start:
                        del self._breach_start[alert_key]

                    # Clear active alert if resolved
                    if alert_key in self._active_alerts:
                        del self._active_alerts[alert_key]

            return Result.ok(new_alerts)

        except Exception as e:
            return Result.err(e)

    def _dispatch_alert(self, alert: Alert) -> None:
        """Dispatch alert to notification channels."""
        for channel in self._channels.values():
            if not channel.enabled:
                continue

            try:
                if channel.channel_type == "slack":
                    self._send_slack(alert, channel.config)
                elif channel.channel_type == "email":
                    self._send_email(alert, channel.config)
                elif channel.channel_type == "pagerduty":
                    self._send_pagerduty(alert, channel.config)
            except Exception as exc:
                logging.warning(
                    "Alert send failed via %s for alert %s: %s",
                    channel.channel_type, alert.alert_id, exc
                )

    def _send_slack(self, alert: Alert, config: Dict[str, Any]) -> None:
        """Send Slack notification."""
        webhook_url = config.get("webhook_url")
        if not webhook_url:
            return

        # In real implementation, would make HTTP POST
        # For now, just log
        print(f"[Slack Alert] {alert.severity.value.upper()}: {alert.message}")

    def _send_email(self, alert: Alert, config: Dict[str, Any]) -> None:
        """Send email notification."""
        recipients = config.get("recipients", [])
        if not recipients:
            return

        print(f"[Email Alert] To: {recipients} - {alert.severity.value.upper()}: {alert.message}")

    def _send_pagerduty(self, alert: Alert, config: Dict[str, Any]) -> None:
        """Send PagerDuty notification."""
        if alert.severity != AlertSeverity.CRITICAL:
            return  # Only critical alerts to PagerDuty

        integration_key = config.get("integration_key")
        if not integration_key:
            return

        print(f"[PagerDuty Alert] CRITICAL: {alert.message}")

    def acknowledge_alert(self, alert_id: str) -> bool:
        """Acknowledge an alert."""
        for alert in self._active_alerts.values():
            if alert.alert_id == alert_id:
                alert.acknowledged = True
                return True
        return False

    def resolve_alert(self, alert_key: str) -> bool:
        """Manually resolve an alert."""
        if alert_key in self._active_alerts:
            del self._active_alerts[alert_key]
            if alert_key in self._breach_start:
                del self._breach_start[alert_key]
            return True
        return False

    def get_active_alerts(
        self,
        severity: Optional[AlertSeverity] = None,
    ) -> List[Alert]:
        """Get currently active alerts."""
        alerts = list(self._active_alerts.values())

        if severity:
            alerts = [a for a in alerts if a.severity == severity]

        return sorted(alerts, key=lambda a: a.timestamp, reverse=True)

    def get_alert_history(
        self,
        hours: int = 24,
        severity: Optional[AlertSeverity] = None,
    ) -> List[Alert]:
        """Get alert history."""
        cutoff = time.time() - (hours * 3600)

        history = [a for a in self._alert_history if a.timestamp >= cutoff]

        if severity:
            history = [a for a in history if a.severity == severity]

        return sorted(history, key=lambda a: a.timestamp, reverse=True)

    def create_default_rules(self) -> List[AlertRule]:
        """Create default alert rules."""
        return [
            AlertRule(
                rule_id="high_error_rate",
                name="High Error Rate",
                metric_name="execution_errors_rate",
                condition="greater_than",
                threshold=5.0,
                duration_seconds=300,
                severity=AlertSeverity.CRITICAL,
                message_template="Error rate is {metric_value:.1f}% (threshold: {threshold}%)",
            ),
            AlertRule(
                rule_id="high_latency",
                name="High Execution Latency",
                metric_name="execution_duration_p95",
                condition="greater_than",
                threshold=5000.0,
                duration_seconds=600,
                severity=AlertSeverity.WARNING,
                message_template="P95 latency is {metric_value:.0f}ms (threshold: {threshold}ms)",
            ),
            AlertRule(
                rule_id="memory_pressure",
                name="Memory Pressure",
                metric_name="memory_usage_percent",
                condition="greater_than",
                threshold=85.0,
                duration_seconds=300,
                severity=AlertSeverity.WARNING,
                message_template="Memory usage is {metric_value:.1f}% (threshold: {threshold}%)",
            ),
            AlertRule(
                rule_id="low_agent_availability",
                name="Low Agent Availability",
                metric_name="healthy_agents_count",
                condition="less_than",
                threshold=3.0,
                duration_seconds=180,
                severity=AlertSeverity.CRITICAL,
                message_template="Only {metric_value:.0f} agents healthy (threshold: {threshold})",
            ),
        ]
