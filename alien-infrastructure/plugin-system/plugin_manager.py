"""
ALIEN Plugin System — Python PluginManager

Central orchestrator for discovering, loading, managing, and tearing down
plugins in the Python runtime. Mirrors the TypeScript PluginManager
architecture and maintains feature parity.

Design:
  - Singleton pattern (get_instance())
  - Discovers plugins from file-system directories and Python entry points
  - Uses importlib for dynamic module loading
  - Priority-based hook execution with abort/modify support
  - Error isolation — one plugin failure never cascades
  - Thread-safe for concurrent agent operations

Usage:
    from alien_infrastructure.plugin_system.plugin_manager import PluginManager

    pm = PluginManager.get_instance()
    manifests = await pm.discover_plugins()
    plugin = await pm.load_plugin("my-plugin-id")
    result = await pm.run_hook("preToolCall", {"toolName": "search"})
"""

from __future__ import annotations

import importlib
import importlib.metadata
import json
import logging
import os
import pathlib
import sys
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Optional

from .plugin_context import HookEvent, PluginContext, PriorityHandler, ToolSchema

# ─── Logger ─────────────────────────────────────────────────────────────────────

logger = logging.getLogger("alien.plugin.manager")


# ─── Data Types ─────────────────────────────────────────────────────────────────


@dataclass
class PluginManifest:
    """Plugin manifest — mirrors TypeScript PluginManifest interface.

    Attributes:
        id: Globally unique plugin identifier.
        name: Human-readable name.
        version: Semantic version string.
        description: One-line description.
        author: Original author/org.
        license: SPDX license identifier.
        entry_point: Module path to import (e.g. "my_plugin.main").
        hooks: Hook types this plugin declares interest in.
        tools: Tool names this plugin exposes.
        requires: IDs of plugins this plugin depends on.
        priority: Load priority (lower = first, default 100).
    """

    id: str
    name: str
    version: str
    description: str
    author: Optional[str] = None
    license: Optional[str] = None
    entry_point: str = ""
    hooks: Optional[list[str]] = None
    tools: Optional[list[str]] = None
    requires: Optional[list[str]] = None
    priority: int = 100


@dataclass
class LoadedPlugin:
    """Internal representation of a fully loaded and registered plugin."""

    id: str
    manifest: PluginManifest
    module: Any
    context: PluginContext
    status: str = "loaded"  # loaded | active | error | disabled
    error: Optional[Exception] = None
    loaded_at: str = field(default_factory=lambda: time.strftime(
        "%Y-%m-%dT%H:%M:%S.000Z", time.gmtime()
    ))


@dataclass
class DiscoverySource:
    """Where to look for plugins.

    Attributes:
        type: Source type ('user', 'project', 'pip', 'npm').
        path: Filesystem path or package scope.
        enabled: Whether this source is active.
    """

    type: str  # 'user' | 'project' | 'pip' | 'npm'
    path: str
    enabled: bool = True


@dataclass
class PluginConfig:
    """Global plugin system configuration."""

    sources: list[DiscoverySource] = field(default_factory=lambda: [
        DiscoverySource(type="user", path="~/.config/opencode/plugins/"),
        DiscoverySource(type="project", path=".opencode/plugins/"),
        DiscoverySource(type="pip", path=""),
        DiscoverySource(type="npm", path=""),
    ])
    auto_discover: bool = True
    max_plugins: int = 50
    allow_modify_core: bool = False
    log_level: str = "info"


# ─── PluginManager ──────────────────────────────────────────────────────────────


class PluginManager:
    """Singleton manager for the ALIEN Python plugin system.

    Thread-safe for concurrent use. All public async methods can be
    safely called from multiple asyncio tasks.
    """

    _instance: Optional["PluginManager"] = None
    _instance_lock = __import__("threading").Lock()

    def __init__(self, config: Optional[PluginConfig] = None) -> None:
        """Internal — use get_instance() instead."""
        self._config = config or PluginConfig()
        self._plugins: dict[str, LoadedPlugin] = {}
        self._hooks: dict[str, list[PriorityHandler]] = {}
        self._tools: dict[str, dict[str, Any]] = {}  # name -> {plugin_id, schema, handler}
        self._cli_commands: dict[str, dict[str, Any]] = {}  # name -> {plugin_id, handler, description}
        self._manifests: dict[str, PluginManifest] = {}
        self._discovered = False

    # ─── Singleton ─────────────────────────────────────────────────────────

    @classmethod
    def get_instance(cls, config: Optional[PluginConfig] = None) -> "PluginManager":
        """Get or create the singleton PluginManager instance."""
        if cls._instance is None:
            with cls._instance_lock:
                if cls._instance is None:
                    cls._instance = cls(config)
        elif config is not None:
            cls._instance._merge_config(config)
        return cls._instance

    @classmethod
    def reset_instance(cls) -> None:
        """Reset the singleton (useful for testing)."""
        with cls._instance_lock:
            cls._instance = None

    def _merge_config(self, config: PluginConfig) -> None:
        """Merge partial config into the current configuration."""
        if config.sources:
            self._config.sources = config.sources
        if config.auto_discover != self._config.auto_discover:
            self._config.auto_discover = config.auto_discover
        if config.max_plugins != self._config.max_plugins:
            self._config.max_plugins = config.max_plugins
        self._config.allow_modify_core = config.allow_modify_core
        if config.log_level:
            self._config.log_level = config.log_level

    # ─── Discovery ─────────────────────────────────────────────────────────

    async def discover_plugins(self) -> list[PluginManifest]:
        """Scan all configured sources for plugin manifests.

        Returns a list of newly discovered manifests. Previously
        discovered manifests are not re-returned unless re-scanned.
        """
        all_manifests: list[PluginManifest] = []

        for source in self._config.sources:
            try:
                manifests = await self._discover_from_source(source)
                for manifest in manifests:
                    if manifest.id not in self._manifests:
                        self._manifests[manifest.id] = manifest
                        all_manifests.append(manifest)
                        logger.info(
                            "Discovered plugin: %s@%s (%s)",
                            manifest.id, manifest.version, manifest.name,
                        )
            except Exception as exc:
                logger.warning(
                    "Discovery error on source %s:%s — %s",
                    source.type, source.path, exc,
                )

        self._discovered = True
        return all_manifests

    async def discover_plugins_once(self) -> list[PluginManifest]:
        """Idempotent discovery — only scans once.

        Returns all manifests (cached after first scan).
        """
        if self._discovered:
            return list(self._manifests.values())
        return await self.discover_plugins()

    async def _discover_from_source(
        self, source: DiscoverySource,
    ) -> list[PluginManifest]:
        """Route discovery to the appropriate handler based on source type."""
        if not source.enabled:
            return []

        handler_map = {
            "user": self._discover_from_directory,
            "project": self._discover_from_directory,
            "pip": self._discover_from_pip,
            "npm": self._discover_from_npm,
        }

        handler = handler_map.get(source.type)
        if handler is None:
            logger.warning("Unknown discovery source type: %s", source.type)
            return []

        if source.type == "user":
            resolved = _resolve_user_path(source.path)
            return await handler(resolved)
        elif source.type == "project":
            resolved = _resolve_project_path(source.path)
            return await handler(resolved)
        else:
            return await handler(source.path)

    # ── Directory Discovery ────────────────────────────────────────────────

    async def _discover_from_directory(
        self, directory: str,
    ) -> list[PluginManifest]:
        """Scan a directory for plugin manifests (plugin.json, plugin.yaml)."""
        path = pathlib.Path(directory)

        if not path.exists() or not path.is_dir():
            logger.debug("Directory does not exist, skipping: %s", directory)
            return []

        results: list[PluginManifest] = []

        for entry in sorted(path.iterdir()):
            if not entry.is_dir():
                continue
            if entry.name.startswith(".") or entry.name == "node_modules":
                continue

            manifest = await self._load_manifest_from_dir(str(entry))
            if manifest is not None:
                results.append(manifest)

        return results

    async def _load_manifest_from_dir(
        self, directory: str,
    ) -> Optional[PluginManifest]:
        """Try to load a plugin manifest from a directory."""
        dir_path = pathlib.Path(directory)

        for filename in ("plugin.json", "plugin.yaml", "plugin.yml", "package.json"):
            file_path = dir_path / filename
            if not file_path.exists():
                continue

            try:
                text = file_path.read_text(encoding="utf-8")

                if filename.endswith(".yaml") or filename.endswith(".yml"):
                    manifest = _parse_yaml_manifest(text, directory)
                elif filename == "package.json":
                    data = json.loads(text)
                    pkg = data.get("amcPlugin", data)
                    manifest = _validate_manifest(pkg, directory)
                else:
                    data = json.loads(text)
                    manifest = _validate_manifest(data, directory)

                if manifest is not None:
                    return manifest
            except Exception as exc:
                logger.warning(
                    "Failed to parse manifest %s: %s", file_path, exc,
                )

        return None

    # ── Pip Discovery ──────────────────────────────────────────────────────

    async def _discover_from_pip(self, _scope: str) -> list[PluginManifest]:
        """Discover plugins installed as Python packages.

        Scans installed packages for the 'alien-plugin' entry point group.
        """
        results: list[PluginManifest] = []

        try:
            for ep in importlib.metadata.entry_points(group="alien.plugin"):
                try:
                    module = ep.load()
                    manifest_dict = getattr(module, "__alien_plugin_manifest__", None)
                    if manifest_dict is not None:
                        manifest = _validate_manifest(manifest_dict, ep.module)
                        if manifest is not None:
                            results.append(manifest)
                            continue

                    # Fallback: check if module has a register() function
                    # and build a minimal manifest from metadata
                    if hasattr(module, "register"):
                        manifest = PluginManifest(
                            id=ep.name or ep.module,
                            name=ep.name or ep.module,
                            version=_get_package_version(ep.module) or "0.0.0",
                            description=f"Plugin from {ep.module}",
                            entry_point=ep.module,
                        )
                        results.append(manifest)
                except Exception as exc:
                    logger.warning(
                        "Failed to load pip entry point %s: %s", ep.name, exc,
                    )
        except Exception as exc:
            logger.debug("No alien.plugin entry points found: %s", exc)

        return results

    # ── Npm Discovery ──────────────────────────────────────────────────────

    async def _discover_from_npm(self, _scope: str) -> list[PluginManifest]:
        """Discover plugins installed as npm packages (Python-side stub).

        NOTE: Full npm discovery is handled by the TypeScript PluginManager.
        This method provides a minimal compatibility shim.
        """
        return []

    # ─── Loading ───────────────────────────────────────────────────────────

    async def load_plugin(self, plugin_id: str) -> LoadedPlugin:
        """Load a single plugin by ID.

        Steps:
          1. Look up the manifest.
          2. Check dependencies (requires).
          3. Import the entry point module.
          4. Create a PluginContext.
          5. Call the plugin's ``register(ctx)`` function.
          6. Fire the onPluginLoad hook.

        Raises:
            ValueError: If the plugin is not found or cannot be imported.
            RuntimeError: If max plugins limit is reached.
        """
        # Already loaded?
        existing = self._plugins.get(plugin_id)
        if existing is not None:
            logger.debug("Plugin already loaded: %s", plugin_id)
            return existing

        # Ensure discovery has run
        if not self._discovered:
            await self.discover_plugins_once()

        manifest = self._manifests.get(plugin_id)
        if manifest is None:
            raise ValueError(
                f"Plugin not found: {plugin_id}. Run discover_plugins() first."
            )

        # Check max plugins limit
        if self._config.max_plugins > 0 and len(self._plugins) >= self._config.max_plugins:
            raise RuntimeError(
                f"Max plugins ({self._config.max_plugins}) reached. Cannot load: {plugin_id}"
            )

        # Check dependencies
        if manifest.requires:
            for dep_id in manifest.requires:
                if dep_id not in self._plugins:
                    logger.info("Auto-loading dependency: %s (required by %s)", dep_id, plugin_id)
                    await self.load_plugin(dep_id)

        logger.info("Loading plugin: %s@%s", plugin_id, manifest.version)

        # Import entry point
        try:
            mod = importlib.import_module(manifest.entry_point)
        except ImportError as exc:
            logger.error(
                "Failed to import plugin %s from %s: %s",
                plugin_id, manifest.entry_point, exc,
            )
            raise ValueError(
                f"Failed to import plugin {plugin_id}: {exc}"
            ) from exc

        if not hasattr(mod, "register") or not callable(mod.register):
            raise ValueError(
                f"Plugin {plugin_id} entry point must define a `register(ctx)` function"
            )

        # Create context and register
        ctx = PluginContext(plugin_id, self)
        loaded = LoadedPlugin(
            id=plugin_id,
            manifest=manifest,
            module=mod,
            context=ctx,
            status="loaded",
        )

        try:
            result = mod.register(ctx)
            if result is not None:
                # If register is async, await it
                import asyncio
                if asyncio.iscoroutine(result):
                    await result

            loaded.status = "active"
            self._plugins[plugin_id] = loaded
            logger.info("Plugin loaded successfully: %s@%s", plugin_id, manifest.version)

        except Exception as exc:
            loaded.status = "error"
            loaded.error = exc
            self._plugins[plugin_id] = loaded
            logger.error("Plugin %s registration failed: %s", plugin_id, exc)
            raise RuntimeError(f"Plugin {plugin_id} registration failed: {exc}") from exc

        # Fire onPluginLoad hook (best-effort)
        try:
            hook_event = HookEvent.create("onPluginLoad", {
                "plugin_id": plugin_id,
                "manifest": manifest.__dict__,
            })
            on_load_handlers = self.get_hooks("onPluginLoad")
            if on_load_handlers:
                await self._execute_hook_chain(on_load_handlers, hook_event)
        except Exception:
            pass

        return loaded

    async def unload_plugin(self, plugin_id: str) -> None:
        """Unload a plugin.

        Removes all registered hooks, tools, CLI commands, and fires
        the onPluginUnload hook.
        """
        plugin = self._plugins.get(plugin_id)
        if plugin is None:
            logger.warning("Cannot unload — plugin not loaded: %s", plugin_id)
            return

        logger.info("Unloading plugin: %s", plugin_id)

        # Fire onPluginUnload hook
        try:
            hook_event = HookEvent.create("onPluginUnload", {
                "plugin_id": plugin_id,
                "manifest": plugin.manifest.__dict__,
            })
            on_unload_handlers = self.get_hooks("onPluginUnload")
            if on_unload_handlers:
                await self._execute_hook_chain(on_unload_handlers, hook_event)
        except Exception:
            pass

        # Remove all hooks
        for handlers in self._hooks.values():
            self._remove_plugin_handlers(handlers, plugin_id)

        # Remove all tools
        to_delete = [
            name for name, entry in self._tools.items()
            if entry["plugin_id"] == plugin_id
        ]
        for name in to_delete:
            del self._tools[name]

        # Remove CLI commands
        to_delete = [
            name for name, entry in self._cli_commands.items()
            if entry["plugin_id"] == plugin_id
        ]
        for name in to_delete:
            del self._cli_commands[name]

        del self._plugins[plugin_id]
        logger.info("Plugin unloaded: %s", plugin_id)

    async def reload_all(self) -> None:
        """Reload all currently loaded plugins."""
        ids = list(self._plugins.keys())
        logger.info("Reloading all %d plugins...", len(ids))

        for plugin_id in ids:
            await self.unload_plugin(plugin_id)

        for plugin_id in ids:
            await self.load_plugin(plugin_id)

        logger.info("All plugins reloaded")

    # ─── Accessors ─────────────────────────────────────────────────────────

    def get_plugin(self, plugin_id: str) -> Optional[LoadedPlugin]:
        """Look up a loaded plugin by ID."""
        return self._plugins.get(plugin_id)

    def list_plugins(self) -> list[LoadedPlugin]:
        """Return all currently loaded plugins."""
        return list(self._plugins.values())

    def list_manifests(self) -> list[PluginManifest]:
        """Return all discovered manifests."""
        return list(self._manifests.values())

    def get_hooks(self, hook_type: str) -> list[PriorityHandler]:
        """Return all registered handlers for a hook type."""
        return self._hooks.get(hook_type, [])

    def get_tools(self) -> list[dict[str, Any]]:
        """Return all registered tools."""
        return [
            {"name": name, "plugin_id": entry["plugin_id"], "schema": entry["schema"]}
            for name, entry in self._tools.items()
        ]

    def get_cli_commands(self) -> list[dict[str, Any]]:
        """Return all registered CLI commands."""
        return [
            {"name": name, "plugin_id": entry["plugin_id"], "description": entry["description"]}
            for name, entry in self._cli_commands.items()
        ]

    # ─── Hook Execution ────────────────────────────────────────────────────

    async def execute_hook(
        self, hook_type: str, event: HookEvent,
    ) -> HookEvent:
        """Execute all handlers for a hook type in priority order.

        Supports abort (event.abort = True) and payload modification
        chaining. Error isolation ensures one failed handler doesn't
        crash the chain.
        """
        handlers = self.get_hooks(hook_type)
        if not handlers:
            return event

        return await self._execute_hook_chain(handlers, event)

    async def run_hook(
        self,
        hook_type: str,
        payload: dict[str, Any],
        correlation_id: Optional[str] = None,
    ) -> HookEvent:
        """Convenience: create and execute a hook in one call."""
        event = HookEvent.create(hook_type, payload, correlation_id)
        return await self.execute_hook(hook_type, event)

    # ─── Internal: Hook Chain Execution ────────────────────────────────────

    async def _execute_hook_chain(
        self,
        handlers: list[PriorityHandler],
        event: HookEvent,
    ) -> HookEvent:
        """Execute handlers in priority order with abort/modify support."""
        # Sort by priority
        sorted_handlers = sorted(handlers, key=lambda h: h.priority)

        for entry in sorted_handlers:
            if event.abort:
                logger.debug(
                    "Abort signalled after %s — skipping remaining handlers",
                    entry.plugin_id,
                )
                break

            start = time.perf_counter()

            try:
                result = entry.handler(event)

                # If handler is async, await it
                import asyncio
                if asyncio.iscoroutine(result):
                    result = await result

                if result is not None:
                    # Handler returned a modified event
                    if isinstance(result, HookEvent):
                        event = result
                    elif isinstance(result, dict):
                        # Convert dict response to update event
                        event.modified = result.get("modified", event.modified)
                        if result.get("abort"):
                            event.abort = True

                elapsed = (time.perf_counter() - start) * 1000
                logger.debug(
                    "[%s] %s — %.2fms%s",
                    entry.plugin_id, event.type, elapsed,
                    " (aborted)" if event.abort else "",
                )

            except Exception as exc:
                elapsed = (time.perf_counter() - start) * 1000
                logger.error(
                    "[%s] %s handler threw after %.2fms: %s",
                    entry.plugin_id, event.type, elapsed, exc,
                )
                # Error isolation — accumulate errors in payload
                errors = event.payload.get("_errors", [])
                errors.append({
                    "plugin_id": entry.plugin_id,
                    "hook_type": event.type,
                    "message": str(exc),
                    "elapsed_ms": round(elapsed, 2),
                })
                event.payload["_errors"] = errors

        return event

    # ─── Internal Registration ─────────────────────────────────────────────

    def _register_tool_from_plugin(
        self,
        plugin_id: str,
        schema: ToolSchema,
        handler: Callable,
    ) -> None:
        """Register a tool from a plugin."""
        existing = self._tools.get(schema.name)
        if existing is not None:
            logger.warning(
                "Tool '%s' already registered by %s. "
                "Plugin %s is overriding it.",
                schema.name, existing["plugin_id"], plugin_id,
            )

        self._tools[schema.name] = {
            "plugin_id": plugin_id,
            "schema": schema,
            "handler": handler,
        }
        logger.debug("[%s] Registered tool: %s", plugin_id, schema.name)

    def _register_hook_from_plugin(
        self,
        plugin_id: str,
        hook_type: str,
        handler: Callable,
        priority: int = 100,
    ) -> None:
        """Register a hook from a plugin."""
        if hook_type not in self._hooks:
            self._hooks[hook_type] = []

        self._hooks[hook_type].append(
            PriorityHandler(plugin_id=plugin_id, priority=priority, handler=handler)
        )
        # Keep sorted by priority
        self._hooks[hook_type].sort(key=lambda h: h.priority)

        logger.debug("[%s] Registered hook: %s (priority %d)", plugin_id, hook_type, priority)

    def _register_cli_command_from_plugin(
        self,
        plugin_id: str,
        name: str,
        handler: Callable,
        description: str = "",
    ) -> None:
        """Register a CLI command from a plugin."""
        self._cli_commands[name] = {
            "plugin_id": plugin_id,
            "handler": handler,
            "description": description or f"CLI command from {plugin_id}",
        }
        logger.debug("[%s] Registered CLI command: %s", plugin_id, name)

    @staticmethod
    def _remove_plugin_handlers(
        handlers: list[PriorityHandler], plugin_id: str,
    ) -> None:
        """Remove all handlers belonging to a plugin (in-place)."""
        i = 0
        while i < len(handlers):
            if handlers[i].plugin_id == plugin_id:
                handlers.pop(i)
            else:
                i += 1

    # ─── Config ────────────────────────────────────────────────────────────

    def add_source(self, source: DiscoverySource) -> None:
        """Add a custom discovery source at runtime."""
        self._config.sources.append(source)
        logger.info("Added discovery source: %s:%s", source.type, source.path)

    def get_config(self) -> PluginConfig:
        """Get the current plugin system configuration."""
        return self._config

    def update_config(self, patch: dict[str, Any]) -> None:
        """Update the plugin system configuration at runtime."""
        if "sources" in patch:
            self._config.sources = patch["sources"]
        if "auto_discover" in patch:
            self._config.auto_discover = patch["auto_discover"]
        if "max_plugins" in patch:
            self._config.max_plugins = patch["max_plugins"]
        if "allow_modify_core" in patch:
            self._config.allow_modify_core = patch["allow_modify_core"]
        if "log_level" in patch:
            self._config.log_level = patch["log_level"]
        logger.info("Plugin config updated")

    @property
    def loaded_count(self) -> int:
        """Number of currently loaded plugins."""
        return len(self._plugins)

    @property
    def total_hook_count(self) -> int:
        """Total registered hooks across all types."""
        return sum(len(h) for h in self._hooks.values())

    @property
    def total_tool_count(self) -> int:
        """Total registered tools."""
        return len(self._tools)


# ─── Utility Functions ──────────────────────────────────────────────────────────


def _resolve_user_path(dir_path: str) -> str:
    """Resolve ~ to the user's home directory."""
    if dir_path.startswith("~"):
        return os.path.expanduser(dir_path)
    return os.path.abspath(dir_path)


def _resolve_project_path(dir_path: str) -> str:
    """Resolve a project-relative path."""
    return os.path.abspath(dir_path)


def _validate_manifest(
    data: dict[str, Any], source: str,
) -> Optional[PluginManifest]:
    """Validate a raw manifest dict and return a PluginManifest or None."""
    plugin_id = data.get("id")
    if not plugin_id or not isinstance(plugin_id, str):
        logger.warning("Manifest at %s missing required string field: id", source)
        return None

    name = data.get("name")
    if not name or not isinstance(name, str):
        logger.warning("Manifest %s missing required string field: name", plugin_id)
        return None

    version = data.get("version")
    if not version or not isinstance(version, str):
        logger.warning("Manifest %s missing required string field: version", plugin_id)
        return None

    description = data.get("description")
    if not description or not isinstance(description, str):
        logger.warning("Manifest %s missing required string field: description", plugin_id)
        return None

    entry_point = data.get("entryPoint", data.get("entry_point", ""))
    if not entry_point:
        logger.warning("Manifest %s missing required field: entryPoint", plugin_id)
        return None

    return PluginManifest(
        id=plugin_id,
        name=name,
        version=str(version),
        description=description,
        author=str(data.get("author", "")) or None,
        license=str(data.get("license", "")) or None,
        entry_point=entry_point,
        hooks=data.get("hooks") or None,
        tools=data.get("tools") or None,
        requires=data.get("requires") or None,
        priority=int(data.get("priority", 100)),
    )


def _parse_yaml_manifest(text: str, source: str) -> Optional[PluginManifest]:
    """Parse a YAML manifest (with fallback if PyYAML is not installed)."""
    try:
        import yaml as pyyaml
        data = pyyaml.safe_load(text)
        if isinstance(data, dict):
            return _validate_manifest(data, source)
    except ImportError:
        pass
    except Exception:
        logger.debug("PyYAML parse failed, trying fallback: %s", source)

    # Fallback: line-by-line parser
    return _validate_manifest(_parse_simple_yaml(text), source)


def _parse_simple_yaml(raw: str) -> dict[str, Any]:
    """Minimal YAML key-value parser for simple plugin manifests.

    Supports: scalar keys, quoted/unquoted strings, booleans, numbers,
    and simple lists with `- ` prefix.
    """
    result: dict[str, Any] = {}
    current_list_key: Optional[str] = None
    list_items: list[Any] = []

    for line in raw.split("\n"):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue

        # Array item
        if stripped.startswith("- "):
            val = _strip_quotes(stripped[2:].strip())
            if current_list_key is not None:
                list_items.append(_convert_value(val))
            continue

        # Key-value
        if ":" in stripped:
            colon_idx = stripped.index(":")
            key = stripped[:colon_idx].strip()
            value = stripped[colon_idx + 1:].strip()

            # If we were collecting list items, flush them
            if current_list_key is not None and list_items:
                result[current_list_key] = list_items
                list_items = []

            if value == "":
                current_list_key = key
                list_items = []
                continue

            current_list_key = None
            if list_items:
                result[key] = list_items
                list_items = []

            result[key] = _convert_value(_strip_quotes(value))
            continue

    # Flush any remaining list items
    if current_list_key is not None and list_items:
        result[current_list_key] = list_items

    return result


def _convert_value(value: str) -> Any:
    """Convert a string to bool/int/float if applicable."""
    if value.lower() in ("true", "yes", "on"):
        return True
    if value.lower() in ("false", "no", "off"):
        return False
    try:
        return int(value)
    except ValueError:
        pass
    try:
        return float(value)
    except ValueError:
        pass
    return value


def _strip_quotes(s: str) -> str:
    if len(s) >= 2 and (
        (s.startswith('"') and s.endswith('"'))
        or (s.startswith("'") and s.endswith("'"))
    ):
        return s[1:-1]
    return s


def _get_package_version(module_name: str) -> Optional[str]:
    """Try to get the version of an installed package."""
    try:
        return importlib.metadata.version(module_name.split(".")[0])
    except importlib.metadata.PackageNotFoundError:
        return None
