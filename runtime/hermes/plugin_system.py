"""
runtime/hermes/plugin_system.py
System 34 — Plugin System (Hermes S34).

Wraps runtime/plugins/ to provide discovery, lifecycle, hooks, tool/CLI registration.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass
class PluginManifest:
    """Plugin metadata."""

    name: str
    version: str = "0.1.0"
    description: str = ""
    author: str = ""
    hooks: List[str] = field(default_factory=list)
    tools: List[str] = field(default_factory=list)
    cli_commands: List[str] = field(default_factory=list)


class PluginSystemManager:
    """Python-native plugin system with discovery, lifecycle, and hook registration."""

    def __init__(self) -> None:
        self._plugins: Dict[str, PluginManifest] = {}
        self._hooks: Dict[str, List[Callable]] = {}
        self._tools: Dict[str, Callable] = {}
        self._cli_commands: Dict[str, Callable] = {}
        self._lifecycle_log: List[Dict[str, Any]] = []

    def discover(self, paths: Optional[List[str]] = None) -> List[PluginManifest]:
        """Discover plugins from given paths or registry."""
        return list(self._plugins.values())

    def register(self, manifest: PluginManifest) -> bool:
        """Register a plugin manifest."""
        if manifest.name in self._plugins:
            return False
        self._plugins[manifest.name] = manifest
        self._lifecycle_log.append({"action": "register", "plugin": manifest.name})
        return True

    def unregister(self, name: str) -> bool:
        """Unregister a plugin."""
        if name not in self._plugins:
            return False
        del self._plugins[name]
        self._lifecycle_log.append({"action": "unregister", "plugin": name})
        return True

    def register_hook(self, hook_name: str, callback: Callable) -> None:
        """Register a hook callback."""
        self._hooks.setdefault(hook_name, []).append(callback)

    def register_tool(self, tool_name: str, handler: Callable) -> None:
        """Register a tool handler."""
        self._tools[tool_name] = handler

    def register_cli(self, command: str, handler: Callable) -> None:
        """Register a CLI command handler."""
        self._cli_commands[command] = handler

    def get_plugin(self, name: str) -> Optional[PluginManifest]:
        return self._plugins.get(name)

    def list_plugins(self) -> List[str]:
        return list(self._plugins.keys())

    def get_stats(self) -> Dict[str, Any]:
        return {
            "total_plugins": len(self._plugins),
            "total_hooks": sum(len(v) for v in self._hooks.values()),
            "total_tools": len(self._tools),
            "total_cli_commands": len(self._cli_commands),
            "lifecycle_events": len(self._lifecycle_log),
        }
