"""
runtime/memory/embeddings.py
GPU-accelerated batch embedding inference with sentence-transformers.

Optimization from OPTIMIZATION_AUDIT_REPORT.md:
- Embedding generation: CPU-only, sequential -> GPU batch inference (5-10x speedup)
- Uses sentence-transformers with CUDA for semantic memory embeddings
"""

from __future__ import annotations

import logging
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

# =============================================================================
# GPU Detection & Backend
# =============================================================================

_GPU_AVAILABLE: Optional[bool] = None
_TORCH: Any = None
_SENTENCE_TRANSFORMERS: Any = None
_DEVICE: str = "cpu"
_MODEL: Any = None
_MODEL_LOCK = threading.Lock()
_MODEL_NAME: str = "sentence-transformers/all-MiniLM-L6-v2"
_MODEL_DIMENSIONS: int = 384


def _try_import_dependencies() -> bool:
    """Try to import PyTorch and sentence-transformers."""
    global _TORCH, _SENTENCE_TRANSFORMERS, _GPU_AVAILABLE, _DEVICE
    
    if _TORCH is not None:
        return _GPU_AVAILABLE or False
    
    try:
        import torch
        _TORCH = torch
        
        cuda_available = torch.cuda.is_available()
        _GPU_AVAILABLE = cuda_available
        _DEVICE = "cuda" if cuda_available else "cpu"
        
        if cuda_available:
            device_count = torch.cuda.device_count()
            device_names = [torch.cuda.get_device_name(i) for i in range(device_count)]
            logger.info(
                f"GPU acceleration enabled: {device_count} device(s) - {', '.join(device_names)}"
            )
        else:
            logger.info("GPU not available, using CPU fallback")
        
        try:
            import sentence_transformers
            _SENTENCE_TRANSFORMERS = sentence_transformers
        except ImportError:
            logger.warning("sentence-transformers not installed, GPU embeddings disabled")
            _GPU_AVAILABLE = False
            
        return _GPU_AVAILABLE
        
    except ImportError:
        _GPU_AVAILABLE = False
        _DEVICE = "cpu"
        logger.info("PyTorch not installed, GPU acceleration disabled")
        return False
    except Exception as e:
        _GPU_AVAILABLE = False
        _DEVICE = "cpu"
        logger.warning(f"GPU detection failed: {e}")
        return False


def is_gpu_available() -> bool:
    """Check if GPU acceleration is available."""
    _try_import_dependencies()
    return _GPU_AVAILABLE or False


def get_device() -> str:
    """Get current compute device."""
    _try_import_dependencies()
    return _DEVICE


# =============================================================================
# Embedding Backends
# =============================================================================

class EmbeddingBackend:
    """Base class for embedding backends."""
    
    def __init__(self, dimensions: int = 256) -> None:
        self.dimensions = dimensions
    
    def generate(self, text: str) -> List[float]:
        raise NotImplementedError
    
    def generate_batch(self, texts: List[str]) -> List[List[float]]:
        raise NotImplementedError
    
    def similarity(self, a: List[float], b: List[float]) -> float:
        import math
        dot = sum(x * y for x, y in zip(a, b))
        mag_a = math.sqrt(sum(x * x for x in a))
        mag_b = math.sqrt(sum(x * x for x in b))
        if mag_a == 0 or mag_b == 0:
            return 0.0
        return dot / (mag_a * mag_b)


class CPUEmbeddingBackend(EmbeddingBackend):
    """CPU-based deterministic embedding (fallback)."""
    
    def __init__(self, dimensions: int = 256) -> None:
        super().__init__(dimensions)
        self._cache: Dict[str, List[float]] = {}
        self._lock = threading.Lock()
    
    def generate(self, text: str) -> List[float]:
        if text in self._cache:
            return self._cache[text]
        
        import hashlib
        import re
        
        features = re.findall(r"[a-z0-9_]+", text.lower())
        if len(features) > 1:
            features.extend(
                f"{features[i]}::{features[i+1]}"
                for i in range(len(features) - 1)
            )
        
        vector = [0.0] * self.dimensions
        for feature in features:
            digest = hashlib.sha256(feature.encode("utf-8")).digest()
            weight = 1.0 + min(len(feature), 24) / 24.0
            
            for offset in range(0, 8, 2):
                idx = int.from_bytes(digest[offset:offset+2], "big") % self.dimensions
                sign = 1.0 if digest[offset + 8] % 2 == 0 else -1.0
                vector[idx] += sign * weight
        
        import math
        magnitude = math.sqrt(sum(v * v for v in vector))
        if magnitude > 0:
            vector = [round(v / magnitude, 6) for v in vector]
        
        with self._lock:
            self._cache[text] = vector
        
        return vector
    
    def generate_batch(self, texts: List[str]) -> List[List[float]]:
        return [self.generate(text) for text in texts]


class GPUEmbeddingBackend(EmbeddingBackend):
    """GPU-accelerated embedding using sentence-transformers."""
    
    def __init__(
        self, 
        dimensions: int = 384, 
        model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
        batch_size: int = 32,
        device: Optional[str] = None
    ) -> None:
        super().__init__(dimensions)
        self.model_name = model_name
        self.batch_size = batch_size
        self._device = device or _DEVICE
        self._model: Any = None
        self._initialized = False
        self._cpu_backend = CPUEmbeddingBackend(dimensions)
    
    def _initialize(self) -> None:
        """Lazy initialization of the model."""
        if self._initialized:
            return
        
        with _MODEL_LOCK:
            if self._initialized:
                return
            
            if not _SENTENCE_TRANSFORMERS:
                raise RuntimeError("sentence-transformers not available")
            
            self._model = _SENTENCE_TRANSFORMERS.SentenceTransformer(
                self.model_name, 
                device=self._device
            )
            
            # Verify dimensions match model output
            test_emb = self._model.encode(["test"], convert_to_numpy=True)
            actual_dim = test_emb.shape[1]
            if actual_dim != self.dimensions:
                logger.warning(f"Model output dims ({actual_dim}) != configured ({self.dimensions}), adjusting")
                self.dimensions = actual_dim
            
            self._initialized = True
            logger.info(f"Initialized GPU embedder: {self.model_name} on {self._device}")
    
    def generate(self, text: str) -> List[float]:
        """Generate single embedding (uses CPU backend for efficiency)."""
        return self._cpu_backend.generate(text)
    
    def generate_batch(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts on GPU."""
        if not texts:
            return []
        
        if not self._initialized:
            self._initialize()
        
        if not self._model:
            return self._cpu_backend.generate_batch(texts)
        
        try:
            # Use sentence-transformers batch encoding with CUDA
            embeddings = self._model.encode(
                texts,
                batch_size=self.batch_size,
                convert_to_numpy=True,
                normalize_embeddings=True,
                show_progress_bar=False,
            )
            return embeddings.tolist()
        except Exception as e:
            logger.warning(f"GPU batch embedding failed, falling back to CPU: {e}")
            return self._cpu_backend.generate_batch(texts)
    
    def similarity(self, a: List[float], b: List[float]) -> float:
        import math
        dot = sum(x * y for x, y in zip(a, b))
        mag_a = math.sqrt(sum(x * x for x in a))
        mag_b = math.sqrt(sum(x * x for x in b))
        if mag_a == 0 or mag_b == 0:
            return 0.0
        return dot / (mag_a * mag_b)


# =============================================================================
# Embedding Manager
# =============================================================================

@dataclass
class EmbeddingStats:
    total_requests: int = 0
    cache_hits: int = 0
    gpu_batches: int = 0
    cpu_fallbacks: int = 0
    total_time_ms: float = 0.0
    avg_batch_size: float = 0.0
    
    @property
    def cache_hit_rate(self) -> float:
        if self.total_requests == 0:
            return 0.0
        return self.cache_hits / self.total_requests
    
    @property
    def avg_time_per_request_ms(self) -> float:
        if self.total_requests == 0:
            return 0.0
        return self.total_time_ms / self.total_requests


class EmbeddingManager:
    """
    Unified embedding manager with GPU acceleration and caching.
    
    Optimizations:
    - GPU batch inference for multiple texts (5-10x speedup)
    - LRU cache for single-text embeddings
    - Automatic CPU fallback
    - Performance statistics
    """
    
    def __init__(
        self,
        dimensions: int = 384,
        model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
        batch_size: int = 32,
        cache_size: int = 10000,
        enable_cache: bool = True,
    ) -> None:
        self.dimensions = dimensions
        self.model_name = model_name
        self.batch_size = batch_size
        self.enable_cache = enable_cache
        
        # Initialize backends
        _try_import_dependencies()
        
        if _GPU_AVAILABLE and _SENTENCE_TRANSFORMERS:
            self._gpu_backend = GPUEmbeddingBackend(
                dimensions=dimensions,
                model_name=model_name,
                batch_size=batch_size,
            )
        else:
            self._gpu_backend = None
        
        self._cpu_backend = CPUEmbeddingBackend(dimensions=dimensions)
        
        # Cache
        self._cache: Dict[str, List[float]] = {}
        self._cache_lock = threading.Lock()
        self._cache_size = cache_size
        self._cache_order: List[str] = []  # LRU tracking
        
        # Stats
        self._stats = EmbeddingStats()
        self._stats_lock = threading.Lock()
    
    def _get_cache(self, text: str) -> Optional[List[float]]:
        if not self.enable_cache:
            return None
        with self._cache_lock:
            if text in self._cache:
                self._cache_order.remove(text)
                self._cache_order.append(text)
                return self._cache[text]
        return None
    
    def _set_cache(self, text: str, embedding: List[float]) -> None:
        if not self.enable_cache:
            return
        with self._cache_lock:
            if text in self._cache:
                self._cache_order.remove(text)
            elif len(self._cache) >= self._cache_size:
                # Evict LRU
                oldest = self._cache_order.pop(0)
                self._cache.pop(oldest, None)
            
            self._cache[text] = embedding
            self._cache_order.append(text)
    
    def generate(self, text: str) -> List[float]:
        """Generate embedding for single text (uses cache + CPU)."""
        start = time.perf_counter()
        
        cached = self._get_cache(text)
        if cached is not None:
            with self._stats_lock:
                self._stats.total_requests += 1
                self._stats.cache_hits += 1
                self._stats.total_time_ms += (time.perf_counter() - start) * 1000
            return cached
        
        embedding = self._cpu_backend.generate(text)
        self._set_cache(text, embedding)
        
        with self._stats_lock:
            self._stats.total_requests += 1
            self._stats.total_time_ms += (time.perf_counter() - start) * 1000
        
        return embedding
    
    def generate_batch(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts (uses GPU for batches)."""
        if not texts:
            return []
        
        start = time.perf_counter()
        
        # Check cache for all texts
        cached_results: Dict[int, List[float]] = {}
        uncached_texts: List[str] = []
        uncached_indices: List[int] = []
        
        if self.enable_cache:
            with self._cache_lock:
                for i, text in enumerate(texts):
                    if text in self._cache:
                        cached_results[i] = self._cache[text]
                        self._cache_order.remove(text)
                        self._cache_order.append(text)
                        with self._stats_lock:
                            self._stats.cache_hits += 1
                    else:
                        uncached_texts.append(text)
                        uncached_indices.append(i)
        else:
            uncached_texts = texts
            uncached_indices = list(range(len(texts)))
        
        with self._stats_lock:
            self._stats.total_requests += len(texts)
        
        # Generate embeddings for uncached texts
        new_embeddings: List[List[float]] = []
        
        if uncached_texts:
            if self._gpu_backend and len(uncached_texts) > 1:
                # Use GPU for batch
                new_embeddings = self._gpu_backend.generate_batch(uncached_texts)
                with self._stats_lock:
                    self._stats.gpu_batches += 1
                    self._stats.avg_batch_size = (
                        (self._stats.avg_batch_size * (self._stats.gpu_batches - 1) + len(uncached_texts))
                        / self._stats.gpu_batches
                    )
            else:
                # CPU fallback
                new_embeddings = self._cpu_backend.generate_batch(uncached_texts)
                with self._stats_lock:
                    self._stats.cpu_fallbacks += 1
        
        # Merge results and update cache
        results = [None] * len(texts)
        for idx, embedding in cached_results.items():
            results[idx] = embedding
        
        for idx, embedding in zip(uncached_indices, new_embeddings):
            results[idx] = embedding
            self._set_cache(texts[idx], embedding)
        
        with self._stats_lock:
            self._stats.total_time_ms += (time.perf_counter() - start) * 1000
        
        return results
    
    def similarity(self, a: List[float], b: List[float]) -> float:
        """Calculate cosine similarity."""
        return self._cpu_backend.similarity(a, b)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get performance statistics."""
        with self._stats_lock:
            return {
                "total_requests": self._stats.total_requests,
                "cache_hits": self._stats.cache_hits,
                "cache_hit_rate": round(self._stats.cache_hit_rate, 4),
                "gpu_batches": self._stats.gpu_batches,
                "cpu_fallbacks": self._stats.cpu_fallbacks,
                "total_time_ms": round(self._stats.total_time_ms, 2),
                "avg_time_per_request_ms": round(self._stats.avg_time_per_request_ms, 2),
                "avg_batch_size": round(self._stats.avg_batch_size, 1),
                "gpu_available": is_gpu_available(),
                "device": get_device(),
                "model": self.model_name,
                "dimensions": self.dimensions,
                "cache_size": len(self._cache),
            }
    
    def clear_cache(self) -> int:
        """Clear embedding cache."""
        with self._cache_lock:
            count = len(self._cache)
            self._cache.clear()
            self._cache_order.clear()
            return count
    
    def warmup(self, sample_texts: Optional[List[str]] = None) -> None:
        """Warm up the GPU model with sample texts."""
        if not sample_texts:
            sample_texts = [
                "sample text for warming up GPU embeddings",
                "another example to initialize the model",
                "third sample for batch processing",
            ]
        if self._gpu_backend:
            self._gpu_backend.generate_batch(sample_texts)


# =============================================================================
# Global Instance
# =============================================================================

_default_manager: Optional[EmbeddingManager] = None
_manager_lock = threading.Lock()


def get_embedding_manager(
    dimensions: int = 384,
    model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
) -> EmbeddingManager:
    """Get or create default embedding manager."""
    global _default_manager
    
    with _manager_lock:
        if _default_manager is None:
            _default_manager = EmbeddingManager(
                dimensions=dimensions,
                model_name=model_name,
            )
        return _default_manager


def embed_texts(texts: List[str], dimensions: int = 384) -> List[List[float]]:
    """Convenience function to embed multiple texts."""
    manager = get_embedding_manager(dimensions=dimensions)
    return manager.generate_batch(texts)


def embed_text(text: str, dimensions: int = 384) -> List[float]:
    """Convenience function to embed single text."""
    manager = get_embedding_manager(dimensions=dimensions)
    return manager.generate(text)