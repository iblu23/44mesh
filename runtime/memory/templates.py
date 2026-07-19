"""
runtime/memory/templates.py
Workflow template data structures for memory consolidation.

Implements:
- TemplateStep: a single step in a workflow template
- WorkflowTemplate: a reusable workflow pattern extracted from episodes
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Set


@dataclass(frozen=True)
class TemplateStep:
    step_index: int
    description: str
    required_capabilities: List[str]
    estimated_tokens: int
    estimated_duration_ms: int
    dependencies: List[int]
    execution_mode: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "step_index": self.step_index,
            "description": self.description,
            "required_capabilities": self.required_capabilities,
            "estimated_tokens": self.estimated_tokens,
            "estimated_duration_ms": self.estimated_duration_ms,
            "dependencies": self.dependencies,
            "execution_mode": self.execution_mode,
        }

    @staticmethod
    def from_dict(data: Dict[str, Any]) -> "TemplateStep":
        return TemplateStep(
            step_index=data["step_index"],
            description=data["description"],
            required_capabilities=data.get("required_capabilities", []),
            estimated_tokens=data.get("estimated_tokens", 0),
            estimated_duration_ms=data.get("estimated_duration_ms", 0),
            dependencies=data.get("dependencies", []),
            execution_mode=data.get("execution_mode", "sequential"),
        )


@dataclass(frozen=True)
class WorkflowTemplate:
    template_id: str
    name: str
    description: str
    task_pattern: str
    decomposition_steps: List[TemplateStep]
    success_rate: float
    avg_duration_ms: int
    avg_tokens: int
    usage_count: int
    created_at: datetime
    last_used: datetime
    tags: Set[str]
    source_episodes: List[str]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "template_id": self.template_id,
            "name": self.name,
            "description": self.description,
            "task_pattern": self.task_pattern,
            "decomposition_steps": [s.to_dict() for s in self.decomposition_steps],
            "success_rate": self.success_rate,
            "avg_duration_ms": self.avg_duration_ms,
            "avg_tokens": self.avg_tokens,
            "usage_count": self.usage_count,
            "created_at": self.created_at.isoformat(),
            "last_used": self.last_used.isoformat(),
            "tags": list(self.tags),
            "source_episodes": self.source_episodes,
        }

    @staticmethod
    def from_dict(data: Dict[str, Any]) -> "WorkflowTemplate":
        return WorkflowTemplate(
            template_id=data["template_id"],
            name=data["name"],
            description=data["description"],
            task_pattern=data["task_pattern"],
            decomposition_steps=[
                TemplateStep.from_dict(s) for s in data.get("decomposition_steps", [])
            ],
            success_rate=data.get("success_rate", 0.0),
            avg_duration_ms=data.get("avg_duration_ms", 0),
            avg_tokens=data.get("avg_tokens", 0),
            usage_count=data.get("usage_count", 0),
            created_at=datetime.fromisoformat(data["created_at"]),
            last_used=datetime.fromisoformat(data["last_used"]),
            tags=set(data.get("tags", [])),
            source_episodes=data.get("source_episodes", []),
        )

    @property
    def reliability_score(self) -> float:
        """Score combining success rate and usage count."""
        return self.success_rate * min(self.usage_count, 10) / 10.0


class TemplateStore:
    """Persistent store for workflow templates."""

    def __init__(self, persist_dir: Optional[Path] = None) -> None:
        self.persist_dir = persist_dir
        self._templates: Dict[str, WorkflowTemplate] = {}
        self._lock = None

        import threading
        self._lock = threading.Lock()

        if persist_dir:
            self._load()

    def store(self, template: WorkflowTemplate) -> None:
        with self._lock:
            self._templates[template.template_id] = template
            self._persist()

    def get(self, template_id: str) -> Optional[WorkflowTemplate]:
        with self._lock:
            return self._templates.get(template_id)

    def find(
        self,
        task_pattern: str,
        top_k: int = 5,
    ) -> List[WorkflowTemplate]:
        with self._lock:
            templates = list(self._templates.values())

        scored = []
        pattern_words = set(task_pattern.lower().split())
        for template in templates:
            template_words = set(template.task_pattern.lower().split())
            if pattern_words and template_words:
                intersection = len(pattern_words & template_words)
                union = len(pattern_words | template_words)
                similarity = intersection / union if union > 0 else 0.0
            else:
                similarity = 0.0

            score = similarity * 0.6 + template.reliability_score * 0.4
            scored.append((template, score))

        scored.sort(key=lambda x: x[1], reverse=True)
        return [t for t, _ in scored[:top_k]]

    def all(self) -> List[WorkflowTemplate]:
        with self._lock:
            return list(self._templates.values())

    def remove(self, template_id: str) -> bool:
        with self._lock:
            if template_id in self._templates:
                del self._templates[template_id]
                self._persist()
                return True
            return False

    def prune(
        self,
        min_success_rate: float = 0.5,
        min_usage_count: int = 3,
        expiry_days: int = 30,
    ) -> List[str]:
        """Remove low-performing or stale templates."""
        now = datetime.now(timezone.utc)
        to_remove = []

        with self._lock:
            for tid, template in self._templates.items():
                age_days = (now - template.last_used).days
                if (
                    template.success_rate < min_success_rate
                    or (template.usage_count < min_usage_count and age_days > expiry_days)
                ):
                    to_remove.append(tid)

            for tid in to_remove:
                self._templates.pop(tid, None)

            if to_remove:
                self._persist()

        return to_remove

    def update_usage(self, template_id: str) -> None:
        with self._lock:
            template = self._templates.get(template_id)
            if template:
                updated = WorkflowTemplate(
                    template_id=template.template_id,
                    name=template.name,
                    description=template.description,
                    task_pattern=template.task_pattern,
                    decomposition_steps=template.decomposition_steps,
                    success_rate=template.success_rate,
                    avg_duration_ms=template.avg_duration_ms,
                    avg_tokens=template.avg_tokens,
                    usage_count=template.usage_count + 1,
                    created_at=template.created_at,
                    last_used=datetime.now(timezone.utc),
                    tags=template.tags,
                    source_episodes=template.source_episodes,
                )
                self._templates[template_id] = updated
                self._persist()

    def _persist(self) -> None:
        if not self.persist_dir:
            return
        self.persist_dir.mkdir(parents=True, exist_ok=True)
        data = [t.to_dict() for t in self._templates.values()]
        with open(self.persist_dir / "templates.json", "w") as f:
            json.dump(data, f, indent=2)

    def _load(self) -> None:
        if not self.persist_dir:
            return
        templates_file = self.persist_dir / "templates.json"
        if not templates_file.exists():
            return
        try:
            with open(templates_file, "r") as f:
                data = json.load(f)
            for item in data:
                template = WorkflowTemplate.from_dict(item)
                self._templates[template.template_id] = template
        except Exception as exc:
            logging.warning("Template memory load failed: %s", exc)
