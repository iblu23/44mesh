"""runtime/crawler/intelligence/adaptive.py
Adaptive crawler: tunes concurrency and delay based on observed responses.

System 40: Content Extraction Intelligence
"""

from __future__ import annotations

import asyncio
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class CrawlState:
    """Per-domain runtime state for the adaptive crawler."""

    last_request_at: float = 0.0
    current_delay: float = 0.0
    fail_count: int = 0
    success_count: int = 0
    blocked_count: int = 0


@dataclass
class AdaptiveConfig:
    """Tuning knobs for the adaptive crawler."""

    min_delay: float = 0.5
    max_delay: float = 30.0
    base_delay: float = 1.0
    backoff_factor: float = 2.0
    recovery_factor: float = 0.75
    fail_threshold: int = 3
    block_threshold: int = 2
    max_concurrency: int = 5
    min_concurrency: int = 1
    target_success_rate: float = 0.95
    window_size: int = 20


class CrawlStrategy(ABC):
    """Abstract strategy used by AdaptiveCrawler to pick the next action."""

    @abstractmethod
    def should_back_off(self, state: CrawlState, recent_results: List[bool]) -> bool:
        ...

    @abstractmethod
    def next_delay(self, state: CrawlState) -> float:
        ...

    @abstractmethod
    def next_concurrency(self, state: CrawlState, current: int) -> int:
        ...


class StatisticalStrategy(CrawlStrategy):
    """Statistical strategy: tracks a sliding window of success/failure.

    Backs off when the recent success rate drops below the configured
    target, halves concurrency on repeated blocks, and ramps concurrency
    back up after a streak of successes.
    """

    def __init__(self, config: AdaptiveConfig) -> None:
        self.config = config

    def should_back_off(self, state: CrawlState, recent_results: List[bool]) -> bool:
        if not recent_results:
            return False
        window = recent_results[-self.config.window_size :]
        if not window:
            return False
        success_rate = sum(window) / len(window)
        return success_rate < self.config.target_success_rate

    def next_delay(self, state: CrawlState) -> float:
        if state.blocked_count >= self.config.block_threshold:
            return min(self.config.max_delay, max(self.config.base_delay, state.current_delay * self.config.backoff_factor))
        if state.fail_count >= self.config.fail_threshold:
            return min(self.config.max_delay, state.current_delay * self.config.backoff_factor)
        if state.success_count and state.fail_count == 0:
            return max(self.config.min_delay, state.current_delay * self.config.recovery_factor)
        return max(self.config.min_delay, self.config.base_delay)

    def next_concurrency(self, state: CrawlState, current: int) -> int:
        if state.blocked_count >= self.config.block_threshold:
            return max(self.config.min_concurrency, current // 2)
        if state.success_count >= 5 and state.fail_count == 0:
            return min(self.config.max_concurrency, current + 1)
        return current


class EmbeddingStrategy(CrawlStrategy):
    """Embedding-driven strategy — stubbed until Model Intelligence Router (subsystem 26) is wired in."""

    def __init__(self, config: AdaptiveConfig) -> None:
        self.config = config
        self._fallback = StatisticalStrategy(config)

    def should_back_off(self, state: CrawlState, recent_results: List[bool]) -> bool:
        return self._fallback.should_back_off(state, recent_results)

    def next_delay(self, state: CrawlState) -> float:
        return self._fallback.next_delay(state)

    def next_concurrency(self, state: CrawlState, current: int) -> int:
        return self._fallback.next_concurrency(state, current)


class AdaptiveCrawler:
    """Adaptive wrapper around an AsyncWebCrawler.

    Tracks per-host CrawlState, applies a CrawlStrategy to tune delay
    and concurrency, and exposes a single `crawl` method that dispatches
    to the wrapped crawler's arun.
    """

    def __init__(
        self,
        crawler: Any,
        strategy: Optional[CrawlStrategy] = None,
        config: Optional[AdaptiveConfig] = None,
    ) -> None:
        self.crawler = crawler
        self.config = config or AdaptiveConfig()
        self.strategy = strategy or StatisticalStrategy(self.config)
        self._states: Dict[str, CrawlState] = {}
        self._results: Dict[str, List[bool]] = {}
        self._concurrency: Dict[str, int] = {}
        self._locks: Dict[str, asyncio.Lock] = {}

    def _state(self, host: str) -> CrawlState:
        if host not in self._states:
            self._states[host] = CrawlState()
            self._results[host] = []
            self._concurrency[host] = self.config.max_concurrency
            self._locks[host] = asyncio.Lock()
        return self._states[host]

    async def crawl(self, url: str, config: Any = None) -> Any:
        from urllib.parse import urlparse

        host = urlparse(url).netloc
        state = self._state(host)
        lock = self._locks[host]

        async with lock:
            recent = self._results[host]
            if self.strategy.should_back_off(state, recent):
                delay = self.strategy.next_delay(state)
                await asyncio.sleep(delay)
                state.current_delay = delay
            self._concurrency[host] = self.strategy.next_concurrency(state, self._concurrency[host])

        state.last_request_at = time.time()
        try:
            result = await self.crawler.arun(url=url, config=config)
            success = bool(getattr(result, "success", False))
        except Exception:
            success = False
            result = None

        async with lock:
            state.success_count += int(success)
            state.fail_count += int(not success)
            self._results[host].append(success)
            self._results[host] = self._results[host][-self.config.window_size :]
        return result

    def host_state(self, host: str) -> Dict[str, Any]:
        s = self._states.get(host)
        if s is None:
            return {}
        return {
            "host": host,
            "current_delay": s.current_delay,
            "fail_count": s.fail_count,
            "success_count": s.success_count,
            "blocked_count": s.blocked_count,
            "concurrency": self._concurrency.get(host, 0),
            "recent_success_rate": (
                sum(self._results[host]) / len(self._results[host])
                if self._results.get(host)
                else 0.0
            ),
        }
