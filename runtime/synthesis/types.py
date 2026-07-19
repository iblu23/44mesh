"""
runtime/synthesis/types.py
Data structures for the tool synthesis pipeline.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Dict, FrozenSet, List, Optional


@dataclass(frozen=True)
class ToolBlueprint:
    """Structured specification for a synthesised tool."""

    blueprint_id: str
    name: str
    description: str
    task_pattern: str
    input_schema: Dict[str, Any]
    output_schema: Dict[str, Any]
    implementation_type: str  # "python_function" | "skill_definition" | "playbook_ref"
    implementation_spec: str
    required_capabilities: List[str]
    source_patterns: List[str]
    source_episodes: List[str]
    verification_score: float
    created_at: datetime
    version: str
    tags: FrozenSet[str]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "blueprint_id": self.blueprint_id,
            "name": self.name,
            "description": self.description,
            "task_pattern": self.task_pattern,
            "input_schema": self.input_schema,
            "output_schema": self.output_schema,
            "implementation_type": self.implementation_type,
            "implementation_spec": self.implementation_spec,
            "required_capabilities": self.required_capabilities,
            "source_patterns": self.source_patterns,
            "source_episodes": self.source_episodes,
            "verification_score": self.verification_score,
            "created_at": self.created_at.isoformat(),
            "version": self.version,
            "tags": sorted(self.tags),
        }

    @staticmethod
    def from_dict(data: Dict[str, Any]) -> "ToolBlueprint":
        return ToolBlueprint(
            blueprint_id=data["blueprint_id"],
            name=data["name"],
            description=data["description"],
            task_pattern=data["task_pattern"],
            input_schema=data.get("input_schema", {}),
            output_schema=data.get("output_schema", {}),
            implementation_type=data.get("implementation_type", "skill_definition"),
            implementation_spec=data.get("implementation_spec", ""),
            required_capabilities=data.get("required_capabilities", []),
            source_patterns=data.get("source_patterns", []),
            source_episodes=data.get("source_episodes", []),
            verification_score=data.get("verification_score", 0.0),
            created_at=datetime.fromisoformat(data["created_at"]),
            version=data.get("version", "1.0.0"),
            tags=frozenset(data.get("tags", [])),
        )


@dataclass
class SynthesizedTool:
    """A compiled, potentially-executable tool."""

    tool_id: str
    blueprint: ToolBlueprint
    callable_ref: Optional[Callable[..., Any]]
    status: str  # "draft" | "verified" | "active" | "deprecated"
    execution_count: int = 0
    success_rate: float = 0.0
    avg_latency_ms: float = 0.0
    registered_at: Optional[datetime] = None
    last_executed: Optional[datetime] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "tool_id": self.tool_id,
            "blueprint": self.blueprint.to_dict(),
            "status": self.status,
            "execution_count": self.execution_count,
            "success_rate": self.success_rate,
            "avg_latency_ms": self.avg_latency_ms,
            "registered_at": self.registered_at.isoformat() if self.registered_at else None,
            "last_executed": self.last_executed.isoformat() if self.last_executed else None,
        }

    @staticmethod
    def from_dict(data: Dict[str, Any]) -> "SynthesizedTool":
        return SynthesizedTool(
            tool_id=data["tool_id"],
            blueprint=ToolBlueprint.from_dict(data["blueprint"]),
            callable_ref=None,
            status=data.get("status", "draft"),
            execution_count=data.get("execution_count", 0),
            success_rate=data.get("success_rate", 0.0),
            avg_latency_ms=data.get("avg_latency_ms", 0.0),
            registered_at=datetime.fromisoformat(data["registered_at"]) if data.get("registered_at") else None,
            last_executed=datetime.fromisoformat(data["last_executed"]) if data.get("last_executed") else None,
        )


@dataclass
class SynthesisResult:
    """Aggregate result of a synthesis run."""

    blueprints_created: int = 0
    tools_compiled: int = 0
    tools_verified: int = 0
    tools_registered: int = 0
    errors: List[str] = field(default_factory=list)
    new_tool_ids: List[str] = field(default_factory=list)


def compute_verification_score(
    success_rate: float,
    variance: float,
    sample_size: int,
) -> float:
    """success_rate * (1 - variance) * log2(sample_size)."""
    if sample_size <= 1:
        return 0.0
    return round(success_rate * (1.0 - variance) * math.log2(sample_size), 4)
