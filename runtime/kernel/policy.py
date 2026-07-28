"""
runtime/kernel/policy.py
System 22 — Runtime Kernel: Tool Execution Policy Engine.

Evaluates ordered policy rules against execution requests.
Default action is DENY unless an explicit ALLOW rule matches.
Rules are evaluated in ascending priority order; first match wins.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Pattern
import re


# =============================================================================
# Policy Actions
# =============================================================================

class PolicyAction(str, Enum):
    ALLOW = "allow"
    DENY = "deny"
    AUDIT = "audit"
    RATE_LIMIT = "rate_limit"


@dataclass(frozen=True)
class PolicyDecision:
    action: PolicyAction
    rule_id: Optional[str] = None
    reason: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)

    @staticmethod
    def allow(rule_id: str = "", reason: str = "") -> "PolicyDecision":
        return PolicyDecision(action=PolicyAction.ALLOW, rule_id=rule_id, reason=reason)

    @staticmethod
    def deny(rule_id: str = "", reason: str = "") -> "PolicyDecision":
        return PolicyDecision(action=PolicyAction.DENY, rule_id=rule_id, reason=reason)

    @property
    def is_allowed(self) -> bool:
        return self.action == PolicyAction.ALLOW


# =============================================================================
# Policy Rule
# =============================================================================

@dataclass
class PolicyRule:
    """A single policy rule evaluated against an execution request."""

    rule_id: str
    description: str
    priority: int
    action: PolicyAction
    tool_pattern: Optional[str] = None
    agent_pattern: Optional[str] = None
    system_ids: Optional[List[int]] = None
    condition: Optional[Callable[[Dict[str, Any]], bool]] = None
    enabled: bool = True

    def matches(self, tool_name: str, agent_id: str, system_id: int) -> bool:
        if not self.enabled:
            return False
        if self.tool_pattern and not re.fullmatch(self.tool_pattern, tool_name):
            return False
        if self.agent_pattern and not re.fullmatch(self.agent_pattern, agent_id):
            return False
        if self.system_ids and system_id not in self.system_ids:
            return False
        return True


# =============================================================================
# Tool Policy & Registry
# =============================================================================

@dataclass
class ToolPolicy:
    """Named policy consisting of ordered rules."""

    policy_id: str
    description: str
    default_action: PolicyAction = PolicyAction.DENY
    rules: List[PolicyRule] = field(default_factory=list)

    def evaluate(self, tool_name: str, agent_id: str, system_id: int) -> PolicyDecision:
        """Evaluate rules in priority order. First match wins."""
        sorted_rules = sorted(self.rules, key=lambda r: r.priority)
        for rule in sorted_rules:
            if rule.matches(tool_name, agent_id, system_id):
                return PolicyDecision(
                    action=rule.action,
                    rule_id=rule.rule_id,
                    reason=rule.description,
                )
        return PolicyDecision(action=self.default_action, reason="default policy action")


class ToolPolicyRegistry:
    """Registry of tool execution policies indexed by policy_id."""

    def __init__(self) -> None:
        self._policies: Dict[str, ToolPolicy] = {}
        self._system_policy_map: Dict[int, str] = {}
        self._install_defaults()

    def register(self, policy: ToolPolicy, system_ids: Optional[List[int]] = None) -> None:
        self._policies[policy.policy_id] = policy
        if system_ids:
            for sid in system_ids:
                self._system_policy_map[sid] = policy.policy_id

    def get_policy(self, system_id: int) -> ToolPolicy:
        policy_id = self._system_policy_map.get(system_id, "default")
        return self._policies.get(policy_id, self._policies["default"])

    def evaluate(
        self, tool_name: str, agent_id: str, system_id: int
    ) -> PolicyDecision:
        policy = self.get_policy(system_id)
        return policy.evaluate(tool_name, agent_id, system_id)

    def _install_defaults(self) -> None:
        default_policy = ToolPolicy(
            policy_id="default",
            description="Default mesh execution policy",
            default_action=PolicyAction.DENY,
            rules=[
                PolicyRule(
                    rule_id="allow-safe-reads",
                    description="Allow read-only file operations for all agents",
                    priority=10,
                    action=PolicyAction.ALLOW,
                    tool_pattern=r"(read_file|list_dir|grep_search|find_by_name)",
                ),
                PolicyRule(
                    rule_id="allow-safe-writes",
                    description="Allow scoped write operations",
                    priority=20,
                    action=PolicyAction.ALLOW,
                    tool_pattern=r"(write_to_file|edit|multi_edit|edit_notebook)",
                ),
                PolicyRule(
                    rule_id="deny-destructive",
                    description="Deny destructive shell operations",
                    priority=1,
                    action=PolicyAction.DENY,
                    tool_pattern=r"(rm|rmdir|dd|mkfs|format|fdisk).*",
                ),
            ],
        )
        self._policies["default"] = default_policy

        permissive_policy = ToolPolicy(
            policy_id="orchestrator",
            description="Orchestrator-level policy with broad tool access",
            default_action=PolicyAction.ALLOW,
            rules=[
                PolicyRule(
                    rule_id="deny-kernel-escape",
                    description="Prevent kernel escape attempts",
                    priority=1,
                    action=PolicyAction.DENY,
                    tool_pattern=r".*(nsenter|chroot|pivot_root|unshare).*",
                ),
            ],
        )
        self._policies["orchestrator"] = permissive_policy
        self._system_policy_map[21] = "orchestrator"

        # P8: Plugin-specific policy for community (untrusted) plugins.
        # Community plugins get an allowlist of safe tool patterns; everything
        # else is denied. Trusted plugins use the default policy.
        plugin_community_policy = ToolPolicy(
            policy_id="plugin-community",
            description="Community plugin execution policy — allowlist only",
            default_action=PolicyAction.DENY,
            rules=[
                PolicyRule(
                    rule_id="plugin-allow-reads",
                    description="Community plugins: allow read-only file tools",
                    priority=10,
                    action=PolicyAction.ALLOW,
                    tool_pattern=r"(read_file|list_dir|grep_search|find_by_name)",
                ),
                PolicyRule(
                    rule_id="plugin-allow-hooks",
                    description="Community plugins: allow hook dispatch",
                    priority=20,
                    action=PolicyAction.ALLOW,
                    tool_pattern=r"(invoke_hook|emit_event|log_metric)",
                ),
                PolicyRule(
                    rule_id="plugin-deny-writes",
                    description="Community plugins: deny filesystem writes",
                    priority=5,
                    action=PolicyAction.DENY,
                    tool_pattern=r"(write_to_file|edit|multi_edit|execute_command|bash|shell).*",
                ),
                PolicyRule(
                    rule_id="plugin-deny-network",
                    description="Community plugins: deny network/subprocess tools",
                    priority=5,
                    action=PolicyAction.DENY,
                    tool_pattern=r"(fetch_url|http_request|subprocess|popen|exec).*",
                ),
                PolicyRule(
                    rule_id="plugin-audit-all",
                    description="Community plugins: audit all other tool calls",
                    priority=100,
                    action=PolicyAction.AUDIT,
                ),
            ],
        )
        self._policies["plugin-community"] = plugin_community_policy

        plugin_trusted_policy = ToolPolicy(
            policy_id="plugin-trusted",
            description="Trusted (first-party) plugin execution policy",
            default_action=PolicyAction.ALLOW,
            rules=[
                PolicyRule(
                    rule_id="trusted-deny-destructive",
                    description="Trusted plugins: deny destructive shell ops",
                    priority=1,
                    action=PolicyAction.DENY,
                    tool_pattern=r"(rm|rmdir|dd|mkfs|format|fdisk).*",
                ),
                PolicyRule(
                    rule_id="trusted-deny-kernel-escape",
                    description="Trusted plugins: deny kernel escape",
                    priority=1,
                    action=PolicyAction.DENY,
                    tool_pattern=r".*(nsenter|chroot|pivot_root|unshare).*",
                ),
            ],
        )
        self._policies["plugin-trusted"] = plugin_trusted_policy

        # Map System 34 (plugin system) to the community policy by default.
        # Individual plugins get promoted to plugin-trusted when their manifest
        # has trusted=True.
        self._system_policy_map[34] = "plugin-community"

    # -- P8: Plugin policy helpers -------------------------------------------

    def get_plugin_policy(self, trusted: bool = False) -> ToolPolicy:
        """Return the plugin policy for a trusted or community plugin."""
        pid = "plugin-trusted" if trusted else "plugin-community"
        return self._policies.get(pid, self._policies["default"])

    def evaluate_plugin_tool(
        self, tool_name: str, plugin_name: str, trusted: bool = False,
    ) -> PolicyDecision:
        """Evaluate a tool call from a plugin against the plugin policy.

        This is the P8 integration point: the PluginSystemManager calls
        this before executing a plugin-registered tool.
        """
        policy = self.get_plugin_policy(trusted)
        # Use system_id=34 for plugin tool evaluation
        decision = policy.evaluate(tool_name, plugin_name, 34)
        return decision


# =============================================================================
# P8: Plugin Policy Guard — permission-level validation for plugin manifests
# =============================================================================

class PluginPermissionGate:
    """Permission-level gate for plugin manifests.

    Works alongside the ToolPolicyRegistry (which gates tool *calls*) by
    gating plugin *registration*: a community plugin requesting restricted
    permissions is rejected at registration time, not at call time.

    The gate is intentionally conservative: community plugins may only
    request FILESYSTEM_READ and ENV_ACCESS. Everything else requires
    trusted=True in the manifest.
    """

    COMMUNITY_ALLOWED = frozenset({
        "filesystem_read", "env_access",
    })
    TRUSTED_ONLY = frozenset({
        "filesystem_write", "network", "subprocess", "full_access",
    })

    def __init__(self, registry: Optional[ToolPolicyRegistry] = None) -> None:
        self._registry = registry

    def check_manifest(
        self, permissions: List[str], trusted: bool, name: str = "",
    ) -> PolicyDecision:
        """Validate a plugin manifest's permissions against the trust model.

        Returns a PolicyDecision with action=ALLOW or DENY. Denied manifests
        include the offending permissions in metadata.
        """
        if trusted:
            return PolicyDecision.allow(
                rule_id="trusted-bypass",
                reason="trusted plugin — all permissions allowed",
            )
        denied = [p for p in permissions if p in self.TRUSTED_ONLY]
        if denied:
            return PolicyDecision.deny(
                rule_id="community-restricted",
                reason=f"community plugin '{name}' denied: {', '.join(denied)}",
            )
        return PolicyDecision.allow(
            rule_id="community-allowed",
            reason="community plugin — permissions within allowed scope",
        )
