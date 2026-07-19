"""
runtime/execution/memory_bridge.py
Bridge between execution engine and memory store.

Provides:
- Context injection from memory before execution
- Result storage after execution
- Execution history tracking
- Context window management
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from runtime.interfaces import MemoryRecord, MemoryStore, Result
from runtime.memory.context import ContextAssembler, ContextWindow


# =============================================================================
# Bridge Result Types
# =============================================================================

@dataclass(frozen=True)
class ContextPreparationResult:
    """Result of context preparation."""

    context_window: ContextWindow
    records_retrieved: int
    records_injected: int
    preparation_time_ms: int
    search_query: str


@dataclass(frozen=True)
class ResultStorageRecord:
    """Record of stored execution result."""

    record_id: str
    execution_id: str
    task_id: str
    stored_at: float
    tags: List[str] = field(default_factory=list)


# =============================================================================
# Execution Memory Bridge
# =============================================================================

class ExecutionMemoryBridge:
    """
    Bridge connecting execution engine with memory store.

    Responsibilities:
    1. Query memory for relevant context before execution
    2. Assemble context window for agent consumption
    3. Store execution results after completion
    4. Maintain execution history for future reference
    """

    def __init__(
        self,
        memory: MemoryStore,
        context_assembler: ContextAssembler,
        max_context_records: int = 10,
        max_context_tokens: int = 4000,
    ):
        """Initialize the bridge with memory and assembler."""
        self.memory = memory
        self.context_assembler = context_assembler
        self.max_context_records = max_context_records
        self.max_context_tokens = max_context_tokens
        self._bridge_id = str(uuid.uuid4())[:8]
        self._stats = {
            "contexts_prepared": 0,
            "results_stored": 0,
            "total_records_retrieved": 0,
        }

    @property
    def bridge_id(self) -> str:
        """Return the bridge instance ID."""
        return self._bridge_id

    def get_stats(self) -> Dict[str, int]:
        """Return bridge statistics."""
        return self._stats.copy()

    async def prepare_context(
        self,
        task: Any,
        additional_filters: Optional[Dict[str, Any]] = None,
    ) -> Result[ContextPreparationResult, Exception]:
        """
        Prepare execution context by querying memory.

        Flow:
        1. Extract task description
        2. Search memory for relevant records
        3. Assemble context window
        4. Return prepared context
        """
        start_time = time.monotonic()

        try:
            # Extract query from task
            query = self._extract_query(task)
            if not query:
                # Return empty context if no query
                empty_window = ContextWindow(
                    query="",
                    records=[],
                    assembled_context="",
                )
                return Result.ok(
                    ContextPreparationResult(
                        context_window=empty_window,
                        records_retrieved=0,
                        records_injected=0,
                        preparation_time_ms=0,
                        search_query="",
                    )
                )

            # Search memory
            search_result = await self.memory.search(
                query=query,
                limit=self.max_context_records,
            )

            if search_result.error:
                return Result.err(
                    RuntimeError(f"Memory search failed: {search_result.error}")
                )

            records = search_result.value or []

            # Filter by additional criteria if provided
            if additional_filters and records:
                records = self._filter_records(records, additional_filters)

            # Assemble context window
            context_window = self.context_assembler.assemble(
                query=query,
                results=records,
                max_tokens=self.max_context_tokens,
            )

            # Update stats
            self._stats["contexts_prepared"] += 1
            self._stats["total_records_retrieved"] += len(records)

            duration_ms = int((time.monotonic() - start_time) * 1000)

            result = ContextPreparationResult(
                context_window=context_window,
                records_retrieved=len(records),
                records_injected=len(context_window.records),
                preparation_time_ms=duration_ms,
                search_query=query,
            )

            return Result.ok(result)

        except Exception as e:
            return Result.err(e)

    async def store_result(
        self,
        execution: Any,
        tags: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Result[ResultStorageRecord, Exception]:
        """
        Store execution result in memory.

        Creates a memory record with:
        - Execution output
        - Metadata (task info, timing, etc.)
        - Tags for future retrieval
        """
        try:
            execution_id = getattr(execution, "execution_id", None)
            if not execution_id:
                execution_id = f"exec-{uuid.uuid4().hex[:8]}"

            task_id = getattr(execution, "task_id", "unknown")

            # Build content
            content = {
                "execution_id": execution_id,
                "task_id": task_id,
                "success": getattr(execution, "success", False),
                "output": getattr(execution, "output", {}),
                "stdout": getattr(execution, "stdout", ""),
                "stderr": getattr(execution, "stderr", ""),
                "return_code": getattr(execution, "return_code", 0),
                "duration_ms": getattr(execution, "duration_ms", 0),
                "timestamp": time.time(),
            }

            # Add custom metadata
            if metadata:
                content["metadata"] = metadata

            # Build tags
            result_tags = ["execution", "result"]
            if tags:
                result_tags.extend(tags)
            if content["success"]:
                result_tags.append("success")
            else:
                result_tags.append("failure")

            # Create memory record
            record = MemoryRecord(
                record_id=f"exec-result-{execution_id}",
                record_type="execution_result",
                content=content,
                tags=result_tags,
                correlation_id=execution_id,
            )

            # Store in memory
            store_result = await self.memory.store(record)
            if store_result.error:
                return Result.err(
                    RuntimeError(f"Failed to store result: {store_result.error}")
                )

            # Update stats
            self._stats["results_stored"] += 1

            storage_record = ResultStorageRecord(
                record_id=record.record_id,
                execution_id=execution_id,
                task_id=task_id,
                stored_at=content["timestamp"],
                tags=result_tags,
            )

            return Result.ok(storage_record)

        except Exception as e:
            return Result.err(e)

    async def store_execution_history(
        self,
        execution_id: str,
        task: Any,
        agent_id: Optional[str] = None,
        correlation_id: Optional[str] = None,
    ) -> Result[str, Exception]:
        """
        Store execution history record for tracking.

        This is a lightweight record for quick lookup of execution history.
        """
        try:
            task_id = getattr(task, "task_id", str(task))

            content = {
                "execution_id": execution_id,
                "task_id": task_id,
                "agent_id": agent_id or "unknown",
                "executed_at": time.time(),
                "bridge_id": self._bridge_id,
            }

            record = MemoryRecord(
                record_id=f"exec-history-{execution_id}",
                record_type="execution_history",
                content=content,
                tags=["execution", "history", "tracking"],
                correlation_id=correlation_id or execution_id,
            )

            store_result = await self.memory.store(record)
            if store_result.error:
                return Result.err(store_result.error)

            return Result.ok(record.record_id)

        except Exception as e:
            return Result.err(e)

    def _extract_query(self, task: Any) -> str:
        """Extract search query from task object."""
        if hasattr(task, "description"):
            return task.description
        if hasattr(task, "query"):
            return task.query
        if isinstance(task, str):
            return task
        if isinstance(task, dict):
            return task.get("description", task.get("query", ""))
        return str(task)

    def _filter_records(
        self,
        records: List[MemoryRecord],
        filters: Dict[str, Any],
    ) -> List[MemoryRecord]:
        """Filter records by additional criteria."""
        filtered = records

        # Filter by record type
        if "record_type" in filters:
            type_filter = filters["record_type"]
            filtered = [r for r in filtered if r.record_type == type_filter]

        # Filter by tags (must have all specified tags)
        if "tags" in filters:
            required_tags = set(filters["tags"])
            filtered = [
                r for r in filtered if required_tags.issubset(set(r.tags))
            ]

        # Filter by minimum timestamp
        if "after_timestamp" in filters:
            min_ts = filters["after_timestamp"]
            filtered = [
                r for r in filtered
                if hasattr(r, "created_at") and r.created_at.timestamp() > min_ts
            ]

        return filtered

    async def get_execution_history(
        self,
        task_id: Optional[str] = None,
        limit: int = 10,
    ) -> Result[List[MemoryRecord], Exception]:
        """Retrieve execution history from memory."""
        try:
            query = task_id or "execution history"
            tags = ["execution", "history"]

            search_result = await self.memory.search(
                query=query,
                tags=tags,
                limit=limit,
            )

            return search_result

        except Exception as e:
            return Result.err(e)

    async def clear_context_cache(self) -> Result[int, Exception]:
        """Clear any cached context (placeholder for future caching)."""
        # Currently no caching implemented, but interface provided
        return Result.ok(0)
