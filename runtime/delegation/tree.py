"""
runtime/delegation/tree.py
DelegationNode and DelegationTree — observability structures for delegation.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set

from runtime.orchestration.contracts import AgentExecutionResult, TaskContract


@dataclass
class DelegationNode:
    node_id: str
    task: TaskContract
    agent_id: str
    depth: int
    parent_node_id: Optional[str]
    child_node_ids: List[str] = field(default_factory=list)
    status: str = "pending"
    result: Optional[AgentExecutionResult] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    @property
    def duration_ms(self) -> int:
        if not self.started_at or not self.completed_at:
            return 0
        return int((self.completed_at - self.started_at).total_seconds() * 1000)

    @property
    def is_leaf(self) -> bool:
        return len(self.child_node_ids) == 0

    @property
    def is_root(self) -> bool:
        return self.parent_node_id is None


@dataclass
class DelegationTree:
    root_task_id: str
    nodes: Dict[str, DelegationNode] = field(default_factory=dict)
    max_depth_reached: int = 0
    total_agents_used: Set[str] = field(default_factory=set)
    cycles_prevented: int = 0
    depth_limits_hit: int = 0
    budget_exhausted: int = 0

    def add_node(self, node: DelegationNode) -> None:
        self.nodes[node.node_id] = node
        if node.depth > self.max_depth_reached:
            self.max_depth_reached = node.depth
        self.total_agents_used.add(node.agent_id)

        if node.parent_node_id and node.parent_node_id in self.nodes:
            parent = self.nodes[node.parent_node_id]
            if node.node_id not in parent.child_node_ids:
                parent.child_node_ids.append(node.node_id)

    def update_node_status(
        self,
        node_id: str,
        status: str,
        result: Optional[AgentExecutionResult] = None,
    ) -> None:
        node = self.nodes.get(node_id)
        if not node:
            return
        node.status = status
        if result:
            node.result = result
        if status in ("done", "failed"):
            node.completed_at = datetime.now(timezone.utc)
        elif status == "executing":
            node.started_at = datetime.now(timezone.utc)

    def get_root(self) -> Optional[DelegationNode]:
        for node in self.nodes.values():
            if node.is_root:
                return node
        return None

    def get_children(self, node_id: str) -> List[DelegationNode]:
        node = self.nodes.get(node_id)
        if not node:
            return []
        return [self.nodes[cid] for cid in node.child_node_ids if cid in self.nodes]

    def get_path_to_root(self, node_id: str) -> List[DelegationNode]:
        path = []
        node = self.nodes.get(node_id)
        while node:
            path.append(node)
            if node.parent_node_id:
                node = self.nodes.get(node.parent_node_id)
            else:
                break
        return list(reversed(path))

    def get_success_rate(self) -> float:
        if not self.nodes:
            return 0.0
        done = sum(1 for n in self.nodes.values() if n.status == "done")
        return done / len(self.nodes)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "root_task_id": self.root_task_id,
            "max_depth_reached": self.max_depth_reached,
            "total_nodes": len(self.nodes),
            "total_agents": len(self.total_agents_used),
            "cycles_prevented": self.cycles_prevented,
            "depth_limits_hit": self.depth_limits_hit,
            "budget_exhausted": self.budget_exhausted,
            "success_rate": self.get_success_rate(),
            "nodes": {
                nid: {
                    "task_id": n.task.task_id,
                    "agent_id": n.agent_id,
                    "depth": n.depth,
                    "status": n.status,
                    "duration_ms": n.duration_ms,
                    "children": n.child_node_ids,
                }
                for nid, n in self.nodes.items()
            },
        }
