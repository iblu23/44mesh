"""
runtime/model_router/classifier.py
System 26 — Model Intelligence Router: Task Classifier.

Extracts routing requirements from a task description, including
task type, complexity, token estimates, and ALIEN-specific YMYL flags.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Set


class TaskType(str, Enum):
    CODE_GENERATION = "code_generation"
    CODE_REVIEW = "code_review"
    CODE_REFACTORING = "code_refactoring"
    DOCUMENTATION = "documentation"
    SUMMARIZATION = "summarization"
    REASONING = "reasoning"
    STRUCTURED_DATA = "structured_data"
    MEDICAL_COPY = "medical_copy"
    SEO_ANALYSIS = "seo_analysis"
    CONTENT_QUALITY = "content_quality"
    ROUTING_DECISION = "routing_decision"
    GRAPH_REASONING = "graph_reasoning"


class Complexity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    EXTREME = "extreme"


@dataclass
class TaskConstraints:
    max_latency_ms: Optional[int] = None
    max_cost_usd: Optional[float] = None
    min_quality_score: float = 0.0


@dataclass
class TaskRequest:
    description: str
    input: str
    constraints: TaskConstraints = field(default_factory=TaskConstraints)
    context: Dict[str, Any] = field(default_factory=dict)
    required_capabilities: Set[str] = field(default_factory=set)


@dataclass
class TaskProfile:
    task_type: TaskType
    complexity: Complexity
    input_token_estimate: int
    output_token_estimate: int
    required_capabilities: Set[str]
    latency_sensitivity: bool
    cost_sensitivity: bool
    quality_floor: float
    medical_content: bool
    pii_risk: bool


_MEDICAL_KEYWORDS = {
    "patient", "medical", "clinical", "treatment", "procedure", "diagnosis",
    "healthcare", "clinic", "surgery", "therapy", "symptom", "dosing",
    "contraindication", "ymyl", "hipaa", "gdpr",
}

_PII_KEYWORDS = {
    "email", "phone", "address", "ssn", "social security", "dob",
    "date of birth", "patient name", "medical record", "insurance",
}


class TaskClassifier:
    """Extracts routing requirements from a task description."""

    def classify(self, task: TaskRequest) -> TaskProfile:
        return TaskProfile(
            task_type=self._infer_type(task),
            complexity=self._estimate_complexity(task),
            input_token_estimate=self._estimate_tokens(task.input),
            output_token_estimate=self._estimate_output_tokens(task),
            required_capabilities=self._extract_capabilities(task),
            latency_sensitivity=task.constraints.max_latency_ms is not None,
            cost_sensitivity=task.constraints.max_cost_usd is not None,
            quality_floor=task.constraints.min_quality_score,
            medical_content=self._is_medical_content(task),
            pii_risk=self._contains_pii_risk(task),
        )

    def _infer_type(self, task: TaskRequest) -> TaskType:
        desc_lower = task.description.lower()
        if "generate" in desc_lower and "code" in desc_lower:
            return TaskType.CODE_GENERATION
        if "review" in desc_lower:
            return TaskType.CODE_REVIEW
        if "refactor" in desc_lower:
            return TaskType.CODE_REFACTORING
        if "document" in desc_lower:
            return TaskType.DOCUMENTATION
        if "summar" in desc_lower:
            return TaskType.SUMMARIZATION
        if "reason" in desc_lower or "analyz" in desc_lower:
            return TaskType.REASONING
        if "json" in desc_lower or "schema" in desc_lower:
            return TaskType.STRUCTURED_DATA
        if "medical" in desc_lower or "patient" in desc_lower or "clinical" in desc_lower:
            return TaskType.MEDICAL_COPY
        if "seo" in desc_lower:
            return TaskType.SEO_ANALYSIS
        if "content quality" in desc_lower or "eeat" in desc_lower:
            return TaskType.CONTENT_QUALITY
        if "graph" in desc_lower and "reason" in desc_lower:
            return TaskType.GRAPH_REASONING
        return TaskType.REASONING

    def _estimate_complexity(self, task: TaskRequest) -> Complexity:
        token_est = self._estimate_tokens(task.input)
        if token_est > 8000:
            return Complexity.EXTREME
        if token_est > 3000:
            return Complexity.HIGH
        if token_est > 500:
            return Complexity.MEDIUM
        return Complexity.LOW

    def _estimate_tokens(self, text: str) -> int:
        return max(1, len(text) // 4)

    def _estimate_output_tokens(self, task: TaskRequest) -> int:
        desc_len = len(task.description)
        if desc_len > 500:
            return 4000
        if desc_len > 200:
            return 2000
        return 1000

    def _extract_capabilities(self, task: TaskRequest) -> Set[str]:
        caps = set(task.required_capabilities)
        ttype = self._infer_type(task)
        caps.add(ttype.value)
        if self._is_medical_content(task):
            caps.add("medical_accuracy")
        return caps

    def _is_medical_content(self, task: TaskRequest) -> bool:
        text = (task.description + " " + task.input).lower()
        return any(kw in text for kw in _MEDICAL_KEYWORDS)

    def _contains_pii_risk(self, task: TaskRequest) -> bool:
        text = (task.description + " " + task.input).lower()
        return any(kw in text for kw in _PII_KEYWORDS)
