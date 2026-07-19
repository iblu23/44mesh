"""
runtime/playbooks/types.py
Data structures for playbooks.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Set


@dataclass(frozen=True)
class PlaybookRetryPolicy:
    max_retries: int = 2
    backoff_strategy: str = "exponential"
    initial_delay_ms: int = 500
    max_delay_ms: int = 5000
    retry_on_errors: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class PlaybookStep:
    step_id: str
    step_index: int
    description: str
    required_capabilities: List[str]
    preferred_tools: List[str]
    fallback_tools: List[str]
    routing_hints: Dict[str, Any]
    estimated_tokens: int
    estimated_duration_ms: int
    dependencies: List[int]
    execution_mode: str
    retry_policy: PlaybookRetryPolicy
    success_criteria: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "step_id": self.step_id,
            "step_index": self.step_index,
            "description": self.description,
            "required_capabilities": self.required_capabilities,
            "preferred_tools": self.preferred_tools,
            "fallback_tools": self.fallback_tools,
            "routing_hints": self.routing_hints,
            "estimated_tokens": self.estimated_tokens,
            "estimated_duration_ms": self.estimated_duration_ms,
            "dependencies": self.dependencies,
            "execution_mode": self.execution_mode,
            "retry_policy": {
                "max_retries": self.retry_policy.max_retries,
                "backoff_strategy": self.retry_policy.backoff_strategy,
                "initial_delay_ms": self.retry_policy.initial_delay_ms,
                "max_delay_ms": self.retry_policy.max_delay_ms,
                "retry_on_errors": self.retry_policy.retry_on_errors,
            },
            "success_criteria": self.success_criteria,
        }


@dataclass
class Playbook:
    playbook_id: str
    name: str
    description: str
    task_pattern: str
    steps: List[PlaybookStep]
    total_estimated_tokens: int
    total_estimated_duration_ms: int
    success_rate: float
    usage_count: int
    source_template_id: str
    source_episodes: List[str]
    created_at: datetime
    last_used: datetime
    version: str
    tags: Set[str]
    status: str  # "draft" | "active" | "deprecated"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "playbook_id": self.playbook_id,
            "name": self.name,
            "description": self.description,
            "task_pattern": self.task_pattern,
            "steps": [s.to_dict() for s in self.steps],
            "total_estimated_tokens": self.total_estimated_tokens,
            "total_estimated_duration_ms": self.total_estimated_duration_ms,
            "success_rate": self.success_rate,
            "usage_count": self.usage_count,
            "source_template_id": self.source_template_id,
            "source_episodes": self.source_episodes,
            "created_at": self.created_at.isoformat(),
            "last_used": self.last_used.isoformat(),
            "version": self.version,
            "tags": list(self.tags),
            "status": self.status,
        }

    @staticmethod
    def from_dict(data: Dict[str, Any]) -> "Playbook":
        steps = []
        for s in data.get("steps", []):
            rp_data = s.get("retry_policy", {})
            steps.append(PlaybookStep(
                step_id=s["step_id"],
                step_index=s["step_index"],
                description=s["description"],
                required_capabilities=s.get("required_capabilities", []),
                preferred_tools=s.get("preferred_tools", []),
                fallback_tools=s.get("fallback_tools", []),
                routing_hints=s.get("routing_hints", {}),
                estimated_tokens=s.get("estimated_tokens", 0),
                estimated_duration_ms=s.get("estimated_duration_ms", 0),
                dependencies=s.get("dependencies", []),
                execution_mode=s.get("execution_mode", "sequential"),
                retry_policy=PlaybookRetryPolicy(
                    max_retries=rp_data.get("max_retries", 2),
                    backoff_strategy=rp_data.get("backoff_strategy", "exponential"),
                    initial_delay_ms=rp_data.get("initial_delay_ms", 500),
                    max_delay_ms=rp_data.get("max_delay_ms", 5000),
                    retry_on_errors=rp_data.get("retry_on_errors", []),
                ),
                success_criteria=s.get("success_criteria", {}),
            ))
        return Playbook(
            playbook_id=data["playbook_id"],
            name=data["name"],
            description=data["description"],
            task_pattern=data["task_pattern"],
            steps=steps,
            total_estimated_tokens=data.get("total_estimated_tokens", 0),
            total_estimated_duration_ms=data.get("total_estimated_duration_ms", 0),
            success_rate=data.get("success_rate", 0.0),
            usage_count=data.get("usage_count", 0),
            source_template_id=data.get("source_template_id", ""),
            source_episodes=data.get("source_episodes", []),
            created_at=datetime.fromisoformat(data["created_at"]),
            last_used=datetime.fromisoformat(data["last_used"]),
            version=data.get("version", "1.0.0"),
            tags=set(data.get("tags", [])),
            status=data.get("status", "draft"),
        )
