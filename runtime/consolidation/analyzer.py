"""
runtime/consolidation/analyzer.py
EpisodeAnalyzer — analyzes historical episodes to identify successful patterns.

Uses EpisodicMemory.find_episodes() and semantic similarity for clustering.
"""

from __future__ import annotations

import hashlib
import math
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional, Set, Tuple

from runtime.memory.episodic import Episode, EpisodicMemory
from runtime.memory.semantic import EmbeddingGenerator, SemanticIndex


def _ep_description(ep: Episode) -> str:
    return getattr(ep, "description", None) or getattr(ep, "title", "")


def _ep_outcome(ep: Episode) -> Optional[str]:
    if hasattr(ep, "outcome"):
        return ep.outcome
    return ep.metadata.get("outcome") if hasattr(ep, "metadata") else None


def _ep_tags(ep: Episode) -> Set[str]:
    if hasattr(ep, "tags"):
        return ep.tags
    return set(ep.metadata.get("tags", [])) if hasattr(ep, "metadata") else set()


def _ep_events(ep: Episode) -> List[Any]:
    if hasattr(ep, "get_event_sequence"):
        return ep.get_event_sequence()
    return sorted(ep.events, key=lambda e: e.timestamp) if hasattr(ep, "events") else []


def _ep_duration_ms(ep: Episode) -> float:
    if hasattr(ep, "get_duration_seconds"):
        return ep.get_duration_seconds() * 1000
    if hasattr(ep, "start_time") and hasattr(ep, "end_time"):
        if ep.start_time and ep.end_time:
            return (ep.end_time - ep.start_time).total_seconds() * 1000
    return 0.0


@dataclass
class PatternCandidate:
    candidate_id: str
    task_pattern: str
    cluster_episodes: List[str]
    common_event_sequence: List[str]
    common_capabilities: List[str]
    common_decomposition: List[Any]
    success_rate: float
    avg_duration_ms: int
    avg_tokens: int
    variance_score: float


class EpisodeAnalyzer:
    """
    Analyzes historical episodes to identify successful execution patterns.

    Uses the existing EpisodicMemory.find_episodes() and
    semantic embeddings for clustering.
    """

    def __init__(
        self,
        episodic_memory: EpisodicMemory,
        semantic_index: SemanticIndex,
        min_episodes: int = 3,
        min_success_rate: float = 0.7,
    ) -> None:
        self._episodic = episodic_memory
        self._semantic = semantic_index
        self._min_episodes = min_episodes
        self._min_success_rate = min_success_rate
        self._embedding_gen = EmbeddingGenerator(dimensions=256)

    def analyze(
        self,
        since: Optional[datetime] = None,
        tags: Optional[Set[str]] = None,
    ) -> List[PatternCandidate]:
        """Analyze episodes and return pattern candidates."""
        successful = self._episodic.find_episodes(
            outcome="success", since=since, tags=tags
        )

        if len(successful) < self._min_episodes:
            return []

        clusters = self._cluster_by_similarity(successful)

        candidates = []
        for cluster in clusters:
            if len(cluster) >= self._min_episodes:
                candidate = self._extract_pattern(cluster)
                if candidate and candidate.success_rate >= self._min_success_rate:
                    candidates.append(candidate)

        return candidates

    def _cluster_by_similarity(
        self, episodes: List[Episode]
    ) -> List[List[Episode]]:
        """Cluster episodes by semantic similarity of their descriptions."""
        if not episodes:
            return []

        embeddings: List[Tuple[Episode, List[float]]] = []
        for ep in episodes:
            emb = self._embedding_gen.generate(_ep_description(ep))
            embeddings.append((ep, emb))

        clusters: List[List[Tuple[Episode, List[float]]]] = []
        threshold = 0.6

        for ep, emb in embeddings:
            assigned = False
            for cluster in clusters:
                centroid = self._centroid([e for _, e in cluster])
                sim = self._cosine_similarity(emb, centroid)
                if sim >= threshold:
                    cluster.append((ep, emb))
                    assigned = True
                    break
            if not assigned:
                clusters.append([(ep, emb)])

        return [
            [ep for ep, _ in cluster]
            for cluster in clusters
            if len(cluster) >= self._min_episodes
        ]

    def _extract_pattern(self, cluster: List[Episode]) -> Optional[PatternCandidate]:
        """Extract a pattern candidate from a cluster of similar episodes."""
        if len(cluster) < 2:
            return None

        event_sequences = [
            [e.event_type for e in _ep_events(ep)]
            for ep in cluster
        ]
        common_sequence = self._longest_common_subsequence(event_sequences)

        capability_sets: List[Set[str]] = []
        for ep in cluster:
            caps: Set[str] = set()
            for event in _ep_events(ep):
                if event.event_type == "action" and "capability" in event.data:
                    caps.add(event.data["capability"])
            capability_sets.append(caps)

        common_capabilities = (
            set.intersection(*capability_sets) if capability_sets else set()
        )

        success_rate = sum(
            1 for ep in cluster if _ep_outcome(ep) == "success"
        ) / len(cluster)

        durations = [_ep_duration_ms(ep) for ep in cluster]
        avg_duration = int(sum(durations) / len(durations)) if durations else 0

        variance = self._calculate_variance(cluster, common_sequence)

        candidate_id = f"pc-{hashlib.sha256(
            (common_sequence[0] if common_sequence else 'empty').encode()
        ).hexdigest()[:12]}"

        return PatternCandidate(
            candidate_id=candidate_id,
            task_pattern=_ep_description(cluster[0])[:200],
            cluster_episodes=[ep.episode_id for ep in cluster],
            common_event_sequence=common_sequence,
            common_capabilities=list(common_capabilities),
            common_decomposition=common_sequence,
            success_rate=success_rate,
            avg_duration_ms=avg_duration,
            avg_tokens=0,
            variance_score=variance,
        )

    def _centroid(self, vectors: List[List[float]]) -> List[float]:
        if not vectors:
            return [0.0] * self._embedding_gen.dimensions
        dim = len(vectors[0])
        centroid = [0.0] * dim
        for vec in vectors:
            for i in range(dim):
                centroid[i] += vec[i]
        n = len(vectors)
        return [c / n for c in centroid]

    def _cosine_similarity(self, a: List[float], b: List[float]) -> float:
        dot = sum(x * y for x, y in zip(a, b))
        mag_a = math.sqrt(sum(x * x for x in a))
        mag_b = math.sqrt(sum(y * y for y in b))
        if mag_a == 0 or mag_b == 0:
            return 0.0
        return dot / (mag_a * mag_b)

    def _longest_common_subsequence(
        self, sequences: List[List[str]]
    ) -> List[str]:
        if not sequences:
            return []
        if len(sequences) == 1:
            return sequences[0]

        def lcs_two(a: List[str], b: List[str]) -> List[str]:
            m, n = len(a), len(b)
            dp = [[[] for _ in range(n + 1)] for _ in range(m + 1)]
            for i in range(1, m + 1):
                for j in range(1, n + 1):
                    if a[i - 1] == b[j - 1]:
                        dp[i][j] = dp[i - 1][j - 1] + [a[i - 1]]
                    else:
                        dp[i][j] = dp[i - 1][j] if len(dp[i - 1][j]) >= len(dp[i][j - 1]) else dp[i][j - 1]
            return dp[m][n]

        result = sequences[0]
        for seq in sequences[1:]:
            result = lcs_two(result, seq)
        return result

    def _calculate_variance(
        self, cluster: List[Episode], common_sequence: List[str]
    ) -> float:
        if len(cluster) <= 1:
            return 0.0

        durations = [_ep_duration_ms(ep) / 1000 for ep in cluster]
        avg = sum(durations) / len(durations)
        variance = sum((d - avg) ** 2 for d in durations) / len(durations)
        return math.sqrt(variance) / (avg + 1e-9)
