"""
runtime/synthesis/blueprint_builder.py
BlueprintBuilder — converts PatternCandidate objects into ToolBlueprint objects.
"""

from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from runtime.consolidation.analyzer import PatternCandidate
from runtime.memory.episodic import EpisodicMemory
from runtime.synthesis.types import ToolBlueprint, compute_verification_score


class BlueprintBuilder:
    """Converts pattern candidates into tool blueprints via schema inference."""

    def __init__(
        self,
        episodic_memory: Optional[EpisodicMemory] = None,
        param_threshold: float = 0.8,
    ) -> None:
        self._episodic = episodic_memory
        self._param_threshold = param_threshold

    def build(
        self,
        candidate: PatternCandidate,
    ) -> Optional[ToolBlueprint]:
        input_schema = self._infer_input_schema(candidate)
        output_schema = self._infer_output_schema(candidate)
        impl_type, impl_spec = self._generate_implementation(candidate)
        score = compute_verification_score(
            candidate.success_rate,
            candidate.variance_score,
            len(candidate.cluster_episodes),
        )
        name = self._generate_name(candidate)
        description = self._generate_description(candidate)
        tags: frozenset[str] = frozenset(candidate.common_capabilities)

        return ToolBlueprint(
            blueprint_id=f"bp-{uuid.uuid4().hex[:12]}",
            name=name,
            description=description,
            task_pattern=candidate.task_pattern,
            input_schema=input_schema,
            output_schema=output_schema,
            implementation_type=impl_type,
            implementation_spec=impl_spec,
            required_capabilities=list(candidate.common_capabilities),
            source_patterns=[candidate.candidate_id],
            source_episodes=list(candidate.cluster_episodes),
            verification_score=score,
            created_at=datetime.now(timezone.utc),
            version="1.0.0",
            tags=tags,
        )

    def build_all(
        self,
        candidates: List[PatternCandidate],
    ) -> List[ToolBlueprint]:
        blueprints: List[ToolBlueprint] = []
        for c in candidates:
            bp = self.build(c)
            if bp is not None:
                blueprints.append(bp)
        return blueprints

    def _infer_input_schema(self, candidate: PatternCandidate) -> Dict[str, Any]:
        if self._episodic is None:
            return {}

        param_counts: Dict[str, int] = {}
        total = 0
        for eid in candidate.cluster_episodes:
            ep = self._episodic.get_episode(eid)
            if ep is None:
                continue
            total += 1
            for action in ep.actions:
                if hasattr(action, "inputs") and isinstance(action.inputs, dict):
                    for key in action.inputs:
                        param_counts[key] = param_counts.get(key, 0) + 1

        if total == 0:
            return {}

        threshold_count = total * self._param_threshold
        schema: Dict[str, Any] = {}
        for key, count in param_counts.items():
            if count >= threshold_count:
                schema[key] = {"type": "any", "frequency": count / total}
        return schema

    def _infer_output_schema(self, candidate: PatternCandidate) -> Dict[str, Any]:
        if self._episodic is None:
            return {}

        output_keys: Dict[str, int] = {}
        total = 0
        for eid in candidate.cluster_episodes:
            ep = self._episodic.get_episode(eid)
            if ep is None:
                continue
            total += 1
            if hasattr(ep, "result") and isinstance(ep.result, dict):
                for key in ep.result:
                    output_keys[key] = output_keys.get(key, 0) + 1

        if total == 0:
            return {}

        schema: Dict[str, Any] = {}
        for key, count in output_keys.items():
            if count >= total * self._param_threshold:
                schema[key] = {"type": "any", "frequency": count / total}
        return schema

    def _generate_implementation(
        self,
        candidate: PatternCandidate,
    ) -> tuple[str, str]:
        if candidate.common_event_sequence:
            steps = candidate.common_event_sequence
            impl_spec = self._generate_python_function(candidate, steps)
            return "python_function", impl_spec

        return "skill_definition", self._generate_skill_json(candidate)

    def _generate_python_function(
        self,
        candidate: PatternCandidate,
        steps: List[str],
    ) -> str:
        step_lines = "\n".join(f"    # {s}" for s in steps)
        return (
            f"def execute(inputs):\n"
            f"{step_lines}\n"
            f"    return {{'status': 'ok'}}\n"
        )

    def _generate_skill_json(self, candidate: PatternCandidate) -> str:
        import json
        return json.dumps({
            "name": self._generate_name(candidate),
            "description": self._generate_description(candidate),
            "keywords": candidate.common_capabilities,
            "risk_level": "low",
            "dependencies": [],
        })

    def _generate_name(self, candidate: PatternCandidate) -> str:
        words = re.findall(r"[a-z0-9]+", candidate.task_pattern.lower())
        if not words:
            return f"synth-tool-{uuid.uuid4().hex[:6]}"
        return "_".join(words[:3])

    def _generate_description(self, candidate: PatternCandidate) -> str:
        caps = ", ".join(candidate.common_capabilities[:5])
        return f"Synthesised tool for '{candidate.task_pattern}' (capabilities: {caps})"
