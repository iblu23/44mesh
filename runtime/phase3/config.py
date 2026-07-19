"""
runtime/phase3/config.py
Phase3Config — configuration for the Phase 3 runtime.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from runtime.memory.lifecycle import RetentionPolicy


@dataclass(frozen=True)
class Phase3Config:
    """Configuration for the Phase 3 runtime."""

    # Working memory
    working_capacity: int = 100
    working_ttl_seconds: int = 60

    # Short-term memory
    stm_max_sessions: int = 50
    stm_ttl_hours: int = 24
    stm_token_budget: int = 100_000

    # Long-term memory
    ltm_max_records: int = 10_000
    ltm_retention: RetentionPolicy = field(default_factory=RetentionPolicy)

    # Blackboard
    blackboard_max_watchers_per_slot: int = 32
    blackboard_cas_retry_limit: int = 3

    # Delegation
    delegation_max_depth: int = 3
    delegation_token_budget: int = 100_000
    delegation_timeout_seconds: int = 120

    # Consolidation
    consolidation_min_episodes: int = 3
    consolidation_min_success_rate: float = 0.7
    consolidation_run_interval_episodes: int = 100
    consolidation_template_expiry_days: int = 30
    consolidation_prune_threshold_success_rate: float = 0.5
    consolidation_prune_threshold_usage_count: int = 3
