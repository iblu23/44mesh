"""
runtime/model_router/catalog_sync.py
System 26 — Self-Updating Model Catalog (from freellmapi).

Pulls signed model catalog from remote source (freellmapi.co or custom),
verifies signature, and merges new models into the local registry.
Supports two-tier updates: free (30-day delay) and premium (instant).
"""

from __future__ import annotations

import json
import os
import time
import hashlib
import hmac
import logging
import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


@dataclass
class CatalogEntry:
    model_id: str
    provider: str
    display_name: str
    capabilities: List[str]
    context_window: int
    max_output: int
    rate_limits: Dict[str, int]
    free_tier: bool
    premium_only: bool
    added_at: str
    deprecated: bool = False
    supported_parameters: List[str] = field(default_factory=lambda: [
        "temperature", "max_tokens", "top_p", "frequency_penalty",
        "presence_penalty", "stop", "tools", "tool_choice",
        "response_format", "seed", "stream",
    ])


class CatalogSyncer:
    def __init__(
        self,
        registry: Any = None,
        remote_url: str = "https://freellmapi.co/api/catalog",
        verify_key_hex: str = "",
        sync_interval_hours: int = 12,
        premium_key: str = "",
        premium_mode: bool = False,
    ):
        self._registry = registry
        self._remote_url = remote_url
        self._verify_key = bytes.fromhex(verify_key_hex) if verify_key_hex else b""
        self._sync_interval = sync_interval_hours * 3600
        self._premium_key = premium_key
        self._premium_mode = premium_mode
        self._local_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "catalog_cache.json"
        )
        self._lock = threading.Lock()
        self._last_sync: Optional[float] = None
        self._entries: Dict[str, CatalogEntry] = {}
        self._timer: Optional[threading.Timer] = None
        self._running = False

    def start_auto_sync(self) -> None:
        if self._running:
            return
        self._running = True
        self._load_cached()
        self._schedule_next()

    def stop(self) -> None:
        self._running = False
        if self._timer:
            self._timer.cancel()
            self._timer = None

    def _schedule_next(self) -> None:
        if not self._running:
            return
        self._timer = threading.Timer(self._sync_interval, self._sync)
        self._timer.daemon = True
        self._timer.start()

    def _load_cached(self) -> None:
        try:
            if os.path.exists(self._local_path):
                with open(self._local_path) as f:
                    data = json.load(f)
                with self._lock:
                    for entry_data in data.get("entries", []):
                        entry = CatalogEntry(**entry_data)
                        self._entries[entry.model_id] = entry
                logger.info("Loaded %d catalog entries from cache", len(self._entries))
        except Exception as e:
            logger.warning("Failed to load catalog cache: %s", e)

    def _save_cache(self) -> None:
        try:
            with self._lock:
                data = {
                    "synced_at": datetime.now(timezone.utc).isoformat(),
                    "entries": [
                        {
                            "model_id": e.model_id,
                            "provider": e.provider,
                            "display_name": e.display_name,
                            "capabilities": e.capabilities,
                            "context_window": e.context_window,
                            "max_output": e.max_output,
                            "rate_limits": e.rate_limits,
                            "free_tier": e.free_tier,
                            "premium_only": e.premium_only,
                            "added_at": e.added_at,
                            "deprecated": e.deprecated,
                            "supported_parameters": e.supported_parameters,
                        }
                        for e in self._entries.values()
                    ],
                }
            with open(self._local_path, "w") as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            logger.warning("Failed to save catalog cache: %s", e)

    def _verify_signature(self, payload: bytes, signature_hex: str) -> bool:
        if not self._verify_key:
            return True
        expected = hmac.new(self._verify_key, payload, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, signature_hex)

    def _sync(self) -> None:
        try:
            logger.info("Syncing model catalog from %s", self._remote_url)
            import urllib.request
            req = urllib.request.Request(
                self._remote_url,
                headers={
                    "User-Agent": "31Mesh-Catalog/1.0",
                    "Accept": "application/json",
                },
            )
            if self._premium_key:
                req.add_header("X-Premium-Key", self._premium_key)

            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read()

            signature = resp.headers.get("X-Signature", "")
            if signature and not self._verify_signature(raw, signature):
                logger.error("Catalog signature verification failed")
                self._schedule_next()
                return

            data = json.loads(raw)
            thirty_days_ago = time.time() - (30 * 86400)
            new_count = 0
            updated_count = 0

            with self._lock:
                for entry_data in data.get("models", []):
                    model_id = entry_data.get("model_id")
                    if not model_id:
                        continue

                    added_ts = entry_data.get("added_timestamp", 0)
                    is_premium = entry_data.get("premium_only", False)

                    if is_premium and not self._premium_mode:
                        if added_ts > thirty_days_ago:
                            continue

                    existing = self._entries.get(model_id)
                    entry = CatalogEntry(
                        model_id=model_id,
                        provider=entry_data.get("provider", ""),
                        display_name=entry_data.get("display_name", model_id),
                        capabilities=entry_data.get("capabilities", ["chat"]),
                        context_window=entry_data.get("context_window", 4096),
                        max_output=entry_data.get("max_output", 2048),
                        rate_limits=entry_data.get("rate_limits", {}),
                        free_tier=entry_data.get("free_tier", False),
                        premium_only=is_premium,
                        added_at=datetime.fromtimestamp(
                            added_ts, tz=timezone.utc
                        ).isoformat() if added_ts else datetime.now(timezone.utc).isoformat(),
                        deprecated=entry_data.get("deprecated", False),
                        supported_parameters=entry_data.get(
                            "supported_parameters",
                            ["temperature", "max_tokens", "top_p", "stream"],
                        ),
                    )
                    self._entries[model_id] = entry
                    if existing:
                        updated_count += 1
                    else:
                        new_count += 1

            self._save_cache()
            self._last_sync = time.time()
            logger.info(
                "Catalog sync complete: %d new, %d updated (total %d)",
                new_count, updated_count, len(self._entries),
            )

            if self._registry:
                self._apply_to_registry()

        except Exception as e:
            logger.error("Catalog sync failed: %s", e)
        finally:
            self._schedule_next()

    def _apply_to_registry(self) -> None:
        if not self._registry:
            return
        with self._lock:
            for entry in self._entries.values():
                if entry.deprecated:
                    continue
                profile = self._build_profile(entry)
                if profile:
                    self._registry.register(profile)

    def _build_profile(self, entry: CatalogEntry) -> Any:
        try:
            from runtime.model_router.capability_registry import ModelCapabilityProfile

            code_quality = 0.5
            reasoning_depth = 0.5
            instruction_following = 0.5
            context_utilization = 0.5
            structured_output = 0.5
            medical_accuracy = 0.5

            caps = [c.lower() for c in entry.capabilities]
            if "reasoning" in caps:
                reasoning_depth = 0.8
            if "tools" in caps:
                instruction_following = 0.75
                structured_output = 0.7
            if "json" in caps or "structured_output" in caps:
                structured_output = 0.85
            if "vision" in caps:
                context_utilization = 0.7

            rl = entry.rate_limits
            latency_p50 = max(100, 3000 - (rl.get("rpm", 30) * 10))
            latency_p95 = latency_p50 * 3
            throughput = min(500, 50 + rl.get("rpm", 30) * 5)

            return ModelCapabilityProfile(
                model_id=entry.model_id,
                provider=entry.provider,
                endpoint="api",
                code_quality=code_quality,
                reasoning_depth=reasoning_depth,
                instruction_following=instruction_following,
                context_utilization=context_utilization,
                structured_output=structured_output,
                medical_accuracy=medical_accuracy,
                latency_p50_ms=latency_p50,
                latency_p95_ms=latency_p95,
                throughput_tokens_per_sec=throughput,
                cost_per_1k_input_tokens=0.0 if entry.free_tier else 0.005,
                cost_per_1k_output_tokens=0.0 if entry.free_tier else 0.015,
                max_context_tokens=entry.context_window,
                max_output_tokens=entry.max_output,
                is_available=not entry.deprecated,
                requires_pii_scrubbing=entry.free_tier,
            )
        except Exception as e:
            logger.error("Failed to build profile for %s: %s", entry.model_id, e)
            return None

    def get_entry(self, model_id: str) -> Optional[CatalogEntry]:
        with self._lock:
            return self._entries.get(model_id)

    def get_all_entries(self) -> List[CatalogEntry]:
        with self._lock:
            return list(self._entries.values())

    def get_free_entries(self) -> List[CatalogEntry]:
        with self._lock:
            return [e for e in self._entries.values() if e.free_tier and not e.deprecated]

    def get_sync_status(self) -> Dict[str, Any]:
        return {
            "last_sync": datetime.fromtimestamp(self._last_sync, tz=timezone.utc).isoformat()
                if self._last_sync else None,
            "total_entries": len(self._entries),
            "free_entries": len([e for e in self._entries.values() if e.free_tier]),
            "premium_entries": len([e for e in self._entries.values() if e.premium_only]),
            "sync_interval_hours": self._sync_interval / 3600,
            "premium_mode": self._premium_mode,
        }
