"""
runtime/phase4/config.py
Phase4Config — configuration for the Phase 4 runtime.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Phase4Config:
    """Configuration for Phase 4 runtime components."""

    # Tool Synthesis
    synthesis_min_success_rate: float = 0.75
    synthesis_min_episodes: int = 5
    synthesis_max_variance: float = 0.3
    synthesis_validation_min_f1: float = 0.85
    synthesis_validation_min_test_cases: int = 3

    # Playbook Generation
    playbook_min_success_rate: float = 0.7
    playbook_min_usage_count: int = 3
    playbook_max_total_tokens: int = 50_000
    playbook_max_total_duration_ms: int = 120_000
    playbook_prune_threshold_success_rate: float = 0.5
    playbook_prune_threshold_usage_count: int = 3
    playbook_expiry_days: int = 30

    # Skill Registration
    skill_registry_max_synthesized: int = 200
    skill_deprecation_threshold_days: int = 30
    skill_deprecation_min_usage: int = 3

    # Continuous Learning
    learning_episode_threshold: int = 100
    learning_time_interval_hours: int = 24
    learning_max_cycles_per_day: int = 4
