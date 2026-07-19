"""
runtime/processing/gpu.py
GPU-Accelerated Operations for batch embedding computation and vector processing.

Implements Section 4.1 from 31_MESH_OPTIMIZATION_OPPORTUNITIES.md:
- GPU-Accelerated Operations (runtime/processing)
- Use GPU for batch embedding computation
- 5-10x speedup for embedding operations
"""

from __future__ import annotations

import logging
import math
import threading
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)

# =============================================================================
# GPU Detection & Device Info
# =============================================================================

_GPU_AVAILABLE: Optional[bool] = None
_DEVICE_INFO: Optional[Dict[str, Any]] = None
_TORCH: Any = None


def _try_import_torch() -> bool:
    """Try to import torch and check CUDA availability."""
    global _TORCH, _GPU_AVAILABLE, _DEVICE_INFO
    
    if _TORCH is not None:
        return _GPU_AVAILABLE or False
    
    try:
        import torch
        _TORCH = torch
        
        cuda_available = torch.cuda.is_available()
        device_count = torch.cuda.device_count() if cuda_available else 0
        
        _GPU_AVAILABLE = cuda_available
        _DEVICE_INFO = {
            "gpu_available": cuda_available,
            "device_count": device_count,
            "device_names": [
                torch.cuda.get_device_name(i) for i in range(device_count)
            ] if cuda_available else [],
            "cuda_version": torch.version.cuda if cuda_available else None,
            "torch_version": torch.__version__,
            "current_device": torch.cuda.current_device() if cuda_available else -1,
        }
        
        if cuda_available:
            logger.info(
                f"GPU acceleration enabled: {device_count} device(s) - "
                f"{', '.join(_DEVICE_INFO['device_names'])}"
            )
        else:
            logger.info("GPU not available, using CPU fallback")
        
        return cuda_available
    
    except ImportError:
        _GPU_AVAILABLE = False
        _DEVICE_INFO = {
            "gpu_available": False,
            "device_count": 0,
            "device_names": [],
            "cuda_version": None,
            "torch_version": None,
            "current_device": -1,
        }
        logger.info("PyTorch not installed, GPU acceleration disabled")
        return False
    except Exception as e:
        _GPU_AVAILABLE = False
        _DEVICE_INFO = {
            "gpu_available": False,
            "device_count": 0,
            "device_names": [],
            "cuda_version": None,
            "torch_version": None,
            "current_device": -1,
            "error": str(e),
        }
        logger.warning(f"GPU detection failed: {e}")
        return False


def is_gpu_available() -> bool:
    """Check if GPU acceleration is available."""
    _try_import_torch()
    return _GPU_AVAILABLE or False


def get_device_info() -> Dict[str, Any]:
    """Get detailed GPU/device information."""
    _try_import_torch()
    return _DEVICE_INFO or {"gpu_available": False, "error": "Not initialized"}


# =============================================================================
# CPU Embedding Backend (Fallback)
# =============================================================================

class _CPUEmbeddingBackend:
    """CPU-based embedding generation (deterministic hash-based)."""
    
    def __init__(self, dimensions: int = 256) -> None:
        self.dimensions = dimensions
        self._cache: Dict[str, List[float]] = {}
        self._lock = threading.Lock()
    
    def generate(self, text: str) -> List[float]:
        """Generate deterministic embedding for single text."""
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
        
        magnitude = math.sqrt(sum(v * v for v in vector))
        if magnitude > 0:
            vector = [round(v / magnitude, 6) for v in vector]
        
        with self._lock:
            self._cache[text] = vector
        
        return vector
    
    def generate_batch(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts."""
        return [self.generate(text) for text in texts]
    
    def similarity(self, a: List[float], b: List[float]) -> float:
        """Calculate cosine similarity."""
        dot = sum(x * y for x, y in zip(a, b))
        mag_a = math.sqrt(sum(x * x for x in a))
        mag_b = math.sqrt(sum(x * x for x in b))
        
        if mag_a == 0 or mag_b == 0:
            return 0.0
        return dot / (mag_a * mag_b)
    
    def similarity_batch(
        self,
        queries: List[List[float]],
        candidates: List[List[float]]
    ) -> List[List[float]]:
        """Batch similarity computation (CPU)."""
        return [
            [self.similarity(q, c) for c in candidates]
            for q in queries
        ]


# =============================================================================
# GPU Embedding Backend
# =============================================================================

class _GPUEmbeddingBackend:
    """GPU-accelerated embedding using PyTorch."""
    
    def __init__(self, dimensions: int = 256, device: Optional[str] = None) -> None:
        self.dimensions = dimensions
        self._device = device or ("cuda" if _TORCH.cuda.is_available() else "cpu")
        self._model: Optional[Any] = None
        self._cpu_backend = _CPUEmbeddingBackend(dimensions)
        self._initialized = False
    
    def _initialize_model(self) -> None:
        """Initialize a simple projection model for GPU embeddings."""
        if self._initialized:
            return
        
        import torch
        import torch.nn as nn
        
        # Simple projection model: hash features -> dense vector
        # In production, this would be a trained model (e.g., BERT, SentenceTransformer)
        self._model = nn.Sequential(
            nn.Linear(1024, 512),
            nn.ReLU(),
            nn.Linear(512, self.dimensions),
        ).to(self._device)
        
        self._model.eval()
        self._initialized = True
    
    def _text_to_tensor(self, texts: List[str]) -> Any:
        """Convert texts to input tensor using hash-based features."""
        import torch
        
        # Create feature vectors using deterministic hashing
        batch_size = len(texts)
        feature_dim = 1024
        tensor = torch.zeros(batch_size, feature_dim, device=self._device)
        
        import hashlib
        import re
        
        for i, text in enumerate(texts):
            features = re.findall(r"[a-z0-9_]+", text.lower())
            if len(features) > 1:
                features.extend(
                    f"{features[j]}::{features[j+1]}"
                    for j in range(len(features) - 1)
                )
            
            for feature in features[:256]:  # Limit features
                digest = hashlib.sha256(feature.encode("utf-8")).digest()
                weight = 1.0 + min(len(feature), 24) / 24.0
                
                for offset in range(0, min(32, len(digest)), 4):
                    idx = int.from_bytes(digest[offset:offset+4], "big") % feature_dim
                    sign = 1.0 if digest[offset % len(digest)] % 2 == 0 else -1.0
                    tensor[i, idx] += sign * weight
        
        # Normalize rows
        norms = tensor.norm(dim=1, keepdim=True)
        tensor = tensor / (norms + 1e-8)
        
        return tensor
    
    def generate_batch(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts on GPU."""
        if not _TORCH:
            return self._cpu_backend.generate_batch(texts)
        
        self._initialize_model()
        
        import torch
        
        with torch.no_grad():
            # Convert texts to tensor
            input_tensor = self._text_to_tensor(texts)
            
            # Forward pass through model
            embeddings = self._model(input_tensor)
            
            # Normalize
            norms = embeddings.norm(dim=1, keepdim=True)
            embeddings = embeddings / (norms + 1e-8)
            
            # Move to CPU and convert to list
            return embeddings.cpu().tolist()
    
    def similarity_batch(
        self,
        queries: List[List[float]],
        candidates: List[List[float]]
    ) -> List[List[float]]:
        """Batch similarity computation on GPU."""
        if not _TORCH or self._device == "cpu":
            return self._cpu_backend.similarity_batch(queries, candidates)
        
        import torch
        
        q_tensor = torch.tensor(queries, device=self._device, dtype=torch.float32)
        c_tensor = torch.tensor(candidates, device=self._device, dtype=torch.float32)
        
        # Normalize
        q_norm = q_tensor / (q_tensor.norm(dim=1, keepdim=True) + 1e-8)
        c_norm = c_tensor / (c_tensor.norm(dim=1, keepdim=True) + 1e-8)
        
        # Batch matrix multiplication for cosine similarity
        similarities = torch.mm(q_norm, c_norm.t())
        
        return similarities.cpu().tolist()


# =============================================================================
# Main Classes
# =============================================================================

@dataclass
class EmbeddingStats:
    """Statistics for embedding operations."""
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


class GPUAcceleratedEmbedder:
    """
    GPU-accelerated batch embedding generator.
    
    Automatically detects GPU and uses CUDA for batch operations,
    falls back to CPU for single requests or when GPU unavailable.
    """
    
    def __init__(
        self,
        dimensions: int = 256,
        batch_size: int = 32,
        device: Optional[str] = None,
        enable_cache: bool = True,
    ) -> None:
        self.dimensions = dimensions
        self.batch_size = batch_size
        self.enable_cache = enable_cache
        
        # Initialize backends
        _try_import_torch()
        self._gpu_available = _GPU_AVAILABLE or False
        
        if self._gpu_available and _TORCH:
            self._gpu_backend = _GPUEmbeddingBackend(dimensions, device)
        else:
            self._gpu_backend = None
        
        self._cpu_backend = _CPUEmbeddingBackend(dimensions)
        self._cache: Dict[str, List[float]] = {}
        self._cache_lock = threading.Lock()
        self._stats = EmbeddingStats()
    
    def generate(self, text: str) -> List[float]:
        """Generate embedding for single text (uses cache + CPU)."""
        if self.enable_cache:
            with self._cache_lock:
                if text in self._cache:
                    self._stats.cache_hits += 1
                    self._stats.total_requests += 1
                    return self._cache[text]
        
        start = time.perf_counter()
        embedding = self._cpu_backend.generate(text)
        
        if self.enable_cache:
            with self._cache_lock:
                self._cache[text] = embedding
        
        self._stats.total_requests += 1
        self._stats.total_time_ms += (time.perf_counter() - start) * 1000
        return embedding
    
    def generate_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for multiple texts.
        
        Uses GPU for batches larger than 1, CPU for single items.
        """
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
                        self._stats.cache_hits += 1
                    else:
                        uncached_texts.append(text)
                        uncached_indices.append(i)
        else:
            uncached_texts = texts
            uncached_indices = list(range(len(texts)))
        
        self._stats.total_requests += len(texts)
        
        # Generate embeddings for uncached texts
        new_embeddings: List[List[float]] = []
        
        if uncached_texts:
            if self._gpu_available and self._gpu_backend and len(uncached_texts) > 1:
                # Process in GPU batches
                for i in range(0, len(uncached_texts), self.batch_size):
                    batch = uncached_texts[i:i + self.batch_size]
                    batch_embeddings = self._gpu_backend.generate_batch(batch)
                    new_embeddings.extend(batch_embeddings)
                    self._stats.gpu_batches += 1
            else:
                # CPU fallback
                new_embeddings = self._cpu_backend.generate_batch(uncached_texts)
                self._stats.cpu_fallbacks += 1
        
        # Merge cached and new results
        results = [None] * len(texts)
        for idx, embedding in cached_results.items():
            results[idx] = embedding
        
        for idx, embedding in zip(uncached_indices, new_embeddings):
            results[idx] = embedding
            if self.enable_cache:
                with self._cache_lock:
                    self._cache[texts[idx]] = embedding
        
        self._stats.total_time_ms += (time.perf_counter() - start) * 1000
        self._stats.avg_batch_size = (
            (self._stats.avg_batch_size * (self._stats.gpu_batches - 1) + len(uncached_texts))
            / self._stats.gpu_batches if self._stats.gpu_batches > 0 else 0
        )
        
        return results
    
    def similarity(self, a: List[float], b: List[float]) -> float:
        """Calculate cosine similarity between two embeddings."""
        return self._cpu_backend.similarity(a, b)
    
    def similarity_batch(
        self,
        queries: List[List[float]],
        candidates: List[List[float]]
    ) -> List[List[float]]:
        """Batch similarity computation."""
        if self._gpu_available and self._gpu_backend and len(queries) > 1:
            return self._gpu_backend.similarity_batch(queries, candidates)
        return self._cpu_backend.similarity_batch(queries, candidates)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get embedding operation statistics."""
        return {
            "total_requests": self._stats.total_requests,
            "cache_hits": self._stats.cache_hits,
            "cache_hit_rate": round(self._stats.cache_hit_rate, 4),
            "gpu_batches": self._stats.gpu_batches,
            "cpu_fallbacks": self._stats.cpu_fallbacks,
            "total_time_ms": round(self._stats.total_time_ms, 2),
            "avg_time_per_request_ms": round(self._stats.avg_time_per_request_ms, 2),
            "avg_batch_size": round(self._stats.avg_batch_size, 1),
            "gpu_available": self._gpu_available,
            "device": get_device_info(),
        }
    
    def clear_cache(self) -> int:
        """Clear embedding cache."""
        with self._cache_lock:
            count = len(self._cache)
            self._cache.clear()
            return count


class GPUAcceleratedSimilarity:
    """GPU-accelerated similarity search for large candidate sets."""
    
    def __init__(self, embedder: Optional[GPUAcceleratedEmbedder] = None) -> None:
        self.embedder = embedder or GPUAcceleratedEmbedder()
    
    def search(
        self,
        query: str,
        candidates: List[str],
        top_k: int = 10,
    ) -> List[Tuple[str, float]]:
        """Search for most similar candidates to query."""
        query_emb = self.embedder.generate(query)
        candidate_embs = self.embedder.generate_batch(candidates)
        
        similarities = self.embedder.similarity_batch([query_emb], candidate_embs)[0]
        
        # Sort by similarity
        scored = list(zip(candidates, similarities))
        scored.sort(key=lambda x: x[1], reverse=True)
        
        return scored[:top_k]
    
    def search_batch(
        self,
        queries: List[str],
        candidates: List[str],
        top_k: int = 10,
    ) -> List[List[Tuple[str, float]]]:
        """Batch search for multiple queries."""
        query_embs = self.embedder.generate_batch(queries)
        candidate_embs = self.embedder.generate_batch(candidates)
        
        similarities = self.embedder.similarity_batch(query_embs, candidate_embs)
        
        results = []
        for q_sims in similarities:
            scored = list(zip(candidates, q_sims))
            scored.sort(key=lambda x: x[1], reverse=True)
            results.append(scored[:top_k])
        
        return results


class GPUEnabledAnalyzer:
    """
    High-level analyzer with GPU acceleration for embedding operations.
    
    Implementation of Section 4.1 GPU-Accelerated Operations.
    """
    
    def __init__(self, dimensions: int = 256, batch_size: int = 32) -> None:
        self._gpu_available = is_gpu_available()
        self._embedder = GPUAcceleratedEmbedder(
            dimensions=dimensions,
            batch_size=batch_size,
        )
        self._similarity = GPUAcceleratedSimilarity(self._embedder)
    
    def _detect_gpu(self) -> bool:
        """Detect GPU availability."""
        return is_gpu_available()
    
    def process_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Use GPU for batch embedding computation."""
        return self._embedder.generate_batch(texts)
    
    def embed_single(self, text: str) -> List[float]:
        """Generate embedding for single text."""
        return self._embedder.generate(text)
    
    def similarity_search(
        self,
        query: str,
        candidates: List[str],
        top_k: int = 10,
    ) -> List[Tuple[str, float]]:
        """GPU-accelerated similarity search."""
        return self._similarity.search(query, candidates, top_k)
    
    def batch_similarity_search(
        self,
        queries: List[str],
        candidates: List[str],
        top_k: int = 10,
    ) -> List[List[Tuple[str, float]]]:
        """Batch GPU-accelerated similarity search."""
        return self._similarity.search_batch(queries, candidates, top_k)
    
    def get_performance_stats(self) -> Dict[str, Any]:
        """Get performance statistics."""
        return self._embedder.get_stats()
    
    def warmup(self, sample_texts: Optional[List[str]] = None) -> None:
        """Warm up GPU with sample embeddings."""
        if not sample_texts:
            sample_texts = [
                "sample text for warming up GPU",
                "another sample to initialize model",
                "third sample for batch processing",
            ]
        self._embedder.generate_batch(sample_texts)


# =============================================================================
# Convenience Functions
# =============================================================================

_default_embedder: Optional[GPUAcceleratedEmbedder] = None
_default_embedder_lock = threading.Lock()


def get_default_embedder(dimensions: int = 256) -> GPUAcceleratedEmbedder:
    """Get or create default embedder instance."""
    global _default_embedder
    
    with _default_embedder_lock:
        if _default_embedder is None:
            _default_embedder = GPUAcceleratedEmbedder(dimensions=dimensions)
        return _default_embedder


def embed_texts(texts: List[str], dimensions: int = 256) -> List[List[float]]:
    """Convenience function to embed multiple texts."""
    embedder = get_default_embedder(dimensions)
    return embedder.generate_batch(texts)


def embed_text(text: str, dimensions: int = 256) -> List[float]:
    """Convenience function to embed single text."""
    embedder = get_default_embedder(dimensions)
    return embedder.generate(text)