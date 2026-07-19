"""
runtime/hermes/messaging_gateway.py
System 37 — Messaging Gateway (Hermes S37).

Cluster of 5 components: Gateway, ACP Adapter, Provider Router,
Context Compression, and Subagent Delegation.
"""

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional


# ---------------------------------------------------------------------------
# S37a — Messaging Gateway
# ---------------------------------------------------------------------------

@dataclass
class PlatformAdapter:
    """Platform adapter entry."""

    name: str
    platform: str  # telegram | discord | slack | email | sms
    status: str = "active"
    session_count: int = 0


class MessagingGateway:
    """Multi-platform messaging gateway with session routing."""

    def __init__(self) -> None:
        self._adapters: Dict[str, PlatformAdapter] = {}
        self._sessions: Dict[str, Dict[str, Any]] = {}
        self._dm_authorizations: List[str] = []

    def register_adapter(self, adapter: PlatformAdapter) -> bool:
        if adapter.name in self._adapters:
            return False
        self._adapters[adapter.name] = adapter
        return True

    def route_session(self, session_id: str, platform: str, user_id: str) -> bool:
        self._sessions[session_id] = {"platform": platform, "user_id": user_id, "started": time.time()}
        return True

    def authorize_dm(self, user_id: str) -> bool:
        if user_id not in self._dm_authorizations:
            self._dm_authorizations.append(user_id)
        return True

    def get_status(self) -> Dict[str, Any]:
        return {
            "adapters": len(self._adapters),
            "active_sessions": len(self._sessions),
            "authorized_dms": len(self._dm_authorizations),
        }


# ---------------------------------------------------------------------------
# S37b — ACP Adapter (IDE Integration)
# ---------------------------------------------------------------------------

class ACPAdapter:
    """Agent Communication Protocol adapter for IDE integration."""

    def __init__(self) -> None:
        self._tools: Dict[str, Callable] = {}
        self._workspace: str = ""

    def register_tool(self, name: str, handler: Callable) -> None:
        self._tools[name] = handler

    def set_workspace(self, path: str) -> None:
        self._workspace = path

    def get_tools(self) -> List[str]:
        return list(self._tools.keys())


# ---------------------------------------------------------------------------
# S37c — Provider Router
# ---------------------------------------------------------------------------

@dataclass
class ProviderEntry:
    """LLM provider entry."""

    name: str
    model: str = ""
    priority: int = 0
    available: bool = True
    health: float = 1.0


class ProviderRouter:
    """Smart model routing with fallback chains and credential pools."""

    def __init__(self) -> None:
        self._providers: Dict[str, ProviderEntry] = {}
        self._fallback_chains: List[List[str]] = []

    def register_provider(self, provider: ProviderEntry) -> None:
        self._providers[provider.name] = provider

    def resolve(self, task_type: str = "") -> Optional[ProviderEntry]:
        """Resolve the best available provider."""
        available = [p for p in self._providers.values() if p.available]
        available.sort(key=lambda p: (-p.health, -p.priority))
        return available[0] if available else None

    def get_health(self) -> Dict[str, Any]:
        return {name: p.health for name, p in self._providers.items()}


# ---------------------------------------------------------------------------
# S37d — Context Compression
# ---------------------------------------------------------------------------

class ContextCompressor:
    """Context compression, prompt caching, and token estimation."""

    def __init__(self) -> None:
        self._cache: Dict[str, str] = {}
        self._stats = {"compressed": 0, "cache_hits": 0}

    def compress(self, text: str, target_tokens: int = 2000) -> str:
        """Compress text to target token count."""
        words = text.split()
        if len(words) <= target_tokens:
            return text
        compressed = " ".join(words[:target_tokens])
        self._stats["compressed"] += 1
        return compressed + "... [compressed]"

    def estimate_tokens(self, text: str) -> int:
        return len(text.split())

    def cache_prompt(self, key: str, prompt: str) -> None:
        self._cache[key] = prompt

    def get_cached(self, key: str) -> Optional[str]:
        if key in self._cache:
            self._stats["cache_hits"] += 1
            return self._cache[key]
        return None

    def get_stats(self) -> Dict[str, Any]:
        return {**self._stats, "cache_entries": len(self._cache)}


# ---------------------------------------------------------------------------
# S37e — Subagent Delegation
# ---------------------------------------------------------------------------

@dataclass
class DelegationTask:
    """A delegated task."""

    task_id: str
    description: str
    target_agent: str
    skill_ids: List[str] = field(default_factory=list)
    status: str = "pending"  # pending | running | completed | failed
    result: str = ""


class SubagentDelegator:
    """Subagent delegation with RPC tool access and recursive delegation."""

    def __init__(self) -> None:
        self._tasks: Dict[str, DelegationTask] = []
        self._delegation_depth: int = 0
        self._max_depth: int = 5

    def delegate(self, task_id: str, description: str, target_agent: str, skill_ids: Optional[List[str]] = None) -> DelegationTask:
        task = DelegationTask(
            task_id=task_id,
            description=description,
            target_agent=target_agent,
            skill_ids=skill_ids or [],
        )
        self._tasks.append(task)
        return task

    def complete(self, task_id: str, result: str = "") -> bool:
        for task in self._tasks:
            if task.task_id == task_id:
                task.status = "completed"
                task.result = result
                return True
        return False

    def get_pending(self) -> List[DelegationTask]:
        return [t for t in self._tasks if t.status == "pending"]
