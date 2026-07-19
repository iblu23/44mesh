"""
runtime/memory/episodic.py
Episodic memory for event sequences and execution traces.

Implements:
- Event sequence storage
- Episode construction from events
- Temporal querying and replay
- Causal relationship tracking
- Experience replay for learning
"""

from __future__ import annotations

import json
import logging
import threading
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

from runtime.interfaces import Result


# =============================================================================
# Event Record
# =============================================================================

class EventRecord:
    """A single event in an episode."""

    def __init__(
        self,
        event_id: str = "",
        event_type: str = "",
        timestamp: Optional[datetime] = None,
        correlation_id: str = "",
        agent_id: Optional[str] = None,
        task_id: Optional[str] = None,
        description: str = "",
        data: Optional[Dict[str, Any]] = None,
        causality: Optional[Set[str]] = None,
        **kwargs: Any,
    ) -> None:
        # Handle positional compatibility: EventRecord(id, type, timestamp, data, correlation_id)
        # Detect: 4th arg is a dict (should be data, not correlation_id)
        if isinstance(correlation_id, dict) and data is None:
            data = correlation_id
            correlation_id = agent_id if isinstance(agent_id, str) else ""
            agent_id = None

        self.event_id = event_id
        self.event_type = event_type
        self.timestamp = timestamp or datetime.now(timezone.utc)
        self.correlation_id = correlation_id
        self.agent_id = agent_id
        self.task_id = task_id
        self.description = description
        self.data = data or {}
        self.causality = causality or set()

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "event_id": self.event_id,
            "event_type": self.event_type,
            "timestamp": self.timestamp.isoformat(),
            "correlation_id": self.correlation_id,
            "agent_id": self.agent_id,
            "task_id": self.task_id,
            "description": self.description,
            "data": self.data,
            "causality": list(self.causality),
        }

    @staticmethod
    def from_dict(data: Dict[str, Any]) -> "EventRecord":
        """Create from dictionary."""
        return EventRecord(
            event_id=data["event_id"],
            event_type=data["event_type"],
            timestamp=datetime.fromisoformat(data["timestamp"]),
            correlation_id=data["correlation_id"],
            agent_id=data.get("agent_id"),
            task_id=data.get("task_id"),
            description=data.get("description", ""),
            data=data.get("data", {}),
            causality=set(data.get("causality", [])),
        )


# =============================================================================
# Episode
# =============================================================================

class Episode:
    """A sequence of related events forming an experience."""

    def __init__(
        self,
        episode_id: str = "",
        correlation_id: str = "",
        description: str = "",
        events: Optional[List[EventRecord]] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        metadata: Optional[Dict[str, Any]] = None,
        outcome: Optional[str] = None,
        tags: Optional[Set[str]] = None,
        title: Optional[str] = None,
        **kwargs: Any,
    ) -> None:
        # Handle positional compatibility: Episode(id, title, events, start, end, metadata)
        # Detect: description is a list (should be events) and events is a datetime (should be start_time)
        if isinstance(description, list) and isinstance(events, datetime):
            # Old positional order: (id, title, events, start, end, metadata)
            old_events = description
            old_start = events
            old_end = start_time
            old_meta = end_time if isinstance(end_time, dict) else {}
            description = correlation_id
            correlation_id = ""
            events = old_events
            start_time = old_start
            end_time = old_end
            metadata = old_meta

        if title is not None:
            description = title

        self.episode_id = episode_id
        self.correlation_id = correlation_id
        self.description = description
        self.events = events or []
        self.start_time = start_time
        self.end_time = end_time
        self.outcome = outcome
        self.metadata = metadata or {}
        self.tags = tags or set()

    @property
    def title(self) -> str:
        """Compatibility alias for description."""
        return self.description

    def add_event(self, event: EventRecord) -> None:
        """Add an event to the episode."""
        self.events.append(event)
        self.events.sort(key=lambda e: e.timestamp)

        # Update times
        if not self.start_time or event.timestamp < self.start_time:
            self.start_time = event.timestamp
        if not self.end_time or event.timestamp > self.end_time:
            self.end_time = event.timestamp

    def get_duration_seconds(self) -> float:
        """Get episode duration."""
        if not self.start_time or not self.end_time:
            return 0.0
        return (self.end_time - self.start_time).total_seconds()

    def get_event_sequence(self) -> List[EventRecord]:
        """Get events in chronological order."""
        return sorted(self.events, key=lambda e: e.timestamp)

    def find_events_by_type(self, event_type: str) -> List[EventRecord]:
        """Find events of a specific type."""
        return [e for e in self.events if e.event_type == event_type]

    def get_causal_chain(self, event_id: str) -> List[EventRecord]:
        """Get causal chain leading to an event."""
        event_map = {e.event_id: e for e in self.events}
        chain = []

        def trace_back(eid: str, visited: Set[str]) -> None:
            if eid in visited or eid not in event_map:
                return
            visited.add(eid)
            event = event_map[eid]
            chain.append(event)
            for cause_id in event.causality:
                trace_back(cause_id, visited)

        trace_back(event_id, set())
        return list(reversed(chain))

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "episode_id": self.episode_id,
            "correlation_id": self.correlation_id,
            "description": self.description,
            "events": [e.to_dict() for e in self.events],
            "start_time": self.start_time.isoformat() if self.start_time else None,
            "end_time": self.end_time.isoformat() if self.end_time else None,
            "outcome": self.outcome,
            "metadata": self.metadata,
            "tags": list(self.tags),
        }

    @staticmethod
    def from_dict(data: Dict[str, Any]) -> "Episode":
        """Create from dictionary."""
        episode = Episode(
            episode_id=data["episode_id"],
            correlation_id=data["correlation_id"],
            description=data["description"],
            events=[EventRecord.from_dict(e) for e in data.get("events", [])],
            outcome=data.get("outcome"),
            metadata=data.get("metadata", {}),
            tags=set(data.get("tags", [])),
        )
        if data.get("start_time"):
            episode.start_time = datetime.fromisoformat(data["start_time"])
        if data.get("end_time"):
            episode.end_time = datetime.fromisoformat(data["end_time"])
        return episode


# =============================================================================
# Episodic Buffer
# =============================================================================

class EpisodicBuffer:
    """Buffer for accumulating events before episode formation."""

    def __init__(self, max_buffer_size: int = 1000, max_events: Optional[int] = None) -> None:
        self.max_size = max_events if max_events is not None else max_buffer_size
        self._events: List[EventRecord] = []
        self._lock = threading.RLock()

    @property
    def max_events(self) -> int:
        """Compatibility alias for max_size."""
        return self.max_size

    def __iter__(self):
        return iter(self._events.copy())

    def __len__(self):
        return len(self._events)

    @property
    def events(self) -> List[EventRecord]:
        """Get all events in buffer."""
        return self.get_events()

    def add_event(self, event: EventRecord) -> None:
        """Compatibility alias for append."""
        self.append(event)

    def append(self, event: EventRecord) -> None:
        """Add event to buffer."""
        with self._lock:
            self._events.append(event)

            # Trim if needed
            if len(self._events) > self.max_size:
                self._events = self._events[-self.max_size:]

    def get_events(
        self,
        correlation_id: Optional[str] = None,
        since: Optional[datetime] = None,
    ) -> List[EventRecord]:
        """Get events from buffer."""
        with self._lock:
            events = self._events.copy()

        if correlation_id:
            events = [e for e in events if e.correlation_id == correlation_id]

        if since:
            events = [e for e in events if e.timestamp >= since]

        return events

    def clear(self) -> None:
        """Clear the buffer."""
        with self._lock:
            self._events.clear()

    def to_episode(
        self,
        correlation_id: str,
        description: str,
        outcome: Optional[str] = None,
    ) -> Episode:
        """Convert buffered events to an episode."""
        import uuid

        events = self.get_events(correlation_id=correlation_id)

        episode_id = f"ep-{correlation_id}" if correlation_id else f"ep-{uuid.uuid4().hex[:12]}"

        episode = Episode(
            episode_id=episode_id,
            correlation_id=correlation_id,
            description=description,
            events=events,
            outcome=outcome,
        )

        return episode


# =============================================================================
# Episodic Memory
# =============================================================================

@dataclass
class EpisodicTTLConfig:
    """TTL eviction policy for episodic memory based on importance."""
    low_importance_ttl: timedelta = timedelta(hours=24)
    medium_importance_ttl: timedelta = timedelta(days=7)
    high_importance_ttl: timedelta = timedelta(days=30)


class EpisodicMemory:
    """Long-term episodic memory storage."""

    def __init__(
        self,
        persist_dir: Optional[Path] = None,
        ttl_config: Optional[EpisodicTTLConfig] = None,
    ) -> None:
        self.persist_dir = persist_dir
        self._episodes: Dict[str, Episode] = {}
        self._buffer = EpisodicBuffer()
        self._lock = threading.RLock()
        self._ttl_config = ttl_config or EpisodicTTLConfig()

        if persist_dir:
            self._load()

    def record_event(
        self,
        event_type: str,
        correlation_id: str,
        description: str,
        agent_id: Optional[str] = None,
        task_id: Optional[str] = None,
        data: Optional[Dict[str, Any]] = None,
        causality: Optional[Set[str]] = None,
    ) -> EventRecord:
        """Record an event to the buffer."""
        import uuid

        event = EventRecord(
            event_id=f"evt-{uuid.uuid4().hex[:12]}",
            event_type=event_type,
            timestamp=datetime.now(timezone.utc),
            correlation_id=correlation_id,
            agent_id=agent_id,
            task_id=task_id,
            description=description,
            data=data or {},
            causality=causality or set(),
        )

        self._buffer.append(event)
        return event

    def create_episode(
        self,
        correlation_id: str,
        description: str = "",
        outcome: Optional[str] = None,
        tags: Optional[Set[str]] = None,
        events: Optional[List[EventRecord]] = None,
        title: Optional[str] = None,
    ) -> Episode:
        """Create an episode from buffered events.

        Compatibility: accepts (title, events_list) as positional args,
        or (correlation_id, description) as the richer API.
        """
        # Detect old positional API: create_episode("Title", [events])
        # If 2nd arg is a list, it's events not description
        if isinstance(description, list):
            old_events = description
            description = correlation_id
            correlation_id = ""
            # Inject events directly into buffer
            for evt in old_events:
                self._buffer.append(evt)
        elif title is not None:
            description = title

        episode = self._buffer.to_episode(correlation_id, description, outcome)

        if tags:
            episode.tags = tags

        with self._lock:
            self._episodes[episode.episode_id] = episode
            self._persist()

        return episode

    def get_episode(self, episode_id: str) -> Optional[Episode]:
        """Retrieve an episode by ID."""
        with self._lock:
            return self._episodes.get(episode_id)

    def find_episodes(
        self,
        tags: Optional[Set[str]] = None,
        outcome: Optional[str] = None,
        since: Optional[datetime] = None,
    ) -> List[Episode]:
        """Find episodes matching criteria."""
        with self._lock:
            episodes = list(self._episodes.values())

        if tags:
            episodes = [ep for ep in episodes if tags.issubset(ep.tags)]

        if outcome:
            episodes = [ep for ep in episodes if ep.outcome == outcome]

        if since:
            episodes = [ep for ep in episodes if ep.start_time and ep.start_time >= since]

        return episodes

    def get_similar_episodes(
        self,
        description_query: str,
        top_k: int = 5,
    ) -> List[Tuple[Episode, float]]:
        """Find episodes with similar descriptions using simple keyword matching."""
        query_words = set(description_query.lower().split())

        scored: List[Tuple[Episode, float]] = []

        with self._lock:
            for episode in self._episodes.values():
                ep_words = set(episode.description.lower().split())

                if not ep_words:
                    continue

                # Jaccard similarity
                intersection = len(query_words & ep_words)
                union = len(query_words | ep_words)

                if union > 0:
                    similarity = intersection / union
                    if similarity > 0.1:  # Minimum threshold
                        scored.append((episode, similarity))

        scored.sort(key=lambda x: x[1], reverse=True)
        return scored[:top_k]

    def replay_episode(
        self,
        episode_id: str,
    ) -> Optional[List[EventRecord]]:
        """Replay an episode's event sequence."""
        episode = self.get_episode(episode_id)
        if not episode:
            return None

        return episode.get_event_sequence()

    def retrieve_episodes(self, limit: int = 10) -> List[Episode]:
        """Retrieve recent episodes (compatibility method)."""
        with self._lock:
            episodes = sorted(
                self._episodes.values(),
                key=lambda ep: ep.start_time or datetime.min,
                reverse=True,
            )
        return episodes[:limit]

    def extract_patterns(
        self,
        event_types: List[str],
        min_occurrences: int = 3,
    ) -> List[Dict[str, Any]]:
        """Extract recurring event patterns across episodes."""
        patterns: Dict[str, int] = {}

        with self._lock:
            for episode in self._episodes.values():
                # Get sequence of event types in this episode
                sequence = [e.event_type for e in episode.get_event_sequence()]

                # Look for the pattern
                for i in range(len(sequence) - len(event_types) + 1):
                    if sequence[i:i+len(event_types)] == event_types:
                        pattern_key = "->".join(event_types)
                        patterns[pattern_key] = patterns.get(pattern_key, 0) + 1

        # Filter by minimum occurrences
        return [
            {"pattern": p, "occurrences": c}
            for p, c in patterns.items()
            if c >= min_occurrences
        ]

    def get_learning_samples(
        self,
        outcome: str = "success",
        limit: int = 10,
    ) -> List[Episode]:
        """Get episodes for experience replay learning."""
        episodes = self.find_episodes(outcome=outcome)

        # Sort by recency and diversity
        episodes.sort(
            key=lambda ep: ep.start_time or datetime.min,
            reverse=True,
        )

        return episodes[:limit]

    def evict_expired(self) -> int:
        """Remove episodes past their TTL based on importance."""
        now = datetime.now(timezone.utc)
        evicted = 0
        with self._lock:
            for episode in list(self._episodes.values()):
                importance = episode.metadata.get("importance", 0.5)
                if importance >= 0.8:
                    ttl = self._ttl_config.high_importance_ttl
                elif importance >= 0.5:
                    ttl = self._ttl_config.medium_importance_ttl
                else:
                    ttl = self._ttl_config.low_importance_ttl

                age = now - (episode.start_time or now)
                if age > ttl:
                    del self._episodes[episode.episode_id]
                    evicted += 1
            if evicted > 0:
                self._persist()
        return evicted

    def _persist(self) -> None:
        """Persist episodes to disk."""
        if not self.persist_dir:
            return

        self.persist_dir.mkdir(parents=True, exist_ok=True)

        with self._lock:
            episodes = [ep.to_dict() for ep in self._episodes.values()]

        with open(self.persist_dir / "episodes.json", "w") as f:
            json.dump(episodes, f, indent=2)

    def _load(self) -> None:
        """Load episodes from disk."""
        if not self.persist_dir:
            return

        episodes_file = self.persist_dir / "episodes.json"
        if not episodes_file.exists():
            return

        try:
            with open(episodes_file, "r") as f:
                episodes = json.load(f)

            for data in episodes:
                episode = Episode.from_dict(data)
                self._episodes[episode.episode_id] = episode
        except Exception as exc:
            logging.warning("Episodic memory load failed: %s", exc)

    def get_stats(self) -> Dict[str, Any]:
        """Get episodic memory statistics."""
        with self._lock:
            total_episodes = len(self._episodes)

            outcomes: Dict[str, int] = {}
            for ep in self._episodes.values():
                out = ep.outcome or "unknown"
                outcomes[out] = outcomes.get(out, 0) + 1

            total_events = sum(len(ep.events) for ep in self._episodes.values())

        return {
            "total_episodes": total_episodes,
            "total_events": total_events,
            "outcomes": outcomes,
            "buffered_events": len(self._buffer.get_events()),
        }
