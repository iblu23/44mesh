"""
runtime/orchestration/tool_bridge.py
Tool calling framework — wires HacxGPT's ToolExecutor into sub-agent orchestration.
Adapted from HacxGPT-CLI's api.py ToolExecutor/ToolDefinition — Systems 3, 29 upgrade.
"""

from __future__ import annotations

import inspect
import json
from typing import Any, Callable, Dict, List, Optional, Union

from runtime.model_router.api_engine import Client, ToolCall, ToolDefinition, ToolExecutor as _ToolExecutor


class ToolBridge:
    def __init__(self):
        self._executor = _ToolExecutor()
        self._tools: Dict[str, Callable] = {}

    def register(self, func: Callable = None, *, name: str = None, description: str = None):
        return self._executor.register(func, name=name, description=description)

    @property
    def definitions(self) -> List[dict]:
        return self._executor.definitions

    def execute(self, tool_name: str, arguments: Union[str, dict]) -> str:
        return self._executor.execute(tool_name, arguments)

    def execute_tool_calls(self, tool_calls: List[ToolCall]) -> List[dict]:
        return self._executor.execute_tool_calls(tool_calls)

    def run_conversation(self, client: Client, model: str, messages: List[dict],
                         max_iterations: int = 10, **kwargs):
        return self._executor.run_conversation(client, model, messages, max_iterations, **kwargs)

    def get_registered_tools(self) -> Dict[str, Callable]:
        return dict(self._executor._tools)


_tool_bridge: Optional[ToolBridge] = None


def get_tool_bridge() -> ToolBridge:
    global _tool_bridge
    if _tool_bridge is None:
        _tool_bridge = ToolBridge()
    return _tool_bridge


def register_common_tools(bridge: ToolBridge):
    @bridge.register
    def analyze_code(path: str, pattern: str = None) -> str:
        """Analyze source code at the given path, optionally searching for a pattern."""
        import os
        if not os.path.exists(path):
            return json.dumps({"error": f"Path not found: {path}"})
        if os.path.isfile(path):
            with open(path) as f:
                content = f.read()
            lines = content.split("\n")
            info = {"file": path, "lines": len(lines), "size": len(content)}
            if pattern:
                import re
                matches = [(i + 1, l.strip()) for i, l in enumerate(lines) if re.search(pattern, l)]
                info["matches"] = matches[:50]
            return json.dumps(info, default=str)
        else:
            files = []
            for root, dirs, fnames in os.walk(path):
                for fn in fnames[:100]:
                    files.append(os.path.join(root, fn))
            return json.dumps({"directory": path, "file_count": len(files), "files": files[:200]}, default=str)

    @bridge.register
    def run_command(cmd: str, timeout: int = 30) -> str:
        """Execute a shell command and return output."""
        import subprocess
        try:
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True, timeout=timeout)
            return json.dumps({"exit_code": result.returncode, "stdout": result.stdout[:5000],
                               "stderr": result.stderr[:2000]}, default=str)
        except subprocess.TimeoutExpired:
            return json.dumps({"error": f"Command timed out after {timeout}s"})
        except Exception as e:
            return json.dumps({"error": str(e)})

    @bridge.register
    def search_files(pattern: str, path: str = ".") -> str:
        """Search for files matching a glob pattern."""
        import glob
        try:
            matches = glob.glob(os.path.join(path, pattern), recursive=True)
            return json.dumps({"pattern": pattern, "matches": matches[:200], "count": len(matches)})
        except Exception as e:
            return json.dumps({"error": str(e)})

    @bridge.register
    def read_file(path: str, max_lines: int = 200) -> str:
        """Read a file's contents, optionally limiting the number of lines."""
        if not os.path.exists(path):
            return json.dumps({"error": f"File not found: {path}"})
        with open(path) as f:
            lines = f.readlines()
        content = "".join(lines[:max_lines])
        truncated = len(lines) > max_lines
        return json.dumps({"path": path, "content": content, "total_lines": len(lines),
                           "truncated": truncated}, default=str)

    @bridge.register
    def list_directory(path: str = ".") -> str:
        """List contents of a directory."""
        if not os.path.exists(path):
            return json.dumps({"error": f"Path not found: {path}"})
        import os
        entries = os.listdir(path)
        info = []
        for e in sorted(entries)[:200]:
            fp = os.path.join(path, e)
            info.append({"name": e, "type": "directory" if os.path.isdir(fp) else "file",
                         "size": os.path.getsize(fp) if os.path.isfile(fp) else 0})
        return json.dumps({"path": path, "entries": info, "count": len(info)}, default=str)
