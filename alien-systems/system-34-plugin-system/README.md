# System 34 — Plugin System (Hermes S34)

**Cluster:** Hermes Enhancement (S32–S37)
**Implementation:** `runtime/hermes/plugin_system.py` (227 LOC) + `runtime/plugins/` (7 files) + `runtime/kernel/policy.py` (P8 plugin policies)
**Probe:** `_run_plugin_system_probe()` in `ALIEN.py`
**Status:** ✅ Implemented + P8 sandboxed lifecycle

## Purpose

Provides a Python-native plugin system with discovery, lifecycle
management, hook dispatch, tool/CLI registration, and — as of P8 —
sandboxed permissions, policy-gated community plugins, hook error
isolation, and an audit trail.

Turns the mesh from a closed system into an extensible platform where
community plugins can be safely loaded alongside trusted first-party
plugins, with capabilities scoped by a permission model and enforced by
the kernel policy engine.

## Architecture

```
                    PluginManifest
                    ├── name, version, description, author
                    ├── hooks[], tools[], cli_commands[]
                    ├── permissions[]          (P8 — capability scoping)
                    ├── sandbox?               (P8 — resource limits)
                    ├── trusted: bool          (P8 — trust level)
                    └── source: "local"|"community"|"registry"
                           │
                           ▼
              ┌─ PluginSystemManager.register() ─────────────────────┐
              │   1. PluginPolicyGuard.check(manifest)                │
              │      trusted → bypass                                   │
              │      community → reject if permissions ∉ allowed set   │
              │   2. State: REGISTERED                                   │
              │   3. Audit log: {"action":"register", ...}             │
              └────────────────────────────────────────────────────────┘
                           │
                    enable() / disable()        ← P8 lifecycle FSM
                           │
              ┌─ register_hook() / register_tool() / register_cli() ──┐
              │   tools checked against ToolPolicyRegistry             │
              │   (plugin-community or plugin-trusted policy)         │
              └────────────────────────────────────────────────────────┘
                           │
              ┌─ invoke_hook(name, **ctx) ────────────────────────────┐
              │   for callback in hooks[name]:                          │
              │     try: result = callback(**ctx)                      │
              │     except: log error, continue  ← P8 error isolation  │
              │   return [{callback, result, error}, ...]              │
              └────────────────────────────────────────────────────────┘
```

## P8 Sandboxed Lifecycle

### Permission Model (`PluginPermission` enum)

| Permission | Community | Trusted | Scope |
| ---------- | :-------: | :-----: | ----- |
| `FILESYSTEM_READ` | ✅ | ✅ | Read-only file access |
| `ENV_ACCESS` | ✅ | ✅ | Read environment variables (allowlisted) |
| `FILESYSTEM_WRITE` | ❌ | ✅ | Write to filesystem |
| `NETWORK` | ❌ | ✅ | Network access (HTTP, sockets) |
| `SUBPROCESS` | ❌ | ✅ | Spawn subprocesses |
| `FULL_ACCESS` | ❌ | ✅ | Unrestricted access |

Community plugins requesting restricted permissions are **rejected at
registration time** — they never enter the hook/tool dispatch pipeline.

### Sandbox Config (`PluginSandbox` dataclass)

```python
PluginSandbox(
    timeout_s=30.0,          # max execution time per hook call
    max_memory_mb=256,        # memory ceiling
    max_cpu_pct=50.0,         # CPU usage ceiling
    env_allowlist=["PATH"],   # env vars the plugin may read
    fs_read_paths=["/data"],  # filesystem read scope
    fs_write_paths=["/tmp"],  # filesystem write scope (trusted only)
)
```

### Lifecycle FSM (`PluginState` enum)

```
register()          enable()           hooks/tools live
REGISTERED ──────► ENABLED ──────────► ACTIVE
    │                  │                   │
    │             disable()           disable()
    │                  ▼                   ▼
    └────────────► DISABLED ◄─────────────┘
                       │
                   policy violation / error
                       ▼
                     ERROR
```

States are queryable via `get_states()` and `get_plugin_detail(name)`.

### Policy Guard (`PluginPolicyGuard`)

Standalone guard in `plugin_system.py`; full integration in
`runtime/kernel/policy.py`:

- `PluginPermissionGate.check_manifest(permissions, trusted, name)` →
  `PolicyDecision` (allow/deny)
- `ToolPolicyRegistry.evaluate_plugin_tool(tool_name, plugin_name, trusted)`
  → `PolicyDecision` per tool call

Two policies installed by `_install_defaults()`:
- **`plugin-community`** — DENY by default; allowlist of read-only + hook
  tools; deny writes, network, subprocess; AUDIT everything else
- **`plugin-trusted`** — ALLOW by default; deny only destructive shell
  ops and kernel-escape patterns

### Hook Error Isolation

`invoke_hook(hook_name, **context)` runs all registered callbacks in
try/except blocks. One plugin's failure never crashes other callbacks.
Each result is returned as `{callback, result, error}`; errors are
appended to the audit trail.

### Audit Log

`audit_log()` returns the full immutable trail:
```python
[
  {"action": "register", "plugin": "test-plugin", "trusted": false, "source": "local"},
  {"action": "register_denied", "plugin": "bad-plugin", "reason": "community plugin denied: subprocess"},
  {"action": "enable", "plugin": "test-plugin"},
  {"hook": "on_tool_use", "callback": "my_hook", "error": "KeyError: 'missing'"},
  ...
]
```

## Public API

### `runtime/hermes/plugin_system.py`

| Symbol | Kind | Purpose |
| ------ | ---- | ------- |
| `PluginSystemManager` | class | Stateful: register/enable/disable/invoke_hook/get_stats |
| `PluginManifest` | dataclass | Plugin metadata + P8 permissions/sandbox/trusted/source |
| `PluginPermission` | enum | 6 capability scopes (FILESYSTEM_READ → FULL_ACCESS) |
| `PluginSandbox` | dataclass | Resource limits (timeout, memory, CPU, env, fs paths) |
| `PluginState` | enum | Lifecycle FSM (REGISTERED → ENABLED → ACTIVE → DISABLED → ERROR) |
| `PluginPolicyGuard` | class | Permission-level validation for manifests |
| `COMMUNITY_ALLOWED_PERMISSIONS` | const | `{FILESYSTEM_READ, ENV_ACCESS}` |
| `TRUSTED_ONLY_PERMISSIONS` | const | `{FILESYSTEM_WRITE, NETWORK, SUBPROCESS, FULL_ACCESS}` |

### `runtime/kernel/policy.py` (P8 additions)

| Symbol | Kind | Purpose |
| ------ | ---- | ------- |
| `PluginPermissionGate` | class | Manifest permission validation against trust model |
| `ToolPolicyRegistry.get_plugin_policy(trusted)` | method | Returns plugin-community or plugin-trusted policy |
| `ToolPolicyRegistry.evaluate_plugin_tool(tool, plugin, trusted)` | method | Per-call tool evaluation for plugins |

### `runtime/plugins/` (domain plugin architecture, pre-P8)

| Symbol | Kind | Purpose |
| ------ | ---- | ------- |
| `Plugin` / `ValidationPlugin` / `SEOPlugin` / `CWVPlugin` | ABC | Domain-specific plugin bases |
| `PluginType` | enum | VALIDATION, SEO, CWV, SECURITY, COMPLIANCE, CUSTOM |
| `PluginRegistry` / `AutoDiscoveryRegistry` | class | Discovery, loading, init/shutdown lifecycle |
| `PluginDiscovery` / `auto_discover_plugins` | fn/helper | Package + entry-point + filesystem discovery |
| `@plugin(type, name)` | decorator | Declarative plugin registration |

## Usage

### Trusted first-party plugin

```python
from runtime.hermes.plugin_system import (
    PluginSystemManager, PluginManifest, PluginPermission, PluginSandbox,
)

mgr = PluginSystemManager()
mgr.register(PluginManifest(
    name="my-trusted-plugin",
    version="1.0.0",
    description="First-party plugin with full access",
    trusted=True,
    source="local",
    permissions=[PluginPermission.FULL_ACCESS],
    sandbox=PluginSandbox(timeout_s=60, max_memory_mb=512),
    hooks=["on_tool_use", "on_probe_complete"],
    tools=["custom_analysis"],
))
mgr.enable("my-trusted-plugin")
mgr.register_tool("custom_analysis", lambda data: {"result": len(data)})
```

### Community plugin (sandboxed)

```python
mgr.register(PluginManifest(
    name="community-seo-checker",
    version="0.3.1",
    description="Community SEO analyzer",
    author="alice@example.com",
    source="community",
    trusted=False,
    permissions=[PluginPermission.FILESYSTEM_READ, PluginPermission.ENV_ACCESS],
    sandbox=PluginSandbox(timeout_s=15, max_memory_mb=64, env_allowlist=["PATH"]),
    hooks=["on_content_scan"],
))
# ✅ Accepted — permissions within community scope
```

### Community plugin rejected (restricted permission)

```python
mgr.register(PluginManifest(
    name="bad-network-plugin",
    source="community",
    permissions=[PluginPermission.NETWORK],  # ❌ not allowed for community
))
# → Returns False, state=ERROR, audit: "community plugin denied: network"
```

### Hook invocation with error isolation

```python
mgr.register_hook("on_scan", lambda **kw: {"status": "ok"})
mgr.register_hook("on_scan", lambda **kw: 1 / 0)  # will raise
mgr.register_hook("on_scan", lambda **kw: {"status": "done"})

results = mgr.invoke_hook("on_scan", url="https://example.com")
# [
#   {"callback": "<lambda>", "result": {"status": "ok"}, "error": None},
#   {"callback": "<lambda>", "result": None, "error": "division by zero"},
#   {"callback": "<lambda>", "result": {"status": "done"}, "error": None},
# ]
# Other callbacks ran despite the error.
```

### Audit trail

```python
log = mgr.audit_log()
states = mgr.get_states()
# {"my-trusted-plugin": "registered", "community-seo-checker": "registered", "bad-network-plugin": "error"}
```

## Probe Output (P8)

The `_run_plugin_system_probe()` in `ALIEN.py` exercises all P8 features:

```json
{
  "available": true,
  "plugins_registered": 2,
  "sandboxed_lifecycle": true,
  "policy_guard": true,
  "hook_error_isolation": true,
  "community_plugins_rejected": 1,
  "plugin_states": {"community-safe": "registered", "community-bad": "error", "test-plugin": "registered"},
  "audit_entries": 4,
  "hook_isolation_verified": true
}
```

## Wired To

| System | Relationship |
| ------ | ------------ |
| S4 (Validation) | Validation plugins extend the validation pipeline |
| S8 (Security) | Policy guard delegates to the security kernel |
| S22 (Acquisition) | Plugin discovery from external sources |
| S23 (Activation) | Plugin lifecycle activation (enable/disable) |

## Provenance

- `runtime/plugins/` — domain plugin architecture (validation, SEO, CWV)
  with auto-discovery, entry-point loading, and `@plugin` decorator
- `runtime/hermes/plugin_system.py` — Hermes S34 manager with P8 sandboxed
  lifecycle, policy guard, hook error isolation, and audit log
- `runtime/kernel/policy.py` — P8 `plugin-community` and `plugin-trusted`
  policies + `PluginPermissionGate` for manifest validation
