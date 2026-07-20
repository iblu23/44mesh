"""
runtime/bridge/embedder_client.py
Thin wrapper around core.utils.stable_text_embedding.

Critical: must use the SAME embedder as the existing 691 skills in
skills/skills.json so cosine similarity in SkillRegistry.select_skills()
stays meaningful. Do NOT re-implement or substitute.
"""

from __future__ import annotations

from typing import List

from core.utils import stable_text_embedding, HybridEmbedder


class EmbedderClient:
    """Deterministic 256D embedder backed by core.utils.stable_text_embedding."""

    def __init__(self) -> None:
        self._hybrid = HybridEmbedder(use_external=False)

    def embed(self, text: str) -> List[float]:
        """Return a 256-dim float vector for the given text."""
        return self._hybrid.embed(text, force_local=True)

    def embed_many(self, texts: List[str]) -> List[List[float]]:
        return [self.embed(t) for t in texts]


__all__ = ["EmbedderClient"]
