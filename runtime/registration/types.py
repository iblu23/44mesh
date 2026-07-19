"""
runtime/registration/types.py
Data structures for skill registration.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Set


@dataclass(frozen=True)
class SkillRegistration:
    """A skill registration derived from a synthesised tool."""

    skill_id: str
    name: str
    description: str
    keywords: List[str]
    risk_level: str  # "low" | "medium" | "high"
    dependencies: List[str]
    embedding_vector: List[float]
    input_schema: Dict[str, Any]
    output_schema: Dict[str, Any]
    tags: Set[str]
    version: str
    source_tool_id: str
    registered_at: datetime
    deprecated: bool = False

    def to_skill_entry_dict(self) -> Dict[str, Any]:
        return {
            "skill_id": self.skill_id,
            "name": self.name,
            "description": self.description,
            "keywords": self.keywords,
            "risk_level": self.risk_level,
            "dependencies": self.dependencies,
            "embedding_vector": self.embedding_vector,
            "input_schema": self.input_schema,
            "output_schema": self.output_schema,
            "tags": list(self.tags),
            "version": self.version,
            "deprecated": self.deprecated,
        }


@dataclass
class RegistrationResult:
    skills_registered: int = 0
    skills_updated: int = 0
    skills_deprecated: int = 0
    new_skill_ids: List[str] = field(default_factory=list)
    errors: List[str] = field(default_factory=list)
