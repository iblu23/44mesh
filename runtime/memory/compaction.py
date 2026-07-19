"""
runtime/memory/compaction.py
Multi-stage compaction manager for context overflow prevention.

Derived from OpenClaw's compaction system (compaction-safeguard.ts, compaction.ts).
Adapted to AMC31's Result type and 3-tier memory architecture.

Integrates with System 7 (Persistent Memory & Context) as an extension that
triggers when short-term memory exceeds token budget. Compacted summaries are
promoted to long-term episodic memory.

Key concepts:
- Adaptive chunk ratio based on context window size
- Staged summarization for oversized conversations
- Quality audit with fallback
- File operations tracking across compaction boundaries
- Previous summary re-distillation
"""

from __future__ import annotations

import hashlib
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple

from runtime.interfaces import Result


CHARS_PER_TOKEN_ESTIMATE = 4
SUMMARIZATION_OVERHEAD_TOKENS = 2048
SAFETY_MARGIN = 0.85
BASE_CHUNK_RATIO = 0.6
MIN_CHUNK_RATIO = 0.15
MAX_COMPACTION_SUMMARY_CHARS = 16_000
DEFAULT_RECENT_TURNS_PRESERVE = 3
MAX_RECENT_TURNS_PRESERVE = 12
DEFAULT_QUALITY_GUARD_MAX_RETRIES = 1
MAX_QUALITY_GUARD_MAX_RETRIES = 3
MAX_RECENT_TURN_TEXT_CHARS = 600


@dataclass(frozen=True)
class CompactionSettings:
    enabled: bool = True
    reserve_tokens: int = 16384
    keep_recent_tokens: int = 20000
    soft_trigger_ratio: float = 0.625
    hard_trigger_ratio: float = 0.875


DEFAULT_COMPACTION_SETTINGS = CompactionSettings()


@dataclass(frozen=True)
class CompactionResult:
    summary: str
    first_kept_entry_id: str
    tokens_before: int
    tokens_after: Optional[int] = None
    read_files: List[str] = field(default_factory=list)
    modified_files: List[str] = field(default_factory=list)
    details: Optional[Any] = None


@dataclass(frozen=True)
class CompactionEntry:
    entry_id: str
    summary: str
    tokens_before: int
    tokens_after: Optional[int]
    timestamp: datetime
    read_files: List[str] = field(default_factory=list)
    modified_files: List[str] = field(default_factory=list)
    from_hook: bool = False


def estimate_tokens(text: str) -> int:
    if not text:
        return 0
    return max(1, len(text) // CHARS_PER_TOKEN_ESTIMATE)


def resolve_context_window_tokens(model_context_window: Optional[int]) -> int:
    if model_context_window and model_context_window > 0:
        return model_context_window
    return 128_000


def compute_adaptive_chunk_ratio(
    context_tokens: int,
    context_window: int,
) -> float:
    if context_tokens <= 0 or context_window <= 0:
        return BASE_CHUNK_RATIO
    overflow_ratio = context_tokens / context_window
    if overflow_ratio <= 1.0:
        return BASE_CHUNK_RATIO
    needed_ratio = 1.0 / overflow_ratio
    return max(MIN_CHUNK_RATIO, min(BASE_CHUNK_RATIO, needed_ratio * SAFETY_MARGIN))


def is_oversized_for_summary(
    tokens: int,
    context_window: int,
    overhead: int = SUMMARIZATION_OVERHEAD_TOKENS,
) -> bool:
    effective_budget = int(context_window * SAFETY_MARGIN) - overhead
    return tokens > effective_budget


def split_messages_into_chunks(
    messages: List[Dict[str, Any]],
    chunk_ratio: float,
    context_window: int,
) -> List[List[Dict[str, Any]]]:
    if not messages:
        return []
    target_tokens = max(1, int(context_window * chunk_ratio))
    chunks: List[List[Dict[str, Any]]] = []
    current: List[Dict[str, Any]] = []
    current_tokens = 0
    for msg in messages:
        msg_tokens = estimate_tokens(str(msg.get("content", "")))
        if current_tokens + msg_tokens > target_tokens and current:
            chunks.append(current)
            current = []
            current_tokens = 0
        current.append(msg)
        current_tokens += msg_tokens
    if current:
        chunks.append(current)
    return chunks


def extract_file_ops_from_messages(
    messages: List[Dict[str, Any]],
) -> Tuple[List[str], List[str]]:
    read_files: set[str] = set()
    modified_files: set[str] = set()
    for msg in messages:
        details = msg.get("details")
        if isinstance(details, dict):
            if isinstance(details.get("read_files"), list):
                read_files.update(details["read_files"])
            if isinstance(details.get("modified_files"), list):
                modified_files.update(details["modified_files"])
        tool_name = msg.get("tool_name", "")
        if isinstance(tool_name, str):
            if "read" in tool_name.lower() or "cat" in tool_name.lower():
                content = str(msg.get("content", ""))
                for line in content.split("\n"):
                    line = line.strip()
                    if line and not line.startswith("#"):
                        read_files.add(line)
            elif "write" in tool_name.lower() or "edit" in tool_name.lower():
                content = str(msg.get("content", ""))
                for line in content.split("\n"):
                    line = line.strip()
                    if line and not line.startswith("#"):
                        modified_files.add(line)
    return sorted(read_files), sorted(modified_files)


def build_structured_fallback_summary(
    messages: List[Dict[str, Any]],
    max_chars: int = MAX_COMPACTION_SUMMARY_CHARS,
) -> str:
    parts: List[str] = []
    total_chars = 0
    for msg in messages:
        role = msg.get("role", "unknown")
        content = str(msg.get("content", ""))[:500]
        entry = f"[{role}] {content}"
        if total_chars + len(entry) > max_chars:
            break
        parts.append(entry)
        total_chars += len(entry)
    return "\n".join(parts) if parts else "[No content to summarize]"


def audit_summary_quality(summary: str, original_tokens: int) -> Tuple[bool, str]:
    if not summary or not summary.strip():
        return False, "Empty summary"
    summary_tokens = estimate_tokens(summary)
    if summary_tokens >= original_tokens:
        return False, f"Summary ({summary_tokens}t) not smaller than original ({original_tokens}t)"
    if len(summary) > MAX_COMPACTION_SUMMARY_CHARS:
        return False, f"Summary exceeds {MAX_COMPACTION_SUMMARY_CHARS} chars"
    return True, "OK"


class CompactionManager:
    """
    Multi-stage compaction manager (System 7 extension).

    Compacts conversation history when token budget is exceeded by:
    1. Splitting oversized conversations into chunks (adaptive ratio)
    2. Summarizing each chunk
    3. Auditing summary quality
    4. Tracking file operations across compaction boundaries
    5. Re-distilling previous summaries
    """

    def __init__(
        self,
        settings: Optional[CompactionSettings] = None,
        context_window: int = 128_000,
        max_quality_retries: int = DEFAULT_QUALITY_GUARD_MAX_RETRIES,
    ) -> None:
        self._settings = settings or DEFAULT_COMPACTION_SETTINGS
        self._context_window = resolve_context_window_tokens(context_window)
        self._max_quality_retries = min(max_quality_retries, MAX_QUALITY_GUARD_MAX_RETRIES)
        self._lock = threading.RLock()
        self._compaction_history: List[CompactionEntry] = []

    @property
    def settings(self) -> CompactionSettings:
        return self._settings

    @property
    def context_window(self) -> int:
        return self._context_window

    @property
    def history(self) -> List[CompactionEntry]:
        with self._lock:
            return list(self._compaction_history)

    def should_compact(self, current_tokens: int) -> bool:
        if not self._settings.enabled:
            return False
        threshold = self._context_window - self._settings.reserve_tokens
        return current_tokens > threshold

    def should_compact_soft(self, current_tokens: int) -> bool:
        """Check if soft compaction threshold is reached."""
        if not self._settings.enabled:
            return False
        soft_threshold = int(self._context_window * self._settings.soft_trigger_ratio)
        return current_tokens > soft_threshold

    def compact_incremental(
        self,
        messages: List[Dict[str, Any]],
        current_tokens: int,
        keep_recent: int = DEFAULT_RECENT_TURNS_PRESERVE,
        previous_summary: Optional[str] = None,
        summarize_fn: Optional[Any] = None,
    ) -> Result[CompactionResult, str]:
        """
        Incremental compaction — compact only the oldest uncompacted turn.
        Called when soft trigger is reached to spread compaction cost.
        """
        if len(messages) <= keep_recent + 1:
            return Result.ok(CompactionResult(
                summary="[Insufficient history for incremental compaction]",
                first_kept_entry_id="",
                tokens_before=current_tokens,
                tokens_after=current_tokens,
            ))

        oldest = [messages[0]]
        remaining = messages[1:]

        if summarize_fn and callable(summarize_fn):
            summary = summarize_fn(oldest)
        else:
            summary = build_structured_fallback_summary(oldest)

        tokens_after = estimate_tokens(summary) + sum(
            estimate_tokens(str(msg.get("content", ""))) for msg in remaining
        )

        return Result.ok(CompactionResult(
            summary=summary,
            first_kept_entry_id="",
            tokens_before=current_tokens,
            tokens_after=tokens_after,
        ))

    def compact(
        self,
        messages: List[Dict[str, Any]],
        current_tokens: Optional[int] = None,
        keep_recent: int = DEFAULT_RECENT_TURNS_PRESERVE,
        previous_summary: Optional[str] = None,
        summarize_fn: Optional[Any] = None,
    ) -> Result[CompactionResult, str]:
        if not messages:
            return Result.ok(CompactionResult(
                summary="",
                first_kept_entry_id="",
                tokens_before=0,
                tokens_after=0,
            ))

        tokens_before = current_tokens or sum(
            estimate_tokens(str(msg.get("content", ""))) for msg in messages
        )

        if not self.should_compact(tokens_before) and not previous_summary:
            return Result.ok(CompactionResult(
                summary="[No compaction needed]",
                first_kept_entry_id="",
                tokens_before=tokens_before,
                tokens_after=tokens_before,
            ))

        keep_recent = min(keep_recent, MAX_RECENT_TURNS_PRESERVE)
        compactable = messages[:-keep_recent] if len(messages) > keep_recent else []
        recent = messages[-keep_recent:] if len(messages) > keep_recent else messages

        if not compactable:
            return Result.ok(CompactionResult(
                summary="[Insufficient history to compact]",
                first_kept_entry_id="",
                tokens_before=tokens_before,
                tokens_after=tokens_before,
            ))

        chunk_ratio = compute_adaptive_chunk_ratio(tokens_before, self._context_window)
        chunks = split_messages_into_chunks(compactable, chunk_ratio, self._context_window)

        if not chunks:
            return Result.ok(CompactionResult(
                summary=build_structured_fallback_summary(compactable),
                first_kept_entry_id="",
                tokens_before=tokens_before,
            ))

        summaries: List[str] = []
        if previous_summary:
            summaries.append(f"[Previous summary to re-distill]\n{previous_summary}")

        for chunk in chunks:
            if summarize_fn and callable(summarize_fn):
                chunk_summary = summarize_fn(chunk)
            else:
                chunk_summary = build_structured_fallback_summary(chunk)
            summaries.append(chunk_summary)

        combined = "\n\n---\n\n".join(summaries)
        if len(combined) > MAX_COMPACTION_SUMMARY_CHARS:
            combined = combined[:MAX_COMPACTION_SUMMARY_CHARS] + "\n\n[Compaction summary truncated to fit budget]"

        is_quality_ok, quality_msg = audit_summary_quality(combined, tokens_before)
        retries = 0
        while not is_quality_ok and retries < self._max_quality_retries:
            retries += 1
            combined = build_structured_fallback_summary(compactable)
            is_quality_ok, quality_msg = audit_summary_quality(combined, tokens_before)

        read_files, modified_files = extract_file_ops_from_messages(compactable)

        first_kept_id = hashlib.sha256(
            str(recent[0].get("timestamp", "")).encode()
        ).hexdigest()[:16] if recent else ""

        tokens_after = estimate_tokens(combined) + sum(
            estimate_tokens(str(msg.get("content", ""))) for msg in recent
        )

        entry = CompactionEntry(
            entry_id=hashlib.sha256(
                f"{time.time()}".encode()
            ).hexdigest()[:16],
            summary=combined,
            tokens_before=tokens_before,
            tokens_after=tokens_after,
            timestamp=datetime.now(timezone.utc),
            read_files=read_files,
            modified_files=modified_files,
        )
        with self._lock:
            self._compaction_history.append(entry)

        return Result.ok(CompactionResult(
            summary=combined,
            first_kept_entry_id=first_kept_id,
            tokens_before=tokens_before,
            tokens_after=tokens_after,
            read_files=read_files,
            modified_files=modified_files,
            details={"quality_ok": is_quality_ok, "quality_msg": quality_msg, "chunks": len(chunks)},
        ))
