"""
runtime/memory/compaction_trigger.py
Budget-triggered compaction with access pattern awareness.

Optimization from OPTIMIZATION_AUDIT_REPORT.md:
- Compaction: Scheduled -> Triggered by budget pressure + access patterns
- Integrates with ContextBudgetTracker and working memory access patterns
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from enum import Enum
from typing import Any, Dict, List, Optional, Set

from runtime.interfaces import Result
from runtime.memory.budget_tracker import ContextBudgetTracker
from runtime.memory.compaction import CompactionManager, CompactionResult, CompactionSettings
from runtime.memory.working import WorkingMemory


class CompactionTriggerType(str, Enum):
    """Types of compaction triggers."""
    BUDGET_PRESSURE = "budget_pressure"
    ACCESS_PATTERN = "access_pattern"
    SCHEDULED = "scheduled"
    MANUAL = "manual"
    HARD_LIMIT = "hard_limit"


@dataclass
class CompactionTrigger:
    """Represents a compaction trigger event."""
    trigger_type: CompactionTriggerType
    reason: str
    timestamp: datetime
    budget_utilization: float
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class AccessPattern:
    """Tracks access patterns for compaction decisions."""
    key: str
    access_count: int = 0
    last_accessed: Optional[datetime] = None
    first_accessed: Optional[datetime] = None
    total_tokens: int = 0
    agent_ids: Set[str] = field(default_factory=set)
    correlation_ids: Set[str] = field(default_factory=set)
    
    def record_access(self, agent_id: Optional[str] = None, correlation_id: Optional[str] = None) -> None:
        self.access_count += 1
        self.last_accessed = datetime.now(timezone.utc)
        if self.first_accessed is None:
            self.first_accessed = self.last_accessed
        if agent_id:
            self.agent_ids.add(agent_id)
        if correlation_id:
            self.correlation_ids.add(correlation_id)
    
    def get_age_seconds(self) -> float:
        if self.first_accessed is None:
            return 0.0
        return (datetime.now(timezone.utc) - self.first_accessed).total_seconds()
    
    def get_idle_seconds(self) -> float:
        if self.last_accessed is None:
            return 0.0
        return (datetime.now(timezone.utc) - self.last_accessed).total_seconds()
    
    def get_access_frequency(self) -> float:
        age = self.get_age_seconds()
        if age <= 0:
            return 0.0
        return self.access_count / (age / 60.0)  # accesses per minute


@dataclass
class CompactionConfig:
    """Configuration for budget-triggered compaction."""
    # Budget pressure thresholds
    soft_trigger_utilization: float = 0.625   # 62.5% - start incremental compaction
    hard_trigger_utilization: float = 0.875   # 87.5% - force full compaction
    critical_trigger_utilization: float = 0.95  # 95% - emergency compaction
    
    # Access pattern thresholds
    min_idle_seconds_for_compaction: int = 300      # 5 min idle before eligible
    min_access_frequency_for_protection: float = 0.1  # < 0.1/min = cold
    max_access_frequency_for_compaction: float = 1.0  # > 1/min = hot (protect)
    
    # Compaction behavior
    max_incremental_compact_per_trigger: int = 3
    incremental_cooldown_seconds: int = 30
    full_compaction_cooldown_seconds: int = 300
    
    # Access pattern tracking
    track_access_patterns: bool = True
    max_tracked_patterns: int = 10000
    pattern_ttl_seconds: int = 3600  # 1 hour
    
    # Budget integration
    check_interval_seconds: float = 5.0


DEFAULT_COMPACTION_CONFIG = CompactionConfig()


class AccessPatternTracker:
    """Tracks access patterns for compaction prioritization."""
    
    def __init__(self, config: CompactionConfig) -> None:
        self._config = config
        self._patterns: Dict[str, AccessPattern] = {}
        self._lock = threading.RLock()
    
    def record_access(
        self, 
        key: str, 
        agent_id: Optional[str] = None, 
        correlation_id: Optional[str] = None,
        token_cost: int = 0
    ) -> None:
        if not self._config.track_access_patterns:
            return
        
        with self._lock:
            if key not in self._patterns:
                # Evict old patterns if at capacity
                if len(self._patterns) >= self._config.max_tracked_patterns:
                    self._evict_oldest_pattern()
                
                self._patterns[key] = AccessPattern(key=key)
            
            pattern = self._patterns[key]
            pattern.record_access(agent_id, correlation_id)
            pattern.total_tokens += token_cost
    
    def _evict_oldest_pattern(self) -> None:
        """Evict the oldest/least accessed pattern."""
        if not self._patterns:
            return
        
        now = datetime.now(timezone.utc)
        oldest_key = min(
            self._patterns.keys(),
            key=lambda k: self._patterns[k].last_accessed or now
        )
        del self._patterns[oldest_key]
    
    def get_compaction_candidates(
        self, 
        min_idle_seconds: Optional[int] = None,
        max_access_frequency: Optional[float] = None,
        limit: int = 100
    ) -> List[str]:
        """Get keys eligible for compaction (cold, idle items)."""
        min_idle = min_idle_seconds or self._config.min_idle_seconds_for_compaction
        max_freq = max_access_frequency or self._config.max_access_frequency_for_compaction
        
        with self._lock:
            candidates = []
            now = datetime.now(timezone.utc)
            
            for key, pattern in self._patterns.items():
                # Skip hot items
                if pattern.get_access_frequency() > max_freq:
                    continue
                
                # Check idle time
                if pattern.get_idle_seconds() < min_idle:
                    continue
                
                candidates.append((key, pattern.get_idle_seconds()))
            
            # Sort by idle time (oldest first)
            candidates.sort(key=lambda x: x[1], reverse=True)
            return [k for k, _ in candidates[:limit]]
    
    def get_hot_keys(
        self, 
        min_access_frequency: Optional[float] = None,
        limit: int = 50
    ) -> List[str]:
        """Get frequently accessed keys that should be protected from compaction."""
        min_freq = min_access_frequency or self._config.min_access_frequency_for_protection
        
        with self._lock:
            hot = [
                (key, pattern.get_access_frequency())
                for key, pattern in self._patterns.items()
                if pattern.get_access_frequency() >= min_freq
            ]
            hot.sort(key=lambda x: x[1], reverse=True)
            return [k for k, _ in hot[:limit]]
    
    def cleanup_expired(self) -> int:
        """Remove expired access patterns."""
        if not self._config.track_access_patterns:
            return 0
        
        with self._lock:
            now = datetime.now(timezone.utc)
            expired = [
                key for key, pattern in self._patterns.items()
                if pattern.last_accessed 
                and (now - pattern.last_accessed).total_seconds() > self._config.pattern_ttl_seconds
            ]
            for key in expired:
                del self._patterns[key]
            return len(expired)
    
    def get_stats(self) -> Dict[str, Any]:
        with self._lock:
            total_accesses = sum(p.access_count for p in self._patterns.values())
            hot_count = len(self.get_hot_keys())
            cold_count = len(self.get_compaction_candidates())
            
            return {
                "total_tracked": len(self._patterns),
                "total_accesses": total_accesses,
                "hot_keys": hot_count,
                "cold_candidates": cold_count,
                "avg_access_frequency": total_accesses / max(1, len(self._patterns)),
            }


class BudgetCompactionTrigger:
    """
    Monitors budget utilization and access patterns to trigger compaction.
    
    Integrates with:
    - ContextBudgetTracker for budget pressure detection
    - WorkingMemory for access pattern tracking
    - CompactionManager for actual compaction execution
    """
    
    def __init__(
        self,
        budget_tracker: ContextBudgetTracker,
        working_memory: WorkingMemory,
        compaction_manager: CompactionManager,
        config: Optional[CompactionConfig] = None,
    ) -> None:
        self._budget_tracker = budget_tracker
        self._working_memory = working_memory
        self._compaction_manager = compaction_manager
        self._config = config or DEFAULT_COMPACTION_CONFIG
        
        self._access_tracker = AccessPatternTracker(self._config)
        self._lock = threading.RLock()
        
        # State
        self._running = False
        self._monitor_thread: Optional[threading.Thread] = None
        self._last_incremental_compact = 0.0
        self._last_full_compact = 0.0
        self._trigger_history: List[CompactionTrigger] = []
        self._max_trigger_history = 100
    
    def start_monitoring(self) -> None:
        """Start background monitoring thread."""
        if self._running:
            return
        
        self._running = True
        self._monitor_thread = threading.Thread(
            target=self._monitor_loop,
            daemon=True,
            name="BudgetCompactionMonitor"
        )
        self._monitor_thread.start()
    
    def stop_monitoring(self) -> None:
        """Stop background monitoring."""
        self._running = False
        if self._monitor_thread:
            self._monitor_thread.join(timeout=5.0)
            self._monitor_thread = None
    
    def _monitor_loop(self) -> None:
        """Background monitoring loop."""
        while self._running:
            try:
                self._check_and_trigger()
                self._access_tracker.cleanup_expired()
            except Exception as e:
                # Log but don't crash monitor
                import logging
                logging.getLogger(__name__).error(f"Compaction monitor error: {e}")
            
            time.sleep(self._config.check_interval_seconds)
    
    def _check_and_trigger(self) -> None:
        """Check budget and trigger compaction if needed."""
        utilization = self._budget_tracker.get_total_utilization()
        now = time.monotonic()
        
        # Critical trigger - emergency compaction
        if utilization >= self._config.critical_trigger_utilization:
            self._trigger_compaction(
                CompactionTriggerType.HARD_LIMIT,
                f"Critical budget utilization: {utilization:.1%}",
                utilization,
                force_full=True,
            )
            return
        
        # Hard trigger - full compaction
        if utilization >= self._config.hard_trigger_utilization:
            if now - self._last_full_compact >= self._config.full_compaction_cooldown_seconds:
                self._trigger_compaction(
                    CompactionTriggerType.BUDGET_PRESSURE,
                    f"High budget utilization: {utilization:.1%}",
                    utilization,
                    force_full=True,
                )
            return
        
        # Soft trigger - incremental compaction
        if utilization >= self._config.soft_trigger_utilization:
            if now - self._last_incremental_compact >= self._config.incremental_cooldown_seconds:
                self._trigger_compaction(
                    CompactionTriggerType.BUDGET_PRESSURE,
                    f"Budget pressure detected: {utilization:.1%}",
                    utilization,
                    force_full=False,
                )
    
    def _trigger_compaction(
        self,
        trigger_type: CompactionTriggerType,
        reason: str,
        utilization: float,
        force_full: bool = False,
    ) -> Optional[CompactionResult]:
        """Execute compaction based on trigger type."""
        # Get working memory entries for compaction
        entries = self._working_memory.get_all()
        
        if not entries:
            return None
        
        # Convert to messages format for compaction manager
        messages = []
        for key, entry in entries.items():
            # Skip protected hot keys
            if not force_full and key in self._access_tracker.get_hot_keys():
                continue
            
            messages.append({
                "role": "system" if entry.agent_id else "user",
                "content": str(entry.value),
                "timestamp": entry.created_at.isoformat(),
                "details": {
                    "key": key,
                    "agent_id": entry.agent_id,
                    "correlation_id": entry.correlation_id,
                },
            })
        
        if not messages:
            return None
        
        # Record trigger
        trigger = CompactionTrigger(
            trigger_type=trigger_type,
            reason=reason,
            timestamp=datetime.now(timezone.utc),
            budget_utilization=utilization,
            metadata={
                "message_count": len(messages),
                "force_full": force_full,
            }
        )
        self._record_trigger(trigger)
        
        # Execute compaction
        if force_full:
            self._last_full_compact = time.monotonic()
            result = self._compaction_manager.compact(
                messages=messages,
                keep_recent=3,
            )
        else:
            self._last_incremental_compact = time.monotonic()
            # Incremental: compact oldest uncompacted entries
            result = self._compaction_manager.compact_incremental(
                messages=messages,
                keep_recent=3,
            )
        
        # Record access patterns for compacted items
        if result.is_ok:
            for msg in messages[:-3]:  # Compacted items
                key = msg.get("details", {}).get("key", "")
                if key:
                    self._access_tracker.record_access(key)
        
        return result.unwrap() if result.is_ok else None
    
    def _record_trigger(self, trigger: CompactionTrigger) -> None:
        with self._lock:
            self._trigger_history.append(trigger)
            if len(self._trigger_history) > self._max_trigger_history:
                self._trigger_history.pop(0)
    
    def record_access(
        self, 
        key: str, 
        agent_id: Optional[str] = None, 
        correlation_id: Optional[str] = None,
        token_cost: int = 0
    ) -> None:
        """Record a memory access for pattern tracking."""
        self._access_tracker.record_access(key, agent_id, correlation_id, token_cost)
    
    def force_compaction(self, reason: str = "Manual trigger") -> Optional[CompactionResult]:
        """Manually trigger full compaction."""
        utilization = self._budget_tracker.get_total_utilization()
        return self._trigger_compaction(
            CompactionTriggerType.MANUAL,
            reason,
            utilization,
            force_full=True,
        )
    
    def get_compaction_candidates(self, limit: int = 50) -> List[str]:
        """Get keys eligible for compaction based on access patterns."""
        return self._access_tracker.get_compaction_candidates(limit=limit)
    
    def get_protected_keys(self, limit: int = 50) -> List[str]:
        """Get hot keys that should be protected from compaction."""
        return self._access_tracker.get_hot_keys(limit=limit)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get trigger statistics."""
        with self._lock:
            recent_triggers = [
                {
                    "type": t.trigger_type.value,
                    "reason": t.reason,
                    "timestamp": t.timestamp.isoformat(),
                    "utilization": t.budget_utilization,
                }
                for t in self._trigger_history[-10:]
            ]
            
            return {
                "monitoring": self._running,
                "budget_utilization": self._budget_tracker.get_total_utilization(),
                "access_patterns": self._access_tracker.get_stats(),
                "recent_triggers": recent_triggers,
                "last_incremental_compact": self._last_incremental_compact,
                "last_full_compact": self._last_full_compact,
                "config": {
                    "soft_trigger": self._config.soft_trigger_utilization,
                    "hard_trigger": self._config.hard_trigger_utilization,
                    "critical_trigger": self._config.critical_trigger_utilization,
                }
            }


# =============================================================================
# Integration Helper
# =============================================================================

def create_budget_compaction_system(
    budget_tracker: ContextBudgetTracker,
    working_memory: WorkingMemory,
    compaction_manager: CompactionManager,
    config: Optional[CompactionConfig] = None,
    auto_start: bool = True,
) -> BudgetCompactionTrigger:
    """Factory function to create integrated budget compaction system."""
    trigger = BudgetCompactionTrigger(
        budget_tracker=budget_tracker,
        working_memory=working_memory,
        compaction_manager=compaction_manager,
        config=config,
    )
    
    if auto_start:
        trigger.start_monitoring()
    
    return trigger