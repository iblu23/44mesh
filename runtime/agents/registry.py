"""
runtime/agents/registry.py
Agent registry for auto-discovery and management of all mesh agents.

Provides:
- Auto-discovery of all 16 agents
- Registration and lookup by ID
- Capability-based agent selection
- Health monitoring
"""

from __future__ import annotations

import importlib
import inspect
import logging
import pkgutil
from typing import Any, Dict, List, Optional, Type

from runtime.agents.base import BaseAgent
from runtime.interfaces import AgentCapability, Result


# =============================================================================
# Union-Find (Disjoint Set Union) for O(α(n)) Cycle Detection
# =============================================================================

class UnionFind:
    """
    Union-Find data structure with path compression and union by rank.
    
    Provides near O(1) amortized time complexity for cycle detection
    during agent dependency registration.
    """

    def __init__(self) -> None:
        self._parent: Dict[str, str] = {}
        self._rank: Dict[str, int] = {}

    def make_set(self, node: str) -> None:
        """Create a new set for a node."""
        if node not in self._parent:
            self._parent[node] = node
            self._rank[node] = 0

    def find(self, node: str) -> str:
        """Find the root of the set containing node (with path compression)."""
        if node not in self._parent:
            self.make_set(node)
        if self._parent[node] != node:
            self._parent[node] = self.find(self._parent[node])
        return self._parent[node]

    def union(self, node1: str, node2: str) -> bool:
        """
        Union two sets. Returns True if cycle detected (nodes already in same set).
        
        Uses union by rank for optimal tree height.
        """
        root1, root2 = self.find(node1), self.find(node2)
        if root1 == root2:
            return True  # Cycle detected - nodes already connected
        
        # Union by rank
        if self._rank[root1] < self._rank[root2]:
            root1, root2 = root2, root1
        self._parent[root2] = root1
        if self._rank[root1] == self._rank[root2]:
            self._rank[root1] += 1
        return False

    def connected(self, node1: str, node2: str) -> bool:
        """Check if two nodes are in the same set."""
        return self.find(node1) == self.find(node2)

    def get_components(self) -> Dict[str, List[str]]:
        """Get all connected components."""
        components: Dict[str, List[str]] = {}
        for node in self._parent:
            root = self.find(node)
            if root not in components:
                components[root] = []
            components[root].append(node)
        return components


# =============================================================================
# Agent Dependency Graph with Union-Find Cycle Detection
# =============================================================================

class AgentDependencyGraph:
    """
    Agent dependency graph with Union-Find for O(α(n)) registration cycle detection.
    
    Replaces O(n²) nested loop cycle detection with near-O(1) Union-Find operations.
    Supports both:
    - Undirected cycle detection during eager registration (Union-Find)
    - Directed cycle detection for topological sorting (DFS/Kahn)
    """

    def __init__(self) -> None:
        self._uf = UnionFind()
        self._dependencies: Dict[str, List[str]] = {}  # agent_id -> list of dependency agent_ids
        self._dependents: Dict[str, List[str]] = {}    # agent_id -> list of dependent agent_ids

    def add_dependency(self, agent_id: str, depends_on: str) -> bool:
        """
        Add a directed dependency edge. Returns True if cycle detected.
        
        Uses Union-Find for O(α(n)) cycle detection during registration.
        Edge is only added if no cycle would be created.
        """
        self._uf.make_set(agent_id)
        self._uf.make_set(depends_on)
        
        # Check for cycle using Union-Find (undirected cycle detection)
        cycle_detected = self._uf.union(agent_id, depends_on)
        
        # Only add to adjacency lists if no cycle
        if not cycle_detected:
            if agent_id not in self._dependencies:
                self._dependencies[agent_id] = []
            if depends_on not in self._dependents:
                self._dependents[depends_on] = []
            
            if depends_on not in self._dependencies[agent_id]:
                self._dependencies[agent_id].append(depends_on)
            if agent_id not in self._dependents[depends_on]:
                self._dependents[depends_on].append(agent_id)
        
        return cycle_detected

    def has_cycle(self) -> bool:
        """Check if graph has any directed cycles."""
        return self.has_cycle_directed()

    def has_cycle_directed(self) -> bool:
        """Check for directed cycles using DFS (for topological sort)."""
        visited = set()
        rec_stack = set()
        
        def dfs(node: str) -> bool:
            visited.add(node)
            rec_stack.add(node)
            
            for neighbor in self._dependencies.get(node, []):
                if neighbor not in visited:
                    if dfs(neighbor):
                        return True
                elif neighbor in rec_stack:
                    return True
            
            rec_stack.remove(node)
            return False
        
        for node in self._dependencies:
            if node not in visited:
                if dfs(node):
                    return True
        
        return False

    def get_cycles(self) -> List[List[str]]:
        """Get all directed cycles in the graph (for reporting)."""
        cycles: List[List[str]] = []
        visited = set()
        rec_stack = set()
        path: List[str] = []
        
        def dfs(node: str) -> None:
            visited.add(node)
            rec_stack.add(node)
            path.append(node)
            
            for neighbor in self._dependencies.get(node, []):
                if neighbor not in visited:
                    dfs(neighbor)
                elif neighbor in rec_stack:
                    # Found cycle
                    cycle_start = path.index(neighbor)
                    cycles.append(path[cycle_start:] + [neighbor])
            
            path.pop()
            rec_stack.remove(node)
        
        for node in self._dependencies:
            if node not in visited:
                dfs(node)
        
        return cycles

    def topological_sort(self) -> List[str]:
        """
        Topological sort using Kahn's algorithm (BFS).
        
        Returns agents in order such that dependencies come before dependents.
        Raises ValueError if graph has directed cycles.
        """
        if self.has_cycle_directed():
            raise ValueError("Graph has directed cycles - cannot topologically sort")
        
        # Calculate in-degrees
        in_degree: Dict[str, int] = {}
        all_nodes = set(self._dependencies.keys()) | set(self._dependents.keys())
        
        for node in all_nodes:
            in_degree[node] = 0
        
        for node, deps in self._dependencies.items():
            for dep in deps:
                in_degree[dep] = in_degree.get(dep, 0) + 1
        
        # Queue of nodes with no incoming edges
        queue = [node for node, deg in in_degree.items() if deg == 0]
        result: List[str] = []
        
        while queue:
            node = queue.pop(0)
            result.append(node)
            
            for dependent in self._dependents.get(node, []):
                in_degree[dependent] -= 1
                if in_degree[dependent] == 0:
                    queue.append(dependent)
        
        if len(result) != len(all_nodes):
            raise ValueError("Graph has cycles - cannot topologically sort")
        
        return result

    def get_dependencies(self, agent_id: str) -> List[str]:
        """Get direct dependencies of an agent."""
        return self._dependencies.get(agent_id, [])

    def get_dependents(self, agent_id: str) -> List[str]:
        """Get agents that depend on this agent."""
        return self._dependents.get(agent_id, [])

    def topological_sort(self) -> List[str]:
        """Return agents in topological order (dependencies first)."""
        # Collect all nodes from both dependencies and dependents
        all_nodes: set = set()
        for node in self._dependencies:
            all_nodes.add(node)
            all_nodes.update(self._dependencies[node])
        for node in self._dependents:
            all_nodes.add(node)
            all_nodes.update(self._dependents[node])
        
        # in_degree[node] = number of dependencies this node has
        # Edge: agent_id -> depends_on means agent_id depends on depends_on
        # So depends_on must be processed before agent_id
        # in_degree[agent_id] = number of things agent_id depends on
        in_degree: Dict[str, int] = {node: 0 for node in all_nodes}
        
        # Calculate in-degrees
        for agent, deps in self._dependencies.items():
            for dep in deps:
                # agent depends on dep, so agent's in-degree increases
                in_degree[agent] += 1
        
        # Kahn's algorithm
        queue = [node for node, degree in in_degree.items() if degree == 0]
        result = []
        
        while queue:
            node = queue.pop(0)
            result.append(node)
            # node is now processed; its dependents can have their in-degree reduced
            for dependent in self._dependents.get(node, []):
                in_degree[dependent] -= 1
                if in_degree[dependent] == 0:
                    queue.append(dependent)
        
        if len(result) != len(in_degree):
            raise ValueError("Graph has cycles - cannot topologically sort")
        
        return result


# =============================================================================
# Agent Registry
# =============================================================================

class AgentRegistry:
    """
    Central registry for all agents in the mesh.

    Auto-discovers agents from core, specialists, and subagents packages.
    Provides lookup by ID, capability-based filtering, and health monitoring.
    Includes Union-Find based dependency graph for O(n) cycle detection.
    """

    _instance: Optional["AgentRegistry"] = None

    def __new__(cls) -> "AgentRegistry":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self) -> None:
        if self._initialized:
            return

        self._agents: Dict[str, BaseAgent] = {}
        self._agent_classes: Dict[str, Type[BaseAgent]] = {}
        self._capability_index: Dict[AgentCapability, List[str]] = {}
        self._dependency_graph = AgentDependencyGraph()
        self._initialized = True

    @property
    def agent_count(self) -> int:
        """Return number of registered agents."""
        return len(self._agents)

    def register(self, agent: BaseAgent, dependencies: Optional[List[str]] = None) -> None:
        """
        Register an agent instance with optional dependencies.
        
        Args:
            agent: Agent instance to register
            dependencies: Optional list of agent_ids this agent depends on
            
        Raises:
            ValueError: If adding dependency would create a cycle
        """
        agent_id = agent.agent_id
        self._agents[agent_id] = agent
        self._agent_classes[agent_id] = type(agent)

        # Index by capability
        for cap in agent.capabilities:
            if cap not in self._capability_index:
                self._capability_index[cap] = []
            if agent_id not in self._capability_index[cap]:
                self._capability_index[cap].append(agent_id)

        # Register dependencies with cycle detection
        if dependencies:
            for dep_id in dependencies:
                cycle = self._dependency_graph.add_dependency(agent_id, dep_id)
                if cycle:
                    raise ValueError(
                        f"Cycle detected: registering agent '{agent_id}' with dependency '{dep_id}' "
                        f"would create a circular dependency"
                    )

    def unregister(self, agent_id: str) -> bool:
        """Unregister an agent by ID."""
        if agent_id not in self._agents:
            return False

        agent = self._agents[agent_id]

        # Remove from capability index
        for cap in agent.capabilities:
            if cap in self._capability_index:
                if agent_id in self._capability_index[cap]:
                    self._capability_index[cap].remove(agent_id)

        # Note: Union-Find doesn't support efficient removal
        # Would need rebuild for full dynamic support

        del self._agents[agent_id]
        del self._agent_classes[agent_id]
        return True

    def get(self, agent_id: str) -> Optional[BaseAgent]:
        """Get agent by ID."""
        return self._agents.get(agent_id)

    def get_class(self, agent_id: str) -> Optional[Type[BaseAgent]]:
        """Get agent class by ID."""
        return self._agent_classes.get(agent_id)

    def list_agents(self) -> List[str]:
        """List all registered agent IDs."""
        return list(self._agents.keys())

    def find_by_capability(
        self, capability: AgentCapability
    ) -> List[BaseAgent]:
        """Find all agents with a given capability."""
        agent_ids = self._capability_index.get(capability, [])
        return [self._agents[aid] for aid in agent_ids if aid in self._agents]

    def find_by_capabilities(
        self, capabilities: List[AgentCapability], match_all: bool = False
    ) -> List[BaseAgent]:
        """
        Find agents by capabilities.

        Args:
            capabilities: List of required capabilities
            match_all: If True, agent must have ALL capabilities
                       If False, agent must have ANY capability
        """
        if not capabilities:
            return list(self._agents.values())

        if match_all:
            # Agent must have all capabilities
            agent_ids: Optional[set] = None
            for cap in capabilities:
                cap_agents = set(self._capability_index.get(cap, []))
                if agent_ids is None:
                    agent_ids = cap_agents
                else:
                    agent_ids &= cap_agents
            return (
                [self._agents[aid] for aid in agent_ids if aid in self._agents]
                if agent_ids
                else []
            )
        else:
            # Agent must have any capability
            agent_ids: set = set()
            for cap in capabilities:
                agent_ids.update(self._capability_index.get(cap, []))
            return [self._agents[aid] for aid in agent_ids if aid in self._agents]

    def select_best_for_task(
        self,
        required_capabilities: List[AgentCapability],
        context: Optional[Dict[str, Any]] = None,
    ) -> Optional[BaseAgent]:
        """
        Select best agent for a task based on capabilities.

        Simple scoring: agent with most matching capabilities wins.
        Could be enhanced with performance history, load, etc.
        """
        candidates = self.find_by_capabilities(required_capabilities, match_all=True)

        if not candidates:
            # Fall back to any matching capability
            candidates = self.find_by_capabilities(required_capabilities, match_all=False)

        if not candidates:
            return None

        # Score by number of matching capabilities
        def score(agent: BaseAgent) -> int:
            return sum(1 for cap in required_capabilities if cap in agent.capabilities)

        # Return highest scoring agent
        return max(candidates, key=score)

    def get_dependency_order(self) -> List[str]:
        """
        Get agents in topological order (dependencies first).
        
        Uses Union-Find based dependency graph for O(n) cycle detection.
        """
        return self._dependency_graph.topological_sort()

    def detect_cycles(self) -> List[List[str]]:
        """Detect and return all cycles in the agent dependency graph."""
        return self._dependency_graph.get_cycles()

    def get_agent_dependencies(self, agent_id: str) -> List[str]:
        """Get direct dependencies of an agent."""
        return self._dependency_graph.get_dependencies(agent_id)

    def get_agent_dependents(self, agent_id: str) -> List[str]:
        """Get agents that depend on this agent."""
        return self._dependency_graph.get_dependents(agent_id)

    async def initialize_all(self) -> Dict[str, Result[None, Exception]]:
        """Initialize all registered agents."""
        results: Dict[str, Result[None, Exception]] = {}
        for agent_id, agent in self._agents.items():
            results[agent_id] = await agent.initialize()
        return results

    async def health_check_all(self) -> Dict[str, Any]:
        """Perform health check on all agents."""
        results = {}
        for agent_id, agent in self._agents.items():
            health = await agent.health_check()
            results[agent_id] = {
                "status": health.status,
                "message": health.message,
                "checks": health.checks,
            }
        return results

    async def shutdown_all(self) -> Dict[str, Result[None, Exception]]:
        """Shutdown all registered agents."""
        results: Dict[str, Result[None, Exception]] = {}
        for agent_id, agent in self._agents.items():
            results[agent_id] = await agent.shutdown()
        return results

    def _discover_agents(self) -> None:
        """Auto-discover and register all agents."""
        # Import all agent modules to trigger registration
        packages = [
            "runtime.agents.core",
            "runtime.agents.specialists",
            "runtime.agents.subagents",
        ]

        for package_name in packages:
            try:
                package = importlib.import_module(package_name)
                if hasattr(package, "__path__"):
                    for _, name, ispkg in pkgutil.iter_modules(package.__path__):
                        if not ispkg and not name.startswith("_"):
                            try:
                                module = importlib.import_module(
                                    f"{package_name}.{name}"
                                )
                                # Look for agent classes
                                for attr_name in dir(module):
                                    attr = getattr(module, attr_name)
                                    if (
                                        inspect.isclass(attr)
                                        and issubclass(attr, BaseAgent)
                                        and attr is not BaseAgent
                                        and not inspect.isabstract(attr)
                                    ):
                                        # Found an agent class
                                        try:
                                            instance = attr()
                                            self.register(instance)
                                        except Exception as exc:
                                            logging.warning(
                                                "Agent auto-discovery failed for %s.%s: %s",
                                                package_name, attr_name, exc
                                            )
                            except Exception as exc:
                                logging.warning(
                                    "Agent auto-discovery failed to load module %s.%s: %s",
                                    package_name, name, exc
                                )
            except Exception as exc:
                logging.warning(
                    "Agent auto-discovery failed to import package %s: %s",
                    package_name, exc
                )


# =============================================================================
# Global Registry Access
# =============================================================================

_registry: Optional[AgentRegistry] = None


def get_registry() -> AgentRegistry:
    """Get or create the global agent registry."""
    global _registry
    if _registry is None:
        _registry = AgentRegistry()
        _registry._discover_agents()
    return _registry


def reset_registry() -> None:
    """Reset the global registry (mainly for testing)."""
    global _registry
    _registry = None
    AgentRegistry._instance = None
