"""
runtime/registration/writer.py
RegistryWriter — dual-write to skills.json and live SkillRegistry.
"""

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any, Dict, Optional

from runtime.orchestration.skill_registry import RiskLevel, SkillEntry, SkillRegistry
from runtime.registration.types import SkillRegistration


class RegistryWriter:
    """Dual-writes skill registrations to both persistence layers."""

    def __init__(
        self,
        skill_registry: SkillRegistry,
        skills_json_path: Optional[Path] = None,
    ) -> None:
        self._registry = skill_registry
        self._skills_json_path = skills_json_path
        self._lock = threading.Lock()

    def write(self, registration: SkillRegistration) -> None:
        entry = SkillEntry(
            skill_id=registration.skill_id,
            name=registration.name,
            description=registration.description,
            keywords=registration.keywords,
            risk_level=RiskLevel(registration.risk_level),
            dependencies=registration.dependencies,
            embedding_vector=registration.embedding_vector,
            input_schema=registration.input_schema,
            output_schema=registration.output_schema,
            tags=registration.tags,
            version=registration.version,
            deprecated=registration.deprecated,
        )
        self._registry.register(entry)
        self._write_to_json(registration)

    def _write_to_json(self, registration: SkillRegistration) -> None:
        if self._skills_json_path is None:
            return
        with self._lock:
            data: Dict[str, Any] = {}
            if self._skills_json_path.exists():
                try:
                    data = json.loads(self._skills_json_path.read_text())
                except Exception:
                    data = {}
            data[registration.skill_id] = registration.to_skill_entry_dict()
            self._skills_json_path.parent.mkdir(parents=True, exist_ok=True)
            self._skills_json_path.write_text(json.dumps(data, indent=2))

    def deprecate(self, skill_id: str) -> None:
        self._registry.unregister(skill_id)
        if self._skills_json_path and self._skills_json_path.exists():
            with self._lock:
                try:
                    data = json.loads(self._skills_json_path.read_text())
                    if skill_id in data:
                        data[skill_id]["deprecated"] = True
                        self._skills_json_path.write_text(json.dumps(data, indent=2))
                except Exception:
                    pass
