"""
runtime/event_mesh/batch_processor.py
Batch Event Processing for Subscription Optimization.

Implements Section 3.3 from 31_MESH_OPTIMIZATION_OPPORTUNITIES.md:
- Use batch event processing
- Reduces event processing overhead
- Improves throughput for high-frequency event streams
"""

from __future__ import annotations

import asyncio
import logging
import time
import uuid
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Coroutine, Deque, Dict, List, Optional, Set

from runtime.interfaces import DomainEvent, Result

logger = logging.getLogger(__name__)


# =============================================================================
# Batch Processor Configuration
# =============================================================================

@dataclass(frozen=True)
class BatchProcessorConfig:
    """Configuration for batch event processor."""
    batch_size: int = 50                    # Max events per batch
    flush_interval: float = 0.1             # Max time to wait before flush (seconds)
    max_batch_wait: float = 1.0             # Max time to wait for batch to fill
    enable_batching: bool = True            # Enable/disable batching
    dispatch_concurrency: int = 16          # Max concurrent dispatches
    retry_failed: bool = True               # Retry failed events individually
    max_retries: int = 3                    # Max retry attempts per event
    retry_delay: float = 0.05               # Delay between retries (seconds)


# =============================================================================
# Batch Event
# =============================================================================

@dataclass
class BatchEvent:
    """Event wrapper for batch processing with metadata."""
    event: DomainEvent
    event_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    queued_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    retry_count: int = 0
    priority: int = 0  # Higher = more urgent


# =============================================================================
# Batch Processor Statistics
# =============================================================================

@dataclass
class BatchProcessorStats:
    """Runtime statistics for the batch processor."""
    events_queued: int = 0
    events_processed: int = 0
    events_failed: int = 0
    events_retried: int = 0
    batches_processed: int = 0
    total_batch_time_ms: float = 0.0
    total_dispatch_time_ms: float = 0.0
    last_flush_time: Optional[datetime] = None
    queue_depth: int = 0
    max_queue_depth: int = 0
    
    @property
    def avg_batch_time_ms(self) -> float:
        if self.batches_processed == 0:
            return 0.0
        return self.total_batch_time_ms / self.batches_processed
    
    @property
    def avg_dispatch_time_ms(self) -> float:
        if self.events_processed == 0:
            return 0.0
        return self.total_dispatch_time_ms / self.events_processed
    
    @property
    def throughput_eps(self) -> float:
        """Events per second (based on total batch time)."""
        if self.total_batch_time_ms == 0:
            return 0.0
        return (self.events_processed / self.total_batch_time_ms) * 1000
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "events_queued": self.events_queued,
            "events_processed": self.events_processed,
            "events_failed": self.events_failed,
            "events_retried": self.events_retried,
            "batches_processed": self.batches_processed,
            "avg_batch_time_ms": round(self.avg_batch_time_ms, 2),
            "avg_dispatch_time_ms": round(self.avg_dispatch_time_ms, 2),
            "throughput_eps": round(self.throughput_eps, 2),
            "queue_depth": self.queue_depth,
            "max_queue_depth": self.max_queue_depth,
        }


# =============================================================================
# Batch Event Processor
# =============================================================================

class BatchEventProcessor:
    """
    Batch event processor for high-throughput event dispatch.
    
    Features:
    - Configurable batch size and flush intervals
    - Priority-aware queue (urgent events flush immediately)
    - Concurrent dispatch with semaphore limiting
    - Automatic retry with exponential backoff
    - Comprehensive statistics and monitoring
    - Graceful shutdown with flush
    
    Usage:
        processor = BatchEventProcessor(subscription_registry, config)
        await processor.start()
        
        # Queue events (non-blocking)
        await processor.enqueue(event)
        
        # Or enqueue multiple
        await processor.enqueue_many(events)
        
        await processor.stop()
    """
    
    def __init__(
        self,
        subscription_registry: Any,  # SubscriptionRegistry from subscription.py
        config: Optional[BatchProcessorConfig] = None,
    ) -> None:
        self._registry = subscription_registry
        self._config = config or BatchProcessorConfig()
        self._queue: Deque[BatchEvent] = deque()
        self._lock = asyncio.Lock()
        self._stats = BatchProcessorStats()
        self._running = False
        self._flush_task: Optional[asyncio.Task] = None
        self._dispatch_semaphore = asyncio.Semaphore(self._config.dispatch_concurrency)
        self._shutdown_event = asyncio.Event()
    
    async def start(self) -> None:
        """Start the batch processor."""
        if self._running:
            return
        
        self._running = True
        self._shutdown_event.clear()
        
        if self._config.enable_batching:
            self._flush_task = asyncio.create_task(self._flush_loop())
            logger.info(
                f"BatchEventProcessor started: batch_size={self._config.batch_size}, "
                f"flush_interval={self._config.flush_interval}s"
            )
        else:
            logger.info("BatchEventProcessor started in passthrough mode (batching disabled)")
    
    async def stop(self, flush: bool = True) -> None:
        """Stop the batch processor, optionally flushing remaining events."""
        if not self._running:
            return
        
        self._running = False
        
        if flush and self._queue:
            logger.info(f"Flushing {len(self._queue)} remaining events...")
            await self._flush_batch()
        
        if self._flush_task:
            self._shutdown_event.set()
            try:
                await asyncio.wait_for(self._flush_task, timeout=5.0)
            except asyncio.TimeoutError:
                self._flush_task.cancel()
                logger.warning("Flush task cancelled on shutdown")
        
        logger.info("BatchEventProcessor stopped")
    
    async def enqueue(self, event: DomainEvent, priority: int = 0) -> None:
        """Enqueue a single event for batch processing."""
        batch_event = BatchEvent(event=event, priority=priority)
        
        async with self._lock:
            self._queue.append(batch_event)
            self._stats.events_queued += 1
            self._stats.queue_depth = len(self._queue)
            self._stats.max_queue_depth = max(
                self._stats.max_queue_depth, self._stats.queue_depth
            )
        
        # Urgent events trigger immediate flush
        if priority > 10:
            await self._flush_batch()
    
    async def enqueue_many(self, events: List[DomainEvent], priority: int = 0) -> None:
        """Enqueue multiple events efficiently."""
        if not events:
            return
        
        batch_events = [
            BatchEvent(event=e, priority=priority) for e in events
        ]
        
        async with self._lock:
            self._queue.extend(batch_events)
            self._stats.events_queued += len(batch_events)
            self._stats.queue_depth = len(self._queue)
            self._stats.max_queue_depth = max(
                self._stats.max_queue_depth, self._stats.queue_depth
            )
        
        # Check if we should flush
        if len(self._queue) >= self._config.batch_size:
            await self._flush_batch()
    
    async def _flush_loop(self) -> None:
        """Background task that flushes batches on interval."""
        while self._running and not self._shutdown_event.is_set():
            try:
                # Wait for flush interval or shutdown
                await asyncio.wait_for(
                    self._shutdown_event.wait(),
                    timeout=self._config.flush_interval
                )
                break  # Shutdown requested
            except asyncio.TimeoutError:
                pass  # Normal timeout, continue to flush
            
            # Check if we have events to flush (without lock)
            if self._queue:
                await self._flush_batch()
    
    async def _flush_batch(self) -> Optional[List[BatchEvent]]:
        """Flush current queue as a batch."""
        # Extract batch under lock
        async with self._lock:
            if not self._queue:
                return None
            
            # Take up to batch_size events
            batch: List[BatchEvent] = []
            while self._queue and len(batch) < self._config.batch_size:
                batch.append(self._queue.popleft())
            
            self._stats.queue_depth = len(self._queue)
        
        if not batch:
            return None
        
        # Process batch
        start_time = time.perf_counter()
        await self._dispatch_batch(batch)
        elapsed_ms = (time.perf_counter() - start_time) * 1000
        
        self._stats.batches_processed += 1
        self._stats.total_batch_time_ms += elapsed_ms
        self._stats.last_flush_time = datetime.now(timezone.utc)
        
        return batch
    
    async def _dispatch_batch(self, batch: List[BatchEvent]) -> None:
        """Dispatch a batch of events concurrently."""
        if not batch:
            return
        
        # Group by priority for ordering
        batch.sort(key=lambda e: -e.priority)
        
        # Create dispatch tasks
        tasks = [
            self._dispatch_with_semaphore(batch_event)
            for batch_event in batch
        ]
        
        # Execute with concurrency limit
        dispatch_start = time.perf_counter()
        results = await asyncio.gather(*tasks, return_exceptions=True)
        self._stats.total_dispatch_time_ms += (time.perf_counter() - dispatch_start) * 1000
        
        # Process results
        for i, result in enumerate(results):
            batch_event = batch[i]
            if isinstance(result, Exception):
                await self._handle_dispatch_error(batch_event, result)
            elif hasattr(result, 'is_err') and result.is_err:
                await self._handle_dispatch_error(batch_event, result.error)
            else:
                self._stats.events_processed += 1
    
    async def _dispatch_with_semaphore(self, batch_event: BatchEvent) -> Result[None, Exception]:
        """Dispatch single event with semaphore limiting."""
        async with self._dispatch_semaphore:
            try:
                results = await self._registry.dispatch(batch_event.event)
                # Check if any handler failed
                for r in results:
                    if r.is_err:
                        return r
                return Result.ok(None)
            except Exception as e:
                return Result.err(e)
    
    async def _handle_dispatch_error(self, batch_event: BatchEvent, error: Exception) -> None:
        """Handle dispatch error with retry logic."""
        self._stats.events_failed += 1
        logger.warning(
            f"Event dispatch failed: {batch_event.event.event_type} - {error}"
        )
        
        if self._config.retry_failed and batch_event.retry_count < self._config.max_retries:
            batch_event.retry_count += 1
            self._stats.events_retried += 1
            
            # Exponential backoff
            delay = self._config.retry_delay * (2 ** (batch_event.retry_count - 1))
            await asyncio.sleep(delay)
            
            # Re-queue with incremented retry count
            async with self._lock:
                self._queue.appendleft(batch_event)
                self._stats.queue_depth = len(self._queue)
        else:
            logger.error(
                f"Event failed after {batch_event.retry_count} retries: "
                f"{batch_event.event.event_type}"
            )
    
    def get_stats(self) -> BatchProcessorStats:
        """Get current processor statistics."""
        return self._stats
    
    def get_stats_dict(self) -> Dict[str, Any]:
        """Get statistics as dictionary."""
        return self._stats.to_dict()
    
    @property
    def is_running(self) -> bool:
        return self._running
    
    @property
    def queue_depth(self) -> int:
        return len(self._queue)


# =============================================================================
# Priority Batch Processor (with priority queue)
# =============================================================================

class PriorityBatchEventProcessor(BatchEventProcessor):
    """
    Batch processor with priority-based queue ordering.
    
    Uses a priority queue internally but maintains FIFO order within same priority.
    """
    
    def __init__(
        self,
        subscription_registry: Any,
        config: Optional[BatchProcessorConfig] = None,
    ) -> None:
        super().__init__(subscription_registry, config)
        self._priority_queue: Dict[int, Deque[BatchEvent]] = {}
        self._priority_lock = asyncio.Lock()
    
    async def enqueue(self, event: DomainEvent, priority: int = 0) -> None:
        """Enqueue with priority support."""
        batch_event = BatchEvent(event=event, priority=priority)
        
        async with self._priority_lock:
            if priority not in self._priority_queue:
                self._priority_queue[priority] = deque()
            self._priority_queue[priority].append(batch_event)
            self._stats.events_queued += 1
            total_depth = sum(len(q) for q in self._priority_queue.values())
            self._stats.queue_depth = total_depth
            self._stats.max_queue_depth = max(
                self._stats.max_queue_depth, total_depth
            )
        
        # High priority triggers immediate flush
        if priority > 10:
            await self._flush_batch()
    
    async def enqueue_many(self, events: List[DomainEvent], priority: int = 0) -> None:
        """Enqueue multiple events with priority."""
        if not events:
            return
        
        async with self._priority_lock:
            if priority not in self._priority_queue:
                self._priority_queue[priority] = deque()
            self._priority_queue[priority].extend(
                BatchEvent(event=e, priority=priority) for e in events
            )
            self._stats.events_queued += len(events)
            total_depth = sum(len(q) for q in self._priority_queue.values())
            self._stats.queue_depth = total_depth
            self._stats.max_queue_depth = max(
                self._stats.max_queue_depth, total_depth
            )
        
        if priority > 10 or total_depth >= self._config.batch_size:
            await self._flush_batch()
    
    async def _flush_batch(self) -> Optional[List[BatchEvent]]:
        """Flush highest priority batch first."""
        async with self._priority_lock:
            if not self._priority_queue:
                return None
            
            # Find highest priority with events
            priorities = sorted(self._priority_queue.keys(), reverse=True)
            batch: List[BatchEvent] = []
            
            for priority in priorities:
                queue = self._priority_queue[priority]
                while queue and len(batch) < self._config.batch_size:
                    batch.append(queue.popleft())
                
                if not queue:
                    del self._priority_queue[priority]
                
                if len(batch) >= self._config.batch_size:
                    break
            
            self._stats.queue_depth = sum(len(q) for q in self._priority_queue.values())
        
        if not batch:
            return None
        
        # Process batch
        start_time = time.perf_counter()
        await self._dispatch_batch(batch)
        elapsed_ms = (time.perf_counter() - start_time) * 1000
        
        self._stats.batches_processed += 1
        self._stats.total_batch_time_ms += elapsed_ms
        self._stats.last_flush_time = datetime.now(timezone.utc)
        
        return batch


# =============================================================================
# Convenience Factory
# =============================================================================

def create_batch_processor(
    subscription_registry: Any,
    batch_size: int = 50,
    flush_interval: float = 0.1,
    enable_priority: bool = False,
    **kwargs,
) -> BatchEventProcessor:
    """Factory function to create configured batch processor."""
    config = BatchProcessorConfig(
        batch_size=batch_size,
        flush_interval=flush_interval,
        **kwargs,
    )
    
    if enable_priority:
        return PriorityBatchEventProcessor(subscription_registry, config)
    return BatchEventProcessor(subscription_registry, config)