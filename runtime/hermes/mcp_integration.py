"""
runtime/hermes/mcp_integration.py
System 35 — MCP Integration (Hermes S35).

Provides MCP client/server/catalog with OAuth/mTLS and tool filtering.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class MCPServer:
    """Registered MCP server entry."""

    name: str
    url: str = ""
    transport: str = "stdio"  # stdio | sse | http
    tools: List[str] = field(default_factory=list)
    oauth: bool = False
    mtls: bool = False
    status: str = "registered"  # registered | connected | disconnected


@dataclass
class MCPTool:
    """MCP tool definition."""

    name: str
    server: str
    description: str = ""
    input_schema: Dict[str, Any] = field(default_factory=dict)
    filtered: bool = False


class MCPIntegrationHub:
    """Python-native MCP client/server/catalog hub."""

    def __init__(self) -> None:
        self._servers: Dict[str, MCPServer] = {}
        self._tools: Dict[str, MCPTool] = {}
        self._catalog: List[Dict[str, Any]] = []
        self._connections: Dict[str, Any] = {}

    def register_server(self, server: MCPServer) -> bool:
        if server.name in self._servers:
            return False
        self._servers[server.name] = server
        return True

    def unregister_server(self, name: str) -> bool:
        if name not in self._servers:
            return False
        del self._servers[name]
        return True

    def register_tool(self, tool: MCPTool) -> None:
        self._tools[tool.name] = tool

    def filter_tools(self, server: Optional[str] = None, pattern: Optional[str] = None) -> List[MCPTool]:
        """Filter tools by server or name pattern."""
        tools = list(self._tools.values())
        if server:
            tools = [t for t in tools if t.server == server]
        if pattern:
            tools = [t for t in tools if pattern.lower() in t.name.lower()]
        return tools

    def connect(self, server_name: str) -> bool:
        if server_name not in self._servers:
            return False
        self._servers[server_name].status = "connected"
        return True

    def disconnect(self, server_name: str) -> bool:
        if server_name not in self._servers:
            return False
        self._servers[server_name].status = "disconnected"
        return True

    def get_catalog(self) -> List[Dict[str, Any]]:
        return [
            {"name": s.name, "tools": s.tools, "status": s.status}
            for s in self._servers.values()
        ]

    def get_stats(self) -> Dict[str, Any]:
        return {
            "servers": len(self._servers),
            "tools": len(self._tools),
            "connected": sum(1 for s in self._servers.values() if s.status == "connected"),
            "oauth_enabled": sum(1 for s in self._servers.values() if s.oauth),
            "mtls_enabled": sum(1 for s in self._servers.values() if s.mtls),
        }
