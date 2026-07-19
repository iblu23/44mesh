"""
runtime/phase3/bootstrap.py
Factory for creating a fully wired Phase3Runtime.

Wires together:
- MemoryManager (3-tier memory)
- Blackboard + EventBridge (shared state)
- DelegationEngine (bounded recursion delegation)
- ConsolidationEngine (workflow template extraction)
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from runtime.collaboration.blackboard import Blackboard
from runtime.collaboration.conflict_bridge import ConflictBridge
from runtime.collaboration.event_bridge import EventBridge
from runtime.consolidation.engine import ConsolidationEngine
from runtime.delegation.engine import DelegationEngine
from runtime.memory.episodic import EpisodicMemory
from runtime.memory.graph import KnowledgeGraph
from runtime.memory.manager import MemoryManager
from runtime.memory.semantic import SemanticIndex
from runtime.orchestration.planner import TaskPlanner
from runtime.orchestration.router import AgentRegistry, RoutingEngine
from runtime.orchestration.scheduler import ParallelScheduler, TaskExecutor
from runtime.phase3.config import Phase3Config
from runtime.phase3.types import Phase3Runtime


def create_phase3_runtime(
    persist_dir: Path,
    config: Optional[Phase3Config] = None,
    event_router: Optional[object] = None,
    event_publisher: Optional[object] = None,
) -> Phase3Runtime:
    """
    Create a fully wired Phase3Runtime.

    Args:
        persist_dir: Directory for persistent storage
        config: Phase3Config (uses defaults if None)
        event_router: Optional EventRouter for EventBridge
        event_publisher: Optional TypedPublisher for EventBridge

    Returns:
        Phase3Runtime with all components wired together.
    """
    cfg = config or Phase3Config()

    # Memory
    memory = MemoryManager(
        persist_dir=persist_dir,
        working_capacity=cfg.working_capacity,
        working_ttl=cfg.working_ttl_seconds,
        stm_ttl_hours=cfg.stm_ttl_hours,
        stm_max_sessions=cfg.stm_max_sessions,
        ltm_retention=cfg.ltm_retention,
    )

    # Blackboard
    blackboard = Blackboard(event_router=event_router)

    # Event Bridge (optional, requires event router)
    event_bridge: Optional[EventBridge] = None
    if event_router is not None and event_publisher is not None:
        event_bridge = EventBridge(
            blackboard=blackboard,
            event_router=event_router,
            publisher=event_publisher,
        )
        event_bridge.connect()

    # Conflict Bridge
    conflict_bridge = ConflictBridge(blackboard=blackboard)

    # Delegation
    planner = TaskPlanner()
    agent_registry = AgentRegistry()
    routing_engine = RoutingEngine(agent_registry)
    executor = TaskExecutor(
        registry=agent_registry,
        router=routing_engine,
    )
    scheduler = ParallelScheduler(executor)

    delegation = DelegationEngine(
        planner=planner,
        router=routing_engine,
        scheduler=scheduler,
        blackboard=blackboard,
        memory=memory,
        max_depth=cfg.delegation_max_depth,
        token_budget=cfg.delegation_token_budget,
        conflict_bridge=conflict_bridge,
    )

    # Consolidation
    consolidation = ConsolidationEngine(
        episodic_memory=memory.episodic_memory,
        semantic_index=memory.semantic_index,
        knowledge_graph=memory.knowledge_graph,
        memory_manager=memory,
        min_episodes=cfg.consolidation_min_episodes,
        min_success_rate=cfg.consolidation_min_success_rate,
    )

    return Phase3Runtime(
        memory=memory,
        blackboard=blackboard,
        event_bridge=event_bridge,
        delegation=delegation,
        consolidation=consolidation,
        conflict_bridge=conflict_bridge,
    )
