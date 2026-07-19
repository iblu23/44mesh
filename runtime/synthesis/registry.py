"""
runtime/synthesis/registry.py
ToolRegistry — LTM + disk persistence for synthesised tools.
"""

from __future__ import annotations

import json
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional

from runtime.synthesis.compiler import ToolCompiler
from runtime.synthesis.types import SynthesizedTool, ToolBlueprint


class ToolRegistry:
    """Stores and retrieves synthesised tools (in-memory + disk)."""

    def __init__(self, persist_dir: Optional[Path] = None) -> None:
        self._tools: Dict[str, SynthesizedTool] = {}
        self._lock = threading.Lock()
        self._persist_dir = persist_dir
        if persist_dir:
            persist_dir.mkdir(parents=True, exist_ok=True)
            self._load_from_disk()

    def store(self, tool: SynthesizedTool) -> None:
        with self._lock:
            self._tools[tool.tool_id] = tool
            self._save_to_disk(tool)

    def get(self, tool_id: str) -> Optional[SynthesizedTool]:
        with self._lock:
            return self._tools.get(tool_id)

    def list_active(self) -> List[SynthesizedTool]:
        with self._lock:
            return [t for t in self._tools.values() if t.status == "active"]

    def list_all(self) -> List[SynthesizedTool]:
        with self._lock:
            return list(self._tools.values())

    def find_by_capability(self, capability: str) -> List[SynthesizedTool]:
        with self._lock:
            return [
                t for t in self._tools.values()
                if capability in t.blueprint.required_capabilities
                and t.status in ("active", "verified")
            ]

    def find_by_pattern(self, task_pattern: str) -> List[SynthesizedTool]:
        with self._lock:
            return [
                t for t in self._tools.values()
                if task_pattern in t.blueprint.task_pattern
                and t.status in ("active", "verified")
            ]

    def update_stats(
        self,
        tool_id: str,
        success: bool,
        latency_ms: float,
    ) -> None:
        with self._lock:
            tool = self._tools.get(tool_id)
            if tool is None:
                return
            total = tool.execution_count
            old_success_rate = tool.success_rate * total
            tool.execution_count = total + 1
            tool.success_rate = (old_success_rate + (1.0 if success else 0.0)) / tool.execution_count
            tool.avg_latency_ms = (tool.avg_latency_ms * total + latency_ms) / tool.execution_count
            tool.last_executed = datetime.now(timezone.utc)
            self._save_to_disk(tool)

    def activate(self, tool_id: str) -> bool:
        with self._lock:
            tool = self._tools.get(tool_id)
            if tool is None:
                return False
            tool.status = "active"
            self._save_to_disk(tool)
            return True

    def deprecate(self, tool_id: str) -> bool:
        with self._lock:
            tool = self._tools.get(tool_id)
            if tool is None:
                return False
            tool.status = "deprecated"
            self._save_to_disk(tool)
            return True

    def _save_to_disk(self, tool: SynthesizedTool) -> None:
        if self._persist_dir is None:
            return
        path = self._persist_dir / f"{tool.tool_id}.json"
        path.write_text(json.dumps(tool.to_dict(), indent=2))

    def _load_from_disk(self) -> None:
        if self._persist_dir is None:
            return
        compiler = ToolCompiler()
        for path in self._persist_dir.glob("*.json"):
            try:
                data = json.loads(path.read_text())
                tool = SynthesizedTool.from_dict(data)
                if tool.callable_ref is None and tool.blueprint.implementation_type == "python_function":
                    tool.callable_ref = compiler._compile_python(tool.blueprint)
                self._tools[tool.tool_id] = tool
            except Exception:
                pass
