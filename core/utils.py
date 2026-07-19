"""Core utilities for ALIEN mesh.

Provides deterministic text embeddings, logging with correlation IDs,
and shared constants for skill routing and orchestration.
"""

from __future__ import annotations

import hashlib
import logging
import math
import threading
import uuid
from typing import Any, Callable, Dict, List, Optional, Tuple

# =============================================================================
# Constants
# =============================================================================

_SKILL_EMBEDDING_DIMENSIONS = 256
_SEMANTIC_MIN_SCORE = 0.08
_MAX_SKILL_RESULTS = 12
_KEYWORD_BOOST_WEIGHT = 0.3

# =============================================================================
# Logging with correlation IDs
# =============================================================================

_CORRELATION_ID: threading.local = threading.local()


def _get_correlation_id() -> str:
    """Get or create a correlation ID for the current thread."""
    cid = getattr(_CORRELATION_ID, "value", None)
    if cid is None:
        cid = uuid.uuid4().hex[:12]
        _CORRELATION_ID.value = cid
    return cid


def set_correlation_id(cid: str) -> None:
    """Set the correlation ID for the current thread."""
    _CORRELATION_ID.value = cid


class _CorrelationFilter(logging.Filter):
    """Logging filter that adds correlation ID to log records."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.correlation_id = _get_correlation_id()  # type: ignore[attr-defined]
        return True


# Configure logger with correlation ID support
_handler = logging.StreamHandler()
_handler.setFormatter(
    logging.Formatter("[%(asctime)s %(levelname)s %(correlation_id)s] %(name)s: %(message)s")
)
_handler.addFilter(_CorrelationFilter())

logger = logging.getLogger("alien")
logger.setLevel(logging.INFO)
logger.addHandler(_handler)


# =============================================================================
# Deterministic Text Embeddings
# =============================================================================


def stable_text_embedding(text: str, dimensions: int = _SKILL_EMBEDDING_DIMENSIONS) -> List[float]:
    """Generate deterministic embedding for text using hash-based approach.
    
    This creates a stable, reproducible 256-dimensional vector from any text
    without requiring external ML models or API calls. The embedding is
    deterministic: the same text always produces the same vector.
    
    Args:
        text: Input text to embed
        dimensions: Output vector dimension (default: 256)
        
    Returns:
        List of floats representing the embedding vector
        
    Note:
        This is a simplified hash-based embedding for local operation.
        For production semantic similarity, consider external embeddings.
    """
    if not text:
        return [0.0] * dimensions
    
    # Normalize text
    normalized = text.lower().strip()
    
    # Create multiple hash values using different seeds
    hash_values = []
    for i in range(dimensions):
        # Use different hash seeds for each dimension
        seed = f"{normalized}_{i}".encode("utf-8")
        hash_val = hashlib.sha256(seed).hexdigest()
        # Convert hex to float in range [-1, 1]
        float_val = (int(hash_val[:8], 16) / 0xFFFFFFFF) * 2 - 1
        hash_values.append(float_val)
    
    return hash_values


def cosine_similarity(vec1: List[float], vec2: List[float]) -> float:
    """Calculate cosine similarity between two vectors.
    
    Args:
        vec1: First vector
        vec2: Second vector
        
    Returns:
        Cosine similarity score between -1 and 1
    """
    if len(vec1) != len(vec2):
        raise ValueError(f"Vector dimension mismatch: {len(vec1)} vs {len(vec2)}")
    
    dot_product = sum(a * b for a, b in zip(vec1, vec2))
    magnitude1 = math.sqrt(sum(a * a for a in vec1))
    magnitude2 = math.sqrt(sum(b * b for b in vec2))
    
    if magnitude1 == 0 or magnitude2 == 0:
        return 0.0
    
    return dot_product / (magnitude1 * magnitude2)


# =============================================================================
# Hybrid Embedder
# =============================================================================


class HybridEmbedder:
    """Hybrid embedding system combining local and external embeddings.
    
    This class provides a flexible embedding strategy that can use:
    - Local deterministic embeddings (stable, no API calls)
    - External ML embeddings (higher quality, requires API)
    - Hybrid approach with fallback
    
    Attributes:
        use_external: Whether to use external embeddings when available
        external_fn: Optional external embedding function
        dimensions: Embedding dimension
    """
    
    def __init__(
        self,
        use_external: bool = False,
        external_fn: Optional[Callable[[str], List[float]]] = None,
        dimensions: int = _SKILL_EMBEDDING_DIMENSIONS,
    ) -> None:
        """Initialize hybrid embedder.
        
        Args:
            use_external: If True, try external embeddings first
            external_fn: External embedding function (e.g., from OpenAI, etc.)
            dimensions: Embedding dimension
        """
        self._use_external = use_external
        self._external_fn = external_fn
        self._dimensions = dimensions
        self._cache: Dict[str, List[float]] = {}
        self._lock = threading.Lock()
    
    def embed(self, text: str, force_local: bool = False) -> List[float]:
        """Generate embedding for text.
        
        Args:
            text: Input text
            force_local: If True, use local embedding even if external available
            
        Returns:
            Embedding vector
        """
        if not text:
            return [0.0] * self._dimensions
        
        # Check cache
        cache_key = f"{text}_{force_local}"
        with self._lock:
            if cache_key in self._cache:
                return self._cache[cache_key]
        
        # Generate embedding
        if self._use_external and self._external_fn and not force_local:
            try:
                vector = self._external_fn(text)
                if len(vector) == self._dimensions:
                    with self._lock:
                        self._cache[cache_key] = vector
                    return vector
            except Exception:
                # Fallback to local on error
                pass
        
        # Use local deterministic embedding
        vector = stable_text_embedding(text, self._dimensions)
        with self._lock:
            self._cache[cache_key] = vector
        
        return vector
    
    def clear_cache(self) -> None:
        """Clear embedding cache."""
        with self._lock:
            self._cache.clear()
