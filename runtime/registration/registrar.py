"""
runtime/registration/registrar.py
SkillRegistrar — orchestrates the full registration pipeline.
"""

from __future__ import annotations

import logging
from typing import List

from runtime.collaboration.blackboard import Blackboard
from runtime.evolution.skills import SkillEvolutionTracker
from runtime.orchestration.skill_registry import SkillRegistry
from runtime.registration.adapter import ToolAdapter
from runtime.registration.types import RegistrationResult, SkillRegistration
from runtime.registration.writer import RegistryWriter
from runtime.synthesis.types import SynthesizedTool


class SkillRegistrar:
    """
    Pipeline:
    1. Receive validated SynthesizedTools
    2. Adapt to SkillRegistration format (ToolAdapter)
    3. Validate (no duplicate skill_ids, schema completeness)
    4. Write to skills/skills.json + live SkillRegistry (RegistryWriter)
    5. Track in SkillEvolutionTracker
    6. Notify Blackboard
    """

    def __init__(
        self,
        skill_registry: SkillRegistry,
        writer: RegistryWriter,
        adapter: ToolAdapter,
        evolution_tracker: SkillEvolutionTracker,
        blackboard: Blackboard,
    ) -> None:
        self._registry = skill_registry
        self._writer = writer
        self._adapter = adapter
        self._evolution = evolution_tracker
        self._blackboard = blackboard
        self._logger = logging.getLogger("alien.registrar")

    def register_new_tools(
        self,
        tools: List[SynthesizedTool],
    ) -> RegistrationResult:
        result = RegistrationResult()

        for tool in tools:
            if tool.status not in ("verified", "active"):
                continue

            registration = self._adapter.adapt(tool)

            existing = self._registry.get(registration.skill_id)
            if existing:
                if existing.deprecated:
                    result.errors.append(f"Skill {registration.skill_id} is deprecated, skipping")
                    continue
                result.skills_updated += 1
            else:
                result.skills_registered += 1

            self._writer.write(registration)

            try:
                self._evolution.register_skill(
                    skill_id=registration.skill_id,
                    name=registration.name,
                    description=registration.description,
                    initial_version=registration.version,
                )
            except Exception as exc:
                self._logger.warning(
                    "Evolution tracking failed for skill %s: %s",
                    registration.skill_id, exc
                )

            self._blackboard.write(
                "skill_registry",
                registration.skill_id,
                {
                    "name": registration.name,
                    "source_tool": registration.source_tool_id,
                    "risk_level": registration.risk_level,
                },
                "skill_registrar",
            )

            result.new_skill_ids.append(registration.skill_id)

        return result
