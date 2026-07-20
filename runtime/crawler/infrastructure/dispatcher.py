"""runtime/crawler/infrastructure/dispatcher.py
Crawl dispatchers: semaphore-based and memory-adaptive.

System 38: Web Crawl Engine
"""

from __future__ import annotations

import asyncio
import os
import random
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Union
from urllib.parse import urlparse


@dataclass
class DomainState:
    last_request_at: float = 0.0
    current_delay: float = 0.0
    fail_count: int = 0


@dataclass
class CrawlerTaskResult:
    task_id: str
    url: str
    result: Any
    memory_usage: float = 0.0
    peak_memory: float = 0.0
    start_time: float = 0.0
    end_time: float = 0.0
    error_message: str = ""
    retry_count: int = 0
    wait_time: float = 0.0

    @property
    def success(self) -> bool:
        return bool(getattr(self.result, "success", False)) and not self.error_message


class RateLimiter:
    """Per-domain rate limiter with exponential backoff on rate-limit codes."""

    def __init__(
        self,
        base_delay: tuple[float, float] = (1.0, 3.0),
        max_delay: float = 60.0,
        max_retries: int = 3,
        rate_limit_codes: Optional[List[int]] = None,
    ) -> None:
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.max_retries = max_retries
        self.rate_limit_codes = rate_limit_codes or [429, 503]
        self.domains: Dict[str, DomainState] = {}

    def get_domain(self, url: str) -> str:
        return urlparse(url).netloc

    async def wait_if_needed(self, url: str) -> None:
        domain = self.get_domain(url)
        state = self.domains.setdefault(domain, DomainState())
        now = time.time()
        if state.last_request_at:
            wait = max(0.0, state.current_delay - (now - state.last_request_at))
            if wait > 0:
                await asyncio.sleep(wait)
        if state.current_delay == 0:
            state.current_delay = random.uniform(*self.base_delay)
        state.last_request_at = time.time()

    def update_delay(self, url: str, status_code: int) -> bool:
        domain = self.get_domain(url)
        state = self.domains.setdefault(domain, DomainState())
        if status_code in self.rate_limit_codes:
            state.fail_count += 1
            if state.fail_count > self.max_retries:
                return False
            state.current_delay = min(
                state.current_delay * 2 * random.uniform(0.75, 1.25),
                self.max_delay,
            )
        else:
            state.current_delay = max(
                random.uniform(*self.base_delay),
                state.current_delay * 0.75,
            )
            state.fail_count = 0
        return True


class BaseDispatcher(ABC):
    """Abstract dispatcher: routes URLs through a rate limiter to a crawler."""

    def __init__(
        self,
        rate_limiter: Optional[RateLimiter] = None,
        max_concurrent: int = 10,
    ) -> None:
        self.crawler: Any = None
        self.rate_limiter = rate_limiter or RateLimiter()
        self.max_concurrent = max(1, max_concurrent)
        self.concurrent_sessions = 0

    def attach(self, crawler: Any) -> None:
        self.crawler = crawler

    def select_config(
        self,
        url: str,
        configs: Union[Any, List[Any]],
    ) -> Optional[Any]:
        if isinstance(configs, list):
            for cfg in configs:
                if hasattr(cfg, "is_match") and cfg.is_match(url):
                    return cfg
            return None
        return configs

    @abstractmethod
    async def crawl_url(
        self,
        url: str,
        config: Any,
        task_id: str,
    ) -> CrawlerTaskResult:
        ...

    @abstractmethod
    async def run_urls(
        self,
        urls: List[str],
        config: Union[Any, List[Any]],
    ) -> List[CrawlerTaskResult]:
        ...


class SemaphoreDispatcher(BaseDispatcher):
    """Bounded-concurrency dispatcher using an asyncio.Semaphore."""

    async def crawl_url(
        self,
        url: str,
        config: Any,
        task_id: str,
    ) -> CrawlerTaskResult:
        if self.crawler is None:
            return CrawlerTaskResult(task_id=task_id, url=url, result=None, error_message="no_crawler")
        await self.rate_limiter.wait_if_needed(url)
        start = time.time()
        try:
            result = await self.crawler.arun(url=url, config=config)
            err = ""
        except Exception as exc:
            result = None
            err = str(exc)
        end = time.time()
        status = getattr(result, "status_code", None) if result else None
        if status is not None:
            self.rate_limiter.update_delay(url, status)
        return CrawlerTaskResult(
            task_id=task_id,
            url=url,
            result=result,
            start_time=start,
            end_time=end,
            error_message=err,
        )

    async def run_urls(
        self,
        urls: List[str],
        config: Union[Any, List[Any]],
    ) -> List[CrawlerTaskResult]:
        if self.crawler is None:
            return []
        sem = asyncio.Semaphore(self.max_concurrent)

        async def _one(idx: int, url: str) -> CrawlerTaskResult:
            cfg = self.select_config(url, config)
            if cfg is None:
                return CrawlerTaskResult(task_id=f"task_{idx}", url=url, result=None, error_message="no_config_match")
            async with sem:
                return await self.crawl_url(url, cfg, task_id=f"task_{idx}")

        return await asyncio.gather(*[_one(i, u) for i, u in enumerate(urls)])


class MemoryAdaptiveDispatcher(SemaphoreDispatcher):
    """Adaptive dispatcher that scales concurrency by available memory.

    Checks psutil.VirtualMemory.percent (lazy import); if memory pressure
    exceeds `memory_threshold_percent`, the semaphore shrinks. If a
    graceful shutdown signal is set, no new tasks are admitted.
    """

    def __init__(
        self,
        rate_limiter: Optional[RateLimiter] = None,
        max_concurrent: int = 10,
        memory_threshold_percent: float = 80.0,
        min_concurrent: int = 1,
        check_interval: float = 5.0,
    ) -> None:
        super().__init__(rate_limiter=rate_limiter, max_concurrent=max_concurrent)
        self.memory_threshold_percent = memory_threshold_percent
        self.min_concurrent = min_concurrent
        self.check_interval = check_interval
        self._last_check: float = 0.0
        self._current_concurrent = self.max_concurrent
        self._shutdown = False

    def _current_memory_percent(self) -> float:
        try:
            import psutil
            return psutil.virtual_memory().percent
        except Exception:
            return 0.0

    def _adjust_concurrency(self) -> None:
        if time.time() - self._last_check < self.check_interval:
            return
        self._last_check = time.time()
        pct = self._current_memory_percent()
        if pct >= self.memory_threshold_percent:
            self._current_concurrent = max(self.min_concurrent, self._current_concurrent // 2)
        elif pct < self.memory_threshold_percent - 20 and self._current_concurrent < self.max_concurrent:
            self._current_concurrent = min(self.max_concurrent, self._current_concurrent + 1)

    async def run_urls(
        self,
        urls: List[str],
        config: Union[Any, List[Any]],
    ) -> List[CrawlerTaskResult]:
        if self.crawler is None or self._shutdown:
            return []

        async def _one(idx: int, url: str) -> CrawlerTaskResult:
            cfg = self.select_config(url, config)
            if cfg is None:
                return CrawlerTaskResult(task_id=f"task_{idx}", url=url, result=None, error_message="no_config_match")
            while self._shutdown:
                await asyncio.sleep(0.1)
            self._adjust_concurrency()
            sem = asyncio.Semaphore(self._current_concurrent)
            async with sem:
                return await self.crawl_url(url, cfg, task_id=f"task_{idx}")

        return await asyncio.gather(*[_one(i, u) for i, u in enumerate(urls)])

    def request_shutdown(self) -> None:
        self._shutdown = True
