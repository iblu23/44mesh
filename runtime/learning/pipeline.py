"""
runtime/learning/pipeline.py
LearningPipeline — orchestrates the full continuous learning cycle.
"""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import Optional

logger = logging.getLogger(__name__)

from runtime.collaboration.blackboard import Blackboard
from runtime.consolidation.engine import ConsolidationEngine
from runtime.evolution.skills import SkillEvolutionTracker
from runtime.learning.types import LearningCycleResult
from runtime.playbooks.generator import PlaybookGenerator
from runtime.registration.registrar import SkillRegistrar
from runtime.synthesis.engine import ToolSynthesisEngine
from runtime.synthesis.registry import ToolRegistry


class LearningPipeline:
    """
    Steps:
    1. Consolidate episodes → patterns (ConsolidationEngine)
    2. Synthesize tools from patterns (ToolSynthesisEngine)
    3. Generate playbooks from templates + tools (PlaybookGenerator)
    4. Register new skills (SkillRegistrar)
    5. Update evolution metrics (SkillEvolutionTracker)
    6. Emit learning event to blackboard
    """

    def __init__(
        self,
        consolidation: ConsolidationEngine,
        synthesis_engine: ToolSynthesisEngine,
        playbook_generator: PlaybookGenerator,
        skill_registrar: SkillRegistrar,
        evolution_tracker: SkillEvolutionTracker,
        blackboard: Blackboard,
        tool_registry: ToolRegistry,
    ) -> None:
        self._consolidation = consolidation
        self._synthesis = synthesis_engine
        self._playbook_gen = playbook_generator
        self._registrar = skill_registrar
        self._evolution = evolution_tracker
        self._blackboard = blackboard
        self._tool_registry = tool_registry

    async def run_cycle(self) -> LearningCycleResult:
        cycle_id = f"cycle-{uuid.uuid4().hex[:12]}"
        started = datetime.now(timezone.utc)
        errors: list[str] = []

        patterns_count = 0
        try:
            consolidation_result = await self._consolidation.consolidate()
            patterns_count = consolidation_result.candidates_analyzed
        except Exception as exc:
            errors.append(f"consolidation failed: {exc}")
            logger.warning("Learning cycle consolidation failed: %s", exc)

        synthesis_result = None
        try:
            synthesis_result = await self._synthesis.synthesize()
            if synthesis_result.errors:
                errors.extend(synthesis_result.errors)
        except Exception as exc:
            errors.append(f"synthesis failed: {exc}")
            logger.warning("Learning cycle synthesis failed: %s", exc)

        new_tools = []
        if synthesis_result:
            new_tools = [
                self._tool_registry.get(tid)
                for tid in synthesis_result.new_tool_ids
            ]
            new_tools = [t for t in new_tools if t is not None]

        registration_result = None
        try:
            registration_result = self._registrar.register_new_tools(new_tools)
            if registration_result.errors:
                errors.extend(registration_result.errors)
        except Exception as exc:
            errors.append(f"registration failed: {exc}")
            logger.warning("Learning cycle registration failed: %s", exc)

        playbooks = []
        try:
            playbooks = await self._playbook_gen.generate()
        except Exception as exc:
            errors.append(f"playbook generation failed: {exc}")
            logger.warning("Learning cycle playbook generation failed: %s", exc)

        if registration_result:
            for skill_id in registration_result.new_skill_ids:
                try:
                    self._evolution.record_metrics(skill_id, {
                        "count": 0,
                        "success_rate": 100.0,
                        "avg_latency_ms": 0,
                    })
                except Exception as exc:
                    errors.append(f"evolution metrics for {skill_id}: {exc}")

        finished = datetime.now(timezone.utc)

        result = LearningCycleResult(
            cycle_id=cycle_id,
            started_at=started,
            finished_at=finished,
            patterns_consolidated=patterns_count,
            blueprints_created=synthesis_result.blueprints_created if synthesis_result else 0,
            tools_synthesized=synthesis_result.tools_compiled if synthesis_result else 0,
            tools_registered=registration_result.skills_registered if registration_result else 0,
            playbooks_generated=len(playbooks),
            errors=errors,
        )

        self._blackboard.write(
            "learning_events",
            cycle_id,
            result.to_dict(),
            "learning_pipeline",
        )

        return result
