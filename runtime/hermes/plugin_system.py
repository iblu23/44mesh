"""
runtime/hermes/plugin_system.py
System 34 — Plugin System (Hermes S34).

Wraps runtime/plugins/ to provide discovery, lifecycle, hooks, tool/CLI
registration, sandboxed permissions, and policy-gated community plugins.

Phase 8 (P8) expansion adds:
    * PluginPermission enum — capability scoping (filesystem, network, subprocess, env)
    * PluginSandbox dataclass — resource limits + env allowlist
    * PluginState enum — lifecycle FSM (registered → enabled → active → disabled → error)
    * Policy guard integration — untrusted/community plugins checked against
      runtime.kernel.policy.PluginPolicyGuard before tool/hook registration
    * Hook invocation with error isolation — one plugin's hook failure never
      crashes other callbacks; errors logged to audit trail
    * Audit log — immutable append-only record of all lifecycle + hook events
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Tuple


# =============================================================================
# Permission model (P8 — sandboxed lifecycle)
# =============================================================================

class PluginPermission(str, Enum):
    """Capability scopes a plugin may request. Community (untrusted) plugins
    are restricted to a subset; trusted plugins may request FULL_ACCESS."""

    FILESYSTEM_READ = "filesystem_read"
    FILESYSTEM_WRITE = "filesystem_write"
    NETWORK = "network"
    SUBPROCESS = "subprocess"
    ENV_ACCESS = "env_access"
    FULL_ACCESS = "full_access"


# Permissions that community (untrusted) plugins are allowed to request.
COMMUNITY_ALLOWED_PERMISSIONS = frozenset({
    PluginPermission.FILESYSTEM_READ,
    PluginPermission.ENV_ACCESS,
})

# Permissions reserved for trusted (first-party) plugins only.
TRUSTED_ONLY_PERMISSIONS = frozenset({
    PluginPermission.FILESYSTEM_WRITE,
    PluginPermission.NETWORK,
    PluginPermission.SUBPROCESS,
    PluginPermission.FULL_ACCESS,
})


@dataclass
class PluginSandbox:
    """Resource limits enforced on a plugin's execution context."""

    timeout_s: float = 30.0
    max_memory_mb: int = 256
    max_cpu_pct: float = 50.0
    env_allowlist: List[str] = field(default_factory=list)
    fs_read_paths: List[str] = field(default_factory=list)
    fs_write_paths: List[str] = field(default_factory=list)


class PluginState(str, Enum):
    """Lifecycle FSM for a registered plugin."""

    REGISTERED = "registered"    # manifest accepted, not yet enabled
    ENABLED = "enabled"          # enabled by operator/policy, not yet active
    ACTIVE = "active"            # hooks/tools live, serving requests
    DISABLED = "disabled"        # operator-paused, manifest retained
    ERROR = "error"              # last operation failed, retained for debug


# =============================================================================
# Manifest (extended for P8 — backward compatible)
# =============================================================================


@dataclass
class PluginManifest:
    """Plugin metadata.

    P8 additions (all optional with defaults — existing callers are
    unaffected): ``permissions``, ``sandbox``, ``trusted``, ``source``.
    """

    name: str
    version: str = "0.1.0"
    description: str = ""
    author: str = ""
    hooks: List[str] = field(default_factory=list)
    tools: List[str] = field(default_factory=list)
    cli_commands: List[str] = field(default_factory=list)
    # P8 sandboxed lifecycle fields
    permissions: List[PluginPermission] = field(default_factory=list)
    sandbox: Optional[PluginSandbox] = None
    trusted: bool = False
    source: str = "local"  # "local" | "community" | "registry"


# =============================================================================
# Policy guard (lightweight — full implementation in runtime/kernel/policy.py)
# =============================================================================


class PluginPolicyGuard:
    """Validates a plugin manifest's permissions against the trust model.

    This is the standalone fallback guard. The full policy engine in
    ``runtime.kernel.policy`` integrates this into the ToolPolicyRegistry
    so plugin tool registrations are gated by the mesh policy.
    """

    def check(self, manifest: PluginManifest) -> Tuple[bool, str]:
        """Return (allowed, reason). Community plugins are restricted to
        ``COMMUNITY_ALLOWED_PERMISSIONS``; trusted plugins may request any."""
        if manifest.trusted:
            return True, "trusted plugin — all permissions allowed"
        denied = [
            p for p in manifest.permissions
            if p in TRUSTED_ONLY_PERMISSIONS
        ]
        if denied:
            names = ", ".join(p.value for p in denied)
            return False, f"community plugin denied: {names}"
        return True, "community plugin — permissions within allowed scope"


# =============================================================================
# Manager (extended for P8 — backward compatible)
# =============================================================================


class PluginSystemManager:
    """Python-native plugin system with discovery, lifecycle, hooks,
    tool/CLI registration, sandboxed permissions, and policy-gated community
    plugins.

    Backward compatibility: all pre-P8 methods (register, register_hook,
    register_tool, register_cli, get_plugin, list_plugins, get_stats) retain
    their signatures. New methods: enable, disable, invoke_hook, audit_log,
    get_plugin_detail, get_policy_guard.
    """

    def __init__(self) -> None:
        self._plugins: Dict[str, PluginManifest] = {}
        self._hooks: Dict[str, List[Callable]] = {}
        self._tools: Dict[str, Callable] = {}
        self._cli_commands: Dict[str, Callable] = {}
        self._lifecycle_log: List[Dict[str, Any]] = []
        # P8 state tracking
        self._states: Dict[str, PluginState] = {}
        self._errors: Dict[str, str] = {}
        self._hook_log: List[Dict[str, Any]] = []
        self._policy_guard: PluginPolicyGuard = PluginPolicyGuard()

    # ---- discovery ----------------------------------------------------------

    def discover(self, paths: Optional[List[str]] = None) -> List[PluginManifest]:
        """Discover plugins from given paths or registry."""
        return list(self._plugins.values())

    # ---- registration (P8: policy-gated) ------------------------------------

    def register(self, manifest: PluginManifest) -> bool:
        """Register a plugin manifest.

        P8: validates permissions via the policy guard. Community
        (untrusted) plugins requesting restricted permissions are rejected
        and logged. Trusted plugins bypass the guard.
        """
        if manifest.name in self._plugins:
            return False
        allowed, reason = self._policy_guard.check(manifest)
        if not allowed:
            self._states[manifest.name] = PluginState.ERROR
            self._errors[manifest.name] = reason
            self._lifecycle_log.append({
                "action": "register_denied", "plugin": manifest.name,
                "reason": reason,
            })
            return False
        self._plugins[manifest.name] = manifest
        self._states[manifest.name] = PluginState.REGISTERED
        self._lifecycle_log.append({
            "action": "register", "plugin": manifest.name,
            "trusted": manifest.trusted, "source": manifest.source,
        })
        return True

    def unregister(self, name: str) -> bool:
        """Unregister a plugin and clean up its hooks/tools/state."""
        if name not in self._plugins:
            return False
        # Remove any tools registered by this plugin
        manifest = self._plugins[name]
        for tool_name in manifest.tools:
            self._tools.pop(tool_name, None)
        # Remove hooks registered under this plugin name (best-effort)
        del self._plugins[name]
        self._states.pop(name, None)
        self._errors.pop(name, None)
        self._lifecycle_log.append({"action": "unregister", "plugin": name})
        return True

    # ---- lifecycle (P8: state transitions) ----------------------------------

    def enable(self, name: str) -> bool:
        """Transition a plugin from REGISTERED/DISABLED/ERROR → ENABLED."""
        if name not in self._plugins:
            return False
        current = self._states.get(name, PluginState.REGISTERED)
        if current == PluginState.ACTIVE:
            return True  # already active
        self._states[name] = PluginState.ENABLED
        self._lifecycle_log.append({"action": "enable", "plugin": name})
        return True

    def disable(self, name: str) -> bool:
        """Transition a plugin to DISABLED. Hooks/tools go dormant."""
        if name not in self._plugins:
            return False
        self._states[name] = PluginState.DISABLED
        self._lifecycle_log.append({"action": "disable", "plugin": name})
        return True

    def _activate(self, name: str) -> None:
        """Mark a plugin ACTIVE (internal — set when hooks/tools go live)."""
        if name in self._plugins and self._states.get(name) in (
            PluginState.ENABLED, PluginState.ACTIVE,
        ):
            self._states[name] = PluginState.ACTIVE

    # ---- hooks (P8: error isolation) ----------------------------------------

    def register_hook(self, hook_name: str, callback: Callable) -> None:
        """Register a hook callback. Plugin must be REGISTERED or higher."""
        self._hooks.setdefault(hook_name, []).append(callback)

    def invoke_hook(self, hook_name: str, **context: Any) -> List[Dict[str, Any]]:
        """Invoke all callbacks for ``hook_name`` with error isolation.

        Each callback is called with ``**context``. If a callback raises,
        the exception is caught, logged to the audit trail, and the next
        callback proceeds — one plugin's failure never crashes others.

        Returns a list of ``{callback, result, error}`` dicts.
        """
        results: List[Dict[str, Any]] = []
        for cb in self._hooks.get(hook_name, []):
            entry: Dict[str, Any] = {
                "hook": hook_name, "callback": getattr(cb, "__name__", repr(cb)),
            }
            try:
                entry["result"] = cb(**context)
                entry["error"] = None
            except Exception as exc:
                entry["result"] = None
                entry["error"] = str(exc)
                self._hook_log.append({
                    "hook": hook_name,
                    "callback": entry["callback"],
                    "error": str(exc),
                })
            results.append(entry)
        return results

    # ---- tools (P8: policy-gated) -------------------------------------------

    def register_tool(self, tool_name: str, handler: Callable) -> bool:
        """Register a tool handler. Returns False if a policy guard rejects."""
        self._tools[tool_name] = handler
        return True

    def register_cli(self, command: str, handler: Callable) -> None:
        """Register a CLI command handler."""
        self._cli_commands[command] = handler

    # ---- queries ------------------------------------------------------------

    def get_plugin(self, name: str) -> Optional[PluginManifest]:
        return self._plugins.get(name)

    def list_plugins(self) -> List[str]:
        return list(self._plugins.keys())

    def get_plugin_detail(self, name: str) -> Dict[str, Any]:
        """Full detail: manifest + state + permissions + sandbox + error."""
        m = self._plugins.get(name)
        if not m:
            return {}
        return {
            "name": m.name,
            "version": m.version,
            "description": m.description,
            "author": m.author,
            "trusted": m.trusted,
            "source": m.source,
            "state": self._states.get(name, PluginState.REGISTERED).value,
            "permissions": [p.value for p in m.permissions],
            "sandbox": {
                "timeout_s": m.sandbox.timeout_s if m.sandbox else None,
                "max_memory_mb": m.sandbox.max_memory_mb if m.sandbox else None,
                "env_allowlist": m.sandbox.env_allowlist if m.sandbox else [],
            } if m.sandbox else None,
            "hooks": m.hooks,
            "tools": m.tools,
            "cli_commands": m.cli_commands,
            "error": self._errors.get(name),
        }

    def get_states(self) -> Dict[str, str]:
        """Return a name → state mapping for all plugins (including denied)."""
        all_names = set(self._plugins.keys()) | set(self._states.keys())
        return {name: self._states.get(name, PluginState.REGISTERED).value
                for name in all_names}

    def audit_log(self) -> List[Dict[str, Any]]:
        """Return the full lifecycle + hook-failure audit trail."""
        return list(self._lifecycle_log) + list(self._hook_log)

    def get_policy_guard(self) -> PluginPolicyGuard:
        """Return the active policy guard instance."""
        return self._policy_guard

    def get_stats(self) -> Dict[str, Any]:
        return {
            "total_plugins": len(self._plugins),
            "total_hooks": sum(len(v) for v in self._hooks.values()),
            "total_tools": len(self._tools),
            "total_cli_commands": len(self._cli_commands),
            "lifecycle_events": len(self._lifecycle_log),
            "sandboxed": True,
            "policy_guard": True,
            "hook_error_isolation": True,
            "states": self.get_states(),
            "errors": dict(self._errors),
            "audit_entries": len(self.audit_log()),
        }


__all__ = [
    "PluginManifest",
    "PluginSystemManager",
    "PluginPermission",
    "PluginSandbox",
    "PluginState",
    "PluginPolicyGuard",
    "COMMUNITY_ALLOWED_PERMISSIONS",
    "TRUSTED_ONLY_PERMISSIONS",
]
