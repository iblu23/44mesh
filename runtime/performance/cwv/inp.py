"""
runtime/performance/cwv/inp.py
Interaction to Next Paint (INP) analyzer with long-task detection.

System 10: Core Web Vitals Optimizer

INP measures responsiveness — the latency of all click, tap, and keyboard
interactions throughout a page's lifetime. A low INP means the page is
consistently responsive.

- Good: < 200ms
- Needs improvement: 200ms - 500ms
- Poor: > 500ms

Long tasks (>50ms) block the main thread and are the primary cause of poor INP.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from runtime.interfaces import Result


@dataclass
class LongTask:
    """A long task detected via PerformanceObserver."""

    start_time: float
    duration: float
    name: str
    attribution: List[Dict[str, Any]] = field(default_factory=list)
    # Attribution entries: { "name": "script", "entryType": "script", "startTime": ..., "duration": ... }


@dataclass
class InteractionEvent:
    """A user interaction that contributes to INP."""

    interaction_id: int
    type: str  # click, keydown, pointerdown, etc.
    start_time: float
    processing_start: float
    processing_end: float
    presentation_delay: float
    duration: float  # Total interaction duration
    target_element: str
    long_tasks_during: List[LongTask] = field(default_factory=list)


@dataclass
class INPResult:
    """Interaction to Next Paint measurement."""

    inp_ms: float
    worst_interaction: Optional[InteractionEvent]
    interactions_analyzed: int
    long_tasks_count: int
    is_optimized: bool
    score: str  # good, needs-improvement, poor
    recommendations: List[str]
    long_tasks: List[LongTask] = field(default_factory=list)


class INPAnalyzer:
    """
    Interaction to Next Paint (INP) analyzer with long-task detection.

    INP measures the latency of all qualifying interactions (click, tap, keypress)
    and reports the 98th percentile (or worst interaction for < 50 interactions).

    Long tasks (>50ms) are the primary cause of high INP. This analyzer:
    1. Identifies long tasks from PerformanceObserver data
    2. Attributes INP to specific interactions
    3. Recommends yield-to-main strategies
    """

    THRESHOLDS = {
        "good": 200,
        "needs_improvement": 500,
    }

    LONG_TASK_THRESHOLD_MS = 50

    def analyze(
        self,
        inp_data: Dict[str, Any],
        long_tasks: Optional[List[Dict[str, Any]]] = None,
        interactions: Optional[List[Dict[str, Any]]] = None,
    ) -> Result[INPResult, Exception]:
        """
        Analyze INP from PerformanceObserver data.

        Args:
            inp_data: Raw INP metrics (inp_ms, interaction_count, etc.)
            long_tasks: List of long task entries from PerformanceObserver
            interactions: List of interaction entries from PerformanceEventTiming
        """
        try:
            inp_ms = inp_data.get("inp_ms", 0)
            interaction_count = inp_data.get("interaction_count", 0)

            # Parse long tasks
            parsed_long_tasks = self._parse_long_tasks(long_tasks or [])

            # Parse interactions
            parsed_interactions = self._parse_interactions(interactions or [], parsed_long_tasks)

            # Determine worst interaction (for INP calculation)
            worst_interaction = self._find_worst_interaction(parsed_interactions)

            # Determine score
            if inp_ms < self.THRESHOLDS["good"]:
                score = "good"
            elif inp_ms < self.THRESHOLDS["needs_improvement"]:
                score = "needs-improvement"
            else:
                score = "poor"

            # Generate recommendations
            recommendations = self._generate_recommendations(
                inp_ms, parsed_interactions, parsed_long_tasks, score
            )

            return Result.ok(
                INPResult(
                    inp_ms=inp_ms,
                    worst_interaction=worst_interaction,
                    interactions_analyzed=len(parsed_interactions),
                    long_tasks_count=len(parsed_long_tasks),
                    is_optimized=score == "good",
                    score=score,
                    recommendations=recommendations,
                    long_tasks=parsed_long_tasks,
                )
            )

        except Exception as e:
            return Result.err(e)

    def _parse_long_tasks(self, raw_tasks: List[Dict[str, Any]]) -> List[LongTask]:
        """Parse raw long task entries into structured LongTask objects."""
        long_tasks = []
        for task in raw_tasks:
            duration = task.get("duration", 0)
            if duration >= self.LONG_TASK_THRESHOLD_MS:
                long_tasks.append(
                    LongTask(
                        start_time=task.get("startTime", 0),
                        duration=duration,
                        name=task.get("name", "unknown"),
                        attribution=task.get("attribution", []),
                    )
                )
        return long_tasks

    def _parse_interactions(
        self, raw_interactions: List[Dict[str, Any]], long_tasks: List[LongTask]
    ) -> List[InteractionEvent]:
        """Parse raw interaction entries and associate long tasks."""
        interactions = []
        for interaction in raw_interactions:
            start_time = interaction.get("startTime", 0)
            processing_start = interaction.get("processingStart", 0)
            processing_end = interaction.get("processingEnd", 0)
            duration = interaction.get("duration", 0)
            presentation_delay = duration - (processing_end - processing_start)

            # Find long tasks that occurred during this interaction
            interaction_long_tasks = [
                lt
                for lt in long_tasks
                if lt.start_time >= start_time and lt.start_time + lt.duration <= start_time + duration
            ]

            interactions.append(
                InteractionEvent(
                    interaction_id=interaction.get("interactionId", 0),
                    type=interaction.get("name", "unknown"),
                    start_time=start_time,
                    processing_start=processing_start,
                    processing_end=processing_end,
                    presentation_delay=presentation_delay,
                    duration=duration,
                    target_element=interaction.get("target", "unknown"),
                    long_tasks_during=interaction_long_tasks,
                )
            )
        return interactions

    def _find_worst_interaction(self, interactions: List[InteractionEvent]) -> Optional[InteractionEvent]:
        """Find the interaction with the highest latency (worst INP contributor)."""
        if not interactions:
            return None
        return max(interactions, key=lambda i: i.duration)

    def _generate_recommendations(
        self,
        inp_ms: float,
        interactions: List[InteractionEvent],
        long_tasks: List[LongTask],
        score: str,
    ) -> List[str]:
        """Generate INP optimization recommendations."""
        recommendations = []

        if score == "poor":
            recommendations.append(
                f"Critical: INP {inp_ms:.0f}ms > 500ms. Main thread blocked by long tasks."
            )
        elif score == "needs-improvement":
            recommendations.append(
                f"INP needs improvement ({inp_ms:.0f}ms). Reduce main thread work."
            )

        # Long task analysis
        if long_tasks:
            total_long_task_time = sum(lt.duration for lt in long_tasks)
            recommendations.append(
                f"Found {len(long_tasks)} long tasks (>50ms) totaling {total_long_task_time:.0f}ms blocking time."
            )

            # Categorize long tasks by attribution
            script_tasks = [lt for lt in long_tasks if any(a.get("entryType") == "script" for a in lt.attribution)]
            if script_tasks:
                recommendations.append(
                    f"{len(script_tasks)} long tasks attributed to scripts. Consider code splitting, "
                    "removing unused JavaScript, or using web workers."
                )

            layout_tasks = [lt for lt in long_tasks if "layout" in lt.name.lower() or "reflow" in lt.name.lower()]
            if layout_tasks:
                recommendations.append(
                    f"{len(layout_tasks)} layout/reflow long tasks. Minimize forced synchronous layouts."
                )

        # Interaction-specific recommendations
        for interaction in interactions:
            if interaction.duration > self.THRESHOLDS["needs_improvement"]:
                recommendations.append(
                    f"Interaction '{interaction.type}' on '{interaction.target_element}' took "
                    f"{interaction.duration:.0f}ms. Consider yielding to main thread."
                )

        # Yield-to-main strategies
        if long_tasks:
            recommendations.extend([
                "Implement yieldToMain() using scheduler.yield() or setTimeout(0) for long-running work.",
                "Break up large JavaScript tasks into smaller chunks using requestIdleCallback or scheduler.postTask().",
                "Use web workers for heavy computation that doesn't require DOM access.",
                "Defer non-critical third-party scripts with async/defer.",
            ])

        # Remove duplicates while preserving order
        seen = set()
        unique_recommendations = []
        for rec in recommendations:
            if rec not in seen:
                seen.add(rec)
                unique_recommendations.append(rec)

        return unique_recommendations

    def estimate_inp_from_long_tasks(
        self,
        long_tasks: List[Dict[str, Any]],
        interaction_latency_estimate: float = 50,
    ) -> Result[float, Exception]:
        """
        Estimate INP from long task data when direct INP measurement unavailable.

        INP ≈ max(interaction_latency + long_task_blocking_time)
        """
        try:
            parsed = self._parse_long_tasks(long_tasks)
            max_blocking = 0
            for task in parsed:
                # Each long task can block one interaction
                blocking = task.duration
                if blocking > max_blocking:
                    max_blocking = blocking

            estimated_inp = interaction_latency_estimate + max_blocking
            return Result.ok(estimated_inp)

        except Exception as e:
            return Result.err(e)


def create_long_task_observer() -> str:
    """
    Generate JavaScript code for a PerformanceObserver that captures long tasks.

    Usage:
        const observerScript = create_long_task_observer();
        // Inject into page via script tag or evaluate in browser context
    """
    return """
(() => {
    const longTasks = [];
    const interactions = [];

    // Long Task Observer
    if ('PerformanceObserver' in window) {
        try {
            const longTaskObserver = new PerformanceObserver((list) => {
                for (const entry of list.getEntries()) {
                    longTasks.push({
                        name: entry.name,
                        entryType: entry.entryType,
                        startTime: entry.startTime,
                        duration: entry.duration,
                        attribution: entry.attribution ? Array.from(entry.attribution).map(a => ({
                            name: a.name,
                            entryType: a.entryType,
                            startTime: a.startTime,
                            duration: a.duration
                        })) : []
                    });
                }
            });
            longTaskObserver.observe({ type: 'longtask', buffered: true });
        } catch (e) {
            console.warn('Long Task Observer not supported:', e);
        }

        // Event Timing Observer (for INP)
        try {
            const eventObserver = new PerformanceObserver((list) => {
                for (const entry of list.getEntries()) {
                    interactions.push({
                        name: entry.name,
                        entryType: entry.entryType,
                        startTime: entry.startTime,
                        duration: entry.duration,
                        processingStart: entry.processingStart,
                        processingEnd: entry.processingEnd,
                        interactionId: entry.interactionId,
                        target: entry.target ? entry.target.tagName + (entry.target.id ? '#' + entry.target.id : '') : 'unknown'
                    });
                }
            });
            eventObserver.observe({ type: 'event', buffered: true, durationThreshold: 0 });
        } catch (e) {
            console.warn('Event Timing Observer not supported:', e);
        }
    }

    // Export for retrieval
    window.__ALIEN_PERF_DATA__ = {
        getLongTasks: () => longTasks,
        getInteractions: () => interactions,
        getINP: () => {
            // Calculate INP as 98th percentile of interaction durations
            const durations = interactions.map(i => i.duration).sort((a, b) => a - b);
            if (durations.length === 0) return 0;
            const idx = Math.ceil(durations.length * 0.98) - 1;
            return durations[Math.max(0, idx)];
        }
    };
})();
"""


__all__ = ["INPAnalyzer", "INPResult", "LongTask", "InteractionEvent", "create_long_task_observer"]