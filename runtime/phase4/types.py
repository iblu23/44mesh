"""
runtime/phase4/types.py
Phase4Runtime — container for all Phase 4 runtime components.
"""

from __future__ import annotations

from dataclasses import dataclass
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
from runtime.phase3.types import Phase3Runtime
from runtime.playbooks.dag_builder import PlaybookDAGBuilder
from runtime.playbooks.executor import PlaybookExecutor
from runtime.playbooks.generator import PlaybookGenerator
from runtime.playbooks.router import PlaybookRouter
from runtime.registration.adapter import ToolAdapter
from runtime.registration.registrar import SkillRegistrar
from runtime.registration.writer import RegistryWriter
from runtime.synthesis.engine import ToolSynthesisEngine
from runtime.synthesis.registry import ToolRegistry


@dataclass
class Phase4Runtime:
    """Container for all Phase 4 runtime components."""

    # Phase 3 components (inherited)
    phase3: Phase3Runtime

    # Phase 4: Tool Synthesis
    synthesis_engine: ToolSynthesisEngine
    tool_registry: ToolRegistry

    # Phase 4: Playbook Generation
    playbook_generator: PlaybookGenerator

    # Phase 4: Skill Registration
    skill_registrar: SkillRegistrar

    # Phase 4: Orchestration Integration
    playbook_router: PlaybookRouter
    playbook_executor: PlaybookExecutor
    dag_builder: PlaybookDAGBuilder

    # Phase 4: Continuous Learning
    learning_pipeline: LearningPipeline
    trigger_manager: LearningTriggerManager
    feedback_hook: ExecutionFeedbackHook

    # Shared
    skill_registry: SkillRegistry
    evolution_tracker: SkillEvolutionTracker

    def get_stats(self) -> dict:
        return {
            "phase3": self.phase3.get_stats(),
            "tools": {
                "total": len(self.tool_registry.list_all()),
                "active": len(self.tool_registry.list_active()),
            },
            "playbooks": {
                "active": len(self.playbook_generator.list_active()),
            },
            "skills": self.skill_registry.health(),
            "episodes_since_cycle": self.trigger_manager.episodes_since_last_cycle,
        }
