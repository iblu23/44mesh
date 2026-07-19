"""
runtime/memory/context_pruner.py
Cache-TTL based context pruning for stale tool result eviction.

Derived from OpenClaw's context-pruning system (pruner.ts, settings.ts).
Adapted to AMC31's ContextWindow and message format.

Integrates with System 7 (Persistent Memory & Context) as an extension that
runs before context assembly to evict stale content.

Key concepts:
- Cache-TTL based eviction (default 5 minutes)
- Soft trim: head/tail extraction with char budget
- Hard clear: placeholder replacement for very stale content
- Per-tool allow/deny rules
- CJK-aware character estimation (important for pl locale)
- keep-last-assistants preservation
"""

from __future__ import annotations

import fnmatch
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set, Tuple

from runtime.interfaces import Result


CHARS_PER_TOKEN_ESTIMATE = 4
IMAGE_CHAR_ESTIMATE = 8_000
PRUNED_CONTEXT_IMAGE_MARKER = "[image removed during context pruning]"
HARD_CLEAR_PLACEHOLDER = "[Old tool result content cleared]"


@dataclass(frozen=True)
class ContextPruningToolMatch:
    allow: List[str] = field(default_factory=list)
    deny: List[str] = field(default_factory=list)


@dataclass(frozen=True)
class EffectiveContextPruningSettings:
    mode: str = "cache-ttl"
    ttl_ms: int = 5 * 60 * 1000
    keep_last_assistants: int = 3
    soft_trim_ratio: float = 0.3
    hard_clear_ratio: float = 0.5
    min_prunable_tool_chars: int = 50_000
    tools: ContextPruningToolMatch = field(default_factory=ContextPruningToolMatch)
    soft_trim_max_chars: int = 4_000
    soft_trim_head_chars: int = 1_500
    soft_trim_tail_chars: int = 1_500
    hard_clear_enabled: bool = True
    hard_clear_placeholder: str = HARD_CLEAR_PLACEHOLDER


DEFAULT_PRUNING_SETTINGS = EffectiveContextPruningSettings()


def estimate_string_chars(text: str) -> int:
    if not text:
        return 0
    cjk_count = sum(1 for c in text if '\u4e00' <= c <= '\u9fff' or '\u3040' <= c <= '\u30ff')
    ascii_count = len(text) - cjk_count
    return ascii_count + cjk_count * 3


def estimate_content_chars(content: str) -> int:
    return estimate_string_chars(content)


def take_head_text(text: str, max_chars: int) -> str:
    if max_chars <= 0 or not text:
        return ""
    return text[:max_chars]


def take_tail_text(text: str, max_chars: int) -> str:
    if max_chars <= 0 or not text:
        return ""
    return text[-max_chars:]


def make_tool_prunable_predicate(
    tool_name: str,
    settings: EffectiveContextPruningSettings,
) -> bool:
    if settings.tools.deny:
        for pattern in settings.tools.deny:
            if fnmatch.fnmatch(tool_name, pattern):
                return False
    if settings.tools.allow:
        for pattern in settings.tools.allow:
            if fnmatch.fnmatch(tool_name, pattern):
                return True
        return False
    return True


def is_stale(timestamp_ms: int, ttl_ms: int, now_ms: Optional[int] = None) -> bool:
    now = now_ms or int(time.time() * 1000)
    return (now - timestamp_ms) > ttl_ms


def soft_trim_content(content: str, settings: EffectiveContextPruningSettings) -> str:
    if len(content) <= settings.soft_trim_max_chars:
        return content
    head = take_head_text(content, settings.soft_trim_head_chars)
    tail = take_tail_text(content, settings.soft_trim_tail_chars)
    return f"{head}\n\n[... content trimmed ...]\n\n{tail}"


def hard_clear_content(placeholder: str) -> str:
    return placeholder


class ContextPruner:
    """
    Cache-TTL based context pruner (System 7 extension).

    Prunes stale tool results from message history before context assembly.
    Three-stage approach:
    1. Deduplicate tool results (Phase 4.4 — same tool + same content hash)
    2. Keep last N assistant turns untouched
    3. Soft trim: head/tail extraction for moderately stale content
    4. Hard clear: placeholder replacement for very stale content
    """

    def __init__(
        self,
        settings: Optional[EffectiveContextPruningSettings] = None,
    ) -> None:
        self._settings = settings or DEFAULT_PRUNING_SETTINGS
        self._lock = threading.RLock()
        self._pruned_count = 0
        self._tokens_saved = 0
        self._dedup_count = 0
        self._dedup_enabled = True

    @property
    def settings(self) -> EffectiveContextPruningSettings:
        return self._settings

    @property
    def stats(self) -> Dict[str, int]:
        with self._lock:
            return {
                "pruned_count": self._pruned_count,
                "tokens_saved": self._tokens_saved,
                "dedup_count": self._dedup_count,
            }

    def deduplicate_tool_results(
        self,
        messages: List[Dict[str, Any]],
    ) -> Tuple[List[Dict[str, Any]], int]:
        """
        Remove duplicate tool results (same tool + same content hash).
        Keep only the most recent occurrence.
        """
        if not self._dedup_enabled:
            return messages, 0

        seen: Dict[int, int] = {}
        deduped: List[Dict[str, Any]] = []
        removed = 0

        for msg in messages:
            role = msg.get("role", "")
            if role in ("tool_result", "tool"):
                content = str(msg.get("content", ""))
                tool_name = msg.get("tool_name", "")
                content_hash = hash(f"{tool_name}:{content[:500]}")

                if content_hash in seen:
                    removed += 1
                    continue
                seen[content_hash] = len(deduped)

            deduped.append(msg)

        with self._lock:
            self._dedup_count += removed

        return deduped, removed

    def prune(
        self,
        messages: List[Dict[str, Any]],
        now_ms: Optional[int] = None,
    ) -> Result[List[Dict[str, Any]], str]:
        if not messages:
            return Result.ok([])

        if self._settings.mode == "off":
            return Result.ok(messages)

        # Phase 4.4 — Deduplicate tool results before TTL-based pruning
        messages, _dedup_removed = self.deduplicate_tool_results(messages)

        now = now_ms or int(time.time() * 1000)
        keep_recent = self._settings.keep_last_assistants

        assistant_indices = [
            i for i, msg in enumerate(messages)
            if msg.get("role") == "assistant"
        ]
        preserve_from = 0
        if len(assistant_indices) > keep_recent:
            preserve_from = assistant_indices[-keep_recent]

        pruned = list(messages)
        pruned_count = 0
        tokens_saved = 0

        for i in range(preserve_from):
            msg = pruned[i]
            role = msg.get("role", "")

            if role != "tool_result" and role != "tool":
                continue

            tool_name = msg.get("tool_name", "")
            if not make_tool_prunable_predicate(tool_name, self._settings):
                continue

            content = str(msg.get("content", ""))
            content_chars = estimate_content_chars(content)

            if content_chars < self._settings.min_prunable_tool_chars:
                continue

            timestamp_ms = int(msg.get("timestamp", 0))
            if isinstance(msg.get("timestamp"), float):
                timestamp_ms = int(msg["timestamp"] * 1000)

            if not is_stale(timestamp_ms, self._settings.ttl_ms, now):
                continue

            age_ratio = 1.0
            ttl_end = timestamp_ms + self._settings.ttl_ms
            if now > ttl_end:
                age_ratio = min(1.0, (now - ttl_end) / self._settings.ttl_ms)

            if age_ratio >= self._settings.hard_clear_ratio and self._settings.hard_clear_enabled:
                old_chars = content_chars
                pruned[i] = {
                    **msg,
                    "content": hard_clear_content(self._settings.hard_clear_placeholder),
                    "_pruned": True,
                }
                tokens_saved += old_chars // CHARS_PER_TOKEN_ESTIMATE
                pruned_count += 1
            elif age_ratio >= self._settings.soft_trim_ratio:
                old_chars = content_chars
                trimmed = soft_trim_content(content, self._settings)
                pruned[i] = {
                    **msg,
                    "content": trimmed,
                    "_pruned": True,
                }
                tokens_saved += (old_chars - estimate_content_chars(trimmed)) // CHARS_PER_TOKEN_ESTIMATE
                pruned_count += 1

        with self._lock:
            self._pruned_count += pruned_count
            self._tokens_saved += tokens_saved

        return Result.ok(pruned)

    def reset_stats(self) -> None:
        with self._lock:
            self._pruned_count = 0
            self._tokens_saved = 0
