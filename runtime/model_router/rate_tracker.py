"""
runtime/model_router/rate_tracker.py
System 26 — Per-Key Rate Tracking (from freellmapi).

Tracks RPM, RPD, TPM, TPD per (provider, model, key) to enforce
free-tier quotas. Supports automatic ceiling detection from error
response headers (e.g., Groq 413 TPM limit).
"""

from __future__ import annotations

import threading
import time
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class RateWindow:
    requests: int = 0
    tokens_prompt: int = 0
    tokens_completion: int = 0
    tokens_total: int = 0
    window_start: float = 0.0

    def reset_if_expired(self, window_seconds: float, now: float) -> None:
        if now - self.window_start > window_seconds:
            self.requests = 0
            self.tokens_prompt = 0
            self.tokens_completion = 0
            self.tokens_total = 0
            self.window_start = now


@dataclass
class KeyQuota:
    provider: str
    model: str
    key_hash: str
    label: str = ""
    rpm_limit: int = 60
    rpd_limit: int = 1000
    tpm_limit: int = 100000
    tpd_limit: int = 1000000
    minutely: RateWindow = field(default_factory=lambda: RateWindow(window_start=time.time()))
    daily: RateWindow = field(default_factory=lambda: RateWindow(window_start=time.time()))
    cooldown_until: float = 0.0
    consecutive_errors: int = 0
    disabled: bool = False
    last_error: str = ""

    @property
    def healthy(self) -> bool:
        if self.disabled:
            return False
        if self.cooldown_until > time.time():
            return False
        return True

    def can_accept(self, estimated_tokens: int = 0) -> Tuple[bool, str]:
        now = time.time()
        self.minutely.reset_if_expired(60.0, now)
        self.daily.reset_if_expired(86400.0, now)

        if self.disabled:
            return False, "key_disabled"
        if self.cooldown_until > now:
            return False, f"cooldown_{int(self.cooldown_until - now)}s"
        if self.minutely.requests >= self.rpm_limit:
            return False, f"rpm_exceeded ({self.minutely.requests}/{self.rpm_limit})"
        if self.daily.requests >= self.rpd_limit:
            return False, f"rpd_exceeded ({self.daily.requests}/{self.rpd_limit})"
        if self.minutely.tokens_total + estimated_tokens > self.tpm_limit:
            return False, f"tpm_exceeded ({self.minutely.tokens_total + estimated_tokens}/{self.tpm_limit})"
        if self.daily.tokens_total + estimated_tokens > self.tpd_limit:
            return False, f"tpd_exceeded ({self.daily.tokens_total + estimated_tokens}/{self.tpd_limit})"
        return True, ""

    def record_request(
        self, prompt_tokens: int = 0, completion_tokens: int = 0,
        success: bool = True, error_header_limit: Optional[int] = None,
    ) -> None:
        now = time.time()
        self.minutely.reset_if_expired(60.0, now)
        self.daily.reset_if_expired(86400.0, now)

        self.minutely.requests += 1
        self.daily.requests += 1
        self.minutely.tokens_prompt += prompt_tokens
        self.daily.tokens_prompt += prompt_tokens
        self.minutely.tokens_completion += completion_tokens
        self.daily.tokens_completion += completion_tokens
        self.minutely.tokens_total += prompt_tokens + completion_tokens
        self.daily.tokens_total += prompt_tokens + completion_tokens

        if error_header_limit and error_header_limit < self.tpm_limit:
            self.tpm_limit = error_header_limit

        if success:
            self.consecutive_errors = 0
        else:
            self.consecutive_errors += 1
            if self.consecutive_errors >= 5:
                self.cooldown_until = now + 60.0
            elif self.consecutive_errors >= 3:
                self.cooldown_until = now + 10.0

    def apply_cooldown(self, seconds: float) -> None:
        self.cooldown_until = time.time() + seconds


class RateTracker:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._quotas: Dict[str, KeyQuota] = {}

    def _key(self, provider: str, model: str, key_hash: str) -> str:
        return f"{provider}:{model}:{key_hash}"

    def register_key(
        self, provider: str, model: str, key_hash: str,
        rpm: int = 60, rpd: int = 1000, tpm: int = 100000, tpd: int = 1000000,
        label: str = "",
    ) -> None:
        k = self._key(provider, model, key_hash)
        with self._lock:
            self._quotas[k] = KeyQuota(
                provider=provider, model=model, key_hash=key_hash,
                label=label, rpm_limit=rpm, rpd_limit=rpd,
                tpm_limit=tpm, tpd_limit=tpd,
            )

    def get_quota(self, provider: str, model: str, key_hash: str) -> Optional[KeyQuota]:
        k = self._key(provider, model, key_hash)
        with self._lock:
            return self._quotas.get(k)

    def can_route(
        self, provider: str, model: str, key_hash: str, estimated_tokens: int = 0
    ) -> Tuple[bool, str]:
        quota = self.get_quota(provider, model, key_hash)
        if not quota:
            return True, ""
        return quota.can_accept(estimated_tokens)

    def record(
        self, provider: str, model: str, key_hash: str,
        prompt_tokens: int = 0, completion_tokens: int = 0,
        success: bool = True, error_header_limit: Optional[int] = None,
    ) -> None:
        quota = self.get_quota(provider, model, key_hash)
        if quota:
            with self._lock:
                quota.record_request(prompt_tokens, completion_tokens, success, error_header_limit)

    def mark_failure(self, provider: str, model: str, key_hash: str, error: str = "") -> None:
        quota = self.get_quota(provider, model, key_hash)
        if quota:
            with self._lock:
                quota.consecutive_errors += 1
                quota.last_error = error
                if quota.consecutive_errors >= 5:
                    quota.cooldown_until = time.time() + 60.0

    def mark_success(self, provider: str, model: str, key_hash: str) -> None:
        quota = self.get_quota(provider, model, key_hash)
        if quota:
            with self._lock:
                quota.consecutive_errors = 0

    def get_available_keys(self, provider: str, model: str) -> List[str]:
        available = []
        with self._lock:
            for k, q in self._quotas.items():
                if q.provider == provider and q.model == model and q.healthy:
                    available.append(k)
        return available

    def get_all_quotas(self) -> Dict[str, Dict[str, Any]]:
        with self._lock:
            return {
                k: {
                    "provider": q.provider,
                    "model": q.model,
                    "label": q.label,
                    "healthy": q.healthy,
                    "disabled": q.disabled,
                    "minutely_requests": q.minutely.requests,
                    "daily_requests": q.daily.requests,
                    "minutely_tokens": q.minutely.tokens_total,
                    "daily_tokens": q.daily.tokens_total,
                    "rpm_limit": q.rpm_limit,
                    "rpd_limit": q.rpd_limit,
                    "tpm_limit": q.tpm_limit,
                    "tpd_limit": q.tpd_limit,
                    "cooldown_remaining": max(0, q.cooldown_until - time.time()),
                    "consecutive_errors": q.consecutive_errors,
                    "last_error": q.last_error,
                }
                for k, q in self._quotas.items()
            }

    def get_provider_health(self, provider: str) -> Dict[str, Any]:
        total = 0
        healthy = 0
        cooldown = 0
        with self._lock:
            for q in self._quotas.values():
                if q.provider == provider:
                    total += 1
                    if q.healthy:
                        healthy += 1
                    elif q.cooldown_until > time.time():
                        cooldown += 1
        return {"total_keys": total, "healthy_keys": healthy, "cooldown_keys": cooldown}


_RATE_TRACKER: Optional[RateTracker] = None


def get_rate_tracker() -> RateTracker:
    global _RATE_TRACKER
    if _RATE_TRACKER is None:
        _RATE_TRACKER = RateTracker()
    return _RATE_TRACKER
