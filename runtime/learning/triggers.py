"""
runtime/learning/triggers.py
LearningTriggerManager — manages when learning cycles fire.
"""

from __future__ import annotations

import threading
from datetime import datetime, timedelta, timezone
from typing import Optional

from runtime.learning.pipeline import LearningPipeline


class LearningTriggerManager:
    """Checks trigger conditions and runs learning cycles when thresholds are met."""

    def __init__(
        self,
        pipeline: LearningPipeline,
        episode_threshold: int = 100,
        time_interval_hours: int = 24,
        max_cycles_per_day: int = 4,
    ) -> None:
        self._pipeline = pipeline
        self._episode_threshold = episode_threshold
        self._time_interval = timedelta(hours=time_interval_hours)
        self._max_cycles_per_day = max_cycles_per_day

        self._episodes_since_last_cycle = 0
        self._last_cycle_time: Optional[datetime] = None
        self._cycles_today = 0
        self._day_reset_time = datetime.now(timezone.utc)
        self._lock = threading.Lock()

    def record_episode(self) -> None:
        with self._lock:
            self._episodes_since_last_cycle += 1

    async def check_and_run(self) -> Optional[object]:
        with self._lock:
            now = datetime.now(timezone.utc)

            if (now - self._day_reset_time) > timedelta(days=1):
                self._cycles_today = 0
                self._day_reset_time = now

            if self._cycles_today >= self._max_cycles_per_day:
                return None

            episode_trigger = self._episodes_since_last_cycle >= self._episode_threshold
            time_trigger = (
                self._last_cycle_time is not None
                and (now - self._last_cycle_time) >= self._time_interval
            )
            initial_trigger = self._last_cycle_time is None and self._episodes_since_last_cycle >= self._episode_threshold

            if not (episode_trigger or time_trigger or initial_trigger):
                return None

            self._episodes_since_last_cycle = 0
            self._last_cycle_time = now
            self._cycles_today += 1

        result = await self._pipeline.run_cycle()
        return result

    async def run_manual(self) -> object:
        with self._lock:
            self._last_cycle_time = datetime.now(timezone.utc)
            self._episodes_since_last_cycle = 0
        result = await self._pipeline.run_cycle()
        return result

    @property
    def episodes_since_last_cycle(self) -> int:
        with self._lock:
            return self._episodes_since_last_cycle

    @property
    def last_cycle_time(self) -> Optional[datetime]:
        with self._lock:
            return self._last_cycle_time
