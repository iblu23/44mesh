"""
runtime/orchestration/aggregator.py
Result aggregation and synthesis for multi-agent execution.

Implements:
- Result collection and merging
- Output synthesis strategies
- Duplicate detection and deduplication
- Confidence scoring for aggregated results
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Set

from runtime.interfaces import Result
from runtime.orchestration.contracts import (
    AgentExecutionResult,
    ExecutionMode,
    OrchestrationResult,
    TaskContract,
)
from runtime.orchestration.scheduler import ExecutionResult


# =============================================================================
# Aggregation Strategies
# =============================================================================

class AggregationStrategy(Enum):
    """Strategies for aggregating results."""

    CONCATENATE = "concatenate"  # Join all outputs
    MERGE = "merge"  # Deep merge dictionaries
    VOTE = "vote"  # Majority voting for discrete values
    BEST = "best"  # Select highest confidence result
    AVERAGE = "average"  # Average numeric results
    UNION = "union"  # Set union for collections
    INTERSECTION = "intersection"  # Set intersection
    CUSTOM = "custom"  # User-defined function


# =============================================================================
# Result Synthesis
# =============================================================================

@dataclass
class ResultSynthesis:
    """Synthesized result from multiple agent outputs."""

    output: Dict[str, Any]
    confidence: float
    contributing_agents: List[str]
    strategy_used: AggregationStrategy
    conflicts_detected: int
    conflicts_resolved: int
    metadata: Dict[str, Any] = field(default_factory=dict)


# =============================================================================
# Result Aggregator
# =============================================================================

class ResultAggregator:
    """Aggregates and synthesizes results from multiple agents."""

    def __init__(self) -> None:
        self._strategies: Dict[AggregationStrategy, callable] = {
            AggregationStrategy.CONCATENATE: self._concatenate,
            AggregationStrategy.MERGE: self._merge,
            AggregationStrategy.VOTE: self._vote,
            AggregationStrategy.BEST: self._best,
            AggregationStrategy.AVERAGE: self._average,
            AggregationStrategy.UNION: self._union,
            AggregationStrategy.INTERSECTION: self._intersection,
        }

    def aggregate(
        self,
        results: List[ExecutionResult],
        strategy: AggregationStrategy = AggregationStrategy.MERGE,
    ) -> ResultSynthesis:
        """Aggregate multiple execution results."""
        if not results:
            return ResultSynthesis(
                output={},
                confidence=0.0,
                contributing_agents=[],
                strategy_used=strategy,
                conflicts_detected=0,
                conflicts_resolved=0,
            )

        # Filter to successful results
        successful = [r for r in results if r.success]

        if not successful:
            # All failed - return error synthesis
            return ResultSynthesis(
                output={"errors": [r.errors for r in results if r.errors]},
                confidence=0.0,
                contributing_agents=[],
                strategy_used=strategy,
                conflicts_detected=len(results),
                conflicts_resolved=0,
            )

        # Apply aggregation strategy
        aggregator = self._strategies.get(strategy, self._merge)
        output = aggregator(successful)

        # Calculate confidence
        confidence = self._calculate_confidence(successful)

        # Detect duplicates
        duplicates = self._detect_duplicates(successful)
        unique_agents = list(set(r.agent_id for r in successful if r.agent_id))

        return ResultSynthesis(
            output=output,
            confidence=confidence,
            contributing_agents=unique_agents,
            strategy_used=strategy,
            conflicts_detected=len(duplicates),
            conflicts_resolved=len(duplicates),  # Deduplicated
            metadata={
                "total_results": len(results),
                "successful_results": len(successful),
                "duplicate_results": len(duplicates),
                "total_duration_ms": sum(r.duration_ms for r in successful),
            },
        )

    def select_strategy(
        self,
        results: List[ExecutionResult],
        task_type: Optional[str] = None,
    ) -> AggregationStrategy:
        """Automatically select best aggregation strategy."""
        if not results:
            return AggregationStrategy.MERGE

        # Check result types
        all_dicts = all(isinstance(r.output, dict) for r in results if r.success)
        all_lists = all(isinstance(r.output, list) for r in results if r.success)
        all_numbers = all(
            isinstance(r.output.get("value"), (int, float))
            for r in results if r.success and isinstance(r.output, dict)
        )

        if all_numbers:
            return AggregationStrategy.AVERAGE
        elif all_lists:
            return AggregationStrategy.UNION
        elif all_dicts:
            return AggregationStrategy.MERGE
        else:
            return AggregationStrategy.CONCATENATE

    def _concatenate(self, results: List[ExecutionResult]) -> Dict[str, Any]:
        """Concatenate all outputs."""
        concatenated = []
        for r in results:
            if isinstance(r.output, dict) and "result" in r.output:
                concatenated.append(str(r.output["result"]))
            else:
                concatenated.append(str(r.output))

        return {
            "concatenated_output": "\n---\n".join(concatenated),
            "part_count": len(concatenated),
        }

    def _merge(self, results: List[ExecutionResult]) -> Dict[str, Any]:
        """Deep merge dictionary outputs."""
        merged: Dict[str, Any] = {}

        for r in results:
            if not isinstance(r.output, dict):
                continue

            for key, value in r.output.items():
                if key not in merged:
                    merged[key] = value
                elif isinstance(merged[key], dict) and isinstance(value, dict):
                    # Recursive merge for nested dicts
                    merged[key] = self._deep_merge(merged[key], value)
                elif isinstance(merged[key], list) and isinstance(value, list):
                    # Merge lists
                    merged[key] = merged[key] + value
                else:
                    # Last write wins for conflicts
                    merged[key] = value

        return merged

    def _deep_merge(self, base: Dict, override: Dict) -> Dict:
        """Deep merge two dictionaries."""
        result = base.copy()
        for key, value in override.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._deep_merge(result[key], value)
            else:
                result[key] = value
        return result

    def _vote(self, results: List[ExecutionResult]) -> Dict[str, Any]:
        """Majority voting for discrete values."""
        from collections import Counter

        # Extract values from outputs
        values = []
        for r in results:
            if isinstance(r.output, dict) and "value" in r.output:
                values.append(r.output["value"])
            elif isinstance(r.output, (str, int, bool)):
                values.append(r.output)

        if not values:
            return {"vote_result": None, "confidence": 0.0}

        # Count votes
        counter = Counter(str(v) for v in values)
        winner, count = counter.most_common(1)[0]

        confidence = count / len(values)

        return {
            "vote_result": winner,
            "vote_confidence": confidence,
            "vote_distribution": dict(counter),
        }

    def _best(self, results: List[ExecutionResult]) -> Dict[str, Any]:
        """Select best result based on metadata."""
        best = None
        best_score = -1

        for r in results:
            score = 0

            # Prefer faster results
            score += 1000 / (r.duration_ms + 1)

            # Prefer results with more content
            if isinstance(r.output, dict):
                score += len(r.output) * 10
            elif isinstance(r.output, str):
                score += len(r.output) / 100

            # Prefer results with confidence
            if isinstance(r.output, dict) and "confidence" in r.output:
                score += r.output["confidence"] * 100

            if score > best_score:
                best_score = score
                best = r

        return best.output if best else {}

    def _average(self, results: List[ExecutionResult]) -> Dict[str, Any]:
        """Average numeric results."""
        values = []

        for r in results:
            if isinstance(r.output, dict) and "value" in r.output:
                val = r.output["value"]
                if isinstance(val, (int, float)):
                    values.append(val)
            elif isinstance(r.output, (int, float)):
                values.append(r.output)

        if not values:
            return {"average": None, "count": 0}

        return {
            "average": sum(values) / len(values),
            "min": min(values),
            "max": max(values),
            "count": len(values),
        }

    def _union(self, results: List[ExecutionResult]) -> Dict[str, Any]:
        """Union of list outputs."""
        union_set: Set[str] = set()

        for r in results:
            if isinstance(r.output, list):
                union_set.update(str(item) for item in r.output)
            elif isinstance(r.output, dict) and "items" in r.output:
                items = r.output["items"]
                if isinstance(items, list):
                    union_set.update(str(item) for item in items)

        return {
            "union_result": sorted(list(union_set)),
            "unique_count": len(union_set),
        }

    def _intersection(self, results: List[ExecutionResult]) -> Dict[str, Any]:
        """Intersection of list outputs."""
        sets: List[Set] = []

        for r in results:
            if isinstance(r.output, list):
                sets.append(set(str(item) for item in r.output))

        if not sets:
            return {"intersection_result": [], "common_count": 0}

        intersection = sets[0]
        for s in sets[1:]:
            intersection = intersection.intersection(s)

        return {
            "intersection_result": sorted(list(intersection)),
            "common_count": len(intersection),
        }

    def _calculate_confidence(self, results: List[ExecutionResult]) -> float:
        """Calculate overall confidence score."""
        if not results:
            return 0.0

        # Base confidence from success rate
        success_rate = len(results) / max(len(results), 1)

        # Adjust for duration consistency
        durations = [r.duration_ms for r in results]
        if durations:
            avg_duration = sum(durations) / len(durations)
            variance = sum((d - avg_duration) ** 2 for d in durations) / len(durations)
            consistency = 1.0 / (1.0 + variance / 1000000)  # Normalize
        else:
            consistency = 1.0

        return (success_rate * 0.6 + consistency * 0.4)

    def _detect_duplicates(self, results: List[ExecutionResult]) -> List[Tuple[int, int]]:
        """Detect duplicate results by content hash."""
        hashes: Dict[str, int] = {}
        duplicates: List[Tuple[int, int]] = []

        for i, r in enumerate(results):
            content = str(r.output)
            h = hashlib.sha256(content.encode()).hexdigest()[:16]

            if h in hashes:
                duplicates.append((hashes[h], i))
            else:
                hashes[h] = i

        return duplicates


# =============================================================================
# Orchestration Result Builder
# =============================================================================

class OrchestrationResultBuilder:
    """Builds the final orchestration result."""

    def __init__(self, original_task_id: str) -> None:
        self.original_task_id = original_task_id
        self.agent_results: List[AgentExecutionResult] = []
        self.total_tokens = 0
        self.total_time_ms = 0
        self.parallelism = 0
        self.conflicts_detected = 0
        self.conflicts_resolved = 0

    def add_agent_result(self, result: AgentExecutionResult) -> "OrchestrationResultBuilder":
        """Add an agent result."""
        self.agent_results.append(result)
        self.total_tokens += result.tokens_consumed
        self.total_time_ms += result.execution_time_ms
        return self

    def set_parallelism(self, parallelism: int) -> "OrchestrationResultBuilder":
        """Set achieved parallelism."""
        self.parallelism = parallelism
        return self

    def set_conflict_stats(
        self,
        detected: int,
        resolved: int,
    ) -> "OrchestrationResultBuilder":
        """Set conflict statistics."""
        self.conflicts_detected = detected
        self.conflicts_resolved = resolved
        return self

    def build(
        self,
        aggregated_output: Dict[str, Any],
        success: bool = True,
    ) -> OrchestrationResult:
        """Build the final result."""
        return OrchestrationResult(
            original_task_id=self.original_task_id,
            success=success,
            agent_results=self.agent_results,
            aggregated_output=aggregated_output,
            total_tokens_consumed=self.total_tokens,
            total_execution_time_ms=self.total_time_ms,
            parallelism_achieved=self.parallelism,
            conflicts_detected=self.conflicts_detected,
            conflicts_resolved=self.conflicts_resolved,
            trace_id=f"orch-{self.original_task_id}",
        )
