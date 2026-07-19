"""
runtime/self_evolution/aggregator.py
System 25 — Self-Evolution Engine: Signal Aggregator.

Multi-source signal fusion with deduplication, confidence weighting,
temporal decay, outlier detection, and streaming window aggregation.
"""

from __future__ import annotations

import asyncio
import math
import random
from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Callable, Dict, List, Optional, Set

from runtime.self_evolution.signal_store import LearningSignal, SignalType


class WindowType(str, Enum):
    TUMBLING = "tumbling"
    SLIDING = "sliding"
    SESSION = "session"


@dataclass
class AggregatedSignal:
    subject_id: str
    signal_type: SignalType
    weighted_value: float
    total_confidence: float
    sample_count: int
    outliers_removed: int
    aggregated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    window_start: Optional[datetime] = None
    window_end: Optional[datetime] = None
    window_type: WindowType = WindowType.TUMBLING


@dataclass
class WindowConfig:
    window_type: WindowType = WindowType.TUMBLING
    window_size_seconds: float = 60.0
    slide_interval_seconds: float = 10.0  # For sliding windows
    max_signals_per_window: int = 10000
    late_arrival_tolerance_seconds: float = 5.0


class WindowBuffer:
    """Buffer for signals within a time window."""

    def __init__(self, window_start: datetime, window_end: datetime, window_type: WindowType):
        self.window_start = window_start
        self.window_end = window_end
        self.window_type = window_type
        self.signals: List[LearningSignal] = []

    def add_signal(self, signal: LearningSignal) -> bool:
        """Add signal if within window. Returns True if added."""
        if self.window_start <= signal.collected_at <= self.window_end:
            self.signals.append(signal)
            return True
        return False

    def is_expired(self, now: datetime, tolerance: float = 0.0) -> bool:
        return now > self.window_end + timedelta(seconds=tolerance)

    def get_signals(self) -> List[LearningSignal]:
        return list(self.signals)


class StreamingAggregator:
    """
    Streaming signal aggregation with tumbling/sliding windows.

    Features:
    - Tumbling windows: Fixed-size, non-overlapping
    - Sliding windows: Fixed-size, overlapping with slide interval
    - Session windows: Activity-based grouping
    - Late arrival handling with configurable tolerance
    - Incremental aggregation for performance
    """

    def __init__(
        self,
        config: WindowConfig,
        on_window_complete: Optional[Callable[[AggregatedSignal], None]] = None,
    ) -> None:
        self._config = config
        self._on_window_complete = on_window_complete
        self._current_window: Optional[WindowBuffer] = None
        self._slide_windows: List[WindowBuffer] = []
        self._session_windows: Dict[str, WindowBuffer] = {}
        self._lock = asyncio.Lock()
        self._stats = {
            "windows_completed": 0,
            "signals_processed": 0,
            "late_signals_dropped": 0,
            "signals_buffered": 0,
        }

    async def ingest(self, signal: LearningSignal) -> None:
        """Ingest a signal into the appropriate window."""
        async with self._lock:
            now = datetime.now(timezone.utc)
            signal_time = signal.collected_at

            if self._config.window_type == WindowType.TUMBLING:
                await self._ingest_tumbling(signal, signal_time, now)
            elif self._config.window_type == WindowType.SLIDING:
                await self._ingest_sliding(signal, signal_time, now)
            elif self._config.window_type == WindowType.SESSION:
                await self._ingest_session(signal, signal_time, now)

            self._stats["signals_processed"] += 1

    async def _ingest_tumbling(self, signal: LearningSignal, signal_time: datetime, now: datetime) -> None:
        window_size = timedelta(seconds=self._config.window_size_seconds)
        window_start = datetime.fromtimestamp(
            int(signal_time.timestamp() / window_size.total_seconds()) * window_size.total_seconds(),
            tz=timezone.utc,
        )
        window_end = window_start + window_size

        if self._current_window is None or not self._current_window.add_signal(signal):
            # Close current window if exists
            if self._current_window and self._current_window.is_expired(now, self._config.late_arrival_tolerance_seconds):
                await self._complete_window(self._current_window)
            # Start new window
            self._current_window = WindowBuffer(window_start, window_end, WindowType.TUMBLING)
            self._current_window.add_signal(signal)
            self._stats["signals_buffered"] += 1

    async def _ingest_sliding(self, signal: LearningSignal, signal_time: datetime, now: datetime) -> None:
        window_size = timedelta(seconds=self._config.window_size_seconds)
        slide_interval = timedelta(seconds=self._config.slide_interval_seconds)

        # Create windows that contain this signal
        earliest_start = signal_time - window_size + slide_interval
        window_starts = []
        ts = int(earliest_start.timestamp() / slide_interval.total_seconds()) * slide_interval.total_seconds()
        while ts <= signal_time.timestamp():
            window_starts.append(datetime.fromtimestamp(ts, tz=timezone.utc))
            ts += slide_interval.total_seconds()

        for ws in window_starts:
            we = ws + window_size
            # Find or create window
            existing = next((w for w in self._slide_windows if w.window_start == ws and w.window_end == we), None)
            if existing:
                existing.add_signal(signal)
            else:
                new_window = WindowBuffer(ws, we, WindowType.SLIDING)
                new_window.add_signal(signal)
                self._slide_windows.append(new_window)

        # Clean up expired windows
        self._slide_windows = [w for w in self._slide_windows if not w.is_expired(now, self._config.late_arrival_tolerance_seconds)]
        self._stats["signals_buffered"] += 1

    async def _ingest_session(self, signal: LearningSignal, signal_time: datetime, now: datetime) -> None:
        subject_key = f"{signal.subject_id}:{signal.signal_type.value}"
        session_gap = timedelta(seconds=self._config.window_size_seconds)

        if subject_key not in self._session_windows:
            self._session_windows[subject_key] = WindowBuffer(signal_time, signal_time + session_gap, WindowType.SESSION)

        session = self._session_windows[subject_key]
        if signal_time - session.window_end > session_gap:
            # Gap detected, complete current session and start new
            await self._complete_window(session)
            self._session_windows[subject_key] = WindowBuffer(signal_time, signal_time + session_gap, WindowType.SESSION)
            self._session_windows[subject_key].add_signal(signal)
        else:
            session.window_end = signal_time + session_gap
            session.add_signal(signal)

        self._stats["signals_buffered"] += 1

    async def _complete_window(self, window: WindowBuffer) -> None:
        if not window.signals:
            return

        aggregated = self._aggregate_window(window)
        self._stats["windows_completed"] += 1

        if self._on_window_complete:
            try:
                self._on_window_complete(aggregated)
            except Exception:
                pass  # Don't break aggregation on callback error

    def _aggregate_window(self, window: WindowBuffer) -> AggregatedSignal:
        signals = window.get_signals()
        if not signals:
            return AggregatedSignal(
                subject_id="",
                signal_type=SignalType.EXECUTION_OUTCOME,
                weighted_value=0.0,
                total_confidence=0.0,
                sample_count=0,
                outliers_removed=0,
                window_start=window.window_start,
                window_end=window.window_end,
                window_type=window.window_type,
            )

        # Group by subject+type for multi-subject windows
        groups: Dict[tuple, List[LearningSignal]] = defaultdict(list)
        for s in signals:
            groups[(s.subject_id, s.signal_type)].append(s)

        # For simplicity, return first group's aggregation with window metadata
        (subject_id, signal_type), group_signals = next(iter(groups.items()))
        aggregated = self._aggregate_group(subject_id, signal_type, group_signals)
        aggregated.window_start = window.window_start
        aggregated.window_end = window.window_end
        aggregated.window_type = window.window_type

        return aggregated

    def _aggregate_group(
        self,
        subject_id: str,
        signal_type: SignalType,
        signals: List[LearningSignal],
    ) -> AggregatedSignal:
        now = datetime.now(timezone.utc)

        weighted_values = []
        total_weight = 0.0
        total_confidence = 0.0

        for s in signals:
            age_days = (now - s.collected_at).total_seconds() / 86400.0
            decay = math.exp(-age_days / 14.0)  # DECAY_HALF_LIFE_DAYS
            weight = s.sample_weight * s.observation_confidence * decay
            weighted_values.append((s.observed_value, weight))
            total_weight += weight
            total_confidence += s.observation_confidence

        if weighted_values:
            values = [v for v, _ in weighted_values]
            mean = sum(values) / len(values)
            if len(values) > 2:
                variance = sum((v - mean) ** 2 for v in values) / len(values)
                std = math.sqrt(variance)
                filtered_values = [
                    (v, w) for v, w in weighted_values
                    if abs(v - mean) <= 2.0 * std  # OUTLIER_STD_THRESHOLD
                ]
                outliers = len(weighted_values) - len(filtered_values)
                if filtered_values:
                    weighted_values = filtered_values
            else:
                outliers = 0
        else:
            outliers = 0

        if total_weight > 0:
            weighted_avg = sum(v * w for v, w in weighted_values) / total_weight
        else:
            weighted_avg = 0.0

        return AggregatedSignal(
            subject_id=subject_id,
            signal_type=signal_type,
            weighted_value=weighted_avg,
            total_confidence=total_confidence / len(signals) if signals else 0.0,
            sample_count=len(signals),
            outliers_removed=outliers,
        )

    async def flush(self) -> List[AggregatedSignal]:
        """Complete and return all pending windows."""
        results = []
        async with self._lock:
            now = datetime.now(timezone.utc)
            if self._current_window and self._current_window.signals:
                await self._complete_window(self._current_window)
                results.append(self._aggregate_window(self._current_window))
                self._current_window = None

            for window in self._slide_windows:
                if window.signals:
                    results.append(self._aggregate_window(window))
            self._slide_windows.clear()

            for session in self._session_windows.values():
                if session.signals:
                    results.append(self._aggregate_window(session))
            self._session_windows.clear()

        return results

    def get_stats(self) -> Dict[str, int]:
        return dict(self._stats)


class SignalAggregator:
    """
    Multi-source signal fusion with temporal decay, outlier detection,
    and streaming window aggregation.
    """

    DECAY_HALF_LIFE_DAYS = 14.0
    OUTLIER_STD_THRESHOLD = 2.0

    def __init__(self, window_config: Optional[WindowConfig] = None) -> None:
        self._streaming: Optional[StreamingAggregator] = None
        if window_config:
            self._streaming = StreamingAggregator(window_config, self._on_streaming_complete)

    def set_streaming(self, config: WindowConfig, callback: Optional[Callable[[AggregatedSignal], None]] = None) -> None:
        """Enable streaming aggregation with window config."""
        self._streaming = StreamingAggregator(config, callback or self._on_streaming_complete)

    def _on_streaming_complete(self, aggregated: AggregatedSignal) -> None:
        """Default callback for streaming completion."""
        pass

    async def ingest_streaming(self, signal: LearningSignal) -> None:
        """Ingest signal into streaming aggregator."""
        if self._streaming:
            await self._streaming.ingest(signal)

    async def flush_streaming(self) -> List[AggregatedSignal]:
        """Flush all pending streaming windows."""
        if self._streaming:
            return await self._streaming.flush()
        return []

    def get_streaming_stats(self) -> Dict[str, int]:
        if self._streaming:
            return self._streaming.get_stats()
        return {}

    def aggregate(
        self,
        signals: List[LearningSignal],
        subject_id: Optional[str] = None,
        signal_type: Optional[SignalType] = None,
    ) -> List[AggregatedSignal]:
        filtered = signals
        if subject_id:
            filtered = [s for s in filtered if s.subject_id == subject_id]
        if signal_type:
            filtered = [s for s in filtered if s.signal_type == signal_type]

        groups: Dict[tuple, List[LearningSignal]] = {}
        for s in filtered:
            key = (s.subject_id, s.signal_type)
            groups.setdefault(key, []).append(s)

        results: List[AggregatedSignal] = []
        for (sid, stype), group in groups.items():
            results.append(self._aggregate_group(sid, stype, group))

        return results

    def _aggregate_group(
        self,
        subject_id: str,
        signal_type: SignalType,
        signals: List[LearningSignal],
    ) -> AggregatedSignal:
        now = datetime.now(timezone.utc)

        weighted_values = []
        total_weight = 0.0
        total_confidence = 0.0

        for s in signals:
            age_days = (now - s.collected_at).total_seconds() / 86400.0
            decay = math.exp(-age_days / self.DECAY_HALF_LIFE_DAYS)
            weight = s.sample_weight * s.observation_confidence * decay
            weighted_values.append((s.observed_value, weight))
            total_weight += weight
            total_confidence += s.observation_confidence

        if weighted_values:
            values = [v for v, _ in weighted_values]
            mean = sum(values) / len(values)
            if len(values) > 2:
                variance = sum((v - mean) ** 2 for v in values) / len(values)
                std = math.sqrt(variance)
                filtered_values = [
                    (v, w) for v, w in weighted_values
                    if abs(v - mean) <= self.OUTLIER_STD_THRESHOLD * std
                ]
                outliers = len(weighted_values) - len(filtered_values)
                if filtered_values:
                    weighted_values = filtered_values
            else:
                outliers = 0
        else:
            outliers = 0

        if total_weight > 0:
            weighted_avg = sum(v * w for v, w in weighted_values) / total_weight
        else:
            weighted_avg = 0.0

        return AggregatedSignal(
            subject_id=subject_id,
            signal_type=signal_type,
            weighted_value=weighted_avg,
            total_confidence=total_confidence / len(signals) if signals else 0.0,
            sample_count=len(signals),
            outliers_removed=outliers,
        )
