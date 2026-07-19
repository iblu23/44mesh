"""
runtime/orchestration/planner.py
Task decomposition and DAG-based execution planning.

Implements:
- Task decomposition strategies
- Dependency graph construction
- Execution DAG generation
- Critical path analysis
- Parallelism optimization
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set, Tuple

from runtime.interfaces import Result
from runtime.orchestration.contracts import (
    DecomposedTask,
    ExecutionMode,
    TaskContract,
)


# =============================================================================
# Execution Node
# =============================================================================

@dataclass
class ExecutionNode:
    """A node in the execution DAG."""

    node_id: str
    task: TaskContract
    dependencies: Set[str] = field(default_factory=set)
    dependents: Set[str] = field(default_factory=set)
    level: int = 0  # Topological level
    estimated_duration_ms: int = 5000
    parallel_group: Optional[str] = None

    @property
    def is_leaf(self) -> bool:
        """Check if node has no dependencies."""
        return len(self.dependencies) == 0

    @property
    def is_root(self) -> bool:
        """Check if node has no dependents."""
        return len(self.dependents) == 0


# =============================================================================
# Dependency Graph
# =============================================================================

class DependencyGraph:
    """Directed graph for task dependencies."""

    def __init__(self) -> None:
        self._nodes: Dict[str, ExecutionNode] = {}
        self._edges: Dict[str, Set[str]] = {}  # node_id -> dependencies

    def add_node(self, node: ExecutionNode) -> None:
        """Add a node to the graph."""
        self._nodes[node.node_id] = node
        if node.node_id not in self._edges:
            self._edges[node.node_id] = set()

    def add_edge(self, from_node: str, to_node: str) -> None:
        """Add a dependency edge (to_node depends on from_node)."""
        if from_node not in self._nodes or to_node not in self._nodes:
            raise ValueError("Both nodes must exist in graph")

        # to_node depends on from_node
        self._edges[to_node].add(from_node)
        self._nodes[to_node].dependencies.add(from_node)
        self._nodes[from_node].dependents.add(to_node)

    def topological_sort(self) -> List[str]:
        """Return nodes in topological order."""
        # Kahn's algorithm
        in_degree = {node_id: len(deps) for node_id, deps in self._edges.items()}
        queue = [node_id for node_id, degree in in_degree.items() if degree == 0]
        result = []

        while queue:
            node_id = queue.pop(0)
            result.append(node_id)

            # Reduce in-degree for dependents
            for dependent in self._nodes[node_id].dependents:
                in_degree[dependent] -= 1
                if in_degree[dependent] == 0:
                    queue.append(dependent)

        if len(result) != len(self._nodes):
            raise ValueError("Cycle detected in dependency graph")

        return result

    def get_levels(self) -> Dict[int, List[str]]:
        """Group nodes by topological level."""
        sorted_nodes = self.topological_sort()
        levels: Dict[int, List[str]] = {}

        for node_id in sorted_nodes:
            node = self._nodes[node_id]
            if node.dependencies:
                # Level is max dependency level + 1
                dep_levels = [
                    self._nodes[dep].level for dep in node.dependencies
                ]
                node.level = max(dep_levels) + 1

            levels.setdefault(node.level, []).append(node_id)

        return levels

    def get_critical_path(self) -> List[str]:
        """Find the critical path (longest duration path)."""
        levels = self.get_levels()

        # Dynamic programming approach
        earliest_start: Dict[str, int] = {}
        earliest_finish: Dict[str, int] = {}

        for level in sorted(levels.keys()):
            for node_id in levels[level]:
                node = self._nodes[node_id]

                if node.is_leaf:
                    earliest_start[node_id] = 0
                else:
                    earliest_start[node_id] = max(
                        earliest_finish.get(dep, 0)
                        for dep in node.dependencies
                    )

                earliest_finish[node_id] = (
                    earliest_start[node_id] + node.estimated_duration_ms
                )

        # Find node with max finish time
        end_node = max(earliest_finish.keys(), key=lambda n: earliest_finish[n])

        # Backtrack to find path
        path = [end_node]
        current = end_node

        while self._nodes[current].dependencies:
            # Find dependency with max finish time
            prev = max(
                self._nodes[current].dependencies,
                key=lambda n: earliest_finish.get(n, 0)
            )
            path.append(prev)
            current = prev

        return list(reversed(path))

    def detect_cycles(self) -> List[List[str]]:
        """Detect cycles in the graph using DFS."""
        cycles: List[List[str]] = []
        visited: Set[str] = set()
        rec_stack: Set[str] = set()
        path: List[str] = []

        def dfs(node_id: str) -> None:
            visited.add(node_id)
            rec_stack.add(node_id)
            path.append(node_id)

            for dependent in self._nodes[node_id].dependents:
                if dependent not in visited:
                    dfs(dependent)
                elif dependent in rec_stack:
                    # Found cycle
                    cycle_start = path.index(dependent)
                    cycles.append(path[cycle_start:] + [dependent])

            path.pop()
            rec_stack.remove(node_id)

        for node_id in self._nodes:
            if node_id not in visited:
                dfs(node_id)

        return cycles


# =============================================================================
# Execution DAG
# =============================================================================

@dataclass
class ExecutionDAG:
    """Directed Acyclic Graph for task execution."""

    dag_id: str
    nodes: Dict[str, ExecutionNode]
    levels: Dict[int, List[str]]
    critical_path: List[str]
    estimated_total_duration_ms: int
    max_parallelism: int

    def get_ready_nodes(self, completed: Set[str]) -> List[ExecutionNode]:
        """Get nodes that are ready to execute (all dependencies met)."""
        ready = []
        for node in self.nodes.values():
            if node.node_id not in completed:
                if node.dependencies.issubset(completed):
                    ready.append(node)
        return ready

    def get_parallel_groups(self) -> List[List[str]]:
        """Get groups of nodes that can execute in parallel."""
        groups: List[List[str]] = []
        completed: Set[str] = set()

        while len(completed) < len(self.nodes):
            ready = self.get_ready_nodes(completed)
            if not ready:
                break

            group = [node.node_id for node in ready]
            groups.append(group)
            completed.update(group)

        return groups


# =============================================================================
# Task Planner
# =============================================================================

class TaskPlanner:
    """Plans task decomposition and execution DAGs."""

    def __init__(self) -> None:
        self._decomposition_strategies: Dict[str, callable] = {
            "by_capability": self._decompose_by_capability,
            "by_file": self._decompose_by_file,
            "by_component": self._decompose_by_component,
            "sequential": self._decompose_sequential,
        }

    def plan(
        self,
        task_description: str,
        task_id: str,
        strategy: str = "auto",
    ) -> Result[ExecutionDAG, str]:
        """Create an execution plan for a task."""
        # Auto-select strategy
        if strategy == "auto":
            strategy = self._select_strategy(task_description)

        # Decompose task
        decomposed = self._decompose(task_description, task_id, strategy)
        if not decomposed.subtasks:
            # Single task, no decomposition needed
            subtask = TaskContract(
                task_id=task_id,
                description=task_description,
                execution_mode=ExecutionMode.PARALLEL,
            )
            decomposed = DecomposedTask(
                original_task_id=task_id,
                original_description=task_description,
                subtasks=[subtask],
                decomposition_strategy="single",
                estimated_total_tokens=decomposed.estimated_total_tokens,
                parallelizable_subtasks=1,
                sequential_subtasks=1,
            )

        # Build DAG
        dag = self._build_dag(decomposed)

        # Validate
        cycles = dag.detect_cycles()
        if cycles:
            return Result.err(f"Cycles detected in DAG: {cycles}")

        # Calculate levels
        levels = dag.get_levels()

        # Calculate critical path
        critical_path = dag.get_critical_path()

        # Calculate metrics
        total_duration = sum(
            dag._nodes[node_id].estimated_duration_ms
            for node_id in critical_path
        )

        max_parallel = max(len(nodes) for nodes in levels.values()) if levels else 1

        return Result.ok(ExecutionDAG(
            dag_id=f"dag-{task_id}",
            nodes=dag._nodes,
            levels=levels,
            critical_path=critical_path,
            estimated_total_duration_ms=total_duration,
            max_parallelism=max_parallel,
        ))

    def _select_strategy(self, description: str) -> str:
        """Select decomposition strategy based on task description."""
        desc_lower = description.lower()

        # Check for file patterns
        if any(word in desc_lower for word in ["file", "files", "edit", "modify", "update"]):
            return "by_file"

        # Check for component patterns
        if any(word in desc_lower for word in ["component", "module", "feature", "refactor"]):
            return "by_component"

        # Check for capability patterns
        if any(word in desc_lower for word in ["test", "build", "lint", "format"]):
            return "by_capability"

        return "sequential"

    def _decompose(
        self,
        description: str,
        task_id: str,
        strategy: str,
    ) -> DecomposedTask:
        """Decompose task using selected strategy."""
        decomposer = self._decomposition_strategies.get(strategy, self._decompose_sequential)
        return decomposer(description, task_id)

    def _decompose_by_capability(
        self,
        description: str,
        task_id: str,
    ) -> DecomposedTask:
        """Decompose by required capabilities."""
        # Simple heuristic: split by common development tasks
        subtasks: List[TaskContract] = []

        # Identify task types from description
        task_types = []
        desc_lower = description.lower()

        if "test" in desc_lower or "tests" in desc_lower:
            task_types.append(("test", "Run and validate tests"))
        if "build" in desc_lower or "compile" in desc_lower:
            task_types.append(("build", "Build the project"))
        if "lint" in desc_lower or "format" in desc_lower:
            task_types.append(("lint", "Lint and format code"))
        if "type" in desc_lower or "check" in desc_lower:
            task_types.append(("typecheck", "Run type checks"))

        if not task_types:
            # Single task
            return DecomposedTask(
                original_task_id=task_id,
                original_description=description,
                subtasks=[],
                decomposition_strategy="by_capability",
                estimated_total_tokens=len(description) * 2,
                parallelizable_subtasks=0,
                sequential_subtasks=0,
            )

        # Create subtasks
        previous_task_id: Optional[str] = None
        for i, (cap, desc) in enumerate(task_types):
            subtask_id = f"{task_id}-sub-{i+1}"

            subtask = TaskContract(
                task_id=subtask_id,
                parent_task_id=task_id,
                description=desc,
                required_capabilities=[cap],
                execution_mode=ExecutionMode.PARALLEL,
                estimated_tokens=500,
            )

            if previous_task_id:
                subtask = subtask.add_dependency(previous_task_id)

            subtasks.append(subtask)
            previous_task_id = subtask_id

        return DecomposedTask(
            original_task_id=task_id,
            original_description=description,
            subtasks=subtasks,
            decomposition_strategy="by_capability",
            estimated_total_tokens=len(subtasks) * 500,
            parallelizable_subtasks=len(subtasks),
            sequential_subtasks=len(subtasks),
        )

    def _decompose_by_file(
        self,
        description: str,
        task_id: str,
    ) -> DecomposedTask:
        """Decompose by affected files."""
        # Extract file patterns from description
        import re

        # Find file patterns like *.py, src/**/*.ts, etc.
        file_patterns = re.findall(r"[\w*./-]+\.[\w*]+", description)

        if not file_patterns:
            return DecomposedTask(
                original_task_id=task_id,
                original_description=description,
                subtasks=[],
                decomposition_strategy="by_file",
                estimated_total_tokens=len(description) * 2,
                parallelizable_subtasks=0,
                sequential_subtasks=0,
            )

        subtasks: List[TaskContract] = []
        for i, pattern in enumerate(file_patterns[:10]):  # Max 10 subtasks
            subtask_id = f"{task_id}-file-{i+1}"

            subtask = TaskContract(
                task_id=subtask_id,
                parent_task_id=task_id,
                description=f"Process files matching {pattern}",
                execution_mode=ExecutionMode.PARALLEL,
                estimated_tokens=300,
            )
            subtasks.append(subtask)

        return DecomposedTask(
            original_task_id=task_id,
            original_description=description,
            subtasks=subtasks,
            decomposition_strategy="by_file",
            estimated_total_tokens=len(subtasks) * 300,
            parallelizable_subtasks=len(subtasks),
            sequential_subtasks=0,
        )

    def _decompose_by_component(
        self,
        description: str,
        task_id: str,
    ) -> DecomposedTask:
        """Decompose by software components."""
        # Identify components mentioned in description
        components = []
        desc_lower = description.lower()

        # Common component keywords
        component_keywords = [
            "api", "ui", "database", "cache", "auth", "logging",
            "validation", "service", "controller", "repository",
        ]

        for keyword in component_keywords:
            if keyword in desc_lower:
                components.append(keyword)

        if not components:
            return DecomposedTask(
                original_task_id=task_id,
                original_description=description,
                subtasks=[],
                decomposition_strategy="by_component",
                estimated_total_tokens=len(description) * 2,
                parallelizable_subtasks=0,
                sequential_subtasks=0,
            )

        subtasks: List[TaskContract] = []
        for i, component in enumerate(components):
            subtask_id = f"{task_id}-comp-{i+1}"

            subtask = TaskContract(
                task_id=subtask_id,
                parent_task_id=task_id,
                description=f"Update {component} component",
                execution_mode=ExecutionMode.PARALLEL,
                estimated_tokens=400,
            )
            subtasks.append(subtask)

        return DecomposedTask(
            original_task_id=task_id,
            original_description=description,
            subtasks=subtasks,
            decomposition_strategy="by_component",
            estimated_total_tokens=len(subtasks) * 400,
            parallelizable_subtasks=len(subtasks),
            sequential_subtasks=0,
        )

    def _decompose_sequential(
        self,
        description: str,
        task_id: str,
    ) -> DecomposedTask:
        """Sequential decomposition (no splitting)."""
        return DecomposedTask(
            original_task_id=task_id,
            original_description=description,
            subtasks=[],
            decomposition_strategy="sequential",
            estimated_total_tokens=len(description) * 2,
            parallelizable_subtasks=0,
            sequential_subtasks=1,
        )

    def _build_dag(self, decomposed: DecomposedTask) -> DependencyGraph:
        """Build dependency graph from decomposed tasks."""
        dag = DependencyGraph()

        # Add nodes
        for subtask in decomposed.subtasks:
            node = ExecutionNode(
                node_id=subtask.task_id,
                task=subtask,
                estimated_duration_ms=subtask.timeout_seconds * 1000,
            )
            dag.add_node(node)

        # Add edges from dependencies
        for subtask in decomposed.subtasks:
            for dep_id in subtask.dependencies:
                if dep_id in dag._nodes:
                    dag.add_edge(dep_id, subtask.task_id)

        return dag
