"""
runtime/execution/engine.py
Main execution engine for secure tool execution.

Integrates:
- Sandboxing (filesystem, network, process)
- Permission system (RBAC)
- Resource limits and monitoring
- Audit logging
- Failure recovery and rollback

Design for Rust/WASM migration:
- Core engine uses protocol-based interfaces
- Execution results are serializable
- Resource management is platform-agnostic
"""

from __future__ import annotations

import asyncio
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Protocol, Union

from runtime.execution.audit import (
    AuditEntry,
    AuditLevel,
    AuditLog,
    AuditLogger,
)
from runtime.execution.permissions import (
    CANONICAL_ROLES,
    Permission,
    PermissionChecker,
    PermissionDeniedError,
    ResourceType,
    Role,
)
from runtime.execution.recovery import (
    RecoveryManager,
    RollbackStrategy,
    Transaction,
)
from runtime.execution.resources import (
    ResourceLimits,
    ResourceMonitor,
    ResourceQuotaManager,
    ResourceUsage,
)
from runtime.execution.sandbox import (
    CompositeSandbox,
    ExecutionContext,
    SandboxConfig,
    SandboxError,
    SandboxResult,
    SandboxPool,
)
from runtime.interfaces import Result


# =============================================================================
# Execution Result
# =============================================================================

@dataclass(frozen=True)
class ToolExecutionResult:
    """Result of a tool execution."""

    success: bool
    correlation_id: str
    agent_id: str
    task_id: str

    # Output
    stdout: str = ""
    stderr: str = ""
    return_code: int = 0

    # Metadata
    execution_time_ms: int = 0
    resource_usage: ResourceUsage = field(default_factory=ResourceUsage)

    # Audit
    audit_entries: List[AuditEntry] = field(default_factory=list)

    # Error info
    error: Optional[str] = None
    error_code: Optional[str] = None

    @staticmethod
    def success_result(
        correlation_id: str,
        agent_id: str,
        task_id: str,
        stdout: str = "",
        **kwargs,
    ) -> "ToolExecutionResult":
        """Create a success result."""
        return ToolExecutionResult(
            success=True,
            correlation_id=correlation_id,
            agent_id=agent_id,
            task_id=task_id,
            stdout=stdout,
            **kwargs,
        )

    @staticmethod
    def failure_result(
        correlation_id: str,
        agent_id: str,
        task_id: str,
        error: str,
        error_code: str = "EXECUTION_FAILED",
        **kwargs,
    ) -> "ToolExecutionResult":
        """Create a failure result."""
        return ToolExecutionResult(
            success=False,
            correlation_id=correlation_id,
            agent_id=agent_id,
            task_id=task_id,
            error=error,
            error_code=error_code,
            **kwargs,
        )


# =============================================================================
# Engine Configuration
# =============================================================================

@dataclass(frozen=True)
class ExecutionEngineConfig:
    """Configuration for the execution engine."""

    # Sandbox
    sandbox_root: Path = field(default_factory=lambda: Path("/tmp/alien_sandbox"))
    sandbox_config: SandboxConfig = field(default_factory=SandboxConfig)

    # Resources
    default_resource_limits: ResourceLimits = field(default_factory=ResourceLimits.standard)

    # Audit
    audit_log_dir: Path = field(default_factory=lambda: Path("/var/log/alien/audit"))
    min_audit_level: AuditLevel = AuditLevel.INFO

    # Recovery
    checkpoint_dir: Path = field(default_factory=lambda: Path("/tmp/alien_checkpoints"))

    # Security
    default_role: str = "developer"

    # Concurrency
    max_concurrent_executions: int = 16


# =============================================================================
# Execution Engine
# =============================================================================

class ExecutionEngine:
    """Main execution engine for secure tool execution."""

    def __init__(self, config: Optional[ExecutionEngineConfig] = None) -> None:
        self.config = config or ExecutionEngineConfig()

        # Subsystems
        self.audit_log = AuditLog()
        self.recovery_manager = RecoveryManager(self.config.checkpoint_dir)
        self.quota_manager = ResourceQuotaManager()

        # State
        self._active_executions: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.Lock()
        self._semaphore = asyncio.Semaphore(self.config.max_concurrent_executions)

        # Initialize
        self._initialize()

    def _initialize(self) -> None:
        """Initialize the engine."""
        # Configure audit log
        self.audit_log.configure(
            log_dir=self.config.audit_log_dir,
            min_level=self.config.min_audit_level,
        )

        # Ensure directories exist
        self.config.sandbox_root.mkdir(parents=True, exist_ok=True)
        self.config.checkpoint_dir.mkdir(parents=True, exist_ok=True)

    async def execute_file_edit(
        self,
        path: str,
        content: str,
        context: ExecutionContext,
        role: Optional[Role] = None,
        resource_limits: Optional[ResourceLimits] = None,
    ) -> ToolExecutionResult:
        """Execute a file edit operation securely."""
        start_time = time.monotonic()

        # Get audit logger
        audit = self.audit_log.get_logger(context.agent_id, context.correlation_id)

        try:
            # Log attempt
            audit.info(
                category="file",
                action="write_attempt",
                resource_type="file",
                resource_id=path,
                details={"content_size": len(content)},
            )

            # Check permissions
            role = role or CANONICAL_ROLES.get(self.config.default_role)
            if role:
                checker = PermissionChecker(role, CANONICAL_ROLES)
                perm_result = await checker.check_file_write(path)

                if perm_result.error:
                    audit.error(
                        category="file",
                        action="permission_denied",
                        resource_type="file",
                        resource_id=path,
                        success=False,
                        error_message=str(perm_result.error),
                    )
                    return ToolExecutionResult.failure_result(
                        correlation_id=context.correlation_id,
                        agent_id=context.agent_id,
                        task_id=context.task_id,
                        error=f"Permission denied: {perm_result.error}",
                        error_code="PERMISSION_DENIED",
                    )

            # Create sandbox
            async with CompositeSandbox(
                self.config.sandbox_root / context.correlation_id,
                self.config.sandbox_config,
                context,
            ) as sandbox:

                # Register with quota manager
                self.quota_manager.register_execution(
                    context.correlation_id,
                    resource_limits or self.config.default_resource_limits,
                )

                # Create recovery checkpoint
                cp_result = self.recovery_manager.create_checkpoint(
                    context.correlation_id,
                    file_paths=[sandbox.root / path] if (sandbox.root / path).exists() else [],
                )

                if cp_result.error:
                    audit.warning(
                        category="recovery",
                        action="checkpoint_failed",
                        success=False,
                        error_message=str(cp_result.error),
                    )

                # Write file
                write_result = sandbox.safe_write_file(path, content)

                if write_result.error:
                    audit.error(
                        category="file",
                        action="write_failed",
                        resource_type="file",
                        resource_id=path,
                        success=False,
                        error_message=str(write_result.error),
                    )

                    # Rollback if needed
                    await self.recovery_manager.rollback(
                        context.correlation_id,
                        strategy=RollbackStrategy.FULL,
                    )

                    return ToolExecutionResult.failure_result(
                        correlation_id=context.correlation_id,
                        agent_id=context.agent_id,
                        task_id=context.task_id,
                        error=f"Write failed: {write_result.error}",
                        error_code="WRITE_FAILED",
                    )

                # Success
                elapsed_ms = int((time.monotonic() - start_time) * 1000)

                audit.info(
                    category="file",
                    action="write_success",
                    resource_type="file",
                    resource_id=path,
                    success=True,
                    details={"path": write_result.value, "time_ms": elapsed_ms},
                )

                return ToolExecutionResult.success_result(
                    correlation_id=context.correlation_id,
                    agent_id=context.agent_id,
                    task_id=context.task_id,
                    stdout=f"File written: {write_result.value}",
                    execution_time_ms=elapsed_ms,
                )

        except Exception as e:
            elapsed_ms = int((time.monotonic() - start_time) * 1000)

            audit.critical(
                category="file",
                action="write_exception",
                resource_type="file",
                resource_id=path,
                success=False,
                error_message=str(e),
            )

            return ToolExecutionResult.failure_result(
                correlation_id=context.correlation_id,
                agent_id=context.agent_id,
                task_id=context.task_id,
                error=f"Exception during file edit: {e}",
                error_code="EXCEPTION",
                execution_time_ms=elapsed_ms,
            )

    async def execute_command(
        self,
        command: List[str],
        context: ExecutionContext,
        role: Optional[Role] = None,
        resource_limits: Optional[ResourceLimits] = None,
        stdin: Optional[str] = None,
    ) -> ToolExecutionResult:
        """Execute a command securely in sandbox."""
        start_time = time.monotonic()

        # Get audit logger
        audit = self.audit_log.get_logger(context.agent_id, context.correlation_id)

        async with self._semaphore:
            try:
                # Log attempt
                audit.info(
                    category="process",
                    action="spawn_attempt",
                    resource_type="command",
                    resource_id=" ".join(command),
                    details={"stdin_size": len(stdin) if stdin else 0},
                )

                # Check permissions
                role = role or CANONICAL_ROLES.get(self.config.default_role)
                if role:
                    checker = PermissionChecker(role, CANONICAL_ROLES)
                    perm_result = await checker.check_command(command[0])

                    if perm_result.error:
                        audit.error(
                            category="process",
                            action="permission_denied",
                            resource_type="command",
                            resource_id=" ".join(command),
                            success=False,
                            error_message=str(perm_result.error),
                        )
                        return ToolExecutionResult.failure_result(
                            correlation_id=context.correlation_id,
                            agent_id=context.agent_id,
                            task_id=context.task_id,
                            error=f"Permission denied: {perm_result.error}",
                            error_code="PERMISSION_DENIED",
                        )

                # Create sandbox
                async with CompositeSandbox(
                    self.config.sandbox_root / context.correlation_id,
                    self.config.sandbox_config,
                    context,
                ) as sandbox:

                    # Setup resource monitoring
                    limits = resource_limits or self.config.default_resource_limits
                    monitor = ResourceMonitor(limits)

                    # Execute command
                    exec_result = await sandbox.execute_command(command, stdin)

                    if exec_result.error:
                        elapsed_ms = int((time.monotonic() - start_time) * 1000)

                        audit.error(
                            category="process",
                            action="execution_failed",
                            resource_type="command",
                            resource_id=" ".join(command),
                            success=False,
                            error_message=str(exec_result.error),
                        )

                        return ToolExecutionResult.failure_result(
                            correlation_id=context.correlation_id,
                            agent_id=context.agent_id,
                            task_id=context.task_id,
                            error=f"Execution failed: {exec_result.error}",
                            error_code="EXECUTION_FAILED",
                            execution_time_ms=elapsed_ms,
                        )

                    sandbox_result = exec_result.value

                    # Determine success based on return code
                    success = sandbox_result.return_code == 0 and not sandbox_result.was_killed

                    elapsed_ms = int((time.monotonic() - start_time) * 1000)

                    # Log result
                    if success:
                        audit.info(
                            category="process",
                            action="execution_success",
                            resource_type="command",
                            resource_id=" ".join(command),
                            success=True,
                            details={
                                "return_code": sandbox_result.return_code,
                                "time_ms": elapsed_ms,
                                "stdout_size": len(sandbox_result.stdout),
                            },
                        )
                    else:
                        audit.warning(
                            category="process",
                            action="execution_failed",
                            resource_type="command",
                            resource_id=" ".join(command),
                            success=False,
                            error_code=str(sandbox_result.return_code),
                            error_message=sandbox_result.kill_reason or "Non-zero exit",
                        )

                    return ToolExecutionResult(
                        success=success,
                        correlation_id=context.correlation_id,
                        agent_id=context.agent_id,
                        task_id=context.task_id,
                        stdout=sandbox_result.stdout,
                        stderr=sandbox_result.stderr,
                        return_code=sandbox_result.return_code,
                        execution_time_ms=elapsed_ms,
                        resource_usage=ResourceUsage(
                            cpu_time_seconds=sandbox_result.resource_usage.cpu_time_seconds,
                            memory_rss_mb=sandbox_result.resource_usage.memory_peak_mb,
                            wall_time_seconds=elapsed_ms / 1000,
                        ),
                        error=sandbox_result.kill_reason if sandbox_result.was_killed else None,
                        error_code="KILLED" if sandbox_result.was_killed else f"EXIT_{sandbox_result.return_code}",
                    )

            except Exception as e:
                elapsed_ms = int((time.monotonic() - start_time) * 1000)

                audit.critical(
                    category="process",
                    action="execution_exception",
                    resource_type="command",
                    resource_id=" ".join(command),
                    success=False,
                    error_message=str(e),
                )

                return ToolExecutionResult.failure_result(
                    correlation_id=context.correlation_id,
                    agent_id=context.agent_id,
                    task_id=context.task_id,
                    error=f"Exception during execution: {e}",
                    error_code="EXCEPTION",
                    execution_time_ms=elapsed_ms,
                )

    async def execute_tool_with_sandbox(
        self,
        tool_name: str,
        input_data: Dict[str, Any],
        context: ExecutionContext,
        sandbox: CompositeSandbox,
        role: Optional[Role] = None,
        resource_limits: Optional[ResourceLimits] = None,
    ) -> ToolExecutionResult:
        """
        Execute a tool using a pre-warmed sandbox from the pool.
        
        This method bypasses sandbox creation/teardown for reduced latency.
        """
        start_time = time.monotonic()

        # Get audit logger
        audit = self.audit_log.get_logger(context.agent_id, context.correlation_id)

        try:
            # Log attempt
            audit.info(
                category="process",
                action="spawn_attempt",
                resource_type="tool",
                resource_id=tool_name,
                details={"input_size": len(str(input_data))},
            )

            # Check permissions
            role = role or CANONICAL_ROLES.get(self.config.default_role)
            if role:
                checker = PermissionChecker(role, CANONICAL_ROLES)
                perm_result = await checker.check_command(tool_name)

                if perm_result.error:
                    audit.error(
                        category="process",
                        action="permission_denied",
                        resource_type="tool",
                        resource_id=tool_name,
                        success=False,
                        error_message=str(perm_result.error),
                    )
                    return ToolExecutionResult.failure_result(
                        correlation_id=context.correlation_id,
                        agent_id=context.agent_id,
                        task_id=context.task_id,
                        error=f"Permission denied: {perm_result.error}",
                        error_code="PERMISSION_DENIED",
                    )

            # Setup resource monitoring
            limits = resource_limits or self.config.default_resource_limits
            monitor = ResourceMonitor(limits)

            # Execute tool using pre-warmed sandbox
            # The tool_name maps to a command or operation
            exec_result = await sandbox.execute_command(
                [tool_name] + input_data.get("args", []),
                stdin=input_data.get("stdin"),
            )

            if exec_result.error:
                elapsed_ms = int((time.monotonic() - start_time) * 1000)

                audit.error(
                    category="process",
                    action="execution_failed",
                    resource_type="tool",
                    resource_id=tool_name,
                    success=False,
                    error_message=str(exec_result.error),
                )

                return ToolExecutionResult.failure_result(
                    correlation_id=context.correlation_id,
                    agent_id=context.agent_id,
                    task_id=context.task_id,
                    error=f"Execution failed: {exec_result.error}",
                    error_code="EXECUTION_FAILED",
                    execution_time_ms=elapsed_ms,
                )

            sandbox_result = exec_result.value

            # Determine success based on return code
            success = sandbox_result.return_code == 0 and not sandbox_result.was_killed

            elapsed_ms = int((time.monotonic() - start_time) * 1000)

            # Log result
            if success:
                audit.info(
                    category="process",
                    action="execution_success",
                    resource_type="tool",
                    resource_id=tool_name,
                    success=True,
                    details={
                        "return_code": sandbox_result.return_code,
                        "time_ms": elapsed_ms,
                        "stdout_size": len(sandbox_result.stdout),
                    },
                )
            else:
                audit.warning(
                    category="process",
                    action="execution_failed",
                    resource_type="tool",
                    resource_id=tool_name,
                    success=False,
                    error_code=str(sandbox_result.return_code),
                    error_message=sandbox_result.kill_reason or "Non-zero exit",
                )

            return ToolExecutionResult(
                success=success,
                correlation_id=context.correlation_id,
                agent_id=context.agent_id,
                task_id=context.task_id,
                stdout=sandbox_result.stdout,
                stderr=sandbox_result.stderr,
                return_code=sandbox_result.return_code,
                execution_time_ms=elapsed_ms,
                resource_usage=ResourceUsage(
                    cpu_time_seconds=sandbox_result.resource_usage.cpu_time_seconds,
                    memory_rss_mb=sandbox_result.resource_usage.memory_peak_mb,
                    wall_time_seconds=elapsed_ms / 1000,
                ),
                error=sandbox_result.kill_reason if sandbox_result.was_killed else None,
                error_code="KILLED" if sandbox_result.was_killed else f"EXIT_{sandbox_result.return_code}",
            )

        except Exception as e:
            elapsed_ms = int((time.monotonic() - start_time) * 1000)

            audit.critical(
                category="process",
                action="execution_exception",
                resource_type="tool",
                resource_id=tool_name,
                success=False,
                error_message=str(e),
            )

            return ToolExecutionResult.failure_result(
                correlation_id=context.correlation_id,
                agent_id=context.agent_id,
                task_id=context.task_id,
                error=f"Exception during execution: {e}",
                error_code="EXCEPTION",
                execution_time_ms=elapsed_ms,
            )

    async def execute_with_transaction(
        self,
        actions: List[Any],  # ReversibleAction instances
        context: ExecutionContext,
    ) -> ToolExecutionResult:
        """Execute multiple actions within a transaction."""
        start_time = time.monotonic()
        audit = self.audit_log.get_logger(context.agent_id, context.correlation_id)

        try:
            async with Transaction(
                self.recovery_manager,
                context.correlation_id,
                auto_rollback=True,
            ) as txn:

                for action in actions:
                    result = await txn.execute(action)

                    if result.error:
                        # Transaction will auto-rollback
                        return ToolExecutionResult.failure_result(
                            correlation_id=context.correlation_id,
                            agent_id=context.agent_id,
                            task_id=context.task_id,
                            error=f"Transaction action failed: {result.error}",
                            error_code="TRANSACTION_FAILED",
                        )

                # Commit transaction
                txn.commit()

                elapsed_ms = int((time.monotonic() - start_time) * 1000)

                audit.info(
                    category="transaction",
                    action="commit",
                    success=True,
                    details={"action_count": len(actions)},
                )

                return ToolExecutionResult.success_result(
                    correlation_id=context.correlation_id,
                    agent_id=context.agent_id,
                    task_id=context.task_id,
                    stdout=f"Transaction completed: {len(actions)} actions",
                    execution_time_ms=elapsed_ms,
                )

        except Exception as e:
            elapsed_ms = int((time.monotonic() - start_time) * 1000)

            audit.critical(
                category="transaction",
                action="exception",
                success=False,
                error_message=str(e),
            )

            return ToolExecutionResult.failure_result(
                correlation_id=context.correlation_id,
                agent_id=context.agent_id,
                task_id=context.task_id,
                error=f"Transaction failed: {e}",
                error_code="TRANSACTION_EXCEPTION",
                execution_time_ms=elapsed_ms,
            )

    def get_active_executions(self) -> List[str]:
        """Get list of active execution correlation IDs."""
        with self._lock:
            return list(self._active_executions.keys())

    def shutdown(self) -> None:
        """Gracefully shutdown the engine."""
        self.audit_log.close_all()


# =============================================================================
# Engine Factory
# =============================================================================

_engine_instance: Optional[ExecutionEngine] = None
_engine_lock = threading.Lock()


def get_execution_engine(
    config: Optional[ExecutionEngineConfig] = None,
) -> ExecutionEngine:
    """Get or create the singleton execution engine."""
    global _engine_instance

    if _engine_instance is None:
        with _engine_lock:
            if _engine_instance is None:
                _engine_instance = ExecutionEngine(config)

    return _engine_instance


def reset_execution_engine() -> None:
    """Reset the engine (mainly for testing)."""
    global _engine_instance

    with _engine_lock:
        if _engine_instance:
            _engine_instance.shutdown()
        _engine_instance = None
