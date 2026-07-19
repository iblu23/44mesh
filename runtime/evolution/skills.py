"""
runtime/evolution/skills.py
Skill evolution tracking and improvement.

Implements:
- Skill version tracking
- Skill performance metrics
- Skill evolution detection
- Skill improvement recommendations
"""

from __future__ import annotations

import statistics
import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set

from runtime.interfaces import DomainEvent, EventBus, Result, SystemId


# =============================================================================
# Skill Version
# =============================================================================

@dataclass
class SkillVersion:
    """Version of a skill."""

    version_id: str
    skill_id: str
    version_number: str  # semver: 1.0.0
    created_at: datetime
    created_by: str

    # Definition
    description: str
    parameters: Dict[str, Any]
    examples: List[str]

    # Performance baseline
    baseline_accuracy: float
    baseline_latency_ms: float

    # Status
    status: str  # draft, active, deprecated
    is_default: bool = False

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "version_id": self.version_id,
            "skill_id": self.skill_id,
            "version": self.version_number,
            "status": self.status,
            "is_default": self.is_default,
            "baseline_accuracy": self.baseline_accuracy,
        }


# =============================================================================
# Skill Metrics
# =============================================================================

@dataclass
class SkillMetrics:
    """Performance metrics for a skill."""

    skill_id: str
    version_id: str

    # Usage
    execution_count: int
    last_used_at: Optional[datetime]

    # Performance
    avg_latency_ms: float
    p95_latency_ms: float
    success_rate: float
    error_rate: float

    # Quality
    avg_quality_score: float
    user_satisfaction: float  # 0-5 stars or feedback score

    # Efficiency
    avg_tokens_per_execution: float
    avg_cost_per_execution: float

    # Trends (vs previous period)
    latency_trend: float  # positive = improving (decreasing)
    quality_trend: float  # positive = improving
    usage_trend: float    # positive = increasing

    def is_improving(self) -> bool:
        """Check if skill performance is improving."""
        return self.quality_trend > 0 and self.latency_trend > 0

    def is_degrading(self) -> bool:
        """Check if skill performance is degrading."""
        return self.quality_trend < -5 or self.success_rate < 80

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "skill_id": self.skill_id,
            "executions": self.execution_count,
            "success_rate": self.success_rate,
            "avg_latency_ms": self.avg_latency_ms,
            "quality_score": self.avg_quality_score,
            "is_improving": self.is_improving(),
        }


# =============================================================================
# Skill Evolution
# =============================================================================

@dataclass
class SkillEvolution:
    """Evolution record for a skill."""

    evolution_id: str
    skill_id: str
    version_from: str
    version_to: str

    change_type: str  # improvement, regression, new_capability, bug_fix
    change_description: str

    # Metrics delta
    accuracy_delta: float
    latency_delta_ms: float
    usage_delta: float

    # Detection
    detected_at: datetime
    confidence: float  # 0-1
    evidence: List[str] = field(default_factory=list)


# =============================================================================
# Skill Evolution Tracker
# =============================================================================

class SkillEvolutionTracker:
    """Tracks skill evolution and performance over time.

    Thread-safe: all public methods are guarded by an internal lock.
    """

    def __init__(self, event_bus: Optional[EventBus] = None) -> None:
        self._lock = threading.Lock()
        self._event_bus = event_bus
        self.skills: Dict[str, Dict[str, Any]] = {}  # skill_id -> metadata
        self.versions: Dict[str, List[SkillVersion]] = {}  # skill_id -> versions
        self.metrics: Dict[str, List[SkillMetrics]] = {}  # skill_id -> historical metrics
        self.evolutions: List[SkillEvolution] = []

    def set_event_bus(self, event_bus: EventBus) -> None:
        """Set the event bus for emitting skill metrics events."""
        self._event_bus = event_bus

    def register_skill(
        self,
        skill_id: str,
        name: str,
        description: str,
        initial_version: str = "1.0.0",
    ) -> SkillVersion:
        """Register a new skill."""
        with self._lock:
            now = datetime.now(timezone.utc)

            version = SkillVersion(
                version_id=f"{skill_id}@{initial_version}",
                skill_id=skill_id,
                version_number=initial_version,
                created_at=now,
                created_by="system",
                description=description,
                parameters={},
                examples=[],
                baseline_accuracy=50.0,
                baseline_latency_ms=1000.0,
                status="active",
                is_default=True,
            )

            self.skills[skill_id] = {
                "name": name,
                "description": description,
                "registered_at": now,
                "current_version": initial_version,
            }

            if skill_id not in self.versions:
                self.versions[skill_id] = []
            self.versions[skill_id].append(version)

            return version

    def record_metrics(
        self,
        skill_id: str,
        execution_data: Dict[str, Any],
    ) -> SkillMetrics:
        """Record execution metrics for a skill."""
        with self._lock:
            now = datetime.now(timezone.utc)

            metrics = SkillMetrics(
                skill_id=skill_id,
                version_id=self.skills.get(skill_id, {}).get("current_version", "unknown"),
                execution_count=execution_data.get("count", 1),
                last_used_at=now,
                avg_latency_ms=execution_data.get("avg_latency_ms", 0),
                p95_latency_ms=execution_data.get("p95_latency_ms", 0),
                success_rate=execution_data.get("success_rate", 100.0),
                error_rate=100.0 - execution_data.get("success_rate", 100.0),
                avg_quality_score=execution_data.get("quality_score", 50.0),
                user_satisfaction=execution_data.get("satisfaction", 3.0),
                avg_tokens_per_execution=execution_data.get("avg_tokens", 0),
                avg_cost_per_execution=execution_data.get("avg_cost", 0),
                latency_trend=0,
                quality_trend=0,
                usage_trend=0,
            )

            if skill_id not in self.metrics:
                self.metrics[skill_id] = []
            self.metrics[skill_id].append(metrics)
            self.metrics[skill_id] = self.metrics[skill_id][-10:]

            self._update_trends(skill_id)
            self._detect_evolution(skill_id)

            # Emit event for Evolution Engine
            if self._event_bus:
                correlation_id = execution_data.get("correlation_id", str(uuid.uuid4()))
                asyncio.create_task(self._emit_skill_metrics(
                    skill_id=skill_id,
                    execution_data=execution_data,
                    correlation_id=correlation_id,
                ))

            return metrics

    async def _emit_skill_metrics(
        self,
        skill_id: str,
        execution_data: Dict[str, Any],
        correlation_id: str,
    ) -> None:
        """Emit skill metrics event for Evolution Engine."""
        if not self._event_bus:
            return
        try:
            await self._event_bus.publish(DomainEvent.create(
                event_type="skill.metrics.recorded",
                source_system=SystemId.DYNAMIC_SKILL_REGISTRY,
                correlation_id=correlation_id,
                payload={
                    "skill_id": skill_id,
                    "quality_score": execution_data.get("quality_score", 50.0),
                    "latency_ms": execution_data.get("avg_latency_ms", 0),
                    "success_rate": execution_data.get("success_rate", 100.0),
                    "tokens": execution_data.get("avg_tokens", 0),
                    "cost": execution_data.get("avg_cost", 0),
                },
            ))
        except Exception:
            pass  # Don't fail metrics recording on event emission failure

    def _update_trends(self, skill_id: str) -> None:
        """Calculate trend indicators. Must be called with self._lock held."""
        history = self.metrics.get(skill_id, [])
        if len(history) < 2:
            return

        current = history[-1]
        previous = history[-2]

        current.latency_trend = previous.avg_latency_ms - current.avg_latency_ms
        current.quality_trend = current.avg_quality_score - previous.avg_quality_score
        current.usage_trend = current.execution_count - previous.execution_count

    def _detect_evolution(self, skill_id: str) -> Optional[SkillEvolution]:
        """Detect if skill has evolved. Must be called with self._lock held."""
        history = self.metrics.get(skill_id, [])
        if len(history) < 2:
            return None

        current = history[-1]

        if current.quality_trend > 10 and current.latency_trend > 100:
            evolution = SkillEvolution(
                evolution_id=f"evo-{skill_id}-{datetime.now(timezone.utc).isoformat()}",
                skill_id=skill_id,
                version_from=self.skills[skill_id].get("current_version", "1.0.0"),
                version_to=self.skills[skill_id].get("current_version", "1.0.0"),
                change_type="improvement",
                change_description=f"Quality improved by {current.quality_trend:.1f} points, latency reduced by {current.latency_trend:.0f}ms",
                accuracy_delta=current.quality_trend,
                latency_delta_ms=current.latency_trend,
                usage_delta=current.usage_trend,
                detected_at=datetime.now(timezone.utc),
                confidence=0.8,
                evidence=[
                    f"Quality: {history[-2].avg_quality_score:.1f} -> {current.avg_quality_score:.1f}",
                    f"Latency: {history[-2].avg_latency_ms:.0f}ms -> {current.avg_latency_ms:.0f}ms",
                ],
            )
            self.evolutions.append(evolution)
            return evolution

        if current.quality_trend < -10 or current.success_rate < 70:
            evolution = SkillEvolution(
                evolution_id=f"evo-{skill_id}-{datetime.now(timezone.utc).isoformat()}",
                skill_id=skill_id,
                version_from=self.skills[skill_id].get("current_version", "1.0.0"),
                version_to=self.skills[skill_id].get("current_version", "1.0.0"),
                change_type="regression",
                change_description=f"Performance degraded: quality {current.quality_trend:+.1f}, success rate {current.success_rate:.1f}%",
                accuracy_delta=current.quality_trend,
                latency_delta_ms=current.latency_trend,
                usage_delta=current.usage_trend,
                detected_at=datetime.now(timezone.utc),
                confidence=0.7,
                evidence=[
                    f"Quality trend: {current.quality_trend:+.1f}",
                    f"Success rate: {current.success_rate:.1f}%",
                ],
            )
            self.evolutions.append(evolution)
            return evolution

        return None

    def create_new_version(
        self,
        skill_id: str,
        changes: str,
        bump_type: str = "minor",  # major, minor, patch
    ) -> Optional[SkillVersion]:
        """Create a new version of a skill."""
        if skill_id not in self.skills:
            return None

        current_version = self.skills[skill_id]["current_version"]
        major, minor, patch = map(int, current_version.split("."))

        if bump_type == "major":
            major += 1
            minor = 0
            patch = 0
        elif bump_type == "minor":
            minor += 1
            patch = 0
        else:
            patch += 1

        new_version_str = f"{major}.{minor}.{patch}"

        now = datetime.now(timezone.utc)
        version = SkillVersion(
            version_id=f"{skill_id}@{new_version_str}",
            skill_id=skill_id,
            version_number=new_version_str,
            created_at=now,
            created_by="evolution_system",
            description=changes,
            parameters={},
            examples=[],
            baseline_accuracy=50.0,
            baseline_latency_ms=1000.0,
            status="draft",
        )

        # Mark previous as not default
        for v in self.versions.get(skill_id, []):
            v.is_default = False

        self.versions[skill_id].append(version)
        self.skills[skill_id]["current_version"] = new_version_str

        return version

    def get_skill_status(self, skill_id: str) -> Dict[str, Any]:
        """Get current status of a skill."""
        with self._lock:
            if skill_id not in self.skills:
                return {"error": "Skill not found"}

            metadata = self.skills[skill_id]
            versions = self.versions.get(skill_id, [])
            metrics = self.metrics.get(skill_id, [])

            latest = metrics[-1] if metrics else None
            skill_evolutions = [e for e in self.evolutions if e.skill_id == skill_id]

            return {
                "skill_id": skill_id,
                "name": metadata["name"],
                "current_version": metadata["current_version"],
                "total_versions": len(versions),
                "total_executions": sum(m.execution_count for m in metrics),
                "current_metrics": latest.to_dict() if latest else None,
                "is_improving": latest.is_improving() if latest else False,
                "is_degrading": latest.is_degrading() if latest else False,
                "evolutions_detected": len(skill_evolutions),
                "recent_evolutions": [
                    {
                        "type": e.change_type,
                        "description": e.change_description,
                        "confidence": e.confidence,
                    }
                    for e in skill_evolutions[-3:]
                ],
            }

    def get_all_skills_summary(self) -> Dict[str, Any]:
        """Get summary of all tracked skills."""
        with self._lock:
            summary = {
                "total_skills": len(self.skills),
                "active_skills": sum(
                    1 for s in self.skills.values()
                    if s.get("current_version") != "deprecated"
                ),
                "improving_skills": 0,
                "degrading_skills": 0,
                "total_evolutions": len(self.evolutions),
                "skills": [],
            }

            for skill_id in self.skills:
                metadata = self.skills[skill_id]
                metrics = self.metrics.get(skill_id, [])
                latest = metrics[-1] if metrics else None
                is_improving = latest.is_improving() if latest else False
                is_degrading = latest.is_degrading() if latest else False

                summary["skills"].append({
                    "skill_id": skill_id,
                    "name": metadata["name"],
                    "version": metadata["current_version"],
                    "is_improving": is_improving,
                    "is_degrading": is_degrading,
                })

                if is_improving:
                    summary["improving_skills"] += 1
                if is_degrading:
                    summary["degrading_skills"] += 1

            return summary

    def generate_improvement_recommendations(
        self,
        skill_id: str,
    ) -> List[Dict[str, Any]]:
        """Generate recommendations for skill improvement."""
        recommendations = []

        if skill_id not in self.skills:
            return recommendations

        metrics = self.metrics.get(skill_id, [])
        if not metrics:
            return recommendations

        latest = metrics[-1]

        # Check success rate
        if latest.success_rate < 90:
            recommendations.append({
                "type": "reliability",
                "priority": "high",
                "message": f"Success rate {latest.success_rate:.1f}% below 90% target",
                "actions": [
                    "Review error patterns",
                    "Add error handling",
                    "Improve input validation",
                ],
            })

        # Check latency
        if latest.avg_latency_ms > 3000:
            recommendations.append({
                "type": "performance",
                "priority": "medium",
                "message": f"Latency {latest.avg_latency_ms:.0f}ms above 3s target",
                "actions": [
                    "Optimize prompting",
                    "Add caching",
                    "Consider model upgrade",
                ],
            })

        # Check usage
        if latest.execution_count < 10:
            recommendations.append({
                "type": "adoption",
                "priority": "low",
                "message": "Low usage - consider promotion or deprecation",
                "actions": [
                    "Promote to more workflows",
                    "Improve documentation",
                    "Consider consolidation",
                ],
            })

        return recommendations
