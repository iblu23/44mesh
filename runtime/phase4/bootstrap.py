"""
runtime/phase4/bootstrap.py
Factory for creating a fully wired Phase4Runtime.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from runtime.collaboration.blackboard import Blackboard
from runtime.consolidation.engine import ConsolidationEngine
from runtime.delegation.engine import DelegationEngine
from runtime.evolution.skills import SkillEvolutionTracker
from runtime.learning.feedback import ExecutionFeedbackHook
from runtime.learning.pipeline import LearningPipeline
from runtime.learning.triggers import LearningTriggerManager
from runtime.memory.manager import MemoryManager
from runtime.orchestration.router import RoutingEngine
from runtime.orchestration.scheduler import ParallelScheduler
from runtime.orchestration.skill_registry import SkillRegistry
from runtime.phase3.bootstrap import create_phase3_runtime
from runtime.phase3.config import Phase3Config
from runtime.phase3.types import Phase3Runtime
from runtime.phase4.config import Phase4Config
from runtime.phase4.types import Phase4Runtime
from runtime.playbooks.dag_builder import PlaybookDAGBuilder
from runtime.playbooks.executor import PlaybookExecutor
from runtime.playbooks.generator import PlaybookGenerator
from runtime.playbooks.router import PlaybookRouter
from runtime.registration.adapter import ToolAdapter
from runtime.registration.registrar import SkillRegistrar
from runtime.registration.writer import RegistryWriter
from runtime.synthesis.engine import ToolSynthesisEngine
from runtime.synthesis.registry import ToolRegistry


def create_phase4_runtime(
    persist_dir: Path,
    phase3: Optional[Phase3Runtime] = None,
    config: Optional[Phase4Config] = None,
    skill_registry: Optional[SkillRegistry] = None,
    evolution_tracker: Optional[SkillEvolutionTracker] = None,
    skills_json_path: Optional[Path] = None,
) -> Phase4Runtime:
    """
    Create a fully wired Phase4Runtime.

    Args:
        persist_dir: Directory for persistent storage.
        phase3: Existing Phase3Runtime (created if None).
        config: Phase4Config (uses defaults if None).
        skill_registry: Existing SkillRegistry (created if None).
        evolution_tracker: Existing SkillEvolutionTracker (created if None).
        skills_json_path: Path to skills/skills.json for hot-reload.

    Returns:
        Phase4Runtime with all components wired together.
    """
    cfg = config or Phase4Config()

    if phase3 is None:
        phase3 = create_phase3_runtime(persist_dir=persist_dir)

    memory = phase3.memory
    blackboard = phase3.blackboard
    consolidation = phase3.consolidation
    delegation = phase3.delegation

    if skill_registry is None:
        skill_registry = SkillRegistry(
            persistence_path=persist_dir / "skills_runtime.json",
        )

    if evolution_tracker is None:
        # Get event bus from phase3 if available
        event_bus = getattr(phase3, 'event_bus', None) if phase3 else None
        evolution_tracker = SkillEvolutionTracker(event_bus=event_bus)

    tool_registry = ToolRegistry(
        persist_dir=persist_dir / "tools",
    )

    synthesis_engine = ToolSynthesisEngine(
        consolidation=consolidation,
        tool_registry=tool_registry,
        episodic_memory=memory.episodic_memory,
        min_success_rate=cfg.synthesis_min_success_rate,
        min_episodes=cfg.synthesis_min_episodes,
        max_variance=cfg.synthesis_max_variance,
        min_f1=cfg.synthesis_validation_min_f1,
        min_test_cases=cfg.synthesis_validation_min_test_cases,
    )

    playbook_generator = PlaybookGenerator(
        memory=memory,
        tool_registry=tool_registry,
        max_total_tokens=cfg.playbook_max_total_tokens,
        max_total_duration_ms=cfg.playbook_max_total_duration_ms,
    )

    adapter = ToolAdapter()
    writer = RegistryWriter(
        skill_registry=skill_registry,
        skills_json_path=skills_json_path,
    )
    skill_registrar = SkillRegistrar(
        skill_registry=skill_registry,
        writer=writer,
        adapter=adapter,
        evolution_tracker=evolution_tracker,
        blackboard=blackboard,
    )

    playbook_router = PlaybookRouter(
        generator=playbook_generator,
        min_success_rate=cfg.playbook_min_success_rate,
        min_usage_count=cfg.playbook_min_usage_count,
    )

    dag_builder = PlaybookDAGBuilder(
        tool_registry=tool_registry,
        routing_engine=delegation._router,
    )

    playbook_executor = PlaybookExecutor(
        scheduler=delegation._scheduler,
        blackboard=blackboard,
        generator=playbook_generator,
    )

    learning_pipeline = LearningPipeline(
        consolidation=consolidation,
        synthesis_engine=synthesis_engine,
        playbook_generator=playbook_generator,
        skill_registrar=skill_registrar,
        evolution_tracker=evolution_tracker,
        blackboard=blackboard,
        tool_registry=tool_registry,
    )

    trigger_manager = LearningTriggerManager(
        pipeline=learning_pipeline,
        episode_threshold=cfg.learning_episode_threshold,
        time_interval_hours=cfg.learning_time_interval_hours,
        max_cycles_per_day=cfg.learning_max_cycles_per_day,
    )

    feedback_hook = ExecutionFeedbackHook(
        evolution_tracker=evolution_tracker,
        tool_registry=tool_registry,
        trigger_manager=trigger_manager,
        blackboard=blackboard,
    )

    return Phase4Runtime(
        phase3=phase3,
        synthesis_engine=synthesis_engine,
        tool_registry=tool_registry,
        playbook_generator=playbook_generator,
        skill_registrar=skill_registrar,
        playbook_router=playbook_router,
        playbook_executor=playbook_executor,
        dag_builder=dag_builder,
        learning_pipeline=learning_pipeline,
        trigger_manager=trigger_manager,
        feedback_hook=feedback_hook,
        skill_registry=skill_registry,
        evolution_tracker=evolution_tracker,
    )
