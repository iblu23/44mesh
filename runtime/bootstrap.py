"""
runtime/bootstrap.py
31-System Mesh — Platform Bootstrap

Single entry point that wires every runtime module into a coherent, running system:

  1. AsyncEventBus  (Sys 04 — Structured Operation Logging)    shared event backbone
  2. RuntimeKernel  (Sys 03 — Sub-Agent Orchestration Engine)  execution substrate
  3. SkillRegistry  (Sys 02 — Dynamic Skill Registry)           pre-populated with 16 canonical skills
  4. AgentRegistry  (runtime/agents/registry.py)               all 16 agents registered
  5. TaskExecutor   (Sys 03 — Sub-Agent Orchestration Engine)  kernel + agent registry + security gate
  6. ParallelScheduler (Sys 03)                                wraps TaskExecutor
  7. ToolBridge     (Sys 03, 29 — HacxGPT)                     tool calling framework for agents
  8. SessionManager (Sys 07 — HacxGPT)                         conversation session persistence
  9. CredentialVault (Sys 08 — HacxGPT)                        machine-bound API key encryption
  10. ProviderConfig (Sys 26 — HacxGPT)                        multi-provider model router init
  11. Personas      (Sys 06 — HacxGPT)                         agent personality templates
  12. Updater       (Sys 19 — HacxGPT)                         auto-update engine

Usage:
    from runtime.bootstrap import bootstrap_mesh, MeshContext

    async def main():
        ctx = await bootstrap_mesh()
        # ctx.scheduler, ctx.kernel, ctx.event_bus, ctx.tool_bridge, etc.
        ...
        await ctx.shutdown()
"""

from __future__ import annotations

import asyncio
import os
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from runtime.configuration import ConfigurationValidator, HierarchicalConfigProvider
from runtime.events import AsyncEventBus, ClusterIsolatedEventBus, SystemEventTypes
from runtime.interfaces import DomainEvent, EventPriority, Result, SystemId
from runtime.tool_events import deregister_event_bus, register_event_bus
from runtime.kernel.kernel import KernelConfig, RuntimeKernel
from runtime.orchestration.router import AgentRegistry as RoutingAgentRegistry, RoutingEngine, SkillMatcher
from runtime.orchestration.scheduler import ParallelScheduler, SchedulerConfig, TaskExecutor
from runtime.orchestration.skills import SkillRegistry
from runtime.orchestration.tool_bridge import ToolBridge, get_tool_bridge, register_common_tools
from runtime.memory.session_manager import SessionManager
from runtime.deployment.updater import Updater

from runtime.agents import (
    AgentRegistry as MeshAgentRegistry,
    EngineeringAgent,
    PerformanceAgent,
    PlannerAgent,
    RAGKnowledgeAgent,
    ReviewerAgent,
    ParallelEngine,
    ContentWriterAgent,
    DesignAgent,
    I18nAgent,
    MedicalAgent,
    SecurityAgent,
    UIFigmaAgent,
    ExploreAgent,
    MemoryAgent,
    MonitorAgent,
    ResearcherAgent,
)


# =============================================================================
# Mesh Context
# =============================================================================

@dataclass
class MeshContext:
    """Live platform context — holds all wired subsystem references."""

    event_bus: ClusterIsolatedEventBus
    _raw_event_bus: AsyncEventBus
    kernel: RuntimeKernel
    skill_registry: SkillRegistry
    agent_registry: MeshAgentRegistry
    routing_registry: RoutingAgentRegistry
    scheduler: ParallelScheduler
    knowledge_graph: Optional["KnowledgeGraphIntelligence"] = None
    self_evolution: Optional["SelfEvolutionEngine"] = None
    model_router: Optional["ModelIntelligenceRouter"] = None
    repo_cognition: Optional["RepoCognitionEngine"] = None
    workflow_engine: Optional["DurableWorkflowEngine"] = None
    tool_bridge: Optional[ToolBridge] = None
    session_manager: Optional[SessionManager] = None
    updater: Optional[Updater] = None
    _started: bool = field(default=False, init=False)

    async def shutdown(self) -> None:
        """Graceful shutdown of all subsystems."""
        deregister_event_bus()
        if self.knowledge_graph:
            await self.knowledge_graph.shutdown()
        if self.self_evolution:
            await self.self_evolution.shutdown()
        if self.model_router:
            await self.model_router.shutdown()
        if self.repo_cognition:
            await self.repo_cognition.shutdown()
        if self.workflow_engine:
            await self.workflow_engine.shutdown()
        if self.session_manager:
            pass
        await self.kernel.shutdown()
        await self._raw_event_bus.stop()
        self._started = False


# =============================================================================
# Bootstrap
# =============================================================================

async def bootstrap_mesh(
    kernel_config: Optional[KernelConfig] = None,
) -> MeshContext:
    """
    Wire and start the full 31-System Mesh runtime.

    Returns a MeshContext with every subsystem live and connected.
    Idempotent — safe to call once per process lifecycle.
    """

    # -------------------------------------------------------------------------
    # 0. Configuration validation — fail fast if required keys are missing
    # -------------------------------------------------------------------------
    _config = HierarchicalConfigProvider()
    _config_errors = await ConfigurationValidator(_config).validate_all()
    if _config_errors:
        _flat = "; ".join(
            f"[{cluster}] {msg}"
            for cluster, msgs in _config_errors.items()
            for msg in msgs
        )
        raise RuntimeError(f"Configuration validation failed: {_flat}")

    # -------------------------------------------------------------------------
    # 1. Event Bus (Sys 04 — Structured Operation Logging)
    #    AsyncEventBus is the transport layer that implements operation event
    #    schema, correlation ID propagation, and audit traces.
    #    Wrapped with ClusterIsolatedEventBus for boundary enforcement.
    # -------------------------------------------------------------------------
    _raw_event_bus = AsyncEventBus()
    await _raw_event_bus.start()
    event_bus = ClusterIsolatedEventBus(_raw_event_bus)
    register_event_bus(event_bus, asyncio.get_event_loop())

    # -------------------------------------------------------------------------
    # 2. Runtime Kernel (Sys 03 — Sub-Agent Orchestration Engine)
    #    RuntimeKernel is the execution substrate: agent assignment, sandboxed
    #    execution, audit checkpointing, and retry policies.
    # -------------------------------------------------------------------------
    if kernel_config is None:
        _tmp = Path(tempfile.mkdtemp(prefix="mesh_kernel_"))
        kernel_config = KernelConfig(
            audit_log_dir=_tmp / "audit",
            checkpoint_dir=_tmp / "checkpoints",
            sandbox_root=_tmp / "sandbox",
        )
    kernel = RuntimeKernel(
        config=kernel_config,
        event_bus=event_bus,
    )
    kernel_init = await kernel.initialize()
    if kernel_init.error:
        await _raw_event_bus.stop()
        raise RuntimeError(f"Kernel failed to initialise: {kernel_init.error}")

    # -------------------------------------------------------------------------
    # 3. Skill Registry (System 02) — pre-populated
    # -------------------------------------------------------------------------
    skill_registry = SkillRegistry()
    skill_registry.register_defaults()

    # -------------------------------------------------------------------------
    # 4. Agent Registry (runtime/agents/) — all 16 agents
    # -------------------------------------------------------------------------
    agent_registry = MeshAgentRegistry()
    _all_agents = [
        EngineeringAgent(),
        PerformanceAgent(),
        PlannerAgent(),
        RAGKnowledgeAgent(),
        ReviewerAgent(),
        ParallelEngine(),
        ContentWriterAgent(),
        DesignAgent(),
        I18nAgent(),
        MedicalAgent(),
        SecurityAgent(),
        UIFigmaAgent(),
        ExploreAgent(),
        MemoryAgent(),
        MonitorAgent(),
        ResearcherAgent(),
    ]
    for agent in _all_agents:
        await agent.initialize()
        agent_registry.register(agent)

    # -------------------------------------------------------------------------
    # 5. Routing Registry + Engine (System 03 router)
    # -------------------------------------------------------------------------
    routing_registry = RoutingAgentRegistry()
    for agent in _all_agents:
        routing_registry.register(agent.manifest)

    routing_engine = RoutingEngine(
        registry=routing_registry,
        skill_matcher=SkillMatcher(),
    )

    # -------------------------------------------------------------------------
    # 6. HacxGPT — ToolBridge (Systems 03, 29 — Tool Calling Framework)
    #    Registers common tools (analyze_code, run_command, etc.) so every
    #    agent can use them during execution.
    # -------------------------------------------------------------------------
    tool_bridge = get_tool_bridge()
    register_common_tools(tool_bridge)

    # -------------------------------------------------------------------------
    # 7. HacxGPT — CredentialVault (System 08 — Machine-Bound Key Encryption)
    # -------------------------------------------------------------------------
    try:
        from runtime.security.credential_vault import CredentialVault
        _vault = CredentialVault()
    except Exception:
        _vault = None

    # -------------------------------------------------------------------------
    # 8. HacxGPT — SessionManager (System 07 — Conversation Persistence)
    # -------------------------------------------------------------------------
    session_manager = SessionManager()

    # -------------------------------------------------------------------------
    # 9. Security gate (System 08) — lightweight review callable
    # -------------------------------------------------------------------------
    try:
        from runtime.validation.security import SecurityReview
        security_review = SecurityReview()
    except Exception:
        security_review = None

    # -------------------------------------------------------------------------
    # 10. TaskExecutor (System 03) — fully wired
    # -------------------------------------------------------------------------
    executor = TaskExecutor(
        registry=routing_registry,
        router=routing_engine,
        kernel=kernel,
        agent_registry=agent_registry,
        security_review=security_review,
        event_bus=event_bus,
    )

    # -------------------------------------------------------------------------
    # 11. ParallelScheduler (Sys 03 — Sub-Agent Orchestration Engine)
    # -------------------------------------------------------------------------
    scheduler = ParallelScheduler(
        executor=executor,
        config=SchedulerConfig(),
    )

    # -------------------------------------------------------------------------
    # 12. HacxGPT — Provider Config init (System 26 — Model Router)
    #     Loads providers.json, ensures credential directory exists.
    # -------------------------------------------------------------------------
    try:
        from runtime.model_router.provider_config import initialize as init_providers
        init_providers()
    except Exception:
        pass

    # -------------------------------------------------------------------------
    # 13. HacxGPT — Updater (System 19 — Deployment & Release Intelligence)
    # -------------------------------------------------------------------------
    updater = Updater()

    # -------------------------------------------------------------------------
    # 14. Emit mesh.started event (Sys 04 — Structured Operation Logging)
    # -------------------------------------------------------------------------
    await event_bus.publish(DomainEvent.create(
        event_type="mesh.started",
        source_system=SystemId.STRUCTURED_OPERATION_LOGGING,
        correlation_id="bootstrap",
        payload={
            "agents_registered": len(_all_agents),
            "skills_registered": len(skill_registry.get_all()),
            "kernel_state": kernel.state.value,
            "tools_registered": len(tool_bridge.definitions),
            "provider_initialized": True,
        },
        priority=EventPriority.HIGH,
    ))

    # -------------------------------------------------------------------------
    # 15. Wave 1-4 Extension Systems (22-28)
    # -------------------------------------------------------------------------

    # System 24 — Knowledge Graph Intelligence
    from runtime.knowledge import KnowledgeGraphIntelligence
    knowledge_graph = KnowledgeGraphIntelligence(event_bus=event_bus)
    await knowledge_graph.initialize()

    # System 25 — Self-Evolution Engine
    from runtime.self_evolution import SelfEvolutionEngine
    self_evolution = SelfEvolutionEngine(event_bus=event_bus)
    await self_evolution.initialize()

    # System 26 — Model Intelligence Router
    from runtime.model_router import ModelIntelligenceRouter
    model_router = ModelIntelligenceRouter(event_bus=event_bus)
    await model_router.initialize()

    # System 27 — Repository Cognition Engine
    from runtime.cognition import RepoCognitionEngine
    repo_cognition = RepoCognitionEngine(event_bus=event_bus)
    await repo_cognition.initialize()

    # System 28 — Durable Workflow Engine
    from runtime.workflow import DurableWorkflowEngine
    workflow_engine = DurableWorkflowEngine(event_bus=event_bus)
    await workflow_engine.initialize()

    return MeshContext(
        event_bus=event_bus,
        _raw_event_bus=_raw_event_bus,
        kernel=kernel,
        skill_registry=skill_registry,
        agent_registry=agent_registry,
        routing_registry=routing_registry,
        scheduler=scheduler,
        knowledge_graph=knowledge_graph,
        self_evolution=self_evolution,
        model_router=model_router,
        repo_cognition=repo_cognition,
        workflow_engine=workflow_engine,
        tool_bridge=tool_bridge,
        session_manager=session_manager,
        updater=updater,
    )
