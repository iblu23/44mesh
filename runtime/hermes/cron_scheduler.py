"""
runtime/hermes/cron_scheduler.py
System 36 — Cron Scheduler & Automation (Hermes S36).

Provides cron scheduling, webhooks, multi-platform delivery, and skill chaining.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


@dataclass
class CronJob:
    """A scheduled cron job."""

    job_id: str
    name: str
    schedule: str = "* * * * *"  # cron expression
    command: str = ""
    webhook_url: str = ""
    enabled: bool = True
    last_run: float = 0.0
    next_run: float = 0.0
    run_count: int = 0
    status: str = "pending"  # pending | running | completed | failed


@dataclass
class WebhookSubscription:
    """Webhook subscription entry."""

    url: str
    events: List[str] = field(default_factory=list)
    secret: str = ""
    active: bool = True


class CronSchedulerEngine:
    """Python-native cron scheduler with webhooks and delivery."""

    DELIVERY_PLATFORMS = ["slack", "discord", "telegram", "email", "webhook", "sms", "push"]

    def __init__(self) -> None:
        self._jobs: Dict[str, CronJob] = {}
        self._webhooks: List[WebhookSubscription] = []
        self._delivery_log: List[Dict[str, Any]] = []
        self._skill_chains: Dict[str, List[str]] = {}

    def schedule(self, job_id: str, name: str, schedule: str, command: str = "") -> CronJob:
        """Schedule a new cron job."""
        job = CronJob(job_id=job_id, name=name, schedule=schedule, command=command)
        self._jobs[job_id] = job
        return job

    def unschedule(self, job_id: str) -> bool:
        if job_id not in self._jobs:
            return False
        del self._jobs[job_id]
        return True

    def enable(self, job_id: str) -> bool:
        if job_id in self._jobs:
            self._jobs[job_id].enabled = True
            return True
        return False

    def disable(self, job_id: str) -> bool:
        if job_id in self._jobs:
            self._jobs[job_id].enabled = False
            return True
        return False

    def subscribe_webhook(self, url: str, events: Optional[List[str]] = None) -> WebhookSubscription:
        sub = WebhookSubscription(url=url, events=events or ["*"])
        self._webhooks.append(sub)
        return sub

    def deliver(self, job_id: str, platform: str, payload: Dict[str, Any]) -> bool:
        """Deliver a job result to a platform."""
        if job_id not in self._jobs:
            return False
        if platform not in self.DELIVERY_PLATFORMS:
            return False
        self._delivery_log.append({
            "job_id": job_id,
            "platform": platform,
            "timestamp": time.time(),
            "payload_keys": list(payload.keys()),
        })
        self._jobs[job_id].run_count += 1
        return True

    def chain_skills(self, job_id: str, skill_ids: List[str]) -> None:
        """Define a skill chain for a job."""
        self._skill_chains[job_id] = skill_ids

    def list_jobs(self, enabled_only: bool = False) -> List[CronJob]:
        jobs = list(self._jobs.values())
        if enabled_only:
            jobs = [j for j in jobs if j.enabled]
        return jobs

    def get_stats(self) -> Dict[str, Any]:
        return {
            "total_jobs": len(self._jobs),
            "enabled_jobs": sum(1 for j in self._jobs.values() if j.enabled),
            "total_webhooks": len(self._webhooks),
            "deliveries": len(self._delivery_log),
            "skill_chains": len(self._skill_chains),
            "platforms_supported": len(self.DELIVERY_PLATFORMS),
        }
