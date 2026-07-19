"""
runtime/consolidation/extractor.py
PatternExtractor — extracts common execution patterns from episode clusters.
"""

from __future__ import annotations

import hashlib
import math
from typing import List, Optional, Set

from runtime.consolidation.analyzer import PatternCandidate, _ep_description, _ep_events, _ep_outcome, _ep_duration_ms
from runtime.memory.episodic import Episode
from runtime.memory.templates import TemplateStep


class PatternExtractor:
    """
    Extracts common execution patterns from a cluster of similar episodes.
    """

    def extract(
        self, cluster: List[Episode]
    ) -> Optional[PatternCandidate]:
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
            for event in ep.events:
                if event.event_type == "action" and "capability" in event.data:
                    caps.add(event.data["capability"])
            capability_sets.append(caps)

        common_capabilities = (
            set.intersection(*capability_sets) if capability_sets else set()
        )

        steps = self._build_template_steps(common_sequence, cluster)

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
            common_decomposition=[s.description for s in steps],
            success_rate=success_rate,
            avg_duration_ms=avg_duration,
            avg_tokens=0,
            variance_score=variance,
        )

    def _build_template_steps(
        self, common_sequence: List[str], cluster: List[Episode]
    ) -> List[TemplateStep]:
        steps = []
        for i, event_type in enumerate(common_sequence):
            avg_dur = int(
                sum(_ep_duration_ms(ep) for ep in cluster) / max(len(cluster), 1)
                / max(len(common_sequence), 1)
            )
            steps.append(TemplateStep(
                step_index=i,
                description=event_type,
                required_capabilities=[],
                estimated_tokens=500,
                estimated_duration_ms=avg_dur,
                dependencies=list(range(i)),
                execution_mode="sequential" if i == 0 else "parallel",
            ))
        return steps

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
