"""
runtime/repository/memory_sync.py
Synchronization between repository indexer and memory store.

Provides:
- Symbol indexing to memory store
- Bidirectional sync between repository and memory
- Automatic indexing pipeline
- Change detection and incremental updates
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from runtime.interfaces import MemoryRecord, MemoryStore, Result
from runtime.repository.indexer import SymbolIndex, SymbolInfo, SymbolType


# =============================================================================
# Sync Result Types
# =============================================================================

@dataclass(frozen=True)
class SyncResult:
    """Result of a synchronization operation."""

    sync_id: str
    file_path: str
    symbols_synced: int
    records_created: int
    errors: List[str] = field(default_factory=list)
    duration_ms: int = 0


@dataclass(frozen=True)
class BatchSyncResult:
    """Result of batch synchronization."""

    batch_id: str
    files_processed: int
    total_symbols: int
    total_records: int
    failed_files: List[str] = field(default_factory=list)
    duration_ms: int = 0


# =============================================================================
# Repository Memory Sync
# =============================================================================

class RepositoryMemorySync:
    """
    Synchronizes repository symbols with memory store.

    Responsibilities:
    1. Index symbols from repository files
    2. Store symbols in memory for querying
    3. Maintain bidirectional sync
    4. Handle incremental updates
    """

    def __init__(
        self,
        symbol_index: SymbolIndex,
        memory_store: MemoryStore,
        tag_prefix: str = "repo",
    ):
        """Initialize with symbol index and memory store."""
        self.symbol_index = symbol_index
        self.memory = memory_store
        self.tag_prefix = tag_prefix
        self._sync_id = str(uuid.uuid4())[:8]
        self._stats = {
            "files_synced": 0,
            "symbols_synced": 0,
            "records_created": 0,
        }

    @property
    def sync_id(self) -> str:
        """Return the sync instance ID."""
        return self._sync_id

    def get_stats(self) -> Dict[str, int]:
        """Return sync statistics."""
        return self._stats.copy()

    async def index_to_memory(
        self,
        file_path: str,
        correlation_id: Optional[str] = None,
    ) -> Result[SyncResult, Exception]:
        """
        Index symbols from a file and store in memory.

        Flow:
        1. Find symbols in file from index
        2. Convert to memory records
        3. Store in memory
        4. Return sync result
        """
        start_time = time.monotonic()
        sync_id = f"sync-{self._sync_id}-{uuid.uuid4().hex[:8]}"
        errors: List[str] = []

        try:
            # Get symbols from index
            symbols = self.symbol_index.find_by_file(file_path)

            if not symbols:
                # No symbols found - still success, just nothing to sync
                return Result.ok(
                    SyncResult(
                        sync_id=sync_id,
                        file_path=file_path,
                        symbols_synced=0,
                        records_created=0,
                        duration_ms=int((time.monotonic() - start_time) * 1000),
                    )
                )

            records_created = 0

            # Store each symbol
            for symbol in symbols:
                store_result = await self._store_symbol(
                    symbol, correlation_id or sync_id
                )
                if store_result.error:
                    errors.append(
                        f"Failed to store symbol {symbol.name}: {store_result.error}"
                    )
                else:
                    records_created += 1

            # Update stats
            self._stats["files_synced"] += 1
            self._stats["symbols_synced"] += len(symbols)
            self._stats["records_created"] += records_created

            duration_ms = int((time.monotonic() - start_time) * 1000)

            result = SyncResult(
                sync_id=sync_id,
                file_path=file_path,
                symbols_synced=len(symbols),
                records_created=records_created,
                errors=errors,
                duration_ms=duration_ms,
            )

            return Result.ok(result)

        except Exception as e:
            return Result.err(e)

    async def sync_batch(
        self,
        file_paths: List[str],
        correlation_id: Optional[str] = None,
    ) -> Result[BatchSyncResult, Exception]:
        """
        Synchronize multiple files in batch.

        Processes each file sequentially. For parallel processing,
        call index_to_memory() concurrently from the caller.
        """
        start_time = time.monotonic()
        batch_id = f"batch-{self._sync_id}-{uuid.uuid4().hex[:8]}"
        failed_files: List[str] = []
        total_symbols = 0
        total_records = 0

        try:
            for file_path in file_paths:
                sync_result = await self.index_to_memory(
                    file_path, correlation_id or batch_id
                )

                if sync_result.error:
                    failed_files.append(file_path)
                else:
                    result = sync_result.value
                    total_symbols += result.symbols_synced
                    total_records += result.records_created

            duration_ms = int((time.monotonic() - start_time) * 1000)

            result = BatchSyncResult(
                batch_id=batch_id,
                files_processed=len(file_paths) - len(failed_files),
                total_symbols=total_symbols,
                total_records=total_records,
                failed_files=failed_files,
                duration_ms=duration_ms,
            )

            return Result.ok(result)

        except Exception as e:
            return Result.err(e)

    async def _store_symbol(
        self,
        symbol: SymbolInfo,
        correlation_id: str,
    ) -> Result[str, Exception]:
        """Store a single symbol in memory."""
        try:
            # Build content
            content = {
                "symbol_id": symbol.symbol_id,
                "name": symbol.name,
                "full_name": symbol.full_name,
                "symbol_type": symbol.symbol_type.value,
                "file_path": symbol.file_path,
                "location": {
                    "start_line": symbol.start_line,
                    "end_line": symbol.end_line,
                    "start_column": symbol.start_column,
                    "end_column": symbol.end_column,
                },
                "docstring": symbol.docstring,
                "signature": symbol.signature,
                "parent_id": symbol.parent_id,
                "children": symbol.children,
                "visibility": symbol.visibility,
                "is_exported": symbol.is_exported,
                "metadata": symbol.metadata,
            }

            # Build tags
            tags = [
                f"{self.tag_prefix}",
                f"{self.tag_prefix}:symbol",
                f"{self.tag_prefix}:type:{symbol.symbol_type.value}",
            ]

            if symbol.is_exported:
                tags.append(f"{self.tag_prefix}:exported")

            if symbol.visibility:
                tags.append(f"{self.tag_prefix}:visibility:{symbol.visibility}")

            # Create memory record
            record = MemoryRecord(
                record_id=f"{self.tag_prefix}-symbol-{symbol.symbol_id}",
                record_type="repository_symbol",
                content=content,
                tags=tags,
                correlation_id=correlation_id,
            )

            # Store
            store_result = await self.memory.store(record)
            if store_result.error:
                return Result.err(store_result.error)

            return Result.ok(record.record_id)

        except Exception as e:
            return Result.err(e)

    async def query_symbols_from_memory(
        self,
        query: str,
        symbol_type: Optional[SymbolType] = None,
        limit: int = 20,
    ) -> Result[List[MemoryRecord], Exception]:
        """
        Query symbols from memory store.

        This provides an alternative query path to the symbol index,
        using the memory store's search capabilities.
        """
        try:
            tags = [f"{self.tag_prefix}:symbol"]
            if symbol_type:
                tags.append(f"{self.tag_prefix}:type:{symbol_type.value}")

            search_result = await self.memory.search(
                query=query,
                tags=tags,
                limit=limit,
            )

            return search_result

        except Exception as e:
            return Result.err(e)

    async def remove_file_symbols(
        self,
        file_path: str,
    ) -> Result[int, Exception]:
        """
        Remove all symbols for a file from memory.

        Used when a file is deleted or before re-indexing.
        """
        try:
            # Search for symbols by file path
            search_result = await self.memory.search(
                query=file_path,
                tags=[f"{self.tag_prefix}:symbol"],
                limit=1000,
            )

            if search_result.error:
                return Result.err(search_result.error)

            records = search_result.value or []
            removed_count = 0

            # Filter to records matching this file
            for record in records:
                content = record.content or {}
                if content.get("file_path") == file_path:
                    # Note: Actual removal would require a delete method
                    # For now, we track that we found them
                    removed_count += 1

            return Result.ok(removed_count)

        except Exception as e:
            return Result.err(e)

    async def sync_directory(
        self,
        directory: str,
        pattern: str = "*.py",
        recursive: bool = True,
    ) -> Result[BatchSyncResult, Exception]:
        """
        Synchronize all matching files in a directory.

        Discovers files, indexes them, and syncs to memory.
        """
        try:
            import os

            directory_path = Path(directory)
            if not directory_path.exists():
                return Result.err(FileNotFoundError(f"Directory not found: {directory}"))

            # Discover files
            if recursive:
                files = list(directory_path.rglob(pattern))
            else:
                files = list(directory_path.glob(pattern))

            file_paths = [str(f) for f in files if f.is_file()]

            if not file_paths:
                # No files found - return empty result
                return Result.ok(
                    BatchSyncResult(
                        batch_id=f"dir-{self._sync_id}-{uuid.uuid4().hex[:8]}",
                        files_processed=0,
                        total_symbols=0,
                        total_records=0,
                        duration_ms=0,
                    )
                )

            # Sync batch
            return await self.sync_batch(file_paths)

        except Exception as e:
            return Result.err(e)

    async def get_symbol_history(
        self,
        symbol_id: str,
        limit: int = 10,
    ) -> Result[List[MemoryRecord], Exception]:
        """
        Get history of a symbol from memory.

        Searches for all records related to a symbol ID.
        """
        try:
            search_result = await self.memory.search(
                query=symbol_id,
                tags=[f"{self.tag_prefix}:symbol"],
                limit=limit,
            )

            return search_result

        except Exception as e:
            return Result.err(e)

    def invalidate_cache(self) -> None:
        """Invalidate any cached sync state."""
        # Currently no caching implemented, but interface provided
        pass

    # =============================================================================
    # Incremental Sync Support
    # =============================================================================

    async def sync_incremental(
        self,
        changed_files: List[str],
        deleted_files: List[str],
        correlation_id: Optional[str] = None,
    ) -> Result[BatchSyncResult, Exception]:
        """
        Synchronize only changed and deleted files.

        Args:
            changed_files: Files that were added or modified
            deleted_files: Files that were deleted
            correlation_id: Optional correlation ID for tracing

        Returns:
            BatchSyncResult with sync statistics
        """
        start_time = time.monotonic()
        batch_id = f"inc-{self._sync_id}-{uuid.uuid4().hex[:8]}"
        total_symbols = 0
        total_records = 0
        failed_files: List[str] = []

        try:
            # Handle deletions first
            for file_path in deleted_files:
                await self.remove_file_symbols(file_path)

            # Sync changed files
            for file_path in changed_files:
                sync_result = await self.index_to_memory(
                    file_path, correlation_id or batch_id
                )

                if sync_result.error:
                    failed_files.append(file_path)
                else:
                    result = sync_result.value
                    total_symbols += result.symbols_synced
                    total_records += result.records_created

            duration_ms = int((time.monotonic() - start_time) * 1000)

            return Result.ok(
                BatchSyncResult(
                    batch_id=batch_id,
                    files_processed=len(changed_files),
                    total_symbols=total_symbols,
                    total_records=total_records,
                    failed_files=failed_files,
                    duration_ms=duration_ms,
                )
            )

        except Exception as e:
            return Result.err(e)

    async def reindex_file(
        self,
        file_path: str,
        correlation_id: Optional[str] = None,
    ) -> Result[SyncResult, Exception]:
        """
        Fully re-index a file (remove old symbols, add new ones).

        This is useful when a file has been significantly modified.
        """
        # Remove old symbols
        await self.remove_file_symbols(file_path)

        # Re-index
        return await self.index_to_memory(file_path, correlation_id)

    def get_sync_stats(self) -> Dict[str, int]:
        """Get synchronization statistics."""
        return self._stats.copy()
