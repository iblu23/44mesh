"""
runtime/memory/context_engine.py
Pluggable context engine protocol for AMC31's memory system.

Derived from OpenClaw's ContextEngine interface (context-engine/types.ts).
Adapted to AMC31's Result type and 3-tier memory architecture.

Integrates with System 7 (Persistent Memory & Context) as a protocol that
allows pluggable context management strategies. The default implementation
wraps the existing ContextWindow and ContextOptimizer.

Key concepts:
- Formal lifecycle: bootstrap, ingest, assemble, compact, maintain, afterTurn
- Host capability negotiation
- Subagent context isolation/fork
- Runtime settings with mode tracking (normal/fallback/degraded)
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional, Protocol, runtime_checkable

from runtime.interfaces import Result


class ContextEngineRuntimeMode(Enum):
    NORMAL = "normal"
    FALLBACK = "fallback"
    DEGRADED = "degraded"


class ContextEngineSelectionSource(Enum):
    CONFIGURED = "configured"
    DEFAULT = "default"
    UNKNOWN = "unknown"


class ContextEngineOperation(Enum):
    AGENT_RUN = "agent-run"
    MANUAL_COMPACT = "manual-compact"
    SUBAGENT_SPAWN = "subagent-spawn"


class ContextEngineHostCapability(Enum):
    BOOTSTRAP = "bootstrap"
    ASSEMBLE_BEFORE_PROMPT = "assemble-before-prompt"
    AFTER_TURN = "after-turn"
    MAINTAIN = "maintain"
    COMPACT = "compact"
    RUNTIME_LLM_COMPLETE = "runtime-llm-complete"
    THREAD_BOOTSTRAP_PROJECTION = "thread-bootstrap-projection"


@dataclass(frozen=True)
class ContextEngineInfo:
    id: str
    name: str
    version: Optional[str] = None
    owns_compaction: bool = False
    turn_maintenance_mode: str = "foreground"
    host_requirements: Dict[str, List[str]] = field(default_factory=dict)


@dataclass(frozen=True)
class AssembleResult:
    messages: List[Dict[str, Any]]
    estimated_tokens: int
    system_prompt_addition: Optional[str] = None


@dataclass(frozen=True)
class CompactResult:
    ok: bool
    compacted: bool
    reason: Optional[str] = None
    summary: Optional[str] = None
    tokens_before: int = 0
    tokens_after: Optional[int] = None


@dataclass(frozen=True)
class IngestResult:
    ingested: bool


@dataclass(frozen=True)
class BootstrapResult:
    bootstrapped: bool
    imported_messages: int = 0
    reason: Optional[str] = None


@dataclass(frozen=True)
class SubagentSpawnPreparation:
    rollback: Any


@dataclass
class ContextEngineRuntimeSettings:
    schema_version: int = 1
    runtime_mode: ContextEngineRuntimeMode = ContextEngineRuntimeMode.NORMAL
    harness_id: Optional[str] = None
    runtime_id: Optional[str] = None
    model_requested: Optional[str] = None
    model_resolved: Optional[str] = None
    provider: Optional[str] = None
    family: Optional[str] = None
    selected_engine_id: Optional[str] = None
    selection_source: ContextEngineSelectionSource = ContextEngineSelectionSource.DEFAULT
    prompt_token_budget: Optional[int] = None
    max_output_tokens: Optional[int] = None
    fallback_reason: Optional[str] = None
    degraded_reason: Optional[str] = None


@runtime_checkable
class ContextEngine(Protocol):
    """Pluggable context management protocol (System 7 extension)."""

    @property
    def info(self) -> ContextEngineInfo: ...

    def bootstrap(self, params: Dict[str, Any]) -> BootstrapResult: ...

    def ingest(self, params: Dict[str, Any]) -> IngestResult: ...

    def assemble(self, params: Dict[str, Any]) -> AssembleResult: ...

    def compact(self, params: Dict[str, Any]) -> CompactResult: ...

    def maintain(self, params: Dict[str, Any]) -> Dict[str, Any]: ...

    def after_turn(self, params: Dict[str, Any]) -> None: ...

    def dispose(self) -> None: ...


class DefaultContextEngine:
    """
    Default context engine wrapping existing ContextWindow and ContextOptimizer.

    This preserves backward compatibility — existing code continues to work
    while new engines can be registered as alternatives.
    """

    def __init__(
        self,
        max_tokens: int = 128_000,
        reserve_tokens: int = 16_384,
    ) -> None:
        self._info = ContextEngineInfo(
            id="default",
            name="Default Context Engine",
            version="1.0.0",
            owns_compaction=False,
            turn_maintenance_mode="foreground",
        )
        self._max_tokens = max_tokens
        self._reserve_tokens = reserve_tokens
        self._lock = threading.RLock()
        self._sessions: Dict[str, List[Dict[str, Any]]] = {}

    @property
    def info(self) -> ContextEngineInfo:
        return self._info

    def bootstrap(self, params: Dict[str, Any]) -> BootstrapResult:
        session_id = params.get("session_id", "")
        with self._lock:
            if session_id not in self._sessions:
                self._sessions[session_id] = []
            imported = len(self._sessions[session_id])
        return BootstrapResult(
            bootstrapped=True,
            imported_messages=imported,
        )

    def ingest(self, params: Dict[str, Any]) -> IngestResult:
        session_id = params.get("session_id", "")
        message = params.get("message")
        if not message or not isinstance(message, dict):
            return IngestResult(ingested=False)
        with self._lock:
            if session_id not in self._sessions:
                self._sessions[session_id] = []
            self._sessions[session_id].append(message)
        return IngestResult(ingested=True)

    def assemble(self, params: Dict[str, Any]) -> AssembleResult:
        from runtime.memory.budget_config import DEFAULT_BUDGET
        session_id = params.get("session_id", "")
        token_budget = params.get("token_budget", self._max_tokens - self._reserve_tokens)
        memory_budget = params.get("memory_budget", DEFAULT_BUDGET.memory_recall)
        with self._lock:
            messages = list(self._sessions.get(session_id, []))
        estimated = sum(len(str(msg.get("content", ""))) // 4 for msg in messages)
        if estimated > token_budget:
            keep_ratio = token_budget / max(1, estimated)
            keep_count = max(1, int(len(messages) * keep_ratio))
            messages = messages[-keep_count:]
            estimated = sum(len(str(msg.get("content", ""))) // 4 for msg in messages)
        return AssembleResult(
            messages=messages,
            estimated_tokens=estimated,
        )

    def compact(self, params: Dict[str, Any]) -> CompactResult:
        from runtime.memory.compaction import CompactionManager, CompactionSettings
        session_id = params.get("session_id", "")
        force = params.get("force", False)
        with self._lock:
            messages = list(self._sessions.get(session_id, []))
        if not messages:
            return CompactResult(ok=True, compacted=False, reason="No messages to compact")
        manager = CompactionManager(
            settings=CompactionSettings(),
            context_window=self._max_tokens,
        )
        current_tokens = sum(len(str(msg.get("content", ""))) // 4 for msg in messages)
        if not force and not manager.should_compact(current_tokens):
            return CompactResult(
                ok=True,
                compacted=False,
                reason="Below compaction threshold",
                tokens_before=current_tokens,
            )

        summarize_fn = params.get("summarize_fn")
        if not summarize_fn:
            try:
                from runtime.memory.llm_summarizer import make_llm_summarizer
                summarize_fn = make_llm_summarizer()
            except Exception:
                pass

        result = manager.compact(messages, current_tokens, summarize_fn=summarize_fn)
        if result.is_ok:
            r = result.value
            return CompactResult(
                ok=True,
                compacted=True,
                summary=r.summary,
                tokens_before=r.tokens_before,
                tokens_after=r.tokens_after,
            )
        return CompactResult(ok=False, compacted=False, reason=result.error)

    def maintain(self, params: Dict[str, Any]) -> Dict[str, Any]:
        return {"changed": False, "bytes_freed": 0, "rewritten_entries": 0}

    def after_turn(self, params: Dict[str, Any]) -> None:
        """Run after each assistant turn — incremental compaction check."""
        session_id = params.get("session_id", "")
        with self._lock:
            messages = list(self._sessions.get(session_id, []))

        if not messages:
            return

        current_tokens = sum(
            len(str(msg.get("content", ""))) // 4 for msg in messages
        )

        from runtime.memory.compaction import CompactionManager, CompactionSettings
        manager = CompactionManager(
            settings=CompactionSettings(),
            context_window=self._max_tokens,
        )

        if manager.should_compact_soft(current_tokens):
            result = manager.compact_incremental(messages, current_tokens)
            if result.is_ok:
                r = result.value
                with self._lock:
                    self._sessions[session_id] = [
                        {"role": "system", "content": f"[Compacted summary]\n{r.summary}"},
                        *messages[1:],
                    ]

    def dispose(self) -> None:
        with self._lock:
            self._sessions.clear()


class ContextEngineRegistry:
    """Registry for pluggable context engines (System 7 extension)."""

    def __init__(self) -> None:
        self._engines: Dict[str, ContextEngine] = {}
        self._default: Optional[ContextEngine] = None
        self._lock = threading.RLock()

    def register(self, engine: ContextEngine) -> None:
        with self._lock:
            self._engines[engine.info.id] = engine
            if self._default is None:
                self._default = engine

    def unregister(self, engine_id: str) -> None:
        with self._lock:
            self._engines.pop(engine_id, None)
            if self._default and self._default.info.id == engine_id:
                self._default = next(iter(self._engines.values()), None)

    def get(self, engine_id: Optional[str] = None) -> Optional[ContextEngine]:
        with self._lock:
            if engine_id:
                return self._engines.get(engine_id)
            return self._default

    def list_engines(self) -> List[ContextEngineInfo]:
        with self._lock:
            return [e.info for e in self._engines.values()]


_default_registry: Optional[ContextEngineRegistry] = None


def get_default_registry() -> ContextEngineRegistry:
    global _default_registry
    if _default_registry is None:
        _default_registry = ContextEngineRegistry()
        _default_registry.register(DefaultContextEngine())
    return _default_registry
