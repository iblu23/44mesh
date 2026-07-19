"""
runtime/playbooks/dag_builder.py
PlaybookDAGBuilder — converts a Playbook into an ExecutionDAG.
"""

from __future__ import annotations

import uuid
from typing import Optional, Set

from runtime.orchestration.contracts import ExecutionMode, TaskContract
from runtime.orchestration.planner import ExecutionDAG, ExecutionNode
from runtime.orchestration.router import RoutingEngine
from runtime.playbooks.types import Playbook
from runtime.synthesis.registry import ToolRegistry


class PlaybookDAGBuilder:
    """Builds an ExecutionDAG from a Playbook with tool resolution and routing."""

    def __init__(
        self,
        tool_registry: Optional[ToolRegistry] = None,
        routing_engine: Optional[RoutingEngine] = None,
    ) -> None:
        self._tool_registry = tool_registry
        self._routing_engine = routing_engine

    def build_dag(self, playbook: Playbook) -> ExecutionDAG:
        nodes: dict[str, ExecutionNode] = {}
        levels: dict[int, list[str]] = {}
        critical_path: list[str] = []
        total_duration = 0

        for step in playbook.steps:
            task = TaskContract(
                task_id=f"{playbook.playbook_id}:{step.step_id}",
                description=step.description,
                execution_mode=ExecutionMode.PARALLEL if step.execution_mode == "parallel" else ExecutionMode.SEQUENTIAL,
                estimated_tokens=step.estimated_tokens,
            )
            node = ExecutionNode(
                node_id=step.step_id,
                task=task,
                estimated_duration_ms=step.estimated_duration_ms,
            )
            for dep_idx in step.dependencies:
                dep_step = next((s for s in playbook.steps if s.step_index == dep_idx), None)
                if dep_step:
                    node.dependencies.add(dep_step.step_id)
            nodes[step.step_id] = node
            total_duration += step.estimated_duration_ms

        for node in nodes.values():
            level = 0
            if node.dependencies:
                dep_levels = [nodes[d].level for d in node.dependencies if d in nodes]
                if dep_levels:
                    level = max(dep_levels) + 1
            node.level = level
            levels.setdefault(level, []).append(node.node_id)

        if levels:
            max_level = max(levels.keys())
            critical_path = levels.get(max_level, [])

        return ExecutionDAG(
            dag_id=f"dag-{uuid.uuid4().hex[:8]}",
            nodes=nodes,
            levels=levels,
            critical_path=critical_path,
            estimated_total_duration_ms=total_duration,
            max_parallelism=max(len(v) for v in levels.values()) if levels else 1,
        )
