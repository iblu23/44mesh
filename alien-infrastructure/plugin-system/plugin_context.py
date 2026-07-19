"""
ALIEN Plugin System — Python PluginContext

Sandboxed API given to every Python-based plugin at registration time.
Provides tool registration, hook subscription, CLI commands, config
namespace, and a prefixed logger.

Usage (in a plugin's register() function)::

    def register(ctx: PluginContext):
        logger = ctx.get_logger()
        logger.info("My plugin loaded")

        ctx.register_hook("preToolCall", my_hook_handler)

        ctx.register_tool(
            name="my_tool",
            description="Does something useful",
            parameters={...},
            handler=my_tool_handler,
        )

        ctx.register_cli_command("plugin:my:cmd", my_cmd_handler, "Help text")
"""

from __future__ import annotations

import logging
import time
from typing import Any, Callable, Optional, Protocol


# ─── Logger ─────────────────────────────────────────────────────────────────────


class PluginLogger(Protocol):
    """Pre-fixed logger interface matching TypeScript PluginLogger."""

    def info(self, msg: str, data: Any = None) -> None: ...
    def warn(self, msg: str, data: Any = None) -> None: ...
    def error(self, msg: str, data: Any = None) -> None: ...
    def debug(self, msg: str, data: Any = None) -> None: ...


def _make_plugin_logger(plugin_id: str) -> PluginLogger:
    """Create a logger instance prefixed with the plugin ID."""
    base = logging.getLogger(f"alien.plugin.{plugin_id}")

    class _Logger:
        def info(self, msg: str, data: Any = None) -> None:
            base.info("%s %s", msg, _fmt_data(data))

        def warn(self, msg: str, data: Any = None) -> None:
            base.warning("%s %s", msg, _fmt_data(data))

        def error(self, msg: str, data: Any = None) -> None:
            base.error("%s %s", msg, _fmt_data(data))

        def debug(self, msg: str, data: Any = None) -> None:
            base.debug("%s %s", msg, _fmt_data(data))

    return _Logger()


def _fmt_data(data: Any) -> str:
    if data is None:
        return ""
    if isinstance(data, dict):
        import json
        return json.dumps(data, default=str)
    return str(data)


# ─── Hook Event ─────────────────────────────────────────────────────────────────


class HookEvent:
    """Mutable event passed through a hook execution chain.

    Attributes:
        type: The hook point being executed.
        timestamp: ISO-8601 timestamp of creation.
        correlation_id: Traceable ID linking the full request chain.
        payload: Arbitrary data for this hook point.
        abort: Set to True to short-circuit remaining handlers.
        modified: Mutated payload visible to downstream handlers.
        _errors: Accumulated error records from failed handlers.
    """

    def __init__(
        self,
        type: str,
        timestamp: str,
        correlation_id: str,
        payload: dict[str, Any],
        abort: bool = False,
        modified: Optional[dict[str, Any]] = None,
    ) -> None:
        self.type = type
        self.timestamp = timestamp
        self.correlation_id = correlation_id
        self.payload = payload
        self.abort = abort
        self.modified = modified or {}
        self._errors: list[dict[str, Any]] = []

    def to_dict(self) -> dict[str, Any]:
        return {
            "type": self.type,
            "timestamp": self.timestamp,
            "correlationId": self.correlation_id,
            "payload": self.payload,
            "abort": self.abort,
            "modified": self.modified,
        }

    @classmethod
    def create(
        cls,
        type: str,
        payload: dict[str, Any],
        correlation_id: Optional[str] = None,
    ) -> "HookEvent":
        import uuid
        return cls(
            type=type,
            timestamp=time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime()),
            correlation_id=correlation_id or str(uuid.uuid4()),
            payload=payload,
        )


# ─── Types ──────────────────────────────────────────────────────────────────────


class ToolSchema:
    """Schema describing a tool that a plugin exposes.

    Matches the TypeScript ToolSchema interface.
    """

    def __init__(
        self,
        name: str,
        description: str,
        parameters: dict[str, Any],
        *,
        handler: Optional[Callable] = None,
        check_fn: Optional[Callable[[], bool]] = None,
        requires_env: Optional[list[str]] = None,
    ) -> None:
        self.name = name
        self.description = description
        self.parameters = parameters
        self.handler = handler
        self.check_fn = check_fn
        self.requires_env = requires_env or []


class PriorityHandler:
    """Internal wrapper pairing a hook handler with its priority."""

    def __init__(
        self, plugin_id: str, priority: int, handler: Callable
    ) -> None:
        self.plugin_id = plugin_id
        self.priority = priority
        self.handler = handler


# ─── PluginContext ──────────────────────────────────────────────────────────────


class PluginContext:
    """Sandboxed context provided to every plugin at registration.

    This is the Python equivalent of the TypeScript PluginContext interface.
    Plugins interact with the system exclusively through this object.
    """

    def __init__(self, plugin_id: str, manager: Any) -> None:
        """Internal — plugins do not construct this directly.

        Args:
            plugin_id: The ID of the owning plugin.
            manager: Reference to the PluginManager singleton.
        """
        self._plugin_id = plugin_id
        self._manager = manager
        self._config: dict[str, Any] = {}
        self._logger = _make_plugin_logger(plugin_id)

    # ── Properties ──────────────────────────────────────────────────────────

    @property
    def plugin_id(self) -> str:
        return self._plugin_id

    # ── Tool Registration ───────────────────────────────────────────────────

    def register_tool(
        self,
        schema: ToolSchema,
        handler: Optional[Callable] = None,
    ) -> None:
        """Register a tool that the agent can invoke.

        Args:
            schema: A ToolSchema instance describing the tool.
            handler: Async or sync function. Overrides schema.handler if set.
        """
        resolved_handler = handler or schema.handler
        if resolved_handler is None:
            raise ValueError(
                f"Tool '{schema.name}' must have a handler. "
                "Pass it in the schema or as the second argument."
            )
        self._manager._register_tool_from_plugin(
            self._plugin_id, schema, resolved_handler
        )

    # ── Hook Registration ───────────────────────────────────────────────────

    def register_hook(
        self,
        hook_type: str,
        handler: Callable,
        priority: int = 100,
    ) -> None:
        """Subscribe to a lifecycle hook.

        Args:
            hook_type: One of the PluginHookType values.
            handler: Async function receiving a HookEvent.
            priority: Lower numbers run first (default 100).
        """
        self._manager._register_hook_from_plugin(
            self._plugin_id, hook_type, handler, priority
        )

    # ── CLI Command Registration ────────────────────────────────────────────

    def register_cli_command(
        self,
        name: str,
        handler: Callable,
        description: Optional[str] = None,
    ) -> None:
        """Register a CLI command exposed by this plugin.

        Args:
            name: Command name (e.g. "plugin:weather").
            handler: Async or sync function receiving parsed args dict.
            description: Optional help text.
        """
        self._manager._register_cli_command_from_plugin(
            self._plugin_id, name, handler, description or ""
        )

    # ── Config ──────────────────────────────────────────────────────────────

    def get_config(self, key: str) -> Any:
        """Read a value from this plugin's config namespace."""
        return self._config.get(key)

    def set_config(self, key: str, value: Any) -> None:
        """Write a value to this plugin's config namespace."""
        self._config[key] = value

    # ── Logger ──────────────────────────────────────────────────────────────

    def get_logger(self) -> PluginLogger:
        """Get a prefixed logger instance."""
        return self._logger
