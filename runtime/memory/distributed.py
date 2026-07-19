"""
runtime/memory/distributed.py
Distributed Memory Architecture — System 5.2 Implementation.

Provides a two-tier memory system:
- Local LRU cache (in-process, fast access)
- Redis Cluster backend (distributed, persistent)

Integrates with existing MemoryManager for horizontal scaling.
"""

from __future__ import annotations

import asyncio
import json
import logging
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Callable, TYPE_CHECKING

from runtime.interfaces import Result
from runtime.processing.gpu import GPUAcceleratedEmbedder, get_default_embedder, is_gpu_available

try:
    import redis.asyncio as redis
    from redis.asyncio.cluster import RedisCluster
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    redis = None  # type: ignore
    RedisCluster = None  # type: ignore

logger = logging.getLogger(__name__)


# =============================================================================
# LRU Cache Implementation
# =============================================================================

@dataclass
class _CacheNode:
    """Node in the LRU doubly-linked list."""
    key: str
    value: Any
    expires_at: Optional[float] = None
    prev: Optional["_CacheNode"] = None
    next: Optional["_CacheNode"] = None


class LRUCache:
    """Thread-safe LRU cache with optional TTL support."""
    
    def __init__(self, max_size: int = 1000, default_ttl: Optional[float] = None) -> None:
        self.max_size = max_size
        self.default_ttl = default_ttl
        self._cache: Dict[str, _CacheNode] = {}
        self._head = _CacheNode(key="", value=None)  # Dummy head
        self._tail = _CacheNode(key="", value=None)  # Dummy tail
        self._head.next = self._tail
        self._tail.prev = self._head
        self._lock = threading.RLock()
        self._hits = 0
        self._misses = 0
        self._evictions = 0
    
    def _remove_node(self, node: _CacheNode) -> None:
        """Remove node from linked list."""
        prev_node = node.prev
        next_node = node.next
        if prev_node:
            prev_node.next = next_node
        if next_node:
            next_node.prev = prev_node
        node.prev = None
        node.next = None
    
    def _add_to_head(self, node: _CacheNode) -> None:
        """Add node right after head (most recently used)."""
        node.next = self._head.next
        node.prev = self._head
        if self._head.next:
            self._head.next.prev = node
        self._head.next = node
    
    def _move_to_head(self, node: _CacheNode) -> None:
        """Move existing node to head (mark as recently used)."""
        self._remove_node(node)
        self._add_to_head(node)
    
    def _pop_tail(self) -> Optional[_CacheNode]:
        """Remove and return least recently used node."""
        if self._tail.prev == self._head:
            return None
        tail_node = self._tail.prev
        self._remove_node(tail_node)
        return tail_node
    
    def _is_expired(self, node: _CacheNode) -> bool:
        """Check if node has expired."""
        if node.expires_at is None:
            return False
        return time.time() > node.expires_at
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache, updating LRU order."""
        with self._lock:
            node = self._cache.get(key)
            if node is None:
                self._misses += 1
                return None
            
            if self._is_expired(node):
                self._remove_node(node)
                del self._cache[key]
                self._misses += 1
                return None
            
            self._move_to_head(node)
            self._hits += 1
            return node.value
    
    def set(self, key: str, value: Any, ttl: Optional[float] = None) -> None:
        """Set value in cache with optional TTL."""
        with self._lock:
            expires_at = None
            if ttl is not None:
                expires_at = time.time() + ttl
            elif self.default_ttl is not None:
                expires_at = time.time() + self.default_ttl
            
            if key in self._cache:
                # Update existing
                node = self._cache[key]
                node.value = value
                node.expires_at = expires_at
                self._move_to_head(node)
            else:
                # Add new
                if len(self._cache) >= self.max_size:
                    evicted = self._pop_tail()
                    if evicted:
                        del self._cache[evicted.key]
                        self._evictions += 1
                
                node = _CacheNode(key=key, value=value, expires_at=expires_at)
                self._cache[key] = node
                self._add_to_head(node)
    
    def delete(self, key: str) -> bool:
        """Delete key from cache."""
        with self._lock:
            node = self._cache.pop(key, None)
            if node:
                self._remove_node(node)
                return True
            return False
    
    def clear(self) -> None:
        """Clear all entries."""
        with self._lock:
            self._cache.clear()
            self._head.next = self._tail
            self._tail.prev = self._head
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics."""
        with self._lock:
            total = self._hits + self._misses
            hit_rate = self._hits / total if total > 0 else 0.0
            return {
                "size": len(self._cache),
                "max_size": self.max_size,
                "hits": self._hits,
                "misses": self._misses,
                "hit_rate": round(hit_rate, 4),
                "evictions": self._evictions,
            }
    
    def keys(self) -> List[str]:
        """Get all keys in cache (most recent first)."""
        with self._lock:
            keys = []
            node = self._head.next
            while node and node != self._tail:
                if not self._is_expired(node):
                    keys.append(node.key)
                node = node.next
            return keys
    
    def cleanup_expired(self) -> int:
        """Remove all expired entries. Returns count removed."""
        with self._lock:
            removed = 0
            node = self._head.next
            while node and node != self._tail:
                next_node = node.next
                if self._is_expired(node):
                    self._remove_node(node)
                    del self._cache[node.key]
                    removed += 1
                node = next_node
            return removed


# =============================================================================
# Distributed Memory Manager
# =============================================================================

@dataclass
class DistributedMemoryConfig:
    """Configuration for DistributedMemoryManager."""
    redis_nodes: List[Dict[str, Any]] = field(default_factory=list)
    local_cache_size: int = 1000
    local_cache_ttl: Optional[float] = 300.0  # 5 minutes default
    connection_timeout: float = 5.0
    socket_keepalive: bool = True
    max_connections: int = 50
    enable_local_cache: bool = True
    key_prefix: str = "alien:memory:"
    serialization: str = "json"  # "json" or "msgpack"
    read_from_replicas: bool = True
    
    # GPU Batch Embedding Configuration
    enable_gpu_embeddings: bool = True
    embedding_dimensions: int = 256
    embedding_batch_size: int = 32
    gpu_device: Optional[str] = None  # "cuda:0", "cuda:1", "cpu", or None for auto


class DistributedMemoryManager:
    """
    Two-tier distributed memory manager with local LRU cache and Redis Cluster backend.
    
    Architecture:
    - Local cache: Fast in-process LRU for hot data
    - Redis Cluster: Distributed persistent storage for cold data
    
    Usage:
        manager = DistributedMemoryManager(config)
        await manager.start()
        
        # Store
        await manager.set("key", {"data": "value"})
        
        # Retrieve (checks local first, then distributed)
        value = await manager.get("key")
        
        await manager.stop()
    """
    
    def __init__(self, config: Optional[DistributedMemoryConfig] = None) -> None:
        self.config = config or DistributedMemoryConfig()
        self._local_cache = LRUCache(
            max_size=self.config.local_cache_size,
            default_ttl=self.config.local_cache_ttl,
        )
        self._redis_client: Optional[RedisCluster] = None
        self._started = False
        self._lock = asyncio.Lock()
        self._stats = {
            "local_hits": 0,
            "local_misses": 0,
            "remote_hits": 0,
            "remote_misses": 0,
            "sets": 0,
            "deletes": 0,
            "errors": 0,
            "embedding_requests": 0,
            "embedding_batch_requests": 0,
            "gpu_embeddings_used": 0,
        }
        self._serialization_lock = threading.Lock()
        
        # Initialize GPU embedder if enabled
        self._gpu_embedder: Optional[GPUAcceleratedEmbedder] = None
        if self.config.enable_gpu_embeddings:
            self._gpu_embedder = GPUAcceleratedEmbedder(
                dimensions=self.config.embedding_dimensions,
                device=self.config.gpu_device,
                batch_size=self.config.embedding_batch_size,
            )
    
    async def start(self) -> Result:
        """Initialize Redis Cluster connection."""
        async with self._lock:
            if self._started:
                return Result.ok(True)
            
            if not REDIS_AVAILABLE:
                logger.warning("redis.asyncio not available, running in local-only mode")
                self._started = True
                return Result.ok(True)
            
            if not self.config.redis_nodes:
                logger.warning("No Redis nodes configured, running in local-only mode")
                self._started = True
                return Result.ok(True)
            
            try:
                startup_nodes = [
                    {"host": node.get("host", "localhost"), "port": node.get("port", 6379)}
                    for node in self.config.redis_nodes
                ]
                
                self._redis_client = RedisCluster(
                    startup_nodes=startup_nodes,
                    decode_responses=True,
                    skip_full_coverage_check=True,
                    socket_timeout=self.config.connection_timeout,
                    socket_connect_timeout=self.config.connection_timeout,
                    socket_keepalive=self.config.socket_keepalive,
                    max_connections=self.config.max_connections,
                    read_from_replicas=self.config.read_from_replicas,
                )
                
                # Test connection
                await self._redis_client.ping()
                self._started = True
                logger.info("DistributedMemoryManager connected to Redis Cluster")
                return Result.ok(True)
            
            except Exception as e:
                logger.error(f"Failed to connect to Redis Cluster: {e}")
                self._stats["errors"] += 1
                # Continue in local-only mode
                self._started = True
                return Result.err(e)
    
    async def stop(self) -> None:
        """Close Redis connection."""
        async with self._lock:
            if self._redis_client:
                await self._redis_client.close()
                self._redis_client = None
            self._started = False
    
    def _make_key(self, key: str) -> str:
        """Add prefix to key."""
        return f"{self.config.key_prefix}{key}"
    
    def _serialize(self, value: Any) -> str:
        """Serialize value for storage."""
        with self._serialization_lock:
            if self.config.serialization == "msgpack":
                try:
                    import msgpack
                    return msgpack.packb(value, use_bin_type=True).decode("latin-1")
                except ImportError:
                    pass
            return json.dumps(value, default=str)
    
    def _deserialize(self, data: str) -> Any:
        """Deserialize value from storage."""
        with self._serialization_lock:
            if self.config.serialization == "msgpack":
                try:
                    import msgpack
                    return msgpack.unpackb(data.encode("latin-1"), raw=False)
                except ImportError:
                    pass
            return json.loads(data)
    
    async def get(self, key: str) -> Optional[Any]:
        """
        Get value from memory.
        
        Checks local cache first, then falls back to Redis Cluster.
        """
        # Check local cache first
        if self.config.enable_local_cache:
            local_value = self._local_cache.get(key)
            if local_value is not None:
                self._stats["local_hits"] += 1
                return local_value
            self._stats["local_misses"] += 1
        
        # Fallback to Redis
        if self._redis_client:
            try:
                redis_key = self._make_key(key)
                data = await self._redis_client.get(redis_key)
                if data is not None:
                    value = self._deserialize(data)
                    # Populate local cache
                    if self.config.enable_local_cache:
                        self._local_cache.set(key, value)
                    self._stats["remote_hits"] += 1
                    return value
                self._stats["remote_misses"] += 1
            except Exception as e:
                logger.error(f"Redis GET error for key {key}: {e}")
                self._stats["errors"] += 1
        
        return None
    
    async def set(self, key: str, value: Any, ttl: Optional[float] = None) -> Result:
        """
        Set value in memory.
        
        Writes to both local cache and Redis Cluster.
        """
        if self.config.enable_local_cache:
            self._local_cache.set(key, value, ttl=ttl)
        
        if self._redis_client:
            try:
                redis_key = self._make_key(key)
                serialized = self._serialize(value)
                if ttl is not None:
                    await self._redis_client.setex(redis_key, int(ttl), serialized)
                else:
                    await self._redis_client.set(redis_key, serialized)
                self._stats["sets"] += 1
                return Result.ok(True)
            except Exception as e:
                logger.error(f"Redis SET error for key {key}: {e}")
                self._stats["errors"] += 1
                return Result.err(e)
        
        return Result.ok(True)
    
    async def delete(self, key: str) -> Result:
        """Delete key from both local cache and Redis."""
        deleted_local = False
        if self.config.enable_local_cache:
            deleted_local = self._local_cache.delete(key)
        
        deleted_remote = False
        if self._redis_client:
            try:
                redis_key = self._make_key(key)
                result = await self._redis_client.delete(redis_key)
                deleted_remote = result > 0
                self._stats["deletes"] += 1
            except Exception as e:
                logger.error(f"Redis DELETE error for key {key}: {e}")
                self._stats["errors"] += 1
        
        return Result.ok(deleted_local or deleted_remote)
    
    async def exists(self, key: str) -> bool:
        """Check if key exists in either cache."""
        if self.config.enable_local_cache:
            if self._local_cache.get(key) is not None:
                return True
        
        if self._redis_client:
            try:
                redis_key = self._make_key(key)
                return await self._redis_client.exists(redis_key) > 0
            except Exception:
                pass
        
        return False
    
    async def get_many(self, keys: List[str]) -> Dict[str, Any]:
        """Get multiple keys efficiently."""
        results = {}
        missing_keys = []
        
        # Check local cache first
        if self.config.enable_local_cache:
            for key in keys:
                value = self._local_cache.get(key)
                if value is not None:
                    results[key] = value
                    self._stats["local_hits"] += 1
                else:
                    missing_keys.append(key)
                    self._stats["local_misses"] += 1
        else:
            missing_keys = keys
        
        # Fetch missing from Redis
        if missing_keys and self._redis_client:
            try:
                redis_keys = [self._make_key(k) for k in missing_keys]
                pipe = self._redis_client.mget(redis_keys)
                values = await pipe
                
                for key, data in zip(missing_keys, values):
                    if data is not None:
                        value = self._deserialize(data)
                        results[key] = value
                        if self.config.enable_local_cache:
                            self._local_cache.set(key, value)
                        self._stats["remote_hits"] += 1
                    else:
                        self._stats["remote_misses"] += 1
            except Exception as e:
                logger.error(f"Redis MGET error: {e}")
                self._stats["errors"] += 1
        
        return results
    
    async def set_many(self, items: Dict[str, Any], ttl: Optional[float] = None) -> Result:
        """Set multiple keys efficiently."""
        # Update local cache
        if self.config.enable_local_cache:
            for key, value in items.items():
                self._local_cache.set(key, value, ttl=ttl)
        
        # Batch write to Redis
        if self._redis_client and items:
            try:
                pipe = self._redis_client.pipeline()
                for key, value in items.items():
                    redis_key = self._make_key(key)
                    serialized = self._serialize(value)
                    if ttl is not None:
                        pipe.setex(redis_key, int(ttl), serialized)
                    else:
                        pipe.set(redis_key, serialized)
                await pipe.execute()
                self._stats["sets"] += len(items)
                return Result.ok(True)
            except Exception as e:
                logger.error(f"Redis pipeline SET error: {e}")
                self._stats["errors"] += 1
                return Result.err(e)
        
        return Result.ok(True)
    
    async def expire(self, key: str, ttl: float) -> Result:
        """Set TTL on existing key."""
        if self.config.enable_local_cache:
            value = self._local_cache.get(key)
            if value is not None:
                self._local_cache.set(key, value, ttl=ttl)
        
        if self._redis_client:
            try:
                redis_key = self._make_key(key)
                result = await self._redis_client.expire(redis_key, int(ttl))
                return Result.ok(result)
            except Exception as e:
                logger.error(f"Redis EXPIRE error: {e}")
                self._stats["errors"] += 1
                return Result.err(e)
        
        return Result.ok(False)
    
    def get_stats(self) -> Dict[str, Any]:
        """Get comprehensive statistics."""
        local_stats = self._local_cache.get_stats()
        total_requests = (
            self._stats["local_hits"] + self._stats["local_misses"] +
            self._stats["remote_hits"] + self._stats["remote_misses"]
        )
        local_hit_rate = 0.0
        if self._stats["local_hits"] + self._stats["local_misses"] > 0:
            local_hit_rate = self._stats["local_hits"] / (
                self._stats["local_hits"] + self._stats["local_misses"]
            )
        remote_hit_rate = 0.0
        if self._stats["remote_hits"] + self._stats["remote_misses"] > 0:
            remote_hit_rate = self._stats["remote_hits"] / (
                self._stats["remote_hits"] + self._stats["remote_misses"]
            )
        
        return {
            "started": self._started,
            "redis_connected": self._redis_client is not None,
            "local_cache": local_stats,
            "local_hit_rate": round(local_hit_rate, 4),
            "remote_hit_rate": round(remote_hit_rate, 4),
            "operations": self._stats.copy(),
            "total_requests": total_requests,
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform health check."""
        health = {
            "status": "healthy",
            "local_cache": "ok",
            "redis": "disconnected",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        
        if self._redis_client:
            try:
                start = time.time()
                await self._redis_client.ping()
                latency_ms = (time.time() - start) * 1000
                health["redis"] = "connected"
                health["redis_latency_ms"] = round(latency_ms, 2)
            except Exception as e:
                health["redis"] = "error"
                health["redis_error"] = str(e)
                health["status"] = "degraded"
        
        return health
    
    def cleanup_local_expired(self) -> int:
        """Clean up expired entries in local cache."""
        return self._local_cache.cleanup_expired()
    
    # =============================================================================
    # GPU Batch Embedding Methods
    # =============================================================================
    
    def is_gpu_available(self) -> bool:
        """Check if GPU acceleration is available for embeddings."""
        return is_gpu_available() and self._gpu_embedder is not None and self._gpu_embedder.is_gpu_enabled()
    
    def get_gpu_info(self) -> Dict[str, Any]:
        """Get GPU device information."""
        if self._gpu_embedder:
            return self._gpu_embedder.get_device_info()
        return {"gpu_available": False, "reason": "GPU embedder not initialized"}
    
    async def embed_text(self, text: str) -> List[float]:
        """
        Generate embedding for a single text.
        
        Uses GPU acceleration if available, falls back to CPU.
        """
        if not self._gpu_embedder:
            raise RuntimeError("GPU embedder not initialized. Enable with config.enable_gpu_embeddings=True")
        
        self._stats["embedding_requests"] += 1
        return self._gpu_embedder.embed(text)
    
    async def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for multiple texts using GPU batch processing.
        
        This provides 5-10x speedup over sequential CPU embedding.
        """
        if not self._gpu_embedder:
            raise RuntimeError("GPU embedder not initialized. Enable with config.enable_gpu_embeddings=True")
        
        self._stats["embedding_batch_requests"] += 1
        
        if self._gpu_embedder.is_gpu_enabled():
            self._stats["gpu_embeddings_used"] += 1
            logger.debug(f"GPU batch embedding: {len(texts)} texts")
        
        return self._gpu_embedder.embed_batch(texts)
    
    async def embed_and_store_batch(
        self,
        items: List[Dict[str, Any]],
        text_field: str = "text",
        id_field: str = "id",
        namespace: str = "embeddings",
        ttl: Optional[float] = None,
    ) -> Result:
        """
        Generate embeddings for a batch of items and store them.
        
        Args:
            items: List of dicts containing text and id fields
            text_field: Field name containing text to embed
            id_field: Field name containing unique identifier
            namespace: Namespace prefix for stored embeddings
            ttl: Optional TTL for stored embeddings
            
        Returns:
            Result with stored embedding keys
        """
        if not self._gpu_embedder:
            return Result.err(RuntimeError("GPU embedder not initialized"))
        
        texts = [item[text_field] for item in items]
        ids = [item[id_field] for item in items]
        
        # Generate embeddings in batch
        embeddings = await self.embed_batch(texts)
        
        # Store embeddings
        store_items = {}
        for idx, (item_id, embedding) in enumerate(zip(ids, embeddings)):
            key = f"{namespace}:{item_id}"
            store_items[key] = {
                "embedding": embedding,
                "text": texts[idx],
                "metadata": {k: v for k, v in items[idx].items() if k not in (text_field, id_field)},
            }
        
        return await self.set_many(store_items, ttl=ttl)
    
    async def similarity_search(
        self,
        query: str,
        namespace: str = "embeddings",
        top_k: int = 10,
        min_similarity: float = 0.5,
    ) -> List[Dict[str, Any]]:
        """
        Perform similarity search using GPU-accelerated embeddings.
        
        Retrieves all embeddings from namespace, computes similarity,
        and returns top-k matches.
        """
        if not self._gpu_embedder:
            raise RuntimeError("GPU embedder not initialized")
        
        # Generate query embedding
        query_embedding = await self.embed_text(query)
        
        # Retrieve all embeddings from namespace
        # Note: In production, use a proper vector index (HNSW, IVF, etc.)
        prefix = f"{self.config.key_prefix}{namespace}:"
        
        if not self._redis_client:
            # Local only mode - search local cache
            all_keys = self._local_cache.keys()
            namespace_keys = [k for k in all_keys if k.startswith(namespace + ":")]
        else:
            # Redis mode - scan for keys
            try:
                namespace_keys = []
                async for key in self._redis_client.scan_iter(match=f"{prefix}*"):
                    # Remove prefix
                    clean_key = key.replace(self.config.key_prefix, "")
                    namespace_keys.append(clean_key)
            except Exception as e:
                logger.error(f"Redis scan error: {e}")
                return []
        
        if not namespace_keys:
            return []
        
        # Fetch all embeddings
        stored = await self.get_many(namespace_keys)
        
        # Compute similarities
        results = []
        for key, data in stored.items():
            if isinstance(data, dict) and "embedding" in data:
                similarity = self._gpu_embedder.similarity(query_embedding, data["embedding"])
                if similarity >= min_similarity:
                    results.append({
                        "id": key,
                        "similarity": round(similarity, 4),
                        "text": data.get("text", ""),
                        "metadata": data.get("metadata", {}),
                    })
        
        # Sort by similarity and return top-k
        results.sort(key=lambda x: x["similarity"], reverse=True)
        return results[:top_k]
    
    def get_embedding_stats(self) -> Dict[str, Any]:
        """Get embedding-specific statistics."""
        stats = {
            "embedding_requests": self._stats["embedding_requests"],
            "embedding_batch_requests": self._stats["embedding_batch_requests"],
            "gpu_embeddings_used": self._stats["gpu_embeddings_used"],
            "gpu_available": self.is_gpu_available(),
        }
        
        if self._gpu_embedder:
            stats["embedder_info"] = self._gpu_embedder.get_device_info()
        
        return stats


# =============================================================================
# Integration with MemoryManager
# =============================================================================

class DistributedMemoryAdapter:
    """
    Adapter to integrate DistributedMemoryManager with MemoryManager.
    
    Provides async interface compatible with MemoryStore methods.
    """
    
    def __init__(
        self,
        distributed_manager: DistributedMemoryManager,
        namespace: str = "semantic",
    ) -> None:
        self._manager = distributed_manager
        self._namespace = namespace
    
    def _make_key(self, record_id: str) -> str:
        return f"{self._namespace}:{record_id}"
    
    async def store(self, record: Any) -> Any:
        """Store a memory record."""
        key = self._make_key(getattr(record, "record_id", str(id(record))))
        value = record.to_dict() if hasattr(record, "to_dict") else record
        await self._manager.set(key, value)
        return record
    
    async def retrieve(self, record_id: str) -> Result:
        """Retrieve a memory record by ID."""
        key = self._make_key(record_id)
        value = await self._manager.get(key)
        if value:
            return Result.ok(value)
        return Result.err(ValueError(f"Record {record_id} not found"))
    
    async def search(self, query_embedding: List[float], top_k: int = 10) -> Result:
        """Search is not directly supported in distributed layer — use SemanticIndex."""
        return Result.err(NotImplementedError("Use SemanticIndex for vector search"))
    
    async def delete(self, record_id: str) -> bool:
        """Delete a memory record."""
        key = self._make_key(record_id)
        result = await self._manager.delete(key)
        return result.is_ok() if hasattr(result, "is_ok") else result


# =============================================================================
# Factory Function
# =============================================================================

def create_distributed_memory_manager(
    redis_nodes: Optional[List[Dict[str, Any]]] = None,
    local_cache_size: int = 1000,
    local_cache_ttl: float = 300.0,
    key_prefix: str = "alien:memory:",
) -> DistributedMemoryManager:
    """
    Factory function to create DistributedMemoryManager with common defaults.
    
    Args:
        redis_nodes: List of dicts with 'host' and 'port' keys
        local_cache_size: Maximum entries in local LRU cache
        local_cache_ttl: Default TTL for local cache entries (seconds)
        key_prefix: Prefix for all Redis keys
    
    Returns:
        Configured DistributedMemoryManager instance
    """
    config = DistributedMemoryConfig(
        redis_nodes=redis_nodes or [],
        local_cache_size=local_cache_size,
        local_cache_ttl=local_cache_ttl,
        key_prefix=key_prefix,
    )
    return DistributedMemoryManager(config)


# =============================================================================
# Example Usage (for testing)
# =============================================================================

async def _example_usage() -> None:
    """Example usage of DistributedMemoryManager."""
    # Create manager with local-only mode (no Redis)
    manager = create_distributed_memory_manager()
    await manager.start()
    
    # Set values
    await manager.set("user:123", {"name": "Alice", "role": "admin"}, ttl=60)
    await manager.set("config:theme", "dark")
    
    # Get values
    user = await manager.get("user:123")
    print(f"User: {user}")
    
    theme = await manager.get("config:theme")
    print(f"Theme: {theme}")
    
    # Batch operations
    await manager.set_many({
        "key1": "value1",
        "key2": "value2",
        "key3": {"nested": "data"},
    })
    
    results = await manager.get_many(["key1", "key2", "key3"])
    print(f"Batch get: {results}")
    
    # Stats
    stats = manager.get_stats()
    print(f"Stats: {stats}")
    
    # Health check
    health = await manager.health_check()
    print(f"Health: {health}")
    
    await manager.stop()


if __name__ == "__main__":
    asyncio.run(_example_usage())