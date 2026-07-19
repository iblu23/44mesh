"""
runtime/model_router/analytics.py
System 26 — Request Analytics (from freellmapi).

Per-request logging with latency (p50/p95), token counts,
success rate, and per-provider/per-model/per-key breakdowns.
"""

from __future__ import annotations

import json
import math
import threading
import time
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


@dataclass
class RequestLog:
    request_id: str
    model_id: str
    provider: str
    strategy: str
    success: bool
    latency_ms: float
    time_to_first_token_ms: Optional[float] = None
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    estimated_cost_usd: float = 0.0
    fallover_count: int = 0
    from_cache: bool = False
    error: str = ""
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


class AnalyticsStore:
    def __init__(self, retention_days: int = 90, max_rows: int = 100000):
        self._lock = threading.Lock()
        self._logs: List[RequestLog] = []
        self._retention_days = retention_days
        self._max_rows = max_rows

    def record(self, log: RequestLog) -> None:
        with self._lock:
            self._logs.append(log)
            self._prune()

    def _prune(self) -> None:
        cutoff = datetime.now(timezone.utc).timestamp() - (self._retention_days * 86400)
        self._logs = [l for l in self._logs if l.timestamp.timestamp() > cutoff]
        if len(self._logs) > self._max_rows:
            self._logs = self._logs[-self._max_rows:]

    def query(
        self,
        hours: int = 24,
        provider: Optional[str] = None,
        model: Optional[str] = None,
    ) -> List[RequestLog]:
        cutoff = datetime.now(timezone.utc).timestamp() - (hours * 3600)
        with self._lock:
            logs = [l for l in self._logs if l.timestamp.timestamp() > cutoff]
        if provider:
            logs = [l for l in logs if l.provider == provider]
        if model:
            logs = [l for l in logs if l.model_id == model]
        return logs

    def get_summary(self, hours: int = 24) -> Dict[str, Any]:
        logs = self.query(hours=hours)
        total = len(logs)
        if total == 0:
            return {"total_requests": 0, "window_hours": hours}

        successful = [l for l in logs if l.success]
        failed = [l for l in logs if not l.success]
        latencies = [l.latency_ms for l in successful]

        sorted_lat = sorted(latencies)
        p50 = sorted_lat[len(sorted_lat) // 2] if sorted_lat else 0
        p95 = sorted_lat[int(len(sorted_lat) * 0.95)] if sorted_lat else 0

        total_tokens = sum(l.total_tokens for l in logs)
        total_cost = sum(l.estimated_cost_usd for l in logs)
        total_from_cache = sum(1 for l in logs if l.from_cache)

        provider_stats: Dict[str, Dict] = {}
        for l in logs:
            if l.provider not in provider_stats:
                provider_stats[l.provider] = {"requests": 0, "success": 0, "tokens": 0}
            provider_stats[l.provider]["requests"] += 1
            if l.success:
                provider_stats[l.provider]["success"] += 1
            provider_stats[l.provider]["tokens"] += l.total_tokens

        model_stats: Dict[str, Dict] = {}
        for l in logs:
            key = f"{l.provider}/{l.model_id}"
            if key not in model_stats:
                model_stats[key] = {"requests": 0, "success": 0, "latencies": []}
            model_stats[key]["requests"] += 1
            if l.success:
                model_stats[key]["success"] += 1
            model_stats[key]["latencies"].append(l.latency_ms)

        for stat in model_stats.values():
            lat = sorted(stat["latencies"])
            stat["p50"] = lat[len(lat) // 2] if lat else 0
            stat["p95"] = lat[int(len(lat) * 0.95)] if lat else 0
            stat.pop("latencies", None)

        return {
            "total_requests": total,
            "successful": len(successful),
            "failed": len(failed),
            "success_rate": len(successful) / total if total > 0 else 0,
            "p50_latency_ms": p50,
            "p95_latency_ms": p95,
            "total_tokens": total_tokens,
            "total_cost_usd": round(total_cost, 6),
            "cache_hits": total_from_cache,
            "window_hours": hours,
            "providers": provider_stats,
            "models": model_stats,
        }

    def get_provider_breakdown(self, hours: int = 24) -> Dict[str, Dict[str, Any]]:
        logs = self.query(hours=hours)
        result: Dict[str, Dict[str, Any]] = {}
        for l in logs:
            if l.provider not in result:
                result[l.provider] = {
                    "requests": 0, "success": 0, "tokens": 0,
                    "cost": 0.0, "latencies": [],
                }
            r = result[l.provider]
            r["requests"] += 1
            if l.success:
                r["success"] += 1
            r["tokens"] += l.total_tokens
            r["cost"] += l.estimated_cost_usd
            if l.success:
                r["latencies"].append(l.latency_ms)

        for p, data in result.items():
            lat = sorted(data["latencies"])
            data["p50"] = lat[len(lat) // 2] if lat else 0
            data["p95"] = lat[int(len(lat) * 0.95)] if lat else 0
            data["success_rate"] = data["success"] / data["requests"] if data["requests"] else 0
            data.pop("latencies", None)

        return result

    def clear(self) -> int:
        with self._lock:
            count = len(self._logs)
            self._logs.clear()
        return count

    def export_json(self, hours: int = 24) -> str:
        logs = self.query(hours=hours)
        data = [
            {
                "request_id": l.request_id,
                "model_id": l.model_id,
                "provider": l.provider,
                "success": l.success,
                "latency_ms": l.latency_ms,
                "prompt_tokens": l.prompt_tokens,
                "completion_tokens": l.completion_tokens,
                "total_tokens": l.total_tokens,
                "estimated_cost_usd": l.estimated_cost_usd,
                "from_cache": l.from_cache,
                "error": l.error,
                "timestamp": l.timestamp.isoformat(),
            }
            for l in logs
        ]
        return json.dumps(data, indent=2, default=str)


_ANALYTICS_STORE: Optional[AnalyticsStore] = None


def get_analytics_store() -> AnalyticsStore:
    global _ANALYTICS_STORE
    if _ANALYTICS_STORE is None:
        _ANALYTICS_STORE = AnalyticsStore()
    return _ANALYTICS_STORE
