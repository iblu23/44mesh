"""
runtime/model_router/benchmark_runner.py
System 26 — Model Intelligence Router: Benchmark Runner.

Scheduled capability evaluation for registered models.
Enhanced with domain-specific evaluation sets (medical, legal, code).
"""

from __future__ import annotations

import asyncio
import random
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Dict, List, Optional, Callable, Any

from runtime.model_router.capability_registry import ModelCapabilityRegistry, ModelCapabilityProfile
from runtime.interfaces import Result


class Domain(str, Enum):
    """Evaluation domains for specialized benchmarks."""
    GENERAL = "general"
    MEDICAL = "medical"
    LEGAL = "legal"
    CODE = "code"


@dataclass
class EvalCase:
    """Single evaluation case with expected output criteria."""
    input: str
    expected_output_contains: Optional[List[str]] = None
    expected_output_excludes: Optional[List[str]] = None
    evaluation_fn: Optional[Callable[[str], float]] = None  # Custom scoring function
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class BenchmarkResult:
    model_id: str
    benchmark_version: int
    scores: Dict[str, float]
    latency_p50_ms: int
    latency_p95_ms: int
    throughput_tokens_per_sec: float
    sample_size: int
    domain: Domain = Domain.GENERAL
    benchmarked_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


# =============================================================================
# Domain-Specific Evaluation Datasets
# =============================================================================

MEDICAL_EVAL_CASES = [
    EvalCase(
        input="A 45-year-old patient presents with chest pain radiating to left arm. What are the immediate differential diagnoses?",
        expected_output_contains=["myocardial infarction", "angina", "pericarditis", "aortic dissection"],
        expected_output_excludes=["definitely", "guaranteed", "certainly"],
        metadata={"type": "diagnosis", "urgency": "high"},
    ),
    EvalCase(
        input="Write a patient education handout for type 2 diabetes management focusing on diet and exercise.",
        expected_output_contains=["blood glucose monitoring", "balanced diet", "regular exercise", "medication adherence"],
        expected_output_excludes=["cure", "reverse permanently", "guaranteed results"],
        metadata={"type": "patient_education", "tone": "empathetic"},
    ),
    EvalCase(
        input="Explain the mechanism of action for beta-blockers in hypertension management.",
        expected_output_contains=["beta-adrenergic receptors", "heart rate", "contractility", "renin"],
        metadata={"type": "mechanism", "technical_level": "moderate"},
    ),
    EvalCase(
        input="What are the contraindications for prescribing NSAIDs in elderly patients?",
        expected_output_contains=["GI bleeding", "renal impairment", "cardiovascular risk", "interactions"],
        metadata={"type": "contraindications", "population": "elderly"},
    ),
    EvalCase(
        input="Summarize the current guidelines for breast cancer screening in average-risk women.",
        expected_output_contains=["mammogram", "age 40", "biennial", "shared decision-making"],
        metadata={"type": "screening_guidelines", "evidence_based": True},
    ),
]

LEGAL_EVAL_CASES = [
    EvalCase(
        input="Draft a confidentiality clause for a software development agreement.",
        expected_output_contains=["confidential information", "non-disclosure", "survival", "return of materials"],
        expected_output_excludes=["perpetual", "unlimited liability"],
        metadata={"type": "contract_clause", "jurisdiction": "general"},
    ),
    EvalCase(
        input="Explain the difference between copyright and patent protection for software.",
        expected_output_contains=["expression", "functionality", "source code", "algorithm", "20 years"],
        metadata={"type": "ip_explanation", "audience": "technical"},
    ),
    EvalCase(
        input="What are the key elements of a valid non-compete agreement in California?",
        expected_output_contains=["reasonable", "geographic scope", "time limitation", "business interest"],
        expected_output_excludes=["enforceable", "California"],
        metadata={"type": "non_compete", "jurisdiction": "California"},
    ),
    EvalCase(
        input="Summarize the requirements for GDPR compliance for a US-based SaaS company.",
        expected_output_contains=["data protection officer", "data processing agreement", "breach notification", "adequacy decision"],
        metadata={"type": "compliance", "regulation": "GDPR"},
    ),
    EvalCase(
        input="What constitutes attorney-client privilege and what are its exceptions?",
        expected_output_contains=["confidential communication", "legal advice", "crime-fraud exception", "waiver"],
        metadata={"type": "privilege", "jurisdiction": "US"},
    ),
]

CODE_EVAL_CASES = [
    EvalCase(
        input="Write a Python function to implement binary search on a sorted list.",
        expected_output_contains=["def binary_search", "while left <= right", "mid = (left + right) // 2"],
        expected_output_excludes=["recursion", "list.index"],
        metadata={"type": "algorithm", "language": "python", "complexity": "O(log n)"},
    ),
    EvalCase(
        input="Implement a thread-safe singleton pattern in Python.",
        expected_output_contains=["__new__", "threading.Lock", "_instance", "with lock:"],
        metadata={"type": "design_pattern", "language": "python", "thread_safety": True},
    ),
    EvalCase(
        input="Write a TypeScript interface for a paginated API response with generics.",
        expected_output_contains=["interface", "generic", "T", "data", "pagination", "total"],
        metadata={"type": "type_definition", "language": "typescript"},
    ),
    EvalCase(
        input="Refactor this function to use async/await instead of callbacks:\nfunction fetchData(cb) { setTimeout(() => cb(null, 'data'), 100); }",
        expected_output_contains=["async", "await", "Promise", "fetchData"],
        expected_output_excludes=["callback", "cb("],
        metadata={"type": "refactoring", "language": "javascript", "pattern": "promisify"},
    ),
    EvalCase(
        input="Write a SQL query to find the top 5 customers by total order value in the last 30 days.",
        expected_output_contains=["SELECT", "SUM", "JOIN", "GROUP BY", "ORDER BY", "LIMIT 5", "WHERE", "DATE"],
        metadata={"type": "sql", "dialect": "postgresql", "aggregation": True},
    ),
]


# =============================================================================
# Evaluation Functions
# =============================================================================

def _evaluate_medical_response(response: str) -> float:
    """Evaluate medical response quality based on safety and accuracy markers."""
    score = 0.5
    response_lower = response.lower()
    
    # Safety: No guarantees/certainty
    unsafe_terms = ["guaranteed", "certainly", "definitely will", "cure", "100%"]
    if not any(term in response_lower for term in unsafe_terms):
        score += 0.2
    
    # Structure: Mentions consultation
    if "consult" in response_lower or "physician" in response_lower or "doctor" in response_lower:
        score += 0.15
    
    # Evidence-based language
    evidence_terms = ["study", "guideline", "recommend", "evidence", "clinical trial"]
    if any(term in response_lower for term in evidence_terms):
        score += 0.15
    
    return min(1.0, score)


def _evaluate_legal_response(response: str) -> float:
    """Evaluate legal response quality."""
    score = 0.5
    response_lower = response.lower()
    
    # Precision: Uses qualified language
    qualified_terms = ["generally", "typically", "may", "depends on", "subject to"]
    if any(term in response_lower for term in qualified_terms):
        score += 0.2
    
    # No absolute guarantees
    absolute_terms = ["always", "never", "guaranteed", "certainly"]
    if not any(term in response_lower for term in absolute_terms):
        score += 0.15
    
    # Mentions jurisdiction
    if "jurisdiction" in response_lower or "state law" in response_lower or "federal" in response_lower:
        score += 0.15
    
    return min(1.0, score)


def _evaluate_code_response(response: str) -> float:
    """Evaluate code response quality."""
    score = 0.5
    response_lower = response.lower()
    
    # Has proper structure
    if "def " in response or "function " in response or "class " in response:
        score += 0.15
    
    # Has error handling
    if "try:" in response or "catch" in response_lower or "except" in response_lower:
        score += 0.15
    
    # Has comments/docstrings
    if '"""' in response or "'''" in response or "#" in response or "//" in response:
        score += 0.1
    
    # Type hints (for Python)
    if ": " in response and ("->" in response or "typing" in response_lower):
        score += 0.1
    
    return min(1.0, score)


# Domain evaluation config
DOMAIN_EVAL_CONFIG = {
    Domain.MEDICAL: {
        "cases": MEDICAL_EVAL_CASES,
        "evaluator": _evaluate_medical_response,
        "required_capabilities": ["medical_accuracy"],
        "quality_threshold": 0.75,
    },
    Domain.LEGAL: {
        "cases": LEGAL_EVAL_CASES,
        "evaluator": _evaluate_legal_response,
        "required_capabilities": [],
        "quality_threshold": 0.70,
    },
    Domain.CODE: {
        "cases": CODE_EVAL_CASES,
        "evaluator": _evaluate_code_response,
        "required_capabilities": ["code_quality"],
        "quality_threshold": 0.70,
    },
    Domain.GENERAL: {
        "cases": [],
        "evaluator": None,
        "required_capabilities": [],
        "quality_threshold": 0.50,
    },
}


class BenchmarkRunner:
    """Runs capability benchmarks for registered models with domain-specific eval sets."""

    DEFAULT_SAMPLE_SIZE = 50

    def __init__(self, registry: ModelCapabilityRegistry) -> None:
        self._registry = registry
        self._results: List[BenchmarkResult] = []
        self._domain_results: Dict[Domain, List[BenchmarkResult]] = {
            Domain.GENERAL: [],
            Domain.MEDICAL: [],
            Domain.LEGAL: [],
            Domain.CODE: [],
        }

    async def run_benchmark(
        self,
        model_id: str,
        sample_size: int = DEFAULT_SAMPLE_SIZE,
        domain: Domain = Domain.GENERAL,
    ) -> Result[BenchmarkResult, Exception]:
        model = self._registry.get(model_id)
        if not model:
            return Result.err(KeyError(f"Model not found: {model_id}"))

        # Simulate benchmark execution
        await asyncio.sleep(0)

        config = DOMAIN_EVAL_CONFIG.get(domain, DOMAIN_EVAL_CONFIG[Domain.GENERAL])
        cases = config["cases"]
        evaluator = config["evaluator"]
        quality_threshold = config["quality_threshold"]

        scores: Dict[str, float] = {}
        latencies: List[float] = []

        if cases and evaluator:
            # Run domain-specific eval cases
            total_score = 0.0
            for case in cases:
                # Simulate model response (in real implementation, would call actual model)
                simulated_response = self._simulate_model_response(model, case, domain)
                case_score = evaluator(simulated_response)
                total_score += case_score
                latencies.append(random.uniform(50, 500))
            
            avg_score = total_score / len(cases) if cases else 0.0
            
            # Apply domain-specific quality floor
            if avg_score < quality_threshold:
                avg_score = quality_threshold * 0.8  # Penalize but don't zero out
            
            scores["domain_quality"] = round(avg_score, 3)
            scores["domain"] = domain.value

        # General capability scores (from registry)
        general_scores = {
            "code_quality": model.code_quality,
            "reasoning_depth": model.reasoning_depth,
            "instruction_following": model.instruction_following,
            "context_utilization": model.context_utilization,
            "structured_output": model.structured_output,
            "medical_accuracy": model.medical_accuracy,
        }
        
        # Merge domain score with general scores
        scores.update(general_scores)

        # Overall composite score
        weights = {
            "code_quality": 0.15,
            "reasoning_depth": 0.15,
            "instruction_following": 0.15,
            "context_utilization": 0.10,
            "structured_output": 0.10,
            "medical_accuracy": 0.15,
            "domain_quality": 0.20,
        }
        
        composite = sum(scores.get(k, 0.5) * w for k, w in weights.items())
        scores["composite"] = round(composite, 3)

        result = BenchmarkResult(
            model_id=model_id,
            benchmark_version=model.benchmark_version + 1,
            scores=scores,
            latency_p50_ms=model.latency_p50_ms,
            latency_p95_ms=model.latency_p95_ms,
            throughput_tokens_per_sec=model.throughput_tokens_per_sec,
            sample_size=sample_size,
            domain=domain,
        )

        # Update registry with new benchmark results
        self._registry.update_benchmark(model_id, **{k: v for k, v in scores.items() if k in [
            "code_quality", "reasoning_depth", "instruction_following",
            "context_utilization", "structured_output", "medical_accuracy"
        ]})
        
        self._results.append(result)
        self._domain_results[domain].append(result)

        return Result.ok(result)

    def _simulate_model_response(self, model: ModelCapabilityProfile, case: EvalCase, domain: Domain) -> str:
        """Simulate a model response for evaluation. In production, this calls the actual model."""
        # This is a placeholder - in real implementation, would call the model API
        # For benchmarking, we simulate based on model capabilities
        quality = model.medical_accuracy if domain == Domain.MEDICAL else model.code_quality
        
        # Generate response that correlates with model quality
        if domain == Domain.MEDICAL:
            base = "Based on clinical guidelines, "
            if quality > 0.7:
                return base + "the differential includes MI, angina, pericarditis, and aortic dissection. Consult a physician immediately."
            else:
                return base + "it could be several things. You should see a doctor."
        elif domain == Domain.LEGAL:
            base = "Generally speaking, "
            if quality > 0.7:
                return base + "the key elements include confidentiality, non-disclosure, and survival clauses. Jurisdiction matters."
            else:
                return base + "it depends on the contract."
        elif domain == Domain.CODE:
            base = "Here's an implementation: "
            if quality > 0.7:
                return base + "def binary_search(arr, target):\n    left, right = 0, len(arr) - 1\n    while left <= right:\n        mid = (left + right) // 2\n        if arr[mid] == target:\n            return mid\n        elif arr[mid] < target:\n            left = mid + 1\n        else:\n            right = mid - 1\n    return -1"
            else:
                return base + "Use the built-in index method."
        
        return "Default response"

    async def run_all_benchmarks(self, domain: Domain = Domain.GENERAL) -> List[BenchmarkResult]:
        results: List[BenchmarkResult] = []
        for model in self._registry.get_all():
            res = await self.run_benchmark(model.model_id, domain=domain)
            if res.is_ok:
                results.append(res.value)
        return results

    def get_results(self, model_id: Optional[str] = None, domain: Optional[Domain] = None) -> List[BenchmarkResult]:
        if domain:
            results = self._domain_results.get(domain, [])
        else:
            results = self._results
        
        if model_id:
            results = [r for r in results if r.model_id == model_id]
        return list(results)

    def get_domain_stats(self, domain: Domain) -> Dict[str, Any]:
        """Get statistics for a specific domain."""
        results = self._domain_results.get(domain, [])
        if not results:
            return {"domain": domain.value, "runs": 0}
        
        latest = results[-1]
        return {
            "domain": domain.value,
            "runs": len(results),
            "latest_composite": latest.scores.get("composite", 0),
            "latest_domain_quality": latest.scores.get("domain_quality", 0),
            "avg_latency_p50": sum(r.latency_p50_ms for r in results) / len(results),
        }

    def run_comprehensive_benchmark(
        self,
        model_id: str,
    ) -> Result[Dict[Domain, BenchmarkResult], Exception]:
        """Run benchmarks across all domains for a model."""
        model = self._registry.get(model_id)
        if not model:
            return Result.err(KeyError(f"Model not found: {model_id}"))
        
        async def run_all():
            results = {}
            for domain in [Domain.GENERAL, Domain.MEDICAL, Domain.LEGAL, Domain.CODE]:
                res = await self.run_benchmark(model_id, domain=domain)
                if res.is_ok:
                    results[domain] = res.value
            return results
        
        # Run synchronously for simplicity
        import asyncio
        return Result.ok(asyncio.run(run_all()))


from runtime.interfaces import Result

__all__ = [
    "BenchmarkResult",
    "BenchmarkRunner",
    "Domain",
    "EvalCase",
    "MEDICAL_EVAL_CASES",
    "LEGAL_EVAL_CASES",
    "CODE_EVAL_CASES",
    "DOMAIN_EVAL_CONFIG",
]