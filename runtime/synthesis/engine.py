"""
runtime/synthesis/engine.py
ToolSynthesisEngine — orchestrates the full synthesis pipeline.
"""

from __future__ import annotations

from typing import List, Optional

from runtime.consolidation.analyzer import PatternCandidate
from runtime.consolidation.engine import ConsolidationEngine
from runtime.memory.episodic import EpisodicMemory
from runtime.synthesis.blueprint_builder import BlueprintBuilder
from runtime.synthesis.compiler import ToolCompiler
from runtime.synthesis.ingestor import PatternIngestor
from runtime.synthesis.registry import ToolRegistry
from runtime.synthesis.types import SynthesisResult, SynthesizedTool
from runtime.synthesis.validator import ToolValidator


class ToolSynthesisEngine:
    """
    Full synthesis pipeline:
    1. Run consolidation → fresh PatternCandidates
    2. Filter eligible candidates (PatternIngestor)
    3. Build ToolBlueprints (BlueprintBuilder)
    4. Validate against historical episodes (ToolValidator)
    5. Compile into SynthesizedTools (ToolCompiler)
    6. Store in ToolRegistry
    """

    def __init__(
        self,
        consolidation: ConsolidationEngine,
        tool_registry: ToolRegistry,
        episodic_memory: Optional[EpisodicMemory] = None,
        min_success_rate: float = 0.75,
        min_episodes: int = 5,
        max_variance: float = 0.3,
        min_f1: float = 0.85,
        min_test_cases: int = 3,
    ) -> None:
        self._consolidation = consolidation
        self._registry = tool_registry
        self._ingestor = PatternIngestor(
            min_success_rate=min_success_rate,
            min_episodes=min_episodes,
            max_variance=max_variance,
        )
        self._builder = BlueprintBuilder(
            episodic_memory=episodic_memory,
        )
        self._validator = ToolValidator(
            episodic_memory=episodic_memory,
            min_f1=min_f1,
            min_test_cases=min_test_cases,
        )
        self._compiler = ToolCompiler()

    async def synthesize(
        self,
        candidates: Optional[List[PatternCandidate]] = None,
    ) -> SynthesisResult:
        if candidates is None:
            candidates = self._consolidation.analyze()

        eligible = self._ingestor.filter_eligible(candidates)
        blueprints = self._builder.build_all(eligible)

        result = SynthesisResult(blueprints_created=len(blueprints))
        for bp in blueprints:
            validation = self._validator.validate(bp)
            if not validation.passed:
                result.errors.extend(validation.errors)
                continue
            result.tools_verified += 1
            tool = self._compiler.compile(bp)
            self._registry.store(tool)
            self._registry.activate(tool.tool_id)
            result.tools_compiled += 1
            result.tools_registered += 1
            result.new_tool_ids.append(tool.tool_id)

        return result
