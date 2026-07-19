"""
runtime/processing/__init__.py
GPU-Accelerated Operations for batch embedding computation and vector processing.

Implements Section 4.1 from 31_MESH_OPTIMIZATION_OPPORTUNITIES.md
"""

from __future__ import annotations

from runtime.processing.gpu import (
    GPUEnabledAnalyzer,
    GPUAcceleratedEmbedder,
    GPUAcceleratedSimilarity,
    is_gpu_available,
    get_device_info,
    embed_text,
    embed_texts,
)

__all__ = [
    "GPUEnabledAnalyzer",
    "GPUAcceleratedEmbedder",
    "GPUAcceleratedSimilarity",
    "is_gpu_available",
    "get_device_info",
    "embed_text",
    "embed_texts",
]