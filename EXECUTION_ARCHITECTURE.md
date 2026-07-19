# Secure Execution Infrastructure — Runtime Kernel

> **Version:** 2026.06.16-v1  
> **Status:** Production Implementation  
> **Owner:** Runtime Kernel Engineer  

---

## 1. Executive Summary

This document describes the secure execution infrastructure for the 31-System Mesh agent platform. It provides:

- **Tool execution** with multi-layer sandboxing
- **Resource limits** (CPU, memory, disk, network)
- **Permission controls** with Role-Based Access Control (RBAC)
- **Audit logging** with tamper-evident chains
- **Failure recovery** with rollback mechanisms
- **Design for future Rust/WASM migration**

---

## 2. Runtime Design

### 2.1 Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        SECURE EXECUTION RUNTIME                              │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ┌───────────────────────────────────────────────────────────────────────┐  │
│  │                        EXECUTION ENGINE                                │  │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐   │  │
│  │  │   Sandbox   │  │ Permissions │  │  Resources  │  │   Audit     │   │  │
│  │  │  (Layer)    │  │   (RBAC)    │  │  (Limits)   │  │   (Logger)  │   │  │
│  │  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘   │  │
│  │         │                │                │                │          │  │
│  │         └────────────────┴────────────────┴────────────────┘          │  │
│  │                              │                                       │  │
│  │                         ┌─────┴─────┐                                  │  │
│  │                         │  Recovery │                                  │  │
│  │                         │  Manager  │                                  │  │
│  │                         └───────────┘                                  │  │
│  └───────────────────────────────────────────────────────────────────────┘  │
│                                    │                                         │
│  ┌───────────────────────────────────────────────────────────────────────┐   │
│  │                     SANDBOX LAYERS                                   │   │
│  │  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  ┌───────────┐ │   │
│  │  │   Filesystem │  │   Network    │  │   Process    │  │   Audit   │ │   │
│  │  │   Sandbox    │  │   Sandbox    │  │   Sandbox    │  │   Trail   │ │   │
│  │  │              │  │              │  │              │  │           │ │   │
│  │  │ • Path       │  │ • Host       │  │ • Timeout    │  │ • Chain   │ │   │
│  │  │   traversal  │  │   allowlist  │  │ • rlimits    │  │   verify  │ │   │
│  │  │ • File type  │  │ • Bandwidth  │  │ • OOM guard  │  │ • Export  │ │   │
│  │  │ • Size limits│  │   limits     │  │ • Signals    │  │ • Query   │ │   │
│  │  └──────────────┘  └──────────────┘  └──────────────┘  └───────────┘ │   │
│  └───────────────────────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────────────────────┘
```

### 2.2 Execution Flow

```
1. RECEIVE → Execution request (agent, task, tool, input)
         │
         ▼
2. PERMIT → Check role-based permissions
         │
         ▼
3. LIMIT  → Apply resource quotas
         │
         ▼
4. AUDIT  → Log operation start
         │
         ▼
5. ENTER  → Enter sandbox context
         │
         ▼
6. EXEC   → Execute tool/command
         │
         ▼
7. MONITOR→ Resource monitoring (concurrent)
         │
         ▼
8. EXIT   → Exit sandbox, collect results
         │
         ▼
9. AUDIT  → Log operation result
         │
         ▼
10. RECOVER→ Register rollback point (on failure)
```

---

## 3. APIs

### 3.1 Execution Engine API

```python
class ExecutionEngine:
    """Main entry point for secure execution."""

    async def execute_file_edit(
        self,
        path: str,
        content: str,
        context: ExecutionContext,
        role: Optional[Role] = None,
        resource_limits: Optional[ResourceLimits] = None,
    ) -> ToolExecutionResult: ...

    async def execute_command(
        self,
        command: List[str],
        context: ExecutionContext,
        role: Optional[Role] = None,
        resource_limits: Optional[ResourceLimits] = None,
        stdin: Optional[str] = None,
    ) -> ToolExecutionResult: ...

    async def execute_with_transaction(
        self,
        actions: List[ReversibleAction],
        context: ExecutionContext,
    ) -> ToolExecutionResult: ...
```

### 3.2 Sandbox API

```python
class CompositeSandbox:
    """Multi-layer sandbox."""

    async def __aenter__(self) -> "CompositeSandbox": ...
    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None: ...

    async def execute_command(
        self,
        command: List[str],
        stdin: Optional[str] = None,
        env: Optional[Dict[str, str]] = None,
    ) -> Result[SandboxResult, SandboxError]: ...

    def safe_write_file(
        self,
        path: str,
        content: Union[str, bytes],
        create_backup: bool = True,
    ) -> Result[str, SandboxError]: ...

    def safe_read_file(self, path: str) -> Result[str, SandboxError]: ...
```

### 3.3 Permission API

```python
class PermissionChecker:
    """RBAC permission verification."""

    async def check(
        self,
        permission: Permission,
        resource_type: ResourceType,
        resource: str,
    ) -> Result[bool, PermissionDeniedError]: ...

    async def check_file_read(self, path: str) -> Result[bool, PermissionDeniedError]: ...
    async def check_file_write(self, path: str) -> Result[bool, PermissionDeniedError]: ...
    async def check_command(self, command: str) -> Result[bool, PermissionDeniedError]: ...
```

### 3.4 Resource Monitor API

```python
class ResourceMonitor:
    """Real-time resource monitoring."""

    async def start(self, interval_seconds: float = 1.0) -> None: ...
    async def stop(self) -> None: ...
    def get_usage(self) -> ResourceUsage: ...
    def set_kill_switch(self, callback: Callable[[str], None]) -> None: ...
```

### 3.5 Audit Logger API

```python
class AuditLogger:
    """Structured audit logging."""

    def log(
        self,
        level: AuditLevel,
        category: str,
        action: str,
        resource_type: Optional[str] = None,
        resource_id: Optional[str] = None,
        success: bool = True,
        details: Optional[Dict[str, Any]] = None,
    ) -> AuditEntry: ...

    def info(self, category: str, action: str, **kwargs) -> AuditEntry: ...
    def error(self, category: str, action: str, **kwargs) -> AuditEntry: ...
```

### 3.6 Recovery Manager API

```python
class RecoveryManager:
    """Checkpoint and rollback management."""

    def create_checkpoint(
        self,
        correlation_id: str,
        file_paths: Optional[List[Path]] = None,
    ) -> Result[Checkpoint, Exception]: ...

    async def rollback(
        self,
        correlation_id: str,
        strategy: RollbackStrategy = RollbackStrategy.FULL,
    ) -> Result[Dict[str, Any], RollbackError]: ...

    async def __aenter__(self) -> Transaction: ...
    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None: ...
```

---

## 4. Data Models

### 4.1 Execution Context

```python
@dataclass(frozen=True)
class ExecutionContext:
    correlation_id: str      # Request trace ID
    agent_id: str            # Agent identifier
    task_id: str             # Task identifier
    user_id: Optional[str]   # Authenticated user
    session_id: Optional[str]
    start_time: float        # Execution start (monotonic)
```

### 4.2 Tool Execution Result

```python
@dataclass(frozen=True)
class ToolExecutionResult:
    success: bool
    correlation_id: str
    agent_id: str
    task_id: str
    stdout: str
    stderr: str
    return_code: int
    execution_time_ms: int
    resource_usage: ResourceUsage
    error: Optional[str]
    error_code: Optional[str]
```

### 4.3 Permission Model

```python
class Permission(Flag):
    FILE_READ = auto()
    FILE_WRITE = auto()
    FILE_DELETE = auto()
    PROC_SPAWN = auto()
    NET_OUTBOUND = auto()
    # ... 20+ permissions

@dataclass(frozen=True)
class ScopedPermission:
    permission: Permission
    resource_type: ResourceType
    resource_pattern: str   # Glob pattern
    allow: bool
```

### 4.4 Resource Limits

```python
@dataclass(frozen=True)
class ResourceLimits:
    cpu: CpuLimit                    # Max CPU time
    memory: MemoryLimit              # Max RSS, swap
    disk: DiskLimit                  # I/O bandwidth, quota
    network: NetworkLimit            # Bandwidth, connections
    timeout_seconds: float           # Wall clock limit
```

### 4.5 Audit Entry

```python
@dataclass(frozen=True)
class AuditEntry:
    entry_id: str
    timestamp: datetime
    correlation_id: str
    level: AuditLevel
    category: str
    action: str
    agent_id: str
    resource_type: Optional[str]
    resource_id: Optional[str]
    success: bool
    details: Dict[str, Any]
    previous_hash: str              # For tamper chain
    entry_hash: str                 # SHA-256 of content
```

### 4.6 Checkpoint

```python
@dataclass
class Checkpoint:
    checkpoint_id: str
    correlation_id: str
    timestamp: datetime
    file_snapshots: Dict[str, str]  # path -> backup_path
    operations: List[Operation]
    checksum: str
```

---

## 5. Security Model

### 5.1 Defense in Depth

| Layer | Protection | Enforcement |
|-------|-----------|-------------|
| 1 | Permissions | RBAC check before execution |
| 2 | Sandboxing | Path traversal prevention, file type validation |
| 3 | Resource Limits | rlimits, cgroups, timeout handlers |
| 4 | Process Isolation | Separate process, minimal env, no shell |
| 5 | Network Isolation | Disabled by default, host allowlist |
| 6 | Audit | Immutable logs with cryptographic chaining |

### 5.2 Permission Matrix

| Role | File Read | File Write | Command Exec | Network | Max Duration |
|------|-----------|------------|--------------|---------|--------------|
| guest | Yes | No | No | No | 60s |
| developer | Yes | Yes | Limited* | No | 300s |
| senior_dev | Yes | Yes | Yes | Outbound | 600s |
| admin | Yes | Yes | Yes | Yes | 3600s |
| system | All | All | All | All | 7200s |

*Limited to: git, npm, python, node

### 5.3 No Unrestricted Shell Access

```python
# Forbidden - no shell interpreters
BLOCKED_COMMANDS = {
    "/bin/sh", "/bin/bash", "/bin/zsh",
    "/bin/csh", "/bin/tcsh", "cmd.exe", "powershell.exe"
}

# Allowed - explicit binaries only
ALLOWED_COMMANDS = {
    "git", "npm", "node", "python3", "python",
    "cat", "ls", "grep", "awk", "sed", "diff"
}
```

### 5.4 Path Traversal Prevention

```python
def resolve_sandbox_path(path_str: str, sandbox_root: Path) -> Path:
    target = (sandbox_root / path_str).resolve()
    if not str(target).startswith(str(sandbox_root.resolve())):
        raise PathTraversalError(f"Path traversal blocked: {path_str}")
    return target
```

---

## 6. Failure Handling Strategy

### 6.1 Failure Categories

| Category | Examples | Handling |
|----------|----------|----------|
| Permission Denied | RBAC rejection | Immediate failure, audit logged |
| Resource Exhausted | OOM, timeout | Kill process, rollback, audit |
| Sandbox Violation | Path escape attempt | Terminate, alert, audit |
| Execution Error | Non-zero exit | Log, optional rollback |
| System Error | Subsystem failure | Retry with backoff, alert |

### 6.2 Rollback Strategies

```python
class RollbackStrategy(Enum):
    FULL = "full"              # Complete restore from checkpoint
    INCREMENTAL = "incremental"  # Reverse failed operations only
    SELECTIVE = "selective"      # User-specified operations
    COMPENSATING = "compensating"  # Run compensating actions
```

### 6.3 Recovery Flow

```
FAILURE DETECTED
      │
      ▼
┌─────────────┐
│ Log Failure │
└──────┬──────┘
       │
       ▼
┌──────────────┐     ┌─────────────┐
│ Stop Process │────▶│ Kill Switch │
└──────┬───────┘     └─────────────┘
       │
       ▼
┌─────────────┐
│ Checkpoint? │
└──────┬──────┘
   Yes │    No
       ▼     ▼
┌────────┐ ┌──────────────┐
│Restore │ │Reverse Actions│
│ Files  │ │  One-by-One   │
└────┬───┘ └───────┬──────┘
     │             │
     └──────┬──────┘
            ▼
     ┌────────────┐
     │ Log Result │
     └────────────┘
```

### 6.4 Transaction Support

```python
async with Transaction(recovery_manager, correlation_id) as txn:
    for action in actions:
        result = await txn.execute(action)
        if result.error:
            # Auto-rollback on failure
            raise TransactionFailed(result.error)
    txn.commit()
```

---

## 7. Rust/WASM Migration Path

### 7.1 Migration Strategy

| Phase | Component | Approach |
|-------|-----------|----------|
| 1 | Audit crypto | Rust crate via PyO3 |
| 2 | Sandbox | WASM-based micro-VM |
| 3 | Resource monitor | Rust async with tokio |
| 4 | Permissions | WASM policy engine |
| 5 | Full engine | Rust with Python bindings |

### 7.2 Interface Compatibility

Current Python protocols designed for easy migration:

```python
# Python Protocol (current)
class Sandbox(Protocol):
    async def execute(self, command: List[str], ...) -> Result[SandboxResult, SandboxError]: ...

# Rust equivalent (future)
pub trait Sandbox {
    async fn execute(&self, command: Vec<String>, ...) -> Result<SandboxResult, SandboxError>;
}

# WASM compatible
#[wasm_bindgen]
pub struct WasmSandbox { ... }
```

### 7.3 Serialization Compatibility

All data models use serde-compatible patterns:

```rust
// Rust equivalent of AuditEntry
#[derive(Serialize, Deserialize)]
pub struct AuditEntry {
    pub entry_id: String,
    pub timestamp: DateTime<Utc>,
    pub correlation_id: String,
    // ...
}
```

### 7.4 Feature Flags

```python
# Current Python implementation
EXECUTION_BACKEND = os.environ.get("ALIEN_EXECUTION_BACKEND", "python")

if EXECUTION_BACKEND == "rust":
    from runtime.execution_rust import ExecutionEngine
elif EXECUTION_BACKEND == "wasm":
    from runtime.execution_wasm import ExecutionEngine
else:
    from runtime.execution import ExecutionEngine
```

---

## 8. Implementation Plan

### 8.1 Phase 1: Foundation (Complete)

| Task | Status | File |
|------|--------|------|
| Sandbox infrastructure | ✅ | `runtime/execution/sandbox.py` |
| Permission system | ✅ | `runtime/execution/permissions.py` |
| Resource monitoring | ✅ | `runtime/execution/resources.py` |
| Audit logging | ✅ | `runtime/execution/audit.py` |
| Recovery manager | ✅ | `runtime/execution/recovery.py` |
| Execution engine | ✅ | `runtime/execution/engine.py` |

### 8.2 Phase 2: Integration (In Progress)

| Task | Status | ETA |
|------|--------|-----|
| Integrate with ALIEN.py | 📋 | 2026-06-17 |
| Add to main.py orchestrator | 📋 | 2026-06-17 |
| Update safe_tools.py to use new engine | 📋 | 2026-06-18 |
| Add health check endpoints | 📋 | 2026-06-18 |

### 8.3 Phase 3: Hardening

| Task | Status | ETA |
|------|--------|-----|
| Fuzzing tests for sandbox | 📋 | 2026-06-20 |
| Load testing for concurrency | 📋 | 2026-06-21 |
| Security audit | 📋 | 2026-06-25 |
| Documentation completion | 📋 | 2026-06-26 |

### 8.4 Phase 4: Rust Migration (Future)

| Task | Status | ETA |
|------|--------|-----|
| Rust crypto core | 📋 | 2026-Q3 |
| WASM sandbox PoC | 📋 | 2026-Q3 |
| Performance benchmarks | 📋 | 2026-Q4 |

---

## 9. Usage Examples

### 9.1 Basic File Edit

```python
from runtime.execution import ExecutionEngine, ExecutionContext
from runtime.execution.resources import ResourceLimits

engine = ExecutionEngine()

context = ExecutionContext(
    correlation_id="task-123",
    agent_id="coder-agent",
    task_id="fix-bug-456",
)

result = await engine.execute_file_edit(
    path="src/components/Button.tsx",
    content="export const Button = () => {...}",
    context=context,
    resource_limits=ResourceLimits.standard(),
)

if result.success:
    print(f"Success: {result.stdout}")
else:
    print(f"Failed: {result.error}")
```

### 9.2 Command Execution

```python
result = await engine.execute_command(
    command=["git", "diff", "--stat"],
    context=context,
    resource_limits=ResourceLimits.minimal(),
)
```

### 9.3 Transactional Operations

```python
from runtime.execution.recovery import FileWriteAction, FileDeleteAction

actions = [
    FileWriteAction(path / "config.json", json.dumps(config), backup_dir),
    FileDeleteAction(path / "old_config.json", backup_dir),
]

result = await engine.execute_with_transaction(actions, context)
```

### 9.4 Custom Permission Check

```python
from runtime.execution.permissions import PermissionChecker, CANONICAL_ROLES

checker = PermissionChecker(CANONICAL_ROLES["developer"], CANONICAL_ROLES)
result = await checker.check_file_write("/workspace/src/main.ts")

if result.error:
    print(f"Permission denied: {result.error}")
```

---

## 10. Testing

### 10.1 Unit Tests

```bash
# Run execution tests
python -m pytest tests/execution/ -v

# Run with coverage
python -m pytest tests/execution/ --cov=runtime.execution
```

### 10.2 Security Tests

```bash
# Path traversal tests
python -c "
from runtime.execution.sandbox import FileSystemSandbox
sandbox = FileSystemSandbox(...)
# Attempt path traversal
result = sandbox.resolve_path('../../../etc/passwd')
assert result.error is not None, 'Path traversal should be blocked'
"
```

### 10.3 Load Tests

```bash
# Concurrent execution stress test
python tests/execution/load_test.py --concurrency 100 --duration 60
```

---

## 11. Monitoring and Observability

### 11.1 Metrics

| Metric | Type | Description |
|--------|------|-------------|
| executions_total | Counter | Total executions |
| executions_failed | Counter | Failed executions |
| execution_duration | Histogram | Execution time |
| resource_usage_mb | Gauge | Memory usage |
| audit_entries_total | Counter | Total audit entries |
| rollbacks_total | Counter | Total rollbacks |

### 11.2 Alerts

| Condition | Severity | Action |
|-----------|----------|--------|
> 10% execution failure rate | Critical | Page on-call |
| Path traversal attempt | High | Block agent, alert security |
| Resource limit exceeded | Medium | Log, throttle agent |
| Audit log verification failed | Critical | Stop all executions |

---

## 12. File Structure

```
runtime/execution/
├── __init__.py          # Public API exports
├── sandbox.py           # Sandboxing layers
├── permissions.py       # RBAC system
├── resources.py         # Resource limits and monitoring
├── audit.py            # Audit logging with tamper resistance
├── recovery.py         # Checkpoint and rollback
└── engine.py           # Main execution engine
```

---

## 13. References

- **System 1 Spec:** `ai-config/platform/alien-systems/system-01-secure-tool-action-wrapping/`
- **Runtime Architecture:** `ARCHITECTURE.md`
- **Dependency Graph:** `runtime/dependency_graph.py`
- **Existing Safe Tools:** `infrastructure/safe_tools.py`

---

*End of Document*
