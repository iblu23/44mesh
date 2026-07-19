"""
runtime/learning/feedback.py
ExecutionFeedbackHook — hooks into post-execution to feed the learning loop.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any, Optional

logger = logging.getLogger(__name__)

from runtime.collaboration.blackboard import Blackboard
from runtime.evolution.skills import SkillEvolutionTracker
from runtime.evolution.analytics import PerformanceAnalytics
from runtime.learning.triggers import LearningTriggerManager
from runtime.synthesis.registry import ToolRegistry


class ExecutionFeedbackHook:
    """Post-execution feedback: records metrics, updates stats, checks triggers."""

    def __init__(
        self,
        performance_analytics: Optional[PerformanceAnalytics] = None,
        evolution_tracker: Optional[SkillEvolutionTracker] = None,
        tool_registry: Optional[ToolRegistry] = None,
        trigger_manager: Optional[LearningTriggerManager] = None,
        blackboard: Optional[Blackboard] = None,
    ) -> None:
        self._analytics = performance_analytics
        self._evolution = evolution_tracker
        self._tool_registry = tool_registry
        self._triggers = trigger_manager
        self._blackboard = blackboard

    def on_execution_complete(
        self,
        skill_id: str,
        success: bool,
        latency_ms: float,
        quality_score: float = 50.0,
        tokens_used: int = 0,
        tool_id: Optional[str] = None,
    ) -> None:
        if self._evolution:
            self._evolution.record_metrics(skill_id, {
                "count": 1,
                "success_rate": 100.0 if success else 0.0,
                "avg_latency_ms": latency_ms,
                "quality_score": quality_score,
                "avg_tokens": tokens_used,
            })

        if self._tool_registry and tool_id:
            self._tool_registry.update_stats(tool_id, success, latency_ms)

        if self._triggers:
            self._triggers.record_episode()
            try:
                loop = asyncio.get_running_loop()
                loop.create_task(self._triggers.check_and_run())
            except RuntimeError:
                logger.debug("No running event loop, skipping async trigger check")

        if self._blackboard:
            self._blackboard.write(
                "execution_feedback",
                f"{skill_id}:{tool_id or 'none'}",
                {
                    "skill_id": skill_id,
                    "success": success,
                    "latency_ms": latency_ms,
                    "quality_score": quality_score,
                    "tokens_used": tokens_used,
                },
                "execution_feedback_hook",
            )

    async def check_triggers(self) -> Optional[object]:
        if self._triggers:
            return await self._triggers.check_and_run()
        return None
