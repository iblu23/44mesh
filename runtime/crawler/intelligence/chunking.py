"""runtime/crawler/intelligence/chunking.py
Text chunking strategies for RAG ingestion.

System 40: Content Extraction Intelligence
"""

from __future__ import annotations

import re
from abc import ABC, abstractmethod
from typing import List, Optional


class ChunkingStrategy(ABC):
    """Abstract chunker: turns a text blob into a list of chunks."""

    @abstractmethod
    def chunk(self, text: str) -> List[str]:
        ...

    def __call__(self, text: str) -> List[str]:
        return self.chunk(text)


class IdentityChunking(ChunkingStrategy):
    """Single chunk — the whole text."""

    def chunk(self, text: str) -> List[str]:
        return [text] if text else []


class RegexChunking(ChunkingStrategy):
    """Split on a list of regex patterns (applied in order)."""

    def __init__(self, patterns: Optional[List[str]] = None) -> None:
        self.patterns = patterns or [r"\n\n"]

    def chunk(self, text: str) -> List[str]:
        chunks = [text]
        for pattern in self.patterns:
            new_chunks: List[str] = []
            for c in chunks:
                new_chunks.extend(re.split(pattern, c))
            chunks = [c for c in new_chunks if c]
        return chunks


class NlpSentenceChunking(ChunkingStrategy):
    """Sentence-aware chunking using nltk punkt (lazy import)."""

    def __init__(self, chunk_size: int = 1000) -> None:
        self.chunk_size = chunk_size

    def chunk(self, text: str) -> List[str]:
        try:
            from nltk.tokenize import sent_tokenize
            import nltk
            try:
                nltk.data.find("tokenizers/punkt")
            except LookupError:
                nltk.download("punkt", quiet=True)
            try:
                nltk.data.find("tokenizers/punkt_tab")
            except LookupError:
                nltk.download("punkt_tab", quiet=True)
        except Exception:
            sent_tokenize = None  # type: ignore[assignment]

        if sent_tokenize is None:
            return RegexChunking([r"[.!?]+\s+"]).chunk(text)

        sentences = sent_tokenize(text)
        chunks: List[str] = []
        current: List[str] = []
        size = 0
        for s in sentences:
            current.append(s)
            size += len(s)
            if size >= self.chunk_size:
                chunks.append(" ".join(current))
                current = []
                size = 0
        if current:
            chunks.append(" ".join(current))
        return chunks


class TopicSegmentationChunking(ChunkingStrategy):
    """Lightweight topic segmentation using spaCy (lazy import)."""

    def __init__(self, num_keywords: int = 3) -> None:
        self.num_keywords = num_keywords

    def chunk(self, text: str) -> List[str]:
        try:
            import spacy
            nlp = spacy.load("en_core_web_sm")
        except Exception:
            return RegexChunking([r"\n\n"]).chunk(text)

        doc = nlp(text)
        chunks: List[str] = []
        current: List[str] = []
        last_topic: List[str] = []
        for sent in doc.sents:
            tokens = [t.lemma_.lower() for t in sent if t.pos_ in ("NOUN", "PROPN")]
            topic = sorted(set(tokens), key=tokens.count, reverse=True)[: self.num_keywords]
            if topic and last_topic and not set(topic).intersection(last_topic):
                chunks.append(" ".join(current))
                current = []
            current.append(sent.text.strip())
            if topic:
                last_topic = topic
        if current:
            chunks.append(" ".join(current))
        return chunks


class FixedLengthWordChunking(ChunkingStrategy):
    """Split into N-word chunks with no overlap."""

    def __init__(self, chunk_size: int = 200) -> None:
        self.chunk_size = max(1, chunk_size)

    def chunk(self, text: str) -> List[str]:
        words = text.split()
        return [
            " ".join(words[i : i + self.chunk_size])
            for i in range(0, len(words), self.chunk_size)
        ]


class SlidingWindowChunking(ChunkingStrategy):
    """Sliding window of N words with K-word overlap."""

    def __init__(self, chunk_size: int = 200, overlap: int = 50) -> None:
        self.chunk_size = max(1, chunk_size)
        self.overlap = max(0, min(overlap, self.chunk_size - 1))

    def chunk(self, text: str) -> List[str]:
        words = text.split()
        if not words:
            return []
        step = self.chunk_size - self.overlap
        return [
            " ".join(words[i : i + self.chunk_size])
            for i in range(0, len(words), step)
        ]


class OverlappingWindowChunking(SlidingWindowChunking):
    """Alias for SlidingWindowChunking with a required overlap."""

    def __init__(self, chunk_size: int = 200, overlap: int = 50) -> None:
        super().__init__(chunk_size=chunk_size, overlap=overlap)
