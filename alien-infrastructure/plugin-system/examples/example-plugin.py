"""
ALIEN Plugin System — Example Python Plugin

Demonstrates the full Python plugin API:
  - Hook registration (preToolCall, onSessionStart, onContextBuild)
  - Tool registration with JSON Schema
  - CLI command registration
  - Config namespace usage
  - Structured logging

Usage:
    from alien_infrastructure.plugin_system.plugin_manager import PluginManager

    pm = PluginManager.get_instance()
    await pm.discover_plugins()
    plugin = await pm.load_plugin("alien-example-plugin-py")
"""

from __future__ import annotations

import time
from typing import Any

from ..plugin_context import HookEvent, PluginContext, ToolSchema


def register(ctx: PluginContext) -> None:
    """Required entry point. Called by PluginManager."""
    logger = ctx.get_logger()
    logger.info("Example Python plugin loaded", {"plugin_id": ctx.plugin_id})

    # ─── Hooks ────────────────────────────────────────────────────────────

    @ctx.register_hook("preToolCall")
    async def on_pre_tool_call(event: HookEvent) -> HookEvent:
        """Observe and audit tool invocations."""
        tool_name = event.payload.get("toolName", "unknown")
        logger.info("Pre-tool-call hook fired", {"tool_name": tool_name})

        # Append audit trail
        audit = event.modified.get("_audit", [])
        audit.append({
            "hook": "preToolCall",
            "plugin": ctx.plugin_id,
            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%S.000Z", time.gmtime()),
            "toolName": tool_name,
        })
        event.modified["_audit"] = audit
        return event

    @ctx.register_hook("onSessionStart", priority=50)
    async def on_session_start(event: HookEvent) -> None:
        """Initialize session-scoped state."""
        session_id = event.payload.get("sessionId", "unknown")
        logger.info("Session started", {"session_id": session_id})
        ctx.set_config("sessionStart", time.strftime(
            "%Y-%m-%dT%H:%M:%S.000Z", time.gmtime()
        ))

    @ctx.register_hook("onContextBuild")
    async def on_context_build(event: HookEvent) -> HookEvent:
        """Enrich the agent's context with plugin data."""
        logger.debug("Augmenting agent context with plugin data")

        existing_context = event.payload.get("context", {})
        event.modified["context"] = {
            **existing_context,
            "pluginAugmented": True,
            "pluginExampleData": {
                "version": "1.0.0",
                "available": True,
                "timestamp": time.strftime(
                    "%Y-%m-%dT%H:%M:%S.000Z", time.gmtime()
                ),
            },
        }
        return event

    # ─── Tools ────────────────────────────────────────────────────────────

    async def greet_handler(args: dict[str, Any]) -> dict[str, Any]:
        """Handle the example_greet tool."""
        name = args.get("name", "World")
        style = args.get("style", "casual")

        greetings = {
            "formal": f"Good day, {name}. It is a pleasure to interact with you.",
            "casual": f"Hey {name}! Great to see you.",
            "enthusiastic": f"WOW, {name}! So excited to work with you!!",
        }

        return {
            "success": True,
            "greeting": greetings.get(style, greetings["casual"]),
            "style": style,
            "generatedAt": time.strftime(
                "%Y-%m-%dT%H:%M:%S.000Z", time.gmtime()
            ),
        }

    ctx.register_tool(ToolSchema(
        name="example_greet",
        description="Returns a friendly greeting. Useful for testing plugin tool integration.",
        parameters={
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "The name of the person to greet",
                },
                "style": {
                    "type": "string",
                    "enum": ["formal", "casual", "enthusiastic"],
                    "description": "Greeting style",
                    "default": "casual",
                },
            },
            "required": ["name"],
        },
    ), handler=greet_handler)

    async def echo_handler(args: dict[str, Any]) -> dict[str, Any]:
        """Handle the example_echo tool."""
        message = args.get("message", "")
        repeat = args.get("repeat", 1)
        echoed = [
            f"[{i + 1}/{repeat}] {message}"
            for i in range(repeat)
        ]
        return {
            "success": True,
            "echoed": echoed,
            "count": repeat,
            "original": message,
        }

    ctx.register_tool(ToolSchema(
        name="example_echo",
        description="Echoes back the input. Useful for latency testing and debugging.",
        parameters={
            "type": "object",
            "properties": {
                "message": {
                    "type": "string",
                    "description": "The message to echo back",
                },
                "repeat": {
                    "type": "integer",
                    "description": "Number of times to repeat",
                    "minimum": 1,
                    "maximum": 10,
                    "default": 1,
                },
            },
            "required": ["message"],
        },
    ), handler=echo_handler)

    # ─── CLI Commands ─────────────────────────────────────────────────────

    async def status_handler() -> dict[str, Any]:
        """Show example plugin status."""
        session_start = ctx.get_config("sessionStart")
        return {
            "status": "healthy",
            "plugin_id": ctx.plugin_id,
            "hooks_registered": ["preToolCall", "onSessionStart", "onContextBuild"],
            "tools_registered": ["example_greet", "example_echo"],
            "session_start": session_start or "no active session",
            "timestamp": time.strftime(
                "%Y-%m-%dT%H:%M:%S.000Z", time.gmtime()
            ),
        }

    ctx.register_cli_command(
        "plugin:example:status",
        status_handler,
        "Show example plugin status and registered capabilities",
    )

    async def config_handler(args: dict[str, Any]) -> dict[str, Any]:
        """Read an example plugin config value."""
        key = args.get("key")
        if key:
            return {"key": key, "value": ctx.get_config(key)}
        return {"message": "Use --key <name> to read a config value"}

    ctx.register_cli_command(
        "plugin:example:config",
        config_handler,
        "Read an example plugin config value",
    )

    logger.info("Example Python plugin fully initialised")
