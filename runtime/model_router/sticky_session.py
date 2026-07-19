"""
runtime/model_router/sticky_session.py
System 26 — Sticky Session Manager (from freellmapi).

Keeps multi-turn conversations on the same model for 30 minutes
to avoid hallucination spikes from mid-conversation model switches.
"""

from __future__ import annotations

import time
import uuid
import threading
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class StickySession:
    session_id: str
    model_id: str
    provider: str
    created_at: float
    last_used: float
    ttl_seconds: float = 1800.0
    turn_count: int = 0

    @property
    def expired(self) -> bool:
        return time.time() - self.last_used > self.ttl_seconds

    @property
    def age_seconds(self) -> float:
        return time.time() - self.created_at


class StickySessionManager:
    def __init__(self, default_ttl: float = 1800.0, cleanup_interval: float = 60.0):
        self._default_ttl = default_ttl
        self._cleanup_interval = cleanup_interval
        self._lock = threading.Lock()
        self._sessions: Dict[str, StickySession] = {}
        self._conversation_map: Dict[str, str] = {}
        self._timer: Optional[threading.Timer] = None
        self._running = False

    def start(self) -> None:
        if self._running:
            return
        self._running = True
        self._schedule_cleanup()

    def stop(self) -> None:
        self._running = False
        if self._timer:
            self._timer.cancel()
            self._timer = None

    def _schedule_cleanup(self) -> None:
        if not self._running:
            return
        self._timer = threading.Timer(self._cleanup_interval, self._cleanup)
        self._timer.daemon = True
        self._timer.start()

    def _cleanup(self) -> None:
        now = time.time()
        with self._lock:
            expired = [
                sid for sid, s in self._sessions.items() if s.expired
            ]
            for sid in expired:
                del self._sessions[sid]
            conv_expired = [
                cid for cid, sid in self._conversation_map.items()
                if sid in expired or sid not in self._sessions
            ]
            for cid in conv_expired:
                del self._conversation_map[cid]
            if expired:
                pass  # logger.debug would go here
        self._schedule_cleanup()

    def create_session(
        self, conversation_id: str, model_id: str, provider: str,
        ttl: Optional[float] = None,
    ) -> StickySession:
        now = time.time()
        session = StickySession(
            session_id=str(uuid.uuid4()),
            model_id=model_id,
            provider=provider,
            created_at=now,
            last_used=now,
            ttl_seconds=ttl or self._default_ttl,
        )
        with self._lock:
            self._sessions[session.session_id] = session
            self._conversation_map[conversation_id] = session.session_id
        return session

    def get_session(self, conversation_id: str) -> Optional[StickySession]:
        with self._lock:
            sid = self._conversation_map.get(conversation_id)
            if not sid:
                return None
            session = self._sessions.get(sid)
            if not session or session.expired:
                if sid in self._sessions:
                    del self._sessions[sid]
                if conversation_id in self._conversation_map:
                    del self._conversation_map[conversation_id]
                return None
            return session

    def touch_session(self, conversation_id: str) -> None:
        with self._lock:
            sid = self._conversation_map.get(conversation_id)
            if sid and sid in self._sessions:
                self._sessions[sid].last_used = time.time()
                self._sessions[sid].turn_count += 1

    def get_or_create(
        self, conversation_id: str, model_id: str, provider: str,
        ttl: Optional[float] = None,
    ) -> StickySession:
        session = self.get_session(conversation_id)
        if session:
            self.touch_session(conversation_id)
            return session
        return self.create_session(conversation_id, model_id, provider, ttl)

    def release_session(self, conversation_id: str) -> None:
        with self._lock:
            sid = self._conversation_map.pop(conversation_id, None)
            if sid:
                self._sessions.pop(sid, None)

    def get_stats(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "active_sessions": len(self._sessions),
                "active_conversations": len(self._conversation_map),
                "default_ttl_seconds": self._default_ttl,
            }
